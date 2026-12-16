# research_V0.11: pre-registration

Written 2026-12-16 by the hypothesis architect (research stage 3 of the charter), **before any test of this version runs**.

- **Status of this file.** It must be committed, and its SHA-256 written to `research_V0.11/out/prereg.sha256` by the first script of batch L, before any batch runs. Nothing may be run against outcome data before that commit. A later change is allowed only as a dated amendment at the end of this file, committed before the batch it affects runs; an amendment never touches a test whose outcome has been seen.
- **Governing documents.** The charter (`research_notes/למידת תחום הביטקוין והקריפטו/00_charter.md`) wins over this file. The catalog of all 380 candidate hypotheses, with a status and a reason for each, is `research_notes/למידת תחום הביטקוין והקריפטו/hypotheses.json`. The method follows `methodology.md` and its verification addendum. Where a domain note and its verification addendum disagree, the addendum wins.
- **Privacy.** The repository is public. Public market data only. No account data, no real amounts, no order ids, no folder names, no personal details. Research never opens `state/`, `secrets/` or the owner's exports. The owner's jurisdiction is not assumed anywhere; tax items use generic rule types only.
- **No edits** to `app/`, `frozen/` or `tests/` (another process is editing the bot). All code for this research lives in `research_V0.11/` (`lib.py`, one script per batch, `out/`, `cache/`).

## 0. What is selected

| status (hypotheses.json) | count | where in this file |
|---|---|---|
| test_now (statistical tests on data) | 40 | sections 4-13, one entry each |
| deterministic (simulations, guard checks under injected faults, outcome-free diagnostics) | 77 | sections 4-27, compact entries |
| merged into a selected or listed hypothesis | 114 | named under their host entry ("merged:") or in hypotheses.json |
| forward_only | 52 | not run here; see section 2.10 for what the forward plan records |
| closed_failed | 11 | not run |
| low_value | 61 | not run |
| system (V0.11 systems design) | 25 | not run here; handed to the V0.11 design |
| **total** | **380** | |

Selection order for the 40 tests, as the task set it: risk; execution fidelity; deposits (all deposit items turned out deterministic); venue risk; crash gating of short-vol sleeves; the short leg; uses of volatility forecasts; then other items with real evidence. Ideas that repeat a failure listed in charter section 3 or in research V0.03-V0.06 without a materially new use were closed; ideas outside the cap were marked low_value with a reason.

## 1. Batches at a glance

Batch L builds the shared library and must pass its acceptance checks before any other batch runs. "T" = test_now, "D" = deterministic.

| batch | what | members | runs after |
|---|---|---|---|
| **L** | shared library `research_V0.11/lib.py` | D: gap_verify_added_direction_notes-H4 (acceptance of the frozen crash registry) | commit of this file |
| B1 | crash model: price/vol and implied-vol layers, cross-asset, calibration, post-crash state | T: crash_tail_model-H1, -H2, -H8, -H5 | L |
| B2 | crash model: crypto flags and the Crypto Carry replication | T: crash_tail_model-H4, derivatives_positioning-H12V, onchain_valuation-H1, sentiment_attention_news-H2 | B1 |
| B3 | crash gating of short-vol sleeves, sleeve risk controls, core partial cut | T: crash_tail_model-H6, -H7, tricks_lore-H4, sizing_risk_drawdown-H6 | B1, B2 |
| B4 | core risk overlays and the core claim on the V7ns engine | T: sizing_risk_drawdown-H1, -H3, trend_momentum-H1, books_crypto-H11V, methodology-H6 | L |
| B5 | execution fidelity on CEX.IO quotes | T: execution_small-H1, -H2, -H3, microstructure_orderflow-H4, -H6, venue_counterparty_risk-H2 | L |
| B6 | short leg at real venues | T: venue_decision_integrated-H1, volatility_regimes-H4; D: short_leg_small_venue-H3, instruments_venues-H11V, -H12V | L, D13 (asymmetry gate) |
| B7 | volatility, distribution and band forecasts | T: volatility_regimes-H1, -H3, forecast_science-H1, -H2, -H4, -H6 | L |
| B8 | HAR add-ons from data on disk | T: onchain_valuation-H13V, seasonality_calendar-H4, -H16V, books_crypto-H13V | B7 |
| B9 | HAR add-ons from new public downloads | T: microstructure_orderflow-H11V, sentiment_attention_news-H1, forward_data_plan-H2 | B7 |
| B10 | multi-asset trend at matched risk | D: multi_asset-H8, books_systematic-H8; T: multi_asset-H1V, -H2V | L |
| D1 | deposit policy | deposits_custody_tax-H1, -H2, -H3, out_of_box-H5 | L |
| D2 | tax lots and after-tax comparisons (generic rule types) | gap_after_tax_goal_by_rule_type-H1, -H3, -H5, deposits_custody_tax-H5, out_of_box-H7 | D1 |
| D3 | custody, venue-loss math, venue alarms | deposits_custody_tax-H6, venue_counterparty_risk-H1, -H3, continuous_learning-H8 | L |
| D4 | short-leg cost screens and venue data | instruments_venues-H13V, -H5, short_leg_small_venue-H5, forward_data_plan-H7, goal_feasibility-H5 | L |
| D5 | forward-test machinery A | methodology-H1, -H2, -H3, -H14V, -H15V, -H17V | L |
| D6 | forward-test machinery B | methodology-H4, -H5, -H9, -H10, continuous_learning-H10V, -H11V | L |
| D7 | monitors and simulator calibration | continuous_learning-H12V, goal_feasibility-H3, sizing_risk_drawdown-H8V, gap_verify_added_direction_notes-H2 | L |
| D8 | order-path guards under injected faults | rule_enforcement_reliability-H1, -H14V, -H15V, -H8V, patents_formal-H7, -H10V | L |
| D9 | fail policy, restart and reconcile guards | rule_enforcement_reliability-H2, -H6, -H7, oss_bots_architecture-H9V, -H10V, patents_formal-H11V | L |
| D10 | data-integrity and price guards | rule_enforcement_reliability-H3, -H4V, patents_formal-H6, -H9V, -H13V, oss_bots_architecture-H4 | L |
| D11 | execution and rounding simulations | execution_small-H4, patents_formal-H8, tricks_lore-H10, -H11V, books_systematic-H6V, sizing_risk_drawdown-H4 | L, B5 |
| D12 | diagnostics: core and trend | trend_momentum-H3V, -H7, -H9V, ml_forecasting-H9, books_systematic-H12V | L |
| D13 | diagnostics: data integrity and gates | volatility_regimes-H11V, -H12V, ml_forecasting-H14V, onchain_valuation-H14V | L |
| D14 | diagnostics: on-chain pruning and timing luck | onchain_valuation-H9, -H12, -H15V, books_systematic-H9V | L |

Recommended run order: L → D13, D5, D6 (gates and machinery) → B7 → B1 → B2 → B3 → B4, B5, B6, B8, B9, B10 → D1 → D2 → the rest. D6 contains methodology-H10, the calibration of this program's own false-discovery rate; its result is printed next to every family verdict in RESULTS.md.

## 2. Global rules (apply to every entry unless the entry says otherwise)

### 2.1 Data

All paths are relative to `/home/user/0.01/BTC_Bot_Live/`. The store is always opened read-only: `histstore.Store(histstore.path_of(ROOT), ro=True)`.

| source | content and span | loader in lib.py (built in batch L) |
|---|---|---|
| `data/hist/btc.sqlite`, table `m1day` | Bitstamp BTC/USD 1-minute OHLC + volume in satoshis + flag (0 traded, 1 zero-volume, 2 repaired, 3 live-recorded), 2011-08-18 to 2026-12-09 | `minutes(day0, day1)` from `Store.m1()`; flag-1 minutes are kept for prices and excluded from trade-based features |
| same file, table `alt_day`, `src='binance'` | Binance BTCUSDT 1-minute OHLC + volume, 2017-08-17 to 2026-11-30 | `binance_minutes()` from `Store.alt('binance')` |
| same file, `alt_day`, `src='cex_bid'` and `'cex_ask'` | CEX.IO best bid and best ask by minute, 2024-09-30 to 2026-12-09 (801 days) | `cex_quotes()`: mid, half-spread, staleness (minutes since last change) |
| same file, table `ext_d1` | daily closes before the minutes (Coin Metrics), 2010-07-18 to 2011-08-17 | `daily_closes_ext()` |
| same file, table `bar` | the 27 derived frames of tf28 | `Store.frame(name)` (only when an entry names a frame) |
| `frozen/cm_btc.csv` | Coin Metrics community daily, 2009-01-03 to 2026-05-23 (last non-empty row; the feed is empty since 2026-05-24) | `cm(lag_days=1)`; the `AssetCompletionTime` column is kept for the point-in-time audit (onchain_valuation-H14V) |
| `frozen/rf_daily.csv` | daily risk-free rate 2011-12-01 to 2025-12-19 | `rf()` (only where an entry uses cash yield) |
| `data/research_cache/funding/` | Binance BTCUSDT funding zips, 2020-01 onward | `funding()` |
| `data/research_cache/metrics/` | Binance BTCUSDT daily metrics zips (open interest, long/short ratios), 2020-09 onward | `metrics()` (5-minute rows) |
| `data/research_cache/premium/` | Binance premium-index klines, 2020 onward | `premium()` |
| `data/research_cache/rv.csv` | daily close, realized volatility, minute count | used only to cross-check `rv_daily()` |
| `app/magnitude.py` | `daily_rv(S, cache_path, today_day)`, `walk(D, h, cal)`, `SPEC` (HAR spec M1, refit every 90 rows, min train 730) | imported read-only: the benchmark HAR and `mag_1d_cal` |
| `app/execlearn.py` | `simulate(side, o, h, l, c, wait_h, maker, taker, half_spread)` | imported read-only (always called with explicit maker/taker; its defaults 0.15%/0.25% are stale) |

**Downloads** (public, no key) go to `research_V0.11/cache/`, which is never committed (data is not in git). Each download is logged in `out/downloads.jsonl` (URL, UTC time, bytes, SHA-256). Allowed hosts, as in charter section 9 and the methodology addendum: `data.binance.vision` (spot and futures klines, BVOL index files), `www.bitstamp.net`, `trade.cex.io` (public trade history), `fred.stlouisfed.org` (`graph/fredgraph.csv?id=...`), `www.deribit.com` (public API: `get_volatility_index_data`, expired-option candles), `api.hyperliquid.xyz` (funding history), `futures.kraken.com` (funding history), `www.okx.com` (public funding and lending history). ALFRED, DefiLlama, alternative.me, Google Trends, Wikimedia and CFTC are not reachable here; anything needing them is forward_only. If a named download fails, the test is recorded "not run: data unavailable"; no other source is substituted.

**Point in time.** Every input is lagged so that it was known strictly before the decision it feeds. Daily inputs computed from day t's data are first used at the first decision of day t+1 (UTC). Coin Metrics rows: lag 1 day. FRED daily series (US closes): used from the next UTC day. Deribit DVOL hourly: the last complete hour before the decision. Futures basis and funding: the last value published before the decision.

### 2.2 Clock and daily close

- **Daily close** = the close of the last 5-minute bar of the UTC day (the frozen engine's convention, `I['day']` in `vol_core/lib.py`; pinned by gap_verify_added_direction_notes-H4). The 00:00 UTC minute close is the robustness variant.
- **Decision time** of V7ns = the frozen engine's daily decision.
- **Realized volatility** = sum of squared 5-minute log returns of the UTC day (`magnitude.daily_rv`), unless an entry says 1-minute.

### 2.3 Sample split (methodology §2 and addendum)

| window | dates | use |
|---|---|---|
| S0 backcast | 2011-08-18 to 2013-12-31 | **kill-only** replication rung (L2) for daily-horizon BTC logic; 0.25% cost stress; zero-volume minutes common, so no intraday logic |
| S1 discovery | 2014-01-01 to 2021-12-31 | first evaluation window |
| S2 validation | 2022-01-01 to 2025-12-08 | second evaluation window |
| S3 contaminated year (old vault) | 2025-12-09 to 2026-12-08 (2026-12-09 for quote data) | **kill-only**: opened more than 10 times, so it is in-sample for every question. A candidate that passed S1 and S2 is rejected if its S3 effect has the opposite sign and lies more than 1 standard error from zero. S3 can never make a test pass. Any batch that reads S3 outcomes counts one `vault_open` trial |
| FV forward vault | from 2026-12-13 | closed; used only by the forward plan (2.10) |

Sources with shorter histories use these fixed windows (S3 as above in every case):

| source | S1 | S2 |
|---|---|---|
| Binance minutes and klines from 2017-08 | 2017-08-17 to 2021-12-31 | 2022-01-01 to 2025-12-08 |
| Binance funding, premium, open interest, quarterly basis (2020) | 2020-09-01 to 2023-06-30 | 2023-07-01 to 2025-12-08 |
| Deribit DVOL hourly (2021-03-24) | 2021-03-24 to 2023-12-31 | 2024-01-01 to 2025-12-08 |
| Binance BVOL (2023-06-20) | 2023-06-20 to 2024-09-30 | 2024-10-01 to 2025-12-08 |
| Coin Metrics (to 2026-05-23) | standard S1 | standard S2; S3 = 2025-12-09 to 2026-05-23 |
| CEX.IO quotes (2024-09-30) | first 60% of events in time order (fit) | last 40% (held out); the post-2026-11-21 regime is reported as its own slice |

All models are refit only on data before each forecast date (expanding windows unless an entry says otherwise), so S1 and S2 are both out of sample in the forecasting sense; the split protects against selection, not fitting. An entry that names its own sub-splits (for example 2022-10-01 for on-chain data, or November 2021 for the intraday-concentration break) applies them in addition.

### 2.4 Evidence ladder (methodology-R3)

Every entry states its rung on success: L0 mechanism; L1 in-sample screen (this PREREG); L2 replication (backcast, cross-asset, placebo); L3 forward vault; L4 approved real ramp. **Only L3 and L4 confirm.** Nothing in this PREREG goes beyond L2.

### 2.5 Benchmarks

- **V7ns**: the frozen V7 (`frozen/reverse_bot_v7.py`, imported, never edited) with short = 0, no interest on cash (`no_rf=True`), the range bid on (`share = 1`, the live default), costs `cex0` = 0% maker, 0% taker plus 2 bp slippage per side; capital 85 USD unless stated (250 and 1,000 USD where stated). Built by lib.py's port of `goal_research/vol_core/lib.py` (`run(ex, X, short, no_rf, capital, start, frozen)`).
- **v7z** (`share = 0`, no range bid) and **v7q** (`share = 0.25`): the shadow families created by research V0.06 test 4.
- **V7** (frozen, with short and interest): reference only.
- **Hold**: BTC bought at the first daily close of the window, no further cost.
- **Base rate**: the expanding (past-only) frequency of the event or target.
- **Forecast benchmarks**: `mag_1d_cal` (HAR with weekend and Monday terms, `magnitude.walk(D, 1, cal=True)`) for volatility; **Layer 0** (2.7) for crash probabilities.
- **V0.10 behaviour**: the live rules as coded in V0.10, e.g. the maker-first core execution with a 4-hour fallback ("h4"), and the account envelope (20% drawdown freeze, 5% daily loss, 3 strike days).

### 2.6 Costs, minimum order, account sizes

- **Fees**: measured 0% maker and 0% taker (balance-verified). **Stress**: the declared 0.25% taker (applied to both sides, engine `cex25`). Where a note asks for it, 0.10% (`cex10`).
- **Spread**: the engine's 2 bp per side; execution tests use the CEX.IO half-spread from `alt_day` (2024-09-30 onward); before that, the candle estimator if microstructure_orderflow-H6 passes, else 2.2 bp (V0.04).
- **Minimum order**: 0.00026 BTC and 10 USD; where the engine hook allows, CEX.IO's real minimum max(10 USD, 0.00026 BTC × price) (gap_verify_added_direction_notes-H2).
- **Account sizes**: 85 USD (primary), 250 and 1,000 USD. Deposit paths: 25 USD a month from 85, 25 a month from 250, 50 a month from 1,000, unless an entry says otherwise.
- **Live CEX.IO withdrawal fees**: BTC 0.000075 BTC; USDT/USDC 1 USD on cheap chains (never the 0.0005 BTC documentation example).

### 2.7 Crash definitions (frozen before any predictor is conditioned on outcomes)

- Events (crash_tail_model §1 and R1): **E7** 7-day minimum return ≤ −1.0 σ (vol-scaled), **E30** ≤ −1.5 σ over 30 days, **F7** ≤ −10% within 7 days, **F30** ≤ −20% within 30 days, on daily closes (2.2). Declustering: an event day starting within H days (H = the horizon) of the previous one belongs to the same episode. The registry is built and hashed in batch L (`out/crash_registry.csv`, `out/crash_registry.sha256`) with the borderline set (events within ±0.25% of a threshold) listed, and checked by gap_verify_added_direction_notes-H4.
- **Layer 0** (benchmark): for F-events, filtered historical simulation (HAR σ̂ × empirical standardized residuals, expanding); for E-events, the expanding base rate × (σ̂ / trailing-365-day σ). For non-BTC assets without intraday data, σ̂ = EWMA (λ = 0.94) of daily returns.
- **Flags** (each a binary at its own expanding 90th percentile, lagged one day, sign fixed a priori): F1 carry extreme; F2 leverage build-up; F3 run-up/explosiveness; F4 calm compression. Combination: logit P = logit P0 + β × (number of active flags), **β = +0.4 per flag, fixed, nothing fitted on BTC**. Online recalibration (expanding Platt) is part of the model only where crash_tail_model-H8 says so.
- **States**: Amber = P above 1.25 × base rate; Red = P above 2 × base rate.

### 2.8 Statistics

- **Bootstrap**: stationary bootstrap (Politis-Romano); mean block from Politis-White (with the Patton-Politis-White correction) on the series under test, floor 10 days; 5,000 draws; seed = 20261216 + the entry's number. Crash tests: date-cluster bootstrap (episodes within 30 days, and co-crashes across assets, count once).
- **Return comparisons** (Sharpe, CAGR, MaxDD, CVaR 5% of daily returns vs a benchmark): paired stationary bootstrap. Sharpe differences: Ledoit-Wolf studentized time-series bootstrap (primary), fixed-b HAC (secondary).
- **Means of dependent series** (drifts, score differences, excess returns): HAC with the Bartlett kernel and **fixed-b critical values (b = 0.1)**; Newey-West with lag max(10, horizon) reported beside it.
- **Forecast comparisons**: Diebold-Mariano with the Harvey-Leybourne-Newbold correction and HAC (lag ≥ horizon − 1, at least 5); non-overlapping targets where the entry says so; **Model Confidence Set** (Hansen-Lunde-Nason, T_max statistic, 90%, stationary bootstrap) for horse races with three or more arms. QLIKE for variance forecasts, CRPS (2 × mean pinball over 99 quantiles) and interval score for distributions, log score (primary) and Brier with reliability/resolution for probabilities.
- **Multiple testing**: within each family, the **studentized Romano-Wolf StepM** with the stationary bootstrap (primary, FWER 5%), with **Holm** on the same p-values as a reported cross-check. Families that claim "something beats V7ns" (F-RISK, F-SLEEVE, F-SHORT, F-MULTI) first pass a **Hansen SPA** gate: no member passes if the family's SPA p ≥ 0.10. Across families no further alpha split is made, because no pass touches money and every pass needs L3 forward confirmation; the family-gate p-values are reported with a Holm adjustment across families as a disclosure.
- **Hurdles**: a claim that a rule raises return vs V7ns must also show |t| ≥ 3.0 (one pre-registered mechanism, Harvey-Liu-Zhu); t ≥ 3.8 if the rule came out of a grid or LLM-generated search (Chordia-Goyal-Saretto). This PREREG has no grids: every arm is listed and counted.
- **Deflated Sharpe**: for every Sharpe claim, `trials.Trials.dsr(sr, n, N, skew, kurt)` with N = this family's count in the research register plus the same family's `trials.BACKFILL` entries, and the measured skew and kurtosis.
- **PBO** (CSCV, 16 blocks) wherever four or more arms are compared on performance.
- **Power**: each entry states its effective sample. A test whose power for the stated effect is below 50% is labelled **descriptive**: its pass can create a forward shadow or a weight-0 source, never a guard default.
- **Packages**: `arch`, `statsmodels`, `lifelines`, `lightgbm` and `river` are not installed. lib.py implements MCS, StepM, SPA, DM-HLN, fixed-b HAC, Kaplan-Meier and the river default detectors itself, each validated in batch L against a published worked example or a known closed form. Every "GBM" arm in this file is `sklearn.ensemble.HistGradientBoostingRegressor` (or `...Classifier`) with fixed settings: `max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=0`. No hyperparameter search anywhere.

### 2.9 Trial counting (link to `app/trials.py`)

- The research register is `research_V0.11/out/trials.jsonl`, written through `trials.Trials` exactly as `research_V0.06/r_v006.py::count_vault` does (`T = TR.Trials(OUT); T.path = os.path.join(OUT, 'trials.jsonl'); T._rows = None`).
- **Every arm of every entry** is registered before its run (`T.add('test', family, name, 'research', status='registered', key=...)`) and updated after it (`ran`, then `passed` or `failed`, with `sr` = its t or Sharpe and `n` = observations). Deterministic entries are registered with family `deterministic` (they carry no alpha but are counted).
- `key` = SHA-256 of the arm's config JSON + data window + the SHA-256 of every code file it imports. lib.py wraps every backtest and forecast-evaluation entry point; a call without a registered key raises (methodology-R7). A rerun with the same key is registered again (`kind='variant'`, note `rerun`), so reruns are counted.
- Each batch that reads S3 outcomes adds `T.add('vault_open', 'vault_2025', 'vault opened: research_V0.11 <batch>', 'research', status='ran')`.
- After the runs, RESULTS.md lists every trial, and the counts are handed to the V0.11 code work as `trials.BACKFILL` lines for the bot's own register. Research scripts never open `state/`.

**Families and planned trial counts** (arms as listed in the entries):

| family | members | planned arms |
|---|---|---|
| F-CRASH (crash probability and tail-shape forecasts) | crash_tail_model-H1, -H2, -H4, -H5, -H8; derivatives_positioning-H12V; onchain_valuation-H1; sentiment_attention_news-H2 | 20 |
| F-SLEEVE (sleeve risk vs always-on / ungated) | crash_tail_model-H6; tricks_lore-H4; sizing_risk_drawdown-H6 | 9 |
| F-RISK (core overlays vs V7ns) | sizing_risk_drawdown-H1, -H3; trend_momentum-H1; crash_tail_model-H7 | 10 |
| F-FALLBACK (reduced-mode value input) | books_crypto-H11V | 3 |
| F-CORECLAIM (descriptive) | methodology-H6 | 6 procedures |
| F-EXEC (execution cost and fill models) | execution_small-H1, -H2, -H3; microstructure_orderflow-H4, -H6; venue_counterparty_risk-H2 | 13 |
| F-SHORT (short leg vs core-only) | venue_decision_integrated-H1; volatility_regimes-H4 | 6 |
| F-VOL (point volatility forecasts vs `mag_1d_cal`) | volatility_regimes-H1; onchain_valuation-H13V; seasonality_calendar-H4, -H16V; books_crypto-H13V; microstructure_orderflow-H11V; sentiment_attention_news-H1; forward_data_plan-H2 | 33 |
| F-DIST (distributions, bands, probabilities) | volatility_regimes-H3; forecast_science-H1, -H2, -H4, -H6 | 27 |
| F-MULTI (multi-coin trend at matched risk) | multi_asset-H1V, -H2V | 2 |
| deterministic (no alpha, counted) | the 77 deterministic entries | one per entry (more where arms are listed) |

### 2.10 Forward-vault plan

- **Vault** `vault_2026`, start 2026-12-13, made with `trials.Trials.make_vault('vault_2026', '2026-12-13', spec, eval_every_days=28)`. `spec` = this section, the list of shadow families and weight-0 sources created by passes in this PREREG, and their statistics; its hash is fixed when the vault is made (by the V0.11 code, on the owner's machine).
- **Fixed evaluation dates** (every 28 days): 2027-01-10, 2027-02-07, 2027-03-07, 2027-04-04, 2027-05-02, 2027-05-30, 2027-06-27, 2027-07-25, 2027-08-22, 2027-09-19, 2027-10-17, 2027-11-14, 2027-12-12, 2028-01-09, 2028-02-06, 2028-03-05, 2028-04-02, 2028-04-30, 2028-05-28, 2028-06-25, 2028-07-23, 2028-08-20, 2028-09-17, 2028-10-15, 2028-11-12, 2028-12-10 (26 looks, a 730-day box).
- **Promotion** (shadow families vs their V7ns twin): a group-sequential test on the daily difference with Lan-DeMets O'Brien-Fleming-type spending in information time, one-sided α = 0.05 over the 26 looks, fixed-b HAC variance; futility stop when conditional power < 10% at any look from the 13th. **Calendar floor**: no pass before 2027-06-27 and not before the forward window contains at least one top-decile realized-volatility episode (methodology-R15). If batch D5 shows that another boundary method keeps size better (methodology-H1, -H15V), the switch is written as an amendment before 2027-01-10.
- **Harm and kill**: an anytime-valid e-process read daily (the betting e-process if methodology-H3 validates it in D5, otherwise the Wang-Ramdas unknown-variance t e-process); kill at e ≥ 20.
- **Weight-0 forecast sources** (crash monitor, HAR add-ons, bands, fill models) are scored on the same dates (log score, QLIKE, CRPS or interval score vs their benchmark); the crash monitor's calibration tolerance (crash_tail_model-H8) is checked on every third date (2027-03-07, 2027-05-30, 2027-08-22, 2027-11-14, ...).
- **Output discipline** (methodology-R9): on each date the vault reports pass / fail / futile and a coarse z or e bin only, never the P&L path; the designer of a candidate does not see its forward record before the verdict.
- **Forward-only collection** that this PREREG relies on (owner's PC, weight 0): the items marked forward_only in hypotheses.json, chiefly the crash monitor inputs, Deribit chain snapshots, first-seen point-in-time logs of revised feeds, the bot's own fills and fee fields, and the short-leg shadow (short_leg_small_venue-H1).
- **Real money**: never from this research. Any change to real trading needs the owner's approval and then the 24-hour wait (charter).

### 2.11 Global replication checks for survivors (L2, kill-only)

Applied to every test_now entry that passes S1 and S2, where the entry marks them:
- (a) **Placebo**: the signal shifted by a random 30-365 days (200 draws), or for calendar and event terms 1,000 pseudo-dates drawn from same-month matched weekdays; the real effect must exceed the placebo's 95th percentile.
- (b) **Backcast S0**: for daily-horizon BTC mechanisms whose inputs exist before 2014; killed if the S0 effect is below −1 SE and the mechanism claims regime independence.
- (c) **Cross-asset** with frozen parameters on ETH, LTC, XRP, BNB and ADA (Binance spot daily klines, listing to 2025-12-08) for mechanisms that are not BTC-specific; a sign test with an effective N from the cross-asset correlation; kill-only.
- (d) **Specification curve** over the pre-listed robustness grid (lookbacks ±50% where the entry has a lookback, the three cost levels, the 24 decision hours for daily rules, start years 2014/2016/2018): at least 70% of specifications with the same sign. The grid never selects a specification.
- (e) **Contamination label**: every S3 number is printed next to the contamination discount from methodology-H9 (batch D6).

### 2.12 Consequences

- **Pass** creates, as the entry says: a shadow family in the loop judged on the vault dates (2.10); a weight-0 source; a guard default switched **in shadow** (real use needs the owner's approval and the 24-hour wait); or a model adopted for research (cost or fill models).
- **Fail** is written in RESULTS.md and in the register as it came out; no variant of a failed test is retried in V0.11. Reopening needs a new mechanism and a new PREREG.
- **Not run** (a gate failed or data is unavailable) is recorded as "not run" with its reason; no data or method is substituted.
- **Descriptive** entries change nothing by themselves; they inform owner communication or another entry, as stated.

### 2.13 What will not be done

- No new direction rule, no grid search, no hyperparameter search, no re-choosing of anything inside S3, no opening of the forward vault, no account data, no change to `app/`, `frozen/` or `tests/`, no git operation by the research scripts.
- **Blinding** (methodology-R8): code is developed and debugged on synthetic series (a stationary bootstrap of demeaned returns, `lib.synthetic()`); each batch script computes all its arms in one run and writes its results once. No interim result on real outcomes is printed or inspected before the batch's run is complete.

### 2.14 Deviations

Any departure from this file (a data defect, a bug found after a run) is logged in RESULTS.md under "Deviations" with what changed and why. A bug fix that changes results reruns all arms of the affected entry; the reruns are counted (2.9).

## 3. Batch L: the shared library

**Deliverable.** `research_V0.11/lib.py` (it may be split into `lib_engine.py` and `lib_stats.py`). Each function names, in a comment, the repository or scratch code it was ported from. The scratch folders under `/tmp/claude-0/s/396923183262/scratchpad/` are read once to port code and are **not imported at run time** (a cleanup may delete them).

**Contents.**
1. Paths, the windows of 2.3, seeds, the trial wrapper of 2.9, and the logged download helper of 2.1.
2. The loaders of 2.1, plus: `binance_klines(symbol, interval, market, start, end)` from the monthly zips on data.binance.vision (`market` in spot, futures/um, futures/cm; keeps number of trades and taker-buy volume); quarterly futures enumeration (coin-margined `BTCUSD_YYMMDD`, USDT-margined `BTCUSDT_YYMMDD`, front contract by calendar, roll 7 days before expiry); `bvol()` (Binance BVOL index files, from 2023-06-20); `deribit_dvol(resolution)` (public `get_volatility_index_data`, paged); `fred(series_id)` (`fredgraph.csv`); `cex_trades(day0, day1)` (trade.cex.io public trade history, from 2024-10-01); `hl_funding()`, `kraken_funding()`, `okx_funding()`, `okx_lending()` (ports of `extra/short_leg_small_venue/code/dl_*.py` and `fund_series.py`).
3. Daily frames: `daily_close(kind='engine'|'utc0')`, `rv_daily()` (`magnitude.daily_rv`, cache in `research_V0.11/cache/`), `har_benchmark(h)` = `magnitude.walk(D, h, cal=True)` for h = 1 and 7 (the `mag_1d_cal` spec).
4. Engine: a port of `goal_research/vol_core/lib.py` (source transformation of the frozen engine with every pattern counted; band, minimum and target hook `X['f']`), the input build of `vol_core/build_inputs.py` (I, F, trips written to `research_V0.11/cache/`), and four new hooks that are neutral by default: (i) `bid_mask`, a daily 0/1 multiplier on range-bid buys; (ii) the price-dependent minimum max(10 USD, 0.00026 BTC × price); (iii) a value-percentile override for reduced-mode variants (port of `goal_research/core_risk_shape/scripts/onchain_build.py`, the C9b patch); (iv) a deposit stream (port of `synth/verify_added_direction_notes/code/dep_full.py`). The short-leg engine is a port of `extra/short_leg_small_venue/code/ilib_r.py` (`neutral_X`, `run_i`, X layout).
5. Benchmark series (2.5) at 85, 250 and 1,000 USD and at `cex0`, `cex10`, `cex25`: V7ns, v7z, v7q, V7, hold; saved to `research_V0.11/cache/bench_*.pkl` with their SHA-256.
6. Sleeve simulators: ports of `goal_research/zero_fee_edge/` (`load.py`, `sims.py`, `rules.py`: the crash-buy, −4% in 60 minutes, exit at +1% or after 240 minutes; the no-stop ladder, EMA-1440, g 2%, K 5) and `goal_research/vol_core/rangebid.py`; the harvest-ladder arithmetic of `tests/test_v81_harvest.py` (read, not modified).
7. Statistics of 2.8: stationary bootstrap and Politis-White block length; paired bootstrap of metric differences; Ledoit-Wolf studentized Sharpe-difference test; fixed-b HAC; DM-HLN; Clark-West; MCS; StepM; SPA; Holm; BH; DSR through `trials.Trials.dsr` with measured skew and kurtosis; PBO (CSCV); log score, Brier and its decomposition; CORP reliability with consistency bands; calibration slope and intercept; DeLong; Kupiec, Christoffersen and the Acerbi-Szekely ES test; CRPS and interval score; Kaplan-Meier with censoring; date-cluster bootstrap.
8. The crash registry of 2.7, frozen to `out/crash_registry.csv` and `out/crash_registry.sha256`.
9. `synthetic()`: stationary-bootstrap series of demeaned returns for development (2.13).

**Acceptance checks.** All must pass; otherwise no batch runs and RESULTS.md records why.
- A1. With neutral hooks the hooked engine reproduces the frozen engine's daily values exactly (max relative difference < 1e-9); `bid_mask` of all ones reproduces V7ns and all zeros reproduces v7z exactly.
- A2. V7ns, 2014-01-01 to 2025-12-08, 1,000 USD, `cex0`: CAGR within ±2 points of 71% and MaxDD within ±1.5 points of −65.5% (charter section 3). If `extra/goal_feasibility/out/series.pkl` still exists, the 85 USD V7ns daily returns correlate ≥ 0.999 with its `V7ns` series on common days.
- A3. `rv_daily()` matches `data/research_cache/rv.csv` on common days (median absolute relative difference < 1%).
- A4. On 100 null simulations of 20 correlated zero-mean series, StepM, SPA and MCS keep the familywise error ≤ 7% (Monte Carlo tolerance) and DM-HLN keeps size ≤ 7%; fixed-b critical values reproduce the Kiefer-Vogelsang table at b = 0.1 to two decimals; Kaplan-Meier matches a hand-computed example.
- A5. gap_verify_added_direction_notes-H4 (below).
- A6. The trial wrapper refuses an unregistered call (a unit test in `research_V0.11/test_lib.py`).

**L.1 gap_verify_added_direction_notes-H4 (deterministic): crash-registry robustness.** Episode counts and V7ns capture ratios change by at most 1 episode and at most 0.03 median capture across three pinned daily-close definitions: the engine's last 5-minute bar, the Bitstamp 00:00 UTC close, and the crash note's close file (`extra/crash_tail_model/out/btc_daily_close.csv`, if present). Data: Bitstamp minutes 2014-01-01 to 2026-12-08. Output: counts per event definition and era, median capture, sum-of-log capture. Pass: both tolerances met. Fail: the registry is kept on the engine close and the borderline set (±0.25% of a threshold) is printed beside every crash result. Consequence: the registry hash is frozen for all crash entries.

---

## 4. Batch B1: crash model, price/vol and implied-vol layers

Shared data: `lib.fred()` for NASDAQCOM (1971+), NIKKEI225 (1949+), DCOILWTICO (1986+), SP500 (FRED's 10-year window), VIXCLS, VXNCLS (2001+), OVXCLS (2007+); Binance spot daily klines for the alt block ETH, LTC, XRP, BNB, ADA, BCH, LINK, TRX (2018-06 onward, the crash note's transfer block); BTC daily closes and HAR σ̂ (`lib.har_benchmark`); Deribit DVOL daily (2021-03-24+) and Binance BVOL (2023-06-20+); the crash registry (2.7). Traditional assets use trailing-EWMA σ̂ (2.7). Family F-CRASH. Holm across the pooled traditional-market tests of this batch (H1, H2, H5); StepM across the BTC members of F-CRASH in B1 and B2 (Δlog-score vs Layer 0, date-cluster stationary bootstrap).

### B1.1 crash_tail_model-H1: the price-and-vol fragility layer transfers across assets (test_now)
- **Merged:** volatility_regimes-H6 (calm compression and vol-of-vol).
- **Statement.** Run-up (flag F3: 1-year return above its expanding 90th percentile) and calm compression (flag F4: σ̂ in the bottom decile of its trailing 2 years for at least 20 consecutive days) raise P(E30) beyond Layer 0; the vol-of-vol flag F4b (60-day standard deviation of log σ̂ in its expanding top decile) is a counted secondary arm.
- **Sources.** Greenwood-Shleifer-You 2019; Goetzmann-Manninen-Tyler 2026; Phillips-Shi-Yu 2015; crash_tail_model §2-3.
- **Data and split.** Development: pooled NASDAQ, Nikkei and WTI, full history to 2025-12-08. Transfer: the 8-alt block 2018-06 to 2025-12-08. Confirmation: BTC S1 and S2. S3 kill-only.
- **Metric.** Mean log-score difference vs Layer 0 for E30 on non-overlapping 30-day blocks (primary); Brier skill and reliability slope (secondary). The same metric for the mirror event (+1.5 σ run-up within 30 days).
- **Benchmark.** Layer 0 (2.7); β = +0.4 per active flag, fixed.
- **Pass.** (i) Pooled traditional Δlog-score > 0 with a date-cluster bootstrap 95% CI excluding 0 (Holm over the batch's pooled tests); (ii) the lift on crashes exceeds the lift on mirror run-ups (difference CI excluding 0), so it is a tail signal and not only a volatility signal; (iii) BTC Δlog-score of the same sign in S1 and S2, with the reliability-slope 90% CI covering 1; (iv) the alt block of the same sign (kill-only).
- **Trials.** 2 (F3+F4 layer; F4b arm).
- **Checks.** (a) placebo: flags shifted by random 30-365 days; (b) BTC S0 sign, reported.
- **Power.** About 300 pooled traditional clusters (powered); BTC has 24 E30 episodes (sign and calibration only).
- **Pass →** the layer enters the crash model M* used by B3 and the weight-0 crash monitor (crash_tail_model-R6), scored on the vault dates. **Fail →** the layer is dropped; M* uses the flags that pass in B1-B2, or Layer 0 alone.

### B1.2 crash_tail_model-H2: implied-vol / VRP layer, two-sided (test_now)
- **Merged:** derivatives_positioning-H4.
- **Statement.** VRP = implied-vol index − HAR (or EWMA) σ̂, both annualized; days in the VRP's expanding bottom decile (stress) or top decile (complacency) change the 30-day crash probability beyond Layer 0. No sign is assumed.
- **Sources.** Bekaert-Hoerova; Schmeling et al. (carry, IV and skew); Almeida et al. (the high-VRP regime is about upside risk: the PREREG writes no expected sign).
- **Data and split.** Development: pooled VIX with SP500 (FRED window) or NASDAQ, VXN with NASDAQ (2001+), OVX with WTI (2007+); gold only if FRED serves a free gold price series, otherwise omitted. Crypto confirmation: DVOL (2021-03-24+, BTC) and BVOL (2023-06-20+) with BTC, in the DVOL windows of 2.3.
- **Metric.** Δlog-score and AUC for E30 by VRP decile vs Layer 0.
- **Benchmark.** Layer 0.
- **Pass.** Pooled two-sided p < 0.05 (Holm) in one tail (bottom or top decile), and the same sign in the crypto DVOL sample. The sign found fixes the sign of the IV term in M*.
- **Trials.** 2 (bottom tail, top tail).
- **Checks.** (a) placebo shift of the VRP series.
- **Power.** Pooled traditional sample powered; DVOL era has 7-15 F30-type episodes (sign only).
- **Pass →** the IV term enters M* with the pooled sign, and DVOL is logged as a crash-monitor input. **Fail →** IV stays out of the crash model.

### B1.3 crash_tail_model-H8: calibration under regime shift (test_now)
- **Statement.** Layer 0 with online recalibration (expanding Platt on past forecasts and outcomes) stays calibrated after the ETF break: reliability slope within [0.7, 1.3] and calibration-in-the-large within ±25% of the observed rate, in every BTC era (2014-17, 2018-21, 2022-23, 2024-01-11 onward); Layer 0 without recalibration does not.
- **Sources.** crash_tail_model §1 (F7 rate 13.5% → 7.1%, E30 8.6% → 12.2% after the ETFs); Gibbs-Candès ACI.
- **Data.** BTC 2014-01-01 to 2025-12-08 (S3 reported) and the pooled traditional markets by decade.
- **Metric.** Calibration slope and intercept, observed/predicted ratio per era, for E7, E30, F7 and F30.
- **Benchmark.** Layer 0 without recalibration.
- **Pass.** The recalibrated version meets the tolerance in every BTC era and in at least 80% of traditional-market decades.
- **Trials.** 1.
- **Pass →** recalibration becomes a required part of M* and of the live crash monitor (safety requirement, not a trading rule). **Fail →** the monitor carries an explicit "uncalibrated" label and its alarm band is widened to the observed spread.

### B1.4 crash_tail_model-H5: post-crash and post-flush state (test_now)
- **Merged:** derivatives_positioning-H5 (the IV washout guard is the action this test would support).
- **Statement.** After a daily drop of at least 3 σ̂ (all assets), or after a detected open-interest flush (BTC, 2020-09+: the 60-minute OI change below its expanding 5th percentile together with a price drop), the next 7- and 30-day vol-scaled crash frequency is not above what Layer 0 implies.
- **Sources.** Brunnermeier-Nagel-Pedersen; Goetzmann-Kim; arXiv 2607.27070.
- **Data.** NASDAQ, Nikkei, WTI, BTC and the alt block (daily); Binance 5-minute OI from `data/research_cache/metrics/`.
- **Metric.** Observed / Layer-0-predicted frequency of E7 and E30 in the 30 days after each trigger; date-cluster bootstrap.
- **Benchmark.** Layer 0 prediction (ratio = 1).
- **Pass (two-sided).** Ratio CI entirely below 1 → a "do not de-risk after a flush" guard is supported; CI containing 1 → no extra risk (the flush is not counted as a crash flag); CI entirely above 1 → the guard is rejected and the trigger becomes a candidate flag for a later PREREG.
- **Trials.** 4 (two triggers × E7, E30).
- **Power.** Pooled traditional triggers in the hundreds; BTC OI flushes few (descriptive for BTC).
- **Pass (below 1) →** a shadow guard that blocks non-urgent core de-risking sells for 4 hours after a flush is logged beside the core (no effect on real orders). **Other outcomes →** recorded; nothing changes.

---

## 5. Batch B2: crash model, crypto flags and the Crypto Carry replication

Shared data: Binance funding (`data/research_cache/funding/`, 2020-01+), premium index (`.../premium/`), open interest (`.../metrics/`, 2020-09+), quarterly futures daily klines (lib enumeration; 2020-09+), Binance spot daily klines with number of trades (BTCUSDT, 2017-08+), Coin Metrics MVRV and supply (`frozen/cm_btc.csv`, lag 1 day), BTC daily closes and σ̂, the crash registry. Windows: the 2020 row of 2.3 for derivative inputs, the standard S1/S2 for Coin Metrics and Binance counts. Family F-CRASH (StepM across BTC members with B1; Holm cross-check).

### B2.1 crash_tail_model-H4: unified crypto crash model (test_now)
- **Merged:** derivatives_positioning-H1 (flag F1), derivatives_positioning-H7 (flag F2).
- **Statement.** Layer 0 plus F1 carry extreme (annualized front-quarter basis, or the 30-day mean of funding as the pre-declared second proxy when the basis is missing, in its expanding top decile) plus F2 leverage build-up (30-day change of open interest in BTC terms minus the 30-day price change, in its expanding top decile), with β = +0.4 per active flag, gives better-calibrated P(F7) and P(F30) than Layer 0 on BTC and ETH pooled.
- **Sources.** BIS WP 1087 (Schmeling-Schrimpf-Todorov); derivatives_positioning §1, §6; Amberdata/K33 (weak).
- **Data.** As above, BTC 2020-09+, ETH OI 2021-12+.
- **Metric.** Δlog-score vs Layer 0 per event; Brier reliability by era; date-cluster bootstrap.
- **Benchmark.** Layer 0 (with recalibration if B1.3 passes).
- **Pass.** Δlog-score CI excluding 0 and calibration-slope CI covering 1, in both 2020-09 to 2023-12 and 2024-01 to 2025-12-08.
- **Trials.** 2 (F7, F30).
- **Power.** About 25-40 date clusters: expected underpowered (labelled descriptive unless the pooled CI is decisive).
- **Pass →** F1 and F2 enter M*. **Fail →** they stay out; the crash monitor logs them at weight 0.

### B2.2 derivatives_positioning-H12V: post-publication replication of Crypto Carry Table 8 (test_now)
- **Merged:** crash_tail_model-H3.
- **Statement.** A high standardized annualized front-quarter basis predicts more negative realized skewness of daily spot returns over the next 1 and 3 months, and lower spot returns, after the paper's sample (from 2022-02).
- **Sources.** BIS WP 1087 (2023), Table 8 (OKEx skew −0.21*** at 1 month, −0.14*** at 3 months; returns −0.05***, −0.14***).
- **Data.** Coin-margined and USDT-margined quarterly klines (front quarter, roll 7 days before expiry) → annualized basis, standardized on an expanding window; BTC daily closes; **evaluation 2022-02-01 to 2025-12-08** (S3 kill-only); ETH as a kill-only sign check.
- **Metric.** Regression of the next-1-month and next-3-month realized skewness (and return) on the basis, sampled on non-overlapping windows; HAC (Newey-West lag ≥ horizon in days) plus a block bootstrap; for overlapping long horizons the t is divided by √h (Hjalmarsson) as a cross-check.
- **Benchmark.** Zero slope.
- **Pass (replicates).** Same sign as the paper and p < 0.05 after Holm, for skewness at 1 or 3 months. The return regressions are reported and counted in the same Holm family as the failed funding/premium core filter (they cannot pass on their own).
- **Trials.** 6 (BTC: skew 1m, skew 3m, return 1m, return 3m; ETH: skew 1m, 3m).
- **Power.** About 46 non-overlapping months (1-month), 15 (3-month): descriptive for the 3-month horizon.
- **Pass →** F1's prior is the paper's; the crash monitor records the basis. **Fail →** F1's prior drops to [?]; B2.1's result is read with that label.

### B2.3 onchain_valuation-H1: valuation as a tail-risk predictor (test_now)
- **Statement.** An adaptive MVRV-Z (one fixed spec: 2-year trailing σ) plus the distance of price from realized price (CapMrktCurUSD / CapMVRVCur) predicts P(peak-to-trough drawdown ≥ 30% within the next 90 days) better than the base rate and better than the same model on price-only inputs (Mayer multiple, drawdown from the all-time high).
- **Sources.** Glassnode MVRV x Mayer bands; Grobys et al. 2026; onchain_valuation §1 (tail use untried).
- **Data.** Coin Metrics + BTC daily closes, 2014-01-01 to 2026-05-23 (S3 = 2025-12-09 to 2026-05-23); logistic refit quarterly, walk-forward.
- **Metric.** Brier skill score and AUC; block bootstrap with 90-day blocks.
- **Benchmarks.** (a) base rate; (b) the price-only logistic.
- **Pass.** BSS > 0 against both benchmarks with p < 0.05 after StepM/Holm in F-CRASH, in S1 and S2; effective N (non-overlapping 90-day windows, about 55) reported.
- **Trials.** 1.
- **Checks.** (b) S0 with Coin Metrics from 2011 (MVRV exists), reported.
- **Pass →** an MVRV flag (top decile of the model's probability) enters M* with β = +0.4; it is the input of the core-cut test B3.2 only through M*. **Fail →** valuation stays a display item ("no tail evidence").

### B2.4 sentiment_attention_news-H2: euphoria with attention as a crash flag (test_now)
- **Merged:** sentiment_attention_news-H13V (attention × carry joint flag).
- **Statement.** (A) A top-decile 30-day return together with top-decile abnormal Binance trade count (log trade count orthogonalized to lagged RV and lagged volume, expanding) raises P(drawdown ≥ 15% within 30 days) beyond the same high-return days without the attention spike. (B) The joint flag "top-decile abnormal trade count and top-decile funding or premium" (both lagged a day) raises it beyond either single flag.
- **Sources.** Da-Engelberg-Gao 2011; Kristoufek 2013/2015; Garcia et al. 2014; BIS WP 1087.
- **Data.** Binance spot BTCUSDT daily klines (number of trades), Bitstamp closes; (A) 2017-08 to 2025-12-08, (B) 2020-01 to 2025-12-08.
- **Metric.** Conditional probability ratio vs the base rate and vs the matched comparison group; 30-day block bootstrap.
- **Benchmark.** Base rate; (A) the high-return/no-spike group; (B) the larger single-flag ratio.
- **Pass.** Ratio ≥ 1.5 with CI excluding 1 in both S1 and S2 (and, for B, above the larger single-flag ratio).
- **Trials.** 2.
- **Power.** Few flag episodes (descriptive unless the CI is decisive).
- **Pass →** the flag enters M* (β = +0.4). A V7ns size cap on flag days is **not** tested here; it would need a later PREREG. **Fail →** recorded.

---

## 6. Batch B3: crash gating of short-vol sleeves, sleeve risk controls, the core cut

Shared infrastructure: the engine with `bid_mask` (L.4), the sleeve simulators (L.6), the crash model **M*** assembled from B1-B2 by a rule fixed here: Layer 0 (recalibrated if B1.3 passed) + every layer or flag that passed in B1-B2, each with β = +0.4 (the IV term with the sign fixed by B1.2); if nothing passed, M* = Layer 0. M* is frozen (hash written to `out/mstar.sha256`) before B3 runs. Windows: S1, S2, S3 kill-only. Families: F-SLEEVE (SPA gate, then StepM on ΔCVaR vs the ungated/always-on benchmark) and F-RISK for B3.2.

### B3.1 crash_tail_model-H6: Amber/Red gate on short-vol sleeve buys (test_now)
- **Merged:** venue_decision_integrated-H5 (range bid on/off at 0, 0.10 and 0.25%), volatility_regimes-H5 (stress pause of the range buy).
- **Statement.** Pausing new short-vol sleeve buys (the range bid on idle cash; harvest-ladder bids) while M*'s P(F7) is Amber or Red improves account CVaR and MaxDD vs always-on (V7ns) at CAGR ≥ V7ns − 1 point, and is no worse than always-off (v7z) on CAGR.
- **Sources.** crash_tail_model §4 (actions, priority (a)); `vol_targeted_core.md` (v7z MaxDD −49.0% vs −65.5%); research V0.06 test 4.
- **Data.** Engine V7ns at 85 and 1,000 USD, `cex0` and `cex25`, 2014-01-01 to 2026-12-08; `bid_mask[t]` = 0 on gated days.
- **Arms.** G1: pause on Amber or Red; G2: pause on Red only. Reported (counted): the range bid on/off at `cex0`, `cex10`, `cex25` (venue_decision_integrated-H5).
- **Metric.** Account CAGR, MaxDD, CVaR 5% of daily returns; sleeve P&L inside crash windows.
- **Benchmarks.** V7ns (always on) and v7z (always off).
- **Pass.** For an arm: MaxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 point, in S1 and S2, and CAGR ≥ v7z's in S1 and S2; SPA gate of F-SLEEVE p < 0.10 and StepM p < 0.05 on ΔCVaR.
- **Trials.** 3.
- **Checks.** (a) placebo: M*'s state series shifted by random 30-365 days; (d) the three cost levels.
- **Pass →** shadow family `v7g` (V7ns with the gate) in the loop, judged on the vault dates against v7z and V7ns; guard default "gate on" in shadow. **Fail →** v7z remains the reference; the gate is recorded [N].

### B3.2 crash_tail_model-H7: core partial cut on Red (test_now, conditional)
- **Merged:** onchain_valuation-H2.
- **Runs only if** M* contains at least one layer or flag that passed in B1-B2. Otherwise recorded "not run: no crash input passed".
- **Statement.** While M*'s P(F30) is Red and V7ns is long, holding 50% of V7ns's target improves MaxDD and CVaR at CAGR ≥ V7ns − 1 point. Expected to fail; run once to close the question.
- **Sources.** crash_tail_model §4 break-even (p* = 0.48 for F30 windows vs a 0.33 base).
- **Data.** Engine with target hook `X['f'](E5) = 0.5·E5` on Red days, walk-forward from 2018 with M* frozen, 85 USD, `cex0` and `cex25`.
- **Metric.** (i) Precision of Red days on F30 crash-window days; (ii) CAGR, MaxDD, CVaR vs V7ns.
- **Benchmark.** V7ns.
- **Pass.** Precision ≥ 0.48, and MaxDD and CVaR better at CAGR ≥ V7ns − 1 point in S1 (from 2018) and S2, and F-RISK SPA p < 0.10 with a Holm-adjusted bootstrap p < 0.05 on ΔCVaR, and |t| ≥ 3.0 on the CVaR difference.
- **Trials.** 1.
- **Pass →** a shadow family in the loop (no real orders). **Fail →** [N]; variants are never retried.

### B3.3 tricks_lore-H4: buy the dip only in an uptrend (test_now)
- **Statement.** Gating the crash-buy and the no-stop ladder to days when V7ns is long raises the sleeves' excess and cuts their drawdown.
- **Sources.** Practitioner lore; local finding that ladders earn most in uptrends and lost 22-42% in 2026; Kogan et al. 2024.
- **Data.** Bitstamp minutes and frozen V7ns states, rules frozen as in `zero_fee_edge.md` (L.6), 85 and 1,000 USD, 0% fee plus 2 bp, and 0.25%.
- **Arms.** Gate A (V7ns long) and gate B (BTC above its 200-day average), each on the crash-buy and on the ladder.
- **Metric.** Sleeve excess %/yr, max drawdown and account CVaR 5%.
- **Benchmarks.** The ungated rule and hold.
- **Pass.** Gated excess ≥ ungated in S1 and in S2 (plus S3 kill-only), max drawdown at least 30% smaller, excess t not lower; StepM within F-SLEEVE. Counted in the same family as the failed regime-gated grid (expected prior low: gating to sideways lowered returns in 10 of 10 earlier tests).
- **Trials.** 4.
- **Pass →** the gate is added to the sleeves' shadow configuration. **Fail →** recorded.

### B3.4 sizing_risk_drawdown-H6: sleeve risk controls (test_now)
- **Merged:** tricks_lore-H6 (loss-streak cooldown), oss_bots_architecture-H2 (protection locks).
- **Statement.** For the mean-reverting sleeves (crash-buy, ladder), a delayed stop (act only if the loss still exceeds 2 σ̂ of the position after 60 minutes; k and the delay fixed here) cuts sleeve CVaR by at least 20% with mean P&L not lower than no stop. Two further arms: a cooldown (no new entries for 72 h after 3 losing trades in 7 days), run only if a Wald-Wolfowitz runs test on the trade win/loss sequence gives p < 0.10; and a per-sleeve drawdown stop at 5% of the sleeve budget below its P&L peak with no auto-restart.
- **Sources.** Lo-Remorov 2017 (unverified at primary level); Kaminski-Lo 2014; Freqtrade protections; Coval-Shumway 2005.
- **Data.** Bitstamp 5-minute bars (Binance as a second venue), sleeve rules frozen (L.6), 2014-2026.
- **Metric.** Sleeve mean P&L, CVaR 5% of daily sleeve P&L, worst sleeve drawdown, trade count.
- **Benchmarks.** The same sleeve with no stop, and with the inventory cap.
- **Pass.** An arm cuts CVaR by ≥ 20% with mean P&L not lower (one-sided test), in S1 and S2; StepM within F-SLEEVE.
- **Trials.** 3.
- **Pass →** the control is added to the sleeves' shadow configuration (and to the V0.11 money-rule list as a candidate). **Fail →** recorded.

