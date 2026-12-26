# Architecture and reliability of production algorithmic crypto trading systems: what mature open-source bots do, and what a small (~100 USD) single-person CEX.IO BTC spot bot should copy

Research date: 2026-12-13. Source-access note: the official doc sites (freqtrade.io, nautilustrader.io, hummingbot.org, docs.jesse.trade, octobot.cloud, sec.gov, developers.binance.com, cex.io legacy docs) were blocked by this session's network policy. Instead, the same documentation and source code were read from the projects' GitHub repositories, which are the canonical sources of those doc sites. The GitHub `blob` URLs below match what was fetched through raw.githubusercontent.com. CEX.IO's current Spot Trading API docs (trade.cex.io/docs) were reachable and were read directly. Findings marked "search summary" come from search-result snippets whose page could not be opened, so they carry less weight.

## Q1. How Freqtrade, Hummingbot, Nautilus Trader, Jesse and OctoBot structure the core loop, order state machine, persistence, reconciliation and restart, and which mechanisms to copy

### Takeaway
Three patterns recur across the mature bots. (1) A single serialized core: either one polling loop (Freqtrade) or one single-threaded message-dispatch thread (Nautilus), with I/O at the edges. (2) An explicit per-order state machine keyed by a client order id, with fills deduplicated by trade id (Hummingbot, Nautilus). (3) A startup phase that loads the local DB and then re-queries every locally open order at the exchange before any strategy runs. Nautilus goes furthest: it refuses to start when an open order or position report cannot be resolved ("fails closed"), and it never closes an order on a timeout alone. That fail-closed, venue-evidence-only rule is the main thing worth copying.

### Cited Findings
**Nautilus Trader (most rigorous; Rust/Python; documents its reconciliation in detail)**
- The core is single-threaded by design: "Within a node, the core consumes and dispatches messages on a single thread." Strategy logic, risk checks, the message bus and cache reads and writes all run there. "Serial processing coordinates state changes within the node." Network I/O, logging and persistence run on other threads and pass results back over channels. The docs cite LMAX as prior art. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Order flow is strategy → RiskEngine → ExecutionEngine → venue, and venue responses come back as events that update the cache, portfolio and strategies. The RiskEngine runs pre-trade checks (orders, balances, notionals, trading state, rate limits). A failed check yields `OrderDenied`, and the order never reaches the venue. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Components follow a lifecycle FSM with states such as READY, RUNNING, STOPPED, DEGRADED and FAULTED. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- The design is crash-only and fail-fast: release builds "abort on panic" so that an external supervisor can restart the process. Recovery reuses the normal startup path from the persisted cache and event store. "Venue commands are not safe to retry blindly. Reconciliation handles that boundary." — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Backtest, sandbox and live share one kernel (`NautilusKernel`: cache, portfolio, engines, clock, messaging), but "Live inputs and latency can cause behavioral differences from backtests." Run one node per process. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Startup order: restore the cached state from the DB, connect data clients, connect execution clients and apply buffered events, then (if enabled) fetch venue reports and align state. Only after that are portfolio orders and positions initialized and strategies started. — [Nautilus live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)
- Startup reconciliation "aligns to an explicit position report within reconciliation tolerances or fails closed". "A missing report, a null quantity, or a venue that doesn't publish positions is not evidence of a flat position." "Unresolved reports prevent actors and strategies from starting." An unresolved open order or position report aborts startup. A closed or historical record that cannot be resolved only logs a warning. — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
- Missing local state is synthesized from venue reports and labelled. With `generate_missing_orders` (enabled by default), the system creates orders and fills to match a position report. Unclaimed venue orders are assigned to strategy `EXTERNAL` with tag `VENUE`. Position-fix orders are tagged `RECONCILIATION`. A fill with no cached order creates a market order tagged `FILL_REPORT`. — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
- Recovery advice from the same page: "Persist all execution events to the cache database" to depend less on venue history. Increase `reconciliation_lookback_mins` when trade reports are missing. "Flatten the account only as a deliberate operational recovery step." Duplicate order ids are deduplicated with a warning, and frequent duplicates "may indicate venue data integrity problems". — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
- Runtime reconciliation runs continuous checks on in-flight orders (delay beyond a threshold), open orders (at intervals; `open_check_lookback_mins` defaults to 60) and positions (at intervals). The default `submission_recovery_policy` is `RetainUnresolved`, and under it "no order closes on a timeout alone. It needs later venue evidence." — [Nautilus reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)
- When in-flight retries run out: `SUBMITTED` becomes `REJECTED` with reason `INFLIGHT_TIMEOUT`. Under `RetainUnresolved`, `PENDING_CANCEL`/`PENDING_UPDATE` restores the prior status, so the order stays open. Under `ResolveLocally` it becomes `CANCELED`. — [Nautilus reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)
- How an order that is not found at the venue is resolved, by cached status: `SUBMITTED` → REJECTED, `ACCEPTED` → REJECTED (outcome unknown), `PARTIALLY_FILLED` → CANCELED with recorded fills kept, `PENDING_*` → left unresolved. "A missing bulk report alone does not prove an outcome. A targeted single-order query runs before any terminal 'not found' resolution." It takes `open_check_missing_retries` eligible checks. Orders updated within `open_check_threshold_ms` are skipped, to avoid races with in-flight updates. — [Nautilus reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)
- Position discrepancies keep a retry counter per instrument. "Repeated unresolved discrepancies stop active reconciliation for that pair until the discrepancy clears" (a local halt, not a blind repair). A canceled status with unaccounted fills "stays deferred until those fills arrive". — [Nautilus reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)
- Shutdown: `delay_post_stop` (default 10 s) keeps processing venue evidence during a grace period. Before disconnecting, the node records submissions that still have no venue outcome and returns an error listing their client order ids. "Submission acknowledgement doesn't prove that a cancel or update completed or that positions are flat." — [Nautilus live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)

**Freqtrade (Python, polling loop, SQLAlchemy/SQLite; the closest analogue to a small single-user bot)**
- The documented loop runs every `internals.process_throttle_secs` (default 5 s). Steps in order: load open trades from the DB → refresh the pairlist → download OHLCV once per candle → `bot_loop_start()` → analyze → update open-order state from the exchange (fill callbacks, `check_entry_timeout`/`check_exit_timeout`, `adjust_order_price`) → exits → position adjustments → check free slots → entries. Exits are handled before entries. — [Freqtrade bot-basics.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/bot-basics.md); default from [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- In code, `process()` does: `reload_markets()` → `update_trades_without_assigned_fees()` → open trades and whitelist → analyze → under `_exit_lock`: `manage_open_orders()` (calls `fetch_order` for each open order, then `update_trade_state`) → under `_exit_lock`: `exit_positions` → `enter_positions` (only if `State.RUNNING` and slots are free) → `Trade.commit()` → RPC message queue. A scheduled job refreshes `wallets.update()` at minutes 1 and 31. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- On startup, `startup()` runs migrations, then `startup_update_open_orders()`, which re-fetches every order the DB lists as open and applies `update_trade_state`. If the exchange answers `InvalidOrderException` and the order is older than 5 days, it logs "Order is older than 5 days. Assuming order was fully cancelled." and cancels it locally. An `ExchangeError` is logged and skipped. A missing parent trade is logged as possible DB corruption. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- Recovery from a wallet that disagrees with the DB:
  - `handle_onexchange_order()` runs when the wallet is too low to exit. It calls `fetch_orders` from 10 s before the trade opened and attaches unknown orders with `ExitType.SOLD_ON_EXCHANGE`. It adjusts the amount if the gap is within 2%, otherwise "Refusing to adjust as the difference is too large."
  - `handle_insufficient_funds()` logs "Trying to refind lost order for" and re-fetches every open order of the trade.
  - `_safe_exit_amount()` falls back to the wallet amount if the wallet holds more than 98% of the trade amount, and otherwise raises "Not enough amount to exit trade".
  - [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- The FAQ states the design assumption: "Freqtrade assumes that the trades it opens are managed only though the bot", and on-exchange recovery is "a best-effort approach, and will not work in all cases". — [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md)
- On shutdown, `check_for_open_trades()` sends a WARNING telling the operator to "Handle these trades manually on" the exchange. `cancel_open_orders_on_exit` defaults to `false`. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py), [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- Safety defaults: `dry_run` defaults to `true`, `initial_state` defaults to `stopped` (trading needs an explicit `/start`), and `db_url` uses separate SQLite files for dry-run and live, with the warning "use a different / fresh database to avoid dry-run trades messing with your exchange money". — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)

**Hummingbot (Python/Cython, async connectors; best reference for an in-flight order tracker)**
- `OrderState` values: PENDING_CREATE, OPEN, PENDING_CANCEL, CANCELED, PARTIALLY_FILLED, FILLED, FAILED (plus approval states). `is_open` covers PENDING_CREATE, OPEN, PARTIALLY_FILLED and PENDING_CANCEL. `is_done` covers CANCELED, FILLED, FAILED, or executed amount ≥ order amount. Fills are stored in `order_fills` keyed by `trade_id`. `update_with_trade_update` returns False when the trade_id is already present (dedup), and the executed totals only grow when a new fill arrives. The exchange order id is awaited with `GET_EX_ORDER_ID_TIMEOUT` = 10 s. — [in_flight_order.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/core/data_type/in_flight_order.py)
- `ClientOrderTracker` keeps three stores:
  - Active in-flight orders.
  - A 30 s TTL cache of recently finished orders (`CACHED_ORDER_TTL = 30.0`, `MAX_CACHE_SIZE = 1000`).
  - Lost orders: an order becomes lost after more than `lost_order_count_limit = 3` not-found reports, and gets a synthetic FAILED update.
  - Lost orders remain "fillable": late trade updates still apply. When a FILLED status arrives, the tracker waits up to `TRADE_FILLS_WAIT_TIMEOUT = 5` s for the trade fills.
  - [client_order_tracker.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/connector/client_order_tracker.py)
- Weaknesses visible in that code: late fills for a finished order whose 30 s TTL has expired are no longer matched, so they are silently dropped. The not-found counter is cumulative and not reset on success. Counters and the cache are not persisted. `restore_tracking_states` restores open orders as active and failed ones as lost, and does not restore filled or cancelled orders. — [client_order_tracker.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/connector/client_order_tracker.py)
- A third-party write-up reports a real Hummingbot bug in which `PositionExecutor` had already cleared the close-order identity it needed to reconcile a late fill (issues #7294/#7295, PR #8306). The tracker could see the fill, but the strategy layer had already forgotten the order. Not independently verified. — [dev.to (third-party)](https://dev.to/scarab-systems/scarab-diagnostic-suite-field-test-030-hummingbot-close-order-lifecycle-boundary-3p30)

**Jesse and OctoBot (thin evidence)**
- Jesse's live trading ships as a separate "live trade plugin", which provides Telegram, Discord and Slack notification drivers and custom alerts from strategy code. — [Jesse docs: notifications](https://docs.jesse.trade/docs/notifications) (search summary)
- OctoBot-Trading keeps portfolio state locally, refreshes it from the exchange, and tracks "locked" assets (funds tied up in open orders). This comes from an AI-generated third-party wiki, so it is low confidence. — [DeepWiki OctoBot](https://deepwiki.com/Drakkar-Software/OctoBot/3.5-portfolio-and-position-management) (search summary)
- Other platforms' forums show the failure that startup reconciliation exists to prevent. When a QuantConnect algorithm crashes it loses all its state while account positions stay open ([QuantConnect forum](https://www.quantconnect.com/forum/discussion/3717/live-trading-restarts/), search summary). NinjaTrader cancels live orders that don't match the recalculated history on restart, which can leave positions without a stop ([NinjaTrader forum](https://forum.ninjatrader.com/forum/ninjatrader-8/strategy-development/1213089-reconnect-to-open-position), search summary).

### Inferences
- Recommended copy list for a ~100 USD CEX.IO bot:
  1. Use one asyncio (or plain) loop thread that owns all order and position state, with the network calls at the edges. This is Nautilus's single-threaded core scaled down, and it fits Windows.
  2. Use Hummingbot-style order records: client order id → state, a fills dict keyed by trade id, and monotonic executed totals.
  3. Add a Freqtrade-style startup phase, with `initial_state=stopped` semantics: load the DB, re-query every locally open order by client id, pull recent trades/transactions, and compare balances before any strategy step.
  4. Adopt Nautilus's fail-closed rule: if any locally open order or the BTC/USD balance cannot be explained, do not start trading; enter a "reduce-only/halted" state and alert.
  5. Never mark an order cancelled or filled because of a timeout. Only venue evidence (a status query or the transaction history) closes an order.
  6. Keep finished orders "fillable" for much longer than Hummingbot's 30 s. Hours, or until the next full trade-history reconciliation, so late fills are never dropped.
- Freqtrade's approach is "best effort" and assumes the bot is the only actor on the account. A one-person bot should either make that assumption explicit (a dedicated CEX.IO sub-account: CEX.IO allows up to 5) or, like Nautilus, tag anything unexplained as EXTERNAL and refuse to act on it automatically.
- An actor framework (Ray, Pykka) is unnecessary at this scale. Mature Python bots (Freqtrade) work well with a simple loop. The architecture value lies in the state machine plus reconciliation, not in concurrency.

### Gaps
- Jesse's live-trading internals (restart, order sync, persistence) could not be verified: the docs site was blocked, and the live plugin appears to be distributed separately from the open-source core.
- OctoBot's restart and open-order reconciliation behavior: no primary source was reachable (octobot.cloud blocked; the repo paths were not found in the time available).
- Nautilus defaults for `inflight_check_interval_ms`, `inflight_check_threshold_ms`, `inflight_check_retries` and `open_check_interval_secs` are not stated on the doc pages read. They live in the `LiveExecutionEngineConfig` API reference, which was not fetched.

## Q2. Order management specifics: client order ids, idempotent placement, timeouts and unknown states, cancel/replace, partial fills, fills after cancel (CEX.IO first, Binance as reference)

### Takeaway
Treat every network error, timeout or 5xx on a write as UNKNOWN, never as failed. Resolve it by querying the order by its client order id before doing anything else. CEX.IO's current Spot API offers true idempotency on `clientOrderId`: resending an identical order returns the first one's status, and the same id with different parameters is rejected. That makes "generate the id once, persist it, then send; on uncertainty, resend the same id or query it" safe. On Binance, by contrast, ids are unique only among *open* orders, so a blind retry can duplicate a filled order.

### Cited Findings
**CEX.IO Spot Trading API (trade.cex.io/docs)**
- Placing orders (`do_my_new_order`):
  - `clientOrderId` is optional. If omitted it defaults to the current timestamp in ms. The docs "highly recommend" sending it.
  - An identical order (same `clientOrderId` and parameters) received again is placed only once, and later requests get the first order's status. The same id with different parameters is rejected.
  - "It's the Client's responsibility to control unique indication of clientOrderIds."
  - If no response arrives, query Get My Orders with the `clientOrderId`.
  - The default limit is 20 active taker orders.
  - [CEX.IO Spot Trading API docs](https://trade.cex.io/docs/)
- Order status values: PENDING_NEW, NEW, PARTIALLY_FILLED, FILLED, EXPIRED, REJECTED, PENDING_CANCEL, CANCELLED, plus a boolean `statusIsFinal`. The Market-order note spells partially executed market orders as "CANCELED" (one L), which differs from the status list. — [CEX.IO docs](https://trade.cex.io/docs/)
- Cancelling (`do_cancel_my_order`) takes exactly one of `orderId`/`clientOrderId` and requires `cancelRequestId` and `timestamp`. Success `{"ok":"ok","data":{}}` means the cancel request was *accepted*, not that the order is cancelled. — [CEX.IO docs](https://trade.cex.io/docs/)
- Execution and fee fields: `executedAmountCcy1`, `executedAmountCcy2`, `averagePrice`, `feeAmount`, `feeCurrency`, and `orderDetails.commissionDetails.tradingFeeBalanceAmount`. Transaction history (`get_my_transaction_history`, cost 5) has types trade, commission, deposit, withdraw and internalTransfer, with `pageSize` ≤ 100. — [CEX.IO docs](https://trade.cex.io/docs/)
- New orders must carry a `timestamp` within 30,000 ms of server time by default. — [CEX.IO docs](https://trade.cex.io/docs/)
- Reject codes: 403 "Insufficient funds", 437 "Too many active orders". Maintenance errors read "order_placement is on maintenance", "order_cancellation is on maintenance" and "order_status is on maintenance". During maintenance the exchange may cancel active orders and close WebSockets. — [CEX.IO docs](https://trade.cex.io/docs/)
- Rate limits:
  - Private calls: 200 points/min per API key, shared between REST and WebSocket.
  - Public calls: 100 points/min per IP.
  - Most calls cost 1 point. `get_my_orders` and transaction history cost 5.
  - Exceeding a limit returns HTTP 429. Over WebSocket it returns "API rate limit reached", then a disconnect, and service resumes at the next calendar minute.
  - [CEX.IO docs](https://trade.cex.io/docs/)
- WebSocket: at most 10 s between client messages (send `{"e":"ping"}`). WebSocket "does not resend messages". If a connection drops after a "do" request, the response may be lost, and the client should check account status or transaction history. — [CEX.IO docs](https://trade.cex.io/docs/)
- Balances (Account Status V3) return `balance` and `balanceOnHold`. Computing the available trading balance (balance minus amounts locked in open orders) is explicitly the client's responsibility. — [CEX.IO docs](https://trade.cex.io/docs/)
- The Pairs Info fields are `baseMin`, `baseMax`, `baseLotSize`, `quoteMin`, `quoteMax`, `quoteLotSize`, `basePrecision`, `quotePrecision`, `pricePrecision`, `minPrice`, `maxPrice`. The BTC-USD example shows `baseMin` "0.0001" and `quoteMin` "10", as an example rather than a stated rule. — [CEX.IO docs](https://trade.cex.io/docs/)

**Binance (reference behavior; many bots are written against it)**
- "HTTP 5XX return codes are used for internal errors"; the execution status is then UNKNOWN "and could have been a success". Error -1007: "Timeout waiting for response from backend server. Send status unknown; execution status unknown." Check the user data stream or query the order. — [Binance rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md), [errors.md](https://github.com/binance/binance-spot-api-docs/blob/master/errors.md)
- `newClientOrderId` is "A unique id among open orders". A Binance forum report describes a duplicate market order after a timeout retry: the reused id was accepted because the first order had already filled. — [Binance rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md); [Binance dev forum](https://dev.binance.vision/t/how-is-exclude-duplicate-order-execution-by-api/1585) (search summary)
- Cancel-replace can partially succeed (HTTP 409). `cancelRestrictions` `ONLY_NEW`/`ONLY_PARTIALLY_FILLED` make the cancel conditional, so a partially filled order is not replaced by mistake. — [Binance rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md)
- Other SDKs give the same guidance. Kalshi's SDK does not retry POST/DELETE, because a timed-out write "may or may not have landed", and the caller must reconcile with a follow-up get or list. tastytrade says to re-fetch the order and branch on its current status before retrying a cancel or replace. The ccxt examples make a single `createOrder` attempt rather than retrying it. — [Kalshi SDK retries](https://texascoding.github.io/kalshi-python-sdk/retries/), [tastytrade idempotency](https://developer.tastytrade.com/docs/guides/idempotency-and-retries/), [ccxt example](https://docs.ccxt.com/docs/examples/ts/create-order-handle-errors) (search summaries)

**Fill-after-cancel and partial fills in mature bots**
- Freqtrade's `handle_cancel_enter` re-fetches the order up to 3 times (0.5 s apart) after cancelling. If the order is still not closed it logs "Order ... not cancelled." and returns False, which is the path for an order that filled first. `handle_cancel_exit` notes "Order might be filled above in odd timing issues." A partial fill whose remainder would fall below the minimum stake is not cancelled. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- Freqtrade's replace logic acts only after a new candle closes. It cancels, then re-enters with `mode="replace"`. If the replace fails and no entry has filled, the trade is deleted. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- Nautilus keeps a `PARTIALLY_FILLED` order that is not found at the venue as CANCELED *with its recorded fills kept*, and defers a canceled status with unaccounted fills until those fills arrive. — [Nautilus reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)

### Inferences
- Order placement protocol for the CEX.IO bot:
  1. Build the order intent and generate a `clientOrderId` that is unique across all time (for example `<botid>-<monotonic counter>-<random>`). Never rely on CEX.IO's default ms timestamp, which can collide when two orders go out in the same millisecond or two bot copies run at once.
  2. Write the intent to durable storage with state `PENDING_NEW_LOCAL`, using fsync or a SQLite commit.
  3. Send the order.
  4. On any timeout, 5xx, connection reset or WebSocket drop, mark the order `UNKNOWN` and query `get_my_orders` by `clientOrderId`. If it is not found after N spaced queries (Nautilus-style), it is safe to resend with the *same* id and identical parameters, because CEX.IO dedups identical resends.
  5. Never generate a new id for a retry of the same intent.
- Cancel protocol: send the cancel with a unique `cancelRequestId`, set the local state to `PENDING_CANCEL`, and close the order only when the venue reports a final status (`statusIsFinal`). Before releasing the capital, re-read `executedAmountCcy1` after the cancel, because a fill can land between the decision and the cancel.
- Normalize both "CANCELLED" and "CANCELED" to one internal state.
- Rate budget: at 200 points/min, polling `get_my_orders` (5 points) every 5 s uses 60 points/min. That leaves room for orders, balances and a once-per-minute transaction-history pull, but polling every 1 s (300/min) would breach the limit.
- With roughly 100 USD and an example `quoteMin` of 10 USD, the bot can run at most about 9 to 10 minimum-size orders at once. Any partial fill smaller than `baseMin` creates "dust" that cannot be sold on its own. Size remaining quantities so they stay above `baseMin` after fees, or let them merge into the next order.

### Gaps
- The legacy CEX.IO REST API (cex.io/rest-api) could not be accessed. If the bot uses the legacy API rather than trade.cex.io, its idempotency and nonce semantics may differ and must be checked separately.
- The CEX.IO docs pages read did not show whether `get_my_orders` by `clientOrderId` returns orders that were rejected before matching, how long finished orders remain queryable, or whether a cancel-all-after (dead man's switch) endpoint exists. None was found in the sections read.

## Q3. Reconciliation, crash recovery and persistence: how often, what is authoritative, auto-repair vs halt; event logs, atomic writes, schema migrations

### Takeaway
The exchange is authoritative for balances, open orders and fills. The local store is authoritative only for *intent* (which strategy owns which order, why it was placed) and for history the venue no longer serves. Mature systems reconcile at startup (blocking) and continuously (open orders every few seconds to minutes, positions and balances on an interval). They auto-repair only small, explainable differences (Freqtrade: within 2%) and halt or alert on anything else (Nautilus: fail closed, and stop reconciling a pair after repeated unresolved discrepancies). Persist every execution event durably before acting on it. Use SQLite WAL or an append-only log with fsync, and atomic file replacement for snapshots.

### Cited Findings
- Nautilus describes reconciliation as aligning the venue's order and position state with the system's event-sourced state: live execution "reconciles local state against venue reports". If cached state exists, the missing events are generated; if not, everything is rebuilt from venue reports. — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
- Nautilus persistence:
  - `LiveExecutionEngineConfig.load_cache = true` (default) restores state before clients connect, and startup stops on any read or replay error.
  - `buffer_interval_ms` batches writes; returning from `run()` without `dispose()` can drop buffered writes.
  - "Cache success confirms the in-memory change, not queue admission or durable storage."
  - Persistence failures are only logged at ERROR unless `shutdown_on_error=True` is set.
  - Use one writer per Redis namespace.
  - [Nautilus cache.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/cache.md)
- Freqtrade persists trades and orders in SQLite and enables SQLite WAL mode for file DBs (`set_sqlite_to_wal`) on every startup. — [Freqtrade migrations.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/persistence/migrations.py)
- Freqtrade schema migrations:
  - No version table. `check_migrate()` inspects columns (`has_column`) and rebuilds a table only when the marker column is missing.
  - The rebuild renames the old table to a backup (`trades_bak0`, via `get_backup_name`), recreates the schema, and copies the data with `INSERT ... SELECT`, filling defaults for new columns and mapping legacy values (e.g. `sell_signal` → `exit_signal`).
  - Backup tables are never dropped.
  - A `record_version` column marks data fixes.
  - Very old DBs get a hard error telling the user to upgrade stepwise or start fresh.
  - [Freqtrade migrations.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/persistence/migrations.py)
- Freqtrade continuous reconciliation: open orders are refreshed every loop (default 5 s) via `fetch_order`, the wallet is refreshed on a schedule and before exits, and `update_trades_without_assigned_fees()` re-fetches fees for trades missing them every loop. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- Python atomic replace: `os.replace` — "If successful, the renaming will be an atomic operation (this is a POSIX requirement)." It "may fail if src and dst are on different filesystems." For durability: "first do `f.flush()`, and then do `os.fsync(f.fileno())`". On Windows, fsync calls `_commit`. — [CPython os.rst](https://github.com/python/cpython/blob/main/Doc/library/os.rst)
- CEX.IO itself says that after a WebSocket drop the client should check account status or transaction history, i.e. the venue's history is the recovery source. — [CEX.IO docs](https://trade.cex.io/docs/)

### Inferences
- Reconciliation schedule for the small bot:
  - **Startup (blocking):** load the DB → for every locally non-final order, query it by `clientOrderId` → fetch open orders at the venue (anything unknown is EXTERNAL: alert, do not touch) → pull the transaction history since the last checkpoint and apply every trade not seen before (dedup by trade id) → compare the expected BTC and USD (`balance` and `balanceOnHold`) with the venue → start the strategy only when every difference is within tolerance (for example, under 1 `baseLotSize` for BTC and under 0.01 USD, or fee-explained).
  - **Every loop (5 to 10 s):** open-order status.
  - **Every minute:** balances and the transaction-history delta.
  - **Hourly/daily:** a full replay of the fills ledger against the balances.
- Auto-repair policy: auto-apply differences that a venue record explains (a missed fill, a fee in BTC, dust under `baseMin`). Halt new entries and alert on anything unexplained (a balance moved without a trade record, an unknown open order, BTC short of the book by more than tolerance). Never auto-flatten (Nautilus: "Flatten the account only as a deliberate operational recovery step").
- Persistence for a one-person Windows bot:
  - Use SQLite in WAL mode with one transaction per state transition (intent written before send; fill written before strategy reaction), or an append-only JSONL event log with flush+fsync per event plus periodic snapshots written as tmp + fsync + `os.replace`.
  - Keep the venue's transaction history as the ultimate rebuild source.
  - Run only one writer process. Use a lock file or a SQLite exclusive lock to prevent a second copy, which is the same failure Nautilus warns about for Redis.
- Migrations: copy Freqtrade's pattern (detect, then back up, then copy, and keep the backup) and add an explicit `schema_version` row, so a newer DB opened by older code refuses to start instead of silently misreading it.

### Gaps
- The Windows-specific atomicity of `os.replace` (MoveFileEx semantics) is not stated in the CPython docs text that was read. Antivirus or indexer file locks on Windows can make the replace fail, so retry logic is prudent, but no primary source was found for this.
- SQLite's own WAL durability documentation (sqlite.org) was not reachable.

## Q4. Failure modes practitioners report most often, and the standard defenses

### Takeaway
The recurring failures are: unknown order outcome after a timeout (leading to double orders), orphan or external orders and positions after a crash or a manual action, fills arriving after a cancel or after the bot has "forgotten" the order, fee and dust mismatches between the DB and the wallet, exchange filter rejections (min notional, lot size, tick size, price bands), rate-limit bans, timestamp/clock rejections, exchange maintenance cancelling orders, and operational errors in deployment and config (Knight Capital). Each has a standard defense, listed below.

### Cited Findings
- **Unknown outcome / double orders.** Binance: 5xx and -1007 mean "execution status unknown". A forum user reported a duplicate market order after a retry. Defense: query by client id before retrying. — [Binance errors.md](https://github.com/binance/binance-spot-api-docs/blob/master/errors.md); [Binance dev forum](https://dev.binance.vision/t/how-is-exclude-duplicate-order-execution-by-api/1585) (search summary)
- **Orphan orders / wallet ≠ DB.** Freqtrade added `handle_onexchange_order` and "refind lost order" logic for capital sold outside the bot, and calls it "best-effort". — [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md), [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- **Late fills after cancel or after the strategy forgets the order.** Freqtrade comments on "odd timing issues". Hummingbot drops late fills after its 30 s cache TTL, and a reported PositionExecutor bug lost a close-order identity before the late fill arrived. — [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py), [client_order_tracker.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/connector/client_order_tracker.py), [dev.to (third-party)](https://dev.to/scarab-systems/scarab-diagnostic-suite-field-test-030-hummingbot-close-order-lifecycle-boundary-3p30)
- **Fees and dust.** "This is called 'coin dust' and can happen on all exchanges. It happens because many exchanges subtract fees from the 'receiving currency'." Freqtrade re-fetches missing fees every loop and falls back to the wallet amount within 2% when selling. — [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md), [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)
- **Precision and minimums.** Binance's filter failures are PRICE_FILTER (tick size), LOT_SIZE (step size), MIN_NOTIONAL/NOTIONAL (price × qty) and PERCENT_PRICE (too far from the recent average). Freqtrade rounds partial exits with `amount_to_contract_precision` and logs "exit amount is now 0.0 due to exchange limits - not exiting". It rounds stop prices in the conservative direction (ROUND_UP for longs). CEX.IO exposes `baseMin`/`quoteMin`/`baseLotSize`/`pricePrecision` in Pairs Info. — [Binance errors.md](https://github.com/binance/binance-spot-api-docs/blob/master/errors.md), [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py), [CEX.IO docs](https://trade.cex.io/docs/)
- **Rate limits.** Binance returns 429 and then 418 (auto-ban) for clients that keep going: "it's your obligation as an API to back off". CEX.IO returns 429 and resets at the next calendar minute, and its private budget is shared between REST and WebSocket. — [Binance rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md), [CEX.IO docs](https://trade.cex.io/docs/)
- **Clock drift.** Binance rejects requests outside `recvWindow` (-1021) and recommends a window of 5000 ms or less. CEX.IO rejects orders whose timestamp is more than 30,000 ms from server time. Microsoft says the default Windows Time service cannot reliably keep sync within 1 to 2 s, and recommends against changing client defaults. Freqtrade's FAQ: "Wrong system time -> Ensure your system-time is correct." — [Binance rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md), [CEX.IO docs](https://trade.cex.io/docs/), [Microsoft W32Time support boundary](https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/support-boundary) (search summary), [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md)
- **Exchange maintenance and downtime.** CEX.IO may cancel active orders and limit new ones during maintenance, with explicit "... is on maintenance" errors. Freqtrade's FAQ notes that errors across all pairs "might indicate a recent exchange downtime". — [CEX.IO docs](https://trade.cex.io/docs/), [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md)
- **Stale prices / bad data.** Binance's PERCENT_PRICE filter rejects prices too far from recent trades. FIA PTG firms report using "data reasonability checks" and price collars. — [Binance errors.md](https://github.com/binance/binance-spot-api-docs/blob/master/errors.md), [CFTC comment by FIA PTG](https://comments.cftc.gov/Handlers/PdfHandler.ashx?id=25233) (search summary)
- **Deployment and operational failure (Knight Capital, 1 Aug 2012).** A router running outdated code sent over 4 million orders in 45 minutes, traded about 397 million shares and lost over $460 million. The SEC found:
  - Financial controls could not stop orders that exceeded capital thresholds.
  - Code-deployment testing was weak, and written incident procedures were inadequate.
  - Automated warning emails were sent before the open but "were generally not reviewed", because they were designed as system alerts.
  - Risk reviews inventoried existing controls instead of examining how the router could malfunction.
  - The settlement was $12M.
  - [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222), [WilmerHale summary](https://www.wilmerhale.com/en/insights/client-alerts/knight-capital-settles-rule-15c3-5-violations-with-sec-agrees-to-pay-12-million) (search summaries)
- **Running two bots on the same account.** Freqtrade warns that `tradable_balance_ratio` "should not be used when running multiple bots on the same account" (use `available_capital` instead). Nautilus warns that one Redis namespace must have one writer, and that multiple clients on one venue "doesn't isolate positions or order management across accounts". — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md), [Nautilus cache.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/cache.md), [Nautilus live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md)

### Inferences
- Defenses for a 100 USD CEX.IO bot:
  1. Load Pairs Info at startup and daily. Round quantity *down* to `baseLotSize` and price to `pricePrecision`, then check `baseMin`/`quoteMin` *after* fees before sending. Never let a "remaining" quantity fall below `baseMin`.
  2. Run a token-bucket rate limiter sized below 200 points/min (for example 150), shared by REST and WebSocket. On a 429, sleep until the next calendar minute.
  3. Measure the clock offset against CEX.IO server time every few minutes. Alert above 5 s and halt order placement above about 20 s (the venue limit is 30 s). Windows' default time sync is not reliable within 1 to 2 s.
  4. Treat "maintenance" errors as a venue-health state that pauses the strategy, not as an order failure. After maintenance ends, reconcile, because the venue may have cancelled resting orders.
  5. Reject any internally computed price more than X% (for example 2 to 3%) away from the last independent mid-price, as a stale-price or fat-finger guard.
  6. Prevent two bot copies on one account: a single-instance lock locally, plus a check that no open order lacks the bot's id prefix.

### Gaps
- Commonly cited Knight details (a repurposed "Power Peg" flag, new code deployed to only 7 of 8 servers, about 97 alert emails) could not be verified, because sec.gov and the SEC order mirror were blocked. Treat them as unverified in this session.
- No CEX.IO-specific post-mortems or bot-failure reports were found.

## Q5. Runtime invariant checks, kill switches, alerts and observability (heartbeats, dead-man switches, per-strategy "can trade", idle capital)

### Takeaway
Professional practice, per FIA, is layered *pre-trade* controls in several independent places, plus a kill switch that disables trading and cancels resting orders. Mature bots add a loss-based kill switch (Hummingbot), heartbeats and systemd-style watchdogs (Freqtrade), and component states such as DEGRADED/FAULTED (Nautilus). The Knight case shows that alerts must reach a human through a channel they actually watch, and that automated stops beat human monitoring.

### Cited Findings
- FIA (July 2024 paper, *Best Practices for Automated Trading Risk Controls and System Safeguards*): localized pre-trade risk controls should be "the primary tools for preventing inadvertent market activity". Maximum order size ("fat-finger") limits reject an order when it breaches the limit. — [FIA 2024 white paper (PDF)](https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf) (search summary)
- Earlier FIA PTG guidance: trading systems should have upper and lower price limits on orders, implemented "in multiple independent pre-trade components". An FIA document for executing brokers describes a kill switch that disables trading and cancels all resting orders. FIA PTG firms all reported using pre-trade maximum order size screens, data reasonability checks and "repeated automated execution throttles". — [FIA trading best practices (PDF)](https://www.fia.org/sites/default/files/2020-04/Trading_Best_Pratices%20-%20published.pdf), [FIA Order Handling for Executing Brokers (PDF)](https://www.fia.org/sites/default/files/2019-05/Order-Handling-for-Executing-Brokers.pdf), [CFTC comment](https://comments.cftc.gov/Handlers/PdfHandler.ashx?id=25233) (search summaries; exact document-to-claim mapping not verified)
- Nautilus RiskEngine: pre-trade checks on orders, balances, notionals, trading state and rate limits run before execution. A denied order never reaches the venue. Its lifecycle FSM includes DEGRADED and FAULTED states. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Hummingbot kill switch: when enabled, the bot compares `kill_switch_rate` with the Return % from `history` and stops trading if the return is lower. -5 means a 5% loss, and a positive value acts as a take-profit stop. — [Hummingbot kill switch docs](https://hummingbot.org/client/global-configs/kill-switch/) (search summary)
- Freqtrade observability:
  - `internals.heartbeat_interval` (default 60 s; 0 disables) prints a heartbeat.
  - `internals.sd_notify` reports state changes and keep-alive pings to systemd.
  - `unfilledtimeout.exit_timeout_count` triggers an emergency exit after N exit-order cancels.
  - If stoploss-on-exchange creation fails, an emergency exit starts.
  - `force_entry_enable` is off by default and warns at startup.
  - [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- Exchange-side dead-man switch (reference: Kraken). `CancelAllOrdersAfter` with a timeout. Kraken recommends calling it every 15 to 30 s with a 60 s timeout, so that all orders are cancelled if the client dies or loses connectivity. A timeout of 0 disables it. — [Kraken WS v1 cancelAllOrdersAfter](https://docs.kraken.com/api/docs/websocket-v1/cancelallordersafter), [Kraken REST](https://docs.kraken.com/api/docs/rest-api/cancel-all-orders-after) (search summaries)
- External dead-man monitoring (healthchecks-style): each check has a Period and a Grace Time. It is "Late" after Period and "Down" (alert) after Period + Grace. Start/success pings can also cap run time. — [healthchecks docs (self-hosted mirror)](https://healthchecks.sre.cfainstitute.org/docs/configuring_checks/), [healthchecks GitHub](https://github.com/healthchecks/healthchecks) (search summaries)
- Knight Capital: the warning emails were "system alerts" that nobody reviewed. Remediation added controls to "more closely monitor outbound routers and enable the rapid automatic shut-down", and "various kill switches". — [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222), [WilmerHale](https://www.wilmerhale.com/en/insights/client-alerts/knight-capital-settles-rule-15c3-5-violations-with-sec-agrees-to-pay-12-million) (search summaries)
- Nautilus shutdown returns an error listing client order ids that have no venue outcome. Freqtrade warns on shutdown about open trades. Both surface unresolved money state to the operator instead of exiting silently. — [Nautilus live.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/live.md), [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py)

### Inferences
- Continuous invariants for the CEX.IO bot. Check them every loop; on a breach, block new entries and alert.
  1. Venue USD + BTC × mid ≈ the book's equity, within fees and tolerance.
  2. Venue `balanceOnHold` = the sum of the bot's open-order reservations. A mismatch means an orphan or external order, or a lost cancel.
  3. Every venue open order has a known `clientOrderId` prefix and a local record, and vice versa.
  4. Executed quantities are monotonic and fill trade ids are unique.
  5. No order is in PENDING_* or UNKNOWN longer than T (for example 60 s).
  6. The order rate is at most N/min and the daily realized loss is at most X% (for a 100 USD account, for example a 3 to 5 USD daily cap → halt).
  7. Order size ≤ max notional, and price lies within a band around an independent mid.
  8. Market-data age < S seconds before any order.
  9. Clock offset < limit.
  10. Rate-limit headroom > 20%.
  11. Only one running instance.
- Kill-switch layers:
  1. Automatic in-process halt: stop new orders and cancel resting entries.
  2. A separate watchdog or guardian process that cancels all orders by `clientOrderId` prefix if the main loop's heartbeat goes stale.
  3. A manual one-click "cancel all and stop" path.
  4. Since no exchange-side dead-man switch was found in the CEX.IO docs read, the external watchdog is the substitute. Alternatively, prefer resting orders that are safe to leave (for example post-only limit entries far from market, or GTD orders with short expiry; CEX.IO supports GTD).
- Per-strategy "can trade" status: expose an explicit state per strategy, such as RUNNING / REDUCE_ONLY / HALTED(reason) / DEGRADED(venue maintenance, stale data, clock), modelled on Nautilus's component FSM. Compute it from the invariants above and show it on the UI and in alerts.
- Idle or stuck capital detection: alert when free USD or BTC exceeds the strategy's target allocation for longer than T, when `balanceOnHold` > 0 with no live bot order, or when no fills occur in D days while the strategy is RUNNING. No direct source covers this; it follows from the CEX.IO balance fields.
- Alert routing (the Knight lesson): send money-path alerts (invariant breach, unknown order state, halt) to a push channel (Telegram, as Jesse and Freqtrade do), separate from informational logs. Pair this with an external heartbeat monitor (healthchecks-style Period + Grace) that alerts when the bot goes silent. That case is what an in-process alerter cannot detect.

### Gaps
- The FIA 2024 paper itself could not be opened; only search excerpts were seen. Specific numeric thresholds used by professional desks were not found and are generally firm-specific.
- No source was found confirming that CEX.IO offers a cancel-on-disconnect or dead-man endpoint.

## Q6. Testing beyond unit tests with mocks: replay, deterministic simulation, paper/shadow trading, property-based and chaos tests

### Takeaway
The strongest practice among the bots is "same code path in sim and live". Nautilus shares one kernel across backtest, sandbox and live, and Freqtrade's dry-run runs the full bot against live data with simulated fills and a separate DB. Add property-based stateful tests of the order state machine and reconciliation (Hypothesis `RuleBasedStateMachine` with invariants checked after every step). Add fault-injection tests that inject timeouts, 5xx, duplicate and late fills and restarts at every step of the order protocol. Paper trading overstates returns, so it validates mechanics, not profitability.

### Cited Findings
- Nautilus: backtest, sandbox and live share the `NautilusKernel` (cache, portfolio, engines, clock, messaging), but "Live inputs and latency can cause behavioral differences from backtests." — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Freqtrade: `dry_run` defaults to `true` with `dry_run_wallet` (default 1000). Dry-run uses its own DB (`tradesv3.dryrun.sqlite`), separate from live. — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- Hummingbot paper trade is a simulated environment with no real orders, and the docs warn it "may overstate the return" of a strategy. — [Hummingbot paper trade](https://hummingbot.org/client/global-configs/paper-trade/) (search summary)
- Hypothesis stateful testing: rules define actions. `@invariant` functions "will be run after every rule and can raise an exception to indicate failed invariants". `@precondition` gates rules. Hypothesis searches for action sequences that cause failures. — [Hypothesis stateful docs](https://hypothesis.readthedocs.io/en/latest/stateful.html), [older docs mirror](https://hypothesis-test-zhd.readthedocs.io/en/build/stateful.html) (search summaries)
- Exchange-design literature describes replaying stored transactions through the engine and comparing the outputs with the original run, to confirm deterministic behavior. This is a patent family, not practitioner guidance, so it is low weight. — [USPTO patent (deterministic exchange)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11798078) (search summary)
- Nautilus documents that persisted events plus venue reports are enough to rebuild state at startup. This makes "start the bot from a copy of production DB plus recorded venue responses" a natural replay test. — [Nautilus reconciliation.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)

### Inferences
- Test pyramid for the small bot:
  1. **Pure unit tests** for rounding, filters and fee math.
  2. **A fake CEX.IO venue**, an in-process simulator implementing the documented semantics: identical-resend dedup, rejection on same id with different parameters, PENDING_NEW → NEW → PARTIALLY_FILLED → FILLED/CANCELLED, `statusIsFinal`, a cancel ack that is not a cancel, the 30 s timestamp check, 429 at 200 points/min, and maintenance errors that cancel resting orders.
  3. **Hypothesis `RuleBasedStateMachine` tests** whose rules are place / cancel / fill / partial fill / drop response / 5xx / duplicate fill / late fill after cancel / restart (re-instantiate from DB) / reconcile. Invariants after every step: no duplicate exposure, executed quantities monotonic, book equals fake-venue balances after reconcile, no order closed without venue evidence.
  4. **Replay tests**: copy a real production DB plus recorded venue responses, start the bot in a "no-send" mode, and assert that startup reconciliation reaches the same state, produces no actions, and reports no differences.
  5. **Shadow mode**: run the new version alongside production, reading live data and computing intended orders but not sending them, and diff its intents against production's actual orders for a few days before switching.
  6. **Chaos tests**: inject network errors, timeouts and process kills at each line of the order protocol (before persist, after persist before send, after send before ack, after fill before persist), then restart and assert reconciliation converges.
- Use paper trading only to validate mechanics (Hummingbot warns it overstates returns). Judge profitability only on live fills at small size.

### Gaps
- No high-quality practitioner write-up specifically on shadow-mode deployment for trading bots was found, and no Freqtrade/Hummingbot/Nautilus documentation of fault-injection test suites was found in the time available.
- Hypothesis's shrinking of failing step sequences was not confirmed from a primary page in this session.

## Q7. Configuration safety, upgrades and migrations, and separating the money path from research/UI

### Takeaway
Mature bots start in a safe state (dry-run by default, stopped by default), keep secrets out of the main config and the logs, keep live and simulated state in separate DBs, migrate state with back-up-then-copy, and run one trading node per process. The money path (order placement, reconciliation, risk checks) should be the smallest and best-tested part. Research, UI and AI components may *read* state or *propose* actions but should never call the exchange directly.

### Cited Findings
- Freqtrade config:
  - Secrets go in a separate config file (`add_config_files` or repeated `--config`; the last file wins) or in environment variables (`FREQTRADE__EXCHANGE__KEY`, which override the config). The bot logs which env vars it detected.
  - Keep secrets out of `exchange.ccxt_config`, since they "may appear in logs".
  - `initial_state` defaults to `stopped`, and `dry_run` defaults to `true`.
  - [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- Freqtrade on a config reload: "The bot will stop, reload the configuration and strategy and will restart with the new configuration and strategy." Open trades persist in the DB across the reload. — [Freqtrade faq.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/faq.md)
- Freqtrade state migration: detect by column, back up the table (`trades_bak0`), recreate, copy with defaults, never drop the backups, and use a `record_version` marker for data fixes. — [migrations.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/persistence/migrations.py)
- Nautilus: "Only one node should run per process"; run parallel workloads in separate processes. "Durable state recovery belongs to the cache or event store." Venue integrations sit behind explicit adapter interfaces (ports and adapters), so the core does not change per venue. — [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- Nautilus Redis/Postgres upgrades warn against mixed versions: keep `purge_from_database=False` "until all readers run NautilusTrader 2.0.0 or later". Some legacy data requires an explicit `nautilus database assign-account` step before connecting. — [Nautilus cache.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/cache.md)
- Knight Capital: deployment and testing failures in an automated router caused the loss, and the SEC faulted the inadequate deployment testing. — [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222) (search summary)
- CEX.IO API keys have separate permissions (Read, Trade, Funds Internal, Funds Wallet), and an account can have up to 5 sub-accounts. — [CEX.IO docs](https://trade.cex.io/docs/)

### Inferences
- Config safety for the CEX.IO bot:
  1. Give the trading process a CEX.IO key with only Read and Trade permission, never Funds Wallet (withdrawals). UI, research and AI processes get a Read-only key, or no key at all.
  2. Run the bot on a dedicated sub-account so balances belong only to the bot, which keeps reconciliation clean.
  3. Validate config at startup with a schema covering types, ranges and cross-field rules (for example max order notional ≤ 20% of equity, throttle ≥ poll interval). Refuse to start on unknown keys.
  4. Start in `stopped` or `reduce_only`. Log a hash of the effective config at startup.
  5. Keep the dry-run and live DBs in separate files.
- Upgrade procedure:
  1. Stop new entries.
  2. Wait for or cancel resting orders, or leave them and rely on startup reconciliation.
  3. Snapshot the DB (file copy while stopped).
  4. Run migrations with an explicit `schema_version`, keeping the backups.
  5. Start in shadow or `reduce_only` mode; verify that startup reconciliation shows zero differences; then enable trading.
  6. Keep the previous version runnable against the backup for rollback.
  This addresses the deployment class of failure seen in the Knight case.
- Money-path separation:
  - The trading core is one process. It owns the DB writes and the exchange key, and accepts only a narrow command set from the UI (pause, resume, cancel-all, set limit within bounds).
  - Research, backtests, dashboards and any AI supervisor run in separate processes that read a replica or export of the DB and write *proposals*, never orders.
  - A crash or heavy computation in the research or UI layer then cannot stall the order loop or corrupt state. This mirrors Nautilus's one-node-per-process advice and its rule that background work stays off the core thread.

### Gaps
- No primary source was found on how Freqtrade or Hummingbot gate config changes at runtime beyond reload-restart. No published "two-person rule"-style deployment checklist for single operators was found; institutional change-management practices (independent review, staged rollout) only partly fit a one-person setup.
