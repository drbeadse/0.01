# Crypto market microstructure, order flow, price discovery and liquidity provision: what a slow bot on a thin venue (CEX.IO) can use

Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`). Notes in English; no account data.

**Scope.** This note is about microstructure knowledge for a slow, small, spot-only BTC bot on CEX.IO: price discovery, order-flow toxicity, order-book imbalance, queue dynamics, adverse selection and zero-fee liquidity provision. It looks only for uses that differ from what already failed, and for new evidence.

**Already known; not redone here** (charter §3 and earlier notes):
- Market making at the touch failed: −1.34 bp per fill on held-out days, 93-100% pick-offs live.
- Cross-venue lag as a strategy failed: CEX.IO lags Binance by 1-2 s, and the residue is worth cents.
- Book imbalance (OBI) failed: it predicts 0.1-0.3 bp in 5 s, against a 1.5-2.5 bp spread.
- V7 "smart entry" failed: a limit below the decision price cost 6-66 bp on 137 target changes.
- The whole execution policy is worth only about 0.1-0.8 CAGR points a year.

Sources: `research_notes/מחקר תחרותי לפי המטרה/market_making.md`, `cross_venue_data.md`, `zero_fee_edge.md`, `roadmap_final.md`; `BTC_Bot_Live/research_V0.05/RESULTS.md`.

**Overlap with sibling notes, referenced rather than repeated:**
- `patents_formal-H1`: reference-price collar.
- `patents_formal-H2`: basis-aware timing of already-decided trades.
- `patents_formal-H5`: fill-probability model.
- `seasonality_calendar-H1/H3/H12/H13`: clock-aware execution, quarter-hour micro-timing, funding minutes, fill rate by clock bucket.
- `derivatives_positioning-H6`: flush guard.
- `derivatives_microstructure_evidence.md`: OFI, VPIN and lead-lag summary from an earlier research round.

**Method and limits (read this before trusting any number).**
- The shared web-search budget ran out after 8 searches in this session.
- WebFetch could not resolve `arxiv.org`, `personal.lse.ac.uk` or `stoye.economics.cornell.edu`; these hosts are not in the session's network allowlist. Full texts were therefore NOT read in this session.
- Every external claim comes from one of three places, each marked:
  1. a search-engine summary of the paper or abstract, made this session;
  2. a source verified in an earlier note of this repository, marked "(earlier note)";
  3. the canon of the field, marked **[bg]**: known published work, cited bibliographically, not re-opened this session. Treat [bg] items as pointers to check, not as verified quotes. No page numbers or quotes are invented.

**Evidence grades** (charter §6):
- **[E]** out-of-sample or replicated;
- **[P]** partial, in-sample or a single source;
- **[N]** tested and failed;
- **[?]** claim without evidence.

**Summary for the writer (five lines):**
1. Price discovery happens on the big derivatives and stablecoin venues (perps, Binance, CME in US hours). CEX.IO is a pure follower, with a 1-2 s lag and occasional frozen quotes. Being slow costs this bot nothing for a daily decision, but it makes any resting order on CEX.IO a free option for faster traders.
2. Order-flow toxicity (VPIN, Roll, Kyle λ, Amihud) is not a direction signal for this bot. Its plausible use is as an input to the *volatility, tail and liquidity* forecasts that already work here (`mag_1d`). The evidence is contested: the original VPIN work claims a link, Andersen-Bondarenko find no incremental power, a 2026 crypto study finds Roll and VPIN predictive, and another 2026 crypto study finds VPIN weak.
3. Resting at the touch at 0% fee pays only when four conditions hold: no fast arbitrageurs, queue priority, a spread wider than the expected markout, and no trend drift working against a waiting order. On CEX.IO the venue-wide gross ceiling is cents a day. For a trend follower the drift term dominates, so immediate marketable execution with a price collar is the right default.
4. The best microstructure "timing" signals for the core's own orders are: (a) do not trade into a stale or unfavorable CEX.IO quote; (b) do not wait when the trend is running; (c) choose maker or taker by the venue's measured toxicity state. All of these together are worth at most a fraction of a CAGR point a year. They are fidelity items, not profit items.
5. CEX.IO's specifics: a thin, one-tick book; a pegged liquidity provider that can freeze; the arbitrageurs left in November 2026; volume of about 3 BTC a day. These make venue-health monitoring (toxicity, staleness, spread estimators) a safety requirement, not an alpha source.

---

## 1. Where does BTC price discovery happen (Binance, Coinbase, CME), and how fast does it reach small venues?

### Takeaway
Price discovery in BTC is spread across venues and moves over time, but it is concentrated in the most liquid derivatives and stablecoin markets. In 2019-2021 that meant offshore perpetuals and Binance USDT. In 2023-2024 it was CME futures for most of the time, with spot taking the lead in stress. Fragmented or segmented venues contribute little and follow.

CEX.IO measurably follows Binance and Bitstamp with a 1-2 second lag and never leads. It sometimes freezes for minutes. For a bot that decides daily, this means:
- The leaders matter only as data sources and as the reference price.
- Nothing about being on the discovery venue would help the bot's profit.

### Cited Findings
**Cross-exchange structure and order flow (foundational, dated 2017-2018 sample):**
- Makarov and Schoar (JFE 2020) document large, recurring cross-exchange price gaps for the same coin. They attribute these to barriers to arbitrage capital, which are mainly between regions and to a lesser extent within a country. [E, descriptive] — [EconPapers (JFE 135(2), 293-319)](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:2:p:293-319); [LSE eprint](https://eprints.lse.ac.uk/100409); [Harvard Law forum summary](https://corpgov.law.harvard.edu/2019/09/21/trading-and-arbitrage-in-cryptocurrency-markets)
- The common component of signed volume (net order flow) across exchanges explains about 50% of returns at 5-minute and hourly horizons, and almost 85% at the daily level. The relationship is **contemporaneous**, not predictive. [E, descriptive] — [Harvard Law forum summary](https://corpgov.law.harvard.edu/2019/09/21/trading-and-arbitrage-in-cryptocurrency-markets); [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2020/10/dig-v50-n10-4)
- Exchanges are "non-integrated, independently owned" with separate order books and no mechanism to guarantee the best price. Arbitrage spreads are an order of magnitude smaller for crypto-to-crypto pairs (e.g. BTC/ETH) on the same exchanges. The working paper used tick data from 34 exchanges in 19 countries. — [Harvard Law forum summary](https://corpgov.law.harvard.edu/2019/09/21/trading-and-arbitrage-in-cryptocurrency-markets); [LSE eprint](https://eprints.lse.ac.uk/100409)
- Their price-discovery companion paper finds that the venue that leads varies a lot across exchanges and over time:
  - when markets segment, exchanges with large arbitrage spreads against the US price matter less;
  - in their sample, Bitfinex was most important, with Coinbase and bitFlyer close behind;
  - an earlier note adds that arbitrage deviations affect later prices for up to about 6 hours.

  [P] (pre-2018). — [LSE Research Online 100410](https://researchonline.lse.ac.uk/id/eprint/100410); [AEA Papers and Proceedings entry](https://www.aeaweb.org/doi/10.1257/pandp.20191020); earlier note `נתונים ומקורות לבוט ביטקוין/derivatives_microstructure_evidence.md`

**Who leads, by period:**
- 2013-2014, 7 exchanges, 11 months: Mt.Gox and BTC-e had the highest information share, and smaller exchanges followed with a lag. Dated; both venues are gone. — [CFA digest of Brandvold et al. 2015](https://rpc.cfainstitute.org/research/cfa-digest/2015/10/price-discovery-on-bitcoin-exchanges-digest-summary)
- 2019-2020: perpetuals and futures on unregulated Huobi, OKEx and BitMEX were "much the strongest" for price discovery. CME and US spot reacted rather than led (earlier note). [P] — [Sussex figshare, Alexander and Heck](https://sussex.figshare.com/articles/journal_contribution/Price_discovery_in_Bitcoin_the_impact_of_unregulated_markets/23308262)
- Alexander, Choi, Park and Sohn (J. Futures Markets 2020): BitMEX derivatives led the major spot exchanges, and bid-ask spreads, inter-exchange spreads and relative volumes drive the price-discovery shares (earlier note). [P] — [EconPapers](https://econpapers.repec.org/RePEc:wly:jfutmk:v:40:y:2020:i:1:p:23-43)
- June 2020 to April 2021: Binance's stablecoin pair dominated spot price discovery and Coinbase followed. Critics note that "CME leads" studies often leave out stablecoin volume (earlier note). [P] — [K33](https://k33.com/research/archive/articles/the-regulated-tail-that-wags-the-honey-badger)
- 2021-2022, ten largest exchanges including Binance and Coinbase, Hasbrouck-style measures: price discovery is dominated by the spot market, against exchange-traded products, across all measures and sampling frequencies. The search summary did not show the per-venue shares. [P] — [City, University of London working paper](https://openaccess.city.ac.uk/id/eprint/30528/1/Price_Discovery___BTC_Spot_vs_ETP___v4.pdf)
- September 2023 to September 2024: CME futures typically led Binance spot, with an information share of about 0.54-0.56. Spot led during the 5 August 2024 stress event (earlier note). Preprint. [P] — [arXiv 2506.08718](https://arxiv.org/abs/2506.08718v1)
- A 2021 SEC filing argues that CME futures contribute more to price discovery than spot. Advocacy context. [?] — [SEC exhibit 34-93445](https://www.sec.gov/rules/sro/nysearca/2021/34-93445-ex3a.pdf)

**Arbitrage capacity is shrinking:**
- Kaiko's "Inter-Exchange Flow Pulse" fell sharply in 2025, signalling less arbitrage between venues. When activity runs hot relative to depth, price impact jumps non-linearly (earlier note). [P] — [Kaiko, understanding CEX liquidity data](https://www.kaiko.com/resources/understanding-centralized-exchange-liquidity-data)

**How fast it reaches CEX.IO (own measurements, earlier notes):**
- CEX.IO follows Binance and Bitstamp and never leads.
- The lag that best aligns the series was 1-3 s on 65 of 74 in-sample days and 26 of 38 held-out days.
- In a live 90-minute sample, 72% of co-movement arrived at 1-2 s and 2.7% after more than 5 s. The gap half-life was 1.4 s.
- [E] (pre-registered, held-out). — `research_notes/מחקר תחרותי לפי המטרה/cross_venue_data.md`
- On 2026-12-15, 23:00-23:05, CEX.IO's book stood still at 44,951.1 / 44,951.2 while Bitstamp fell 20 bp and came back. The gap closed because the **reference returned**, not because CEX.IO moved. [P, single episode] — same file
- In a live hour, CEX.IO's pegged liquidity provider "froze" 10-22 bp above Bitstamp for 19 of 65 minutes, and nobody arbitraged it. [P] — `market_making.md`

**Canon [bg] (not re-opened this session):**
- Hasbrouck (1995, J. Finance) defines the information share. Gonzalo-Granger defines component shares.
- Putniņš (2013, J. Financial Markets) shows that both measures mix up leadership with differences in noise between venues, and proposes "information leadership" measures. This matters for any lag measurement in which CEX.IO's quotes are noisy or stale.

### Inferences
- **The discovery hierarchy is a data question, not a venue question, for this bot.** A daily trend core sees the same daily close whether it trades on the leader or the follower, give or take seconds. The value of the leaders is:
  - (a) as the reference price for collars, staleness checks and markouts;
  - (b) as the cleanest data for realized volatility and liquidity features.
- **The order-flow-explains-returns result does not give direction for a daily bot.** The 85% daily figure is contemporaneous, so signed flow is the price move itself, measured another way. This agrees with the bot's failure on direction from Binance positioning and taker metrics (charter §3). Do not re-test daily flow as a direction source.
- **Leadership flips in stress.** A reference built from one venue (e.g. Binance only) is fragile exactly when it matters. A composite reference (median of Binance USD-adjusted and Bitstamp, plus Coinbase from the user's PC) is the microstructure-consistent choice. This supports `patents_formal-H1` and `patents_formal-H8`.
- **The 2026-12-15 episode is the warning sign for every "CEX.IO is cheap or rich against the reference" rule** (`patents_formal-H2`). If gaps often close through the *reference* reverting (transient noise in the leader) rather than through CEX.IO catching up (staleness), a deviation is not an opportunity. This is measurable (H10 below).
- If venues and instruments are opened (charter §2), the discovery venues (perps, CME hours) are where information shows up first. That matters for the instruments track (shorting, V7's real edge), not for timing spot trades.

### Gaps
- Per-venue information shares for Binance against Coinbase in 2024-2026 were not retrieved; the City paper's tables were not readable this session.
- No study of price discovery that includes CEX.IO was found.
- Hautsch, Scheuch and Voigt [bg] ("Building trust takes time", Review of Finance 2024) link cross-exchange price differences to blockchain settlement latency. Not verified this session.

---

## 2. Order-flow toxicity (VPIN etc.): use as a risk or execution signal, not a strategy

### Takeaway
VPIN and related microstructure measures (the Roll measure, Kyle's λ, Amihud) were built to measure the share of informed or "toxic" flow and to warn of liquidity crises. Their predictive value is **contested**:
- Easley-López de Prado-O'Hara: VPIN predicts toxicity-induced volatility.
- Andersen-Bondarenko: with exact trade classification, VPIN has no incremental power for future volatility.
- Easley-O'Hara-Yang-Zhang (2024 working paper; Journal of Financial Markets 2026): in crypto, predictability of market dynamics comes from the Roll measure and VPIN, and is stable through the crypto winter.
- A 2026 Frontiers paper: VPIN's predictive power in crypto is weak.

For this bot, the only defensible uses are:
- as an input to the **volatility, tail and liquidity forecasts**, where the bot already has a working model (`mag_1d`: 67.1% against a 53.3% base rate in the held-out year);
- as an **execution-state** variable.

Any test must control for volume and realized volatility, or it will rediscover them.

### Cited Findings
- **Original claim.** Easley, López de Prado and O'Hara introduced VPIN as a real-time indicator of order-flow toxicity. They report that it predicts short-term, toxicity-induced volatility, especially large moves, using futures data (E-mini S&P 500, WTI crude). [P] (in-sample, futures). — [NYU Stern paper](https://www.stern.nyu.edu/sites/default/files/assets/documents/con_035928.pdf)
- **Critique.** With perfect trade classification, Andersen and Bondarenko find that VPIN has *no incremental predictive power* for future volatility. They argue that its apparent power comes from the trade-classification scheme and from its relation to volume and volatility. [N] for incremental volatility prediction in equity futures. — [CREATES RP 2013-43](https://repec.econ.au.dk/repec/creates/rp/13/rp13_43.pdf)
- **Crypto study (Easley, O'Hara, Yang and Zhang).**
  - **What was tested:** five measures (Roll, Roll impact, Amihud, Kyle's λ and VPIN), January 2021 to July 2023, with machine-learning prediction of "market dynamics" (labels include returns and changes in the Jarque-Bera statistic). Search summaries disagree on the author list; check it on SSRN.
  - **Which measures matter:** predictability "is driven by the Roll measure and by VPIN"; the other measures matter little or not at all for predicting their own market.
  - **Cross-market effects:** BTC's and ETH's Roll and VPIN predict the dynamics of other cryptocurrencies.
  - **Stability and levels:** the results are "little changed during crypto winter". Roll and VPIN levels are high compared with equity and futures markets.
  - **Interpretation:** the Roll measure, which captures autocorrelation, gives "a microstructure foundation for the momentum observed in crypto prices".
  - **Grade:** [P]. One study, 2.5 years, ML accuracy. Trading costs and the exact out-of-sample design were not verified, and there is no post-publication window.

  Sources: [SSRN 5337672](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5337672); [ScienceDirect (J. Financial Markets)](https://www.sciencedirect.com/science/article/abs/pii/S1386418126000261); [working paper PDF](https://stoye.economics.cornell.edu/docs/Easley_ssrn-4814346.pdf)
- **Methodological parent [bg].** "Microstructure in the Machine Age" (Easley, López de Prado, O'Hara and Zhang, RFS 2021) used the same microstructure features with random forests on liquid futures to predict the signs of changes in volatility, spread, autocorrelation and higher moments. — [SSRN-id3345183 copy](https://smallake.kr/wp-content/uploads/2020/08/SSRN-id3345183.pdf)
- **Contrary crypto evidence (2026).** A Frontiers paper reports the "relatively weak predictive power of the VPIN proxy" in cryptocurrency markets. It suggests that algorithmic market making may already have arbitraged away much of the predictive content of order-flow imbalances. [P/N] — [Frontiers in Blockchain 2026](https://www.frontiersin.org/journals/blockchain/articles/10.3389/fbloc.2026.1811716/full)
- **Practitioner evidence (weak).**
  - A Substack study across three crypto exchanges reports that VPIN above 0.7 marks "toxic bursts" that cluster around major moves. The threshold is not validated out of sample. [?] — [The Microstructure Lab](https://themicrostructurelab.substack.com/p/toxic-flow-segmentation-measuring)
  - A 2013 blog applied VPIN to Mt.Gox trades around the April 2013 crash. Informal; no test of predictive power. [?] — [J. Heusser blog](https://jheusser.github.io/2013/10/13/informed-trading.html)
- **Liquidation cascades (earlier note).** Across seven BTC perpetual liquidation cascades, taker-flow variance fell before six. The signal is a population-level precursor, too weak to warn of an individual crash. Single-author preprint. [P] — [arXiv 2607.27070](https://arxiv.org/abs/2607.27070)
- **Order-book features generalize across coins (earlier note and this session).** Bieganowski and Ślepaczuk used Binance Futures tick data from January 2022 to October 2025. They found that the same order-book and trade features have similar importance and shapes across five coins whose market caps differ by an order of magnitude. In a flash-crash analysis, taker and maker strategies diverged, which they read as support for adverse-selection theory. Numeric results were not retrieved. [P] — [arXiv 2602.00776](https://arxiv.org/abs/2602.00776)
- **Daily liquidity measures from candle data.** Brauneis, Mestel, Riordan and Theissen (J. Banking and Finance 2021) compared low-frequency measures with high-frequency order-book benchmarks for BTC and ETH on Bitfinex, Bitstamp and Coinbase Pro:
  - Corwin-Schultz and Abdi-Ranaldo (high, low and close based) track liquidity **changes over time** best.
  - Amihud and Kyle-Obizhaeva are best for **ranking venues and for levels**.
  - No single measure is best for everything.

  [E] (multiple venues, frequencies and benchmarks; a measurement study, not prediction). — [IDEAS/RePEc](https://ideas.repec.org/a/eee/jbfina/v124y2021ics0378426620303022.html); [Mannheim repository](https://madoc.bib.uni-mannheim.de/62108/); [Alpha Architect summary](https://alphaarchitect.com/2021/03/15/how-to-measure-the-liquidity-of-cryptocurrency/)
- **The bot's own volatility model.** `mag_1d` is a logistic regression on log RV over 1, 5 and 22 days. It predicts above-median next-day volatility with 67.9% accuracy against a 54.1% base rate (out of sample 2018-2025, t = 15.8) and 67.1% against 53.3% in the held-out year (t = 5.59). [E] — `BTC_Bot_Live/app/magnitude.py` docstring; `BTC_Bot_Live/research_V0.05/RESULTS.md`
- **Canon [bg].**
  - VPIN (Easley, López de Prado and O'Hara, RFS 2012, "Flow toxicity and liquidity in a high-frequency world"): computed over equal-volume buckets, using bulk volume classification, as the average |buy − sell| / volume over the last n buckets.
  - Kyle (1985) λ: price impact per unit of signed flow.
  - Roll (1984): effective spread from the negative autocovariance of price changes.
  - Glosten-Milgrom (1985): the spread compensates market makers for adverse selection.

### Inferences
- **Where toxicity can plausibly help this bot: risk, not direction.** Both Easley et al. papers predict *distribution changes* (volatility, Jarque-Bera, autocorrelation), not the sign of the next return. The bot's forecasting win is also magnitude (`mag_1d`). The natural test is incremental: do Roll, VPIN, λ, Amihud or the Corwin-Schultz/Abdi-Ranaldo spreads add to `mag_1d`'s log-RV logistic, with volume in the baseline to answer Andersen-Bondarenko? (H1)
- **Jump or tail warning: a separate and weaker hypothesis.** The practitioner "VPIN above 0.7" claims are lore. The academic evidence is contested in equities, and the 2026 Frontiers study is negative in crypto. Test it as an event study with a strong baseline of realized volatility, volume and time of day, and expect a null result. (H2)
- **Data fit (verified in earlier notes, not re-verified here).**
  - Binance spot 1-minute klines (from 2017-08) carry taker-buy volume, so VPIN can be computed with the *exact* taker sign at 1-minute aggregation. Both exact and bulk-classified versions should be computed, because the critique hinges on classification.
  - Bitstamp minute OHLC gives Roll, Corwin-Schultz and Abdi-Ranaldo.
  - Binance USD-M `bookDepth` from 2023-01-01 gives depth (H3).
  - All three come from allowed hosts.
- **Live feasibility on a 4 GB PC.** Daily VPIN, Roll, λ and Amihud from Binance 1-minute klines are trivial to compute and store. Tick-level aggTrades are heavy and should stay in the research sandbox.
- **What NOT to do:**
  - VPIN as an entry or exit signal (direction);
  - CEX.IO's own flow as a toxicity measure for the global market (CEX.IO volume is about 3 BTC a day, too thin);
  - any threshold taken from blogs.
- **Family control.** Several sibling notes propose HAR add-ons: options IV, on-chain, attention, ETF flows, USDT basis. Microstructure add-ons belong to the **same multiple-testing family**. Better still, they should go into one pre-registered combined model, so that the bot does not run 20 separate HAR tests (R7).
- **Downstream use must avoid failed families.** Volatility targeting of the core failed (charter §3). An improved volatility forecast should feed:
  - the prediction score (`mag_1d`),
  - the sleeves (range harvest and volatility sleeve band widths),
  - collar widths,
  - CVaR monitoring,

  and not core exposure.

### Gaps
- The exact out-of-sample accuracy, label definitions and feature importances of Easley et al. (crypto) were not retrieved.
- No peer-reviewed study of VPIN and BTC price jumps was found; this agrees with the earlier note.
- The Frontiers 2026 paper's data and design were not retrieved.
- Whether the bot's data store keeps Binance taker-buy volume is unknown. Probably not, since `alt_day` holds minute candles. It would have to be re-downloaded from `data.binance.vision`.

---

## 3. Zero-fee liquidity provision: when does resting at the touch pay vs get picked off; queue-position models

### Takeaway
Theory and crypto evidence agree. A resting order pays only if the half-spread it earns is larger than the adverse selection it suffers plus the opportunity cost when it does not fill. On this venue:
- **Adverse selection** depends on who takes liquidity. Fast arbitrageurs, against stale quotes, are toxic.
- **Queue position:** in a one-tick market, only the front of the queue earns the spread, and a newcomer at the back gets mostly the adverse fills.
- **Drift:** a trend follower waiting to buy is betting against its own signal.

CEX.IO before November 2026 failed the first condition, and a slow bot always fails the second. The core fails the third (smart entry cost 6-66 bp). After November 2026, the touch looks better (+1.8 bp, post hoc), but the venue-wide gross ceiling is about 0.5-1.2 USD a day. **Zero fees remove the cost of resting; they do not remove adverse selection.**

### Cited Findings
**Maker economics on big crypto venues:**
- Average maker fill markouts on Bybit, Binance USD-M and Hyperliquid were about −0.48 bp before rebates: −0.72 bp at the touch and −0.33 bp at the 5th level, and deeper levels fill far less often (earlier note). Industry research. [P] — [daru.finance](https://daru.finance/research/crypto-adverse-selection)
- On the Binance BTC perpetual, maker fill likelihood is negatively correlated with post-fill returns, and adverse selection grows with the size of the opposite-side queue (earlier note). [P] — [arXiv 2502.18625, "The Market Maker's Dilemma"](https://arxiv.org/pdf/2502.18625)
- A maker strategy is profitable only if adverse selection per fill is below the maker rebate. Fill probability is usually modelled as decaying exponentially with distance from the mid (earlier note). [P] — [arXiv 2409.12721](https://arxiv.org/pdf/2409.12721)
- An execution simulation on Binance and Hyperliquid found fill rates of 8-25%, with fills skewed toward wrong signals, so backtests that assume limit fills overstate results (earlier note). [P] — [The Microstructure Lab](https://themicrostructurelab.substack.com/p/execution-simulation-for-hf-directional)
- Limit orders are adversely selected when informed counterparties fill them just before prices move against the resting order; markouts measure this (earlier note). — [arXiv 2612.12087](https://arxiv.org/html/2612.12087)

**Queue position:**
- Moallemi and Yuan model queue value in large-tick markets as an adverse-selection cost that rises with queue position, plus an option-like component. Queue value can be comparable to the bid-ask spread. A newcomer at the back mostly gets the adverse fills (earlier note). [P] (theory plus US-equity data). — [Moallemi and Yuan, Columbia PDF](https://drupalgsb-test.paas.cc.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf)
- hftbacktest queue models, for simulating resting orders (earlier note):
  - `RiskAverseQueueModel` advances queue position only on trades at your price;
  - probabilistic models also advance on cancellations;
  - the right model must be found "by comparing backtest and real trading results".

  — [hftbacktest: Queue Models](https://hftbacktest.readthedocs.io/en/latest/reference/queue_models.html)

**Toxic arbitrage theory:**
- Foucault, Kozhan and Tham (RFS 2017):
  - Short-lived arbitrage opportunities appear when prices adjust to new information with a lag. They are "toxic" because they expose dealers to trading at stale quotes.
  - Theory predicts that more frequent toxic arbitrage, and faster responses to it, impair liquidity.
  - Tested on triangular arbitrage in FX. A historical parallel: the "SOES bandits" who picked off stale Nasdaq dealer quotes.

  [E] (FX). — [EconPapers (RFS 30(4) 1053-1094)](https://econpapers.repec.org/RePEc:oup:rfinst:v:30:y:2017:i:4:p:1053-1094.); [Warwick WRAP](https://wrap.warwick.ac.uk/83159); [HAL](https://hal.archives-ouvertes.fr/hal-02058262)

**CEX.IO (own pre-registered tests, earlier notes):**
- Touch quoting lost −1.34 bp per fill on 43 never-opened held-out days (t −3.08; pooled 78 days t −4.04). Depth quotes lost 11-18 bp per fill.
- Binance moved against the maker in the 30 s before CEX.IO taker events in every 2026 quarter (−1.8, −2.4, −1.1 and −0.35 bp). This peaked at −4.1 bp (round lots −8.5 bp) on 2026-11-15..19.
- Live: 93-100% of fills were pick-offs, with 60 s markouts of −0.8 to −6.9 bp, and real prints reached a newcomer's quote only 0-2 times in 155 minutes.
- Around 2026-11-21 the arbitrageurs left. Volume fell to about 3 BTC a day, and touch markouts turned to +1.8 bp. This last figure is post hoc, under an optimistic front-of-queue model; the pre-registered R2-H3 failed.
- Ceiling: even as the counterparty of every taker event, gross income would be 0.53 USD a day at the quoted half-spread, or 1.16 at 5 bp.

[E] for the failure; [P] for the post-November improvement. — `research_notes/מחקר תחרותי לפי המטרה/market_making.md`

**Practitioner tooling:**
- Hummingbot's market-making stack exposes safety controls: a global kill switch (stop when P&L falls below a threshold), order-refresh tolerance, inventory skew, and price bands (earlier note). — [Hummingbot kill switch](https://hummingbot.org/client/global-configs/kill-switch/); [Hummingbot strategy configs](https://docs.hummingbot.org/strategy-configs)

**Canon [bg]:**
- Avellaneda-Stoikov (2008): inventory-aware quoting.
- Cartea, Jaimungal and Penalva, *Algorithmic and High-Frequency Trading* (Cambridge UP 2015): adverse selection and optimal liquidity provision; publisher material only, no text read.
- Handa and Schwartz (1996, J. Finance): limit orders pay only when enough of the volatility is not information-driven.
- Linnainmaa (2010, J. Finance): limit-order traders' measured performance is biased downward by adverse selection.
- Budish, Cramton and Shim (2015, QJE): continuous limit order books create latency races, in which stale quotes are sniped mechanically.

### Inferences
- **When resting at the touch pays at 0% fee (a checklist the bot can evaluate):**
  - (i) Measured recent markouts of passive fills are positive, i.e. arbitrageurs are absent (toxic-arbitrage theory; CEX.IO after November).
  - (ii) The order is at the front of the queue. That is only possible by improving the price when the spread is at least 2 ticks (Moallemi-Yuan).
  - (iii) The quote is re-priced against the reference faster than the reference moves. A 5-10 s poller fails this whenever fast takers are present.
  - (iv) For the core: the expected drift over the wait is smaller than the half-spread saved. For a trend follower it is not (smart entry: 6-66 bp lost against a 1-4 bp spread).

  Conditions (i)-(iii) decide whether the passive sleeves or a quoter could make money. Condition (iv) decides core execution.
- **The post-November CEX.IO regime is exactly the "no toxic arbitrage" world that theory says is good for liquidity providers.** But volume is so small that the profit ceiling is cents. It may also be unstable: the arbitrageurs can return when volume does. This makes the regime a monitoring target (R3), not a business. A zero-capital shadow quoter with a pre-registered 30-day rule, as proposed in `market_making.md` §6, remains the only sensible follow-up.
- **"Zero maker fee" is not a rebate.** The literature's break-even condition (adverse selection below the rebate) is not met at a 0 bp rebate whenever markouts are negative, which they are on every big venue measured (−0.3 to −0.7 bp). A retail account never reaches rebate tiers, so no venue change makes passive provision profitable at this size.
- **For simulation fidelity:** any replay of passive core or sleeve orders should use the risk-averse queue model by default, then calibrate against the bot's own real fills. This is the hftbacktest guidance, and it agrees with the bot's own 6/158 fill history.

### Gaps
- No public information on CEX.IO's matching rules: queue priority, self-trade prevention, or whether the pegged liquidity provider has priority. This was also a gap in an earlier note.
- Whether CEX.IO enforces the undocumented `postOnly` flag is still unverified (earlier note).
- No CEX.IO-specific maker markout study exists apart from the bot's own.

---

## 4. Microstructure signals useful for TIMING the core's own orders (not as alpha)

### Takeaway
The economics are set by three numbers:
- the core trades about 6-27 times its equity a year (one-sided);
- the whole spread at 0% fee is about 1-4 bp;
- waiting has a drift cost for a trend follower (smart entry 6-66 bp).

So the ceiling for any timing signal is roughly 0.1-0.8 CAGR points a year, well under 1 USD a year at 85 USD. That stays 0.1-0.8 points at 1,000 USD, since it scales with equity.

Microstructure theory (Almgren-Chriss with alpha decay) says that a trader with zero impact who has short-term drift in the trade's direction should trade *immediately*. Delay is justified only by a predictable, favourable deviation that is larger than the drift.

Timing signals worth a pre-registered check:
- (a) **the delay-cost curve itself**, which gates everything else;
- (b) a **stale or unfavourable-quote guard**, which takes no extra risk;
- (c) **maker or taker chosen by the venue's toxicity state**;
- (d) whether CEX.IO deviations are **staleness or reference noise**, which decides whether basis timing (`patents_formal-H2`) can work at all.

### Cited Findings
- **Value of the execution policy:**
  - Core one-sided turnover is 5.7x equity a year (lower bound, from target changes) to 27x (implied from cost sensitivity), with 13.9 target changes a year.
  - Saving 1-3 bp per traded dollar is worth 0.06-0.82 CAGR points a year, or 0.05-0.69 USD a year at 85 USD.
  - "The execution policy is a FIDELITY item ... not a profit item."

  [E] (internal, in-sample). — `research_notes/מחקר תחרותי לפי המטרה/roadmap_final.md` (check V1)
- **Smart entry:** a limit below the decision price, set from the predicted range, on 137 target changes since 2016, was 6-66 bp more expensive than a limit at the decision price. "V7 buys into strength and the dip does not come"; the current policy is "almost optimal". [E] (internal). — `BTC_Bot_Live/research_V0.05/RESULTS.md`
- **Power:** V7ns makes about 27 core and 29 range-buy trades a year. Live, only a 10 bp effect at a 5-minute wait shows within a year. In the replay venue, one synthetic paired order an hour settles a 5 bp question in days and a 2 bp question in 1-3 months. [E] (internal). — `research_notes/מחקר תחרותי לפי המטרה/self_improving_loop.md`
- **Earlier recommendation, already made:** take at 1-2 ticks; when the spread is wide, use a short-lived inside limit, then take. — `market_making.md` TL;DR
- **Session effects (Kaiko data, mostly via secondary coverage):**
  - The weekend share of BTC volume fell to 13% in early 2024, from 24% in 2018. An earlier note cites 16% in 2024 against 28% in 2019. The figures conflict because the windows and sources differ.
  - Coinbase's average weekend bid-ask spread has widened since Q2 2023.
  - US weekday sessions carry about 47% of volume, and weekday volume runs about twice weekend volume (2026).
  - Binance holds about 30M USD of depth within 1% of mid; Coinbase holds 16-20M USD.

  [P] — [The Block](https://www.theblock.co/news/markets/2024-02-27-bitcoin-weekend-trading-279353); [CoinDesk video (Kaiko)](https://www.coindesk.com/video/only-13percent-of-bitcoin-transactions-in-2024-were-executed-over-the-weekend-kaiko/); [Kaiko research](https://research.kaiko.com/insights/where-did-weekend-crypto-traders-go); [CryptoSlate citing Kaiko](https://cryptoslate.com/how-institutions-made-bitcoin-a-weekday-market-so-retail-takes-on-all-the-weekend-risk/)
- **Funding minutes** (00, 08 and 16 UTC on Binance) carry volatility and turnover spikes (earlier note; covered by `seasonality_calendar-H12`). [E]/[P] — [arXiv 2107.00298 (Alexander, Heck and Kaeck)](https://arxiv.org/pdf/2107.00298)
- **Order-book imbalance on CEX.IO:** OBI5 predicts the next 5 s with rho 0.115 (confirmation, p = 0.004), but the move is 0.1-0.3 bp. [E] (informative), [N] (tradable). — `cross_venue_data.md`
- **Canon [bg]:**
  - Almgren and Chriss (2001, J. Risk): optimal execution trades market impact against timing risk. With negligible impact and drift in the trade's direction, the optimal schedule front-loads.
  - Cartea and Jaimungal (2015, Quantitative Finance), "Optimal execution with limit and market orders": post limit orders, and send market orders when inventory falls behind the target schedule.
  - Stoikov (2018, Quantitative Finance): the "micro-price" estimates fair value from imbalance and spread.
  - Perold (1988, JPM): implementation shortfall, the gap between the paper and the real portfolio.

### Inferences
- **Order of decisions:**
  1. Measure the **delay-cost curve** (H4): the mean signed drift in the trade's direction, 5 minutes to 24 hours after each V7ns target change.
     - If drift at 1 hour is clearly positive, every timing idea that waits more than a few minutes is dominated, and the default should be immediate marketable execution with a collar. This includes `seasonality_calendar-H1`, `patents_formal-H2` and today's 4-hour maker-first fallback.
     - If drift is flat for up to 1-4 hours, short opportunistic windows are allowed.
  2. Decide whether CEX.IO deviations are **staleness** (CEX.IO catches up) or **reference noise** (the leader reverts) (H10). Basis timing only makes sense in the first case.
  3. Only then consider **state-conditional maker windows** (H5): rest briefly at or inside the touch when the venue's toxicity index is low, and take immediately when it is high.
- **Signals not worth using for timing:**
  - CEX.IO OBI and the Stoikov micro-price: at most 0.1-0.3 bp, below the tick in a one-tick book.
  - VPIN as a directional timing signal.
  - Generic hour-of-day return effects. These belong to the seasonality track, and an earlier test of the bot's hourly effects was null.
- **One free improvement needs no test:** never trade *into* an unfavourable stale quote. If CEX.IO's ask is above the composite reference by more than the normal basis plus k·σ, wait for the next refresh or send a limit IOC at the reference plus the normal basis. This is the collar in `patents_formal-H1`; microstructure adds staleness age as an input (R5).
- **Scaling:** at 250 or 1,000 USD the percentages are the same, so the dollar value grows linearly but stays under about 1% a year. Deposits do not change the conclusion that execution is a fidelity item.

### Gaps
- The delay-cost curve has never been measured as a curve; smart entry measured one specific limit-below rule.
- Kaiko's hour-of-day data were not retrieved first-hand this session (secondary coverage only).
- No literature was found on optimal execution for a *trend follower* at zero impact other than the general Almgren-Chriss alpha-decay result [bg].

---

## 5. Small-venue specifics: thin books, stale quotes, arbitrageur presence

### Takeaway
A small follower venue has a characteristic microstructure:
- one-tick spreads most of the time;
- a thin touch, with depth sitting mostly in a pegged liquidity provider's ladder;
- prices that follow the leaders within seconds but sometimes freeze for minutes;
- a taker population that can switch between fast arbitrageurs and almost nobody.

Reported volume on unregulated small venues is often fake, and depth rankings can hide a thin touch. For this bot, these are **operational and safety facts**:
- use a reference price for everything except the fill itself;
- guard against stale quotes;
- monitor toxicity and liquidity regimes;
- handle partial fills.

### Cited Findings
- **Wash trading.** Cong, Li, Tang and Yang (Management Science 2023) studied 29 exchanges: 3 regulated, 26 unregulated. On average more than 70% of reported volume on unregulated exchanges was wash trading; none was found on the regulated ones. They detected it with trade-size distributions, Benford's law, rounding and tail behaviour (earlier note). [E] — [Management Science](https://pubsonline.informs.org/doi/10.1287/mnsc.2021.02709)
- **Depth rankings can mislead.** A search summary of Kaiko's Q1 2025 report listed "CEX.IO, Kraken, and Coinbase" as the most liquid BTC markets, together over 60% of market depth. This is unverified and likely refers to BTC-fiat depth within 1-2% (earlier note). It **conflicts** with the bot's own observation of about 500 USD at the best ask, 3 BTC a day of volume, and about 10 trades and 1,000 USD an hour live. [?] — [Kaiko Q1 2025 report](https://marketing.kaiko.com/hubfs/Kaiko%20Research%20-%20Quarterly%20Report,%20Q1%202025.pdf); `zero_fee_edge.md`; `market_making.md`
- **Kaiko's exchange-ranking method**, as an earlier note records it: trading activity 30%, depth 25%, market quality 20%, momentum 15% and dispersion 10%. The same note also says "liquidity is 15%", so the labels are inconsistent; check the rulebook. Useful as a venue-choice checklist. — [Kaiko Exchange Ranking Rulebook](https://marketing.kaiko.com/hubfs/Factsheets/Kaiko%20Exchange%20Ranking%20Rulebook%20Q4.pdf)
- **Spreads on major venues are tiny:** Bitstamp went from 2.3 to 1.9 bp, Coinbase from over 1 to 0.3 bp, and Kraken from 0.4 to 0.1 bp. BTC 1% depth was about 500M USD at the end of Q1 2025 (earlier note). — [Kaiko, Q2 crypto liquidity update](https://www.kaiko.com/resources/q2-crypto-liquidity-update)
- **CEX.IO spread and basis (own data, 2024-09-30 to 2026-12-09, 1.15M minutes):**
  - **Median quoted spread at the minute close:** 0.01 bp in the validation year, 1.3 bp in the held-out year, and 3.8 bp on 2026-12-09..13. The 95th percentile was 7-8 bp throughout.
  - **Mean half-spread:** 0.57 bp in the validation year, 1.13 bp in the held-out year, and about 2 bp in December 2026.
  - **Basis to Bitstamp:**
    - standard deviation 4.4 bp;
    - autocorrelation 0.77 at 1 minute, 0.23 at 60 minutes and 0.05 at a day, so the venues drift apart for minutes, not hours;
    - in minutes when Bitstamp moved more than 1%, basis p5 / p95 was −45 / +33 bp;
    - one minute after a 4%-in-60-minutes move (276 cases), CEX.IO's ask open minus Bitstamp's open had p5 / p50 / p95 of −17 / +2 / +18 bp.
  - **Fill comparison:** Bitstamp minutes overstate CEX.IO limit fills. A buy 5 bp under the open filled within 60 minutes 80.2% of the time on Bitstamp and 75.1% on CEX.IO.

  [E] (measured). — `zero_fee_edge.md`; `cross_venue_data.md`
- **CEX.IO API facts (earlier note):**
  - Market orders are IOC only and "can be partially executed to prevent Client's possible loss".
  - There is no documented post-only flag. GTD with `expireTime` exists.
  - The tick is 0.1 USD; private calls are capped at 200 points a minute.
  - WebSocket book increments carry `seqId`, and a gap requires a re-subscribe.

  — [CEX.IO Spot API docs](https://trade.cex.io/docs/)
- **Arbitrageur presence and exit:** see section 3. Takers were fast arbitrageurs until about 2026-11-21, then mostly gone, and the pegged LP froze 10-22 bp off for 19 minutes without being arbitraged. — `market_making.md`
- **Toxic-arbitrage theory predicts this pattern:** when toxic arbitrage is frequent and fast, liquidity worsens; when it stops, liquidity improves for the remaining makers, but stale prices last longer. — [Foucault, Kozhan and Tham (RFS 2017), WRAP](https://wrap.warwick.ac.uk/83159)
- **Low-frequency spread estimators.** Corwin-Schultz and Abdi-Ranaldo track a venue's liquidity changes over time from candle data alone. This lets the bot watch CEX.IO's health, and backfill a time-varying cost history, without a full order book. — [Brauneis et al. (JBF 2021), IDEAS](https://ideas.repec.org/a/eee/jbfina/v124y2021ics0378426620303022.html)

### Inferences
- **Thin touch, deep ladder.** CEX.IO likely shows large depth at 1-2% (the liquidity provider's pegged ladder) and a thin, sometimes stale touch. For an order of 13-100 USD the touch is what matters, and the ladder's pegging is what fails when the provider's feed stalls. The bot should never mark positions, compute signals, or trigger risk rules from CEX.IO's mid when it is stale.
- **Venue fragility is a risk factor.** A collapse to about 3 BTC a day, together with a single pegged provider, is what pre-delisting or liquidity-withdrawal looks like on small venues. It is not proof of that. A venue-health monitor with alerts is therefore part of risk control (R3, R10). This is especially true while the 0% fee is the only reason to be on this venue: the fee watchdog is already planned in `roadmap_final.md`.
- **Arbitrageur presence is measurable and switch-like.** The bot can compute it daily from public CEX.IO prints and Binance 1-second klines:
  - the share of taker prints preceded by a same-direction reference move;
  - the share of round lots;
  - the pre-print reference move.

  It is the venue-specific "toxicity" measure that actually matters for this bot's execution (H5). Global VPIN does not capture it.
- **Partial fills and protection rules** make raw market orders on CEX.IO non-deterministic. A limit IOC at a collar price is the safer primitive (R9).
- **With the venue open (charter §2):** a bigger venue would give tighter and more reliable spreads, but the profit difference at this size is basis points. The reasons to move venue are the short and instruments track (V7's real edge) and reliability, not microstructure alpha.

### Gaps
- No independent CEX.IO depth or spread study (Kaiko or similar) was verified. The Kaiko Q1 2025 depth claim stays unverified.
- CEX.IO's regulatory status and its exposure to wash trading were not assessed this session; earlier notes cover regulation.
- Whether the November 2026 arbitrageur exit is permanent is unknown and needs forward data.

---

## Candidate hypotheses

Benchmarks:
- **V7ns / hold** for profit;
- **base rate** for prediction;
- **`mag_1d`** for volatility.

Every historical pass below is a **screen only**, because the held-out year is in-sample for new questions (charter §6). Promotion requires a forward shadow with pre-set evaluation dates, then owner approval.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| microstructure_orderflow-H1 | Microstructure liquidity and toxicity features add to the bot's working volatility forecast: daily Roll (signed 1-min autocovariance), VPIN (exact taker sign and bulk-classified), Kyle λ, Amihud, Corwin-Schultz and Abdi-Ranaldo spreads. Use: prediction score, sleeve bands, collar widths, CVaR. NOT core sizing, since vol-targeting the core failed. | Easley-O'Hara-Yang-Zhang (JFM 2026); Easley et al. RFS 2021 [bg]; Brauneis et al. JBF 2021; Andersen-Bondarenko (critique) | P (contested) | none (download Binance 1-min klines with taker-buy volume from data.binance.vision) | yes | **Data:** Binance BTCUSDT 1-min klines 2017-08→2025-12 (taker buy), Bitstamp minutes. **Metric:** out-of-sample log-loss, Brier and accuracy of `mag_1d` (next-day RV above its 60-day median) and QLIKE of next-day log RV. Expanding walk-forward, refit every 90 rows as in `magnitude.py`. **Benchmark:** `mag_1d` logistic (log RV 1/5/22 d) **plus log volume and abs return** (to answer the critique). **Pass (screen):** log-loss gain ≥ 1% and QLIKE gain ≥ 2%, Diebold-Mariano p < 0.05 after Holm over 6 features plus 1 combined, positive in both 2018-2021 and 2022-2025. Then a forward shadow beside `mag_1d`. |
| microstructure_orderflow-H2 | A VPIN extreme (top expanding decile) warns of large moves in the next 1-24 h beyond what RV, volume and the clock explain. Use: pause sleeve entries and widen collars; never direction. | Easley-López de Prado-O'Hara; Andersen-Bondarenko [N in equities]; Frontiers 2026 (weak); Microstructure Lab (VPIN > 0.7, lore) | P/N | none (Binance 1-min klines) | yes | **Data:** as H1. **Event:** abs return over h > 3·σ_HAR,h for h ∈ {1 h, 4 h, 24 h}. **Metric:** AUC gain and top-decile lift over a baseline logistic (log RV 1 h and 1 d, log volume 1 h, hour-of-day dummies). **Benchmark:** base rate and the baseline. **Pass:** AUC gain ≥ 0.02 and lift ≥ 1.3 for at least one h, Holm over 3 horizons × 2 classification variants, in both halves. Expected to fail. |
| microstructure_orderflow-H3 | Depth thinning on the discovery venue: Binance USD-M depth within ±1% falling below its trailing 5th percentile predicts larger next-4h/24h ranges and cascade days, beyond RV. | Kaiko (non-linear impact when activity outruns depth); arXiv 2607.27070 (population-level precursors only); Oct 2025 crash (earlier notes) | P | none (download `bookDepth` from 2023-01-01, data.binance.vision) | yes | **Data:** `futures/um` `bookDepth` BTCUSDT 2023-01→2026-11; Bitstamp minutes for outcomes. **Feature:** log notional within ±1% (bid + ask), z-score against a trailing 30-day window. **Metric:** AUC gain for range > 2·σ_HAR, plus QLIKE gain for next-day RV. **Benchmark:** HAR / `mag_1d` + volume. **Pass:** AUC gain ≥ 0.02 and DM p < 0.05 after Holm, in both halves (about 2 years each). Low power: forward shadow is mandatory. |
| microstructure_orderflow-H4 | **Delay-cost curve** of the core (a gate for every timing idea): the mean signed drift in the trade's direction from the V7ns decision time to +5 m, 15 m, 1 h, 4 h, 12 h and 24 h. If drift at 1 h is ≥ +2 bp, reject a priori every timing rule that waits > 15 min, and make immediate collared marketable execution the default. | V0.05 smart entry (6-66 bp); Almgren-Chriss alpha decay [bg]; roadmap_final V1 | E (internal, partial) | none | yes | **Data:** frozen-engine V7ns target changes 2016-2025 (in-sample; about 137+), Bitstamp minutes. **Metric:** mean and median signed drift in bp, with day-block bootstrap CIs, per delay. **Benchmark:** the same statistic at 1,000 random times with the same side mix (base rate). **Decision rule (pre-set):** drift(1 h) ≥ 2 bp with CI excluding 0 → "urgent" policy; CI including 0 up to 4 h → windows ≤ 4 h allowed. One descriptive trial, counted. |
| microstructure_orderflow-H5 | **Toxicity-state execution switch** for already-decided core orders: rest at the touch, or 1 tick inside, for W = 5 min when CEX.IO's arbitrageur-presence index over the previous 24 h is below its median, else take immediately. A state-conditional refinement of `patents_formal-H5`. | Foucault-Kozhan-Tham (RFS 2017); Moallemi-Yuan; own CEX.IO regime evidence (`market_making.md`) | P | spot-cexio (public trade history from trade.cex.io; Binance 1-s klines) | yes | **Data:** CEX.IO public prints and bid/ask minutes 2024-09→2026-12; Binance 1-s klines. **Index:** 24 h share of taker prints preceded by a same-direction Binance move ≥ 2 bp within 30 s. **Simulation:** hourly paired synthetic orders (buy and sell, min lot), fills only by real prints trading through, risk-averse queue. **Metric:** shortfall against the arrival composite mid (bp), with non-fill cost at the deadline. **Benchmark:** always-take and always-W-maker. **Pass:** conditional policy beats the better unconditional policy by ≥ 0.5 bp, t > 2.5 (clustered by day), in ≥ 2/3 of months; report the value in CAGR points (expected < 0.3). Gated by H4. |
| microstructure_orderflow-H6 | Candle-based spread estimators (Abdi-Ranaldo, Corwin-Schultz from Bitstamp and Binance OHLC) track CEX.IO's measured daily half-spread. If so, use them as a **time-varying cost model** for 2014-2024 backtests instead of a flat 2 bp. | Brauneis et al. (JBF 2021); zero_fee_edge (flat 2 bp assumption) | E (on major venues) / ? (CEX.IO) | none | yes | **Data:** CEX.IO bid/ask minutes 2024-09-30→2026-12-09 (truth: time-weighted daily half-spread); Bitstamp and Binance minutes. **Metric:** Spearman rho and calibration slope of the estimate against truth. **Benchmark:** constant 2 bp. **Pass:** rho ≥ 0.5 in both halves, with stable slopes. Then re-score the high-turnover sleeve candidates under c_t = a + b·AR_t and report the rank changes (no promotion from this alone). |
| microstructure_orderflow-H7 | Microstructure momentum state: a 30-day variance ratio of 5-min returns (positive intraday autocorrelation, i.e. the Roll measure's sign) as a *continuous* trend-quality multiplier on V7ns exposure. One pre-set cell. Same family as `books_systematic-H11` (Kaufman ER); low prior. | Easley-O'Hara-Yang-Zhang (Roll ↔ momentum); charter §3 (regime detectors failed) | P | none | yes | **Data:** Bitstamp 5-min returns 2014-2025. **Rule:** exposure × 1.0 if VR(12) is above its expanding median, else × 0.5. **Metric:** ΔSharpe, CVaR 5%, MaxDD against V7ns, block bootstrap. **Benchmark:** V7ns and hold. **Pass:** ΔSharpe ≥ +0.10, p < 0.05 after Holm across the trend-quality family, CAGR ≥ V7ns − 1 point. |
| microstructure_orderflow-H8 | **Liquidity-vacuum deep bids:** resting buys at 5/7/10% below the previous hour's composite reference catch thin-venue flash wicks whose 24 h markout is positive. Only the > 4% tail is new; the failed F2 drop family stopped at 4%. Uses idle USD (sleeve); 0% maker fee. | Trader folklore ("stink bids") [?]; Oct-2025 cascade wicks (descriptive, earlier notes); toxic-arbitrage theory (stale prices persist without arbitrageurs) | ? | none to test; deposits for live (one 0.00026 BTC lot is 15-30% of an 85 USD account) | yes | **Data:** Bitstamp minutes 2017-2025; CEX.IO bid/ask minutes 2024-09→. **Fill:** minute low (CEX.IO ask low) < limit × (1 − 10 bp). **Exit:** +24 h close. **Metric:** markout at 1 h, 24 h and 7 d, fills a year, account-level excess over an exposure-matched hold. **Benchmark:** forward returns at random entry times (base rate); F2 results. **Pass:** ≥ 10 in-sample fills per depth, 24 h markout t > 2.5 (Holm over 9 cells), positive in both halves, excess > 0. |
| microstructure_orderflow-H9 | **Inside-the-spread placement** (+1 tick when the spread is ≥ 2 ticks) beats joining the touch for short maker windows. Queue-priority value per Moallemi-Yuan. | Moallemi-Yuan; hftbacktest queue models; earlier note (6/158 fills) | P | forward-data (replay venue on recorded books, then a tiny real canary with owner approval) | no | **Data:** recorded CEX.IO book increments (seqId) and prints; replay venue; then live canary orders at min size. **Metric:** fill rate within W, 60 s and 5 min markouts against the composite reference, shortfall including non-fill cost. **Benchmark:** join-touch; immediate take. **Pass:** shortfall ≥ 0.5 bp better than join-touch over ≥ 200 paired replay orders (about 9 days hourly), confirmed by ≥ 30 live canary fills with no worse markouts. |
| microstructure_orderflow-H10 | **Who closes the gap:** decompose CEX.IO-vs-reference deviations into CEX.IO catching up (staleness) vs the reference reverting (leader noise), before and after 2026-11-21. Sets the reference for collars and decides whether basis timing (`patents_formal-H2`) can work. | Hasbrouck 1995 / Putniņš 2013 [bg]; own lead-lag (`cross_venue_data.md`); the 2026-12-15 episode | E (methods) | none | yes | **Data:** Binance BTCUSDT minutes (to 2026-11-30, USD-adjusted by a rolling 60-min median ratio), Bitstamp minutes, CEX.IO mid from bid/ask minutes 2024-09-30→. **Metric:** VECM error-correction shares α_CEX / (α_CEX + abs(α_ref)) for single and composite references; deviation half-life; information leadership share. **Decision rule (pre-set):** CEX.IO share ≥ 0.8 → staleness model (basis timing allowed for testing); < 0.6 → noise model (drop `patents_formal-H2`, widen collars). Report by regime. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| microstructure_orderflow-R1 | Treat execution as a **fidelity** item. Default core execution is an immediate marketable limit (IOC) at the touch, capped by a collar against the composite reference. Maker windows only if H4 and H5 justify them, never long fallbacks. Cap engineering effort on basis-point shaving (ceiling about 0.1-0.8 CAGR points a year). | execution policy | `roadmap_final.md` V1; V0.05 smart entry; Almgren-Chriss [bg] |
| microstructure_orderflow-R2 | **Microstructure TCA row for every fill**, extending V0.06-3. Fields: arrival mid (CEX.IO and composite), quote age, spread in ticks, estimated queue position, time to fill, markouts at 10 s / 60 s / 5 m / 1 h against the reference, a pick-off flag (the reference moved through the limit before the fill), partial-fill flag. Monthly implementation-shortfall decomposition: delay, spread, adverse selection, opportunity cost of non-fills. | measurement / learning | Perold [bg]; daru.finance; `market_making.md` |
| microstructure_orderflow-R3 | **Venue-toxicity and venue-health rule-bot** (daily). Inputs: arbitrageur-presence index, round-lot share, pre-print reference move, CEX.IO volume and trade count, Abdi-Ranaldo / Corwin-Schultz spread, frequency and duration of stale quotes, maximum deviation from the reference. Break-detection alerts, like the one the 2026-11-21 regime would have raised. Feeds execution-policy choice; never used as alpha. | safety / monitoring | Foucault-Kozhan-Tham; Kaiko flow pulse; Brauneis et al.; `market_making.md` |
| microstructure_orderflow-R4 | **One reference-price service.** A composite of the leaders (Binance USD-adjusted via the USDT/USD basis, Bitstamp; Coinbase on the PC), with a per-source staleness check. CEX.IO's mid is never used for signals, marking, P&L or risk triggers when it is stale. Merge with `patents_formal-H1/H8`. | architecture / data | Makarov-Schoar; arXiv 2506.08718 (leadership flips); `cross_venue_data.md` (frozen book) |
| microstructure_orderflow-R5 | **Stale-quote rule** (enforced as a bot rule). If CEX.IO's book is unchanged for > N s while the reference moved > x bp: no new resting orders (they are free options for faster traders), and no marketable orders against an *unfavourable* stale quote. A favourable stale quote may be taken only for a trade the core has already decided; never create a new trade. | safety / execution | Toxic arbitrage (RFS 2017); Budish-Cramton-Shim [bg]; own episodes |
| microstructure_orderflow-R6 | **Closed-ideas registry ("graveyard check")** with microstructure reasons, so new proposals are auto-flagged. Entries: touch market making at retail size; latency arbitrage from a 5-10 s poller; trading on OBI or the micro-price; VPIN or daily taker flow as direction; rebate farming at retail tiers. | research hygiene | `market_making.md`; `cross_venue_data.md`; Andersen-Bondarenko; arXiv 2409.12721 |
| microstructure_orderflow-R7 | Put all HAR / `mag_1d` add-ons from every note (microstructure, on-chain, options IV, attention, ETF flows, USDT basis) in **one multiple-testing family**. Prefer one pre-registered combined model (HAR-X with shrinkage) over many separate tests. Always include volume and abs return in the baseline. | research method | charter §6; Andersen-Bondarenko critique |
| microstructure_orderflow-R8 | **Microstructure hygiene in research.** RV and returns come from liquid reference venues at ≥ 5-min sampling. CEX.IO best-bid/ask candles are quote extremes, not trades. Limit fills need a trade-through. No pre-2017 minute data for short-horizon rules (bid-ask bounce fakes mean reversion). Time-varying costs if H6 passes. | research method / data | `zero_fee_edge.md`; Brauneis et al.; Roll 1984 [bg] |
| microstructure_orderflow-R9 | **Order-type safety on CEX.IO.** Use limit IOC at a collar price instead of raw market orders, which may be partially filled for "protection". Handle partial fills deterministically. Give every resting order a GTD `expireTime`, so the exchange cancels it if the bot dies. Use only seqId-validated WebSocket books to price resting orders. | execution safety | CEX.IO API docs (earlier note) |
| microstructure_orderflow-R10 | If the venue is opened: choose by **total cost, reliability, proximity to the reference and wash-trading risk** (Kaiko market-quality and depth components; regulated venues per Cong et al.), not by price-discovery leadership. Leadership only matters for where the bot reads data. | venue choice | Kaiko ranking rulebook; Cong et al. (MS 2023); Makarov-Schoar |
| microstructure_orderflow-R11 | **Execution-parameter learning loop.** Hourly paired synthetic orders in the replay venue, with sequential tests (SPRT) and a pre-registered switching rule. Calibrate queue models against real fills. Shadow first; risk-raising changes wait 24 h. | continuous learning | `self_improving_loop.md` (days-to-verdict); hftbacktest docs |
| microstructure_orderflow-R12 | **Liquidity-aware scheduling of non-urgent actions** (sleeve re-centering, transfers, restarts): avoid weekends, funding minutes and the US-open burst, and check CEX.IO's weekend fee schedule (`perWeekend`). Coordinate with `seasonality_calendar-R1` (one clock service). | operations | Kaiko weekend data; CEX.IO API docs; Alexander-Heck-Kaeck |

---

## Verification addendum (2026-12-16)

Method: primary sources reached this session through OpenAlex, arXiv (abstract API and PDFs), IDEAS/RePEc, BIS, ESMA, SEC, GitHub (raw files), data.binance.vision and trade.cex.io (the official docs page, "Last updated: 2026-10-26", plus live public endpoints `get_pairs_info`, `get_ticker`, `get_order_book` called 2026-12-16 about 10:45 UTC). PDFs were read in full where marked "PDF". Hosts outside the allowlist (Kaiko, K33, The Block, CoinDesk, CFA, Harvard Law forum, LSE, City, Frontiers, Columbia, SSRN pages behind a block) were **not** opened; claims resting only on them are "not found". No numbers below are from memory.

| claim | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Makarov-Schoar (JFE 2020): common component of signed volume explains ~50% of returns at 5-min/hourly and ~85% daily | corrected | Published abstract: "The common component explains **80%** of bitcoin returns"; deviations "much larger across than within countries, and smaller between cryptocurrencies". The 50%/85% frequency split is not in the published abstract (it came from a secondary summary). Contemporaneous reading stands. [E, descriptive] | https://ideas.repec.org/a/eee/jfinec/v135y2020i2p293-319.html |
| Makarov-Schoar used tick data from 34 exchanges in 19 countries | not found | Not stated in the published abstract; the working paper was not reachable. | https://ideas.repec.org/a/eee/jfinec/v135y2020i2p293-319.html |
| Makarov-Schoar price-discovery companion (AEA P&P 2019) | confirmed | "Price Discovery in Cryptocurrency Markets", AEA Papers and Proceedings 109, pp. 97-99 (bibliographic only; findings not re-read). | https://api.openalex.org/works/doi:10.1257/pandp.20191020 |
| Alexander, Choi, Park, Sohn (J. Futures Markets 2020, 40(1) 23-43): BitMEX leads spot; spreads and volumes drive discovery | confirmed | Abstract: minute data; "BitMEX derivatives lead prices on major bitcoin spot exchanges"; "Bid-ask spreads, interexchange spreads, and relative trading volumes are important determinants of price discovery". [P] | https://ideas.repec.org/a/wly/jfutmk/v40y2020i1p23-43.html |
| Alexander & Heck, price discovery and unregulated markets | confirmed (bibliographic) | Journal of Financial Stability 50 (2020) 100776. The "much the strongest" quote was not re-read (figshare host not allowed). | https://api.openalex.org/works/doi:10.1016/j.jfs.2020.100776 |
| arXiv 2506.08718: Sept 2023-Sept 2024, CME futures led Binance spot with information share ~0.54-0.56; spot led on 5 Aug 2024 | corrected | PDF (93 pages; a university project report, not a peer-reviewed paper). The Sept 2023-Sept 2024 window is the **ETH Binance-vs-Uniswap** part. The BTC part uses **5 selected event days** in 2024 (CME Micro futures vs Binance spot tick data). Hasbrouck IS of futures: 0.563 (Mar 5), 0.552 (Apr 30), 0.521 (May 20), **0.158 (Aug 5, spot led)**, 0.539 (Sep 6). Gonzalo-Granger: "Neither market leads" on 4 of 5 days, spot on Aug 5. Authors: "the strength of this lead appears weaker than ... 4-5 years ago". So "leadership flips in stress" rests on **one day**. [P] | https://arxiv.org/abs/2506.08718 |
| VPIN (Easley-López de Prado-O'Hara) predicts short-term toxicity-induced volatility | confirmed | RFS 25(5) 1457-1493 (2012). Abstract: VPIN in volume time, bulk volume classification; "a useful indicator of short-term, toxicity-induced volatility". [P] | https://api.openalex.org/works/doi:10.1093/rfs/hhs053 |
| Andersen-Bondarenko: no incremental predictive power of VPIN once volume and volatility are controlled; depends on classification | confirmed | "Reflecting on the VPIN dispute", J. Financial Markets 17 (2014) 53-64: VPIN is correlated with volume and volatility by construction; controlling for them, "no evidence of incremental predictive power of VPIN for future volatility"; with standard classification VPIN "behaves in the exact opposite manner". [N for incremental power, equity futures] | https://pure.au.dk/ws/files/83819068/rp13_42.pdf (via OpenAlex doi:10.1016/j.finmar.2013.08.002) |
| Easley, O'Hara, Yang, Zhang: crypto microstructure study, J. Financial Markets 2026; author list uncertain | confirmed (authors, venue) / not found (content) | "Microstructure and market dynamics in crypto markets", D. Easley, M. O'Hara, S. Yang, Z. Zhang, J. Financial Markets 81 (2026) 101071; SSRN 5337672 and 4814346 are its versions. The abstract and the Jan 2021-Jul 2023 sample, "Roll and VPIN drive predictability" and "little changed during crypto winter" could not be read (SSRN blocked, no abstract in OpenAlex). Keep [P], search-summary level. | https://api.openalex.org/works/doi:10.1016/j.finmar.2026.101071 |
| Frontiers in Blockchain 2026: VPIN's predictive power in crypto is weak | corrected | The paper is Pindza, "Microstructure alpha: hierarchical learning and cross-asset transfer in cryptocurrency markets", Front. Blockchain 9:1811716. Abstract: >3 million minute observations, six cryptocurrencies, Binance spot and perps, **nine** microstructure measures, purged walk-forward CV; "range-based spread proxies and realised volatility the most robust"; gradient boosting "overfit severely under proper leakage controls"; "no strategy survives realistic exchange fees"; signals "genuine but weak". The abstract does not single out VPIN; the VPIN-specific sentence is not verified. [P] | https://api.openalex.org/works/doi:10.3389/fbloc.2026.1811716 |
| arXiv 2607.27070: across seven BTC perp cascades, taker-flow variance fell before six; population-level only | confirmed | PDF: seven cascades 2022-2025, Binance UM data; "the variance of the taker buy/sell ratio falls before all six cascades" with a usable taker series (May 2022 lacks it); placebo over 300 onsets, Fisher p ~5e-6; "two of six events overlap the null individually"; price shows the critical-slowing-down signature in 5 of 7 and is silent in the two tariff shocks. [P] | https://arxiv.org/abs/2607.27070 |
| Bieganowski & Ślepaczuk (arXiv 2602.00776): same features, similar importance across five coins; Jan 2022-Oct 2025 | confirmed | Abstract: Binance Futures perp books and trades at **1-second** frequency, 2022-01-01 to 2025-10-12; BTC, LTC, ETC, ENJ, ROSE; CatBoost; taker vs maker strategies diverge in a flash crash. Numeric results still not read. [P] | https://arxiv.org/abs/2602.00776 |
| Brauneis et al. (JBF 2021): Corwin-Schultz and Abdi-Ranaldo best for time variation; Amihud and Kyle-Obizhaeva best for levels | confirmed | Abstract: CS and AR "outperform other measures in describing time-series variations, irrespective of the observation frequency, trading venue, high-frequency liquidity benchmark, and cryptocurrency"; Kyle-Obizhaeva and Amihud "outperform when estimating liquidity levels" and rank venues. [E, measurement] | https://ideas.repec.org/a/eee/jbfina/v124y2021ics0378426620303022.html |
| arXiv 2502.18625: maker fill likelihood negatively correlated with post-fill returns on the Binance BTC perp | confirmed | Abstract: "live trading experiment on the Binance Bitcoin perpetual"; "a negative correlation between maker fill likelihood and post-fill returns"; viable makers "often require a contrarian approach"; common strategies "highly unprofitable". [P] | https://arxiv.org/abs/2502.18625 |
| arXiv 2409.12721: maker strategy profitable only if adverse selection per fill is below the rebate; fill probability decays exponentially | not found | Abstract is about CME futures (ES, NQ, CL, ZN), not crypto: realistic fill probabilities and adverse fills "can significantly affect performance". The rebate break-even sentence and the exponential-decay statement are not in the abstract. | https://arxiv.org/abs/2409.12721 |
| arXiv 2612.12087: markouts measure adverse selection of limit orders filled before unfavourable moves | confirmed | Abstract: "informed counterparties fill orders just before unfavorable price moves"; dynamic competing-risks survival model of fill time and toxicity; toxicity detection is horizon-dependent. [P] | https://arxiv.org/abs/2612.12087 |
| Foucault, Kozhan, Tham (RFS 2017, 30(4) 1053-1094): toxic arbitrage impairs liquidity | confirmed | Abstract: stale-quote risk; "illiquidity is higher on days when the fraction of toxic arbitrage opportunities and arbitrageurs' relative speed are higher" (triangular FX arbitrage). [E, FX] | https://api.openalex.org/works/doi:10.1093/rfs/hhw103 |
| Cong, Li, Tang, Yang (MS 2023): 29 exchanges, >70% wash trading on unregulated ones | confirmed | Management Science 69(11) 6427-6454: tests on **29** exchanges; wash trading "averaged over 70% of the reported volume" on unregulated exchanges; Benford, rounding, tails. The 3 regulated / 26 unregulated split is not in the abstract. [E] | https://arxiv.org/abs/2108.10984 ; https://api.openalex.org/works/doi:10.1287/mnsc.2021.02709 |
| Moallemi & Yuan queue-value model | confirmed (bibliographic) | "A Model for Queue Position Valuation in a Limit Order Book", SSRN 2996221 (2016). Content (queue value comparable to the spread) not re-read. | https://api.openalex.org/works/doi:10.2139/ssrn.2996221 |
| hftbacktest queue models (RiskAverse advances only on trades; Prob models; calibrate against live) | confirmed | `order_fill.rst`: fills require a trade through the price or front-of-queue at the price; RiskAverseQueueModel and ProbQueueModel (Rigtorp 2013 link); "you must test it in a live market ... and adjust your backtesting based on the discrepancies". | https://github.com/nkaz001/hftbacktest/blob/master/docs/order_fill.rst |
| Alexander, Heck, Kaeck (arXiv 2107.00298): funding minutes carry volatility and turnover spikes | not found | Abstract: the Binance tether-margined perp "is clearly the main source of volatility"; traders more reactive in US hours; more interconnected when Western stock markets are open. Funding-minute spikes are not in the abstract (they may be in the body; not re-read). | https://arxiv.org/abs/2107.00298 |
| CEX.IO: market orders IOC only, may be partially executed; no post-only; GTD with expireTime | confirmed | Docs: "For Market orders only IOC TimeInForce value is allowed"; "may partially execute market orders based on system constraints" and "to prevent Client's possible loss" (partially filled market orders end "CANCELED"); TIF values GTC, IOC, GTD; no post-only flag anywhere in the visible docs. | https://trade.cex.io/docs/ |
| CEX.IO tick 0.1 USD; minimum order | confirmed | Live `get_pairs_info` BTC-USD: `pricePrecision` 1, `baseMin` 0.00026, `quoteMin` 10, `baseLotSize` 0.00000001 (BTC-USDT identical except minPrice). | https://trade.cex.io/api/spot/rest-public/get_pairs_info |
| CEX.IO private calls 200 points/min; seqId gap requires a re-subscribe | confirmed / corrected | 200 points/min per API key, cumulative across REST and WS; breach → 429 (REST) or error + `disconnected` + closed socket (WS) until the next calendar minute. seqId: each increment must equal previous + 1; the docs explicitly require re-subscribing when a seqId **lower** than previous arrives (internal restart). Treat any gap the same way (bot rule), but the documented trigger is the decrease. | https://trade.cex.io/docs/ |
| CEX.IO volume about 3 BTC a day; about 500 USD at the best ask | confirmed (one snapshot) | Live 2026-12-16 ~10:45 UTC: 24h volume **4.07 BTC (182,563 USD)**; best bid 43,677.8 / ask 43,691.1 = **3.0 bp** spread; size at best ask about **1,270 USD**, at best bid about **362 USD**; the public book returns 20 levels per side. [P, single snapshot] | https://trade.cex.io/api/spot/rest-public/get_ticker ; .../get_order_book |
| CEX.IO weekend fee schedule (`perWeekend`) | confirmed | Fee Strategy: `perWeekend` fees "apply only on weekends (Saturday and Sunday according to UTC time) and have higher priority than default and perTier fees"; the field can be missing. Current Fee returns **one percent per pair** (no maker/taker split), cost 5 points. | https://trade.cex.io/docs/ |
| Hautsch, Scheuch, Voigt ("Building trust takes time", RoF 2024) link price gaps to settlement latency (listed as unverified gap) | confirmed | Review of Finance 28(4) 1345-1381 (2024): "cross-exchange price differences coincide with periods of high settlement latency"; gaps smaller across exchanges with low default risk. [E/P] | https://api.openalex.org/works/doi:10.1093/rof/rfae004 |
| Putniņš (2013, J. Financial Markets): IS and CS confound leadership with noise | corrected | Venue is **Journal of Empirical Finance 23 (2013) 68-83**, "What do price discovery metrics really measure?". Substance not re-read. | https://api.openalex.org (title search) |
| Hasbrouck (1995) information share | confirmed | "One Security, Many Markets", J. Finance 50(4) 1175-1199. | OpenAlex title search |
| Budish, Cramton, Shim (2015, QJE) latency races | confirmed | QJE 130(4) 1547-1621. | OpenAlex title search |
| Almgren-Chriss (2001), Cartea-Jaimungal (2015), Stoikov micro-price (2018), Perold (1988), Glosten-Milgrom (1985), Kyle (1985), Roll (1984) | confirmed (bibliographic) | J. Risk 3(2) 5-39; Quant. Finance 15(8) 1279-1291; Quant. Finance 18(12) 1959-1966; JPM 14(3) 4-9; JFE 14(1) 71-100; Econometrica 53(6) 1315-; J. Finance 39(4) 1127-1139. Content claims stay [bg]. | OpenAlex title search |
| Binance 1-min klines carry taker-buy volume; bookDepth from 2023-01-01 | confirmed | data.binance.vision spot 1m kline file 2026-12-01: 12 columns incl. taker-buy base and quote volume (timestamps in **microseconds** in 2026 files). `futures/um/daily/bookDepth/BTCUSDT`: 2022-12-31 → 404, 2023-01-01 → file with notional at ±1..±5%. | https://data.binance.vision/ |
| Kaiko weekend-share, depth, ranking-rulebook and Q1-2025 depth claims; K33 stablecoin-pair claim; City University paper; SEC 34-93445 exhibit | not found | Hosts not reachable this session (except sec.gov, where the exhibit was not opened). These stay [P]/[?] as written. | — |

### Gaps filled
- **Hautsch-Scheuch-Voigt** (gap in §1): confirmed; settlement latency and default risk explain cross-exchange gaps. This supports reading CEX.IO deviations partly as a venue-risk signal, not only staleness (R3, R10).
- **Frontiers 2026 design** (gap in §2): identified and summarized above. It is a leakage-controlled ML study on Binance minutes; its most robust features are range-based spread proxies and realized volatility, which favours H6 and the range-based part of H1 over VPIN.
- **Taker-buy volume in the bot's store** (gap in §2): checked in code. `app/histfetch.py` stores Binance minutes as (open, high, low, close, volume) in `alt_day`; taker-buy volume is **not** kept. Exact-sign VPIN needs a fresh download from data.binance.vision (the column exists there, verified).
- **CEX.IO matching rules, queue priority, self-trade prevention, post-only** (gap in §3): the full docs page (2026-10-26) still documents none of them. Gap remains; only live tests can answer.
- **Who leads in 2024** (gap in §1): partly filled with the real content of arXiv 2506.08718 (five event days, weak and mixed). No 2024-2026 Binance-vs-Coinbase information shares were found.
- Still open: Easley et al. (crypto) exact OOS design and numbers; Kaiko hour-of-day and depth data; any study including CEX.IO.

### What the corrections change
- **"Leadership flips in stress" is weaker than stated.** It rests on one event day (5 Aug 2024) in a student report, plus the older 2019-2021 literature. The recommendation R4 (composite reference) still stands on engineering grounds (any single source can go stale, as the 2026-12-15 CEX.IO episode shows), but it should no longer be justified by a measured "flip". H12V below tests it on local data.
- **H1 should be narrowed.** The newest leakage-controlled crypto study (Pindza 2026) and Brauneis et al. both point to range-based spread proxies and RV, not VPIN. VPIN stays contested (Andersen-Bondarenko [N]); the Easley et al. crypto result could not be read. H11V replaces H1's six-feature family with a two-stage design, which lowers the multiple-testing burden.
- **Makarov-Schoar's 80% is contemporaneous**, so the inference "do not re-test daily flow as a direction source" is unchanged.
- **CEX.IO fee model:** the API reports a single fee per pair (with weekend and tier overrides), not maker and taker. Any "maker vs taker by toxicity" logic (H5) must take its fee inputs from realized fills, not from `get_my_current_fee`.
- No change to H2-H10 pass criteria.

### New or changed hypotheses

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| microstructure_orderflow-H11V | **Replaces H1 (narrowed, two-stage).** Stage 1: add two range-based spread proxies (Abdi-Ranaldo, Corwin-Schultz, daily from Bitstamp minute OHLC) to `mag_1d` / HAR with log volume and abs return in the baseline. Stage 2 (only if stage 1 passes): add VPIN (exact taker sign and bulk-classified), Roll, Kyle λ, Amihud as one block. Use: prediction score, sleeve bands, collar widths, CVaR; never core sizing. | Pindza (Front. Blockchain 2026: range-based spread proxies and RV most robust; weak information); Brauneis et al. (JBF 2021); Andersen-Bondarenko (JFM 2014, [N] for VPIN after controls) | P | none for stage 1; stage 2 needs a Binance 1-min kline download with taker-buy volume (data.binance.vision) | yes | **Data:** Bitstamp minutes 2014-2025 (stage 1); Binance BTCUSDT 1-min klines 2017-08→2025-12 (stage 2). **Metric:** out-of-sample log-loss and Brier of `mag_1d` target, QLIKE of next-day log RV; expanding walk-forward, refit every 90 rows. **Benchmark:** `mag_1d` + log volume + abs return. **Pass (stage 1):** log-loss gain ≥ 1% and QLIKE gain ≥ 2%, DM p < 0.05 (2 tests, Holm), same sign in 2014-2019 and 2020-2025. Stage 2 runs only after a stage-1 pass, as one block test (1 trial). Same family as `microstructure_orderflow-R7`. |
| microstructure_orderflow-H12V | **Reference robustness in stress (replaces the "leadership flips" justification of R4).** On stress minutes, a composite reference (median of Binance USD-adjusted and Bitstamp) gives CEX.IO-quote deviations with lower dispersion and fewer false "stale/unfavourable" flags than either single source. | arXiv 2506.08718 (spot led only on 5 Aug 2024; futures led weakly on 4 other days); Hautsch-Scheuch-Voigt (RoF 2024); own 2026-12-15 frozen-book episode | P | none | yes | **Data:** Binance BTCUSDT minutes (USD-adjusted by a rolling 60-min median ratio, to 2026-11-30), Bitstamp minutes, CEX.IO bid/ask minutes 2024-09-30→. **Stress minutes:** Bitstamp abs 60-min return above its expanding 99th percentile. **Metric:** robust SD (MAD) of CEX.IO mid minus reference, and the share of minutes flagged by the R5 rule (deviation > normal basis + 3σ), per reference. **Benchmark:** Bitstamp-only and Binance-only references. **Pass:** composite MAD ≤ 0.9 × the better single reference on stress minutes, and flag rate not higher, in both 2024-09→2025-09 and 2025-10→2026-12. One descriptive trial; a fail keeps the simplest single source with a staleness check. |
