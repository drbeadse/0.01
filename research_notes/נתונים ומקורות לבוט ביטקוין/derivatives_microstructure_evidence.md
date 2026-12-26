# Do crypto-derivatives and market-microstructure data predict BTC returns, volatility or execution quality, and at what horizons?

Method and access note: the evidence was collected on 2026-12-12 with web search only. Direct page fetches were blocked in this session (bis.org, arxiv.org and ideas.repec.org failed DNS resolution under the session's network policy). Most findings below therefore come from search-engine summaries of abstracts, working-paper pages and industry articles, not from reading full texts. Exact coefficients, t-statistics and horizons should be checked in the original papers before anyone relies on them. "Weak" marks single-paper, pre-2018, unreviewed or blog-grade evidence.

Prior from the bot's own pre-registered tests (given by the requester, not re-derived here): there was no daily or weekly direction edge from 10 Binance positioning measures over 2020-09 to 2025-12 (best |t| = 1.83 against a Bonferroni bar of 3.14), and none in the 2025-12 to 2026-12 vault period. A HAR model of realized vol is strongly predictive (hit rate 67% vs a 53% base rate, t = 5.6 out of sample). Binance funding carry averaged 11.6%/yr since 2020, but only 3-5% in 2025-2026.

## 1. Perpetual funding rates, futures basis (premium, term structure, CME basis) and cash-and-carry returns

### Takeaway
The strongest peer-reviewed result is that high crypto carry (futures/perp premium over spot) predicts a higher chance of a price crash and moves with the price of crash insurance. That is a tail-risk signal, not a reliable predictor of mean daily or weekly direction. Direct tests of funding as a direction signal find tiny R² (about 0.003 at the 8-hour horizon) or mixed signs.

Carry is a real, large return source, but only for someone who can hold spot and short the perp or future. Carry yields have compressed sharply since 2024 (CME basis about 25% at its 2024 peaks, about 5% by 2026, roughly the risk-free rate). A spot-only, no-short bot cannot harvest it.

### Cited Findings
- **"Crypto Carry" (Schmeling, Schrimpf, Todorov): definition and size.** Carry is the futures-spot gap. It averages above 10% a year, sometimes exceeds 40% a year, and varies strongly over time. That is much larger than carry in equities, fixed income, currencies or commodities. — [BIS WP 1087](https://bis.org/publ/work1087.htm); published as [Management Science 72(12) 2026, doi 10.1287/mnsc.2024.05069](https://pubsonline.informs.org/doi/10.1287/mnsc.2024.05069); [CEPR DP20719, Oct 2025](https://cepr.org/publications/dp20719)
- **Drivers of carry.** The variation comes mainly from a volatile convenience yield. Its sources are demand from smaller, trend-chasing investors who want leveraged upside, and scarce arbitrage capital (cash-and-carry is risky in drawdowns, and regulation and margin frictions limit it). Interest-rate differentials explain very little. — [BIS WP 1087](https://bis.org/publ/work1087.htm); [Management Science](https://doi.org/10.1287/mnsc.2024.05069)
- **Predictive result.** High crypto carry predicts future price crashes. Rising carry usually comes with a rising price of crash-risk insurance (option-implied). The exact horizon, coefficients and out-of-sample status could not be verified because the PDF was not reachable. — [BIS WP 1087 summary](https://www.bis.org/publications/working-paper-1087-crypto-carry)
- **Carry profitability has compressed sharply since 2024.** — [arXiv 2510.14435, "Cryptocurrency as an Investable Asset Class: Coming of Age"](https://arxiv.org/pdf/2510.14435)
- **Pre-2022 in-sample carry Sharpe ratios were extreme.** A CMU-hosted working paper, "The crypto carry trade", reports in-sample annual Sharpe ratios of 7 to 10 for long spot / short perpetual (earning funding). The search tool attributed it to Schmeling et al., but the file sits on a CMU faculty page, so authorship is unverified. These are in-sample, pre-compression figures. — [CMU working paper](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- **"Fundamentals of Perpetual Futures" (He, Manela, Ross, von Wachter).** The mean deviation of perpetual prices from the no-arbitrage benchmark is modest and statistically insignificant. A BTC perp-vs-spot arbitrage strategy earns a Sharpe of about 1.8 under retail-level trading costs and up to 3.5 for highly active market makers. For BTC, price convergence contributes more of the return than funding payments in most years. The strategy requires shorting the perp. — [arXiv 2212.06888](https://arxiv.org/pdf/2212.06888)
- **Funding as a direction signal is weak (old evidence).** A BitMEX funding study found a weak negative link between funding and next 8-hour BTC returns, with R² = 0.003. Weak: old, blog-grade. — [Fulgur Ventures, Medium](https://medium.com/@fulgur.ventures/bitcoin-funding-rates-and-price-predictability-27ce95535af1)
- **A practitioner backtest found the opposite of the contrarian story.** Over about 6.7 years of BTC data, extreme funding readings were associated with better, not worse, forward returns, and the strategy was judged not viable after fees. Weak: blog. — [tradingstrategies.work](https://tradingstrategies.work/blog/funding-rate-signal-btc-backtest)
- **Contrarian claims are mostly unsupported.** Claims that extreme positive funding (above about 1% per 8 hours) "often precedes reversals" come from unrigorous practitioner material without methodology. — [yellow.com](https://yellow.com/learn/how-to-read-funding-rates-crypto-reversals)
- **Granger causality from 2019 (weak).** An older arXiv study fitted GARCH to BitMEX funding and reported Granger causality between funding and BTC perpetual prices. Weak: 2019 sample, single paper. — [arXiv 1912.03270](https://www.arxiv.org/abs/1912.03270)
- **CME basis compression.** Per Galaxy Research, the annualized CME basis approached about 25% during 2024 surges, fell to about 10% by May 2025, and later to about 4.8%, which is minimal excess over T-bills. — [Startup Fortune, citing Galaxy](https://startupfortune.com/hedge-funds-dump-bitcoin-etfs-as-the-futures-basis-trade-dries-up/); [TradingView/Crypto Briefing](https://www.tradingview.com/news/cryptobriefing:355811827094b:0-hedge-funds-unwind-bitcoin-basis-trade-as-cme-net-shorts-fall-89/)
- **Basis-trade unwind.** Nine firms cut about 68,000 BTC of spot-ETF exposure between September 2025 and June 2026, and CME net shorts fell 89%. A newsletter estimates institutional breakeven at about 5% after financing, fees and friction (weak). — [TradingView/Crypto Briefing](https://www.tradingview.com/news/cryptobriefing:355811827094b:0-hedge-funds-unwind-bitcoin-basis-trade-as-cme-net-shorts-fall-89/); [Hekaton Substack](https://hekatontrading.substack.com/p/btc-spot-etf-and-the-end-of-the-basis)

### Inferences
- The literature agrees with the bot's prior. Funding/basis show no robust mean-direction edge at daily/weekly horizons, and carry has decayed: the bot's measured 11.6%/yr dropping to 3-5% in 2025-2026 matches the CME basis falling from about 25% to about 5%.
- The one well-supported predictive use is tail risk. High carry or funding raises crash probability. A t-test on mean next-day or next-week return (what the bot ran) can miss an effect on the left tail. If the bot tests this at all, the pre-registered target should be drawdown or crash probability (for example, P(return < -10% within N days)) or realized downside vol, not mean return. A spot-only bot could act on that only by cutting exposure, never by shorting.
- Carry is not actionable for this account: no shorts, no perps, no leverage.

### Gaps
- Could not read the "Crypto Carry" full text. Missing: the crash definition, horizon, effect size (for example, change in crash probability per 10 percentage points of carry), and whether there is any out-of-sample or post-publication test.
- Found no peer-reviewed paper testing BTC funding as a daily/weekly direction predictor after 2021 with out-of-sample validation.
- Found no rigorous study of term-structure slope (front vs back quarterlies) as a BTC return or crash predictor.

## 2. Open interest changes, liquidations (cascades, liquidation maps), long/short ratios and taker buy/sell volume

### Takeaway
There is no rigorous, replicated evidence that OI changes, long/short ratios (top traders or all accounts) or taker buy/sell ratios predict BTC daily/weekly direction. The material is mostly dashboards, heuristics and in-sample blog backtests.

Liquidation cascades are well documented after the fact, including the record October 10, 2025 event. 2026 preprints find that early-warning signals are "population-level" and cannot reliably warn of an individual crash. Post-cascade return evidence (K33) rests on very small samples.

### Cited Findings
- **No rigorous study found on long/short or taker ratios.** Available material is dashboards and an informal, parameter-optimized in-sample backtest of a taker buy/sell rule. — [Substack taker-ratio backtest](https://cryptocoffeeshop.substack.com/p/understanding-and-analysis-of-the); [Coinfuty long/short dashboard](https://www.coinfuty.com/bitcoin-long-short-ratio)
- **The "crowded-long" threshold is folklore.** Coinfuty's "crowded long" threshold of 1.3 for the taker ratio, said to mark local tops, is a heuristic with no study behind it. — [Coinfuty](https://www.coinfuty.com/bitcoin-long-short-ratio)
- **Volume alone has little predictive power in crypto.** Predictive results come only from a returns-volume interaction (reversal) strategy (Bianchi and Dickerson). — [CXO Advisory summary](https://www.cxoadvisory.com/technical-trading/predicting-crypto-asset-returns-with-past-returns-volume/)
- **2026 survey on short-horizon microstructure effects.** Effects such as order-flow imbalance create exploitable autocorrelation at short horizons, but there is "no peer-reviewed evidence" that it survives aggregation to monthly returns. — [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071)
- **Early warnings for liquidation cascades are event-heterogeneous.** A study of seven BTC perpetual liquidation cascades finds early-warning signals differ by event. The compression it found is a population-level precursor, not a reliable alarm for a specific crash. Taker-flow variance fell before six of seven cascades, but too weakly to predict an individual crash. Cascades that build up through absorbed stress may leave a signal; abrupt external shocks may not. Weak: single-author preprint, July 2026, unreviewed. — [arXiv 2607.27070](https://arxiv.org/abs/2607.27070); [CryptoSlate coverage](https://cryptoslate.com/new-bitcoin-study-shows-the-strongest-recurring-liquidation-warning-signs-cannot-warn-of-an-individual-crash/)
- **October 10, 2025 scale.** About $19B was liquidated in 24 hours, described as the largest forced deleveraging in crypto history, with about 1.6M accounts force-closed. Hyperliquid's auto-deleveraging (ADL) closed about $2.0-2.1B of positions within minutes, and Binance and other venues also activated ADL. Paper-level reconstructions, not audited exchange data. — [ResearchGate CeFi/DeFi comparison](https://www.researchgate.net/publication/404288266_Same_Shock_Same_Assets_Different_Microstructure_A_Comparative_Analysis_of_CeFi_and_DeFi_Venue_Performance_During_the_October_10_2025_Cryptocurrency_Cascade); [arXiv 2607.27070](https://arxiv.org/html/2607.27070v1); [arXiv 2603.15963](https://arxiv.org/html/2603.15963); [arXiv 2512.01112](https://arxiv.org/pdf/2512.01112); [arXiv 2602.15182](https://arxiv.org/pdf/2602.15182)
- **Post-liquidation returns (K33).** Seven long-squeeze events had an average 30-day return of about -10% from the pre-liquidation level. BTC tends to underperform in the 30 days after peak liquidation spikes, with negative median returns. Weak: n = 7, industry research. — [The Block](https://www.theblock.co/post/372115/whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025)
- **OI is a positioning measure, not a directional signal by itself** (practitioner view). — [positioniseverything.net](https://www.positioniseverything.net/can-falling-bitcoin-open-interest-predict-a-btc-crash-how-to-read-the-signal/)

### Inferences
- These sources, the bot's null result on 10 Binance positioning measures (best |t| = 1.83), and the absence of peer-reviewed positive evidence all point the same way: these measures are noise for daily/weekly direction. Any claimed edge in industry content is in-sample or anecdotal.
- Liquidation and OI data describe tail-event conditions: high leverage means fragility. At best they can serve as a vol or tail-risk regime flag, consistent with the carry-crash result in section 1. They do not tell you which way or when the price will move.
- Liquidation maps (estimated liquidation-price clusters) have no academic validation in the sources found. Treat them as unvalidated.

### Gaps
- Found no peer-reviewed, out-of-sample test of top-trader vs all-account long/short ratios for BTC.
- Found no academic test of liquidation-heatmap levels acting as price magnets.
- A search summary mentioned a 2021 peer-reviewed study (Hattori and Ishida) finding that futures trading was not significantly related to futures or spot returns and that the introduction of futures did not cause the late-2017 crash. No source URL could be tied to it, so it is not included as a cited finding.

## 3. Options data: DVOL / implied volatility, volatility risk premium, 25-delta skew, put/call, max pain and gamma exposure

### Takeaway
BTC implied volatility (Deribit) contains some unique information about future realized vol. But early horse-races found it less accurate than HAR or GARCH on realized vol, and recent work finds only small incremental gains when it is added to HAR: a 1.5-3.8% RMSE reduction on hourly data.

The volatility risk premium is large and persistent. DVOL exceeded subsequent 30-day realized vol on about 74% of days in 2022-2026, by a median of about 10 vol points. Harvesting it requires selling options.

There is no peer-reviewed evidence that skew, put/call, max pain or gamma exposure predict BTC daily/weekly direction. Max pain "pinning" is contradicted by recent expiries.

### Cited Findings
- **Deribit IV vs time-series models.** Implied volatility computed from Deribit trades is less accurate than ARMA or HAR-type models for forecasting volatility, but the BTC options market "holds unique information". — [Forecasting bitcoin volatility: evidence from the options market (vLex abstract)](https://law-journals-books.vlex.com/vid/forecasting-bitcoin-volatility-evidence-855595395)
- **Horse-race on BTC spot and options data.** GARCH and EGARCH lead. Option-implied vol "does not forecast future realized volatility well" or adds little to GARCH. Early Deribit sample. — [arXiv 2010.07402, "A Horserace of Volatility Models for Cryptocurrency"](https://arxiv.org/pdf/2010.07402)
- **Recent hourly evidence (Finance Research Letters 2026).** Adding at-the-money IV, alone or with the term-structure slope, to a HAR benchmark reduces forecast RMSE by 1.5%-3.8%. — [ScienceDirect, "Do hourly Bitcoin options forecast risk beyond a HAR benchmark?"](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- **Jumps vs implied vol.** In an extended HAR for BTC futures, jump-induced volatility adds information beyond a BTC implied-vol index (BVIN, not DVOL). — [Springer s40745-024-00517-4](https://link.springer.com/article/10.1007/s40745-024-00517-4)
- **Variance risk premium (Almeida, Grith, Miftachov, Wang).** Using Deribit options from July 2017 to December 2022, the BTC variance risk premium is about 0.14, against about 2% for the S&P 500 (units as reported). The VRP is lower in high-vol states. Negative returns account for 33% of the BTC premium, against about 70-73% of the S&P 500 equity premium; figures differ across paper versions. The sign of the VRP-return relation runs against the positive VRP-return predictability documented for the S&P 500 (Bollerslev, Tauchen, Zhou 2009). — [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2); [Harbourfront Quant summary](https://harbourfrontquant.substack.com/p/return-and-variance-risk-premia-in)
- **DVOL above subsequent realized vol.** From April 2022 to September 2026, DVOL exceeded the subsequent 30-day realized vol on 73.7% of days, with a median gap of about 10.5 vol points. Weak: blog analysis. DVOL spikes (to about 90 in February 2026) show the tail cost of selling vol. — [Athenum blog](https://www.athenum.xyz/blog/realized-vs-implied-volatility/); [MEXC volatility tracker](https://www.mexc.com/crypto-pulse/article/bitcoin-volatility-tracker-168352)
- **Point-in-time snapshot, October 2026.** DVOL was about 38 against 14-day realized vol of about 20%. — [CryptoTicker](https://cryptoticker.io/en/bitcoin-price-prediction-volatility-premium-20-october-2026/)
- **Skew and smile.** BTC options show a nearly symmetric smile and higher risk-neutral skewness than the S&P 500, implying a preference for calls. Attribution between the two linked papers is uncertain. — [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2); [arXiv 2109.02776](https://arxiv.org/abs/2109.02776)
- **Risk-reversal thesis, results unknown.** A 2026 SMU dissertation tests whether Deribit risk-reversal spreads predict BTC returns (daily data, April 2021 to December 2025, 1,723 observations); its conclusions were not visible. — [SMU INK](https://ink.library.smu.edu.sg/etd_coll/887)
- **Realized variance in the cross-section.** Higher realized variance predicts lower subsequent returns across cryptocurrencies, the opposite of the usual risk-return trade-off (Lee and Wang 2024). — [Georgia Tech working paper](https://www.scheller.gatech.edu/directory/research/finance/lee/pdf/crypto_variance_leewang_5feb2024.pdf)
- **Max pain.** Bitfinex called max pain "a distraction" ahead of a record $10.6B expiry. In one June expiry week, BTC traded about $11k below the $72k max-pain level the whole week. Max-pain levels also differ by venue. No systematic study was found. — [Yahoo Finance](https://finance.yahoo.com/markets/options/articles/bitcoin-faces-record-10-6b-163215964.html); [coindesk.cc mirror (weak source)](https://coindesk.cc/bitcoin-options-max-pain-failure-why-friday-s-10b-expiry-may-not-pin-btc-at-72k-71384.html)
- **Gamma exposure.** The dealer-gamma regime story (long gamma damps vol, negative gamma amplifies it) is widely described in trading commentary, but no peer-reviewed BTC test was found. — [publish0x commentary](https://www.publish0x.com/dr-kamran-crypto/the-14-dollars-billion-bitcoin-options-signal-you-are-readin-xgnwdqg); [Zest blog](https://zest.exchange/blog/bitcoin-options-expiry-explained)

### Inferences
- For volatility, DVOL/IV is at best a modest add-on to a HAR model on realized vol. The bot's HAR result (t = 5.6 out of sample) is already the main win. Adding DVOL might give a few percent RMSE improvement, mainly at short horizons, and is worth testing only as an incremental regressor (for example, HAR plus log DVOL), with the pre-registered target being the 1-7 day realized-vol forecast.
- DVOL sits structurally above realized vol. Using DVOL directly as a vol forecast would systematically oversize stops and undersize positions unless it is scaled down. In the cited 2022-2026 sample the median overstatement is about 10 vol points.
- The VRP is a premium earned by option sellers. A spot-only bot cannot collect it. Skew, put/call, max pain and GEX lack credible evidence for daily/weekly direction; treat them as non-actionable.

### Gaps
- Found no peer-reviewed study using DVOL specifically (as opposed to a self-computed Deribit IV or BVIN) for BTC realized-vol forecasting after 2021.
- Found no rigorous test of 25-delta skew or put/call predicting BTC returns (the SMU thesis results are unknown).
- Found no systematic evidence on gamma exposure or expiry effects on realized vol.

## 4. Order book and order flow: depth imbalance, OFI, VPIN, spread, and use for execution

### Takeaway
Order-flow and order-book imbalance predict BTC price changes at seconds-to-minutes horizons, and most of the explanatory power is contemporaneous. Predictability falls when spreads are wide.

One 2026 preprint finds quarter-hour-boundary imbalance forecasting 4-12 hour returns while 1-5 minute imbalances do not. It is a single unreplicated paper.

For execution, crypto evidence confirms an adverse-selection trade-off: limit orders that fill easily tend to lose afterwards, by roughly 0.3-0.7 bp per fill at HFT horizons. VPIN's predictive value is contested even in equities, and no BTC-specific peer-reviewed validation was found.

### Cited Findings
- **OFI patterns on Binance perps (preprint, 2026).** Using Binance Futures perpetual order books and trades at 1-second resolution (January 2022 to October 2025), gradient-boosted models find a mostly monotone OFI-return relation with concavity at extremes. Wide spreads reduce predictability. Tradability was checked with a conservative top-of-book taker backtest and a fixed-depth maker backtest. Numeric results were not retrieved. — [arXiv 2602.00776, "Explainable Patterns in Cryptocurrency Microstructure"](https://arxiv.org/html/2602.00776)
- **Trade flow vs order flow (Silantyev, 2019).** Trade-flow imbalance explains contemporaneous price changes better than aggregate order-flow imbalance. Contemporaneous, not predictive. — [Digital Finance, Springer](https://link.springer.com/doi/10.1007/s42521-019-00007-w)
- **Feature engineering beats deeper networks** for short-term LOB forecasting on crypto exchanges (first-level and five-level order imbalance). — [arXiv 2506.05764](https://arxiv.org/html/2506.05764v2)
- **Hawkes-based BTC mid-price sign forecasting.** A hybrid model from limit-order-book features outperforms a pure Hawkes model in accuracy and simulated trading. — [Springer s10203-026-00570-z](https://link.springer.com/article/10.1007/s10203-026-00570-z)
- **"The Quarter-Hour Effect" (preprint, July 2026).** Order imbalance at quarter-hour openings significantly forecasts 4-12 hour returns in crypto futures. 1- and 5-minute imbalances have negligible predictive power. The effect is negative over the first half hour (short-run reversal), and the 8-hour cell is insignificant. The authors attribute it to periodic algorithmic trading and include out-of-sample tests. Weak: single preprint, no replication. — [arXiv 2607.09426](https://arxiv.org/pdf/2607.09426); [alphaXiv](https://www.alphaxiv.org/abs/2607.09426)
- **Fill probability vs post-fill returns on the Binance BTC perp.** Maker fill likelihood is negatively correlated with post-fill returns. Profitable maker strategies often have to counter-trade the prevailing book imbalance. Adverse selection increases with opposite-side queue size. — [arXiv 2502.18625, "The Market Maker's Dilemma"](https://arxiv.org/pdf/2502.18625)
- **Maker fill markouts on Bybit, Binance USD-M and Hyperliquid (2026).** The average maker fill marks out at about -0.48 bp before rebate: -0.72 bp at the touch and -0.33 bp at the 5th level, with deeper levels filling far less often. Weak: industry research. — [daru.finance](https://daru.finance/research/crypto-adverse-selection)
- **Backtests overstate maker results.** A high-frequency execution simulation on Binance and Hyperliquid found 8-25% fill rates, with fills skewed toward wrong signals, so backtests that assume limit fills overstate performance. Weak: Substack. — [The Microstructure Lab](https://themicrostructurelab.substack.com/p/execution-simulation-for-hf-directional)
- **Fill probability model.** Fill probability is commonly modeled as decaying exponentially with distance from the mid. A maker strategy is profitable only if adverse selection per fill is below the maker rebate. — [arXiv 2409.12721, "Market Simulation under Adverse Selection"](https://arxiv.org/pdf/2409.12721)
- **VPIN.** Easley et al. claimed VPIN predicts short-term toxicity-induced volatility. Andersen and Bondarenko found it has no incremental predictive power for future volatility. No peer-reviewed BTC VPIN jump-prediction study was found. A 2023 paper uses order imbalance (not VPIN) to nowcast BTC crashes. — [NYU Stern paper](https://www.stern.nyu.edu/sites/default/files/assets/documents/con_035928.pdf); [CREATES RP 13-43](https://repec.econ.au.dk/repec/creates/rp/13/rp13_43.pdf); [Springer s11156-023-01148-1](https://link.springer.com/content/pdf/10.1007/s11156-023-01148-1.pdf)
- **BTC spreads on major venues are tiny (Kaiko).** Spreads fell from 2.3 to 1.9 bp on Bitstamp, from over 1 to 0.3 bp on Coinbase, and from 0.4 to 0.1 bp on Kraken. Binance.US BTC-USD spreads neared 3 bp in Q2 2025 as liquidity worsened. BTC 1% market depth was about $500M at the end of Q1 2025. — [Kaiko, Q2 crypto liquidity update](https://www.kaiko.com/resources/q2-crypto-liquidity-update); [Kaiko Q1 2025 report](https://marketing.kaiko.com/hubfs/Kaiko%20Research%20-%20Quarterly%20Report,%20Q1%202025.pdf)

### Inferences
- The predictive horizon of OFI, depth imbalance and VPIN (seconds to minutes) is far below a daily/4h decision cadence. These are not direction inputs for this bot.
- For execution, the economics favor maker orders by a wide margin. The taker fee is 25 bp per side, while measured adverse selection for a resting maker fill is about 0.3-0.7 bp at HFT markout horizons. The real cost of maker-first is non-fill and opportunity cost: the price runs away and the bot either misses the trade or crosses later. The fill-vs-post-fill-return trade-off means fills are biased toward moments when price moves against the order.
- One practical use of book imbalance for a low-frequency bot: when a resting bid is heavily outweighed by sell pressure, the fill is likely but adverse; when the book leans the order's way, a fill is less likely. That could inform how long to wait before falling back to a taker order. The expected gain is a few basis points, an order of magnitude below the fee difference.
- Simple rule implied by the evidence: post a passive limit near the touch referenced to a major-venue mid (Binance or Coinbase), accept some non-fill, and measure realized markouts on CEX.IO fills, since all the adverse-selection numbers above come from Binance, Bybit and Hyperliquid perps, not CEX.IO spot.

### Gaps
- Found no study of order-book microstructure, fill rates or adverse selection on CEX.IO specifically.
- Did not retrieve numeric R², accuracy or backtest P&L from arXiv 2602.00776.
- The quarter-hour effect is unreplicated, and it is unknown whether it exists in spot or on smaller venues.

## 5. Cross-exchange lead-lag, price discovery (Binance, Coinbase, CME, Bitstamp, smaller venues such as CEX.IO) and time-zone/session effects

### Takeaway
Price discovery in BTC is concentrated in the most liquid derivatives venues. In 2019-2020 that was offshore perps (BitMEX, Huobi, OKEx). By 2023-2024, CME futures typically led spot, with an information share of about 0.54-0.56, but leadership varies day to day and flipped to spot during the August 5, 2024 stress. Segmented or smaller exchanges contribute little and follow.

Session effects are robust for volume and volatility: activity and realized variance are concentrated in US hours, and weekends are quieter (weekend volume share 16% in 2024 vs 28% in 2019). Return anomalies by time of day are not persistent.

### Cited Findings
- **Makarov and Schoar (JFE 2020).** Large, recurrent cross-exchange price gaps sometimes persist for weeks, are wider across countries than within them (capital controls), and open and close together across countries. In their price-discovery companion paper, segmented exchanges contribute much less to price discovery, and arbitrage deviations affect later prices for up to about six hours. Pre-2018 sample: dated, but foundational. — [JFE, ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X19301746); [LSE price discovery paper](https://researchonline.lse.ac.uk/id/eprint/100410/1/PriceDiscovery.pdf)
- **Alexander and Heck.** Perpetuals and futures on unregulated Huobi, OKEx and BitMEX were "much the strongest" instruments for price discovery. CME futures and US spot exchanges reacted rather than led, and CME had even less price-discovery influence than Bitfinex, Bitstamp or Coinbase. — [Sussex figshare (J. Financial Stability)](https://sussex.figshare.com/articles/journal_contribution/Price_discovery_in_Bitcoin_the_impact_of_unregulated_markets/23308262)
- **Alexander, Choi, Park and Sohn (Journal of Futures Markets 2020).** BitMEX derivatives lead major spot exchanges. Bid-ask spreads, inter-exchange spreads and relative volumes drive price-discovery shares. — [EconPapers](https://econpapers.repec.org/RePEc:wly:jfutmk:v:40:y:2020:i:1:p:23-43)
- **CME vs Binance, September 2023 to September 2024 (preprint).** CME futures typically lead spot, with information share around 0.54-0.56 during most events, but spot showed clear leadership during the August 5, 2024 event. — [arXiv 2506.08718](https://arxiv.org/abs/2506.08718v1)
- **Frino et al. 2025.** Futures generally lead spot, but leadership fluctuates daily. — [Decrypt summary](https://decrypt.co/322110/professor-coin-how-crypto-derivatives-have-impacted-digital-markets)
- **Wilshire Phoenix (SEC filing, 2021).** CME futures contribute more to price discovery than related spot markets (an advocacy context). — [SEC exhibit](https://www.sec.gov/rules/sro/nysearca/2021/34-93445-ex3a.pdf)
- **K33, June 2020 to April 2021.** Among spot venues, Binance's stablecoin pair dominated price discovery and Coinbase followed. Critics note that CME-leads studies often exclude stablecoin volumes. — [K33](https://k33.com/research/archive/articles/the-regulated-tail-that-wags-the-honey-badger); [Cointelegraph](https://cointelegraph.com/news/study-finds-cme-drives-bitcoin-price-but-it-excludes-stablecoin-volumes)
- **Kaiko on CEX.IO depth (Q1 2025).** Per a search summary of Kaiko's Q1 2025 report, "CEX.IO, Kraken, and Coinbase" were the most liquid BTC markets, together over 60% of market depth. This likely refers to BTC-fiat pairs. It is a secondary reading and could not be verified. Kaiko's Q2 2025 ranking scored Binance as the overall liquidity leader. — [Kaiko Q1 2025 report](https://marketing.kaiko.com/hubfs/Kaiko%20Research%20-%20Quarterly%20Report,%20Q1%202025.pdf); [Kaiko Q2 2025 exchange ranking](https://marketing.kaiko.com/hubfs/Case%20Studies%20+%20Data%20Gudies/June%202025%20---%20Exchange%20Ranking%20Report%20%20(1).pdf)
- **Weaker arbitrage flow in 2025.** Kaiko's "Inter-Exchange Flow Pulse" declined sharply in 2025, signaling reduced arbitrage activity between venues. When activity runs hot relative to depth, price impact jumps non-linearly. — [Kaiko, understanding CEX liquidity data](https://www.kaiko.com/resources/understanding-centralized-exchange-liquidity-data)
- **Weekend volume share.** Weekend share of BTC volume hit a record low of 16% in 2024, down from 28% in 2019. Kaiko calls the decline a multi-year trend "exacerbated by ETFs". — [The Block](https://www.theblock.co/news/markets/2024-02-27-bitcoin-weekend-trading-279353); [Kitco citing Kaiko](https://www.kitco.com/news/article/2024-07-02/bitcoin-etfs-have-fundamentally-changed-crypto-trading-landscape-kaiko)
- **US-hours concentration (Kraken data).** The US-hours share of daily realized variance was 50.6% in 2022-2025. The weekend/weekday vol ratio fell from 0.96 (2016) to 0.60 (2024) and 0.64 (2025). No sharp break shows at the CME futures (2017) or spot-ETF (2024) launches. Attribution is via a search summary and the exact underlying source is uncertain. — [CryptoSlate](https://cryptoslate.com/crypto-never-closes-but-bitcoin-ethereum-xrp-and-solana-now-move-on-wall-street-time/); [CME Group, 24/7 article](https://www.cmegroup.com/articles/2026/aligning-cryptocurrency-derivatives-with-spot-markets-measuring-the-247-trading-opportunity.html)
- **Intraday academic evidence.** Realized vol is highest at the opens of the three major stock markets (Eross et al. 2019). Time-of-day return anomalies exist but are not persistent across time (Baur et al. 2019, more than 15M observations across 7 exchanges). NYSE sessions lead BTC activity, which drops at 21:00 GMT (Jahanshahloo, Corbet, Oxley 2022). Systematic hour-of-day and day-of-week periodicity in vol and volume means GARCH benefits from modeling it (arXiv 2109.12142). BTC risk is lower on weekends and higher early in the week (Kinateder and Papavassiliou 2021). — [Soton eprints](https://eprints.soton.ac.uk/429352/); [UWA repository](https://research-repository.uwa.edu.au/en/publications/bitcoin-time-of-day-day-of-week-and-month-of-year-effects-in-retu/); [Cardiff ORCA](https://orca.cardiff.ac.uk/151082/1/1-s2.0-S1544612322003269-main.pdf); [arXiv 2109.12142](https://arxiv.org/pdf/2109.12142v2.pdf); [EconPapers FRL](https://econpapers.repec.org/RePEc:eee:finlet:v:31:y:2019:i:c:p:78-92)

### Inferences
- CEX.IO is almost certainly a price follower relative to Binance, Coinbase and CME. Its quotes can be briefly stale after moves on lead venues, and resting limit orders on a follower venue get picked off by arbitrageurs when a lead venue moves first. That is the main microstructure risk for maker-first execution there. Setting and refreshing limit prices from a lead-venue reference mid reduces it.
- Lead-lag gaps are seconds to minutes (at most hours, in Makarov and Schoar's older sample). They are not a daily/4h direction signal for this bot.
- Session effects are useful for vol and execution, not direction. Vol and depth are higher in US hours and lower on weekends. HAR and vol forecasts could add day-of-week and session terms, and maker orders are more likely to fill during US hours. Weekend gaps and thin books mean fill quality and stop slippage are worse on weekends.

### Gaps
- Found no study measuring CEX.IO's information share or its lag behind lead venues.
- The Kaiko claim about CEX.IO depth is from a search summary and needs verification against the report.
- Post-2024 multi-venue price-discovery studies (CME, ETF and spot together) are thin; the one found covers Binance vs CME only, September 2023 to September 2024.

## 6. Realized-volatility forecasting (HAR, GARCH, implied-vol based) and its use for sizing and risk

### Takeaway
BTC volatility is robustly forecastable. HAR-type models on intraday realized variance generally beat daily-return GARCH, by about 25% on QLIKE in one replication, though some studies favor GARCH depending on sample, frequency and loss function. Implied vol adds a little at short horizons.

Using vol forecasts for sizing (vol targeting) clearly cuts realized volatility. Sharpe gains are uncertain: one BTC preprint shows Sharpe rising from 0.75 to 1.12, while another crypto study finds a significant vol reduction but no significant Sharpe gain. Cross-asset evidence says vol-targeting Sharpe gains concentrate in equities.

### Cited Findings
- **HAR vs GARCH (weak replication).** HAR-RV on 288 five-minute returns a day beats GARCH and GJR-GARCH by about 25% on QLIKE, attributed to intraday information. Weak: GitHub replication project. — [GitHub btc-realized-volatility](https://github.com/tonykark1/btc-realized-volatility)
- **Conflicting results.** Some papers find HAR superior to GARCH for BTC realized vol. Others find GARCH(1,1) more often achieving lower RMSE, and the Deribit horse-race found GARCH and EGARCH leading. — [arXiv 2010.07402](https://arxiv.org/pdf/2010.07402); [ResearchGate, "Forecasting volatility of Bitcoin"](https://www.researchgate.net/publication/354648039_Forecasting_volatility_of_Bitcoin); [Taylor and Francis 2025, ML vs volatility models](https://www.tandfonline.com/doi/full/10.1080/1351847X.2025.2553053)
- **Lagged realized variance and jumps.** The 1-day lagged realized variance and jump estimators significantly increase future realized variance across forecast horizons (2019). — [arXiv 1912.05228](https://arxiv.org/pdf/1912.05228v3.pdf)
- **Implied vol adds at short horizons.** Adding ATM IV and term slope to HAR on hourly data cuts RMSE by 1.5-3.8% (FRL 2026). — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- **Periodicity.** Modeling intraday and weekly periodicity "substantially" improves GARCH vol forecasts for BTC and ETH on Coinbase Pro and Binance. — [arXiv 2109.12142](https://arxiv.org/pdf/2109.12142v2.pdf)
- **Vol targeting in equities (Moreira and Muir).** Volatility-managed portfolios raise Sharpe ratios and alphas. — [NBER w22208](https://www.nber.org/system/files/working_papers/w22208/w22208.pdf)
- **Vol targeting across assets.** The Sharpe impact is negligible for bonds, currencies and commodities, and concentrated in equities. — [ResearchGate, "The Impact of Volatility Targeting"](https://www.researchgate.net/publication/328870981_The_Impact_of_Volatility_Targeting)
- **BTC routing-based vol control (preprint, 2026).** Return went from 29.56% to 30.81%, realized vol from 39.57% to 27.43%, and Sharpe from 0.747 to 1.123. Weak: single preprint, and the method is more elaborate than plain vol targeting. — [arXiv 2608.10375](https://arxiv.org/html/2608.10375v1)
- **Crypto portfolio optimization (MDPI 2026).** Vol reduction of about 19% is significant, but the Sharpe improvement is not (bootstrap p = 0.367). — [MDPI Risks 14(11):256](https://www.mdpi.com/2227-9091/14/11/256)
- **Volatility predicts lower returns.** Higher realized variance predicts lower subsequent crypto returns (cross-section). — [Lee and Wang 2024](https://www.scheller.gatech.edu/directory/research/finance/lee/pdf/crypto_variance_leewang_5feb2024.pdf)

### Inferences
- The bot's HAR result (67% hit vs 53% base, t = 5.6 out of sample) matches the literature: vol forecasting is the one robust predictive use of this data family. The literature suggests modest add-ons: intraday RV inputs, a jump component, session and day-of-week periodicity, and possibly a DVOL term.
- For a spot-only, long-or-flat bot, vol forecasts are most useful for position sizing (scale exposure down when forecast vol is high), stop and limit-offset distances, and trade frequency gating. Expect a reliable cut in realized vol and drawdowns, with only uncertain Sharpe gains. The cross-sectional finding that high variance precedes lower returns gives mild support to de-risking in high-vol regimes.
- Vol forecasts do not tell direction. A vol-targeted long-only sleeve still inherits BTC's direction risk.

### Gaps
- Could not retrieve peer-reviewed BTC-specific out-of-sample R² for HAR (for example, Mincer-Zarnowitz R²) on daily vs weekly horizons for 2022-2026.
- Found no rigorous BTC vol-targeting study with transaction costs at a few-trades-per-month rebalance frequency.

## 7. Synthesis: what is robust for direction, volatility and execution; magnitudes and decay; and actionability for a small spot-only CEX.IO bot (maker 0%, taker 0.25%, daily/4h bars)

### Takeaway
- **Direction (daily/weekly):** no derivatives or microstructure measure has robust, replicated, out-of-sample predictive power for BTC. The best-documented effects are a tail-risk link (high carry predicts crashes) and short-horizon microstructure effects (seconds to hours) that do not survive aggregation or costs at daily/weekly scale.
- **Volatility:** strongly and robustly predictable (HAR, GARCH, with small IV add-ons).
- **Execution:** microstructure matters at seconds-to-minutes scale. For this account it matters mostly as maker-vs-taker choice and adverse-selection awareness, not as alpha.
- **Decay since 2021-2024:** carry and basis yields fell from about 25% (2024 peaks) to about 5% (2026). Price-discovery leadership shifted from offshore perps toward CME and back by episode. Weekend liquidity and vol fell.

### Cited Findings
- **Direction.** Funding R² is about 0.003 for 8-hour returns, and practitioner backtests give contradictory signs. There is no peer-reviewed long/short or taker-ratio evidence, and no peer-reviewed evidence that short-horizon microstructure autocorrelation survives aggregation to monthly returns. — [Fulgur Ventures](https://medium.com/@fulgur.ventures/bitcoin-funding-rates-and-price-predictability-27ce95535af1); [tradingstrategies.work](https://tradingstrategies.work/blog/funding-rate-signal-btc-backtest); [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071)
- **Tail risk.** High carry predicts crashes and moves with crash-insurance prices (Management Science 2026). Liquidation-cascade warnings are population-level only (preprint). — [BIS WP 1087](https://bis.org/publ/work1087.htm); [arXiv 2607.27070](https://arxiv.org/abs/2607.27070)
- **Volatility.** HAR beats GARCH by about 25% QLIKE in one replication, and IV adds a 1.5-3.8% RMSE improvement on hourly data. — [GitHub](https://github.com/tonykark1/btc-realized-volatility); [ScienceDirect FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- **Execution.** Maker fills carry about -0.3 to -0.7 bp adverse selection at HFT markouts, and fill likelihood is negatively related to post-fill returns. — [daru.finance](https://daru.finance/research/crypto-adverse-selection); [arXiv 2502.18625](https://arxiv.org/pdf/2502.18625)
- **Decay.** CME basis about 25% → about 10% (May 2025) → about 4.8%. Carry profitability compressed sharply since 2024. — [TradingView/Galaxy](https://www.tradingview.com/news/cryptobriefing:355811827094b:0-hedge-funds-unwind-bitcoin-basis-trade-as-cme-net-shorts-fall-89/); [arXiv 2510.14435](https://arxiv.org/pdf/2510.14435)

### Inferences

Actionability matrix for this bot (spot-only, no shorts, no leverage, few trades a month, daily/4h bars):

| Data type | Direction | Volatility / tail risk | Execution | Verdict for this bot |
|---|---|---|---|---|
| Funding / basis / carry | No robust edge; the bot's own null result agrees | Yes, as a crash-risk flag (peer-reviewed) | No | Optional de-risking overlay only, tested on drawdown probability. The carry return itself needs shorts. |
| OI, liquidations, long/short, taker ratio | No evidence; the bot's null result agrees | Weak regime or fragility flag | No | Drop as direction inputs. |
| DVOL / IV / VRP | No | Small add-on to HAR; DVOL overstates realized vol by about 10 points median | No | Test DVOL as an incremental HAR regressor. The VRP is not harvestable spot-only. |
| Skew, put/call, max pain, GEX | No credible evidence | Unvalidated | No | Ignore. |
| OFI, depth imbalance, VPIN, spread | Only seconds to minutes (one unreplicated 4-12h preprint) | Short-horizon only | Yes, marginally | Use only to time or decide maker-vs-taker fallback. The gain is a few bp vs a 25 bp fee difference. |
| Cross-exchange lead-lag | Seconds to minutes | No | Yes | Reference Binance/Coinbase mid when pricing CEX.IO limit orders to avoid being picked off. |
| Session / weekend | No persistent return anomaly | Yes, vol is US-hours heavy and weekends quieter | Yes | Add session and day-of-week terms to vol models; prefer US-hours order placement; treat weekends as thin. |
| HAR / GARCH vol forecast | No | Yes, robust | Indirect (offsets, stops) | Core use: sizing, stop and offset width, and gating trades. |

- **Fee arithmetic.** A taker round trip costs 0.50%. Any direction signal would need an expected edge well above that per trade. None of the derivatives or microstructure literature shows daily/weekly edges of that size out of sample. The maker 0% fee is worth about 25 bp per side, an order of magnitude larger than microstructure adverse selection (about 0.5 bp) or any OFI timing gain. The dominant execution decision is how long to wait for a maker fill before crossing, and the dominant risk is non-fill on the moves that matter.
- **Mean vs tail tests.** The bot's pre-registered tests targeted mean direction. The literature's best-supported derivatives signal (carry → crash) is about tails. A fair final test would pre-register a tail or drawdown target, with acceptance requiring out-of-sample survival given how few crash events there are.

### Gaps
- Typical hit rates and Sharpe improvements for derivatives-based direction signals after 2021 could not be sourced from peer-reviewed out-of-sample work; such numbers mostly come from in-sample blogs.
- No CEX.IO-specific microstructure, fill-rate or price-discovery evidence was found.
- Full texts (BIS, arXiv, RePEc) could not be fetched, so specific coefficients, horizons and robustness tables from the key papers ("Crypto Carry", "Fundamentals of Perpetual Futures", arXiv 2602.00776, arXiv 2506.08718) remain unverified.
