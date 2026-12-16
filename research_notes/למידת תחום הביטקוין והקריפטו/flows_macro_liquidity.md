# Flows, macro and liquidity drivers of bitcoin: spot ETF flows, stablecoin supply, global liquidity, the dollar, rates, equities, treasury companies

Scope: which flow and macro variables have evidence of predicting BTC returns, volatility or drawdowns at daily-to-monthly horizons, and which of them a small bot can use for free and point-in-time (PIT). Written 2026-12-16 for the domain-learning research (charter `00_charter.md`). Builds on, without repeating, `research_notes/נתונים ומקורות לבוט ביטקוין/onchain_and_flows_evidence.md` (ETF flows: DWF 0.54 backward vs 0.03 forward correlation, Concordia VAR, Farside timing; stablecoin issuance 2017-2020 studies; PIT status of vendor data) and `macro_sentiment_calendar_evidence.md` (NY Fed SR1052, Karau, IMF spillover notes, M2 lag-scan critique, RRP near zero, the event-volatility evidence).

**Access limits this session (read before using the numbers).** WebFetch could not reach papers.ssrn.com or researchsquare.com (host not allowed in this session), so no paper full text was read. The shared WebSearch budget ran out several times mid-session, and queries on 2026 ETF outflow streaks, DXY/real-yield OOS papers and Fidelity/Coinbase/42 Macro research never ran. Paper claims below come from search-engine excerpts of abstracts and pages and are marked "(excerpt)". Where an excerpt mixed several pages, the attribution is flagged. Data availability on the allowed hosts (data.binance.vision, Bitstamp) and in the local files was checked directly, by file listing and HTTP status only. No relation in the data was computed, so the held-out data was not touched.

**Prior in-repo results that bound this domain (do not redo).** The bot's own C11 E2 direction model with VIX, S&P 500, DVOL, funding, F&G, OI and taker failed 4 of 4, with a 48-51% hit rate ([KNOWN_LIMITS.txt L68](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt)). The arena's macro inputs (spx and dxy 30-day change, vix) peaked at t 1.43. Lab macro rules sat below the twin from 2022 (`research_notes/נתונים ומקורות לבוט ביטקוין/bot_current_data_and_findings.md` L113, L161-166; `reports/נתונים ומקורות לבוט ביטקוין.md` L20, L55). The collector already pulls FRED DTWEXBGS, VIXCLS, DGS10, SP500 and DTB3 every 12 h, and also ETF flows, logged "for information" only (bot_current_data_and_findings.md L49, L112, L276).

Grades (charter section 6): [E] out-of-sample or repeated evidence; [P] partial, in-sample or single source; [N] tested and failed; [?] claim without evidence (lore).

## 1. Spot ETF net flows (2024+): do flows lead price or follow it?

### Takeaway
Most of the 2024-2026 evidence says flows **follow** price: past BTC returns drive daily net flows, and flows add little or nothing to next-day or next-week return forecasts once past returns are controlled. The one "flows predict next-day returns" result (Lim) comes with feedback and reversal caveats and is sensitive to aligning US-session flows with 24/7 BTC returns (Fabus et al.). Flows as a **direction** signal: [N]-leaning, from several independent in-sample studies. Flows as a **volatility or drawdown** signal: no study found ([?]). For a trend-following core, ETF flows mostly measure a lagged, return-chasing crowd that the trend rule already front-runs.

### Cited Findings
- Oefele (SSRN 5114273; published in Economics Letters 2025): BTC price changes are the primary driver of daily net ETF flows, not the reverse (excerpt). [P] — [SSRN 5114273](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5114273)
- Lim, "The Price Impact of Spot Bitcoin ETF Flows" (SSRN 6592830; the five largest US spot ETFs, January 2024 to April 2025):
  - Flows explain about 21% of daily return variation and "predict next-day returns", with a bidirectional feedback loop (excerpt).
  - Unconditional post-flow returns show no reversal, but individual flow shocks do reverse once future flows are controlled (excerpt).
  - Conflict: the earlier in-repo note recorded Lim's 21% and 53 bp per $100M as **same-day** figures. The next-day claim is unverified. [P] — [SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830)
- Fabus, Vartiak, Stalmasekova and Kicova, "Spot Bitcoin ETF Flows and Bitcoin Returns: Timestamp Alignment and Asymmetric Feedback" (SSRN 7545019, posted September 2026): after aligning ETF trading-day timestamps with 24/7 BTC returns, prior BTC returns predict flows, while flows predict returns only marginally (excerpt). The details of the "asymmetric" feedback (inflows vs outflows) were not obtained. [P] — [SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019); [ML-Quant listing](https://www.ml-quant.com/papers/ssrn/7545019/)
- Concordia thesis (2024-2025 data): ETF flows add no significant predictive information for BTC returns once past returns are included. The reverse link is strong, and flows explain at most about 1.8% of return variance (excerpt). [P] — [Concordia Spectrum](https://spectrum.library.concordia.ca/id/eprint/997714/)
- Mazur and Polyzos (SSRN 5452994, September 2025) call ETF capital flows the dominant single factor in BTC price formation. Their evidence is largely a high R² on price **levels**, a weaker test that is prone to spurious regression (excerpt). [P/?] — [SSRN 5452994](https://papers.ssrn.com/sol3/Delivery.cfm/5452994.pdf?abstractid=5452994&mirid=1&type=2); [ResearchGate](https://www.researchgate.net/publication/395815410_Spot_Bitcoin_ETFs_The_Effect_of_Fund_Flows_on_Bitcoin_Price_Formation); earlier paper by the same authors: [SSRN 4810965](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4810965)
- Kim (SSRN 7604580) studies whether US search attention turns into spot-ETF flows. Only the title was seen. It places flows downstream of retail attention, which itself follows price. [?] — [SSRN 7604580](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7604580)
- From the earlier in-repo notes, for context:
  - DWF Labs (694 trading days to 2026-10-16): flows correlate 0.54 with the previous 5 days' return and 0.03 with the next 5 days'. About one fifth of inflows may have been basis-trade capital. — [Cointelegraph](https://cointelegraph.com/news/bitcoin-etf-flows-follow-price-trends-dwf-labs?amp=&amp=)
  - CME hedge-fund net shorts (mostly the short leg of the basis trade) fell 89% from the December 2024 peak by November 2026, so some outflows are basis unwinds, not bearish views. — [CryptoBriefing](https://cryptobriefing.com/hedge-funds-unwind-bitcoin-basis-trade/)
  - Farside's table is completed in the US evening or the next European morning. First prints are partial and get revised. — [Farside all data](https://farside.co.uk/bitcoin-etf-flow-all-data/)
- A public GitHub analysis of 686 days finds raw flows have almost no power over the next day's return and focuses on unexpected (residual) flows (via the earlier note). — [GitHub btc-etf-residual-flow](https://github.com/azusayamaguchi/btc-etf-residual-flow)

### Inferences
- **Flows ≈ a lagged trend-follower.** If returns drive flows (Oefele, DWF, Fabus, Concordia), a daily trend core such as V7ns already acts on the same information earlier. Adding flows as a direction input double-counts the trend and adds revision and timing risk.
- **Materially different uses, all untested ([?]):**
  - (a) Flow **surprise magnitude** (|residual flow| after past returns) as an input to the next-day or next-week volatility forecast. The analogy is on-chain exchange net inflows, which predict BTC volatility in arXiv 2411.06327 (earlier note).
  - (b) **Outflow streaks**, or flow-price divergence, as drawdown context.
  - (c) The return-chasing **feedback loop** may have made 1-4-week momentum stronger in the ETF era. This is a diagnostic question for the trend core, not a new signal.
- **Alignment rule:** day-t Farside flows may be used only from the next European morning. Same-day alignment would manufacture the 0.54 backward correlation into a fake "prediction" (Fabus; DWF).
- ETF creations concentrate demand in US hours, near the funds' NAV strike. That is a clock and execution topic, already covered by `seasonality_calendar.md` (US-hours liquidity [E]). It is not a direction signal.

### Gaps
- No full text of Lim or Fabus et al., so specifications, the asymmetry result and any out-of-sample tests are unknown.
- No study was found on ETF flows → realized volatility or drawdowns, or on the 2025-2026 outflow regime (that search never ran: budget exhausted).
- No study of the ETF premium/discount or of IBIT options flow as a predictor (also noted as a gap in the earlier note).

## 2. Stablecoin mint/burn and total supply: predictive?

### Takeaway
For **direction**, stablecoin issuance mostly follows prices: the 2017-2021 literature, later reviews, and a 2026 preprint with a Holm correction find only fragile directional effects. The newer, more defensible use is **volatility or regime**. A 2026 SSRN preprint (Pan) finds weekly USDT and USDC supply growth predicts BTC's variance proxy at 1-2 weeks but not its direction, and a 2026 preprint models stablecoin liquidity as a regime input to density forecasts. Supply is computed from issuer contracts, so it is close to point-in-time and free (DefiLlama), but it is not on this session's allowed download list. Grades: direction [N]-leaning or [P]; variance [P] (a single recent preprint).

### Cited Findings
- Lei Pan, "One Dollar, Two Signals: Stablecoin Growth, Issuer Rotation, and Crypto Risk" (SSRN 7731500, 2026; weekly data, 2021-2025), all (excerpt):
  - USDT and USDC supply growth predicts BTC's variance proxy at one and two weeks, but not its direction.
  - Only 3 of 24 directional horizon tests survive a 5% Holm correction.
  - Intercept shifts, other lag lengths and subsamples weaken parts of the evidence.
  - Whether the tests are out-of-sample was not stated in the excerpt.
  - [P] — [SSRN 7731500](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7731500)
- "Stablecoin Liquidity as a Crypto-Native Regime Signal: State-Dependent Density Forecasts for BTC, ETH, and SOL" (Research Square preprint; 2020-2026) treats stablecoin activity as a signal of changing regimes rather than a constant linear return predictor. Its coefficient evidence is strongest for BTC and ETH (excerpt). [P] — [Research Square rs-9715935](https://www.researchsquare.com/article/rs-9715935/v1)
- A VAR study, "The Impact of Stablecoins on Bitcoin Returns", appears in a low-tier outlet. Its results were not read. [?] — [drpress](https://drpress.org/ojs/index.php/ajmss/article/view/32611); [ResearchGate](https://www.researchgate.net/publication/399220796_The_Impact_of_Stablecoins_on_Bitcoin_Returns_An_Empirical_Analysis_Based_on_VAR_Model)
- CryptoQuant (via Forklog): over 60-day windows, BTC fell 9.5% on average when USDT supply shrank and rose 7.6% when it grew. This is a descriptive, contemporaneous split, not a predictive test. [?/P] — [Forklog](https://forklog.com/en/cryptoquant-says-usdt-supply-growth-is-key-to-a-sustainable-bitcoin-recovery/)
- Practitioner reviews:
  - Issuers mint against customer orders, so supply growth can follow rising prices, and both share drivers (risk appetite, dollar funding costs, leverage demand). — [dollar-bitcoin.com](https://dollar-bitcoin.com/stablecoin-flows-and-bitcoin/)
  - Research does not support a universal "supply leads BTC" rule. — [TurboStrategy blog](https://www.turbostrategy.io/blog/can-stablecoin-supply-predict-bitcoin-price)
- From the earlier in-repo note, for context:
  - Ante, Fiedler and Strehle (FRL 2021): 565 issuance events, 2019-2020. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1544612320316810)
  - Kristoufek (2021): issuance mostly reacts to price. — [survey, arXiv 2507.13883](https://arxiv.org/html/2507.13883)
  - About 92% of week-to-week SSR moves are explained by BTC's own price. — [Substack](https://chetandugar.substack.com/p/310b-in-stablecoins-is-cryptos-dry)
  - USDT exchange inflows have no meaningful effect on BTC volatility (a different variable from supply growth). — [arXiv 2411.06327](https://arxiv.org/pdf/2411.06327)
- Peg stress is documented: USDC fell to about 0.88 in March 2023 (SVB), and a Federal Reserve note calls the SVB run the trigger of a wider stablecoin sell-off (via `instruments_venues.md`). [E: event] — [Federal Reserve FEDS Notes](https://www.federalreserve.gov/econres/notes/feds-notes/in-the-shadow-of-bank-run-lessons-from-the-silicon-valley-bank-failure-and-its-impact-on-stablecoins-20251217.html)

### Inferences
- The usable stablecoin variable is **supply growth as a volatility or regime input** (an extra HAR regressor at the 1-2-week horizon), not a direction trigger. This fits the bot's finding that magnitude is forecastable and direction is not.
- Two conflicting volatility results should be reconciled before use: supply **growth** predicts variance (Pan), while USDT exchange **inflows** do not (arXiv 2411.06327).
- **Locally testable proxies (new; nothing found in the literature, so [?]):**
  - The implied **USDT/USD basis**: Binance BTCUSDT ÷ Bitstamp BTCUSD − 1, computable from minute data already on disk (Binance from 2017-08). A persistent USDT premium points to offshore demand for stablecoin dollars; a discount points to stress or exit.
  - The **USDC/USDT peg** from Binance USDCUSDT daily klines (file verified for 2021-01; start date not checked).
  - Note: the Coinbase premium, a close cousin, was judged contemporaneous in the earlier note, so the prior for direction is low. The plausible use is risk or volatility.
- Data fit: DefiLlama supply history is free and near-PIT (on-chain), but it must be pulled on the user's PC. Here it is forward data.

### Gaps
- Pan's out-of-sample design and effect sizes are unknown (no full text).
- No post-2021 out-of-sample replication of issuance → direction was found.
- No study of the USDT-implied basis or of peg deviation as a BTC predictor.

## 3. Global liquidity (Fed balance sheet, M2, TGA/RRP), the dollar, real yields: evidence at what horizon, and PIT issues?

### Takeaway
The famous liquidity-BTC link is mostly **co-movement over long, overlapping windows**:
- Alden and Callahan: BTC moved in the same direction as global M2 in 83% of 12-month windows and 74% of 6-month windows, with an average rolling correlation of 0.51 at 12 months and 0.36 at 6 months.
- "Lead" claims (Howell/Capital Wars 11-13 weeks; Keyrock about 13 weeks; a 42-day best lag in the earlier note) all come from in-sample lag scans or Granger tests.
- The only out-of-sample academic material found points the other way: macro-crypto links found in-sample do not beat a historical mean or random walk out-of-sample, and the surviving predictive content is mostly technical.
- Dollar and real-yield correlations flip sign or fade across regimes, and the bot's own arena already found DXY, S&P and VIX direction inputs not alive.

Horizon: weeks to months, with only about 15 independent 12-month windows in BTC's history. Grade: lead claims [P] (in-sample, practitioner); out-of-sample direction value [N]-leaning.

### Cited Findings
- Alden and Callahan (September 2024 report commissioned by Lyn Alden Investment Strategy and written by Sam Callahan; via press coverage):
  - BTC moved in the same direction as global liquidity (global M2) in 83% of 12-month periods and 74% of 6-month periods.
  - The average correlation is 0.51 on a 12-month rolling basis and 0.36 on a 6-month basis. A 0.94 correlation is cited for May 2013 to July 2024 (levels).
  - BTC ranks above gold, then equities, then bonds.
  - The link breaks around crypto-specific events (Mt. Gox, Terra/Luna) and at valuation extremes.
  - [P] (in-sample, overlapping windows, levels) — [Benzinga](https://benzinga.com/z/41030248); [CryptoSlate](https://cryptoslate.com/bitcoins-correlation-with-global-liquidity-outshines-gold-and-stocks/); [CryptoPotato](https://cryptopotato.com/bitcoin-emerges-as-key-liquidity-barometer-correlating-with-global-money-supply-trends-research/)
- Michael Howell (CrossBorder Capital, "Capital Wars"): a lead of about 11-13 weeks from global liquidity to BTC, based on in-sample Granger tests and correlation scans (excerpt). [P/?] — [Capital Wars Substack, "What drives bitcoin"](https://capitalwars.substack.com/p/what-drives-bitcoin)
- Keyrock: global liquidity has historically led risk assets, and "our own data confirmed the strongest fit at 13 weeks" (excerpt; not peer-reviewed, no out-of-sample test shown). [P/?] — [Keyrock](https://keyrock.com/the-liquidity-source-that-leads-bitcoin/)
- Practitioner coverage of the same thesis. [?] — [Nasdaq/Bitcoin Magazine](https://www.nasdaq.com/articles/how-global-liquidity-fuels-bitcoin-price-growth); [Bitcoin Magazine](https://bitcoinmagazine.com/markets/global-liquidity-fuels-bitcoin-price)
- arXiv 2512.22326, "Expert System for Bitcoin Forecasting: Integrating Global Liquidity via TimeXer Transformers": global M2 from 18 economies enters with a 12-week lag structure. Its claim is long-horizon forecast accuracy; the excerpt shows no standalone lead-time or out-of-sample significance test. [P] — [arXiv 2512.22326](https://arxiv.org/abs/2512.22326v1)
- Doctoral thesis (Aliro Sanhueza, UDP, 2026): 67 variables are significant in-sample, only 29 improve out-of-sample performance at even one horizon, and just 4 beat the random walk consistently, with predictive content concentrated in technical indicators (excerpt; the asset scope is assumed to be BTC/crypto from the search context). [P, out-of-sample] — [UDP thesis PDF](https://doctorados.udp.cl/cms/wp-content/uploads/2026/06/Tesis_Doctoral_Aliro_Sanhueza.pdf)
- A second result in the same search: "no specification outperforms a rolling historical mean in out-of-sample forecasting of Bitcoin returns". An in-sample macro-crypto link does not survive the cost of estimating it out-of-sample (excerpt). Whether this comes from the UCLouvain master's thesis or the UDP thesis was not verified. [P] — [UCLouvain thesis record](https://thesis.dial.uclouvain.be/entities/masterthesis/72acee92-ef31-4233-a1de-74dbb979e3c1); [UDP thesis PDF](https://doctorados.udp.cl/cms/wp-content/uploads/2026/06/Tesis_Doctoral_Aliro_Sanhueza.pdf)
- Arthur Hayes's USD liquidity index:
  - The formula is the Fed balance sheet − RRP − TGA, credited to his essay "Teach Me Daddy". Liquidity rises when the balance sheet grows or RRP/TGA fall; the three parts do not always move together. — [TradingView "Arthur Hayes USD Liquidity Index"](https://my.tradingview.com/chart/USCBBS/Giz0oXxR-Arthur-Hayes-USD-Liquidity-Index); [Hackernoon republication of "Teach Me Daddy"](https://hackernoon.com/teach-me-daddy); [ChainCatcher 2022 republication](https://chaincatcher.com/en/article/2078564)
  - Hayes linked a BTC pullback to a roughly $300B drain in dollar liquidity, partly from the government rebuilding cash buffers (the TGA), and uses the framework for entry timing. These are practitioner views with no quantified test. [?] — [Yahoo Finance](https://finance.yahoo.com/news/arthur-hayes-says-300b-liquidity-084126976.html); [Cryptonews](https://cryptonews.com/news/arthur-hayes-net-liquidity-bitcoin-strategy/); [Hayes Substack](https://cryptohayes.substack.com/p/sasa)
- From the earlier in-repo note, for context:
  - M2 → BTC on daily returns: same-day correlation 0.02. The best lag, 0.16 at 42 days, was chosen in-sample. The 180-day rolling correlation has swung between +0.95 and −0.90 since 2021. — [CryptoSlate](https://cryptoslate.com/the-truth-about-when-m2-money-supply-and-the-dollar-move-bitcoin-price-what-influencers-arent-telling-you/)
  - The RRP was near zero ($0.637 bn on 2026-03-19), and QT ended 2025-12-01. — [CryptoSlate](https://cryptoslate.com/while-the-world-watches-oil-prices-one-critical-fed-liquidity-backstop-is-almost-empty/)
  - The real-yield correlation was about −0.95 in mid-2022. — [Fortune](https://fortune.com/2022/07/12/bitcoin-price-bond-yield-crypto-inflation-correlation/)
  - DXY: about −0.4 in 2022-23, fading toward zero in 2025-26. — [CryptoSlate](https://cryptoslate.com/does-a-weaker-dollar-drive-bitcoin-price-now/)
  - Fed tightening *raised* BTC in Karau's high-frequency identification (pre-2021). — [EconPapers](https://econpapers.repec.org/RePEc:zbw:bubdps:412021)
  - BTC was orthogonal to US monetary news intraday (NY Fed SR1052). — [NY Fed](https://www.newyorkfed.org/research/staff_reports/sr1052)
- PIT facts (earlier note):
  - FRED values are revised. ALFRED keeps vintages (`realtime_start`/`realtime_end`, `vintagedates`), so PIT reconstruction is possible. — [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html); [FRED vs ALFRED](https://fred.stlouisfed.org/docs/api/fred/fred_vs_alfred.html)
  - The bot's "dxy" is FRED DTWEXBGS, not ICE DXY. — [DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS)
- Data on the allowed hosts, checked this session by HTTP status:
  - Binance spot **EURUSDT** daily klines exist from 2020-01 (the 2019-12 file returns 404). EUR is the largest DXY weight, so this is a usable dollar proxy.
  - **PAXGUSDT** (tokenized gold) exists (checked for 2021-01).
  - Binance USDT-M **XAUUSDT** perps exist from 2025-12. **QQQUSDT, NVDAUSDT, COINUSDT and MSTRUSDT** perps exist in 2026-06 but not 2026-01 (start month not narrowed).
  - Local `frozen/rf_daily.csv` holds the 3-month bill rate from 2011-12-01 to 2025-12-19. Local Coin Metrics `ReferenceRateEUR` is populated for only 7 days, so it gives no EUR history.
  - Source: direct checks of data.binance.vision paths and local files.

### Inferences
- **Why the evidence looks strong but trades poorly:**
  - (i) Level-on-level correlations of two trending series (0.94) are spurious-regression prone.
  - (ii) "Same direction in 83% of 12-month windows" uses heavily overlapping windows. The effective sample is about 11-13 non-overlapping years, and BTC itself rose in most of them.
  - (iii) Lag scans (42 days, 10-13 weeks, 84-90 days) are in-sample selections.
  - (iv) "Global M2 in USD" mechanically embeds the dollar through FX translation, so part of any "M2 leads BTC" result is "the dollar moved BTC and M2 together".
- **Net liquidity after 2025:** with the RRP near zero, Hayes's formula collapses to roughly Fed assets − TGA, and TGA swings (Treasury cash management) dominate the weekly changes. Any history-based coefficient from 2021-2023, when the RRP drained by trillions, describes a different plumbing regime.
- **Horizon mismatch:** the claimed effects sit at 1-3 months and longer. V7ns already makes daily trend decisions that react within weeks, so a slow macro tilt can add value only if it anticipates turns before the trend does. No out-of-sample evidence shows that.
- **DXY and real yields:** the bot's arena already tested the dollar's 30-day change as a direction input (t 1.43, not alive). Re-testing direction with EURUSDT would redo a failure. Only a materially different use (for example tail-risk scaling in macro-dominated regimes) would justify it, and no evidence for that was found.
- **The short-rate regime is locally testable** (rf_daily, 2011-2025) but has very low power: about 4 hiking or cutting regimes, with contradicting signs (BTC rallied during the 2017 hikes and crashed in the 2022 hikes; Karau finds a positive effect of Fed tightening pre-2021).

### Gaps
- No peer-reviewed out-of-sample test of global M2 or US net liquidity → BTC returns, volatility or drawdowns was found (consistent with the earlier note).
- Searches for DXY/real-yield out-of-sample papers and for Fidelity Digital Assets, Coinbase Institutional and 42 Macro research did not run (budget exhausted). 42 Macro's regime model is proprietary in any case.
- Release timing of the liquidity components was not verified this session: H.4.1 weekly (Wednesday levels, published Thursday afternoon US time), TGA daily via the Daily Treasury Statement (next business day), RRP daily (same day), global M2 monthly with lags and revisions. This schedule is commonly stated but must be confirmed before any PIT test.
- The full texts of the Alden/Callahan report and the TimeXer preprint were not read.

## 4. BTC-equities correlation regimes and risk-on/off: usable for risk scaling?

### Takeaway
Since 2020, BTC behaves as a high-beta risk asset:
- Its correlation with equities is mostly positive (about 0.2 over the full sample per CME), rises in stress (IMF), and BTC falls on most equity-down days.
- It is a "high-risk diversifier", not a safe haven.
- For **prediction**, the one out-of-sample survivor in the literature is the **change** in BTC's stochastic correlation with stocks (Yae and Tian, OOS R² 2.69%), from a single study. The bot's C11 E2 found VIX and S&P levels useless for daily direction.
- For **risk scaling**, an exogenous equity-stress flag (VIX spikes) is plausible for tail risk, but evidence is blog-level. The bot's own-price risk overlays (vol targeting, drawdown brake) already failed, so a new overlay must beat those, not just holding.
- Grades: correlation regime [E] descriptively; prediction [P]; VIX-spike overlay [?].

### Cited Findings
- CME Group (2025): since 2020 BTC has moved from no meaningful relationship with equities to a largely positive correlation, with a full-sample correlation of about 0.2. BTC is "not protected from scenarios of market fear" (excerpt). [E, descriptive] — [CME Group](https://www.cmegroup.com/insights/economic-research/2025/why-is-bitcoin-moving-in-tandem-with-equities.html)
- UCLouvain master's thesis (2014-2025): BTC is best described as a high-risk diversifier, not a reliable hedge or safe haven against equity stress. No market showed a negative correlation with BTC, and results at the 1% equity tail were mixed (excerpt). [P] — [UCLouvain PDF](https://thesis.dial.uclouvain.be/bitstreams/28e2fe1f-932c-4318-90b1-2ac1f89cd42c/download)
- CryptoSlate analysis (excerpt):
  - The sign depends on the measure: about −0.62 on log prices but +0.40 on returns.
  - BTC fell on 76 of 115 equity-down observations, averaging −1.03%.
  - Asynchronous prices and only three larger sell-offs limit any protection claim.
  - The exact page within the result set was not verified. [P] — [CryptoSlate](https://cryptoslate.com/?p=561138)
- A Decrypt column summarizing the literature: correlations and spillovers spike in stress. It cites an IMF estimate that BTC shocks explain a mid-teens percentage of global equity-volatility variation. [P] — [Decrypt](https://decrypt.co/351063/professor-coin-when-bitcoin-sneezes-how-crypto-and-equities-caught-the-same-cold?amp=1); IMF primary: [IMF GFSN](https://www.imf.org/en/Publications/global-financial-stability-notes/Issues/2022/01/10/Cryptic-Connections-511776) (BTC-S&P correlation 0.01 in 2017-19 → 0.36 in 2020-21); [IMF WP/2023/213](https://www.imf.org/en/publications/wp/issues/2023/09/30/new-evidence-on-spillovers-between-crypto-assets-and-financial-markets-539476) (correlation rises in risk-off; equities are the main senders)
- VIX: a practitioner Substack notes that the last three sharp BTC sell-offs of its year coincided with VIX spikes above 30. An older Yahoo piece reported an inverse BTC-VIX relation. Both are informal, short-window observations. [?] — [BM Pro Substack](https://bmpro.substack.com/p/bm-pro-daily-evaluating-bitcoins); [Yahoo Finance](https://ca.finance.yahoo.com/news/bitcoin-price-counters-vix-confirming-043114707.html)
- Yae and Tian (Physica A 2022), via the earlier note: well-known predictors fail out-of-sample. The survivor is the change in BTC's stochastic correlation with stocks, with an OOS R² of 2.69% for BTC. [P, out-of-sample within one paper; no post-publication replication found] — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0378437122002928)
- Chicago Fed WP 2026-16, via the earlier note: BTC's Nasdaq exposure becomes insignificant once the Dow is controlled for, and the Nasdaq has no predictive power after that control (abstract-level). [P] — [Chicago Fed](https://www.chicagofed.org/-/media/publications/working-papers/2026/wp2026-16.pdf?sc_lang=en)
- Lim, "Issuance Shocks in Mature Crypto Markets" (via `seasonality_calendar.md`): the cycle-4 halving CAR was −41.5% versus +172.2% in cycle 3, attributed to equity co-movement and financialisation. [P] — [SSRN 6589402](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6589402)
- Bot result: VIX and S&P 500 do not predict daily direction (C11 E2, 0 of 4). [N] — [KNOWN_LIMITS.txt L68](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt)

### Inferences
- **Correlation is a description, not a forecast.** High BTC-equity correlation says equity shocks will transmit. It does not say when they come. The forecastable part is that BTC's own volatility and tail risk rise together with equity stress, which is the same "magnitude yes, direction no" pattern the bot already found.
- **Materially new relative to the failed overlays:**
  - The failed volatility-target and drawdown-brake overlays used BTC's own price.
  - An **exogenous** stress input (VIX jump, or a jump in BTC-SPX correlation) could in principle de-risk *before* BTC's own volatility rises, for example over a weekend after a Friday equity sell-off.
  - This is the only equity idea worth one pre-registered test, judged on CVaR and MaxDD at CAGR ≥ V7ns − 1 point (the charter criterion).
- The Yae-Tian correlation-change predictor is the single macro-family candidate with any out-of-sample support. It was published in 2022, so 2022-2026 is a natural post-publication test window.
- At 85 USD the minimum order (0.00026 BTC, about 20-25 USD) makes exposure steps about 25% of the account, so any scaling overlay is coarse. At 250 and 1,000 USD it becomes fine-grained.

### Gaps
- No rigorous, peer-reviewed study isolates VIX spikes → BTC drawdowns or forward CVaR (the search found only commentary).
- No local equity history: QQQUSDT perps on Binance start in 2026, and FRED SP500 and VIXCLS history lives only on the user's PC.
- IMF departmental-paper figures relayed by Decrypt were not verified at the primary source.

## 5. Corporate treasury buying (Strategy/MicroStrategy and other treasury companies) as a flow signal

### Takeaway
There is no rigorous predictive evidence. The one quantified study (K33, 2023) found that BTC **fell** about 2.2% on average on Strategy's purchase-announcement days, with the move reversing within days. The +6.2% average during actual buying windows is contemporaneous, because purchases are disclosed after the fact. In 2025-2026 the structural flow changed:
- Treasury-company premiums collapsed. Strategy went from a multi-x premium to a discount, with mNAV below 1 in July 2026 when BTC was about $64.6k, 48.7% under its October 2025 high of $126,080.
- Roughly 40% of BTC treasuries traded below NAV.
- Below 1x mNAV, issuing equity to buy BTC destroys shareholder value, so the 2024-2025 marginal structural buyer is largely switched off, and some smaller firms sold.

Grades: purchase announcement → price [P] (one industry study, IS, pre-2024); mNAV as a regime or tail-risk flag [?] (structural argument, no test).

### Cited Findings
- K33 Research on MicroStrategy purchases (via CoinDesk, June 2023):
  - Announcement days averaged about −2.2% for BTC, with the short-term impact tending to reverse in the following days and no clear evidence of a prolonged adverse effect.
  - Weekly returns averaged slightly positive (another write-up says about −0.2%).
  - Buying periods (the actual purchase dates) averaged about +6.2%.
  - K33's reading is that the market absorbs the news that a known large buyer has finished.
  - [P] — [CoinDesk](https://hotfix.coindesk.com/markets/2023/06/28/microstrategys-bitcoin-purchases-tend-to-be-short-term-negative-for-prices-research-shows); [Yahoo/CoinDesk](https://malaysia.news.yahoo.com/microstrategys-bitcoin-purchases-tend-short-142218974.html)
- A separate analysis of 28 purchases through 2021: the announcement-day drop averaged about 1.43%, and the market was above the purchase price 60.7% of the time (excerpt). [P] — [Bitcoinist](https://bitcoinist.com/research-impact-microstrategy-purchases-bitcoin/)
- Context on large buys and stock reactions. [?] — [Decrypt](https://rhino.decrypt.co/292448/microstrategy-biggest-bitcoin-buys); [Yahoo Finance](https://finance.yahoo.com/news/microstrategy-largest-bitcoin-purchase-shakes-201333808.html)
- DEXTools News (2026-07-26): BTC at $64,633, a 48.7% drawdown from the $126,080 high of October 2025. Strategy's mNAV fell below 1 for the first time in 2026; about twenty companies were below 1. [P, snapshot] — [DEXTools](https://www.dextools.io/news/bitcoin-treasury-dat-model-mnav-below-1-twenty-companies-july-2026)
- Sector-wide discounts:
  - 37 BTC treasury companies traded below NAV, including Strategy and Twenty One Capital at about 17% discounts.
  - Strategy went from about a sevenfold premium to a 21% discount, and Metaplanet's mNAV fell from 237% to 10%.
  - These are snapshots from different months; the exact page within this result set was not verified (excerpt). [P] — [Yahoo Finance/DL News](https://finance.yahoo.com/news/bitcoin-treasury-slump-deepens-40-212654322.html); [DL News](https://dlnews.com/articles/markets/bitcoin-treasury-blues-mount-as-40-percent-trade-at-discount/); [KuCoin blog](https://www.kucoin.com/blog/bitcoin-treasury-companies-strategy-below-nav-2026)
- Mechanics (excerpts):
  - Below 1.0x mNAV, a firm cannot issue stock to buy BTC without destroying shareholder value.
  - If BTC rises 7% and the stock only 3%, mNAV falls.
  - Consolidation is expected, with stronger players buying weaker treasuries at a discount.
  - [P] — [CoinMarketCap Academy](https://coinmarketcap.com/academy/article/bitcoin-treasury-companies-losing-financing-edge-2026); [DL News](https://dlnews.com/articles/markets/why-bitcoin-price-rally-is-not-good-for-treasuries/); [KuCoin news](https://www.kucoin.com/news/flash/crypto-treasury-firms-face-survival-of-the-fittest-in-2026-as-premium-era-ends); [Cointelegraph/Standard Chartered](https://cointelegraph.com/news/digital-asset-treasuries-mnav-collapse-standard-chartered)
- Treasury firms below NAV and a Sequans BTC exit (a small treasury selling BTC). [P] — [Cointelegraph](https://cointelegraph.com/news/crypto-treasury-firms-below-nav-sequans-bitcoin-exit)
- Research overviews of the treasury-company (DAT) model and its risks (not read in full). [P] — [Galaxy Research](https://www.galaxy.com/insights/research/bitcoin-digital-asset-treasury-dat-mstr-naka); [VanEck](https://www.vaneck.com/us/en/blogs/digital-assets/an-examination-of-digital-asset-treasuries/); [Cornerstone Research PDF](https://www.cornerstone.com/wp-content/uploads/2026/06/Digital-Asset-Treasuries.pdf); [DL News "spiral of doom"](https://www.dlnews.com/articles/markets/spiral-of-doom-as-one-in-three-treasury-companies-lose-premiums/)

### Inferences
- **Treasury companies are reflexive, pro-cyclical buyers.** Premium → issuance → BTC buying → price → premium. The loop ran in reverse in 2025-2026. That makes their buying a *lagging* amplifier, like ETF flows, not a leading signal.
- **Point-in-time quality is good.** Purchases are disclosed in SEC 8-K filings with acceptance timestamps, so an event study can be truly PIT. The historical list must be built on the user's PC: sec.gov is not an allowed host here.
- **Possible uses:**
  - (a) A K33-style announcement-day dip as a small **execution tilt**: if the core plans to buy on a Monday with a fresh 8-K, wait until after the US open. The size is a few basis points per trade at most.
  - (b) **mNAV < 1 at the largest holder** as a tail-risk context flag (no structural bid, possible forced sales or consolidation). The event count is far too small for any statistical test; use it for shadow logging and scenario stress tests only.
- **Concentration risk:** a few treasury companies hold a large share of supply. A forced liquidation would be a weekend-gap-style tail event. That belongs in the risk engine's stress scenarios, not in a predictor.

### Gaps
- No academic event study of treasury-company purchases or mNAV on BTC prices was found, and no update of K33 covering the 2024-2026 mega-purchases.
- One search excerpt claimed that MSCI excluded treasury companies, including Strategy and Metaplanet, from its indexes on 11 November. The page and year were not verified; treat it as unconfirmed.
- Strategy's current holdings and mNAV as of December 2026 were not obtained.

## Candidate hypotheses

Common rules for all: pre-register in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run. Count every variable, lag and threshold as a trial (Holm over the family, deflated Sharpe). Historical results are screening only: the held-out year is in-sample. Real proof comes from a forward shadow with fixed evaluation dates. Every feature is lagged to its true availability time. Volatility tests use the bot's current HAR-RV as the base. Profit tests use V7ns and hold. Risk tests use MaxDD and CVaR at CAGR ≥ V7ns − 1 point.

| id | idea | source(s) | evidence grade | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| flows_macro_liquidity-H1 | ETF flow **surprise magnitude** as a volatility input: \|residual flow z\| (flow after regressing on the past 5 days' BTC return), available from the next 08:00 UTC, added to HAR for next-day and next-5-day RV | Fabus et al. 2026; Lim; DWF; GitHub residual-flow; analogy to on-chain net inflows → vol (arXiv 2411.06327) | ? (no direct study) | forward-data (Farside first prints and SoSoValue, both already collected "for information"; history pull on the user's PC) | no | Data: Farside daily flows 2024-01-11+, first-print where logged, otherwise final with a 1-day extra lag; Bitstamp RV. Metric: QLIKE and MSE of RV forecasts, rolling out-of-sample. Benchmark: HAR (current). Pass: Diebold-Mariano p < 0.05 after Holm, both on 2024-25 and in the forward shadow from 2026-12-13 (pre-set dates). No direction test: the literature is null. |
| flows_macro_liquidity-H2 | **Stablecoin supply growth** (USDT+USDC, 7- and 14-day log change) as a 1-2-week volatility regressor | Pan (SSRN 7731500, 2026); Research Square rs-9715935 | P | forward-data (DefiLlama stablecoin supply API, free and near-PIT; pull history on the user's PC) | no | Data: daily total supply 2019+, Bitstamp RV. Metric: QLIKE of the 5- and 10-day RV forecast, out-of-sample from 2022. Benchmark: HAR. Pass: DM p < 0.05 after Holm (2 variables = 2 trials) and the same sign in 2019-2022 and 2023-2026. Direction explicitly excluded. |
| flows_macro_liquidity-H3 | **Implied USDT/USD basis** (Binance BTCUSDT ÷ Bitstamp BTCUSD − 1 at 00:00 UTC) and the **USDC/USDT peg** as stress inputs: (a) HAR regressor; (b) basis or peg z < −2 → flag for 10-day drawdown risk | Peg-stress events (Fed FEDS Note on SVB/USDC); Coinbase-premium evidence (earlier note: contemporaneous); Griffin-Shams-type Tether flow literature | ? | none (data on disk plus data.binance.vision) | yes | Data: Binance and Bitstamp minutes 2017-08 to 2026-12; Binance USDCUSDT 1d. Metric: (a) QLIKE vs HAR; (b) next-10-day max drawdown and CVaR(5%) after flag days vs the unconditional base rate, block bootstrap. Pass: (a) DM p < 0.05 after Holm; (b) conditional CVaR worse than base by ≥ 30% relative with p < 0.05, holding in both 2017-2021 and 2022-2026. Four trials in total. |
| flows_macro_liquidity-H4 | **US net liquidity** (Fed assets − TGA − RRP) 13-week change sign, at a lag fixed a priori at 13 weeks (Howell/Keyrock; no lag scan), as a slow cap on V7ns exposure (cap at 50% when negative) | Hayes "Teach Me Daddy"; Howell/Capital Wars; Keyrock; Alden/Callahan | P (in-sample, practitioner) | forward-data (FRED/ALFRED vintages of WALCL, WTREGEN, RRPONTSYD pulled on the user's PC) | no | Data: ALFRED vintages 2014-2026 (PIT). Metric: ΔSharpe, CAGR, MaxDD, CVaR vs V7ns; walk-forward plus PBO. Benchmark: V7ns, hold. Pass: ΔSharpe > 0 with p < 0.05 after Holm, MaxDD not worse, PBO < 0.5, and not negative in both 2014-2020 and 2021-2026. Expected to fail; run once to retire the lore. |
| flows_macro_liquidity-H5 | **Global M2** (USD) 12-week-lagged 13-week change, **decomposed** into local-currency M2 growth vs the FX-translation part, → BTC 4-12-week return sign | Alden/Callahan 2024; arXiv 2512.22326 (12-week lag); CryptoSlate M2 critique | P (in-sample) | forward-data (central-bank M2 series via FRED on the user's PC; monthly, revised) | no | Data: monthly 2013-2026 with vintage-aware lags (at least 1 month of publication delay). Metric: out-of-sample R² vs the historical mean (Campbell-Thompson) and Clark-West p; non-overlapping monthly steps. Pass: OOS R² > 0 with CW p < 0.05 for the local-currency part (if only the FX part works, record it as "dollar, not liquidity"). Two trials. |
| flows_macro_liquidity-H6 | **Short-rate regime** from the 3-month bill: 126-day change > +50 bp ("hiking") → cap V7ns exposure at 50% | Karau (Fed tightening raised BTC pre-2021) vs the 2022 crash; 2025 cut meetings weakest (earlier note) | P, conflicting | none (`frozen/rf_daily.csv` 2011-12 to 2025-12; extend with the collected DTB3) | yes | Data: rf_daily plus Bitstamp daily. Metric: ΔSharpe, MaxDD, CVaR vs V7ns. Pass: ΔSharpe ≥ 0, MaxDD better by ≥ 5 points, block-bootstrap p < 0.05, holding in both 2014-2019 and 2020-2025. Warning: about 4 regimes, so power is very low; run only as a cheap retirement test. |
| flows_macro_liquidity-H7 | **Exogenous equity-stress overlay**: VIX close > 30 or 5-day VIX change z > 2 (lagged 1 US day) → no new core buys and exposure capped at 50% for 5 days. Target is tail risk, not direction. | IMF stress spillovers; CME 2025; CryptoSlate (76/115 equity-down days); BM Pro (VIX > 30 coincidences); C11 E2 null for direction | ? / P | forward-data (FRED VIXCLS history 1990+ on the user's PC; already collected forward) | no | Data: VIXCLS 2014-2026, Bitstamp daily. Metric: forward 10-day CVaR(5%) and MaxDD of V7ns vs V7ns + overlay; event study of BTC forward returns after flags vs base rate. Benchmark: V7ns, plus the failed own-price drawdown brake as a comparator. Pass: CVaR better with CAGR ≥ V7ns − 1 point, p < 0.05 after Holm, and better than the own-price brake. |
| flows_macro_liquidity-H8 | **Yae-Tian replication**: the monthly change in 60-day BTC-S&P return correlation → next-month BTC return, tested only on the post-publication window | Yae and Tian (Physica A 2022), OOS R² 2.69% | P (single study, OOS) | forward-data (S&P 500 daily: FRED SP500, 10 years, or another free source on the user's PC) | no | Data: daily BTC and S&P, expanding-window estimation, evaluation 2022-06 to 2026-12. Metric: OOS R² vs historical mean, Clark-West p; then a long/flat timing overlay vs V7ns. Pass: OOS R² > 0 with CW p < 0.05; economic ΔSharpe vs V7ns > 0 is required before any shadow. |
| flows_macro_liquidity-H9 | **ETF-era feedback diagnostic**: did return-chasing ETF flows strengthen 1-4-week BTC momentum after 2024-01-11? A diagnostic for the trend core's lookback, not a new signal. | Oefele; Lim (bidirectional feedback); DWF 0.54 backward | ? | none (Bitstamp daily) | yes | Data: Bitstamp daily 2017-2026. Metric: autocorrelation of 5- and 20-day returns, and TSMOM(1-4w) Sharpe, pre vs post 2024-01-11, with a block bootstrap of the difference. Pass: post-pre difference > 0 with p < 0.05. Note: the post sample is about 3 years and includes the opened held-out year, so the result is informational only; no lookback change without a forward test. |
| flows_macro_liquidity-H10 | **Treasury-company announcement dip** as an execution tilt: on days with a fresh Strategy 8-K purchase disclosure, delay planned core buys until after 14:30 UTC (US open) or until the next day | K33 2023 (−2.2% announcement days, reversing); Bitcoinist (−1.43%, 28 events) | P (IS, pre-2024) | forward-data (SEC EDGAR 8-K acceptance times and the strategy.com purchase list, built on the user's PC) | no | Data: about 100+ purchase disclosures 2020-08 to 2026-12, Bitstamp minutes. Metric: BTC return from disclosure time to +6h/+24h/+72h vs matched same-weekday controls. Pass: mean < 0 with p < 0.05 in both 2020-2023 and 2024-2026, and a simulated execution saving > 0 after fees. Value is a few bp per core trade, so priority is low. |
| flows_macro_liquidity-H11 | **mNAV regime flag**: largest treasury company's mNAV < 1 (from equity price, shares and holdings in its filings) → tail-risk context. Forward shadow only. | DEXTools 2026-07; DL News; CoinMarketCap; Standard Chartered via Cointelegraph; Galaxy | ? | forward-data (equity price, SEC filings) | no | Forward shadow from 2026-12-13: log the flag daily; pre-set evaluation 2027-12-31 of BTC 30-day CVaR in flag-on vs flag-off days. Pass: CVaR worse by ≥ 30% relative with p < 0.05 (expected underpowered; informational). No historical test (too few events). |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| flows_macro_liquidity-R1 | Build a **forward PIT macro/flow recorder** at weight 0 that stores the value, its as-of time and its first print. **Already collected:** ETF flows (Farside, plus SoSoValue if keyed), FRED (VIX, SP500, DTWEXBGS, DGS10, DTB3). **To add:** ALFRED vintages of WALCL, TGA and RRP for net liquidity; DefiLlama stablecoin supply daily; the USDT-implied basis and USDC peg from its own pulls; Strategy 8-K purchases and mNAV inputs. Keep a revision log (first print vs final) for every series. | data / learning | Farside revisions and FRED/ALFRED docs (earlier notes); Fabus et al.; Pan |
| flows_macro_liquidity-R2 | Add a **data-timing guard** (a V0.11 rule-enforcement bot): every feature declares an availability time, and the backtester and live engine refuse a feature before that time. Examples: ETF day-t flow from day t+1 08:00 UTC; FRED daily from the next US business day; weekly H.4.1 only after its release; monthly M2 only after publication plus 1 month. A unit test fails the build if any feature is used before its declared time. | rule enforcement / research hygiene | Fabus et al. (alignment); DWF (0.54 backward vs 0.03 forward); earlier PIT notes |
| flows_macro_liquidity-R3 | Keep **flow and macro variables out of direction**. Allow them only in the volatility/risk layer (HAR regressors, event context, stress flags). This confirms the earlier freeze on new direction searches for ETF flows, stablecoins, M2, VIX, S&P and the dollar. | strategy architecture | Concordia; Oefele; Pan (3/24 Holm); UDP thesis; C11 E2 0/4; arena t 1.43 |
| flows_macro_liquidity-R4 | Method rules for liquidity tests: fix lags a priori (13 weeks), never scan; count each lag or variable as a trial; use changes, not levels; use non-overlapping or HAC/overlap-robust inference; report pre/post 2024-01-11 and pre/post RRP exhaustion (2025) separately. | research hygiene | Alden/Callahan (overlapping windows); CryptoSlate M2 lag-scan critique; [Fed IFDP 853, inference in long-horizon regressions](https://www.federalreserve.gov/econres/ifdp/inference-in-long-horizon-regressions.htm) |
| flows_macro_liquidity-R5 | Before any "global liquidity" claim, decompose global M2 in USD into local-currency growth and FX translation. If only the FX part works, it is a dollar effect, and the bot already found the dollar not alive. | research method | Inference from Alden/Callahan, Howell and the CryptoSlate M2 critique |
| flows_macro_liquidity-R6 | Build a read-only **macro-stress monitor** for the owner and the AI supervisor. Inputs: VIX > 30, BTC-SPX 60-day correlation, stablecoin peg deviation > 0.5%, USDT basis, ETF outflow streaks, net-liquidity 13-week change, largest treasury company's mNAV < 1, CPI/FOMC calendar. It gets **no trading authority**: anything that wants authority goes through PREREG → shadow → owner approval → 24 h wait. | safety / operations / rule enforcement | IMF stress spillovers; Fed FEDS Note (USDC peg); DAT sources; Hayes formula |
| flows_macro_liquidity-R7 | Mark **2024-01-11 (spot ETFs) as a structural break** in all datasets and studies. ETF custody distorts exchange-reserve flows, basis-trade capital contaminates ETF flows, and US-hours liquidity concentration changed. Report every result split pre/post. | research method | Earlier notes (CoinDesk exchange reserves; CME basis unwind); DWF (one fifth basis capital) |
| flows_macro_liquidity-R8 | Add a **treasury-company and ETF concentration stress scenario** to the risk engine: a −20% to −30% weekend gap from forced selling, with outflows following price. Check that exposure caps, order handling and the guardian survive it at 85, 250 and 1,000 USD. | risk / safety | DEXTools; DL News; Cointelegraph (Sequans exit); Galaxy DAT research |
| flows_macro_liquidity-R9 | Spend no money on macro or flow data. Everything needed is free: FRED/ALFRED, Treasury, DefiLlama, Farside, SEC EDGAR, plus Binance EURUSDT, PAXGUSDT and the equity perps for proxies. SoSoValue needs a key and is optional. No venue, instrument, coin or deposit change is needed for any idea in this domain. | data / cost | Provider notes (earlier `providers_availability.md`); direct availability checks this session |
| flows_macro_liquidity-R10 | Library entries for this domain: Alden & Callahan 2024 (liquidity barometer); Howell, *Capital Wars* (book, 2020) and the Capital Wars Substack (in-sample lead claims); Hayes essays (net-liquidity formula, practitioner); Lim; Fabus et al.; Oefele; Pan; Yae & Tian; IMF GFSN 2022 and WP/2023/213; K33 on MSTR; Galaxy, VanEck and Cornerstone on treasury companies. Tag each with its grade and "in-sample/practitioner". | knowledge library | This note |
