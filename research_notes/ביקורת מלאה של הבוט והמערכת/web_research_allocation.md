# Honest strategy research, forward validation and capital allocation for a small systematic crypto account

Scope note: researched 2026-12-13. Web search worked, but direct page fetches from arxiv.org, wikipedia.org, escholarship.org, people.duke.edu and rdrr.io were blocked by this session's network policy. So most findings below come from abstracts, publisher and repository listings, and search-result excerpts of the primary papers, not from full texts. Exact formulas I could not re-verify in-session are marked as such under Inferences.

## Q1. Which validation methods are best practice today, and how to apply them to a bot that evaluates dozens of strategy families daily?

### Takeaway
The current toolkit has four parts:
- correct the best backtest for the number of trials (Deflated Sharpe Ratio, Harvey-Liu haircuts);
- estimate the probability that the in-sample winner is an out-of-sample loser (PBO via CSCV);
- test the best of a universe against a benchmark with a bootstrap (White's Reality Check, Hansen's SPA);
- use many-path cross-validation (CPCV) rather than a single walk-forward path.

All of them depend on an honest, cumulative count of every variant ever tried. A bot that re-scores dozens of families every day is, for statistical purposes, running a very large and growing number of trials.

### Cited Findings
**Deflated Sharpe Ratio (DSR)**
- The DSR (Bailey and López de Prado, Journal of Portfolio Management, 2014) adjusts a Sharpe ratio for selection bias under multiple testing and for non-normal returns. It applies when the best of many trials is reported. — [SSRN 2460551](https://papers.ssrn.com/abstract=2460551)
- Not counting the trials behind a discovery leads to over-optimistic expectations. When more than one trial is run, the expected maximum Sharpe ratio is greater than the expected Sharpe ratio of a random trial (the "false strategy" effect). — [SSRN 2460551](https://papers.ssrn.com/abstract=2460551); [Deflating the Sharpe Ratio, SSRN 2465675](https://dx.doi.org/10.2139/ssrn.2465675)
- Trials are usually correlated. López de Prado (2018) proposes clustering similar strategies to estimate the effective number of independent trials, and later work bases corrections on that effective number rather than on the raw count of parameter configurations. — [ML4T multiple-testing notebook (Jansen)](https://www.github.com/stefan-jansen/machine-learning-for-trading/blob/main/08_ml4t_workflow/01_multiple_testing); [arXiv 2507.07107](https://arxiv.org/pdf/2507.07107)
- Backtest overfitting is described as a form of selection bias under multiple testing. — [Significance / JRSS 2021](https://academic.oup.com/jrssig/article/18/6/22/7038278)

**Probability of Backtest Overfitting (PBO) via CSCV**
- PBO comes from Bailey, Borwein, López de Prado and Zhu, "The Probability of Backtest Overfitting", Journal of Computational Finance 20(4), DOI 10.21314/JCF.2016.322. — [SSRN 2326253](https://papers.ssrn.com/abstract=2326253); [Risk.net](https://www.risk.net/journal-of-computational-finance/2471206/the-probability-of-backtest-overfitting)
- The authors argue that standard hold-out validation is "unreliable and inaccurate" for investment backtests. They propose combinatorially symmetric cross-validation (CSCV) as a generic, model-free, nonparametric estimator of PBO. — [SSRN 2326253](https://papers.ssrn.com/abstract=2326253); [IDEAS/RePEc](https://ideas.repec.org/a/rsk/journ0/2471206.html)
- The same research line defines a Minimum Backtest Length (MinBTL): the more configurations tried, the longer the backtest must be before the best in-sample Sharpe means anything. — [Chalana summary, U. Washington](https://sites.math.washington.edu/~morrow/336_18/papers17/akshay.pdf); [SSRN 2460551](https://papers.ssrn.com/abstract=2460551)

**Harvey-Liu haircuts and multiple-testing hurdles**
- Harvey and Liu ("Backtesting", 2015) work an example: a single-test t-ratio of 3.0 falls to an adjusted t-ratio of about 2.0 once prior tests are counted. The adjusted t is converted back to a Sharpe ratio, and the percentage gap is the "haircut". — [Harvey & Liu, Backtesting (Duke PDF)](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF); [CME-hosted copy](https://www.cmegroup.com/content/dam/cmegroup/education/files/backtesting.pdf)
- The haircut is non-linear. The highest Sharpe ratios are penalised only moderately and marginal ones heavily, and the authors call a flat 50% haircut rule "a serious mistake". — [Man Institute summary](https://www.man.com/maninstitute/backtesting); [Harvey & Liu PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF)
- Harvey, Liu and Zhu argue that a newly discovered factor should clear a t-ratio above 3.0 rather than 2.0. — [SSRN 2513152](https://papers.ssrn.com/abstract=2513152)
- Harvey and Liu also caution that high Sharpe ratios can come from non-normal returns, and that volatility may not reflect true risk. — [Harvey & Liu PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF)

**White's Reality Check and Hansen's SPA**
- Sullivan, Timmermann and White (Journal of Finance 1999, 54(5):1647-1691) applied White's Reality Check bootstrap to the full universe from which technical rules were drawn: the Brock-Lakonishok-LeBaron rules plus an extended set, on about a century of DJIA data. This quantifies and adjusts for data-snooping bias. — [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:5:p:1647-1691); [Paper PDF (K. Sheppard teaching copy)](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf)
- On the 1987-1996 out-of-sample period, technical rules lost their predictive power for major US indices after the mid-1980s. — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/119144); [FMG DP303](https://www.fmg.ac.uk/sites/default/files/2020-11/dp303.pdf)
- Hansen's (2005) Superior Predictive Ability (SPA) test addresses a weakness of White's Reality Check. Park and Irwin applied both tests to technical rules in US futures. — [HKU paper on SPA](https://hub.hku.hk/bitstream/10722/141768/1/content.pdf?accept=1); [Park & Irwin, AgEcon](https://ageconsearch.umn.edu/record/19039/files/cp05pa01.pdf)

**Cross-validation design**
- Arian, Norouzi Mobarekeh and Seco (Knowledge-Based Systems, 2024) compared validation schemes in a synthetic controlled environment. Combinatorial Purged CV (CPCV) gave lower PBO and higher DSR test statistics. Walk-forward showed "notable shortcomings in false discovery prevention" (higher temporal variability). An S&P 500 check was described as confirming practical applicability. — [SSRN 4778909 copy](https://www.scribd.com/document/725401650/SSRN-id4778909); [Purged cross-validation overview](https://en.wikipedia.org/wiki/Purged_cross-validation)
- Walk-forward produces only one backtest path, which makes overfitting hard to assess. CPCV builds many purged and embargoed train/test splits and so gives a distribution of performance. Walk-forward nonetheless remains the industry standard for realism. — [MQL5 validation pipeline article](https://www.mql5.com/en/articles/21603); [arXiv 2512.12924](https://arxiv.org/pdf/2512.12924)
- In crypto, Han, Kang and Ryu show that a t-test of mean return is "insufficient to test profitability". Once transaction costs and intraday price swings (liquidations) are included, many momentum portfolios with statistically significant returns earn insignificant profits. — [Han, Kang & Ryu (AUT-hosted PDF)](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)

**Practitioner tooling (Freqtrade)**
- Freqtrade ships two separate bias checks. `lookahead-analysis` re-runs each entry and exit on truncated data and flags lookahead bias. It only verifies trades it actually computed, it forces protections off, and it cancels if `minimum-trade-amount` is not met. `recursive-analysis` compares indicator values across different startup-candle counts to catch recursive-indicator warm-up errors. It evaluates only `populate_indicators` and informative pairs, and is explicitly not a full lookahead check. — [Freqtrade lookahead-analysis docs](https://codeclimate.com/github/freqtrade/freqtrade/docs/lookahead-analysis.md/source); [Freqtrade recursive-analysis docs](https://codeclimate.com/github/freqtrade/freqtrade/docs/recursive-analysis.md/source)

### Inferences
**Size of the luck effect for this bot.** I computed the expected maximum annualised Sharpe of N skill-less trials with the False Strategy Theorem approximation, E[max] ≈ σ_SR·[(1−γ)·Φ⁻¹(1−1/N) + γ·Φ⁻¹(1−1/(N·e))], where γ is the Euler-Mascheroni constant. This form is from the DSR paper and was not re-verified in-session.
- If the trial Sharpe ratios have a cross-sectional standard deviation of 0.5, the best of 10, 50, 100 and 1000 trials is expected to show annualised Sharpe of about 0.79, 1.14, 1.27 and 1.63 by luck alone.
- With a dispersion of 1.0 (typical of short crypto windows), the figures are about 1.57, 2.28, 2.53 and 3.26.
- So the "best of today's dozens of families" with a backtest Sharpe of 1-2 is not, by itself, evidence of edge.

**How to apply this to a daily multi-family bot:**
- Keep an append-only trial ledger: every family × parameter set × universe × date window ever scored, including the daily re-fits. N is cumulative and never resets. Report both raw N and effective N (cluster the trials' return series by correlation).
- Compute the DSR of the selected strategy against E[max SR], using raw N for a conservative view and effective N for a central estimate. Require something like DSR ≥ 0.95 before any capital.
- Run CSCV on the T×N matrix of daily returns of all variants of a family (for example S = 16 blocks). A PBO above roughly 0.5 means the in-sample winner is no better than a coin flip at out-of-sample ranking. Treat it as a red flag that blocks promotion.
- Use the incumbent core strategy, not cash, as the benchmark in Reality Check or SPA: H0 is that no candidate beats the core after costs. A stationary or block bootstrap preserves autocorrelation.
- Daily re-scoring over overlapping windows adds trials but almost no independent evidence. Only genuinely new, unseen, post-registration data counts as forward evidence.
- Pre-register each hypothesis: family, parameters, metric and pass threshold, written before the forward data arrives. Keep a never-touched "vault" period for the final check.
- Use profit after realistic costs and liquidation and minimum-order constraints as the test statistic, not mean return (per Han, Kang and Ryu).

### Gaps
- I could not open the full DSR, PBO or Harvey-Liu texts, so the exact numeric haircut tables and the CSCV step-by-step are not quoted from source here.
- I found no published study that applies DSR, PBO or SPA specifically to a continuously re-optimising multi-family crypto bot. The application above is my inference.
- I found no independent replication of the CPCV-over-walk-forward result beyond Arian et al.

## Q2. How long a forward record is needed to distinguish a small edge, and how should a small account decide to keep or stop a satellite strategy?

### Takeaway
Fixed-horizon statistics say that small edges need years of forward data:
- an annualised Sharpe of 0.5 needs on the order of a decade of daily data to be 95% confident it is above zero;
- an annualised Sharpe of 1.0 needs about 2.7 years.

So a small account cannot "prove" a satellite in weeks. Use anytime-valid sequential tests (mSPRT or e-processes), which allow continuous monitoring without inflating false positives. Pair them with pre-set loss budgets that stop a satellite regardless of the statistics.

### Cited Findings
**Minimum track record length (MinTRL)**
- Bailey and López de Prado ("The Sharpe Ratio Efficient Frontier", Journal of Risk 15(2)) define the Probabilistic Sharpe Ratio and MinTRL. MinTRL is the track-record length needed to reject "true Sharpe ≤ threshold" at a given confidence level. — [Risk.net, Journal of Risk](https://www.risk.net/journal-risk/2223785/sharpe-ratio-efficient-frontier); [IDEAS/RePEc](https://ideas.repec.org/a/rsk/journ4/2223785.html)
- The required length grows with negative skewness, fat tails and higher confidence. R's PerformanceAnalytics implements it as `MinTrackRecord`. — [PerformanceAnalytics MinTrackRecord](https://rdrr.io/cran/PerformanceAnalytics/man/MinTrackRecord.html); [arXiv 2101.07217 (FX strategy self-deception)](https://arxiv.org/pdf/2101.07217)

**Anytime-valid sequential testing**
- Johari, Koomen, Pekelis and Walsh ("Always Valid Inference: Continuous Monitoring of A/B Tests", Operations Research 2022, 70(3):1806-1821) show that peeking at fixed-horizon p-values and stopping early inflates Type I error, and that the inflation grows with the horizon. They define always-valid p-values built from the mixture SPRT (mSPRT): rejecting when such a p-value falls below α controls Type I error whenever the user stops. The method was deployed at Optimizely. — [arXiv 1512.04922](https://arxiv.org/abs/1512.04922); [EconPapers](https://econpapers.repec.org/RePEc:inm:oropre:v:70:y:2022:i:3:p:1806-1821); [Simons Institute slides](https://simons.berkeley.edu/sites/default/files/docs/5572/simonsrj.pdf)
- Ramdas, Grünwald, Vovk and Shafer ("Game-Theoretic Statistics and Safe Anytime-Valid Inference", Statistical Science 2023, 38(4):576-601) review e-values and e-processes: betting scores whose guarantees survive optional stopping and optional continuation. Rejecting when an e-process exceeds 1/α controls Type I error at α at any stopping time. — [arXiv 2210.01948](https://arxiv.org/html/2210.01948v2); [CWI repository](https://ir.cwi.nl/pub/33561/33561.pdf); [R. Wang, tiny review of e-values](https://math.uwaterloo.ca/~wang/files/e-review.pdf)
- Grünwald and coauthors (2024) caution that thresholding an e-process into a binary reject decision discards evidence. They recommend reporting the e-value itself as graded evidence. — [arXiv 2409.05654](https://arxiv.org/pdf/2409.05654)
- Ramdas maintains a practical e-value checklist (ICML 2025), and a Ramdas and Wang (2025) monograph now exists. — [e-value checklist (CMU)](https://stat.cmu.edu/~aramdas/icml25/evalue-checklist.pdf); [arXiv 2603.22594 review](https://arxiv.org/pdf/2603.22594)
- Anytime-valid rank tests have been applied to real-time programme evaluation. — [arXiv 2504.21595](https://arxiv.org/pdf/2504.21595)

### Inferences
**How long a record takes (computed).** I used the standard MinTRL form, MinTRL = 1 + [1 − γ₃·SR + ((γ₄−1)/4)·SR²]·(z_α/(SR − SR*))², with SR in per-observation units. This is the form implemented in PerformanceAnalytics; the exact text was not re-verified in-session. With 365 daily observations a year, a one-sided 95% test and SR* = 0:

| True annualised Sharpe | Daily observations needed (normal returns) | With skew −0.5 and kurtosis 10 |
|---|---|---|
| 0.3 | about 10,975 (about 30 years) | about 30 years |
| 0.5 | about 3,952 (about 10.8 years) | about 11 years |
| 1.0 | about 990 (about 2.7 years) | about 2.8 years |
| 1.5 | about 441 (about 1.2 years) | about 1.3 years |
| 2.0 | about 249 (about 0.7 years) | about 0.7 years |

- The higher moments matter little at daily frequency because the per-day Sharpe is small. They matter more for weekly or monthly data, or for strategies with option-like payoffs such as grids.
- The standard error of an annualised Sharpe estimate is roughly 1/√(years). It is about 2.0 after 3 months, 1.4 after 6 months and 1.0 after 1 year. A satellite's 3-month forward Sharpe of +2 is therefore statistically indistinguishable from zero.

**Testing a satellite against the core.** The relevant statistic is usually the satellite's excess return over what the same capital would have earned in the core: its information ratio against the core. Small information ratios (0.3-0.5) are realistic and practically unprovable for a small account within any horizon that matters.

**Suggested promotion and kill rules:**
1. **Shadow or paper period at zero capital,** with realistic fill simulation: maker fill probability, queue position, fees, minimum-order rounding. This records the forward stream.
2. **A pre-registered e-process** on the satellite's daily excess return over the core, for example a betting martingale with a capped bet fraction.
   - Promote to a small capped allocation only when e ≥ 1/α (for example 20 for α = 0.05).
   - Run a mirror e-process for "satellite is worse than core"; reaching its threshold demotes or kills.
   - Because these are anytime-valid, the bot may check them every day without peeking bias.
3. **A loss budget** (for example a fixed fraction of NAV, or a maximum drawdown of the satellite sleeve). Breaching it stops the satellite regardless of the statistics, because statistics cannot protect against regime change.
4. **Time-box:** if neither e-process reaches its threshold within a pre-set horizon, default to "not proven". Capital goes back to the core rather than staying in limbo.

### Gaps
- I did not find a crypto-specific study of how long forward records take to separate skill from luck, or of how well e-process or mSPRT tests perform on fat-tailed, autocorrelated trading returns. The i.i.d. assumptions behind MinTRL and simple betting martingales are violated to some degree.
- I found no published practitioner standard for the length of a paper or shadow period in crypto bots. Industry figures (weeks to months) appear to be convention, not evidence-based.

## Q3. How do practitioners allocate between a core exposure model and satellites when the satellite's edge is unproven, and what rules prevent capital from sitting idle?

### Takeaway
Theory (Kelly) says to size by edge. But estimated edges carry large error, and overbetting is far more costly than underbetting. Practice therefore uses fractional Kelly or, better, explicit drawdown or risk constraints, and treats volatility targeting as a tail-risk tool rather than a reliable source of Sharpe. For an unproven satellite the defensible allocation is close to zero, with a small pre-set "tuition" budget at most. Unallocated capital should default to the core target, never to idle cash.

### Cited Findings
**Kelly and its fractions**
- MacLean, Thorp and Ziemba: fractional Kelly trades growth for security, blending the log-optimal bet with cash for smoother wealth paths but lower expected final wealth. Betting exactly twice the Kelly fraction drives the growth rate to zero (plus the risk-free rate). — [MacLean, Thorp & Ziemba, Good and bad properties of Kelly (Berkeley)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf); [Kelly-Ziemba chapter (Edinburgh)](https://www.maths.ed.ac.uk/mckinnon/blackouts/StochOptFinanceAndEnergySpringer/Chap1_KellyZiemba.pdf)
- Half-Kelly maps to a negative power utility. That mapping is exact for lognormal assets and approximate otherwise, and half-Kelly is a common prudential choice, partly because of downside tail risk. — [Good and bad properties of Kelly](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf); [Kelly criterion overview](https://www.wikipedia.org/wiki/Kelly_criterion)
- Busseti, Ryu and Boyd ("Risk-Constrained Kelly Gambling") call fractional Kelly an ad hoc method. In their simulations, bets from an explicit drawdown-risk constraint outperform fractional-Kelly bets at the same drawdown risk or growth rate. — [arXiv 1603.06183](https://arxiv.org/pdf/1603.06183); [Stanford PDF](https://web.stanford.edu/~boyd/papers/pdf/kelly.pdf)

**Volatility targeting**
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert ("The Impact of Volatility Targeting", Journal of Portfolio Management 2018) studied 60+ assets from 1926. Volatility targeting reduces the likelihood of extreme returns in all asset classes. It raises Sharpe only for "risk assets" (equities, credit) through the leverage effect; one summary gives US equities rising from about 0.40 to 0.48-0.51. The effect on bonds, FX and commodities is negligible. — [Harvey et al., Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf); [Alpha Architect summary](https://alphaarchitect.com/2019/05/22/volatility-targeting-improves-risk-adjusted-returns/); [Quantpedia summary](https://www.quantpedia.com/Blog/Details/the-impact-of-volatility-targeting-on-equities-bonds-commodities-and-currencies); [CFA Digest](https://rpc.cfainstitute.org/research/cfa-digest/2019/07/dig-v49-7-2)
- Critique: Bongaerts, Kang and van Dijk argue that earlier volatility-targeting results contain look-ahead bias from an ex-post scaling factor. Their implementable version does not consistently improve risk-adjusted performance in international equities and can significantly overshoot the volatility target. I attribute this from a search excerpt; the hosted PDF appears to be their paper. — [core.ac.uk PDF](https://core.ac.uk/download/328853217.pdf)
- Cederburg, O'Doherty, Wang and Yan (Journal of Financial Economics 2020, 138(1):95-117) tested 103 equity strategies. They found no statistical or economic evidence that volatility-managed spanning-regression alphas hold up. Real-time implementable versions typically underperform the unscaled portfolios, which they attribute to unstable regression parameters. — [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117); [Lehigh PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf); [Alpha Architect summary](https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/)

**Trend sleeves (context for what a core or satellite can deliver)**
- Hurst, Ooi and Pedersen ("A Century of Evidence on Trend-Following Investing", Journal of Portfolio Management 2017) cover 67 markets since 1880. Time-series momentum did well in 8 of the 10 largest 60/40 drawdowns, but suffered drawdowns of up to about 25% over extended periods. — [Hurst, Ooi & Pedersen PDF (Yale-hosted)](https://fairmodel.econ.yale.edu/ec439/hurst.pdf); [Alpha Architect summary](https://alphaarchitect.com/2018/02/08/time-series-momentum-aka-trend-following-the-historical-evidence/)

### Inferences
**Sizing an unproven satellite**
- With an estimated information ratio near zero and a t-stat below 2, a Kelly-optimal allocation computed on a shrunk (Bayesian or posterior) edge is close to zero. A fractional Kelly of an unshrunk backtest edge is exactly the overbetting the MacLean-Thorp-Ziemba results warn about, because backtest edges are inflated by selection (Q1).
- Practical rule: a satellite receives capital only after passing the forward gate in Q2, and then only a capped risk budget (for example 5-20% of portfolio risk). The cap scales up slowly with forward evidence measured as a growing e-value, not with backtest Sharpe.

**Preventing idle capital**
- Define the core as the default owner of all capital. Any satellite's unused allocation, and any capital released when a satellite is demoted, automatically counts toward the core's target exposure.
- A satellite borrows from the core and returns to it; it never holds unallocated cash on its own behalf.
- This makes "capital sitting idle" impossible by construction, and it makes satellite performance measurable as excess over core.

**Volatility targeting in BTC**
- Because BTC is a "risk asset" with leverage-effect-like behaviour, volatility scaling of the core is defensible mainly to cut the left tail.
- Expected Sharpe gains should be treated as unproven out of sample, given the Cederburg and Bongaerts critiques.
- Use only ex-ante volatility estimates, and cap leverage at 1× in a spot account.

**Drawdown control.** Prefer an explicit drawdown or loss-budget constraint (Busseti-Ryu-Boyd) over a heuristic Kelly fraction. For a small account the binding constraint is often operational (minimum orders, fees) rather than statistical (see Q4).

### Gaps
- I found no peer-reviewed study specifically on core-satellite allocation rules for systematic crypto portfolios, or on "when not to allocate to an unproven satellite". The rules above are inferences from Kelly, multiple-testing and sequential-testing literature.
- I did not find crypto-specific out-of-sample tests of volatility targeting for BTC in peer-reviewed venues within the search budget.
- Risk parity was not researched in depth. With a single dominant asset (BTC) and a few satellites, inverse-volatility weighting across sleeves is the relevant simple form, but I found no crypto-specific evidence to cite.

## Q4. Rebalancing bands, minimum order sizes and execution quality: how to track a target exposure with a ~100 USD account and ~12-15 USD minimum orders at minimal cost

### Takeaway
Optimal rebalancing under transaction costs uses a no-trade band around the target, not calendar trading, and threshold policies cut costs materially. With a ~100 USD account, though, the exchange minimum order of ~12-15 USD sets the band from below: exposure can only move in steps of about 12-15% of NAV. Tracking error against a "paper" target is unavoidable and should be measured and attributed, not chased with extra trades. At this size, deposits and fee level dominate any plausible alpha.

### Cited Findings
**Exchange minimums and fees**
- Binance spot applies a per-symbol NOTIONAL (formerly MIN_NOTIONAL) filter: an order passes only if price × quantity ≥ minNotional (and ≤ maxNotional for NOTIONAL). An `applyMinToMarket` flag decides whether the minimum applies to market orders, which are checked against an average price. Live values must be read from `/api/v3/exchangeInfo`; documentation examples show 5 and 10. — [Binance spot API filters](https://developers.binance.com/docs/binance-spot-api-docs/filters); [Binance Academy, spot trading rules](https://www.binance.com/lv/academy/articles/binance-spot-trading-rules-a-comprehensive-guide); [Binance order filters explainer](https://sammchardy.github.io/binance-order-filters)
- Kraken sets minimums per base currency, with examples such as 0.0001 BTC and 0.01 ETH. Recent versions of its help article list cash order minimums of about 5 USD/EUR/GBP, and Kraken warns that minimums change without notice. — [Kraken support, minimum order sizes](https://support.kraken.com/hc/articles/205893708-minimum-order-size-volume-for-trading)
- Kraken Pro's entry-tier spot fees are region-dependent; the AU and UK pages list 0.40% maker and 0.80% taker. Tiers fall with 30-day volume, down to 0.00% maker and 0.05% taker at the top across products. — [Kraken Pro fees (AU)](https://www.kraken.com/en-au/pro/fees); [Kraken fee schedule](https://kraken.com/features/fee-schedule)

**Rebalancing bands**
- Leland (1996): under proportional costs the optimal policy is a no-trade band around the target, whose width depends on costs, asset volatility and the target mix. In an example it cut turnover by almost 50% versus quarterly rebalancing. — [Leland 1996 working paper](https://econwpa.ub.uni-muenchen.de/econ-wp/fin/papers/9610/9610004.pdf)
- The band result goes back to Constantinides and to Davis and Norman (1990), with the no-trade region a wedge in wealth space. For small costs the band width scales with the cube root of the proportional cost (Martin and Schöneborn). — [Leland 1996](https://econwpa.ub.uni-muenchen.de/econ-wp/fin/papers/9610/9610004.html); [arXiv 1103.4934](https://www.arxiv.org/pdf/1103.4934)
- Norges Bank Investment Management published a discussion note comparing no-trade band rebalancing rules with expected returns and transaction costs. — [NBIM discussion note](https://www.nbim.no/contentassets/8cb41f89dce345f5a6a295238f7872fb/no-trade-band-rebalancing-rules-expected-returns-and-transaction-costs.pdf)
- Vanguard: before costs, calendar and threshold rebalancing deliver similar returns; after costs, threshold rebalancing consistently wins.
  - For a hypothetical 60/40 portfolio over 10 years, a 200/175 bps threshold policy (trade when drift reaches 2 pp, restore to 1.75 pp) had expected transaction costs about 13-17 bps lower than monthly or quarterly calendar rebalancing, and potentially 11-18 bps higher annual returns.
  - Costs rise in volatile markets, and the optimum is "neither too frequent nor too infrequent".
  - These are Vanguard's own simulations.
  — [Vanguard, The rebalancing edge](https://corporate.vanguard.com/content/dam/corp/research/pdf/the_rebalancing_edge_optimizing_target_date_fund_rebalancing_through_threshold_based_strategies.pdf); [Vanguard, Rational rebalancing](https://corporate.vanguard.com/content/dam/corp/research/pdf/rational_rebalancing_analytical_approach_to_multiasset_portfolio_rebalancing.pdf); [Vanguard TDF rebalancing perspective, Jan 2025](https://workplace.vanguard.com/insights-and-research/perspective/vanguards-approach-to-target-date-fund-rebalancing.html)

**Execution quality**
- Implementation shortfall (Perold 1988) compares a paper portfolio traded at decision prices with the real portfolio; the end-of-period gap is the shortfall. For a buy, IS = execution price − benchmark price, with the sign reversed for a sell. Hendershott, Jones and Menkveld extend it to separate transitory price components. — [Hendershott, Jones & Menkveld chapter](https://faculty.haas.berkeley.edu/hender/chapter_ELOv5.pdf); [Hasbrouck TCA slides (NYU)](https://pages.stern.nyu.edu/~jhasbrou/Teaching/POST%20Draft%20syllabus/OLDpowerpoints/transactionCostAnalysis.pdf)
- Markouts compare the execution price with the mid at later horizons. Consistently adverse markouts indicate adverse selection, which is especially relevant for passive (maker) fills. Markouts cover only filled orders and are noisy per trade, so they must be aggregated and controlled for symbol, volatility and spread. They sit alongside implementation shortfall, spread cost, realised impact and completion risk in transaction-cost analysis. — [KX glossary: markouts](https://kx.com/ja/glossary/what-is-markout-and-how-is-it-calculated/); [Nasdaq: what markouts are and why they don't always matter](https://www.nasdaq.com/articles/what-markouts-are-and-why-they-dont-always-matter-2020-07-23)
- Adverse selection and opportunistic savings are the two residual parts of shortfall once short-term alpha and market impact are removed (Altunata, Rakhlin and Waelbroeck, as cited in a patent description). — [USPTO patent 8296221](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8296221)

### Inferences
**The minimum order quantises exposure**
- With NAV ≈ 100 USD and a minimum order of 12-15 USD, every executable trade moves exposure by at least 12-15 percentage points.
- If the bot always rounds to the nearest executable step, the average residual error is about a quarter of a step (about 3-4 pp of NAV) and the worst case about half a step (about 6-7.5 pp).
- This floor on tracking error is structural. It should be reported as a separate "quantisation" component of tracking error, not blamed on the strategy or on execution.

**Band design**
- Set the no-trade band so that trades are only triggered when |target − actual| ≥ the minimum order value (plus a fee or spread buffer). Each trade then has a single executable size and is not immediately reversed.
- A Vanguard-style "trade to near the band edge" partial correction is usually impossible here, because the correction would be smaller than the minimum order. Trading to target once the threshold is crossed is the practical choice.
- Add hysteresis (a wider threshold for direction reversals) to avoid ping-pong around the threshold.

**Use cash flows to rebalance.** Route deposits (and any withdrawals) to the underweight side first. A deposit of at least the minimum order is a free rebalance with no sell-side fee.

**Fee arithmetic**
- At 0.10% per side, a 12 USD order costs about 0.012 USD.
- At Kraken entry-tier 0.40% maker or 0.80% taker, it costs about 0.05-0.10 USD.
- Ten round-trips a month at 0.80% taker on 12 USD is about 1.9 USD a month, roughly 23% of a 100 USD account per year. Turnover, not signal quality, can decide the outcome.
- Maker-first execution and a strict monthly turnover budget are the highest-value levers.

**Contributions versus alpha**
- On 100 USD, a very good 10% a year of alpha is about 10 USD a year.
- A 25 USD monthly deposit is 300 USD a year, about 30× as much.
- At this size the priorities, in order, are: avoid losses and fees, keep deposits flowing, then seek edge. Deposits also shrink the quantisation problem, because the minimum order becomes a smaller fraction of NAV.

**Tracking error against the target (core) strategy.** Measure daily the paper-versus-real gap and decompose it, Perold-style, into:
- (a) quantisation from minimum orders and lot steps;
- (b) delay between signal and order;
- (c) spread and fees;
- (d) unfilled or cancelled maker orders (opportunity cost);
- (e) adverse-selection markouts on maker fills at horizons such as 1 minute, 5 minutes, 1 hour and 24 hours.

### Gaps
- I did not verify the current minNotional for specific BTC pairs on Binance, Kraken or other venues. Values are per symbol and change; the user's ~12-15 USD figure may come from a different venue or a quote-currency conversion.
- Binance's current VIP0 spot fee was not verified in this session; the 0.10% above is illustrative.
- I found no academic treatment of rebalancing bands when the minimum order is a large fraction of NAV (a discrete "lumpy" lot problem). The inferences above are first-principles.

## Q5. Evidence on grid/ladder ("buy the dip") strategies and on BTC trend and valuation (MVRV) exposure models out of sample

### Takeaway
**Trend:** time-series momentum in crypto, and BTC specifically, has fairly consistent academic support, including out-of-sample tests. Profitability after realistic frictions is weaker, and it is concentrated in bull markets.

**Valuation:** MVRV-style signals have no peer-reviewed out-of-sample validation I could find. Their historical bands drift, and they are better treated as slow context than as a tested timing model.

**Grids and ladders:** these are structurally contrarian. Under random-walk assumptions their expected return is about zero before costs. In trends they accumulate inventory into drawdowns, which directly opposes the documented momentum effect.

### Cited Findings
**Trend and momentum in crypto**
- Liu and Tsyvinski ("Risks and Returns of Cryptocurrency", Review of Financial Studies 2021; NBER w24877) find a strong time-series momentum effect in cryptocurrency returns, and investor-attention proxies forecast returns. One summary reports that a one-standard-deviation increase in Bitcoin's weekly return is associated with about a 3.16% higher return the next week. Momentum was weaker for Ethereum. Crypto returns have little exposure to stock, currency and macro factors. — [NBER w24877](https://nber.org/papers/w24877); [SSRN 3226806](https://papers.ssrn.com/abstract=3226806); [VoxEU/CEPR column](https://cepr.org/voxeu/columns/risks-and-returns-cryptocurrencies)
- Liu, Tsyvinski and Wu find that market, size and momentum factors capture the crypto cross-section. — [NBER w25882](https://www.nber.org/papers/w25882.pdf)
- Han, Kang and Ryu, under realistic assumptions (costs, liquidation by intraday swings), find strong time-series momentum but weak cross-sectional momentum. Time-series momentum is concentrated in bullish markets, and a strategy that buys the market after it falls yields negative profits in most cases. — [Han, Kang & Ryu (AUT PDF)](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)
- A study of Bitcoin return predictability reports that time-series momentum, economic policy uncertainty and financial uncertainty beat other predictors in in-sample, out-of-sample and asset-allocation tests. — [Southampton ePrints 444582](https://eprints.soton.ac.uk/444582/)
- A 2026 single-author preprint on adaptive trend-following across 150+ crypto pairs reports an out-of-sample Sharpe of 2.41 and a maximum drawdown of −12.7% for 2022-2024. It is unreviewed and the strategy is not plain time-series momentum, so treat it with caution. — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1)
- Additional crypto trend-factor evidence appears in a Journal of Financial and Quantitative Analysis paper on a trend factor in crypto returns. — [JFQA trend factor paper](https://jfqa.org/wp-content/uploads/2024/09/24955-trend-factor-cross-section-crypto-returns.pdf)

**Trend evidence outside crypto, and the caveats**
- Hurst, Ooi and Pedersen's long-run evidence (67 markets, from 1880) supports trend-following generally, with multi-year drawdowns up to about 25%. — [Hurst, Ooi & Pedersen PDF](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Huang, Li, Wang and Zhou ("Time series momentum: Is it there?", Journal of Financial Economics 2020) challenge the statistical evidence for time-series momentum. A UCC working paper finds trend-following returns after financial crises are less than half those in non-crisis periods. — [Alpha Architect summary](https://alphaarchitect.com/2018/02/08/time-series-momentum-aka-trend-following-the-historical-evidence/); [UCC working paper](https://www.ucc.ie/en/media/research/centreforinvestmentresearch/wp/TrendFollowingFeb2014.pdf)
- In equities, data-snooping-adjusted technical rules lost power after the mid-1980s. This is a precedent for decay once a pattern is widely known. — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/119144)

**Valuation (MVRV)**
- I found no peer-reviewed test of MVRV's predictive power.
- A University of Vaasa thesis tests MVRV Z-score, NUPL and CVDD as contrarian signals across three BTC cycles and reports favourable results against buy-and-hold and against random entries near cycle bottoms. With only about three cycles, the sample is tiny. — [Vaasa thesis (Osuva)](https://osuva.uwasa.fi/bitstreams/6575b90c-6140-44e7-a798-011a1793d134/download)
- Presto Research (via OKX) argues MVRV works better as an analytical lens than a predictive tool. BTC spent only about 15% of its history below MVRV 1 and about 6% above 3.2. The long-run trend in the ratio makes past trading bands less relevant over time. — [Presto Research via OKX](https://www.okx.com/en-us/learn/prestoresearch-datafocus04272025)
- Practitioners note MVRV's drift (lower cycle highs, higher cycle lows), which is why Z-score normalisations are used. — [Nasdaq: Mapping Bitcoin's bull cycle potential](https://www.nasdaq.com/articles/mapping-bitcoins-bull-cycle-potential)
- An HKUST student project examined trading BTC with on-chain data. — [HKUST project PDF](https://cse.hkust.edu.hk/~rossiter/independent_studies_projects/trading_bitcoin_onchain_data/trading_bitcoin_onchain_data.pdf)

**Grid and ladder strategies**
- Chen, Chen and Jang ("Dynamic Grid Trading Strategy: From Zero Expectation to Market Outperformance", arXiv 2506.11921, June 2025) argue that the traditional grid's expected return is about zero under simple assumptions. They propose a dynamic variant that resets the grid as conditions change, backtested on crypto from 2021 to July 2024. I could not retrieve its drawdown figures. — [arXiv 2506.11921](https://arxiv.org/abs/2506.11921v1)
- A Stevens Institute student project on BTC grid bots (Bybit, Binance) found that machine-learning tuning gave no significant improvement over traditional grids, while a hedging overlay improved robustness to volatility. It is not peer-reviewed. — [Stevens FSC](https://fsc.stevens.edu/cryptocurrency-market-making-improving-grid-trading-strategies-in-bitcoin/)
- Practitioner guidance: the number of grid levels is limited by capital and acceptable drawdown, some traders cap full-grid drawdown at 15-25% of capital, and worst-case drawdown should be computed before activating a grid. — [Capital.com grid guide](https://capital.com/en-au/learn/trading-strategies/grid-trading-strategy); [MQL5: drawdown in grid trading](https://www.mql5.com/en/blogs/post/782568)

### Inferences
**Grids and ladders are short-volatility, mean-reversion bets**
- They earn small, frequent gains in ranges. In a sustained downtrend they end up holding the full ladder's inventory at the bottom, so their worst case is about the drawdown of being fully long from the average ladder price.
- In BTC, where time-series momentum is the better-documented effect and Han, Kang and Ryu find buy-after-falls loses in most cases, a dip ladder fights the documented effect.
- Its positive backtests are likely to be range-regime-specific and selection-biased (Q1).
- Its return distribution is negatively skewed, so the forward record needed to validate it is longer than the normal-returns MinTRL suggests (Q2).

**Attribution trap**
- If the core is already long BTC, a dip ladder adds leverage to the same factor. Much of its "harvest" profit in up-markets is beta, not range-harvesting skill.
- Measure ladder P&L as excess over what the same capital would have earned under the core's exposure, with an inventory cap and a hard loss budget.

**Trend versus valuation as a core exposure model**
- A trend rule has the stronger out-of-sample academic support for BTC.
- MVRV-type valuation is better used as a slow, low-weight tilt or risk-off context. The evidence base is about three cycles, the bands drift, and there is no peer-reviewed out-of-sample test.
- Any combination should be validated with the trial-count-aware methods in Q1, not tuned to past cycle tops and bottoms.

### Gaps
- I found no peer-reviewed study quantifying the maximum drawdown or regime risk of crypto grid or ladder bots across market regimes.
- I found no peer-reviewed out-of-sample test of MVRV or MVRV Z-score.
- A search excerpt mentioned a decade-long BTC trend-following study in which re-optimising each year on the prior year's data produced no predictable, attractive Sharpe ratios. I could not attribute it to a specific URL, so it is omitted from the findings.
- Full texts of the Liu-Tsyvinski, Han-Kang-Ryu and grid papers were not accessible (network blocks on arxiv.org and others), so sample periods and cost assumptions are not quoted in detail.
