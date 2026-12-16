# The science of forecasting applied to the bot: scoring, calibration, combination, probabilistic and range forecasts

Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`). Scope: how to make the bot's forecasts *measurably* accurate and how to turn them into decisions. Covered here: proper scoring rules, calibration diagnostics, forecast combination, conformal and quantile prediction of ranges, evaluation tests (Diebold-Mariano, Giacomini-White, MCS), what superforecasting research teaches, and how calibrated ranges map to sizing, limit levels and harvest targets.

**Scope and method (read first).**
- **No web page could be opened in this session.** The shared WebSearch budget was already used up when this researcher started (0 searches ran). WebFetch was blocked by the network for arxiv.org, sites.stat.washington.edu and en.wikipedia.org, so I stopped trying further hosts, as the session instructs. For verification, the next wave needs `arxiv.org` (and ideally `doi.org` publisher pages) allowed in the session's network settings.
- So the literature claims below follow the convention of `methodology.md`:
  - **(K)**: from my prior knowledge of the published work. The link is the canonical DOI or arXiv page and was **not opened in this session**. Numbers marked "(K, from memory)" must be checked before anyone relies on them in code or a report.
  - **(R: file)**: re-cited from a sibling note in this repository.
  - **(repo: file)**: the bot's own code or results, read in this session (read-only).
  - **(C1-C4)**: synthetic computations I ran in this session on simulated data only (no market data, so they test no hypothesis and do not touch the prereg rule). Parameters are given so they can be re-run.
- Grades follow charter §6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence. For methods, [E] means the method's property is proven or replicated in general, not that it adds profit here.
- **What sibling notes already cover (not repeated here):** the HAR forecaster horse race with QLIKE/DM (`volatility_regimes-H1`), plain adaptive conformal inference (ACI) on the 1/7/30-day bands (`volatility_regimes-H2`, `ml_forecasting-H5`), HAR-EVT and quantile tail models (`volatility_regimes-H3`, `ml_forecasting-H4`), the "forecast gate" standard (`volatility_regimes-R2`), equal-weight combination as default (`ml_forecasting-R12`), and SPA/StepM/MCS for strategy families (`methodology.md`). This note adds what those leave out: the full scoring regime per forecast type, the power and time-to-verdict numbers, *how* to combine distributions, conformal variants that target the bot's known miss clustering, conditional (GW) forecaster selection, touch and fill probabilities, superforecasting process lessons, and the forecast-to-decision bridge.

**Bottom line for the report writer.**
1. **What can be forecast:** size, ranges and tails, not direction (charter §3; repo: `magnitude.py` vault 67.1% vs base 53.3%). So the forecast science that matters here is *distributional*: quantiles, bands, touch probabilities, tail risk.
2. **The bot grades some forecasts with improper or weak scores.** `magnitude.py` grades a probability by the hit rate of "p > 0.5", which ignores calibration. `allhz.py` and `rangemodel.py` grade bands by coverage counts. Coverage cannot separate a sharp band from a lazy one. In a simulation (C3), two bands both had 80.0% coverage, yet the interval score found the better one with 90% power in 250 days.
3. **Use the right proxy and score, or verdicts never come.** Judging a volatility forecaster on squared daily returns gave 11% power after 1,000 days. The intraday-RV proxy gave 79% (C2). A 3-point direction edge needs about 4.7 years to detect; an 80% band that truly covers 70% is caught in about 109 days (C1).
4. **Combination:** equal weights win because estimated weights are noisy (the "forecast combination puzzle"). For distributions, average the *quantiles* (sharper), or average the probabilities and then recalibrate. A plain linear pool of calibrated forecasts is miscalibrated (too wide).
5. **Conformal:** the bot's 1-hour and 4-hour bands already hit 80% coverage on average, but misses cluster (P(miss after miss) 24-29% vs 20% if independent; repo: `rangemodel.py`). Conformal PID control and conditional-coverage scoring target exactly that.
6. **Calibration is not an edge.** If the price is a martingale, buying at a perfectly calibrated low quantile gives zero expected P&L. The result turns positive only with reversion and negative with momentum (C4, optional stopping). Calibrated ranges serve risk, fill-probability accounting and honest reporting. They make money only where a measured reversion or drift exists (the harvest's passed test R3).
7. **Accuracy is not returns.** In the M6 financial forecasting competition, forecast accuracy and investment performance were only weakly related (K). Each forecast must be scored on the decision it feeds (elementary scores, Murphy diagrams).

---

## 1. Proper scoring rules (Brier, log, CRPS, interval, quantile) and calibration diagnostics for direction and range forecasts

### Takeaway
Every forecast type needs a scoring function that is *consistent for the quantity forecast*: log/Brier for probabilities, pinball loss for quantiles, the interval score for bands, CRPS for full distributions, QLIKE for variance, FZ0 for (VaR, ES). Calibration diagnostics (CORP reliability diagrams, PIT, Christoffersen conditional coverage) come on top. Hit rates and coverage counts alone are not proper and waste data.

### Cited Findings
- **Proper and strictly proper scores.** A scoring rule is proper if the forecaster's expected score is optimized by reporting their true belief, and strictly proper if only by that. The Brier (quadratic) score, the logarithmic score and the continuous ranked probability score (CRPS) are strictly proper. CRPS(F, y) = E|X − y| − ½E|X − X′| generalizes absolute error to distributions and is in the units of the variable — Gneiting and Raftery, JASA 2007, [DOI 10.1198/016214506000001437 (K)](https://doi.org/10.1198/016214506000001437). [E: theory]
- **Interval score** for a central (1 − α) band [l, u]: IS = (u − l) + (2/α)(l − y)·1{y < l} + (2/α)(y − u)·1{y > u}. It rewards narrow bands and penalizes misses in proportion to the distance. It is proper for the α/2 and 1 − α/2 quantiles — Gneiting and Raftery 2007 (same DOI, K). [E: theory]
- **Quantile (pinball) loss** QS_τ(q, y) = (1{y < q} − τ)(q − y) is consistent for the τ-quantile. CRPS equals twice the integral of the pinball loss over τ. So CRPS can be computed from a grid of quantiles — Gneiting and Ranjan, JBES 2011, [DOI 10.1198/jbes.2010.08110 (K)](https://doi.org/10.1198/jbes.2010.08110). They also define threshold- and quantile-*weighted* CRPS to focus on a tail without losing propriety. [E: theory]
- **Point forecasts must name their functional.** Squared error is consistent for the mean, absolute error for the median, pinball loss for a quantile. A forecast ranked by a score that does not match its functional can be ranked wrongly — Gneiting, "Making and evaluating point forecasts", JASA 2011, [DOI 10.1198/jasa.2011.r10138 (K)](https://doi.org/10.1198/jasa.2011.r10138). [E: theory]
- **Paradigm:** maximize sharpness subject to calibration. Tools: PIT histograms (probabilistic calibration), marginal calibration plots, and sharpness diagrams — Gneiting, Balabdaoui and Raftery, JRSS-B 2007, [DOI 10.1111/j.1467-9868.2007.00587.x (K)](https://doi.org/10.1111/j.1467-9868.2007.00587.x). [E: method]
- **PIT for density forecasts.** If the density forecast is correct, the PIT values F_t(y_t) are i.i.d. U(0,1). Testing uniformity *and* independence is the basic density check — Diebold, Gunther and Tay, IER 1998, [DOI 10.2307/2527342 (K)](https://doi.org/10.2307/2527342). Berkowitz (JBES 2001) maps PIT through the inverse normal and uses likelihood-ratio tests. These tests have more power in small samples and can focus on the tail — [DOI 10.1198/07350010152596718 (K)](https://doi.org/10.1198/07350010152596718). [E: method]
- **Interval forecasts need *conditional* coverage.** Christoffersen (IER 1998) splits the test into unconditional coverage (LR_uc), independence of misses (LR_ind, a first-order Markov test) and conditional coverage (LR_cc = LR_uc + LR_ind, χ²(2)). Correct average coverage with clustered misses fails it — [DOI 10.2307/2527341 (K)](https://doi.org/10.2307/2527341). [E: method]
- **Reliability diagrams done right (CORP).** Binning-based reliability diagrams are unstable (they change with the bin choice). CORP uses the pool-adjacent-violators (isotonic) algorithm: Consistent, Optimally binned, Reproducible, PAV-based. It gives a decomposition of the Brier (or any proper) score into miscalibration (MCB), discrimination (DSC) and uncertainty (UNC): score = MCB − DSC + UNC. Uncertainty bands come from consistency resampling — Dimitriadis, Gneiting and Jordan, PNAS 2021, [DOI 10.1073/pnas.2016191118 (K)](https://doi.org/10.1073/pnas.2016191118). This modernizes Murphy's (1973) reliability-resolution-uncertainty decomposition of the Brier score — [DOI 10.1175/1520-0450(1973)012<0595:ANVPOT>2.0.CO;2 (K)](https://doi.org/10.1175/1520-0450(1973)012%3C0595:ANVPOT%3E2.0.CO;2). [E: method]
- **Log score = betting growth.** The difference in log (ignorance) scores between two probability forecasts equals the expected log-wealth growth of a Kelly bettor who uses one forecast against odds set by the other — Roulston and Smith, Monthly Weather Review 2002, [DOI 10.1175/1520-0493(2002)130<1653:EPFUIT>2.0.CO;2 (K)](https://doi.org/10.1175/1520-0493(2002)130%3C1653:EPFUIT%3E2.0.CO;2). [E: theory] This is the cleanest bridge from forecast quality to money for binary events.
- **Volatility:** with a noisy proxy (squared returns or RV), only losses in the "robust" class, such as MSE and QLIKE, rank forecasters the same as the true variance would. QLIKE = σ²/h − log(σ²/h) − 1 — Patton, J. Econometrics 2011, [DOI 10.1016/j.jeconom.2010.03.034 (K; R: volatility_regimes.md)](https://doi.org/10.1016/j.jeconom.2010.03.034). [E]
- **Tails:** expected shortfall alone is not elicitable (no consistent scoring function), but (VaR, ES) is jointly elicitable — Fissler and Ziegel, Annals of Statistics 2016, [DOI 10.1214/16-AOS1439 (K)](https://doi.org/10.1214/16-AOS1439). Patton, Ziegel and Chen (J. Econometrics 2019) recommend the zero-homogeneous "FZ0" loss: L = −(1/(α·e))·1{y ≤ v}(v − y) + v/e + log(−e) − 1 for e < 0 — [DOI 10.1016/j.jeconom.2018.10.008 (K)](https://doi.org/10.1016/j.jeconom.2018.10.008). [E: theory]
- **Tail-focused density comparison:** a naively weighted log score is improper. The censored-likelihood score is proper and focuses on a region (for example the left tail) — Diks, Panchenko and van Dijk, J. Econometrics 2011, [DOI 10.1016/j.jeconom.2011.04.001 (K)](https://doi.org/10.1016/j.jeconom.2011.04.001). [E: theory]
- **Open code:** the R package `scoringrules` (CRPS and log score for parametric and sample forecasts) — Jordan, Krüger and Lerch, J. Statistical Software 2019, [DOI 10.18637/jss.v090.i12 (K)](https://doi.org/10.18637/jss.v090.i12). A textbook treatment of quantile scores, the Winkler (interval) score, CRPS and skill scores is in Hyndman and Athanasopoulos, FPP3 §5.9 — [otexts.com/fpp3/distaccuracy.html (K)](https://otexts.com/fpp3/distaccuracy.html). [E: tools]
- **The bot today (repo, read this session):**
  - `magnitude.py` `grade()` scores the mag_1d / mag_7d probabilities by the hit rate of "p > 0.5" minus the base rate, with a t-stat. That is a thresholded accuracy, not a proper score. Calibration of p is never scored, although p is shown and fed to other modules as a probability (repo: `BTC_Bot_Live/app/magnitude.py`).
  - `forecasts.py` already computes Brier, log loss, climatology skill and calibration for its probability forecasts (repo: `BTC_Bot_Live/app/forecasts.py`).
  - `allhz.py` stores every 1% quantile (GRID 0.01-0.99) for 20 horizons. Its walk-forward check and forward record grade "inside / below / above" and "touched or not" (repo: `BTC_Bot_Live/app/allhz.py`). So CRPS and interval scores are computable from data the bot already writes.
  - `dvolband.py` already uses the interval score (7-day DVOL band 5.2-5.5% better than the bot's band; repo: `BTC_Bot_Live/app/dvolband.py`; R: volatility_regimes.md).
  - `rangemodel.py`: 1-hour and 4-hour bands held 80.0%/80.2% and 79.7%/80.0% in 2018-2021 / from 2022, but "the clustering of misses is not solved (P(miss after miss) 24-29%)" (repo: `BTC_Bot_Live/app/rangemodel.py`).

### Inferences
- The scoring stack should be fixed per forecast type and enforced by the V0.11 "forecast gate" bot (extends volatility_regimes-R2):

  | forecast | consistent score (rank and promote by it) | calibration diagnostic | benchmark |
  |---|---|---|---|
  | binary probability (mag_1d, touch events, lot resolves) | log score and Brier, as skill vs climatology | CORP reliability + MCB/DSC/UNC | climatology (base rate known at forecast time) |
  | quantile / band (allhz, rangemodel, dvolband) | pinball loss per quantile; interval score per band | coverage per vol tercile; Christoffersen LR_ind and LR_cc | incumbent band; unconditional (static) quantiles |
  | full distribution (allhz 99-quantile grid) | CRPS ≈ 2 × mean pinball over the 99 quantiles; threshold-weighted CRPS for tails | PIT histogram + Berkowitz LR | incumbent; static historical distribution |
  | variance / σ̂ | QLIKE (and MSE) against a 5-minute RV proxy | Mincer-Zarnowitz | incumbent HAR (volatility_regimes-H1) |
  | VaR + ES | FZ0 loss | Kupiec/Christoffersen hits; ES backtest | Gaussian × σ̂ |

- `magnitude.py`'s "alive" rule uses the hit-rate t. A source with good discrimination but bad calibration (for example all p in 0.50-0.55) passes, yet its probabilities are useless for any sizing or threshold rule. Re-grade it by log/Brier skill with CORP (H1).
- Because allhz keeps the whole quantile grid, the bot can move from "coverage of the 80% band" to **CRPS of the whole distribution** at no data cost. That uses all 99 quantiles, not two.

### Gaps
- Could not verify whether any published study scores BTC range or density forecasts with CRPS or CORP. Crypto-specific evaluation papers were not retrievable this session.
- The anytime-valid calibration monitor (PITMonitor, arXiv 2603.13156) is known here only from a sibling note's snippet (R: ml_forecasting.md).

---

## 2. Forecast combination: why simple averages win, when weights help, shrinkage, and what superforecasting adds

### Takeaway
Equal weights are hard to beat because estimated weights add noise that usually exceeds their gain. Estimated weights help only with long samples, stable relative performance and very unequal members, and even then heavily shrunk toward equal. For *distributions*, average quantiles (Vincentization) or average probabilities and then recalibrate. A raw linear pool of calibrated forecasts is too wide. Superforecasting research adds: aggregate, then extremize when members hold independent information; keep granular probabilities; update in small steps; keep score.

### Cited Findings
- **Origin:** combining two unbiased forecasts with weights based on their error variances can beat both — Bates and Granger 1969, Operational Research Quarterly, [DOI 10.1057/jors.1969.103 (K)](https://doi.org/10.1057/jors.1969.103). [E]
- **Survey (Timmermann 2006, Handbook of Economic Forecasting):** combination works because it diversifies across misspecified models, structural breaks and unknown instabilities. Estimated "optimal" weights suffer from estimation error, so equal weights or trimmed means are often best in practice — [DOI 10.1016/S1574-0706(05)01004-9 (K)](https://doi.org/10.1016/S1574-0706(05)01004-9). [E]
- **The puzzle explained:**
  - Smith and Wallis (OBES 2009): the finite-sample error in estimating weights explains why the simple average beats "optimal" weights — [DOI 10.1111/j.1468-0084.2008.00541.x (K)](https://doi.org/10.1111/j.1468-0084.2008.00541.x).
  - Claeskens, Magnus, Vasnev and Wang (IJF 2016): once estimated weights are treated as random, the combination can be biased and has extra variance, so equal weights can be preferable even in theory — [DOI 10.1016/j.ijforecast.2015.12.005 (K)](https://doi.org/10.1016/j.ijforecast.2015.12.005).
  - [E]
- **Shrink toward equal:** in a seven-country output-growth study, equal weights or weights heavily shrunk toward equal performed well, and adaptive or "optimal" weights performed poorly — Stock and Watson, J. Forecasting 2004, [DOI 10.1002/for.928 (K)](https://doi.org/10.1002/for.928). [E for macro]
- **Experts:** for the ECB Survey of Professional Forecasters, some weighting schemes beat the average for some variables and periods, but not consistently over time — Genre, Kenny, Meyler and Timmermann, IJF 2013, "Can anything beat the simple average?", [DOI 10.1016/j.ijforecast.2012.06.004 (K)](https://doi.org/10.1016/j.ijforecast.2012.06.004). [E]
- **Recent review:** Wang, Hyndman, Li and Kang, "Forecast combinations: an over 50-year review" (IJF 2023). It covers point and probabilistic combination, the puzzle, shrinkage and meta-learned weights — [arXiv 2205.04216 (K)](https://arxiv.org/abs/2205.04216). [E: survey]
- **Large competitions:**
  - M4 (100,000 series): most of the top methods were combinations. The winner was a hybrid (ES-RNN) and the runner-up learned combination weights (FFORMA). Most methods' prediction intervals were too narrow — Makridakis, Spiliotis and Assimakopoulos, IJF 2020, [DOI 10.1016/j.ijforecast.2019.04.014 (K, from memory)](https://doi.org/10.1016/j.ijforecast.2019.04.014). [E]
  - The M5 uncertainty track scored 9 quantiles with a scaled pinball loss — [DOI 10.1016/j.ijforecast.2021.10.009 (K)](https://doi.org/10.1016/j.ijforecast.2021.10.009). [E: design]
- **Finance:** individual predictors of the equity premium fail out of sample (Welch and Goyal, RFS 2008, [DOI 10.1093/rfs/hhm014 (K)](https://doi.org/10.1093/rfs/hhm014)). Their *equal-weight combination* gave statistically and economically significant out-of-sample gains over the historical mean (Rapach, Strauss and Zhou, RFS 2010, [DOI 10.1093/rfs/hhp063 (K)](https://doi.org/10.1093/rfs/hhp063)). Campbell and Thompson (RFS 2008) show a small positive out-of-sample R² can be economically meaningful — [DOI 10.1093/rfs/hhm055 (K)](https://doi.org/10.1093/rfs/hhm055). [E for equities; for BTC direction the bot's "consensus" combination failed (charter §3) → [N] here]
- **Volatility combination:** combining model-based forecasts with implied volatility (VIX) gave forecasts of S&P 500 volatility that were statistically superior to the individual forecasts — Becker and Clements, IJF 2008, [DOI 10.1016/j.ijforecast.2007.09.001 (K, from memory)](https://doi.org/10.1016/j.ijforecast.2007.09.001). Combining *realized-volatility estimators* (a simple average across estimators) beat the 5-minute RV benchmark — Patton and Sheppard, IJF 2009, [DOI 10.1016/j.ijforecast.2009.01.011 (K, from memory)](https://doi.org/10.1016/j.ijforecast.2009.01.011). [P-E]
- **Crypto:** in a 2019 study, combining many univariate and multivariate models with dynamic model averaging improved cryptocurrency forecasts, most clearly for density forecasts — Catania, Grassi and Ravazzolo, IJF 2019, [DOI 10.1016/j.ijforecast.2018.09.005 (K, from memory)](https://doi.org/10.1016/j.ijforecast.2018.09.005). [P]
- **Combining distributions:**
  - A linear pool (average of CDFs or probabilities) of *calibrated* forecasts is not calibrated; it is typically over-dispersed — Hora, Management Science 2004, [DOI 10.1287/mnsc.1040.0205 (K)](https://doi.org/10.1287/mnsc.1040.0205).
  - Ranjan and Gneiting (JRSS-B 2010) prove that any non-trivial linear combination of distinct calibrated probability forecasts is uncalibrated and lacks sharpness. Their remedy, the **beta-transformed linear pool (BLP)**, recalibrates the pool — [DOI 10.1111/j.1467-9868.2009.00726.x (K)](https://doi.org/10.1111/j.1467-9868.2009.00726.x).
  - [E: theory]
- **Average quantiles or probabilities?** Lichtendahl, Grushka-Cockayne and Winkler (Management Science 2013) compare quantile averaging (Vincentization) with probability averaging. The quantile average is sharper (it does not add the members' disagreement as extra spread) and often scores better — [DOI 10.1287/mnsc.1120.1667 (K)](https://doi.org/10.1287/mnsc.1120.1667). Under pinball loss, the averaged quantile always scores at least as well as the average member, by convexity (K, standard result). [E: theory/empirical]
- **Superforecasting (Good Judgment Project, IARPA ACE tournament):**
  - Training in probabilistic reasoning, teaming, and tracking the best forecasters into elite teams each improved Brier scores — Mellers et al., Psychological Science 2014, [DOI 10.1177/0956797614524255 (K)](https://doi.org/10.1177/0956797614524255).
  - Superforecasters' skill persisted from year to year (not luck) — Mellers et al., Perspectives on Psychological Science 2015, [DOI 10.1177/1745691615577794 (K)](https://doi.org/10.1177/1745691615577794). [E in geopolitics]
- **Extremizing:**
  - An average of individual probabilities is too close to 0.5 for two reasons: individual noise pulls each forecast toward 0.5, and forecasters hold partly *independent* information that a plain average under-uses. So aggregates should be pushed toward 0 or 1 — Baron, Mellers, Tetlock, Stone and Ungar, Decision Analysis 2014, [DOI 10.1287/deca.2014.0293 (K)](https://doi.org/10.1287/deca.2014.0293).
  - A logit-average aggregator with an extremizing coefficient beat the simple average — Satopää et al., IJF 2014, [DOI 10.1016/j.ijforecast.2013.09.009 (K)](https://doi.org/10.1016/j.ijforecast.2013.09.009).
  - [E in geopolitics; ? for models trained on the same data]
- **Granularity matters:** rounding GJP forecasts to coarser probability bins made them less accurate, and superforecasters lost the most — Friedman, Baker, Mellers, Tetlock and Zeckhauser, International Studies Quarterly 2018, [DOI 10.1093/isq/sqx078 (K)](https://doi.org/10.1093/isq/sqx078). [E]
- **Small, frequent updates:** forecasters who update often in small steps were more accurate than those who make rare large revisions — Atanasov et al., "Small steps to accuracy: incremental belief updaters are better forecasters", OBHDP 2020, [DOI 10.1016/j.obhdp.2020.02.001 (K, from memory)](https://doi.org/10.1016/j.obhdp.2020.02.001). [P]
- **Experts vs simple models:** in Tetlock's 20-year study of expert political judgment, experts barely beat chance and lost to simple statistical extrapolation. "Foxes" (many small ideas) beat "hedgehogs" (one big theory) — Tetlock, *Expert Political Judgment* (Princeton UP 2005), as summarized by the Good Judgment project, [goodjudgment.com (K)](https://goodjudgment.com/). The book *Superforecasting* (Tetlock and Gardner 2015) distils the practices: start from the base rate (outside view), then adjust; break questions down; update incrementally; keep score with Brier; run postmortems (K; no full text used). [E/P]

### Inferences
- **For the bot's members, which share inputs:** HAR, EWMA (rangemodel), FHS (allhz) and DVOL-scaled (dvolband) bands all use realized price history; only DVOL brings different information. So expect combination gains mainly from adding DVOL (forward data) or a structurally different model (range-based, quantile regression). Extremizing should help little among RV-only members (Baron et al.'s second reason needs independent information). Test it rather than assume it (H9).
- **Recipe:**
  1. Average quantiles across band models with equal weights.
  2. If probabilities are pooled instead, recalibrate (BLP or conformal) after pooling.
  3. Never pick last month's winner.
  4. Estimated weights only with ≥ 50% shrinkage toward equal and a floor on the incumbent (consistent with ml_forecasting-R12).
- **Superforecasting, translated into bot behaviour** (R9):
  - outside view = show the climatology base rate next to every probability;
  - granularity = keep 1% resolution (allhz already does);
  - small frequent updates = intraday updating of daily range quantiles (H10);
  - track records = a per-source Brier/CRPS league table that sets display weight;
  - teaming = ensembles;
  - postmortems = automatic review of each calibration miss cluster.

### Gaps
- No BTC study comparing quantile averaging, linear pool and BLP was found (none could be searched).
- M4/M5 details and the Becker-Clements and Catania et al. results are from memory (K) and need checking.

---

## 3. Conformal prediction and quantile regression for BTC price ranges and volatility intervals

### Takeaway
Split conformal gives finite-sample coverage only under exchangeability, which BTC violates. The online variants keep *long-run* coverage under any distribution shift:
- ACI: adapts the miscoverage level α_t;
- DtACI and AgACI: tune or aggregate the step size;
- conformal PID control: adds an integrator for long-run coverage and a "scorecaster" that forecasts the next score;
- weighted conformal: down-weights old data.

Conformalized quantile regression (CQR) gives *adaptive, asymmetric* widths. For the bot, the open problems are not average coverage (already about 80%) but **conditional coverage (miss clustering), asymmetry, and path (touch) quantiles**.

### Cited Findings
- **Tutorial:** split conformal uses a calibration set's nonconformity scores to set a threshold with coverage ≥ 1 − α in finite samples, if the data are exchangeable — Angelopoulos and Bates, "A gentle introduction to conformal prediction and distribution-free uncertainty quantification", [arXiv 2107.07511 (K)](https://arxiv.org/abs/2107.07511). Lei, G'Sell, Rinaldo, Tibshirani and Wasserman (JASA 2018) formalize split conformal for regression — [DOI 10.1080/01621459.2017.1307116 (K)](https://doi.org/10.1080/01621459.2017.1307116). [E: theorem]
- **Conformalized quantile regression (CQR):** fit lower and upper quantile regressions, then conformalize the pair with the score max(q̂_lo − y, y − q̂_hi). The band keeps the quantile model's adaptive (and asymmetric) width plus a finite-sample coverage guarantee — Romano, Patterson and Candès, NeurIPS 2019, [arXiv 1905.03222 (K)](https://arxiv.org/abs/1905.03222). [E: method]
- **Beyond exchangeability:** weighted conformal (for example, weights that decay with age) has a coverage gap bounded by a total-variation measure of the shift — Barber, Candès, Ramdas and Tibshirani, Annals of Statistics 2023, [arXiv 2202.13415 (K)](https://arxiv.org/abs/2202.13415). [E: theorem]
- **ACI:** α_{t+1} = α_t + γ(α − err_t). The long-run miss frequency converges to α for *any* data sequence, with no distributional assumptions — Gibbs and Candès, NeurIPS 2021, [arXiv 2106.00170 (K; R: volatility_regimes.md)](https://arxiv.org/abs/2106.00170). The follow-up (DtACI) tunes γ online and includes a stock-volatility experiment — [arXiv 2208.08401 (R: volatility_regimes.md)](https://arxiv.org/abs/2208.08401). [E: method]
- **AgACI:** aggregates ACI across several γ with online expert aggregation, so no step size must be chosen. Applied to French electricity spot-price forecasting — Zaffran, Féron, Goude, Josse and Dieuleveut, ICML 2022, [arXiv 2202.07282 (K)](https://arxiv.org/abs/2202.07282). [E: method; P for prices]
- **Conformal PID control:**
  - The method has three parts. Quantile tracking (P): online gradient steps on the score quantile. Error integration (I): a long-run coverage guarantee for any sequence. Scorecasting (D-like): a model that forecasts the next nonconformity score, which lets the band anticipate predictable changes such as volatility clustering and weekday effects — Angelopoulos, Candès and Tibshirani, NeurIPS 2023, [arXiv 2307.16895 (K)](https://arxiv.org/abs/2307.16895).
  - The paper's experiments include real forecasting datasets (I recall COVID-19 death forecasts, electricity, and stock-market data; details unverified).
  - [E: method]
- **Time-series conformal with residual dependence:**
  - EnbPI (bootstrap ensembles with leave-one-out residuals, approximate coverage under strongly mixing errors) — Xu and Xie, ICML 2021, [arXiv 2010.09107 (K)](https://arxiv.org/abs/2010.09107).
  - SPCI fits a quantile regression (quantile random forest) to *past residuals* to exploit their autocorrelation, giving narrower bands with valid coverage — Xu and Xie, ICML 2023, [arXiv 2212.03463 (K)](https://arxiv.org/abs/2212.03463).
  - [E: method]
- **Quantile regression foundations:**
  - Koenker and Bassett (Econometrica 1978) introduced regression quantiles via the pinball loss — [DOI 10.2307/1913643 (K)](https://doi.org/10.2307/1913643).
  - CAViaR models VaR directly as an autoregressive quantile — Engle and Manganelli, JBES 2004, [DOI 10.1198/073500104000000370 (K)](https://doi.org/10.1198/073500104000000370).
  - Quantile curves fitted separately can cross. Monotone rearrangement fixes crossing and never worsens the estimate — Chernozhukov, Fernández-Val and Galichon, Econometrica 2010, [DOI 10.3982/ECTA7880 (K)](https://doi.org/10.3982/ECTA7880).
  - [E]
- **Realized measures in return quantiles:** realized volatility measures improve conditional quantile (VaR) forecasts of returns in semi-parametric quantile models — Žikeš and Baruník, J. Financial Econometrics 2016, [DOI 10.1093/jjfinec/nbu029 (K, from memory)](https://doi.org/10.1093/jjfinec/nbu029). [P-E]
- **Range-based volatility:** the log of the daily high-low range is nearly Gaussian and a far more efficient volatility proxy than squared returns — Alizadeh, Brandt and Diebold, JF 2002, [DOI 10.1111/1540-6261.00454 (K)](https://doi.org/10.1111/1540-6261.00454). Chou's CARR model (JMCB 2005) forecasts the range directly with a GARCH-like recursion — [DOI 10.1353/mcb.2005.0027 (K, from memory)](https://doi.org/10.1353/mcb.2005.0027). [E/P]
- **Crypto-specific:**
  - Time-varying skewness improves crypto volatility, density and quantile forecasts — Catania and Grassi, IJF 2022 (R: ml_forecasting.md, [EconPapers](https://econpapers.repec.org/RePEc:eee:intfor:v:38:y:2022:i:3:p:878-894)). [P]
  - A robust (outlier-resistant) GARCH-type approach improves Bitcoin VaR/ES forecasts — Trucíos, IJF 2019, [DOI 10.1016/j.ijforecast.2019.01.003 (K, from memory)](https://doi.org/10.1016/j.ijforecast.2019.01.003). [P]
  - Coverage problems in the bot: the 30-day DVOL band covered 67-70% in 2026 vs 80% target (R: volatility_regimes.md, dvolband C11). allhz: "All history made every horizon under a day too narrow (70%-75% inside the 80% band ...)" before its rolling-window rule (repo: `allhz.py` comment).
- **Open code:** MAPIE (scikit-learn-contrib) implements split/CQR conformal and time-series variants (EnbPI, ACI) — [github.com/scikit-learn-contrib/MAPIE (K)](https://github.com/scikit-learn-contrib/MAPIE). ACI and PID each fit in a few lines of numpy. [E: tools]

### Inferences
- What is *new* relative to volatility_regimes-H2 / ml_forecasting-H5 (plain ACI on the bands):
  1. **Conditional coverage is the target.** rangemodel's P(miss after miss) of 24-29% (independence implies 20%) is a Christoffersen LR_ind failure. ACI with a fixed γ reacts *after* misses. PID's scorecaster can forecast the next score from σ̂ and recent misses (H4).
  2. **Asymmetry.** BTC up and down tails differ by regime (inverted asymmetry, sibling notes). CQR with separate lower and upper quantile regressions on HAR components, semivariances and funding can widen one side only (H5).
  3. **Path quantiles.** Limit orders depend on whether the *low or high within the horizon* reaches a level, not on the close. The bot already writes touch levels (allhz "touch", 80/50/20%). Calibrate and score those as probabilities (H6).
  4. **Evaluate with the interval score / CRPS by volatility tercile**, not marginal coverage (C3 shows why).
- Implementation fit: all of this is numpy-level (no sklearn needed in the live loop). The 4 GB PC is not a constraint.

### Gaps
- No crypto-specific conformal paper could be retrieved (ml_forecasting.md reported the same).
- The exact datasets and results of the PID and AgACI papers are unverified.

---

## 4. Evaluation: Diebold-Mariano, Giacomini-White, Model Confidence Set; avoiding look-ahead; power and time-to-verdict

### Takeaway
- DM compares *forecasts*. Use the Harvey-Leybourne-Newbold small-sample correction and the right loss.
- Clark-West: for nested models.
- Giacomini-White: for forecasting *methods* estimated on rolling windows. Its conditional version asks "when is which forecast better?".
- MCS: for "which are tied for best".
- Giacomini-Rossi fluctuation test: for "has relative performance changed?".
- Look-ahead is avoided only by scoring stored, time-stamped forecasts made from data available at the time.
- Power is the binding constraint. Proxies and scores must be chosen for power (C1-C3).

### Cited Findings
- **Diebold-Mariano (JBES 1995):** test of equal expected loss of two forecasts, based on the mean loss differential with a HAC variance; any loss function — [DOI 10.1080/07350015.1995.10524599 (K)](https://doi.org/10.1080/07350015.1995.10524599). The Harvey, Leybourne and Newbold (IJF 1997) correction (small-sample factor and Student-t critical values) reduces over-rejection in small samples — [DOI 10.1016/S0169-2070(96)00719-4 (K)](https://doi.org/10.1016/S0169-2070(96)00719-4). [E]
- **Diebold (JBES 2015), "use and abuse":** the DM test was built to compare *forecasts*, not models. Using pseudo-out-of-sample DM tests to compare *models* is usually less powerful than full-sample model comparison, and invites data mining over split points — [DOI 10.1080/07350015.2014.983236 (K)](https://doi.org/10.1080/07350015.2014.983236). [E: method]
- **Nested models:** when the benchmark is nested in the alternative (for example HAR vs HAR + X, or a zero forecast vs a model), the MSE differential is biased against the larger model under the null. Clark and West (J. Econometrics 2007) adjust for this with an approximately normal test — [DOI 10.1016/j.jeconom.2006.05.023 (K)](https://doi.org/10.1016/j.jeconom.2006.05.023). [E]
- **Giacomini-White (Econometrica 2006):**
  - The test evaluates the forecasting *method*, including the estimation window, with rolling estimation. It is valid for nested and non-nested models.
  - Its *conditional* version tests whether the loss differential is predictable from current information h_t (for example a volatility regime), which yields a rule for choosing between forecasts — [DOI 10.1111/j.1468-0262.2006.00718.x (K)](https://doi.org/10.1111/j.1468-0262.2006.00718.x).
  - [E]
- **Unstable environments:** the Fluctuation test (rolling DM statistics with the right critical values) detects *when* relative performance changed — Giacomini and Rossi, J. Applied Econometrics 2010, [DOI 10.1002/jae.1177 (K)](https://doi.org/10.1002/jae.1177). Results can depend on the estimation window chosen. Rossi and Inoue (JBES 2012) give tests robust to that choice — [DOI 10.1080/07350015.2012.693850 (K)](https://doi.org/10.1080/07350015.2012.693850). [E]
- **In-sample vs out-of-sample:** out-of-sample tests are not, by themselves, protection against data mining, and they have less power than in-sample tests. The protection comes from counting and pre-specifying trials — Inoue and Kilian, Econometric Reviews 2005, [DOI 10.1081/ETC-200040785 (K)](https://doi.org/10.1081/ETC-200040785). [E] (Consistent with charter §6: the opened holdout year is in-sample.)
- **Model Confidence Set** (Hansen, Lunde and Nason, Econometrica 2011): the set of models not statistically separable from the best — [DOI 10.3982/ECTA5771 (K; R: methodology.md)](https://doi.org/10.3982/ECTA5771). Implementations of MCS, SPA and StepM are in Kevin Sheppard's Python `arch` package — [arch docs (K)](https://arch.readthedocs.io/en/latest/multiple-comparison/multiple-comparisons.html). [E: tools]
- **Direction tests:** the Pesaran-Timmermann (JBES 1992) test of directional accuracy — [DOI 10.1080/07350015.1992.10509922 (K)](https://doi.org/10.1080/07350015.1992.10509922). For this bot, direction is closed (charter §3); listed for completeness. [E: method]
- **Scale-free accuracy:** MASE scales errors by the in-sample naive forecast's error, so skill is comparable across horizons — Hyndman and Koehler, IJF 2006, [DOI 10.1016/j.ijforecast.2006.03.001 (K)](https://doi.org/10.1016/j.ijforecast.2006.03.001). [E]
- **Computation C1 (analytic, this session; one-sided 5%, 80% power, i.i.d. days):**

  | what must be detected | days needed |
  |---|---|
  | direction hit rate 51% vs 50% | 15,454 (42 years) |
  | 52% vs 50% | 3,862 (10.6 years) |
  | 53% vs 50% | 1,715 (4.7 years) |
  | 55% vs 50% | 616 (1.7 years) |
  | nominal 80% band that truly covers 75% | 418 |
  | ... truly covers 70% | 109 (matches the bot's own "109-day test") |
  | ... truly covers 65% | 50 |

  Overlapping multi-day horizons need proportionally more (divide by the effective number of independent windows).
- **Computation C2 (simulation, this session):**
  - Setup: two volatility forecasters, with forecast noise s.d. 0.25 vs 0.30 on log variance. Log variance follows AR(1) (φ 0.95, innovation s.d. 0.35). Returns are standardized t(5). The intraday-RV proxy has a log-normal measurement error with s.d. 0.15. The test is a one-sided DM-HLN on QLIKE, Newey-West lag 5, 1,000 replications.
  - The better forecaster has about 12% lower QLIKE.
  - Power **with squared daily returns as the proxy: 0.07 / 0.10 / 0.11 / 0.15** at 250 / 500 / 1,000 / 2,000 days. **With intraday RV: 0.32 / 0.54 / 0.79 / 0.97.**
  - So evaluating volatility forecasts on squared returns practically never reaches a verdict. Use the 5-minute RV proxy (Patton 2011; volatility_regimes-R3).
- **Computation C3 (simulation, this session):**
  - Setup: two 80% bands, both conformally calibrated on 1,000 prior days. A scales with the forecast σ̂; B is a constant (unconditional) band. Scored on the next n days, 1,000 replications.
  - **Coverage: A 0.800, B 0.801 (indistinguishable).** Interval score: A is 11.6-11.9% better. DM-HLN power **0.90 at 250 days, 0.99 at 500.**
  - Coverage counting cannot tell a lazy band from a sharp one; the interval score can, quickly.

### Inferences
- **Map of tests to the bot's questions:**
  - "Is the new band better than allhz?" → DM-HLN on CRPS or interval score.
  - "Does adding funding to HAR help?" → Clark-West (nested).
  - "Is the rolling-window refit better than expanding?" → GW (method comparison).
  - "Which of 6 band models are tied for best?" → MCS (`arch`).
  - "Did the incumbent degrade this year?" → Giacomini-Rossi fluctuation.
  - "Is the band calibrated *conditionally*?" → Christoffersen LR_cc by vol tercile.
- **Look-ahead rules** (most already in the bot's design; make them invariant in V0.11):
  1. Score only forecasts that were *stored* with a time stamp and the exact information set (data vintage), never recomputed ones.
  2. Respect publication lags (Coin Metrics daily data, for example).
  3. Fix the evaluation sample, loss and benchmark in the PREREG before computing.
  4. Report robustness to the window size (Rossi-Inoue) instead of choosing it.
  5. Count every compared forecaster in the trial register.
- **Fast verdicts are possible for forecasts, unlike for P&L.** A 12% QLIKE gain is detectable in about 1,000 days of history with an RV proxy. A band's interval-score gain of about 12% shows in about 250 days. So historical screening plus about 6-12 months of forward shadow can settle forecast questions, while P&L questions need 11-46 years (charter §3).

### Gaps
- C2 and C3 use stylized dynamics. BTC's real vol-of-vol, jumps and proxy noise will change the numbers. They should be re-run with parameters fitted to Bitstamp RV in the PREREG stage.

---

## 5. Turning calibrated range forecasts into decisions: sizing, limit levels, harvest targets

### Takeaway
- **Quantiles are decision rules.** Under asymmetric linear costs the optimal level is the τ-quantile with τ = c_under / (c_under + c_over) (the newsvendor rule). A calibrated touch probability is a fill probability.
- **Calibration alone creates no P&L.** In a martingale, a limit order at any calibrated level has zero expected edge (optional stopping, C4). Profit needs drift or reversion conditional on the touch. Momentum makes "buy the touch" negative.
- **Accuracy and returns are weakly linked (M6).** Each forecast must be judged by the decision it feeds (Murphy diagrams, elementary scores).
- **For sizing,** calibrated probabilities matter more than accuracy, and Kelly-type sizes must be shrunk for estimation error.

### Cited Findings
- **Consistent scores = decisions.** Every consistent scoring function for a quantile (or expectile) is a mixture of "elementary" scores. Each elementary score is the regret of a decision maker who acts when the forecast crosses a threshold θ. **Murphy diagrams** plot the mean elementary score against θ; if one forecast's curve is below another's at every θ, it is better for *every* such decision maker — Ehm, Gneiting, Jordan and Krüger, JRSS-B 2016, [DOI 10.1111/rssb.12154 (K)](https://doi.org/10.1111/rssb.12154). [E: theory]
- **Quality vs value:** a forecast's *consistency*, *quality* (agreement with outcomes) and *value* (benefit to a user's decisions) are distinct. Higher quality does not guarantee more value for a given user — Murphy, Weather and Forecasting 1993, [DOI 10.1175/1520-0434(1993)008<0281:WIAGFA>2.0.CO;2 (K)](https://doi.org/10.1175/1520-0434(1993)008%3C0281:WIAGFA%3E2.0.CO;2). [E: framework]
- **M6 financial forecasting competition (2022-2023):**
  - Design: 100 assets (US stocks and ETFs), 12 monthly rounds. Participants forecast each asset's probability of landing in each return quintile (scored by the ranked probability score) and submitted portfolio weights (scored by the information ratio).
  - My recollection: few participants beat the naive equal-probability forecast; the link between forecasting accuracy and investment performance was weak; the top investors were mostly not the top forecasters — Makridakis et al., "The M6 forecasting competition: Bridging the gap between forecasting and investment decisions", [arXiv 2310.13357 (K, from memory; verify)](https://arxiv.org/abs/2310.13357).
  - [E for "beating naive rank forecasts is rare"; P for the generalization]
- **Calibration beats accuracy for betting:** in NBA betting, selecting models by calibration rather than accuracy gave much higher returns. My memory of the abstract: ROI +34.69% vs −35.17% on average, and +36.93% vs +5.56% in the best case — Walsh and Joshi, "Machine learning for sports betting: should model selection be based on accuracy or calibration?" (Machine Learning with Applications 2024), [arXiv 2303.06021 (K, from memory; verify numbers)](https://arxiv.org/abs/2303.06021). [P: one sport, one study]
- **Calibration and position sizing:** probability calibration significantly improves fixed bet-sizing functions, but not sizing functions estimated from training data — Meyer, Barziy and Joubert, JFDS 2023 (R: ml_forecasting.md, [DOI 10.3905/jfds.2023.1.062](https://doi.org/10.3905/jfds.2023.1.062)). [P]
- **Kelly under parameter uncertainty:** when the win probability is estimated, the growth-optimal bet is *smaller* than the plug-in Kelly fraction. A shrinkage factor improves expected growth — Baker and McHale, Decision Analysis 2013, [DOI 10.1287/deca.2013.0271 (K)](https://doi.org/10.1287/deca.2013.0271). [E: theory]
- **Limit-order fills:** in Lo, MacKinlay and Zhang's (JFE 2002) survival models of limit-order execution times, execution times are very sensitive to the limit price and market conditions. Simple first-passage-time (Brownian) models predict them poorly — [DOI 10.1016/S0304-405X(02)00134-4 (K)](https://doi.org/10.1016/S0304-405X(02)00134-4). [E] (So touch probabilities must be calibrated empirically, as allhz's FHS does, not taken from the reflection principle P(touch) ≈ 2·P(close beyond).)
- **The bot's decisions that use ranges (repo):**
  - harvest ladder levels lv = ref·(1 − max(k·vol, 1%)), targets tp = lv·(1 + max(m·vol, 2·fee + 0.3%)), with vol = 30-day σ. Passed test R3 at 0.25% fee: +4.39% per closed lot, t 3.83 (2022-2026), no stop (repo: `harvest.py`);
  - allhz "touch" levels "so a limit order's chance of filling is a number and not a guess" (repo: `allhz.py`);
  - maker-first core execution (task list; volatility_regimes-R9 says vol-timed core execution is worth under 0.1% a year at 0% fees).
- **Computation C4 (simulation, this session):** "can a perfectly calibrated range forecast make money from limit orders?"
  - Setup: 288 five-minute steps a day; t(4) innovations; daily σ log-normal around 3%; AR(1) coefficient ρ on 5-minute returns. A buy limit sits at the exact 25% quantile of the day's low/σ, set on an independent 20,000-day pilot. It fills at the first bar at or below the level and is held to the day's close. 240,000 scored days.
  - Fill rate 0.247-0.250 (calibrated).
  - **E[(close − fill)/σ | filled]: ρ = −0.1 (reversion) +1.28% of σ (s.e. 0.24); ρ = 0 (martingale) +0.19% (s.e. 0.27, i.e. zero); ρ = +0.1 (momentum) −1.11% (s.e. 0.30).**
  - A first version that filled at the limit price while checking touches only at bar ends showed a spurious −23 bp loss. Discretization alone can fake an edge or a loss in limit-order backtests.

### Inferences
- **What calibrated ranges are for in this bot:**
  1. *Risk and budgets*: tail quantiles and FZ0-scored ES for sleeve caps (volatility_regimes-R5).
  2. *Fill accounting*: calibrated touch probabilities tell the harvest and the core's maker orders how likely a fill is and how long capital stays locked (H6, H7).
  3. *Owner communication*: honest ranges on the risk card.
  4. *Not alpha by themselves*: C4 plus optional stopping. The harvest's passed result must come from BTC's drift and multi-day reversion after dips, not from the band. Any new "range" money rule must show the post-touch conditional return net of spread. This overlaps the failed families ("percent from price alone", grid), so the prior is low.
- **Newsvendor rule for limit levels.** For an order the core *must* complete by a deadline, the best offset is the quantile where the marginal price gain equals the marginal cost of non-fill (a taker fill later, or a missed move). In a trending (momentum) state the cost of non-fill is higher, so τ should be high (offset small). At 0% taker fee the gain is at most the spread, so a small offset is right (consistent with volatility_regimes-R9 and the failed "smart entry of V7").
- **Harvest targets:** a calibrated forecast of P(lot reaches tp within N days | filled at lv) and of expected lock-up time turns the frozen rule's outcome into numbers for the owner and for deposit decisions. It does not change the rule (H7).
- **Sizing at 85 / 250 / 1,000 USD:** at 85 USD only whole minimum-order steps exist (R: volatility_regimes-R12). Calibrated probabilities can drive only on/off or 25%-step choices. At 1,000 USD, a shrunk-Kelly sleeve size from calibrated probabilities becomes executable.
- **Before any forecast gets money weight,** it should dominate the incumbent on a Murphy diagram over the range of thresholds its decision uses (for example, touch levels 0.5σ-2σ). A single average score is not enough (R7).

### Gaps
- Could not retrieve any study of BTC limit-order fill probabilities or post-touch conditional returns.
- The exact M6 and Walsh-Joshi figures are unverified (K).

---

## Candidate hypotheses

All tests follow charter §6:
- written in `BTC_Bot_Live/research_V0.11/PREREG.md` and committed before any run;
- every arm counted, Holm over the family;
- historical windows are screening only: walk-forward, halves 2018-2021 and 2022-2025; the opened year 12.2025-12.2026 is in-sample;
- proof comes from forward shadow with fixed evaluation dates.

Data: Bitstamp minutes in `btc.sqlite` (read-only), aggregated to 5-minute bars and a 5-minute RV proxy. Forecast hypotheses use forecast benchmarks (climatology / base rate, the incumbent model). None of them moves money. A money use needs its own later test against V7ns/hold.

| id | idea | source(s) | evidence grade | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| forecast_science-H1 | **Proper-score regrade and recalibration of the magnitude sources.** Score mag_1d / mag_7d / mag_1d_cal by log score and Brier skill vs climatology, with a CORP decomposition (MCB, DSC). Test whether walk-forward isotonic or Platt recalibration lowers MCB without losing DSC. | Gneiting-Raftery 2007; Dimitriadis-Gneiting-Jordan 2021; repo `magnitude.py` (hit-rate grade) | E (method) / P (BTC) | none | yes | Data: Bitstamp daily RV 2016-2025, the existing walk-forward probabilities. Metric: log score, Brier skill score, MCB and DSC with CORP 90% consistency bands. Benchmark: base rate (60-day "above median" share known at t) and raw p. Pass: BSS > 0 with DM-HLN p < 0.05 in both halves; recalibrated MCB inside the consistency band and DSC not lower by more than 5%. Outcome changes grading only. |
| forecast_science-H2 | **Distributional horse race scored by CRPS.** 1-day and 7-day return distributions: (a) allhz FHS with 30-day σ (incumbent), (b) FHS scaled by HAR σ̂, (c) EWMA-FHS (rangemodel recipe), (d) HAR quantile regression with rearrangement, (e) CQR on (d), (f) equal-weight quantile average of (a)-(e). | Gneiting-Ranjan 2011 (CRPS from quantiles); Romano et al. 2019; Chernozhukov et al. 2010; Lichtendahl et al. 2013; repo `allhz.py` 1% grid | P | none | yes | Data: Bitstamp 5-min 2016-2025. Metric: CRPS ≈ 2 × mean pinball over 99 quantiles; interval score at 50% and 80%; PIT/Berkowitz. Benchmark: (a). Pass: MCS (90%, `arch`) excludes (a) and keeps the candidate; DM-HLN p < 0.05 on CRPS in both halves; 80% coverage within ±2 points in each vol tercile. Merge with volatility_regimes-H1 (point σ̂) at the architect stage. |
| forecast_science-H3 | **How to combine band forecasts.** Arms: (i) equal-weight quantile averaging, (ii) equal-weight linear pool, (iii) beta-transformed linear pool fitted walk-forward, (iv) inverse-CRPS weights shrunk 50% toward equal, (v) last-90-day winner (selection). | Hora 2004; Ranjan-Gneiting 2010; Lichtendahl et al. 2013; Stock-Watson 2004; Claeskens et al. 2016 | E (theory, outside crypto) / ? (BTC) | none | yes | Data and members as H2. Metric: CRPS and 80% interval score. Benchmark: best single member (chosen in 2018-2021 only) and the median member. Pass (to adopt a combiner): (i) or (iii) not worse than the best single member (DM p > 0.1 against it) and better than the median member (p < 0.05) in 2022-2025. The literature predicts that (v) loses; if (v) wins, report it as a surprise needing forward confirmation. |
| forecast_science-H4 | **Conformal PID control with a scorecaster for the 1-hour, 4-hour and 1-day bands, aimed at miss clustering.** Integrator + quantile tracking + a scorecaster (linear model of the next nonconformity score on σ̂, last 3 miss flags, weekend). | Angelopoulos-Candès-Tibshirani 2023; Gibbs-Candès 2021; Christoffersen 1998; repo `rangemodel.py` (P(miss after miss) 24-29%) | E (method) / P (BTC) | none | yes | Data: Bitstamp 5-min 2018-2025. Metric: Christoffersen LR_ind and LR_cc; P(miss after miss); interval score; coverage by vol tercile. Benchmark: R53 band and the tercile band (rangemodel), plain ACI (volatility_regimes-H2). Pass: P(miss after miss) ≤ 22% and LR_ind p > 0.05 in both periods; long-run coverage 79-81%; interval score not worse than R53 by more than 1%. |
| forecast_science-H5 | **Asymmetric tail bands (CQR).** Separate 5%, 10%, 90%, 95% quantile regressions for 1-day and 7-day returns on HAR terms, realized semivariances, Binance funding (2020+) and weekend, conformalized per side. | Romano et al. 2019; Žikeš-Baruník 2016; Catania-Grassi 2022 (skewness) | P | none | yes | Data: Bitstamp 5-min 2016-2025; Binance funding from `research_cache` (2020+ arm). Metric: pinball loss per quantile; per-side coverage. Benchmark: symmetric FHS band (allhz) and H2's best arm. Pass: pinball loss ≥ 2% better at both 5% and 95% with DM-HLN p < 0.05 in both halves, per-side coverage within ±1.5 points. If only the funding arm passes, it applies from 2020 only. |
| forecast_science-H6 | **Touch (fill) probability calibration.** allhz/rangemodel touch levels (80/50/20%) and a dense grid (touch probability at offsets 0.25σ-3σ, horizons 1 h-7 d) are scored as probabilities. | Lo-MacKinlay-Zhang 2002; Gneiting-Raftery 2007; Dimitriadis et al. 2021; repo `allhz.py` touch | P | none | yes | Data: Bitstamp 5-min 2016-2025 (touch from 1-minute highs and lows, 2018+). Metric: Brier skill and CORP MCB per horizon. Benchmark: reflection-principle rule P(touch) = 2·P(close beyond) from the same σ̂, and a static historical touch frequency. Pass: BSS > 0 vs both benchmarks with DM p < 0.05 in both halves, MCB inside the consistency band. Use: fill probabilities and lock-up estimates only. |
| forecast_science-H7 | **Harvest-lot resolution forecast.** For each simulated lot of the frozen harvest ladder, forecast P(target hit within 30 days) and the expected days to target, from σ̂, the depth of the lot in the ladder, and the 30-day low quantile. | Murphy 1993 (value); Ehm et al. 2016; repo `harvest.py` (R3) | ? | none | yes | Data: Bitstamp 5-min 2016-2025, frozen ladder replay (`tests/test_v81_harvest.py` arithmetic). Metric: Brier skill and CORP; pinball loss on time-to-target. Benchmark: the base rate of lots resolving within 30 days (expanding). Pass: BSS ≥ 0.05 in both halves. Use: risk card and deposit advice only; the rule stays frozen. |
| forecast_science-H8 | **Conditional (Giacomini-White) forecaster selection vs combination.** Is the loss differential between band models predictable from the vol tercile, a weekend dummy and the last 5-day loss differential? If yes, test a "pick the predicted-better model" rule. | Giacomini-White 2006; Timmermann 2006; charter (mechanism switching failed for trading) | P | none | yes | Data: H2 members, 2018-2025. Metric: GW conditional test on the interval score; then the switching rule's interval score. Benchmark: H3's equal-weight quantile average. Pass: GW p < 0.05 in 2018-2021 AND the switching rule beats the equal-weight average in 2022-2025 with DM p < 0.05. Expected: combination wins (record as N if so). |
| forecast_science-H9 | **Extremized logit pooling of magnitude classifiers.** Members: mag_1d, mag_1d_cal, and P(RV > median) implied by an HAR log-normal. Arms: probability average, logit average, logit average × a (a fitted walk-forward). | Baron et al. 2014; Satopää et al. 2014; Ranjan-Gneiting 2010 | E (geopolitics) / ? (correlated models) | none | yes | Data: Bitstamp daily 2016-2025. Metric: log score, Brier, CORP MCB. Benchmark: mag_1d alone and climatology. Pass: the best pooled arm beats mag_1d on log score with DM-HLN p < 0.05 in both halves and MCB not worse. Low prior: the members share RV inputs. |
| forecast_science-H10 | **Intraday incremental update of the daily range** (the superforecasters' small-update finding). Forecast the remaining-day high and low quantiles at each hour from the range so far, elapsed time and σ̂, vs keeping the morning forecast. | Atanasov et al. 2020; Alizadeh-Brandt-Diebold 2002 | P | none | yes | Data: Bitstamp 5-min 2018-2025. Metric: pinball loss of the end-of-day high and low at the 10% and 90% levels, by hour. Benchmark: the morning forecast held fixed; a √(remaining time) rescaling. Pass: ≥ 5% lower pinball loss than both benchmarks from hour 6 on, in both halves. Use: updating resting limit levels. |
| forecast_science-H11 | **Combine HAR σ̂ with DVOL implied volatility** (equal-weight log average, VRP-adjusted by the trailing IV/RV ratio) for the 7-day and 30-day bands. | Becker-Clements 2008; dvolband C11 (interval score +5.2-5.5%) | P | forward-data | no | Data: Deribit DVOL collected forward (or the series dvolband C11 used, if archived) plus Bitstamp. Metric: CRPS and 80% interval score; coverage per year. Benchmark: HAR-FHS alone and DVOL-FHS alone. Pass: the combination beats both with DM p < 0.05 over ≥ 250 forward days and 7-day coverage within ±3 points. |
| forecast_science-H12 | **Prediction-market BTC range prices as a benchmark and combination member.** Daily "BTC above X on date" contract prices (Polymarket, Kalshi) vs the bot's allhz close and touch probabilities. | Superforecasting / crowd-aggregation literature (Mellers et al. 2014); no BTC source retrieved | ? | forward-data (other-venue only if traded) | no | Data: daily snapshots of contract prices collected on the owner's PC for ≥ 6 months. Metric: Brier and log score on matched events. Benchmark: allhz probabilities and climatology. Pass: report which is better (DM-HLN); adopt the market as a combination member only if the pool beats allhz with p < 0.05. Note: these venues may be restricted in the owner's country. |

---

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| forecast_science-R1 | **One scoring standard per forecast type, enforced by the V0.11 forecast-gate bot.** Binary: log + Brier skill vs climatology with CORP MCB/DSC/UNC. Bands and quantiles: pinball and interval score plus Christoffersen conditional coverage by vol tercile. Full distributions: CRPS from the stored 1% quantile grid, threshold-weighted CRPS for tails. Variance: QLIKE on a 5-min RV proxy. VaR+ES: FZ0. The gate refuses to promote any forecast graded only by hit rate or coverage. Extends volatility_regimes-R2. | forecast science / rule enforcement (V0.11) | Gneiting-Raftery 2007; Gneiting 2011; Dimitriadis et al. 2021; Christoffersen 1998; Patton 2011; Fissler-Ziegel 2016; Patton-Ziegel-Chen 2019 |
| forecast_science-R2 | **Fix the improper grade in `magnitude.py`.** `grade()` scores p by "p > 0.5" hits, which ignores calibration while p is displayed and passed on as a probability. Grade "alive" by log or Brier skill with a CORP calibration check; keep the hit rate as display only. Also review the scorecard's prediction points (audit F39) under the same rule. | code / learning | Gneiting-Raftery 2007; repo `magnitude.py`; audit `learning_decisions.md` F39 |
| forecast_science-R3 | **Test protocol by question:** DM-HLN for fixed forecasts; Clark-West for nested (HAR vs HAR+X); Giacomini-White for rolling-window methods and for "when is which better"; MCS via `arch` for sets; Giacomini-Rossi fluctuation test for drift in relative performance; window-robust reporting (Rossi-Inoue). Out-of-sample is not protection from mining (Inoue-Kilian): count every compared forecaster in the trial register. | research hygiene | Diebold-Mariano 1995; Harvey et al. 1997; Diebold 2015; Clark-West 2007; Giacomini-White 2006; Giacomini-Rossi 2010; Rossi-Inoue 2012; Inoue-Kilian 2005; Hansen et al. 2011 |
| forecast_science-R4 | **Power-first evaluation design (time-to-verdict table):** never judge vol forecasts on squared returns (power 0.11 after 1,000 days vs 0.79 with RV, C2); judge bands by interval score, not coverage (C3); publish the days-to-verdict for each forecast before its shadow starts (C1: 3-pt direction edge 4.7 years; 80→70% coverage 109 days; 80→75% 418 days). Re-run C2/C3 with parameters fitted to Bitstamp RV in the PREREG. | research process / learning speed | C1-C3 (this note); Patton 2011; Liu-Patton-Sheppard 2015 (R) |
| forecast_science-R5 | **Combination rules:** equal weights by default; average quantiles, not CDFs. If probabilities are pooled, recalibrate after pooling (BLP or conformal). Estimated weights only with ≥ 50% shrinkage to equal and a floor on the incumbent. No winner-picking. Extremize only when members hold independent information (for example DVOL or market prices vs RV models). | forecast science / architecture | Timmermann 2006; Smith-Wallis 2009; Claeskens et al. 2016; Hora 2004; Ranjan-Gneiting 2010; Lichtendahl et al. 2013; Baron et al. 2014; ml_forecasting-R12 |
| forecast_science-R6 | **"Calibration is not an edge" rule for the research-hygiene bot.** Any proposal that claims profit from range or limit levels must show a positive post-touch conditional return (drift or reversion) net of the CEX.IO spread, on stored fills or touch events. Calibration alone gives zero expected P&L in a martingale and negative under momentum (C4). Limit backtests must model fills at touch inside the bar (C4 showed a spurious −23 bp from bar-end discretization). | research hygiene / execution | Optional stopping (C4); Lo-MacKinlay-Zhang 2002; charter §3 (grid and percent-from-price failed) |
| forecast_science-R7 | **Forecast-to-decision bridge:** each forecast declares the decision it feeds and the threshold range that decision uses. Promotion to any money role requires dominance over the incumbent on a Murphy diagram (elementary scores) over that range, plus calibration. Accuracy alone is not enough (M6). | architecture / governance | Ehm et al. 2016; Murphy 1993; Makridakis et al. M6 (K) |
| forecast_science-R8 | **Self-repairing calibration:** wrap every live band in an online conformal controller (ACI/PID integrator) so coverage drifts correct themselves. Raise a "model under review" badge when the integrator's correction exceeds a preset bound (for example, the effective α moves more than ±50% from target), or an anytime-valid calibration e-process crosses its threshold. Never let the controller move money. | self-repair / monitoring | Angelopoulos et al. 2023; Gibbs-Candès 2021; PITMonitor (R: ml_forecasting.md); volatility_regimes-R7 |
| forecast_science-R9 | **Superforecasting process for the bot and the owner:** show the climatology base rate next to every probability; keep 1% granularity; update forecasts in small frequent steps (H10); keep a per-source league table of Brier or CRPS that sets display weight (tracking); review each miss cluster automatically (postmortem); give the owner a one-page probability and calibration primer in Hebrew (training improved GJP accuracy). | learning / owner communication | Mellers et al. 2014, 2015; Friedman et al. 2018; Atanasov et al. 2020; Tetlock 2005 / Tetlock-Gardner 2015 (K) |
| forecast_science-R10 | **Band coherence invariant across horizons:** allhz's 20 horizons must have non-crossing quantiles and widths that grow with the horizon (allowing for the unscaled ≥ 3-month regime). Fix violations by monotone rearrangement and log them as data or model faults. | rule enforcement / data quality | Chernozhukov et al. 2010; Athanasopoulos et al. 2017 (temporal hierarchies) [DOI 10.1016/j.ejor.2017.02.046 (K)](https://doi.org/10.1016/j.ejor.2017.02.046) |
| forecast_science-R11 | **Store forecasts as full quantile vectors with time stamp, horizon and information-set vintage** (data sources and their last available time). Score only stored forecasts. This makes CRPS, PIT, Murphy diagrams and look-ahead audits possible later at no cost. | data / research hygiene | Diebold-Gunther-Tay 1998; Gneiting et al. 2007; repo `allhz.py` forward record |
| forecast_science-R12 | **Sizing from probabilities (only when a sleeve uses them):** select models by calibration, not accuracy. Use recalibrated probabilities and a shrunk Kelly fraction (estimation-error shrinkage). At 85 USD express sizes in whole minimum-order steps; continuous sizing only from about 1,000 USD. | sizing / small account | Walsh-Joshi 2024 (K); Meyer et al. 2023 (R); Baker-McHale 2013; volatility_regimes-R12 |
| forecast_science-R13 | **Light tooling for the 4 GB PC:** implement pinball, interval score, CRPS-from-quantiles, CORP (isotonic via PAV), Christoffersen tests, DM-HLN, Clark-West and ACI/PID in numpy (about 200 lines, unit-tested against `scoringrules` / `properscoring` outputs offline). Use `arch` (MCS, SPA) offline only. MAPIE stays optional and offline. | architecture / compute | Jordan et al. 2019 (scoringrules); arch docs (K); MAPIE (K) |
| forecast_science-R14 | **Allow arxiv.org and publisher DOI pages for the verification wave,** then check every (K) item here. Priority checks: the M6 findings, the Walsh-Joshi figures, the PID and AgACI experiments, Becker-Clements, and Catania-Grassi-Ravazzolo. | research process | this session's network failures |
