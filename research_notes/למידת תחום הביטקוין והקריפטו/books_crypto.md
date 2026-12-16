# The canon of bitcoin and crypto books, handbooks and long-form essays: what a trading bot should learn from them

Scope and method (2026-12-16). One domain of the "learn the whole field" sweep (charter: `00_charter.md`). It does not redo the on-chain, macro, halving and venue evidence already collected in `research_notes/נתונים ומקורות לבוט ביטקוין/` (on-chain, macro/sentiment/calendar), `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` (counterparty risk), and the sibling notes `seasonality_calendar.md` (halving clock) and `instruments_venues.md` (venue health). It maps each canonical work to the parts that matter to a BTC bot, and links each claim to the best evidence the repo already holds.

**Access problem. Read this before using the notes.** The shared WebSearch budget for this turn ran out after one search (on Moore and Christin). WebFetch then failed on `www.lynalden.com`, `medium.com` and `jszurdi.github.io`, which this session's network does not allow. So no book page, author blog or annual report was fetched this session. The notes therefore rest on four kinds of source, each tagged:
- **[S]**: found in this session's one web search (the result snippets only).
- **[PN: file]**: a source cited, with its URL, in an earlier repo notes file. Earlier researchers read it; I did not re-fetch it. The URL is the original source.
- **[L]**: my own descriptive computation on public market data. Bitstamp daily closes come from `BTC_Bot_Live/data/hist/btc.sqlite` (opened read-only); Coin Metrics columns come from `frozen/cm_btc.csv`. This is descriptive history (peaks, troughs, column coverage), not a test of any hypothesis.
- **[bg]**: a bibliographic fact, a canonical URL or an author's stated thesis from background knowledge. None was verified this session. These items stay in the canon map or in Gaps and never carry a number used for a decision.

Evidence grades follow the charter: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** lore with no evidence.

## Q1. Which works form the canon, and what does each give a trading bot?

### Takeaway
The canon splits into five families, and only one of them is directly testable:
1. **Mechanism texts** (whitepaper, Mastering Bitcoin, the Princeton textbook) are reliable on how Bitcoin works, but say nothing about timing.
2. **Monetary narratives** (The Bitcoin Standard, Broken Money, Layered Money, The Bullish Case, Arthur Hayes' essays) are long-horizon theses, not timing tools.
3. **On-chain and valuation handbooks** (MVRV, realized cap, HODL waves, Cointime, Glassnode/CryptoQuant/Checkonchain guides) are the only directly testable family. Their published evidence is mostly in-sample over 3-4 cycles.
4. **History and critical books** (Digital Gold, The Blocksize War, The Cryptopians, Number Go Up, Going Infinite) teach one main trading lesson: the largest losses in crypto came from counterparty, credit and governance events, not from price signals.
5. **Annual institutional outlooks** (ARK Big Ideas, Fidelity Digital Assets, Galaxy Research) are forecasts to grade, not evidence.

I found no evidence-based crypto *trading* book, i.e. one with out-of-sample, after-cost results. This is a gap, not a finding about a specific book.

### Cited Findings

**Canon map.** The bibliographic facts and URLs below are [bg] unless tagged otherwise.

| Family | Work (author, year) | What it offers a BTC bot | Evidence status for trading | Free or primary access [bg] |
|---|---|---|---|---|
| Mechanism | Nakamoto, *Bitcoin: A Peer-to-Peer Electronic Cash System* (2008) | Issuance schedule (halvings every 210,000 blocks), confirmation and finality model | Mechanism, not a forecast | bitcoin.org/bitcoin.pdf |
| Mechanism | Antonopoulos (3rd ed. with Harding, 2023), *Mastering Bitcoin* | Fee market, mempool, UTXOs, confirmations: settlement latency and cost for deposits and withdrawals | Mechanism | github.com/bitcoinbook/bitcoinbook (open licence) |
| Mechanism | Narayanan, Bonneau, Felten, Miller, Goldfeder, *Bitcoin and Cryptocurrency Technologies* (Princeton UP, 2016) | Mining incentives and attacks (51%, selfish mining), exchanges as custodial "banks" with no deposit insurance, the economics of altcoins | Mechanism plus history | bitcoinbook.cs.princeton.edu (free draft) |
| Mechanism | Song, *Programming Bitcoin* (2019); Pritzker, *Inventing Bitcoin* (2019) | Primers | None | Publisher pages |
| Monetary narrative | Ammous, *The Bitcoin Standard* (Wiley, 2018) | Hard-money and stock-to-flow scarcity thesis | Long-horizon thesis; its scarcity-to-price link is the S2F family, rejected out of sample (Q3) | Publisher preview only |
| Monetary narrative | Alden, *Broken Money* (2023), plus her liquidity essays | Money history, settlement layers; BTC as a global-liquidity asset | Liquidity link is mostly contemporaneous and rests on in-sample lag selection (Q3) | lynalden.com (blocked here) |
| Monetary narrative | Bhatia, *Layered Money* (2021); Boyapati, *The Bullish Case for Bitcoin* (essay 2018, book 2021) | Adoption and store-of-value thesis | No timing content | Author sites |
| Monetary and market essays | Arthur Hayes' essays (BitMEX blog, then Substack/Medium) | USD liquidity (Fed balance sheet − TGA − RRP), perpetual-swap funding mechanics, leverage cycles | Net-liquidity link: commentary only, no quantified coefficient [PN: macro] | cryptohayes Substack/Medium (blocked here) |
| Valuation and on-chain | Mahmudov and Puell (2018), MVRV; Coin Metrics (2018), realized cap; Puell (2019), Puell multiple; Bansal / Unchained (2018), HODL waves; Shirakashi (2019), SOPR; PlanB (2019), stock-to-flow; Burger (2019), power-law corridor | The vocabulary of every on-chain handbook | MVRV-Z: in-sample over 3 cycles; SOPR, Puell, NVT: no out-of-sample tests; S2F: rejected (Q2, Q3) | Medium posts (blocked here) |
| Valuation and on-chain | ARK and Glassnode, *Cointime Economics* (2023) | Liveliness and vaultedness, "true market mean", active investor price | No independent test found (gap) | ark-invest.com, glassnode.com |
| Handbooks | Glassnode Academy and *Week On-chain*; CryptoQuant user guide; Checkonchain (James Check); Coin Metrics on-chain indicators primer | Metric definitions, cohort (STH/LTH) framing, cycle charts | Charts are drawn on revised, non-point-in-time history (Q2) | Vendor sites. The CryptoQuant guide and Coin Metrics primer are cited in [PN: on-chain] |
| Portfolio / valuation | Burniske and Tatar, *Cryptoassets* (McGraw-Hill, 2017) | Equation-of-exchange valuation of tokens, NVT ratio, Gartner hype-cycle framing, small allocation with rebalancing | NVT loses accuracy out of sample [PN: on-chain]; allocation results are in-sample | Burniske's Medium (blocked here) |
| History | Popper, *Digital Gold* (2015); Champagne, *The Book of Satoshi* (2014); Bier, *The Blocksize War* (2021); Shin, *The Cryptopians* (2022) | Mt. Gox, exchange failures, the 2017 fork war, Satoshi-era dormant coins | Event history; the base rates come from papers (Q2) | Publisher previews |
| Critical | Faux, *Number Go Up* (2023); Lewis, *Going Infinite* (2023); Gerard, *Attack of the 50 Foot Blockchain* (2017) | Tether, FTX/Alameda, wash trading, fraud | Backed by the academic findings below (wash trading, Tether timing) | Publisher previews |
| Annual research | ARK *Big Ideas* (annual); Fidelity Digital Assets research and annual outlooks; Galaxy Research annual predictions; K33; Kaiko; Coinbase Institutional | Price targets, adoption metrics, market-structure data | Targets are forecasts with no published calibration record (gap). Market-structure data (Kaiko, Coinbase) is useful [PN: macro] | Vendor sites |

**Academic long-form works that the books lean on** (these carry the evidence):
- Moore and Christin, "Beware the Middleman: Empirical Analysis of Bitcoin-Exchange Risk" (Financial Cryptography 2013) [S]:
  - 40 exchanges were studied, and 18 had closed: a 45% failure rate, with a median lifetime of 381 days.
  - Per the slides, 45% of the closed exchanges did not reimburse customers, and 9 exchanges had been breached (5 of those closed).
  - Method: survival analysis with a Cox proportional-hazards model. The hypotheses were that higher volume lengthens an exchange's life and that a breach shortens it.
  - Sources: [paper PDF](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13.pdf); [slides](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13-slides.pdf). The figures come from the search summary of the slides and press coverage.
- Moore, Christin and Szurdi, "Revisiting the Risks of Bitcoin Currency Exchange Closure" (ACM TOIT, 2018), updates the survival analysis [S]. I could not read it: its host is blocked. — [dblp record](https://dblp.uni-trier.de/rec/journals/toit/MooreCS18.html)
- Later survival models (Fantazzini and Calabrese 2021; a 2025 working paper) find that an exchange's survival depends on its age, daily trading volume and cybersecurity scores [PN: risk_sizing_growth]. — [JRFM 2021](https://mdpi.com/1911-8074/14/11/516)
- Liu and Tsyvinski, "Risks and Returns of Cryptocurrency" (RFS 2021): crypto returns are exposed to network (adoption) factors but not to production (mining-cost) factors [PN: on-chain]. — [RFS](https://academic.oup.com/rfs/article-abstract/34/6/2689/5912024)
- Cong, Li, Tang and Yang, "Crypto Wash Trading" (Management Science 2023): wash trades averaged over 70% of reported volume on unregulated exchanges [PN: market_making, testing_methodology]. — [Management Science](https://pubsonline.informs.org/doi/10.1287/mnsc.2021.02709); [NBER w30783](https://nber.org/papers/w30783)
- Griffin and Shams, "Is Bitcoin Really Untethered?" (JF 2020): Tether purchases were timed after downturns and followed by price rises in 2017-2018. Wei (2018) finds no effect of Tether grants on returns, only on volume [PN: on-chain]. — [survey summary, arXiv 2507.13883](https://arxiv.org/html/2507.13883); [Wei 2018](https://www.sciencedirect.com/science/article/abs/pii/S0165176518302556)

### Inferences
- For a bot, the books are useful in three ways. They supply **mechanisms**: issuance, fees and custody explain where risk and cost come from. They supply **risk lessons**: counterparty, credit, governance and supply-overhang events. And they supply a **vocabulary of on-chain metrics** whose evidence has already been graded in the repo. They are not a source of new direction signals. That fits the charter's finding that no direction source has survived.
- The critical and history books are more useful to this bot than the bullish monetary books. A bot that already runs a trend core gains little from "BTC goes up long-term". It gains real protection from rules about venue failure and stablecoin and credit stress.

### Gaps
- No book page, author blog or annual report could be fetched (search budget exhausted, hosts blocked). Every author thesis in the table is [bg]. A follow-up pass with network access should check each row against the author's own text, especially Alden's liquidity statistics, Hayes' liquidity formula, ARK's and Galaxy's price targets, and the Cointime paper.
- I found no crypto trading book with out-of-sample, after-cost evidence. I could not search for one this session.
- No published critique of *The Bitcoin Standard* by an economist could be retrieved this session. Its central scarcity-to-price claim is covered through the S2F evidence (Q3).

## Q2. Insights on market structure, cycles, holder behaviour, miners, halving and supply that matter to trading decisions

### Takeaway
- **Cycles:** the four-year pattern is real as description. Tops came 525-546 days after the last three halvings. But each cycle has been smaller than the last. Trough-to-peak multiples were 505x, 112x, 21x and 7.9x, and bear drawdowns were −85%, −83%, −77% and −65.5% (the current bear, which may not be over).
- **Holder behaviour:** on-chain holder metrics mostly follow price.
- **Miners:** mining-cost factors do not price returns.
- **Halving:** the event itself has no robust, tradable effect.
- **Supply metrics:** they changed meaning after ETF custody.
- **Market structure:** wash trading, US-hours liquidity, volatility about 3x the Nasdaq-100, and a 45%-closure base rate for early exchanges are the facts that matter most for execution and risk.

### Cited Findings

**Cycle history, descriptive.** Bitstamp daily closes, halving dates 2012-11-28, 2016-07-09, 2020-05-11 and 2024-04-20 [L]:

| Cycle | Top (close) | Days after halving | Trough within 500 days of top | Drawdown | Days top→trough | Prior trough→top multiple |
|---|---|---|---|---|---|---|
| 1 | 2013-12-04, 1,132 | 371 | 2015-01-14, 171 | −84.9% | 406 | 505x (from 2.24 on 2011-10-20) |
| 2 | 2017-12-16, 19,188 | 525 | 2018-12-15, 3,180 | −83.4% | 364 | 112x |
| 3 | 2021-11-08, 67,559 | 546 | 2022-11-21, 15,766 | −76.7% | 378 | 21x |
| 4 | 2025-10-06, 124,728 | 534 | 2026-12-05, 43,025 (so far) | −65.5% (so far) | 425+ | 7.9x |

- Peak-to-peak growth fell from 17x to 3.5x to 1.85x. Year-end closes: 2024 93,381; 2025 87,496 (−6.3%, the first negative post-halving year); last close in the data 47,438 on 2026-12-09. [L]
- Note: the −65.5% cycle-4 drawdown equals the charter's V7ns maximum drawdown (−65.5%) by coincidence. They are different quantities.
- The independent count of halving-to-top days (525, 546, 534) matches the table [PN: seasonality_calendar]:
  - None of 2,000 random four-year clocks matched the 21-day spread of the last three tops.
  - The paper was posted after the 2025 top, so the third top was not a forward prediction.
  - Sources: [IDEAS, arXiv 2607.26188](https://ideas.repec.org/p/arx/papers/2607.26188.html); [Quantpedia](https://quantpedia.com/bitcoin-runs-on-a-clock-why-every-price-indicator-dies-and-the-halving-clock-doesnt/)
- The halving event itself:
  - The cycle-4 [−30, +90]-day cumulative abnormal return is −41.5% (t = −1.86), against +172.2% in cycle 3. [PN: seasonality_calendar] — [SSRN 6589402](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6589402)
  - A synthetic-control student paper finds a positive 2024 effect about 3 months later, and no significant 2020 effect. [PN: on-chain] — [arXiv 2511.05512](https://arxiv.org/abs/2511.05512)
  - Cycle returns shrank, and three halvings are "far too small a sample". — [Blockworks](https://blockworks.co/news/bitcoin-halving-cycle-returns)

**Holder behaviour (the on-chain handbooks' core subject):**
- Granger tests between price and on-chain metrics at 7- to 60-day lags [PN: on-chain] — [arXiv 2605.21316](https://arxiv.org/pdf/2605.21316):
  - All 20 price→metric tests reject "no causality" at p < 10^-3.
  - Metric→price tests reject only for some lag and metric pairs.
  - In plain terms, holder activity mostly *follows* price.
- MVRV-Z, NUPL and CVDD rules over three cycles (2013-2025) [PN: on-chain] — [RePEc](https://ideas.repec.org/a/eee/riibaf/v89y2026ics0275531926002138.html):
  - MVRV-Z earned a Sharpe of 1.28 against 0.45 for buy-and-hold.
  - The exit thresholds "are not fully objective", so the result is in-sample. [P]
- In SHAP attribution, higher MVRV and higher active addresses go with *higher* expected short-horizon returns. That is a momentum reading, the opposite sign to the handbooks' "overvalued" reading. [PN: on-chain] — [Pacific-Basin Finance Journal 2025](https://www.sciencedirect.com/science/article/abs/pii/S0927538X25003701)
- SOPR is descriptive: it shows whether holders sell at a profit or a loss, and I found no tested predictive result. [PN: on-chain] — [Coin Metrics primer](https://f.hubspotusercontent00.net/hubfs/5264302/The%20Coin%20Metrics%20Bitcoin%20On-Chain%20Indicators%20Primer.pdf)
- Coin Metrics names reduced out-of-sample accuracy as the main criticism of NVT-type ratios. [PN: on-chain] — [Coin Metrics SOTN #40](https://coinmetrics.substack.com/p/coin-metrics-state-of-the-network-c37)
- Point-in-time problem [PN: on-chain]:
  - Glassnode says its entity-adjusted metrics are revised. It also shows that a backtest on revised data overstates results: its own exchange-balance crossover "performed reasonably well, although at times buy-and-hold outperformed it".
  - Reported exchange balances are "lower bounds of the true balance".
  - Sources: [Glassnode, Your Backtest Is Lying](https://research.glassnode.com/why-use-point-in-time-data/); [Glassnode PIT docs](https://docs.glassnode.com/data/point-in-time-metrics); [Glassnode transparency notice](https://docs.glassnode.com/further-information/exchange-data-transparency-notice)
- **The bot's own test** (record in `BTC_Bot_Live/app/tools.py`, row 12, 2022 to 2026-05):
  - A learned on-chain model returned 1.98x against 3.94x for V7.
  - Classic MVRV returned 3.42x (drawdown 49.7%).
  - Hash ribbons as a V7 filter returned 3.13x.
  - The best variant (O1b: V7 at half exposure when the model is negative) failed the robustness check: a bootstrap probability of 0.66 of beating V7, against 0.9 required. **[N]**

**Miners and supply:**
- Mining-cost factors do not price crypto returns; network-adoption factors do. [PN: on-chain] — [RFS](https://academic.oup.com/rfs/article-abstract/34/6/2689/5912024)
- Hash ribbons: the creator's own counts are about 14 buy signals since 2013, about 64% profitable. These are not independent. [PN: on-chain] — [TradingView, Capriole](https://www.tradingview.com/script/kT7jIvqv-Hash-Ribbons/)
- The Molnar paper reports that MVRV < 1 and Puell < 0.5 marked the 2015, 2018 and 2022 bottoms within 4 weeks. That is three events, identified after the fact. [PN: seasonality_calendar] — [IDEAS](https://ideas.repec.org/p/arx/papers/2607.26188.html)
- Record-low exchange supplies "don't pack the same bullish punch anymore", because coins moved into ETF custody and on-chain uses. [PN: on-chain] — [CoinDesk, July 2026](https://www.coindesk.com/markets/2026/07/09/bitcoin-s-dwindling-exchange-reserves-don-t-pack-the-same-bullish-punch-anymore)
- Coverage of the frozen Coin Metrics file [L]:
  - Realized cap can be derived (CapMrktCurUSD ÷ CapMVRVCur), and so can the Puell multiple (IssTotUSD) and fees (FeeTotNtv). All are available from 2010-07 (fees from 2009) to 2026-05-23.
  - After that date every column is blank. The last row, 2026-05-24, holds only reference rates.

**Market structure and counterparty:**
- Exchange closure base rate: 45% of early exchanges, median lifetime 381 days. [S] — [Moore and Christin slides](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13-slides.pdf)
- 2025 hacks: more than $3.4B stolen. The Bybit hack (about $1.4-1.5B) was about 44% of that, and private-key compromise caused 88% of Q1 2025 losses at centralized services. [PN: risk_sizing_growth] — [The Block, Chainalysis](https://www.theblock.co/post/382477/crypto-hack-2025-chainalysis)
- Proof of reserves without liabilities does not prove solvency. As of late 2026, "exchanges still prove assets without proving solvency". [PN: risk_sizing_growth] — [CryptoSlate](https://cryptoslate.com/four-years-after-ftx-crypto-exchanges-still-prove-assets-without-proving-solvency/)
- Recoveries after the 2022 failures: Voyager's initial recovery was 35.72% of claims. [PN: risk_sizing_growth] — [Blockworks](https://blockworks.co/news/voyager-liquidation-procedures)
- One aggregator found no proof of reserves on CEX.IO's site and 0 recorded hacks. [PN: risk_sizing_growth] — [crypto-economy](https://crypto-economy.com/exchanges/cex-io/)
- The FDIC told CEX.IO in 2023 that its FDIC-insurance statements "appeared to be false and misleading". [PN: risk_sizing_growth] — [FDIC letter](https://www.fdic.gov/resources/regulations/laws/section-18a4-of-fdi-act/letters/2023-02-15-lutskeyvch-et-al.pdf)
- An event study of 44 exchange breaches (2017-2025) reportedly finds a negative effect on Tether's USD peg and no effect on BTC's price. The attribution between two candidate papers is unverified. [PN: macro] — [Moore et al. PDF](https://tylermoore.utulsa.edu/jfr26.pdf)
- BTC volatility is about 3x the Nasdaq-100's and has fallen as the market matured. [PN: macro, data-sources report] — [Kaiko](https://research.kaiko.com/insights/bitcoin-volatility-dwindles-as-crypto-assets-mature)
- Since the ETFs, US-hours volume is nearly 3x other hours. [PN: macro] — [Coinbase Institutional](https://www.coinbase.com/institutional/research-insights/research/market-intelligence/trading-activity-from-a-us-lens)
- Volatility forecasting (the one area where on-chain data adds something) [PN: on-chain]:
  - Exchange net inflows negatively predict BTC volatility. — [arXiv 2411.06327](https://arxiv.org/pdf/2411.06327)
  - Transaction counts lower volatility-forecast error at every horizon tested. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167637721001000)
  - Whale alerts precede a 24-hour volatility surge. — [Philadelphia Fed WP 26-42](https://www.philadelphiafed.org/-/media/frbp/assets/working-papers/2026/wp26-42.pdf)

### Inferences
- **Diminishing cycles are the most robust descriptive pattern in the canon's subject matter.** Even so, n = 4. For the bot, this belongs in *risk communication and calibration*: planning drawdowns for hold should not assume −80% or worse by default. It does not belong in signals.
- **On-chain cohort metrics** (STH/LTH cost basis, SOPR, HODL waves) are mostly transforms of the price path plus coin age. Since they follow price, a trend core already holds most of their information. That is consistent with the bot's own failed on-chain test. The one materially different on-chain *use* is risk and volatility forecasting, where the literature has positive, if modest, results.
- **Miner metrics** (Puell, hash ribbons, hashprice) are lagging, logistics-contaminated versions of price. Mining bans and grid curtailments cause hash-rate drops unrelated to distress (per the on-chain notes). They are not worth more historical direction tests.
- **The main hidden risk the canon exposes is the venue.** Mt. Gox, QuadrigaCX, FTX and Celsius-style failures are the events where the bot's whole account, not one trade, is at stake. For an ~85 USD account the expected loss is small in dollars but total in percent.

### Gaps
- The cycle-4 trough is not final: the data ends 2026-12-09, four days after the low.
- I found no independent test of STH/LTH cost-basis bands, Cointime's true market mean, HODL-wave inflections, or realized-cap growth as predictors (search budget exhausted). The handbooks present them only as charts.
- I could not verify reported Satoshi-era dormant supply estimates (Lerner's "Patoshi" analysis, about 1 million BTC [bg]), the Mt. Gox and government distribution timelines, or how often old coins revive. All are relevant to supply-overhang risk.

## Q3. Which canonical narratives does the evidence contradict?

### Takeaway
- **Contradicted:**
  - **Stock-to-flow** [N]: in-sample only, circular, and its cycle-to-cycle prediction missed badly.
  - **"Halving guarantees a rally"** [N/?]: the 2025 return was negative, the cycle-4 abnormal return was negative, and n = 4.
  - **"Exchange outflows are bullish"**: it decayed after ETF custody.
  - **Hash ribbons as a timing filter** [N in the bot's own test].
- **Not contradicted, but unproven:**
  - The global-M2 lead [P, in-sample lag search].
  - MVRV cycle thresholds [P, in-sample].
  - The four-year clock: descriptive only.
- **"The four-year cycle is dead because of ETFs"** was itself contradicted by 2025-2026. The top came at 534 days, with a −65.5% bear so far. That does not make the cycle forecastable.

### Cited Findings
- **Stock-to-flow (PlanB, 2019; cited by *The Bitcoin Standard*'s scarcity thesis):**
  - Shelton (2024): S2F and Metcalfe's Law "help to explain Bitcoin's returns in-sample but have limited to no ability to predict Bitcoin's returns out-of-sample". None of 15 variables beat a naive forecast out of sample. [PN: on-chain] **[N]** — [JRFM/MDPI](https://www.mdpi.com/1911-8074/17/10/443)
  - Circularity: the model regresses market cap (price × supply) on supply ÷ flow, in effect regressing stock on itself. — [WORDS review](https://bitcoinwords.github.io/reviewing-modelling-bitcoins-value-with-scarcity)
  - The early cointegration finding was later disputed. — [Nasdaq/Bitcoin Magazine](https://www.nasdaq.com/articles/whats-up-with-s2f-a-look-at-the-popular-bitcoin-model)
  - Butryn and Lupa report an insignificant out-of-sample cointegration test (p = 0.285) and a large miss in January 2022. This comes via a Substack summary. — [Korok Ray Substack](https://principlesofbtc.substack.com/p/scarcity-is-not-a-forecast)
  - Size of the miss:
    - S2F as published fits market value ∝ SF^~3.3 [bg, exponent not verified this session]. Each halving doubles SF, so the model implies roughly a 10x price rise per cycle.
    - Realized peak-to-peak rises were 17x, 3.5x and 1.85x, and trough-to-peak multiples fell from 112x to 21x to 7.9x [L].
    - So the model's per-cycle multiplier has overstated the last two cycles by a factor of about 3 to 5.
- **"The halving guarantees a rally":**
  - 2025 closed −6.3% [L], the first negative post-halving year. — [CCN](https://www.ccn.com/news/crypto/bitcoin-yearly-return-post-halving-negative-first-time-4-year-cycle/)
  - The cycle-4 abnormal return was −41.5%. — [SSRN 6589402](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6589402)
  - A practitioner analysis found no outperformance in the 6 months before or after halvings. — [CryptoSlate](https://cryptoslate.com/the-myth-of-cryptocurrency-halving-events-a-deeper-analysis/)
- **The four-year clock:** it fits three tops to within 21 days, but it was identified after the fact (the paper was posted after the 2025 top). It is a candidate for a forward prediction only (already registered as seasonality_calendar-H11). — [Quantpedia](https://quantpedia.com/bitcoin-runs-on-a-clock-why-every-price-indicator-dies-and-the-halving-clock-doesnt/)
- **"Exchange reserves falling = bullish"** (a staple of on-chain handbooks): it lost its punch with ETF custody. — [CoinDesk](https://www.coindesk.com/markets/2026/07/09/bitcoin-s-dwindling-exchange-reserves-don-t-pack-the-same-bullish-punch-anymore)
- **Global liquidity / M2** (Alden's and Hayes' essays):
  - On log returns, the same-day correlation is 0.02. The best lag found was 0.16 at a 42-day M2 lead, chosen by an in-sample lag search.
  - The 180-day rolling correlation has swung between about +0.95 and −0.90.
  - [PN: macro] — [CryptoSlate](https://cryptoslate.com/the-truth-about-when-m2-money-supply-and-the-dollar-move-bitcoin-price-what-influencers-arent-telling-you/)
  - The bot's own macro test (C11 E2) failed 4 of 4 (data-sources report). **[N]** as a timing input.
- **"Stablecoin printing pumps BTC"** (Number Go Up-era narrative):
  - It holds for 2017-2018 (Griffin-Shams).
  - Later work finds that issuance mostly *reacts* to price.
  - About 92% of week-to-week moves in the stablecoin supply ratio are explained by BTC's own price (non-peer-reviewed).
  - [PN: on-chain] — [arXiv 2507.13883](https://arxiv.org/html/2507.13883); [Dugar Substack](https://chetandugar.substack.com/p/310b-in-stablecoins-is-cryptos-dry)
- **On-chain "it always worked" charts:** handbook charts use revised (non-point-in-time) history, and Glassnode itself warns that such backtests "lie". — [Glassnode](https://research.glassnode.com/why-use-point-in-time-data/)
- **On-chain predictors in general:** a 2026 survey says they have "repeatedly failed standalone out-of-sample tests". [PN: on-chain] — [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071)
  - A 141-predictor study found 67 with in-sample value, but only 29 with out-of-sample gains at any horizon. Volatility-type variables were among the best. — [ResearchGate](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability)

### Inferences
- These narratives share a pattern. A mechanism that is true (fixed issuance, liquidity matters, holders behave by cohort) is turned into a price forecast fitted on 3-4 cycles. The mechanism survives; the forecast does not. The bot should keep mechanisms as *explanations* for the owner and the AI supervisor, never as triggers.
- The S2F failure is also a methodology lesson for the bot's own research: a log-log regression of trending series on a deterministic schedule can reach a very high R² and still predict nothing. That is the same spurious-regression trap as the M2 level correlation (about 0.94) noted in the macro notes.

### Gaps
- I could not retrieve PlanB's original article or the S2FX update (medium.com blocked), so the exponent and the published price targets are [bg].
- I could not retrieve ARK's or Galaxy's past price targets to grade them against realized prices. For the record, I recall Galaxy publishing a 2025 call above $150k in H1 and near $185k in Q4 [bg, unverified]. If confirmed, it missed against the realized 2025 high close of 124,728 and year-end close of 87,496 [L].

## Q4. What would change in the bot's prediction or risk because of these works, and in what testable forms?

### Takeaway
- No book idea earns a new *direction* signal. Every canonical direction narrative is either already frozen by the repo's earlier research (S2F, MVRV/NUPL thresholds, hash ribbons, halving, M2) or follows price.
- Four materially different uses remain:
  1. A **price-only valuation fallback** for V7ns's MVRV input. The Coin Metrics feed is frozen at 2026-05-23, and dropping on-chain costs 6.9 CAGR points in the bot's own test.
  2. **Stress and volatility inputs** taken from the canon's risk lessons: the implied USDT peg, on-chain fee surges, and known-entity supply events.
  3. **Venue-failure guards.**
  4. **Honest risk calibration and lore hygiene** for the owner and the AI supervisor.

### Cited Findings
- V7ns's value input [PN: gap_core_risk_shape_gate]:
  - Removing every on-chain input (C9a/C9b, which fall back to the 200-day Mayer ratio) costs 6.9 points of CAGR and 0.085 Sharpe at zero fee. MVRV carries most of that (C9d is within 0.012 Sharpe of the full model).
  - The Coin Metrics GitHub mirror's last commit is 2026-05-24. The planned backups are a second CM path, then a free MVRV source. A substitute must reproduce at least 99% of confirmed targets to replace MVRV.
  - Source: `research_notes/מחקר תחרותי לפי המטרה/gap_core_risk_shape_gate.md` §6.3.
- The 2026-05-24 file row is empty except for reference rates [L]. Unless a backup is live, the engine is in its reduced (Mayer) mode for every day after that.
- Volatility is predictable for this bot (HAR: 53.8% against 51.2%, t = 2.79; charter §3). On-chain transaction activity, net exchange inflows and whale alerts add to volatility forecasts in the literature (Q2).
- Venue failure: the early-exchange base rate is 45% closure, with 45% of closures unreimbursed [S]. Current controls in the sibling notes: a venue-health monitor (withdrawal status, spread blow-outs, peg deviation > 1%) is proposed as instruments_venues-R5.

### Inferences
- The best "book-derived" profit lever is defensive: **keeping V7ns's value input alive** when the data feed dies. A price-only proxy closer to MVRV than the Mayer ratio would recover part of the 6.9-point loss in reduced mode. It needs no new host and no Coin Metrics.
- **Realized price is the cost basis of all coins.** A long-window volume-weighted average price, or a power-law trend fitted only on past data, are the natural price-only stand-ins. Both should be pre-registered as exactly two variants, so the trial count stays small.
- Every hypothesis below is a filter test on history at most (the reserved year has been opened too often). Promotion needs the forward shadow family and the owner's approval (charter §6).

### Gaps
- I could not check whether V0.11 already plans a power-law or VWAP fallback, or whether any free MVRV backup is live on the user's PC. The test design assumes neither.
- I could not verify whether CEX.IO supports Lightning withdrawals, which would change the small-account withdrawal economics in R12.

### Candidate hypotheses

| id | idea | source(s) | evidence grade | what it requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| books_crypto-H1 | **Price-only valuation fallback for V7ns:** replace the Mayer-200 fallback in reduced mode with one of two pre-set price-only proxies of realized price. (a) Power-law residual: log price minus log fit on days since genesis, re-fitted each quarter on past data only, then its percentile. (b) Price ÷ 4-year exponentially weighted VWAP, then its percentile. | Burger 2019 and Santostasi power law [bg]; MVRV/realized-cap concept (Mahmudov-Puell, Coin Metrics 2018) [bg]; on-chain follows price (arXiv 2605.21316) [PN]; C9 fragility results [PN] | P | none | yes | **Data:** Bitstamp daily plus CM PriceUSD before 2011-08 for the fit; CM MVRV 2014-01 to 2026-05-23 as reference. **Runs:** C0 (V7ns with MVRV), C9b-Mayer, C9b-PL(a), C9b-VWAP(b); walk-forward, no look-ahead in fits. **Metrics:** CAGR, Sharpe and MaxDD gap to C0; correlation of daily target exposure with C0. **Pass:** a variant recovers ≥ 50% of the C9b-Mayer CAGR gap to C0, with MaxDD no worse than C9b-Mayer + 2 points and exposure correlation with C0 ≥ C9b-Mayer + 0.05. Two trials counted; Holm across the two. |
| books_crypto-H2 | **Realized-cap momentum** (90-day % change of realized cap = net capital inflow at cost basis, a flow rather than a level) as a one-number tilt on V7ns exposure: 0.5x when negative. Materially different from the frozen MVRV/NUPL *threshold* family. | Coin Metrics realized cap (2018) [bg]; Glassnode/Checkonchain handbooks' use of realized-cap change [bg]; no out-of-sample test found | ? | none for history (CM to 2026-05); forward needs a realized-cap source | yes | **Data:** realized cap = CapMrktCurUSD ÷ CapMVRVCur, 2014 to 2026-05-23, lag 1 day. **Benchmark:** V7ns and hold. **Metric:** ΔSharpe and ΔMaxDD vs V7ns, CPCV with PBO, deflated Sharpe counting all earlier on-chain trials. **Pass:** ΔSharpe ≥ +0.10, Holm-adjusted p < 0.05, PBO < 0.5, MaxDD not worse. Prior expectation is low, because the bot's on-chain O1b family failed. |
| books_crypto-H3 | **USDT-implied peg stress as a volatility and tail input.** Implied USDT/USD = Binance BTCUSDT ÷ Bitstamp BTCUSD (same minute, daily median and 3-day max of the absolute deviation). The canon's Tether and contagion lesson as a stress gauge, not an arbitrage. That distinguishes it from the failed "lead-lag between exchanges as a strategy". | Griffin-Shams JF 2020 [PN]; breach events hit the Tether peg, not BTC [PN]; *Number Go Up* [bg]; instruments_venues-R5 (peg monitor) | P | none | yes | **Data:** Bitstamp and Binance BTCUSDT minutes in btc.sqlite, 2017-08 to 2026-12. **(i) Volatility:** HAR-RV next-1-day and next-7-day, with vs without the deviation, expanding window from 2019. QLIKE, Diebold-Mariano test against plain HAR; pass: QLIKE better by ≥ 2%, p < 0.05, holding in 2 of 3 sub-periods. **(ii) Tail:** P(next-7-day return < −15% given deviation > 1%) against the unconditional base rate; pass: ratio ≥ 2 with ≥ 5 events. |
| books_crypto-H4 | **On-chain fee surge as a volatility input:** a 7-day vs 90-day z-score of total fees in USD (FeeTotNtv × PriceUSD) added to HAR. Mempool congestion goes with stress (Mastering Bitcoin's fee-market mechanism). | Mastering Bitcoin [bg]; transaction activity improves volatility forecasts (ScienceDirect 2021) [PN]; 141-predictor study, volatility variables strongest [PN] | P | none for history; forward needs a fee source (e.g. mempool.space, blocked here) | yes | **Data:** CM fees 2014 to 2026-05-23 and Bitstamp RV. **Metric:** out-of-sample QLIKE of next-7-day RV vs HAR (benchmark) and vs HAR plus TxCnt. **Pass:** ≥ 2% QLIKE gain over HAR, p < 0.05 (Diebold-Mariano), and a gain over HAR plus TxCnt. Skip if TxCnt or fees are already registered from the data-sources research. |
| books_crypto-H5 | **Diminishing-drawdown prior (forward):** the current (cycle-4) bear's deepest daily close will be no worse than −75% from the 2025-10-06 close (that is, ≥ 31,182), and the cycle-5 top multiple over the cycle-4 low will be below 7.9x. Used only for risk communication and hold-benchmark ranges, with weight 0 in trading. | Local cycle table [L]; Blockworks on shrinking cycle returns [PN]; Kaiko on falling volatility [PN] | P (n = 4, descriptive) | forward data | no | **Pre-register:** (a) by 2027-12-31, min close since 2025-10-06 ≥ 31,182; base rate is the mean of earlier cycles, −81.7%. (b) Graded at the next cycle top. Log a Brier score for a 50% probability band. Pass = (a) true. This only shifts planning ranges; it never trades. |
| books_crypto-H6 | **Known-entity supply-overhang events** (Mt. Gox trustee, government wallets, Satoshi-era coins, ETF or treasury-company liquidations moving to exchanges) as volatility flags for the volatility sleeve and the risk guard | Philadelphia Fed WP 26-42 (whale alerts and 24-hour volatility) [PN]; *The Book of Satoshi* and *Digital Gold* (dormant supply, Mt. Gox) [bg] | P | forward data (an on-chain entity-alert feed) | no | **Forward, from the first logged event:** next-24-hour RV on event days vs matched non-event days (same weekday and volatility decile). **Pass after ≥ 30 events:** RV ratio ≥ 1.2, p < 0.05; then add as a HAR dummy. Weight 0 until passed. |
| books_crypto-H7 | **Venue-divergence guard calibration (the Mt. Gox / FTX signature):** a persistent gap between CEX.IO's mid and Bitstamp/Binance is a warning of withdrawal trouble. Calibrate the threshold so false alarms are rare. | Moore-Christin closures [S]; Mt. Gox discount history [bg, unverified]; instruments_venues-R5 | ? | none for calibration; real validation impossible (no failure in the sample) | yes (calibration only) | **Data:** CEX.IO bid/ask (alt_day) vs Bitstamp minutes, full available history. **Metric:** distribution of the hourly |mid gap| and of run lengths. Pre-set the alarm as gap > 99.9th percentile for ≥ 6 consecutive hours. **Pass:** ≤ 1 false alarm a year in history; then run it live in shadow (alert only, freeze new buys on fire, needs owner approval). |
| books_crypto-H8 | **STH cost-basis proxy** (155-day VWAP; Glassnode's short-term/long-term holder split) as an extra trend member for V7ns. Low priority and likely redundant: it sits in the failed core-shape family (PBO 0.66-0.78). | Glassnode Academy, Checkonchain [bg]; trend-ensemble equivalence (charter §3) | ? | none | yes | **One shot:** incremental ΔSharpe over V7ns, CPCV/PBO, deflated Sharpe counting the earlier core-shape trials. **Pass:** ΔSharpe ≥ +0.10, PBO < 0.5. Recommended only if the trial budget allows; expected [N]. |
| books_crypto-H9 | **Puell multiple** (issuance in USD ÷ its 365-day mean) < 0.5 as a cap-removal or bottom flag. Frozen family (cycle valuation thresholds, n = 3). Listed for completeness, not recommended. | Puell 2019 [bg]; Molnar 2026 (3 bottoms) [PN]; hash-ribbon failure in the bot's test [N] | ? | none | yes | **Negative control at most:** a single test with a pre-set threshold of 0.5, ΔSharpe vs V7ns. **Pass:** Holm p < 0.05 counted in the on-chain family. Expected fail. |
| books_crypto-H10 | **External forecasts are not better than no-change:** annual BTC targets from ARK, Galaxy, Fidelity, analysts and the S2F family have larger log errors than a random-walk forecast. This justifies keeping them out of decisions. | Annual outlooks [bg]; S2F miss [L], [PN] | ? | forward data (collect each published target with its date) | no | **From 2027-01:** log |target/realized| at the target date vs log |spot at publication/realized|. **Pass (for the exclusion rule):** median error of the targets ≥ random-walk error over ≥ 10 targets. |

### Recommendations

| id | idea | area | source |
|---|---|---|---|
| books_crypto-R1 | **Lore registry for the AI supervisor and the owner's glossary.** Every canonical narrative gets a fixed evidence grade, and the AI may cite a narrative only together with its grade: S2F [N]; halving rally [N/?]; four-year clock [P, forward only]; M2 lead [P, in-sample]; exchange outflows bullish [decayed]; hash ribbons [N, bot test]; MVRV cycle thresholds [P, in-sample]; power law [P]; "ETFs killed the cycle" [contradicted by 2025-26]. A rule-bot rejects any AI rationale that cites a narrative graded N. | learning / AI safety / rule enforcement | Q3 of these notes; seasonality_calendar-R4 |
| books_crypto-R2 | **Data-feed liveness bot for V7ns's value input.** Alert on the day the Coin Metrics row is empty (it has been since 2026-05-24). Show on the control page whether the core runs on MVRV, an approved backup, or a fallback (Mayer, or H1's proxy if adopted). Never switch source silently. | system / data / rule enforcement | gap_core_risk_shape_gate §6.3; [L] |
| books_crypto-R3 | **Point-in-time discipline for every on-chain series.** The bot stores its own daily snapshot with a fetch timestamp. Research may use only these snapshots, or immutable block-derived series, for any forward claim. Vendor history is never used to promote a rule. | data / research hygiene | Glassnode PIT docs [PN] |
| books_crypto-R4 | **Cycle-aware risk communication.** Show the owner the per-cycle drawdown table (−85, −83, −77, −65.5 so far) and the trough-to-peak multiples (505x, 112x, 21x, 7.9x). State plainly that the next cycle's range is unknown (n = 4). Use it to set the "expected worst case" for hold and V7ns in the scorecard; never use it as a signal. | risk / owner communication | [L]; Blockworks [PN] |
| books_crypto-R5 | **Venue-failure doctrine** (Mt. Gox, QuadrigaCX, FTX, Celsius). Treat the venue as the largest single risk to the whole account. Build on instruments_venues-R5 with: a withdrawal-halt news trigger; the H7 divergence alarm; a rule against adding deposits while an alarm is active; and a pre-written emergency plan (who withdraws, where to). At about 1,000 USD, add a periodic sweep of profits above a set level to self-custody when the withdrawal fee is < 0.5% of the amount. | safety / venue | Moore-Christin [S]; Chainalysis, PoR limits, FDIC letter [PN] |
| books_crypto-R6 | **Volume hygiene.** Never use CEX.IO-printed volume, or any unregulated venue's volume, as a liquidity, demand or confirmation input. Use Bitstamp, Binance or Coinbase volume, and flag any feature that does otherwise. | data | Cong et al., Management Science 2023 [PN] |
| books_crypto-R7 | **Stablecoin as credit exposure.** If the bot ever moves to USDT- or USDC-quoted pairs or earn products, cap stablecoin holdings and wire the H3 peg gauge into the venue-health freeze. A peg below 0.99 for 1 hour means no new exposure. | safety / venue / instruments | Griffin-Shams [PN]; instruments_venues-R5; *Number Go Up* [bg] |
| books_crypto-R8 | **Governance and supply event calendar** feeding the volatility sleeve and the 24-hour risk guard: contentious forks or soft-fork activations (the 2017 lesson of *The Blocksize War*); Mt. Gox and government distributions; treasury-company stress; quantum-risk headlines about dormant P2PK coins. Fold it into the single calendar service (seasonality_calendar-R1). | risk / ops | *The Blocksize War*, *The Book of Satoshi* [bg]; Philadelphia Fed WP 26-42 [PN] |
| books_crypto-R9 | **Forecast hygiene.** Log every external price target (ARK, Galaxy, Fidelity, banks, model-based like S2F) with weight 0 and grade it forward (H10). External targets may never enter a decision or an AI prompt as evidence until their record beats random walk. | learning / process | Annual outlooks [bg]; S2F evidence [PN] |
| books_crypto-R10 | **Knowledge library, mechanism first.** In `library.md`, list the open texts first (the whitepaper, Mastering Bitcoin on GitHub, the Princeton draft). Tag every book as "mechanism", "narrative", "evidence" or "history/risk", with the grade of its main trading claim. Produce Hebrew summaries for the owner. | knowledge library | Q1 canon map |
| books_crypto-R11 | **Multi-coin expansion caution** (if the owner opens other coins): exclude small proof-of-work coins, which carry 51%-attack and deposit-reorg risk. Use deeper confirmation counts for deposits. Prefer the most liquid large caps (ties to the multi_asset hypotheses). | expansion / safety | Princeton textbook (mining attacks) [bg] |
| books_crypto-R12 | **Small-account on-chain economics.** At 85-250 USD, on-chain withdrawals cost a large share of the amount (Mastering Bitcoin fee mechanics), so no strategy may depend on moving coins between venues. Reserve withdrawals for emergencies, and review this at 1,000 USD or if a cheap Lightning path is verified. | ops / venue | Mastering Bitcoin [bg]; charter §3 (cross-venue failures) |
