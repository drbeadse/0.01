# Sentiment, attention, news and social signals for bitcoin (including LLM-read sentiment)

Scope and method (2026-12-16). This note covers one domain of the "learn the whole field" sweep (charter: `00_charter.md`). It builds on `research_notes/נתונים ומקורות לבוט ביטקוין/macro_sentiment_calendar_evidence.md` and the feed table in `providers_availability.md`, and repeats neither except where a fact is needed for a hypothesis.

**Tool limits in this session (read this first).** The shared WebSearch budget for this turn ran out after one query (the Kristoufek 2013 search). WebFetch then failed with a DNS refusal on `arxiv.org`, `pmc.ncbi.nlm.nih.gov` and `alternative.me`, and the session rule says to stop trying further hosts. So very little new web evidence was retrieved. Each claim carries a provenance tag:
- **[S]**: seen in this session's search results.
- **[EN]**: taken from an earlier repo note, which cites the URL given. Most of those notes were also built from search summaries.
- **[TK]**: from my training knowledge (cutoff June 2026). The URL is the paper's canonical DOI, arXiv or docs link, and the page was **not** reopened this session. Treat every [TK] number as "to verify before a PREREG relies on it". Where my confidence in a detail is only moderate, the line says so.
- **[REPO]**: read from the bot's own code or notes in this repository.

To finish the verification, these hosts need to be allowed: arxiv.org, pmc.ncbi.nlm.nih.gov, alternative.me, doi.org, papers.ssrn.com.

Evidence grades follow charter section 6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence.

What this bot already knows here and does not redo [REPO]: Fear & Greed failed as a direction or sizing signal (round 13 A1 event study at ≤20 and ≥80 with 7- and 30-day horizons; A2 lab rules "V7 ±25%", "buy fear, sell at 60" and "50% floor in fear"; C11 E2 hit rate 48-51%). The RSS news feed is context only and was never tested. Volatility is predictable (HAR / `mag_1d`, vault t = 5.59; DVOL 7-day band). Every direction source failed. Sources: `research_notes/נתונים ומקורות לבוט ביטקוין/bot_current_data_and_findings.md`, `BTC_Bot_Live/app/r13.py`, `BTC_Bot_Live/app/news.py`.

---

## Q1. Which sentiment and attention measures predict returns or volatility out of sample, and at what horizon?

### Takeaway
After about 13 years of studies, attention measures (Google searches, Wikipedia views, tweet counts) are robustly tied to volatility and volume, and the arrow mostly runs **from market moves to attention**. Return predictability from them is in-sample, sits in the retail-driven 2011-2018 market at weekly horizons, and drops to a coin flip or nothing out of sample. The only use with out-of-sample support is forecasting volatility or volume 1 day to 1 week ahead. Even there, the gain over a HAR model is small or nil. One 2024 study found sentiment did not help ML volatility models beat HAR. For this bot, sentiment and attention belong in the volatility, risk and alert lane, never in the direction lane.

### Cited Findings

**Attention: Google Trends and Wikipedia**
- Kristoufek (Scientific Reports 2013; weekly Google Trends, daily Wikipedia views, 2011-2013) [S]. The correlations with price **levels** are 0.8786 (Google Trends) and 0.8271 (Wikipedia). Causality runs both ways. BTC is cointegrated with the Wikipedia series but not with the Google series. These are levels of two trending series, so the correlations are prone to the spurious-regression problem. Grade **[P]** (in-sample, early market). — [Nature / Sci Rep 3:3415](https://www.nature.com/articles/srep03415); [PubMed 24301322](https://www.pubmed.gov/24301322/)
  - The same paper reports an asymmetry [TK]. Rising interest while the price is above its trend pushes the price further up, and rising interest while it is below trend pushes it further down. In other words, attention amplifies bubbles and busts alike. Grade **[P]**. — [Sci Rep 3:3415](https://www.nature.com/articles/srep03415)
- Kristoufek (PLoS ONE 2015, wavelet coherence, 2011-2014) [TK]. Search interest co-moves with price in both bubble build-ups and busts. Over long horizons the price is tied to usage (trade/exchange activity) and supply, not interest. Grade **[P]**. — [PLoS ONE 10(4): e0123923](https://doi.org/10.1371/journal.pone.0123923)
- Garcia, Tessone, Mavrodiev and Perony (J. R. Soc. Interface 2014, 2009-2013) [TK]. They identify two positive feedback loops behind BTC bubbles: a social loop (search volume → word of mouth → price) and a user-adoption loop. The study is descriptive and in-sample. Grade **[P]**. — [doi:10.1098/rsif.2014.0623](https://doi.org/10.1098/rsif.2014.0623)
- Liu and Tsyvinski (RFS 2021; NBER w24877). A 1-SD rise in BTC Google searches predicts +1.84% the next week, in-sample 2011-2018 [EN]. The RFS version also builds a "negative attention" measure from searches such as "bitcoin hack", which predicts lower returns [TK, moderate confidence in that detail]. Grade **[P]**. — [NBER w24877](https://nber.org/papers/w24877); [RFS doi:10.1093/rfs/hhaa113](https://doi.org/10.1093/rfs/hhaa113)
- Out of sample the return effect decays or vanishes [EN]. A Google-Trends direction model goes from about 4% misclassification in-sample to about 41% out of sample (Rakotomarolahy 2021). Bleher and Dimpfl (2019) find no return predictability at hourly, daily or weekly frequency, while volatility is predictable "to some extent". Grade **[N]** for return direction. — [IOS Press](https://content.iospress.com/articles/model-assisted-statistics-and-applications/mas210530); [Lund WP18-24](https://lup.lub.lu.se/search/files/194855629/WP18_24.pdf)
- Urquhart (Economics Letters 2018) [EN]. Realized volatility and volume drive next-day Google attention, and attention does not predict returns or RV. Byström and Krygier (2018) use Google search pressure to forecast BTC volatility out of sample [EN]. Grade **[E]** that attention and volatility are tightly linked; **[P]** that attention adds out-of-sample volatility forecasts. — [Southampton WP](https://eprints.soton.ac.uk/417756/1/attention_bitcoin_3.pdf); [Lund WP18-24](https://lup.lub.lu.se/search/files/194855629/WP18_24.pdf)
- Guidolin and Ionta (JIFMIM 2026, weekly, 2015-2025, 40 coins) [EN]. A Google-search factor performs well "in an out-of-sample framework" in a cross-sectional sorting design. The BTC-only results were not visible. Grade **[P]**. — [Bocconi IRIS PDF](https://iris.unibocconi.it/retrieve/ca0d5636-301d-4177-b28c-1e88a6b6cdb1/Guidolin%20and%20Ionta%20JIFMIM%202026.pdf)
- Equity origin of the attention idea [TK]:
  - Da, Engelberg and Gao (JF 2011). Abnormal Google search volume predicts higher prices over the next two weeks and a reversal within the year. Attention works as temporary price pressure. Grade **[E]** in equities.
  - Barber and Odean (RFS 2008). Attention-grabbing events (abnormal volume, extreme one-day returns, news) make retail investors net buyers. This is the basis for building **market-internal attention proxies** from volume and trade counts.
  - Sources: [Da-Engelberg-Gao, doi:10.1111/j.1540-6261.2011.01679.x](https://doi.org/10.1111/j.1540-6261.2011.01679.x); [Barber-Odean, doi:10.1093/rfs/hhm079](https://doi.org/10.1093/rfs/hhm079)

**Social media (Twitter/X, forums, StockTwits)**
- Mai, Shan, Bai, Wang and Chiang (J. Management Information Systems 2018, 2012-2014) [TK]. Social-media sentiment predicts BTC returns in-sample. Forum posts carry more information than tweets, and the effect comes mostly from less active users (the "silent majority"). Confidence in the details is moderate. Grade **[P]**. — [doi:10.1080/07421222.2018.1440774](https://doi.org/10.1080/07421222.2018.1440774)
- Kraaijeveld and De Smedt (JIFMIM 2020) [EN]. Twitter sentiment Granger-causes BTC, BCH and LTC returns, and at least 1-14% of the tweets came from bots. Grade **[P]**. — [core.ac.uk PDF](https://core.ac.uk/download/391332344.pdf)
- Shen, Urquhart and Wang (Economics Letters 2019) [EN]. Tweet **counts** predict next-day volume and realized volatility, not returns. Grade **[P]**, consistent with Urquhart. — [IDEAS](https://ideas.repec.org/a/eee/ecolet/v174y2019icp118-122.html)
- Gao, Huang and Wang (2021, hourly) [EN]. Bullish finance-Twitter sentiment foreshadows higher 24-hour return and volatility. In-sample. Grade **[P]**. — [UOW](https://ro.uow.edu.au/test2021/4122)

**News and uncertainty indices**
- Lyócsa, Molnár, Plíhal and Širaňová (J. Economic Dynamics and Control 2020) [TK; earlier note cited it second-hand]. In a HAR-type model of BTC realized volatility, news about exchange hacks and regulation raises volatility, while scheduled macro news has a small effect. This is the published template for a "news-augmented HAR". Grade **[P]**. — [doi:10.1016/j.jedc.2020.103980](https://doi.org/10.1016/j.jedc.2020.103980)
- Bouri and Gupta (Finance Research Letters 2021) [TK, moderate confidence]. An internet-search-based uncertainty measure predicts BTC returns better than a newspaper-based uncertainty index. Mostly in-sample. Grade **[P]**. — [doi:10.1016/j.frl.2019.101398](https://doi.org/10.1016/j.frl.2019.101398)
- Aysan, Demir, Gozgor and Lau (RIBAF 2019) [TK]. The geopolitical-risk index predicts lower BTC returns and higher volatility. In-sample. Grade **[P]**. — [doi:10.1016/j.ribaf.2018.09.011](https://doi.org/10.1016/j.ribaf.2018.09.011)
- Lucey, Vigne, Yarovaya and Wang (FRL 2022) [TK]. They build weekly Cryptocurrency Uncertainty indices (policy and price) from news counts. This paper constructs an index and does not test return prediction. — [doi:10.1016/j.frl.2021.102147](https://doi.org/10.1016/j.frl.2021.102147)
- Damjanović and Drenovak (2023) [EN] find a negative relation between online-news sentiment and BTC returns. Grade **[P]**. — [EconPapers](https://econpapers.repec.org/RePEc:vrs:ecothe:v:61:y:2023:i:2:p:121-144:n:6)

**Survey sentiment and Fear & Greed**
- Anamika, Chakraborty and Subramaniam (J. Behavioral Finance 2023) [TK, moderate confidence in the details]. They use survey-based investor sentiment toward bitcoin (Sentix, a paid data set) and find bullish sentiment goes with higher subsequent BTC prices. In-sample. Grade **[P]**. The data are not free. — [doi:10.1080/15427560.2021.1950723](https://doi.org/10.1080/15427560.2021.1950723)
- Fear & Greed: Granger causality in a one-year weekly in-sample window (Cavalheiro et al. 2024), and 1-week to 1-month coherence in a wavelet study (Albrecht 2025) [EN]. The bot's own round 13 and C11 tests failed for direction and for sizing [REPO]. Grade **[N]** for this bot's direction use. — [IDEAS](https://ideas.repec.org/a/eme/rbfpps/rbf-08-2023-0224.html); [CUNI PDF](https://journal.fsv.cuni.cz/storage/1548_attachment.pdf)
- Volatility models: Brauneis and Sahiner (Asia-Pacific Financial Markets, 2024) [EN]. Five ML models improve on HAR, and sentiment did not help. This is the most direct test of "does sentiment add to a volatility forecast" for crypto. Grade **[N]**, from a single study. — [Springer](https://link.springer.com/article/10.1007/s10690-024-09510-6)

### Inferences
- **Horizon map.**
  - Attention and social volume → next-day to one-week volume and RV. This is the best-supported link, but much of it duplicates lagged RV and volume, which HAR already uses.
  - Returns → weekly, 2011-2018 only, gone out of sample.
  - Fear & Greed → no edge for this bot.
  - News-event classes (hacks, regulation, exchange failure) → next-day RV.
- **Why the return effect decayed.** Most results come from a pre-2018, retail-dominated market. After the ETFs, flows are institutional and US-hours, and attention data now lag price (Urquhart). A McLean-Pontiff style decay is the expected baseline.
- **The right test** is not "does attention predict RV" (it does, because it is a proxy for RV). It is "does attention **orthogonal to past RV and volume** improve on the bot's HAR/`mag_1d`". No paper found tests exactly this for BTC after 2020.
- **A materially new angle that can be tested now.** Market-internal attention proxies in the Barber-Odean spirit: abnormal volume, abnormal **Binance trade count** and falling average trade size, which point to retail inflow. These can be built from data already allowed here. Binance spot klines from `data.binance.vision` include number of trades and taker-buy volume per bar [TK about the file format]. Local Bitstamp bars have volume (`vs`), but `n_trade` there counts minutes that traded, not trades [REPO: `app/histstore.py` L10], so it saturates in later years. None of the external attention series (Google, Wikipedia, X) is in the charter's test data.
- **Fit to the bot.** None of this depends on account size. At 85 USD, with a 0.00026 BTC minimum order (about 13-25 USD), a position is only about 3-6 order units, so a "cut 25% when risk is high" rule moves about one unit. Risk modulation from sentiment can only be expressed meaningfully at 250-1,000 USD.

### Gaps
- No 2022-2026 out-of-sample study of Google Trends, Wikipedia or X attention for BTC returns or volatility was found. The search budget ran out, so this is "not searched enough", not "does not exist".
- The exact coefficients, samples and whether results are in- or out-of-sample were not verified for Lyócsa 2020, Bouri-Gupta 2021, Anamika 2023, Mai 2018 or the RFS version of Liu-Tsyvinski (all [TK]).
- No study reports a sentiment signal for BTC **after costs** with a held-out period after publication.

---

## Q2. LLM-based news and social sentiment for crypto (2023-2026): rigorous results against hype, and the look-ahead and leakage pitfalls

### Takeaway
The cleanest evidence that LLM-read news predicts returns out of sample (after the model's training cutoff) is for **equities**, at next-day horizons, and concentrated in small, slow-to-react stocks. For BTC, the published LLM results use curated events, short windows or periods inside the model's training data, so leakage cannot be ruled out. Live tournaments (Alpha Arena) showed large losses. Leakage dominates everything else: models memorize prices and events, effective cutoffs differ from the stated ones, headlines get edited and timestamps lag. A clean BTC test is possible only on headlines **collected forward and scored live** by a pinned model. The plausible role for an LLM here is event classification for volatility and tail flags and for ops context, not direction.

### Cited Findings

**Equities: the rigorous core**
- Lopez-Lira and Tang ("Can ChatGPT Forecast Stock Price Movements?", 2023) [TK]. ChatGPT good/bad/unknown scores on headlines predict next-day US stock returns in a window after the training cutoff (late 2021 to 2022). The effect is stronger for small stocks and bad news, and older or smaller models (BERT-class, early GPT) do much worse. Grade **[P]** for equities: a short post-cutoff sample, before costs. — [arXiv 2304.07619](https://arxiv.org/abs/2304.07619)
- Kirtac and Germano ("Sentiment trading with large language models", FRL 2024) [TK, moderate confidence in the number]. A long-short strategy on OPT-based news sentiment reports a Sharpe ratio of about 3, beating FinBERT and the Loughran-McDonald dictionary. US equities, cross-sectional. Grade **[P]**. — [doi:10.1016/j.frl.2024.105227](https://doi.org/10.1016/j.frl.2024.105227)
- An LLM-enhanced momentum strategy beat its benchmark **after** the model's pre-training cutoff. Equities, not BTC [EN]. Grade **[P]**. — [arXiv 2510.26228](https://arxiv.org/html/2510.26228v1)

**Look-ahead, memorization and leakage**
- Lopez-Lira, Tang and Zhu ("The Memorization Problem: Can We Trust LLMs' Economic Forecasts?", 2025) [TK]. LLMs can recall exact pre-cutoff values of macro series and market index levels. Telling them to ignore what they know does not stop it, so "forecasts" inside the training window can be recall. Grade **[E]** as a direct demonstration. — [arXiv 2504.14765](https://arxiv.org/abs/2504.14765)
- Glasserman and Lin (2023) [TK, moderate confidence in the details]. Comparing GPT sentiment on original and company-anonymized headlines, they report a "distraction" effect: the model's general knowledge of the firm can hurt as well as leak. Leakage is not simply a one-way upward bias. Grade **[P]**. — [arXiv 2309.17322](https://arxiv.org/abs/2309.17322)
- Sarkar and Vafa ("Lookahead Bias in Pretrained Language Models", 2024) [TK]. They document look-ahead bias in pretrained LMs used for financial prediction. Grade **[P]**. — [SSRN 4754678](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4754678)
- He, Lv, Manela and Wu ("Chronologically Consistent Large Language Models", 2025) [TK, moderate confidence]. They train models only on text available up to each date. In their news-return task, performance stays close to unconstrained models, which suggests the look-ahead gain was modest **there**. This is a remedy and a measurement, not a crypto result. Grade **[P]**. — [arXiv 2502.21206](https://arxiv.org/abs/2502.21206)
- "Profit Mirage" (2025) [TK, moderate confidence]. LLM trading agents' backtest edge shrinks or disappears in windows after the knowledge cutoff. The paper proposes a leakage benchmark and fact-only or counterfactual evaluation. Grade **[P]**. — [arXiv 2510.07920](https://arxiv.org/abs/2510.07920)
- From the earlier audit notes [EN]:
  - Effective knowledge cutoffs can lie months away from the dates vendors state ([arXiv 2611.06808](https://arxiv.org/pdf/2611.06808)).
  - Agents fed historical news without a modelled ingestion lag show inflated backtests ([arXiv 2605.19337](https://arxiv.org/html/2605.19337v1)).
  - Look-Ahead-Bench is a benchmark for point-in-time LLMs ([arXiv 2601.13770](https://arxiv.org/pdf/2601.13770)), and StockBench evaluates only after model cutoffs ([arXiv 2510.02209](https://arxiv.org/html/2510.02209v1)).
  - FINSABER: LLM-strategy advantages "deteriorate significantly" over 20 years and 100+ stocks ([arXiv 2505.07078](https://arxiv.org/abs/2505.07078)).
  - Fabricated, credible-looking news steered LLM trading decisions in 62% of cases, against 14% for explicit prompt injection ([arXiv 2610.26438](https://arxiv.org/pdf/2610.26438)).

**Crypto-specific LLM and NLP results**
- A context-aware LM reports 89.6% accuracy on 227 **curated** "impactful" BTC news events. The curation implies selection and look-ahead. Grade **[?]** for trading use [EN]. — [arXiv 2502.14897](https://arxiv.org/html/2502.14897v2)
- BERT sentiment from news, Reddit and Twitter helps "when models are considered collectively, but not for every individual model" (Ider and Lessmann). Zero-shot BART bullish/bearish signals reportedly improve Sharpe (Gurgul, Lessmann and Härdle preprint; cost handling unverified). Grade **[P]** [EN]. — [arXiv 2204.05781](https://arxiv.org/abs/2204.05781); [arXiv 2311.14759](https://arxiv.org/abs/2311.14759)
- CryptoTrade (Li et al., EMNLP 2024) [TK, moderate confidence in the details]. A GPT-4 reflective agent combines on-chain data and news for zero-shot ETH/BTC/SOL trading. Its 2023-2024 test windows sit inside or near the model's training period, and it did not uniformly beat buy-and-hold. Grade **[P]/[?]**. — [arXiv 2407.09546](https://arxiv.org/abs/2407.09546)
- A 2025 poster uses walk-forward out-of-sample tests with sentiment lagged 0-2 days (CryptExLLM) [EN]. Grade **[P]**. — [IIT poster](https://datasys.cs.iit.edu/publications/2025_eScience-cryptexllm-poster.pdf)
- Alpha Arena season 1 (October to November 2025, live crypto perps, 10,000 USD each) [EN]. Four of six frontier models lost money, and GPT-5 lost about 63%. It was one 17-day run. Grade **[N]** for LLM trade picking. — [GNcrypto](https://www.gncrypto.news/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/); [ForkLog](https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/amp)

**Cheap tooling that fits a 4 GB PC**
- Open models [TK]:
  - VADER: a lexicon, tiny, free.
  - FinBERT: about 110M parameters, financial text.
  - CryptoBERT: trained on crypto social posts with bullish, neutral and bearish labels.
  - All three run on CPU and process a few thousand headlines a day.
  - Sources: [VADER](https://github.com/cjhutto/vaderSentiment); [FinBERT, arXiv 1908.10063](https://arxiv.org/abs/1908.10063); [CryptoBERT model card](https://huggingface.co/ElKulako/cryptobert)
- API scoring [EN]: about 1,000 headlines a day costs roughly 0.38-0.75 USD a month on Haiku with the Batch API. The API host is not on the sandbox allowlist, so scoring must run on the PC. — [providers_availability.md, row 44](https://platform.claude.com/docs/en/about-claude/pricing.md)

### Inferences
- **Why the equity result should not carry over to BTC direction.** The equity LLM edge comes from cross-sectional dispersion and slow diffusion in small caps. BTC is one asset, trades 24/7, is heavily algorithmic and digests crypto headlines within minutes. A daily-bar bot reading RSS an hour late is far behind that. The expected next-day directional IC is near zero, which matches the bot's own null on every direction source.
- **Where an LLM can plausibly add value.**
  - (a) **Event classification** (hack, exchange halt, ban or enforcement, ETF decision, macro surprise), feeding a volatility and tail flag in the Lyócsa sense.
  - (b) **Deduplication and novelty**: whether a story is new or a re-report.
  - (c) Ops and context summaries.
  - The bot's keyword classifier already does (a) crudely. Its "market" kind (crash, surge, liquidation…) **describes moves that already happened** [REPO: `app/news.py` RULES], so it must be excluded from any predictive feature, or reverse causality gets in.
- **Leakage protocol for any LLM-sentiment test** (synthesis of the sources above):
  1. Use only headlines collected live, with a `first_seen_at` timestamp.
  2. Score them at collection time with a pinned model id, temperature 0, a stored prompt hash and the raw output.
  3. Never re-score history with a newer model for evaluation.
  4. Treat any window before the model's cutoff, or before the cutoff plus a safety margin, as contaminated.
  5. Labels start strictly after `first_seen_at` plus the processing lag.

### Gaps
- No peer-reviewed BTC study of LLM news sentiment evaluated strictly after the training cutoff, net of costs, was found. Searching was not possible after the first query.
- Alpha Arena season 2 results and other 2026 live LLM-crypto benchmarks were not checked.
- How fast crypto news is priced (minutes or hours) was not quantified. No intraday event study for crypto headlines was retrieved.

---

## Q3. Contrarian extremes (euphoria or panic) as tail signals: what is the evidence?

### Takeaway
The evidence that **social or survey sentiment extremes** predict BTC tails is weak and mixed. In BTC, attention and euphoria have behaved as **amplifiers** (momentum at 1-4 weeks; attention feeding both bubbles and busts), not as clean contrarian signals. Extreme fear has been followed by very dispersed outcomes. The better-supported "euphoria → crash" evidence comes from **leverage and carry**, not from Fear & Greed or social metrics. The bot's own Fear & Greed extreme-event test failed. The untested and materially different use is **two-sided**: extremes as predictors of volatility and tail *probability*, not of sign.

### Cited Findings
- The bot's round 13 A1 test [REPO]: next 7- and 30-day BTC return after F&G ≤20 or ≥80, minus all days, needing the same sign in 2018-2021 and in 2022 onward. It failed, and the lab rules failed too. Grade **[N]**. — `BTC_Bot_Live/app/r13.py`; [bot findings note](../נתונים%20ומקורות%20לבוט%20ביטקוין/bot_current_data_and_findings.md)
- Composition of Fear & Greed (alternative.me) [TK; the page could not be reopened]:
  - Volatility 25% and market momentum/volume 25%, so half the index is derived from price.
  - Social media 15%; surveys 15% (paused for a long time); BTC dominance 10%; Google Trends 10%.
  - So an "extreme" largely restates recent trend and volatility, which V7ns (trend) and HAR (volatility) already see.
  - Source: [alternative.me F&G](https://alternative.me/crypto/fear-and-greed-index/)
- Outcomes after extremes [EN]:
  - CryptoSlate (December 2026): earlier extreme-fear episodes produced 90-day returns of both +30% and −21%. Grade **[?]**.
  - A streak-adjusted analysis on an exchange blog: Extreme Greed streaks were followed by large 90-day gains and Extreme Fear by about +5%. That pattern is momentum, not contrarian. Grade **[?]**.
  - Sources: [CryptoSlate](https://cryptoslate.com/bitcoin-fear-sinks-to-near-record-lows-but-history-shows-buying-the-panic-could-backfire/); [KuCoin blog](https://www.kucoin.com/blog/what-happens-when-the-crypto-fear-greed-index-hits-extreme-fear)
- Leverage as the euphoria measure that works [EN]. High crypto carry predicts crashes, and a rising carry goes with a rising price of crash insurance (BIS WP 1087, Management Science). Grade **[P]**, close to **[E]**. This belongs to the derivatives domain, and funding as a core filter already failed for the bot. — [BIS WP 1087](https://bis.org/publ/work1087.htm)
- Attention amplifies busts too: Kristoufek 2013 and 2015 [S/TK], above. Chen and Hafner (JRFM 2019) [TK]: a StockTwits sentiment index raises the probability of bubble regimes in a crypto index and is tied to volatility. In-sample. Grade **[P]**. — [doi:10.3390/jrfm12020053](https://doi.org/10.3390/jrfm12020053)
- Equity analogues [TK]. Baker and Wurgler (JF 2006): high investor sentiment predicts lower later returns for hard-to-value, speculative stocks, a contrarian effect over months. Grade **[E]** in equities. Da, Engelberg and Gao (2011): attention gives a short-term rise, then reversal. — [doi:10.1111/j.1540-6261.2006.00885.x](https://doi.org/10.1111/j.1540-6261.2006.00885.x); [doi:10.1111/j.1540-6261.2011.01679.x](https://doi.org/10.1111/j.1540-6261.2011.01679.x)
- Practitioner claim [TK]: Santiment markets its crowd-sentiment and social-dominance metrics as contrarian ("prices move against the crowd's expectations"). No out-of-sample statistics were found. Grade **[?]**. — [Santiment Academy, sentiment metrics](https://academy.santiment.net/metrics/sentiment-metrics/)

### Inferences
- **Sign is unreliable, size is not.** Every study that finds an effect of attention or social volume on |return| or RV points the same way (higher), while the sign effects conflict. Extremes should be tested as **two-sided volatility and tail-probability inputs**.
- **Conflict with the core.** For a long-only spot bot whose core is trend-following, a "buy extreme fear" rule fights the core, and the bot's own test already failed. A "cut size in euphoria" rule largely duplicates carry and funding gating, which also failed for the core. So the expected gain is small, and "not found" is a likely and legitimate outcome.
- **What can be tested now** (market-internal, no external feed): euphoria = top-decile 30-day return **and** top-decile abnormal Binance trade count or volume. Test the probability of a ≥15% drawdown within 30 days against the base rate, and against the same-return days **without** the attention spike. This is the clean test of whether attention adds crash information beyond the price trend.
- **The forward-only version** uses F&G, Wikipedia or Google extremes. It needs years to accumulate enough independent extreme episodes (roughly a few per year), so the days-to-verdict will be long.

### Gaps
- No study was found that tests F&G or social extremes against **volatility or drawdown probability** (rather than mean return) for BTC.
- The claim that Google-search peaks mark cycle tops (2017 and 2021) is folklore. No source was retrieved, so it is not used.
- Santiment's own backtests of its contrarian metrics were not retrieved.

---

## Q4. Which free or cheap feeds can a 4 GB Windows PC collect forward, and how is point-in-time correctness kept?

### Takeaway
Almost every useful attention, news and sentiment feed is free and tiny (kilobytes a day). The binding constraints are **point-in-time correctness** and **access**, not compute. Ranked by PIT quality:
1. Wikimedia pageviews: free, daily, stable once published, history from mid-2015.
2. Prediction-market prices (Polymarket, Kalshi): free, PIT by construction.
3. GDELT and CryptoPanic, if logged with first-seen times.
4. alternative.me F&G. The bot collects it today but **overwrites the whole history every 6 hours**, so its archive is not PIT.
5. Google Trends: sampled, renormalized per request, pytrends archived, official API gated.

X and Reddit are effectively closed or paid. Scoring fits the PC with VADER, FinBERT or CryptoBERT on CPU, or costs cents a month via a batch LLM API.

### Cited Findings
- **alternative.me F&G.** `api.alternative.me/fng/?limit=0` is free with no key, daily from about February 2018, with attribution required [EN]. — [providers_availability.md row 39](https://alternative.me/crypto/fear-and-greed-index/)
  - The bot's collector rewrites `fear_greed.csv` from the full API history every 21,600 s [REPO: `BTC_Bot_Live/app/collector.py` L81, L315-319]. If the vendor revises or back-fills, the first-seen values are lost.
- **Google Trends** [EN]:
  - pytrends was archived on 2025-04-17.
  - Google announced an official Trends API alpha on 2025-07-24. Access is by application, it serves a rolling 5-year window, and its values are not scaled 0-100.
  - Historical pulls are renormalized per window, so they are not PIT.
  - Sources: [Google Search Central blog](https://developers.google.com/search/blog/2025/07/trends-api); [Google Trends API page](https://developers.google.com/search/apis/trends)
  - Eichenauer, Indergand, Martínez and Sax (Economic Inquiry 2022) [TK]: Google Trends returns **samples**, so repeated identical queries give different values. They build consistent long series by averaging several draws and chaining overlapping windows. — [doi:10.1111/ecin.13049](https://doi.org/10.1111/ecin.13049)
  - The web interface's resolution depends on the window: daily only for short windows (up to about 9 months), weekly up to 5 years [TK]. — [Google Trends FAQ](https://support.google.com/trends/answer/4365533)
- **Wikimedia pageviews REST API** [TK]:
  - Free, no key; per-article daily counts from 2015-07-01.
  - An `agent=user` filter excludes self-identified spiders. An `automated` agent class was added in 2020 for undeclared bots, so counts before and after 2020 are not quite comparable.
  - Older history exists only as raw pagecount dumps.
  - Published daily counts are not routinely revised, which makes this the most PIT-friendly attention series. A historical backtest on it is legitimate once it is downloaded on the PC.
  - Source: [Wikitech: AQS Pageviews](https://wikitech.wikimedia.org/wiki/Analytics/AQS/Pageviews)
- **GDELT DOC 2.0** [EN]: free, no key, updates every 15 minutes, timeline mode back to 2017. It returns 429 if called more than once per 5 s. — [GDELT blog](https://blog.gdeltproject.org/doc-2-0-updates-1-5-year-searching-and-updated-mobile-interface/); [Jentic summary](https://jentic.com/apis/api.gdeltproject.org/gdelt.md)
- **CryptoPanic** free tier [EN]: 5 requests per second, attribution required, crowd sentiment tags on news items. — [CryptoPanic API plans](https://cryptopanic.com/developers/api/about)
- **Reddit** [EN]: self-service API access closed in November 2025 under the Responsible Builder Policy. — [r/redditdev mirror](https://r.datuan.dev/r/redditdev/comments/1oug31u/introducing_the_responsible_builder_policy_new/npnaxhk/?context=3)
- **X (Twitter)** [TK, prices not re-verified]: read access is paid, with the entry paid tier priced in the low hundreds of USD a month since 2023-2024. That is uneconomic at an 85-1,000 USD account. — [X API products](https://developer.x.com/en/products/x-api)
- **Bluesky** [TK]: a free public firehose via Jetstream (WebSocket JSON). Crypto discussion there is much thinner than on X. — [bluesky-social/jetstream](https://github.com/bluesky-social/jetstream)
- **Prediction markets** [TK]: Polymarket (public market-data API) and Kalshi (US-regulated, public market data) list BTC price-threshold and up/down markets for daily and weekly dates. Their prices are crowd-implied probabilities that are PIT by construction when logged live. No study of their BTC calibration was found. — [Polymarket docs](https://docs.polymarket.com/); [Kalshi docs](https://docs.kalshi.com/)
- **App-store rank as a retail-attention proxy** [TK]: Apple publishes free top-chart RSS/JSON feeds, from which the Coinbase app's rank can be logged forward. Its value as a signal is practitioner folklore. Grade **[?]**. — [Apple RSS generator](https://rss.applemarketingtools.com/)
- **The PIT principle already in the repo** [EN]: keep first-seen copies of every external feature, stamped with `first_seen_at` and a hash of the raw vendor response, because vendors revise and back-fill. "Re-collected for all days" series are not PIT. — `research_notes/נתונים ומקורות לבוט ביטקוין/testing_methodology_data.md` (item 8)
- **Data the sandbox can test now** [REPO]: only market data (Bitstamp minutes and derived frames with volume; Binance BTCUSDT minutes in `alt_day` from 2017-08; CEX.IO bid/ask; `data.binance.vision` downloads). No external sentiment series is available here. F&G tests ran on the user's PC (round 13). — `00_charter.md` section 4; `BTC_Bot_Live/app/histstore.py`

### Inferences
- **Feed plan for a 4 GB PC** (all weight 0, forward only, append-only):
  1. F&G changed to an append-only first-seen log.
  2. Wikipedia daily views for "Bitcoin" (English plus a few other languages) and "Cryptocurrency".
  3. GDELT timeline volume and tone for "bitcoin".
  4. CryptoPanic posts with votes.
  5. The existing RSS log, with first-seen times and a novelty/dedup key.
  6. Polymarket and Kalshi BTC market snapshots once or twice a day.
  7. The Apple top-chart rank once a day.
  8. Optionally Google Trends weekly via the official API, if access is granted, or snapshot pulls with several draws.

  Total storage is well under 10 MB a year, and CPU use is negligible.
- **Scoring on the PC.** VADER and CryptoBERT on CPU are enough for a sentiment score. Avoid local 7B LLMs on 4 GB of RAM. For event classification, a batch LLM API costs cents a month and keeps the PC light.
- **PIT rules to enforce in code** (a candidate rule bot for V0.11):
  - Every row carries `first_seen_at` (UTC, the bot's clock), the source URL and query, the raw-response hash and the schema/model version.
  - Features may use only rows with `first_seen_at` ≤ decision time.
  - Re-downloaded full histories may be used for exploration only, never for evaluation.
  - Vendor timestamps such as F&G's 00:00 UTC day stamp are never treated as availability times.

### Gaps
- Whether alternative.me ever revised past F&G values could not be checked: the host was blocked and no first-seen archive exists.
- The current Polymarket and Kalshi BTC market catalogue, its liquidity and its API terms were not re-verified.
- The current terms and access status of the official Google Trends API were not re-verified after July 2025.

---

## Candidate hypotheses

Benchmarks follow charter section 6. Profit is measured against V7ns and holding. Prediction is measured against the base rate and the bot's current HAR/`mag_1d` magnitude model, called **HAR** below. Risk is max drawdown and CVaR at a CAGR of at least V7ns minus 1 point. Historical runs are screens only: walk-forward or CPCV, with 2018-2021 and 2022-2025 required to agree. The reserved year is in-sample. The real proof is the forward shadow from the vault dated 2026-12-13. All variants count toward one "sentiment/attention" family under Holm correction.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass) |
|---|---|---|---|---|---|---|
| sentiment_attention_news-H1 | "Residual attention" (log abnormal Binance trade count and volume, orthogonalized to lagged RV and lagged volume) improves next-day and next-7-day RV forecasts over HAR | Shen-Urquhart-Wang 2019; Bleher-Dimpfl 2019; Byström-Krygier 2018; Barber-Odean 2008; against it: Urquhart 2018, Brauneis-Sahiner 2024 | P (N in one ML study) | none (data.binance.vision klines with number of trades) | yes | BTCUSDT daily features from Binance klines 2017-08 to 2025-11. Rolling HAR with and without the residual-attention term. QLIKE and MSE of log RV, Diebold-Mariano against HAR. Pass: DM t ≥ 2 in favour, in both 2018-21 and 2022-25, and QLIKE gain ≥ 2%. Then a forward shadow next to `mag_1d` |
| sentiment_attention_news-H2 | Euphoria with attention as a crash flag: top-decile 30-day return **and** top-decile abnormal trade count/volume raises the chance of a ≥15% drawdown within 30 days, beyond the same-return days without the spike | Da-Engelberg-Gao 2011; Baker-Wurgler 2006; Kristoufek 2013/2015; Chen-Hafner 2019 | P/? | none | yes | Daily BTC 2017-2025 (Bitstamp close plus Binance counts). Conditional P(DD ≥ 15% in 30 days) against the unconditional base rate and against the matched high-return/no-spike group, with a block bootstrap (30-day blocks). Pass: ratio ≥ 1.5 with the CI excluding 1 in both halves. If it passes, a pre-registered V7ns size cap on flag days must improve CVaR at CAGR ≥ V7ns − 1 point |
| sentiment_attention_news-H3 | F&G used **two-sided for volatility**, not direction: abs(F&G − 50) and the 7-day ΔF&G add to HAR for next-7-day RV and for P(abs 7-day return > 2σ) | Alternative.me composition (half price-derived); Shen 2019 by analogy; differs from the failed R13 (direction and sizing) | ? | F&G history (user's PC; collected since 2018) | no | Run on the PC like R13. The same HAR-augmentation test as H1 (DM, QLIKE) and a Brier score for the tail probability against HAR-lognormal. Pass: DM t ≥ 2 in both 2018-21 and 2022+, Brier gain ≥ 3%. Report it as a new use of an already-failed source (counts as a new trial) |
| sentiment_attention_news-H4 | News-shock volatility: daily count of non-reactive severe headlines (hack, exchange halt, ban, regulation, ETF; **excluding** the "market" kind) adds to HAR for next-day RV and next-day abs return | Lyócsa et al. 2020; Auer-Claessens (EN); bot `news.py` | P | forward data (the bot's RSS log with first_seen_at) | no | Needs ≥ 180 days of the forward log. HAR plus a news dummy against HAR: DM on QLIKE, and hit rate of a next-day abs return > 2σ_HAR on shock days against the base rate. Pass: DM t ≥ 2 and a tail ratio ≥ 1.5 (bootstrap CI > 1) |
| sentiment_attention_news-H5 | An LLM event classifier beats the keyword classifier at flagging market-moving news (label: abs return over the next 6 hours > 3σ_HAR, starting after first_seen_at) | Lopez-Lira-Tang 2023 (equities); Lyócsa 2020; leakage literature | ? | forward data plus an LLM API on the PC (pinned model, batch) | no | Score every headline live with both classifiers. After ≥ 60 labelled events: precision, recall and F1 against the label, and false alarms per week. Pass: LLM F1 ≥ keyword F1 + 0.10, a stable false-alarm rate, and no use of pre-cutoff data |
| sentiment_attention_news-H6 | Control hypothesis, expected to fail: live-scored LLM or CryptoBERT headline sentiment predicts the next-day BTC return sign | Lopez-Lira-Tang (equities only); Ider-Lessmann; Alpha Arena (N); bot's direction nulls | N/P | forward data plus local NLP or an LLM API | no | Forward shadow only, with scores frozen at collection. Spearman IC with the next-day return; shadow long/flat overlay against V7ns and hold. Pass: IC ≥ 0.05 with t ≥ 2 over ≥ 250 days **and** the overlay beats V7ns after spread. Otherwise close the direction lane for text |
| sentiment_attention_news-H7 | Wikipedia pageviews (Bitcoin, several languages, agent=user) as residual attention: adds to HAR for next-7-day RV; next-week return sign as a secondary (expected null) | Kristoufek 2013 (S); Wikimedia API | P | PC download (wikimedia.org not on the sandbox allowlist); history from 2015-07 is PIT-stable | no | Download on the PC once, then the same protocol as H1 at weekly frequency, 2016-2025. Pass: DM t ≥ 2 in both 2016-21 and 2022-25. The return-sign test needs a Holm-adjusted p < 0.05 to count |
| sentiment_attention_news-H8 | Google Trends weekly residual attention adds to HAR for next-week RV | Liu-Tsyvinski; Bleher-Dimpfl; Eichenauer et al. 2022 | P | PC pulls (official API or several sampled draws); forward snapshots for PIT | no | Historical (non-PIT, exploratory only): average ≥ 5 draws per window following Eichenauer, then the same as H7. Evaluation only on forward first-seen snapshots after ≥ 2 years |
| sentiment_attention_news-H9 | Prediction-market BTC probabilities (Polymarket or Kalshi daily and weekly thresholds) are better calibrated for tail moves than HAR-lognormal probabilities, so they can act as a tail-risk input | General prediction-market literature (not BTC-tested); outside the box | ? | forward data (PC, public APIs) | no | Log the mid-probabilities of every BTC threshold market twice a day. After ≥ 100 resolved markets: Brier score and calibration curve against HAR-lognormal and the base rate. Pass: Brier gain ≥ 5% with a bootstrap CI excluding 0 |
| sentiment_attention_news-H10 | Retail-attention proxy from the Coinbase app's top-chart rank (top 20) flags a higher 30-day RV and drawdown probability | Practitioner folklore; Barber-Odean logic | ? | forward data (Apple RSS on the PC) | no | Daily rank log. After ≥ 2 years, or ≥ 4 independent top-20 episodes: P(DD ≥ 15% in 30 days) and the RV ratio against the base rate. Pass: as in H2. Low priority (slow verdict) |
| sentiment_attention_news-H11 | Attention-amplified trend: V7ns daily returns are higher when residual attention is rising (an attention-momentum interaction), so attention can scale exposure | Liu-Tsyvinski 2021; Kristoufek 2015; prior against it: failed F&G sizing and the failed regime switcher | P (low prior) | none | yes | Split V7ns daily P&L 2017-2025 by residual-attention tercile (from H1 features, lagged one day). Difference test with a block bootstrap. Pass: top-minus-bottom difference significant in both halves **and** a pre-registered ±25% exposure tilt improves V7ns Sharpe by ≥ 0.1 with PBO < 0.3. Expected to fail; it is there to close the question |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| sentiment_attention_news-R1 | Change the F&G collector from "rewrite the whole history every 6 h" to an append-only first-seen log (value, vendor timestamp, `first_seen_at`, raw-JSON hash). Keep the rewritten file only as a convenience copy | data / PIT | `BTC_Bot_Live/app/collector.py` L315-319; `testing_methodology_data.md` item 8 |
| sentiment_attention_news-R2 | A data-hygiene rule bot (V0.11) that refuses to let any external sentiment or attention feature into training, evaluation or the board unless every row has `first_seen_at` ≤ decision time, a source/query record and a raw hash. Re-downloaded histories are tagged "exploratory, not evaluable" | rule enforcement / research hygiene | Charter section 1.3; Eichenauer et al. 2022; vendor back-fill note |
| sentiment_attention_news-R3 | LLM-scoring hygiene: pinned model id and stored cutoff date, temperature 0, stored prompt hash and raw output, scoring only at collection time, and no re-scoring of history for evaluation. A leakage-guard bot rejects any backtest window that precedes the model's cutoff plus a margin | ML / research hygiene | Lopez-Lira-Tang-Zhu 2025; Profit Mirage 2025; arXiv 2611.06808; arXiv 2605.19337 |
| sentiment_attention_news-R4 | Treat all external text as untrusted data. The LLM sees headlines only as quoted data, with no tools and a schema-validated output, and it can never change exposure. A "severe event" alert needs ≥ 2 independent outlets, to blunt fabricated news | safety | arXiv 2610.26438; OWASP LLM Top 10 (earlier audit note) |
| sentiment_attention_news-R5 | Architecture: route sentiment, attention and news features only into the volatility, risk and alert lane (`mag_1d`, tail flags, ops). The direction lane stays closed to text and sentiment unless H6 passes forward | architecture | Q1 to Q3 evidence; the bot's direction nulls |
| sentiment_attention_news-R6 | Prefer Wikipedia pageviews over Google Trends as the primary external attention series (free, documented, stable once published). Use Google Trends only as multi-draw snapshots | data | Kristoufek 2013; Eichenauer et al. 2022; Wikimedia AQS docs |
| sentiment_attention_news-R7 | Start the cheap forward collectors now at weight 0 (Wikipedia, GDELT, CryptoPanic, Polymarket/Kalshi, the Apple chart rank, F&G first-seen), so that H3-H10 can reach a verdict. Add their expected days-to-verdict to the existing table, since tail tests need years | learning / data | Charter sections 4 and 6; days-to-verdict table (V0.04) |
| sentiment_attention_news-R8 | On the 4 GB PC use VADER or CryptoBERT on CPU, or batch LLM API calls. Do not run local multi-billion-parameter LLMs | infrastructure | FinBERT / CryptoBERT model cards; providers_availability.md row 44 |
| sentiment_attention_news-R9 | Social and news counts need dedup (one story across many outlets counts once) and bot filtering (1-14% of crypto tweets were bots). Use novelty-weighted counts, not raw volume | data quality | Kraaijeveld-De Smedt 2020 |
| sentiment_attention_news-R10 | Pre-register H1-H11 as one family in PREREG.md with a trial counter and Holm correction. Lexicon against LLM, horizons and thresholds each count as trials | process | Charter section 6 |
| sentiment_attention_news-R11 | Any sentiment input that ever earns weight gets an automatic decay monitor (rolling DM or IC against HAR) and is automatically demoted to weight 0 after N weeks below the bar. Publication and LLM-adoption decay is the expected baseline | continuous learning / self-repair | McLean-Pontiff (charter); Liu-Tsyvinski out-of-sample decay; FINSABER |
| sentiment_attention_news-R12 | At 85 USD the minimum order (0.00026 BTC) leaves only about 3-6 units, so sentiment-based size modulation cannot be expressed finely. Schedule any risk-tilt shadow at the 250 and 1,000 USD sizes, where it can matter | sizing / fit | Charter section 4 |
