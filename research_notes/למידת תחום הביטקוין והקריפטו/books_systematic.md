# The canon of systematic trading and quantitative investing books: actionable principles for a small autonomous trend bot

Research date: 2026-12-16. Scope: the book canon of systematic trading, trend following, quant research, sizing/risk and execution, plus the handful of papers that the books rest on. For each book: the actionable principles that are visible in public material, an evidence grade, and fit to this bot (CEX.IO spot BTC, about 85 USD, also 250 and 1,000 USD; 0% measured fees; 0.00026 BTC minimum order; daily core decisions on 5-minute bars; 4 GB Windows PC; shadow first, nothing new trades real money without the owner's approval).

**How this was sourced.** No full book text was used. Sources are publisher and O'Reilly chapter previews, the authors' own code, blogs and papers, reviews and interviews. Never quoted a page number unless a secondary source gave it (marked as such).
- Read directly: Rob Carver's own open-source code and docs (pysystemtrade `defaults.yaml` and `backtesting.md` on GitHub). These are primary and give his actual default numbers.
- **Not reachable from this session (DNS blocked):** `qoppac.blogspot.com` (Carver's blog), `www.garp.org`, `www.stat.berkeley.edu`, `the7circles.uk`. For these, facts come from the search engine's summary of the page and are marked "(via search summary)". To read them directly, those hosts have to be allowed in the session's network settings.

**Evidence grades (charter section 6):** [E] out-of-sample or replicated; [P] partial, in-sample or single source; [N] tested and failed (on this bot or in the source); [?] claim without evidence (lore).

**What is already known and is not repeated here (charter section 3 and sibling notes):**
- Already failed on this bot [N]: volatility targeting of the core; drawdown brake; price stops in the core; regime detector that switches mechanisms; every direction source (ML, LLM and others); hyperopt without trial counting; V7 smart entry.
- Already proposed in `trend_momentum.md`: a blend of V7ns with the literature trend ensembles (H1); continuous capped Carver forecasts (H2); multi-coin trend (H5, H6); fixed literature parameters (R1); a position buffer as a rule bot (R6); a forecast-based core architecture with FDM (R11).
- Already proposed in `multi_asset.md`: two-coin core, top-N basket, ETH/BTC rotation (multi_asset-H1 to H4).
- This note adds only what those do not cover, or new evidence that explains a past failure.

---

## 1. Which books form the canon?

### Takeaway
About 30 books (plus 8 papers they rest on) form a stable canon in five clusters:
- **A. trend and futures system design:** Carver x3, Clenow, Kaufman, Faith, Greyserman-Kaminski, Antonacci
- **B. research hygiene and overfitting:** Aronson, Masters, Pardo, Davey, Bandy, López de Prado x2
- **C. quant architecture and portfolio construction:** Narang, Grinold-Kahn, Isichenko, Pedersen, Chan x3, Lo
- **D. sizing and tail risk:** Thorp, Vince, Tharp, Taleb, Spitznagel
- **E. execution and microstructure:** Harris

For a one-coin, 85 USD spot bot the most useful books are not the trend-entry books, whose ideas the bot already uses or has tested. They are:
- **Carver's Leveraged Trading:** written for small accounts.
- **The research-hygiene books (Aronson, Masters, López de Prado, Bandy):** they decide what may be believed.
- **The sizing books (Thorp, Chan, Carver on half-Kelly):** they decide how much to bet.

### Cited Findings

**Cluster A: trend following and systematic design**
- **Carver, *Systematic Trading* (Harriman House, 2015).** A framework for designing systematic strategies; editions and publisher page — [Pan Macmillan](https://www.panmacmillan.com/authors/robert-carver/systematic-trading/9780857194459); review notes — [CXO Advisory](https://www.cxoadvisory.com/big-ideas/a-few-notes-on-systematic-trading)
- **Carver, *Leveraged Trading* (2019).** For small retail accounts across FX, CFDs, spread bets and futures. It has a "Starter System": one instrument, one rule — [Harriman House](https://harriman-house.com/leveragedtrading); [Carver's announcement (via search summary)](https://qoppac.blogspot.com/2019/10/new-book-leveraged-trading.html); [CMC Opto interview](https://www.cmcmarkets.com/en-gb/opto/trader-tales-robert-carvers-leveraged-trading)
- **Carver, *Advanced Futures Trading Strategies* (2023).** 30 strategies in six parts:
  - Part 1, basic directional; Part 2, advanced trend following and carry; Part 3, advanced directional; Part 4, fast directional; Part 5, relative value; Part 6, tactics.
  - For each strategy it covers costs, the capital needed and instrument choice.
  - Source: [Pan Macmillan](https://www.panmacmillan.com/authors/robert-carver/advanced-futures-trading-strategies/9780857199683); [Harriman House](https://harriman-house.com/advancedfuturestradingstrat)
- **Clenow, *Following the Trend* (Wiley, 2013).** An examination of the CTA industry with diversified futures trend models. Its chapter on trend strategies starts from a two-moving-average model with "fairly arbitrary" 10/100-day values — [O'Reilly chapter 4 preview](https://www.oreilly.com/library/view/following-the-trend/9781118410844/OEBPS/9781118410844_epub_ch_04.htm); [Everand listing](https://www.everand.com/book/641035312/Following-the-Trend-Diversified-Managed-Futures-Trading)
- **Kaufman, *Trading Systems and Methods* (6th ed., Wiley, 2019).** Includes the Efficiency Ratio (first in Kaufman's *Smarter Trading*, 1995) and the adaptive moving average (KAMA) built on it — [TA-Lib ER reference](https://ta-lib.org/functions/er.html); [TradingView KAMA documentation](https://tw.tradingview.com/support/solutions/43000773012/)
- **Faith, *Way of the Turtle* (McGraw-Hill, 2007), and the published "Original Turtle Trading Rules".** Breakout entries, N (ATR) unit sizing, pyramiding, and a section on psychology and on testing pitfalls — [MQL5 implementation of the original rules](https://www.mql5.com/en/articles/23448); [Traderlion review](https://traderlion.com/trading-books/way-of-the-turtle-by-curtis-faith/)
- **Greyserman and Kaminski, *Trend Following with Managed Futures* (Wiley, 2014).** "Crisis alpha"; trend efficacy explained by rational herding, noise filtering and volatility avoidance — [CFA Institute review](https://rpc.cfainstitute.org/blogs/enterprising-investor/2015/book-review-trend-following-with-managed-futures)
- **Antonacci, *Dual Momentum Investing* (2014), and his paper "Absolute Momentum" (SSRN 2244633).** A 12-month absolute momentum overlay — [CXO Advisory summary](https://www.cxoadvisory.com/momentum-investing/intrinsic-momentum-across-asset-classes/); [paper PDF copy](https://c.mql5.com/forextsd/forum/207/Absolute%20Momentum%20-%20A%20Simple%20Rule-Based%20Strategy%20and%20Universal%20Trend-Following%20Overlay.pdf)
- **Foundational paper: Hurst, Ooi and Pedersen, "A Century of Evidence on Trend-Following Investing" (JPM 2017).** — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [PDF (Yale course copy)](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)

**Cluster B: research method, overfitting and validation**
- **Aronson, *Evidence-Based Technical Analysis* (Wiley, 2006).** Statistical inference for TA, data-mining bias, White's Reality Check, and Masters' Monte Carlo permutation method — [O'Reilly chapter 9](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Chapter09.html); [acknowledgments](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Acknowledgments.html)
- **Masters, *Testing and Tuning Market Trading Systems* (Apress, 2018) and *Permutation and Randomization Tests for Trading System Development* (2020).** — [Springer chapter "Permutation Tests"](https://link.springer.com/chapter/10.1007/978-1-4842-4173-8_7); [Springer book page](https://www.springer.com/us/book/9781484241721); [2020 edition listing](https://www.booksamillion.com/p/Permutation-Randomization-Tests-Trading-System/Timothy-Masters/9798607808105)
- **Pardo, *The Evaluation and Optimization of Trading Strategies* (2nd ed., Wiley, 2008).** Walk-forward analysis (which Pardo created in 1992) and walk-forward efficiency — [O'Reilly chapter 12](https://www.oreilly.com/library/view/the-evaluation-and/9781118045053/pard_9781118045053_oeb_c12_r1.html); [Wikipedia: walk forward optimization](https://en.wikipedia.org/wiki/Walk_forward_optimization)
- **Davey, *Building Winning Algorithmic Trading Systems* (Wiley, 2014).** From data mining to Monte Carlo simulation to live trading — [WorldCat record](https://search.worldcat.org/title/Building-winning-algorithmic-trading-systems-:-a-trader's-journey-from-data-mining-to-Monte-Carlo-simulation-to-live-trading/oclc/876833561)
- **Bandy, *Foundations of Trading* (and his earlier *Quantitative Technical Analysis*).** CAR25 and safe-f — [ValueWalk review](https://www.valuewalk.com/bandy-foundations-trading/)
- **López de Prado, *Advances in Financial Machine Learning* (Wiley, 2018).** — [Wiley table of contents](https://catalogimages.wiley.com/images/db/pdf/9781119482086.toc.pdf)
- **López de Prado, *Machine Learning for Asset Managers* (Cambridge Elements, 2020).** — [Cambridge](https://www.cambridge.org/core/books/machine-learning-for-asset-managers/6D9211305EA2E425D33A9F38D0AE3545); [excerpt](https://assets.cambridge.org/97811087/92899/excerpt/9781108792899_excerpt.pdf)
- **Canonical papers the hygiene books rely on:**
  - Bailey, Borwein, López de Prado and Zhu, "The Probability of Backtest Overfitting" — [SSRN 2326253](https://papers.ssrn.com/abstract=2326253)
  - Harvey and Liu, "Backtesting" (JPM 2015) — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF)
  - McLean and Pontiff, "Does Academic Research Destroy Stock Return Predictability?" (JF 2016) — [paper PDF](https://ivey.uwo.ca/media/3775549/pontiff.pdf)

**Cluster C: quant architecture, portfolio construction, forecasting**
- **Narang, *Inside the Black Box*.** 1st ed. 2009, 2nd ed. 2013, 3rd ed. 2024 retitled *A Simple Guide to Systematic Investing* — [O'Reilly: typical structure of a quant system](https://www.oreilly.com/library/view/inside-the-black/9780470432068/9780470432068_what_is_the_typical_structure_of_a_quant.html)
- **Grinold and Kahn, *Active Portfolio Management* (2nd ed., 2000).** The fundamental law of active management — [CFA Institute technical appendix](https://www.cfainstitute.org/-/media/documents/support/programs/cfa/technical-append-to-analysis-of-active-portfolio-mgmt.pdf)
- **Isichenko, *Quantitative Portfolio Management: The Art and Science of Statistical Arbitrage* (Wiley, 2021).** Chapters on forecast combining, trading costs and multi-period portfolio construction — [O'Reilly book page](https://oreilly.com/library/view/quantitative-portfolio-management/9781119821328); [chapter 3, Forecast Combining](https://www.oreilly.com/library/view/quantitative-portfolio-management/9781119821328/c03.xhtml)
- **Pedersen, *Efficiently Inefficient* (Princeton, 2015).** — [CFA Institute review](https://blogs.cfainstitute.org/investor/2017/06/15/book-review-efficiently-inefficient). Its companion paper is Gârleanu and Pedersen, "Dynamic Trading with Predictable Returns and Transaction Costs" (JF 2013) — [NBER w15205](https://www.nber.org/papers/w15205)
- **Chan, *Quantitative Trading* (2008; 2nd ed. 2021), *Algorithmic Trading* (2013) and *Machine Trading* (2017).** Used here through his blog on Kelly and on Conditional Parameter Optimization — [epchan blog 2006](https://epchan.blogspot.se/2006/10/how-much-leverage-should-you-use.html); [CPO 2021](https://epchan.blogspot.com/2021/04/conditional-parameter-optimization.html)
- **Lo, *Adaptive Markets* (Princeton, 2017).** — [Lo 2012 FAJ paper (MIT)](https://dspace.mit.edu/bitstream/1721.1/75362/1/Lo_Adaptive%20Markets.pdf); [Lo 2004 JPM paper](https://web.mit.edu/Alo/www/Papers/JPM2004.html)

**Cluster D: sizing, leverage and tail risk**
- **Thorp (Kelly criterion; *The Kelly Capital Growth Investment Criterion*, with MacLean and Ziemba).** — [MacLean, Thorp, Ziemba "Good and bad properties of the Kelly criterion" (via search summary)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf); [Wikipedia: Kelly criterion](https://en.wikipedia.org/wiki/Kelly_criterion)
- **Vince, *The Mathematics of Money Management* (Wiley, 1992) and the Leverage Space Trading Model.** Optimal f — [KTH thesis](https://www.math.kth.se/matstat/seminarier/reports/M-exjobb12/121105.pdf); [Maier-Paape, Journal of Risk](https://www.risk.net/journal-of-risk/5603246/risk-averse-fractional-trading-using-the-current-drawdown)
- **Tharp, *Trade Your Way to Financial Freedom* and *The Definitive Guide to Position Sizing*.** R-multiples and SQN; sources disagree on which book formalised SQN — [TradesViz glossary](https://www.tradesviz.com/glossary/system-quality-number/); [LuxAlgo](https://www.luxalgo.com/library/concept/sqn/)
- **Taleb (*Fooled by Randomness*, *Antifragile*: the barbell) and Spitznagel, *Safe Haven* (Wiley, 2021).** — [Wiley excerpt of Spitznagel](https://catalogimages.wiley.com/images/db/pdf/9781394214853.excerpt.pdf); [Mises review](https://mises.org/mises-wire/john-tamny-reviews-mark-spitznagels-safe-haven)
- **Papers on volatility scaling that the sizing books lean on:**
  - Harvey et al., "The Impact of Volatility Targeting" (JPM 2018) — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
  - Cederburg, O'Doherty, Wang and Yan, "On the Performance of Volatility-Managed Portfolios" (JFE 2020) — [working paper](https://www.lehigh.edu/~xuy219/research/COWY.pdf)

**Cluster E: execution and microstructure**
- **Harris, *Trading and Exchanges: Market Microstructure for Practitioners* (Oxford, 2003), and his CFA Research Foundation monograph *Trading and Electronic Markets* (2015).** — [2002 draft (Buffalo course copy)](https://www.acsu.buffalo.edu/~keechung/MGF743/Readings/Trading-Exchanges-Market-Microstructure-Practitioners%20Draft%20Copy.pdf); [CFA monograph summary](https://rpc.cfainstitute.org/-/media/documents/book/rf-publication/2015/rf-v2015-n4-1-sum.pdf)

### Inferences
- The canon agrees much more than it disagrees on three things:
  - edges are small and noisy;
  - sizing and costs decide outcomes as much as entries do;
  - a backtest is evidence, not proof.
- The trend-entry books (Clenow, Faith, Kaufman, Antonacci, Covel) add little new for this bot. The bot's core already is a trend system, and its alternatives have been tested (charter section 3; `trend_momentum.md`).
- The highest-value reading for this bot is the small-account and sizing material (Carver's Leveraged Trading, the Kelly literature, Bandy) and the hygiene material (Aronson, Masters, López de Prado, Harvey-Liu).

### Gaps
- Not covered by any fetched or searched source in this session, so they are listed but not summarised:
  - Covel, *Trend Following*
  - Carver, *Smart Portfolios* (2017)
  - Schwager, *Market Wizards*
  - Clenow, *Stocks on the Move* and *Trading Evolved*
  - Ilmanen, *Expected Returns*
  - Bouchaud et al., *Trades, Quotes and Prices*
  - Jansen, *Machine Learning for Algorithmic Trading*
  - Paleologo, *Advanced Portfolio Management*
  - Sinclair's volatility books
- No crypto-specific systematic-trading book of comparable standing was identified in this sweep.

---

## 2. Key principles per book: what is actionable, how strong the evidence is, and fit to this bot

### Takeaway
The principles that recur across authors are:
- **Forecasts:** scale forecasts and cap them; combine many weak forecasts with fixed, non-optimised weights.
- **Sizing:** size by risk, never above half-Kelly of a haircut Sharpe ratio.
- **Turnover:** trade only when the gap to target is big enough (buffer or partial adjustment); keep costs below a fixed share of the expected edge.
- **Validation:** correct every backtest for the number of trials (Reality Check, permutation tests, PBO, deflated or haircut Sharpe); prefer theory and incubation over more backtests.
- **Decay:** expect decay after publication.

Several of these are already in the bot or already tested. The clearly new ones for this bot are fractional-Kelly governance, permutation and Reality-Check testing of the core claim, meta-labeling for sizing, timing-luck tranching, cost speed limits for the sleeves, and a downside-only variant of vol scaling. The last is justified by evidence that BTC's volatility asymmetry is inverted.

### Cited Findings

#### Carver, Systematic Trading / Leveraged Trading / Advanced Futures Trading Strategies

**Forecast scaling and combination: Carver's actual defaults (primary: his own code)**
- **Scaling and cap.** `average_absolute_forecast: 10.0`, `forecast_cap: 20.0`.
- **Diversification multipliers.** Both are estimated with `dm_max: 2.5` and `ewma_span: 125`.
- **Weights.** The default method for both forecast weights and instrument weights is `handcraft`. Shrinkage priors are `shrinkage_SR: 0.9` and `shrinkage_corr: 0.5`.
- **Risk target.** `percentage_vol_target: 16.0`.
- **Volatility estimate.** A 35-day EWMA (`min_periods: 10`), blended with a 10-year slow vol (`slow_vol_years: 10`, `proportion_of_slow_vol: 0.3`) and floored at the 5% quantile.
- Source: [pysystemtrade defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml) [P: design defaults, not a performance claim]

**Buffering (position inertia)**
- **Default.** `buffer_method: forecast`, `buffer_size: 0.10`, `buffer_trade_to_edge: True`.
- **Position buffering (the book's method).** Trade only when the position leaves a ±10% band around the optimum.
- **Forecast buffering.** The band is a proportion of the average absolute position. Carver calls it "more theoretically correct" because the buffer does not shrink to zero near a zero position.
- **Trade to edge.** Moving only to the nearest band edge "further reduces transaction costs".
- Source: [pysystemtrade backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md); [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml)
- Already proposed for this bot as trend_momentum-R6. New detail here: use the *forecast* buffer and trade to the band edge, not to the target.

**Costs as a negative Sharpe ratio, and the "speed limit"**
- **Ceiling.** `ceiling_cost_SR: 0.13` removes an instrument whose costs exceed 0.13 annual SR units. The config comment says to set `forecast_post_ceiling_cost_SR` to 0.13 "to enforce the speed limit even for fixed weights". — [backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md); [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml)
- **Costs per trade in risk units.** Carver measures costs per trade in risk-adjusted units: "we are effectively measuring costs as a negative Sharpe Ratio". Small traders face roughly fixed costs per trade, so doubling trades doubles costs. — [qoppac 2020 "How fast should we trade" (via search summary)](https://qoppac.blogspot.com/2020/04/how-fast-should-we-trade.html) [P]
- **The "one third of pre-cost SR" form.** I could not confirm it from an accessible source. Only the 0.13 SR ceiling is confirmed, from Carver's code.

**Kelly, Sharpe expectations and skew (secondary reading notes of *Systematic Trading*)**
- **Kelly.** The Kelly-optimal vol target equals the expected Sharpe ratio. Most professionals use half-Kelly (the notes cite p. 98).
- **Sharpe expectations.**
  - Expect at most SR 1.0 "regardless of how good the backtest is" (p. 146).
  - Realistic per-instrument SR is unlikely above 0.40 (p. 187).
  - Static allocators should expect at most 0.4.
- **Worked example.** A backtest SR of 1.0 is marked down to 0.75, which gives a half-Kelly target of about 37%.
- **Skew.** Run negative-skew strategies at half the risk.
- Sources: [threadreader quote thread](https://threadreaderapp.com/thread/1234306875379683328.html); [CXO notes](https://www.cxoadvisory.com/big-ideas/a-few-notes-on-systematic-trading); [ValueWalk review](https://www.valuewalk.com/systematic-trading-by-robert-carver/) [P, secondary; page numbers come from those notes, not checked by me]

**Stops vs signal exits**
- **His standard model.** It exits when the crossover changes sign and resizes with vol.
- **The stop variant.** A fixed position exits on a trailing stop.
- **Stops vs Sharpe.** Adding dynamic stops "increases positive skew, but drastically reduces SR".
- **Keep stops and vol in sync.** If vol scaling halves the position, the stop must widen too.
- Sources: [qoppac 2018 vol targeting and trend following (via search summary)](https://qoppac.blogspot.com/2018/07/vol-targeting-and-trend-following.html?m=0); [qoppac 2022 (via search summary)](https://qoppac.blogspot.com/2022/06/) [P, Carver's own futures backtests]
- This agrees with the bot's own [N] for price stops in the core (charter section 3).

**Small accounts (Leveraged Trading)**
- **Minimum capital** = minimum exposure × instrument risk % / target risk %. Start with twice the minimum.
- **The Starter System** runs on one instrument with one rule and needs about £1,100.
- **Products differ hugely in cost.** Futures cost about 1% of risk-adjusted return per year but need about £40K. Spread bets need about £2.6K but cost about 11%.
- Sources: [the7circles review (via search summary)](https://the7circles.uk/?p=27861); [CMC Opto](https://www.cmcmarkets.com/en-gb/opto/trader-tales-robert-carvers-leveraged-trading) [P, secondary]

**Rounding small portfolios ("dynamic optimisation")**
- **Method.** A greedy search for the integer portfolio that minimises tracking error to the unrounded optimal portfolio, with a tracking-error buffer added later.
- **Results.** It was "significantly better than the rounded positions" and "indistinguishable from the unrounded" version, after earlier failed attempts (June 2021).
- Sources: [qoppac Oct 2021 "Mr Greedy" (via search summary)](https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html); [June 2021](https://qoppac.blogspot.com/2021/06/optimising-portfolios-for-small.html); [Nov 2021](https://qoppac.blogspot.com/2021/11) [P, Carver's own backtests on futures]

**Advanced Futures Trading Strategies**
- Strategies named in listings: multiple trend rules (9), carry (10), trend plus carry (11), adjusted trend (12), asset-class trend (18), cross-sectional momentum (19) and carry (20), breakout (21), value (22), "safer fast mean reversion" (27), spreads (28), triplets (29), calendar (30) — [Pan Macmillan](https://www.panmacmillan.com/authors/robert-carver/advanced-futures-trading-strategies/9780857199683)
- Carver says fast mean reversion of the Part 4 type is "extremely diversifying" against medium and slow trend — [qoppac 2023 (via search summary)](https://qoppac.blogspot.com/2023/02/fast-but-not-furious-do-fast-trading.html) [P]
- **Carver on BTC.** Early BTC history is less representative (already recorded in `trend_momentum.md`, from [Top Traders Unplugged SI142](https://www.toptradersunplugged.com/captivate-podcast/si142-how-decentralised-is-bitcoin-ft-rob-carver/)).

**Fit to this bot**
- **Already in the bot or proposed:** continuous capped forecasts, FDM, buffer (trend_momentum H2, R6, R11). Vol targeting has failed on the core [N].
- **New:** half-Kelly of a haircut SR as the cap on risk; a 0.13 SR/year cost ceiling for sleeves; skew-aware risk (half risk for negative-skew sleeves); Carver's blended vol estimator for any vol-based sizing; and the minimum-capital arithmetic for the deposit decision.

#### Clenow, Following the Trend
- The trend chapter uses a two-moving-average model (illustrated with 10/100 days, called "fairly arbitrary") — [O'Reilly ch. 4](https://www.oreilly.com/library/view/following-the-trend/9781118410844/OEBPS/9781118410844_epub_ch_04.htm). [P]
- **ATR sizing.** Clenow is cited for ATR-based sizing, which gives each position a fixed risk budget. ATR does not penalise directional trend volatility the way standard deviation does — [r-bloggers (QuantStrat TradeR)](https://www.r-bloggers.com/2014/06/trend-vigor-part-iii-atr-position-sizing-annualized-sharpe-above-1-4-and-why-leverage-is-pointless/) [P, secondary]
- **Community rules not verified against the book.** Community scripts attribute a 50-day breakout, a 40/120 MA filter and a 4-ATR stop to "Clenow-like" systems; I could not verify these against the book — [TradingView](https://www.tradingview.com/script/xM16I5bD-Classic-Long-Term-Trend-Following-System/) [?]
- **Fit.** The book's message is that diversification across many markets is the edge. That needs other coins and deposits, and is covered by multi_asset-H1/H2.

#### Kaufman, Trading Systems and Methods
- **Efficiency Ratio (ER).** ER = net change / sum of absolute bar changes over the window. It is near 1 for a straight line and near 0 for chop. KAMA uses ER to set its smoothing constant.
- **Quirk.** TA-Lib treats a perfectly flat window (0/0) as ER = 1.
- Sources: [TA-Lib](https://ta-lib.org/functions/er.html); [TradingView KAMA](https://tw.tradingview.com/support/solutions/43000773012/) [?/P: no robustness test found]
- **Fit.** ER is a cheap continuous "trend quality" feature. But using it to switch mechanisms falls into the failed regime-detector family. Only a continuous, pre-registered use is defensible (H11, low prior).

#### Faith, Way of the Turtle / Original Turtle Rules
- **Rules (from secondary implementations):**
  - System 1: 20-day breakout entry, 10-day exit. System 2: 55-day entry, 20-day exit.
  - N = 20-day ATR (Wilder). A unit is sized by N.
  - Initial stop at 2N.
  - Add a unit every ½N in favour, up to 4 units.
  - System 1 skips the signal after a winning trade.
  - Sources disagree on how stops move when units are added.
  - Sources: [MQL5 original-rules article](https://www.mql5.com/en/articles/23448); [TradingView script](https://www.tradingview.com/script/jbyeMkat/) [?: details secondary; P as documented practice]
- **Book themes.** Drawdown depth and duration are natural results of variance, so a drawdown is often noise and not system failure. Emotional discipline matters — [Traderlion](https://traderlion.com/trading-books/way-of-the-turtle-by-curtis-faith/) [P]
- **Fit.**
  - Breakouts are in the free ensemble already.
  - 2N stops belong to the failed core-stop family [N].
  - Unit pyramiding fits the 0.00026 BTC minimum order: at 85 USD there are only about 3 to 6 order steps anyway. It is a discrete form of trend_momentum-H2 (see H7).
  - No source on post-1990s decay of the Turtle rules was found.

#### Greyserman and Kaminski, Trend Following with Managed Futures
- **Crisis alpha:** trend returns during large equity drawdowns. The mechanisms offered are rational herding, noise filtering and volatility avoidance — [CFA review](https://rpc.cfainstitute.org/blogs/enterprising-investor/2015/book-review-trend-following-with-managed-futures) [P]

#### Antonacci, Dual Momentum / "Absolute Momentum"
- **Rule.** Hold the asset when its trailing 12-month return beats T-bills; otherwise hold T-bills.
- **Results (1973-2012, five-asset equal-weight portfolio).** Sharpe went from 0.62 to 1.06 and max drawdown from −30.4% to −9.6%, with 0.2% switching friction (after that cost).
- **Caveats (CXO).** "Material residual data snooping bias" in picking the 12-month window, and few independent 12-month intervals.
- Source: [CXO Advisory](https://www.cxoadvisory.com/momentum-investing/intrinsic-momentum-across-asset-classes/) [P: in-sample; post-publication record not checked]
- **Fit.** 12-month TSMOM is already in the literature lookback set (trend_momentum-R1). Relative momentum between BTC and ETH is multi_asset-H3. So nothing new to test here.

#### Hurst, Ooi and Pedersen (2017): the century of trend evidence
- **Sample.** 67 markets since 1903.
- **Returns.** Hypothetical 18.0% gross and 11.0% after fees, with about half the volatility of equities.
- **Crises.** Positive in 8 of the 10 largest 60/40 drawdowns.
- **2009-2012.** The authors argue the drawdowns then were not anomalous.
- Sources: [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [Alpha Architect summary](https://alphaarchitect.com/2018/02/08/time-series-momentum-aka-trend-following-the-historical-evidence/) [E: very long history, many markets, but simulated]
- **Contrary evidence.** In long periods after financial crises, trend returns are less than half of those in no-crisis periods — [UCC working paper](https://www.ucc.ie/en/media/research/centreforinvestmentresearch/wp/TrendFollowingFeb2014.pdf) [P]

#### Aronson, Evidence-Based Technical Analysis
- **The study.** 6,402 rules tested on the S&P 500, November 1980 to July 2005, corrected with White's Reality Check and Masters' permutation method.
- **Result.** None was significant at 0.05. The best returned about 10.25% a year on detrended data, not significant.
- **Data mining still useful.** The best-observed rule is the most likely to be best in future, given enough observations. Hsu and Kuan's 39,832-rule study found some complex rules profitable on younger indices.
- Sources: [O'Reilly ch. 8/9](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Chapter09.html); [StockCharts summary](https://stockcharts.com:443/articles/muscular-investing/2019/03/after-backtests-one-strategy-stands-out.html) [E: method; N for simple TA rules on the S&P 500 after correction]
- **Fit.** This is the closest analogue to the bot's own history: 28 horizons, 292 minute rules and 348 variants failed. The book's tool, a family-wide Reality Check, has not been applied to the bot's *surviving* claim (V7ns beats hold) across everything ever tried (H2).

#### Masters, Testing and Tuning / Permutation and Randomization Tests
- **Monte Carlo permutation tests (MCPT)** serve three uses:
  - remove selection bias when screening many indicators;
  - judge the luck vs skill of a finished system before deployment;
  - assess the development process itself.
- **Nested walk-forward** (one walk-forward inside another) accounts for selection bias.
- Sources: [Springer](https://www.springer.com/us/book/9781484241721); [2020 edition listing](https://www.booksamillion.com/p/Permutation-Randomization-Tests-Trading-System/Timothy-Masters/9798607808105); [Better System Trader ep. 185](https://bettersystemtrader.libsyn.com/185-how-to-avoid-creating-trading-strategies-that-degrade-quickly-timothy-masters) [E: method]

#### Pardo, Evaluation and Optimization of Trading Strategies
- **Walk-forward analysis** (created by Pardo in 1992); "Robustness and Walk-Forward Efficiency"; a "statistically significant optimization profile" — [O'Reilly ch. 12](https://www.oreilly.com/library/view/the-evaluation-and/9781118045053/pard_9781118045053_oeb_c12_r1.html); [Wikipedia](https://en.wikipedia.org/wiki/Walk_forward_optimization) [P]
- **WFE formula** = (OOS profit per month) / (IS profit per month), attributed to the book — [FXStreet](https://www.fxstreet.com/education/walk-forward-testing-why-a-backtest-that-looks-great-can-fail-on-the-next-window-202612040024) [P, secondary]
- **Thresholds.** The often-quoted "WFE > 50%" and "75/25 IS/OOS" thresholds could not be confirmed in Pardo's text [?].

#### Davey, Building Winning Algorithmic Trading Systems
- **Process.** Walk-forward, then Monte Carlo resampling of trades, then incubation in simulated live trading for about 6 to 12 months before money. The 6-12 months comes from a podcast summary.
- **Survey claim.** Davey reports that 85-90% of surveyed students say incubation filtered out bad strategies.
- Source: [IBKR Quant / Algo Advantage podcast summary](https://www.interactivebrokers.com/campus/ibkr-quant-news/algo-advantage-036-kevin-davey-part-i-its-all-about-process-in-algo-trading/) [P: practitioner, self-reported]
- **Fit.** This is already the bot's governance (shadow first). What is missing is fixed incubation *exit criteria* written down in advance.

#### Bandy, Foundations of Trading / Quantitative Technical Analysis
- **CAR25.** The objective function: the 25th percentile (the lower limit of 75% of the distribution) of simulated compound annual return for a risk-normalised forecast.
- **Safe-f.** The maximum position fraction for the next trade, given the trader's own drawdown tolerance.
- **When to stop.** The tolerance also defines the drawdown at which "the system is broken and must be taken offline".
- Source: [ValueWalk review](https://www.valuewalk.com/bandy-foundations-trading/) [P: method; exact formulas not seen]
- **Fit.** This turns the owner's risk appetite into a number the bot can enforce, and it ranks strategies on a pessimistic growth figure instead of Sharpe (R4).

#### López de Prado, Advances in Financial Machine Learning (AFML)
- **The pitfalls and fixes in "The 10 Reasons Most ML Funds Fail".** Quantpedia's summary lists 7 of them:
  - the Sisyphus paradigm → the meta-strategy (assembly-line) paradigm;
  - integer differentiation → fractional differentiation;
  - inefficient sampling → information-driven bars;
  - wrong labeling → the triple barrier;
  - learning side and size together → meta-labeling;
  - non-IID sample weights → uniqueness weighting;
  - CV leakage → purged k-fold with an embargo;
  - walk-forward → CPCV;
  - backtest overfitting → deflated Sharpe and PBO.
  - Sources: [Quantpedia summary](https://quantpedia.com/why-machine-learning-funds-fail/); [Oxford Law blog by the author](https://blogs.law.ox.ac.uk/business-law-blog/blog/2018/03/machine-learning-funds-and-investment-malpractice) [P]
- **Meta-labeling (ch. 3).** A primary model decides the side. A secondary binary classifier predicts whether the primary's bet will be profitable, and its probability sets the size. A common mapping is size = clip((p − 0.5)/0.5, 0, 1).
  - Critics: the benefit depends on a simple primary model and is bounded by the primary's quality.
  - Sources: [Wikipedia: Meta-Labeling](https://en.wikipedia.org/wiki/Meta-Labeling); [QuantConnect forum "not a silver bullet"](https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/) [P: little independent OOS evidence found]
- **Bet sizing (ch. 10).**
  - "Your ML algorithm can achieve high accuracy, but if you do not size your bets properly, your investment strategy will inevitably lose money."
  - Sections cover sizing from predicted probabilities, averaging active bets, size discretization (snapping to a step grid to avoid overtrading) and dynamic sizes with limit prices.
  - Sources: [O'Reilly ch. 10](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c10.xhtml); [mlfinance ch. 10 example](https://sipemu.github.io/mlfinance/examples/ch10_bet_sizing/) [P]
- **Feature importance (ch. 8).** The pervasive mistake is to run ML, backtest, and repeat "until a nice-looking backtest shows up". Feature importance is the alternative. Chapter 11 has a section titled "Backtesting Is Not a Research Tool" — [O'Reilly ch. 8](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c08.xhtml); [ch. 11](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c11.xhtml)
- **Fit.**
  - Purged CV, CPCV, PBO and DSR are already in the bot's research rules (charter section 6).
  - ML for *direction* failed [N].
  - Meta-labeling for *size* on top of the trend core, with discretization to the order minimum, is new (H4). Its main risk is too few events.

#### López de Prado, Machine Learning for Asset Managers
- **Theory first.** "An asset manager should concentrate her efforts on developing a theory rather than on backtesting potential trading rules." "Backtests can never prove that a strategy is a true positive."
- Sources: [Cambridge excerpt](https://assets.cambridge.org/97811087/92899/excerpt/9781108792899_excerpt.pdf); [Cambridge book page](https://www.cambridge.org/core/books/machine-learning-for-asset-managers/6D9211305EA2E425D33A9F38D0AE3545) [principle]

#### Canonical hygiene papers
- **PBO (Bailey et al.).**
  - Hold-out "tends to be unreliable" for investment backtests.
  - CSCV estimates PBO with small errors.
  - Published backtests "almost never declare the number of trials".
  - Source: [SSRN 2326253](https://papers.ssrn.com/abstract=2326253) [E: method]
  - Already used by the bot (PBO 0.66-0.78 on fitted core shapes).
- **Harvey and Liu, "Backtesting".**
  - Convert the Sharpe ratio to a t-ratio, adjust the p-value for the number of tests, and haircut.
  - The haircut is nonlinear: top Sharpe ratios are penalised only moderately, marginal ones heavily. Using a flat 50% haircut is "a serious mistake".
  - At least 315 factors have been tested in the cross-section.
  - Source: [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF); [Man Institute](https://www.man.com/maninstitute/backtesting) [E: method]
- **McLean and Pontiff.**
  - 97 predictors; predictability falls after publication, consistent with investors learning from papers.
  - A text snippet gives about 32% as a lower bound on the publication effect. The often-quoted 26%/58% figures were not verified in this session.
  - Source: [paper PDF](https://ivey.uwo.ca/media/3775549/pontiff.pdf) [E]

#### Narang, Inside the Black Box
- **Structure.** Alpha model, risk model and transaction-cost model feed a portfolio-construction model, which drives the execution model.
- **Portfolio construction is the "arbitrator"** between the optimist (alpha), the pessimist (risk) and the cost-conscious accountant. It is either rule-based or optimised.
- **Cost models** can be flat, linear, piecewise-linear or quadratic.
- **Model risk** sits in every component, including backtest software and data handlers.
- Sources: [O'Reilly structure](https://www.oreilly.com/library/view/inside-the-black/9780470432068/9780470432068_what_is_the_typical_structure_of_a_quant.html); [portfolio construction ch.](https://www.oreilly.com/library/view/inside-the-black/9781118416990/OEBPS/9781118416990_epub_ch_06.htm); [model risk](https://www.oreilly.com/library/view/inside-the-black/9780470432068/9780470432068_model_risk.html) [architecture principle]
- **Fit.** This is a template for V0.11's module boundaries and rule bots (R1).

#### Grinold and Kahn, Active Portfolio Management
- **The fundamental law.** IR = IC × √BR. The full form is IR = TC × IC × √BR, where:
  - IC is the forecast-return correlation;
  - BR is the number of independent bets per year;
  - TC (the transfer coefficient) is how much of the signal survives constraints.
- **Critique.** It assumes equal skill across bets (Menchero, JOIM 2017), and IC and breadth are coupled.
- Sources: [CFA technical appendix](https://www.cfainstitute.org/-/media/documents/support/programs/cfa/technical-append-to-analysis-of-active-portfolio-mgmt.pdf); [JOIM Menchero](https://joim.com/wp-content/uploads/emember/downloads/p0543.pdf); [arXiv 2105.10306](https://arxiv.org/pdf/2105.10306) [E: as an identity under assumptions]
- **Fit.**
  - A single-asset daily trend has tiny breadth (a few independent bets a year), so its realised Sharpe is very uncertain. This matches the charter's 11-46 years needed to prove superiority.
  - At 85 USD, rounding to the 0.00026 BTC minimum lowers the TC. Measuring TC at 85/250/1,000 USD turns "deposits are the biggest lever" into a number (R10).

#### Isichenko, Quantitative Portfolio Management
- **Combining forecasts.** Combining weak same-direction forecasts makes "more profitable trades possible". Netting opposite forecasts saves cost of capital.
- **Costs in construction.** Portfolio construction handles multi-period trading costs and market elasticity.
- Source: [O'Reilly ch. 3](https://www.oreilly.com/library/view/quantitative-portfolio-management/9781119821328/c03.xhtml); [book page](https://oreilly.com/library/view/quantitative-portfolio-management/9781119821328) [P]
- **Fit.** Net the core's and the sleeves' orders into one target before execution, so the bot never crosses the spread in both directions on the same day (R12).

#### Pedersen, Efficiently Inefficient, and Gârleanu-Pedersen (2013)
- **The book.** Markets are "efficiently inefficient": just inefficient enough to pay active managers for costs and risk. It covers implementation shortfall carefully — [CFA review](https://blogs.cfainstitute.org/investor/2017/06/15/book-review-efficiently-inefficient) [P]
- **The paper's optimal trading rule.** "Aim in front of the target" and "trade partially toward the current aim".
  - Slower-decaying signals get more weight.
  - In a commodity-futures test, net returns were superior to naive benchmarks.
  - Sources: [NBER w15205](https://www.nber.org/papers/w15205); [JF 2013 RePEc](https://econpapers.repec.org/RePEc:bla:jfinan:v:68:y:2013:i:6:p:2309-2340) [P: theory plus one empirical test, after costs]
- **Fit.** Partial adjustment is a cost tool. With 0% measured fees its value here is limited to the spread and to robustness if fees return to the declared 0.25% taker (H5).

#### Chan, Quantitative Trading / Algorithmic Trading / Machine Trading (via his blog)
- **Kelly.**
  - Kelly leverage maximises compounded growth and is an *upper limit*.
  - Half-Kelly comes from "cumulative experience of traders". Because of estimation error, "it is never advisable to set L to be more than K/2".
  - Kelly cannot protect against risks missing from the return history.
  - A sub-account method can limit drawdown.
  - Sources: [2006](https://epchan.blogspot.se/2006/10/how-much-leverage-should-you-use.html); [2009](https://epchan.blogspot.com/2009/02/kelly-formula-revisited.html); [2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=0); [2014](https://epchan.blogspot.it/2014/08/kelly-vs-markowitz-portfolio.html) [P]
- **Conditional Parameter Optimization (CPO).**
  - ML predicts a strategy's outcome per parameter set from current features and picks the best set.
  - GLD Bollinger example, backtest: Sharpe 1.947 → 2.325, annual return 17.29% → 19.77%.
  - Retrain when new data exceed 10% of the training set.
  - No independent or live evaluation was found.
  - Source: [epchan 2021](https://epchan.blogspot.com/2021/04/conditional-parameter-optimization.html) [?/P: vendor-linked, in-sample]
- **Fit.** The half-Kelly cap is new for the bot (H1, R3). CPO is close to the failed regime-detector and fitted-parameter families and should not be tried without strong pre-registration.

#### Lo, Adaptive Markets
- **Efficiency varies over time.** Markets are "usually competitive and adaptive, varying in their degree of efficiency as the environment and investor population change".
- **Decay is gradual.** FX technical-trading profits "have declined but have probably not completely disappeared".
- Sources: [Lo 2012 (MIT)](https://dspace.mit.edu/bitstream/1721.1/75362/1/Lo_Adaptive%20Markets.pdf); [Neely, Weller, Ulrich (St. Louis Fed WP)](https://files.stlouisfed.org/files/htdocs/wp/2006/2006-046.pdf) [P]

#### Thorp and the Kelly literature
- **Never bet more than Kelly.** It "never pays to bet more than the Kelly strategy because then risk increases (lower security) and growth decreases" — [MacLean, Thorp, Ziemba (via search summary)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf) [E: mathematical result]
- **Kelly needs known probabilities.** It is valid only for known outcome probabilities, so practitioners bet less; half-Kelly is common — [Wikipedia](https://en.wikipedia.org/wiki/Kelly_criterion) [P]
- **Fit for spot.** In spot BTC the exposure cap is 1.0 (no leverage). Whether 1.0 is above or below half-Kelly for the core's return stream decides whether the right move is a cap below 1.0 or modest long-side margin (H1). I deliberately did not compute this here, so that the test stays pre-registered.

#### Vince, Mathematics of Money Management
- **Optimal f** is the fraction that maximises historical geometric growth. Usual optimal-f strategies "produce large drawdowns".
- **Alternatives.** Drawdown-aware goal functions and a risk-of-ruin-constrained optimal fraction (Maier-Paape); Vince and Zhu suggest using the inflection point to reduce risk.
- Sources: [Journal of Risk abstract](https://www.risk.net/journal-of-risk/5603246/risk-averse-fractional-trading-using-the-current-drawdown); [arXiv 1612.02985](https://arxiv.org/abs/1612.02985v1) [P]

#### Tharp
- **Definitions.** R = initial risk (stop distance). Expectancy = mean R-multiple. SQN = √n × mean R / sd R.
- **His core claim.** "In real trading you achieve your objectives through position sizing."
- Sources: [TradesViz](https://www.tradesviz.com/glossary/system-quality-number/); [LuxAlgo](https://www.luxalgo.com/library/concept/sqn/) [?/P: low-authority secondary sources; SQN score bands are vendor lore]
- **Fit.** The core has no stop, so R would have to be defined in volatility units. It is useful as a reporting metric, not as a signal.

#### Taleb and Spitznagel
- **Spitznagel's claims.**
  - Risk mitigation is "cost-effective" only if it *raises* long-run geometric return (CAGR) through a lower "volatility tax".
  - The payoff shape against systemic crashes is the key variable.
  - "Diversification is a confession that you don't care about cost-effectiveness in your risk mitigation."
  - Sources: [Wiley excerpt](https://catalogimages.wiley.com/images/db/pdf/9781394214853.excerpt.pdf); [Yahoo Finance interview](https://finance.yahoo.com/video/yahoo-finance-presents-universa-investments-150446468.html) [?/P]
- **Counterpoint.** It is "unrealistically optimistic to think that tail risk hedges can make money" — [Mises review](https://mises.org/mises-wire/john-tamny-reviews-mark-spitznagels-safe-haven)
- **Fit.**
  - The geometric-return criterion is already how the bot is judged (CAGR at bounded drawdown).
  - A literal barbell (mostly USD plus BTC calls) needs options and another venue; there are no options data here (H10).

#### Harris, Trading and Exchanges
- **Costs and order types.**
  - Implementation shortfall is the best measure of implicit costs such as market impact.
  - The bid-ask spread is the price of immediacy.
  - Market orders take liquidity; limit orders supply it.
  - Sources: [CFA monograph summary](https://rpc.cfainstitute.org/-/media/documents/book/rf-publication/2015/rf-v2015-n4-1-sum.pdf); [Springer chapter](https://link.springer.com/chapter/10.1007/978-3-030-74817-3_2) [E: standard measurement practice]
- **Perold's definition.** Implementation shortfall is the difference between the price at which an investor decides to trade and the average execution price achieved — [arXiv 2003.04425](https://arxiv.org/pdf/2003.04425)
- **Fit.** The bot already logs execution and markouts (V0.06-3). The missing piece is shortfall against the *decision* price for every core order, and a rule bot that alarms on it (R8).

#### Volatility scaling: the papers behind the sizing books, and why it failed on this bot's core
- **Harvey et al. (2018), 60 assets from 1926.**
  - Vol targeting raises Sharpe for *risk assets* (equities, credit) because of the leverage effect (returns and volatility changes are negatively related).
  - It has a "negligible effect" for bonds, FX and commodities.
  - It reduces extreme returns for all assets.
  - Sources: [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf); [Man Institute](https://www.man.com/insights/the-impact-of-volatility-targeting) [E: long history, many assets]
- **Cederburg et al. (JFE 2020), 103 strategies.**
  - Vol-managed versions win in only 53 of 103.
  - Real-time versions typically underperform the unscaled originals because the spanning regressions are unstable.
  - Barroso-Detzel: no positive alpha after costs.
  - Downside-volatility management holds up better in real time (Wang-Yan, JBF 2021).
  - Sources: [Cederburg et al. WP](https://www.lehigh.edu/~xuy219/research/COWY.pdf); [Alpha Architect](https://alphaarchitect.com/2021/06/17/the-performance-of-volatility-managed-portfolios/); [downside vol paper](https://www.lehigh.edu/~xuy219/research/Downside.pdf) [E for the critique; P for downside vol]
- **New evidence for this bot: BTC's volatility asymmetry is inverted or mixed.**
  - Several GARCH studies find positive returns raise BTC volatility more than negative ones (Takaishi 2021: negative γ in TGARCH).
  - One 2017-2024 study finds a conventional leverage effect in crises but an inverse one in expansions.
  - The asymmetry has "become small" recently, and some studies find none.
  - Sources: [Takaishi, PLOS One 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7850481); [arXiv 2102.07425](https://arxiv.org/pdf/2102.07425); [arXiv 2404.04962](https://arxiv.org/pdf/2404.04962); [UKM JQMA paper](https://ukm.my/jqma/wp-content/uploads/2023/07/Paper6.pdf) [P: mixed]
- **Why this matters.** Harvey et al.'s mechanism needs a *conventional* leverage effect. With an inverted one, total-vol scaling cuts BTC exposure in the high-vol rallies that a trend core lives on. This is a plausible explanation of the bot's [N] for core vol targeting, and it motivates a materially different, downside-only variant (H3).

#### Timing luck (Hoffstein / Newfound; *Flirting with Models* podcast host)
- **Rebalance timing luck.** Results depend heavily on the rebalance schedule.
  - Over 100 bp a year in smart-beta indices.
  - Over 400 bp annual tracking error between two schedules of the same collar strategy.
- **The fix is tranching:** rebalance "a little but frequently".
- **For trend followers.** Monthly rebalancing takes on "a lot of timing luck", with no systematic edge from any particular day.
- Sources: [Newfound research library: rebalance timing luck](https://blog.thinknewfound.com/tag/rebalance-timing-luck/); [2013 post](https://blog.thinknewfound.com/2013/08/the-luck-of-the-rebalance-timing/); [Alpha Architect interview](https://alphaarchitect.com/tactical-asset-allocation-insights-with-the-brains-from-thinknewfound/) [P]
- **Fit.** The core decides once a day at one clock time. The intraday dispersion of V7ns results across decision hours has not been measured, and the 5-minute data allow both measuring it and tranching (H12).

### Inferences
- The bot already follows the canon on several points: it uses a trend core, shadow/incubation before money, PBO and trial counting, and literature parameters (trend_momentum-R1). Its failures (stops, vol targeting, direction ML, regime switching, fitted parameters) match what Carver, Aronson, Cederburg et al. and López de Prado would predict.
- **The largest unused principle is sizing discipline expressed as a number:**
  - half-Kelly of a haircut Sharpe (Carver, Chan, Thorp);
  - safe-f from the owner's drawdown tolerance (Bandy);
  - the transfer coefficient lost to minimum-order rounding (Grinold-Kahn).
- None of these needs a new signal, and all can be computed from data that is already here.
- **The second largest is verification of the one surviving claim** (V7ns beats hold, p = 0.005) against the *whole* family of things tried, using White's Reality Check, Hansen SPA, or Masters' permutations. A p-value from a single comparison overstates significance when hundreds of variants were tried (Aronson; Harvey-Liu).

### Gaps
- Exact book formulas not seen: Bandy's safe-f and CAR25 procedure; Pardo's WFE thresholds; Carver's "one third of pre-cost SR" speed limit; the rules of AFTS strategy 27 ("safer fast mean reversion").
- No independent out-of-sample evaluation of meta-labeling or of Chan's CPO was found.
- No post-publication record was found for the Turtle rules or Antonacci's GEM.

---

## 3. Which principles are missing from the bot and testable here?

### Takeaway
Twelve principles are not yet in the bot or in sibling notes. Nine can be screened on the data here (Bitstamp minutes from 2011, CEX.IO bid/ask in `alt_day`, Coin Metrics, the risk-free rate, Binance klines).

The most promising, by expected value per unit of effort:
1. a Kelly-curve diagnostic, with modest long margin if half-Kelly exceeds 1.0 (H1);
2. a family-wide Reality Check / permutation test of the core claim (H2);
3. measuring and tranching decision-time luck (H12);
4. downside-only vol scaling, justified by BTC's inverted asymmetry (H3);
5. a cost speed limit for the 5-minute sleeves (H6).

Meta-labeling (H4) is attractive in principle but probably has too few core events to be powered.

### Cited Findings
- **Already in the bot (charter sections 4 and 6):** shadow-first incubation (Davey); trial counting, PBO, CPCV and DSR (López de Prado, Bailey et al.); literature parameters only (Carver, trend_momentum-R1); measured 0% fees and maker-first execution (Harris).
- **Already proposed elsewhere:** continuous capped forecasts, FDM and buffer (trend_momentum H2, R6, R11 — Carver, [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml)); multi-coin breadth (multi_asset H1/H2 — Clenow, Grinold-Kahn); relative momentum BTC/ETH (multi_asset-H3 — Antonacci).
- **Failed here [N] and supported as failures by the canon:**
  - price stops reduce SR — [Carver (via search summary)](https://qoppac.blogspot.com/2022/06/);
  - vol targeting does not help assets without a leverage effect, and fails in real time for many strategies — [Harvey et al.](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf); [Cederburg et al.](https://www.lehigh.edu/~xuy219/research/COWY.pdf);
  - ML direction in low signal-to-noise data — [López de Prado via Quantpedia](https://quantpedia.com/why-machine-learning-funds-fail/).
- **Missing and testable here:**
  - half-Kelly diagnostic — [Chan](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=0), [Carver notes](https://threadreaderapp.com/thread/1234306875379683328.html);
  - family-wide Reality Check / MCPT — [Aronson](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Chapter09.html), [Masters](https://www.springer.com/us/book/9781484241721);
  - timing-luck tranching — [Newfound](https://blog.thinknewfound.com/tag/rebalance-timing-luck/);
  - downside-vol scaling — [Wang-Yan](https://www.lehigh.edu/~xuy219/research/Downside.pdf), [Takaishi](https://pmc.ncbi.nlm.nih.gov/articles/PMC7850481);
  - cost ceiling — [Carver backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md);
  - meta-labeling and discretised bet sizing — [O'Reilly AFML ch. 10](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c10.xhtml);
  - partial adjustment — [Gârleanu-Pedersen](https://www.nber.org/papers/w15205);
  - unit pyramiding — [Turtle rules](https://www.mql5.com/en/articles/23448);
  - ER trend quality — [TA-Lib](https://ta-lib.org/functions/er.html).
- **Missing but needing something the bot does not have:**
  - Carver's greedy integer optimisation needs other coins and deposits — [qoppac (via search summary)](https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html);
  - a Taleb/Spitznagel barbell with options needs an instrument, another venue and forward data — [Spitznagel](https://catalogimages.wiley.com/images/db/pdf/9781394214853.excerpt.pdf).

### Inferences
- **Order the tests by what they can change.**
  - H2 can only *downgrade* the existing claim, but it protects the whole project from building on a false positive. Run it first.
  - H1 is the only book idea that could raise CAGR without a new signal. It needs margin, which raises risk, so it needs the 24-hour wait and the owner's approval.
  - H12 and H3 are cheap and use only data that is here.
- **Account size matters for every test.** At 85 USD the 0.00026 BTC minimum allows about 3 to 6 order steps, so continuous sizing ideas (H3, H4, H7, buffering) are mostly rounded away. Report each result at 85, 250 and 1,000 USD. The transfer coefficient of each idea at each size (R10) shows where deposits pay.
- **The honest prior for most of these is "small or no improvement".** Their main value is robustness (lower parameter, timing and cost risk) and better-calibrated risk, not more alpha. That fits the charter's finding that V7ns is statistically equal to a free trend ensemble.

### Gaps
- Without running anything I cannot say whether half-Kelly for V7ns's return stream is above or below 1.0. That is the point of H1.
- I did not check whether CEX.IO margin is available for this account, what the borrow rate is, or what the liquidation rules are (instruments_venues.md may cover this).

---

## 4. Where do the authors disagree, and what does the evidence say?

### Takeaway
There are seven real disagreements. On this bot the evidence comes down on the side of Carver, Aronson and López de Prado on most of them:
- Stops: no separate price stops in the core.
- Vol scaling: not total-vol scaling for BTC.
- Parameters: no fitted parameters.
- ML: none for direction.
- Kelly: fractional, never full.

The open questions where the bot could still learn something are downside-only vol scaling, leverage up to half-Kelly, and convexity bought with options.

### Cited Findings
1. **Stops.**
   - Turtle rules (2N stop), Tharp (R defined by the stop) and community Clenow-style systems (4 ATR) make stops central — [MQL5 Turtle rules](https://www.mql5.com/en/articles/23448); [TradesViz SQN](https://www.tradesviz.com/glossary/system-quality-number/).
   - Carver's standard model exits on the signal flip; dynamic stops "drastically" reduce SR while raising skew — [qoppac (via search summary)](https://qoppac.blogspot.com/2022/06/).
   - The bot's own test: price stops in the core failed [N] (charter section 3).
   - **Verdict for this bot:** Carver.
2. **Kelly vs optimal f vs fractions.**
   - Thorp/MacLean: never above Kelly — [Good_Bad_Kelly (via search summary)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf).
   - Vince: optimal f from history; critics show large drawdowns and propose drawdown-aware fractions — [Journal of Risk](https://www.risk.net/journal-of-risk/5603246/risk-averse-fractional-trading-using-the-current-drawdown).
   - Chan: half-Kelly at most — [epchan 2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=0).
   - Carver: half-Kelly of a *haircut* SR, and plan with SR ≤ 1.0 — [threadreader notes](https://threadreaderapp.com/thread/1234306875379683328.html).
   - **Consensus:** fractional Kelly with a haircut [E for the math, P for the fraction]. Disagreement remains on the fraction (Chan 0.5 as a cap; Carver 0.5 of a lowered SR).
3. **Volatility targeting.**
   - Carver uses it by default (16% target) — [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml).
   - Harvey et al.: it helps only assets with a leverage effect — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf).
   - Cederburg et al.: it fails in real time in about half of strategies — [WP](https://www.lehigh.edu/~xuy219/research/COWY.pdf).
   - For BTC the asymmetry is inverted or mixed — [Takaishi](https://pmc.ncbi.nlm.nih.gov/articles/PMC7850481).
   - The bot's test: vol targeting of the core failed [N].
   - **Verdict:** the evidence explains the failure. Only downside-only scaling remains open (H3).
4. **Optimisation and validation.**
   - Pardo: optimise inside walk-forward and judge by WFE — [O'Reilly](https://www.oreilly.com/library/view/the-evaluation-and/9781118045053/pard_9781118045053_oeb_c12_r1.html).
   - López de Prado: walk-forward is one path and easy to overfit; use CPCV, PBO and theory; "backtesting is not a research tool" — [Quantpedia](https://quantpedia.com/why-machine-learning-funds-fail/); [AFML ch. 11](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c11.xhtml).
   - Carver: handcraft or use equal weights; in-sample fitting "(never!)" — [backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md).
   - Aronson: data mining is fine if corrected for the family — [O'Reilly](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Chapter09.html).
   - The bot's evidence: PBO 0.66-0.78 for fitted core shapes, and hyperopt without counting failed [N].
   - **Verdict:** Carver/López de Prado for parameters; Aronson/Masters for the testing method.
5. **Machine learning.**
   - López de Prado: ML works if the pitfalls are fixed — [Oxford Law blog](https://blogs.law.ox.ac.uk/business-law-blog/blog/2018/03/machine-learning-funds-and-investment-malpractice).
   - Chan: ML for parameter choice (CPO), with only a backtested example — [epchan](https://epchan.blogspot.com/2021/04/conditional-parameter-optimization.html).
   - The meta-labeling critique: it is bounded by the primary model's quality — [QuantConnect forum](https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/).
   - The bot's evidence: all ML direction sources failed [N].
   - **Verdict:** only small, sizing-only ML (H4) remains open, and it is likely underpowered.
6. **Diversification vs convexity.**
   - Grinold-Kahn: breadth multiplies IR — [CFA appendix](https://www.cfainstitute.org/-/media/documents/support/programs/cfa/technical-append-to-analysis-of-active-portfolio-mgmt.pdf).
   - Carver and Clenow diversify across instruments.
   - Spitznagel: diversification is not cost-effective; buy convexity — [Yahoo interview](https://finance.yahoo.com/video/yahoo-finance-presents-universa-investments-150446468.html).
   - A critic says tail hedges rarely pay — [Mises review](https://mises.org/mises-wire/john-tamny-reviews-mark-spitznagels-safe-haven).
   - Trend following itself provides crisis convexity — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [CFA review of Greyserman-Kaminski](https://rpc.cfainstitute.org/blogs/enterprising-investor/2015/book-review-trend-following-with-managed-futures).
   - **Verdict:** for a long-only BTC spot bot, the trend core *is* the cheap convexity. Options barbells are untested here [?].
7. **Do edges decay?**
   - McLean-Pontiff: predictability falls after publication — [paper](https://ivey.uwo.ca/media/3775549/pontiff.pdf).
   - Lo: efficiency cycles, and profits shrink but persist — [Lo 2012](https://dspace.mit.edu/bitstream/1721.1/75362/1/Lo_Adaptive%20Markets.pdf); [Neely et al.](https://files.stlouisfed.org/files/htdocs/wp/2006/2006-046.pdf).
   - Hurst et al.: trend drawdowns in 2009-2012 were not anomalous — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing).
   - UCC: post-crisis trend returns are halved — [UCC WP](https://www.ucc.ie/en/media/research/centreforinvestmentresearch/wp/TrendFollowingFeb2014.pdf).
   - **Verdict:** plan for decay, and do not abandon trend after a multi-year drought without a pre-set rule.

### Inferences
- When the authors disagree, the bot's own failure list (charter section 3) settles most of it. Do not re-litigate stops, total-vol targeting, ML direction or fitted parameters.
- **The canon's single most useful lesson for an autonomous bot** is to write the decision rules before the data arrives: Davey's incubation exit criteria, Bandy's "system broken" drawdown, Harvey-Liu's trial-adjusted hurdle, and Carver's cost ceiling. Each of these maps directly onto a V0.11 rule bot.

### Gaps
- Samuelson's critique of Kelly and the Thorp-Samuelson debate were not sourced in this session.
- Taleb's own texts (as opposed to Spitznagel's) were not read.

---

## Candidate hypotheses

All tests are screens only (the 12.2025-12.2026 holdout is in-sample). Each needs a PREREG entry committed before running, counting in the trial ledger, and Holm correction within the family. Any survivor goes to a forward shadow with evaluation dates fixed in advance, starting from the vault start (2026-12-13). Nothing reaches real money without the owner's approval and the 24-hour wait.

| id | idea | source(s) | evidence grade | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| books_systematic-H1 | Kelly-curve diagnostic for the core, and half-Kelly long leverage if justified. Estimate geometric growth g(f) of V7ns's daily return stream at fixed exposure multipliers f ∈ {0.5, 0.75, 1.0, 1.25, 1.5}, with a block-bootstrap CI for the growth-optimal f\*. If half of f\* (using a Sharpe haircut of 25%) is above 1.0, test 1.25x long via margin with a borrow cost; if it is below 1.0, test a static cap at that level | Thorp/MacLean-Ziemba (never above Kelly); Chan (half-Kelly cap); Carver (half-Kelly of a haircut SR) | P | none for the diagnostic; instrument (CEX.IO margin) and owner approval for f > 1 | yes | Bitstamp daily 2014-2025 from btc.sqlite + cm_btc.csv, V7ns frozen logic; borrow cost = rf_daily + an assumed 5%/yr spread (to be replaced by the real CEX.IO rate); liquidation check on 5-minute lows. Metrics: CAGR, MaxDD, CVaR 5%, g(f), liquidation events. Benchmarks: V7ns at f = 1, hold. Pass for f > 1: CAGR ≥ V7ns + 3 points, Sharpe not lower, MaxDD ≤ V7ns MaxDD + 5 points, zero liquidations including 2018/2020/2022 minute lows, 90% CI of ΔCAGR > 0. Pass for a cap < 1: the charter risk rule (MaxDD and CVaR better at CAGR ≥ V7ns − 1) |
| books_systematic-H2 | Family-wide verification of the core claim (V7ns beats hold): (a) Masters' Monte Carlo permutation test, permuting daily returns to destroy serial dependence, rerunning V7ns and comparing CAGR/Sharpe with the real series; (b) White's Reality Check / Hansen SPA of V7ns against hold across every core variant in the trial ledger | Aronson; Masters; Harvey-Liu; Bailey et al. | E (method) | none | yes | Bitstamp daily 2014-2025; 1,000+ permutations; SPA over all logged core variants (the ledger count). Metric: permutation p-value of ΔSharpe vs hold; SPA p-value; Harvey-Liu haircut Sharpe. Benchmark: hold. Pass: permutation p < 0.05 and SPA p < 0.10. If it fails, the "beats hold" claim is downgraded from E to P in all reports |
| books_systematic-H3 | Downside-semivolatility scaling of the core (not total vol). Exposure = V7ns target × min(1, target downside vol / trailing 30-day downside semivol), with the target set a priori as the expanding median. Rationale: BTC's inverted or mixed leverage effect makes total-vol scaling cut exposure in rallies (a likely cause of the [N] for core vol targeting). First a pre-registered descriptive check of BTC's return-volatility asymmetry over 2014-2025 | Harvey et al. 2018; Cederburg et al. 2020; Wang-Yan 2021 (downside vol); Takaishi 2021 | P | none | yes | Bitstamp daily 2014-2025; min-order rounding at 85/250/1000 USD; fees 0% and 0.25%. Step 1: regression of Δ(realized vol) on returns, reported in total and by regime. Step 2: overlay. Metrics: MaxDD, CVaR 5%, CAGR. Benchmarks: V7ns, the failed total-vol version, hold. Pass: MaxDD ≥ 8 points better and CAGR ≥ V7ns − 1, bootstrap CI of ΔMaxDD excludes 0, Holm |
| books_systematic-H4 | Meta-labeling for size only: a secondary logistic model with at most 3 pre-chosen features (HAR vol forecast, MVRV z-score, trend strength) predicts whether a V7ns exposure increase reaches +kσ before −kσ within 20 days (triple barrier). Size = clip(2p − 1, 0, 1), discretised to the minimum-order step; the side always comes from V7ns | López de Prado AFML ch. 3 and 10; critique on QuantConnect forum | P (? for BTC) | none | yes | Bitstamp daily + cm_btc.csv 2014-2025; purged CPCV with embargo; declare the event count before running and stop if there are fewer than about 100 events (underpowered). Metrics: out-of-fold AUC vs the primary's base hit rate; portfolio ΔMaxDD/ΔSharpe vs V7ns; PBO. Pass: AUC ≥ 0.55 with CI above 0.5, MaxDD ≥ 5 points better at CAGR ≥ V7ns − 1, PBO < 0.3 |
| books_systematic-H5 | Partial adjustment toward the target (Gârleanu-Pedersen): each day trade a fixed λ = 1/3 (pre-set) of the gap between holding and the V7ns target, after minimum-order rounding. Compared with a full jump and with the forecast buffer (trend_momentum-R6) | Gârleanu-Pedersen 2013; Pedersen, *Efficiently Inefficient* | P | none | yes | Bitstamp daily; costs = 0% and 0.25% fee + half-spread from alt_day (CEX.IO bid/ask). Metrics: turnover, CAGR, MaxDD, shortfall vs the V7ns target path. Benchmarks: V7ns full jump, buffered V7ns. Pass: at 0.25% fee, CAGR ≥ V7ns + 0.5 point with turnover −30%; at 0% fee, CAGR ≥ V7ns − 0.5 (expected to be neutral) |
| books_systematic-H6 | Cost speed limit for the 5-minute sleeves (range harvest, volatility): annual cost in SR units = turnover × (half-spread + fee) / σ. A sleeve whose cost exceeds 0.13 SR/yr, or exceeds 1/3 of its own backtested pre-cost SR, fails and is switched to shadow | Carver (cost ceiling 0.13 SR in pysystemtrade; costs as negative SR) | P | none | yes | Sleeve logic from the repo run on Bitstamp 5-minute bars; CEX.IO bid/ask from alt_day for the spread; fees 0% and 0.25%. Metric: cost SR per sleeve per year, net SR. Benchmark: the gross SR of the same sleeve. Pass (sleeve kept): cost ≤ 0.13 SR/yr and net SR > 0 with bootstrap CI above 0 |
| books_systematic-H7 | Discrete unit pyramiding as the minimum-order-native form of a continuous trend forecast at 85 USD: up to 4 units; enter 1 unit on a V7ns long; add 1 unit each time price rises ½N (N = 20-day ATR) above the last add; full exit on the V7ns exit (no 2N stop, because stops are [N]) | Faith / Original Turtle Rules; Carver continuous forecasts (trend_momentum-H2) | ? / P | none | yes | Bitstamp daily 2014-2025; capital 85/250/1000 USD with real 0.00026 BTC rounding. Metrics: CAGR, MaxDD, CVaR. Benchmarks: V7ns binary, trend_momentum-H2 continuous, hold. Pass: MaxDD ≥ 5 points better at CAGR ≥ V7ns − 1 at 85 USD; report the larger sizes separately |
| books_systematic-H8 | Greedy integer portfolio optimisation (minimum tracking error to the unrounded optimum) for a small multi-coin book with minimum orders, instead of naive rounding, for multi_asset-H1/H2 at 250 and 1,000 USD | Carver, "dynamic optimisation" blog series (2021) | P | other-coins, deposits | yes | Binance USDT daily klines 2019-2025 (data.binance.vision), the multi_asset universe, real per-coin minimums. Metrics: tracking error to the unrounded portfolio, Sharpe, turnover. Benchmarks: naive rounding, unrounded. Pass: tracking error −30% vs naive and Sharpe within 0.05 of unrounded at 250 and 1000 USD |
| books_systematic-H9 | Timing-luck measurement and tranching: (a) run V7ns with the daily decision at each of 24 hourly clock times and report the dispersion of CAGR/MaxDD (timing luck); (b) a tranched core, 4 sub-books deciding 6 hours apart, each holding 1/4 of the target, vs a single decision time | Hoffstein / Newfound (rebalance timing luck, tranching) | P | none (tranching is coarse at 85 USD; best at ≥ 250 USD) | yes | Bitstamp 1-minute/5-minute bars 2014-2025 resampled to the decision clocks; min-order rounding at 85/250/1000. Metrics: cross-time standard deviation of CAGR and MaxDD; tranched vs median single-time CAGR, MaxDD and CVaR. Pass for (a): report only (a diagnostic); pass for (b): MaxDD and CVaR no worse, and cross-time dispersion of outcomes −50%, at CAGR ≥ median single-time V7ns − 0.5 |
| books_systematic-H10 | Barbell with convexity: 85-90% in USD (yield) plus 10-15% in long-dated BTC calls, rolled on a fixed schedule, vs V7ns | Taleb (barbell); Spitznagel, *Safe Haven* | ? | instrument (options), other-venue (Deribit), forward-data | no | Forward-collect Deribit option chains on the user's PC; simulate after 6-12 months. Metrics: CAGR, MaxDD, CVaR. Benchmark: V7ns, hold. Pass: CAGR ≥ V7ns − 1 with MaxDD ≥ 15 points better. Prior: low (the critics say tail hedges rarely pay) |
| books_systematic-H11 | Kaufman Efficiency Ratio as a *continuous* trend-quality multiplier on V7ns exposure (exposure × the ER percentile over trailing 2 years, floored at 0.5); no mechanism switching. Low prior: close to the failed regime-detector family | Kaufman, *Trading Systems and Methods* / *Smarter Trading* | ? | none | yes | Bitstamp daily 2014-2025; ER window fixed a priori (e.g. 20 days, no search). Metrics: MaxDD, CVaR, CAGR. Benchmark: V7ns. Pass: the charter risk rule (MaxDD ≥ 8 points better at CAGR ≥ V7ns − 1), Holm; to be dropped first if the family must be trimmed |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| books_systematic-R1 | Make V0.11's module boundaries Narang's: forecast (alpha) model, risk model, transaction-cost model, portfolio construction (the "arbitrator" that alone sets the net target), and execution. Each rule bot guards one boundary, and model-risk tests cover every module including the backtester and data feeds | architecture / rule enforcement | [Narang, O'Reilly structure](https://www.oreilly.com/library/view/inside-the-black/9780470432068/9780470432068_what_is_the_typical_structure_of_a_quant.html); [model risk](https://www.oreilly.com/library/view/inside-the-black/9780470432068/9780470432068_model_risk.html) |
| books_systematic-R2 | Plan with haircut Sharpe ratios: the scorecard shows each strategy's backtest SR next to a Harvey-Liu trial-adjusted SR (using the trial ledger count) and a Carver planning cap (SR ≤ 1.0). Projections of profit use only the haircut figure | research hygiene / honesty | [Harvey-Liu](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF); [Carver notes](https://threadreaderapp.com/thread/1234306875379683328.html) |
| books_systematic-R3 | Money-rule bot "Kelly cap": compute the implied Kelly fraction of the live exposure from a haircut SR and the trailing vol. Block any change that would put risk above half-Kelly, and route it to the 24-hour wait and owner approval | rule enforcement (money) | [Chan 2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=0); [Kelly (Wikipedia)](https://en.wikipedia.org/wiki/Kelly_criterion) |
| books_systematic-R4 | Turn the owner's risk tolerance into numbers (Bandy). The owner states "at most X% drawdown with Y% probability over 2 years". The bot computes safe-f and CAR25 by block bootstrap, shows them on the control page, uses safe-f as a hard exposure cap, and uses the "system broken" drawdown as a pre-set shadow-demotion trigger | safety / risk governance | [Bandy review](https://www.valuewalk.com/bandy-foundations-trading/) |
| books_systematic-R5 | Research-hygiene rule bot: no hypothesis can be marked "passed" without (a) a family-wide Reality Check / SPA or permutation p-value and (b) its PREREG hash. The research runner refuses to output a pass otherwise | rule enforcement (research) | [Aronson](https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/xhtml/Chapter09.html); [Masters](https://www.springer.com/us/book/9781484241721); [Bailey et al.](https://papers.ssrn.com/abstract=2326253) |
| books_systematic-R6 | Theory first: every PREREG entry must state its economic mechanism (who pays the bot and why) before any backtest; "backtesting is not a research tool". Use feature importance and IC screens before full backtests | research process | [López de Prado MLAM excerpt](https://assets.cambridge.org/97811087/92899/excerpt/9781108792899_excerpt.pdf); [AFML ch. 8](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c08.xhtml) |
| books_systematic-R7 | Incubation exit criteria written before the shadow starts: minimum duration (Davey: about 6-12 months), the metrics and the pass bands (e.g. live/backtest ratio of returns per unit of risk; a WFE-style ratio), and the demotion triggers | process / learning | [Davey (IBKR summary)](https://www.interactivebrokers.com/campus/ibkr-quant-news/algo-advantage-036-kevin-davey-part-i-its-all-about-process-in-algo-trading/); [Pardo (O'Reilly)](https://www.oreilly.com/library/view/the-evaluation-and/9781118045053/pard_9781118045053_oeb_c12_r1.html) |
| books_systematic-R8 | Implementation shortfall against the *decision* price for every core order (decision price, arrival mid, fill, fees), as a weekly report. A rule bot alarms when the rolling shortfall exceeds a pre-set level in bp or in SR units | execution / monitoring | [Harris CFA monograph summary](https://rpc.cfainstitute.org/-/media/documents/book/rf-publication/2015/rf-v2015-n4-1-sum.pdf); [Perold definition (arXiv)](https://arxiv.org/pdf/2003.04425) |
| books_systematic-R9 | Cost speed-limit rule bot: a sleeve or new rule whose measured cost exceeds 0.13 SR/yr (spread + fees, from live fills) is switched to shadow automatically | rule enforcement (trading) | [Carver backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md); [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml) |
| books_systematic-R10 | Forecast scorecard in Grinold-Kahn terms: rolling IC of each forecast input against forward 1/5/20-day returns, the effective breadth, the implied IR, and the transfer coefficient (correlation of the unrounded target with the actually held position) at 85/250/1,000 USD, to show how much the 0.00026 BTC minimum costs and what a deposit buys | learning / deposits decision | [CFA technical appendix](https://www.cfainstitute.org/-/media/documents/support/programs/cfa/technical-append-to-analysis-of-active-portfolio-mgmt.pdf); [Menchero JOIM](https://joim.com/wp-content/uploads/emember/downloads/p0543.pdf) |
| books_systematic-R11 | Deposit plan by Carver's minimum-capital rule: minimum capital = minimum exposure × instrument risk / target risk, and start with twice the minimum. For any second coin or sleeve, require capital ≥ 2× its minimum before it trades real money | deposits / sizing | [the7circles Leveraged Trading review (via search summary)](https://the7circles.uk/?p=27861); [CMC Opto](https://www.cmcmarkets.com/en-gb/opto/trader-tales-robert-carvers-leveraged-trading) |
| books_systematic-R12 | Net all internal targets (core + sleeves) into one order per cycle. A "no self-crossing" rule bot blocks buying and selling BTC on the same day from different modules unless the net trade exceeds the buffer | architecture / execution | [Isichenko ch. 3](https://www.oreilly.com/library/view/quantitative-portfolio-management/9781119821328/c03.xhtml) |
| books_systematic-R13 | Skew-aware risk budgets: measure each module's return skew. Negative-skew sleeves (range harvest, mean reversion) get at most half the risk budget of the positive-skew trend core | risk / sizing | [Carver notes](https://threadreaderapp.com/thread/1234306875379683328.html); [qoppac skew (via search summary)](https://qoppac.blogspot.com/2022/06/) |
| books_systematic-R14 | For any vol-based sizing that is kept (sleeves, H3), use Carver's blended vol estimate (35-day EWMA mixed 30% with a 10-year average, floored) for stability, not a raw short window | risk / implementation | [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml) |
| books_systematic-R15 | Decay monitoring: track live-vs-backtest performance per module with pre-set demotion rules, expecting post-publication decay (McLean-Pontiff) and cycles (Lo). Do not abandon the trend core after a multi-year drought without a pre-set trigger (Hurst et al.: 2009-2012 drawdowns were not anomalous) | learning / governance | [McLean-Pontiff](https://ivey.uwo.ca/media/3775549/pontiff.pdf); [Lo 2012](https://dspace.mit.edu/bitstream/1721.1/75362/1/Lo_Adaptive%20Markets.pdf); [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing) |
| books_systematic-R16 | Research accounting on fixed capital (no compounding) when comparing strategies, as Carver's backtester does by default, so that risk stays stable and curves are comparable; report compounded results separately | research hygiene | [pysystemtrade backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md) |
| books_systematic-R17 | Keep separate price stops out of the core permanently (the canon's evidence and the bot's own [N] agree). If a sleeve uses stops, a rule bot forces the stop distance to scale with the same vol estimate as the position size | trading rules / rule enforcement | [qoppac 2018 (via search summary)](https://qoppac.blogspot.com/2018/07/vol-targeting-and-trend-following.html?m=0) |
| books_systematic-R18 | Before redesigning the 5-minute sleeves, read Carver's AFTS Part Four ("safer fast mean reversion"), which he says diversifies trend. Do not add new price-only minute rules without it, because that family has already failed here (292 rules) | research process | [qoppac 2023 (via search summary)](https://qoppac.blogspot.com/2023/02/fast-but-not-furious-do-fast-trading.html); [AFTS publisher page](https://www.panmacmillan.com/authors/robert-carver/advanced-futures-trading-strategies/9780857199683) |

## Verification addendum (2026-12-16)

Method: second pass on 2026-12-16, with WebSearch unavailable. Carver's blog (qoppac.blogspot.com) was reachable this time: 20 posts were read in full. Also read: pysystemtrade source and docs (raw GitHub, including `sysquant/estimators/vol.py`), Concretum PDFs and posts (www.concretumgroup.com), arXiv, PMC, and abstracts from api.openalex.org and ideas.repec.org. Still blocked: O'Reilly, Springer full text, SSRN downloads, CXO, AQR, epchan.blogspot, thinknewfound, garp, stat.berkeley and the7circles. Book page numbers stay unverified, and no quote below is taken from a book text. "Not found" means the primary text could not be opened.

| claim (as in the note) | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| pysystemtrade: `average_absolute_forecast: 10.0`, `forecast_cap: 20.0` | confirmed | Same values | https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml |
| Diversification multipliers: `dm_max: 2.5`, `ewma_span: 125` (forecast and instrument) | confirmed | Both blocks: `ewma_span: 125`, `dm_max: 2.5` | same file |
| Weights: `method: handcraft`; `shrinkage_SR: 0.9`, `shrinkage_corr: 0.5` | confirmed | Forecast-weight block: handcraft, 0.9 / 0.5; instrument block: handcraft, `shrinkage_corr: 0.50` | same file |
| `percentage_vol_target: 16.0` | confirmed | Same | same file |
| Vol: 35-day EWMA (`min_periods: 10`), `slow_vol_years: 10`, `proportion_of_slow_vol: 0.3`, floored at the 5% quantile | confirmed | yaml: `days: 35`, `min_periods: 10`, `slow_vol_years: 10`, `proportion_of_slow_vol: 0.3`. Code: floor = rolling 5% quantile (`floor_min_quant 0.05`) over 500 days, `floor_min_periods 100`. The code default for `slow_vol_years` is 20; the yaml overrides it to 10 | same file; https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysquant/estimators/vol.py |
| Buffer: `buffer_method: forecast`, `buffer_size: 0.10`, `buffer_trade_to_edge: True`; "more theoretically correct"; "further reduces transaction costs" | confirmed | Exact defaults and both quotes (backtesting.md, buffering section). The book's position method is listed as `buffer_method: position`, `buffer_trade_to_edge: False` | https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/docs/backtesting.md |
| `ceiling_cost_SR: 0.13` removes an instrument above 0.13 SR a year | **corrected** | Defaults are **off**: `ceiling_cost_SR: 9999` and `forecast_post_ceiling_cost_SR: 999`, with the comment "Set this to 0.13 to enforce the speed limit". backtesting.md shows 0.13 as an example ("Max cost to allow for assets, annual SR units") for *forecast-weight* estimation, i.e. removing expensive trading rules per instrument, not instruments from the portfolio | same two files |
| In-sample fitting "(never!)"; fixed capital is the default | confirmed | "`expanding` (recommended), `in sample` (never!) and `rolling`". "Most of pysystemtrade assumes that capital is *fixed*" | backtesting.md |
| "we are effectively measuring costs as a negative Sharpe Ratio"; small traders face fixed costs per trade | confirmed | Both in the post ("Smaller traders have linear trading costs") | https://qoppac.blogspot.com/2020/04/how-fast-should-we-trade.html |
| "One third of pre-cost SR" speed limit (could not be confirmed) | **confirmed (gap filled)** | "SPEED LIMIT: DO NOT SPEND MORE THAN ONE THIRD OF YOUR EXPECTED PRE-COST RETURNS ON COSTS"; "Max cost per year = Expected SR / 3". 2023 post: for one rule on one instrument that is "around 0.13 or 0.10 SR annual units ... depending on which of my books you are reading". In the Leveraged Trading example: max trades = (0.08 − holding cost) / trading cost, where 0.08 = 0.24 / 3 | same 2020 post; https://qoppac.blogspot.com/2023/02/fast-but-not-furious-do-fast-trading.html |
| Kelly: optimal vol target = expected SR; most use half-Kelly | confirmed | "Optimal risk target = Expected Sharpe Ratio ... A better rule of thumb is to use half the optimal risk target" (2020). 2022: "If your returns are Gaussian, then the optimal annualised standard deviation will (neatly!) be equal to the Sharpe Ratio", and Kelly fails for skewed strategies | https://qoppac.blogspot.com/2020/03/how-much-risk-should-we-take.html ; https://qoppac.blogspot.com/2022/06/vol-targeting-cagr-race.html |
| Sharpe expectations: at most SR 1.0 (p. 146); per instrument unlikely above 0.40 (p. 187) | partly confirmed (blog); page numbers not checked | Carver's expected-SR table (2020): "A retail trader using a simple mechanical system, with a single indicator and instrument: **0.24**"; "experienced retail trader ... diversified over at least 30 instruments ... and many indicators: **1.0**"; a new trader "might start assuming a SR of 0.24 (risk target 12%)". Bitcoin vol "more like ~100% a year" | 2020-03 post (above) |
| Worked example: backtest SR 1.0 marked down to 0.75, half-Kelly target about 37% | not found | Not in the fetched posts; the book is not accessible | — |
| Stops: dynamic stops "increase positive skew, but drastically reduce SR" (qoppac 2018 and 2022) | **corrected (quote and source); substance holds** | The quote was not found. The 2018 post is about *vol targeting*: removing it raised monthly skew from +1.08 to +2.46 and cut Sharpe from 0.92 to 0.569, "about a third of our Sharpe Ratio" (+0.45 to +0.64 and 0.78 to 0.52 without outliers). The 2022-06 post compares vol-targeted FV/BV with 1E1S (fixed size, trailing stop) and 1E1E. At a 30% vol target, CAGR is FV 36.0% vs 1E1S 25.7%; at natural leverage, 25.8% vs 11.3%. 1E1S has slightly better skew and the best left tail, but "with the exception of costs and skew, there is no reason you'd go for either 1E1S or 1E1E" | https://qoppac.blogspot.com/2018/07/vol-targeting-and-trend-following.html ; https://qoppac.blogspot.com/2022/06/vol-targeting-cagr-race.html |
| Leveraged Trading: Starter System, one instrument and one rule, needs about £1,100 | confirmed | "The Starter System in LT needs just £1,100 or $1,500"; Systematic Trading's systems need "at least £100,000". The first system is binary, discrete, and closes on a stop loss. The futures (1% cost, £40K) vs spread bets (11%, £2.6K) figures were not verified | https://qoppac.blogspot.com/2019/10/new-book-leveraged-trading.html |
| Mr Greedy: "significantly better than the rounded positions", "indistinguishable from the unrounded" | confirmed | Unrounded SR 1.17, rounded 1.06, optimised 1.19; optimised vs rounded t=3.7. June 2021 earlier attempt ("EPIC FAIL"): original above 1.0, rounded about 0.72, optimised 0.56 | https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html ; https://qoppac.blogspot.com/2021/06/optimising-portfolios-for-small.html |
| Fast mean reversion (AFTS Part 4) is "extremely diversifying" against trend | confirmed | Quote confirmed ("extremely diversifiying versus medium and slow speed trend following"). Same post: buffering cuts very fast turnover by about 17%, dynamic optimisation by about a third; "trading more fast momentum ... is a little dead in the water" | 2023-02 post (above) |
| Hurst-Ooi-Pedersen: 67 markets "since 1903"; 18.0% gross / 11.0% after fees; 8 of 10 crises | corrected / confirmed / not found | The JPM 2017 abstract says "since 1880" (1903 is the 2012 working-paper start). 8 of 10 largest 60/40 drawdowns confirmed. 18.0% / 11.0% and "67 markets" were not checked (AQR blocked) | https://doi.org/10.3905/jpm.2017.44.1.015 |
| Antonacci: Sharpe 0.62 to 1.06, MaxDD −30.4% to −9.6% (1973-2012) | not found | SSRN record exists (10.2139/ssrn.2244633) but no abstract was accessible; CXO is blocked | — |
| Aronson: 6,402 rules, none significant at 0.05 | not found | The book exists (Wiley 2006, doi 10.1002/9781118268315); the numbers were not checked | — |
| McLean-Pontiff: 97 predictors; 26% / 58% not verified; about 32% "lower bound" | confirmed (gap filled) | "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication ... We estimate a 32% (58%–26%) lower return from publication-informed trading". The OOS decline "is an upper bound estimate of data mining effects" | https://doi.org/10.1111/jofi.12365 |
| Bailey et al. PBO: hold-out unreliable; CSCV estimates PBO | confirmed | "Standard statistical techniques ... such as hold-out, tend to be unreliable and inaccurate"; CSCV "produces reasonable estimates of PBO" | https://doi.org/10.21314/jcf.2016.322 |
| Harvey-Liu "Backtesting": t-ratio, multiple-test haircut, nonlinear; 315 factors; flat 50% is "a serious mistake" | confirmed in part | Abstract: a framework for "the appropriate haircut for any given reported Sharpe ratio" and a profit hurdle. "315" and the 50% quote are not in the abstract. Companion paper (Harvey-Liu-Zhu, RFS 2016): a new factor needs "a t-statistic greater than 3.0"; "most claimed research findings in financial economics are likely false" | https://doi.org/10.3905/jpm.2015.42.1.013 ; https://doi.org/10.1093/rfs/hhv059 |
| Harvey et al. (2018) vol targeting: helps risk assets via the leverage effect; negligible for bonds, FX, commodities; cuts extreme returns everywhere; 60 assets from 1926 | confirmed; asset count not found | The abstract matches each point, including that left-tail events are "less severe" at high vol. "60 assets from 1926" is not in the abstract | https://doi.org/10.3905/jpm.2018.45.1.014 |
| Cederburg et al. (JFE 2020): 103 strategies; win in 53 of 103; real-time versions underperform; unstable spanning regressions | confirmed except "53" | "103 equity strategies"; volatility-managed portfolios "do not systematically outperform"; out-of-sample versions "generally earn lower certainty equivalent returns and Sharpe ratios"; cause: "structural instability in the underlying spanning regressions". "53 of 103" is not in the abstract | https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html |
| Wang-Yan (JBF 2021): downside-vol management holds up better in real time | not found | The OpenAlex record exists (doi 10.1016/j.jbankfin.2021.106198) with no abstract | — |
| BTC's volatility asymmetry is inverted (Takaishi 2021: negative γ in TGARCH), lately small | confirmed; source count corrected | "For the inverted volatility asymmetry observed in the Bitcoin market the γ parameter takes a negative value"; "recently, it has become small". arXiv 2102.07425 and PMC7850481 are the **same paper** (preprint and PLOS One version), not two sources | https://pmc.ncbi.nlm.nih.gov/articles/PMC7850481/ ; https://arxiv.org/abs/2102.07425 |
| arXiv 2404.04962: inverse effect | confirmed | 2020-2022 high-frequency panel: "positive market returns at the high-frequency level increase price volatility, contrary to what is expected", attributed mainly to 2022 | https://arxiv.org/abs/2404.04962 |
| Gârleanu-Pedersen: "aim in front of the target", "trade partially toward the current aim"; slower signals weigh more; commodity-futures test | confirmed | Exact abstract wording; "superior net returns relative to more naive benchmarks" | https://doi.org/10.1111/jofi.12080 |
| MacLean-Thorp-Ziemba: never bet more than Kelly | confirmed | "it never pays to bet more than the Kelly strategy as the risk increases and growth decreases ... When one bets exactly twice the Kelly bet, then the growth rate becomes zero plus the risk free rate"; above 2× growth is negative | https://doi.org/10.1002/9781119206095.ch4 |
| Lo / Neely et al.: FX technical profits "have declined but have probably not completely disappeared" | **corrected (nuance)** | Neely-Weller-Ulrich (JFQA 2009): profits "had disappeared by the early 1990s for filter and moving average rules". Only "less-studied rules also have declined but have probably not completely disappeared". So classic MA and filter rules died in FX | https://doi.org/10.1017/s0022109009090103 |
| Maier-Paape: drawdown-aware fractional trading as an alternative to optimal f | confirmed | The abstract matches | https://arxiv.org/abs/1612.02985 |
| Perold's implementation-shortfall definition, cited to arXiv 2003.04425 | **not found at the cited source** | arXiv 2003.04425 is an equilibrium order-book model; its abstract does not give the definition. The primary source is Perold (1988), JPM, doi 10.3905/jpm.1988.409150 (record found; text not opened) | https://arxiv.org/abs/2003.04425 |
| arXiv 2105.10306 cited for the fundamental-law critique | corrected (what it shows) | It derives a turnover-adjusted IR: turnover costs always lower IR, and managers "may improve ... IR by limiting/optimizing trade or portfolio turnover". It supports R10 and the buffering ideas, not the "IC and breadth are coupled" point | https://arxiv.org/abs/2105.10306 |
| Hoffstein (Newfound): timing luck "over 100 bp a year" in smart-beta indices | confirmed (secondary) | Zarattini-Pagani (2025) cite Hoffstein et al. (2020): RTL effects "frequently surpassing 100 basis points annualized" | https://www.concretumgroup.com/wp-content/uploads/2026/02/The-Tranching-Dilemma.pdf |
| Carver on skew-aware risk ("negative-skew strategies at half the risk") | partly supported | Not found verbatim. 2022-06: "negatively skewed strategies can't be run at such a high relative leverage before they get to the point of their maximum CAGR". 2019-02: trend-rule skew is *negative* on daily returns and positive only at longer measurement horizons | 2022-06 post; https://qoppac.blogspot.com/2019/02/skew-and-trend-following.html |
| Chan CPO numbers; Davey incubation; Bandy CAR25 and safe-f; Pardo WFE; Tharp SQN; Spitznagel; Masters' chapter text | not found | Hosts blocked (epchan, O'Reilly, Springer, IBKR, ValueWalk, Wiley); no new primary text | — |

Count: 37 rows. 25 confirmed (in full, in part or secondary), 6 corrected (`ceiling_cost_SR` default, stops quote and source, Hurst start year, Neely et al. nuance, arXiv 2105.10306 content, Takaishi source count), 6 not found or not at the cited source.

### Corrections that change hypotheses or recommendations
- **books_systematic-H1 (Kelly / half-Kelly leverage): the margin branch should be retired.** Carver's own planning numbers are SR 0.24 for one rule on one instrument and SR 1.0 for 30+ instruments with many rules. Under any conservative prior, half-Kelly lands below 1.0. Arithmetic on figures already reported in the repo, labelled as arithmetic and not a test: Gaussian Kelly f* = SR / σ_strategy, with V7ns σ ≈ 54% (internal note) and SR 1.28 unhaircut.
  - Unhaircut SR 1.28: f* ≈ 2.4, half ≈ 1.2.
  - H1's own 25% haircut (SR 0.96): half ≈ 0.9.
  - Carver's 1.0 cap: half ≈ 0.93.
  - Carver's 0.24: half ≈ 0.22.

  So the "1.25x via margin" path triggers only if the unhaircut in-sample Sharpe is trusted, which R2 forbids. MacLean-Thorp-Ziemba adds that overbetting is the asymmetric danger: 2× Kelly means zero growth. See H1V.
- **books_systematic-R9 and H6:** the 0.13 ceiling is Carver's recommendation, not a pysystemtrade default (default off). The general rule is cost ≤ expected pre-cost SR / 3. "Expected SR" should be a planning SR (Carver's 0.24 for a single-rule, single-instrument sleeve, which gives a budget of 0.08 SR a year), not the sleeve's backtest SR. See H6V.
- **books_systematic-R13 (skew budgets):** measure each module's skew at monthly and annual horizons, not daily. Carver shows trend-rule P&L has *negative* daily skew even though trend is positively skewed at longer horizons. A daily-skew rule would wrongly classify the trend core as a negative-skew sleeve.
- **books_systematic-H4 (meta-labeling for size): prior lowered toward [N].** A pre-registered open study on BTC trend found logistic meta-labeling sizing cut OOS Sharpe from 1.005 to 0.669, ranked events worse than the base rate (AUC 0.475 vs 0.545), and lowered drawdown (-18.5%) only by cutting average exposure to 12.9%. Single source [P], but it is the out-of-sample evidence the note said was missing. See H4V.
- **books_systematic-H7 (unit pyramiding): expectation corrected.** Concretum's 40-futures test since 1980: volatility parity with pyramiding (adding at every 2× initial-risk move) raised IRR from 11.46% (vol targeting) to 20%, but more than doubled vol, lowered Sharpe, and deepened MDD from 25.65% to 48.69% (monthly skew 3.74). Pyramiding on top of a full position is a leverage-up-into-trends tool, not a drawdown tool. H7 as written starts at 1/4 size, so it mainly *reduces* early-trade exposure. Its pass rule (MaxDD ≥5 points better at CAGR ≥ V7ns − 1) is unlikely to be met on both counts; keep it last in the family.
- **books_systematic-H9 (tranching): cost-aware evidence added.** Zarattini-Pagani (2025, US equity momentum, 1991-2024): the gap between best and worst rebalance schedules reached almost 350 bp a year in CAGR. Tranching "does not materially affect the mean CAGR" and reduces timing luck, but for smaller investors "the additional trading costs often outweigh the benefits". At 85 USD with a 0.00026 BTC minimum, part (b) is infeasible. See H9V.
- **The Lo / adaptive-markets inference needs a nuance:** in FX, classic MA and filter rules' profits disappeared by the early 1990s (Neely et al.). That is a stronger decay than "shrink but persist" and supports R15's decay monitoring.

### Gaps filled
- **Carver's "one third of pre-cost SR" speed limit:** found and quoted (above).
- **Independent OOS evidence on meta-labeling:** one pre-registered public study, negative (above) — https://raw.githubusercontent.com/creditcomebackclub/crypto-trend-research/main/README.md
- **Kelly overbetting (Samuelson debate gap, partly):** the MacLean-Thorp-Ziemba chapter abstract gives the key quantitative property (2× Kelly → zero growth). Samuelson's own critique was still not sourced.
- **Carver on how far to trust BTC history and costs:** 2017-12: spot BTC was uneconomic for him at a 50 USD transaction cost (minimum economic size then about 15,000 USD). 2021-05: he added CME micro BTC futures (cost 0.0018 SR units per trade). 2024-01: BTC's mean, skew and vol have fallen as it grew.
- **Carver on decay (adds to R15):** 2025-10: trend-following returns "since 2010 ... roughly halved" (AFTS strategy 9). The two fastest crossovers degenerated most since about 1990. The decay is a general environment effect, not instrument age or cohort, so "instrument diversification really is our best chance". 2026-01: slower momentum SR rises about 0.7-0.9 units per unit of an asset's long-only drift SR in good trend converters.
- **Still not found:** Bandy's safe-f and CAR25 formulas, Pardo's WFE thresholds, the rules of AFTS strategy 27, independent evaluation of Chan's CPO, post-publication records of the Turtle rules and GEM, Antonacci's paper text, Aronson's numbers, and the Wang-Yan abstract.

### New or changed hypotheses

| id | idea | source(s) | evidence grade | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| books_systematic-H1V | Replaces H1. A Kelly diagnostic with the Sharpe prior pre-registered: compute g(f) and f* for V7ns under three SR priors written into the PREREG: (i) Carver's planning SR 0.24 (one rule, one instrument); (ii) the Harvey-Liu trial-adjusted SR using the trial ledger count; (iii) the backtest SR with a 25% haircut. The margin (f > 1) branch is **dropped** unless half-Kelly exceeds 1.0 under prior (ii) *and* (iii); arithmetic on reported figures suggests it will not. The cap branch (f < 1) is kept | Carver 2020-03 (expected SR table; optimal risk = SR; half-Kelly); Carver 2022-06 (Kelly fails for skewed returns); MacLean-Thorp-Ziemba (2× Kelly → zero growth); Harvey-Liu; Harvey-Liu-Zhu (t > 3) | P | none for the diagnostic; the margin branch would need CEX.IO margin and owner approval, but is expected not to trigger | yes | Bitstamp daily 2014-2025, V7ns frozen logic; g(f) by block bootstrap at f ∈ {0.25, 0.5, 0.75, 1.0}; report f* and half-f* per prior, with CIs. Pass for a cap: the charter risk rule (MaxDD and CVaR better at CAGR ≥ V7ns − 1) at the half-Kelly cap under prior (ii). Owner report: the f range across priors, as the honest answer to "how much should we bet" |
| books_systematic-H4V | Replaces H4: meta-labeling for size. Run only if the family has room after cheaper tests, with an explicit kill rule taken from the external null. Prior lowered: the one public pre-registered OOS test on BTC trend found AUC 0.475 (below the 0.545 base rate) and Sharpe 1.005 → 0.669 | crypto-trend-research README (pre-registered, OOS to 2026-09-30); López de Prado AFML ch. 3 and 10 | N-leaning (P, single source) | none | yes | As H4 (purged CPCV, at most 3 features, event count declared). Added kill rule: stop and record [N] if the out-of-fold AUC CI includes the base rate. Pass additionally requires that any MaxDD gain is not explained by lower average exposure (compare with V7ns scaled to the same average exposure) |
| books_systematic-H6V | Replaces H6's thresholds. Cost speed limit for the 5-minute sleeves using Carver's primary rule: annual cost ≤ expected pre-cost SR / 3, with expected SR set by a planning prior (0.24 for a single-rule, single-instrument sleeve, so a budget of 0.08 SR a year), and an absolute ceiling of 0.13 SR a year per rule and instrument | Carver 2020-04 (speed limit = SR / 3); Carver 2023-02 (0.13 or 0.10 per rule and instrument); pysystemtrade defaults (ceiling off by default, recommended 0.13) | P | none | yes | As H6 (cost SR = turnover × (half-spread + fee) / σ, CEX.IO bid/ask from alt_day, fees 0% and 0.25%). A sleeve is kept only if its cost is ≤ min(0.08, backtest pre-cost SR / 3) SR a year and its net SR CI is above 0. Report both thresholds, so the result does not depend on one book's number |
| books_systematic-H9V | Replaces H9(b). Tranching is tested only where it can pay. Part (a), the timing-luck dispersion across 24 decision hours, stays a diagnostic. Part (b), the tranched core, is run only at 1,000 USD (and 250 USD as a feasibility report), with explicit per-trade costs (spread and minimum-order rounding), because cost-aware evidence says tranching's net benefit is confined to large accounts | Zarattini-Pagani 2025 ("The Tranching Dilemma"); Hoffstein et al. 2020 (via that paper) | P | deposits (≥1,000 USD for part b) | yes | Bitstamp 1- or 5-minute bars 2014-2025; 4 tranches 6 hours apart; real 0.00026 BTC rounding; spread from alt_day. Metrics: cross-hour SD of CAGR and MaxDD; tranched vs median single-hour CAGR, MaxDD and CVaR, net of the extra trades. Pass (b): dispersion −50% at CAGR ≥ median single-hour − 0.5 point *after* costs; otherwise record "timing luck accepted" (the paper's retail conclusion) |
| books_systematic-H12V | New diagnostic: skew of every module measured at the horizon that matches its speed (daily, weekly, monthly and annual returns, with bootstrap CIs), before any skew-based risk budget (R13) is applied | Carver 2019-02 ("Skew and Trend following": negative daily skew, positive only at longer horizons, slower rules need annual windows); Carver 2018-07 (skew estimates driven by outliers; bootstrap them) | P | none | yes | Bitstamp daily and the sleeves' 5-minute logs 2014-2025. Output per module: skew at 4 horizons with 90% bootstrap CIs and the outlier-trimmed skew. Diagnostic only. R13's half-risk rule applies only to modules whose monthly *and* annual skew CIs are entirely below 0 |

