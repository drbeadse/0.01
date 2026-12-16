# On-chain analytics, valuation and cycle metrics for bitcoin (what predicts, at what horizon, and what this bot can still use)

Scope and method note for the report writer (written 2026-12-16):
- **How the web evidence was gathered.** In this session WebFetch failed (DNS refused) on every host tried: osuva.uwasa.fi, iris.unibocconi.it, insights.glassnode.com, research.glassnode.com, docs.coinmetrics.io, capriole.com, arxiv.org and newsletter.checkonchain.com. So every web claim below comes from search-engine result summaries of the cited pages, not from reading the pages in full. Where a figure rests on one secondary summary, that is said.
- **Grades** follow the charter: [E] out-of-sample or replicated; [P] partial, in-sample or one source; [N] tested and failed; [?] claim without evidence.
- **Builds on earlier work, without repeating it:** `research_notes/נתונים ומקורות לבוט ביטקוין/onchain_and_flows_evidence.md`, which already covers ETF flows, stablecoins, the Coinbase premium, the PIT status of vendor data, and the basic MVRV-Z/NUPL/CVDD, S2F and hash-ribbon literature.
- **New in this note:** (a) which metrics can be computed from the frozen Coin Metrics file, column by column; (b) the critiques; (c) how practitioners combine metrics into frameworks; (d) uses of MVRV that differ from the core's; (e) outcome-free counts from our own data, so that statistical power can be judged.
- **No return tests were run.** Only the predictor side of the data was looked at (episode counts, yearly maxima), so the pre-registration stays clean.
- **The bot's own earlier on-chain tests** are cited from the repo:
  - `BTC_Bot_Live/app/tools.py` (ROUND12/ROUND13): a learned on-chain model, a classic MVRV rule, hash ribbons as a V7 filter, and O1b, all failed or were not adopted.
  - `research_notes/מחקר תחרותי לפי המטרה/gap_core_risk_shape_gate.md` §6: on-chain inputs add about +6.9 CAGR points in sample, MVRV carries most of that, and nothing is significant.

## Q1. Which on-chain metrics have out-of-sample predictive evidence for returns, drawdowns or regime, and at what horizon?

### Takeaway
No on-chain valuation or cycle metric has replicated out-of-sample evidence for BTC direction at any horizon.
- The best-looking results are at cycle scale (MVRV-Z, NUPL, CVDD, Sharpe 1.28 against 0.45 for holding). They come from about 3 trades per rule, with exit thresholds chosen in hindsight, which makes them in-sample.
- Broad predictor surveys find that most in-sample predictors fail out of sample. Only a handful beat a random walk consistently, and those are mostly technical.
- Causality runs mainly from price to hashrate, mining cost and activity.
- The evidence that is out-of-sample and less weak concerns volatility (transaction counts, exchange net inflows), not direction.
- For drawdowns and regimes there are practitioner frameworks but no published hit rates or false-positive rates.

### Cited Findings
**Cycle-valuation rules (MVRV-Z, NUPL, CVDD)**
- Grobys, Näsman and Sandretto (Research in International Business and Finance, vol. 89, 2026) test NUPL, MVRV-Z and CVDD rules from 7 Dec 2013 to 12 Apr 2025, which covers three cycles.
  - MVRV-Z is the best: Sharpe 1.28 against 0.45 for buy-and-hold. The indicators also beat random-entry Monte Carlo strategies. — [RePEc](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html)
  - The MVRV strategies make "three trades per specification".
  - The authors say the exit thresholds "are not fully objective", and they test sensitivity with alternative thresholds of 0.67 and 0.73.
  - A secondary summary gives an MVRV exit zone of 5–7. — [securities.io summary](https://www.securities.io/using-on-chain-data-predict-bitcoin-cycles/); [Vaasa repository record](https://osuva.uwasa.fi/server/api/core/bitstreams/6575b90c-6140-44e7-a798-011a1793d134/content) (full text not readable here)
  - Grade: [P], in-sample, about 3 round trips per rule, no stated costs.

**Broad predictor surveys and recent papers**
- Sanhueza (doctoral thesis, UDP, 2026):
  - Of 67 variables significant in sample, 29 improve out-of-sample forecasts at one horizon or more.
  - Only 4 beat the random-walk benchmark consistently across horizons, and the predictive content is "concentrated in technical indicators". — [Sanhueza thesis PDF](https://doctorados.udp.cl/cms/wp-content/uploads/2026/06/Tesis_Doctoral_Aliro_Sanhueza.pdf) (search summary)
  - This appears to be the thesis version of the "141 predictors, 29 out-of-sample survivors" paper cited in the earlier note. That link is an inference.
- Guidolin and Ionta (JIFMIM 2026):
  - They add blockchain characteristics (active users, hashrate) plus search-based sentiment in a dynamic out-of-sample framework, and report better in-sample explanatory power.
  - The out-of-sample result was not visible in the snippet. — [Bocconi IRIS PDF](https://iris.unibocconi.it/retrieve/ca0d5636-301d-4177-b28c-1e88a6b6cdb1/Guidolin%20and%20Ionta%20JIFMIM%202026.pdf) (search summary)
- Belguenani (UCLouvain master's thesis, 2026): on weekly 2013–2025 data with a 156-week rolling window, "no specification outperforms a rolling historical mean". That study is macro-crypto, not on-chain. — [UCLouvain](https://thesis.dial.uclouvain.be/entities/masterthesis/72acee92-ef31-4233-a1de-74dbb979e3c1) (search summary)
- Dubey and Enke (Machine Learning with Applications, 2025) report a CNN-LSTM long-short on on-chain data with an annualized return of 1682.7% and a Sharpe of 6.47. — [DOAJ](https://doaj.org/article/39d48fcbd6834f35b3fa1c730cf61cfa)
  - Grade [?]. A result this size is a red flag for leakage or overfitting, not evidence of out-of-sample predictability.
- An arXiv survey (2026) says individual structural and on-chain predictors have "repeatedly failed standalone out-of-sample tests". — [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071)

**Mining and hashrate: causality runs from price**
- Fantazzini and Kolodin (JRFM 2020): causality is "always uni-directional going from the bitcoin price to the hashrate", with lags of 1 to 6 weeks.
  - Hashrate was never significant in the 2016–2017 subsample. — [MDPI](https://mdpi.com/1911-8074/13/11/263); [MPRA](https://mpra.ub.uni-muenchen.de/103812/1/MPRA_paper_103812.pdf)
- Kristoufek (Energy Economics 2020): mining costs are driven by price, but not the other way round, in a "hysteresis-like" dynamic. Adjustment takes several months up to a year. — [RePEc](https://ideas.repec.org/a/eee/eneeco/v85y2020ics0140988319303834.html); [SSRN](https://papers.ssrn.com/abstract=3394866)
- Hayes's marginal-cost model finds support for cost as fundamental value. — [arXiv 1805.07610](https://arxiv.org/pdf/1805.07610)
  - A later critique says the cost formula only gives hashrate supply at a given price and cannot pin down price on its own. — [arXiv 2211.07035](https://www.arxiv.org/pdf/2211.07035)

**Network factors**
- Bhambhwani, Delikouras and Korniotis (CEPR DP13724) find that aggregate computing-power and network-size factors price the cross-section of 18 coins at least as well as market, size and momentum factors.
  - Average weekly factor returns are 1.95% (computing power) and 1.63% (network).
  - This is a cross-sectional asset-pricing result, not a BTC timing rule. — [CEPR PDF](https://repec.cepr.org/repec/cpr/ceprdp/DP13724.pdf); [RePEc](https://ideas.repec.org/p/cpr/ceprdp/13724.html)

**Volatility: the one area with less weak evidence**
- The earlier note recorded the volatility evidence: the on-chain transaction count lowers HAR-RV forecast error at all horizons, and exchange net inflows predict lower daily and weekly volatility. Both are [P], from single studies.
- New here:
  - A Coimbra dissertation finds blockchain and market information "important" for HAR-type RV forecasts. Specific variables were not visible. — [Coimbra dissertation](https://estudogeral.uc.pt/bitstream/10316/100090/1/FranciscoPereira_Disserta%c3%a7%c3%a3o.pdf) (search summary)
  - Jump components add out-of-sample information to HAR. — [Springer](https://link.springer.com/article/10.1007/s40745-024-00517-4)

**Off-scope, checked because the task named it**
- Kraaijeveld and De Smedt (JIFMIM 2020) concerns Twitter sentiment, not on-chain data. Granger tests found predictive power for BTC, BCH and LTC returns, and at least 1–14% of the tweets came from bots. — [core.ac.uk](https://core.ac.uk/download/391332344.pdf)
- Cong, Li and Wang's "Tokenomics" (RFS 2021) is a theory model of user adoption and price feedback, not an empirical timing test. — [NBER w27222](https://www.nber.org/papers/w27222)

**This bot's own tests (from the repo)**
- On 2022 to 2026-05 data:
  - A learned on-chain hold-or-cash model gave ×1.98, against ×3.94 for V7.
  - A classic MVRV rule gave ×3.42 with a 49.7% drawdown.
  - Hash ribbons as a V7 filter gave ×3.13.
  - O1b (V7 at half exposure when the on-chain model is negative) gave ×4.15 against ×3.94. It passed only the easy threshold, then failed robustness: bootstrap probability 0.66 against the 0.9 required, and ×61.6 against ×131 in 2016–2021.
  - Grade [N] for direction and filter uses. — `BTC_Bot_Live/app/tools.py` ROUND12
- The lab's MVRV 0.8/3 rule matched the twin's ×4.30 but with a 53% drawdown. — `BTC_Bot_Live/app/tools.py` ROUND13
- Inside V7's quarterly model, the on-chain inputs are worth +6.9 CAGR points and +0.085 Sharpe in sample, mostly from protection in 2022. Neither figure is significant. — `research_notes/מחקר תחרותי לפי המטרה/gap_core_risk_shape_gate.md` §6

### Inferences
- **Horizon map for on-chain valuation and cycle metrics:**
  - Daily to weekly direction: nothing.
  - Monthly: weak, momentum-like associations. High MVRV and active addresses go with higher next-period returns, which is the opposite sign to the "overvalued" reading. That is the ML/SHAP result from the earlier note.
  - Cycle scale: in-sample only, about 3 trades per rule.
  - Volatility at 1–7 days: modest out-of-sample gains, [P].
- Hashrate-, Puell- and mining-cost signals lag price by construction and by the evidence. Any value they have is as event or tail markers (forced miner selling), not as leading valuation.
- **Power warning, from our own data with no outcomes used:**
  - CM MVRV fell below 1 in only about 5 distinct bear episodes since 2011: 2011–12, 2014–15 (310 days), 2018–19 (134 days), March 2020 (7 days) and 2022–23 (214 days).
  - MVRV's expanding top-5% percentile fired only in 2013, 2017 and early 2021, and never after March 2021.
  - So any cycle-scale test has an effective sample of about 4–5 events per tail.

### Gaps
- Full Grobys et al. tables (per-trade returns, drawdowns, cost treatment) could not be read because the host was blocked.
- The out-of-sample results of Guidolin and Ionta (2026) were not visible.
- Found no published hit rates or false-positive rates for any on-chain drawdown warning, from academics or vendors.
- Found no peer-reviewed out-of-sample test of SOPR, Puell, NVT, HODL waves or LTH/STH supply.

## Q2. Which metrics can be built from the Coin Metrics community columns in frozen/cm_btc.csv?

### Takeaway
- **Computable from the frozen file:** MVRV, realized cap and realized price, NUPL, MVRV-Z, Puell (issuance, or issuance plus fees), hash ribbons, S2F, Thermocap, exchange net flow and exchange-supply share, and activity counts.
- **Not computable** (they need spent-output or UTXO-age data): SOPR/aSOPR, STH/LTH supply and cost basis, HODL waves, CDD/CVDD, liveliness, Cointime (True Market Mean, AVIV), and NVT (no on-chain transfer-value column).
- The file ends on 2026-05-23, the last full row.
- Exchange-flow columns depend on address tagging and may be revised. The valuation and mining columns are deterministic from the chain.

### Cited Findings
- File facts (checked in this session, outcome-free):
  - CapMVRVCur, CapMrktCurUSD, PriceUSD and IssTotUSD run from 2010-07-18.
  - FlowInExNtv and SplyExNtv run from 2011-04-24, FlowOutExNtv from 2011-05-11.
  - HashRate, AdrActCnt, AdrBalCnt, SplyCur, IssTotNtv, TxCnt and TxTfrCnt run from January 2009.
  - All end on 2026-05-23, with no gaps after their first value. — `BTC_Bot_Live/frozen/cm_btc.csv`
- The core already reads these seven columns: CapMVRVCur, AdrActCnt, HashRate, TxTfrCnt, FlowInExNtv, FlowOutExNtv and SplyCur. — `BTC_Bot_Live/app/engine.py`, CM_FEAT
  - The features built from them are log MVRV, its 30-day change, active addresses against their 365-day mean, the 60-day hashrate change, the 30-day TxTfrCnt change, and 7-day net exchange flow divided by supply. All are lagged one day. — `BTC_Bot_Live/frozen/reverse_bot_v2.py`
- Realized cap values each coin at the price when it last moved. Coin Metrics introduced it as an alternative to market cap. It cannot separate lost coins from long-term cold storage. — [Coin Metrics: Introducing Realized Capitalization](https://coinmetrics.io/?p=884)
- MVRV-Z = (market cap − realized cap) / standard deviation of market cap. — [TradingView MVRV-Z support page](https://tw.tradingview.com/support/solutions/43000796661/)
  - The window for that standard deviation differs by provider:
    - "historical" (since inception) in the common version — [spark.money](https://www.spark.money/glossary/mvrv-ratio);
    - a 2-year rolling window at Bitcoin Magazine Pro / Look Into Bitcoin — [Bitcoin Magazine](https://bitcoinmagazine.com/markets/how-the-updated-mvrv-z-score-improves-bitcoin-price-predictions);
    - 1 year in a Glassnode study, which says the 2-year version misses the Q4 2015, Q3 2019 and Q2 2023 highs — [Glassnode Week On-chain 02-2025](https://research.glassnode.com/the-week-onchain-week-02-2025/) (search summary).
- Puell multiple = USD value of daily issuance divided by its 365-day moving average, coined by David Puell in March 2019. — [Glassnode docs: Puell Multiple](https://docs.glassnode.com/guides-and-tutorials/metric-guides/coin-issuance/puell-multiple)
  - Halvings mechanically halve it. One TradingView author's "halving-corrected" version multiplies by 1.63, "a number determined via experimentation", which is an ad-hoc fit. — [TradingView Puell variants](https://www.tradingview.com/script/VcD5NG4a-Puell-Multiple-Variants-OperationHeadLessChicken)
  - Coin Metrics also publishes a Puell metric based on revenue. — [CM docs: PuellMulRev](https://docs.coinmetrics.io/asset-metrics/supply/puellmulrev)
- Hash ribbons use the 1-month and 2-month SMAs of hashrate. Recovery starts when the 1-month SMA crosses back above the 2-month one, and the buy waits until the 10-day price SMA is above the 20-day SMA. — [Capriole (Medium)](https://medium.com/capriole/hash-ribbons-bitcoin-bottoms-60da13095836)
- NVT Signal is market cap divided by the 90-day moving average of on-chain transfer volume (Kalichkin, February 2018). — [Glassnode docs: NVT Signal](https://docs.glassnode.com/guides-and-tutorials/metric-guides/nvt/nvt-signal)
  - Off-chain and Layer-2 activity is not captured, so the ratio drifts structurally. — [TradingView NVT/RVT support](https://cn.tradingview.com/support/solutions/43000796659/)
  - The frozen file has no transfer-value column, so true NVT cannot be computed (file check).
- SOPR needs the realized value of spent outputs. aSOPR drops outputs younger than 1 hour, and STH-SOPR uses outputs younger than 155 days. — [Glassnode docs: SOPR](https://docs.glassnode.com/guides-and-tutorials/metric-guides/sopr/sopr-spent-output-profit-ratio)
- HODL waves (Bansal / Unchained, April 2018) and realized-cap HODL waves (credited to typerbole) need UTXO-age bands. — [Glassnode docs: Realized Cap HODL Waves](https://docs.glassnode.com/further-information/metric-guides/age-distribution/realized-cap-hodl-waves)
- Cointime's True Market Mean = Investor Cap divided by Active Supply, where Active Supply = liveliness × circulating supply. It needs coinblocks, i.e. coin-age data. — [Glassnode TMM chart](https://studio.glassnode.com/charts/cointime-pricing-truemeanprice?a=BTC); [Ark + Glassnode: Introducing Cointime Economics](https://insights.glassnode.com/introducing-cointime-economics)
- Coin Metrics exchange deposits count native units sent to addresses "we identify as being owned by an exchange". Change outputs are netted.
  - Separate point-in-time variants exist that attribute flows using only the addresses known at the time. — [CM docs: Deposits](https://docs.coinmetrics.io/network-data/network-data-overview/exchange/deposits)
  - A CM release note says the exchange metrics need "information external to the chain" (tagging), and that an enhanced methodology captured more exchange supply than the original. That means the history was re-based. — [CM release note](https://coinmetrics.io/?p=2382)
- Feed risk: around late October 2025 Coin Metrics announced that "some metrics and data types currently available through Community will be retired". Reference rates and "Research Asset Metrics" stay free. The list of retired metrics was not visible. — [Talos/Coin Metrics notice](https://www.talos.com/insights/updates-to-coin-metrics-community-data)
  - Community API limit: 10 requests per 6 seconds, no support. — [CM community docs](https://docs.coinmetrics.io/packages/coin-metrics-community-data)

### Inferences
**Recipe from the frozen columns** (all to be lagged one day, as the core does):

| Metric | Formula from the frozen columns |
|---|---|
| Realized cap | RC = CapMrktCurUSD / CapMVRVCur |
| Realized price | RP = RC / SplyCur |
| NUPL | 1 − 1/MVRV |
| MVRV-Z | (CapMrktCurUSD − RC) / σ(CapMrktCurUSD), with σ from an expanding or fixed trailing window; never the full sample |
| Puell (issuance) | IssTotUSD / SMA365(IssTotUSD) |
| Puell (revenue) | (IssTotUSD + FeeTotNtv·PriceUSD) / its SMA365 |
| Thermocap | cumulative sum of miner revenue USD |
| Thermocap multiple | CapMrktCurUSD / Thermocap |
| Hash ribbons | SMA30 / SMA60 of HashRate |
| S2F | SplyCur / (365·SMA(IssTotNtv)) |
| Exchange net flow | FlowInExNtv − FlowOutExNtv |
| Exchange-supply share | SplyExNtv / SplyCur |
| Fee share of miner revenue | FeeTotNtv·PriceUSD / miner revenue USD |
| "Market NVT" proxy | CapMrktCurUSD / volume_reported_spot_usd_1d (a different concept, exchange volume) |

**Redundancies, worked out before any return test** (pruning hypothesis H9 checks them):
- **NUPL** is a monotone transform of MVRV, so any NUPL threshold rule is an MVRV threshold rule. This is an identity.
- **Puell (issuance)** = IssTotNtv·P / SMA365(IssTotNtv·P). Between halvings IssTotNtv is roughly constant, so Puell is close to P / SMA365(P). That is a 365-day "Mayer-type" price ratio plus a step at each halving.
- **S2F** is almost a deterministic function of time and the issuance schedule (SplyExpFut10yr is in the file).
- **CryptoQuant-style "valuation momentum"** (P&L index minus its 365-day MA; the MVRV-30 against MVRV-365 "death cross") is mostly price momentum. V7 already carries mvrv_30 and price trend features.
- Conclusion: the columns that add information beyond price are realized cap (cost basis), activity counts, exchange flows and hashrate. Of these, only realized cap is both PIT-clean and slow.
- The CM flow columns (FlowIn/Out, SplyEx) are probably not point-in-time, because tagging changes are re-based into history. That is inferred from CM's own methodology notes and has not been measured for this file. The core's ex_flow feature inherits that risk.
- Forward data after 2026-05-23 exists only through the user's PC (the live CM API). Some community metrics may have been retired in late 2025, so each of the 7 columns needs a forward availability check.

### Gaps
- Could not confirm which community metrics were retired in late 2025, or whether FlowInExNtv, FlowOutExNtv and SplyExNtv are still free.
- Could not confirm whether CM's CapMVRVCur history is ever revised. It should not be, since it is UTXO-based, but this was not verified.
- Could not verify whether CM's free MVRV matches Glassnode's at extremes. The earlier note planned a check against BGeometrics or blockchain.com.

## Q3. What do the critiques say (realized-cap issues, overfitting of cycle tops, S2F failure)?

### Takeaway
- **Look-ahead.** Realized cap at date t is computed from data available at t, so it has no inherent look-ahead. The look-ahead comes from how practitioners normalize and set thresholds: full-sample σ in MVRV-Z, thresholds fitted to known tops, and window lengths changed after a miss.
- **Diminishing peaks.** Cycle-top levels shrank every cycle: MVRV 8.07 → 6.00 → 4.81 → 3.98 → 2.78. In 2024–25 the classic "sell" levels never fired.
- **S2F.** Stock-to-flow is circular, fails out of sample, and missed the 2021 forecast by a wide margin.
- **Measurement.** Lost coins and self-transfers distort realized cap, and off-chain volume breaks NVT.

### Cited Findings
**Diminishing peaks and failed top thresholds**
- Glassnode lists successive MVRV highs of 8.07 (2011), 6.00 (2014), 4.81 (2018), 3.98 (2021) and 2.78 (2024). — [Glassnode Week On-chain 02-2025](https://research.glassnode.com/the-week-onchain-week-02-2025/) (search summary)
- CryptoQuant puts MVRV at 2.86 and 2.29 at the last two cycle tops, and counts 6 Oct 2025 as a top. It warns that "a one-year high in MVRV is momentum, not a top". — [CryptoQuant blog: How to Spot Bitcoin Cycle Tops with MVRV](https://cryptoquant.com/blog/6b0039fe25900016f06619e9-How-to-Spot-Bitcoin-Cycle-Tops-with-MVRV)
  - Of 253 divergence days CryptoQuant studied, 102 fell in 2025, and none was followed by a higher price a year later. That is in-sample vendor research.
- Amberdata gives a 2025 MVRV peak of 2.524, "well below the 3.5+ threshold" of earlier tops. — [Amberdata blog](https://blog.amberdata.io/onchain-valuation-what-bitcoins-realized-price-says-about-2026)
  - Our CM file agrees: the 2025 calendar-year maximum is 2.52 and the 2024 maximum is 2.78 (file check).
- A secondary source says MVRV-Z exceeded +7 at the 2017 and 2021 peaks but never exceeded +1.23 in 2025. — search summary of [Bitcoin Magazine Pro research](https://www.bitcoinmagazinepro.com/bitcoin-research/mapping-bitcoins-bull-cycle-potential/) and others; the exact source of the +1.23 figure is unverified.
- Bitcoin Magazine Pro moved to a 2-year rolling MVRV-Z because "the all-history version can be distorted by early, extremely volatile years". — [Bitcoin Magazine](https://bitcoinmagazine.com/markets/how-the-updated-mvrv-z-score-improves-bitcoin-price-predictions)
  - Glassnode then showed that a 1-year window catches highs the 2-year window misses. — [Glassnode 02-2025](https://research.glassnode.com/the-week-onchain-week-02-2025/)
  - Each window change is a post-hoc fix after a miss.

**Realized-cap measurement problems**
- Coin Metrics cannot separate lost coins from long-term storage in realized cap. — [Coin Metrics](https://coinmetrics.io/?p=884)
- A "breakeven" MVRV of 1.0 can hide a large share of active coins held at a loss, because the profit on lost supply offsets them. — [Glassnode Cointime MVRV decomposition](https://studio.glassnode.com/charts/cointime-mvrv-mvrv-decomposition?a=BTC) (search summary)
- Moving coins between one's own wallets reprices them, inflating realized cap without any real exchange. — [spark.money glossary](https://www.spark.money/glossary/realized-cap)

**Stock-to-flow**
- Circularity: regressing market cap on S2F effectively regresses stock on itself (Blow and Wall). The S2FX "fair value" of about $288k compares with the actual Nov 2021 peak of about $69k. — [spark.money S2F post-mortem](https://www.spark.money/research/bitcoin-stock-to-flow-model-post-mortem)
- Model residuals are autocorrelated, which "invalidates the Stock-to-Flow model as it is currently specified". — [Amdax (Medium)](https://medium.com/amdax-asset-management/stock-to-flow-a-philosophy-not-a-model-7d22c2eb7fd0)
- Vitalik Buterin: the model gives a "false sense of certainty". — [The Block](https://www.theblock.co/post/153224)
- Austrian-school critique: the model ignores demand. — [Mises Wire](https://mises.org/mises-wire/critique-bitcoin-stock-flow-model)
- Shelton (2024): S2F and Metcalfe explain returns in sample but have "limited to no ability to predict" them out of sample. — [MDPI](https://www.mdpi.com/1911-8074/17/10/443) (in the earlier note); [arXiv survey 2606.00071](https://arxiv.org/html/2606.00071)
- Grade [N] for S2F.

**Other metrics**
- NVT: off-chain volume and internal exchange moves make it drift. One script author says the data feed "stopped being usable from 2024". — [TradingView NVT/RVT](https://cn.tradingview.com/support/solutions/43000796659/)
  - Checkmate's proposed fix is the RVT ratio, which uses realized cap instead of market cap. It is an argument, not a test. — [Checkmate (Medium)](https://medium.com/@_Checkmatey_/the-bitcoin-rvt-ratio-a-high-conviction-macro-indicator-615b68715b77)
- Puell: halvings halve the metric mechanically, and its 0.5 / 4.0 thresholds rest on a few cycles. — [Glassnode docs](https://docs.glassnode.com/guides-and-tutorials/metric-guides/coin-issuance/puell-multiple)
- Hash ribbons:
  - The creator's backtests "are generally prepared with the benefit of hindsight". — [Capriole (Medium)](https://medium.com/capriole/hash-ribbons-bitcoin-bottoms-60da13095836)
  - An independent newsletter calls it a rare event (about twice a year) that "doesn't consistently yield the highest returns". — [Ecoinometrics](https://ecoinometrics.substack.com/p/bitcoins-hash-ribbon-buy-signal-how) (paywalled, summary only)
- Exchange reserves lost their old meaning as coins moved into ETF custody. That was in the earlier note (CoinDesk, July 2026).

### Inferences
- **Our data reproduces the top-threshold failure without using outcomes.** MVRV's expanding top-5% percentile, computed without look-ahead, fired in 2013, 2017 and early 2021, and never in 2024–2025.
  - A fixed-threshold or fixed-percentile "top warning" would have been silent through the whole ETF-era cycle.
  - Any adaptive fix (rolling windows, detrended peaks) is a choice made after seeing the miss. It must be pre-registered as one specification and counted as a trial.
- **Three distinct sources of look-ahead** need separate guards in research code:
  1. Normalization: full-sample σ or percentiles.
  2. Thresholds: chosen from known tops.
  3. Vendor revisions: entity-tagged flows.
  The core's own features avoid (1) and (2), since they are raw log levels and changes fed to a quarterly-refit model. They may be exposed to (3) through ex_flow.
- **Why peaks diminish, structurally:** realized cap grows with every cycle's turnover, volatility has fallen (the reason given for rolling σ), and part of the supply sits in ETFs and custodians. Each of these weakens the old thresholds.

### Gaps
- No source quantifies how much published MVRV-Z backtests change between full-sample and expanding σ. Hypothesis H8 does this.
- The original MVRV paper (Mahmudov and Puell, 2018) and the original SOPR author attribution could not be verified in this session.

## Q4. How do practitioners (Glassnode, CryptoQuant, Checkonchain, Look Into Bitcoin, Capriole) combine on-chain data into risk frameworks?

### Takeaway
The practitioner frameworks converge on the same design: a slow valuation or cost-basis level, crossed with a trend or momentum confirmation, read as risk bands rather than as point forecasts.
- Glassnode: MVRV × Mayer multiple drawdown-risk bands, and the STH cost basis as the bull/bear line.
- CryptoQuant: a P&L index (MVRV + NUPL + SOPR) and its deviation from a 365-day MA.
- Checkonchain: the STH cost basis plus True Market Mean.
- Look Into Bitcoin: MVRV quantile bands to scale buying.
- Capriole: hash ribbons plus a price-momentum filter.
None publishes out-of-sample hit rates. The structure is close to what V7 already is: trend plus a value percentile.

### Cited Findings
- **Glassnode, "Assessing Risk in a Bitcoin Bull".** It defines risk as a major drawdown, and combines MVRV with the Mayer multiple (price divided by the 200-day SMA). — [Glassnode](https://research.glassnode.com/assessing-risk-in-a-bitcoin-bull/) (search summary)
  - Top band: MVRV > 1, Mayer > 1, and Mayer more than 2σ above its cumulative mean.
  - "High Risk": price above both models, Mayer below that 2σ line.
  - "Low Risk": price above the realized price but below the 200-day MA.
  - A reproduction adds an "Extreme Low Risk" band (MVRV < 1 and Mayer < 1). Whether this band is in the original is unverified. — [AICoin reproduction](https://www.aicoin.com/en/article/389650)
  - Mayer's own fixed levels are 2.4 (overbought) and 0.8 (oversold). — [Glassnode docs: Navigating Market Tops and Bottoms](https://docs.glassnode.com/guides-and-tutorials/basic-tutorials/1-navigating-market-tops-and-bottoms)
  - No backtested hit rates are given. Grade [P].
- **Glassnode and Checkonchain, STH cost basis.** Short-term holders are coins that moved within 155 days, and the STH cost basis is their average acquisition price. Price above it marks a bull regime, where it acts as support; price below marks a bear regime, where it acts as resistance. — [CoinEx explainer](https://www.coinex.com/en/academy/detail/7376-what-is-shortterm-holder-cost-basis-a-key-onchain-level-for-reading-bitcoin-market-stress); [Checkonchain newsletter](https://newsletter.checkonchain.com/p/looking-down) (search summary)
  - Checkonchain's zone boundaries were once σ-bands of STH-MVRV. It later changed approach because the STH cost basis "is derived from a changing input". — [Checkonchain](https://newsletter.checkonchain.com/p/our-first-top-heavy-signal-flashes?open=false) (search summary, truncated)
- **Ark + Glassnode, Cointime.** True Market Mean is the cost basis of actively traded coins. The AVIV ratio (active market cap divided by investor cap) has a long-run mean and median near 1.0. — [Glassnode TMM chart](https://studio.glassnode.com/charts/cointime-pricing-truemeanprice?a=BTC); [CryptoSlate](https://cryptoslate.com/realized-price-vs-true-market-mean-understanding-bitcoins-key-cost-basis-indicators/)
- **CryptoQuant.**
  - The P&L Index combines MVRV, NUPL and LTH/STH SOPR into a single valuation reading.
  - The Bull-Bear Market Cycle Indicator is the P&L Index minus its 365-day MA. Above 0 is "bull"; below 0 and below its own 365-day MA is "bear". — [CryptoQuant docs: Bull-Bear Indicator](https://docs.cryptoquant.com/v2/community/bitcoin-bull-bear-indicator); [CryptoQuant chart](https://cryptoquant.com/asset/btc/chart/market-indicator/bull-bear-market-cycle-indicator)
  - Exact weights are not published.
  - In February 2026 it read below −0.9, its lowest since the FTX bottom. — [Cryptonomist](https://en.cryptonomist.ch/2026/02/17/bitcoin-bull-bear-market-cycle-at-a-low/)
- **SOPR in practice.** aSOPR or STH-SOPR "resetting" to 1 and holding above it is read as bull confirmation. — [Glassnode docs](https://docs.glassnode.com/guides-and-tutorials/metric-guides/sopr/sopr-spent-output-profit-ratio)
  - Vendors disagree in real time. In 2026 one CryptoQuant note said confirmation was "still missing" while others read a recovery. — [CryptoQuant quicktake](https://cryptoquant.com/insights/quicktake/697b99429a2bb639680e0391-Late-Bull-Early-Bear-or-Just-a-Reset-aSOPR-Holds-the-Clue); [Cointelegraph](https://cointelegraph.com/news/bitcoin-sopr-metric-sees-longest-profit-run-of-2026-as-new-analysis-challenges-bear-market)
- **Realized price as the deep-value zone.**
  - Time spent below realized price ranged from 7 days (March 2020) to 301 days (2015). — [Glassnode Week On-chain 29-2022](https://insights.glassnode.com/the-week-onchain-week-29-2022)
  - Bottom closes were about 45% (2015), 31% (2018) and 22% (2022) below realized price, per Explore21 data via a secondary source. — [Webull/24-7 Wall St.](https://www.webull.com/news/16042366181213184)
  - In the 2026 bear market, BTC reportedly never closed a day below its realized price. — [Cryptonews](https://cryptonews.com/news/realized-price-bitcoin-bear-market/?.tsrc=rss)
  - Our CM file agrees: the 2026 MVRV minimum stayed above 1 through 2026-05-23 (file check: no MVRV < 1 episode after January 2023).
- **Valuation-scaled accumulation (Look Into Bitcoin, formerly Bitcoin Magazine Pro).**
  - MVRV quantile bands: no buying in the top 30%, more aggressive buying in the bottom 15%. It reports 5.71× blind DCA since 2014, and a win against blind DCA from a random start date 88% of the time. — [Look Into Bitcoin](https://www.lookintobitcoin.com/bitcoin-research/the-simple-bitcoin-strategy-that-beats-blind-dca/)
  - A revised version including fees and taxes shows 1.95× blind DCA in USD, 57.9% more BTC and about 13% less drawdown. The author notes that backtests are easy to overfit. — same source family (search summary)
  - A vendor "dynamic DCA" claims 30.7% more BTC across 12,000+ backtests, optimized with hindsight. — [Netizen whitepaper](https://netizencapital.substack.com/p/netizen-dynamic-dca-whitepaper)
  - Grade [P], vendor in-sample.
- **Capriole.** Hash ribbons plus a 10/20-day price SMA filter that is said to "eliminate the majority of draw downs". These are the creator's claims. — [Capriole (Medium)](https://medium.com/capriole/hash-ribbons-bitcoin-bottoms-60da13095836)
- **LTH behaviour.** "Peak HODL", the point when LTH supply stops growing, precedes LTH spending into rallies, and LTHs capture about 10% more supply each cycle. This is descriptive. — [Glassnode: Bitcoin's On-chain Market Cycles](https://insights.glassnode.com/bitcoin-onchain-market-cycles); [Glassnode: Following the Smart Money](https://insights.glassnode.com/follow-the-smart-money)

### Inferences
- **What these frameworks add over V7.** They are mostly level × trend combinations, which V7 already implements as its trend basket plus value percentile (MVRV, or the Mayer ratio as fallback). What they add is:
  - cohort cost bases (STH/LTH, True Market Mean), which need UTXO-age data not in our file;
  - framing the output as drawdown-risk bands, i.e. tails, not as a mean forecast.
- **Practical takeaway.** The usable "new" part is the framing: predict the probability of a large drawdown, or the volatility, and size from that, instead of trying to predict the next move. That is the one direction-domain use the bot has not yet tested. The earlier data-sources report said a pre-registered tail test is "the only thing not yet tried".
- **Vendors disagree.** Different vendors read the same metric differently in real time (SOPR in 2026), and window choices change after misses. So a framework's historical charts overstate how usable it is live.

### Gaps
- Glassnode's risk-band article did not show a hit-rate table, and the original page could not be read.
- CryptoQuant's P&L index weights are unpublished.
- Checkonchain's current zone method is unknown (the page was truncated).

## Q5. The core already uses MVRV. What different, untested use could add value, and what would it require (85 / 250 / 1,000 USD, spot CEX.IO, shadow first)?

### Takeaway
Four uses are materially different from the core's current one (MVRV as one input to a quarterly direction model) and have not been tested here:
1. **Tail and drawdown probability:** a warning, plus a coarse de-risk only if the warning itself passes.
2. **On-chain activity and flows as add-ons to the HAR volatility model** that already works (mag_1d).
3. **Valuation-weighted deployment of new deposits,** where deposits are the biggest lever.
4. **Gating the sleeves (harvest, volatility) by a slow valuation state.**

Cohort metrics (STH/LTH, SOPR, Cointime) need data the bot does not have, so they are forward-only. Expect small effects and very low power at cycle scale: about 4–5 events per tail.

### Cited Findings
- **Already tried and failed** as direction or filter uses (do not redo): a classic MVRV rule, MVRV 0.8/3, hash ribbons as a V7 filter, "BTC except during miner capitulation", and O1b (half exposure when the on-chain model is negative). — `BTC_Bot_Live/app/tools.py` ROUND12/13; `BTC_Bot_Live/app/lablive.py`
  - The data-sources report recommended freezing new direction searches on MVRV/NUPL thresholds, S2F, hash ribbons and halving. — `reports/נתונים ומקורות לבוט ביטקוין.md`, row 1 of the recommendations table
- The same report notes that the bot's tests targeted mean returns, while the best-supported literature signal is about tails. It calls a single pre-registered tail test the one untried thing in the direction domain. — `reports/נתונים ומקורות לבוט ביטקוין.md`
- Volatility is predictable here: HAR mag_1d passed the vault at 67.1% against a 53.3% base rate, t = 5.59 (same report). Volatility add-ons from on-chain data have [P] support (the earlier note: transaction count in HAR; net inflow predicting lower volatility).
- Glassnode explicitly frames MVRV × Mayer as drawdown risk. — [Glassnode](https://research.glassnode.com/assessing-risk-in-a-bitcoin-bull/)
- Valuation-weighted accumulation beats blind DCA in vendor backtests, with the edge shrinking once costs are included (1.95× vs 5.71×). — [Look Into Bitcoin](https://www.lookintobitcoin.com/bitcoin-research/the-simple-bitcoin-strategy-that-beats-blind-dca/)
- Cycle-valuation signals map to the "value" factor (long-horizon reversal) in Cong, Karolyi, Tang and Zhao's crypto factor model (in the earlier note).

### Inferences
- **Granularity at 85 USD.**
  - The minimum order of 0.00026 BTC (about 13–25 USD) is about 15–30% of an 85 USD account. So any on-chain overlay has to be coarse (0 / 50 / 100% steps). A continuous sizing scalar would be quantized away.
  - At 250 USD a step is about 5–10%. At 1,000 USD it is about 1.5–2.5%, and smooth scaling becomes possible.
  - With 0% fees, trading cost is not the constraint; granularity and statistical power are.
- **Trade frequency and governance fit.** On-chain metrics update daily and move slowly, so an overlay would change the target only a few times a year. That fits the 24-hour wait rule and shadow-first.
  - The forward evaluation will take years for cycle-scale ideas. Volatility add-ons can be judged in months, because the effective sample is daily.
- **Requirements by idea:**
  - Tail warning, volatility add-ons and sleeve gating: data here, spot CEX.IO, nothing new.
  - Deposit deployment: the owner's deposits.
  - Cohort metrics: a vendor subscription (not justified at 85 USD; the earlier report found even a 29 USD/month data plan costs about 6× the account per year) or a self-built UTXO indexer, which is too heavy for a 4 GB PC.
  - Forward CM data: the user's PC.
- **Priority by expected value per trial:**
  1. HAR add-ons (H3): daily sample, an existing working model, a cheap test.
  2. Tail-probability prediction (H1): new framing, low power.
  3. Deposit deployment (H5): a direct money lever, but vendor-only evidence.
  4. Sleeve gating (H6).
  5. Floor at realized price (H7): very low power.
  Also run the audit and pruning items H8 and H9 to stop wasted trials.

### Gaps
- No public evidence on valuation-conditioned sleeve performance (range-harvest, volatility). H6 rests on inference only.
- No source gives the size of tail-prediction skill (Brier or AUC) for MVRV-type metrics, so a minimum detectable effect cannot be set from the literature. It has to be set in the PREREG from power calculations on about 15 years of data.

## Candidate hypotheses

Benchmarks follow the charter:
- profit: V7ns and hold;
- prediction: base rate;
- risk: MaxDD and CVaR, at a CAGR of at least V7ns minus 1 point.

"Data here" means `frozen/cm_btc.csv` (to 2026-05-23) plus Bitstamp minutes and days in `data/hist/btc.sqlite`. All tests are walk-forward with expanding windows. Every normalization (σ, percentiles) is expanding or a fixed trailing window. On-chain values are lagged one day. Effective N is reported, and Holm correction is applied across the whole family.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| onchain_valuation-H1 | Valuation as a tail-risk predictor, not a direction signal. An adaptive MVRV-Z (one pre-fixed spec, e.g. 2-year trailing σ) plus realized-price distance predicts P(peak-to-trough drawdown ≥ 30% within the next 90 days) and forward 30-day CVaR5 better than the base rate and better than a price-only model. | Glassnode MVRV×Mayer risk bands; Grobys et al. 2026; earlier data-sources report ("tail test untried") | [P] | none (spot-cexio) | yes | **Data:** CM MVRV + Bitstamp daily, 2012 to 2026-05. **Metric:** Brier skill score and AUC of a walk-forward logistic (refit quarterly). **Benchmarks:** (a) base rate; (b) the same logistic on price-only Mayer and drawdown-from-ATH. **Pass:** BSS > 0 against both; block bootstrap (90-day blocks) p < 0.05 after Holm; report effective N (non-overlapping 90-day windows ≈ 55). |
| onchain_valuation-H2 | Action layer, run only if H1 passes: coarse core de-risk (V7ns target × 0.5) while H1's tail probability is above a pre-fixed cutoff. | H1; Glassnode; O1b history as a warning ([N] for the model-sign version) | [?] | none; shadow first | yes (gated on H1) | **Data:** V7ns replay 2014 to 2026-05. **Metric:** MaxDD, CVaR5 (daily), CAGR. **Benchmark:** V7ns. **Pass:** MaxDD and CVaR both better, CAGR ≥ V7ns − 1 point, bootstrap probability of beating V7ns on CVaR ≥ 0.9, and no single year accounting for > 50% of the gain. |
| onchain_valuation-H3 | On-chain activity and flows as add-ons to the bot's HAR volatility model: Δ30d log TxTfrCnt, 7-day exchange net inflow / supply, AdrActCnt deviation, Δ30d hashrate. | Transaction-count HAR study and arXiv 2411.06327 (earlier note); Coimbra dissertation | [P] | none | yes | **Data:** Bitstamp minutes (RV) + CM, 2016 to 2026-05. **Metric:** out-of-sample QLIKE at 1 and 7 days. **Benchmark:** the current HAR mag_1d / 7-day spec. **Pass:** Diebold-Mariano p < 0.05 (Holm over 4 add-ons × 2 horizons), the sign holds in 2022 to 2026-05, and the gain survives a check that drops the flow columns (because of PIT risk). |
| onchain_valuation-H4 | Miner capitulation (hash ribbons 30/60 cross-down) as a volatility or tail marker, not a buy signal. | Capriole; Fantazzini and Kolodin 2020 (price→hashrate); Kristoufek 2020 | [?] | none | yes | **Data:** CM HashRate + Bitstamp RV. **Metric:** mean HAR residual (log RV) over the next 30 days in capitulation vs not, and P(30-day drawdown ≥ 20%). **Benchmark:** HAR alone; base rate. **Pass:** residual > 0, block bootstrap p < 0.05 after Holm. Expected to be weak, since hashrate lags price. |
| onchain_valuation-H5 | Valuation-weighted deployment of new deposits. Stage new cash into the core by MVRV expanding-percentile weight (e.g. 0× in the top 30%, 2× in the bottom 15%, otherwise 1×), compared with immediate deployment and blind DCA. | Look Into Bitcoin (1.95× after costs; 5.71× before); Netizen (vendor) | [P] | deposits | yes (simulation) | **Data:** CM MVRV + Bitstamp daily 2014 to 2026-05, monthly deposits of a fixed size, start dates every month. **Metric:** BTC per USD and terminal USD at 2 and 4 years; MaxDD of account. **Benchmarks:** immediate deployment into V7ns, and blind DCA. **Pass:** ≥ 10% more terminal USD than immediate V7ns deployment in ≥ 70% of start dates, with a block-bootstrap CI excluding 0. Percentiles must be expanding. Report what happens when the top-30% zone never ends (the 2024–25 case). |
| onchain_valuation-H6 | Gate the range-harvest and volatility sleeves by a slow valuation state (off when MVRV < 1 or the realized-price gap is shrinking fast; or on only in a mid-valuation band). | Inference from practitioner frameworks; no direct source | [?] | none | yes | **Data:** lab sleeve replays on Bitstamp minutes, 2016 to 2026-05. **Metric:** per-trade net return by pre-fixed valuation bucket; sleeve Sharpe, gated vs ungated. **Benchmark:** the ungated sleeve. **Pass:** bucket difference t ≥ 2.4 (the bot's promotion bar), gated sleeve Sharpe up, total-system CAGR not lower by > 1 point. Charter caution: regime switches failed before, so only one spec. |
| onchain_valuation-H7 | Realized-price floor: hold a minimum core exposure (e.g. 25%) while MVRV < 1, instead of the trend core's possible 0%. | Glassnode (7–301 days below RP); Explore21 depth data (secondary); our count of about 5 episodes | [P] | none; shadow first | yes (very low power) | **Data:** V7ns replay 2012 to 2026-05. **Metric:** CAGR, MaxDD, CVaR. **Benchmark:** V7ns. **Pass:** CAGR ≥ V7ns + 1 point with MaxDD not worse. Report per episode (about 5); no promotion on history alone, forward only. |
| onchain_valuation-H8 | Audit: published MVRV-Z/NUPL cycle rules depend on full-sample σ and hindsight thresholds. With expanding σ and thresholds fixed on 2012–2017 data only, they do not beat hold or V7ns in 2018 to 2026-05. | Grobys et al. 2026; window changes by BMPro and Glassnode | [P] (in-sample published) | none | yes | **Data:** CM 2012 to 2026-05. **Metric:** CAGR, Sharpe, MaxDD of the replicated rule, (a) as published (full σ) vs (b) expanding σ with pre-2018 thresholds. **Benchmarks:** hold, V7ns. **Pass (for "the rule is real"):** (b) beats hold Sharpe by ≥ 0.2 with bootstrap p < 0.1. Expected to fail. Reports the size of the look-ahead gap. |
| onchain_valuation-H9 | Pruning: NUPL ≡ f(MVRV); Puell (issuance) ≈ P/SMA365(P) outside post-halving years; valuation momentum ≈ price momentum; S2F ≈ deterministic schedule. These add no information and should leave the candidate pool. | Glassnode Puell docs; CryptoQuant bull-bear definition; identities | [E] (NUPL identity) / [?] (others) | none | yes | **Data:** CM. **Metric:** Spearman ρ, outside halving windows, between log Puell and log(P/SMA365); between CryptoQuant-style valuation momentum and the V7 trend features; between S2F and time. **Pass ("redundant"):** ρ ≥ 0.9; then drop from all future families (saves trials). Outcome-free, so it does not touch the vault. |
| onchain_valuation-H10 | CM exchange-flow history (FlowInExNtv, FlowOutExNtv, SplyExNtv) is revised after first publication, so the core's ex_flow feature has look-ahead. | CM deposits docs (PIT variants exist); CM release note (methodology re-base); Glassnode/CryptoQuant on entity revisions | [P] | forward-data | no | **Data:** daily PIT snapshots from the live CM API on the user's PC, compared with later pulls of the same dates and with the frozen file. **Metric:** share of days with a relative change above 1%, and the change in the 7-day net-flow feature. **Pass ("revised"):** > 5% of days change by > 1%. If so, retrain or drop ex_flow (core change, owner approval). |
| onchain_valuation-H11 | UTXO-age cohort metrics (STH cost basis, STH-SOPR, LTH spending / sell-side risk, True Market Mean) as tail or regime warnings that add to H1. | Glassnode Week On-chain; Checkonchain; Ark+Glassnode Cointime; CryptoQuant P&L | [P] (practitioner, no hit rates) | forward-data (vendor feed or self-built indexer) | no | **Data:** forward PIT recording of a free source, if one exists, else none. **Metric:** same as H1 (BSS against the H1 model). **Pass:** BSS > 0 against H1 on ≥ 2 years of forward data. Until then weight 0, display only. |
| onchain_valuation-H12 | Free proxy for the STH cost basis: the 155-day volume-weighted average price from Bitstamp. Is "price above proxy" different from V7's existing trend state? | Glassnode 155-day STH definition; Checkonchain usage | [?] | none | yes | **Data:** Bitstamp minutes and days. **Metric:** agreement rate and ρ between the "price > VWAP155" state and V7's trend sign / trend_100–200 features. **Pass ("new information"):** agreement < 80%. Otherwise drop as redundant. No return test unless it passes. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| onchain_valuation-R1 | Keep on-chain valuation out of new direction searches. Reaffirm the freeze on MVRV/NUPL/Puell/S2F/hash-ribbon thresholds as buy/sell rules. New evidence: about 3 trades per published rule; MVRV peaks of 8.07→2.78; our expanding top-5% never fired after March 2021. Only tail, volatility and sizing uses (H1–H7) may be opened. | research process | Grobys et al. 2026; Glassnode 02-2025; CryptoQuant; file check |
| onchain_valuation-R2 | Rule-enforcement bot (V0.11): a research-code linter that rejects full-sample normalization in any feature (`.std()`, `.rank(pct=True)` or `quantile()` over a whole series without expanding or rolling), any threshold that is not stated in the PREREG, and any on-chain feature not lagged at least one day. It runs before every research commit. | rule enforcement / research hygiene | Q3 inferences; MVRV-Z window critiques (TradingView, spark.money, BMPro, Glassnode) |
| onchain_valuation-R3 | Power guard in the PREREG bot: every cycle-scale test (≥ 90 days) must declare its effective independent N (non-overlapping windows; number of episodes). Below 30 independent windows, the result can only feed a forward shadow, never promotion. | rule enforcement / statistics | file check (about 5 MVRV < 1 episodes, 4 top episodes) |
| onchain_valuation-R4 | Feed resilience: check on the user's PC which of the 7 CM columns the core reads are still served by the community API after the late-2025 retirement notice. Add a stale-data alarm, keep reduced mode, and keep the independent MVRV check (BGeometrics or blockchain.com) from the earlier plan. | data / self-repair | Talos/Coin Metrics notice; gap_core_risk_shape_gate.md §6 |
| onchain_valuation-R5 | Point-in-time recorder for on-chain inputs: store each daily CM value with a first_seen_at stamp, so that flow revisions (H10) can be measured and future research uses first-seen values only. | data / PIT | CM deposits docs; CM release note; Glassnode PIT docs (earlier note) |
| onchain_valuation-R6 | Drift monitor: a monthly check of each on-chain feature's distribution against its training window, flagging ETF-era structural breaks (exchange reserves lost their old meaning; MVRV peaks shrinking). Flags go to the owner; no automatic model change. | monitoring / self-repair | CoinDesk July 2026 (earlier note); Glassnode/CryptoQuant MVRV peaks |
| onchain_valuation-R7 | Owner-facing risk band on the control page: valuation (MVRV, realized-price distance) × trend (Mayer or V7 trend) in 4 bands, like Glassnode's. Display only, weight 0 in the money path until H1/H2 pass. It gives the owner context for 24-hour-wait decisions. | UX / safety | Glassnode "Assessing Risk in a Bitcoin Bull" |
| onchain_valuation-R8 | Do not buy on-chain vendor data at 85 or 250 USD. Reconsider cohort metrics (H11) only above about 1,000 USD and only after a free proxy (H12) or H1 shows value. A self-built UTXO-age indexer is too heavy for the 4 GB PC; if ever needed, run it as a cloud batch job on public blockchain datasets. | cost / architecture | earlier data-sources report (vendor cost vs account; AWS public blockchain data) |
| onchain_valuation-R9 | Size any on-chain overlay to the order-size grid: at 85 USD use 0/50/100% steps only (minimum order 0.00026 BTC ≈ 15–30% of the account). Re-express overlays as continuous scalars only from about 1,000 USD. | execution / sizing | charter §4 (minimum order); Q5 inferences |
| onchain_valuation-R10 | Library entries (originals, attribution as found): realized cap (Coin Metrics, 2018); MVRV (Mahmudov and Puell, 2018; unverified here); Puell multiple (D. Puell, March 2019); NVT Signal (Kalichkin, February 2018); HODL waves (Bansal/Unchained, April 2018); realized-cap HODL waves (typerbole); hash ribbons (C. Edwards/Capriole); Cointime (Ark + Glassnode); RVT (Checkmate); S2F critiques (Blow and Wall; Amdax; Buterin); price→hashrate causality (Fantazzini and Kolodin 2020; Kristoufek 2020). | knowledge library | sources cited above |

## Verification addendum (2026-12-16)

Method of this pass. Sources were read through the open scholarly APIs (OpenAlex abstracts, the arXiv API and arXiv PDFs), RePEc/IDEAS pages, MDPI article pages, raw GitHub files and this repo's frozen data. insights.glassnode.com now answers but redirects every page to research.glassnode.com, and docs.coinmetrics.io redirects to kb.talostrading.com; both targets are blocked, so **no Glassnode or Coin Metrics documentation page could be read** in this pass either. SSRN and Springer pages returned bot challenges. Every "not found" below means the primary source could not be opened, not that the claim is false. The file computations are outcome-free (predictor side only: MVRV levels, episode counts, metadata), so the vault is untouched.

| claim (as written above) | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Grobys, Näsman, Sandretto (RIBAF 89, 2026): MVRV-Z Sharpe 1.28 vs 0.45 buy-and-hold; beats random-entry Monte Carlo; three cycles | confirmed (abstract) | Abstract: three on-chain measures, three major cycles; "the Sharpe ratio increases from 0.45 for the buy-and-hold benchmark to 1.28 when using the MVRV Z-score". Sample dates, "three trades per specification" and the 0.67/0.73 thresholds are not in the abstract; full text is paywalled. Those three details stay unverified. | https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html ; https://doi.org/10.1016/j.ribaf.2026.103486 |
| Sanhueza thesis: 67 in-sample, 29 out-of-sample, 4 beat the random walk; it is the thesis version of the "141 predictors" paper | partly confirmed | The paper exists: Sanhueza, Hardy, Magner, "A Comprehensive Look at Bitcoin Return Predictability", SSRN 5660581 (2025); the thesis author is its first author, so the link is now supported by authorship. The counts (141/67/29/4) could not be read (no abstract in OpenAlex; SSRN blocked). | https://doi.org/10.2139/ssrn.5660581 |
| Guidolin and Ionta (JIFMIM 2026): better in-sample power; out-of-sample result not visible | corrected | Abstract: three weekly factor-mimicking portfolios (active users, hashrate, Google-search sentiment); "using an out-of-sample forecasting framework, we find that all three predictors show strong performance across 40 cryptocurrencies"; certainty-equivalent returns "often well above the risk-free rate". It is a cross-sectional (40 coins) result, not a BTC timing test. | https://doi.org/10.1016/j.intfin.2026.102285 |
| Dubey and Enke (MLWA 2025): CNN-LSTM long-short, 1682.7% a year, Sharpe 6.47 | confirmed | Abstract: Boruta + CNN-LSTM, next-day direction accuracy 82.03%; long-short annualized return 1682.7%, Sharpe 6.47. Grade [?] stands (leakage red flag). | https://doi.org/10.1016/j.mlwa.2025.100674 |
| arXiv 2606.00071: on-chain predictors "repeatedly failed standalone out-of-sample tests" | confirmed | Text: "Individual structural and on-chain predictors have repeatedly failed standalone out-of-sample tests, yet Shelton [2024] reports that a blended tactical allocation ... generates positive out-of-sample returns." Abstract: "no peer-reviewed study has shown robust superiority over the naive baseline across multiple market regimes" at 1-6 month horizons. | https://arxiv.org/abs/2606.00071 |
| Fantazzini and Kolodin (JRFM 2020): causality price→hashrate only, lags 1-6 weeks; hashrate never significant in 2016-17 | confirmed | Abstract: hashrate and cost-of-production proxies "never significant" in 01/08/2016-04/12/2017; cointegration in 11/12/2017-24/02/2020; "causality is always unidirectional going from the bitcoin price to the hashrate ... with lags ranging from one week up to six weeks". | https://www.mdpi.com/1911-8074/13/11/263 |
| Kristoufek (Energy Economics 2020): mining costs follow price; adjustment months to a year | confirmed | Abstract: price and mining costs "tend to a common long-term equilibrium. Mining costs adjust to the cryptocurrency price with the adjustment time of several months up to a year." The word "hysteresis" was not checked. | https://ideas.repec.org/a/eee/eneeco/v85y2020ics0140988319303834.html |
| Hayes (arXiv 1805.07610) supports cost as value; 2211.07035 says the cost formula cannot pin down price | confirmed | Hayes: regression and VAR show marginal cost "plays an important role in explaining bitcoin prices". Perepelitsa (2211.07035): "the exchange rate of Bitcoin cannot be determined from the market equilibrium". | https://arxiv.org/abs/1805.07610 ; https://arxiv.org/abs/2211.07035 |
| Bhambhwani, Delikouras, Korniotis (CEPR DP13724): network and computing-power factors price 18 coins; weekly factor returns 1.95% and 1.63% | partly confirmed | Abstract: prices are cointegrated with network size and computing power; an SDF with these two factors explains the cross-section "at least as well as" market, size and momentum. The 18-coin count and 1.95%/1.63% were not visible (CEPR PDF host not reachable). | https://ideas.repec.org/p/cpr/ceprdp/13724.html |
| Earlier note (used for H3): exchange net inflows predict lower daily and weekly volatility (arXiv 2411.06327) | confirmed, with a qualification | The paper's focus is intraday (1-6 hours, 2017-2023): BTC net inflows "are negatively associated with volatility across all intraday intervals". Appendix Panel D (daily and weekly, 2017-12-16 to 2023-01-20): β1 = −7.7 (t −5.76) for daily and −3.9 (t −4.21) for weekly BTC volatility; single-variable R² 0.017 and 0.061. These are in-sample regressions, not out-of-sample forecasts. | https://arxiv.org/abs/2411.06327 |
| Shelton (JRFM 2024): S2F and Metcalfe explain returns in sample, little or no out-of-sample ability | confirmed | Abstract as quoted. Text: "none of the 15 stock-to-flow, Metcalfe's Law-related, technical, or sentiment variables significantly outperform a naïve return estimation model ... out-of-sample". New: an out-of-sample *blend* of the weak univariate forecasts, June 2018-Feb 2024, base parameterization: CAGR 50.75% vs 44.44% HODL, Sharpe 1.10 vs 0.82, max drawdown 35.06% vs 72.78%, CAPM alpha 12.57% (p < 0.05). | https://www.mdpi.com/1911-8074/17/10/443 |
| Diminishing MVRV peaks 8.07 → 6.00 → 4.81 → 3.98 → 2.78 (Glassnode Week On-chain 02-2025) | not found (Glassnode); confirmed in substance by another source and by the file | Glassnode page could not be opened. Molnar (arXiv 2607.26188, Table 3) gives per-halving-epoch MVRV maxima from Coin Metrics CapMVRVCur: 5.88 → 4.72 → 3.96 → 2.74. Recomputed here from the frozen file by halving epoch: 5.88 (2013-11-18), 4.72 (2017-12-07), 3.96 (2021-02-21), 2.74 (2024-11-21), exactly matching. CM's values sit below the Glassnode figures at the early peaks (5.88 vs 6.00; 4.72 vs 4.81; CM 2011 maximum 7.74 vs 8.07), if the Glassnode figures are right. | https://arxiv.org/abs/2607.26188 ; `BTC_Bot_Live/frozen/cm_btc.csv` |
| File check: MVRV calendar maximum 2.78 in 2024 and 2.52 in 2025 | confirmed | Recomputed: 2024 max 2.78, 2025 max 2.52. Also: 2026 minimum so far 1.15 (2026-02-05), the same "minimum MVRV 1.15" Molnar reports for the current epoch. | `BTC_Bot_Live/frozen/cm_btc.csv` |
| MVRV < 1 in about 5 bear episodes: 2014-15 (310 days), 2018-19 (134), March 2020 (7), 2022-23 (214) | confirmed, with clarification | The durations above are calendar spans. Days actually below 1: 2011-12, 114 + 38; 2014-15, 304 (10 days in Oct-Nov 2014 plus 294 from 2014-12-17 to 2015-10-22); 2018-19, 134; 2020, 6; 2022-23, 179 (span 2022-06-13 to 2023-01-12). No MVRV < 1 day after 2023-01-12. | `BTC_Bot_Live/frozen/cm_btc.csv` |
| MVRV's expanding top-5% percentile fired only in 2013, 2017 and early 2021, never after March 2021 | corrected (depends on start date) | It reproduces only when the expanding window starts on 2011-01-01 (fires 2013, 2017, 2021; last 2021-03-14). Starting at the file's first MVRV value (2010-07-18) it fires once (2013-11-18). Starting 2012-01-01 or 2013-01-01 it also fires in 2020, last on 2021-04-15/16. In every variant it is silent from mid-April 2021 through 2026-05, so the conclusion stands; the start date has to be fixed in the PREREG. | `BTC_Bot_Live/frozen/cm_btc.csv` |
| MVRV-Z exceeded +7 at the 2017 and 2021 peaks, never above +1.23 in 2025 (source unverified) | corrected (not reproducible on CM data) | Computed from CM market cap and realized cap: with expanding σ (history to date), yearly maxima are 10.09 (2017), 7.15 (2021), 3.05 (2025); with a 2-year rolling σ, 6.25 / 6.19 / 2.80; with a 1-year rolling σ, 5.39 / 5.42 / 4.78; with full-sample σ, 0.42 / 1.39 / 2.36. No standard variant gives 1.23 for 2025. The same 2025 data spans Z = 2.4 to 4.8 depending only on the σ window. | `BTC_Bot_Live/frozen/cm_btc.csv` |
| Canonical top thresholds stopped firing (Q3 inference) | confirmed by an independent source | Molnar, Table 2 (HIT = firing within 60 days): MVRV > 3.7 hit Apr 2013, Dec 2013, Dec 2017, Apr 2021; fired 240 days early for Nov 2021; no fire for Oct 2025. Puell > 4.0 silent after 2017. MVRV < 1.0, Mayer < 0.8 and Puell < 0.5 all marked the Nov 2022 bottom within a week. Molnar calls the earlier records "out of sample, in real time", but MVRV was published in 2018 and Puell in 2019, so only the 2018-19 and 2022 bottoms postdate publication. | https://arxiv.org/abs/2607.26188 |
| MVRV originates with Mahmudov and Puell (2018) (unverified) | confirmed (secondary) | Molnar's bibliography: "Murad Mahmudov and David Puell. Introducing MVRV: The market-value-to-realized-value ratio, 2018." The original post itself was not opened. | https://arxiv.org/abs/2607.26188 |
| Which community metrics Coin Metrics retired in late 2025 | not found; new related evidence | The docs host redirects to a blocked host. New: Coin Metrics' own GitHub archive (`coinmetrics/data`; README: "produced using free Community tier", "updated daily") ends on 2026-05-24 in every file checked (btc, eth, usdt, sol), and the last row holds only ReferenceRate values. The frozen `cm_btc.csv` is byte-identical to today's GitHub `csv/btc.csv` (same md5). The archive script omits any asset whose catalog metrics are all ReferenceRate*. So the free network-metric feed by this route stopped on 2026-05-24. That fits a retirement of community network metrics, but the cause is inferred, not confirmed. | https://raw.githubusercontent.com/coinmetrics/data/master/README.md ; https://raw.githubusercontent.com/coinmetrics/data/master/scripts/generate.js ; https://raw.githubusercontent.com/coinmetrics/data/master/csv/btc.csv |
| CM CapMVRVCur history "should not be revised" (unverified) | partly answered (point-in-time status) | The file's AssetCompletionTime column (outcome-free metadata): the 4,439 rows dated 2009-01 to about 2021-01 all carry completion times in February 2021, i.e. the whole early history was recomputed in one batch then. From 2021 on, completion = date + 1 day (median lag 1 day in 2022-2026; max 5 days). So pre-2021 values in the frozen file are a 2021 backfill for every column (MVRV and flows alike), not first-published values. Whether later rows were revised without updating the timestamp is unknown. | `BTC_Bot_Live/frozen/cm_btc.csv` (column AssetCompletionTime) |
| Glassnode risk bands, STH 155-day rule, 7-301 days below realized price, Cointime, Peak HODL; CM deposits/PuellMulRev docs; CryptoQuant 2.86/2.29 and 253 divergence days; Amberdata 2.524; Look Into Bitcoin 5.71×/1.95×/88%; Capriole; Ecoinometrics; Checkonchain | not found | Hosts redirect to blocked hosts or are not allowed. The Amberdata 2.524 figure agrees with the file's 2025 max of 2.52 (file check above). | — |

### Gaps filled

- **Guidolin and Ionta out-of-sample result (Q1 gap):** filled. The authors claim strong out-of-sample predictive performance for active-user and hashrate factor portfolios across 40 coins. It is cross-sectional; it does not change the BTC-timing takeaway, but the sentence "no on-chain metric has out-of-sample evidence" should read "no on-chain metric has out-of-sample evidence **for BTC direction**; there is one cross-sectional out-of-sample claim (Guidolin-Ionta 2026, [P])".
- **Hit rates for on-chain warnings (Q1 gap):** partly filled. Molnar (2026 preprint) tabulates, per top, whether each canonical threshold fired within 60 days (above). There is still no false-positive rate and no probabilistic skill measure (Brier/AUC) in any source found.
- **Volatility add-ons (Q1 "less weak evidence"):** new support at the daily horizon only. Gao and Fam (Research Square preprint, 2026; daily data Aug 2017-May 2026; Garman-Klass RV): lagged on-chain activity metrics added to HAR-RV beat the benchmark in a real-time rolling out-of-sample design both before and after a 1 Oct 2022 break (DM = 2.79, p = 0.005; DM = 4.83, p < 0.001); "at the 14-day horizon the augmented model performs significantly worse" (https://doi.org/10.21203/rs.3.rs-11806418/v1, abstract). A second 2026 preprint (SOC-Mamba, HAR-anchored) finds on-chain and sentiment inputs help most in stress episodes (https://doi.org/10.54691/fr3m0946, abstract). Both [P], not peer-reviewed. Dutta (Annals of Data Science 2024): jump-induced volatility adds in- and out-of-sample information to HAR for BTC futures RV, incremental to the implied-vol index (https://doi.org/10.1007/s40745-024-00517-4, abstract).
- **Community-metric retirement (Q2 gap):** partly filled. The free GitHub route has been frozen since 2026-05-24 (above). Whether FlowInExNtv, FlowOutExNtv and SplyExNtv are still served by the live community API remains unverified (docs blocked); R4's check on the user's PC is still needed.
- **CapMVRVCur revisions (Q2 gap):** partly filled. Pre-2021 history is a February 2021 backfill. The PIT question H10 asks about flows therefore applies to the whole pre-2021 training window, not only to tagging changes.
- **CM vs Glassnode at extremes (Q2 gap):** partly filled. CM's epoch peaks are 5.88/4.72/3.96/2.74 against the Glassnode figures 6.00/4.81/3.98/2.78 quoted from a search summary; the gap is 0.02-0.12 at peaks (0.33 in 2011). The free MVRV backup still has to be checked on the user's PC.
- **How much MVRV-Z depends on normalization (Q3 gap, H8):** partly filled outcome-free. On identical CM data the 2017 peak is Z = 10.1 (expanding σ), 6.3 (2-year σ), 5.4 (1-year σ) or 0.4 (full-sample σ). The 2025 maximum ranges from 2.4 to 4.8. A "Z ≥ 7" warning fires before the 2017 and 2021 tops only with expanding σ; with 1- or 2-year windows it fires only in 2013 (H15V). Any threshold rule is therefore defined only together with its σ window. How much a *backtest's returns* change between windows is still open (H8 measures it).
- **Original MVRV attribution (Q3 gap):** filled at secondary level (Molnar's bibliography).
- Still open: Grobys et al. tables and costs; any peer-reviewed out-of-sample test of SOPR, Puell, NVT, HODL waves or STH/LTH supply; Glassnode band hit rates; CryptoQuant weights; Checkonchain's method.

### New or changed hypotheses

Effect on existing items:
- **H3 changed.** The best new evidence (Gao-Fam) supports on-chain HAR add-ons at the 1-day horizon and finds them significantly worse at 14 days. H3 as written gives 1-day and 7-day equal weight. It should make 1-day primary, treat 7-day as secondary with no prior of a gain, and split the sample at 2022-10-01. Restated as H13V.
- **H10 changed.** Part of the point-in-time question can now be studied on the frozen file without forward data (AssetCompletionTime). Restated as H14V; the forward check stays as H10.
- **H8 strengthened, not changed.** Molnar's Table 2 and the σ-window spread above both point to the expected failure. The PREREG must fix the σ window (one window, stated in advance) and the expanding-window start date (the percentile result flips with it).
- **R4 sharpened.** The free GitHub mirror is confirmed dead since 2026-05-24 for all assets, so "check which columns are still served" must start from the assumption that none are, unless the live API on the user's PC shows otherwise.
- **R1 wording.** "No out-of-sample evidence" becomes "none for BTC direction" (the Guidolin-Ionta cross-sectional claim). The freeze on threshold rules is unchanged.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| onchain_valuation-H13V | (Replaces H3's horizon design.) On-chain activity and flow add-ons to the bot's HAR volatility model help at 1 day and not at longer horizons. | Gao and Fam 2026 (DM 2.79 / 4.83 at 1 day; worse at 14 days); arXiv 2411.06327 (net inflows, intraday, in-sample daily β −7.7); SOC-Mamba 2026 (gains in stress) | [P] | none | yes | **Data:** Bitstamp minutes (RV) + CM add-ons (Δ30d log TxTfrCnt, 7-day net inflow / supply, AdrActCnt deviation, Δ30d hashrate), lagged 1 day, 2016 to 2026-05-23. **Primary:** out-of-sample QLIKE at 1 day vs the current HAR mag_1d spec, rolling re-estimation. **Secondary:** 7-day, with no expected gain. **Pass:** Diebold-Mariano p < 0.05 at 1 day after Holm over the 4 add-ons, in both sub-samples split at 2022-10-01, and also on the 2021-03+ sub-sample (rows that were not backfilled, see H14V). A 7-day loss is reported, not hidden. |
| onchain_valuation-H14V | The pre-2021 part of the CM file is a February 2021 backfill, so features trained on it (ex_flow above all) differ in distribution from first-published data after 2021. | Frozen-file AssetCompletionTime metadata (4,439 rows completed in 2021-02; later rows completed date + 1 day); CM release note on flow re-basing (cited above) | [P] (metadata fact [E]; impact unknown) | none | yes (outcome-free first stage) | **Stage 1 (outcome-free):** for each of the 7 core CM columns, compare feature distributions (level, 30-day changes, the 7-day net-flow/supply feature) in 2018-01 to 2021-01 (backfilled) against 2021-03 to 2026-05 (near first-published) with a two-sample KS test and the share of days beyond the earlier 1st/99th percentiles. **Stage 2 (only if a column shifts, KS p < 0.01):** refit the quarterly core model without that column on 2014 to 2026-05 and report the change in target exposure (correlation with C0), not returns. **Pass ("material"):** exposure correlation with C0 < 0.95. Then owner decision on retraining or dropping the column. |
| onchain_valuation-H15V | Normalization audit as a fixed-spec pruning item: MVRV-Z threshold rules are not one rule but a family indexed by the σ window; count each window as a trial. | Spread of Z across σ windows on identical CM data (2017 peak 0.4 to 10.1); BMPro and Glassnode window changes after misses (cited above) | [E] (arithmetic fact) | none | yes (already run, outcome-free) | **Data:** CM 2012 to 2026-05. **Metric:** for each σ window (expanding, 2-year, 1-year), the dates on which Z reaches the +7 level quoted in Q3 within 365 days before to 30 days after each cycle top, with no return outcome. **Pass ("family, not rule"):** the crossing dates differ by more than 30 days between windows at 2 or more of the 4 tops. **Result (computed in this pass):** expanding σ reaches 7 before the 2013, 2017 (2017-12-06 to 12-19) and 2021 tops (2021-02-19 to 02-21, nine months early) and not in 2025; the 2-year and 1-year windows reach 7 only in 2013. Windows disagree at the 2017 and 2021 tops, so the criterion is met: the PREREG must count any MVRV-Z rule as at least 3 trials in the deflated-Sharpe counter, or fix one window in advance. |
