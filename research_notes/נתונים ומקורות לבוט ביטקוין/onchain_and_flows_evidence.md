# Evidence on whether on-chain and capital-flow data predict BTC returns or volatility (and at what horizons)

Scope note for the report writer: the research ran on 2026-12-12. The session's network blocked full-text fetches from arxiv.org, papers.ssrn.com and osuva.uwasa.fi, so every academic figure below comes from abstracts, repository pages and search-engine summaries of those papers, not from reading full results tables. Where a figure rests on one secondary summary, that is flagged. Prior context, used as given and not re-tested here: this bot's own pre-registered tests found no daily or weekly BTC direction edge from price, volatility or Binance futures positioning; volatility is predictable; its trend core (V7) beats buy-and-hold only marginally (not significant since 2022).

## Q1. Which data types have robust out-of-sample predictive power for BTC direction, drawdown or volatility, and at what horizon? Which mostly describe the present or are in-sample artifacts?

### Takeaway
None of the data types has robust, independently replicated out-of-sample power for BTC direction at daily or weekly horizons. The best direction evidence is for cycle-scale valuation metrics (MVRV-Z, NUPL), but it rests on about 3 cycles with thresholds chosen in hindsight, which makes it in-sample. ETF flows, stablecoin issuance, exchange reserves, activity metrics and the Coinbase premium mostly follow or move with price. The more credible signal is for volatility: exchange net inflows, transaction counts and whale transfers add modestly to next-day or next-week volatility forecasts.

### Cited Findings

#### Cross-cutting predictability literature (sets the base rate)
- "A Comprehensive Look at Bitcoin Return Predictability" uses daily data from September 2014 to April 2025 and tests 141 predictors. 67 showed in-sample predictive value, but only 29 gave significant out-of-sample gains at at least one forecast horizon. Volatility-type variables were among the best forecasters. (Taken from the abstract; I could not see which on-chain variables survived.) — [ResearchGate](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability)
- Yae and Tian (2022, Physica A) find that well-known in-sample predictors such as investor attention and trading volume fail out of sample for BTC, ETH and XRP. The one survivor was the change in BTC's stochastic correlation with stocks, with out-of-sample R² of 2.69% for BTC. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0378437122002928); [RePEc](https://ideas.repec.org/a/eee/phsmap/v598y2022ics0378437122002928.html)
- Shelton (2024, Journal of Risk and Financial Management) finds that stock-to-flow and Metcalfe's Law "help to explain Bitcoin's returns in-sample but have limited to no ability to predict Bitcoin's returns out-of-sample." None of the 15 variables tested (S2F, Metcalfe, technical, sentiment) significantly beat a naive forecast out of sample. A blended allocation across the weak univariate forecasts still earned positive out-of-sample returns. — [MDPI](https://www.mdpi.com/1911-8074/17/10/443)
- A 2026 arXiv survey of peer-reviewed BTC prediction work says individual structural and on-chain predictors have "repeatedly failed standalone out-of-sample tests". It also says on-chain signal selection is regime-specific, citing Baquero and Tinoco (2026). — [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071)
- A 2026 arXiv paper on the power law ran Granger tests between price and on-chain metrics (including unique addresses) at 7- to 60-day lags. All 20 price-to-metric tests reject "no causality" at p < 10^-3. Metric-to-price tests reject only for some lag and metric combinations, with smaller F-statistics. In plain terms, on-chain activity mostly follows price. — [arXiv 2605.21316](https://arxiv.org/pdf/2605.21316)

#### Valuation and cycle metrics: MVRV, MVRV-Z, realized price/cap, SOPR, NUPL, Puell, S2F, hash ribbons, halving timing
- Grobys, Näsman and Sandretto, "Using on-chain data to predict Bitcoin cycles" (Research in International Business and Finance, vol. 89, 2026), test rule-based strategies on NUPL, MVRV-Z and CVDD over three cycles from 2013 to 2025. MVRV-Z was the best: Sharpe 1.28 against 0.45 for buy-and-hold. NUPL rules also beat buy-and-hold, with lower volatility than the MVRV-Z rules. CVDD entries found cycle bottoms across all trades and window lengths. The authors acknowledge that the exit thresholds "are not fully objective". Data came from bitcoinmagazinepro.com. — [RePEc record](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html); [PDF mirror](https://iris.unito.it/retrieve/8e104076-d79e-4df7-a1fe-1f86d7630c41/1-s2.0-S0275531926002138-main.pdf); [securities.io summary](https://www.securities.io/using-on-chain-data-predict-bitcoin-cycles/)
- The paper claims to rule out look-ahead bias because the signals use only historical on-chain data. That covers the inputs, not a held-out test period, and the thresholds were set knowing the cycle outcomes. — [search summary of the paper](https://iris.unito.it/retrieve/8e104076-d79e-4df7-a1fe-1f86d7630c41/1-s2.0-S0275531926002138-main.pdf)
- A machine-learning study of crypto returns using high-dimensional factors (Pacific-Basin Finance Journal, 2025) finds MVRV, new addresses and active addresses are consistently the most influential predictors in SHAP attribution. Higher values go with higher expected returns, which reads as momentum or adoption at short horizons and is the opposite sign to the cycle "overvaluation" reading. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0927538X25003701)
- Stock-to-Flow:
  - Circularity critique: the model regresses market cap (price × supply) on S2F (supply ÷ flow), which in effect regresses stock on itself (Nick Blow and Eric Wall). — [WORDS Bitcoin Journal review](https://bitcoinwords.github.io/reviewing-modelling-bitcoins-value-with-scarcity)
  - Cointegration: Emblow's early finding of cointegration was later disputed (Burger), so the relationship can no longer be shown to be non-spurious. — [Nasdaq/Bitcoin Magazine](https://www.nasdaq.com/articles/whats-up-with-s2f-a-look-at-the-popular-bitcoin-model)
  - Butryn and Lupa report an insignificant out-of-sample cointegration test (p = 0.285) and a large miss in January 2022 (S2F 57.6, BTC about $47,687). I could only see this through a Substack summary, not the paper. — [Korok Ray Substack](https://principlesofbtc.substack.com/p/scarcity-is-not-a-forecast)
- Hash ribbons. The creator says buying at the end of miner capitulation produced average returns to cycle peak above 5,000% with a maximum drawdown of about -15%. He also reportedly counts 14 buy signals since 2013, of which about 64% were profitable when exiting at the next capitulation signal. These are the creator's own counts, not an independent backtest. — [TradingView, capriole_charles](https://www.tradingview.com/script/kT7jIvqv-Hash-Ribbons/); [axeladlerjr.com](https://axeladlerjr.com/bitcoin-hash-ribbons-capitulation-signals-buy-triggers/)
  - Capitulations come roughly once or twice a year on no schedule, and some were logistical rather than distress: mining bans, winter storms, grid curtailment. — [cryptint.io](https://cryptint.io/declassified/technical-analysis/hash-ribbons); [quantum-algo](https://www.quantum-algo.com/blog/guides/hash-ribbons/)
- Puell multiple: I found only practitioner suggestions (for example, confirm hash ribbons when Puell is below 0.75) and no backtest. — [cryptint.io](https://cryptint.io/declassified/technical-analysis/hash-ribbons)
- Halving timing. A synthetic-control working paper (Virtonen, 2025) finds a positive effect of the 2024 halving about three months later, equal to about one fifth of BTC's percentage change from April 2023 to July 2024. It could not get a significant, robust estimate for the 2020 halving. It uses wallet value as a proxy for price. — [arXiv 2511.05512](https://arxiv.org/abs/2511.05512); [SSRN](https://papers.ssrn.com/sol3/Delivery.cfm/5645410.pdf?abstractid=5645410&mirid=1)
- SOPR: no academic or tested predictive result found. Coin Metrics describes it as a gauge of whether holders sell at a profit or a loss, i.e. a descriptive indicator. — [Coin Metrics on-chain indicators primer](https://f.hubspotusercontent00.net/hubfs/5264302/The%20Coin%20Metrics%20Bitcoin%20On-Chain%20Indicators%20Primer.pdf)

#### Activity metrics: active addresses, transaction counts and fees, NVT
- Liu and Tsyvinski ("Risks and Returns of Cryptocurrency", RFS 2021) find crypto returns are exposed to network factors built from user adoption, but not to production (mining cost) factors. — [RFS](https://academic.oup.com/rfs/article-abstract/34/6/2689/5912024); [ResearchGate](https://www.researchgate.net/publication/346391988_Risks_and_Returns_of_Cryptocurrency)
- In the same research, the predictor that worked at a weekly horizon was attention, not on-chain data: a one-standard-deviation rise in this week's Google searches goes with a 1.84% higher return next week. — [VoxEU column by the authors](https://cepr.org/voxeu/columns/risks-and-returns-cryptocurrencies)
- Follow-up work by Liu, Tsyvinski and Wu reportedly finds on-chain user adoption explains about 8% (one survey) or more than 10% (another) of return variation for the largest coins. The two figures conflict and I could not check the original. — [arXiv 2510.14435 survey](https://arxiv.org/html/2510.14435v4)
- Cong, Karolyi, Tang and Zhao (Management Science, 2024) build a value factor (long-horizon reversal) plus market, size and momentum. Working-paper versions add a network-adoption factor (the "C-5" model) across 4,007 assets. These are cross-sectional pricing results, not BTC market-timing results. — [INFORMS](https://pubsonline.informs.org/doi/10.1287/mnsc.2024.05875); [working paper PDF](https://acfr.aut.ac.nz/__data/assets/pdf_file/0008/690326/CKTZ_CryptoFactors_0907_RoF-format.pdf)
- Coin Metrics notes that the main criticism of NVT-type ratios is "reduced out-of-sample accuracy", together with a growing share of off-chain transactions. — [Coin Metrics State of the Network #40](https://coinmetrics.substack.com/p/coin-metrics-state-of-the-network-c37)
- A vendor page reports weak correlations with 30-day forward returns: -0.070 for NVT and -0.182 for active addresses. No methodology is given. — [Coinpaprika](https://coinpaprika.com/education/top-on-chain-metrics/)
- Volatility. A ScienceDirect study ("Transaction activity and bitcoin realized volatility") combines HAR-RV with random forests. Adding the on-chain transaction count lowers mean squared prediction error at every forecast horizon tested. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167637721001000)

#### Exchange flows: inflows, outflows, reserves, whale transfers, miner flows
- "Return and Volatility Forecasting Using On-Chain Flows in Cryptocurrency Markets" (arXiv 2411.06327) uses data from 16 December 2017 to 20 January 2023. Net inflow is wallets-to-exchanges minus exchanges-to-wallets. BTC net inflows negatively predict BTC volatility at all intraday intervals, and the coefficient is negative and significant at daily and weekly horizons too. USDT inflows show no meaningful effect on BTC volatility. The authors' explanation is that inflows add liquidity and outflows drain it. — [arXiv PDF](https://arxiv.org/pdf/2411.06327); [ResearchGate](https://www.researchgate.net/publication/395126255_Return_and_Volatility_Forecasting_Using_On-Chain_Flows_in_Cryptocurrency_Markets)
- Herremans and Low (arXiv 2211.08281, later IEEE) forecast next-day extreme volatility from whale-alert transactions and CryptoQuant data (including outflows from the top-10 miner wallets) with a Synthesizer Transformer, on January 2018 to September 2021 data. — [arXiv](https://arxiv.org/pdf/2211.08281); [IEEE](https://ieeexplore.ieee.org/document/11058926/)
  - A secondary site's "47% correlation / 24-48h predictive power" claim could not be confirmed in the paper. — [yellow.com](https://yellow.com/research/etfs-vs-crypto-whales-who-controls-bitcoin-markets-in-2025)
- Philadelphia Fed Working Paper 26-42 (2026) finds whale alerts are associated with a surge in BTC return volatility over the next 24 hours. — [Philadelphia Fed](https://www.philadelphiafed.org/-/media/frbp/assets/working-papers/2026/wp26-42.pdf)
- A 2018-2025 event study of the top 100 non-custodial wallets (Journal of Emerging Economies and Policy, a lower-tier journal) finds returns after event days exceed non-event days by 0.79% at 7 days, 1.66% at 14 days and 2.44% at 28 days. — [JOEEP](https://dergipark.org.tr/en/pub/joeep/article/1837177)
- Glassnode's own point-in-time demonstration ran an exchange-balance moving-average crossover. It "performed reasonably well, although at times buy-and-hold outperformed it". This is vendor research with no significance test. — [Glassnode Insights: Your Backtest Is Lying](https://research.glassnode.com/why-use-point-in-time-data/)
- CoinDesk (July 2026): record-low BTC and ETH exchange supplies "don't pack the same bullish punch anymore", because coins have moved into ETF custody, DeFi and other on-chain uses. — [CoinDesk](https://www.coindesk.com/markets/2026/07/09/bitcoin-s-dwindling-exchange-reserves-don-t-pack-the-same-bullish-punch-anymore)

#### Stablecoin supply and flows: USDT/USDC mint and burn, exchange reserves, SSR
- Griffin and Shams ("Is Bitcoin Really Untethered?", Journal of Finance 2020) find Tether purchases timed after market downturns and followed by sizable BTC price increases. This is a 2017-2018 manipulation-era result. — [survey summary, arXiv 2507.13883](https://arxiv.org/html/2507.13883)
- Wei (2018, Economics Letters) finds no impact of Tether grants on BTC returns, but an impact on trading volume. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0165176518302556)
- Ante, Fiedler and Strehle (Finance Research Letters 2021, from BRL Working Paper 11) study 565 issuance events across 7 stablecoins from April 2019 to March 2020:
  - Markets fell in the week before issuance, and abnormal returns were positive in the 24 hours around the issuance.
  - For USDT the positive abnormal returns came in the 24 hours before the event, i.e. not tradable after publication. For HUSD and BUSD they came after.
  - Issuance size had no significant effect on abnormal returns.
  - [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1544612320316810); [BRL blog](https://www.blockchainresearchlab.org/2020/06/24/how-do-stablecoin-issuances-affect-cryptocurrency-markets/)
- Kristoufek (2021) finds stablecoin issuance mostly reacts to crypto price moves, with weak net spillovers once contemporaneous correlation is controlled. — [survey summary, arXiv 2507.13883](https://arxiv.org/html/2507.13883)
- Stablecoin Supply Ratio (SSR = BTC market cap ÷ stablecoin market cap). A Substack analysis estimates that since 2019 about 92% of week-to-week SSR moves are explained by BTC's own price, so "a low SSR mostly tells you that Bitcoin already fell". This is a non-peer-reviewed source. Vendor claims such as "SSR below 25 has correlated with strong buying opportunities" come with no test. — [CryptoQuant SSR definition](https://userguide.cryptoquant.com/cryptoquant-metrics/stablecoin/stablecoin-supply-ratio); [Chetan Dugar Substack](https://chetandugar.substack.com/p/310b-in-stablecoins-is-cryptos-dry); [Spark glossary](https://www.spark.money/glossary/stablecoin-market-cap)

#### US spot bitcoin ETF flows (since January 2024), ETF premium, CME positioning
- DWF Labs (October 2026) studied daily net flows over 694 trading days (11 January 2024 to 16 October 2026). Flows correlate 0.54 with the previous 5 trading days' BTC return and 0.03 with the next 5 days' return: "ETF flows confirm moves; they don't predict them." DWF estimates about one fifth of ETF inflows may have been basis-trade capital. — [Cointelegraph](https://cointelegraph.com/news/bitcoin-etf-flows-follow-price-trends-dwf-labs?amp=&amp=); [Forklog](https://forklog.com/en/dwf-labs-questions-whether-etf-flows-predict-bitcoins-future-price-moves/)
- A Concordia University MSc thesis (August 2026) runs a VAR on 494 trading days (January 2024 to December 2025):
  - ETF flows carry no incremental predictive information for future BTC returns once past returns are included.
  - Flows explain at most 1.77% of return variance, while returns explain about 38% of flow variance.
  - ETH ETF data give similar results.
  - [Concordia Spectrum](https://spectrum.library.concordia.ca/id/eprint/997714/)
- Fabus, Vartiak, Stalmasekova and Kicova (SSRN) align ETF trading-hour flows with 24/7 BTC returns. After alignment, lagged returns predict flows, while lagged flows predict returns only marginally. — [SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019); [ML-Quant listing](https://www.ml-quant.com/papers/ssrn/7545019/)
- Lim (SSRN, January 2024 to April 2025) finds:
  - flows explain 21% of daily return variation;
  - a $100M net inflow is associated with a 53 bp same-day BTC return;
  - flows predict next-day returns, with bidirectional feedback.
  - The 21% R² and the 53 bp are same-day figures, not a tradable lead. This is the one dissenting study on next-day predictability, and its timestamp handling was not verifiable. — [SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830)
- A public GitHub analysis of 686 days finds raw flows have almost no power to predict the next day's return. It focuses on unexpected (residual) flows. — [GitHub btc-etf-residual-flow](https://github.com/azusayamaguchi/btc-etf-residual-flow)
- CME and COT positioning:
  - Hedge-fund net shorts in CME BTC futures (mostly the short leg of the ETF-long basis trade) fell 89% from the December 2024 peak, to 2,591 contracts (12,955 BTC) as of 3 November 2026. — [CryptoBriefing](https://cryptobriefing.com/hedge-funds-unwind-bitcoin-basis-trade/)
  - A later report puts the leveraged-fund net short at about 5,000 BTC in the week ended 24 November, roughly 96% below a 118,000 BTC record. — [CryptoDaily](https://cryptodaily.co.uk/2026/12/btc-shorts-on-cme-fall-to-5-000-coins-from-a-118-000-record-as-arbitrage-unwinds)
  - The annualized basis fell to about 4.8%. Nine hedge funds cut about 68,000 BTC of spot-ETF exposure between September 2025 and June 2026. COT data cannot separate basis shorts from directional bets. — [CryptoBriefing](https://cryptobriefing.com/hedge-funds-unwind-bitcoin-basis-trade/); [altcoinbuzz](https://www.altcoinbuzz.io/is-bitcoin-s-cme-basis-trade-over-what-cftc-data-shows)
- ETF premium/discount: no predictive study found.

#### Coinbase premium (Coinbase BTC-USD vs Binance BTC-USDT)
- No peer-reviewed or rigorous backtest of the premium's predictive power was found. Coinglass shows a "30D Return" column for historical extremes with no methodology. The premium's day distribution there is 38.2% negative, 44.3% near zero and 17.5% positive. — [Coinglass](https://www.coinglass.com/pro/i/coinbase-bitcoin-premium-index)
- Commentators note that a negative premium "does not directly measure total U.S. investor flows". Reported record negative streaks differ by outlet: 48 days, about 60 days, 75 days, and a "97-day" record. — [Yahoo Finance](https://finance.yahoo.com/markets/crypto/articles/coinbase-bitcoin-premium-stuck-negative-161207119.html); [CryptoBriefing](https://cryptobriefing.com/coinbase-bitcoin-premium-index-negative-for-record-60-days/); [TokenPost](https://www.tokenpost.com/news/investing/70547)
- Makarov and Schoar (JFE 2020) find cross-exchange and cross-country BTC price deviations co-move and widen during large rallies. A common component of signed volume explains about 80% of BTC returns. That is a contemporaneous result: premia widen with price, they do not lead it. — [MIT DSpace](https://dspace.mit.edu/handle/1721.1/130495); [LSE working paper](https://personal.lse.ac.uk/makarov1/index_files/CryptocurrencyMarkets.pdf)

### Inferences
- Horizon map:
  - Daily and weekly direction: no robust out-of-sample signal from any of these data types. ETF flows, stablecoin issuance, the SSR, exchange reserves, activity metrics and the Coinbase premium all show "price leads metric" or contemporaneous-only results. This matches the bot's prior that it found no daily or weekly direction edge.
  - Weekly to monthly: thin evidence. Whale-wallet event drift (0.8-2.4% over 7-28 days) comes from one lower-tier paper. The ML finding that high MVRV and active addresses go with higher next-period returns is momentum-like and largely overlaps with the trend signal V7 already uses.
  - Cycle scale (many months): MVRV-Z, NUPL and CVDD have the best-looking results (Sharpe 1.28 vs 0.45). But that is about 3 cycles, so each rule makes only a handful of round trips, and the thresholds were fit after the fact. That is in-sample evidence, not out-of-sample proof.
  - Volatility, days to weeks: the most credible incremental evidence. Exchange net inflows go with lower next-day and next-week volatility, transaction counts improve HAR-RV forecasts, and whale alerts go with next-24h volatility. The gains are modest, and the bot already finds volatility predictable from price alone.
- Descriptive or in-sample artifacts:
  - S2F fails out of sample, and the circularity critique stands.
  - Halving timing rests on 4 events, with only one (2024) significant in a causal design.
  - Hash ribbons: about 14 signals, counted by their creator.
  - SSR is about 92% price.
  - The Coinbase premium is contemporaneous.
  - SOPR, Puell and NVT have no tested out-of-sample predictive results in the sources found.
- Across studies, the share of predictors that survive out of sample is low: 29 of 141 at "at least one horizon", before any multiple-testing correction. The base rate for any single new on-chain predictor is poor.

### Gaps
- Could not read the full Grobys et al. results tables (number of trades, drawdowns, how thresholds were chosen, any held-out period), because the host was blocked.
- Could not confirm which of the 29 out-of-sample survivors in "A Comprehensive Look at Bitcoin Return Predictability" are on-chain variables.
- Could not verify the authors or full abstract of arXiv 2411.06327. The abstract may also report USDT net inflows predicting BTC returns at intraday horizons, but I did not see this in the sources and it is unconfirmed.
- No academic or tested results found for SOPR, Puell, realized-price support or resistance, the ETF premium/discount, the Coinbase premium, or USDC-specific mint and burn effects after 2021.
- No independent replication of hash-ribbon or Puell backtests found.

## Q2. Which data are point-in-time correct (fixed at publication, known release time) and which are revised (e.g. entity clustering rewrites exchange-flow history)?

### Takeaway
Raw blockchain-derived series are essentially immutable once computed from confirmed blocks: realized cap, MVRV, SOPR and NUPL computed per UTXO rather than per entity, hash rate, issuance, transaction counts and fees, and stablecoin mint and burn. Anything built on entity or address labelling is revised: exchange reserves and flows, whale and miner flows, and "entity-adjusted" metrics. CryptoQuant's BTC exchange-flow endpoint is explicitly not point-in-time. ETF flow tables (e.g. Farside) arrive after the US close or the next morning, are often partial, and get revised.

### Cited Findings
- Glassnode: entity-adjusted metrics are mutable. Recent data points may be revised as clustering improves, and listed causes include clustering refinements, late-reported data and corrections. Its point-in-time (PIT) metrics are an append-only "immutable view of data as it was known at a specific moment". — [Glassnode docs: Point-in-Time Metrics](https://docs.glassnode.com/data/point-in-time-metrics); [Glassnode Insights: Introducing PIT data](https://research.glassnode.com/introducing-point-in-time-data/)
- Glassnode's Snowflake delivery adds a computed_at timestamp to every PIT data point. — [Glassnode on Snowflake](https://research.glassnode.com/glassnode-on-snowflake/)
- Glassnode's exchange-data transparency notice says reported exchange balances "can largely be considered as lower bounds of the true balance". — [Glassnode docs: Exchange Data Transparency Notice](https://docs.glassnode.com/further-information/exchange-data-transparency-notice)
- Glassnode says metrics built on address clustering or entity labelling, such as exchange balances, are especially prone to change. It warns that backtests on revised data mislead. — [Glassnode Insights: Your Backtest Is Lying](https://research.glassnode.com/why-use-point-in-time-data/)
- CryptoQuant: the BTC exchange-flows endpoint "does not support Point-In-Time (PIT) accuracy due to periodic updates to wallet address clustering". Values can change slightly, especially recent ones, and updates run weekly on Tuesdays at 00:00 UTC. — [CryptoQuant BTC Exchange Flows guide](https://userguide.cryptoquant.com/api/btc-exchange-flows); [CryptoQuant API: Reserve](https://docs.cryptoquant.com/api-reference/btc-exchange-flows/reserve)
- Fidelity reportedly noted that Glassnode relabelled Coinbase exchange balances in Q3 2024, changing how the historical series reads. Coinbase Custody holds about 84% of US spot-ETF BTC, so a move from a Coinbase trading wallet to a custody wallet prints as an exchange "outflow" without coins leaving institutional hands. (The Fidelity point is via a secondary blog.) — [btcdash.org](https://btcdash.org/blog/bitcoin-exchange-reserves-explained/); [itechguides](https://www.itechguides.com/what-falling-bitcoin-exchange-reserves-actually-mean/); [bit.com ownership map](https://www.bit.com/knowledge-hub/bitcoin-ownership-distribution)
- Providers disagree on levels: one low-quality page cites a 224,000 BTC gap between CryptoQuant and Glassnode exchange reserves at one point. Treat with caution. — [secondary page](https://sites.google.com/view/g160lq4ag72i5w)
- Farside ETF table:
  - Usually completed in the US-Eastern evening or the next European morning. One tracker contrasts this with SoSoValue's same-day updates. — [BullishStation tracker](https://bullishstation.com/bitcoin-etf-flows-tracker)
  - Early snapshots are partial: one 8 December snapshot showed 6 of 12 funds reported, with IBIT still missing. — [crypto morning brief](https://thelibraryestate.com/cryptocurrency-markets-global-crypto-morning-brief-bitcoin-holds-above-47500-into-the-weekend-as-bitcoin-etfs-post-a-second-straight-outflow-day-and-asias-equity-rout-ends-the-week-dec/)
  - Preliminary figures get revised (e.g. an ETH ETF day revised from a -$45.9M to a -$3.0M outflow). Farside's table is auto-generated and disclaims liability for errors. — [thedailyscout](https://thedailyscout.com/s/BdKcxpjmiqM); [Farside all data](https://farside.co.uk/bitcoin-etf-flow-all-data/)
- Fabus et al. show that ETF-flow results depend on aligning ETF trading-hour timestamps with 24/7 BTC returns. Misalignment creates spurious "flows predict returns" results. — [SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019)
- Grobys et al. take MVRV-Z, NUPL and CVDD history from bitcoinmagazinepro.com, a third-party charting site. — [search summary of the paper](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html)
- CFTC COT data are aggregate by trader category and cannot separate basis-trade shorts from directional shorts. — [altcoinbuzz](https://www.altcoinbuzz.io/is-bitcoin-s-cme-basis-trade-over-what-cftc-data-shows)

### Inferences
- Rough point-in-time ranking for a daily-bar bot:
  - Safest: series the bot computes itself from raw chain data or its own recorded API pulls. Examples are realized cap and MVRV from UTXO data, hash rate, fees, transaction counts, stablecoin total supply, and a self-recorded Coinbase-vs-Binance premium from public order-book or ticker APIs.
  - Medium: ETF daily flows. The history is fairly stable after a day or two, but the value for day t is not available at day t's close, and early prints are partial.
  - Worst: exchange reserves and flows, whale and miner flows, and entity-adjusted metrics from vendors without a PIT product. Any backtest on today's downloaded history has look-ahead from relabelling.
- MVRV-Z needs a check on how the standard deviation of market cap is computed. If a provider's historical chart uses a full-sample standard deviation rather than an expanding window, the historical Z-scores contain future information. I did not verify this for any provider.
- ETF flows must be lagged to the next trading session (realistically next day's European morning), not the same day. Given DWF's 0.54 backward vs 0.03 forward correlation, same-day alignment would produce a strong but fake effect.

### Gaps
- No independent study quantifies how much revised exchange-flow history inflates backtest Sharpe. Glassnode's post does not show a side-by-side figure.
- No formal Farside revision policy was found.
- Did not verify how bitcoinmagazinepro, Glassnode or CryptoQuant compute the MVRV-Z standard deviation (expanding vs full-sample).
- The CFTC COT release schedule (Tuesday positions released Friday) was not verified in this research.

## Q3. Typical magnitudes (IC, hit rates, Sharpe of rules) and decay after 2021-2024, especially after spot ETFs changed market structure

### Takeaway
Where out-of-sample numbers exist they are small: best single-predictor out-of-sample R² is about 2-3% for BTC, and ETF-flow forward correlation is about 0.03. The large numbers (Sharpe 1.28, "returns >5,000%", a 64% hit rate, 21% R²) are in-sample, creator-reported or contemporaneous. Cycle-valuation signals weakened visibly in the ETF era: the 2025 top came at an MVRV ratio near 2.3, below the 3.5+ extremes earlier tops reached and below the usual "sell" thresholds. Exchange-reserve and basis-related flow signals are also contaminated by ETF custody and the basis trade.

### Cited Findings
- Out-of-sample R²: Yae and Tian report 2.69% for BTC from the one predictor that survived, while attention and volume failed. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0378437122002928)
- Survival rate: 29 of 141 predictors significant out of sample at one or more horizons, after 67 were significant in sample (2014-2025). — [ResearchGate](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability)
- Rule Sharpe (cycle metrics): MVRV-Z rule 1.28 vs buy-and-hold 0.45, over 3 cycles from 2013 to 2025, with hindsight-chosen thresholds. — [RePEc](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html); [securities.io](https://www.securities.io/using-on-chain-data-predict-bitcoin-cycles/)
- ETF flows: forward 5-day correlation 0.03 vs 0.54 backward over 694 days (DWF). Flows explain at most 1.77% of return variance in a VAR over 494 days (Concordia). Lim's figures are same-day: 21% of variation, and 53 bp per $100M. — [Cointelegraph](https://cointelegraph.com/news/bitcoin-etf-flows-follow-price-trends-dwf-labs?amp=&amp=); [Concordia](https://spectrum.library.concordia.ca/id/eprint/997714/); [SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830)
- Activity metrics: 30-day forward correlation of -0.07 for NVT and -0.18 for active addresses (vendor, method unknown). — [Coinpaprika](https://coinpaprika.com/education/top-on-chain-metrics/)
- Hash ribbons: about 64% of 14 signals profitable (creator count). — [axeladlerjr.com](https://axeladlerjr.com/bitcoin-hash-ribbons-capitulation-signals-buy-triggers/)
- Whale-wallet events: +0.79% at 7 days, +1.66% at 14 days and +2.44% at 28 days excess return (2018-2025). — [JOEEP](https://dergipark.org.tr/en/pub/joeep/article/1837177)
- Weekly attention effect: +1.84% next-week return per one-standard-deviation rise in Google searches (Liu and Tsyvinski, pre-2019 sample). — [VoxEU](https://cepr.org/voxeu/columns/risks-and-returns-cryptocurrencies)
- Decay of cycle-valuation signals:
  - MVRV ratio peaks of about 4.7 (2017), about 4.0 (February/March 2021), about 2.8 (March 2024), about 2.7 (November 2024) and about 2.3 at the 2025-10-06 cycle top. The ratio "never entered the euphoria band". — [Amberdata blog](https://blog.amberdata.io/onchain-valuation-what-bitcoins-realized-price-says-about-2026); [bit.com MVRV explainer](https://www.bit.com/knowledge-hub/mvrv-explained)
  - MVRV-Z peaks have fallen from 8+ (2011) and about 7.5 (2017) to about 2.8 to 3 in the 2024-2025 leg. Figures depend on how the Z-score is normalized. — [btcoak MVRV-Z](https://btcoak.com/mvrv-z); [marketscanner](https://marketscanner.com.au/mvrv-zscore-bottom-indicator)
  - A widely followed forecast that MVRV-Z would exceed 6 by end-2025 did not come true. — [avow.ai summary](https://avow.ai/benjamin-cowen/benjamin-cowen-202501-btc-mvrv-zscore-above-6)
  - Source quality here is blog-level. Analysts' interpretation is that ETF-era cycles may peak at lower MVRV bands and roll over gradually rather than blow off. — [bit.com](https://www.bit.com/knowledge-hub/mvrv-explained)
- Exchange-reserve signal decay: record-low exchange supply no longer carries the same bullish signal because coins sit in ETF custody, DeFi and other on-chain uses (CoinDesk, July 2026). — [CoinDesk](https://www.coindesk.com/markets/2026/07/09/bitcoin-s-dwindling-exchange-reserves-don-t-pack-the-same-bullish-punch-anymore)
- ETF flows and the basis trade: about one fifth of ETF inflows may have been basis trades (DWF). The basis fell to about 4.8%. CME hedge-fund net shorts fell 89-96% from the December 2024 peak through November 2026, and some ETF outflows reflect basis unwinds rather than bearish views. — [Forklog](https://forklog.com/en/dwf-labs-questions-whether-etf-flows-predict-bitcoins-future-price-moves/); [CryptoBriefing](https://cryptobriefing.com/hedge-funds-unwind-bitcoin-basis-trade/); [CryptoDaily](https://cryptodaily.co.uk/2026/12/btc-shorts-on-cme-fall-to-5-000-coins-from-a-118-000-record-as-arbitrage-unwinds)
- Stablecoin issuance effects were measured in 2017-2020 samples (Griffin-Shams, Wei, Ante et al.). No post-2021 replication was found. — [ScienceDirect, Ante et al.](https://www.sciencedirect.com/science/article/abs/pii/S1544612320316810)

### Inferences
- A realistic prior for any daily or weekly on-chain or flow direction signal is an information coefficient of about 0 to 0.05 and out-of-sample R² of 0 to 3%. That is below what a few trades a month on daily bars could detect against fees and noise within a few years.
- Fixed-threshold cycle rules calibrated on 2013-2021 (e.g. sell at MVRV-Z of about 7) would not have triggered at the 2025 top. Either the signal decays across cycles, or the thresholds were overfit to 2-3 cycles. With so few cycles, the two cannot be told apart statistically.
- After the ETFs launched, more BTC demand passes through US-hours, custody-wallet and derivatives-hedged channels. That weakens the meaning of on-chain exchange balances and makes ETF flows partly a hedged basis position rather than directional demand.

### Gaps
- No published post-2024 out-of-sample re-test of MVRV-Z, NUPL or SOPR rules was found.
- No information coefficients or hit rates were found for stablecoin exchange reserves, miner-to-exchange flows or the Coinbase premium.
- The decay figures for MVRV-Z come from blogs and are not consistent across providers.

## Q4. Relevance to a small spot-only bot trading BTC on CEX.IO a few times a month on daily bars

### Takeaway
For this bot, none of these data types justifies a new direction signal given its pre-registered standard. The realistic uses are:
- (1) volatility or risk-sizing inputs (exchange net inflows, transaction counts, whale alerts), modest at best;
- (2) a slow regime overlay from cycle metrics (MVRV-Z or NUPL), treated as an unvalidatable prior rather than a tested edge;
- (3) forward-recorded "shadow" features (ETF flows, Coinbase premium, stablecoin supply) logged at the moment they become known, at zero weight, so the bot builds its own point-in-time history.

### Cited Findings
- ETF flows follow price: 0.54 correlation with the previous 5 days vs 0.03 with the next 5 days. They add nothing beyond past returns in a VAR. Flows arrive after the US close or the next morning, often partial and revised. — [Cointelegraph](https://cointelegraph.com/news/bitcoin-etf-flows-follow-price-trends-dwf-labs?amp=&amp=); [Concordia](https://spectrum.library.concordia.ca/id/eprint/997714/); [BullishStation](https://bullishstation.com/bitcoin-etf-flows-tracker)
- Exchange-flow history is revised: CryptoQuant BTC flows are not point-in-time, Glassnode entity-adjusted series are mutable, and ETF custody distorts reserves. — [CryptoQuant](https://userguide.cryptoquant.com/api/btc-exchange-flows); [Glassnode](https://docs.glassnode.com/data/point-in-time-metrics); [CoinDesk](https://www.coindesk.com/markets/2026/07/09/bitcoin-s-dwindling-exchange-reserves-don-t-pack-the-same-bullish-punch-anymore)
- The volatility evidence is the most consistent: BTC net inflows negatively predict daily and weekly volatility, transaction counts improve HAR-RV forecasts, and whale alerts precede 24-hour volatility surges. — [arXiv 2411.06327](https://arxiv.org/pdf/2411.06327); [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167637721001000); [Philadelphia Fed WP 26-42](https://www.philadelphiafed.org/-/media/frbp/assets/working-papers/2026/wp26-42.pdf)
- Cycle metrics give a Sharpe of 1.28 vs 0.45 in a 3-cycle sample, with subjective thresholds, and the 2025 top came at much lower MVRV levels. — [RePEc](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html); [Amberdata](https://blog.amberdata.io/onchain-valuation-what-bitcoins-realized-price-says-about-2026)
- Blending many weak out-of-sample forecasts produced positive out-of-sample returns in Shelton (2024), even though no single predictor beat the naive model. — [MDPI](https://www.mdpi.com/1911-8074/17/10/443)

### Inferences
- What the literature implies for this bot:
  - ETF flows and the Coinbase premium are mostly contemporaneous measures of US demand that a trend filter already captures. Expect little or nothing beyond the V7 trend core.
  - The bot already found no edge in futures positioning, so CME COT (weekly, aggregate, basis-contaminated) is unlikely to help.
- Data cost and point-in-time feasibility:
  - The cheapest point-in-time inputs are ones the bot records itself each day: the Coinbase and Binance ticker gap, stablecoin total supply, and hash rate and fees from public explorers.
  - Vendor exchange-flow history from CryptoQuant, or Glassnode non-PIT, should not be used for backtests. Only Glassnode PIT data, or the bot's own forward recording, avoid look-ahead from relabelling.
- Statistical power:
  - A strategy that trades a few times a month on a metric with 3 cycles of history cannot be validated in any reasonable time. Cycle metrics can at most act as a prior on exposure (e.g. scale down when MVRV-Z or NUPL is in historically extreme territory), with pre-registered thresholds that do not depend on the 2025 outcome.
  - Even then, the 2025 cycle shows the thresholds may never be reached.
- The best-supported use matches the bot's known strength, volatility predictability. Exchange net inflows or transaction counts could be tested as extra regressors in its existing volatility model, under the same pre-registration discipline. The expected gain is small.
- The most likely outcome of adding any of these data types to the direction model is no significant improvement, which is consistent with the bot's prior null results on price, volatility and positioning data.

### Gaps
- No study was found that tests any of these data types under realistic constraints for a small spot bot: daily bars, few trades, CEX.IO fees and spreads, and point-in-time data.
- I could not confirm whether CEX.IO's own BTC price tracks Coinbase or Binance closely enough for a premium signal computed on those venues to transfer.
- The network restrictions blocked reading full texts of the key ETF-flow papers (Lim; Fabus et al.) and the arXiv on-chain-flow paper. Their exact specifications and robustness checks remain unverified.
