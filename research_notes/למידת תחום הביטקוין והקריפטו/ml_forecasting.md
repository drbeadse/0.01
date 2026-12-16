# Machine learning, deep learning and LLM agents for crypto forecasting and trading: what really survives out of sample

Written 2026-12-16 for the domain-learning research (charter `00_charter.md`). Scope: ML/DL/LLM/RL for BTC prediction and trading, which results hold up out of sample after costs, and what a small CEX.IO spot bot can actually use.

**Method note.** This session's evidence base is limited, and the report writer should know how:
- The shared WebSearch budget ran out after two queries. Fetches of arxiv.org, aclanthology.org, www.freqtrade.io and publikationen.bibliothek.kit.edu all failed with DNS errors, because those hosts are outside the session's network allowlist. To read full texts, those hosts must be allowed in the session's network settings.
- Findings marked **(new, search summary)** come from this session's two searches. They are search-engine summaries of abstracts, not full papers.
- Findings marked **(carried)** come from sources already cited in earlier repo notes: `research_notes/קידום הבוט למטרה העיקרית/learning_systems.md`, `research_notes/ביקורת מלאה של הבוט והמערכת/web_forecasting_ai_execution.md`, and the parallel notes in this folder (`books_systematic.md`, `sentiment_attention_news.md`, `multi_asset.md`). Those notes were themselves mostly built from search snippets. I re-cite their URLs here so this note stands on its own, but I did not re-read those pages.
- Findings marked **(repo)** come from the bot's own pre-registered research results.
- Grades follow charter section 6: **[E]** out of sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence.

## Q1. Which ML/DL methods show out-of-sample, after-cost predictability for BTC at daily or intraday horizons? Effect sizes?

### Takeaway
I found no source showing that ML or DL forecasts **BTC's own direction** profitably out of sample after costs. Honest tests cluster at 51-54% hit rates. Intraday gross edges disappear once costs are counted, and the bot's own models (gbm28 52.6%, analog2 51.2%) failed against the base rate. The after-cost ML results that do survive are **cross-sectional and long-short** across many coins: Jaquart et al. 2022 report an out-of-sample Sharpe of about 3.2 after costs. The authors attribute much of that edge to short-term reversal, which sits mostly in small, illiquid coins. Neither condition applies to a long-only BTC spot bot. Second moments (volatility, ranges, tails) are the one area where ML adds value over simple baselines, and even there the gains are modest and inconsistent.

### Cited Findings
**Daily horizon, cross-section of coins (the strongest pro-ML evidence)**
- Jaquart, Köpke and Weinhardt (J. Finance and Data Science, Nov 2022), on daily prediction for a broad coin universe:
  - A long-short portfolio built on LSTM and GRU ensemble predictions earns an annualized out-of-sample Sharpe ratio of **3.23 (LSTM) and 3.12 (GRU) after transaction costs**.
  - The authors read this as a challenge to weak-form efficiency, but say "the influence of certain limits to arbitrage cannot be entirely ruled out".
  - Grade **[P]**: out of sample and after costs, but long-short, a single study, and no post-publication decay measured.
  - Sources: (new, search summary) [DOAJ record](https://doaj.org/article/cfc09801314441198e3e1c92a3914e54); [EconBiz record](https://www.econbiz.de/Record/machine-learning-for-cryptocurrency-market-prediction-and-trading/10014433737).
- The same paper's accuracy figures: average daily directional accuracy across the top-100 coins is 52.9%-54.1%, rising to 57.5%-59.5% for the most confident predictions — (carried) [DOAJ](https://doaj.org/article/cfc09801314441198e3e1c92a3914e54) via `learning_systems.md`.
- Jaquart's 2022 KIT dissertation reportedly re-runs this work at a **0.5% transaction cost**. The search returned only the table of contents, so the net figure at that cost is unknown — (new, search summary) [KIT record](https://publikationen.bibliothek.kit.edu/1000153546/149798497). **[?]**
- "Forecasting cryptocurrency returns with machine learning" (Research in International Business and Finance, 2023), on 3,703 coins from 2013 to 2021:
  - Out-of-sample R² is 4.855% and the long-short Sharpe is 1.95.
  - The authors attribute the high R² mainly to the one-day reversal effect.
  - A "7.084% mean daily return" in the summary is implausible as a tradable figure and is likely gross of costs and illiquidity.
  - Grade **[P]**; tradability for a liquid, long-only book is **[?]**.
  - Source: (carried) [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0275531923000314).
- Other ML studies on crypto:
  - A Physica A study of 12 ML models against linear benchmarks for BTC, ETH and XRP finds that changes in correlation give the best out-of-sample predictability — (carried) [Physica A](https://www.sciencedirect.com/science/article/abs/pii/S0378437122002928).
  - A 2025 high-dimensional study (40 features, 8 ML models) finds past alpha, illiquidity and momentum dominate the predictions — (carried) [Pacific-Basin Finance Journal 2025](https://www.sciencedirect.com/science/article/abs/pii/S0927538X25003701).
  - Both are **[P]**. Neither result is shown net of realistic costs.
- The equities benchmark, Gu, Kelly and Xiu (RFS 2020): trees and neural nets beat linear models through nonlinear interactions, and every method agrees on the same dominant signals (momentum, liquidity, volatility) — (carried) [NBER w25398](https://nber.org/papers/w25398).

**BTC alone: direction**
- "The Training Set Delusion" (SSRN 5797242, working paper) uses a strict out-of-sample design. It concludes that almost no ML method reliably forecasts Bitcoin returns (or volatility), and that strong prior results live mainly in the training set. Grade **[N]** for direction. Its volatility claim conflicts with the HAR literature in Q5 — (carried) [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5797242).
- Dissent: Berger (J. Forecasting 2024) finds ML beats econometric benchmarks for Bitcoin returns both in and out of sample. This is statistical accuracy, not after-cost trading, so grade **[P]** — (carried) [Wiley](https://onlinelibrary.wiley.com/doi/10.1002/for.3165).
- A 2026 review of peer-reviewed BTC prediction work: ML and DL "rarely beat simpler benchmarks out of sample", and statistically significant edges often fail to produce economic value after costs. Out-of-sample accuracy sits "broadly in the low-to-mid 50s". Grade **[N]**, review level — (carried, snippet) [arXiv 2606.00071](https://arxiv.org/pdf/2606.00071).
- A multi-timeframe feature-engineering study: a gross **+35.97%** in its 2025 out-of-sample holdout "becomes negligible" after realistic round-trip fees. The authors argue a ROC-AUC near 0.60 is unlikely to give meaningful net returns. Grade **[N]** after costs — (carried) [MDPI Forecasting 8(3):40](https://www.mdpi.com/2571-9394/8/3/40).
- Walk-forward hourly BTC/USDT, 2018-2025, 27 folds, 10 bp costs: 251 out-of-sample trades in total, and many quarterly folds have fewer than 20 trades, so fold-level results are statistically weak. Grade **[P]/[?]** — (carried, snippet) [arXiv 2606.00060](https://arxiv.org/html/2606.00060v1).

**BTC alone: intraday**
- Jaquart, Dann and Weinhardt (JFDS 2021), on 1- to 60-minute horizons:
  - Every model beats a random classifier; RNNs and gradient boosting are best. Technical features matter most, followed by some blockchain and sentiment features.
  - Gross monthly returns reach **up to 39%**, but returns are **negative after transaction costs** because holding periods are so short.
  - The authors conclude their results do not violate market efficiency.
  - Grade **[N]** after costs.
  - Sources: (new, search summary) [KIT record](https://publikationen.bibliothek.kit.edu/1000150665/149388567); [UTM DOAJ mirror](https://libmast.utm.my/Record/doaj.art-05a289397eb14f0db2dae92db4d5c4f6).

**The bot's own models (repo)**
- V0.03, pre-registered:
  - gbm28 (gradient-boosted trees): hold-year skill vs base rate **−0.44%**, t = −0.29, hit rate 52.6%, verdict "not alive".
  - analog2 (100 nearest days by candle shape): −1.53%, t = −1.06, hit rate 51.2%, "not alive".
  - The super-engine grid of 324 minute-level cells found 0 alive at CEX.IO costs. Under 15 minutes, the median move is at most 18% of the CEX.IO round trip.
  - Source: `BTC_Bot_Live/research_V0.03/RESULTS.md` (sections C, D, E). **[N]**
- The charter's summary: the HAR volatility/magnitude forecast passed (53.8% vs 51.2%, t = 2.79), and every direction source failed (`00_charter.md` section 3). **[N]** for direction, **[E]** (in-repo) for magnitude.

### Inferences
- The only ML result that survives costs in a peer-reviewed journal (Jaquart 2022) depends on (a) shorting many coins and (b) cross-sectional relative prediction. That is a different product from "time BTC better than V7ns". With the reversal attribution in the RIBAF study, the expected edge in a **liquid, long-only** universe is much smaller. multi_asset-H5 already grades long-only top-10 momentum as an expected [N].
- Effect sizes are consistent across sources: **AUC about 0.55-0.60 and hit rates of 52-54%** for daily direction, falling to about 51-53% for BTC alone. At those levels the cost hurdle and model selection decide the outcome. (Own calculation, matching `testing_methodology_data.md`: proving a +5 pp hit-rate edge needs about 617 independent daily observations at one-sided 5% with 80% power; a +3 pp edge needs about 1,700, roughly 4.7 years of daily bets.)
- 0% measured fees do not rescue intraday ML: the bot's own grid shows the spread alone dominates sub-15-minute moves.
- No source in this session measured **post-publication decay** for any crypto ML signal (McLean-Pontiff style). Treat every published crypto ML Sharpe as an upper bound.

### Gaps
- The sample periods, cost assumptions (bps), universe construction and survivorship handling in Jaquart 2022 could not be read. Nor could the size of the long-only leg alone, which is the question that matters for this bot.
- Known from training but **not verified in this session** (leads for a follow-up with arxiv.org and Kaggle allowed):
  - Fischer, Krauss and Deinert (JRFM 2019), statistical arbitrage with random forests on minute crypto data;
  - Akyildirim, Goncu and Sensoy (Annals of OR 2021), ML on 12 coins at daily and intraday horizons;
  - Sezer, Gudelek and Ozbayoglu (Applied Soft Computing 2020), a deep-learning time-series survey;
  - the G-Research Crypto Forecasting Kaggle competition (2021-22), whose live scoring phase would be the cleanest public out-of-sample test of crypto ML;
  - the DRW crypto prediction Kaggle competition (2025);
  - Numerai's crypto tournament.
- I found no study of BTC/USD spot at daily horizon under 0% fees with spread-only costs.

## Q2. Meta-labeling, triple-barrier, feature importance (López de Prado): applied evidence in crypto

### Takeaway
The AFML toolkit is sound as **research hygiene**: purged CV with an embargo, CPCV, PBO, the deflated Sharpe ratio, and feature importance instead of backtest loops. The bot already uses most of it. As a **source of edge**, meta-labeling and triple-barrier labels rest mostly on the framework authors' own papers and on simulations. I found no independent, peer-reviewed, out-of-sample crypto evidence, and meta-labeling cannot be better than its primary model. Meta-labeling for size on top of V7ns is already registered as books_systematic-H4. The only new use here is applying it to a sleeve that produces many more events.

### Cited Findings
- AFML's "10 reasons most ML funds fail" and their fixes (fractional differentiation, information-driven bars, triple-barrier labels, meta-labeling, uniqueness weights, purged k-fold with an embargo, CPCV, deflated Sharpe and PBO). Grade **[P]** as practice — (carried) [Quantpedia summary](https://quantpedia.com/why-machine-learning-funds-fail/); [Oxford Law blog by the author](https://blogs.law.ox.ac.uk/business-law-blog/blog/2018/03/machine-learning-funds-and-investment-malpractice).
- Feature importance as the alternative to looping backtests. Chapter 11 of AFML is titled "Backtesting Is Not a Research Tool" — (carried) [O'Reilly AFML ch. 8](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c08.xhtml); [ch. 11](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c11.xhtml).
- Bet sizing (ch. 10): sizing from predicted probabilities, averaging active bets, and **discretizing size to a step grid** to avoid overtrading. That last point fits the 0.00026 BTC minimum order — (carried) [O'Reilly AFML ch. 10](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c10.xhtml).
- Joubert, "Meta-Labeling: Theory and Framework" (JFDS 2022), links precision and recall to strategy performance — (carried) [DOI 10.3905/jfds.2022.1.043](https://doi.org/10.3905/jfds.2022.1.043).
- Meyer, Barziy and Joubert (2023): probability calibration significantly improves fixed position-sizing functions, but not sizing functions estimated from training data. Grade **[P]**, authors' own simulations — (carried) [DOI 10.3905/jfds.2023.1.062](https://doi.org/10.3905/jfds.2023.1.062).
- Critique: a meta-model given the same data cannot add return beyond a single end-to-end model; it is bounded by the primary model's quality. Informal forum argument — (carried) [QuantConnect forum](https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/).
- A vendor blog claims 1-4.5 pp accuracy gains from meta-labeling on crypto timeframes, with no published method. Grade **[?]** — (carried) [dev.to](https://dev.to/nydartrading/meta-labeling-filtering-bad-trades-before-they-happen-2jbn).
- CPCV gave lower PBO and a better DSR statistic than walk-forward in one synthetic controlled comparison (Arian, Norouzi Mobarekeh and Seco, Knowledge-Based Systems 2024). Grade **[P]**, synthetic data only — (carried) via `testing_methodology_data.md`; [PBO original, SSRN 2326253](https://papers.ssrn.com/abstract=2326253).
- The bot's own PBO evidence: fitted core shapes reached PBO 0.66-0.78 (`gap_core_risk_shape_gate.md`), which shows the toolkit catching overfit in this very system. (repo) **[E]** as a method in use.

### Inferences
- **Triple-barrier labels are still direction labels.** Relabeling gbm28's target from "next-day sign" to "which barrier is hit first within 20 days" changes the horizon and the noise, but not the information set. Expect the same null unless new information enters (H10, lowest priority).
- Meta-labeling is a tool for **sizing and filtering a primary that already has an edge**. V7ns has an edge over hold, but it produces few independent events. The range-harvest sleeve produces many events but fails its own route test. Meta-labeling the sleeve (H7) can only help if some feature separates its winning trades from its losing ones. Low prior.
- The most useful part of AFML for V0.11's "rule-enforcement bots" is turning the hygiene rules into machine-checked gates (R12), not new signals.

### Gaps
- No independent out-of-sample replication of meta-labeling gains, in crypto or elsewhere, was found (consistent with `books_systematic.md` and `learning_systems.md`).
- Hudson & Thames' later meta-labeling papers (ensembles, calibration on real data) and any crypto application could not be searched this session.
- I found no crypto study comparing fractionally differentiated features with returns-based features out of sample.

## Q3. LLM trading agents (FinMem, TradingAgents, FinAgent, CryptoTrade and 2025-2026 successors): honest evaluations, training-data leakage, results

### Takeaway
The 2025-2026 literature has largely overturned the early LLM-agent claims. When the test window moves **past the model's knowledge cutoff**, almost every published agent re-evaluated in Profit Mirage fails to beat a random baseline. Headline returns decompose into **market beta, not alpha**. Memorization measurably inflates apparent forecasting skill, and bias stored in the weights is not removed by masking inputs. Live crypto contests (Alpha Arena) show the dispersion of leveraged noise. For direction, LLM agents are **[N]**. Their defensible uses are research assistance, monitoring and explanation, with no authority over money.

### Cited Findings
**Leakage and memorization (new this session)**
- "Profit Mirage: Revisiting Information Leakage in LLM-based Financial Agents" (Li et al., arXiv 2510.07920, Oct 2025):
  - Many LLM financial agents show strong backtest returns that fail once the test window passes the model's training cutoff.
  - The cause is information leakage inside the LLM itself, not risk management or noisy data.
  - **Almost every** re-evaluated agent fails to beat a random baseline after its knowledge cutoff; the agents are "regurgitating history rather than trading".
  - The abstract excerpts mention a roughly **50% drop** for the best agent. A survey attributes a **51-62% Sharpe drop** after cutoff to the paper, which I could not confirm in the original.
  - Grade **[E]** for the leakage effect (a direct re-evaluation); the exact numbers are **[P]**.
  - Sources: (new, search summary) [arXiv HTML](https://arxiv.org/html/2510.07920v1); [survey arXiv 2611.40358](https://arxiv.org/pdf/2611.40358).
- Gao et al., "A Test of Lookahead Bias in LLM Forecasts" (arXiv 2512.23847): a statistical test showing that **memorization substantially amplifies** the apparent predictive power of LLM forecasts. Grade **[P]** — (new, search summary) [arXiv](https://arxiv.org/pdf/2512.23847v1).
- "Summoning the Oracle to Slay It" (arXiv 2605.24564) names **parametric look-ahead bias** (bias stored in the weights) and proposes an inference-time decoding fix, FinCAD. It also says most prior trading-agent work evaluates on short historical windows without bias control. Grade **[P]**; the fix is unvalidated by others — (new, search summary) [arXiv](https://arxiv.org/pdf/2605.24564).
- Look-Ahead-Bench is a standardized benchmark for look-ahead bias in point-in-time LLMs. Existing methods mostly probe internal knowledge through question answering — (new, search summary) [arXiv 2601.13770](https://arxiv.org/pdf/2601.13770).
- "LLM Trading Agents Earn Beta, Not Alpha: A Look-Ahead-Free Benchmark" (arXiv 2611.19530) cites Profit Mirage for the finding that backtested returns vanish after the knowledge window, and argues headline returns reflect market exposure. Grade **[P]**; only the title and abstract fragments were seen — (new, search summary) [arXiv](https://arxiv.org/pdf/2611.19530); (carried) [ResearchGate](https://www.researchgate.net/publication/417976454_LLM_Trading_Agents_Earn_Beta_Not_Alpha_A_Look-Ahead-Free_Benchmark).
- Lopez-Lira, Tang and Zhu, "The Memorization Problem": LLMs recall exact pre-cutoff values of macro series and index levels, and instructions to ignore what they know do not stop it. Grade **[E]** as a direct demonstration — (carried) [arXiv 2504.14765](https://arxiv.org/abs/2504.14765).

**Large or post-cutoff evaluations (carried)**
- FINSABER (2004-2024, 100+ symbols, accepted at KDD 2026): reported LLM advantages "deteriorate significantly" with a broader universe and a longer window. LLM strategies are too conservative in bull markets and too aggressive in bear markets. Grade **[N]** for LLM alpha — [arXiv 2505.07078](https://arxiv.org/html/2505.07078v2).
- StockBench (post-cutoff, top-20 DJIA stocks, about 82 trading days): most LLM agents fail to beat buy-and-hold, though their drawdowns are often lower. **[N]** — [arXiv 2510.02209](https://arxiv.org/html/2510.02209v2).
- LiveTradeBench (50-day live run, 21 LLMs): a model's general LMArena rank did not predict its trading results — [arXiv 2511.03628](https://arxiv.org/html/2511.03628v1). Agent Market Arena (live crypto and stocks): framework design mattered more than the model backbone — [arXiv 2510.11695](https://arxiv.org/abs/2510.11695). Both **[P]**: short live windows.
- Nof1 Alpha Arena Season 1 (Oct 17 - Nov 3, 2025; real 10,000 USD accounts on Hyperliquid crypto perpetuals): Qwen3-Max about +22%, DeepSeek about +5% to +10% (outlets differ), GPT-5 and Gemini about −63%; four of six lost money. **[N]** as evidence of skill: one 17-day leveraged run — [GNcrypto](https://www.gncrypto.news/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/); [ForkLog](https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/amp); [Protos](https://protos.com/llm-crypto-trading-contest-finds-llms-cant-trade-crypto).
- CryptoTrade (Li et al., EMNLP 2024): a GPT-4 reflective agent combining on-chain data and news to trade ETH, BTC and SOL zero-shot. Its 2023-2024 test windows sit inside or near the model's training period, and it did not uniformly beat buy-and-hold. Grade **[P]/[?]**; leakage cannot be excluded — (carried) [arXiv 2407.09546](https://arxiv.org/abs/2407.09546) via `sentiment_attention_news.md`.
- TradingAgents (Xiao et al., 2024-25) is a bull/bear debate framework that claims better return, Sharpe and drawdown than its baselines. The test window is short and falls within the training period of the models used, so Profit Mirage's critique applies. Numbers not retrieved. **[?]** — (carried, snippet) [arXiv 2412.20138](https://arxiv.org/abs/2412.20138).
- Manipulation risk: over about 10,000 decisions, credible-looking **fabricated news** steered LLM trading decisions in 62% of attacks, against 14% for explicit prompt injection — (carried, snippet) [arXiv 2610.26438](https://arxiv.org/pdf/2610.26438).
- A use that works in industry: Man Group's agentic "AlphaGPT" proposes rule-based signals, codes them and backtests them. Several dozen signals had reached live trading by July 2025, after the same investment-committee checks as human research. The LLM is a **research generator behind a strict human and statistical gate**, not a trader — (carried) [Man Group](https://www.man.com/insights/what-ai-can-do-for-alpha); [Bloomberg 2025-07-10](https://www.bloomberg.com/news/articles/2025-07-10/man-group-says-agentic-ai-is-now-devising-quant-trading-signals).

### Inferences
- Any LLM signal tested on dates before the model's (effective) cutoff is contaminated. The usable history for a model released in late 2025 is about one year, and for this bot that year is the vault, which is already in-sample. **Forward shadow is the only honest test**, and it needs years to have power (Q1 arithmetic).
- "Beta, not alpha" applies to any timing system, including V7ns's sleeves and the board's forecasters: a source that sits long more often in a rising market looks skilled. Every timing source should be scored against an **exposure-matched benchmark** (R3, H9).
- FinMem and FinAgent: I found no independent audit. They fall in the class Profit Mirage re-evaluated (equity agents tested within the training window), so the default grade is **[?]/[N]**.
- The bot's `aibrain.py` (an LLM deciding the core target) is already slated for removal in the earlier roadmaps. The new evidence strengthens that decision and adds nothing in its favor.

### Gaps
- The full tables of Profit Mirage, "Beta not Alpha", FinCAD and Look-Ahead-Bench (which agents, which assets, crypto or not) could not be read: arxiv.org is blocked.
- No audit specific to FinMem or FinAgent was found. Neither was any 2026 live LLM-crypto benchmark beyond Alpha Arena Season 1 (Season 1.5/2 results were reported only by crypto media in earlier notes).

## Q4. Reinforcement learning for crypto trading: any credible results?

### Takeaway
No. Systematic reviews of 124-167 papers agree that deep RL agents trained on history degrade substantially live, from non-stationarity, overfitting, sample inefficiency and the gap between simulator and market. I found no audited live RL crypto track record. RL needs dense feedback, and a bot making daily decisions with 3-6 order-size steps produces too little of it. **[N]/[?]** for this bot.

### Cited Findings
- A 2025 systematic review of 167 articles (2017-2025) on RL in market making, portfolio optimization and algorithmic trading: non-stationarity is the central difficulty, and deep RL models trained on historical data "degrade significantly" in live trading — (carried) [arXiv 2512.10913](https://arxiv.org/pdf/2512.10913); a version reports widespread severe overfitting and complete testing failures — [ResearchGate](https://www.researchgate.net/publication/398601833_Reinforcement_Learning_in_Financial_Decision_Making_A_Systematic_Review_of_Performance_Challenges_and_Implementation_Strategies).
- A critical survey of 124 deep RL portfolio and trading papers lists six open problems: distribution shift, sample efficiency, the simulation-reality gap, risk constraints, interpretability and offline RL. Its date metadata looks inconsistent — (carried) [SSRN 7363738](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7363738).
- RL in market making on 30 days of BTC L2 data improved an Avellaneda-Stoikov baseline in backtest. Market making has already failed for this bot (charter section 3) — (carried) [PLOS ONE, PMC9767337](https://pmc.ncbi.nlm.nih.gov/articles/PMC9767337/).
- Freqtrade's FreqAI ships RL agents alongside LightGBM, XGBoost and PyTorch models, with sliding-window retraining (`train_period_days`, `backtest_period_days`, `live_retrain_hours`). This shows the tooling exists, not that it works — (carried) Freqtrade README/wheel as read in `competitive_landscape.md`; [Freqtrade JOSS paper](https://doi.org/10.21105/joss.04864).

### Inferences
- RL combines the two failure modes the bot's research rules exist to prevent: a huge implicit trial count (hyperparameters, reward shapes, seeds) and a simulator fitted to history. Even with PBO screening, the remaining question is direction or timing, which has failed.
- The one RL-adjacent area with dense feedback is execution (order placement). At 0% fees, one order per decision and no market impact, the gain is near zero, and "smart entry" for V7 has already failed (charter section 3).

### Gaps
- Gort et al. (2022), "Deep RL for cryptocurrency trading: practical approach to address backtest overfitting" (arXiv 2209.05559), uses PBO to reject overfit agents on 10 coins at 5-minute bars. It is known from training but could not be read, so its out-of-sample claims are unverified here.
- The FinRL Contest crypto tasks (2023-2025) and their out-of-sample outcomes were not reachable.

## Q5. What the bot's failed ML/LLM direction work implies, materially different testable uses (volatility and tails, not direction), and the safeguards and fit for this bot

### Takeaway
The bot's failures match the literature: direction is close to a coin flip at every horizon the bot can trade, whichever model is used. The materially different uses of ML forecast **second moments and distributions**: volatility beyond HAR, calibrated tail quantiles, calibrated range bands, and an "abstain" detector for when inputs are out of distribution. Each should feed sleeves, risk reports and fallback logic rather than core timing, because volatility targeting of the core and a drawdown brake have already failed. Expected gains over HAR are small, so each needs a pre-registered test against "the same inputs in a linear model", so that the model class is tested separately from the new features. All of these fit a 4 GB PC: gradient boosting and linear models train in seconds on daily data.

### Cited Findings
**ML vs HAR for volatility (mixed)**
- Brauneis and Sahiner (Asia-Pacific Financial Markets, 2024): five ML models improve on the HAR benchmark for crypto volatility, and sentiment did not help. **[P]** — (carried) [Springer](https://link.springer.com/article/10.1007/s10690-024-09510-6).
- Local linear forests on 8 cryptocurrencies (2021-2024) beat HAR-RV and random forests out of sample, especially in transitions and high-volatility periods. **[P]** — (carried) [Erasmus repository](https://pure.eur.nl/en/publications/enhanced-cryptocurrency-volatility-forecasting-via-local-linear-f/).
- Against: "HARd to Beat" (equities, 1,445 stocks). Given the same inputs, HAR consistently beats ML, and much of ML's reported edge comes from rolling-window choices. **[P]**, not crypto — (carried, snippet) [arXiv 2406.08041](https://arxiv.org/html/2406.08041v1).
- In JRFM, HAR gives the lowest forecast errors for most cryptocurrencies — (carried) [MDPI JRFM 14/4/90](https://www.mdpi.com/2227-7072/14/4/90).
- Adding the on-chain transaction count to HAR-RV with random forests lowered mean squared prediction error at every horizon tested. **[P]** — (carried) [ScienceDirect, "Transaction activity and bitcoin realized volatility"](https://www.sciencedirect.com/science/article/abs/pii/S0167637721001000) as cited in `onchain_and_flows_evidence.md`. (The URL is copied from that note and was not re-checked.)

**Tails and distribution forecasts**
- Catania and Grassi (IJF 2022): time-varying skewness systematically improves crypto volatility, density and **quantile** forecasts at several horizons. **[P]** — (carried) [EconPapers](https://econpapers.repec.org/RePEc:eee:intfor:v:38:y:2022:i:3:p:878-894).
- Herremans and Low forecast next-day **extreme volatility** from whale-alert transactions and CryptoQuant data with a Synthesizer Transformer (Jan 2018 - Sep 2021). **[P]**: short sample, and those data are not available historically here — (carried) [arXiv 2211.08281](https://arxiv.org/pdf/2211.08281).
- Combining models: equal or near-equal weights usually match or beat estimated adaptive weights (the forecast combination puzzle). For crypto, combining univariate models improved point forecasts — (carried) [Catania, Grassi and Ravazzolo, IJF 2019](https://ideas.repec.org/a/eee/intfor/v35y2019i2p485-501.html); [combination review, arXiv 2205.04216](https://arxiv.org/pdf/2205.04216).

**Model selection and overfitting in practice**
- Wiecki et al. ("All that Glitters Is Not Gold", 888 Quantopian algorithms): backtest Sharpe had R² < 0.025 for predicting out-of-sample Sharpe, and the more a quant backtested, the larger the backtest-to-live gap. **[E]** — (carried) [Quantpedia summary](https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/).
- Deflated Sharpe and minimum track record length — (carried) [SSRN 2460551](https://papers.ssrn.com/abstract=2460551); Harvey and Liu haircuts — (carried) [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF).

**Production patterns (FreqAI and monitoring)**
- FreqAI's outlier tools (SVM, DBSCAN and a "dissimilarity index" that flags inputs far from the training data) are a ready-made design for "do not predict when the world looks new" — (carried) Freqtrade README as read in `competitive_landscape.md`. Evidence that this improves results: none found. **[?]**
- Freqtrade's backtester has **no slippage or spread model**, so community FreqAI backtests overstate net results by construction — (carried) `competitive_landscape.md` (read from `freqtrade/optimize/backtesting.py`).
- Monitoring order: data quality first, then input drift, then prediction drift, then realized performance and calibration. Many apparent drifts are pipeline bugs — (carried) [MLflow](https://mlflow.org/articles/tags/model-drift-impact/). Anytime-valid calibration monitoring (PITMonitor) — (carried, snippet) [arXiv 2603.13156](https://arxiv.org/abs/2603.13156).

**Hardware**
- A local 7B LLM is not viable on 4 GB of RAM. VADER or CryptoBERT on CPU, or a batch LLM API costing cents a month, are the light options — (carried) `sentiment_attention_news.md` (own assessment there).

### Inferences
**What the failures imply.** Three failure sources overlap:
- tomorrow's direction is close to a coin flip, so the null is the expected result, not a bug;
- searching many rules or models without honest trial counts produces false winners (the self-improving-loop analysis estimated 2-5 false promotions a year, costing 4-5% a year);
- small accounts and few events leave too little power.

A materially different use must change the **target**: from direction to magnitude, distribution or abstention. Changing only the model class or the label horizon is not enough.

**Fit by account size.** At 85 USD the 0.00026 BTC minimum (about 13-25 USD) allows only about 3-6 exposure steps. A better volatility or tail forecast can change sleeve caps and risk reports, but rarely changes an order. At 250 USD there are about 10-19 steps. Only from about 1,000 USD can a coin basket (H1/H2) be built at all, and only if CEX.IO's or another venue's alt minimums allow about 10 positions. Those minimums were not checked.

**Safeguards a small bot needs** (most already exist in the charter; the new ones are marked NEW):
1. Point-in-time features with publication lags.
2. Purged CV with an embargo at least as long as the label horizon.
3. CPCV and PBO.
4. DSR with an honest trial count.
5. NEW: the same inputs in a linear or HAR model as the mandatory baseline.
6. NEW: post-cutoff-only evaluation and a memorization probe for any LLM or foundation model.
7. NEW: an exposure-matched (beta) benchmark for every timing claim.
8. NEW: a power declaration before running (events, minimum detectable effect).
9. NEW: abstain or fall back when inputs are out of distribution.
10. Spread and minimum-order discretization inside labels and backtests. Freqtrade does not do this.

### Gaps
- No crypto-specific source on conformal prediction or adaptive conformal intervals was retrieved (H5 is graded [?]).
- No evaluation of time-series foundation models (Chronos, TimesFM, Moirai, Lag-Llama) on crypto data could be searched. Their pretraining corpora may contain crypto prices, a leakage risk analogous to the LLM one (H8 is [?]).
- No source quantified the dollar value, for a small account, of a better volatility or VaR forecast over HAR.
- No community-wide, honest FreqAI results compilation was found (freqtrade.io and searches unavailable).

## Candidate hypotheses

Shared conventions for every test:
- Each test is pre-registered in `BTC_Bot_Live/research_V0.11/PREREG.md` and counted in the trial register.
- The vault year 12.2025-12.2026 is in-sample. History is a screen only; the proof is the forward shadow from 2026-12-13.
- Every pass also requires both halves (2018-21 and 2022-25) to agree in sign, Holm correction across the family, and three cost levels.

| id | idea | source(s) | evidence grade | requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| ml_forecasting-H1 | **ML ranker as an arm inside the long-only alt-basket test.** Does a small LightGBM or ridge ranker (at most 8 pre-chosen features: 1-day, 1-week and 4-week returns, 30-day volatility, volume z-score, BTC beta) beat the simple momentum rule of multi_asset-H5 in the same liquidity-ranked top-20 universe, holding the top-k long-only, weekly? | Jaquart et al. 2022 (long-short, Sharpe 3.2 net); RIBAF 2023 (R² 4.855%, reversal-driven); Gu-Kelly-Xiu 2020; multi_asset-H5 | P (long-short, published); expected N long-only and liquid | other-coins, deposits (at least about 1,000 USD for about 10 positions; alt minimum orders unverified) | yes (data.binance.vision spot daily klines; point-in-time universe by 30-day volume, delisted symbols kept if available) | Walk-forward 2019-2025 (monthly refit, purged with a 7-day embargo), costs 10/25/50 bp per side. Metric: net Sharpe and CAGR. Benchmarks: multi_asset-H5's momentum rule (primary), equal-weight top-20, BTC hold, V7ns. Pass: ΔSharpe over the H5 rule > 0 with HAC p < 0.05, DSR ≥ 0.95, PBO < 0.25 across at most 6 declared variants, and positive in both halves. Shares multi_asset's trial count |
| ml_forecasting-H2 | **Long-short cross-sectional replication of Jaquart 2022** on Binance USDT-M perpetuals (top-20 by volume, daily, GRU or LightGBM ensemble), to learn whether the published edge survives 2022-2025 and funding costs | Jaquart et al. 2022; RIBAF 2023 | P | instrument (perpetuals), other-venue, deposits | yes for the backtest (futures klines on data.binance.vision; funding from the futures files there, if present); no for trading | Walk-forward 2020-2025, costs 5/10 bp per side plus funding. Metric: net Sharpe of the quintile long-short. Benchmarks: 0 (market-neutral) and a 1-week-reversal-only rule (to test whether ML adds anything beyond reversal). Pass: net Sharpe ≥ 1.0 in both 2020-22 and 2023-25 and above the reversal-only rule with p < 0.05. A fail is decision-relevant: it closes the "ML on coins" path |
| ml_forecasting-H3 | **ML over HAR for volatility, with a fair baseline.** LightGBM with HAR lags plus TxCnt, active addresses, OI, funding, premium and weekday dummies predicts next-day and next-7-day log RV. The baseline is an augmented linear HAR with exactly the same inputs | Brauneis-Sahiner 2024; local linear forests (Erasmus); TxCnt-RF study; against: HARd to Beat, Training Set Delusion | P (mixed) | none (spot-cexio) | yes (Bitstamp 5-minute bars, cm_btc.csv, research_cache OI, funding and premium from 2020-09) | Expanding walk-forward 2020-09 to 2025-11. Metric: QLIKE and MSE of log RV, Diebold-Mariano test. Benchmarks: the bot's HAR-log (magnitude.py), the augmented linear HAR, EWMA. Pass: LightGBM beats the augmented linear HAR (not only plain HAR) with DM p < 0.05 in both halves. The magnitude hit rate vs base rate must not fall below HAR's 53.8% |
| ml_forecasting-H4 | **Calibrated tail model.** 1-day and 7-day 5% and 1% VaR and ES from HAR-quantile regression with skewness terms, or quantile GBM, used for sleeve caps and CVaR reporting, not core timing | Catania-Grassi IJF 2022; Herremans-Low (extreme vol); charter (vol-target core and drawdown brake failed, so use for risk only) | P | none | yes (Bitstamp daily and 5-minute bars 2014-2025) | Walk-forward 2016-2025. Metrics: pinball loss (DM test); Kupiec coverage; Christoffersen independence; an ES backtest (Acerbi-Székely). Benchmarks: filtered historical simulation, EWMA-normal, plain HAR-normal. Pass: coverage and independence not rejected at 5% in both halves, and pinball loss lower than FHS with DM p < 0.05 |
| ml_forecasting-H5 | **Conformal range bands for the range-harvest sleeve.** Adaptive conformal inference around the HAR forecast sets next-day high-low band widths with a target coverage (for example 80%), replacing a fixed k·σ_HAR | Standard method (adaptive conformal inference, Gibbs and Candès 2021; not verified this session); calibration monitoring (PITMonitor) | ? | none | yes (Bitstamp minutes, to build daily high-low) | 2016-2025. Metrics: absolute coverage error and mean band width; the sleeve's replay P&L at the same parameters otherwise. Benchmark: fixed k·σ_HAR with k fitted on 2014-2017 only. Pass: coverage error ≤ 2 pp in every year (vs the benchmark's worst year) at a band width no wider. The P&L change is reported, not required |
| ml_forecasting-H6 | **Out-of-distribution abstain gate** (FreqAI-style dissimilarity index: distance of today's feature vector to the training set). When flagged, the vol model hands over to EWMA or trailing RV and the sleeves cut size | FreqAI design; MLflow monitoring order; Training Set Delusion (failures concentrate out of distribution) | ? | none | yes (same data as H3) | Pre-set threshold at the 97.5th percentile of training-set distances. Metric: QLIKE of HAR (or H3's model) on flagged vs unflagged days; QLIKE of the fallback on flagged days. Pass: on flagged days (≥ 40 of them), the fallback beats the model with DM p < 0.10 and the flag rate stays at or below 5% |
| ml_forecasting-H7 | **Meta-label the range-harvest sleeve's trades** (skip, or half size) with at most 3 pre-chosen features (HAR vol forecast percentile, trend strength, hour-of-day bucket). Different from books_systematic-H4, which meta-labels the core | Joubert 2022; Meyer-Barziy-Joubert 2023; QuantConnect critique; AFML ch. 3 and 10 | P (method) / ? (crypto) | none (spot-cexio) | yes, if the sleeve replay on Bitstamp minutes gives at least 300 trades (declare the count before fitting) | Purged CPCV (embargo = maximum holding time). Metric: out-of-fold precision vs the primary's base hit rate; sleeve net P&L and MaxDD in replay. Benchmark: the sleeve unfiltered, and the sleeve filtered by a single fixed rule ("skip if vol forecast is in the top decile"). Pass: AUC ≥ 0.55 with the CI above 0.5, better net P&L than both benchmarks, PBO < 0.25. Low prior: a meta-model cannot create an edge the primary lacks |
| ml_forecasting-H8 | **Zero-shot time-series foundation model** (a small Chronos-Bolt or TimesFM model, CPU-sized) as a forecaster of log RV, forward only | Analogy with LLM leakage (Profit Mirage; Look-Ahead-Bench); no crypto TSFM study retrieved | ? | forward-data (model weights downloaded on the owner's PC; huggingface is not an allowed host here) | no | Forward shadow from install date, 180 or more days, model version pinned. Metric: QLIKE, DM test. Benchmark: HAR-log. Pass: DM p < 0.05 better than HAR at day 180 (pre-set). Historical tests count only on data after the model's release date, and those are in-sample for the vault |
| ml_forecasting-H9 | **Beta-vs-timing decomposition of every timing source** (sleeves, board forecasters, any future ML or LLM source, and V7ns itself): is its "edge" average exposure or real timing? | "LLM Trading Agents Earn Beta, Not Alpha"; FINSABER (bull/bear asymmetry) | P | none | yes (existing replays and board logs; Bitstamp daily) | For each source, daily returns regressed on BTC returns (Jensen alpha) and on returns plus squared returns (Treynor-Mazuy timing coefficient); plus comparison with a constant-exposure benchmark at the source's average exposure. Pass (for a source to keep its "edge" label): alpha > 0 with HAC p < 0.05 or timing coefficient > 0 with p < 0.05. Diagnostic: a fail reclassifies the source, no trade is implied |
| ml_forecasting-H10 | **Direction closure test** (lowest priority): one LightGBM family with triple-barrier labels at 10-30 day horizons, all available features (on-chain, OI, funding, premium, calendar), purged CPCV. It differs from gbm28 only in labels and validation, so a null is expected; it exists to close the question formally with a stated power | AFML ch. 3 and 7; bot's gbm28 and analog2 nulls; arXiv 2606.00071; Jaquart 2021 | N (expected) | none | yes (Bitstamp daily 2014-2025; derivatives features only from 2020-09) | Declare event count and minimum detectable effect first. Metric: out-of-fold AUC; long/flat overlay vs V7ns at equal average exposure. Benchmark: base rate; V7ns. Pass: AUC ≥ 0.55 with CI above 0.5 and ΔSharpe vs exposure-matched V7ns > 0 with p < 0.05 and PBO < 0.25. Otherwise record [N] and close direction ML |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| ml_forecasting-R1 | **Fair-baseline rule:** every ML forecaster is compared with a linear or HAR model given *exactly the same inputs*, so the gain is attributed to the model class rather than to new data. No ML model enters the board without this comparison | research process | HARd to Beat (arXiv 2406.08041); Training Set Delusion (SSRN 5797242) |
| ml_forecasting-R2 | **Post-cutoff rule for LLMs and foundation models:** pin the model version and log its stated training cutoff. Score only on dates after the cutoff plus a margin (effective cutoffs can be later than stated). Run a memorization probe (ask for past BTC closes and events) before any test, and never use pre-cutoff backtests as evidence | research hygiene, safety | Profit Mirage (arXiv 2510.07920); Gao et al. (arXiv 2512.23847); Lopez-Lira, Tang and Zhu (arXiv 2504.14765); Look-Ahead-Bench (arXiv 2601.13770) |
| ml_forecasting-R3 | **Exposure-matched benchmark everywhere:** every timing claim (sleeve, board row, AI proposal) shows its result against a constant-exposure benchmark at the same average exposure, plus Jensen alpha. "Beats hold" alone is not evidence of skill | evaluation, money page | Beta not Alpha (arXiv 2611.19530); FINSABER (arXiv 2505.07078) |
| ml_forecasting-R4 | **No LLM or RL in the money path.** The LLM's roles: draft hypotheses for the PREREG queue (at most a few a month), explain incidents, review code. It never grades results and never sets exposure. External text is never treated as instructions. Remove `aibrain.py`'s authority path, as already planned | architecture, safety | Man Group AlphaGPT; fabricated-news attack (arXiv 2610.26438); RL reviews (arXiv 2512.10913) |
| ml_forecasting-R5 | **Power declaration before running:** each ML hypothesis states its event count and minimum detectable effect before fitting, and is not run if underpowered (for example, fewer than about 600 independent observations for a +5 pp hit-rate edge) | research process, rule-enforcement bot | `testing_methodology_data.md` (own calculation there); AFML |
| ml_forecasting-R6 | **ML hygiene checker as a V0.11 rule-enforcement bot:** a script that refuses to register or promote any model artifact that lacks: a trial-register ID; the declared feature list with publication lags; purged CV with an embargo ≥ label horizon; the training-data end date (and the LLM cutoff, if any); the fair baseline (R1); the exposure-matched benchmark (R3); and a cost model with spread and minimum-order discretization | system, rule enforcement (V0.11 item 1) | AFML "10 reasons" (Quantpedia); Wiecki et al. (more backtests, bigger gap); charter section 6 |
| ml_forecasting-R7 | **Abstain-and-fallback ladder for every model:** if inputs are stale, out of range or out of distribution (H6), switch to EWMA or trailing RV, then a fixed conservative size, with hysteresis. Monitor in layers: data quality, input drift, prediction drift, calibration (anytime-valid) | self-repair, monitoring | FreqAI outlier tools (competitive_landscape.md); MLflow; PITMonitor (arXiv 2603.13156) |
| ml_forecasting-R8 | **Hardware-fit rule:** on the 4 GB Windows PC, use only linear models, HAR, LightGBM and small CPU models. Train offline monthly; only inference runs in the loop. No local LLMs of 7B or more; use a batch API for any LLM task | architecture | sentiment_attention_news.md; FreqAI retraining design |
| ml_forecasting-R9 | **Costs inside labels and backtests:** labels (triple barrier or any other) and backtests include CEX.IO spread and size discretized to the 0.00026 BTC step. Never trust Freqtrade-style backtests that have no spread or slippage model | research process, execution realism | AFML ch. 10 (discretization); MDPI Forecasting 8(3):40 (gross +36% becomes negligible net); competitive_landscape.md (Freqtrade backtester) |
| ml_forecasting-R10 | **Closure card for direction ML in the library:** record direction ML and LLM as [N] for this bot (gbm28, analog2, the lab, aibrain, plus the literature). A new direction proposal must bring a genuinely new information source, not a new model class or label | knowledge library, process | V0.03 RESULTS; Jaquart 2021; arXiv 2606.00071; Profit Mirage |
| ml_forecasting-R11 | **Feature importance instead of backtest loops:** when exploring, use clustered MDA or SFI under purged CV to ask "does this feature carry out-of-sample information?" before any strategy backtest | research process | AFML ch. 8 and 11 (O'Reilly) |
| ml_forecasting-R12 | **Equal-weight combination by default:** combine forecasters (HAR, ML-HAR, EWMA) with equal or near-equal weights rather than adaptive winner-picking; adaptive weights only with a small learning rate and a floor on the benchmark | forecasting science | Forecast combination puzzle (arXiv 2205.04216); Catania, Grassi and Ravazzolo, IJF 2019 |
| ml_forecasting-R13 | **Allow the blocked research hosts in the next wave** (arxiv.org, aclanthology.org, freqtrade.io, kaggle.com, publikationen.bibliothek.kit.edu). Then verify Jaquart 2022's costs and long-only leg, Profit Mirage's tables, Gort et al. 2022, the G-Research competition's live phase, and crypto foundation-model studies before H1, H2 or H8 are run | research process | this note's method section |
