# Continuous, online and safe learning for a small BTC trading system with few observations

Research note, 2026-12-16. Domain: how the bot can keep learning and adapting without overfitting. Covers drift detection, online learning and expert advice, bandits, Bayesian averaging and shrinkage, and self-improving loops.

**Method and limits of this note (read first).**
- **Search.** The shared web-search budget ran out three times during this session. 13 searches succeeded.
- **Fetching was blocked.** Direct fetches failed because arxiv.org, rdrr.io and researcher.ibm.com do not resolve in this session's network.
  - Findings marked "(search)" therefore come from search-engine summaries of abstracts and landing pages, not from full texts. Exact tables could not be checked.
- **Carried findings.** Items marked "(carried)" were already verified in earlier notes and are not re-researched here:
  - `research_notes/מחקר תחרותי לפי המטרה/self_improving_loop.md`
  - `research_notes/קידום הבוט למטרה העיקרית/learning_systems.md`
  - They are repeated only where a new point depends on them.
- **Own calculations.** I ran three synthetic simulations: S1 CUSUM delay vs false alarms, S2 ADWIN and Page-Hinkley false alarms, S3 adaptive weighting vs equal weight.
  - They use synthetic data only. No market data from the charter's store was opened, and nothing that the PREREG must cover was run.
  - Scripts `s1_cusum.py`, `s2_adwin_ph.py` and `s3_experts.py` are in the session scratchpad, which is not part of the repo. The equations and settings are given below so the runs can be repeated.
  - Their numbers are labelled "(own simulation)".
- **Evidence grades follow the charter:** [E] out-of-sample or replicated; [P] partial, in-sample or a single source; [N] tested and failed; [?] claim without evidence.

**What is new here compared with the earlier notes:**
- Quantified detection delays: how long any drift detector needs to notice a strategy's edge decaying.
- The false-alarm behaviour of the standard stream detectors on fat-tailed, clustered P&L.
- A simulation of adaptive weighting at realistic edge sizes.
- Safe-policy-improvement theory (HCPI, SPIBB) as the formal basis for "shadow first".
- 2026 evidence on LLM research agents.
- Bandit and expert methods, split by feedback type.

---

## 1. Drift detection (ADWIN, Page-Hinkley, DDM, CUSUM, e-detectors) applied to strategy performance: false-alarm control

### Takeaway
Change detectors are cheap and well understood, but the edge of a daily strategy is undetectable in useful time.
- Drop from an annual IR of 1 to 0, with one false alarm per 5 years: about 1.7 years on average before the alarm.
- Drop from an IR of 0.5 to 0, tuned like the classic manager monitor (one false alarm per 7 years): about 3.4 years.
- Bar frequency does not help: daily data detect a change in mean no faster than monthly data.

Detectors do work, within days or weeks, on dense signals whose shifts are large per observation: volatility, spread, execution cost, tracking error and feed health.

Off-the-shelf stream detectors (ADWIN, Page-Hinkley) raise more false alarms on fat-tailed, volatility-clustered P&L than their nominal settings suggest. They must be calibrated on the bot's own series, or fed volatility-standardized inputs.

### Cited Findings
- **Detector families (survey).** Gama, Žliobaitė, Bifet, Pechenizkiy and Bouchachia (ACM Computing Surveys 2014) organize the field of drift adaptation. Secondary overviews group the detectors as follows:
  - Page-Hinkley (PH) is in the CUSUM family.
  - DDM sits with EDDM and EWMA charts. DDM monitors a model's error rate and its standard deviation and flags drift when the error rate rises.
  - For PH, a larger threshold λ means fewer false alarms but more missed changes.
  - [E as a description of methods; no finance evidence] — [Gama et al. 2014, INESC TEC repository](https://repositorio.inesctec.pt/handle/123456789/5370); [performance-aware drift detectors overview, arXiv 2203.11070](https://arxiv.org/pdf/2203.11070); [Lu et al., Learning under Concept Drift: A Review, arXiv 2004.05785](https://arxiv.org/pdf/2004.05785) (search)
- **CUSUM on a manager's information ratio.** Philips, Yashchin and Stein, "Using Statistical Process Control to Monitor Active Managers," Journal of Portfolio Management, Fall 2003, pp. 86-94.
  - It detects a drop from a "good" IR (default 0.5) to a "bad" IR (default 0) in about 40 months.
  - The threshold is set so that the average time between false alarms is 84 months (7 years).
  - The method is described as robust to the distribution of excess returns. For a given false-alarm rate, no other procedure detects the change faster; this is the classical optimality of CUSUM.
  - [E for the statistics: classical theory, widely used] — [IBM Research publication page](https://researcher.ibm.com/publications/using-statistical-process-control-to-monitor-active-managers); [R implementation `cusumActMgr` documentation (defaults)](https://rdrr.io/github/chindhanai/GSoC2017/src/R/cusumActMgr.R) (search)
- **A 2025 refinement.** A 2025 Morgan Stanley Portfolio Solutions Group paper says it refines the 2003 CUSUM test with better alpha estimation, peer-group analysis and extra tests. It states that the approach has not been evaluated by an independent third party. [P] — [Eaton Vance/Morgan Stanley PDF "When good managers stumble"](https://www.eatonvance.com/content/dam/im/assets/publication/thought-leadership/article/article_whengoodmanagersstumble_en.pdf) (search; the attribution of this PDF to the 2025 paper comes from the search summary)
- **e-detectors (Shin, Ramdas and Rinaldo; NEJSDS 2023).**
  - These are sequential change detectors built from e-processes, with **finite-sample control of the average run length (ARL)**, the expected time to a false alarm.
  - They work when the pre- and post-change distributions are composite or nonparametric.
  - The two procedures are e-CUSUM and e-Shiryaev-Roberts.
  - They recover the classical likelihood methods in parametric problems and have near-optimal detection delay in sub-Gaussian and sub-exponential cases.
  - Follow-ups:
    - a reduction of change detection to sequential estimation ([Shekhar and Ramdas, arXiv 2309.09111](https://arxiv.org/html/2309.09111v2));
    - a multi-stream extension (Dandapanthula and Ramdas) that combines e-detectors with e-BH multiple testing ([search listing incl. arXiv 2501.04130](https://arxiv.org/pdf/2501.04130v3)).
  - [E for theory] — [arXiv 2203.03532](https://arxiv.org/abs/2203.03532v3); [NEJSDS article](https://nejsds.nestat.org/journal/NEJSDS/article/59/text) (search)
- **ADWIN (Bifet and Gavaldà, SIAM SDM 2007).**
  - An adaptive window whose authors give bounds on the false-positive and false-negative rates. The parameter δ controls the false-positive probability.
  - It uses a Hoeffding-type bound. A later paper notes that the Hoeffding bound "greatly over estimates the probability of large deviations for distributions of small variance". Bernstein-bound variants (SeqDrift) were made for that reason.
  - A 2023 paper (OPTWIN) notes that current detectors have low false-negative rates but "still tend to exhibit high false positive rates".
  - [E for the bound on i.i.d. bounded data; P for practice] — [IP Paris record](https://researchportal.ip-paris.fr/en/publications/learning-from-time-changing-data-with-adaptive-windowing/); [ADWIN δ in an implementation](https://docs.rs/irithyll-core/0.6.0/src/irithyll_core/drift/adwin.rs.html); [SeqDrift (AUT repository)](https://openrepository.aut.ac.nz/bitstreams/2dc75b4a-2827-4fcb-bba6-edd210e2f460/download); [OPTWIN, arXiv 2305.11942](https://arxiv.org/pdf/2305.11942) (search)
- **Bayesian online change-point detection (BOCPD) as a relearning trigger.** This is already covered by the sibling note: `volatility_regimes-H8` runs BOCPD on the HAR's forecast errors and refits after a change. It is not repeated here. — `research_notes/למידת תחום הביטקוין והקריפטו/volatility_regimes.md`
- **(Own simulation S1) Detection delay vs false-alarm interval for a one-sided Gaussian CUSUM.**
  - Method:
    - Siegmund's approximation: ARL(Δ) ≈ (e^(−2Δb) + 2Δb − 1)/(2Δ²), with b = h + 1.166. The reference value sits midway, so the pre-change drift is −δ/2 and the post-change drift is +δ/2.
    - The threshold h is solved for each target ARL0.
    - A Monte-Carlo check used 2,000 paths each for normal and Student-t(4) noise.
  - The approximation **reproduces the published 2003 figure.** For an IR going from 0.5 to 0 on monthly data with ARL0 = 84 months, the delay is **40.6 months** (paper: about 40).
  - Monte-Carlo check:
    - The simulated delays matched the approximation within 0-1% for normal noise and 3-3.5% for t(4).
    - The simulated ARL0 was within 5% of target for normal noise and 0.88-1.10× of target for t(4).
  - Delay, in observations, from the moment of change (worst case: the statistic starts at 0):

| shift per observation, δ (SD units) | example | delay at ARL0 = 1 yr (365 obs) | at 5 yr (1,825) | at 10 yr (3,650) |
|---|---|---|---|---|
| 0.052 | daily excess IR 1 → 0 | 206 | 607 | 887 |
| 0.105 | daily IR 2 → 0 (or 1 → −1) | 133 | 307 | 406 |
| 0.157 | daily IR 3 → 0 | 93 | 189 | 238 |
| 0.25 | — | 57 | 101 | 121 |
| 0.5 | — | 24 | 36 | 41 |
| 0.8 | per-trade cost 1 → 5 bp with 5 bp SD | 12 | 17 | 19 |
| 1.0 | — | 8.5 | 11.7 | 13 |
| 2.0 | feed/books fault, spread blow-out | 2.8 | 3.6 | 3.9 |

  - In years, on daily data (365 observations a year):
    - IR 0.5 → 0 at ARL0 = 7 years: **3.4 years**, the same as the 40 months on monthly data.
    - IR 1 → 0 at ARL0 = 5 years: **1.66 years**.
    - IR 2 → 0: 0.84 years.
    - IR 3 → 0: 0.52 years.
  - [E for the statistical property; synthetic]
- **(Own simulation S2) False alarms of stream detectors on synthetic daily "excess-return" nulls with no change.**
  - Setup: 3 years, 300 paths per case.
    - ADWIN: a simplified version that scans every cut point exactly, with the Bernstein-type bound used in common implementations, δ = 0.002, window up to 1,000.
    - Page-Hinkley: δ = 0.005, λ = 50 (common library defaults), on unit-variance data.
  - Results:

| null process | ADWIN false alarms/yr | ADWIN P(any in 3 yr) | PH false alarms/yr | PH P(any in 3 yr) |
|---|---|---|---|---|
| i.i.d. normal | 0.000 | 0% | 0.137 | 39% |
| i.i.d. Student t(3) | 0.023 | 5.3% | 0.102 | 29% |
| GARCH(1,1) t(5) (α 0.10, β 0.85) | 0.087 | 16% | 0.151 | 41% |

  - Detection with the same ADWIN:
    - A mean shift worth an annual IR of 1 → 0: caught within 2 years in **1%** of paths.
    - IR 3 → 0: caught in 11% of paths.
    - IR 10 → 0: caught in 100% (median 98 days).
    - A doubling of volatility, with |x| fed to ADWIN: caught in 100% of paths, median **23 days**.
  - [E for the synthetic property; P for its transfer to real bot series]

### Inferences
- **Mean changes in a daily strategy's edge cannot be detected in a useful time** (S1, consistent with the 40-month published figure).
  - At realistic edge sizes the expected delay is about one third of the false-alarm interval. A detector tuned to cry wolf once every 5 years finds a true decay in IR 1 after about 1.7 years.
  - So "self-repair by detecting alpha decay" is not available for the core. The core must rely on prior economics, risk limits and slow forward evidence.
- **Sampling frequency does not buy information about a mean.** Daily and monthly CUSUMs give the same delay in calendar time (S1).
  - The 5-minute bars help for second moments (volatility, spread, execution), where precision grows with frequency, but not for return edges.
  - This matches the charter's finding that volatility is predictable and direction is not.
- **Detectors are useful, and fast, as harm detectors and on dense signals.**
  - Examples: a live deviation losing at IR −3 against its V7ns twin is caught in about 189 days at one false alarm per 5 years, and an IR −10 loss in about 35 days.
  - Execution-cost jumps (about 0.8 SD per trade) take about 12-19 trades.
  - Feed or books faults (≥ 2 SD) take 3-4 observations.
  - The right design is **asymmetric:** detect harm and roll back to V7ns automatically (risk-reducing). Never use a detector's silence as evidence for a deviation.
- **Calibrate on the bot's own series.**
  - Library defaults are not calibrated for P&L. Page-Hinkley's defaults gave a 29-41% chance of a false alarm within 3 years, and ADWIN's false alarms rose from 0% to 16% once volatility clustered (S2).
  - Two fixes: (a) standardize inputs by a forecast volatility (the bot's HAR σ̂) before monitoring; (b) set thresholds by a stationary block bootstrap of the bot's own demeaned series, so the realized ARL0 matches the design.
- **Multi-stream budget.** Expected false alarms add up: about Σ 1/ARL0 over the streams.
  - 20 monitored streams, each at ARL0 = 1 year, give about 20 false alarms a year (one every 2.6 weeks). That breeds alarm fatigue.
  - Alarm classes need their own ARL0. Page-level alarms need a long ARL0; log-level alarms can be short. Alternatively, use e-detectors with e-BH across streams.
- **An alarm should trigger re-validation, not silent retraining.** Each refit after an alarm is a counted trial, shadowed before it replaces the champion (see R8).

### Gaps
- I could not open the 2003 paper or the R code itself, so whether the IR variance is estimated or plugged in, and the exact headstart and threshold conventions, are unverified.
- I found no study that applies ADWIN, PH or DDM to live trading-strategy P&L with a measured false-alarm rate.
- DDM's exact warning and drift rules (from Gama et al. 2004) were not retrieved in this session.
- The e-detector papers' constants and finite-sample delay bounds were not checked in full text.
- How large the S2 false-alarm inflation is on the bot's *real* standardized series is unknown until H2 is run.

---

## 2. Online learning and expert advice (Hedge, exponential weights, FTRL, fixed share) for combining strategies or forecasts: evidence in finance

### Takeaway
Online expert-aggregation methods are mature software with worst-case guarantees. The best real-world evidence is in **forecasting**: electricity load (EDF; the opera package) and 1-month exchange rates, where discounted exponential weighting with fundamentals beat the random walk out of sample. Evidence for **trading strategies** is gross-of-cost backtests only (carried).

My simulation at realistic edge sizes (S3) shows:
- Adaptive weighting among correlated BTC-like strategies beats equal weight only when one strategy's edge over the others is large (annual IR ≥ 1 relative to the others) and persists for 5 years or more.
- At an IR gap of 0.5, or when the leader changes yearly, every adaptive rule is roughly break-even or worse, with fat left tails.
- Follow-the-leader and fast Hedge are the worst.
- Fixed share and wealth-weighting (η = 1) are the only adaptive forms with small downside.

### Cited Findings
- **opera (Gaillard and Goude), an R package for online aggregation of expert forecasts.**
  - It combines a finite set of user-supplied forecasts, weighting each by past performance. The methods have finite-time worst-case guarantees, and Cesa-Bianchi and Lugosi (2006) is the standard reference.
  - The running example is EDF electricity load.
  - Its documentation says 2 of the top 3 teams in a COVID-lockdown load-forecasting competition used these approaches.
  - [E outside finance: production forecasting and competitions] — [GitHub Dralliag/opera](https://github.com/Dralliag/opera); [CRAN vignette](https://search.r-project.org/CRAN/packages/opera/vignettes/opera-vignette.html) (search)
- **Exchange rates.** Amat, Michalski and Stoltz, "Fundamentals and exchange rate forecastability with simple machine learning methods," Journal of International Money and Finance 88 (2018) 1-24.
  - Sequential ridge regression and the **exponentially weighted average strategy, both with discount factors**, combine PPP, UIRP and Taylor-rule fundamentals.
  - They improve 1-month forecasts of major currencies over 1973-2014 and beat the no-change forecast.
  - The working paper reports up to 5% lower RMSE at 1 month.
  - A follow-up (Pfahler 2021) notes that the directional information is not driven by the fundamentals alone.
  - [P: out-of-sample by construction (online); one study; accuracy, not trading P&L or costs] — [IDEAS (JIMF)](https://ideas.repec.org/a/eee/jimfin/v88y2018icp1-24.html); [IDEAS (working paper)](https://ideas.repec.org/p/hal/wpaper/halshs-01003914.html); [Pfahler 2021, JRFM](https://opus.bibliothek.uni-augsburg.de/opus4/files/91631/jrfm-15-00002-v2.pdf) (search)
- **Online portfolio selection is mostly gross backtests** (carried). Algorithms such as follow-the-winner, follow-the-loser and Cover's universal portfolio are surveyed by Li and Hoi, mostly in gross backtests. Cost-aware variants followed. [P] — [Li and Hoi, arXiv 1212.2129](https://arxiv.org/pdf/1212.2129) (carried from learning_systems.md)
- **The Hedge guarantee is vacuous at this horizon** (carried, own calculation). Hedge's average regret is about sqrt(ln N / 2T) of the loss range. For N = 40 and T = 365 that is about 7% of the range, far larger than real daily edges. (carried from learning_systems.md §1)
- **Backtest Sharpe barely predicts out-of-sample Sharpe** (carried): R² < 0.025 across 888 Quantopian algorithms. This is why choosing the leader by past performance is weak. [E] — [Quantpedia on Wiecki et al.](https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/) (carried)
- **(Own derivation) Exponential weights with η = 1 on each strategy's cumulative log-growth equal a buy-and-hold of the strategies.**
  - Weights are proportional to each strategy's wealth. This is also the Bayesian mixture over "which strategy is right" under log loss, with a uniform prior.
  - So "BMA of strategies by realized log-wealth" adds no mechanism beyond letting sleeves drift.
  - Fixed share (mixing a small α back to uniform each step) equals a buy-and-hold that partly rebalances to equal weight.
  - This is standard log-loss and sequential-investment theory, covered by the Cesa-Bianchi and Lugosi reference named in the opera documentation. I did not read the book's chapter this session.
- **(Own simulation S3) Adaptive vs equal-weight combination of K = 6 correlated strategies, full information.**
  - Setup:
    - Daily returns are 0.6 × a BTC-like factor (3.5% daily volatility) plus 1.2% daily idiosyncratic noise, so the tracking error between strategies is about 23% a year. Innovations are t(4), over 2,000 paths, with no costs and daily rebalancing.
    - "IR gap" means the best strategy's annual excess return divided by its idiosyncratic volatility.
    - The cells show excess log-growth over equal weight, in % a year: mean / P(beat equal weight) / 5th percentile.

| scenario | Hedge η=20 | Hedge η=5 | wealth-weight η=1 | fixed share η=5, α=0.005 | follow-the-leader | discounted Thompson (γ=0.995) | oracle |
|---|---|---|---|---|---|---|---|
| null (no edge), 2 yr | −1.4 / 41% / −18.4 | −0.3 / 39% / −7.9 | 0.0 / 41% / −1.7 | −0.1 / 42% / −4.4 | −2.2 / 44% / −26.3 | −1.8 / 45% / −26.0 | (random pick) −1.6 |
| IR gap 0.5, 2 yr | −0.4 / 44% / −17.9 | +0.4 / 43% / −7.7 | +0.1 / 45% / −1.7 | +0.3 / 47% / −4.4 | −1.0 / 46% / −25.3 | −1.7 / 45% / −25.8 | +7.4 |
| IR gap 1.0, 2 yr | +4.1 / 58% / −15.8 | +3.2 / 59% / −7.1 | +0.8 / 60% / −1.5 | +1.4 / 58% / −4.0 | +3.7 / 58% / −22.7 | +1.0 / 52% / −24.3 | +16.7 |
| IR gap 1.0, 5 yr | +7.9 / 75% / −9.2 | +6.8 / 77% / −4.8 | +2.1 / 78% / −1.1 | +1.7 / 69% / −2.3 | +7.6 / 75% / −11.9 | +1.0 / 54% / −15.2 | +16.9 |
| IR gap 1.0, leader changes yearly, 5 yr | +0.4 / 50% / −12.4 | +0.6 / 47% / −6.7 | +0.3 / 49% / −1.6 | +1.0 / 63% / −2.5 | 0.0 / 50% / −15.6 | 0.0 / 50% / −15.6 | +16.9 |
| IR gap 2.0, leader changes yearly, 5 yr | +5.7 / 70% / −8.7 | +4.4 / 70% / −5.1 | +1.4 / 71% / −1.4 | +4.8 / 94% / −0.3 | +5.6 / 70% / −10.7 | +6.4 / 73% / −10.7 | +36.0 |

  - [E for the synthetic property; transfer to BTC strategies is inference]

### Inferences
- **Strategy and forecaster weighting is a full-information problem, not a bandit problem.** Every candidate is a deterministic function of public data, so its counterfactual P&L or forecast loss is known every day, in shadow, at no cost. Expert-advice methods apply; bandit exploration cost does not (see §3).
- **At the edge sizes this bot actually has, adaptive weights add risk, not return.**
  - The earlier work measured V7ns against free trend ensembles at an IR of 0.30-0.59 (`research_notes/מחקר תחרותי לפי המטרה/competitive_landscape.md`, carried).
  - In S3 at an IR gap of 0.5, no adaptive rule beat equal weight more than 47% of the time.
  - Fixed equal or prior-shrunk weights should be the default. Adaptivity is justified only for a pre-registered candidate set with a strong prior of persistent, large differences.
- **If any adaptive weighting is used, use fixed share or wealth-weighting, with a floor on V7ns.** They had the smallest left tails (5th percentile −0.3% to −4.4% a year) and were the only rules that helped when the leader rotated (fixed share 63-94% win rate). Never use follow-the-leader, winner-take-all Thompson, or a large η on capital.
- **Fit to account size.** The minimum order is 0.00026 BTC, about 13-25 USD. Weight changes smaller than one lot cannot be executed:
  - at 85 USD a lot is about 15-29% of the account;
  - at 250 USD, 5-10%;
  - at 1,000 USD, 1.3-2.5%.
  - At 85 USD only coarse weights (0 / ½ / 1 of a sleeve) are real. Online weighting is therefore a 1,000 USD-scale tool for capital, but usable at any size for *forecast* combination, which costs nothing to execute.
- **The place where online aggregation is supported by the evidence (electricity, FX) and has dense data here is forecast combination.** That means volatility and magnitude forecasts scored by QLIKE or log score every day, not capital allocation (H4, H5).

### Gaps
- I found no out-of-sample, after-cost study of Hedge, FTRL or fixed share across crypto trading strategies. The search for one failed on budget.
- I could not retrieve Herbster and Warmuth's fixed-share paper, or the Cesa-Bianchi and Lugosi chapters, to quote exact tracking-regret bounds.
- Whether the Amat et al. gains survived after 2014 was not found.
- S3 assumes Gaussian-like idiosyncratic differences and no costs. Real strategy differences are episodic (long flat periods, then bursts), which would make adaptivity even noisier. That is untested.

---

## 3. Multi-armed and contextual bandits for strategy allocation; Thompson sampling under non-stationarity

### Takeaway
Bandit theory gives logarithmic regret only when the world is stationary. With drifting rewards, the best achievable regret grows as V^(1/3) T^(2/3): learning is fundamentally slower, and the average regret shrinks only as T^(−1/3).

Trading applications of bandits are backtests (carried). In S3, winner-take-all discounted Thompson sampling had the worst left tail of any rule (5th percentile −15% to −26% a year) unless the edge was very large and rotating.

Bandits belong where feedback is genuinely partial: execution tactics and allocating the research and test budget. Even there, live sample sizes are small. Distinguishing two order tactics 1 bp apart needs about 300 trades per tactic, about 5.5 years of the core's 56 trades a year.

### Cited Findings
- **The non-stationary bandit bound (Besbes, Gur and Zeevi, NeurIPS 2014).**
  - With a total-variation budget V_T on how much mean rewards may change, the minimax regret scales as **V_T^(1/3) T^(2/3)**.
  - Cheung et al. (2019) extend this to unknown V.
  - For smooth (β-Hölder) drift the lower bound is Ω(T^((β+1)/(2β+1))) (Jia, Xie, Kallus and Frazier).
  - For linear bandits with a drifting parameter it is Ω(d^(2/3) B_T^(1/3) T^(2/3)).
  - [E for theory] — [NeurIPS 2014 paper](https://proceedings.neurips.cc/paper_files/paper/2014/file/903ce9225fca3e988c2af215d4e544d3-Paper.pdf); [arXiv 1405.3316](https://pdf.arxiv.org/pdf/1405.3316); [Smooth non-stationary bandits, arXiv 2301.12366](https://arxiv.org/html/2301.12366v3); [drifting linear bandits, arXiv 1810.03024](https://arxiv.org/pdf/1810.03024v2) (search)
- **Thompson sampling in the stationary case** (carried). It has logarithmic expected regret in the stationary stochastic bandit. [E for theory] — [Agrawal and Goyal, arXiv 1111.1797](https://arxiv.org/pdf/1111.1797) (carried)
- **Bandits over portfolio strategies are backtests** (carried).
  - Classic strategies used as arms: [Zhu et al. 2019, arXiv 1911.05309](https://arxiv.org/pdf/1911.05309); [Portfolio Blending via Thompson Sampling, IJCAI 2016](https://ijcai.org/proceedings/2016/283).
  - A 2024 discounted-Thompson preprint claims an out-of-sample Sharpe 20% above the best classical model: [Bandit Networks, arXiv 2410.04217](https://arxiv.org/html/2410.04217v2).
  - No live or independently replicated result was found.
  - [P] (carried from learning_systems.md §1)
- **(Own simulation S3, discounted Thompson column above)** With all strategies observed and capital sent to the sampled best:
  - Null: −1.8% a year, 5th percentile −26%.
  - IR gap 1, stationary, 5 years: +1.0% a year, against +7-8% for Hedge or follow-the-leader. Discounting throws away evidence that is still valid.
  - Best case, IR gap 2 with the leader rotating yearly: +6.4% a year, 5th percentile −10.7%.
- **(Own arithmetic) Execution-tactic sample size.**
  - Telling apart two tactics whose mean cost differs by 1 bp, with a per-trade SD of 5 bp, at one-sided 5% and 80% power, needs n ≈ 2σ²(z_α + z_β)²/Δ² = 2 × 25 × 2.49² / 1 ≈ **309 trades per tactic**.
  - V7ns trades about 56 times a year (carried, self_improving_loop.md E3), so that is about 5.5 years live per pair. It is feasible in the bot's replay venue.
  - The charter's measured fees are 0/0 and the mean CEX.IO half-spread is about 0.9 bp (carried), so the money at stake is small.

### Inferences
- **Do not use bandits to allocate the bot's capital among strategies.** The feedback is full-information, so there is no exploration cost to recover. Winner-take-all sampling gives up diversification (the S3 null "random pick" lost 1.6% a year purely from concentration). Non-stationary theory says the leader cannot be tracked fast enough anyway.
- **Legitimate bandit uses for this system:**
  - (a) **Execution:** post-only offset, maker vs taker, slicing. A fill is observed only for the tactic actually used, so this is genuinely partial feedback. Learn it in the replay venue; live, check only that the chosen tactic is not worse (non-inferiority).
  - (b) **Research-budget allocation:** which pre-registered hypotheses get the scarce forward-shadow slots. Exploring costs time and compute, not money. Best-arm-identification and successive-elimination logic, with futility stops, fit the e-value machinery already in the spec (carried).
- **Contextual bandits** (context = volatility state, spread, time of day) multiply the arms by the contexts and divide the per-arm sample. At 56 core trades a year they are not trainable live. Only in replay, and only for execution.
- **Discounting is a choice of effective sample size.** γ = 0.995 means about 200 effective days, enough to resolve only IR gaps above about 3 (S1 row 3). The discount must be pre-registered, never tuned on outcomes.

### Gaps
- The full texts of Raj and Kalyani's discounted Thompson sampling, of sliding-window and discounted UCB (Garivier and Moulines), and of Russo et al.'s Thompson-sampling tutorial were not retrieved. Search budget ran out.
- I found no study of bandit-based execution-tactic selection on a crypto spot venue with measured live savings.

---

## 4. Bayesian model averaging, dynamic model averaging and shrinkage for forecast combination

### Takeaway
The best-established result is that combinations beat the ex-ante best single model. Simple weights that ignore error correlations often beat "optimal" estimated weights (Timmermann's review; equity-premium out-of-sample evidence; carried crypto evidence).

Classical BMA is the wrong tool when no candidate is true (M-open). Asymptotically it collapses onto the single model closest in Kullback-Leibler distance, and it is prior-sensitive. Stacking with proper scoring rules, or weights shrunk toward equal, is preferred.

Dynamic model averaging (forgetting factors) lets the weights move. Its successes are in macro and industrial forecasting, not trading.

For this bot, the place where combination has dense data and a validated base model is **volatility and magnitude forecasting**. It is not direction.

### Cited Findings
- **Timmermann, "Forecast Combinations"** (Handbook of Economic Forecasting vol. 1, ch. 4, 2006, pp. 135-196).
  - Empirically, combinations "produce better forecasts on average than methods based on the ex ante best individual forecasting model".
  - "Simple combinations that ignore correlations between forecast errors often dominate more refined combination schemes."
  - It covers shrinkage, trimming, asymmetric loss, and interval and probability forecasts.
  - [E: review of many out-of-sample studies] — [IDEAS](https://ideas.repec.org/h/eee/ecofch/1-04.html) (search)
- **Equity premium.** Rapach, Strauss and Zhou (RFS 2010, 23(2):821-862) pool forecasts from many single-variable predictive regressions.
  - The pooled forecast gives statistically and economically significant out-of-sample gains over the historical mean, consistently over time.
  - Two mechanisms: it combines information while reducing forecast volatility, and it tracks the real economy.
  - Context: Welch and Goyal (2008) found that the individual predictors fail out of sample.
  - [E for out-of-sample; whether the gains decayed after publication was not checked] — [IDEAS](https://ideas.repec.org/a/oup/rfinst/v23y2010i2p821-862.html); [WUSTL record](https://profiles.wustl.edu/en/publications/out-of-sample-equity-premium-prediction-combination-forecasts-and/) (search)
- **The forecast-combination puzzle and crypto evidence** (carried).
  - Equal weights usually match or beat estimated weights: [review, arXiv 2205.04216](https://arxiv.org/pdf/2205.04216); [puzzle, arXiv 1505.00475](https://arxiv.org/pdf/1505.00475).
  - For BTC, LTC, XRP and ETH, combining univariate dynamic models improved point forecasts, on a pre-2018 sample: [Catania, Grassi and Ravazzolo, IJF 2019](https://ideas.repec.org/a/eee/intfor/v35y2019i2p485-501.html).
  - [E/P] (carried)
- **Dynamic model averaging (DMA).** Raftery, Kárný and Ettler (Technometrics 2010, 52:52-66).
  - Each model's parameters follow a state-space model, and a Markov chain says which model is currently right. Both are specified through **forgetting factors**.
  - With fixed models and parameters it reduces to recursive BMA. The application is online control of a cold-rolling mill.
  - Extended to binary outcomes (dynamic logistic regression) with a forgetting factor calibrated to the rate of change ([McCormick et al. 2012](https://sites.stat.washington.edu/raftery/Research/PDF/McCormick2012.pdf)).
  - Implemented in the R package `dma`. Applied successfully to inflation and macro forecasting, per the authors' workshop paper.
  - [E outside trading; P for finance] — [paper PDF](https://sites.stat.washington.edu/raftery/Research/PDF/Karny2010.pdf); [NIPS 2010 workshop write-up](https://ro.utia.cas.cz/files/NIPS2010_RafteryFinal_0.pdf); [`dma` manual](https://cran.case.edu/web/packages/dma/refman/dma.html); [Belmonte and Koop 2014, model averaging in time-varying parameter models](https://strathprints.strath.ac.uk/53176/1/Belmonte_Koop_AE2014_model_averaging_in_time_varying_parameter_regression_models.pdf) (search)
- **Stacking vs BMA.** Yao, Vehtari, Simpson and Gelman ("Using stacking to average Bayesian predictive distributions," Bayesian Analysis 2018).
  - In the M-open case (the true model is not a candidate), BMA asymptotically selects the single model closest in KL divergence and is sensitive to priors.
  - Stacking of predictive distributions under proper scoring rules is "the appropriate version of BMA" there. Bootstrapped pseudo-BMA is a cheaper approximation.
  - A discussant notes that linear mixtures cannot reproduce some truths and asks for concentration theory.
  - [E for simulations and applications in the paper; P outside] — [arXiv 1704.02030](https://arxiv.org/abs/1704.02030v3); [Bayesian Analysis](https://projecteuclid.org/euclid.ba/1516093227); [discussion, arXiv 1806.11427](https://arxiv.org/pdf/1806.11427) (search)
- **(Own simulation S3, η = 1 column)** Wealth-weighting, the BMA-under-log-loss analogue, was the lowest-variance adaptive rule: 5th percentile −1.1% to −1.7% a year, and break-even in the null. It gained only +0.1% to +2.1% a year when one strategy had a real edge.

### Inferences
- **Where to apply combination in this bot:**
  - (1) **Volatility and magnitude forecasts.** The HAR is already validated (53.8% vs 51.2%, t = 2.79, per the charter). Candidate models (HAR variants, EWMA, GARCH, range estimators) are cheap. Daily scoring by QLIKE gives many observations, and S1 shows that changes in second moments are detectable in weeks.
  - (2) **Probability forecasts of move-size classes**, scored by log score. Use stacking or shrink-to-equal, not BMA posteriors.
  - Not for direction: every direction source failed (charter §3).
- **Forgetting factors set an effective memory of 1/(1−λ).** λ = 0.99 gives about 100 observations, enough for daily volatility models but far too short for any return-edge model. Pre-register at most 2-3 λ values and count them as trials.
- **Shrink estimated weights toward equal**, for example w = (1−κ)·ŵ + κ/K with κ ≥ 0.5 fixed in advance. This is the practical answer to the combination puzzle. It is also how to blend V7ns with a free trend ensemble if `trend_momentum-H1` (fixed 50/50 blend) passes.
- **On the 4 GB PC:** recursive DMA, exponential weighting and stacking over fewer than 10 models are O(K) per update and trivial.

### Gaps
- No DMA or BMA study on BTC volatility forecasting was retrieved; the search ran out of budget. Carried crypto evidence is pre-2018.
- The size of the stacking-vs-BMA difference on financial volatility forecasts is unknown.
- Whether Rapach-Strauss-Zhou's gains decayed after 2010 was not checked.

---

## 5. Self-improving loops: failure modes (false promotions), safe-learning designs (shadow, staged capital), and LLM agents automating research

### Takeaway
The failure mode is already measured on this bot's own data (carried):
- A naive "generate, pick the best, promote" loop makes 2-5 false promotions a year. Its promotions lost 7.5-9.3% a year against V7ns.
- Honest gates promote nothing false, but find almost nothing within 2 years.

Safe policy improvement theory formalizes the fix:
- **HCPI**: return a new policy only if a high-confidence lower bound on its performance clears a target, else keep the incumbent.
- **SPIBB**: copy the baseline wherever the data are thin; deviate only where the evidence is dense.

For this bot the baseline is V7ns, and the dense places are execution, risk scaling and operations.

2026 evidence on LLM research agents is consistently sobering:
- No model in Quant-Arena beat an equal-weight market in its out-of-sample year.
- Research scores did not predict out-of-sample returns.
- LLMs that make trading decisions directly show extreme run-to-run variance.
- The defensible role is an LLM that writes explicit strategy logic, evaluated by deterministic, pre-registered tests.

### Cited Findings
- **Naive vs honest loops on the bot's own data** (carried).
  - The naive loop: 2-5 false promotions a year; its promotions lost 7.5-9.3% a year against V7ns in the real data.
  - Honest stacks (DSR, PBO, forward shadow with an e-value): no false promotions, but only 0-3% of true +9.5%-a-year edges found within 24 months.
  - The budget that follows is about 10-15 tests a month, at most 3 of them money-relevant.
  - [E on this bot's data, in-sample plus one held-out year] — `research_notes/מחקר תחרותי לפי המטרה/self_improving_loop.md` E2/E4 (carried)
- **High Confidence Policy Improvement (Thomas, Theocharous and Ghavamzadeh, ICML 2015).**
  - Given a performance lower bound and a confidence level, the algorithm guarantees that the probability of returning a policy worse than the bound is at most the chosen level.
  - Its stated drawbacks are high compute and more data than ordinary RL.
  - Later work grew this into high-confidence off-policy evaluation and "safe offline evaluation" frameworks.
  - [E for theory; applications outside trading] — [Thomas et al. 2015 PDF](https://people.cs.umass.edu/%7Epthomas/papers/Thomas2015b.pdf); [safe offline evaluation framework, arXiv 2212.08302](https://arxiv.org/pdf/2212.08302v1.pdf) (search)
- **SPIBB: Safe Policy Improvement with Baseline Bootstrapping (Laroche, Trichelair and Tachet des Combes, ICML 2019).** It aims for high confidence that the new policy approximately outperforms a given baseline, by **falling back to the baseline wherever uncertainty is high**. Related work uses pessimism to regularize rarely seen state-action pairs. [E for theory and benchmarks] — [SPIBB ICML 2019 PDF](https://microsoft.com/en-us/research/uploads/prod/2019/04/ICML2019___SPIBB-20.pdf); [decision-point guided SPI, arXiv 2410.09361](https://arxiv.org/html/2410.09361v1) (search)
- **Quant-Arena (arXiv 2610.30113, October 2026).**
  - It benchmarks end-to-end LLM quant research on real A-share data across nine frontier models.
  - Per the abstract, **no model beat the equal-weight market in 2024, the out-of-sample year**.
  - A secondary write-up says better research scores did not reliably predict out-of-sample returns.
  - [N for LLM-driven research producing out-of-sample alpha; a single benchmark] — [arXiv 2610.30113](https://arxiv.org/pdf/2610.30113); [HackerNoon summary](https://hackernoon.com/can-llms-actually-do-quantitative-research-heres-what-quant-arena-found) (search)
- **AlphaForgeBench (arXiv 2602.18481, KDD '26).** LLMs making buy/hold/sell decisions directly show extreme run-to-run variance. The authors propose that the LLM act as a researcher who writes explicit strategy logic, evaluated deterministically. [P] — [arXiv 2602.18481](https://arxiv.org/abs/2602.18481) (search)
- **An autonomous factor-mining agent with strict out-of-sample decay tests** (arXiv 2603.14288, March 2026). It reports composite-strategy results net of costs and turnover limits, and argues that out-of-sample decay tests guard against p-hacking. These are the authors' claims, not replicated. [P] — [arXiv 2603.14288](https://arxiv.org/html/2603.14288v1) (search)
- **Live LLM equity nowcasting (Chen and Pu, arXiv 2601.11958).**
  - An LLM with live web search scores the Russell 1000 daily from April 2025. The top-20 portfolio returned about 50% over nine months, against about 26% for the benchmark.
  - Making predictions at the edge of time avoids look-ahead.
  - It is one live window, equities, with unmeasured style and beta exposure.
  - [P] — [arXiv 2601.11958](https://arxiv.org/pdf/2601.11958) (search)
- **Earlier agent evidence** (carried and siblings):
  - AlphaGen overfit when optimized on single-alpha IC: [arXiv 2306.12964](https://arxiv.org/abs/2306.12964).
  - FINSABER: LLM timing advantages "often vanish under broader and longer evaluations": [arXiv 2505.07078](https://arxiv.org/abs/2505.07078).
  - Alpha Arena season 1 (4 of 6 LLMs lost money live) and Profit Mirage are covered in `ml_forecasting.md` and `sentiment_attention_news.md`, and are not repeated.
- **Safe anytime-valid statistics for promotion** (carried, not re-researched): mSPRT and always-valid p-values ([arXiv 1512.04922](https://arxiv.org/abs/1512.04922)), the anytime-valid t-test ([arXiv 2310.03722](https://arxiv.org/abs/2310.03722)), e-LOND online FDR ([PMLR v238](https://proceedings.mlr.press/v238/xu24a.html)), and the reusable holdout ([Google Research](https://research.google/blog/the-reusable-holdout-preserving-validity-in-adaptive-data-analysis/)).

### Inferences
- **Map safe policy improvement onto the bot ("SPIBB for trading").**
  - The baseline policy is V7ns.
  - A candidate may deviate from V7ns only in "states" where the evidence is dense and the improvement's lower confidence bound is positive: execution tactic, risk scaling from the HAR, operational responses. Everywhere else it copies V7ns exactly.
  - Return-based improvements cannot get a positive lower bound in under several years (S1; carried MinTRL figures), so under HCPI logic they are *not deployed*. They stay in shadow as research.
  - This gives "shadow first" a formal basis, not a policy preference.
- **Staged capital as a confidence-bound ramp.** The deviation's capital share should rise only as a pre-registered lower bound on its excess over V7ns rises (10/25/50/100% of the deviation, as in the carried spec). The harm CUSUM (H1) is the automatic rollback, and rollback reduces risk, so it needs no approval.
- **The LLM's role.**
  - It writes explicit, versioned strategy or monitor code from a hypothesis card (AlphaForgeBench).
  - The deterministic pre-registered harness grades it, and it never grades itself (carried spec).
  - Its proposals should be tested only on data after its training cutoff, or on the forward vault (carried look-ahead findings).
  - Track the agent's own pass rate, and the loop's false-promotion rate via planted "canary" hypotheses (carried spec), as meta-metrics.
- **Self-repair belongs to the dense-signal detectors of §1.** Feed, books, tracking error, stuck capital and execution cost can each trigger a pre-written runbook within minutes to days. Returns trigger only harm rollbacks.
- **The honest ceiling.** Continuous learning can make this bot safer, cheaper to run and better calibrated within months. It cannot reveal a better direction edge in less than years. The large money gaps identified earlier (the short leg and interest) are instrument decisions, not learning problems (charter §3; carried).

### Gaps
- I found no published application of HCPI, Seldonian algorithms or SPIBB to a live trading strategy.
- The Quant-Arena and AlphaForgeBench full texts, including the model list, exact numbers and costs, were not opened.
- Whether any 2026 LLM-agent result survives a post-cutoff, after-cost, multi-year evaluation is unknown.
- Model risk management guidance (champion/challenger and ongoing monitoring, e.g. the Federal Reserve's SR 11-7) and Sculley et al.'s "hidden technical debt" feedback-loop warnings were not retrieved in this session. They are named in R8 from general knowledge and should be verified.

---

## Candidate hypotheses

All tests are filters only, using in-sample walk-forward, block-bootstrap or CPCV, under the charter's rules: PREREG committed before any run, every variant counted, Holm across the family. The real proof is forward.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| continuous_learning-H1 | **Harm-CUSUM automatic rollback.** A one-sided CUSUM on the daily difference (live deviation − its V7ns twin), standardized by an EWMA tracking-error σ. Reference set for harm at an annual IR of −2, threshold for ARL0 = 5 years. On alarm, roll the deviation back to V7ns automatically (risk-reducing). Claim: it catches IR ≤ −3 harm within about 6 months with ≤ 1 false rollback per 5 years per stream, and has lower expected loss than the current demotion rule. | Philips-Yashchin-Stein 2003; e-detectors (Shin-Ramdas-Rinaldo); own S1 | P | none | yes | **Data:** stationary block bootstrap (mean block 10 days) of real, demeaned daily (family − V7ns) difference series 2014-2025 from the existing family equity file, as the null; planted harm of IR −2, −3 and −5. **Metric:** false rollbacks per stream-year; median delay; expected loss (bp) before rollback. **Benchmark:** the current seqtest/L-rule demotion, and no monitor. **Pass:** false rollbacks ≤ 0.2 a year per stream AND median delay ≤ 180 days at IR −3 AND expected loss below the current rule in all three planted levels. |
| continuous_learning-H2 | **Detector calibration needs volatility standardization.** ADWIN, Page-Hinkley and CUSUM thresholds calibrated naively on raw bot series give realized false-alarm intervals far below design. Dividing inputs by the HAR (or EWMA) σ̂ restores ARL0 to within ±30-50% of design. | Own S2 (GARCH 16% vs 0% for i.i.d.); OPTWIN; SeqDrift | P | none | yes | **Data:** Bitstamp minutes → daily and hourly returns and V7ns excess returns 2014-2025, block bootstrap with natural clustering but no level change. **Metric:** realized ARL0 / design ARL0 for raw vs standardized inputs, 3 detectors × 2 input types = 6 counted variants. **Benchmark:** design ARL0. **Pass:** standardized ratios within [0.7, 1.5] for all 3 detectors, AND raw ratios outside that band for at least 2 of 3. |
| continuous_learning-H3 | **Adaptive weights do NOT beat a fixed blend** (expected null; it guards against building an adaptive allocator). Fixed-share Hedge with a small η and a ≥ 50% floor on V7ns, over a small set of candidates (V7ns, the free trend ensemble of `trend_momentum-H1`, HAR-vol-scaled V7ns if it exists), vs a fixed 1/N blend and vs V7ns. | Timmermann 2006; forecast-combination puzzle (carried); Rapach-Strauss-Zhou 2010; own S3; Besbes-Gur-Zeevi | P (predicted fail) | none (at 85 USD weights quantize to 15-29% lots: run at 1,000 USD sizing too) | yes | **Data:** daily target exposures of the candidates 2014-2025, walk-forward, weights updated daily from shadow P&L at 0% fee plus a 2 bp half-spread, lot-quantized at 85/250/1,000 USD. **Variants:** η ∈ {1, 5} × α ∈ {0.002, 0.01} (4 counted). **Metric:** ΔSharpe, ΔCAGR, max drawdown and CVaR vs the fixed blend and vs V7ns; PBO across the 4. **Pass:** ΔSharpe > 0 vs the fixed blend with HAC p < 0.05 after Holm AND PBO < 0.3. Otherwise record [N] and keep fixed weights. |
| continuous_learning-H4 | **Online aggregation of volatility and magnitude forecasters.** BOA / ML-Poly / exponentially weighted average with a discount factor, the opera-style methods, ported to Python, over HAR-RV, HAR with semivariances or jumps, EWMA, GARCH(1,1) and range estimators (Parkinson / Garman-Klass). Claim: it beats both the equal-weight combination and the bot's single HAR on QLIKE out of sample. | opera / EDF; Amat-Michalski-Stoltz 2018; Timmermann 2006; Catania et al. 2019 (carried) | P | none | yes | **Data:** Bitstamp minutes → daily RV 2014-2025; 1-day and 7-day horizons; first 2 years for burn-in; replicate on Binance BTCUSDT minutes (data.binance.vision). **Metric:** QLIKE and MSE of log RV; Diebold-Mariano (HAC) and Model Confidence Set; secondary: the bot's |move| hit rate. **Benchmark:** the HAR in `magnitude.py` (53.8% vs a 51.2% base rate) and equal weights. **Pass:** QLIKE ≥ 2% better than both with DM p < 0.05 on both venues, and a hit rate not below the HAR's. |
| continuous_learning-H5 | **Forgetting-factor estimation for the HAR.** Exponentially weighted least squares with λ ∈ {0.995, 0.999} vs an expanding window. Same trial family as `volatility_regimes-H8` (BOCPD-triggered refit); count the two together. | Raftery-Kárný-Ettler 2010 (DMA forgetting); Amat et al. (discounting); volatility_regimes-H8 | P | none | yes | **Data:** as H4. **Metric:** QLIKE out of sample, DM test; stability of coefficients. **Benchmark:** expanding-window HAR. **Pass:** QLIKE gain ≥ 1% with DM p < 0.05 for one pre-chosen λ, after Holm with H8's variants. |
| continuous_learning-H6 | **Cross-coin partial pooling raises the effective sample for judging a rule.** A hierarchical, James-Stein-type shrinkage of a rule's performance across about 20 liquid coins predicts that rule's *future BTC* performance better than BTC-only history. This is an outside-the-box way to get more independent observations. | Combination and shrinkage literature (Timmermann 2006); James-Stein / Efron-Morris (general knowledge, not retrieved here) | ? | other-coins (data only: Binance spot klines, downloadable) | yes | **Data:** Binance daily klines for the top 20 coins by 2018 volume (survivorship stated); the existing library of trend and on-chain-free rule variants. **Metric:** the period-A estimate (2018-2021: BTC-only vs pooled) against realized period-B BTC Sharpe (2022-2025); MSE and rank correlation; 2 split points. **Benchmark:** the BTC-only estimate. **Pass:** pooled MSE ≥ 20% lower at both splits. |
| continuous_learning-H7 | **An execution-tactic bandit in the replay venue.** Discounted Thompson sampling over 3 tactics (post-only at the touch, post-only one tick inside, taker at the touch) for core rebalances. Claim: it reaches a correct tactic choice with fewer simulated decisions than round-robin plus a sequential test, at an equal false-selection rate. The money value is small at 0/0 fees. | Agrawal-Goyal (carried); Besbes-Gur-Zeevi; own arithmetic (about 309 trades per arm) | P | none for replay (forward data for the live check) | yes (replay, under fill-model assumptions) | **Data:** CEX.IO bid/ask minutes (`alt_day`) plus the replay venue's fill model, V7ns rebalance times 2014-2025 (or the available CEX.IO span). **Metric:** cumulative implementation shortfall over the first 300 decisions; false-selection rate. **Benchmark:** round-robin with mSPRT. **Pass:** IS lower by ≥ 0.3 bp per decision with false selection ≤ 5%. Live use only after a non-inferiority shadow. |
| continuous_learning-H8 | **A change detector on venue quality.** An e-CUSUM/CUSUM on CEX.IO log half-spread and on the CEX.IO − Bitstamp mid basis, as a venue-health alarm that freezes new exposure (complements `instruments_venues-R5`). | e-detectors; S1 (large shifts are caught in days); instruments_venues-R5 | P | none | yes | **Data:** `alt_day` CEX.IO bid/ask minutes and Bitstamp minutes. **Metric:** realized ARL0 on block-bootstrapped calm periods; delay to planted 2× spread widening and 20 bp basis jumps; a list of historical alarms reviewed against known venue incidents. **Benchmark:** a fixed-threshold alert. **Pass:** ARL0 ≥ 365 days AND median planted-change delay ≤ 3 days AND fewer false alerts than the fixed threshold at equal delay. |
| continuous_learning-H9 | **Forward proof of any adaptive combiner.** If H3 or H4 passes as a filter, the adaptive version runs as a forward shadow against the fixed version, with an anytime-valid e-process and fixed evaluation dates from the forward vault (from 2026-12-13). | Charter §6; e-values (carried); S1 (expected years for return claims) | ? | forward-data | no | **Data:** the forward shadow ledger. **Metric:** e-value of the excess (adaptive − fixed) on QLIKE for H4, or on returns for H3. **Benchmark:** the fixed blend / equal-weight forecasts. **Pass:** e ≥ 20. Expected within months for QLIKE; for returns, expected not within 2 years (S1/S3), so the PREREG must state that "no verdict" means "not adopted". |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| continuous_learning-R1 | **Information-rate gate before building any learner or detector.** State the target's shift per observation in SD units, then read off the expected detection delay at the chosen ARL0 (S1 table). Refuse to build an online learner or monitor whose expected delay exceeds about one third of its false-alarm interval. In practice this rules out return-edge decay detection for the core and keeps volatility, spread, execution, tracking and feed monitors. | process / learning | Own S1; Philips-Yashchin-Stein 2003 |
| continuous_learning-R2 | **Split learners by feedback type.** Strategy and forecaster weighting is full-information (every candidate shadowed counterfactually at zero cost), so use expert methods. Use bandits only where feedback is partial: execution tactics, and allocating the research and forward-shadow budget among pre-registered hypotheses. | architecture | Cesa-Bianchi-Lugosi framework (via opera docs); Besbes-Gur-Zeevi; own S3 |
| continuous_learning-R3 | **Default combiner = fixed equal or prior-shrunk weights with a V7ns floor.** If adaptive weights are ever used: fixed share or wealth-weighting only, small η, floor ≥ 50% on V7ns, weights changed only in whole-lot steps. Never follow-the-leader, winner-take-all Thompson sampling, or a large η on capital. | architecture / safety | Timmermann 2006; forecast-combination puzzle (carried); own S3 |
| continuous_learning-R4 | **Harm-first monitors with automatic rollback.** Every live deviation from V7ns (sleeve, ramped family, execution tactic) gets a one-sided harm CUSUM or e-detector (H1). An alarm rolls back to V7ns without approval, since it lowers risk. A monitor's silence is never evidence for promotion. | safety / rule enforcement (V0.11) | Philips-Yashchin-Stein 2003; e-detectors; SPIBB |
| continuous_learning-R5 | **One false-alarm budget across all monitors.** Expected false alarms ≈ Σ 1/ARL0 over the streams. Assign each alarm class an ARL0: page-the-owner ≥ 1 year per stream and ≤ 6 pages a year in total; ticket; log-only. Or combine streams with e-BH (multi-stream e-detectors). Report the realized vs designed alarm rate weekly. | operations | e-detectors multi-stream (Dandapanthula-Ramdas); own arithmetic |
| continuous_learning-R6 | **Calibrate detectors on the bot's own series, never on library defaults.** Feed volatility-standardized or winsorized inputs. Set thresholds by a stationary block bootstrap of the bot's demeaned series. Record each detector's design ARL0 and delay in its config. | methodology | Own S2; OPTWIN; SeqDrift |
| continuous_learning-R7 | **Make "shadow first" formal: safe policy improvement against V7ns.** A change ships only if a pre-registered lower confidence bound on its improvement over V7ns is > 0 at the stated confidence (HCPI). In states with thin data the policy copies V7ns (SPIBB). Capital ramps 10/25/50/100% of the deviation as the bound rises. Return-only improvements stay in shadow until the bound clears, which normally takes years. | safety / learning | Thomas et al. 2015 (HCPI); Laroche et al. 2019 (SPIBB); carried ramp spec |
| continuous_learning-R8 | **Champion/challenger for every model refit.** A drift alarm triggers re-validation and a pre-registered refit, counted as a trial. The refit runs as a challenger in shadow and replaces the champion only after its pre-set check. Every model is versioned and every swap logged. No silent online retraining of anything that moves money. | process / model governance | Model-risk practice (SR 11-7 champion/challenger, Sculley et al. feedback loops: named from general knowledge, not retrieved this session); carried loop spec |
| continuous_learning-R9 | **Drift drills (monitor-of-monitors).** Each week, inject synthetic changes (vol doubling, spread blow-out, feed freeze, planted harm) into a copy of the live streams. Measure every detector's realized delay and false-alarm rate against its design. Alert when a detector misses its design delay. This is the detector analogue of the carried "canary hypotheses". | operations / self-repair | Own S1/S2; carried canary spec; SRE canarying (carried) |
| continuous_learning-R10 | **Use the dense data for learning.** Point continuous learning at second moments, execution, calibration and operations, where 5-minute bars and per-order data give hundreds of observations a month. Treat direction and return-edge learning as offline research with years-long forward proof. | learning strategy | Own S1 (frequency helps second moments, not means); charter §3 (vol predictable, direction not) |
| continuous_learning-R11 | **LLM agents as code-writing researchers only.** The LLM turns a hypothesis card into explicit, versioned strategy or monitor code. A deterministic pre-registered harness grades it. Its proposals are evaluated only on post-cutoff or forward data. Track the agent's pass rate and the loop's canary-detection rate as meta-metrics. No LLM in the decision path. | research process / safety | AlphaForgeBench 2026; Quant-Arena 2026; FINSABER (carried); carried loop spec |
| continuous_learning-R12 | **State the honest ceiling in the product.** The scorecard should show, for each learning target, its expected days-to-verdict and detection delay (from R1). "Continuous learning" then means measurable gains in safety, cost and calibration within months. Return claims are shown as "not decidable before year X". | honesty / UX | Own S1/S3; carried days-to-verdict table |
| continuous_learning-R13 | **Pool evidence across coins and venues when judging second-moment and execution learners** (and rules, if H6 passes): hierarchical shrinkage raises the effective sample. It requires only downloadable Binance data; trading other coins remains a separate owner decision (other-coins, deposits). | learning / data | H6 rationale; Timmermann 2006 (shrinkage) |

---

## Verification addendum (2026-12-16)

Method: no WebSearch. Sources opened this pass: arXiv abstracts and full texts (export API + arxiv.org PDFs, extracted locally), OpenAlex abstracts and bibliographic data, IDEAS/RePEc pages, and source code on raw.githubusercontent.com (the `cusumActMgr` R implementation, the `river` drift detectors, the `opera` package). SSRN, IBM Research, rdrr.io, eatonvance.com, federalreserve.gov and the HackerNoon write-up were not reachable or not allowed. "Not found" means unverified, not wrong. The original text above is unchanged.

| claim (as written above) | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Gama, Žliobaitė, Bifet, Pechenizkiy, Bouchachia (ACM CSUR 2014) organize drift adaptation | confirmed (abstract) | ACM Computing Surveys 46(4) 1-37: characterizes adaptive learning, categorizes strategies, reviews techniques, evaluation and applications. The PH/DDM grouping details are from secondary overviews (not re-read) | https://doi.org/10.1145/2523813 |
| Philips-Yashchin-Stein 2003: CUSUM detects IR 0.5 → 0 in ~40 months; ARL0 84 months; robust; optimal | confirmed (details added) | JPM 30(1) 86-94 abstract: detects flat-to-benchmark performance "in 40 months"; "provably optimal"; "robust to the distribution of excess returns"; contrasts with "40 years" for classic evaluation. The R implementation documents ARL0 = 84 months (7 years), detection 41 months, and that a t-test needs 16 years to reach t = 2 | https://doi.org/10.3905/jpm.2003.319922 ; https://raw.githubusercontent.com/chindhanai/GSoC2017/master/R/cusumActMgr.R |
| e-detectors (Shin, Ramdas, Rinaldo): finite-sample ARL control; e-CUSUM and e-SR; near-optimal delay sub-Gaussian / sub-exponential | confirmed | "clean, nonasymptotic bounds on the average run length"; Shiryaev-Roberts and CUSUM-style e-detectors; near-optimal delay in sub-Gaussian and sub-exponential cases; running example: mean of a bounded variable without i.i.d. (basketball team) | https://arxiv.org/abs/2203.03532 |
| Shekhar-Ramdas reduction to sequential estimation | confirmed | Start a (1−α) confidence sequence each step; alarm when the intersection is empty; ARL ≥ 1/α; allows dependent observations | https://arxiv.org/abs/2309.09111 |
| Dandapanthula-Ramdas: multi-stream e-detectors with e-BH | confirmed (qualifier added) | Any procedure with finite ARL has worst-case FDR and FWER **equal to one**; they define "error over patience" (EOP) and control EOP with e-detectors + e-BH / e-Bonferroni. Ordinary FDR control needs giving up finite ARL | https://arxiv.org/abs/2501.04130 |
| ADWIN (Bifet-Gavaldà 2007): bounds on false positive / negative rates; δ controls false positives | confirmed | SIAM SDM 2007, pp. 443-448: "rigorous guarantees of performance, as bounds on the rates of false positives and false negatives"; ADWIN2 time/memory-efficient version | https://doi.org/10.1137/1.9781611972771.42 |
| OPTWIN: detectors "still tend to exhibit high false positive rates" | confirmed | Exact phrase in the abstract; evaluated against ADWIN, DDM, EDDM, STEPD, ECDD in MOA | https://arxiv.org/abs/2305.11942 |
| Library defaults used in S2: ADWIN δ = 0.002; Page-Hinkley δ = 0.005, λ = 50 | corrected (S2 settings differ from the library defaults) | `river`: ADWIN delta = 0.002 (clock 32, grace_period 10, min_window_length 5). PageHinkley min_instances = 30, delta = 0.005, threshold = 50, **alpha = 1 − 0.0001 (a forgetting factor)**, and the drift test is two-sided (increase or decrease). S2 did not state forgetting or sidedness, so S2's PH false-alarm figures may not equal the library default's | https://raw.githubusercontent.com/online-ml/river/main/river/drift/adwin.py ; https://raw.githubusercontent.com/online-ml/river/main/river/drift/page_hinkley.py |
| opera: worst-case guarantees; EDF load example; 2 of top 3 teams in a COVID-lockdown load competition used it | corrected (part not found) | README: "finite time worst-case guarantees", Cesa-Bianchi-Lugosi reference, weekly electricity-consumption example. **The COVID-competition claim was not found** in the README, the vignette source or DESCRIPTION | https://raw.githubusercontent.com/Dralliag/opera/master/README.md |
| Amat, Michalski, Stoltz 2018: discounted ridge / EWA with fundamentals beat no-change at 1 month, 1973-2014; up to 5% lower RMSE | corrected (part not found) | JIMF 88, 1-24: as stated, plus "Such conclusions cannot be obtained when using rolling or recursive OLS". The "up to 5% lower RMSE" figure was not found (full text not opened) | https://ideas.repec.org/a/eee/jimfin/v88y2018icp1-24.html |
| Timmermann 2006 quotes | confirmed | Both quoted sentences appear verbatim in the chapter abstract (pp. 135-196) | https://ideas.repec.org/h/eee/ecofch/1-04.html |
| Rapach-Strauss-Zhou 2010 | confirmed | RFS 23(2) 821-862; significant OOS gains "consistently over time"; two mechanisms as stated | https://doi.org/10.1093/rfs/hhp063 |
| Besbes-Gur-Zeevi: minimax regret ∝ V^(1/3) T^(2/3) | confirmed | Regret of order (K·V_T)^(1/3) T^(2/3); lower bound C·K^(1/3) V_T^(1/3) T^(2/3) | https://arxiv.org/abs/1405.3316 |
| Smooth drift lower bound Ω(T^((β+1)/(2β+1))) (Jia, Xie, Kallus, Frazier) | confirmed | ICML 2023; also an Õ(k^(4/5) T^(3/5)) policy for 2-Hölder instances | https://arxiv.org/abs/2301.12366 |
| Drifting linear bandits Ω(d^(2/3) B_T^(1/3) T^(2/3)); "Cheung et al. (2019) extend to unknown V" | corrected | Theorem 1 of Cheung, Simchi-Levi, Zhu (AISTATS 2019) gives that lower bound; tuned SW-UCB matches it up to logs. With *unknown* B_T, their tuning-free BOB reaches only Õ(d^(2/3)(B_T+1)^(1/4) T^(3/4)), a worse rate | https://arxiv.org/abs/1810.03024 |
| Agrawal-Goyal: TS logarithmic regret | confirmed | O(ln T/Δ + 1/Δ³) for two arms | https://arxiv.org/abs/1111.1797 |
| Bandit Networks preprint: OOS Sharpe 20% above best classical model | confirmed | Exact claim in abstract (ADTS/CADTS, stock data) | https://arxiv.org/abs/2410.04217 |
| DMA (Raftery, Kárný, Ettler 2010): forgetting factors; reduces to recursive BMA; cold-rolling mill | confirmed | Technometrics 52(1) 52-66: as stated; with few models and one clearly best, DMA converged quickly and slightly beat the best physical model | https://doi.org/10.1198/tech.2009.08104 |
| Yao, Vehtari, Simpson, Gelman: BMA flawed in M-open; stacking recommended | confirmed | Stacking of predictive distributions recommended, BB-pseudo-BMA as cheaper alternative | https://arxiv.org/abs/1704.02030 |
| HCPI (Thomas et al. ICML 2015) | confirmed (abstract) | User picks a lower bound ρ− and δ; P(return a policy below ρ−) ≤ δ; gridworld, mountain car, digital marketing. "High compute, more data" drawbacks: not in the abstract (not re-read) | http://proceedings.mlr.press/v37/thomas15.pdf (abstract via OpenAlex) |
| SPIBB (Laroche et al. ICML 2019): fall back to baseline where uncertain | confirmed | Bootstraps the trained policy with the baseline when uncertainty is high; Π_b-SPIBB has SPI guarantees; gridworld, random MDPs, SPIBB-DQN | https://arxiv.org/abs/1712.06924 |
| Quant-Arena: no model beat the equal-weight market in 2024; research scores did not predict OOS returns | confirmed (nuance added) | Abstract: nine models, "no model beats the equal-weight market in 2024" (market ARR 17.1% gross). Body: across 38 iterative configurations "only one configuration, Sol at medium effort, beats the equal-weight market"; RankIC vs sealed-year return Spearman 0.09; iteration raised the overall score for all nine models but sealed ARR for only four; costs include simulated market impact | https://arxiv.org/abs/2610.30113 |
| AlphaForgeBench: extreme run-to-run variance; LLM as researcher writing explicit logic | confirmed | As stated; inconsistent actions even under deterministic decoding; proposes factor-generation evaluation | https://arxiv.org/abs/2602.18481 |
| Factor-mining agent (2603.14288): composite results net of costs and turnover limits | confirmed (numbers differ by version) | Claims OOS validation and results "net of realistic transaction costs ... and turnover constraints" (US equities, long-short). Headline differs by version: v2 PDF Sharpe 2.75 and 54.81% a year; current API abstract Sharpe 3.11 and 59.53% | https://arxiv.org/abs/2603.14288 |
| Chen-Pu (2601.11958): top-20 ≈ 50% vs ≈ 26% over nine months; "unmeasured style and beta exposure" | corrected | ≈50% vs ≈26% (Russell 1000), April 2025-January 2026: confirmed. But style exposure *is* measured: daily Fama-French 5-factor + momentum alpha 18.4 bp, annualized Sharpe 2.43, costs < 10% of gross alpha; bottom-ranked stocks indistinguishable from the market. Still one live window, equities | https://arxiv.org/abs/2601.11958 |
| AlphaGen overfit on single-alpha IC (2306.12964) | corrected | The KDD'23 abstract presents a synergistic alpha-set method that *outperforms* prior approaches; the "overfit on single-alpha IC" point is its critique of earlier one-by-one mining, not a reported failure of AlphaGen | https://arxiv.org/abs/2306.12964 |
| Always-valid inference (mSPRT) and anytime-valid t-test | confirmed | Johari, Pekelis, Walsh (always-valid p-values, deployed at a large A/B platform); Wang-Ramdas e-processes and confidence sequences for Gaussian means with unknown variance | https://arxiv.org/abs/1512.04922 ; https://arxiv.org/abs/2310.03722 |
| Sculley et al. "hidden technical debt" (named from general knowledge) | confirmed | NeurIPS 2015: risk factors include hidden feedback loops, entanglement, undeclared consumers, data dependencies, changes in the external world | https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf (abstract via OpenAlex) |
| SR 11-7 champion/challenger (general knowledge) | not found | federalreserve.gov is not an allowed host this pass | — |
| Morgan Stanley / Eaton Vance 2025 refinement; Pfahler 2021 | not found | Hosts not allowed this pass | — |

### Gaps filled

- **CUSUM conventions (§1 gap):** filled from the public R implementation (table): estimated, winsorized EWMA tracking error; reference = midpoint IR; h = 6.81; restart rule. For H1, this is a concrete, citable default to replicate before tuning anything.
- **DDM rules (§1 gap):** 2σ warning / 3σ drift on p + s over the running minimum (river implementation).
- **Non-stationary bandit full texts (§3 gap):** Raj and Kalyani's discounted Thompson sampling applies discounting to the prior's parameters and gives exact sub-optimal-pick probabilities (abstract only; https://arxiv.org/abs/1707.09727). Garivier and Moulines show discounted UCB and sliding-window UCB match a lower bound for abruptly changing rewards up to a log factor (https://arxiv.org/abs/0805.3415). Russo et al.'s tutorial (Foundations and Trends in ML 11(1) 1-96) covers when TS is or is not effective (https://arxiv.org/abs/1707.02038). None reports finance results.
- **Fixed share (§2 gap):** Herbster and Warmuth, "Tracking the Best Expert", Machine Learning 32(2) 151-178 (1998) located (https://doi.org/10.1023/A:1007424614876); the bound itself was not read (Springer served a bot challenge).
- **Multi-stream alarm budget (R5):** e-BH across e-detectors controls *error over patience*, not FDR; with finite ARL, worst-case FDR is 1. R5's "or combine streams with e-BH" must be read as EOP control.
- **Still open:** HCPI/SPIBB in live trading (none found), Amat et al. after 2014, the 2003 paper's own text, SR 11-7.

### New or changed hypotheses

Corrections that change the note: (1) R5's e-BH option controls EOP, not FDR (wording fix; the Σ1/ARL0 budget logic stands). (2) The S2 Page-Hinkley numbers describe a simplified PH, not `river`'s default (which adds forgetting α = 0.9999 and is two-sided), so H2 must test the real library configurations (H11V). (3) Chen-Pu's alpha is factor-adjusted; it remains one live equity window [P]. (4) The Cheung et al. "unknown V" sentence overstated the rate. None of these changes the main conclusions (return-edge decay is undetectable in useful time; adaptive capital weights add risk at this bot's edge sizes).

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| continuous_learning-H10V | **Amends H1: replicate the published CUSUM monitor exactly before any tuning.** Harm CUSUM on (deviation − V7ns twin) with PYS conventions: winsorized EWMA tracking-error σ (λ 0.10/0.20), reference = midpoint of good/bad IR, threshold recalibrated by block bootstrap to ARL0 = 5 years, PYS restart rule | Philips-Yashchin-Stein 2003 (40 months, provably optimal); `cusumActMgr` defaults (h = 6.81 for ARL0 84 months on monthly data); own S1 | P | none | yes | As H1 (bootstrap nulls from the family equity file; planted IR −2/−3/−5). Two arms counted: PYS-replica vs the note's H1 design (plain EWMA σ). Pass: both arms within design ARL0 ×[0.7, 1.5]; the one with lower median delay at IR −3 is adopted. If neither meets ARL0, record the miss and use e-CUSUM (H1's fallback) |
| continuous_learning-H11V | **Amends H2: test the real library configurations.** Raw arm = `river` defaults exactly (ADWIN δ 0.002, clock 32; PH δ 0.005, λ 50, α 0.9999, two-sided, min 30; DDM 2σ/3σ where a binary error stream exists) vs the same detectors on σ̂-standardized inputs | `river` source (defaults above); OPTWIN (high false-positive rates); own S2 | P | none | yes | As H2 (block-bootstrapped daily and hourly V7ns excess returns 2014-2025). Metric: realized/design ARL0. Pass: standardized ratios in [0.7, 1.5] for all detectors AND raw-default ratios outside that band for ≥ 2 of 3. Report PH with and without α forgetting as separate counted variants |
| continuous_learning-H12V | **Multi-stream alarm control by EOP.** Compare the bot's planned per-stream ARL0 budget (R5) with e-detectors + e-BH controlling error over patience, on the same set of monitored streams (vol, spread, basis, tracking, feed) | Dandapanthula-Ramdas 2025 (finite ARL ⇒ worst-case FDR = 1; EOP control); Shin-Ramdas-Rinaldo; own arithmetic (Σ1/ARL0) | P | none | yes (alt_day CEX.IO bid/ask, Bitstamp minutes, family equity) | Block-bootstrap calm periods; planted changes (2× spread, 20 bp basis jump, vol doubling). Metric: false alarms per year across all streams; median delay per planted change. Benchmark: per-stream CUSUMs with ARL0 = 1 year and a 6-pages-a-year cap. Pass (adopt e-BH layer): total false pages ≤ 6 a year AND median delay not worse than the benchmark by more than 25% for every planted change |
| continuous_learning-H13V | **Quant-Arena-style decile check for any learned ranker or LLM-generated signal.** Before a learned signal enters shadow, its top bucket must earn more than its middle buckets out of sample; average rank correlation alone does not qualify it | Quant-Arena (RankIC vs return Spearman 0.09; top-ranked names earned less than middle deciles for most models); AlphaForgeBench (LLM writes explicit logic) | P | none (other-coins only if applied to a basket) | yes, for any existing ranked forecaster (board rows by confidence) | For each source with a confidence or rank: OOS return (or hit rate) by confidence quintile, 2016-2025. Pass: top quintile ≥ every other quintile in both halves. Failure blocks promotion regardless of average skill. Diagnostic gate; counts as one trial per source |
