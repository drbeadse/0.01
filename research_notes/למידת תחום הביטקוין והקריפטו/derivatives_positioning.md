# Derivatives and positioning signals: funding, basis, open interest, liquidations, long/short, options implied volatility, skew and term structure (beyond the uses that already failed)

Scope and method. Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`). This note builds on `research_notes/נתונים ומקורות לבוט ביטקוין/derivatives_microstructure_evidence.md` and does not repeat it. It looks only for uses that differ from what already failed: funding/premium as a core filter, and the 10 Binance positioning metrics as a direction source. It looks for tail risk, crash prediction, volatility, regime and sizing uses, and for which data is free with history versus forward-only.

Access limits (important for the report writer):
- WebFetch could not reach any paper host in this session: bis.org, arxiv.org, ideas.repec.org, econpapers, andrew.cmu.edu, openaccess.city.ac.uk, ink.library.smu.edu.sg and insights.deribit.com all failed DNS under the session's network policy. Every literature finding below therefore comes from search-engine summaries of abstracts, working-paper pages and industry articles, not from full texts. Coefficients and horizons that were not visible are listed under Gaps.
- The shared web-search budget ran out near the end. Planned look-ups on Ackerer-Hugonnier-Jermann, the MerQube/Kaiko options-risk report and Amberdata's deleveraging analysis were not done.
- data.binance.vision was reachable. Its coverage claims below were verified directly with S3 listings and sample downloads on 2026-12-16.

Grades follow charter section 6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence (lore).

Base rates for power, computed here (descriptive only; no signal was looked at). From the daily closes in `BTC_Bot_Live/data/research_cache/rv.csv`, 2020-09-01 to 2026-12-09 (2,291 days):
- 7-day minimum return below −10%: 10.1% of days, about 43 independent episodes.
- 14-day minimum below −15%: 9.7% of days, about 24 episodes.
- 30-day minimum below −20%: 11.3% of days, about 15 episodes.
- 1-day return below −7%: 1.6% of days, about 35 episodes.

In the BVOL era alone (2023-06-20 onward), the 7-day/−10% rate is 6.5% (about 17 episodes) and the 30-day/−20% rate is 7.9% (about 7 episodes). Any tail test on derivatives data is therefore working with roughly 7 to 45 independent events.

## 1. Funding/basis extremes and subsequent drawdowns or squeezes: is the evidence about tails rather than mean direction?

### Takeaway
Yes. The only peer-reviewed predictive result for carry is about the left tail: high carry (futures/perp premium over spot) predicts crashes and moves with the price of crash insurance. The mirror image, long negative-funding regimes followed by squeezes and smaller drawdowns, rests on industry counts with about six episodes. Both are in-sample, carry has compressed sharply since the spot ETFs (2024), and none of it gives a mean-direction edge. That matches the bot's own null result for funding/premium as a core filter.

What is still untested is the narrower tail claim: does carry add crash information beyond trend state and HAR volatility, measured on a tail target rather than on mean return?

### Cited Findings
- **"Crypto Carry" (Schmeling, Schrimpf, Todorov).**
  - Published as BIS WP 1087 (April 2023, revised October 2025), CEPR DP 20719, and Management Science 72(12), 2026.
  - High crypto carry predicts future price crashes. A rise in carry "typically goes hand in hand with a rise in the price of crash risk insurance".
  - In the regressions, larger carry is associated with a higher price of crash risk over the next one to three months.
  - Carry averages above 10% a year. Across exchanges it averaged about 7% a year from April 2019 to July 2024.
  - The paper also documents "excess volatility" of crypto futures relative to spot.
  - The main drivers are trend-chasing, attention-driven small investors seeking leveraged upside, and scarce, risky arbitrage capital.
  - Grade [P]: peer-reviewed but in-sample. No out-of-sample test was visible, and the full text was unreachable.
  - Sources: [BIS WP 1087 page](https://www.bis.org/publications/working-paper-1087-crypto-carry); [Management Science, doi 10.1287/mnsc.2024.05069](https://pubsonline.informs.org/doi/references/10.1287/mnsc.2024.05069); [CEPR DP 20719 (IDEAS)](https://ideas.repec.org/p/cpr/ceprdp/20719.html)
- **Unverified number from the same paper.** A secondary summary says a 10% rise in standardised carry is linked to liquidations of short futures equal to about 22% of open interest in the following month. It could not be checked against the paper, and the direction (short liquidations after high carry) needs confirmation. Grade [?]. — [Trading Strategy docs](https://tradingstrategy.ai/docs/learn/carry-trade.html)
- **Carry fell after the spot ETFs.** After the US spot ETF launch, average crypto carry fell about 3 percentage points across exchanges and about 5 more on CME. This is a secondary summary of the BIS paper. Grade [P]. — [BSIC](https://bsic.it/carry-trading-dynamics-in-cryptocurrency-markets/)
- **"The Crypto Carry Trade" (Christin, Routledge, Soska, Zetlin-Jones; CMU working paper, August 2022).** In-sample annual Sharpe ratios of 7 to 10 for the perpetual carry trade. A 2026 SEC comment letter cites a Sharpe of 8.76 for the BTC-USDT carry trade in that sample. This confirms the authorship left open in the earlier note. Grade [P]: in-sample, pre-compression, needs a short perp. — [CMU working paper](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf); [SEC comment letter](https://www.sec.gov/comments/S7-2026-21/s7202621-1011079-3235289.pdf)
- **"Fundamentals of Perpetual Futures" (He, Manela, Ross, von Wachter; v6, August 2024).**
  - Perp deviations from the no-arbitrage price are much larger than in currency markets, comove across cryptocurrencies, and shrink over time as markets develop.
  - The mean deviation is modest and statistically insignificant.
  - A BTC divergence strategy earns a Sharpe of about 1.8 at retail costs and up to 3.5 for active market makers.
  - None of the excerpts said the deviation predicts spot returns.
  - Grade [P], with decay noted by the authors themselves.
  - Source: [arXiv 2212.06888](https://arxiv.org/abs/2212.06888)
- **K33 on negative-funding regimes (2026).**
  - The 30-day average BTC funding was negative for 67 consecutive days, the longest this decade.
  - Buying during negative-funding regimes "won" 83-96% of the time over 30-360 day horizons, against 55-75% on random dates.
  - All six comparable regimes since 2018 were positive at 90 days, and average maximum drawdowns were lower.
  - Grade [P], weak: n = 6, overlapping windows, in-sample, from a firm that publishes market commentary.
  - Sources: [The Block, 2026-05-06](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182); [The Block, 2026-04-15](https://www.theblock.co/news/markets/2026-04-15-bitcoin-breakout-odds-rise-negative-funding-streak-mirrors-bottoming-regimes-k33-397531)
- **VanEck figure.** A VanEck figure relayed by KuCoin gives an average 30-day return of 11.5% during negative-funding periods against 4.5% overall. Grade [?]: no method, secondary relay. — [KuCoin](https://www.kucoin.com/news/flash/bitcoin-funding-rate-turns-negative-as-spot-buyers-push-btc-up-1-2)
- **Glassnode's caveat.** Negative funding means shorts outweigh longs and can fuel a squeeze, but "does not guarantee a reversal on its own". — [CoinMarketCap citing Glassnode](https://coinmarketcap.com/academy/article/bitcoin-funding-rates-hit-lowest-since-2023-as-price-climbs-glassnode-reports)
- **Leverage-versus-price divergence (K33).** A K33 analyst warned that rising leverage diverging from price "has historically preceded negative price action": six of the comparable regimes saw continued declines over the next month, averaging −16% over 30 days. Grade [P], weak: n = 6. — [CoinMarketCap](https://coinmarketcap.com/academy/article/bitcoin-derivatives-flash-warning-as-leverage-climbs)
- **Leverage before October 10, 2025.**
  - Amberdata says leverage built faster than price before the crash, which it calls "a classic fragility indicator" (practitioner argument, [?]).
  - FTI Consulting notes that BTC/ETH perp open interest was elevated beforehand and that much of the exposure sat on unified-margin venues.
  - Auto-deleveraging (ADL) closed some of the best-hedged shorts. Afterward, OI was down more than 40% from the October highs.
  - Sources: [Amberdata blog](https://blog.amberdata.io/leverage-liquidations-the-31b-deleveraging); [FTI Consulting](https://fticonsulting.com/insights/articles/crypto-crash-october-2025-leverage-met-liquidity)
- **Already known, not re-tested here.** Funding as a direction predictor is weak (BitMEX R² about 0.003 at 8 hours) and practitioner backtests disagree on sign. The bot's funding/premium core filter failed. Grade [N] for direction and core-filter use. — earlier note, [Fulgur Ventures](https://medium.com/@fulgur.ventures/bitcoin-funding-rates-and-price-predictability-27ce95535af1)

### Inferences
- **The literature points to an asymmetric, tail-shaped relation:**
  - High carry goes with a fatter left tail (crash).
  - Deeply and persistently negative funding goes with a fatter right tail (squeeze) and shallower drawdowns.
  - Mean-return t-tests, which the bot ran, dilute both effects, because most days sit in the middle deciles where nothing happens.
- **What a materially different test looks like:**
  - The target is a tail event: the probability of a 7-day minimum below −10%, forward 30-day maximum drawdown, or CVaR. It is not mean return.
  - The signal is used only in the extreme decile.
  - The test asks whether carry adds information conditional on the state V7ns is already in (long, in an uptrend). High carry mostly happens in uptrends, when V7ns is already long, so the useful question is: "Given V7ns is long, does extreme carry raise crash odds enough to justify cutting exposure?"
- **Power is the binding constraint.** Since 2020-09 there are only about 15-43 independent crash episodes, depending on the definition (computed above). A pass should need a pre-registered event definition, block-bootstrap or exact inference, and forward confirmation.
- **Decay.** Carry fell about 3-8 points after the ETFs, and the CME basis fell from about 25% to about 5% (earlier note). The 2020-2023 extremes (+40-60% a year) may not recur, so a percentile signal fitted on 2020-2022 could fire rarely afterwards. Expanding-window percentiles help.
- **Fit to this bot.**
  - A spot-only bot can act on a left-tail flag only by cutting exposure, and on a right-tail flag only by not cutting (or by re-entering sooner) within V7ns's cap.
  - At about 85 USD with a 0.00026 BTC minimum (about 13-25 USD), exposure moves in steps of about 15-30% of equity. Only coarse binary overlays (full, half or zero) are implementable. At 250 USD the step is about 5-10%; at 1,000 USD about 1.3-2.5%.
  - Harvesting the carry itself needs a perp venue and at least 100 USDT (charter: already known, blocked).

### Gaps
- Not visible: the "Crypto Carry" crash definition, effect size per unit of carry, and any out-of-sample or post-publication check.
- No independent replication of the carry-crash result was found.
- No study tests funding/basis extremes against conditional tail risk after controlling for trend or realized volatility.
- The K33 and VanEck negative-funding statistics have no published methodology.

## 2. Liquidation cascades: predictability and evidence for post-cascade reversals

### Takeaway
Individual cascades are not predictable from price, leverage or order-flow metrics. The best study (an unreviewed 2026 preprint on seven Binance BTC cascades) found no metric that warned before all seven, and the abrupt external shocks gave no warning at all.

Post-cascade reversal evidence is anecdotal and conflicting:
- After implied-vol "washouts", the median 1- and 3-month return was positive (n = 7), but the latest two signals lost 20-29%.
- After long-liquidation spikes, K33 reports a negative average 30-day return (n = 6-7).

The robust uses are operational: execution guards during cascades, and not selling into a flush. They are not direction calls.

### Cited Findings
- **Seven BTCUSDT perpetual cascades, May 2022-2025 (arXiv 2607.27070, unreviewed, single author, July 2026).**
  - Data: Binance USD-margined futures with 5-minute OI and positioning metrics.
  - No tested price, leverage or order-flow metric warned consistently before all seven cascades.
  - Price "slowing down" preceded five events, but not the two sudden tariff shocks.
  - Taker-flow variance fell before six of seven, too weakly to flag an individual crash.
  - Liquidations were not observed intraday; the author inferred forced selling from OI changes and aggressor flow.
  - Grade [P].
  - Sources: [arXiv 2607.27070](https://arxiv.org/pdf/2607.27070); [CryptoSlate coverage](https://cryptoslate.com/new-bitcoin-study-shows-the-strongest-recurring-liquidation-warning-signs-cannot-warn-of-an-individual-crash/)
- **Margins and tails (arXiv 2102.04591, BitMEX data).** Perpetuals were about 90% of volume. The paper models the tails of price changes (the left tail is the long-position loss) to set optimal margins. This is relevant to tail-aware sizing, not prediction. Grade [P]. — [arXiv 2102.04591](https://arxiv.org/pdf/2102.04591)
- **Scale of October 10, 2025.** More than $19B of leverage was liquidated in about a day, the largest such event on record per CoinGlass. — [FTI Consulting](https://fticonsulting.com/insights/articles/crypto-crash-october-2025-leverage-met-liquidity); [Nasdaq (CoinGlass data)](https://www.nasdaq.com/articles/heres-my-main-takeaway-after-cryptocurrency-flash-crash)
- **Implied-vol washouts (CF Benchmarks, data to 20 November 2026).**
  - The signal is a 30-observation z-score of BVXS (built from CME bitcoin options). It reached 4.66 on 5 February and 3.30 on 20 November 2026.
  - Across seven prior washout signals, the median return was +5.5% at one month and +10.0% at three months.
  - The median worst low was 13.6% below the signal-day fix.
  - The pair of November 2025 signals returned −28.6% and −19.6%.
  - Grade [P], weak: n = 7, in-sample, vendor research.
  - Source: [CF Benchmarks](https://www.cfbenchmarks.com/blog/bitcoin-washout-seven-prior-episodes)
- **After long-liquidation spikes.** K33 counted seven long-squeeze events with an average 30-day return of about −10% (earlier note). Another write-up gives a median of about −16% across six comparable episodes, with an unclear window. Grade [P], weak, small n, conflicting with the washout result. — [The Block (K33)](https://www.theblock.co/post/372115/whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025); [CoinMarketCap](https://coinmarketcap.com/academy/article/bitcoin-derivatives-flash-warning-as-leverage-climbs)
- **Fewer big intraday crashes since the ETFs.** Intraday crashes of 10% or more have become less frequent since the US spot ETFs launched in January 2024. Partial rebounds within hours are common in individual episodes (e.g., $94.1k low to about $97k). Anecdotal. Grade [?]/[P]. — [CryptoSlate](https://cryptoslate.com/bitcoin-crashed-and-flushed-leverage-out-but-is-the-bottom-here-yet/); [CryptoSlate, $1.52B cascade](https://cryptoslate.com/bitcoin-sees-another-flash-crash-leading-to-1-52-billion-cascade-in-crypto-liquidations/)
- **OI "flush" commentary disagrees on direction.**
  - CryptoQuant analysts call 30%+ OI declines a "reset" and note a deleveraging phase from the October 2025 OI peak to about May 2026.
  - The same analysis warns that OI can contract further in a bear market.
  - Other commentary reads flushes as a precursor to lower prices.
  - None of these pieces gives systematic forward-return statistics. Grade [?].
  - Sources: [Cointelegraph (CryptoQuant)](https://cointelegraph.com/news/bitcoin-oi-falls-30-resetting-markets-bullish-recovery-cryptoquant); [Cryptobriefing](https://cryptobriefing.com/bitcoin-sharpest-deleveraging-since-2023/)
- **Free liquidation history is very limited (verified on data.binance.vision).** `liquidationSnapshot` exists only for coin-margined contracts, e.g., BTCUSD_PERP from 2023-06-25 to 2024-10-14. There is no USDT-margined (main BTCUSDT) liquidation history. A sample day (2024-01-01) has 189 rows of forced orders (side, price, average price, quantity). — [data.binance.vision, cm liquidationSnapshot](https://data.binance.vision/?prefix=data/futures/cm/daily/liquidationSnapshot/BTCUSD_PERP/)

### Inferences
- **Do not build a cascade predictor.** The best evidence says warnings are event-specific and population-level only. That agrees with the bot's null result for direction from positioning metrics.
- **The materially different, testable uses are execution and "do not sell the flush":**
  - V7ns decides daily. If a core de-risking sell lands during or right after a cascade, it executes near the local low, and partial rebounds within hours are common.
  - A rule that defers non-urgent core sells for N hours after a detected flush is an implementation-shortfall test, not a direction claim.
  - A flush is detected as a 5-minute OI drop beyond k·σ together with a price drop, the same proxy the preprint used.
  - Free inputs: Binance metrics (5-minute OI, 2020-09 onward) and minute prices.
- **Washout reversals are not reliable enough to add exposure.** At most they justify not cutting further, as a shadow-only rule, given n = 7 and the large losses after the November 2025 signals.
- **Fit to this bot:** no venue or instrument change needed. The account size does not matter for an execution-delay rule.

### Gaps
- No peer-reviewed event study of BTC returns or price recovery times after liquidation cascades was found.
- No free USDT-margined liquidation history exists. Binance's live liquidation stream would have to be collected forward on the owner's PC; its current throttling rules were not verified in this session.
- How often a daily V7ns sell actually falls inside a flush window is unknown. It can be measured on the charter's data.

## 3. Options: do DVOL/implied vol, 25-delta skew, term-structure inversion and put/call predict returns, realized vol or crashes?

### Takeaway
- **Implied vol:** informative for future realized volatility, but only a small add-on to HAR, and it sits structurally above realized vol (the VRP).
- **Returns and crashes:** there is no peer-reviewed evidence that IV level, put/call or term-structure inversion predicts BTC returns or crashes.
- **Skew:** the closest result is a 2026 dissertation finding that Deribit 25-delta risk reversals predict returns in-sample (2021-2025). The same author reports that smile-based signals deteriorated after early 2024.
- **Term-structure inversions:** practitioner reports say they follow realized-vol spikes rather than anticipate them.
- **Free data here:** Binance's BVOL index (2023-06 onward, 1-second). Deribit DVOL history can be backfilled through its public API on the owner's PC. Historical skew, term structure and put/call are effectively forward-only.

### Cited Findings
- **Earlier evidence (not repeated in detail).** IV is less accurate than HAR/ARMA alone but holds unique information. Adding ATM IV and the term slope to HAR cuts hourly RMSE by 1.5-3.8% (Finance Research Letters 2026). DVOL exceeded subsequent 30-day realized vol on about 74% of days in 2022-2026. Grade [P]. — [ScienceDirect FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814); [vLex abstract](https://law-journals-books.vlex.com/vid/forecasting-bitcoin-volatility-evidence-855595395); [Athenum blog](https://www.athenum.xyz/blog/realized-vs-implied-volatility/)
- **"Risk Premia in the Bitcoin Market" (Almeida, Grith, Miftachov, Wang; Deribit).**
  - Returns between −60% and −20% account for 33% of the bitcoin premium, with an average price of risk of 1.33, against 2.63 for the S&P 500.
  - Risk premia vary across two volatility regimes. Investors "are more worried about variance and downside risk in low volatility states", and the VRP is lower in high-vol states.
  - Citing other work, the paper notes that most BTC jumps are positive.
  - Grade [P].
  - Source: [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2)
- **"The Bitcoin VIX and its Variance Risk Premium" (Alexander, Imeraj; Journal of Alternative Investments).** Builds a term structure of BTC implied-vol indices with the VIX-style variance-swap formula, and studies the VRP at 15-minute, hourly and daily sampling. The authors' practitioner account says the BTC variance-swap risk premium is typically negative (buyers pay for insurance). No return-prediction test was visible. Grade [P]. — [Sussex repository](https://sro.sussex.ac.uk/id/eprint/91094/); [CryptoMarketRisk Medium](https://medium.com/@cryptomarketrisk/bitcoin-vix-signals-red-alert-for-variance-swaps-8a6583d2f0db)
- **Risk-reversal (skew) predictability (SMU PhD dissertation, May 2026).**
  - Data: daily Deribit, April 2021 to December 2025, 1,723 observations.
  - In the primary 25-delta, 90-day specification, the RR coefficient is significant at the 1% level in a 13-variable regression with Newey-West errors.
  - Most delta-tenor configurations are significant, concentrated in the 30-180 day band. The butterfly spread also predicts.
  - The author notes "a deterioration of the BTC volatility smile predictive signals after early 2024" and links it to adaptive markets.
  - The sign and out-of-sample status were not visible.
  - Grade [P]: in-sample, single source, and the author reports decay.
  - Source: [SMU INK](https://ink.library.smu.edu.sg/etd_coll/887)
- **Informed option trading (Alexander, Deng, Feng, Wan; Deribit tick data).** Out-of-the-money options are driven both by volatility traders and by traders with private information about the direction of BTC. Deribit is becoming a more efficient channel for aggregating informed trading. This supports options containing information, but it is not a forecasting test. Grade [P]. — [arXiv 2109.02776](https://arxiv.org/abs/2109.02776)
- **CME options skew (Duarte et al.).** BTC risk-neutral skewness is less negative than the S&P 500's, so there is less crash fear priced in. Grade [P]. — [Institut Louis Bachelier paper](https://callforpapers.institutlouisbachelier.org/Papers/a0920767-f011-4fad-9c4b-0873a748a849.pdf)
- **Jump premia (arXiv 2510.21297).** Positive and negative jump premia calibrated to Deribit options govern the asymmetry and tails of the risk-neutral density. They are linked to the futures cost-of-carry and to delta-hedged option P&L. This is a pricing paper, not a forecast. Grade [P]. — [arXiv 2510.21297](https://arxiv.org/pdf/2510.21297)
- **Term-structure inversions are reactive.** Block Scholes/Bybit report that rises in short-dated BTC IV "came as a result of sharp spot moves", not from positioning ahead of events. Event inversions (election, inauguration) resolved almost immediately once the event passed. A MerQube/Kaiko report notes an inverted IV term structure in January 2025 as BTC hit a record of about $109k, so inversion is not only a crash phenomenon. No systematic forward-return study was found. Grade [?]. — [Block Scholes x Bybit](https://www.blockscholes.com/research/block-scholes-x-bybit-september-volatility-review); [MerQube/Kaiko PDF](https://resources.kaiko.com/hubfs/Research/MerQube-Measuring-Risk-in-Crypto-Options.pdf)
- **A stress snapshot (Deribit commentary).** The VRP went deeply negative (−25) as implied vol retreated after a spike. Near-term skew was about −10 against about −4 for longer tenors, so hedging demand was concentrated at the front. Descriptive. — [Deribit Insights](https://insights.deribit.com/industry/crypto-in-freefall-options-markets-reflect-structural-breakdown/)
- **The 2025-2026 drawdown in options (CME Group).** BTC corrected 50% from October 2025 to February 2026. On 5 February, call and put IV hit 75% and 95%, the highest since 2022. 25-delta put IV stayed above its 2025 average of 46%. March call OI was about three times put OI. Descriptive. — [CME Group](https://www.cmegroup.com/articles/2026/bitcoin-options-volatility-spikes-and-recovery-signals.html)
- **IV level and later returns.** A blog analysis finds that low BTC implied vol tends to precede lower returns, the reverse of theory; no regression output is given. Grade [?]. Cross-sectionally, higher realized variance predicts lower next-week crypto returns, driven by the positive-jump and jump-robust variance components (Lee and Wang; published version at Cambridge). Grade [P] for BTC time-series use. — [Unexpected Correlations Substack](https://unexpectedcorrelations.substack.com/p/the-vix-of-crypto-and-how-options); [Cambridge (JFQA) PDF](https://cambridge.org/core/services/aop-cambridge-core/content/view/9995E58095453CB44A3BC3C9C111969F/S002210902400022Xa.pdf/variance-decomposition-and-cryptocurrency-return-prediction.pdf); [Georgia Tech WP](https://www.scheller.gatech.edu/directory/research/finance/lee/pdf/crypto_variance_leewang_5feb2024.pdf)
- **Put/call ratio.**
  - No study tests it as a BTC predictor. The only material is Deribit staff interpretation of expiries.
  - CryptoQuant's Deribit put/call history starts only on 2026-09-08, "because past open interest cannot be collected after the fact". So put/call OI is forward-only.
  - Grade [?].
  - Sources: [CryptoQuant](https://cryptoquant.com/asset/btc/chart/derivatives/options-put-call-ratio-deribit); [The Block](https://www.theblock.co/post/274421/bitcoin-put-call-options-ratio-is-a-bearish-indicator-for-the-market-says-analyst)
- **Binance BVOL index.** Derived from Binance Options trades on BTC/ETH as a weighted average of IV across strikes and expiries, with a 240-point EMA smoothing (FAQ, June 2023). Free history on data.binance.vision: BTCBVOLUSDT at 1-second resolution, 2023-06-20 to 2026-12-15 (verified; about 86,400 rows a day; value 64.73 on 2026-12-15). — [Binance FAQ](https://www.binance.com/en/support/faq/f57e2594db3245d59cb538effe432d0d); [data.binance.vision BVOLIndex](https://data.binance.vision/?prefix=data/option/daily/BVOLIndex/BTCBVOLUSDT/)
- **Binance options hourly summary (`EOHSummary`).** Per-contract mark IV, delta, gamma, vega and OI exist only from 2023-05-18 to 2023-10-23 (verified), too short to build a skew or put/call history. — [data.binance.vision EOHSummary](https://data.binance.vision/?prefix=data/option/daily/EOHSummary/BTCUSDT/)
- **Deribit DVOL history via public API.** `public/get_volatility_index_data` returns DVOL candles for a given currency, start and end timestamps and resolution, so DVOL history can be backfilled on the owner's PC; it is not purely forward-only. Glassnode Studio also charts DVOL OHLC. — [Deribit API docs](https://docs.deribit.com/api-reference/market-data/public-get_volatility_index_data); [Glassnode Studio](https://studio.glassnode.com/charts/derivatives.DvolOhlc)
- **CME CF Bitcoin Volatility Index (BVX).** A 30-day constant-maturity measure from variance-swap pricing of CME bitcoin options. It is the basis of the CF Benchmarks washout study above. — [CF Benchmarks BVX methodology](https://docs.cfbenchmarks.com/CF%20Bitcoin%20Volatility%20Index%20Real%20Time%20Methodology.pdf)

### Inferences
- **Options data has three credible uses for this bot. None is a direction signal.**
  - **(a) A volatility-forecast add-on.** Try BVOL (or DVOL) as a regressor in the existing HAR. A few percent better QLIKE translates into slightly better sizing and stop or offset widths.
  - **(b) A regime flag: VRP = IV − HAR forecast.**
    - A strongly negative VRP (realized above implied, i.e., stress) marks high-vol states. Per Almeida et al., premia and investor concern behave differently in those states.
    - A very high VRP marks complacent, low-vol states, which the same paper links to more downside worry.
    - The tail target should be tested in both directions, without assuming a sign.
  - **(c) A washout guard.** It tells the core not to keep de-risking after an IV spike. The evidence is weak and mixed (n = 7), so this is shadow-only.
- **Skew predictability decayed after early 2024, and there is no free history.** That fits McLean-Pontiff-style decay plus the ETF structural break. Even a forward collector would need more than a year before a test.
- **Term-structure inversion follows realized vol.** Most of its information is probably already in HAR. Test it only as an incremental term (cheap once a forward collector exists).
- **Harvesting the VRP needs option selling, so a different venue and margin.** For this account it is out of reach. The Deribit minimum order size was not verified in this session.

### Gaps
- No peer-reviewed BTC test of IV level, VRP, term-structure inversion or put/call as return or crash predictors was found.
- Not visible: the SMU dissertation's sign, horizon, and any out-of-sample results.
- DVOL launch date and full methodology were not verified in this session.
- Whether Deribit offers any free historical IV-surface or OI endpoint (as opposed to DVOL) was not verified. Paid archives (e.g., Tardis, Amberdata, Kaiko) were not checked.

## 4. CME basis and institutional positioning (COT): what is the evidence?

### Takeaway
One peer-reviewed paper (Baur and Smales, Journal of Futures Markets 2022) finds that CFTC "leveraged money" traders time the BTC futures market, mainly through changes in their shorts, and that others follow them. But since 2024 leveraged-fund shorts mostly reflect the ETF cash-and-carry hedge, so the signal's meaning has changed.

There is no rigorous evidence that the CME basis predicts direction. Practitioners call it a momentum and sentiment gauge. Its tail information overlaps with the "crypto carry" result, and it can be proxied for free with Binance quarterly futures.

### Cited Findings
- **Baur and Smales, "Trading behavior in bitcoin futures: Following the 'smart money'" (JFM 42(7), 2022, pp. 1304-1323).**
  - Leveraged-money traders hold the largest positions and are usually net short.
  - They display market-timing ability, "largely by adjusting their short positions".
  - Other trader types follow them in later periods.
  - The authors argue that profitable strategies can be built from changes in leveraged-money positions.
  - Grade [P]: single paper, pre-ETF sample, in-sample (no out-of-sample result visible).
  - Source: [IDEAS/RePEc](https://ideas.repec.org/a/wly/jfutmk/v42y2022i7p1304-1323.html)
- **Shorts now mostly reflect the carry trade.** A record net short among leveraged funds in 2024 was "more likely due to an increasingly popular market-neutral strategy" (the basis trade). CFTC totals cannot tell hedges from bearish bets. — [Bloomberg, 2024-06-11](https://www.bloomberg.com/news/articles/2024-06-11/popular-hedge-fund-trade-pushes-bitcoin-futures-shorts-to-record); [CryptoSlate](https://cryptoslate.com/bitcoin-shorts-have-tripled-but-two-catalysts-could-turn-the-tables-on-the-bears/)
- **The basis trade unwound in 2025-2026.** The CME basis went from about 25% (2024 peaks) to about 10% (May 2025) to about 4.8%. CME net shorts fell 89% as funds cut about 68,000 BTC of ETF exposure (earlier note). A late-2026 report says speculative longs reached about 12% of CME OI and leveraged funds were net short only 1,084 contracts on November 24, the smallest since January 2023 (unverified news). — [TradingView/Crypto Briefing](https://www.tradingview.com/news/cryptobriefing:355811827094b:0-hedge-funds-unwind-bitcoin-basis-trade-as-cme-net-shorts-fall-89/); [Cryptobriefing](https://cryptobriefing.com/bitcoin-futures-speculative-longs-near-record)
- **CME basis as a gauge.** CF Benchmarks argues the CME basis is "primarily driven by price momentum and market sentiment" (practitioner report). CME commentary says extreme contango may indicate bullish exuberance and potential turning points. Grade [?] for prediction. — [CF Benchmarks, "Revisiting the Bitcoin Basis"](https://www.cfbenchmarks.com/blog/revisiting-the-bitcoin-basis-how-momentum-sentiment-impact-the-structural-drivers-of-basis-activity); [CME BasisWatch tool](https://www.cmegroup.com/markets/cryptocurrencies/cryptocurrency-basis-watch-and-implied-rate-tool.html)
- **COT data mechanics.** Tuesday positions are released on Friday (a 3-day lag). History is free in annual compressed files. Categories in the Traders in Financial Futures (TFF) report (asset managers, leveraged funds and others) are self-reported, and history is not revised. CME DataMine (exchange data) is paid. — [CFTC COT page](https://www.cftc.gov/MarketReports/CommitmentsOfTraders/index.htm); [CME DataMine](https://www.cmegroup.com/market-data/datamine-api.html); [The Block COT charts](https://www.theblock.co/data/futures/net-positions-of-cme-bitcoin-futures-by-trader-category-weekly)
- **Price discovery (earlier note).** CME futures typically led spot in 2023-2024 (information share about 0.54-0.56), but leadership flips in stress. — [arXiv 2506.08718](https://arxiv.org/abs/2506.08718v1)

### Inferences
- **COT is weekly and lagged 3 days, and its main category changed meaning after January 2024.**
  - At best it is a slow regime input.
  - Any test must split the sample at the ETF launch, and it should net out the basis level, since shorts that track the basis are hedges.
  - It cannot be tested here (cftc.gov is not on the allowed list) but is free on the owner's PC.
- **The CME basis carries the same economic information as the "crypto carry" in section 1.**
  - Binance coin-margined and USDT-margined quarterly futures klines (2020-09 onward, free) give an annualized quarterly basis and a term structure (front vs next quarter).
  - CME data is unnecessary for a first test.
- **Fit:** both are slow regime and tail inputs at most, with no direction claim. Weight should stay at 0 until a tail test passes.

### Gaps
- The Baur-Smales effect size, holding period and out-of-sample status were not visible.
- No post-ETF replication was found.
- No study of CME basis term structure (front vs deferred) as a crash or return predictor was found.

## 5. Which data is free with history (data.binance.vision) and which is forward-only (owner's PC)?

### Takeaway
Free with history and testable here now:
- Binance perp funding (2020-01 onward, cached).
- Premium index (2020-01 onward, cached).
- 5-minute OI and long/short/taker metrics (2020-09 onward, cached).
- Quarterly futures klines for basis and term structure (coin-margined from the September 2020 contract, USDT-margined from the March 2021 contract).
- BVOL implied-vol index (2023-06-20 onward, 1-second).
- Mark and index price klines, book depth and trades.

Not usable from Binance: options per-contract history (only 2023-05 to 2023-10) and liquidations (coin-margined only, 2023-06 to 2024-10).

On the owner's PC:
- DVOL can be backfilled (Deribit public API) and COT is free with history (CFTC).
- Skew, term structure, put/call OI and aggregated liquidations are forward-only or paid.

### Cited Findings
- **Verified on data.binance.vision, 2026-12-16 (S3 listing plus sample files):**
  - `data/option/daily/BVOLIndex/BTCBVOLUSDT/`: 2023-06-20 to 2026-12-15. Columns: calc_time, symbol, base_asset, quote_asset, index_value; 1-second rows.
  - `data/option/daily/EOHSummary/BTCUSDT/`: 2023-05-18 to 2023-10-23 only. Hourly per contract: OHLC, best bid/ask IV, mark_iv, greeks, OI.
  - `data/futures/cm/daily/liquidationSnapshot/BTCUSD_PERP/`: 2023-06-25 to 2024-10-14 only.
  - `data/futures/um/` and `data/futures/cm/`: `klines`, `markPriceKlines`, `indexPriceKlines`, `premiumIndexKlines`, `metrics`, `bookDepth`, `bookTicker`, `trades`, `aggTrades`. Monthly `fundingRate` for USDT-margined.
  - Quarterly delivery contracts: coin-margined `BTCUSD_200925` through `BTCUSD_261225`; USDT-margined `BTCUSDT_210326` through `BTCUSDT_270326`.
  - Source: [data.binance.vision](https://data.binance.vision/?prefix=data/)
- **Already cached in `BTC_Bot_Live/data/research_cache/`:**
  - Funding: monthly files 2020-01 to 2026-11.
  - Premium index: daily klines 2020-01 to 2026-11.
  - Metrics: daily files of 5-minute rows, 2020-09-01 to 2026-12-09.
  - `rv.csv`.
  - Source: local listing.
- **Deribit.** DVOL history is available through the public API with start and end timestamps. Put/call OI cannot be reconstructed after the fact (CryptoQuant's own series starts 2026-09-08). — [Deribit API docs](https://docs.deribit.com/api-reference/market-data/public-get_volatility_index_data); [CryptoQuant](https://cryptoquant.com/asset/btc/chart/derivatives/options-put-call-ratio-deribit)
- **CFTC.** COT/TFF weekly history is free in annual files. — [CFTC](https://www.cftc.gov/MarketReports/CommitmentsOfTraders/index.htm)
- **CME.** Exchange data (DataMine) is paid. The CF Bitcoin Reference Rate history is free but is a price, not positioning. — [CME DataMine](https://www.cmegroup.com/market-data/datamine-api.html)

### Inferences
- **Availability table (for the hypothesis architect):**

| Signal | Free history here | Span | Owner's PC | Note |
|---|---|---|---|---|
| Perp funding, premium index | Yes (cached) | 2020-01 → | — | Funding/premium core filter already [N] |
| Quarterly basis and futures term structure | Yes (download) | 2020-09 → | — | Proxy for CME basis and "crypto carry" |
| OI, long/short, taker ratio (5-minute) | Yes (cached) | 2020-09 → | — | Direction use already [N]; tail and flush use untested |
| Liquidation proxy (OI drop + price + taker flow) | Yes (derived) | 2020-09 → | — | Same approach as arXiv 2607.27070 |
| Actual liquidations | Only coin-margined BTCUSD_PERP | 2023-06 → 2024-10 | Forward (exchange stream or a paid aggregator) | — |
| Binance BVOL implied vol | Yes (download) | 2023-06-20 → | — | About 17 independent 7d/−10% events in span |
| Deribit DVOL | No | — | Backfill via public API | Longer span; launch date not verified here |
| 25d skew, IV term structure, put/call OI | No | — | Forward only (or paid archive) | Needs a year or more of collection |
| CME basis | No (proxy above) | — | Paid (DataMine) | Use the Binance quarterly proxy |
| COT (CFTC TFF) | No | — | Free full history | Weekly, 3-day lag, ETF structural break |

### Gaps
- Not verified: whether data.binance.vision continues `EOHSummary` under another path, and whether options trade data exists elsewhere on it.
- Binance's current liquidation-stream throttling and whether Deribit has a free historical options endpoint were not verified.

## 6. What this means for the bot: tail overlay, sizing, regime and execution, and what each idea would need

### Takeaway
None of these signals is a profit source for a spot-only CEX.IO bot. Their realistic value is in risk: a coarse left-tail exposure cut, a slightly better vol forecast for sizing, a no-sell-into-flush execution guard, and a washout "stop de-risking" guard. All are testable now on free data except the option-surface ideas.

The derivatives premia themselves (carry, VRP) need another venue, instruments and larger deposits.

### Cited Findings
- **Vol forecastability is the robust predictive use.** Bot HAR result: 53.8% vs 51.2% (charter) and t = 5.6 out of sample (earlier note). IV adds 1.5-3.8% RMSE improvement. Grade [E] for HAR, [P] for the IV add-on. — charter §3; [FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- **Tail use of carry is the only peer-reviewed predictive claim for funding/basis.** Grade [P]. — [BIS WP 1087](https://www.bis.org/publications/working-paper-1087-crypto-carry)
- **Structural breaks.** Carry fell after the ETFs (BSIC), skew signals decayed after early 2024 (SMU), big intraday crashes became rarer after the ETFs (CryptoSlate), and the basis trade unwound in 2025-26 (Crypto Briefing). — [BSIC](https://bsic.it/carry-trading-dynamics-in-cryptocurrency-markets/); [SMU INK](https://ink.library.smu.edu.sg/etd_coll/887); [CryptoSlate](https://cryptoslate.com/bitcoin-crashed-and-flushed-leverage-out-but-is-the-bottom-here-yet/); [TradingView/Crypto Briefing](https://www.tradingview.com/news/cryptobriefing:355811827094b:0-hedge-funds-unwind-bitcoin-basis-trade-as-cme-net-shorts-fall-89/)

### Inferences
- **Priorities.**
  - (1) BVOL as a HAR add-on (cheap, free data, the clearest prior).
  - (2) Carry or leverage left-tail overlay on a tail target, conditional on V7ns being long.
  - (3) Flush execution guard.
  - (4) Negative-funding and IV-washout "don't cut" guards (weak priors, shadow only).
  - (5) Forward collectors for skew, term structure and put/call.
  - (6) COT on the owner's PC.
- **Every overlay can only reduce exposure or delay a sell.** None adds leverage or shorts. Each should be binary because of the minimum-order granularity at 85 USD.
- **Success criterion.** Follow charter §6: maximum drawdown and CVaR at a CAGR of at least V7ns minus 1 point. Tail-prediction quality is measured by Brier skill or AUC against the base rate and against a HAR-only model.
- **Testing.** Put all derivatives tail hypotheses (H1-H8) in one Holm family, counting the 10 earlier positioning tests. The vault year is in-sample (charter), so historical runs are screening only. Proof comes from the forward shadow family.
- **What each idea would need from the owner.**
  - Nothing, for H1-H8.
  - Running a collector on the PC, for H9-H11.
  - Another venue plus at least 100 USDT and approval, for carry harvest (already known, +6.6% a year 2020-2025 and +1.6% in the last year).
  - An options venue and margin far above 1,000 USD, for VRP selling. Not recommended at these account sizes.

### Gaps
- Not quantified: how much drawdown reduction a binary carry overlay could buy, and at what CAGR cost. This needs the H1 test.
- Not checked against literature: whether HAR already absorbs the information in carry, OI and IV for tail prediction. This needs the H1, H3, H4 and H7 tests.

## Candidate hypotheses

| id | idea | source(s) | evidence grade | requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| derivatives_positioning-H1 | Extreme carry (annualized quarterly basis or 30-day average perp premium/funding in its top expanding-window decile) raises the probability of a crash beyond trend state and HAR vol; cut core exposure to half or zero when it fires and V7ns is long | Schmeling-Schrimpf-Todorov (BIS WP 1087 / Management Science 2026); BSIC on post-ETF decay | P | none | yes | Data: Binance coin-margined/USDT-margined quarterly klines and premium index (2020-09→), Bitstamp daily closes. Metric: logistic model of the 7d-min < −10% event (also 30d-max-drawdown < −20%), walk-forward. Report AUC and Brier skill vs the base rate (10.1%) and vs a HAR-vol + trend-state model. Portfolio check: V7ns + overlay vs V7ns. Pass: ΔAUC ≥ 0.03 with block-bootstrap 95% CI excluding 0 (Holm across H1-H8), AND overlay maxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 point. Then forward shadow. |
| derivatives_positioning-H2 | Persistently negative funding (30-day average < 0) marks a right-tail/shallow-drawdown regime; during it the core does not cut below its current exposure, or re-enters at the first trend signal | K33 (The Block 2026); Glassnode caveat; VanEck via KuCoin | P (weak, n≈6) | none | yes | Data: Binance funding 2020-01→, Bitstamp. Metric: forward 30d max drawdown and P(30d return > 0) in-regime vs base rate; V7ns + floor vs V7ns. Pass: in-regime median forward maxDD smaller than the base rate with exact or bootstrap p < 0.05 (Holm) and no worse V7ns maxDD. Expected underpowered (few regimes since 2020), so likely forward shadow only. |
| derivatives_positioning-H3 | Binance BVOL implied vol as an extra regressor in the existing HAR improves 1d and 7d realized-vol forecasts | FRL 2026 (IV + term slope add 1.5-3.8% RMSE to HAR); vLex options-market study | P | none | yes | Data: BVOLIndex 2023-06-20→ (resample to 5-minute or daily), Bitstamp 5-minute RV. Metric: QLIKE and MSE for 1d and 7d RV, expanding walk-forward from 2024-06. Benchmark: HAR alone. Pass: QLIKE improvement ≥ 2% and Diebold-Mariano p < 0.05 (Holm) at either horizon; then use only in the sizing/stop module in shadow. |
| derivatives_positioning-H4 | VRP regime (BVOL − HAR forecast): an extreme negative VRP (stress) or extreme positive VRP (complacency) changes next-week tail risk and RV, so it can drive sizing | Almeida et al. (arXiv 2410.15195); Alexander & Imeraj; Deribit commentary (VRP −25 in stress) | P | none | yes | Data: BVOL + HAR forecasts 2023-06→. Metric: P(7d min < −10%) and next-7d RV by VRP tercile/decile vs base rate (6.5% in span); two-sided, no sign assumed. Pass: Fisher/bootstrap p < 0.05 (Holm) in the extreme bucket, with the effect also present in a realized-vol-only proxy back to 2014. Small sample (about 17 events), so forward shadow is required. |
| derivatives_positioning-H5 | IV washout guard: after a BVOL 30-observation z-score > 3, block further core de-risking sells for N days (pre-set N = 5) | CF Benchmarks BVXS washouts (n=7: median +5.5% 1m, +10% 3m, but −28.6%/−19.6% after November 2025) | P (weak, mixed) | none | yes | Data: BVOL 2023-06→; robustness: a realized-vol z-score proxy on Bitstamp 2014→. Metric: V7ns-with-guard vs V7ns CAGR, maxDD and CVaR. Pass: ΔCAGR > 0 and maxDD not worse in both the proxy history and the BVOL era; otherwise reject. Shadow only. |
| derivatives_positioning-H6 | Flush execution guard: when a 5-minute OI drop exceeds k·σ together with a price drop (liquidation proxy), defer non-urgent core sells by N hours (pre-set k = 3, N = 4) | arXiv 2607.27070 (liquidations inferred from OI/aggressor flow); anecdotal intraday rebounds (CryptoSlate); Oct-10-2025 microstructure (FTI) | ? / P | none | yes | Data: Binance metrics 5-minute OI 2020-09→, Bitstamp minutes, V7ns daily decision times. Metric: implementation shortfall (realized sell price vs price at decision) on sells that fall in flush windows; tail of shortfall (95th percentile). Benchmark: immediate execution. Pass: mean shortfall improves with bootstrap CI excluding 0 and the 95th-percentile adverse cost does not worsen; also report how often it fires (if under 5 events, forward only). |
| derivatives_positioning-H7 | Leverage build-up (OI in BTC terms rising faster than price over 30 days, or OI/market-cap top decile) is a fragility flag that raises crash probability | Amberdata (Oct 2025); K33 divergence (n=6); FTI | ? | none | yes | Data: Binance metrics OI 2020-09→, Coin Metrics supply for market cap. Metric and pass: same as H1 (tail AUC/Brier vs base rate and vs HAR + trend), same Holm family. Note: OI was among the 10 failed direction metrics; this tests the tail target only. |
| derivatives_positioning-H8 | Futures term-structure inversion (front quarterly basis below next quarterly, or perp premium below quarterly) marks stress; test it for crash continuation vs bottoming and for RV | No study found (gap); CME commentary on contango and exuberance | ? | none | yes | Data: Binance coin-margined/USDT-margined quarterlies 2020-09→. Metric: forward 7d and 30d RV, P(crash), forward 30d return sign vs base rate, conditional on inversion days. Pass: two-sided bootstrap p < 0.05 (Holm) on any pre-declared target, then forward shadow. |
| derivatives_positioning-H9 | Option-surface signals (25d risk reversal, butterfly, IV term-structure inversion, put/call OI) predict tail risk or RV beyond HAR + BVOL | SMU dissertation 2026 (RR significant in-sample 2021-2025, decayed after early 2024); Alexander et al. 2109.02776; Block Scholes on inversions | P (RR) / ? (others) | forward-data (Deribit chain snapshots on owner's PC) or a paid archive | no | Start a weight-0 collector (Deribit mark IV by strike, OI, daily). After at least 12 months: tail AUC/Brier and RV QLIKE vs HAR + BVOL. Pass: same thresholds as H1 and H3. If a paid archive is ever bought, test 2021→ with a split at 2024-01. |
| derivatives_positioning-H10 | CFTC leveraged-fund short changes (net of basis level) time BTC; use as a slow regime input | Baur & Smales (JFM 2022); Bloomberg 2024 on carry-trade shorts | P | other data on owner's PC (CFTC, free) | no | Data: CFTC TFF weekly 2017-12→ (Friday release, as-of Tuesday). Metric: next 1-4 week return and tail event, regressed on Δ leveraged-fund shorts with the basis level as a control, split at 2024-01. Benchmark: base rate and V7ns. Pass: significant in both sub-periods (Holm) and a positive V7ns-overlay effect; otherwise drop. |
| derivatives_positioning-H11 | Deribit DVOL (backfilled from 2021) replicates H3 over a longer span, and supports H4 and H5 with more events | Deribit API docs; FRL 2026 | P | other data (owner's PC backfill) | no | Same as H3, H4 and H5 on DVOL daily or hourly. Pass: same criteria, with results consistent with the BVOL versions. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| derivatives_positioning-R1 | Pre-register tail targets (crash event, forward max drawdown, CVaR) for every derivatives signal instead of mean return. Report independent-event counts (7 to 45 since 2020 depending on definition) and use block-bootstrap or exact inference; treat fewer than about 15 independent events as forward-only. | research hygiene | Schmeling et al. (BIS WP 1087); base-rate counts in this note |
| derivatives_positioning-R2 | Put H1-H8 in one Holm family together with the 10 earlier Binance positioning tests and the funding/premium filter test, and count every variant in the experiment counter (deflated Sharpe). | research hygiene | charter §6; earlier null results |
| derivatives_positioning-R3 | Download the free Binance vision history into the research cache now: BVOLIndex (2023-06→), coin-margined and USDT-margined quarterly klines (2020-09→), intraday premiumIndex/markPrice. Record that EOHSummary (2023-05 to 2023-10) and liquidationSnapshot (coin-margined only, 2023-06 to 2024-10) are not usable for history. | data | data.binance.vision listings (verified 2026-12-16) |
| derivatives_positioning-R4 | Start weight-0 forward collectors on the owner's PC with point-in-time timestamps: a Deribit DVOL backfill plus daily updates, Deribit option-chain snapshots (mark IV per strike, OI → 25d RR, term structure, put/call), Binance liquidation stream, and CFTC TFF weekly. Put/call and skew history cannot be reconstructed later. | data / continuous learning | CryptoQuant (put/call history starts 2026-09-08); Deribit API docs; CFTC |
| derivatives_positioning-R5 | Derivatives overlays may only reduce exposure or delay sells; never add leverage or shorts. Make them binary (full, half or zero) because the 0.00026 BTC minimum makes exposure steps about 15-30% of equity at 85 USD (5-10% at 250 USD, 1.3-2.5% at 1,000 USD). | safety / sizing | charter §4; this note |
| derivatives_positioning-R6 | Execution safety rule (as a bot, per V0.11): during detected cascades (OI flush, price gap, spread blow-out on the reference venue) switch to maker-only or pause non-urgent orders, and log the event for the H6 evaluation. | execution / rule enforcement | FTI (Oct 10 2025, ADL); arXiv 2607.27070 |
| derivatives_positioning-R7 | Use BVOL/DVOL as a monitor for the vol model: alert (no trading action) when the HAR forecast diverges from IV by more than a set band, or when IV is below realized vol (negative VRP, stress). This is a self-check for the sizing module. | monitoring / self-repair | Almeida et al.; Athenum (IV > RV on about 74% of days) |
| derivatives_positioning-R8 | Require that any derivatives signal's evidence also holds after 2024-01 (spot ETFs, carry compression, skew decay, basis-trade unwind) before it gets weight; down-weight pre-2024 in-sample results. | research hygiene / regime | BSIC; SMU dissertation; Crypto Briefing/Galaxy |
| derivatives_positioning-R9 | Do not pursue premium harvesting (carry, VRP selling) at the current account size. Document what it would require (a perp venue and at least 100 USDT for carry; an options venue and much larger margin for VRP) and revisit only after deposits and explicit owner approval. If a perp hedge is ever added, use isolated margin and size for ADL risk. | strategy / venue / safety | charter §3; FTI on ADL and unified margin; He-Manela-Ross-von Wachter |
| derivatives_positioning-R10 | Library entries for the domain library: Schmeling-Schrimpf-Todorov (Crypto Carry), Christin-Routledge-Soska-Zetlin-Jones (Crypto Carry Trade), He-Manela-Ross-von Wachter (Fundamentals of Perpetual Futures), Almeida-Grith-Miftachov-Wang (Risk Premia in the Bitcoin Market), Alexander-Imeraj (Bitcoin VIX), Alexander-Deng-Feng-Wan (net buying pressure), Baur-Smales (smart money), arXiv 2607.27070 (cascade early warnings), SMU 2026 risk-reversal dissertation. | knowledge library | sources cited above |

## Verification addendum (2026-12-16)

Method of this pass. Read in full or in part: the BIS working paper PDF (the only version on bis.org, dated 4 April 2023), the arXiv PDFs of 2212.06888 (v7), 2410.15195 (v2), 2607.27070, 2102.04591 and 2506.08718, the SEC comment letter PDF, RePEc/IDEAS pages, and OpenAlex abstracts. Coverage of data.binance.vision was re-checked with HEAD requests on boundary files. The tail base rates were recomputed from `rv.csv` (descriptive only). Industry sources (K33/The Block, CF Benchmarks, VanEck/KuCoin, Glassnode, FTI, Amberdata, Block Scholes, MerQube/Kaiko, CME Group, CryptoQuant, BSIC, Binance FAQ, Deribit docs) sit on hosts this session cannot reach, so they are "not found" below.

| claim (as written above) | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| "Crypto Carry" is BIS WP 1087 (April 2023, revised October 2025), CEPR DP 20719 and Management Science 72(12), 2026 | partly confirmed | bis.org lists only the 4 April 2023 version (54 pages). CEPR DP 20719 (2025) and Management Science 2026 (doi 10.1287/mnsc.2024.05069) confirmed. The "October 2025 revision" date and the volume/issue 72(12) were not visible. The 2025/2026 abstract no longer mentions crash prediction; whether the crash tables survived the revision could not be checked (no full text). | https://www.bis.org/publications/working-paper-1087-crypto-carry ; https://ideas.repec.org/p/cpr/ceprdp/20719.html ; https://doi.org/10.1287/mnsc.2024.05069 |
| High carry predicts crashes; larger carry goes with a higher price of crash risk over 1-3 months | confirmed, with the actual measure | WP 2023 Table 8 (standardized 1-month BTC basis as regressor): 25-delta 1-month risk reversal −4.44*** (OKEx), −5.48*** (CME); realized skew of daily spot returns next 1 month −0.21*** (OKEx), −0.09 n.s. (CME); next 3 months −0.14*** (OKEx), −0.12** (CME). Observations 952/912 (OKEx), 325/286 (CME); adjusted R² 0.01-0.07 for realized skew. "Crash" here means more negative skewness (implied or realized), not a crash-event probability. | https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf |
| Takeaway: carry evidence is about the left tail; "none of it gives a mean-direction edge" | contradicted (at paper level) | Same Table 8: next-month spot return −0.05*** (OKEx), −0.05 n.s. (CME); next 3 months −0.14*** (OKEx), −0.12** (CME). Text: "a higher basis predicts lower realized spot returns. This effect is especially pronounced at longer horizons (3 months)... carry also predicts the first moment of the return distribution". In-sample, overlapping daily observations, 2019-2022 boom-bust sample. The bot's own funding/premium core-filter test stays [N]; the literature claim is not tail-only. | https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf |
| Carry averages above 10% a year; about 7% a year April 2019-July 2024 across exchanges | partly confirmed | WP 2023: "averaging about 10% p.a. across exchanges from April 2019 to January 2022"; carry "up to 60% p.a.". The 2025/2026 abstract: "sometimes exceeding 40% per annum". The 7% / July-2024 figure is not in the 2023 version (it may come from the revision, not readable). | same as above |
| Unverified: a 10% rise in carry goes with short liquidations of about 22% of OI next month | corrected | WP 2023: "an increase of carry by 10% predicts that liquidations of short futures positions rise by 44% of total open interest over the next month"; Table 6: carry predicts only sell (short) liquidations, not long ones. Direction (short liquidations) confirmed; size is 44% in the version read. | https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf |
| Carry fell about 3 points after the spot ETFs, about 5 more on CME (BSIC) | not found | Not in the 2023 version; BSIC not reachable. | — |
| Christin, Routledge, Soska, Zetlin-Jones, CMU working paper August 2022: in-sample Sharpe 7-10; SEC letter cites 8.76 | confirmed (8.76), version date corrected | SEC comment letter (signed by the authors): Binance perpetuals on 18 cryptocurrencies; "the Bitcoin Tether-denominated carry trade had an annualized Sharpe ratio of 8.76, and the Bitcoin coin-denominated carry trade ... 4.93". The letter cites the working paper dated 18 August 2023. The "7 to 10" range was not visible. The letter also stresses exchange-bankruptcy risk for carry returns (FTX). | https://www.sec.gov/comments/S7-2026-21/s7202621-1011079-3235289.pdf |
| He, Manela, Ross, von Wachter (v6): BTC divergence strategy Sharpe about 1.8 at retail costs, up to 3.5 for market makers; deviations shrink over time | corrected (numbers), confirmed (decay) | Current v7: BTC perpetual strategy Sharpe 3.35 "under high trading costs typical of retail investors, and up to 11.65 for highly active market makers"; 3.27 and 10.46 after effective spreads. Mean absolute deviation about 60-90% a year across coins; "After 2022, the average deviation reduces by almost 80%". The "mean deviation statistically insignificant" statement was not found in v7. | https://arxiv.org/abs/2212.06888 |
| arXiv 2607.27070: seven cascades May 2022-2025; no metric warned before all seven; price slowing before five, not the two tariff shocks; taker-flow variance fell before six of seven; liquidations inferred | confirmed, with detail | Events: May 2022 (LUNA), Nov 2022 (FTX), Aug 2024, Dec 2024, Feb 2025 (tariff), Apr 2025 ("Liberation Day"), Oct 2025. 39 analysis configurations per variable. Taker-variance compression before all six events with a taker series (missing for May 2022); four below the placebo 5th percentile; sign test p ≈ 0.014; Fisher-combined p ≈ 5 × 10⁻⁶ against 300 placebo onsets; "two of six events overlap the null individually". Forced liquidation is observed only through its consequences (OI, flow). | https://arxiv.org/abs/2607.27070 |
| arXiv 2102.04591: perpetuals about 90% of volume; tail modelling for margins | corrected | No 90% figure found in the text. What it reports (BitMEX): daily forced liquidations average 3.51% (long) and 1.89% (short) of outstanding futures; liquidated traders used average leverage of 60x; margins of 33% (3x) for longs and 20% (5x) for shorts would cut the daily margin-call probability to 1%; normal-return assumptions understate margins. | https://arxiv.org/abs/2102.04591 |
| Almeida et al.: returns between −60% and −20% give 33% of the premium, price of risk 1.33 vs 2.63 S&P 500 | corrected | Unconditional: −60% to −20% returns contribute 28.53% of the Bitcoin premium; +20% to +60% contribute 38.66%. Price of risk for −60%/−20% is 1.45 overall (1.40 high-vol regime, 1.33 low-vol regime) against 2.63 for the S&P 500 (for −30%/−10%). | https://arxiv.org/abs/2410.15195 |
| Almeida et al.: investors "more worried about variance and downside risk in low volatility states"; VRP lower in high-vol states | contradicted (downside) / confirmed (VRP) | Abstract and text: "Bitcoin investors are more concerned about variance and **upside** risk in a low-volatility regime"; in the low-vol cluster 52.30% of the premium comes from +20% to +60% returns, only 20.44% from −60% to −20%; the variance risk premium is higher in the low-vol regime and lower in the high-vol regime. | https://arxiv.org/abs/2410.15195 |
| Alexander and Imeraj, "The Bitcoin VIX and its Variance Risk Premium" (JAI) | confirmed | JAI Spring 2021: VIX-style indices from Deribit options for several maturities, term structure of fair-value variance-swap rates, first study of the BTC variance risk premium; CryptoCompare streams the index as BVIN every 15 seconds. The sign statement ("typically negative") was not checked. | https://doi.org/10.3905/jai.24.s1.046 |
| SMU dissertation: 25-delta 90-day RR significant at 1% in a 13-variable regression, 1,723 obs; decays after early 2024; sign and out-of-sample not visible | confirmed; gap filled | Neo (2026), abstract: RR t-stat 1.91 univariate → 3.73 in the full baseline; butterfly 2.13 → 2.34; "the predictive effect is concentrated in the first day", cumulative coefficient positive and rising through days 1-6 with no reversal (so higher call-over-put skew → higher next-day returns). Pre-2024 both significant at 1%; post-2024 RR only at 5%, butterfly insignificant; Chow test F = 1.76, p = 0.040. No out-of-sample test is mentioned. | https://ink.library.smu.edu.sg/etd_coll/887 (abstract via api.openalex.org) |
| Alexander, Deng, Feng, Wan (arXiv 2109.02776): OTM options carry directional information; Deribit becoming more efficient | confirmed | Abstract as summarized above. | https://arxiv.org/abs/2109.02776 |
| arXiv 2510.21297: jump premia; "a pricing paper, not a forecast" | corrected | Liu, Packham, Sepp: inferred positive and negative jump premia "exhibit predictive power for both the cost of carry in BTC futures and the performance of delta-hedged option strategies". It does make a forecasting claim (for carry and option P&L, not for spot returns). | https://arxiv.org/abs/2510.21297 |
| Lee and Wang (JFQA): higher realized variance predicts lower next-week returns, from positive-jump and jump-robust variance | confirmed | Abstract: cross-section; higher-variance coins have lower returns "in subsequent weeks", attributable to positive-jump and jump-robust variances; stronger for small, illiquid, retail-heavy coins. | https://doi.org/10.1017/S002210902400022X |
| Baur and Smales (JFM 42(7), 2022): leveraged money times the market via shorts; others follow; profitable strategies possible | confirmed | Abstract as summarized. Effect size and holding period not in the abstract. New post-ETF evidence: Chen and Yang (JFM 2026) find leveraged funds more net short after the spot-ETF launch and their positioning "associated with the futures basis", which supports netting out the basis. | https://ideas.repec.org/a/wly/jfutmk/v42y2022i7p1304-1323.html ; https://doi.org/10.1002/fut.70155 |
| arXiv 2506.08718: CME futures led spot in 2023-24 (information share about 0.54-0.56), leadership flips in stress | confirmed | CME micro futures vs Binance spot, monthly Hasbrouck information share for CME: 0.563 (Mar), 0.552 (Apr), 0.521 (May), 0.539 (Sep); in August 0.158 (spot led). | https://arxiv.org/abs/2506.08718 |
| FRL 2026: adding ATM IV and term slope to HAR cuts hourly RMSE by 1.5-3.8% | partly confirmed | The paper is Wang, Rao, Zhuo, "Do hourly Bitcoin options forecast risk beyond a HAR benchmark?", Finance Research Letters 2026 (doi 10.1016/j.frl.2026.110853). No abstract was available, so the 1.5-3.8% figure is unverified. Related: Dutta (2024) finds jump-induced volatility adds out-of-sample information to HAR beyond the Bitcoin implied-vol index. | https://doi.org/10.1016/j.frl.2026.110853 ; https://doi.org/10.1007/s40745-024-00517-4 |
| Base rates from `rv.csv` (2020-09-01 to 2026-12-09) | confirmed | Recomputed: 7-day min < −10% on 10.1% of days (43 episodes); 14-day < −15% 9.7% (24); 30-day < −20% 11.3% (15); 1-day < −7% 1.6% (37 days; the note's "about 35" is close). BVOL era (2023-06-20 on): 6.5% (17), 14-day 5.8% (9), 30-day 7.9% (7), 1-day 0.7% (9 days). | `BTC_Bot_Live/data/research_cache/rv.csv` |
| data.binance.vision coverage (BVOL from 2023-06-20; cm liquidationSnapshot 2023-06-25 to 2024-10-14 only; no USDT-margined liquidations; EOHSummary to 2023-10-23; quarterlies BTCUSD_200925 and BTCUSDT_270326) | confirmed | HEAD checks: BVOL 2023-06-19 → 404, 2023-06-20 → 200, 2026-12-15 → 200; cm liquidationSnapshot 2024-10-14 → 200, 2024-10-15 → 404; um BTCUSDT liquidationSnapshot sample → 404; EOHSummary 2023-10-23 → 200, 2023-10-24 → 404; BTCUSD_200925 (2020-08) and BTCUSDT_270326 (2026-11) klines → 200. | https://data.binance.vision/data/ |
| Deribit DVOL history can be backfilled from the public API | confirmed (indirect) | A 2026 replication dataset states that its daily Deribit DVOL series for BTC and ETH "is from the Deribit public volatility-index endpoint". The Deribit docs themselves and the DVOL launch date were not reachable. | https://doi.org/10.5281/zenodo.22090751 |
| K33 negative-funding stats (67 days, 83-96%, n = 6); VanEck 11.5% vs 4.5%; Glassnode caveat; K33 leverage divergence (−16%); FTI/Amberdata on Oct 2025; CF Benchmarks washouts (z 4.66/3.30; +5.5%/+10.0%; −28.6%/−19.6%); Block Scholes; MerQube/Kaiko; CME Group 75%/95%; CryptoQuant put/call from 2026-09-08; Binance BVOL 240-point EMA | not found | Hosts not reachable in this session. These stay [P]-weak or [?] as graded above. | — |

### Gaps filled

- **"Crypto Carry" crash definition and effect size (§1 gap):** filled from the 2023 version. The crash measure is option-implied skew (25-delta risk reversal) and realized skewness of daily spot returns over the next 1 and 3 months, with a standardized 1-month basis as regressor (Table 8); liquidations are in Table 6 (+10% carry → short liquidations +44% of OI). There is no crash-event definition and no out-of-sample or post-publication test in that version. The OKEx sample is about 950 daily observations, the CME sample about 325, both inside 2019-2022.
- **Independent replication of the carry-crash result (§1 gap):** still none found. The data after the paper's sample (February 2022 onward) is out-of-sample relative to the paper and is free here (Binance quarterlies), so a post-publication check is possible now (H12V).
- **SMU dissertation sign, horizon, out-of-sample (§3 gap):** filled. Sign positive, effect concentrated in day 1, in-sample only, structural break around January 2024 (Chow p = 0.040).
- **Baur-Smales post-ETF (§4 gap):** partly filled. Chen and Yang (JFM 2026) document the post-ETF repositioning and the link between leveraged-fund positioning and the basis. It is not a timing test.
- **Whether HAR absorbs implied-vol information (§6 gap):** partly filled. Dutta (2024): jump-induced volatility is incremental to the implied-vol index in HAR; the FRL 2026 paper exists but its numbers stay unverified.
- Still open: the DVOL launch date, Deribit's free historical options endpoints and minimum order size, Binance's liquidation-stream throttling, any peer-reviewed BTC test of VRP, term-structure inversion or put/call as crash predictors, and the K33/CF Benchmarks methods.

### New or changed hypotheses

Effect on existing items:
- **H1 changed (target).** The paper behind H1 measures skewness (implied and realized) and mean returns at 1-3 months, not the probability of a 7-day −10% event. H1's event target stays legitimate, but it is not the paper's result. The paper's own specification is added as H12V, a genuine post-publication test.
- **The §1 takeaway is corrected.** In-sample, carry also predicts lower mean returns at 1-3 months. That does not reopen the funding/premium core filter (already [N] in the bot's own test); a mean-return result in H12V must be counted in the same family as that failed test.
- **H4 rationale corrected.** Per Almeida et al., the low-vol regime (high VRP) is where investors worry about *upside* risk, not downside. H4 is two-sided, so its test does not change; the expected sign should not be written into the PREREG as "complacency → crash".
- **H9 relabelled.** The SMU result is a short-horizon (next-day) *return* signal with a positive sign that weakened after January 2024. It does not support H9's tail/RV framing. H9 stays a forward collector item at weight 0, with lower expected value.
- **R9 unchanged, reinforced.** He et al. v7 shows perpetual-spot deviations fell by almost 80% after 2022; the Christin et al. letter stresses venue-bankruptcy risk for carry. Both support not harvesting carry at this account size.
- **R8 reinforced.** Both the SMU decay (2024 break) and the He et al. post-2022 compression point to the post-2024 requirement.

| id | idea | source(s) | evidence grade | requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| derivatives_positioning-H12V | Post-publication replication of "Crypto Carry" Table 8: a high standardized 1-month (or front-quarter) annualized basis predicts more negative realized skewness of daily spot returns over the next 1 and 3 months, and lower spot returns, in data after the paper's sample. | Schmeling-Schrimpf-Todorov, BIS WP 1087 (2023), Table 8 (skew −0.21***/−0.14*** OKEx; returns −0.05***/−0.14*** OKEx; CME weaker) | P (in-sample, 2019-2022) | none | yes | **Data:** Binance coin-margined and USDT-margined quarterly klines → annualized front-quarter basis, standardized on an expanding window; Bitstamp daily closes; **out-of-sample span 2022-02 to 2026-12** (after the paper's sample). **Metric:** regression of next-1m and next-3m realized skewness and spot return on the basis, HAC (Newey-West) errors with lag ≥ horizon, plus a block bootstrap. **Pass (replicates):** same sign as the paper and p < 0.05 after Holm, for skewness at 1 or 3 months. The return regression is reported but counted in the same Holm family as the failed funding/premium filter. If skew replicates, H1's overlay inherits it as its prior; if not, H1's prior drops to [?]. |
| derivatives_positioning-H13V | (Refines H9.) Deribit 25-delta risk reversal predicts next-day BTC return with a positive sign, as in the SMU dissertation, and the effect is gone after January 2024. | Neo 2026 SMU dissertation (t 1.91 → 3.73; day-1 concentration; Chow p = 0.040) | P (in-sample, decaying) | forward-data (Deribit chain snapshots on the owner's PC) or a paid archive | no | Weight-0 collector as in H9. **After ≥ 12 months of forward data:** next-day return on the RR level (and its change), HAC errors. **Pass:** coefficient > 0 with p < 0.05 and an out-of-sample hit rate above the base rate by ≥ 2 points; otherwise record as decayed [N]. Counted in the direction family (already heavily [N]), so the prior is low. |
