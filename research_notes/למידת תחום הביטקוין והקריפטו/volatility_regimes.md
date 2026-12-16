# Volatility forecasting, regime detection and tail risk for bitcoin, and profitable uses of volatility forecasts

Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`). It builds on `research_notes/מחקר תחרותי לפי המטרה/vol_targeted_core.md` (the failed test of vol targeting on the core) and does not repeat it. Sibling notes in this folder already cover volatility inputs from options (`derivatives_positioning.md` H3/H4), on-chain data (`books_crypto.md` H4), flows and stablecoins (`flows_macro_liquidity.md` H1-H3), options and VRP timing (`instruments_venues.md` H5-H7) and downside-semivolatility scaling of the core (`books_systematic.md` H3). They are cross-referenced here, not repeated.

**Scope and method (read first).**
- In this session the network blocked full-text fetches from arxiv.org, the University of Neuchâtel repository and lehigh.edu, so no paper PDF could be opened. The shared web-search budget was also used up for most of the session: about 12 of roughly 25 searches ran.
- So the new claims below come from search-engine summaries of abstracts and records. Each is marked "(search summary)", and none should be read as a verified number from a full text.
- Claims marked "(carried)" come from sibling notes in this repository, which got them the same way. The bot's own results are quoted from repository files, with the file named.
- Grades follow charter §6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence.

**Bottom line for the report writer.**
- Volatility is the one thing the bot can predict, but every way of turning it into *core exposure* has failed three times. There is a structural reason. BTC has an inverted asymmetry (rallies raise volatility), and its most volatile days are its best ones.
- The literature agrees that the profitable or protective uses are elsewhere:
  - tails and liquidation distance (if a short or leverage route is ever opened);
  - calibrated ranges and loss budgets (risk card and money rules);
  - gating the parts of the bot that are short volatility (the range buy, the harvest ladder, resting limit orders);
  - self-repair (vol-scaled anomaly detection);
  - relearning triggers (change-point detection on forecast errors);
  - selling implied volatility when it is rich, which needs an options venue and a bigger account (sibling note).
- None of these is shown to add return for a spot BTC account. Most are risk or reliability gains, which is what the evidence supports.

---

## 1. Best volatility forecasters for BTC, and their out-of-sample accuracy

### Takeaway
For daily and weekly BTC volatility, HAR models on intraday realized variance, in logs, are the standard and usually beat GARCH on daily returns, mostly at short horizons. The bot's own HAR is already strong out of sample (corr 0.86 with next-day log RV; vault hit rate 67% against a 53% base rate). The remaining gains are small and come from:
- better realized measures (5-minute rather than 1-minute RV on noisy early data);
- HARQ, semivariance, jump and calendar terms;
- regime-switching for tail quantiles (not the mean forecast);
- a few exogenous inputs, which sibling notes cover.

Evaluate with QLIKE. Rankings are sample- and loss-dependent, so any "upgrade" must win on the bot's data under a pre-set loss.

### Cited Findings
- **The HAR model.** Corsi's HAR-RV models realized volatility as a linear function of its daily, weekly and monthly averages. It is a simple approximation of long memory and the standard benchmark. [E as a method] — (carried) [Corsi 2009, Journal of Financial Econometrics 7(2)](https://doi.org/10.1093/jjfinec/nbp001)
- **HAR vs GARCH for BTC (Bergsli et al.).** A Research in International Business and Finance paper (2021/22) finds HAR models on realized variance forecast BTC volatility better than GARCH models on daily data. The gap is largest at short horizons, and EGARCH and APARCH are the best GARCH variants. [P: out-of-sample forecasting study, single paper, via summary] — (carried) [ScienceDirect: Forecasting volatility of Bitcoin](https://www.sciencedirect.com/science/article/pii/S0275531921001616)
- **ARCH vs HAR-RV.** An earlier comparison reports GARCH is less accurate than HAR for BTC realized volatility, and that log realized volatility should be preferred inside HAR-RV for BTC and E-mini S&P 500. [P] — (carried) [HSE mirror PDF](https://economics.hse.ru/mirror/pubs/share/827451601.pdf)
- **Non-peer-reviewed replications on Binance 5-minute data, 2018-2025.**
  - HAR-RV (288 intraday returns a day) beat GARCH and GJR-GARCH by about 25% in QLIKE (p < 0.001). GJR was indistinguishable from GARCH.
  - A second repository finds HARQ (HAR with realized quarticity, which down-weights noisy RV days) improves robustly on HAR-RV. Realized-GARCH had the lowest raw QLIKE, but its gap to HARQ was not significant.
  - [P, weak: replications] — (carried) [GitHub Ami1ra1/bitcoin-volatility-forecasting](https://github.com/Ami1ra1/bitcoin-volatility-forecasting); [GitHub tonykark1/btc-realized-volatility](https://github.com/tonykark1/btc-realized-volatility)
- **Conflicting horse races.** On early Deribit-era data, GARCH and EGARCH lead, and option-implied volatility "does not forecast future realized volatility well" or adds little. A 2025 study compares ML and volatility models. Rankings depend on sample and loss function. [P, conflicting] — (carried) [arXiv 2010.07402](https://arxiv.org/pdf/2010.07402); [Taylor and Francis 2025](https://www.tandfonline.com/doi/full/10.1080/1351847X.2025.2553053)
- **Hard-to-beat GARCH(1,1).** Hansen and Lunde found GARCH(1,1) hard to beat on daily data in equities and FX. [E outside crypto] — (carried) [Hansen & Lunde, "Does anything beat a GARCH(1,1)?"](https://typeset.io/pdf/a-forecast-comparison-of-volatility-models-does-anything-2omhzb6x2m.pdf)
- **Regime-switching GARCH (Ardia, Bluteau and Rüede, Finance Research Letters 29, 2019).** There is strong evidence of regime changes in BTC's GARCH volatility dynamics. Markov-switching GARCH beats single-regime GARCH in one-day-ahead Value-at-Risk forecasts, with Bayesian estimation and out-of-sample VaR backtests. [P: out-of-sample VaR, one asset, single paper] — (search summary) [SSRN 3180830](https://papers.ssrn.com/abstract=3180830); [IDEAS record](https://ideas.repec.org/a/eee/finlet/v29y2019icp266-271.html)
- **MSGARCH vs stochastic volatility.** A 2024 arXiv paper compares MSGARCH with stochastic-volatility models for BTC daily conditional variance. Its results were not visible in the search summary. [?] — [arXiv 2401.03393](https://arxiv.org/pdf/2401.03393)
- **Machine learning in transitions.** Local linear forests on 8 cryptocurrencies (2021-2024) beat HAR-RV and random forests out of sample, especially in transitions and high-volatility periods. [P] — (carried) [Erasmus repository](https://pure.eur.nl/en/publications/enhanced-cryptocurrency-volatility-forecasting-via-local-linear-f/)
- **Exogenous inputs that improve HAR for BTC (all [P], covered by sibling hypotheses):**
  - on-chain transaction counts, with lower MSPE at every horizon tested — (carried) [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167637721001000)
  - ATM implied volatility and the term slope, 1.5-3.8% lower hourly RMSE — (carried) [ScienceDirect FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
  - Deribit IV, which is less accurate than HAR/ARMA alone but "holds unique information" — (carried) [vLex abstract](https://law-journals-books.vlex.com/vid/forecasting-bitcoin-volatility-evidence-855595395)
  - tweet counts, which predict next-day RV and volume — (carried) [Reading CentAUR](https://centaur.reading.ac.uk/80420)
- **Intraday and weekly periodicity.** Crypto volatility and volume follow recurring calendar patterns (Journal of Financial Econometrics 2024), which supports weekday and weekend terms. [P/E] — (carried) [IDEAS](https://ideas.repec.org/a/oup/jfinec/v22y2024i1p224-251..html); [Quantpedia summary](https://quantpedia.com/periodicity-in-cryptocurrencies-recurrent-patterns-in-volatility-and-volume/)
- **5-minute RV is the realized measure to beat (Liu, Patton and Sheppard, Journal of Econometrics 187, 2015).** They tested almost 400 estimators on 31 assets over 11 years. It is "difficult to significantly beat 5-minute RV". Some more sophisticated measures win under benchmark-free tests, and for forecasting a low-frequency "truncated" RV outperforms most others. No crypto in the sample. [E outside crypto] — (search summary) [IDEAS WP 645](https://ideas.repec.org/p/oxf/wpaper/645.html); [EconPapers](https://econpapers.repec.org/RePEc:eee:econom:v:187:y:2015:i:1:p:293-311)
- **How to compare forecasts (Patton, Journal of Econometrics 160, 2011).**
  - With a noisy but unbiased volatility proxy, only "robust" losses rank forecasts correctly. MSE and QLIKE are in the robust class; non-robust losses can give "perverse rankings".
  - Patton and Sheppard's simulations find QLIKE has the greatest power. A 2021 paper adds that high-frequency proxies plus QLIKE substantially improve evaluation.
  - [E as method] — (search summary) [EconPapers](https://econpapers.repec.org/RePEc:eee:econom:v:160:y:2011:i:1:p:246-256); [NBER conference PDF](https://www.nber.org/~confer/2006/si2006/efww\patton.pdf); [arXiv 2109.02432](https://arxiv.org/pdf/2109.02432)
- **The bot's own forecaster.** HAR on log RV (1, 5, 22 days), refit every 90 rows.
  - Out-of-sample rows 2014-2026: corr(log forecast, log next-day RV) **0.862** vs 0.788 for trailing 20-day RV; log MSE 0.096 vs 0.153. [E, this bot] — [vol_targeted_core.md §1](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
  - Above-median classifier `mag_1d`: out of sample 67.9% vs a 54.1% base rate (2018-2025), and vault 67.1% vs 53.3% (t = 5.59, n = 362). The 7-day version failed its vault (t = 1.95). [E for 1 day; N/P for 7 days] — `BTC_Bot_Live/app/magnitude.py` (VAULT constant)
- **Noise in early 1-minute data.** In 2014-2017, 1-minute Bitstamp RV is inflated by microstructure noise: median annualized 1.35 vs 0.64 close-to-close in 2014. From 2018 on the two agree. [E, this bot's data] — [vol_targeted_core.md §1](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)

### Inferences
- The bot already runs the right family (log-HAR). The literature suggests a few upgrades, each expected to be worth a few percent of QLIKE:
  - (a) build RV from 5-minute (or 1-minute subsampled) returns rather than 1-minute returns, which fixes the 2014-2017 inflation;
  - (b) HARQ, so noisy days get less weight;
  - (c) semivariance and jump terms (SHAR / HAR-CJ);
  - (d) weekend and Monday terms (already a context source, `mag_1d_cal`);
  - (e) an equal-weight combination with GARCH(1,1) or EGARCH as an insurance arm.
- A better forecast is worth nothing for core exposure: the HAR vs trailing-RV control gave dSharpe 0.000. It is worth something only where accuracy feeds a decision that is sensitive to it: tail quantiles, band calibration, order distances, anomaly thresholds. So H1 should be judged by forecast metrics, and only adopted where a downstream use (H2, H3, H5, R4) needs it.
- Regime-switching models (MSGARCH, HMM) earn their keep for **tail quantiles** (Ardia et al.), not for the conditional-mean or the median-vol forecast. HAR's 22-day term already captures slow regime shifts in the level.
- The 4 GB PC handles all of these. HAR, HARQ and SHAR are OLS. GARCH runs in the Python `arch` package. MSGARCH is mature only in R, so treat it as an offline research arm.

### Gaps
- No full text was read. The Bergsli et al. loss tables, the Catania-Grassi score-driven results and Trucíos's robust-GARCH VaR results could not be retrieved: arxiv.org and university hosts are blocked, and the search budget ran out.
- No study was found that measures HAR-RV vs HARQ vs SHAR on Bitstamp specifically, or after 2024 (the spot-ETF era, where intraday patterns changed).
- A search summary mentioned a 292-cryptocurrency MSGARCH study ("better forecasts more than 60% of times"), but its source page could not be identified, so it is not used as evidence.

---

## 2. Regime detection (HMM, Markov switching, change-point, Bayesian online change point): does it help decisions after costs?

### Takeaway
Regime models reliably find **volatility** regimes and structural breaks in BTC, after the fact and with a lag. No peer-reviewed, out-of-sample, after-cost evidence was found that switching a BTC strategy on regime labels beats a simple trend rule. The bot's own test of a regime switch failed [N]. Three uses have support:
- regime probabilities as inputs to tail-risk models;
- change-point detection as a **trigger for relearning or re-validation**, not for trading;
- change-point *features* inside a trend model, which has support only outside crypto, in one paper.

### Cited Findings
- **Bayesian online change-point detection (Adams and MacKay 2007).**
  - It is an exact online algorithm that tracks the posterior over the "run length" (time since the last change) by message passing. The authors name finance as a use case.
  - The key design choice is the hazard rate, usually 1/(mean regime length). Practitioner implementations note it needs evidence to accumulate, so it lags by a few bars.
  - [E as method; ? for trading claims] — (search summary) [arXiv 0710.3742](https://arxiv.org/pdf/0710.3742); [TradingView BOCPD script](https://cn.tradingview.com/script/HxBDk9yC/)
- **No profitability test found.** A search for BOCPD applied to crypto trading found no published backtest showing profitable crypto trades.
  - Applications are descriptive: a Stein-variational online change-point model on BTC flags changes around December 2017 and after the peak — [arXiv 1901.07987](https://arxiv.org/pdf/1901.07987).
  - Thies and Molnár (Finance Research Letters 2018) use a Bayesian change-point model and find structural breaks in BTC's mean return and volatility — [EconPapers](https://econpapers.repec.org/RePEc:eee:finlet:v:27:y:2018:i:c:p:223-227).
  - A crypto-and-equities regime paper uses a Bayesian change-point algorithm for trading strategies, but its results were not visible — [arXiv 2112.15321](https://arxiv.org/pdf/2112.15321).
  - [P descriptive; ? for decisions] — (search summary)
- **Change-point features in a trend model (Wood, Roberts and Zohren, Oxford; Journal of Financial Data Science 2022).**
  - A Gaussian-process online change-point module (location and severity score) is added to an LSTM "Deep Momentum Network". It is tested on 50 liquid futures over 1990/1995-2020.
  - The module improves the Sharpe ratio by about one-third, and by about two-thirds in 2015-2020. The authors attribute much of the network's Sharpe to fast mean reversion at turning points ("Correction" and "Rebound" phases).
  - No crypto, no independent replication found, and it is a deep model.
  - [P: out-of-sample backtest by the authors] — (search summary) [arXiv 2105.13727](https://arxiv.org/pdf/2105.13727); [ORA Oxford record](https://ora.ox.ac.uk/objects/uuid:b3a07fa5-b249-4b0b-894d-7545252ca258)
- **Hidden Markov models for crypto (Koki, Leonardos and Piliouras, 2020).** A four-state non-homogeneous HMM had the best one-step-ahead forecasting performance among the competing models. Its states read as one bear, two bull and one calm. This is a forecast evaluation, not a trading rule after costs. [P] — (search summary) [arXiv 2011.03741](https://arxiv.org/pdf/2011.03741.pdf)
- **HMM and semi-Markov trading on BTC/USD (University of Malta study).** On daily data 2016-2019, a four-state hidden semi-Markov model was "most profitable" and beat buy-and-hold. Whether costs were modelled was not visible, and the window is short and in-sample-heavy. [P, weak] — (search summary) [University of Malta OAR PDF](https://www.um.edu.mt/library/oar/bitstream/123456789/98539/1/Analysis%20and%20comparison%20of%20Bitcoin%20and%20S%20and%20P%20500%20market%20features%20using%20HMMs%20and%20HSMMs.pdf)
- **A March 2026 preprint** on Markov and HMM regime detection for BTC mentions regime trading and adaptive allocation. Its out-of-sample and cost results were not visible. [?] — [Preprints.org 202603.0831](https://www.preprints.org/manuscript/202603.0831/v1/download)
- **The bot's own evidence: regime switching failed [N].**
  - A regime detector that chooses mechanism and weight failed. So did three volatility tests, funding/premium, a grid gated by ADX or MA, and the ER30/SMA200 combination (−36 CAGR points in sample).
  - The detector carries no direction: in sample BTC rose 17 bp a day on TREND_DOWN days and 12 bp on sideways days.
  - The only regime model with evidence is V7's own 0/25/50/75/100% target.
  - — [report: מחקר תחרותי לפי המטרה, row 1ד](../../reports/מחקר%20תחרותי%20לפי%20המטרה.md)
- **What the bot already has.** `app/regime.py` is a warning-only "is the market like the one the methods learned on" detector. It flags when two of four 30-day measures sit beyond 2.5 robust z-scores of the prior two years, and it moves no money. — `BTC_Bot_Live/app/regime.py`

### Inferences
- In BTC, regime models mostly rediscover the volatility level, which HAR already forecasts better and continuously. Direction regimes are what the bot needs for profit, and the bot and the literature both find no usable information in them.
- Regime detection can still help in three places:
  - (1) **Tails.** Mixture or switching models fatten the predicted tail in stress states, which is what Ardia et al. found for VaR. This goes into H3 as an arm.
  - (2) **Learning hygiene.** BOCPD on a forecaster's *errors* (not on prices) is a principled, cheap concept-drift alarm. It answers "has the model stopped working?", which is the bot's self-repair and continuous-learning need. Use it to trigger re-validation or a shorter refit window (H8, R7), never to move money directly.
  - (3) **Labels for attribution** (already planned for V0.15). Regime-conditional P&L tells the owner where each sleeve makes and loses money.
- The Wood-Roberts-Zohren result is the strongest pro-change-point evidence, but it is a deep model on 50 futures. The cheap, transferable part, a turning-point (slow-vs-fast disagreement) feature, overlaps the "Breaking bad trends" idea in the trend-momentum notes. It should be tested there, not here, to avoid double-counting trials.

### Gaps
- No out-of-sample, after-cost test of HMM or BOCPD trading rules on BTC was found. The search found none, and the full texts of the candidates could not be opened.
- Nystrup et al.'s regime-based asset allocation (equities and bonds) and the Two Sigma regime-modelling note were not retrieved: no search budget.

---

## 3. Uses of volatility and magnitude forecasts: sleeve sizing, stop and target distances, execution timing, option-like payoffs, drawdown warnings, deposit timing

### Takeaway
The robust, supported uses of a vol forecast are **risk-side and calibration-side**:
- scale distances and loss budgets to σ̂;
- turn quantile bands into calibrated ones with adaptive conformal inference;
- size anything that is *short volatility* (dip-buying bids, ladders, resting orders, a short leg) to σ̂, or pause it in stress;
- use σ̂ as a standardizer for anomaly detection and for statistical tests.

The profit-side use with the best evidence, selling rich implied volatility, needs an options venue and an account of about 1,000 USD (sibling note). For an 85 USD spot account, the 13 USD minimum order (about 15% of equity) means only coarse, on/off uses can be executed. Continuous vol scaling becomes possible near 1,000 USD.

### Cited Findings
- **What the bot already does with σ̂.**
  - `magnitude.py` forecasts size only, as context for the brain, the stamp and the risk card; "nothing here places, sizes or cancels an order" — `BTC_Bot_Live/app/magnitude.py`.
  - `dvolband.py` shows 7-day price ranges scaled by Deribit DVOL. In its pre-registered test (C11, 2022-2026) the 7-day band had coverage 78.8%/78.9% in the two halves (target 80%) and a 5.2-5.5% better interval score. The 30-day band passed only weakly, with 2026 coverage just 67-70%. It is display only. — `BTC_Bot_Live/app/dvolband.py`
  - [E, this bot]
- **Core exposure: failed [N].**
  - Vol targeting of the core failed three times. The study registered 14 rules (dSharpe −0.016, p = 0.63) plus a control: the better forecast was worth dSharpe 0.000 over trailing RV.
  - The drawdown brake cost −14.5 CAGR points. Price stops on the core also failed.
  - The range buy on idle cash (not the core) bought into the March 2020 crash. Dropping it (v7z) gave a walk-forward MaxDD of −49.0% vs −65.5% and Sharpe +0.14, not significant after counting, and it is in shadow.
  - — [vol_targeted_core.md §2-§4, §6](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
- **Calibrated intervals under drift (adaptive conformal inference, Gibbs and Candès, NeurIPS 2021).** A one-line online update of the miscoverage level reaches the target coverage frequency over long intervals with no distributional assumptions. The 2022 follow-up tunes the step size online, adapts to the size and type of shift, and includes a stock-market-volatility experiment. [E as method, outside crypto] — (search summary) [arXiv 2106.00170](https://arxiv.org/abs/2106.00170v3); [NeurIPS 2021](https://proceedings.neurips.cc/paper/2021/hash/0d441de75945e5acbc865406fc9a2559-Abstract.html); [arXiv 2208.08401](https://arxiv.org/abs/2208.08401)
- **Vol targeting and extreme returns.** Vol targeting does not raise Sharpe outside equities and credit, but it "reduces the likelihood of extreme returns in all asset classes" (60+ assets since 1926). This is the property that matters for anything leveraged or short. [E] — (carried) [Harvey et al. 2018, Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- **Inverted asymmetry.** BTC's positive shocks raise volatility more than negative ones (Baur and Dimpfl 2018, 20 largest coins), so short-volatility and short-BTC positions face rising volatility exactly when they lose. [P/E: several studies, see §5] — (search summary) [IDEAS](https://ideas.repec.org/a/eee/ecolet/v173y2018icp148-151.html)
- **The variance risk premium.** BTC's VRP is larger than the S&P 500's and larger in *low*-volatility states. Implied volatility exceeded later 30-day realized volatility on about 74% of days in 2022-2026. Selling volatility when implied is rich relative to the HAR forecast is the one "profit from vol forecast" idea with academic support. It needs options and forward IV data, and is covered as instruments_venues-H7. [P] — (carried) [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2); [Athenum blog](https://www.athenum.xyz/blog/realized-vs-implied-volatility/)
- **Practitioner sizing and stops in ATR or "N" units** (Turtle 2N stop, Clenow 4-ATR stops, Tharp's R) are canon practice, not out-of-sample evidence for BTC. Price stops on the core already failed here. [?] for the core — (carried) [MQL5 Turtle rules](https://www.mql5.com/en/articles/23448); [r-bloggers ATR sizing](https://www.r-bloggers.com/2014/06/trend-vigor-part-iii-atr-position-sizing-annualized-sharpe-above-1-4-and-why-leverage-is-pointless/)
- **The core earns most in volatile states.** In the walk-forward window 2018-2025, the most volatile fifth of days (by relative HAR forecast) gave V7ns a Sharpe of **1.90** and BTC 1.67. The calmest fifth gave 0.92 and 0.25. [E descriptive, in-sample, this bot] — [vol_targeted_core.md §2.5](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
- **V7's worst drawdown started in a calm market.** It fell 65.5% from 2019-06 to 2020-03-12, and the vol forecast rose only after the crash began. [E, this bot] — [vol_targeted_core.md §2.5](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
- **Minimum-order arithmetic.** The minimum order is 0.00026 BTC, about 13-25 USD (charter §4). V7's 25-point target steps can be executed at about 100 USD, but a continuous vol-scaled target cannot: most of its 100-200 daily adjustments a year are below 13% of equity. [E, this bot] — [vol_targeted_core.md §2.6](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
- **Option sizes.** Linear BTC options at 0.01 BTC minimum (Deribit since 2025-08-19, Bybit) are about 474 USD of notional, so options do not fit 85 USD and fit 250 USD only crudely. [P] — (carried) [instruments_venues.md §2](instruments_venues.md)

### Inferences
Fit by use, for this bot:
- **Core exposure:** closed. Do not re-test total-vol scaling. The one materially different core variant is downside-semivolatility scaling, books_systematic-H3. It has a coherent rationale (§5), but it is still close to a failed family, so its prior is low.
- **Short-volatility components** (the range buy on idle cash, the harvest ladder, resting maker orders): this is where σ̂ is most likely to help, because these components lose in jumps and crashes. The bot's own record shows the range buy, not the core, bought into March 2020.
  - Distances proportional to σ̂ and a stress pause are a materially different use from "regime switches the mechanism". They keep the mechanism and change only its distance and on/off in tail states. This is H5.
  - The grid family already failed (0/72 ladders), so a vol-scaled ladder gets a low prior and must be counted inside that family's trials.
- **A short or hedge leg (only if the owner opens that route):** vol-scaled or squeeze-gated sizing is the most promising new use. Under the inverted asymmetry, short losses cluster in high-volatility rallies, and vol targeting reliably trims extreme returns (Harvey et al.). This is H4.
- **Stops and targets:** keep them out of the core. In sleeves, express distances in σ̂ units so a rule means the same thing in calm and wild markets. That is a definition, not an edge.
- **Execution timing:** at 0% fees and about 15 core trades a year, even 5 bp saved per trade is under 0.1% a year. Not worth building beyond the existing maker-first logic (R9).
- **Option-like payoffs in spot:** a trend core is already long volatility (it makes its money in volatile rallies). σ̂ adds no convexity in spot.
- **Drawdown warnings:** σ̂ does not warn of crashes that start from calm (March 2020). A low-prior test of "compression → fat-tail risk" is H6. If it passes, it is a warning card only.
- **Deposit timing:** σ̂ cannot raise the expected return of a deposit, because direction is not predictable. Tranching a deposit over a few days when σ̂ is high can only narrow outcome dispersion, at a small cost in expected drift. H10 measures this so the owner can decide; it is not a profit idea.
- **Calibration and honesty:** ACI on the bot's bands directly targets the 2026 coverage miss (30-day DVOL band at 67-70% vs 80%). This is a cheap, testable reliability gain (H2).

### Gaps
- No study was found that tests vol-scaled limit-order offsets, or a vol-gated dip-buying sleeve, for BTC after costs.
- No evidence was found on deposit timing (lump sum vs averaging) for BTC specifically. A general-market source (Vanguard's lump-sum study) could not be retrieved: no search budget.
- Kaminski and Lo ("When do stop-loss rules stop losses?") and Fung and Hsieh (trend following as a lookback straddle) were not retrieved: no search budget. The inferences above about trend being long volatility rest on the bot's own quintile table, not on those papers.

---

## 4. Tail-risk forecasting for BTC (EVT, CVaR, jump models)

### Takeaway
BTC's daily tails are much fatter than Gaussian. One Bayesian EVT study puts the daily 99% VaR near −13.6% and the ES near −22.1%. The standard and best-supported method is **conditional EVT**: filter returns by a volatility model (GARCH or, for this bot, HAR), then fit a Generalized Pareto tail to the standardized residuals (McNeil-Frey). Regime-switching GARCH improves BTC VaR. Crash dependence across coins is near-complete, so diversifying into other coins does little in a crash. For this bot, the use is a **loss budget and liquidation buffer**, not a return source.

### Cited Findings
- **Conditional EVT (McNeil and Frey, Journal of Empirical Finance 7, 2000).** Pseudo-maximum-likelihood GARCH estimates current volatility, then EVT models the tail of the GARCH innovations to give conditional VaR and expected shortfall. Backtests in the paper and later work show it beats unconditional EVT. [E as method, outside crypto] — (search summary) [IDEAS](https://ideas.repec.org/a/eee/empfin/v7y2000i3-4p271-300.html); [WU Vienna working-paper PDF](https://www.wu.ac.at/fileadmin/wu/d/i/statmath/Publications/Publications_Frey/Journal_Papers/evt-garch.pdf)
- **Bayesian EVT for BTC.** A GPD tail fitted in a Bayesian framework gives a posterior predictive daily 99% VaR of about **−13.6%** and an ES of about **−22.1%**, which the authors use to argue that VaR alone is inadequate. [P: preprint, sample-dependent] — (search summary) [Preprints.org 202509.2093](https://www.preprints.org/manuscript/202509.2093)
- **Other EVT and tail studies** confirm BTC's heavier tails against fiat (BTC/USD has a higher extreme-value index than ZAR/USD), and combine GARCH, EVT and copulas for BTC VaR/ES and spillovers. They also estimate expectile- and marginal-expected-shortfall-based tail and systemic risk for cryptocurrencies. [P] — (search summary) [Rhodes University repository](https://researchrepository.ru.ac.za/bitstreams/06fe9de6-e4d8-47fb-9eb2-6294acb179b5/download); [arXiv 2407.15766](https://arxiv.org/html/2407.15766v1); [arXiv 2311.17239](https://arxiv.org/pdf/2311.17239); [University of Twente record](https://research.utwente.nl/en/publications/tail-risk-of-bitcoin-and-major-cryptocurrencies-a-distributional-/)
- **Regime-switching GARCH for VaR.** MSGARCH beats single-regime GARCH for one-day BTC VaR. [P] — (search summary) [IDEAS](https://ideas.repec.org/a/eee/finlet/v29y2019icp266-271.html)
- **Crash dependence across coins.** Across 13 large coins, the lower tail forms a near-complete, stable dependence graph, while upper-tail dependence thins over time. Standard models underestimate market-wide crash probability by about eight-fold. [P, single preprint] — (carried) [RePEc/arXiv 2606.16840](https://ideas.repec.org/p/arx/papers/2606.16840.html)
- **High-frequency jumps (Scaillet, Treccani and Trevisan, Journal of Financial Econometrics; Mt. Gox tick data, 2011-06 to 2013-11).**
  - Lee-Mykland jump tests find far more jumps than in large-cap equities and indices.
  - Inter-jump durations are not independent (the runs test rejects), so jumps cluster.
  - Jumps raise market activity and *illiquidity* in the short term and cause a persistent price change.
  - [P: one early venue, in-sample] — (search summary) [arXiv 1704.08175](https://arxiv.org/pdf/1704.08175); [UNIGE archive](https://archive-ouverte.unige.ch/unige:93900)
- **Jumps in digital assets (arXiv 2110.09429).** BTC and ETH jump on 66% and 58% of observed trading days. Of 1,046 jumps detected across assets, **68% were negative**, and jumps cluster around periods of high investor attention. [P] — (search summary) [arXiv 2110.09429](https://arxiv.org/pdf/2110.09429)
- **Jump sign conflict.** An options-premia paper says, citing other work, that most BTC jumps are *positive*. That conflicts with the 68% negative intraday share above. The likely reason is the definition: daily or option-implied jumps vs intraday tests on several coins. It is unresolved; fit and report both tails. Cross-sectionally, higher realized variance predicts lower next-week crypto returns, driven by the positive-jump and jump-robust components (Lee and Wang, JFQA). [P, conflicting] — (carried) [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2); [Cambridge JFQA PDF](https://cambridge.org/core/services/aop-cambridge-core/content/view/9995E58095453CB44A3BC3C9C111969F/S002210902400022Xa.pdf/variance-decomposition-and-cryptocurrency-return-prediction.pdf)
- **Carry and crashes.** High crypto carry predicts crashes (Schmeling, Schrimpf and Todorov), the only peer-reviewed crash predictor among derivatives signals. It is covered as derivatives_positioning-H1. [P] — (carried) [BIS WP 1087](https://bis.org/publ/work1087.htm)
- **Charter benchmark for risk:** MaxDD and CVaR at a CAGR of at least V7ns minus 1 point (charter §6). — [00_charter.md](00_charter.md)

### Inferences
- **HAR-EVT for this bot.** Divide daily (and 5-day) returns by the HAR σ̂ the bot already has, fit a GPD to the lower 5-10% of standardized residuals on an expanding window, and read conditional VaR/ES.
  - This costs nothing computationally (scipy `genpareto`) and gives a σ̂-aware worst-day loss in USD for the risk card.
  - It also gives the V0.11 money-rule bot a hard budget, for example "no sleeve may hold a position whose 1-day 99% ES exceeds its loss budget".
  - Testing coverage and independence (Kupiec and Christoffersen) and ES (Acerbi-Szekely) is standard. This is H3.
- **The upper tail matters as much as the lower.** For anything short (a short leg, sold options, a ladder that sells into rallies), the *upper* tail is the risk. Whether BTC's jumps are mostly positive or mostly negative depends on the definition (see the conflict above), so fit and report both tails.
- **Jumps cluster and bring illiquidity** (Scaillet et al.). That is the case for pulling resting limit orders right after a detected jump (R4): fills in that window come at the worst adverse selection. It is not a case for trading the jump.
- **Diversification fails in crashes.** Lower-tail dependence across coins is near-complete, so "add more coins" does not reduce crash risk (relevant to the multi-asset notes). Only cash or a short/hedge instrument does.
- **Liquidation buffers.** If a margin or perp route is ever opened, set the liquidation distance from the conditional EVT quantile of the holding-period move, not from σ̂ × a Gaussian multiple. Gaussian multiples understate the tail (§4 findings; see the gap note on the size).

### Gaps
- A search summary attributed to "Osterrieder et al." the claim that a Gaussian model understates BTC's 99% daily VaR by about a fifth. The listed date was odd (August 2026) and the source page could not be identified, so the number is not used.
- Only the abstract-level results of Scaillet et al. were seen. Whether its findings hold on post-2018 venues (Bitstamp, Binance) is untested; the local minute data can check it. Bouri et al.'s jump/crash papers were not retrieved: no search budget.
- No study was found on EVT-based liquidation-distance rules for crypto margin accounts.

---

## 5. Why vol targeting fails in BTC (no leverage effect, best days are volatile), and what works instead

### Takeaway
Vol targeting raises Sharpe only where volatility rises when prices fall (the leverage effect), which is equities and credit (Harvey et al.). Even there, real-time versions often fail out of sample (Cederburg et al.). BTC has the opposite asymmetry: positive shocks raise volatility more (Baur-Dimpfl). The bot's data show corr(return, next-day ΔlogRV) ≈ +0.02, with the best Sharpe in the most volatile fifth of days. So scaling by 1/σ̂ removes exposure from the core's best states.

What works instead, in order of evidence:
- (1) the trend filter itself, which is already the core;
- (2) using σ̂ for the *short-volatility* parts and any *short* leg, where the asymmetry works for you;
- (3) σ̂ for tails, calibration, budgets and self-repair;
- (4) downside-only scaling, which has some evidence in equities (P) and none tested in BTC (books_systematic-H3);
- (5) conditional multi-factor versions, which need several return streams (not available at this size).

### Cited Findings
- **Asymmetry is inverted in crypto.**
  - Across the 20 largest cryptocurrencies, positive shocks increase volatility more than negative shocks, the opposite of equities. The authors link it to "fear of missing out" of uninformed investors and to pump-and-dump schemes, not to leverage. [P/E: published, replicated in parts] — (search summary) [Baur and Dimpfl, Economics Letters 173 (2018), IDEAS](https://ideas.repec.org/a/eee/ecolet/v173y2018icp148-151.html)
  - A later study of six cryptocurrencies finds an "inverse" asymmetric volatility effect at larger scales for minor coins. A separate paper documents *time-varying* asymmetry and multifractality in BTC. [P] — (search summary) [Kyoto University repository (RIBAF 2022)](https://repository.kulib.kyoto-u.ac.jp/dspace/bitstream/2433/277453/1/j.ribaf.2022.101754.pdf); [arXiv 2102.07425](https://arxiv.org/pdf/2102.07425)
- **The bot's data.** corr(today's return, tomorrow's change in log RV) = **+0.02** (2014-2025) and +0.016 (2018+). In equities it is strongly negative. With raw (not relative) quintiles, V7ns's Sharpe is U-shaped in volatility (1.45, 1.07, 0.91, 1.09, 1.22). So scaling by 1/vol takes risk off in both the worst and the best states and nets to zero. [E descriptive, this bot] — [vol_targeted_core.md §2.5](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)
- **Mechanism (Harvey et al. 2018).** Vol targeting raises Sharpe only for risk assets (equities, credit) through the leverage effect, and is negligible for bonds, FX and commodities. It reduces extreme returns everywhere. [E] — (carried) [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- **Real-time failure (Cederburg, O'Doherty, Wang and Yan, JFE 2020).** Across 103 equity strategies, real-time vol-managed versions "generally earn lower certainty equivalent returns and Sharpe ratios" than the unscaled originals. The authors blame structural instability and estimation error. [E] — (carried) [Lehigh PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf); [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117)
- **Counterpoints that do not transfer to a single asset.**
  - A conditional *multifactor* vol-managed portfolio beats its unconditional version out of sample and net of costs (DeMiguel, Martín-Utrera and Uppal, J. Finance 2024). [E for equity factors; not single-asset] — (carried) [LBS PDF](https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf)
  - Downside-volatility management performs better than total-volatility management in equities (Wang and Yan). [P] — (carried) [Lehigh Downside PDF](https://www.lehigh.edu/~xuy219/research/Downside.pdf)
- **Crypto momentum.** Most risk-managed versions of crypto momentum raise the average weekly payoff, but do *not* significantly change tail risk. The sample is weekly 2016-2023, and raw momentum is insignificant overall. [P] — (carried) [Grobys et al., FMPM 2025, Springer](https://link.springer.com/article/10.1007/s11408-025-00474-9)
- **Practitioner crypto vol-management claims are mostly cross-asset.**
  - A practitioner post reports that vol-managed *multi-coin* portfolios had about three times the Sharpe and a third of the drawdowns of equal-weight portfolios, with similar average returns. The author warns that the sample is small in both assets and history. [P, weak: blog, in-sample] — (search summary) [Medium/Coinmonks](https://medium.com/coinmonks/whats-vol-got-to-do-with-it-886b57c2d762)
  - Advisor Perspectives frames BTC vol targeting as sizing toward an equity-like volatility: at 70% BTC volatility, matching 17% means holding about 24% of a full position. [?, guidance not a test] — (search summary) [Advisor Perspectives 2022](https://www.advisorperspectives.com/articles/2022/07/15/bitcoin-is-nothing-either-good-or-bad-but-sizing-makes-it-so)
  - Read: most of the reported gain is *cross-sectional* risk balancing between coins with very different volatility (a risk-parity effect), not single-asset time-series timing. It does not contradict the bot's [N].
- **No crypto-specific test found.** No peer-reviewed, out-of-sample, after-cost study of single-asset BTC vol targeting was found, in this session or the earlier one. [gap noted] — [vol_targeted_core.md §7](../מחקר%20תחרותי%20לפי%20המטרה/vol_targeted_core.md)

### Inferences
- **The failure is structural, not a tuning problem.** Three independent tests failed, the sign of the asymmetry is wrong, and the core's Sharpe peaks in high-vol states. Any further *total*-vol scaling of the core should be refused by the research hygiene rules (R1).
- **The asymmetry is an asset where you are short.** For a short leg, sold volatility, or a ladder that sells into rallies, rising volatility comes with losses. Scaling those to σ̂, or pausing them in the top σ̂ decile, works *with* the asymmetry (H4, H5).
- **Downside semivolatility** isolates the part of volatility that goes with losses. It is the only core-level variant consistent with the asymmetry. It is already registered as books_systematic-H3. This note adds Baur-Dimpfl as the reason it differs from the failed family. The prior stays low: V7's trend basket already cuts exposure in falls, so downside scaling may double-count.
- **Positive-jump variance and next-week returns.** If positive-jump variance predicts lower next-week returns in the BTC time series, as Lee-Wang find in the cross-section, it would be a direction source. Direction sources all failed here, and this family was never tested, so it gets one low-prior, strictly corrected test (H7) and then closes either way.

### Gaps
- Bouri et al. 2017 ("inverted asymmetric reaction" around the 2013 crash) and later GARCH-in-mean work on BTC were not retrieved: no search budget.
- No evidence was found on whether the inverted asymmetry weakened after spot ETFs (2024+), which would matter for H4 and books_systematic-H3. Testing the sign by year on local data is part of H4's diagnostics.

---

## Candidate hypotheses

All tests are pre-registered in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run. Every variant is counted (Holm over the family, deflated Sharpe where Sharpe is the metric). Historical windows are screening only (walk-forward 2018-2025; the held-out year is in-sample). Proof comes from forward shadow with fixed evaluation dates. RV is computed from Bitstamp 5-minute returns (1-minute only from 2018 on, as a robustness arm), as of the close of day T−1.

| id | idea | source(s) | evidence grade | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| volatility_regimes-H1 | **Forecaster upgrade horse race.** Arms: (a) current log-HAR on 1-min RV (benchmark), (b) log-HAR on 5-min RV, (c) HARQ, (d) SHAR (positive and negative semivariance), (e) HAR-CJ (bipower jump split), (f) HAR + weekend/Monday terms, (g) GARCH(1,1) and EGARCH on daily returns, (h) equal-weight combination of b-f. One pre-set spec per arm, no tuning. | Corsi 2009; Bergsli et al.; HSE (log RV); GitHub HARQ/Realized-GARCH replications; Liu-Patton-Sheppard (5-min RV); Patton 2011 (QLIKE); JFEC 2024 periodicity | P (E for HAR itself) | none | yes | Data: Bitstamp minutes 2016-2026 (Binance BTCUSDT as a second venue). Metric: QLIKE and MSE vs next-day and next-7-day 5-min RV, expanding refit every 90 days; Diebold-Mariano vs (a) and a 90% Model Confidence Set; secondary: `mag_1d` hit rate vs base rate. Benchmark: arm (a). Pass: an arm is in the MCS while (a) is not, its QLIKE is ≥ 3% better in both halves of 2018-2025 and in 2026, and it is adopted only as an input to H2, H3, H5 or R4 (not to core exposure). |
| volatility_regimes-H2 | **Adaptive conformal calibration of the bot's ranges.** ACI wraps the 1-, 7- and 30-day quantile bands (allhz-style: past moves / σ̂ at their start × today's σ̂; HAR σ̂ here, DVOL forward). | Gibbs-Candès 2021; arXiv 2208.08401; dvolband.py C11 result (2026 30-day coverage 67-70%) | E (method, outside crypto) / P for BTC | none (DVOL version: forward-data) | yes (RV version) | Data: Bitstamp daily 2016-2026 with HAR σ̂ (from H1's benchmark arm). Metric: coverage of the 80% band per calendar year, Winkler/interval score. Benchmark: the same band without ACI (fixed 10/90 quantiles). Pass: \|coverage − 80%\| ≤ 3 points in every year 2019-2026 for 7 days (≤ 5 for 30 days), and interval score no more than 2% worse than the benchmark overall. Display and budgets only. |
| volatility_regimes-H3 | **HAR-EVT conditional tail model** for 1-day and 5-day VaR/ES of both tails: standardized residuals r/σ̂_HAR, GPD on the worst 7.5% (expanding window). Arms: Gaussian×σ̂, Student-t×σ̂, historical 2-year simulation, HAR-EVT, HAR-EVT with a 2-state HMM stress probability. | McNeil-Frey 2000; Bayesian EVT BTC (99% VaR ≈ −13.6%, ES ≈ −22.1%); Ardia et al. (MSGARCH VaR); Mallela-Leonelli (crash dependence) | E (method) / P for BTC | none | yes | Data: Bitstamp daily 2014-2026 (5-min RV σ̂). Metric: Kupiec and Christoffersen tests at 99% and 97.5% for both tails; Acerbi-Szekely ES test; quantile (tick) loss. Benchmark: Gaussian×σ̂ and historical simulation. Pass: correct coverage and independence (p > 0.05) in both halves of 2018-2025, and lower tick loss than both benchmarks in both halves. Use: risk card, sleeve loss budgets (R5), liquidation buffers. No trading signal. |
| volatility_regimes-H4 | **Vol-scaled, squeeze-gated short leg** (only relevant if the owner opens a short/hedge route): V7's short sized × min(1, σ*/σ̂_HAR), with σ* = the expanding median of σ̂; and a variant that skips new shorts when σ̂ is in its top decile (inverted asymmetry: rallies come with volatility spikes). | Baur-Dimpfl 2018; Harvey et al. 2018 (vol targeting trims extreme returns); bot data corr +0.02; earlier short-leg study (1x short keeps 34-46% of the gap) | P | instrument (CEX.IO Margin 1x short, or perps elsewhere); deposits (perps at ~200 USD per sibling note) | yes (historical) | Data: frozen V7 with short, Binance funding, Bitstamp minutes. Metric: share of the V7−V7ns gap kept, worst 3-day and worst 30-day loss of the short leg, Calmar of V7ns+short. Benchmark: unscaled 1x short (prior study), V7ns. Pass (WF 2018-2025, 0% and 0.10%): worst 3-day short-leg loss ≥ 30% smaller while keeping ≥ 90% of the unscaled short's gain; same sign in the 2026 year. Diagnostic: the sign of corr(r, ΔlogRV) by year, 2018-2026. |
| volatility_regimes-H5 | **Vol-aware range buy** (the idle-cash dip bid that bought into March 2020): (a) bid offset = k·σ̂ below the reference (k fixed a priori from V7's current median offset / median σ̂); (b) (a) plus a stress pause when yesterday's \|r\| > 3σ̂ or σ̂ is in its top decile while V7's target is 0. Two variants only. | vol_targeted_core.md §4 (range buy adds risk; v7z/v7q); Harvey et al.; inverted asymmetry; practitioner ATR distances | P (low prior; overlaps the failed grid family) | none | yes | Data: Bitstamp minutes, frozen engine at 0% + 2 bp and 0.10%. Metric: dSharpe, dMaxDD, dCAGR, paired stationary bootstrap. Benchmark: v7z (no range buy), v7q (quarter size) and V7ns. Pass: beats v7z on Sharpe at Holm-adjusted p < 0.05 with MaxDD no worse than v7z + 2 points in WF 2018-2025, at both costs. Otherwise keep v7z/v7q as the shadow decision. |
| volatility_regimes-H6 | **Calm compression and vol-of-vol as a fat-tail warning:** (a) σ̂ in the bottom decile of its trailing 2 years for ≥ 20 days; (b) the 60-day std of log σ̂ in its top decile. Does either raise P(30-day max drawdown ≥ 20%) beyond a HAR-level-only model? | Bot: V7's −65.5% began from calm; Almeida et al. (VRP larger in low-vol states); Wood et al. (turning points) | ? / P | none | yes | Data: Bitstamp daily 2014-2026. Metric: Brier skill score and AUC for the drawdown event (also for the mirror +20% run-up event, to check it is a tail and not a direction signal); block bootstrap. Benchmark: base rate and a logistic model on log σ̂ alone. Pass: BSS > 0 with a 95% interval above 0 in both halves of 2014-2025, and lift on drawdowns larger than on run-ups. Use: warning card only. |
| volatility_regimes-H7 | **Signed jump variation and next-week return** (a direction test, low prior): last week's positive-jump variance (RS+ − RS− above a jump threshold) predicts a lower next-week BTC return, as in the cross-section. | Lee and Wang (JFQA, cross-section); Baur-Dimpfl (FOMO spikes) | P (cross-section only) | none | yes | Data: Bitstamp 5-min 2016-2026, non-overlapping weeks. Metric: sign hit rate vs base rate, and the t-stat of the slope (HAC). Benchmark: base rate (share of up weeks), and V7ns's own week sign. Pass: t ≥ the board's bar for the number of sources (Holm), in both halves and forward. If it fails, close realized-moment direction sources. If it passes, use it only as a size input for the next forward card, never as a side. |
| volatility_regimes-H8 | **Change-point-triggered relearning:** BOCPD (Adams-MacKay, constant hazard 1/250, Gaussian on log QLIKE errors) on the HAR's forecast errors; on a detected change, refit on the last 365 days instead of expanding, for 180 days. | Adams-MacKay 2007; Thies-Molnár 2018 (breaks in BTC volatility); Erasmus LLF (gains in transitions) | P | none | yes | Data: Bitstamp 2016-2026. Metric: QLIKE of next-day RV. Benchmark: H1 benchmark arm (expanding, 90-day refit) and a fixed 365-day rolling window. Pass: QLIKE ≥ 2% better than both in both halves of 2018-2025, with the number of alarms ≤ 4 a year. If it passes, the same alarm becomes the re-validation trigger (R7). |
| volatility_regimes-H9 | **σ̂-standardized paired evaluation of shadow strategies:** compare forward shadow strategies on daily P&L differences divided by σ̂ (a weighted-least-squares estimator) instead of raw differences, to shorten time-to-verdict without raising false positives. | Inference from GLS efficiency under heteroskedasticity; the charter's "11-46 years to prove" problem | ? | none | yes | Data: historical daily returns of V7ns, v7z, v7q, the V8 rule and B&H, 2018-2025. Metric: (1) the width of the bootstrap CI of the mean difference (raw vs σ̂-standardized); (2) the false-positive rate on placebo pairs (a strategy vs itself with a random 1-day shift, and random sign-flip pairs). Benchmark: raw paired difference. Pass: ≥ 20% narrower CI with the placebo false-positive rate ≤ the nominal 5%. Process change only. |
| volatility_regimes-H10 | **Deposit tranching by σ̂** (owner decision support): when a deposit arrives and σ̂ is in its top tercile, split it into 4 daily tranches into V7ns's target; otherwise invest it at once. | Inference; no BTC study found | ? | deposits | yes | Data: Bitstamp daily 2014-2025, V7ns daily targets; simulated 100 USD deposits on every day. Metric: mean and 5th percentile of the deposit's value after 90 and 365 days. Benchmark: lump sum on arrival, and always-4-tranches. Pass (to recommend): 5th percentile improves by ≥ 2 points with mean loss ≤ 0.5 points; otherwise tell the owner timing does not matter. |

---

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| volatility_regimes-R1 | **Close the total-vol core family.** No further test may scale core exposure by total σ̂ (3 failures, structural reason). The research-hygiene bot should reject such a PREREG unless it states a materially different mechanism (for example downside-only, books_systematic-H3). | research hygiene / rule enforcement (V0.11) | vol_targeted_core.md; Harvey et al. 2018; Cederburg et al. 2020; Baur-Dimpfl 2018 |
| volatility_regimes-R2 | **One standard for every volatility or quantile forecast in the bot:** QLIKE plus MSE on a 5-min RV proxy, Diebold-Mariano / MCS against the incumbent, Mincer-Zarnowitz bias check, and calibration (coverage, PIT) for intervals. Enforce it as an automatic "forecast gate" before any forecast gets display weight. | learning / forecast science / rule enforcement | Patton 2011; Liu-Patton-Sheppard 2015; arXiv 2109.02432 |
| volatility_regimes-R3 | **Fix the RV input:** build daily RV from 5-minute returns (or the average of 5 offset-subsampled 1-minute grids), and mark Bitstamp 2014-2017 1-minute RV as noise-inflated in every study that uses it. | data quality | vol_targeted_core.md §1; Liu-Patton-Sheppard 2015 |
| volatility_regimes-R4 | **Volatility-surprise sentinel (self-repair).** z = \|r_5min\| / σ̂_5min (intraday σ̂ from HAR scaled by the intraday periodicity). If z exceeds a preset threshold on CEX.IO but not on Bitstamp or Binance, treat it as a data or venue fault: freeze new orders, re-pull, alert. If it fires on two venues, it is a real jump: pull the sleeves' resting limit orders for a preset cool-off, and leave the core alone. | self-repair / execution safety | Scaillet et al. (jumps cluster and raise illiquidity); arXiv 2110.09429 (BTC jumps on 66% of days, cluster with attention); Baur-Dimpfl; the bot's guardian design; inference for the thresholds |
| volatility_regimes-R5 | **Tail budget as a money rule (V0.11).** Every sleeve's position must satisfy: conditional EVT 1-day 99% ES × exposure ≤ the sleeve's loss budget (from H3, Gaussian×σ̂×1.5 until H3 passes). For any leveraged or short route, the liquidation distance must be ≥ the conditional EVT 99.9% move over 3 days. The money-rule bot enforces both, in USD. | safety / rule enforcement | McNeil-Frey 2000; Bayesian EVT BTC; Harvey et al. (vol scaling trims extremes) |
| volatility_regimes-R6 | **Regime models only as labels and tail inputs.** Put HMM or BOCPD state probabilities on every decision and fill (V0.15 attribution) and in the tail model (H3 arm). Never use them to switch mechanisms; that failed. | architecture | Bot report row 1ד [N]; Koki et al.; Ardia et al. |
| volatility_regimes-R7 | **Drift alarm for every live forecaster.** Run BOCPD on each forecaster's error stream (magnitude, bands, tails). An alarm triggers re-validation, a refit on the recent window (if H8 passes), and a visible "model under review" badge. It never moves money by itself. | continuous learning / self-repair | Adams-MacKay 2007; Gibbs-Candès (ACI); Thies-Molnár 2018 |
| volatility_regimes-R8 | **Risk card in USD for the owner:** today's σ̂ (HAR), the ACI-calibrated 7- and 30-day ranges, the conditional-EVT worst day for the current exposure, and the fact that the core historically earns most in volatile states (so a wild week is not by itself a reason to intervene). This supports the owner's deposit and approval decisions without a trading claim. | owner communication / decision support | vol_targeted_core.md §2.5; dvolband.py; H2/H3 |
| volatility_regimes-R9 | **Do not build vol-timed execution for the core.** At 0% fees and about 15 core trades a year, even 5 bp saved per trade is under 0.1% a year. Keep maker-first execution; revisit only if fees or size change. | execution / prioritization | vol_targeted_core.md §2.6 (trade counts); charter §4 (0% fees) |
| volatility_regimes-R10 | **Prefer cheap, transparent models on the 4 GB PC:** OLS HAR family, scipy GPD, BOCPD with run-length pruning, 2-3 state HMM. Keep MSGARCH (mature only in R) and deep change-point models (Wood et al.) as offline research arms, not live components. | architecture / compute | Ardia et al. (MSGARCH); Wood-Roberts-Zohren 2021; inference |
| volatility_regimes-R11 | **The main profit use of a vol forecast needs a different venue and more money.** Selling options or variance only when implied volatility is well above the HAR forecast (instruments_venues-H7) needs an options venue, an account of about 1,000 USD or more, and forward IV data (instruments_venues-R9). Present it to the owner with that cost; do not approximate it in spot. | owner decision / instruments | arXiv 2410.15195 (VRP); Athenum (IV > RV about 74% of days); instruments_venues.md |
| volatility_regimes-R12 | **Size awareness.** At 85 USD, any σ̂-based sizing rule must be expressed in whole minimum-order steps (about 13-25 USD), so only on/off and 25-point rules are executable. At 250 USD, steps of about 5-10% are possible. At 1,000 USD, continuous rules are executable. Every hypothesis report should show results at all three sizes. | strategy design / small account | vol_targeted_core.md §2.6; charter §4 |
