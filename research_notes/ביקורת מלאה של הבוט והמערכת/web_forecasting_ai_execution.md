# Forecasting, AI/LLM supervision and execution for small crypto spot trading systems

Method note: in this session, full-text fetches of arxiv.org and developers.binance.com were blocked by the network allowlist (DNS failure). Everything attributed to an arXiv or Binance-docs URL below comes from search-engine summaries and snippets of those pages, not from reading the full paper or page, and is marked "(snippet)". Many arXiv IDs starting 2601-2611 are 2026 preprints and not peer reviewed. To verify exact tables, figures or filter formulas, those two hosts have to be allowed in the session network settings.

## Q1. Which volatility models win out of sample for BTC at daily horizon, and how much do they help sizing and risk?

### Takeaway
For 1-day-ahead BTC volatility, HAR-type models fed with intraday realized variance (HAR-RV on logs, HARQ, sometimes with jump or weekday terms) beat daily-return GARCH out of sample. ML adds at most modest, inconsistent gains over HAR. The evidence that this helps money management is real but mostly general (volatility-managed portfolios) or practitioner backtests, not peer-reviewed BTC-specific out-of-sample tests. Use the forecast to set position size and order handling, not to call direction.

### Cited Findings
**HAR vs GARCH (daily horizon)**
- A Research in International Business and Finance paper (ScienceDirect pii S0275531921001616, 2021/22) finds HAR models built on realized variance forecast Bitcoin volatility better than GARCH models on daily data. The gap is largest at short horizons. Among GARCH variants, EGARCH and APARCH do best — [ScienceDirect: Forecasting volatility of Bitcoin](https://www.sciencedirect.com/science/article/pii/S0275531921001616)
- An earlier comparison ("Forecasting Realized Volatility: ARCH-type Models vs. the HAR-RV Model") reports GARCH is less accurate than HAR for Bitcoin realized volatility, and that log realized volatility should be preferred inside HAR-RV for Bitcoin and E-mini S&P 500 — [ResearchGate](https://www.researchgate.net/publication/314476870_Forecasting_Realized_Volatility_ARCH-type_Models_vs_the_HAR-RV_Model); [HSE mirror PDF](https://economics.hse.ru/mirror/pubs/share/827451601.pdf)
- Dissent: one paper reports GARCH(1,1) "more frequently achieved lower RMSE values" in its experiment, against earlier HAR-favoring results. Note that RMSE on variance is noise-sensitive. QLIKE is the usual robust loss for volatility forecasts — [ResearchGate: HAR and GARCH statistical analysis](https://www.researchgate.net/publication/395676546_Statistical_Analysis_of_Realized_Volatility_of_Bitcoin_Price_using_Heterogeneous_Autoregressive_and_Generalized_Autoregressive_Conditional_Heteroskedasticity_Models)
- Non-peer-reviewed replications on Binance 5-minute data: HAR-RV (288 intraday returns per day) beat GARCH and GJR-GARCH by about 25% in QLIKE (p < 0.001), and GJR was indistinguishable from GARCH (p = 0.73) — [GitHub: Ami1ra1/bitcoin-volatility-forecasting (2018-2025)](https://github.com/Ami1ra1/bitcoin-volatility-forecasting). A second repo finds HARQ improves robustly on HAR-RV in pairwise QLIKE tests. Realized-GARCH had the lowest raw QLIKE, but the gap to HARQ was not statistically significant — [GitHub: tonykark1/btc-realized-volatility](https://github.com/tonykark1/btc-realized-volatility)

**Jumps and HAR variants**
- Hu, Kuo and Härdle (2019): lagged RV raises future RV, while jumps (especially positive ones) lower it. Jump terms help at long horizons, but a plain HAR without jumps does better at 1 day — [arXiv 1912.05228 (snippet)](https://www.arxiv.org/abs/1912.05228v1); [HU Berlin IRTG DP 2019-024](https://www.wiwi.hu-berlin.de/de/forschung/irtg/results/discussion-papers/discussion-papers-2017-1/irtg1792dp2019-024.pdf)
- Contradicting that: Shen, Urquhart and Wang (2020) find HARQ-F-J (with a jump component) gives the best out-of-sample 1-day Bitcoin volatility forecast, robust to an alternative jump estimator — [University of Reading repository](https://centaur.reading.ac.uk/87932/1/R%26R_Forecasting%20the%20Volatility%20of%20Bitcoin_complete.pdf)
- A 2024 augmented HAR for Bitcoin futures, with jump-induced volatility from a GARCH-jump process, improves both in-sample and out-of-sample fit — [Springer, Annals of Data Science 2024](https://link.springer.com/article/10.1007/s40745-024-00517-4)

**ML vs HAR**
- Brauneis and Sahiner (Asia-Pacific Financial Markets, accepted Nov 2024): five ML models "improve the accuracy of the benchmark HAR model". Sentiment did not help — [Springer s10690-024-09510-6](https://link.springer.com/article/10.1007/s10690-024-09510-6); [Dundee PDF](https://discovery.dundee.ac.uk/ws/files/143001999/s10690-024-09510-6.pdf)
- Local linear forests on 8 cryptocurrencies (2021-2024 data) beat HAR-RV and random forests out of sample, especially in transitions and high-volatility periods — [Erasmus University repository](https://pure.eur.nl/en/publications/enhanced-cryptocurrency-volatility-forecasting-via-local-linear-f/)
- In JRFM (MDPI 14/4/90), HAR gives the lowest forecast errors for most cryptocurrencies. EGARCH does exceptionally well for high-market-cap assets — [MDPI JRFM](https://www.mdpi.com/2227-7072/14/4/90)
- "HARd to Beat" (equities, 1,445 stocks, not crypto): with the same inputs (RV and VIX only), HAR consistently beats ML. Much of ML's reported edge comes from rolling-window choices — [arXiv 2406.08041 (snippet)](https://arxiv.org/html/2406.08041v1)

**Calendar and weekend effects**
- Aleti and Mizrach (high-frequency BTC and ETH): volatility rises through the weekdays and falls at weekends, with hour-of-day and within-hour periodicity — [arXiv 2109.12142 (snippet)](https://arxiv.org/pdf/2109.12142v2.pdf)
- A GARCH study on 2013-2019 daily data finds no day-of-week effect in returns, but significantly lower weekend risk, with volatility more intense early in the week — [RIBAF 2019, doi 10.1016/j.ribaf.2019.02.003](https://doi.org/10.1016/j.ribaf.2019.02.003)
- A stochastic-volatility study (2013-2019) finds Saturday and Sunday have smaller volatility and Thursday the highest — [arXiv 2111.15351 (snippet)](https://arxiv.org/pdf/2111.15351). An hourly-data study finds intraday effects strengthened over time but weakened at weekends, which it links to NYSE hours — [Cardiff ORCA PDF](https://orca.cardiff.ac.uk/151082/1/1-s2.0-S1544612322003269-main.pdf)
- Ben Omrane, Houidi and Savaser (2024) find weekday-specific intraday seasonality, with US monetary-policy news having the largest effect — [IDEAS/RePEc, Applied Economics 2024](https://ideas.repec.org/a/taf/applec/v56y2024i38p4594-4610.html)
- A lead, findings not read: "Weekend Crypto Volatility and Monday Market Risk" tests weekend crypto volatility against a HAR benchmark — [arXiv 2610.35702 (title only)](https://arxiv.org/pdf/2610.35702)

**Regime detection**
- Koki, Leonardos and Piliouras: a 4-state non-homogeneous HMM (bull, bear, calm) gives the best out-of-sample Bitcoin return forecasts among the models they compare — [arXiv 2011.03741 (snippet)](https://arxiv.org/pdf/2011.03741.pdf); also cited in [Springer Digital Finance review](https://link.springer.com/content/pdf/10.1007/s42521-023-00085-x.pdf)
- Markov-switching models find multiple Bitcoin volatility regimes with clustering and asymmetric transitions. This is in-sample only — [MPRA 90682](https://mpra.ub.uni-muenchen.de/90682/1/MPRA_paper_90682.pdf)
- An HSMM on 2016-2019 daily BTC "beats buy-and-hold", but the sample is short and the out-of-sample design is unclear — [University of Malta](https://www.um.edu.mt/library/oar/bitstream/123456789/98539/1/Analysis%20and%20comparison%20of%20Bitcoin%20and%20S%20and%20P%20500%20market%20features%20using%20HMMs%20and%20HSMMs.pdf)

**Using volatility forecasts for sizing and risk**
- Volatility-managed portfolios (Moreira and Muir, Journal of Finance) applied to coins: higher Sharpe and smaller drawdowns than equal-weight random coin portfolios. The sample is small, as the author says — [Coinmonks/Medium](https://medium.com/coinmonks/whats-vol-got-to-do-with-it-886b57c2d762)
- Man Group reports that volatility scaling of BTC raises Sharpe by "around 40 Sharpe points" whatever the half-life of the volatility estimate. The unit is ambiguous (0.40 is plausible). Scaled BTC still had drawdowns up to about 50% in high-volatility regimes — [Man Group: Crypto too hot to handle](https://www.man.com/insights/crypto-too-hot-to-handle)
- A practitioner backtest (gold plus BTC): volatility targeting cut max drawdown from 45% (equal weight) to 29% and muted upside in bull runs. It is hypothetical — [Advisor Perspectives / Modelist, Nov 2025](https://www.advisorperspectives.com/commentaries/2025/11/02/client-portfolios-cant-stomach-ride-considered-crypto)
- FINSABER (20 years, 100+ stocks): LLM strategies fail mainly through missing regime-aware risk control. They are too conservative in bull markets and too aggressive in bear markets — [arXiv 2505.07078 (snippet)](https://arxiv.org/abs/2505.07078); [SSRN 5287013](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5287013)

### Inferences
- Default daily BTC volatility model: HAR on log RV from 5-minute bars (daily, weekly and monthly components), optionally HARQ. Benchmark it against EWMA or GARCH(1,1) with QLIKE and Diebold-Mariano tests. Add jump or weekend dummies only if they improve walk-forward QLIKE, because the literature conflicts at the 1-day horizon.
- Weekends: expect lower realized volatility on Saturday and Sunday. A model fitted mostly on weekdays may overstate weekend risk (making weekend sizing too small) and understate the Monday catch-up. A weekday dummy or separate weekend scaling is cheap to test.
- Value comes mainly through exposure = target_vol / forecast_vol, with a cap. Because HAR forecasts are persistent, the implied target changes slowly, which suits a small account that trades in coarse lots (see Q5).
- Regimes are better used as risk switches (reduce exposure in high-volatility or bear states) than as direction signals. The out-of-sample evidence for regime-based trading profits after costs is thin.

### Gaps
- I found no peer-reviewed, out-of-sample, after-cost study of BTC volatility targeting specifically. Its benefit rests on general results and vendor backtests.
- I could not read the full tables (losses, Model Confidence Set results, sample periods) of the arXiv papers.
- The size of the HAR-over-GARCH gain in dollar risk terms (for example, VaR breach rates for a small account) was not quantified in any source found.

## Q2. What does recent literature say about predicting BTC direction (daily or intraday) with ML, after costs and proper validation? Which practices avoid leakage?

### Takeaway
Out-of-sample directional accuracy for BTC clusters in the low-to-mid 50% range. Edges that look statistically significant usually do not survive realistic costs. Short horizons are hit hardest because cost per trade is fixed while expected move per trade is small. Leakage control (purging and embargo, point-in-time data, and for LLMs, post-cutoff test windows) is a prerequisite for believing any result.

### Cited Findings
- A 2026 review of peer-reviewed BTC prediction work: ML and DL models "rarely beat simpler benchmarks out of sample". Even statistically significant edges often fail to produce economic value after costs. Out-of-sample directional accuracy is "broadly in the low-to-mid 50s" in one cited study — [arXiv 2606.00071 (snippet)](https://arxiv.org/pdf/2606.00071)
- A multi-timeframe feature-engineering study: a gross +35.97% return in its 2025 out-of-sample holdout "becomes negligible" after realistic round-trip fees. It argues ROC-AUC around 0.60 is unlikely to give meaningful net returns — [MDPI Forecasting 8(3):40](https://www.mdpi.com/2571-9394/8/3/40)
- Walk-forward hourly BTC/USDT 2018-2025 with 27 folds and 10 bp costs: 251 trades out of sample, but many quarterly folds have fewer than 20 trades, so fold-level results are statistically weak — [arXiv 2606.00060 (snippet)](https://arxiv.org/html/2606.00060v1); [ResearchGate copy](https://www.researchgate.net/publication/405440975_Machine_Learning-Based_Bitcoin_Trading_Under_Transaction_Costs_Evidence_From_Walk-Forward_Forecasting)
- A KIT study of short-term BTC ML prediction: average return per trade rises with longer horizons, and costs strongly affect short-horizon strategies — [KIT publication](https://publikationen.bibliothek.kit.edu/1000150665/149388567)

**Leakage controls**
- Purged k-fold (López de Prado, 2017; *Advances in Financial Machine Learning*, 2018, ch. 7) removes training observations whose labels overlap the test period. An embargo adds a buffer after the test set. Combinatorial purged CV (CPCV) produces many backtest paths, giving a distribution of performance rather than one path — [Wikipedia: Purged cross-validation](https://en.wikipedia.org/wiki/Purged_cross-validation); [IBKR Quant: purging, embargoing, combination](https://www.interactivebrokers.com/campus/ibkr-quant-news/cross-validation-in-finance-purging-embargoing-combination/); [temporalcv docs](https://temporalcv.readthedocs.io/en/latest/api/cv_financial.html)
- LLM-specific leakage: agents trained on historical news without modeled ingestion lag or embargo "are likely to exhibit inflated backtest performance" — [arXiv 2605.19337 (snippet)](https://arxiv.org/html/2605.19337v1). Models can profit from memorized outcomes, and effective knowledge cutoffs can lie months away from vendor-stated dates — [arXiv 2611.06808 (snippet)](https://arxiv.org/pdf/2611.06808). Look-Ahead-Bench is a standardized benchmark for look-ahead bias in point-in-time LLMs — [arXiv 2601.13770 (snippet)](https://arxiv.org/pdf/2601.13770). StockBench evaluates only on data after model cutoffs — [arXiv 2510.02209 (snippet)](https://arxiv.org/html/2510.02209v1)

### Inferences
- For a daily-rebalanced BTC system, a directional model should be treated as having zero edge unless it beats buy-and-hold and a volatility-scaled buy-and-hold net of costs, in walk-forward tests with purging and embargo, over several regimes, with enough trades per fold to matter.
- With AUC around 0.55-0.60 and only one asset, the number of independent daily bets per year (~365) is too small to detect a small edge quickly. Prefer magnitude (volatility) forecasts, which are far more predictable.
- Point-in-time discipline: timestamp every feature by when it became available (not when the bar closed in hindsight), and apply an embargo at least as long as the label horizon plus any data-publication lag.

### Gaps
- I could not open the walk-forward paper's net Sharpe or return numbers (arXiv blocked).
- I found no study on BTC/USDT spot at daily horizon with 0% fees. At zero fees the cost hurdle is only spread plus slippage, and no source quantified whether known weak edges survive in that case.

## Q3. What are best practices for production model monitoring (data freshness, drift, calibration, automatic fallback)?

### Takeaway
Monitor in layers: data quality and freshness first, then input drift, then prediction drift, then realized performance and calibration once labels arrive. Many apparent drifts are pipeline bugs. Use sequential tests (CUSUM or anytime-valid methods) so repeated checks do not raise false alarms. Pre-define thresholds, owners and runbooks, with an automatic fallback to a simple baseline when checks fail.

### Cited Findings
- Data drift means the input distribution changes. Concept drift means the input-output relationship changes, so the learned ground truth is no longer valid — [Datadog: ML model monitoring best practices](https://datadoghq.com/blog/ml-model-monitoring-in-production-best-practices/)
- Pipeline changes (column rename, unit change, new null pattern) can look like concept drift but are fixed by a pipeline patch, so check data quality first. Recommended order: data quality checks (nulls, types, out-of-range values), then input distribution monitoring, then prediction drift tracking. With delayed labels, prediction-distribution shift is the earliest proxy, and performance metrics come after actuals arrive. Retraining should be trigger-based, with an assigned model owner and drift thresholds and runbooks agreed in advance — [MLflow: Why monitor model drift](https://mlflow.org/articles/tags/model-drift-impact/)
- Datadog notes models generally need retraining at a set cadence. This contrasts with MLflow's trigger-based approach, and the two can be combined — [Datadog](https://datadoghq.com/blog/ml-model-monitoring-in-production-best-practices/)
- Store training data distribution, validation prediction distribution and key feature statistics with each model version. Set thresholds with domain knowledge to avoid alert fatigue — [BEE-30083 ML Monitoring and Drift Detection](https://alivedise.github.io/backend-engineering-essentials/ai-backend-patterns/ml-monitoring-and-drift-detection)
- Calibration monitoring: any fixed-sample test applied repeatedly to an unbounded stream will eventually false-alarm. PITMonitor tracks probability integral transforms with anytime-valid false-alarm control from the first observation — [arXiv 2603.13156 (snippet)](https://arxiv.org/abs/2603.13156). A CUSUM chart with dynamic limits detects miscalibration from predictions and outcomes alone, without access to the model internals. It requires specifying out-of-control values in advance — [arXiv 2510.25573 (snippet)](https://arxiv.org/abs/2510.25573v1)
- Fallback pattern: constraint violations trigger automated fallback (here, pricing) plus override tickets that need human approval — [arXiv 2512.20932 (snippet)](https://arxiv.org/pdf/2512.20932). A shadow model that wants very different parameters can signal drift — [BEE-30083](https://alivedise.github.io/backend-engineering-essentials/ai-backend-patterns/ml-monitoring-and-drift-detection)
- Amazon SageMaker Model Monitor is a reference design for continuous data-quality, drift and bias monitoring of deployed models — [arXiv 2111.13657 (snippet)](https://arxiv.org/pdf/2111.13657)

### Inferences
- For a volatility-targeting bot, monitor:
  - (a) data freshness: last-bar age, missing 5-minute bars per day, exchange timestamp skew;
  - (b) input sanity: RV in a plausible range, jumps flagged;
  - (c) forecast drift: forecast vs trailing RV ratio;
  - (d) realized QLIKE or MSE of log RV against a naive or EWMA benchmark on a rolling window;
  - (e) calibration: the coverage rate of forecast volatility bands (for example, how often |return| > 2·forecast sigma), checked with CUSUM.
- Automatic fallback ladder: model forecast, then EWMA or trailing-RV forecast, then a fixed conservative exposure, then flat. Each step triggers on stale data or failed checks, and stepping back up requires several consecutive healthy checks (hysteresis), so the system does not flap between modes.

### Gaps
- I found no authoritative source on circuit-breaker design for ML serving (states, hysteresis), and none specific to trading-model calibration monitoring.
- The multivocal review of ML monitoring (arXiv 2611.23293) could not be read.

## Q4. What are proven, safe uses of LLM agents in trading systems, and what guardrails and evaluation are recommended?

### Takeaway
As of 2024-2026, rigorous evaluations show LLM agents do not reliably beat buy-and-hold when given trading authority. Reported wins shrink with longer windows, wider universes, post-cutoff data and bias controls. Live tournaments show large dispersion and big losses. LLMs are also highly manipulable by credible-looking false news. The defensible roles are advisory and read-only, with deterministic code holding final authority:
- monitoring summaries and anomaly triage;
- incident explanation;
- code and config review;
- research assistance.

Guardrails: least privilege, untrusted-data separation, human approval for any state-changing action, and batch or cached calls for cost.

### Cited Findings
**Evidence on LLMs as traders**
- FINSABER: earlier LLM-trading studies tested 3-8 stocks over a few months. Over about 20 years and 100+ stocks without survivorship bias, the reported LLM advantages "deteriorate significantly". The authors say the barrier is missing regime-aware risk control, not model scale — [arXiv 2505.07078 (snippet)](https://arxiv.org/abs/2505.07078); [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5287013)
- StockBench (post-cutoff, DJIA stocks; GPT-5, Claude-4, Qwen3, Kimi-K2, GLM-4.5): "most models struggle to outperform" equal-weight buy-and-hold. Static financial-QA skill "does not necessarily translate" into trading — [arXiv 2510.02209 (snippet)](https://arxiv.org/html/2510.02209v1)
- A 2026 survey of LLM trading agents says DeepFund found most models failed to beat buy-and-hold, and AI-Trader found general intelligence did not translate into trading skill, with risk control what made performance hold up — [arXiv 2611.40358 (snippet)](https://arxiv.org/pdf/2611.40358)
- A critical review of backtesting validity and reporting in LLM trading-agent papers exists, but its contents were not readable here — [arXiv 2611.24133 (title)](https://arxiv.org/pdf/2611.24133). Another 2026 paper says most prior trading-agent work evaluates "on short historical windows without bias control" — [arXiv 2605.24564 (snippet)](https://arxiv.org/pdf/2605.24564)
- TradingAgents (Xiao et al., Dec 2024, revised through 2025) is a bull/bear debate framework on GPT-4o and o1-preview. It claims better cumulative return, Sharpe and max drawdown than baselines. The test window and figures were not retrievable here — [arXiv 2412.20138 (snippet)](https://arxiv.org/abs/2412.20138); [DigitalOcean guide](https://www.digitalocean.com/resources/articles/tradingagents-llm-framework)
- Alpha Arena Season 1 (Nof1, about Oct 18 - Nov 3, 2025): 6 frontier models, $10,000 each, trading crypto perpetuals on Hyperliquid. Qwen3 Max finished about +22% and DeepSeek v3.1 about +10%. GPT-5 ended near $3,733 (about -63%), and more than half finished in the red. Gemini's flip-flopping between bullish and bearish stances was cited as a loss driver — [GNcrypto](https://www.gncrypto.news/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/); [iWeaver](https://iweaver.ai/blog/alpha-arena-ai-trading-season-1-results); [ForkLog](https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/amp); [Decrypt](https://decrypt.co/345006/ai-crypto-trading-showdown-deepseek-grok-winning-gemini-implodes?amp=1)
- Correlated bias: a 2026 paper titled "Unanimously Bullish" reports correlated bias among supposedly independent LLM trading signals (title-level only) — [arXiv 2611.38503](https://arxiv.org/pdf/2611.38503)

**Failure modes: manipulation and injection from data**
- Fabricated news beats explicit prompt injection. Over about 10,000 decisions on 15 US stocks, prompt injection had a 14% attack success rate, fabricated news 62%, and two 30-word templates 100% on all 15 stocks. Removing credibility cues ("BREAKING", a named source) dropped success from 100% to 0% with the same false claim — [arXiv 2610.26438 (snippet)](https://arxiv.org/pdf/2610.26438)
- Homoglyph and hidden-text headline edits (Rizvani, Apruzzese, Laskov, Jan 2026) caused 99% misclassification in a FinBERT pipeline and cut annual returns by up to 17.7 percentage points — [arXiv 2601.13082 (snippet)](https://arxiv.org/html/2601.13082v1)
- In multi-agent trading systems, hidden instruction blocks appended to real social-media posts can target trader and risk-manager agents — [arXiv 2608.24069 (snippet)](https://arxiv.org/pdf/2608.24069)

**Evidence on "safe" ops roles (also imperfect)**
- In cloud RCA, competitive open-source LLMs show "sub-guessing performance" as workflow complexity grows. Failures include misreading metric direction, confusing symptom observers with root causes, and unjustified claims about specific instances — [University of Waterloo WISE Lab](https://uwaterloo.ca/waterloo-intelligent-systems-engineering-lab/projects/llm-reasoning-failures-cloud-root-cause-analysis)
- ORCA-bench: on-call agents "lock onto louder symptoms" and struggle to attribute severity to distinct events — [arXiv 2607.28545 (snippet)](https://arxiv.org/pdf/2607.28545)
- Microsoft's 2024 ReAct agent for cloud incident RCA is the early baseline. Adding incident discussion text as input did not significantly improve performance — [arXiv 2403.04123 (snippet)](https://arxiv.org/html/2403.04123v1)

**Guardrails**
- OWASP LLM Top 10 2025: LLM01 prompt injection exists because models process trusted instructions and untrusted data in the same context. LLM06 excessive agency comes from excessive functionality, permissions or autonomy. Mitigations include limiting tools and permissions to the minimum and enforcing privilege control on backend access — [HackerOne on OWASP 2025](https://www.hackerone.com/blog/owasp-top-10-llms-2025-how-genai-risks-are-evolving); [Invicti](https://www.invicti.com/fr/blog/web-security/owasp-top-10-risks-llm-security-2025). In the 2026 edition, excessive agency rose to LLM03 — [Cloud Security Alliance](https://cloudsecurityalliance.org/articles/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters); [Check Point](https://blog.checkpoint.com/ai-security/reading-the-signals-in-the-owasp-llm-top-10-2026/)
- Anthropic's guidance:
  - prompt-injection defense is layered (training, classifiers that flag injections in tool results, production monitoring, red-teaming);
  - risk grows with the tools and access an agent has, so restrict tool capabilities;
  - per-action permissions can be set to always-allow, needs-approval or block, and plan-then-approve flows exist;
  - Anthropic states these safeguards "are not a guarantee".
  — [Anthropic: Trustworthy agents](https://www.anthropic.com/research/trustworthy-agents); [Anthropic framework for safe and trustworthy agents](https://www.anthropic.com/news/our-framework-for-developing-safe-and-trustworthy-agents); [Claude docs: mitigating jailbreaks and prompt injections](https://platform.claude.com/docs/en/docs/mitigating-jailbreaks-prompt-injections); [Anthropic Engineering: how we contain Claude](https://anthropic.com/engineering/how-we-contain-claude)

**Cost control**
- The Batch API gives a 50% discount on input and output tokens. Prompt-caching multipliers stack with the batch discount. Caching has a default 5-minute and an optional 1-hour duration — [Claude pricing docs](https://docs.claude.com/en/docs/about-claude/pricing); [Claude prompt caching docs](https://docs.claude.com/en/docs/build-with-claude/prompt-caching); [Anthropic: Message Batches API](https://anthropic.com/news/message-batches-api); [Simon Willison, Oct 2024](https://simonwillison.net/2024/Oct/8/anthropic-batch-mode)

### Inferences
- Safe role design for a small bot:
  - The LLM reads redacted, structured telemetry (no secrets) and outputs advice or flags against a fixed schema.
  - Only deterministic, tested code can change orders or exposure, within hard limits that the LLM cannot widen.
  - Any LLM-proposed config change goes through human approval and an automatic test suite.
  - External text (news, social media, exchange announcements) is never passed to the LLM as instructions, and the LLM gets no tools that move money.
- Alpha Arena is one 17-day sample per model, so its rankings are statistically meaningless. Its useful lessons are qualitative: high leverage plus frequent stance flips plus no memory or position limits led to large drawdowns.
- How to evaluate an LLM supervisor: replay labeled historical incidents (known root causes) and score precision and recall of flags, false-alarm rate per week, and rate of unsupported claims (each claim must cite a log line or metric). Compare against a rules-only baseline, because RCA studies show LLMs fixate on loud symptoms.
- Cost: run routine summaries as batched, cached-prefix calls on a schedule (daily or hourly), reserve real-time calls for alerts, and cap tokens per day with a hard budget switch.

### Gaps
- I found no rigorous study measuring the benefit of LLM ops supervisors in live trading systems (incident MTTR, avoided losses). The evidence is from adjacent AIOps benchmarks.
- No source audits FinMem specifically, and TradingAgents' exact test window and numbers could not be read.
- Current per-model Claude prices and cache multipliers were not captured in snippets. Check the pricing page.

## Q5. For a ~100 USD account with ~12-15 USD minimum orders and 0% (possibly promotional) fees, what execution policy minimizes tracking error to a daily target exposure?

### Takeaway
At this size, market impact is nil, so TWAP, VWAP and iceberg logic is irrelevant. Tracking error is dominated by three things:
- the minimum-notional lot size (each trade moves exposure by at least about 12-15% of equity);
- non-fills of passive orders, which are adversely selected;
- rejections from precision, minimum-notional and rate-limit rules.

Policy: a no-trade band at least one minimum lot wide, then post-only at the touch with a short deadline and a bounded number of reprices, then fallback to an immediate taker order while fees are zero. Measure everything as implementation shortfall against the decision-time mid, plus markouts on maker fills, and verify the actual fee charged on each fill because zero-fee promotions end.

### Cited Findings
**Maker vs taker and adverse selection**
- For maker orders, fill likelihood and subsequent short-term returns are negatively correlated, which makes maker strategies hard to run well. For taker orders the main hurdle is the taker fee, not adverse selection. Taker orders always fill immediately, while maker orders fill with probability below 1, after a delay, if at all — [arXiv 2502.18625 "To Make, or to Take" (snippet)](https://ar5iv.labs.arxiv.org/html/2502.18625); [ResearchGate copy](https://www.researchgate.net/publication/388941731_To_Make_or_to_Take_That_Is_the_Question_Impact_of_LOB_Mechanics_on_Natural_Trading_Strategies)
- Deeper limit fills carry bigger favorable markouts but happen less often, so a higher per-fill markout does not mean higher profit. Expected markouts of best-price limit fills are about 0.5 ticks when prices are stable — [arXiv 2502.18625 v2 "The Market Maker's Dilemma" (snippet)](https://arxiv.org/html/2502.18625v2)
- A markout is the mid-price move after a fill. Tag fills as passive or aggressive: markouts on maker fills measure adverse selection, while on taker fills they mostly reflect your own impact. Measure at several horizons (for example 100 ms, 1 s, 10 s). Maker edge is roughly fill probability × (half-spread + rebate) minus adverse selection — [HFT Trading Book: maker vs taker](https://hftradingbook.com/microstructure/maker-taker); [HFT Trading Book: performance attribution](https://hftradingbook.com/performance/attribution) (practitioner content)

**Exchange mechanics (Binance spot as the reference CEX)**
- LIMIT_MAKER is a limit order rejected if it would immediately match and trade as taker, also called POST-ONLY — [Binance spot trading endpoints (snippet)](https://developers.binance.com/legacy-docs/binance-spot-api-docs/rest-api/trading-endpoints). The rejection is reported as error -2010 "Order would immediately match and take" (third-party, unverified against the current official error list) — [order type edge cases blog](https://nikhilpadala-site.pages.dev/blog/order-type-edge-cases); [Binance dev forum](https://dev.binance.vision/t/order-would-trigger-immediately-error/245)
- Rate limits:
  - limit types are REQUEST_WEIGHT and ORDERS over SECOND, MINUTE, HOUR or DAY intervals; examples show ORDERS 50 per 10 s and 160,000 per day (illustrative values);
  - rejected or unsuccessful orders "might or might not" count toward ORDERS;
  - HTTP 429 means limit exceeded and comes with a Retry-After header;
  - repeated violations bring automated IP bans (HTTP 418) lasting 2 minutes to 3 days;
  - limits are per IP, not per API key; /sapi endpoints return 429 without the 418 escalation.
  — [Binance REST API limits (snippet)](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/limits); [legacy limits page](https://developers.binance.com/legacy-docs/binance-spot-api-docs/rest-api/limits)
- Binance also has spot unfilled-order-count rules (content not read) — [Binance: Spot Unfilled Order Count Rules](https://developers.binance.com/en/docs/products/spot/faqs/order_count_decrement)

**Zero-fee promotions are temporary and change behavior**
- Binance offered zero maker and taker fees on BTC/FDUSD from Aug 2023 — [CoinGape](https://coingape.com/binance-announces-zero-fee-bitcoin-and-ethereum-trading-bullish-for-crypto-market/amp); [The Block: Binance lists FDUSD](https://www.theblock.co/amp/post/241443/binance-lists-fdusd). It ended the FDUSD zero-fee promotion for Regular and VIP1 users on 2024-04-25 06:00 UTC — [Binance announcement](https://www.binance.com/en-AE/support/announcement/binance-updates-the-fdusd-zero-trading-fee-promotion-for-regular-and-vip-1-users-3d8514bbc817423eba52fb23483bcbed). A zero maker fee remained on FDUSD pairs after that date — [The Block](https://www.theblock.co/amp/post/300748/fdusd-trading-dominance-persists-despite-binance-ending-zero-fee-promotion)
- When Binance removed zero fees on BTC/TUSD, that pair's volume fell 88% — [crypto.news](https://crypto.news/btc-tusd-volume-tumbles-88-as-binance-removes-zero-fees/). Bloomberg tied Binance's 2023 BTC volume drop to the end of zero-fee trading — [Bloomberg, Sep 2023](https://www.bloomberg.com/news/articles/2023-09-21/binance-s-drop-in-bitcoin-btc-trading-volume-is-likely-tied-to-zero-fee-halt)

**Implementation shortfall**
- Perold (1988, Journal of Portfolio Management 14(3):4-9) defines implementation shortfall as paper portfolio at the decision price versus the actual portfolio after frictions. It is the difference between decision price and final execution price including fees ("slippage"). The usual decision price is the close or the arrival price. It decomposes into delay cost, execution cost and opportunity cost (the unfilled part) — [Wikipedia: Implementation shortfall](https://en.wikipedia.org/wiki/Implementation_shortfall); [Kearns, Implementation Shortfall (UPenn)](https://www.cis.upenn.edu/~mkearns/finread/impshort.pdf)
- Hasbrouck's notes use the bid-ask midpoint at decision time ("BAM") as the pre-trade benchmark. Example: 20.067 − 20.035 = $0.032 per share — [NYU Stern, Hasbrouck trading costs notes](https://pages.stern.nyu.edu/~jhasbrou/Teaching/POST%202015%20Fall/classNotes/STPPTradingCosts.pdf)

### Inferences
These are my synthesis, built on the findings above.
- Lot-size arithmetic: with equity of about $100 and a minimum notional of $12-15, exposure can only move in steps of at least 12-15 percentage points. The best achievable tracking error to a continuous target is therefore set by the band, not by order tactics. Use a no-trade band of about 1.05-1.2 × minNotional, so that rounding plus small price moves do not push an order below the minimum. Most daily volatility-target adjustments will then produce no trade.
- Position dust: a holding below the minimum notional may be unsellable in part. Sell the full position when the target goes to zero or below the minimum, and track dust explicitly.
- Order tactic at 0% fees:
  1. At the decision time, record the decision mid.
  2. Place a post-only limit at the best bid (for buys) or best ask (for sells).
  3. Reprice at most N times over a deadline of minutes to under an hour, shorter when the volatility forecast is high.
  4. At the deadline, send an IOC or market order for the remainder.

  With zero taker fees, the cost of crossing is only the half-spread on a very liquid pair. The documented risk of passive orders is that fills are adversely selected and non-fills happen when price moves away, which is exactly the opportunity cost that hurts tracking. If the promotion ends and taker fees return, lengthen the passive window and widen the band.
- Rejection handling:
  - round quantity down to stepSize and price to tickSize, then recheck minNotional after rounding;
  - treat a post-only rejection (-2010) as "the price moved", re-read the book and reprice, with a cap on retries so rejections do not eat the ORDERS rate limit;
  - honor Retry-After on 429 and stop all order flow after any 418.
- Measurement per trade:
  - IS (bps) = side × (avg fill price − decision mid) / decision mid + fee, plus opportunity cost of any unfilled part, valued at the next decision mid;
  - markouts of maker fills at 1 s, 10 s, 1 min and 5 min;
  - fill rate and time-to-fill for post-only orders;
  - the fee actually charged, read from each fill's commission field and checked against the balance change.

  Compare monthly against a pure-taker counterfactual (cross the spread at the decision time) to see whether maker-first actually saves money at this size.

### Gaps
- Exact Binance filter formulas (PRICE_FILTER, LOT_SIZE, NOTIONAL/MIN_NOTIONAL, applyMinToMarket, avgPriceMins) could not be fetched. Read them from `exchangeInfo` for the actual symbol.
- I found no source giving empirical BTC spot fill probabilities or markouts for tiny post-only orders at the touch on a specific exchange, nor current BTC/USDT quoted spreads. The 0.5-tick markout figure is from a general LOB study, not BTC-specific.
- Whether Binance counts post-only rejections toward ORDERS limits is documented only as "might or might not".
- The current status of any 0% fee promotion on the user's pair and account tier could not be confirmed. The latest found documentation of the FDUSD terms is from April 2024.
