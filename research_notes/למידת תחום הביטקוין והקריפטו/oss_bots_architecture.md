# Architecture and safety features of open-source and commercial trading bots: what to copy for automatic rule enforcement

Scope: Freqtrade, Hummingbot, NautilusTrader, Jesse, OctoBot, Lean/QuantConnect, vectorbt/Backtrader, and the commercial platforms 3Commas, Pionex, Cryptohopper and Bitsgap. The questions: how they structure risk engines, protections, order state, recovery, monitoring and learning, and what this bot should adopt, with automatic rule enforcement (V0.11 item 1) first.

How to read the grades. **[doc]** marks a verified fact about what a piece of software does, read in this session from its own code or documentation. It says nothing about whether the feature makes money. Claims about efficacy (profit, risk reduction, fewer incidents) carry the charter's grades: **[E]** out-of-sample or replicated evidence, **[P]** partial, in-sample or single-source, **[N]** tested and failed, **[?]** no evidence (lore or marketing).

Builds on, and does not repeat: `research_notes/ביקורת מלאה של הבוט והמערכת/web_reliability_architecture.md` (Nautilus reconciliation, the Freqtrade loop, the Hummingbot order tracker, FIA and Knight, Hypothesis stateful tests, config safety) and `research_notes/מחקר תחרותי לפי המטרה/competitive_landscape.md` (feature inventory, the grid evidence, the 3Commas key leak). Claims taken from those notes are marked "(prior note, not re-fetched)".

Access limits in this session:
- The shared WebSearch budget was already used up at this researcher's first query, so no web search was run.
- Every host outside GitHub, PyPI and trade.cex.io was blocked: hummingbot.org, quantconnect.com, arxiv.org, cftc.gov, eur-lex.europa.eu, freqtrade.io, jesse.trade, octobot.cloud, 3commas.io, pionex.com, bitsgap.com, cryptohopper.com, sec.gov, fia.org and coindesk.com.
- So the primary sources are the projects' own code and docs on GitHub, Jesse's PyPI page and the CEX.IO Spot API docs. The commercial platforms and the retail-performance literature could not be read directly (see the Gaps under Q5).

## Q1. Risk engines and pre-trade checks (NautilusTrader RiskEngine, Freqtrade protections, Hummingbot kill switch, Lean risk models)

### Takeaway
The mature designs split risk control into three layers:
1. A **synchronous pre-trade gate** that every new or modified order must pass, and that only cancels and queries bypass (Nautilus RiskEngine).
2. A **trading-state machine** that narrows what is allowed: ACTIVE, then REDUCING (only exposure-reducing orders), then HALTED (cancels only).
3. **Declarative, time-boxed protections or locks** driven by outcomes: loss streaks, drawdown, cooldown (Freqtrade), per-controller and global drawdown stops (Hummingbot), and a portfolio drawdown liquidate-and-reset (Lean).

None of these projects publishes evidence that its protections improve returns. Freqtrade says outright that the parameters must be tuned per strategy. The value is in *enforcement*, not alpha. Drawdown brakes on the core have already failed here [N], so any lock belongs on sleeves and on operational failures, not on the V7ns core.

### Cited Findings
**NautilusTrader RiskEngine (the cleanest pre-trade gate)** [doc]
- "The `RiskEngine` is a component of each Nautilus system, including backtest, sandbox, and live environments." It sits on the submit and modify path, and orders released by the order emulator also pass through it. **Cancel and query commands bypass it.** — [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- Checks (unless bypassed): price and trigger-price precision, positive prices, quantity precision and min/max, GTD not already expired, reduce-only must not increase the position, engine-level `max_notional_per_order` plus the instrument's min/max notional, **cash-account balance impact**, submit and modify **rate limits**, trading-state restrictions, and funding and position-reducing checks. The reducing checks count quantity already reserved by other reduce-only orders. — [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- TradingState semantics:
  - `ACTIVE`: normal operation.
  - `REDUCING`: "only eligible individual reduce-only submissions, cancels, and queries"; order lists and modifications are denied. A submission must oppose the position side and must not exceed the position quantity.
  - `HALTED`: "cancels and queries only".
  - HALTED also denies released emulated orders, *including protective stops*.
  - [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- A failed check produces an `OrderDenied` (or `OrderModifyDenied`) event with a standardized code such as `RATE_LIMIT_EXCEEDED`, `TRADING_HALTED`, `TRADING_STATE_REDUCING`, `REDUCE_ONLY_WOULD_INCREASE_POSITION` or `NOTIONAL_EXCEEDS_MAX_PER_ORDER`. The denied order never reaches the venue. — [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- Warnings on the same page:
  - `bypass` disables the checks, and trading state is then not enforced.
  - "Duplicate-fill and overfill handling can hide discrepancies. Use reconciliation to detect them."
  - Use distinct `AccountId`s per execution account, because shared ids can merge unclaimed positions.
  - [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- Execution algorithms (a native Rust TWAP) route ExecAlgorithm → RiskEngine → ExecutionEngine → client, so child orders are risk-checked one by one. — [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)

**Freqtrade protections (declarative locks)** [doc]
- Protections "temporarily stop trading for either one pair, or for all pairs." End times "are rounded up to the next candle to avoid sudden, unexpected intra-candle buys." Protections "are evaluated in the sequence they are defined." Common parameters: `stop_duration[_candles]`, `lookback_period[_candles]`, `trade_limit`, `unlock_at`. — [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md)
- The four protections:
  - **StoplossGuard**: if `trade_limit` stop-loss exits with negative profit happen within the lookback, trading stops. The lock is global unless `only_per_pair`. `required_profit` defaults to 0.0.
  - **MaxDrawdown**: locks after the drawdown of trades closed in the lookback exceeds `max_allowed_drawdown`. `calculation_mode` defaults to the legacy `"ratios"`; `"equity"` (peak to trough on the equity curve) "is recommended", and "ratios" "can differ from account-level drawdown when position sizing changes over time".
  - **LowProfitPairs**: locks a pair whose profit ratio over the lookback is below `required_profit`.
  - **CooldownPeriod**: a per-pair lock after any exit; it "will never lock all pairs globally".
  - [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md)
- The docs warn: "Not all Protections will work for all strategies, and parameters will need to be tuned for your strategy to improve performance." Backtests include protections only with `--enable-protections`. — [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md). Efficacy: [?]. No published evidence was found.

**Freqtrade per-trade veto and sizing hooks** [doc]
- `confirm_trade_entry` returns False to "abort a trade entry at the latest second". `confirm_trade_exit` can veto exits, but the docs warn it "can prevent stoploss exits, causing significant losses". — [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md)
- `custom_stake_amount`: returning 0 or None blocks the trade. **If the code raises an exception, the bot falls back to `proposed_stake`** (fail-open). Values outside min/max stake are *clamped*, not rejected. — [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md)
- `adjust_trade_position` (DCA and partial exits) runs every throttle cycle (default 5 s), "loose logic can trigger repeated orders". `max_entry_position_adjustment` defaults to -1, meaning unlimited. The stop-loss stays anchored to the initial price. — [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md)

**Hummingbot kill switch and V2 drawdown controls** [doc]
- The kill switch checks `calculate_profitability()` every 10 s (`self._update_interval = 10.0`). It stops when profitability reaches the configured rate on *either* side: a loss threshold, or a positive threshold acting as a take-profit stop. On trigger it logs, notifies, and calls `trading_core.shutdown()`. Whether shutdown cancels open orders is not visible in that file. — [hummingbot kill_switch.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/core/utils/kill_switch.py)
- `v2_with_controllers.py` drawdown controls:
  - **Global**: `max_global_drawdown_quote` sums PnL across controllers, tracks the peak, and stops the whole application on breach.
  - **Per controller**: `max_controller_drawdown_quote` tracks each controller's peak PnL. On breach it calls `controller.stop()` and stops only executors that are "active and not yet trading". Executors already holding a position run to completion.
  - Drawdown-exited controllers go into a set so they are **not auto-restarted**.
  - A per-controller `manual_kill_switch` stops the controller *and all its executors, including trading ones*.
  - [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py)
- PositionExecutor's `TripleBarrierConfig`:
  - Fields: `stop_loss`, `take_profit`, `time_limit` and an optional trailing stop (activation price plus delta).
  - Barriers are positive distances from entry.
  - Stop-loss and time-limit exits **must be market orders**, because they "have to close the position at any price".
  - The default entry is LIMIT and the default take-profit is MARKET.
  - [hummingbot position_executor/data_types.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/position_executor/data_types.py)

**Lean (QuantConnect) risk-management models** [doc]
- The framework ships five risk models: MaximumDrawdownPercentPerSecurity, MaximumDrawdownPercentPortfolio, MaximumSectorExposure, MaximumUnrealizedProfitPercentPerSecurity and TrailingStop. — [Lean Algorithm.Framework/Risk](https://github.com/QuantConnect/Lean/tree/master/Algorithm.Framework/Risk)
- `MaximumDrawdownPercentPortfolio`:
  - Defaults: 5%, `is_trailing=False`.
  - On breach it cancels the insights and returns a zero target for each targeted symbol (liquidate), then **resets its baseline** (`initialised = False`) so investing restarts at the next rebalance.
  - In non-trailing mode the baseline moves only at start-up and after a breach.
  - [Lean MaximumDrawdownPercentPortfolio.py](https://raw.githubusercontent.com/QuantConnect/Lean/master/Algorithm.Framework/Risk/MaximumDrawdownPercentPortfolio.py)
- Efficacy on this bot: the "drawdown brake" on the core was already tested and failed [N] (charter §3). The Lean liquidate-and-reset model is a variant of the same idea and should not be redone on the core.

**Regulatory analogues (prior note, not re-fetched):** FIA calls localized pre-trade controls "the primary tools for preventing inadvertent market activity". It recommends price and size limits "in multiple independent pre-trade components" and a kill switch that disables trading and cancels resting orders. — [FIA 2024 paper](https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf) (prior note; the PDF was not readable there either)

### Inferences
- The best pattern to copy is **one gate, many rules, cancels always allowed**: one `pretrade_check(order, state) -> Allow | Deny(code)` function. Every sleeve, the core, manual orders, the AI supervisor's proposals and the guardian go through it. Cancels and queries never go through it, so a halt can never block its own clean-up. Denials are events with canonical codes, so the rule-bots and the scorecard can count them.
- For this bot the checks are:
  - min order 0.00026 BTC and precision;
  - max notional per order (for example, at most the sleeve budget);
  - USD/BTC balance after the order, including amounts already on hold;
  - submit and modify rate (CEX.IO: 200 points/min per key, see Q2);
  - trading state;
  - a price band against an independent mid (Bitstamp);
  - market-data age.
- **Asymmetric enforcement.** Freqtrade's warning that an exit veto can block stops implies a rule: vetoes and locks may block *risk-increasing* orders freely, but nothing may block a risk-reducing exit, except HALTED during an incident, where only cancels run.
- **Fail closed, not open.** Freqtrade falls back to the proposed stake when the sizing code throws, and it clamps out-of-range stakes. For a real-money bot whose owner demands approval, the opposite is right: an exception or out-of-range size means Deny plus an alert.
- Hummingbot's per-controller drawdown stop in **quote currency (USD)**, with no auto-restart after a drawdown exit, maps directly onto the owner's rule: a sleeve that hit its loss budget stays off until the owner approves a restart.
- Note that Hummingbot's controller stop lets positions that are already trading run on. For this bot, "sleeve stopped" should mean: cancel the sleeve's resting orders, and hand its inventory to the core's exposure target by explicit record. It should not mean a market dump.

### Gaps
- No source gives evidence that any protection (StoplossGuard, cooldown, triple barrier) improves out-of-sample returns. The efficacy claims are all [?].
- Nautilus rate-limit key names and defaults (`max_order_submit_rate`, `max_order_modify_rate`) were not on the page read.
- Hummingbot's `shutdown()` internals, and whether the kill switch cancels resting orders, were not confirmed.
- QuantConnect's own docs (quantconnect.com) were blocked, so the Lean findings come from the source code only.

## Q2. Order state management, reconciliation on restart, event sourcing and idempotency

### Takeaway
All the serious systems treat the venue as authoritative for cash, holdings and open orders, and the local store as authoritative for *intent and ownership*. At start-up, Lean throws away its local cash book and reloads cash, then open orders, then holdings from the broker. *Any* error, including an unsupported asset, fails start-up. Lean also re-syncs cash once a day. Nautilus sends each order command once unless a repeat is provably safe, never claims exactly-once delivery, and dedupes fills by trade id. CEX.IO's own docs confirm that clientOrderId dedup exists but has a bounded, unstated window, and that stop orders do not reserve balance. Both facts change the design.

### Cited Findings
**Lean start-up and daily cash sync** [doc]
- At live start-up: "Zero the CashBook - we'll populate directly from brokerage". Cash is loaded first, then `LoadExistingHoldingsAndOrders`, which loads **open orders before holdings**. Any exception while loading cash, orders or holdings aborts start-up. — [Lean BrokerageSetupHandler.cs](https://github.com/QuantConnect/Lean/blob/master/Engine/Setup/BrokerageSetupHandler.cs)
- An unsupported security in existing holdings is recorded as an error ("Found unsupported security type in existing brokerage holdings"). Since the result is `Errors.Count == 0`, start-up fails. If the portfolio value exceeds the allocation limit by more than 10,000 USD, the code says "block deployment" and throws. — [Lean BrokerageSetupHandler.cs](https://github.com/QuantConnect/Lean/blob/master/Engine/Setup/BrokerageSetupHandler.cs)
- Daily cash sync:
  - Lean syncs once per New York day at or after 07:45, only while connected, with a reentrance guard.
  - It fetches the broker's balances and adds currencies it did not know about.
  - It **overwrites** local amounts with the broker's figures and zeroes currencies the broker does not report.
  - It logs deltas larger than 2% of total portfolio value.
  - Ten seconds later, if a fill happened in the last 20 s, it resets the flag and syncs again ("come back in and reset cash again").
  - [Lean Brokerage.cs](https://github.com/QuantConnect/Lean/blob/master/Brokerages/Brokerage.cs)
- Lean ignores repeated Disconnect/Reconnect messages, so that "a retrying brokerage" does not restart "Lean's recovery window". — [Lean Brokerage.cs](https://github.com/QuantConnect/Lean/blob/master/Brokerages/Brokerage.cs)

**Nautilus execution policies** [doc]
- "NautilusTrader does not guarantee exactly-once delivery for submit, modify, or cancel commands." Submit, modify, cancel and cancel-all are sent **once unless a "safety test" holds**. Read-only and session-token requests may be retried. Even so, some venues (Bybit, OKX, Kraken spot) can see a command twice on a transient failure. — [Nautilus execution/policies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/policies.md)
- Duplicate fills are guarded by `trade_id`. A repeated fill at a new price restates the average without adding quantity. `event_id` is not a universal dedup key. — [Nautilus execution/policies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/policies.md)
- The order is **enqueued for persistence before the execution-client call**, but "enqueue failures are logged without blocking the client call". This is a throughput trade-off. `submission_recovery_policy` defaults to `RetainUnresolved`: no order closes without venue evidence. — [Nautilus execution/policies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/policies.md)
- Managed stop: `manage_stop=False` by default. When True, `stop()` performs a market exit, polling every 100 ms up to 100 attempts, and "reaching it can leave orders or positions outstanding". Stopping a strategy keeps its external order claims "so routing stays stable if it restarts". — [Nautilus strategies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/strategies.md)
- Startup and runtime reconciliation (fail closed, generated reconciliation orders tagged, no close on timeout alone) were covered earlier. — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md) (prior note, not re-fetched)

**Hummingbot executor persistence ("position holds")** [doc]
- `ExecutorOrchestrator` writes every executor through `MarketsRecorder.store_or_update_executor` and drops it from the active set if the write fails.
- Executors that end with exposure become `PositionHold` objects. Ids already processed are kept in a `deque(maxlen=50)` so they are not processed twice. Orders whose client id is already in the hold are skipped.
- On restart, holds are rebuilt from net position rows ("the database only stores net position data, we reconstruct the PositionHold").
- On `stop()`, executors that do not finish within a stall budget are passed to `force_stop_with_position_hold()`.
- [hummingbot executor_orchestrator.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/executor_orchestrator.py)

**CEX.IO Spot API specifics (official docs; trade.cex.io)** [doc]
- clientOrderId dedup:
  - "Spot Trading ... sends status of such an order to the Client in response to the second and subsequent new order requests with the same parameters." Same id with different parameters: "processes only the first order and rejects the second and subsequent".
  - **But:** "if a Client creates more than one order with the same clientOrderId in a significant period of time, an order with the same clientOrderId can be accepted by the system. It's the Client's responsibility to control unique indication of clientOrderIds."
  - `get_my_orders` by clientOrderId can therefore return an *array*.
  - [CEX.IO Spot Trading API docs](https://trade.cex.io/docs/)
  - This refines the prior note, which described the dedup without the time-window caveat.
- **Stop and Stop-Limit orders do not reserve balance**: "Balances for execution of Stop and Stop Limit order are NOT locked on Client's account ... In case Client's account would not have enough balance ... when market price reaches Stop Price - such order would be rejected". — [CEX.IO docs](https://trade.cex.io/docs/)
- Other order rules:
  - By default a client may have at most **20 active taker orders**; beyond that, orders are rejected with "Too many active orders".
  - Market orders allow only IOC.
  - GTD orders expire at `ExpireTime`.
  - [CEX.IO docs](https://trade.cex.io/docs/)
- When a request's response is lost: "Client should take necessary actions to find out the result of such actions (for example, Client should request account status or request transactions history)". — [CEX.IO docs](https://trade.cex.io/docs/)
- Cancel-all and API limits:
  - `do_cancel_all_orders` costs 5 points and needs Trade permission. Since 2025-07-11 it takes an optional `accountIds` to cancel only on chosen sub-accounts.
  - `get_my_orders` costs 5 points.
  - Private rate limit: 200 points/min per key, "cumulative for API calls made via different protocols (REST & WebSocket)".
  - Up to 5 API keys and 5 sub-accounts by default. IP whitelisting per key is available.
  - [CEX.IO docs](https://trade.cex.io/docs/)
- Dead-man switch: a keyword scan of the full docs page (about 1.5 MB HTML) found **no cancel-on-disconnect, dead-man or cancel-after endpoint**. The only automatic cancellation described is during maintenance ("may cancel all active Client's orders"). The WebSocket closes after 10 s without client messages. — [CEX.IO docs](https://trade.cex.io/docs/)

### Inferences
- Copy Lean's **start-up order**: venue cash first, then open orders, then holdings. Any unexplained item fails start-up into HALTED, not a silent skip. Combine this with Nautilus's fail-closed rule from the prior note.
- Copy Lean's **daily cash sync**, but change the action: Lean overwrites and logs, while this bot should halt entries and alert when an *unexplained* delta exceeds tolerance. Keep the "re-sync if a fill landed in the last 20 s" race guard.
- Order IDs on CEX.IO must be **globally unique and never reused**, for example a sleeve prefix, a date and a counter persisted *before* sending. Resend with the same id only *promptly*. After a long gap, query before any resend, because the dedup window is undocumented.
- Since stop orders reserve nothing, **never treat a resting CEX.IO stop as protection**. Either avoid exchange stops, or add an invariant: free balance ≥ the sum of the needs of resting stops, checked every loop.
- Since CEX.IO has no dead-man switch, the substitutes (prior note) still stand: an external watchdog, GTD expiry on every resting order, and `do_cancel_all_orders` scoped by `accountIds`.
- **Rate budget** (inference from the point costs): polling `get_my_orders` every 5 s costs 60 points/min, 30% of the 200-point budget, and REST and WS share it. The pre-trade gate should keep about 20% headroom for cancels and reconciliation.
- For persistence, Nautilus logs and continues when an enqueue fails. A bot that places a few orders a day can afford the stricter rule: synchronously fsync the intent row, then send. The code base already has `atomicio.py` and fsync calls (grep-level indication). What is missing is an append-only order-event log as the source of truth (competitive note, Part D row 7).

### Gaps
- The exact CEX.IO dedup window ("a significant period of time") is not stated. It can only be measured, carefully and with tiny orders, or asked of CEX.IO support.
- No primary source on OctoBot's or Jesse's restart and reconciliation behaviour was readable. Jesse's live plugin is closed source, and the OctoBot README does not describe it.

## Q3. Strategy isolation, scheduling, per-strategy bots (controllers), dry-run/paper modes and promotion to live

### Takeaway
The architectures converge on **composable strategy units with their own budget, PnL ledger, lifecycle and kill switch**: Hummingbot controllers and executors, Nautilus strategies with order-id tags and instrument claims, Lean's Alpha → Portfolio → Risk → Execution pipeline. All of them ship a paper or dry-run mode on the same code. Every project that comments on it warns that paper trading overstates results, and that only forward testing confirms a strategy. None of them ships an *automated promotion gate*: going from paper to live is left to the user. That gate is where this bot's governance (shadow first, owner approval, 24-hour wait) is already ahead, and where automation would add the most.

### Cited Findings
- Hummingbot V2:
  - A script runs several **controllers**.
  - Each controller spawns executors: position (triple barrier), DCA, grid, TWAP and others.
  - Each controller has its own performance report (realized and unrealized PnL, volume), its own drawdown stop, its own manual kill switch, and an exclusion from auto-restart after a drawdown exit.
  - [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py), [executor_orchestrator.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/executor_orchestrator.py) [doc]
- Nautilus:
  - Each strategy has a `strategy_id` whose last segment becomes the `order_id_tag`, so every order carries its owner.
  - `external_order_instrument_ids` declares which instruments a strategy claims.
  - `on_stop` is recommended for clean-up (cancel orders, close positions, unsubscribe).
  - There are lifecycle handlers `on_degrade` and `on_fault`.
  - [Nautilus strategies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/strategies.md) [doc]
- Lean separates forecasting from sizing from risk from execution. An **Insight** records Direction, Magnitude, Confidence, Period, Weight, SourceModel, ReferenceValue, CloseTimeUtc, Score and EstimatedValue. `Cancel()` and `Expire()` follow the same path. — [Lean Insight.cs](https://github.com/QuantConnect/Lean/blob/master/Common/Algorithm/Framework/Alphas/Insight.cs) [doc]
- Freqtrade's backtester and live differ:
  - Backtest fills "at the requested price (no slippage) as long as the price is within the candle's high/low range".
  - "Stoploss exits happen exactly at stoploss price, even if low was lower."
  - Users "often see more trades with the `stoploss` exit reason" than in dry or live runs.
  - "backtesting will never replace running a strategy in dry-run mode", and "only forward-testing (dry-mode) can really confirm a strategy".
  - Each backtest exports a zip with the strategy and config copies, so results "are reproducible - under the assumption that the same data is available".
  - [Freqtrade backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md) [doc]
- Hummingbot paper trading "may overstate the return" (prior note, search summary). Freqtrade runs dry-run on a separate database (prior note). — [web_reliability_architecture.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md) (prior note, not re-fetched)
- OctoBot: "Always start by running a trading bot in simulation mode and do not engage money before you understand how it works." Strategies are grid, DCA, baskets, TradingView signals and a ChatGPT/Ollama trading mode. Backtesting exists only in "manual" instances, not in the new node mode. — [OctoBot README](https://github.com/Drakkar-Software/OctoBot) [doc]
- Jesse 3.7.5 (Dec 2026):
  - paper trading and multiple accounts, with Telegram/Slack/Discord notifications;
  - a **rule significance test** ("whether an entry rule shows genuine historical edge or could have appeared by chance", against a bootstrap of random entries);
  - Monte Carlo by trade-order shuffling and candle-based resampling;
  - Optuna+Ray optimisation, an ML gather → train → `ml_predict` pipeline, and an MCP server for AI assistants.
  - [Jesse on PyPI](https://pypi.org/project/jesse/) [doc]
- vectorbt's README showcases "Test 10,000 dual-SMA window combinations" and "1,000 random strategies". It shows `fees=0.001` but documents no slippage parameter in the README and gives **no overfitting warning** beyond a generic disclaimer. Cross-validation tutorials are a PRO feature. — [vectorbt README](https://github.com/polakowo/vectorbt) [doc]

### Inferences
- Per-sleeve isolation should exist **at three levels**:
  1. Code: one controller object per sleeve with its own budget, ledger, state (ACTIVE/REDUCING/HALTED/SHADOW) and kill switch.
  2. Order ids: a sleeve prefix on every clientOrderId, so reconciliation can attribute any venue order.
  3. Optionally the venue: one CEX.IO sub-account per sleeve. CEX.IO allows 5, and `do_cancel_all_orders` with `accountIds` kills one sleeve without touching the core.
- Sub-account isolation pays only when each sleeve can still place at least 2-3 minimum orders. With a minimum of 0.00026 BTC (about 13-25 USD), an 85 USD account cannot fund the core plus even one sub-account sleeve properly. At 250 USD one sleeve is borderline; at 1,000 USD three or four sleeves fit.
- Adopt Lean's Insight as the **prediction ledger schema**. Every forecast from any model (HAR volatility, magnitude, board) is stored with direction or magnitude, horizon, confidence, source and reference value, then scored at close against the base rate. This directly serves the charter's "prediction science" goal (calibration, forecast combination).
- **Automated promotion gate** (no OSS project has one): `SHADOW → TINY_LIVE → LIVE`. Each step is a pre-registered criterion evaluated by a rule-bot: minimum N forward days, a paper-vs-live fill-parity check, DSR and Holm counted. Each step also needs the owner's approval and the 24-hour wait. A drawdown exit demotes the sleeve to SHADOW, and only the owner can re-promote it.
- Fast vectorised engines (vectorbt) would make sweeps cheap on a 4 GB PC. Exactly that cheapness is the overfitting risk. Any such engine must write every trial to the existing trial register.

### Gaps
- No OSS project's docs describe an automatic paper-to-live promotion rule, so this design is original and untested.
- Whether Lean still computes insight scores (QuantConnect wound down Alpha Streams) could not be confirmed from Insight.cs, and the docs were blocked.

## Q4. Monitoring, alerting, self-repair, telemetry and continuous learning

### Takeaway
Self-repair in mature bots is narrow and explicit:
- re-sync from the venue (Lean daily cash sync, Nautilus continuous reconciliation);
- restart from persisted state (Hummingbot position holds, Nautilus crash-only design);
- stop rather than guess (fail closed);
- for learning systems, **model expiry** (FreqAI refuses predictions from models older than a limit) plus persisted prediction history.

FreqAI's own docs call online "continual learning" naive and overfitting-prone. Its **Dissimilarity Index** abstains when today's inputs lie outside the training feature space, which is a concrete "know when you don't know" mechanism.

### Cited Findings
- FreqAI live:
  - `live_retrain_hours` sets the retraining cadence.
  - `expired_hours`/`expiration_hours` stops predictions from models "older than that number of hours"; the page names this setting inconsistently.
  - While a new model trains, the bot keeps using "the most recently trained model".
  - Predictions persist to `historic_predictions.pkl` "so they survive a crash or config change".
  - With many pairs trained in sequence, "the oldest model will be over 4 hours old".
  - `continual_learning` is "a naive approach to incremental learning" with "a high probability of overfitting/getting stuck in local minima".
  - Features must not look ahead, because feature definitions run once on the whole training range.
  - [Freqtrade freqai-running.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-running.md) [doc]
- FreqAI outlier handling:
  - **Dissimilarity Index**: a new point's distance to its nearest training point, divided by the mean pairwise training distance. Predictions above `DI_threshold` (1 when enabled) are "thrown out" as low-certainty; "a higher `DI_threshold` means that the DI is more lenient".
  - Also: an SVM outlier extractor, DBSCAN, PCA keeping explained variance ≥ 0.999, noise injection, and exponential `weight_factor` for recent data.
  - [Freqtrade freqai-feature-engineering.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-feature-engineering.md) [doc]. Efficacy: [?]. No out-of-sample evidence is given.
- Freqtrade `recursive-analysis`:
  - It reruns indicators with different `startup_candle_count` values and reports the percentage variance of the last-row values against a full-history benchmark.
  - It exists because "backtests get full historical data, while dry and live runs only get what the exchange provides". Recursive indicators (EMA, RSI) carry history forward.
  - It also runs a simple look-ahead check on indicator values.
  - Limitations: it looks only at the last row, and not at whether decisions change.
  - [Freqtrade recursive-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/recursive-analysis.md) [doc]
- Hummingbot reports performance per controller every `performance_report_interval`. Each report combines a performance dict with `get_custom_info()`. — [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py) [doc]
- Lean de-duplicates connection-state messages so that flapping connections do not keep restarting recovery. — [Lean Brokerage.cs](https://github.com/QuantConnect/Lean/blob/master/Brokerages/Brokerage.cs) [doc]
- Heartbeats, sd_notify, external dead-man monitoring, Telegram control and the Knight alert lesson were covered earlier. — [Freqtrade configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md), [SEC 2013-222](https://www.sec.gov/news/press-release/2013-222) (prior note, not re-fetched)

### Inferences
- Two learning-safety rules are cheap to adopt as rule-bots:
  1. **Stale-model guard**: any model output older than its declared expiry gets weight 0 and an alert.
  2. **Prediction history persisted append-only**, so the forward record survives restarts and upgrades. It feeds the Insight-style ledger (Q3).
- A **novelty/abstention flag**, a DI-style distance of today's feature vector from the training set, is worth recording for every decision from now on (record-only, weight 0). Whether it *conditions* V7ns's edge can be screened on history (H5). It differs from the failed regime switcher: it does not swap mechanisms, it only flags low-confidence days.
- **Warm-up invariance** is a self-check the bot can run on itself (H4). If the live process computes the core signal from a shorter history window than the research code, decisions can silently differ. Freqtrade built a tool for exactly this class of bug.
- **Crash-loop guard** (from the Freqtrade incident in Q5): if the process restarts more than N times in M minutes, start in HALTED and push an alert. Grep-level check: no `crash`/`restart_count` logic was found in `app/`.

### Gaps
- No project publishes measured reliability metrics (uptime, incident rates), so the value of each monitoring feature cannot be quantified.
- Nautilus telemetry and metrics export were not read.

## Q5. Known failure modes and incidents; evidence on retail bot performance (grid/DCA)

### Takeaway
The public issue trackers show the same failure classes again and again:
- bot-versus-exchange position mismatches;
- fills attached to the wrong trade during order recovery, ending in a crash loop;
- orders accepted by the exchange during a network outage that are then never tracked;
- a closing order whose fill is missed;
- user streams that never recover after reconnecting;
- delisting with an open trade;
- re-processing filled orders that overwrites persisted data.

These are *state* bugs, not strategy bugs. On performance, no independent study of retail grid or DCA bot outcomes was found or readable in this session. The prior evidence stands: plain grids have zero expected value without trend insight, the dynamic-grid preprint result is a backtest, and this repo's 72 ladder variants failed out of sample. DCA with safety orders is averaging down (a martingale-like position build-up): it has a high win rate by construction and exposure to large losses.

### Cited Findings
**Incidents (issue titles; title-level reading only)** [doc]
- Freqtrade:
  - #13399 (closed 2026-08-03) "order recovery can attach a preceding stoploss fill to a new reversed trade and crash-loop";
  - #13358 (2026-07-23) "Discrepancy between bot and exchange in a trade";
  - #11570 (2025-03-28) "The position on the web is inconsistent with that on the exchange";
  - #11414 (2025-02-22) "cannot recover from delisting of a pair while it has an open trade";
  - #13523 (2026-09-02) "Repeated filled-order processing overwrites persisted funding fee with zero";
  - #12610 (2025-12-13) Binance Futures stop-loss orders failing after a mandatory API migration;
  - #12680 (2026-01-02) stop-loss trades never assigned fees.
  - [Freqtrade issues (Bug, "stoploss on exchange")](https://github.com/freqtrade/freqtrade/issues?q=is%3Aissue%20label%3ABug%20stoploss%20on%20exchange)
- Hummingbot:
  - #8457 (closed 2026-11-25) "v2 strategy orders accepted by the exchange are dropped during a network outage, leaving an untracked position";
  - #7503 (2025-07-15) a closing position executor misses a filled sell market order;
  - #7590 (2025-06-13) a user stream that "never recovers after a sudden network reconnection";
  - #8305 (2026-08-03) budget validation treats close orders as opens;
  - #7996 (open, 2026-02) hanging orders not cancelled.
  - [Hummingbot issues (bug, "balance order")](https://github.com/hummingbot/hummingbot/issues?q=is%3Aissue%20label%3Abug%20balance%20order)
- Earlier: the Hummingbot PositionExecutor lost a close-order identity before a late fill (third-party write-up), and the 3Commas leak of about 100,000 users' API keys (Dec 2022) led to an estimated 15-22 million USD of unauthorised trades. — [dev.to](https://dev.to/scarab-systems/scarab-diagnostic-suite-field-test-030-hummingbot-close-order-lifecycle-boundary-3p30), [CoinDesk](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database) (prior notes, not re-fetched)

**Retail grid/DCA performance**
- Grids: "a plain grid has zero expected value without insight into the trend (even before fees)". The "dynamic grid" beats holding in 2021-2024 minute backtests, a preprint read via a summary. [P] in-sample, not independently replicated. — [arXiv 2506.11921 via IDEAS](https://ideas.repec.org/p/arx/papers/2506.11921.html) (prior note, not re-fetched)
- This repo: 72 ladder/grid variants at 0% fee; 3 passed the in-sample screen and none survived the held-out year. [N] — `research_notes/מחקר תחרותי לפי המטרה/competitive_landscape.md`, Part B (prior note)
- Pionex publishes formulas for displayed annualised returns, not user outcomes. "No independent statistics of Pionex or Binance grid users' outcomes exist" (prior search). [?] — [Pionex help center](https://intercom.help/pionex/en/articles/15500905-grid-trading-bot-faq) (prior note, summary)
- Retail base rate: 97% of Brazilian day traders who persisted for more than 300 days lost money. Not bot-specific. — [Chague, De-Losso, Giovannetti via IDEAS](https://ideas.repec.org/p/fgv/eesptd/525.html) (prior note)
- DCA mechanics in OSS:
  - Freqtrade's `adjust_trade_position` implements DCA (safety orders). Unlimited adjustments are the default. The stop-loss stays anchored at the initial entry, extra entries do not count toward `max_open_trades`, and backtests adjust at most once per candle, "so results may differ from live". — [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md) [doc]
  - OctoBot and Hummingbot (DCAExecutor) ship DCA modes. — [OctoBot README](https://github.com/Drakkar-Software/OctoBot), [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py)
  - Efficacy claims for DCA bots: [?]. No study was readable.

### Inferences
- Every incident class above should become a test case in the bot's fake-venue / property-based suite. That suite was proposed in the prior note, and these are real-world seeds for it:
  1. an order accepted while the network is down;
  2. a fill arriving for a trade the strategy has closed;
  3. a reconnect that never resumes streaming;
  4. a filled order processed twice;
  5. an asset or pair becoming untradeable with an open position;
  6. a restart loop.
- The most expensive retail-bot failure on record (the 3Commas leak) was a *custody and key* failure, not a strategy failure. This bot's local, trade-only keys are already the right side of that. IP whitelisting per key, which CEX.IO offers, is the cheap remaining step.
- DCA with safety orders is the one popular retail-bot family not yet tested here. It is cheap to screen (H1) and should be expected to fail on a risk-adjusted basis, because it is an averaging-down position build-up with a hard cap set only by the number of safety orders. At 85 USD the 0.00026 BTC minimum allows only about 3-6 orders in total, so the structure cannot even be built properly below about 250 USD.

### Gaps
- The CFTC advisory on AI trading bots, academic studies of retail bot outcomes, and the 3Commas/Pionex/Bitsgap/Cryptohopper product docs could not be read (hosts blocked; search budget used up). The commercial-platform rows therefore rest on the prior notes' summaries only.
- The issue findings come from titles on one page of results each. Root causes and fixes were not read.

## Q6. What this bot lacks and what to adopt for automatic rule enforcement (V0.11)

### Takeaway
Grep-level reading of `BTC_Bot_Live/app` (not a code audit) shows the bot already has a kill switch, halts, a guardian that cancels buys, an authority that shrinks buys, a market-state machine (`statemachine.py`: data_degraded/dislocated/crash, record-only by default), a cancel-all path, sub-account handling, fsync'd atomic writes and GTD orders. What the OSS designs suggest is missing is *unification*:
1. one pre-trade gate with canonical denial codes;
2. an explicit system- and sleeve-level ACTIVE/REDUCING/HALTED/SHADOW state;
3. declarative, time-boxed protections that are also simulated in backtests;
4. per-sleeve USD loss budgets with no auto-restart;
5. a start-up and daily venue-truth sync that fails closed;
6. a crash-loop guard;
7. a stale-model guard and a prediction ledger;
8. an automated, owner-approved promotion gate.

### Cited Findings
- One gate, with only cancels and queries bypassing it — [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- Declarative locks, rounded to the next candle, evaluated in order, and simulated in backtests by flag — [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md)
- Per-controller quote-currency drawdown, no auto-restart, manual kill switch per controller — [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py)
- Start-up venue truth with fail-on-error; daily cash sync — [Lean BrokerageSetupHandler.cs](https://github.com/QuantConnect/Lean/blob/master/Engine/Setup/BrokerageSetupHandler.cs), [Lean Brokerage.cs](https://github.com/QuantConnect/Lean/blob/master/Brokerages/Brokerage.cs)
- Model expiry and persisted predictions — [Freqtrade freqai-running.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-running.md)
- Prediction object schema — [Lean Insight.cs](https://github.com/QuantConnect/Lean/blob/master/Common/Algorithm/Framework/Alphas/Insight.cs)
- Grep results in `app/` this session:
  - matches for `kill_switch` (livebot.py), `HALTED|halted` (5 files), `cancel_all|do_cancel_all_orders` (3 files), `fsync` (11 files), `GTD|expireTime` (6 files), `telegram` (6 files);
  - **no matches** for `max_notional`, `reduce_only|REDUCING`, `rate_limit`, `crash loop|restart_count`, `lock_until`, or the Telegram `getUpdates` (inbound commands).
  - The only "pre-trade" match is a depth-based order-splitting check in `execution.py`.
  - (local code, grep only)

### Inferences
- The rule-enforcement design for V0.11 can be expressed as **rules as data, enforced at three choke points**:
  1. **Order choke point**: the pre-trade gate. Money rules: size, balance, rate, price band, data age, state.
  2. **State choke point**: the TradingState and per-sleeve controller states. Lifecycle rules: shadow-first, 24-hour wait for risk-increasing changes, no auto-restart after a loss-budget exit.
  3. **Change choke point**: CI and dev rule-bots. Development and research-hygiene rules:
     - warm-up invariance and look-ahead checks on any signal change;
     - every backtest written to the trial register with a code and config hash, as Freqtrade's export zip does;
     - PREREG committed before a run.
- Each rule should have an id, a scope (system or sleeve), a check, an action (deny, reduce, halt, alert) and a counter. The scorecard can then report "rules enforced / violations blocked" as a measurable 8/10 criterion.

### Gaps
- This is a grep-level gap list, not an audit. Several mechanisms may exist under other names. The V0.11 designer should confirm each against the code before building.

## Candidate hypotheses

| id | idea | source(s) | evidence grade | requires | testable now on charter data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| oss_bots_architecture-H1 | DCA "safety-order" sleeve (3Commas/Freqtrade `adjust_trade_position` style): base order, then N averaging-down buys at fixed % steps with volume scaling, exit at a fixed % above the average cost | [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md); [OctoBot README](https://github.com/Drakkar-Software/OctoBot); 3Commas product (docs not readable) | [?] (vendor claims only; adjacent grid family [N]) | none (spot); ≥250 USD for ≥3 levels given the 0.00026 BTC minimum | yes | Bitstamp 5-min bars 2014-2025. Parameters fixed before the run (e.g. 3-5 safety orders, 2% step, ×1.5-2 volume, 1.5% take-profit). 0% fee plus a 0.25% taker stress. Minimum order enforced at 85/250/1,000 USD. Metrics: CAGR, MaxDD, CVaR 5%, capital-days locked, worst deal. Benchmark: hold, and the core+sleeve blend vs V7ns alone. Pass: blend ΔSharpe > 0 with Holm p < 0.05 in walk-forward, CVaR no worse than V7ns, CAGR ≥ V7ns − 1 pt; then forward shadow. Expected: fail |
| oss_bots_architecture-H2 | Protection locks on **sleeves** (not the core): Freqtrade StoplossGuard/LowProfit/Cooldown and a Hummingbot-style per-sleeve peak-PnL drawdown stop in USD with no auto-restart | [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md); [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py) | [?] (Freqtrade: "parameters will need to be tuned"; the core drawdown brake is [N]) | none | yes (with the existing harvest-ladder simulator) | Bitstamp minutes, the ladder variants of the zero-fee study, 3 lock rules fixed in advance (e.g. 3-day lock after 2 losing round trips in 2 days; 1-day cooldown after any exit; stop at 5% of the sleeve budget below its PnL peak). Metrics: sleeve PnL, CVaR, MaxDD, lock days. Benchmark: the same sleeve without locks. Pass: CVaR improves ≥ 20% with PnL not lower by > 10% in walk-forward, all 3 rules counted in the family (Holm) |
| oss_bots_architecture-H3 | Time-limit barrier for sleeve inventory (Hummingbot triple-barrier `time_limit`): after T hours a sleeve position is handed to the core target or exited, so capital is not stuck | [hummingbot position_executor/data_types.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/position_executor/data_types.py) | [?] | none | yes | Bitstamp minutes with the ladder simulator, T ∈ {24, 72, 168 h} fixed in advance. Metrics: capital-days stuck, sleeve PnL, peak inventory. Benchmark: ladder without a time barrier, and V7ns for the blend. Pass: stuck capital-days −30% with PnL not lower beyond its bootstrap CI |
| oss_bots_architecture-H4 | Warm-up (recursive) invariance: V7ns and sleeve decisions computed from the history length the live process loads equal those computed from full history | [Freqtrade recursive-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/recursive-analysis.md) | [P] (documented bug class; untested here) | none | yes | Bitstamp daily + `cm_btc.csv`. Recompute V7ns daily exposure on 2024-2026 with warm-ups of 100, 200, 400, 800 days and full history. Metrics: share of days with \|Δexposure\| > 0.5 pp, number of decision flips. Benchmark: full-history V7ns. Pass: zero flips and \|Δ\| < 0.5 pp at the live loader's warm-up length; otherwise a bug to fix |
| oss_bots_architecture-H5 | Novelty abstention (FreqAI Dissimilarity Index): when today's feature vector is far from all past training points, V7ns's edge over hold is smaller, so blend toward the base exposure | [Freqtrade freqai-feature-engineering.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-feature-engineering.md) | [?] (feature only; close to the failed regime switcher, but abstains instead of switching) | none | yes | `cm_btc.csv` (MVRV, flows, hashrate) plus price features 2014-2025. DI computed only from past data (expanding window). Metric: V7ns minus hold daily return on top-DI-decile vs other days (stationary block bootstrap), then the rule "halve the deviation from base when DI > past q90". Benchmark: V7ns, hold. Pass: Holm p < 0.05 in walk-forward, positive in ≥ 2 of 3 sub-periods, DSR counted. Prior: low |
| oss_bots_architecture-H6 | Simulator fill-optimism audit: research results for sleeves survive a conservative fill rule (Freqtrade's documented "fill if touched, stop exactly at the stop price" assumptions are optimistic) | [Freqtrade backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md); Hummingbot paper-trade warning (prior note) | [P] (vendor admits the bias; size unknown here) | none (CEX.IO bid/ask `alt_day` where available) | yes | Bitstamp/Binance minutes. Re-run any sleeve that passed a screen with (a) touch = fill, (b) trade-through by ≥ 1 tick, (c) next-bar fill. Metric: PnL gap and sign stability. Benchmark: the sleeve as currently simulated. Pass: the sign and a ≥ 50% share of the edge survive (b) and (c); otherwise downgrade the finding |
| oss_bots_architecture-H7 | Random-timing significance of V7ns (Jesse rule-significance test): V7ns timing vs a bootstrap of random-timed positions with the same exposure-days and holding-period distribution | [Jesse on PyPI](https://pypi.org/project/jesse/) | [P] (implemented tool; standard permutation logic) | none | yes | Bitstamp daily 2014-2025 (and walk-forward folds). 10,000 random-timing strategies matched on exposure and holding durations. Metric: V7ns Sharpe percentile. Benchmark: the random-timing base rate. Pass: > 97.5th percentile after Holm across the family; coordinate with the methodology notes to avoid double-counting trials |
| oss_bots_architecture-H8 | Paper-vs-live fill parity as a promotion criterion: the shadow (SimVenue) twin of each real sleeve order predicts its fill, fill rate and markout within tolerance | [Freqtrade backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md) ("only forward-testing ... can really confirm"); Hummingbot paper overstates (prior note) | [P] | forward data | no | From 2026-12-13 forward, pair each real order with its shadow twin. Metrics: fill-rate gap, 5/60-min markout gap, PnL gap per trade. Benchmark: zero gap. Pass: 95% CI of the gap includes 0, or the gap is < 10% of the sleeve's expected edge, before any promotion |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| oss_bots_architecture-R1 | One pre-trade gate (`pretrade_check`) for every order source (core, sleeves, manual, AI proposals). Checks: min order and precision, max notional per order, balance after order incl. holds, submit/modify rate, price band vs Bitstamp mid, data age, trading state. Canonical denial codes logged and counted. Cancels and queries always bypass it | safety / architecture | [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md) |
| oss_bots_architecture-R2 | Explicit TradingState at system and sleeve level: ACTIVE / REDUCING (only exposure-reducing orders) / HALTED (cancels only) / SHADOW. Every halt in the code maps onto one of them; the UI and alerts show the state and its reason | safety / architecture | [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md) |
| oss_bots_architecture-R3 | Asymmetric enforcement: vetoes and locks may block risk-increasing orders, never risk-reducing exits (except HALTED). Sizing exceptions and out-of-range sizes deny and alert (fail closed), unlike Freqtrade's fall back to the proposed stake and clamping | safety | [Freqtrade strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md) |
| oss_bots_architecture-R4 | Per-sleeve controllers: own budget, realized/unrealized PnL ledger in USD, peak-PnL loss budget, manual kill switch. A loss-budget exit is never auto-restarted and needs owner approval | safety / governance | [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py) |
| oss_bots_architecture-R5 | Protections as declarative config (loss-streak lock, equity-mode drawdown lock, cooldown), end times rounded to the next bar, evaluated in order, and simulated identically in research runs. Use them for sleeves and operational faults, not the core (the core brake is [N]) | safety / research parity | [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md) |
| oss_bots_architecture-R6 | Start-up venue truth: reload cash, then open orders, then holdings from CEX.IO. Any unexplained item fails start-up into HALTED with an alert | reliability | [Lean BrokerageSetupHandler.cs](https://github.com/QuantConnect/Lean/blob/master/Engine/Setup/BrokerageSetupHandler.cs) |
| oss_bots_architecture-R7 | Daily (and post-incident) cash sync with a race guard (re-sync if a fill landed in the last 20 s). Unexplained delta beyond tolerance → halt entries and alert, rather than Lean's silent overwrite | reliability | [Lean Brokerage.cs](https://github.com/QuantConnect/Lean/blob/master/Brokerages/Brokerage.cs) |
| oss_bots_architecture-R8 | CEX.IO order-id discipline: globally unique, never-reused clientOrderIds with a sleeve prefix, persisted (fsync) before sending; prompt resend only; query first after a gap (dedup window undocumented). Watch the 20-active-taker-order cap | reliability / execution | [CEX.IO docs](https://trade.cex.io/docs/) |
| oss_bots_architecture-R9 | Never rely on CEX.IO stop or stop-limit orders as protection (no balance is reserved; they can be rejected at trigger). If used, add the invariant "free balance ≥ needs of resting stops" | safety / execution | [CEX.IO docs](https://trade.cex.io/docs/) |
| oss_bots_architecture-R10 | Send-once retry policy: submit/modify/cancel are never blindly retried; reads may be; fills deduped by trade id; unknown outcomes resolved by query (CEX.IO: "request account status or ... transactions history") | reliability | [Nautilus execution/policies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/policies.md); [CEX.IO docs](https://trade.cex.io/docs/) |
| oss_bots_architecture-R11 | Rate-limit budget in the gate: 200 points/min per key, shared by REST and WS; get_my_orders and cancel-all cost 5 each. Keep ≥ 20% headroom for cancels and reconciliation; use a separate read-only key for the UI and research processes (CEX.IO allows 5 keys) | reliability / security | [CEX.IO docs](https://trade.cex.io/docs/) |
| oss_bots_architecture-R12 | Venue-level sleeve isolation via CEX.IO sub-accounts (up to 5) plus `do_cancel_all_orders` with `accountIds`, once the account is ≥ about 1,000 USD (each sleeve needs ≥ 2-3 minimum orders). Below that, isolate by order-id prefix and ledger only | architecture / deposits | [CEX.IO docs](https://trade.cex.io/docs/) |
| oss_bots_architecture-R13 | "Stop sleeve" semantics: cancel resting orders, then turn leftover inventory into an explicit hand-off record to the core target (Hummingbot "position hold"), never a market dump. Verify flat or handed off afterwards (Nautilus warns a managed stop can leave orders outstanding) | architecture / money path | [hummingbot executor_orchestrator.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/executor_orchestrator.py); [Nautilus strategies.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/strategies.md) |
| oss_bots_architecture-R14 | Crash-loop guard: more than N restarts in M minutes → start in HALTED and push an alert (Freqtrade #13399 crash-looped during order recovery) | self-repair | [Freqtrade issues](https://github.com/freqtrade/freqtrade/issues?q=is%3Aissue%20label%3ABug%20stoploss%20on%20exchange) |
| oss_bots_architecture-R15 | Turn the public incident classes into fake-venue/property tests: order accepted during an outage, fill for a closed trade, a reconnect with no stream, a fill processed twice, a pair halted with an open position, a restart loop | testing | [Hummingbot issues](https://github.com/hummingbot/hummingbot/issues?q=is%3Aissue%20label%3Abug%20balance%20order); [Freqtrade issues](https://github.com/freqtrade/freqtrade/issues?q=is%3Aissue%20label%3ABug%20stoploss%20on%20exchange) |
| oss_bots_architecture-R16 | Dev rule-bots in CI: warm-up invariance and look-ahead checks on any change to signal code; every research run exported with code and config hash and data range (Freqtrade's reproducibility zip) into the trial register | development process / research hygiene | [Freqtrade recursive-analysis.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/recursive-analysis.md); [Freqtrade backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md) |
| oss_bots_architecture-R17 | Learning-safety rule-bots: model expiry (stale outputs get weight 0 plus an alert), append-only persisted prediction history, retraining cadence declared per model; no online "continual learning" (FreqAI flags it as overfitting-prone) | learning | [Freqtrade freqai-running.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-running.md) |
| oss_bots_architecture-R18 | Prediction ledger on Lean's Insight schema (direction or magnitude, horizon, confidence, source model, reference value, close time, score, expire/cancel). Every forecast is scored at close vs the base rate and feeds calibration and forecast combination | learning / prediction | [Lean Insight.cs](https://github.com/QuantConnect/Lean/blob/master/Common/Algorithm/Framework/Alphas/Insight.cs) |
| oss_bots_architecture-R19 | Record a novelty (DI-style) score with every decision, weight 0, so the forward record can later test abstention without look-ahead | learning | [Freqtrade freqai-feature-engineering.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/freqai-feature-engineering.md) |
| oss_bots_architecture-R20 | Automated promotion gate SHADOW → TINY_LIVE → LIVE: pre-registered forward criteria evaluated by a rule-bot (incl. the H8 parity test), then owner approval and the 24-hour wait at each step; a loss-budget exit demotes to SHADOW. No OSS project has this, so it is an original design | governance / process | [Freqtrade backtesting.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/backtesting.md); [OctoBot README](https://github.com/Drakkar-Software/OctoBot) |
| oss_bots_architecture-R21 | Key hygiene: trade-only keys, IP whitelisting on each CEX.IO key, separate keys per process; stay self-hosted (the 3Commas leak was a custody failure) | security | [CEX.IO docs](https://trade.cex.io/docs/); [CoinDesk on 3Commas](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database) (prior note) |
| oss_bots_architecture-R22 | Do not adopt: strategy marketplaces, hyperopt or vectorised mass sweeps without trial counting (vectorbt's showcase of 10,000 combinations has no overfitting guard), LLM trading modes (OctoBot ChatGPT mode), or a core drawdown liquidate-and-reset (Lean model; the core brake is [N]) | scope discipline | [vectorbt README](https://github.com/polakowo/vectorbt); [OctoBot README](https://github.com/Drakkar-Software/OctoBot); [Lean MaximumDrawdownPercentPortfolio.py](https://raw.githubusercontent.com/QuantConnect/Lean/master/Algorithm.Framework/Risk/MaximumDrawdownPercentPortfolio.py) |
| oss_bots_architecture-R23 | Rules-as-data registry for V0.11: each rule has an id, scope, check, action (deny/reduce/halt/alert) and counter, enforced at three choke points (order gate, state machine, CI). The scorecard reports blocked violations as a measurable criterion | architecture / governance | synthesis of [Nautilus execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md), [Freqtrade protections.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/protections.md), [hummingbot v2_with_controllers.py](https://github.com/hummingbot/hummingbot/blob/master/scripts/v2_with_controllers.py) |
