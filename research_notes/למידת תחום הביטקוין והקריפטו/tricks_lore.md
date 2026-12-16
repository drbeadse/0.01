# Practitioner tricks and lore of crypto traders ("patents" in the folk sense), checked against evidence

Scope and method (2026-12-16). This is one domain of the "learn the whole field" sweep (charter: `00_charter.md`). It collects the rules of thumb that crypto traders and quants repeat on blogs, forums, podcasts and X, grades each one against the best evidence that could be found, and turns the promising ones into hypotheses for this bot. Many single tricks are already covered in depth by sibling notes in this folder. For those, this note gives the verdict and a pointer and does not repeat the work:
- weekend effect, CME gap, Monday returns, halving, month-of-year: `seasonality_calendar.md`;
- funding, open interest and liquidations: `derivatives_positioning.md`;
- Fear & Greed and crowd sentiment: `sentiment_attention_news.md`;
- moving averages and technical rules: `trend_momentum.md`;
- Kelly, small-account sizing and books: `books_systematic.md`.

The new work here is on round numbers, DCA variants (buy-the-dip DCA, value averaging), limit-order laddering, small-account tricks, and the risk and psychology rules professionals swear by, plus how a bot can enforce them.

**Access limits (important for the report writer).**
- WebFetch could not resolve any host from this session (ofdollarsanddata.com, alphaarchitect.com, freqtrade.io, newyorkfed.org and arxiv.org all failed). Every external fact below comes from search-engine abstracts and summaries, not from the paper tables. Treat exact numbers as "as summarized".
- The shared WebSearch budget ran out several times during this session. Some planned checks were not done; they are listed under Gaps.
- Several findings come from earlier local research notes and sibling notes. They are cited with the original URL and the local file they came from.
- No test was run on data for this note. Per charter §6, every idea goes to PREREG before any run.

**What the bot already knows that bears on trader lore (local files; not to be counted as new):**
- The trader's favourite, limit-order laddering and grids, has already been tested. In `research_notes/מחקר תחרותי לפי המטרה/zero_fee_edge.md`, 0 of 72 ladder variants survived the held-out year, and the regime-gated grid failed too (0/8 in-sample, the held-out result flipped sign; `roadmap_edge_first.md`). "Ladders earn most in up-trends" and lost 22-42% in 2026 (`roadmap_competitive_product.md`). [N]
- Placing a limit buy below the open loses even at zero fee on every frame up to 1 hour, because "the limit fills when the price is falling through it (adverse selection)" (`zero_fee_edge.md`). The V7 "smart entry" (a limit below the decision price) cost 6-66 bp more than a limit at the decision price, because V7 buys into strength (`research_V0.05/RESULTS.md`, via `seasonality_calendar.md`). [N]
- The "crash-buy" is the closest local test of "buy the liquidation flush". It buys idle USD after a −4% fall in 60 minutes and sells at +1% or after 240 minutes.
  - In-sample excess t was 5.63 at zero fee, mostly from 2017, 2018 and 2021.
  - Held-out year (BTC −47%): +7.9%/yr excess, t 1.59, one-sided p 0.056, 18 trades, max drawdown −3.2%, average exposure 0.2%. It failed Holm.
  - It needs about 2.7 more years of forward data for t = 2. Its edge disappears at 0.25% cost.
  - Recommended there for a forward shadow, not money. [P] (`zero_fee_edge.md`)
- Failed in the charter's list (§3): price stops in the core, the drawdown brake, funding and premium as a core filter, ten Binance positioning metrics for direction, Fear & Greed for direction and sizing, market making, and grids.
- The bot's rule limits today: `app/authority.py` sets `LIMITS = dict(max_dd_pct=20., max_day_loss_pct=5., strike_days=3)`, and `app/loop.py` reads `max_day_loss_usd` and `max_dd_pct` for the real harvest sleeves. Governance: a risk-raising change waits 24 hours, and nothing new trades real money without the owner's approval.

Grades follow charter §6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** lore with no evidence. IS = in-sample, OOS = out-of-sample.

---

## Q1. The common tricks: what traders say, and what the evidence says (catalog)

### Takeaway
Almost every popular crypto "trick" either has no evidence ([?]), has already failed ([N], often on this bot's own data), or is a risk or execution fact dressed up as a return signal. Three things hold up:
- **Round-number price clustering is real [E].** Returns after round numbers are not predictable at the daily level [N for daily direction]. The mechanism behind round-number support and resistance (take-profit orders sit at round numbers, stop-losses just beyond them) is proven for FX order books [E in FX] but untested for BTC intraday [?].
- **DCA variants rank below investing at once,** in expectation, in every serious test found [E for equities, P for BTC]. Value averaging's famous advantage is largely a measurement artefact of IRR [E for the bias; ? for any BTC edge].
- **"Buy the forced-selling flush"** has a weak local near-miss (the crash-buy) [P], and the external evidence is mixed and small-n [P].

### Cited Findings

**1. Buying after liquidation cascades ("buy the flush", "buy blood")**
- Best external study: no metric warned before all seven Binance BTC cascades of May 2022-2025, and post-cascade reversal evidence is anecdotal and conflicting. [P] — [arXiv 2607.27070](https://arxiv.org/pdf/2607.27070) (via `derivatives_positioning.md`)
- After implied-vol "washouts" (CF Benchmarks BVXS z-score), the median return was +5.5% at 1 month and +10.0% at 3 months (n = 7), but the two November 2025 signals lost 28.6% and 19.6%. In-sample, vendor. [P] — [CF Benchmarks](https://www.cfbenchmarks.com/blog/bitcoin-washout-seven-prior-episodes) (via `derivatives_positioning.md`)
- After long-squeeze events, K33 counted an average 30-day return of about −10% (n = 6-7). This conflicts with the washout result. [P] — [The Block (K33)](https://www.theblock.co/post/372115/whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025) (via `derivatives_positioning.md`)
- Local crash-buy (−4% in 60 min): held-out t 1.59, +7.9%/yr excess at 0.2% exposure, dies at 0.25% cost. [P] — `zero_fee_edge.md`
- Microstructure rationale from FX: stop-loss orders cluster just beyond round numbers, and their execution can trigger "price cascades". Osler's cascade work identifies cascades by where stops cluster. [E in FX, 1999-2000 data] — [Osler, NY Fed Staff Report 150](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf); [Osler JF 2003 (IDEAS)](https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html)
- Grade: **[P]**. Thin and in-sample. Forced-selling bounces are plausible because liquidity providers are paid to absorb forced flow, but the external numbers conflict.

**2. Fading funding extremes ("funding too high, short it"; "negative funding, squeeze coming")**
- Funding as a direction predictor is weak (BitMEX R² about 0.003 at 8 hours), and practitioner backtests disagree on sign. The bot's funding and premium core filter failed. **[N]** for direction. — [Fulgur Ventures](https://medium.com/@fulgur.ventures/bitcoin-funding-rates-and-price-predictability-27ce95535af1) (via `derivatives_positioning.md`)
- In negative-funding regimes, buying "won" 83-96% of the time over 30-360 days, against 55-75% on random dates (n = 6 regimes since 2018, overlapping windows). [P], weak — [The Block (K33), 2026-05-06](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182) (via `derivatives_positioning.md`)
- High carry goes with crash risk (BIS "Crypto carry"). The useful form is tail-shaped, not mean-shaped. Already turned into hypotheses derivatives_positioning-H1 and H2. — [BIS WP 1087](https://bis.org/publ/work1087.htm)
- Grade: **[N]** for "fade funding" as a direction trade; **[P]** for the tail version. Nothing new to add here.

**3. Weekend and CME-gap trades ("the gap always fills", "Sunday pump, Monday dump")**
- Weekend and Monday return anomalies did not survive later samples (Xu 2025: Monday and weekend returns no different in 2014-2024). **[N]** — [BBW Publisher](https://bbwpublisher.com/journal/PBES/8/5/10.26689/pbes.v8i5.11691) (via `seasonality_calendar.md`)
- Caporale & Plastun (FRL 2019): Monday returns higher for BTC, but the trading simulation found no profitable strategy. IS. — via `seasonality_calendar.md`
- CME-gap fill claims ("more than 98% eventually fill"; "~77%") show no method or sample. **[?]** A fill with no time limit is close to certain for a random walk, so a fill rate means nothing without a horizon and a base rate (inference in the sibling note). The gap regime itself reportedly ended when CME moved crypto futures to 24/7 trading on 2026-05-29. [P] — [Cointelegraph via TradingView](https://ru.tradingview.com/news/cointelegraph:9d1ce1efd094b:0-what-bitcoin-cme-gaps-are-and-how-they-influence-price-movements); [Yahoo Finance](https://finance.yahoo.com/markets/crypto/articles/goodbye-cme-gap-bitcoin-futures-115510659.html) (via `seasonality_calendar.md`)
- The robust weekend fact is risk, not return: volatility ×0.60 and volume ×0.45 [E]; weekend spreads about 11% wider and depth about 9% lower (Kaiko via OKX) [P]. The volatility part is already in the bot (`mag_1d_cal`, R23).

**4. "Monday Asia open" ("Asia dumps, the US pumps")**
- No study of a Monday-Asia-open return effect was found. **[?]**
- Related evidence: a weak-return window at 02:00-05:00 UTC (Asian hours) and a strong 21:00-23:00 UTC window are reported in IS studies (Padysak & Vojtko 2022 and later). [P] They are already pre-registered as seasonality_calendar-H1/H2.
- Day-of-week return effects are time-varying, with "no consistent or persistent patterns" (Baur, Cahill, Godfrey & Liu, FRL 2019, more than 15M observations). — via `seasonality_calendar.md`

**5. "Sell in May" and month lore ("Uptober", "the September slump")**
- 2013-2019 GARCH: no Halloween effect, a reverse January effect, lower risk in September. [P] — [Applied Finance Letters](https://ojs.aut.ac.nz/applied-finance-letters/article/download/266/85) (via `seasonality_calendar.md`)
- Month-of-year folklore has no robust support. **[?]/[N]** With 12-13 Mays in BTC history, no test can have power. Already marked for retirement in seasonality_calendar-R4.

**6. Halving trades ("buy 12-18 months before the halving, sell 18 months after")**
- n = 3-4 cycles. The results conflict: abnormal returns are shrinking; the cycle-4 CAR is −41.5% (t −1.86); a synthetic control finds +24.55% for 2024 and nothing for 2020; a halving clock is fitted after the fact to three tops 525-546 days after the halving. 2025 was the first negative post-halving year. **[P] at best, mostly [?]** — [SSRN 6589402 (Lim)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6589402); [IDEAS (Molnar)](https://ideas.repec.org/p/arx/papers/2607.26188.html); [CCN](https://www.ccn.com/news/crypto/bitcoin-yearly-return-post-halving-negative-first-time-4-year-cycle/) (via `seasonality_calendar.md`)
- Already pre-registered as a weight-0 forward forecast (seasonality_calendar-H11).

**7. Open-interest divergence ("price up, OI up faster = fragile"; "OI flush = bottom")**
- K33: rising leverage diverging from price preceded declines in six comparable regimes, averaging −16% over 30 days. [P], weak, n = 6 — [CoinMarketCap (K33)](https://coinmarketcap.com/academy/article/bitcoin-derivatives-flash-warning-as-leverage-climbs) (via `derivatives_positioning.md`)
- Commentary on 30%+ OI flushes disagrees on direction ("reset" vs "more to come"); none gives forward-return statistics. **[?]** — [Cointelegraph (CryptoQuant)](https://cointelegraph.com/news/bitcoin-oi-falls-30-resetting-markets-bullish-recovery-cryptoquant) (via `derivatives_positioning.md`)
- Ten Binance positioning metrics already failed for direction on this bot [N]. The tail version is derivatives_positioning-H7.

**8. DCA variants: plain DCA, buy-the-dip DCA, value averaging**
- **Buy-the-dip loses to plain DCA in most history, even with perfect timing.** Maggiulli compared investing $100 a month with saving cash and buying only at dips with perfect hindsight. DCA won in 70% of 60 forty-year periods. — [Of Dollars and Data, "Even God Couldn't Beat Dollar-Cost Averaging"](https://ofdollarsanddata.com/even-god-couldnt-beat-dollar-cost-averaging/) [E for US equities, IS by nature]
- **His follow-up softens it:** over 20-year periods from 1920 to 2020, the deeper the dip threshold, the more likely buy-the-dip beats DCA. — [Of Dollars and Data follow-up](https://ofdollarsanddata.com/?p=15356) [P]
- Alpha Architect: on average, buy-the-dip gave 18.7% lower ending wealth than DCA. — [Alpha Architect](https://alphaarchitect.com/is-trend-following-better-than-buy-the-dip/) [P, as summarized]
- An academic paper ("Buy the dip?") finds buy-the-dip may improve *risk-adjusted* performance over DCA under certain conditions, and the advantage depends on estimation risk. — [Stevens Institute](https://researchwith.stevens.edu/en/publications/buy-the-dip/) [P]
- **DCA itself loses to investing at once** in most windows:
  - Vanguard (60/40, 1926-2015): lump sum beat DCA about two-thirds of the time. — [Cointelegraph summary](https://cointelegraph.com/markets/dollar-cost-averaging-or-lump-sum-which-bitcoin-strategy-works-best-regardless-of-price) (via `strategy_landscape.md`)
  - Morningstar: historically DCA has produced lower long-term returns than lump sum. — [Morningstar Canada](https://morningstar.ca/ca/news/237876/9-canadian-redditors-weigh-in-on-dollar-cost-averaging.aspx)
  - BTC: lump sum beat DCA in 82.5% of 4.7 million simulated portfolios (Jan 2016-May 2025). — [NewsBTC (Bull Bitcoin)](https://www.newsbtc.com/news/lump-sum-bitcoin-investors-makes-more-profits-than-dca)
  - BTC: 58-72% of about 400,000 scenarios. Entries during 20-70% drawdowns were the weakest zone for lump sum; entries after drawdowns deeper than 70% favoured it. — [Live Bitcoin News](https://www.livebitcoinnews.com/bitcoin-data-shows-dca-beats-lump-sum-in-the-worst-drawdown-entry-zone/)
  - Both BTC items are via `strategy_landscape.md`, secondary, with methods not checked. [P]
- **Value averaging (VA):** the investor sets a target portfolio value that rises by a fixed amount each period and buys whatever reaches it, so more is bought after falls.
  - Crypto Research Report: VA "beat DCA every year of Bitcoin's existence" (2010-2019), about 20% more cumulative return over the decade. No independent replication; promotional sources. **[?]** — [Crypto Research newsletter](https://cryptoresearchnewsletter.substack.com/p/in-10-out-of-10-years-value-average); [Bitcoin News](https://bitcoinnews.com/markets/dollar-cost-averaging-or-value-averaging)
  - **Hayley's critique:** the IRR of any VA strategy "is systematically biased up", because it retrospectively gives more weight to strong-return periods. Investors then wrongly read the higher IRR as higher expected terminal wealth. The same bias affects "any dynamic strategy which links the scale of future investment to the returns achieved to date". — [Hayley, City University working paper](https://openaccess.city.ac.uk/id/eprint/6298/1/VALUE%20AVERAGING%207%20October%202014.pdf); peer-reviewed anchor: [Hayley, "Hindsight Effects in Dollar-Weighted Returns", JFQA 2014](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/hindsight-effects-in-dollarweighted-returns/4CD3BA8ED6F2806F262C8CB06EB13066) [E for the measurement bias]
  - VA also needs an assumed expected return in its formula, and can hold large idle cash during rallies. — [Wikipedia, Value averaging](https://en.wikipedia.org/wiki/Value_averaging); [Bitcoin News](https://bitcoinnews.com/markets/dollar-cost-averaging-or-value-averaging)
- Grade: **[E]** that buy-the-dip DCA underperforms DCA in equities, with a possible exception for very deep thresholds [P]. **[P]** that lump sum beats DCA in BTC. **[?]** for any VA edge, with a known upward measurement bias in the way it is usually reported.

**9. Limit-order laddering ("ladder your bids 2-5-10% below")**
- Local: 0/72 ladders survive the held-out year. Wide no-stop ladders (steps of 1-2%) keep a small positive excess in 36/36 no-stop variants on the held-out year, but with t below 1 and 21-23% drawdowns in the falling year. Ladders with a 1-day time stop lose (median t −4.23). [N] as a strategy — `zero_fee_edge.md`
- Theory and practice agree: limit orders are adversely selected; informed flow fills them just before the price moves against them. — [arXiv 2612.12087](https://arxiv.org/html/2612.12087) (via `strategy_landscape.md`)
- A plain grid has zero expected value without insight into the trend, even before fees. — [arXiv 2506.11921 (IDEAS)](https://ideas.repec.org/p/arx/papers/2506.11921.html) (via `competitive_landscape.md`)
- Grade: **[N]** as a return source; as core execution, buying below the decision price is **[N]** too (smart entry cost 6-66 bp).

**10. Round-number effects ("$100k is a magnet", "big round numbers are resistance")**
- **Clustering is real.** Urquhart (Economics Letters 159, 2017): "over 10% of prices" end in 00 decimals, compared with other endings. Price and volume relate positively to clustering at whole numbers, consistent with Harris's negotiation hypothesis. He finds **no significant pattern of returns after round numbers** (daily data). — [IDEAS](https://ideas.repec.org/a/eee/ecolet/v159y2017icp145-148.html); [Southampton eprints](https://eprints.soton.ac.uk/412873/) [E for clustering; N for daily return predictability]
- Clustering is stronger on Fridays and weakest on Mondays (Mbanga, Applied Economics Letters 2019). — [Bearworks](https://bearworks.missouristate.edu/articles-cob/431) [P]
- **Clustering fell after BTC futures were introduced** (December 2017). — [Applied Finance Letters](https://ojs.aut.ac.nz/applied-finance-letters/article/download/200/82) [P]. A maturing market shows less of the behavioural footprint: a decay signal.
- Intraday trade prices also cluster at round numbers, and clustering rises with the price level and pricing uncertainty (a search summary attributes this to Zeng and Li; the exact paper was not verified). — [Finance Research Letters 2020, "Price clustering in Bitcoin market — An extension" (IDEAS)](https://ideas.repec.org:443/a/eee/finlet/v32y2020ics1544612318305907.html) [P]
- **Psychological barriers:**
  - Fonseca, Pacheco & Lobão (Review of Behavioral Finance 2019) find barriers in the daily closes of Bitcoin, Dash, NEM and Ripple, linked to inexperienced investors. — [IDEAS](https://ideas.repec.org/a/eme/rbfpps/rbf-03-2019-0041.html) [P]
  - Lee & Seong (ICIS 2019; Coinbase, Bitstamp, Bitfinex) find barriers at the 1,000 and 10,000 levels and clustering at the 10 and 100 levels. The barriers shift after historical highs. — [AIS eLibrary](https://aisel.aisnet.org/icis2019/blockchain_fintech/blockchain_fintech/12) [P]
- **The mechanism (FX, not crypto).** Osler (JF 2003) used about 9,700 stop-loss and take-profit orders from a large dealing bank (September 1999-April 2000, three currency pairs):
  - take-profit orders cluster at round numbers, which explains why trends tend to reverse at support and resistance;
  - stop-loss orders cluster just beyond round numbers, which explains why trends accelerate once those levels are crossed.
  - [E in FX, one bank] — [IDEAS](https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html); [NY Fed SR 125](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf)
- Practitioner sites (CoinGecko, Bit.com, TradingView scripts) list round numbers as support and resistance without statistics, citing Murphy's chartist classic and Osler. **[?]** — [CoinGecko](https://www.coingecko.com/learn/find-support-resistance-levels); [TradingView script](https://www.tradingview.com/script/NIeh6DCZ/)
- Grade: **[E]** clustering; **[N]** daily return prediction; **[?]** for the BTC intraday "reject at the level, accelerate through it" pattern. That last one is testable on the charter's minute data (H1, H2, H8).

**11. Who the crowd is: retail crypto traders chase momentum**
- Kogan, Makarov, Niessner & Schoar (JFE 159, 2024; NBER w31317): more than 200,000 eToro retail accounts, 2015-2019. Retail investors trade largely as contrarians in stocks but follow momentum in crypto, even the same investors. This is not explained by demographics, inattention, fees or a taste for lottery stocks. The authors propose that retail treats price changes as news about future adoption. — [NBER w31317](https://www.nber.org/papers/w31317); [MIT Sloan](https://mitsloan.mit.edu/node/38242) [E, peer-reviewed, one platform]
- Meaning for the lore: contrarian tricks ("buy fear", "fade the pump") fight the dominant retail flow in crypto. This is consistent with the bot's findings that Fear & Greed contrarian rules fail and that trend (V7ns) is the one edge over holding.

**12. Other widely repeated lore, already graded elsewhere (for the lore registry)**
- Fear & Greed "buy extreme fear": failed on this bot for direction and sizing [N]; extreme-greed streaks were followed by gains (momentum) [?]. — `sentiment_attention_news.md`
- Golden cross / death cross: −43.0% in the 2025-26 bear year, did not protect [N for protection]. — `competitive_landscape.md` B.2
- "Max pain" pinning, "Uptober": [?], marked for retirement. — `seasonality_calendar.md` R4
- BTC dominance rotation "alt season": described only after the fact over 3-4 cycles [?]. — `multi_asset.md`
- Coinbase premium: contemporaneous, not leading [N/?]. — `flows_macro_liquidity.md`

### Inferences
- **The pattern:** traders' tricks that survive are about **where and when to execute** and **how much risk to carry**, not about which way the price goes. That matches the bot's history (every direction source failed, while volatility is forecastable).
- **Round numbers are the one well-evidenced microstructure fact not yet tested on this bot's data.** The useful form is not "buy at $100k". It is "do not rest your sell exactly at the round number where everyone else's take-profit sits, and do not rest your stop exactly beyond it" (Osler's mechanism). That is an execution and fill-probability question, and the minute data can screen it.
- **Buying the forced-selling flush** is the only "buy the dip" variant with a local near-miss. The materially different test is whether the bounce is concentrated in drops that coincide with an OI flush (forced liquidations), against drops without one (information). That splits liquidity-driven drops from news-driven drops. The free Binance metrics (5-minute OI, 2020-09 onward) allow it.
- **DCA variants are deposit policies, not edges.** In expectation, investing a deposit at once at V7ns's current target beats DCA, which beats buy-the-dip, and VA's reported advantage is mostly an IRR artefact. Any comparison must use terminal wealth or time-weighted return, never IRR or "average cost".

### Gaps
- No peer-reviewed BTC study of intraday behaviour at round-number crossings (reversal vs acceleration) was found.
- No study of a "Monday Asia open" effect was found.
- No BTC value-averaging study measured by terminal wealth (not IRR) was found.
- The exact asset and data behind Maggiulli's 60 forty-year periods were not visible in the summary (the follow-up uses 1920-2020, so US stocks is the likely base).
- Planned searches on r/BitcoinMarkets and r/algotrading FAQs, Chat With Traders, Flirting with Models, Top Traders Unplugged episodes and Robot Wealth crypto posts could not be run (search budget exhausted). These practitioner sources are not represented here beyond what the sibling notes already cite.

---

## Q2. Which tricks have evidence, which are contradicted, which are untested? (scorecard)

### Takeaway
Of 20 widely repeated tricks, none has out-of-sample evidence of a *return* edge that this spot bot can use today. About ten are contradicted or failed, often on this bot's own data (funding fade, weekend/Monday returns, OI divergence for direction, buy-the-dip DCA, ladders, buy-limits below the decision price, round numbers for daily direction, Fear & Greed, golden cross, stops in the core). About six are untested lore (CME gap, Monday Asia open, sell in May, halving, value averaging, round-level rejection on BTC). One has a weak local near-miss (buying the forced-selling flush). The solid evidence is all about *non-return* facts: round-number clustering, the weekend volatility drop, retail momentum in crypto, lump sum beating DCA, and the IRR bias behind value averaging.

### Cited Findings

| Trick (as traders say it) | What the evidence supports | Grade | Return edge for this bot? | Where |
|---|---|---|---|---|
| Buy after liquidation cascades | Weak bounce after extreme 1-hour drops (local held-out t 1.59); external n = 6-7, conflicting | [P] | Maybe, as a tiny idle-cash sleeve; forward only | §1.1; H3, H4 |
| Fade funding extremes | Direction [N]; tail-shaped relation [P] | [N]/[P] | No (direction); tail overlay elsewhere | §1.2; derivatives H1/H2 |
| Weekend / Monday returns | Not persistent | [N] | No | §1.3 |
| CME gap fills | No method; regime ended May 2026 | [?] | No | §1.3 |
| Monday Asia open | No study; related early-UTC weakness [P] | [?] | No (execution tilt at most) | §1.4; seasonality H1 |
| Sell in May / Uptober | No support, no power | [?]/[N] | No | §1.5 |
| Halving trade | n = 3-4, conflicting | [P]/[?] | No | §1.6 |
| OI divergence | n = 6; positioning direction failed locally | [P]/[N] | No (direction) | §1.7 |
| Buy-the-dip DCA | Loses to DCA ~70% (equities, perfect timing) | [E] | No | §1.8 |
| Value averaging | IRR biased upward; BTC claim unreplicated | [?] | No | §1.8 |
| DCA vs lump sum | Lump sum wins 58-83% (BTC), ~2/3 (equities) | [E]/[P] | No (deploy deposits at once) | §1.8 |
| Limit ladders / grids | 0/72 survive locally; zero EV in theory | [N] | No | §1.9 |
| Buy limit below decision price | Costs 6-66 bp (adverse selection) | [N] | No | §1.9 |
| Round numbers cluster | Replicated, decaying after futures | [E] | Execution only | §1.10; H1, H2 |
| Round numbers predict daily returns | No pattern (Urquhart) | [N] | No | §1.10 |
| Reject-at / accelerate-through round levels (BTC) | FX mechanism [E]; BTC untested | [?] | Execution, maybe | §1.10; H1 |
| Fear & Greed contrarian | Failed locally | [N] | No | §1.12 |
| Golden cross protects | −43% in 2025-26 | [N] | No | §1.12 |
| Retail chases trends in crypto | eToro, 200k accounts | [E] | Supports the trend core | §1.11 |
| Stops on every trade | Help only under momentum or regime-switching (Kaminski & Lo); price stops in the core failed locally | [E] theory / [N] local | No in the core; maybe in sleeves | Q4 |

### Inferences
- **Out-of-sample or post-publication evidence** exists only for non-directional facts. Every directional trick is either in-sample with small n, or already failed.
- **Decay is visible where it can be measured.** Round-number clustering fell after futures arrived; abnormal halving returns shrank; weekend anomalies vanished after 2019; the CME-gap phenomenon ended by design. Lore built on 2013-2019 crypto should get a strong prior of decay (McLean-Pontiff logic).
- **The bot already holds the strongest practitioner insight implicitly:** follow the trend (retail momentum gives it a mechanism), size by volatility, execute at the decision price.

### Gaps
- No systematic survey of which tricks crypto traders actually use (e.g., a poll or forum census) was found, so "widely used" rests on the questions given and the sources above.

---

## Q3. Tricks for small accounts (fee tiers, minimums, limit orders, avoiding funding)

### Takeaway
For a ~85 USD account the binding constraint is the **0.00026 BTC minimum order** (about 13-25 USD, i.e., 15-29% of equity per lot), not fees (measured 0% at CEX.IO). The valid small-account tricks are: rest maker orders at the decision price, never below it; round targets to whole lots smartly (minimum tracking error); invest deposits at once in whole lots; avoid perpetual funding by staying spot; and add instruments only when capital is at least twice their minimum (Carver). "Ladders", "many small sleeves" and "DCA bots" do not fit.

### Cited Findings
- **Exposure granularity:** at 85 USD with a 0.00026 BTC minimum, exposure moves in steps of about 15-30% of equity; at 250 USD about 5-10%; at 1,000 USD about 1.3-2.5%. Only coarse binary overlays (full, half, zero) can be expressed at 85 USD. — `derivatives_positioning.md` (charter §4 arithmetic)
- **Carver's small-account rules (Leveraged Trading):** minimum capital = minimum exposure × instrument risk % / target risk %, and start with twice the minimum. A "starter system" runs one instrument with one rule. — [the7circles review](https://the7circles.uk/?p=27861); [CMC Opto](https://www.cmcmarkets.com/en-gb/opto/trader-tales-robert-carvers-leveraged-trading) (via `books_systematic.md`) [P]
- **Carver's rounding for small portfolios ("dynamic optimisation"):** a greedy search for the whole-lot portfolio that minimises tracking error to the unrounded optimum, with a buffer. It was "significantly better than the rounded positions" and "indistinguishable from the unrounded" version (his futures backtests, 2021). — [qoppac, June 2021](https://qoppac.blogspot.com/2021/06/optimising-portfolios-for-small.html); [qoppac, Oct 2021](https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html) (via `books_systematic.md`) [P]
- **Limit orders:** maker 0% is valuable for executing V7's trades cheaply, not as a strategy; naive limit posting loses to the midpoint through adverse selection and non-execution. — [arXiv 2612.12087](https://arxiv.org/html/2612.12087); [arXiv 1409.1442](https://arxiv.org/pdf/1409.1442) (via `strategy_landscape.md`) [P]
- **Zero fee alone is not an edge.** It is worth about 5 CAGR points as cheap core execution (charter §3). Every local near-miss (crash-buy, wide ladder) dies at 0.10-0.25% cost, so the bot must check the fee on every fill and switch such sleeves off if the fee changes. — `zero_fee_edge.md`
- **Avoiding funding:** perpetual longs pay the carry, which averages above 10% a year and can exceed 40%. A small account that wants BTC exposure is better off in spot than in a perp long. — [BIS WP 1087](https://bis.org/publ/work1087.htm) (via `competitive_landscape.md`) [P]
- **Deposits beat strategy at this size:** the deposit rate matters more than the strategy for at least the first several years. — `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` (inference from simulation there)
- **Deposits under one lot** should accumulate as cash until a full order is possible, or join the next V7 rebalance trade, placed maker-first. — `strategy_landscape.md`
- **Retail base rate:** of Brazilian day traders who persisted more than 300 days, 97% lost money. — [Chague, De-Losso & Giovannetti (IDEAS)](https://ideas.repec.org/p/fgv/eesptd/525.html) (via `competitive_landscape.md`) [E for that market]
- **Bot platforms and small accounts:** a December 2022 leak of about 100,000 users' API keys at a popular DCA/grid bot platform (3Commas) led to an estimated 15-22 M USD of unauthorised trades. The small-account lesson is trade-only keys with no withdrawal right, kept local. — [CoinDesk](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database) (via `competitive_landscape.md`)

### Inferences
- **The 1%-risk rule collides with the minimum order at 85 USD (my arithmetic).** 1% of 85 USD is 0.85 USD. On one lot of 13-25 USD, that allows an adverse move of only 3.4-6.5% before the stop. With BTC's daily σ of about 2.4-3.1% (`risk_sizing_growth.md`), that is a stop at roughly 1.1-2.7 daily σ, so stops fire often. With Elder's 2% rule the room is 6.8-13%. At 250 USD the 1% room is 10-19%, and at 1,000 USD it is 40-77%, so the rule stops binding.
- **No-stop ladders break the rule by a wide margin at 85 USD.** Three lots of about 20 USD that fall 20% lose about 12 USD, roughly 14% of equity (illustration). So "never risk more than 1-2% per trade" and "ladder without stops" cannot both be true for this account. The money-rule bot must pick one and enforce it.
- **Carver's minimum capital applied to the core (illustration, my arithmetic):** one lot (13-25 USD) × BTC risk of about 55% a year ÷ a 25% target risk gives about 29-55 USD; twice that is 58-110 USD. The core alone roughly fits 85 USD. A second instrument (ETH) or a second sleeve does not, which matches the trend sibling's "breadth from about 250-1,000 USD".
- **What the small account should do differently from a large one:** fewer, larger decisions; trade only when the target changes by at least one lot; let deposits do the compounding; spend the "complexity budget" on safety and honest measurement, not on sleeves.

### Gaps
- Fee-tier tricks on other venues (exchange-token fee discounts, volume tiers, maker rebates) were not verified in this session. At 0% measured fees on CEX.IO they matter only if the venue changes.
- The current CEX.IO minimum order and weekend fee schedule were not re-verified here (sibling R6 covers the weekend fee check).

---

## Q4. Risk and psychology rules professionals swear by, and how a bot encodes them

### Takeaway
The pros' rules (risk 1-2% per trade, a 6% monthly stop, a 5% daily and 10% total loss limit, soft and hard drawdown stops, "no revenge trading", cooling-off periods) are **pre-commitment devices**. Their evidence is about **human behaviour** (traders take more risk after losses, and most active traders lose), not about better returns. Stop-loss rules raise returns only when returns trend or switch regime (Kaminski & Lo); on this bot, price stops in the core and the drawdown brake already failed. So a bot should encode these rules as **safety constraints with a measured cost**, applied to sleeves, to the operator and to the development process, and not as alpha.

### Cited Findings
**What the rules say (practitioner standards)**
- **Elder's 2% and 6% rules:** risk no more than 2% of equity on any trade; stop opening new trades for the rest of the month once monthly losses (in some versions, plus open risk) reach 6%. One educational source calls them "a teaching limit, not a scientific law", with no published success rate. Sources disagree on which Elder book introduced them. [?] as optimal rules — [Incredible Charts, 6% rule](https://www.incrediblecharts.com/trading/6_percent_rule.php); [Incredible Charts, 2% rule](https://www.incrediblecharts.com/trading/2_percent_rule.php); [InvestMacro](https://investmacro.com/fx/?p=14368)
- **Prop-firm limits (FTMO):** 5% maximum daily loss and 10% maximum overall loss. Floating losses on open positions count toward the daily limit. The max-loss floor is static (10% of initial capital). Sources disagree on the daily reset basis (initial balance vs the previous day's balance at midnight CE(S)T). These are the firm's business rules, not evidence of better trading. — [FTMO Trading Objectives](https://ftmo.com/en/trading-objectives); [FTMO blog, open losses](https://ftmo.com/en/watch-out-for-open-losses/); [MQL5 blog on prop-firm limits](https://www.mql5.com/en/blogs/post/784416)
- **Multi-manager ("pod") practice:** a soft stop at about 5% drawdown from the high-water mark (capital halved) and a hard stop at about 7.5% (manager cut). Anecdotal forum sources; firms differ. Firms give looser stops to managers with higher Sharpe ratios. — [Wall Street Oasis](https://www.wallstreetoasis.com/forum/hedge-fund/drawdown-limits-at-mms); [stop-out working paper (eScholarship)](https://escholarship.org/content/qt758637dr/qt758637dr.pdf) (via `risk_sizing_growth.md`) [?]/[P]
- **Fractional Kelly:** never bet more than Kelly; half-Kelly of a haircut Sharpe ratio is the common professional cap. [E for the math, P for the fraction] — via `books_systematic.md`

**What the evidence says about behaviour (why the rules exist)**
- **"Revenge trading" is measurable.** Coval & Shumway (JF 2005), CBOT proprietary traders: traders with morning losses were about 15-16% more likely to take above-average afternoon risk than those with morning gains. They placed more and larger trades, and accounted for 38% of price-setting trades by market makers. Their price impact reversed quickly, and other traders treated them as noise and traded against them. [E, one market, peer-reviewed] — [IDEAS](https://ideas.repec.org/a/bla/jfinan/v60y2005i1p1-34.html); [CFA Institute digest](https://rpc.cfainstitute.org/en/research/cfa-digest/2005/11/do-behavioral-biases-affect-prices-digest-summary)
- **The opposite also occurs:** Frino et al. (2008) find a house-money effect (more risk after gains, less after losses). Both biases are outcome-dependent changes of risk that a rule can block. This came from a search summary of later work citing Coval & Shumway; the citing paper was not identified with certainty (one candidate in the same results is ["Do Losses Linger?"](https://www.nuff.ox.ac.uk/Users/MurphyA/Do%20Losses%20Linger.pdf)), and Frino et al. was not read. [P]
- **Most active traders lose:** 97% of persistent Brazilian day traders lost money. — [IDEAS](https://ideas.repec.org/p/fgv/eesptd/525.html) [E for that market]
- **Rules beat judgment in general, but override evidence is thin;** systematic vs discretionary fund comparisons are mixed by asset class (Harvey et al., "Man vs Machine"). — [Harvey et al. (PDF)](https://people.duke.edu/~charvey/Research/Published_Papers/P130_Man_vs_machine.pdf) (via `risk_sizing_growth.md`) [P]

**What the evidence says about stops and loss limits as return tools**
- **Kaminski & Lo (Journal of Financial Markets 18, 2014):** if prices follow a random walk, stop-loss rules lower expected return; they can add value when returns show momentum or regime-switching. Their benchmark is expected return, not risk. A later paper (Vanstone) argues there is no practical evidence that this can be exploited. — [IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html); [MIT DSpace](https://dspace.mit.edu/handle/1721.1/114876) [E for the theory]
- **Local:** price stops in the core and the drawdown brake failed (charter §3). Ladders with a 1-day time stop (selling after a fall) lose, median t −4.23 (`zero_fee_edge.md`). [N] for stops as alpha on this bot.

**How open-source bots encode the rules (the "rule bots" of the field)**
- **Freqtrade "protections"** (built-in circuit breakers):
  - `StoplossGuard` halts after N stop-losses within a window;
  - `MaxDrawdown` halts once a drawdown threshold is reached;
  - `LowProfitPairs` locks pairs with low profit;
  - `CooldownPeriod` waits after an exit before re-entering.
  - They should be enabled the same way in backtest and hyperopt.
  - — [protections.md (GitHub)](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md) (via `frameworks_pro_practice.md`)
- **Hummingbot kill switch:** `kill_switch_rate` stops the bot when its Return % reaches a threshold; a negative value acts as a stop loss and a positive one as a stop gain. The docs example uses −5.0; one community user reports −2 to −3. Key names differ by version (`kill_switch_mode` vs `kill_switch_enabled`). — [Hummingbot docs, Kill Switch](https://hummingbot.org/client/global-configs/kill-switch/); [Hummingbot academy](https://hummingbot.org/academy-content/commands-and-configs---part-2/)
- **Exchanges run kill switches as a standard risk control** (CME Globex, Cboe), which is the institutional template for a one-button halt. — [CME Group, Kill Switch](https://www.cmegroup.com/tools-information/webhelp/globex-credit-controls/Content/Kill-Switch.html); [Cboe risk controls](https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-cboe-futures-exchange-risk-management-specification/risk-controls-summary/kill-switch-control)

### Inferences
**How this bot should encode each pro rule (design sketch for V0.11 rule bots)**

| Pro rule | Bot form | Trigger and action | Applies to | Evidence for the rule | Cost to measure |
|---|---|---|---|---|---|
| Risk ≤1-2% per trade | `risk_at_stop` gate | Before any sleeve order: (entry − stop or worst case) × size ≤ k% of equity, where k is set per account size; block or shrink to zero (lots cannot shrink) | sleeves, manual trades | behaviour [E]; optimum [?] | trades blocked per year; CVaR change (H10) |
| 6% monthly stop | monthly loss budget | New sleeve entries stop for the month when realized + open sleeve losses reach the budget | sleeves | [?] | H7 replay |
| Max daily loss (FTMO 5%) | exists (`max_day_loss_pct=5`) | Equity-based, *including open positions and resting orders*, reset at 00:00 UTC; freeze new entries, never block protective sells | sleeves, envelope | business rule [?] | H7 replay (firing rate, cost) |
| Soft/hard drawdown stop (pods 5%/7.5%) | exists (`max_dd_pct=20`, `strike_days=3`) | Tiered: at a soft level halve authority, at a hard level freeze and require review; scale the levels by measured volatility and forward Sharpe | sleeves; the core only by owner decision | [?]/[P] | H7 |
| No revenge trading | loss-streak cooldown | After N losing sleeve trades or a loss day, no new entries for T hours (`StoplossGuard`/`CooldownPeriod` analog) | sleeves | Coval-Shumway [E] (humans) | H6 |
| No revenge tinkering (the developer's version) | change freeze after losses | After a losing week, any parameter or rule change that raises risk needs the 24-hour wait plus a PREREG entry; logged with the triggering loss | development process | Coval-Shumway by analogy; bot's own hyperopt failure (charter §3) | count of blocked changes |
| No averaging down | inventory cap | Sleeve inventory ≤ a fixed number of lots; no new dip lots while the core's trend state is "out" unless pre-registered | ladder and crash-buy sleeves | martingale arithmetic; local ladders' 21-23% drawdowns | H4 |
| Kill switch | exists in parts | One global halt: cancel and freeze new orders, keep protective orders; auto-trigger on order bursts, venue failures, fee change | all | industry standard | none (safety) |
| Operator cooling-off | exists for risk-raising changes | Manual risk-raising overrides wait 24 h; every override logged and scored against the bot | operator | `risk_sizing_growth.md` Q6 | override P&L vs bot |

- **Rule firing must be cheap and rare.** A 5% daily-loss freeze on a fully exposed BTC position sits at about 1.6-2.1 daily σ (5% ÷ 2.4-3.1%, my arithmetic), so with fat tails it would fire many times a year on the core. That is why the bot applies it to sleeves, and why fixed % limits should become volatility-scaled limits (k × σ of the current exposure). H7 measures this.
- **A bot cannot "feel" revenge, but it has three analogues:** (1) a sleeve that adds size after losses (martingale DCA "safety orders"); (2) the developer or the AI supervisor changing rules after a bad week; (3) the operator overriding after a loss. The Coval-Shumway result justifies blocking all three. Only (1) is a market test; (2) and (3) are process rules.
- **Pre-commitment beats willpower, but it has a price.** Every rule bot should log what it blocked and the counterfactual P&L, so each rule's insurance cost is known (the same principle as the sibling's `event_guard` recommendation).

### Gaps
- No study was found that tests whether daily loss limits or loss-streak cooldowns improve the long-run returns of systematic (non-human) strategies.
- Van Tharp's position-sizing material and Douglas's trading-psychology books were not reached (search budget). No claims from them are made here.
- Freqtrade's exact protection parameters (lookback, trade limit, stop duration) were not re-read in this session (freqtrade.io unreachable); the local note read them from the GitHub docs.

---

## Candidate hypotheses

All tests are screening on history (the held-out year is in-sample now; charter §6). Proof is a forward shadow from the vault (2026-12-13 onward). Every variant counts in the experiment counter. Pass criteria are fixed before any run.

| id | idea | source(s) | evidence grade | what it requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| tricks_lore-H1 | **Round-number crossing dynamics on BTC (Osler mechanism).** When price first touches a round level (multiples of 1,000 USD; separately 5,000 and 10,000) after ≥24 h away, the next 5-240 minutes show (a) reversal on touch-and-fail and (b) acceleration after a clean break, versus placebo levels. Use only as execution information (where to rest orders), never as a direction sleeve. | Osler JF 2003 and SR 150 (FX); Urquhart 2017; Lee & Seong 2019; Fonseca et al. 2019 | [E] FX mechanism; [?] BTC intraday; [N] daily returns | none | yes | Bitstamp and Binance 1-minute data, 2017-2026 (after futures listing; clustering fell after it). Events: first touch of K×1000 after ≥24 h away. **Metric:** mean signed return 5/15/60/240 min after touch, split into "break" (close beyond by ≥0.2% within 15 min) and "fail". **Base rate:** the same statistics at placebo levels K×1000 + 370 and + 630 (fixed in advance). **Pass:** the difference against placebo has HAC t > 2 on both venues and in both 2017-2021 and 2022-2026, after a 2.6 bp per side slippage model. Expected to fail or to be tiny. Holm across H1, H2 and H8. Must be checked against the failed 292-minute-rule family: it is level-based, not change-based, so it is materially different. |
| tricks_lore-H2 | **Round-number-aware limit placement for core maker orders.** For sells, if the planned limit is within x bp above a round level (100/500/1000 USD multiples), move it just below the level (in front of the take-profit cluster); for buys, move it just above round levels. No change to timing or size. | Osler 2003 (take-profit clusters at round numbers); Urquhart 2017; Mbanga 2019 | [P] (FX), [?] BTC | none for the history screen; forward CEX.IO fill logs for proof | yes (screen) / no (proof) | Bitstamp and CEX.IO `alt_day` bid/ask where available; Binance 1-minute highs and lows, 2018-2026. **Metric:** probability that the price trades through a level L within 4 h, for L just below a round number versus exactly at it versus just above it (the "touch-to-trade-through" asymmetry), and the implied fill-rate gain for V7ns's actual decision prices (frozen decisions, ≈137+ target changes). **Benchmark:** current maker-first at the decision price. **Pass:** trade-through probability just below round levels exceeds that exactly at the level by ≥5 percentage points, bootstrap p < 0.05, same sign in 2018-2021 and 2022-2026; implementation shortfall not worse. Then forward: tag CEX.IO fills by distance to round levels (≥8 weeks). |
| tricks_lore-H3 | **Liquidation-conditioned crash-buy.** The −4%-in-60-minutes crash-buy bounces more when the drop coincides with a Binance OI flush (forced selling) than when OI is flat or rising (information). Trade only flush-drops with idle USD; exit at +1% or after 240 min (rule frozen from `zero_fee_edge.md`, no new parameters). | Local crash-buy near-miss (`zero_fee_edge.md`); arXiv 2607.27070 (OI-inferred liquidations); Osler SR 150 (stop cascades); CF Benchmarks washouts | [P] | none (Binance metrics 5-minute OI from 2020-09; Bitstamp minutes) | yes | 2020-09 to 2026-12. **Flush:** 60-min OI change below its expanding-window 5th percentile together with the −4% drop (threshold fixed in advance). **Metric:** mean trade return and excess return over hold per trade for flush vs non-flush drops; sleeve excess %/yr at 0%, 0.10% and 0.25% cost. **Benchmark:** the unconditional crash-buy and hold. **Pass:** flush-drop mean return > non-flush with bootstrap p < 0.05, positive at 0.10% cost, and positive in 2024-2026 (post-ETF). Report n (expected small: tens of events). If n < 15, go straight to forward shadow with weight 0. Must not delay core sells (that is derivatives_positioning-H6). |
| tricks_lore-H4 | **"Buy the dip only in an uptrend."** Gate the crash-buy and the wide no-stop ladder to days when V7ns is long (or BTC is above its 200-day average, fixed in advance as the alternative), so no dip lots are bought in downtrends. | Practitioner lore ("buy dips in bull markets"); local: ladders "earn most in up-trends", lose 22-42% in 2026; Kogan et al. 2024 (crypto retail is momentum) | [?] (as a gate); [P] (local pattern) | none | yes | Bitstamp minutes and frozen V7ns states, 2014-2026. Rules frozen as in `zero_fee_edge.md` (crash-buy; ladder EMA-1440, g 2%, K 5). **Metric:** sleeve excess %/yr, max drawdown, CVaR 5% of the account. **Benchmark:** the ungated rule and hold. **Pass:** gated excess ≥ ungated in both 2014-2021 and 2022-2026, max drawdown at least 30% smaller, and the excess t not lower. Count it in the same family as the failed regime-gated grid (RG 8, REG 2); expected prior is low because gating to sideways lowered returns in 10/10 tests. |
| tricks_lore-H5 | **Deposit-deployment horse race, measured by terminal wealth (not IRR).** Compare (a) invest each deposit at once at V7ns's current target, in whole lots (today's rule), (b) DCA of each deposit over 4 weeks, (c) buy-the-dip (hold the deposit until BTC is ≥X% below its 52-week high; X fixed at 20% and 40%), (d) value averaging (target path +deposit per month). Goal: set the deposit policy and retire DCA lore. | Maggiulli; Alpha Architect; Stevens "Buy the dip?"; Hayley (IRR bias); Bull Bitcoin and Live Bitcoin News (lump sum vs DCA); onchain_valuation-H5 | [E] equities / [P] BTC / [?] VA | none (synthetic monthly deposits) | yes | Bitstamp daily, 2014-2026, monthly deposit of 50 USD into a simulated account running V7ns. **Metric:** terminal wealth and time-weighted return, max drawdown, BTC held. **Benchmark:** (a). **Base rate:** the share of rolling 4-year start dates where each policy beats (a). **Pass for any alternative:** beats (a) in ≥70% of start dates AND lower max drawdown, in both halves. Expected: none passes, so (a) stays. Same family as onchain_valuation-H5. |
| tricks_lore-H6 | **Loss-streak cooldown for sleeves (StoplossGuard/CooldownPeriod analog).** After N = 3 losing sleeve trades within 7 days, no new sleeve entries for 72 h. Works only if sleeve losses cluster. | Coval & Shumway 2005; Freqtrade protections; Hummingbot kill switch; Elder | [?] for systematic sleeves | none | yes | Trade lists from replays of the range-harvest sleeve and the crash-buy, 2016-2026. **Step 1:** Wald-Wolfowitz runs test and lag-1 autocorrelation of trade win/loss; if p ≥ 0.10, stop (the cooldown only cuts exposure). **Step 2:** sleeve with vs without the cooldown. **Metric:** Sharpe, CVaR 5%, P&L. **Pass:** runs-test p < 0.05 (losses cluster) AND Sharpe higher with P&L loss ≤10%, in both 2016-2021 and 2022-2026. Parameters fixed in advance (N = 3, 7 days, 72 h); no scan. |
| tricks_lore-H7 | **Audit of the existing envelope limits** (20% drawdown, 5% daily loss, 3 strike days) and a volatility-scaled alternative (daily limit = 2.5 × the current exposure's daily σ from HAR; drawdown soft/hard at 10%/20% as in `risk_sizing_growth.md`). How often would each have fired, and what did each cost or save? | FTMO (5%/10%, floating losses count); pod practice (5%/7.5%); Kaminski & Lo; local drawdown-brake failure | [?]/[P] | none | yes | Replays of the real sleeves (harvest, crash-buy shadow) and of V7ns for reference, 2016-2026, equity marked to market including open positions, reset 00:00 UTC. **Metric:** firing count per year, P&L forgone after each freeze (counterfactual), max drawdown and CVaR. **Benchmark:** no limits. **Pass for keeping a limit as is:** it fires ≤3 times a year and costs ≤1 CAGR point of the sleeve, or it cuts sleeve max drawdown by ≥25%. Otherwise switch to the volatility-scaled version if that one meets the criterion. This is a calibration, not an alpha test. |
| tricks_lore-H8 | **Distance to a big round number as a volatility regressor.** Realized volatility is higher when price is within 1% of a 5,000/10,000 USD level (stop and take-profit clusters, option strikes cluster at round numbers). Add to HAR. | Osler 2003 (stops beyond round levels cause cascades); Lee & Seong 2019 (barriers at 1,000/10,000); Zeng & Li (clustering rises with uncertainty) | [?] | none | yes | Bitstamp 5-minute RV, 2017-2026. HAR refit every 90 days walking forward. **Loss:** QLIKE for next-day RV. **Benchmark:** `mag_1d_cal` HAR. **Pass:** Diebold-Mariano p < 0.05 / k (Holm with H1 and H2), same sign in 2017-2021 and 2022-2026. If it passes, use only in the sizing and execution modules. |
| tricks_lore-H9 | **"Monday Asia open dump" (retire or confirm).** BTC return from Sunday 22:00 to Monday 02:00 UTC is negative on average. | Trader lore; Padysak & Vojtko (early-UTC weakness, via seasonality note); Xu 2025 (no Monday effect) | [?] | none | yes | Bitstamp 1-minute data, 2017-2026. **Metric:** mean 4-hour return in the window. **Base rate:** the same 4-hour window on other days, and all 4-hour windows. **Pass:** HAC t < −2 in both 2017-2021 and 2022-2026. Expected to fail; put it in the seasonality Holm family (no grid scan) and use the result to retire the lore. |
| tricks_lore-H10 | **Risk-at-stop gate for sleeves by account size.** Block any sleeve order whose worst-case loss at its stop (or at a −20% gap for no-stop sleeves) exceeds 1% (Elder variant 2%) of equity. Measure what it blocks at 85, 250 and 1,000 USD. | Elder 2%/6%; FTMO; minimum order arithmetic (this note) | [?] (optimality); [E] (behavioural reason) | none (deposits for the 250 and 1,000 USD cases are simulated) | yes | Sleeve replays 2016-2026 at 85, 250 and 1,000 USD with the 0.00026 BTC minimum and lot rounding. **Metric:** share of trades blocked, sleeve P&L, CVaR 5% and worst month of the account. **Benchmark:** no gate. **Pass (to make it a money rule):** CVaR 5% of the account improves by ≥20% with P&L loss ≤15% at 250 and 1,000 USD. At 85 USD the expected result is that the gate blocks most sleeve trades; that is a finding about account size, not a failure. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| tricks_lore-R1 | **Build the pro risk rules as V0.11 rule bots** (charter §1.3): a `risk_at_stop` gate, a monthly loss budget, an equity-based daily-loss freeze that counts open positions and resting orders and resets at 00:00 UTC, tiered soft/hard drawdown authority, a loss-streak cooldown, an inventory cap for dip-buying sleeves, and one global kill switch (cancel and freeze new orders, keep protective sells). Each logs what it blocked and the counterfactual P&L, so its insurance cost is known. Start in shadow; parameters come from H6, H7 and H10. | rule enforcement / safety | Freqtrade protections; Hummingbot kill switch; FTMO; Elder; pod practice; CME/Cboe kill switches |
| tricks_lore-R2 | **Treat revenge behaviour as three process risks and block all three:** (1) no sleeve may add size after losses (no martingale "safety orders"); (2) after a losing week, any risk-raising change to rules or parameters by the developer or the AI supervisor needs the 24-hour wait plus a PREREG entry; (3) manual risk-raising overrides by the operator wait 24 h and are logged and scored against the bot. | process / governance | Coval & Shumway 2005; Frino et al. (house money); charter §3 (hyperopt without trial counting failed) |
| tricks_lore-R3 | **A lore registry in the glossary and the AI-brain context.** Each trader trick gets a card: claim, grade [E/P/N/?], best source, last local test, and "may be used as a reason: yes/no". Start with the Q2 scorecard. The AI supervisor may not cite [?] or [N] items as reasons for a trade. Extends seasonality_calendar-R4 (CME gap, max pain, Uptober, halving-year, weekend). | learning / AI hygiene | this note Q2; sibling notes |
| tricks_lore-R4 | **Deposit policy:** invest each deposit at once at V7ns's current target, in whole lots, maker-first at the decision price; hold sub-lot remainders as cash until the next rebalance. No DCA, buy-the-dip or value-averaging schedule unless H5 passes. Report performance as time-weighted return and never as IRR or "average cost". | capital / measurement | Hayley (IRR bias); Maggiulli; lump-sum vs DCA studies; `strategy_landscape.md` |
| tricks_lore-R5 | **Small-account execution rules:** rest maker orders at the decision price, never below it for buys; trade only when the target changes by at least one lot; round targets to lots by minimum tracking error (Carver's greedy method) instead of naive rounding; check the fee on every fill and switch off any sleeve whose edge needs 0% the moment the fee changes. | execution | Carver (qoppac 2021); `zero_fee_edge.md`; research_V0.05 smart entry |
| tricks_lore-R6 | **Make loss limits volatility-aware.** Express daily and drawdown limits as multiples of the current exposure's forecast σ (from the HAR model that already works), not as fixed %, so a rule fires on true outliers rather than on ordinary BTC days. Keep fixed-% floors as a backstop. | risk / sizing | Kaminski & Lo (stops cost return under random walk); this note's σ arithmetic; H7 |
| tricks_lore-R7 | **A "do not build" list from trader lore**, kept next to the refusal machine: funding-fade direction trades, OI-divergence direction trades, halving trades, CME-gap trades, sell-in-May switching, grids and ladders as strategies, martingale DCA bots, buy-limits below the decision price, Fear & Greed contrarian rules. Each entry links to its failed test or missing evidence. | strategy hygiene | Q2 scorecard; charter §3 |
| tricks_lore-R8 | **Account-size ladder for rules:** at 85 USD the 1%-risk rule allows a stop of only 3.4-6.5% on one lot, and Carver's minimum capital (about 58-110 USD for the core) says one instrument only. Show on the money page which risk rules and sleeves become valid at 250 and 1,000 USD, so deposits unlock them in order. | capital / roadmap | Carver, *Leveraged Trading*; this note Q3 arithmetic; `roadmap_competitive_product.md` P7 |
| tricks_lore-R9 | **Forward lore record:** log each popular claim that cannot be tested with power on history (Monday Asia dump, round-level rejections, "Uptober", halving-cycle top timing) as a weight-0 forecast with a fixed grading date, scored with the rest of the forecast book. Cheap continuous learning, and it settles arguments with data. | continuous learning / forecasting | seasonality_calendar-R7; charter §6 |
| tricks_lore-R10 | **Verification pass before PREREG:** allow ofdollarsanddata.com, alphaarchitect.com, freqtrade.io, newyorkfed.org and arxiv.org (and rerun the search budget) to confirm exact numbers (Maggiulli's asset and periods, Alpha Architect's −18.7%, Osler's tables, Freqtrade protection parameters), and to read r/algotrading and r/BitcoinMarkets FAQs and Robot Wealth/Concretum crypto posts that could not be reached here. | research process | access limits in this note |
| tricks_lore-R11 | **Library entries:** Urquhart (2017) "Price clustering in Bitcoin"; Osler (2003) "Currency orders and exchange rate dynamics" and SR 150 on stop-loss cascades; Kogan, Makarov, Niessner & Schoar (JFE 2024) "Are cryptos different?"; Coval & Shumway (JF 2005) "Do behavioral biases affect prices?"; Kaminski & Lo (JFM 2014) "When do stop-loss rules stop losses?"; Hayley (JFQA 2014) "Hindsight effects in dollar-weighted returns" and his value-averaging paper; Chague, De-Losso & Giovannetti "Day trading for a living?"; Fonseca, Pacheco & Lobão (2019) psychological barriers; Maggiulli "Even God couldn't beat DCA". | knowledge library | sources cited above |
