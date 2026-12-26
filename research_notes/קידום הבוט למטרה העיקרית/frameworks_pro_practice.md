# Benchmark: how mature open-source frameworks and professional systematic teams build, test, run and evaluate strategies, and what a self-built retail BTC bot lacks

Research date: 2026-12-12. Network note: in this session only GitHub (raw files) and the web-search tool were reachable. The official doc sites (freqtrade.io, nautilustrader.io, hummingbot.org, docs.jesse.trade, quantconnect.com, man.com, qoppac.blogspot.com, escholarship.org) were blocked. So framework facts come from the docs source files in each project's GitHub repo, which is the same text the doc sites publish. Facts about professional practice come from search-result summaries of primary papers and practitioner pages. Where a summary was secondary, I say so.

Versions checked on 2026-12-12 (from repo files):
- Freqtrade develop `__version__ = "2026.11-dev"` ([freqtrade/__init__.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/__init__.py))
- NautilusTrader latest dated release 1.231.0 Beta (2 Aug 2026), with 2.0.0rc7 to rc11 on the develop branch; rc11 is not yet released ([RELEASES.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/RELEASES.md))
- Hummingbot 2.18.0 ([VERSION](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/VERSION))
- Jesse 3.7.4 ([version.py](https://github.com/jesse-ai/jesse/blob/master/jesse/version.py))
- vectorbt (open-source edition) 1.2.2 ([_version.py](https://github.com/polakowo/vectorbt/blob/master/vectorbt/_version.py))
- Backtrader 1.9.78.123 ([version.py](https://github.com/mementum/backtrader/blob/master/backtrader/version.py))

---

## Q1. Open-source frameworks: how they prevent look-ahead and overfitting, simulate fills, fees and slippage, and keep paper and live identical, and which features are valued most

### Takeaway
Mature frameworks don't claim that a backtest is reality. They write down their fill assumptions, ship tools that try to catch bias automatically (Freqtrade's lookahead-analysis and recursive-analysis, Jesse's significance and Monte Carlo tests), and close the backtest-to-live gap in one of two ways:
- **Same code, event-driven.** NautilusTrader and LEAN run identical strategy code in backtest and live.
- **A mandatory dry-run stage.** Freqtrade and Hummingbot run paper trading against live data.

The features most worth copying:
- automated bias detectors that rerun the strategy on truncated data
- explicit, configurable fill models, including fill probability for limit orders
- an intrabar detail timeframe
- reconciliation with the exchange that fails closed
- built-in protections (circuit breakers)

### Cited Findings

**Freqtrade (2026.11-dev): look-ahead detection**
- **Why the bias is so common.** Backtesting loads the whole dataframe and computes all indicators at once, so any indicator or signal that looks at future candles falsifies the result. The docs call look-ahead bias "the bane of any strategy… very easy to introduce… very hard to detect." — [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **How `lookahead-analysis` works.** It runs a baseline backtest over all pairs. Then, for every entry and exit separately, it reruns a backtest with only that pair. It compares the two dataframes for any changed indicator value or moved signal and reports `has_bias`, the number of biased entries and exits, and which indicators are biased. It does not read the strategy code. — [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **Settings it forces to avoid false positives.** Cache off, effectively infinite wallet, fixed stake, protections off, and market orders unless `--lookahead-allow-limit-orders` is set. — [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **Caveats.** It can only verify signals that actually fired, so an untriggered signal type gives a false "unbiased". Strategies whose behaviour depends on the whole pairlist give false positives. Limit-order price callbacks can cause false positives. — [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **A biased strategy usually can't be rescued.** "Usually the bias in the strategy is THE driving factor for 'too good to be true' profits." — [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **Common bias patterns the docs list:**
  - `shift(-n)`
  - absolute `iloc[]` inside `populate_*`
  - whole-column `.mean()`, `.min()` or `.max()` without `rolling()`
  - `.resample('1h')` without `label='right'`
  - a plain `.merge()` of a higher timeframe, where the timestamp is the candle open, not its close
  - `ta.MACD(..., signalperiod=1)`
  - source: [strategy-customization.md, "Common mistakes"](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-customization.md); [lookahead-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/lookahead-analysis.md)
- **The two tools are helpers, not proofs.** "A negative result of each does not guarantee that there are none of the above errors included." — [strategy-customization.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-customization.md)

**Freqtrade: recursive-indicator check**
- `recursive-analysis` targets indicators that depend on their own past values (EMA, RSI and similar). These differ between a backtest with full history and a live run limited to the candles the exchange returns. The tool recomputes indicators with different `startup_candle_count` values and compares the last-row values. Example from the docs: `rsi_14` is off by 24% with 20 startup candles and by about 0% with 300. It recommends a benchmark of at least 5,000 candles. — [recursive-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/recursive-analysis.md)

**Freqtrade: hyperopt and its overfitting safeguards**
- **Search method.** About 30 random epochs first, then Optuna's NSGAIIISampler. — [hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
- **Built-in reproducibility and anti-overfitting points:**
  - `--random-state` reproduces a run; the seed is logged.
  - "Doing multiple runs… with a few 1000 epochs and different random state will most likely produce different results."
  - Results rarely improve after 500–1000 epochs.
  - `--early-stop` is available.
  - Decimals are capped at 3 places because "every value more precise than this will usually result in overfitted results."
  - Freqtrade logs a warning when an optimized parameter is used inside indicator calculation, because the epoch's result would not match its parameters.
  - source: [hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
- **Built-in loss functions (a proxy for which metrics practitioners optimize):**
  - Sharpe and Sortino, each per-trade and daily
  - MaxDrawDown, MaxDrawDownRelative, MaxDrawDownPerPair (scores the worst pair so one pair can't inflate the result)
  - Calmar
  - ProfitDrawDown
  - MultiMetric (profit, drawdown, profit factor, expectancy, win rate)
  - OnlyProfit
  - ShortTradeDur
  - source: [hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
- **What is not built in.** No PBO, deflated Sharpe or automatic out-of-sample hold-out. A 2022 feature request asked for forward-backtesting and overfitting-based early stopping; I could not verify that it was implemented. — [GitHub issue #7190 (via search)](https://redirect.github.com/freqtrade/freqtrade/issues/7190)

**Freqtrade: fill, fee and slippage assumptions (stated openly)**
- **Backtest assumptions:**
  - Entries fill at the candle open.
  - "All orders are filled at the requested price (no slippage) as long as the price is within the candle's high/low range."
  - Exit signals fill at the next candle's open.
  - Stoploss fills exactly at the stop price, plus 2× fees.
  - Within a candle, low is assumed before high, which favours stops.
  - Order of evaluation: exit signal, then stoploss, then ROI, then trailing stop.
  - "Backtesting will **never** replace running a strategy in dry-run mode."
  - source: [backtesting.md, "Assumptions made by backtesting"](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md)
- **Intrabar detail.** `--timeframe-detail 5m` re-evaluates active candles of a 1h strategy at 5m to simulate intra-candle moves. The docs suggest it as a final check that a strategy is not exploiting the backtest assumptions. — [backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md)
- **Fees.** Freqtrade uses the exchange's default fee from market info. `--fee 0.001` overrides it and is applied on both entry and exit. — [backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md)
- **Dry-run simulation rules:**
  - Read-only API calls only.
  - Market orders fill against order-book volume at the moment of placement, with at most 5% slippage.
  - Limit orders fill once price reaches the level, or time out via `unfilledtimeout`.
  - Limit orders that cross the price by more than 1% are converted to market orders.
  - Open orders are assumed unfilled while the bot is offline.
  - source: [configuration.md, "Considerations for dry-run"](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- **Protections (built-in circuit breakers):**
  - `StoplossGuard`: halts after N stoplosses within a window.
  - `MaxDrawdown`: halts once a drawdown threshold is reached.
  - `LowProfitPairs`: locks pairs with low profit.
  - `CooldownPeriod`: waits after an exit before re-entering.
  - These can be hyperopted, and should be enabled the same way in backtest and hyperopt.
  - source: [protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md); [hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
- **FreqAI.** Its backtesting module emulates periodic retraining on historical data ("realistic backtesting"). Live models are versioned by an `identifier`, and every prediction a model makes is stored in `historic_predictions.pkl` so a run can resume after a crash. It also provides outlier detection on training and prediction data. — [freqai.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai.md); [freqai-running.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-running.md)

**NautilusTrader (1.231.0 Beta; 2.0 in release candidates): event-driven parity**
- **Same code in both modes.** "The same strategy and execution-algorithm code can run across backtest and live systems, reducing deployment divergence." A deterministic event-driven Rust core drives both research and live. — [overview.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/overview.md)
- **Where backtest and live still differ, as the docs list it:**
  - venue rules and adapter capabilities
  - transport (a network failure can leave an order's outcome unknown)
  - timing and interleaving of events
  - callback delivery (a backtest drains every callback before time advances; a live node delivers up to 1,024 per loop turn)
  - persistence
  - orders created outside the node
  - reconciliation
  - source: [live.md, "Backtest and live differences"](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)
- **Fill models**
  - With L2 or L3 book data, the matching engine walks the recorded levels.
  - With an L1 book (quotes, trades or bars), `prob_fill_on_limit` controls whether a touched limit order fills, and `prob_slippage` moves a fill one tick against the order.
  - Defaults are `prob_fill_on_limit=1.0` and `prob_slippage=0`, which is optimistic.
  - `random_seed` makes runs reproducible.
  - A `liquidity_consumption=True` option stops the same displayed size from filling several simulated orders. The docs warn that recorded book data is immutable after a fill.
  - Built-in models include `CompetitionAwareFillModel`, `SizeAwareFillModel`, `TwoTierFillModel` and `ThreeTierFillModel`, among others.
  - source: [fill-models.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md)
- **Bar-based fills**
  - Bars don't record whether the high came before the low.
  - The default intrabar path is O→H→L→C. An adaptive option visits first whichever extreme is closer to the open, described as "a deterministic heuristic, not a reconstruction."
  - Warning: each bar's `ts_init` must be the close of the interval "to prevent the complete bar from becoming visible before it formed." Bars timestamped at the open need the interval added.
  - source: [bar-execution.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/bar-execution.md)
- **Reconciliation**
  - At startup, live state is reconciled against venue reports, and the engine "aligns to an explicit position report… or fails closed."
  - A missing report, a null quantity, or a venue that doesn't publish positions is "not evidence of a flat position."
  - source: [execution/reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)

**QuantConnect LEAN**
- **Brokerage models bundle the realism settings.** A brokerage model groups the fee, fill and slippage models, checks that orders are valid for that broker, and overrides per-security models. — [LEAN reality modeling (via search)](https://www.quantconnect.com/docs/v2/writing-algorithms/reality-modeling/key-concepts)
- **Defaults are optimistic.** Slippage is zero by default (`NullSlippageModel`). Prebuilt fill models assume complete fills, so partial fills need a custom model. Default models assume highly liquid assets. — [LEAN slippage](https://www.quantconnect.com/docs/v2/writing-algorithms/reality-modeling/slippage/key-concepts.md); [LEAN trade fills](https://www.quantconnect.com/docs/v2/writing-algorithms/reality-modeling/trade-fills/key-concepts.md)
- **Same engine for backtest and live.** LEAN is "event-driven" and runs both locally via Docker (`lean backtest`, `lean live`). — [LEAN readme](https://github.com/QuantConnect/Lean/blob/master/readme.md)

**Hummingbot (2.18.0)**
- **Paper trading.** Paper connectors (for example `binance_paper_trade`) simulate trading against live exchange market data with no API keys. — [Hummingbot README](https://github.com/hummingbot/hummingbot/blob/master/README.md)
- **V2 controllers.** Reusable strategy controllers "whose configs can be backtested, deployed, and tuned live while running." Connectors standardize REST and WebSocket APIs across exchanges. The focus is market making (pure MM, Avellaneda, cross-exchange). — [Hummingbot README](https://github.com/hummingbot/hummingbot/blob/master/README.md)

**Jesse (3.7.4)**
- **Feature list:**
  - Multi-timeframe and multi-symbol backtests "without look-ahead bias"
  - Optuna optimization parallelized with Ray
  - **Rule Significance Testing**: compares an entry rule against "a bootstrap distribution of random entries on the same market history"
  - **Monte Carlo** by trade-order shuffling and candle-based simulation, "to distinguish skill from luck and guard against overfitting"
  - Paper and live trading with Telegram, Slack and Discord notifications
  - Batch "benchmark" runs
  - source: [Jesse README](https://github.com/jesse-ai/jesse/blob/master/README.md)

**OctoBot, vectorbt, Backtrader**
- **OctoBot.** GUI-first crypto bot: grid, DCA, baskets and TradingView strategies, plus backtesting and "live test it with paper money." It now defaults to a "node mode." — [OctoBot README](https://github.com/Drakkar-Software/OctoBot/blob/master/README.md)
- **vectorbt.** The open-source "community edition" of VectorBT PRO. It is a vectorized research tool: inspect trades, fees and drawdowns, sweep parameters fast. — [vectorbt README](https://github.com/polakowo/vectorbt/blob/master/README.md)
- **Backtrader.** Integrated broker simulation with Market, Close, Limit and Stop orders, slippage, "volume filling strategies," flexible commission schemes, and live trading via Interactive Brokers. — [Backtrader README](https://github.com/mementum/backtrader/blob/master/README.rst)

### Inferences
- **The consensus split.** Vectorized engines (vectorbt, Freqtrade's dataframe backtest) are fast for research but prone to look-ahead. Event-driven engines (NautilusTrader, LEAN, Backtrader) are slower but structurally prevent most look-ahead and allow one codebase for live. Freqtrade makes up for its vectorized design with the lookahead and recursive tools plus a mandatory dry-run.
- **The most widely valued features, judged by what every mature framework documents prominently:**
  1. explicit, documented fill assumptions
  2. a dry-run or paper mode on live data that uses the same strategy code
  3. automated bias detectors
  4. built-in protections and circuit breakers
  5. reproducible optimization (seeds)
  6. reconciliation with the exchange
- **Default fills are optimistic everywhere.** Freqtrade (no slippage within the candle range, limit fills on touch), NautilusTrader (`prob_fill_on_limit=1.0`) and LEAN (zero slippage, complete fills) all default to optimistic fills. A maker-first BTC bot that assumes "touched means filled" overstates its fills. Calibrating `prob_fill_on_limit` and queue effects from the bot's own recorded order book and real fills is the realism step mature users add.
- **Freqtrade's truncation test can be copied in a few dozen lines.** For each historical decision point, recompute signals using only data up to that point and assert the decision is unchanged. Doing the same with varying warm-up lengths gives a recursive-analysis equivalent. Both fit naturally into this bot's mutation and test suite.
- **Optimization safeguards are thin in the open-source frameworks.** None of them ships PBO or deflated Sharpe. Jesse comes closest with bootstrap significance and Monte Carlo. This bot's pre-registration, 365-day vault and frozen benchmark already exceed what the open-source frameworks enforce.

### Gaps
- Couldn't read the live doc sites (blocked). The GitHub doc sources may differ slightly from the published "stable" docs.
- Couldn't verify the OctoBot version number, Backtrader's maintenance status, or whether Hummingbot (or any of these frameworks) supports CEX.IO natively.
- The details of Hummingbot's paper-trade fill rules (for example, whether maker orders fill on touch) weren't retrievable (hummingbot.org was blocked).
- The details of LEAN's crypto fee and brokerage models weren't retrieved.

---

## Q2. Professional practice: research pipelines, idea registries, hold-out data, incubation and paper periods, capital ramp-up, kill criteria, risk budgets, attribution, monitoring and incident response

### Takeaway
Public material from professional systematic firms stresses four things:
- strict data partitioning and review
- a culture that tolerates research failure, which reduces overfitting
- staged promotion with pass, fail and kill rules written down in advance
- discounting backtests heavily

Carver's open-source production system (pysystemtrade) is the most concrete public view of how a professional runs one. It relies on daily automated reports (status, reconcile, costs, P&L, risk), sanity checks that refuse suspicious capital or price data and email the operator, a fixed risk target, and a backup machine. Internal pipelines at AHL, AQR and Two Sigma are not publicly documented in detail.

### Cited Findings

**Research and overfitting culture**
- **Man AHL (2015 Academic Advisory Board).** An overfitted strategy will likely underperform on new data, "be it the out-of-sample the analyst has not yet looked at, or when placed into live trading." The remedies cited are a rigorous review process and strict data partitioning. A research environment with high tolerance for failure produces less-overfitted results. — [Man Institute: Overfitting and its impact on the investor](https://www.man.com/maninstitute/overfitting-and-its-impact-on-the-investor)
- **Man's backtest haircut.** "A common practice in evaluating backtests of trading strategies is to discount the reported Sharpe ratios by 50%." — [Man Insights: Backtesting](https://www.man.com/insights/backtesting). Harvey and Liu argue a flat 50% haircut is "a serious mistake." Top Sharpe ratios deserve only a moderate penalty, while marginal ones deserve a heavy one. — [Harvey & Liu, "Backtesting" (Duke)](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF). (A conflict: flat rule of thumb versus a nonlinear, test-count-dependent haircut.)
- **López de Prado, "The 10 Reasons Most Machine Learning Funds Fail" (2017/2018).** He names "research through backtesting" as one of the most pervasive mistakes. In *Advances in Financial Machine Learning* ch. 11 he says backtesting is not a research tool ("don't research under the influence of a backtest"), and that most published backtests are flawed by selection bias across multiple tests. — [GARP white paper](https://www.garp.org/white-paper/the-10-reasons-most-machine-learning-funds-fail); [AFML ch. 11 (O'Reilly)](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c11.xhtml)
- **Bailey et al. on hold-outs.** Standard hold-out methods "tend to be unreliable and inaccurate in the context of investment backtests." This motivates CSCV and PBO (see Q3). — [The Probability of Backtest Overfitting (SSRN)](https://papers.ssrn.com/abstract=2326253)
- **Carver on recalibration.** A November 2026 news summary (secondary) reports that he recalibrates his own system roughly twice in 12 years against a backtest back to 1970. He warns that incremental parameter tweaking is overfitting except in HFT, and declines small "significant" improvements when the gain doesn't justify the complexity. — [alpha-maven summary (secondary)](https://alpha-maven.com/news/managed-futures/rob-carver-says-ai-can-draft-your-trading-strategy-but-must-never-grade-its-own-backtest-biggo-finance)
- **Man AHL and machine learning (2016, secondary).** Bloomberg reported Man AHL spent three years building a machine-learning model. A claim of a "90% failure rate in live tests" circulates but is unverified (paywalled). — [Bloomberg 2016](https://www.bloomberg.com/news/articles/2016-11-10/hedge-funds-beware-most-machine-learning-talk-is-really-hokum)

**Incubation, promotion, ramp-up and kill rules (practitioner sources; no industry standard found)**
- **Staged promotion ladder** (practitioner explainer): backtest validation, then paper trading or a small live sleeve for a fixed minimum period, then full allocation, then size increases. Each stage has numeric pass and fail conditions set in advance.
  - Example stage: a 3-month paper period, with a kill test when live-versus-backtest tracking error exceeds 30%.
  - Warning: treating "no verdict yet" as a pass leaves thinly evidenced strategies funded by default.
  - source: [QuantMemo: Strategy promotion criteria (practitioner blog)](https://quantmemo.com/concepts/strategy-promotion-criteria)
- **Live Sharpe thresholds** (practitioner): scale up if live Sharpe stays above 0.4, kill if it falls below 0.1. Size new signals by confidence rather than giving them full capital on day one. Kill signals that duplicate an existing strategy even if they have a real edge. — [Halley Tech Substack (practitioner blog)](https://halleytech.substack.com/p/quant-research-writeup-killing-ideas)
- **Drawdown kill rule** (teaching example): a 15% drawdown from the strategy's peak, written before the first backtest. — [Quantreo Systematic Trading Lab (course)](https://www.quantreo.com/systematic-trading-lab/)

**Operations: pysystemtrade, Carver's open-source production system**
- **Capital sanity check.** If the brokerage account value changes by more than 10%, "no further action is taken as it's likely this is an erroneous figure." An email is sent and the operator must confirm. Deposits and withdrawals must be recorded explicitly, or they look like P&L. — [pysystemtrade production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
- **Fixed risk target.** Each strategy's risk is set by `percentage_vol_target` times capital. Changing the risk target is discouraged because its history isn't stored, which breaks comparisons over time. — [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
- **Daily reports:**
  - **Status:** process start and end times, prerequisites, data acquisition, control elements.
  - **Reconcile:** positions in the database versus optimal versus broker, with breaks flagged.
  - **Costs:** compares the configured spread cost with three measured sources over 250 days (half-spread at order entry, actual slippage versus mid, periodic half-spread) and uses the worst.
  - Also P&L, trade, strategy, risk and liquidity reports.
  - source: [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
- **Data spike filter.** New prices that move more than `max_price_spike` times the average absolute daily change are not written, and the operator is emailed. — [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
- **Infrastructure.** For local or non-cloud deployment, "you should seriously consider a backup machine" with an up-to-date environment and data. Trade controls include overrides and locks per instrument or order. Running paper and live systems side by side is a listed use case. Scheduling is by crontab, with backups of the database, state files and Parquet files. — [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)

**Incident response: Knight Capital (2012), the canonical case**
- **What the SEC found.** Knight lacked adequate controls for code deployment and testing. Dead code ("Power Peg") left on servers was reactivated through a repurposed flag. Its risk assessment inventoried existing controls instead of asking how the router could malfunction. It ignored 97 automated error emails sent before the open. The penalty was $12M. — [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222)
- **Controls the SEC expected under Rule 15c3-5:**
  - retest dormant code still on servers
  - have a second technician review deployments
  - have controls that halt a system in response to its own aberrant behaviour
  - source: [WilmerHale summary](https://www.wilmerhale.com/insights/client-alerts/knight-capital-settles-rule-15c3-5-violations-with-sec-agrees-to-pay-12-million)

### Inferences
- **What "professional" means in public sources:**
  1. decide criteria before you look
  2. treat every look at hold-out data as spending it
  3. discount backtests
  4. promote in stages with explicit kill rules
  5. run daily automated reports that compare expected with actual (positions, costs, P&L)
  6. sanity filters that refuse to act on implausible inputs (capital jumps, price spikes) and alert a human
  7. a system that halts itself on aberrant behaviour
- **This bot already matches several of these:** pre-registration, the vault as hold-out, a frozen benchmark, an authority that only funds evidence-backed strategies within an envelope, and measured fees.
- **Where it most likely still trails pros:**
  - (a) an explicit count of how many times the vault has been looked at
  - (b) a written kill and demotion rule tied to live-versus-expected tracking, not only to t-statistics
  - (c) a pysystemtrade-style costs report comparing paper-assumed fills and fees against real fills
  - (d) refuse-and-alert sanity gates on capital and price inputs
- **Capital ramp-up has no public numeric standard.** The defensible version for a $56 account is size proportional to confidence, with predefined steps, which the envelope authority already approximates.

### Gaps
- Found no primary public document on AHL, AQR or Two Sigma internal research pipelines, idea registries, incubation lengths, capital ramp percentages, or incident runbooks. Statements about these firms beyond the Man pieces above would be speculation.
- Found no public detail on performance attribution practice at crypto quant funds.
- Couldn't open Carver's blog (blocked). His views here come from secondary summaries and the pysystemtrade docs.

---

## Q3. Evaluation metrics professionals use for a strategy and for a whole system, and how they set targets

### Takeaway
Professionals use Sharpe, Sortino, Calmar/MAR, max drawdown and turnover/costs as descriptive metrics. They then judge them statistically:
- correct for multiple testing (deflated Sharpe, Harvey–Liu haircut)
- estimate the probability of overfitting (PBO via CSCV)
- check whether the track record is long enough (minimum track record length)

Realistic targets are modest. Carver's secondary-sourced guidance:
- don't expect more than about 1.0 Sharpe at system level, whatever the backtest says
- about 0.4 per single-instrument subsystem
- costs no more than one-third of the pre-cost Sharpe
- a turnover "speed limit"

### Cited Findings
- **Deflated Sharpe Ratio (DSR)** (Bailey & López de Prado, 2014). DSR corrects for two inflation sources: selection bias under multiple testing, and non-normal returns (skew and fat tails). — [SSRN 2460551](https://papers.ssrn.com/abstract=2460551)
- **Minimum Track Record Length (mTRL).** "The Sharpe ratio efficient frontier" sets the track-record length needed to reject, at a given confidence, that the true Sharpe is below a threshold. — [Journal of Risk 2223785](https://www.risk.net/journal-risk/2223785/sharpe-ratio-efficient-frontier). The required length grows with more skew and fat tails, with higher confidence, and as the threshold Sharpe approaches the observed one. — [arXiv 2101.07217 (applied paper)](https://arxiv.org/pdf/2101.07217)
- **PBO via CSCV** (Bailey, Borwein, López de Prado & Zhu). A model-free, non-parametric estimate of the probability that the configuration best in sample ranks below the median out of sample. It is presented as more reliable than a single hold-out. — [SSRN 2326253](https://papers.ssrn.com/abstract=2326253); [J. Computational Finance 2471206](https://www.risk.net/journal-of-computational-finance/2471206/the-probability-of-backtest-overfitting)
- **Harvey–Liu.** For a fixed sample, SR = t-ratio/√T, so Sharpe and statistical significance are tied directly. A t of 3.0 is "highly significant in a single test" but may not be after multiple testing. The haircut depends on the significance level and the number of prior tests; Harvey, Liu and Zhu count at least 315 tested equity factors. They recommend checking how sensitive the haircut is to these inputs. — [Harvey & Liu, "Backtesting" (Duke)](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF)
- **Carver, *Systematic Trading* (2015), via secondary quote collections:**
  - "the absolute max. Sharpe we should expect is 1.0, regardless of how good the backtest is"
  - backtested Sharpe ratios of 2–3 are "far too optimistic" and caused by overfitting
  - single-instrument subsystem Sharpe is "unlikely to be higher than 0.40 on average"
  - trading costs should be at most one-third of a conservative pre-cost Sharpe
  - set a maximum turnover (speed limit); expensive instruments only work at under about 15 round trips per year
  - source: [threadreaderapp quote thread (secondary)](https://threadreaderapp.com/thread/1234306875379683328.html); [CXO Advisory notes (secondary)](https://www.cxoadvisory.com/big-ideas/a-few-notes-on-systematic-trading)
- **Promotion and kill metrics used by practitioners:**
  - live-versus-backtest tracking error (kill above 30% in one example) — [QuantMemo](https://quantmemo.com/concepts/strategy-promotion-criteria)
  - live Sharpe thresholds (scale above 0.4, kill below 0.1) — [Halley Tech](https://halleytech.substack.com/p/quant-research-writeup-killing-ideas)
  - redundancy or correlation with existing strategies as a kill reason — [Halley Tech](https://halleytech.substack.com/p/quant-research-writeup-killing-ideas)
- **Metrics frameworks build into optimization:** Sharpe, Sortino (daily and per-trade), Calmar, max drawdown (absolute and relative), profit factor, expectancy, win rate, and per-pair worst-case. — [Freqtrade hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
- **Jesse's tests aimed at "skill vs luck":** bootstrap significance against random entries, and Monte Carlo trade-order and candle reshuffling. — [Jesse README](https://github.com/jesse-ai/jesse/blob/master/README.md)

### Inferences
- **How long proof by calendar time takes.** Rearranging t = SR × √(years):
  - A strategy with a true annual Sharpe of 1.0 needs about 4 years of live data to reach t = 2, and about 6.25 years to reach t = 2.5.
  - At a true Sharpe of 0.5, reaching t = 2.5 takes about 25 years.
  - So pure live proof of a modest absolute edge is effectively impossible on a one-person timescale. This is why professionals use live periods mainly as consistency checks against expected behaviour (tracking error, fills, costs) and lean on deflated or haircut backtest evidence plus economic rationale for the edge itself.
  - This bot's t ≥ 2.5 promotion bar ([local: BTC_Bot_Live/KNOWN_LIMITS.txt](file:///home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), "t between −26.4 and 0.23 versus 2.5 required") is consistent with this. Comparing paired returns against the frozen benchmark (information ratio of the active return) reaches significance faster only when the active return's volatility is small.
- **Metrics that matter most at this scale:**
  - DSR or haircut Sharpe with an honest trial count (every variant ever tried, every vault look)
  - PBO across the walk-forward family search
  - max drawdown and Calmar against the envelope
  - live-versus-expected tracking error
  - turnover × measured cost as a share of pre-cost edge (Carver's one-third rule)
  - Capacity is irrelevant at $56. Minimum order size and fees per trade dominate.
- **What the code shows.** It contains DSR and bootstrap/track-record logic ([local: app/evaluate.py, app/lablive.py and others]) but no PBO or CSCV (a grep found none). PBO is the most standard professional metric the bot lacks.
- **Setting targets the professional way:**
  - Expect live Sharpe at roughly 50% or less of backtest, or apply the Harvey–Liu nonlinear haircut.
  - Set the maximum acceptable drawdown before trading.
  - Define kill and demotion thresholds as statistical bands around expected performance, not as profit goals.
  - For the bot's self-rating, "beats the frozen benchmark net of measured costs, with drawdown inside the envelope, with live-versus-expected tracking inside the band" maps closely to professional promotion criteria.

### Gaps
- Couldn't retrieve the exact DSR, mTRL and MinBTL formulas from primary text (the PDFs were blocked). The writer should cite the SSRN abstracts rather than reproduce equations from these notes.
- Found no published crypto-specific target ranges for Sharpe or drawdown from institutional sources.
- The Carver figures come from quote threads and should be checked against the book's page numbers.

---

## Q4. Engineering practice: CI, reproducible environments, data versioning, config management, logging and alerting, chaos and soak testing, home PC versus VPS, API-key security

### Takeaway
Mature systems pair:
- deterministic, seeded and reproducible runs
- config separated from secrets
- event logs that allow crash recovery
- automated daily status and reconcile reports with alerting
- fail-closed startup reconciliation
- a self-halting control on aberrant behaviour

On security, sources agree on a trade-only API key with withdrawals disabled, pinned to a static IP, kept out of code and logs. A home PC is acceptable if there is a backup machine and alerting. A VPS mainly buys a static IP for allowlisting and better uptime.

### Cited Findings
- **Reproducibility.**
  - Freqtrade hyperopt is reproducible via a logged `--random-state` if config, data, timerange, strategy and loss function are unchanged. — [hyperopt.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/hyperopt.md)
  - NautilusTrader fill models take `random_seed`, and `reset()` restarts a seeded model. — [fill-models.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md)
  - LEAN ships a Docker-based CLI for local backtest and live. — [LEAN readme](https://github.com/QuantConnect/Lean/blob/master/readme.md)
- **Config and secrets.** Freqtrade supports environment variables (`FREQTRADE__EXCHANGE__KEY`, `FREQTRADE__EXCHANGE__SECRET`) and a second config file holding only secrets, so the main config can be shared. Key fields are marked "Keep it in secret, do not disclose publicly." — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- **State and crash recovery.**
  - FreqAI stores all predictions per model `identifier` for reload after a crash. — [freqai-running.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-running.md)
  - Freqtrade dry-run assumes open orders were not filled while offline. — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
  - NautilusTrader reconciles at startup and fails closed when there is no explicit position report. — [reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
  - NautilusTrader also notes that a network failure can leave an order command's outcome unknown, so order state must be queried rather than assumed. — [live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)
- **Monitoring and alerting.**
  - pysystemtrade runs daily status, reconcile, costs, P&L and risk reports, plus email alerts on capital anomalies and price spikes. — [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
  - Jesse offers live logs and notifications via Telegram, Slack and Discord. — [Jesse README](https://github.com/jesse-ai/jesse/blob/master/README.md)
  - At Knight, 97 automated error emails went unread before the loss, so an alert nobody reads is not a control. — [SEC 2013-222](https://www.sec.gov/news/press-release/2013-222)
- **Deployment controls.** Rule 15c3-5 expectations include second-person review of deployments, retesting of dormant code, and automatic halting on aberrant behaviour. — [WilmerHale](https://www.wilmerhale.com/insights/client-alerts/knight-capital-settles-rule-15c3-5-violations-with-sec-agrees-to-pay-12-million)
- **Home versus VPS.** For local or non-cloud deployment, Carver says to "seriously consider a backup machine" with an up-to-date environment and data. — [production.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/production.md)
- **API-key security (vendor and exchange guidance):**
  - Disabling withdrawals is "non-negotiable" for any bot; scheduled key rotation and tested revocation are recommended. — [CCXT blog: API-key security checklist](https://docs.ccxt.com/blog/api-key-security)
  - The withdrawal block is enforced by the exchange, so it doesn't depend on the bot behaving well. — [Bitsgap academy](https://bitsgap.com/academy/tools/api-key-permissions.md)
  - Pin the key to the trading machine's IP; some exchanges expire unrestricted keys, which can silently stop a bot. — [Bitsgap academy](https://bitsgap.com/academy/tools/api-key-permissions.md)
  - Use one key per bot or service, with least privilege, stored in environment variables or a secrets manager and kept out of version control and logs. — [WhiteBIT security best practices](https://docs.whitebit.com/best-practices/security)
  - Keep a withdrawal address allowlist, app-based 2FA, and only the trading balance on the exchange. — [Bitsgap: exchange account security](https://bitsgap.com/academy/tools/exchange-account-security)
- **Chaos and soak testing.** I found no framework doc that prescribes chaos testing. NautilusTrader's documented live/backtest differences (unknown command outcomes, callback backlog, external orders) are effectively the list of failure modes a soak or chaos test should inject. — [live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)

### Inferences
- **What the repo shows.** These are local observations made on 2026-12-12.
  - **Deployment.** The bot runs on a home Windows PC with autostart (`START_WINDOWS.cmd`, `INSTALL_AUTOSTART.cmd` in `/home/user/0.01/BTC_Bot_Live`).
  - **Dependencies.** They are pinned exactly in `requirements.txt` (numpy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, numba 0.68.1, websockets 17.4), which is good.
  - **CI.** There's no `.github/workflows` or other CI config in the repo.
  - **Code.** It mentions Telegram (24 files), heartbeat (8), reconciliation (30) and withdraw (16). No component is named "kill switch". A drawdown-halt pattern appears only in `app/authority.py`.
- **Engineering steps most worth adopting:**
  1. **CI.** Run the existing test and mutation suite automatically on every commit (GitHub Actions or a local pre-commit hook), so a broken build can't reach the live PC.
  2. **Heartbeat and kill switch.** An external dead-man's-switch heartbeat that alerts the phone if the bot stops, plus a single global kill switch that cancels open orders and freezes new ones. It should trigger automatically on aberrant behaviour (order-rate spikes, repeated rejects, balance mismatch beyond tolerance, capital jumps of more than X%).
  3. **Reconciliation.** Fail-closed startup reconciliation against exchange balances and open orders, never assuming "flat" from missing data.
  4. **Spike filter.** A refuse-and-alert price filter before data is stored or acted on.
  5. **Key security.** A trade-only CEX.IO key with withdrawals off. IP-allowlist it if CEX.IO supports that and the home IP is static. Otherwise a small VPS with a static IP makes allowlisting possible.
  6. **Secrets.** Keep them out of the daily backups and zip deliverables.
  7. **Seeds and hashes.** Record seeds and data hashes in every research RESULTS file, so a run can be reproduced exactly.
- **Main home-PC risks.** Sleep mode, Windows Update reboots, power and ISP outages, and a dynamic IP. Mitigations: autostart (already present), the heartbeat alert, a UPS, and a documented restore onto a backup machine. The daily backups are already in place.

### Gaps
- I didn't check whether CEX.IO's API supports IP allowlisting or withdrawal-disabled keys (no CEX.IO docs were reachable). This needs verification.
- No authoritative source found on data versioning practice (DVC or similar) at trading firms.
- No source found prescribing chaos or soak-test regimes for trading bots.

---

## Q5. What retail bot builders most often get wrong, which of those apply to this bot, and which practices are most worth adopting

### Takeaway
The recurring retail failures are:
- look-ahead and same-candle fills
- backtest code that differs from live code
- ignored or underestimated fees, slippage and latency
- overfitting and selection bias
- regime change
- skipping staged rollout
- weak operational security

This bot already guards against most research-side failures better than typical retail bots, and better than the open-source framework defaults. Its remaining gaps against professionals are mostly:
- fill-model calibration (maker fills, queue position)
- PBO and an honest trial count
- self-halting kill and alert controls
- CI
- key and host security
- realism about how long live proof takes

### Cited Findings
- **Same-candle fills** (practitioner blog). The most common divergence is a backtest filling at prices that weren't available when the signal fired. The fix: evaluate only closed candles and enter at the next open. — [StratProof: why crypto backtests lie (practitioner blog)](https://stratproof.com/learn/why-crypto-backtests-lie)
- **Code mismatch** (team post-mortem). A team's backtest logic differed from its live code. "Your backtest code and live trading code must produce identical signals given the same data." — [JudyAI Lab: backtest to live gap (practitioner blog)](https://judyailab.com/en/posts/backtest-to-live-trading-gap/)
- **Execution costs** (exchange academy content). Typical slippage is given as 0.05–0.30% in normal conditions, worse in thin, volatile books. Once fees and latency are added, "a strategy that looked profitable on paper can turn break-even or negative." — [BloFin academy (exchange content)](https://blofin.com/en/academy/education/trading/automation-risk-in-crypto-bot)
- **A 491% backtest that broke even live** (anecdote; single developer). — [DEV Community post (anecdote)](https://dev.to/maymay5692/why-your-backtest-lies-i-got-491-returns-in-testing-then-broke-even-in-production-62a)
- **Overfitting, survivorship bias and regime change** (practitioner blog), with a staged rollout (backtest, then paper, then small live) as the remedy. Paper trading checks technical reliability but "still doesn't measure the edge." — [Trading Compendium (practitioner blog)](https://tradingcompendium.com/en/trading-mathematics/backtest-vs-live-why-trading-bots-fail)
- **Parameter sensitivity** (single author). Keep parameter counts low and perturb parameters by ±10–20%. If performance collapses, "you're sitting on a knife edge of overfitting." — [DEV Community: avoiding overfitting in crypto bots (practitioner blog)](https://dev.to/trendrider/how-to-avoid-overfitting-in-crypto-trading-bots-lessons-from-10000-backtested-trades-2oci)
- **Freqtrade's own summary** of what makes backtests look great and live results fail: look-ahead "will perform well during backtesting, often with incredible profits or winrates, but will fail or perform badly in real conditions." — [strategy-customization.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-customization.md)
- **Unverified claim.** One search summary attributed to a "Blockchain Council" study the claim that naive backtests overstate performance by 3–5×. I could not verify it and it shouldn't be used. — (search summary; no primary source)
- **Security.** API-key abuse has drained bot users' funds; disabling withdrawals and IP pinning are the standard defences. — [CCXT blog](https://docs.ccxt.com/blog/api-key-security); [TechRadar on API-key theft](https://www.techradar.com/news/cybercriminals-have-abused-api-keys-to-steal-millions-in-crypto)

### Inferences

**Applicability of each common mistake to this bot.** Assessment based on the context given and the repo scan:
1. **Look-ahead and same-candle fills.** Partly guarded: walk-forward, a vault and a mutation suite exist. But there's no automated Freqtrade-style truncation test proving that signals at time t are unchanged when future data is removed. *Applies until such a test exists.*
2. **Backtest and live code divergence.** Paper families and a real account run in parallel, and "attribution of real vs V7" exists. Whether paper and live share one decision function isn't verified here. *Check.*
3. **Fees and slippage.** Fees are measured from real balances, which is better than typical. But maker-first execution plus paper fills is exactly where "touched means filled" optimism lives (all three major frameworks default to it). *Applies: calibrate fill probability and adverse selection from recorded order-book data and real fills, and run a costs report comparing paper-assumed with real.*
4. **Overfitting and selection bias.** Pre-registration, the vault and DSR mentions are better than retail practice. But there's no PBO, and every vault look and every variant ever tried must count in the trial number. *Partly applies.*
5. **Regime change.** The 365-day vault covers one year. Walk-forward helps. Professionals also stress-test across multiple regimes, for example Monte Carlo and bootstrap reshuffles as in Jesse. *Partly applies.*
6. **Skipping staged rollout.** Not an issue: authority, envelope and paper families form a staged ladder. The professional addition is predefined kill and demotion rules based on live-versus-expected tracking error, and not letting "no verdict yet" count as a pass.
7. **Operational and security weaknesses.** Likely to apply: home PC, no CI, no named kill switch, key security unverified (see Q4).
8. **Unrealistic expectations.** With $56, fees and minimum order sizes can consume a large share of any edge. At the realistic Sharpe levels above, statistically proving an edge live takes years (Q3). The self-rating should reward evidence quality and risk control, not short-run P&L.

**Practices most worth adopting, in priority order for the goal of growing the real account with controlled risk:**
1. **Fill realism for maker-first orders.** Fit `prob_fill_on_limit` and post-fill drift from the bot's own order-book recordings and real fills. Apply the result to all paper families and backtests, and add a weekly costs report: assumed versus realized fee, spread and slippage, taking the worst of several estimates as pysystemtrade does. Sources: NautilusTrader fill-models.md; pysystemtrade production.md.
2. **PBO via CSCV on every walk-forward family search, plus DSR with an honest trial count.** Keep a running ledger of variants tried and vault looks, so the trial count is never understated. Sources: Bailey et al.; Harvey and Liu.
3. **Automated look-ahead and warm-up tests in the mutation suite.** Recompute decisions on truncated history and with varied warm-up lengths, and assert they are identical. Source: Freqtrade's lookahead-analysis and recursive-analysis method.
4. **A self-halting kill switch and alerting.** Cancel all orders and freeze on abnormal order rate, rejects, balance mismatch, a capital jump of more than X%, or a data spike. Add an external heartbeat to the phone, and make sure alerts are acted on (the Knight lesson). Sources: SEC 2013-222; pysystemtrade.
5. **Fail-closed startup reconciliation.** Missing data is not "flat". Query an unknown order outcome rather than assuming it. Source: NautilusTrader reconciliation.md and live.md.
6. **Predefined live kill and demotion bands.** Base them on live-versus-expected tracking error and drawdown against the envelope, written before money moves, with "no verdict yet" not counting as a pass. Sources: QuantMemo; Halley Tech; Quantreo.
7. **CI that runs the full test and mutation suite on every commit, and seeds and data hashes recorded in RESULTS.** Sources: Freqtrade random-state; NautilusTrader random_seed.
8. **Key and host hardening.** A trade-only key with withdrawals disabled, an IP allowlist (which may justify a static-IP VPS), secrets outside backups, and a backup machine or documented restore. Sources: CCXT; WhiteBIT; pysystemtrade.
9. **Discipline on costs and turnover.** Keep expected costs under one-third of the pre-cost edge and cap turnover. At $56 this matters more than any new signal. Source: Carver, secondary.
10. **Research hygiene.** Generate ideas from economic rationale, not by mining backtests. Recalibrate rarely, and reject small "significant" improvements that add complexity. Sources: López de Prado ch. 11; Carver.

### Gaps
- Retail post-mortem sources are blogs, vendors and anecdotes. I found no systematic survey with sample sizes of retail bot failure rates.
- I didn't inspect the bot's code deeply enough to confirm whether paper and live share one decision path, or how DSR is computed (trial count used). These should be verified in the codebase before the report claims them.
- Couldn't verify CEX.IO-specific API security features or minimum order sizes and fee tiers (no CEX.IO docs reachable).
