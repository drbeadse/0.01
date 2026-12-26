# Strategy landscape: which strategy classes could realistically improve on a frozen BTC spot trend core (V7) for a ~$56 spot-only CEX.IO account

Scope note for the report writer: the full texts of SSRN, arXiv, AUT (acfr.aut.ac.nz), enigma.or.id, Grayscale Research and CFA Institute pages could not be fetched (the session's network blocked those hosts). Most numbers below therefore come from abstracts and search-engine summaries of the cited pages, not from reading the papers. Anything marked "single paper", "working paper", "blog" or "issuer research" should be treated as weak evidence. Several 2026 SSRN/arXiv items are recent, unreviewed working papers.

Bot constraints used in the inferences (from the assignment, not from sources): account ~$56; CEX.IO minimum order ~$13; maker 0%, taker 0.25%; spot only, no margin, no shorts; 5-minute/daily bars; profit verdict = t-stat of the real account's daily excess return vs "V7-without-interest" after 30 live days. The bot's own pre-registered results: no daily/weekly direction edge; next-day volatility predictable (HAR, OOS t=5.6); vol-scaled V7 ("V8") failed its test; range-harvest grid failed even at 0% fee; waiting for dips before V7 entries costs more than buying at the decision price.

## Cross-cutting arithmetic: what can be confirmed in 30 days, and what $13 minimum orders allow

### Takeaway
No directional strategy change can reach a significant t-stat against V7 in 30 days; only near-zero-variance excess returns (cost savings, yield on idle cash) can, and only if the real account tracks V7's weights closely. At $56, the $13 minimum order means positions move in steps of about 23% of the account, which rules out most rebalancing, multi-asset and fine vol-scaling designs.

### Cited Findings
- The track record needed to reject "Sharpe below a threshold" grows as the threshold approaches the observed Sharpe, and grows with skew/fat tails and with the confidence required; there is no fixed year count, it must be computed from the strategy's Sharpe, skew, kurtosis and threshold (minimum track record length, Bailey & López de Prado) — [Deflated Sharpe Ratio, SSRN 2460551](https://papers.ssrn.com/abstract=2460551); [follow-on mTRL paper, eScholarship](https://escholarship.org/content/qt2329p290/qt2329p290.pdf)
- The Deflated Sharpe Ratio corrects for selection bias under multiple testing and non-normal returns — [SSRN 2460551](https://papers.ssrn.com/abstract=2460551)
- In one large crypto trend study, only about 0.12% of 8,080 trend configurations survived multiple-testing correction — [transcript/summary of "I tested 8,080 trend-following strategies" (video, not peer reviewed)](https://sozai.app/transcript/tested-8080-trend-following-strategies-10-survived/)
- A 2026 working paper that searched a 20.9-million-configuration space reported that "nothing cleared the bar" at retail costs in crypto — [Castellanos Macias, SSRN 7085378 (working paper)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7085378)

### Inferences
- t-stat arithmetic (normal approximation, t = annualized information ratio x sqrt(years)). Days of live data needed for t = 2 against V7: IR 0.25 -> ~64 years; IR 0.5 -> ~16 years; IR 1.0 -> ~4 years (1,460 days); IR 2.0 -> ~1 year. Reaching t = 2 in 30 days needs an annualized IR of about 7.0 versus V7. No published crypto strategy delivers that as a directional overlay. The 30-day verdict can only be won by excess returns with very small variance.
- Yield example: earning 4%/yr on an average 50% idle-cash share gives about 2%/yr excess. To reach t = 2 in 30 days, annualized tracking error vs V7 must be about 0.29% or less, i.e. a daily tracking error of about 0.015%. Any weight mismatch with V7 swamps this: being 15 points of BTC away from V7's weight, with BTC daily vol near 2.5-3%, adds roughly 0.4% of daily tracking noise. So for this metric the first lever is matching V7's weights (execution fidelity), not a new strategy.
- Minimum-order granularity: $13 / $56 = 23% of the account per smallest trade, so at most 4 distinct positions and weight steps of about 23 points. Any design that needs small adjustments (bands, vol scaling, multi-coin weights) gets rounded away at this size.
- Dollar size of an edge at $56: a 5%/yr edge is about $2.80/yr. Monthly deposits (the config's monthly_deposit option) dominate account growth in dollars by orders of magnitude. Deposits must be stripped out of the return series (time-weighted returns) or they will contaminate the daily-excess-return t-stat.
- Taker cost: 0.25% per side = 0.5% per round trip. A strategy with 10-20 taker round trips a year pays 5-10%/yr, which exceeds the plausible edge of every class below. Maker-first fills avoid the fee but carry fill risk and adverse selection (the bot's own "waiting for dips costs more" result is direct evidence of this).

### Gaps
- No source gives a worked mTRL number for crypto overlays; the day counts above are my own normal-approximation arithmetic (fat tails in BTC make the true requirement longer).
- Harvey-Liu-Zhu style "t > 3" hurdles for multiple testing were not retrieved in this session.

## 1. Time-series momentum / trend-following in BTC and crypto (post-2021 evidence, lookbacks, multi-horizon ensembles, trend + vol targeting)

### Takeaway
Trend-following in BTC reliably cuts drawdowns (often from about -80% to -45/-65%) but its return edge over buy-and-hold shrank or vanished out of sample after 2021, matching V7's "marginal, not significant" record. Ensembles of lookbacks are more robust than any single rule, but the evidence that they beat a well-chosen single model out of sample is thin and mostly comes from full-sample or single-paper results.

### Cited Findings
Foundations (traditional futures):
- Moskowitz-Ooi-Pedersen (2012): time-series momentum profitable on average since 1985 for nearly all equity index, bond, commodity and currency futures — [Alpha Architect summary](https://alphaarchitect.com/2018/02/08/time-series-momentum-aka-trend-following-the-historical-evidence/)
- Hurst-Ooi-Pedersen (2017, JPM): 67 markets, 1880-2016, 1-, 3- and 12-month lookbacks combined, vol-scaled; positive average returns in every decade, did well in 8 of the 10 largest 60/40 crises; drawdowns up to about 25% over extended periods — [AQR, A Century of Evidence on Trend-Following](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [Yale-hosted PDF](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Huang, Li, Wang and Zhou (2020) "Time series momentum: Is it there?" questioned the evidence; AQR's "Trends Everywhere" replied that it is robust across many instruments and not an artifact of vol scaling — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [Alpha Architect](https://alphaarchitect.com/2020/04/23/trend-following-is-everywhere/)
- Levine & Pedersen (FAJ 2016): TSMOM and moving-average crossovers are closely related; on 58 futures/forwards, longer (12-month) windows did better than shorter ones, which generate more trades and frictions — [AQR](https://www.aqr.com/Insights/Research/Journal-Article/Which-Trend-Is-Your-Friend); [CBS publisher version](https://research-api.cbs.dk/ws/files/60084063/lasse_heje_pedersen_et_al_which_trend_is_your_friend_publishersversion.pdf)
- "Breaking bad trends" (Garg, Goulding, Harvey, Mazzoleni): turning points, measured as disagreement between short and long lookbacks, carry predictive information — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf)
- A 2025 arXiv paper ("Revisiting the Structure of Trend Premia: When Diversification Hides Redundancy") notes that most trend systems use multiple lookbacks and argues, per its title, that the apparent diversification across horizons hides redundancy — [arXiv 2510.23150](https://arxiv.org/html/2510.23150v2) (content beyond title/abstract snippet not verified)

Crypto-specific:
- Liu & Tsyvinski (RFS 2021): strong crypto time-series momentum at daily and weekly horizons; weaker for Ethereum than Bitcoin and Ripple; linked to investor attention (low-attention coins show stronger momentum, read as underreaction) — [NBER WP 24877](https://www.nber.org/system/files/working_papers/w24877/w24877.pdf?msclkid=8088a54cae9f11ec9eea1d9e9097e0a0); [RePEc RFS listing](https://ideas.repec.org/a/oup/rfinst/v34y2021i6p2689-2727..html). Caveat: a later SSRN paper notes that the early Bitcoin result rests on a sample ending May 2018 — [Arefev, SSRN 7405060 (working paper)](https://papers.ssrn.com/sol3/Delivery.cfm/7405060.pdf?abstractid=7405060&mirid=1)
- A 2019 Economics Letters study found no strong evidence of Moskowitz-style TSMOM in crypto; a 2025 weekly-data study (2016-2023) reports crypto momentum is subject to severe crashes — [search summary of Springer article](https://link.springer.com/article/10.1007/s11408-025-00474-9); [Dynamic time series momentum of cryptocurrencies, RePEc](https://ideas.repec.org/a/eee/ecofin/v57y2021ics1062940821000590.html)
- Han, Kang & Ryu (Sungkyunkwan): earlier crypto momentum studies ignore interim price swings during holding periods, underestimating liquidation risk; many leveraged portfolios would have been liquidated; they report TSMOM evidence stronger than cross-sectional momentum (final net numbers not retrieved) — [AUT ACFR PDF](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)
- Zarattini, Pagani & Barbon, "Catching Crypto Trends" (SSRN 5209907, Apr 2025, rev. Oct 2025): an ensemble of Donchian-channel trend models with different lookbacks (reported as 5, 10, 20, 30, 60, 90, 150, 250, 360 days), equal-weighted, with volatility-based sizing (reported 25% annualized vol target, leverage capped at 200%); long-only; tested on BTC then a survivorship-free rotating top-20 liquid coin universe; costs of 0.10/0.25/0.50% considered; abstract reports net Sharpe above 1.5 and annualized alpha of 10.8% vs Bitcoin — [SSRN 5209907](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907); [ResearchGate](https://www.researchgate.net/publication/391508704_Catching_Crypto_Trends_A_Tactical_Approach_for_Bitcoin_and_Altcoins). Conflicting secondary figures: CAGR 30%, Sharpe 1.58, alpha +14% for Jan 2015-Mar 2025 — [GitHub issue citing the paper](https://github.com/zebadee2kk/DeFi-TraderStack-Agent/issues/137). This is a full-sample design on 2015-2025 data, not a held-out test, and its leverage is not available to a spot-only account.
- An out-of-sample Bitcoin trend study with an untouched 2022-2026 period: the single-rule version collapsed out of sample (Sharpe about 0.55); a volatility-targeted ensemble did better, with full-sample Sharpe 1.57 vs 1.21 for buy-and-hold and max drawdown -44% vs -86%; the authors say the high full-sample return is an artifact of the 2013-2017 mega-trends and unlikely to repeat — ["Robust Edge or Backtest Illusion? Out-of-Sample Evidence on Trend-Following Strategies for Bitcoin" (small journal; single paper)](https://enigma.or.id/index.php/economy/article/download/133/208/)
- Z-score trend filter on BTC: median Sharpe fell from 1.89 in-sample to 0.56 out of sample; over 2023-2026 it trailed buy-and-hold on return (41.8% vs 48.4%) but had max drawdown -51.7% vs -83.4% — [The Bitcoin Century (Substack)](https://thebitcoincentury.substack.com/p/does-a-z-score-trend-filter-beat)
- 50-day moving-average rule on BTC: lost 81 of 111 trades but Sharpe 1.38 vs 0.99 over 12 years, max drawdown 58.0% vs 83.4%, reportedly kept working after its original sample — [Empiricalab (Substack)](https://empiricalab.substack.com/p/bitcoin-50-day-rule)
- 50/200-day gated rule on a BTC/ETH mix, 2016-2026: CAGR 59.6% vs 74.9% for holding, max drawdown -64.3% vs -87.4% — [coil.trade blog](https://coil.trade/blog/crypto-trend-following-vs-buy-and-hold)
- 200-day SMA on BTC, 2018-2026: CAGR 26.1% vs 24.8%, drawdown -64% vs -77% — [boringedge (blog)](https://boringedge.com/bitcoin-200-day-moving-average-strategy-backtest/)
- "AdaptiveTrend" (arXiv 2602.11708, 2026): OOS Sharpe 2.41 across 150+ pairs for 2022-2024 vs 1.83 for vol-scaled TSMOM; single 36-month OOS window, many pairs (likely perpetuals with shorts) — [arXiv 2602.11708](https://arxiv.org/pdf/2602.11708) (treat as single-paper, likely optimistic)
- A 2024 JFE paper using eToro data: retail traders are contrarian in stocks and gold but follow momentum-like strategies in crypto — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/122266)

### Inferences
- Realistic net range for a long-only spot BTC trend rule after 2021: Sharpe roughly 0.5-1.0 (similar to or slightly above buy-and-hold), CAGR at or below buy-and-hold in bull years, max drawdown about -45% to -65% vs about -75/-85% for holding. The consistent, robust benefit is drawdown reduction, not excess return. This matches V7's own record (marginal outperformance since 2022, not significant).
- Multi-horizon ensemble vs single rule: the best-supported claim is lower parameter risk (less chance of picking a lookback that dies OOS), not higher expected return. The one OOS 2022-2026 study found the single rule collapsed while the ensemble held up better. Because V7 is already a trend model, a multi-horizon trend overlay would be highly correlated with V7: low tracking error, small mean difference, so it cannot be confirmed in 30 days (see the arithmetic section). It is a reasonable robustness upgrade to evaluate on long backtests and paper trading, not a way to win the 30-day t-stat.
- Short lookbacks (5-20 days) generate many more trades; at 0.25% taker that drag is material; the Levine-Pedersen finding that longer windows did better after frictions likely transfers to a high-fee small account.
- Typical overfitting traps here: choosing lookbacks on 2013-2021 data (mega-trend era); reporting full-sample Sharpe; leverage and shorting in papers that a spot account cannot replicate; ignoring taker fees and minimum order rounding; testing hundreds of configurations without deflation.

### Gaps
- Could not read the Zarattini et al. paper's BTC-only results or any held-out-period breakdown; conflicting summary numbers remain unresolved.
- No peer-reviewed post-2021 out-of-sample study of long-only spot BTC trend with realistic retail taker fees was found; the best OOS evidence is one small-journal paper plus blogs.
- Arefev's TSMOM paper (SSRN 7405060, "a published edge that has aged") findings were not retrievable beyond the title and the sample-end caveat.

## 2. Volatility targeting / volatility-managed exposure (relevant because V8 failed and HAR forecasts work)

### Takeaway
Out-of-sample, volatility management of a single asset or factor usually does not beat the unmanaged version after costs; the bot's V8 failure is consistent with the literature. Predictable volatility is useful for risk sizing and execution, not as a return source for a long-only spot BTC book.

### Cited Findings
- Cederburg, O'Doherty, Wang & Yan (JFE 2020): the spanning-regression alphas of Moreira-Muir cannot be traded in real time; real-time versions usually earn lower certainty-equivalent returns and Sharpe ratios than unmanaged portfolios; combination strategies underperformed the originals in 72 of 103 cases; unstable regression coefficients are the main cause — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X2030132X); [SSRN 3357038](https://www.ssrn.com/abstract=3357038)
- DeMiguel, Martín-Utrera & Uppal (JF 2024): single-factor vol management typically fails to beat the unmanaged factor out of sample net of costs; a multifactor conditional mean-variance version has out-of-sample net Sharpe about 13% higher than the unconditional portfolio — [Journal of Finance](https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13395); [working paper PDF](http://wp.lancs.ac.uk/fofi2022/files/2022/08/FoFI-2022-076-Alberto-Martin-Utrera.pdf)
- A pre-registered replication of Moreira-Muir: vol-managed momentum Sharpe rises from 0.51 to 0.89 (0.81 net of 14 bp per turn) in the replication, but in the real-time pre-registered primary test the gain was much smaller and vol-managed portfolios did not systematically beat unmanaged ones — [ResearchGate (preprint)](https://www.researchgate.net/publication/415165209_Do_Volatility-Managed_Portfolios_Survive_Out_of_Sample_A_Pre-Registered_Replication_and_Real-Time_Test_of_Moreira_and_Muir_2017_A_pre-registered_replication_and_out-of-sample_study_using_the_Kenneth_F)
- A 153-factor global study finds momentum benefits most from vol scaling, but optimized-portfolio OOS results are "more nuanced" — [UCP repository](https://repositorio.ucp.pt/server/api/core/bitstreams/456f0ec0-4f30-44a3-b8c3-e8ad93a73305/content)
- In crypto, vol targeting appears mainly as a component of trend systems (e.g., Zarattini et al.'s 25% vol target with up to 200% leverage) — [SSRN 5209907](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907)

### Inferences
- Without leverage, vol targeting in long-only spot BTC can only cut exposure, which lowers return when high-vol periods are also strong rallies; this is the mechanism behind "V8 reduced drawdown slightly but earned less".
- At $56 with 23-point weight steps, continuous vol scaling is not implementable; it degenerates into a few discrete exposure levels.
- Better uses of the HAR forecast that do not need a return edge: sizing limit-order offsets and expected slippage, setting alert thresholds, and choosing maker vs taker urgency.

### Gaps
- No crypto-specific out-of-sample study of vol-managed spot BTC (Cederburg-style real-time test) was found.

## 3. Multi-asset spot rotation, cross-sectional momentum and risk parity across a few coins

### Takeaway
Cross-sectional crypto momentum is weak after 2020 and after realistic costs, and its better results need shorts; BTC/ETH diversification evidence comes mostly from issuer research. At $56 with a $13 minimum, a multi-coin book is close to infeasible (at most two or three slots), so this class is not worth effort until the account is much larger.

### Cited Findings
- Arefev (SSRN 7404139, Sept 2026, working paper): notes that foundational crypto momentum evidence mostly covers 2014-2020 and is reported gross of costs; tests a net-of-costs replication on tradable Binance USD-margined perpetuals 2020-2026 (final numbers not retrieved) — [SSRN 7404139](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7404139)
- Castellanos Macias (SSRN 7085378, Oct 2026, working paper): cross-sectional momentum was market-neutral and net-positive after costs with Sharpe 0.541, but missed the author's pre-set minimum Sharpe of 1 and drawdown limit of -25% (drawdown -27.4%) — [SSRN 7085378](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7085378)
- Pang & Wang (arXiv 2611.01951, Nov 2026): replication of the CTREND crypto trend factor; transaction-cost robustness depends materially on implementation rules and universe; net return turns negative under the lowest assumed costs in robustness tests — [arXiv 2611.01951](https://arxiv.org/pdf/2611.01951)
- Contrasting single paper: a ridge-combined crypto trend-factor portfolio trained on 2020-2022 reports Sharpe 1.55 in a 2024-2026 OOS period after 5 bp one-way costs (institutional cost level, long-short) — [ResearchGate 393711009](https://www.researchgate.net/publication/393711009_A_Trend_Factor_for_the_Cross_Section_of_Cryptocurrency_Returns)
- A practitioner note (pre-2021 data): 50 bp average trading cost cut out-of-sample top-quintile annualized returns by about 12 percentage points — [Starkiller Capital](https://www.starkiller.capital/post/cross-sectional-momentum-in-cryptocurrency-markets)
- Han, Kang & Ryu: time-series momentum evidence strong, cross-sectional momentum evidence weak — [AUT ACFR PDF](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf) (attribution via search summary)
- Results differ across studies because they use different, often small, coin samples and periods — [Springer 2025 article (search summary)](https://link.springer.com/article/10.1007/s11408-025-00474-9)
- VanEck (issuer research), 2015-2024: best risk-adjusted crypto-only mix about 70/30 BTC/ETH; 50/50 also showed advantages — [VanEck PDF](https://www.vaneck.com/us/en/blogs/digital-assets/matthew-sigel-optimal-crypto-allocation-for-portfolios.pdf)
- CoinShares (issuer research): BTC mixed with ETH, SOL, XRP produced higher Sharpe than BTC-only (does not isolate diversification) — [CoinShares](https://coinshares.com/us/insights/knowledge/eth-sol-xrp-expanding-your-crypto-exposure-beyond-bitcoin/)
- A 2022 ScienceDirect paper: Bitcoin, Chainlink and Ethereum contribute the most diversification; ETH helps more in altcoin-led periods — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0275531922002094)
- Commentary: BTC and ETH fell by similar amounts in the 12 months to Aug 2026, so adding coins mostly adds the same exposure; most altcoins underperform BTC and ETH — [cryptobull guide](https://insights.cryptobull.org/crypto-guides/portfolio-strategy); [nai500 (Apr 2026)](https://nai500.com/blog/2026/04/dont-touch-altcoins-study-suggests-a-two-coin-portfolio-outperforms-blind-diversification/)
- Zarattini et al.'s higher Sharpe (above 1.5) comes from rotating trend positions across a top-20 liquid universe, i.e., breadth across coins — [SSRN 5209907](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907)

### Inferences
- Long-short cross-sectional momentum (the version with the most evidence) is impossible without shorts. Long-only "top-k" rotation on CEX.IO's short coin list keeps most of the market beta, adds turnover (taker fees) and loses most of the spread.
- Diversification across BTC and ETH gives little drawdown protection because their correlation is high in sell-offs; the measurable benefit in issuer studies comes partly from ETH's past outperformance, which is a sample effect.
- At $56: two coins at a $13 minimum leave weight steps of about 23 points per coin; risk parity or vol-weighting between two coins rounds to "all BTC", "all ETH" or roughly 50/50. Breadth (the source of the Zarattini Sharpe) needs perhaps 10-20 coins times $13 = $130-$260 at the absolute minimum, more realistically $1,000+ to make weights meaningful.
- Realistic net expectation for a spot-only, long-only rotation among 2-4 large coins after 2021: no reliable evidence of excess return over BTC trend; added tracking error vs V7 would make the 30-day t-stat noisier, not better.

### Gaps
- No study directly compared 1/N vs risk parity within a 2-4 coin crypto universe after costs.
- CEX.IO's exact tradable coin list, per-pair minimums and pair liquidity were not checked.

## 4. Rebalancing premium / volatility harvesting (constant-mix BTC/cash, Shannon's demon)

### Takeaway
The theory is sound (a 50/50 BTC/cash mix earns roughly sigma^2/8 of extra geometric growth relative to the weighted average of its parts, about 2.5-4%/yr at 45-55% BTC vol), but that premium is relative to a half-exposure benchmark, typically lags buy-and-hold and trend in trending markets, and is economically a short-volatility/contrarian bet that conflicts with trend. At $56 the $13 minimum order makes it practically untradeable.

### Cited Findings
- Witte (2015): volatility harvesting / rebalancing bonus; recovers Shannon's strategy as rebalancing between a non-positive-growth asset and an interest-free cash account — [arXiv 1508.05241](https://arxiv.org/pdf/1508.05241)
- Two-asset rebalancing premium: about sigma^2/4 for two uncorrelated assets of equal variance, sigma^2(1-rho)/4 with correlation; derived from a Taylor expansion of log growth (assumes sigma much larger than mu); general weighted form has a theta(1-theta) cross term — [SOA Risks & Rewards, Glacy 2020](https://www.soa.org/4a4c8c/globalassets/assets/library/newsletters/risks-and-rewards/2020/september/rr-2020-09-glacy.pdf)
- Bouchey, Nemtchinov, Paulsen & Stein (J. Wealth Mgmt 2012): volatility harvesting = extra compound growth from diversifying and rebalancing, about half from each, available when volatility is nonzero and correlation below one; follow-up (1997-2015 country indices) finds rebalancing can be painful during extended bubbles — [CFA Institute blog](https://blogs.cfainstitute.org/investor/2012/02/24/volatility-harvesting-from-theory-to-practice); [JWM citation](https://jwm.iijournals.com/highwire/citation/1526/refworks-tagged)
- Critiques: Hayley (2015) argues claimed rebalancing benefits misattribute "diversification returns" (earned by rebalanced and unrebalanced portfolios alike) to rebalancing; Cuthbertson et al. (2016) show that under IID GBM, rebalancing affects expected growth only via its effect on portfolio volatility, and unrebalanced portfolios also generate "excess growth"; Chambers & Zdanowicz argue diversification return is not a true source of added return — [City, Volatility Pumping and Rebalancing Returns](https://openaccess.city.ac.uk/id/eprint/6304/1/VOLATILITY%20PUMPING%20AND%20REBALANCING%20RETURNS%2014-1-2015.pdf); [City, What Does Rebalancing Really Achieve](https://openaccess.city.ac.uk/id/eprint/13733/1/What%20Does%20Rebalancing%20Really%20Achieve%204-Feb-2016.pdf); [HEC, Chambers 2014](https://www.hec.ca/finance/Fichier/Chambers2014.pdf); [FTSE Russell note](https://lseg.com/content/dam/ftse-russell/en_us/documents/research/role-of-diversification-return-in-factor-portfolios.pdf)
- Bitcoin Shannon's demon backtest: lagged buy-and-hold over its period, Sharpe slightly higher (1.21 vs 1.15) — [FMZ digest (blog)](https://www.fmz.com/digest-topic/9910)
- Adding a 20% price-swing trigger instead of daily rebalancing turned the demon from underperforming to outperforming HODL in one volatile stretch — [Sinaas blog, 2018](http://sinaas.blogspot.com/2018/01/bitcoin-hodl-vs-claude-shannon-demon.html)
- Estimate of the rebalancing bonus at crypto volatility: mid single digits per year; frequent calendar rebalancing adds turnover for little benefit — [Datapig blog](https://datapigtechnologies.com/blog/shannons-demon-rebalancing-bonus)
- Equities: realistic volatility-harvesting benefit "much less than 1%" even under ideal assumptions — [Portfolio123 community analysis](https://community.portfolio123.com/t/shannons-demon-are-we-harvesting-volatility-at-the-rebalance/69009)
- A weighted-risk-contribution BTC/gold index beat several alternatives, including Shannon's Demon, on Sharpe historically — [Imperial College, Koutsouri et al. 2019](https://www.doc.ic.ac.uk/~wjk/publications/koutsouri-poli-alfieri-petch-distaso-knottenbelt-marble-2019.pdf)

### Inferences
- Formula check (my derivation, standard result): for weight w in BTC and the rest in zero-vol cash, portfolio log growth minus the weighted log growth of the parts = 0.5 x w(1-w) x sigma^2. At w = 0.5: sigma^2/8, i.e. about 2.5%/yr at 45% vol, 3.8% at 55%, 6.1% at 70%. Against buy-and-hold BTC, the 50/50 portfolio gives up half the BTC drift, so it wins only when BTC's drift is low relative to its variance (choppy, range-bound markets).
- Minimum-order feasibility at $56 (my arithmetic): start with $28 BTC / $28 cash. After a BTC move x, the trade needed to restore 50/50 is 14 x |x| dollars. To reach the $13 minimum, BTC must move about +/-93%. The strategy would almost never trade. At $500 the threshold is about +/-10%, which is a reasonable band.
- The bot's range-harvest grid (buy dips with limit orders), which failed even at 0% fee, is a discretized constant-mix/rebalancing strategy. Its failure is direct evidence that in BTC's recent regime the trend/drift component outweighed the harvestable volatility. Constant-mix (concave payoff, buys losers) is the structural opposite of trend (convex payoff), so blending it into V7 mostly cancels V7's drawdown protection.
- Maker 0% removes the fee drag, but adverse selection on passive fills remains (see section 6).

### Gaps
- No peer-reviewed BTC/cash constant-mix study with realistic fees, bands and post-2021 data was found; Bitcoin evidence is blogs only.
- Fernholz's stochastic portfolio theory ("excess growth rate") and optimal no-trade bands under transaction costs were not retrieved in this session.

## 5. Dollar-cost averaging, value averaging and regular deposits (monthly_deposit)

### Takeaway
In BTC, lump-sum investing beats DCA in most historical windows (about 58-83% of cases depending on the study), while DCA mainly lowers drawdown and regret; there is no good BTC evidence on value averaging. For this bot, deposits matter far more in dollars than any strategy edge, but they should be invested at V7's current target weight and excluded from the performance t-stat.

### Cited Findings
- Bull Bitcoin analysis of over 4.7 million simulated portfolios (Jan 2016-May 2025): lump sum beat DCA in 82.5% of cases, more so over longer horizons — [NewsBTC (secondary)](https://www.newsbtc.com/news/lump-sum-bitcoin-investors-makes-more-profits-than-dca)
- Study of nearly 400,000 scenarios: lump sum beat DCA in 58-72% of scenarios; entries during 20-70% drawdowns were the weakest zone for lump sum, while entries after drawdowns deeper than 70% favored lump sum — [Live Bitcoin News (secondary)](https://www.livebitcoinnews.com/bitcoin-data-shows-dca-beats-lump-sum-in-the-worst-drawdown-entry-zone/)
- Average 12-month DCA accumulated about 75% less bitcoin than average lump sum; 6-month DCA about 25% less — [Bitcoin News](https://bitcoinnews.com/dca-strategy-75-percent-less-gains-lump-sum)
- DCA consistently lowers maximum drawdowns in bitcoin-only portfolios while keeping performance similar to lump sum (asset-manager analysis) — [Amdax (Medium)](https://medium.com/amdax-asset-management/lump-sum-or-dollar-cost-averaging-42c8f5bb9938)
- A dissertation on BTC, ETH and XRP found higher Sharpe and Sortino for DCA strategies — [IPLeiria repository](https://iconline.ipleiria.pt/bitstreams/908312a8-3a0d-48cd-9a5d-ca31a035e591/download)
- Vanguard (60/40, 1926-2015): lump sum beat DCA about two-thirds of the time (cited in the same search) — [Cointelegraph summary](https://cointelegraph.com/markets/dollar-cost-averaging-or-lump-sum-which-bitcoin-strategy-works-best-regardless-of-price)

### Inferences
- Lump sum wins in expectation whenever the asset has positive expected drift; DCA is a risk/regret choice, not a return edge. For a trend system, the coherent rule is: deploy each deposit straight to V7's current target weight (which keeps tracking error vs V7 at zero), not on a separate DCA schedule.
- Deposits below the $13 minimum should be accumulated as cash until a full order is possible (or added to the next V7 rebalance trade), and placed maker-first.
- Deposits must be handled with time-weighted returns in the profit metric; otherwise a deposit day looks like a large "return".
- The bot's finding that waiting for dips before entries costs more than buying at the decision price is consistent with the lump-sum-vs-DCA literature (delaying entry in a drifting asset costs return on average).

### Gaps
- No BTC-specific value-averaging study was found.
- The DCA figures come from crypto media summaries of analyses whose methods could not be checked; no peer-reviewed BTC DCA study was retrieved.

## 6. Mean reversion / passive market making at maker 0% on a thin venue

### Takeaway
No credible evidence supports a passive-quoting edge for a tiny account on a low-liquidity venue; adverse selection usually eats the spread, and the bot's own results (grid failed at 0% fee; waiting for dips costs more) are direct local evidence of that. Maker 0% is valuable for executing V7's trades cheaply, not as a strategy.

### Cited Findings
- Limit orders are exposed to adverse selection: informed counterparties fill them just before prices move against the resting order; measured by markouts (a filled limit buy is adversely selected if the mid then falls) — [arXiv 2612.12087, Adverse Selection and Fill Timing in Limit Orders](https://arxiv.org/html/2612.12087)
- Small but consistent losses on limit-order fills accumulate into significant adverse-selection costs; magnitude varies by venue, and high-rebate venues tend to attract more adverse selection — [arXiv 1210.1625, Optimal order placement in limit order markets](https://arxiv.org/pdf/1210.1625) (attribution via search summary)
- Naive limit-order posting leads to a loss versus the midpoint because of adverse selection and non-execution costs, instead of the expected price improvement — [arXiv 1409.1442, sell-side limit and market order tactics](https://arxiv.org/pdf/1409.1442) (attribution via search summary)
- Adverse fills cannot be fully eliminated regardless of model sophistication — [arXiv 2409.12721, Market Simulation under Adverse Selection](https://arxiv.org/pdf/2409.12721)
- Practitioner backtests: passive execution still loses because adverse selection on fills and alpha decay during the wait more than offset fee and spread savings — [The Microstructure Lab (Substack)](https://themicrostructurelab.substack.com/p/execution-simulation-for-hf-directional); [Halley Tech, "Why a fast fill is bad news"](https://halleytech.substack.com/p/adverse-selection-and-the-winners-curse-why-a-fast-fill-is-bad-news)
- CEX.IO: CoinGecko lists its liquidity rating as "Low" (snapshot 24h volume about $41M; trust score 8/10) — [CoinGecko CEX list](https://www.coingecko.com/en/exchanges/cex)
- Kaiko: exchange volume correlates strongly with order-book depth and spread — [Kaiko research](https://research.kaiko.com/insights/q1-liquidity-ranking)

### Inferences
- On a thin venue, the counterparties who hit a small passive quote are disproportionately arbitrageurs reacting to price moves on larger venues (Binance, Coinbase); the quote is filled exactly when it is stale. With 5-minute bars, the bot cannot reprice fast enough to avoid this.
- Inventory risk: a market maker on BTC/USD holds directional BTC exposure between fills, which adds tracking error vs V7 without an expected return.
- At a $13 minimum and $56 account, the bot can post at most about 4 quotes; spread capture of a few basis points on $13 is cents per fill.
- Appropriate use of maker 0%: post V7's own rebalance orders passively near the touch with a short timeout, then fall back to taker; measure markouts and fill rate, and compare the realized cost to an immediate taker fill. This lowers cost vs V7 (a low-variance excess return), which is the kind of improvement that can show up in the profit metric.

### Gaps
- No crypto-specific study of retail passive-fill outcomes, and no CEX.IO-specific depth/spread data (Kaiko ranking entry), were found.

## 7. Yield on idle cash (stablecoin savings / earn, tokenized T-bills) and cash-and-carry

### Takeaway
Yield on idle cash is the only class that adds a positive, nearly deterministic excess return over "V7-without-interest", so it is the most efficient lever for the t-stat metric, but its risk is counterparty/platform failure (the 2022 Celsius/BlockFi lesson), and CEX.IO's current terms were not verifiable. Cash-and-carry requires derivatives and is out of scope for this account.

### Cited Findings
- Tokenized Treasury products pass bond coupon income to holders via airdrops, rebases or a rising token price; they add smart-contract and platform risk on top of sovereign credit risk, while stablecoins carry issuer and reserve risk — [KuCoin knowledge base](https://www.kucoin.com/knowledge-base/Analysis/what-is-tokenized-treasuries-in-crypto); [Coinpaprika](https://coinpaprika.com/education/tokenized-t-bills-vs-stablecoins-yield-risk-use-cases/)
- Mid-2026 industry estimate: tokenized Treasury yields about 3.5-4.5% after fees of about 0.20-0.50%, with the Fed funds target at 3.50-3.75% as of the June 2026 FOMC; yields fall when the Fed cuts — from a search summary over 2026 industry pages; attribution approximate: [Spark research](https://www.spark.money/research/tokenized-treasuries-onchain-yield); [crypto.news 2026 guide](https://crypto.news/what-is-a-yield-bearing-stablecoin-a-2026-guide/)
- The GENIUS Act (enacted July 18, 2025) bars stablecoin issuers from paying yield to holders, pushing yield into separate products — [BlockEden forum summary](https://blockeden.xyz/forum/t/yield-bearing-stablecoins-the-2026-breakout-category-everyones-watching-but-whos-actually-taking-the-risk/4002); [The Block, Sept 2026: stablecoin holders forgo $12B a year in yield](https://www.theblock.co/newsletters/tokenization-briefing/2026-09-24-stablecoin-holders-are-foregoing-12-billion-a-year-in-yield-heres-why-416286)
- Exchange "earn" yields come from the exchange's own lending, margin finance and trading; "principal protected" labels say nothing about exchange solvency or the peg (summary of a BIS bulletin) — [Rich Turrin (Substack)](https://richturrin.substack.com/p/stablecoin-yield-crypto-exchange)
- Centralized lenders like Celsius invested deposits in high-risk bets; crypto's "safe" yield trade grew to $6B after the 2022 blowups — [Bloomberg, Jan 2026](https://www.bloomberg.com/news/articles/2026-01-27/crypto-s-safe-yield-trade-hits-6-billion-after-2022-blowups); [Bloomberg Law](https://news.bloomberglaw.com/crypto/cryptos-safe-yield-trade-hits-6-billion-after-2022-blowups)
- Delta-neutral/basis products rely on custody at exchanges; an exchange insolvency could impair the hedge — [arXiv 2604.17167 (search summary)](https://arxiv.org/html/2604.17167)
- CEX.IO Savings (paid, undated promotional post): up to 20% APY on 19 assets, rates 2-20%, including stablecoins; CEX.IO staking (since 2020) covers PoS tokens, not stablecoins — [AMBCrypto paid post](https://ambcrypto.com/?p=152213)
- General USDT yield on reputable platforms about 2-8% (promotions up to 12%); fixed terms lock funds 30-90 days, flexible terms pay less with instant access — [MEXC learn article](https://www.mexc.com/learn/article/usdt-staking-how-to-earn-interest-on-tether-with-high-apy-rates/1)

### Inferences
- If the benchmark is V7 computed without interest, any interest earned on the bot's idle cash is pure excess return with very low variance; this is the one source that could plausibly produce a high t-stat, but only if weight tracking vs V7 is tight (see the arithmetic section).
- Liquidity constraint: V7 must be able to buy BTC at its decision time. Only flexible (instant-redeem) products fit; a 30-90 day lock breaks V7 replication and creates tracking error far larger than the yield.
- Incremental risk: the account already carries CEX.IO custody risk; an earn product adds the risk of the exchange's lending/trading book and possibly a stablecoin peg. For $56, the expected yield (about $1-2/yr) is small in dollars; the main value is in the metric and as a design pattern for when the account grows.
- If the quote currency is USD (fiat) rather than a stablecoin, converting to a stablecoin to earn yield adds conversion cost and peg risk; this needs checking against how V7 trades (BTC/USD vs BTC/USDT).
- Cash-and-carry (long spot, short perpetual/future to collect funding/basis) is infeasible: no derivatives or margin on this account.

### Gaps
- CEX.IO's current savings/earn terms (assets, APY, flexible vs locked, eligibility by jurisdiction, counterparty) could not be verified; the only source is an undated paid post.
- No primary 2026 regulatory filing or post-mortem on exchange earn-program failures was retrieved.

## 8. Ensembles, model averaging and allocating among strategies by evidence (Hedge, Bayesian model averaging, risk parity across sleeves)

### Takeaway
Equal-weight combinations are hard to beat out of sample (the "forecast combination puzzle"), and data-driven weighting needs far more data than the bot has; an ensemble reliably beats the best single strategy only when components have real, weakly correlated edges. With one weak core and sleeves that failed their tests, an allocator has nothing good to allocate to; a fixed, pre-registered small blend is safer than adaptive weighting.

### Cited Findings
- The simple average of forecasts often beats sophisticated weighting out of sample in finite samples (the forecast combination puzzle), attributed to estimation error in the weights — [Frazier et al., Solving the Forecast Combination Puzzle, arXiv 2308.05263](https://arxiv.org/pdf/2308.05263); [ResearchGate, On the Forecast Combination Puzzle](https://www.researchgate.net/publication/275897165_On_the_Forecast_Combination_Puzzle); [Lee & Lee 2025 WP](https://economics.ucr.edu/repec/ucr/wpaper/202514.pdf)
- Mixed evidence on combinations vs the best single model: one study found individual nonparametric models beat their combinations out of sample; others find that selecting one best model is not reliably superior — [Lee, Combining Forecasts with Many Predictors (chapter)](https://faculty.ucr.edu/~taelee/paper/chapter7.pdf)
- DeMiguel, Garlappi & Uppal (RFS 2009): none of 14 optimization models consistently beat 1/N on Sharpe, certainty-equivalent or turnover across 7 datasets; for 25 assets calibrated to US equities the sample mean-variance rule needs about 3,000 months of data to beat 1/N; error-reduction methods shrink that only moderately — [RePEc](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html); [NBER conference PDF](https://conference.nber.org/confer/2006/si2006/ap/uppal.pdf); [LBS](https://london.edu/faculty-and-research/academic-research/o/optimal-versus-naive-diversification-how-inefficient-is-the-1n-portfolio-strategy-p7805)
- A later paper argues 1/N becomes near-optimal when the number of assets is large, irrespective of sample size — [JFQA, Why naive 1/N diversification is not so naive](https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/4969319F5B1F3E350FB7FC8A73BA9F65/S0022109023001175a.pdf/why-naive-dollar-1n-dollar-diversification-is-not-so-naive-and-how-to-beat-it.pdf)
- In vol management, combination strategies underperformed the originals in 72 of 103 cases out of sample (Cederburg et al.) — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X2030132X)
- Trend ensembles across lookbacks (Hurst-Ooi-Pedersen 1/3/12-month; Zarattini et al. nine Donchian lookbacks, equal-weighted) are the main positive example of fixed-weight combination in trading — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [SSRN 5209907](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907)
- In a non-trading benchmark, a stacked ensemble scored worse out of sample than an equal-weight pool — [Oxford Football Forecasting ensemble page](https://fatih.ai/worldcup2026/models/ensemble/)

### Inferences
- An ensemble beats the best single strategy out of sample when (a) components each have a positive edge, (b) they are weakly correlated, and (c) weights are fixed or slow (equal or inverse-vol), not fitted. For the bot, (a) fails for every tested sleeve (no direction edge, grid failed, V8 failed), so allocating "by evidence" via Hedge/BMA would mostly learn noise; with daily data over 30-90 days the weights would be dominated by BTC's recent direction.
- Adaptive allocators (Hedge, BMA, online portfolio selection) can be useful as a monitor that demotes a sleeve after sustained underperformance, but should be judged by a pre-registered rule on long horizons, not used to chase short-term winners.
- Risk parity across sleeves at $56 hits the same 23-point rounding problem as multi-asset weighting.
- Most common traps: fitting combination weights on the same data used to pick components; counting a multi-lookback trend ensemble as "diversified" when the components are highly correlated (see the arXiv 2510.23150 title); evaluating the ensemble only in full sample.

### Gaps
- No trading-specific study was found showing an adaptive allocator (Hedge/multiplicative weights, Bayesian model averaging) beating the best single strategy out of sample after costs in crypto.

## 9. Summary table for the report writer (realistic ranges, evidence quality, fit) — all values are inferences from the findings above

### Takeaway
For this account and this metric, effort is best spent on execution fidelity against V7 and, if CEX.IO offers a flexible product with acceptable counterparty risk, yield on idle cash. A multi-horizon trend ensemble is a reasonable long-horizon robustness project. Vol targeting, constant-mix/grid, multi-coin rotation, market making and cash-and-carry are either refuted by the bot's own tests, infeasible at $56, or both.

### Inferences
| Class | Realistic net edge vs V7 (spot, $56, 0.25% taker) | Worst drawdown | Evidence quality post-2021 | Fit / feasibility at $56 | Can it pass a 30-day t-stat vs V7? |
|---|---|---|---|---|---|
| Better execution of V7 (maker-first with fallback, exact weight tracking) | small but low-variance (saves up to 0.25% per trade; cuts tracking error) | same as V7 | strong in microstructure terms; local measurement needed | high | the only realistic path, together with yield |
| Yield on idle cash (flexible earn / T-bill token) | ~1.5-2.5%/yr on the idle share, if available | counterparty tail risk (total loss of the deposited part) | yields documented; CEX.IO terms unverified | medium (platform, liquidity, peg) | yes in principle, only if tracking error vs V7 is very small |
| Multi-horizon trend ensemble / replacement for V7's trend model | ~0 expected; lower parameter risk | similar to V7 (-45% to -65%) | moderate (one small OOS 2022-2026 paper, many blogs, one SSRN full-sample paper) | high | no (needs years) |
| Volatility targeting (V8-style) | negative to ~0 in long-only spot | slightly lower than V7 | strong negative OOS evidence in equities; bot's own test failed | low (rounding) | no |
| Constant-mix / Shannon's demon / grid | negative vs trend in trending regimes; +sigma^2/8 only vs a half-exposure benchmark | about half of BTC's drawdown | theory strong; BTC evidence blogs only; bot's grid failed | infeasible (needs about a 93% BTC move to trade at $56) | no |
| Multi-coin rotation / cross-sectional momentum / risk parity | ~0 or negative long-only after costs | similar to or worse than BTC | weak/mixed; better results need shorts or institutional costs | infeasible (2-4 slots) | no |
| Passive market making / mean reversion | negative (adverse selection) | inventory risk | no supportive crypto evidence; bot's grid failed | infeasible | no |
| DCA / value averaging for deposits | not an edge (lump sum wins in ~58-83% of BTC windows) | DCA lowers drawdown | media-level evidence | relevant only to deposits | not applicable (exclude deposits from the metric) |
| Cash-and-carry | n/a | n/a | n/a | infeasible (no derivatives) | n/a |

### Gaps
- All numeric ranges in this table are my synthesis; none is a published estimate for this exact setting.
- Memory: no stored user notes bore on this task (the memory index was empty).
