# research_V0.11: pre-registration

Written 2026-12-16 by the hypothesis architect (research stage 3 of the charter), **before any test of this version runs**. Revised the same day after the adversarial review of this file (charter stage 4), still before any run and before the commit; every change and its reason is in the Review log (section 29).

- **Status of this file.** It must be committed, and its SHA-256 written to `research_V0.11/out/prereg.sha256` by the first script of batch L, before any batch runs. Nothing may be run against outcome data before that commit. A later change is allowed only as a dated amendment at the end of this file, committed before the batch it affects runs; an amendment never touches a test whose outcome has been seen.
- **Governing documents.** The charter (`research_notes/למידת תחום הביטקוין והקריפטו/00_charter.md`) wins over this file. The catalog of all 380 candidate hypotheses, with a status and a reason for each, is `research_notes/למידת תחום הביטקוין והקריפטו/hypotheses.json`. The method follows `methodology.md` and its verification addendum. Where a domain note and its verification addendum disagree, the addendum wins.
- **Privacy.** The repository is public. Public market data only. No account data, no real amounts, no order ids, no folder names, no personal details. Research never opens `state/`, `secrets/` or the owner's exports. The owner's jurisdiction is not assumed anywhere; tax items use generic rule types only.
- **No edits** to `app/`, `frozen/` or `tests/` (another process is editing the bot). All code for this research lives in `research_V0.11/` (`lib.py`, one script per batch, `out/`, `cache/`).

## 0. What is selected

| status (hypotheses.json) | count | where in this file |
|---|---|---|
| test_now (statistical tests on data) | 40 | sections 4-13, one entry each |
| deterministic (simulations, guard checks under injected faults, outcome-free diagnostics) | 77 | sections 3 (L.1), 9 (B6.3-B6.5), 13 (B10.1, B10.4) and 14-26 |
| merged into a selected or listed hypothesis | 114 | named under their host entry ("merged:") or in hypotheses.json |
| forward_only | 52 | not run here; see section 2.10 for what the forward plan records |
| closed_failed | 11 | not run |
| low_value | 61 | not run |
| system (V0.11 systems design) | 25 | not run here; handed to the V0.11 design |
| **total** | **380** | |

Selection order for the 40 tests (fixed for this research stage): risk; execution fidelity; deposits (all deposit items turned out deterministic); venue risk; crash gating of short-vol sleeves; the short leg; uses of volatility forecasts; then other items with real evidence. Ideas that repeat a failure listed in charter section 3 or in research V0.03-V0.06 without a materially new use were closed; ideas outside the cap were marked low_value with a reason.

## 1. Batches at a glance

Batch L builds the shared library and must pass its acceptance checks before any other batch runs. "T" = test_now, "D" = deterministic.

| batch | what | members | runs after |
|---|---|---|---|
| **L** | shared library `research_V0.11/lib.py` | D: gap_verify_added_direction_notes-H4 (acceptance of the frozen crash registry) | commit of this file |
| B1 | crash model: price/vol and implied-vol layers, cross-asset, calibration, post-crash state | T: crash_tail_model-H1, -H2, -H8, -H5 | L |
| B2 | crash model: crypto flags and the Crypto Carry replication | T: crash_tail_model-H4, derivatives_positioning-H12V, onchain_valuation-H1, sentiment_attention_news-H2 | B1 |
| B3 | crash gating of short-vol sleeves, sleeve risk controls, core partial cut | T: crash_tail_model-H6, -H7, tricks_lore-H4, sizing_risk_drawdown-H6 | B1, B2 |
| B4 | core risk overlays, the sleeve-limit firing audit and the core claim on the V7ns engine | T: sizing_risk_drawdown-H1, tricks_lore-H7 (sizing_risk_drawdown-H3 merged), trend_momentum-H1 (observation record of the core-shape blend family), books_crypto-H11V, methodology-H6 | L |
| B5 | execution fidelity on CEX.IO quotes (fit and held-out windows end 2025-12-08) | T: execution_small-H1, -H2, -H3, microstructure_orderflow-H4, -H6, venue_counterparty_risk-H2 | L |
| B6 | short leg at real venues | T: venue_decision_integrated-H1 (descriptive recomputation), volatility_regimes-H4; D: short_leg_small_venue-H3, instruments_venues-H11V, -H12V | L, D13 (asymmetry gate) |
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
| `app/magnitude.py` | `daily_rv(S, cache_path, today_day)` (rv = square root of the sum of squared **1-minute** log returns of the UTC day), `features(D, cal)`, `walk(D, h, cal)` (its `pred` = exp of a least-squares fit on log volatility, label-closed by `n = i - h`), `SPEC` (HAR spec M1, refit every 90 rows, min train 730) | imported read-only: the bot's own `mag_1d_cal` on 1-minute RV (reproduced exactly, acceptance A3b) and the spec that the research benchmark refits on the RV5 target (2.2, 2.5) |
| `app/execlearn.py` | `simulate(side, o, h, l, c, wait_h, maker, taker, half_spread)` | imported read-only (always called with explicit maker/taker; its defaults 0.15%/0.25% are stale) |

**Downloads** (public, no key) go to `research_V0.11/cache/`, which is never committed (data is not in git). Each download is logged in `out/downloads.jsonl` (URL, UTC time, bytes, SHA-256). Allowed hosts, as in charter section 9 and the methodology addendum: `data.binance.vision` (spot and futures klines, BVOL index files), `www.bitstamp.net`, `trade.cex.io` (public trade history), `fred.stlouisfed.org` (`graph/fredgraph.csv?id=...`), `www.deribit.com` (public API: `get_volatility_index_data`, expired-option candles), `api.hyperliquid.xyz` (funding history), `futures.kraken.com` (funding history), `www.okx.com` (public funding and lending history). ALFRED, DefiLlama, alternative.me, Google Trends, Wikimedia and CFTC are not reachable here; anything needing them is forward_only. If a named download fails, the test is recorded "not run: data unavailable"; no other source is substituted.

**Point in time.** Every input is lagged so that it was known strictly before the decision it feeds. Daily inputs computed from day t's data are first used at the first decision of day t+1 (UTC). Coin Metrics rows: lag 1 day. FRED daily series (US closes): used from the next UTC day. Deribit DVOL hourly: the last complete hour before the decision. Futures basis and funding: the last value published before the decision.

### 2.2 Clock and daily close

- **Daily close** = the close of the last 5-minute bar of the UTC day (the frozen engine's convention, `I['day']` in `vol_core/lib.py`; pinned by gap_verify_added_direction_notes-H4). The 00:00 UTC minute close is the robustness variant.
- **Decision time** of V7ns = the frozen engine's daily decision.
- **Realized volatility in the bot.** `magnitude.daily_rv` is the square root of the sum of squared **1-minute** log returns of the UTC day (called **rv1** here; the first return of a day runs from the previous day's last close). An earlier draft of this file called it 5-minute RV; that was wrong (its docstring and code use one-minute returns).
- **The one target of every F-VOL and F-DIST entry: RV5.** RV5 = the sum of squared 5-minute log returns of the UTC day, from the Bitstamp minute closes sampled every 5 minutes (the first return of a day from the previous day's last 5-minute close), as a **variance**; σ_RV5 = √RV5. The h-day target is the sum of RV5 over the h days. RV5 is chosen because it is the standard low-noise proxy (Liu-Patton-Sheppard 2015) and the Bitstamp minutes carry zero-volume (flag 1) minutes that distort 1-minute sums. Every arm, add-on and benchmark of F-VOL and F-DIST forecasts this same quantity and is scored on it; rv1 enters only as a regressor where an entry says so. The bot's own binary sources (`mag_1d`, `mag_7d`, `mag_1d_cal`: "above the 60-day median of rv1") keep their rv1 definition where an entry scores them as the bot defines them (B7.3, B9.1's log-loss target).

### 2.3 Sample split (methodology §2 and addendum)

| window | dates | use |
|---|---|---|
| S0 backcast | 2011-08-18 to 2013-12-31 | **kill-only** replication rung (L2) for daily-horizon BTC logic; 0.25% cost stress; zero-volume minutes common, so no intraday logic |
| S1 discovery | 2014-01-01 to 2021-12-31 | first evaluation window |
| S2 validation | 2022-01-01 to 2025-12-08 | second evaluation window |
| S3 contaminated year (old vault) | 2025-12-09 to 2026-12-08 (2026-12-09 for quote data) | **kill-only**: opened more than 10 times, so it is in-sample for every question. A candidate that passed S1 and S2 is rejected if its S3 effect has the opposite sign and lies more than 1 standard error from zero. S3 can never make a test pass, and no pass bar, fit, threshold or held-out sample may be set on S3 data (the thresholds already written with S3 episodes in view are labelled S3-informed, below). Where an entry's signal or event never occurs in S3 (for example no top-decile funding day), its S3 check is recorded **"S3 kill not applicable"**; the entry is then judged on S1 and S2 alone and is never described as having survived S3. Any batch that reads S3 outcomes counts one `vault_open` trial |
| FV forward vault | from 2026-12-13 | closed; used only by the forward plan (2.10) |

Sources with shorter histories use these fixed windows (S3 as above unless the row says otherwise; every S1 and S2 below ends on or before 2025-12-08):

| source | S1 | S2 |
|---|---|---|
| Binance minutes and klines from 2017-08 | 2017-08-17 to 2021-12-31 | 2022-01-01 to 2025-12-08 |
| Binance funding, premium, open interest, quarterly basis (2020) | 2020-09-01 to 2023-06-30 | 2023-07-01 to 2025-12-08 |
| Deribit DVOL hourly (2021-03-24) | 2021-03-24 to 2023-12-31 | 2024-01-01 to 2025-12-08 |
| Binance BVOL (2023-06-20) | 2023-06-20 to 2024-09-30 | 2024-10-01 to 2025-12-08 |
| Coin Metrics (to 2026-05-23) | standard S1 | standard S2; S3 = 2025-12-09 to 2026-05-23 |
| CEX.IO quotes (2024-09-30) and public trade prints (2024-10-01), and every event set scored on them | **fit**: 2024-09-30 to 2025-06-30 (273 days) | **held out**: 2025-07-01 to 2025-12-08 (161 days). S3 = 2025-12-09 to 2026-12-09: kill-only and descriptive, with the post-2026-11-21 slice reported as its own descriptive slice |

**CEX.IO split by date, not by event count.** The quote file covers 801 days and S3 starts on its day 435, so the earlier "last 40% of events" would have fallen entirely inside S3. Events are therefore split by the dates above. The 66 events of research V0.04 (2022-01 to 2026-11; 39 of them were used for selection in V0.04) count toward a pass only up to 2025-12-08; later ones are S3 (descriptive and kill-only). Thresholds that were set while the S3 episodes of 2026-10-29/30 and 2026-11-21 were in view (the 40 bp and 50 bp of the venue guards, B5.6, and the ±20 bp / 50 bp of the slow alarm, D3.2) are labelled **S3-informed**: their evaluation uses only pre-S3 data, S3 episodes never count as detections or as support, and a pre-listed sensitivity grid is reported beside them (it never selects).

All models are refit only on data known before each forecast origin (expanding windows unless an entry says otherwise), so S1 and S2 are both out of sample in the forecasting sense; the split protects against selection, not fitting. An entry that names its own sub-splits (for example 2022-10-01 for on-chain data, or November 2021 for the intraday-concentration break) applies them in addition, and every such sub-sample ends on or before 2025-12-08 unless it is an S3 slice.

**Horizon rule (label closure and purge).** It binds every forecast, label or update with a horizon H > 0: E7/F7 (H = 7 days), E30/F30 (30), B2.2 (1 and 3 months), B2.3 (90 days), B2.4 (30 days), the 5- and 7-day targets and bands of B7, the hourly bands of B7.5, the touch horizons of B7.6 (up to 7 days), the 4-hour censoring of B5.2 and the W-minute drifts of B5.1.
1. **Origins end H before the window.** The last forecast origin scored in a window (S1, S2, S3, or any sub-window an entry names) is window_end − H, so each scored outcome closes inside its window. Forecasts made in the last H days of S2 are not scored in S2 and are not carried into S3.
2. **Only closed pairs train (embargo = H).** Every refit, online update, recalibration or combiner weight uses only forecast-outcome pairs whose horizon closed at or before the refit time, as `magnitude.walk` does (`n = i − h`). This binds the expanding Platt of B1.3 and of M*, the quarterly logistic of B2.3, the isotonic and Platt recalibration of B7.3, the B7.4 combiners (beta-transformed pool, inverse-CRPS weights, the last-90-day winner), the ACI and PID updates of B7.5 (a miss is used only once its band's horizon has closed), the walk-forward touch logistic of B7.6, the tail models of B7.2, the hazard model of B5.2, the D_nf regression of B5.1, and the expanding base rates and Layer 0 of 2.7 (an event enters the base rate only once its horizon has closed). lib.py enforces it: every fit takes the refit time and drops pairs whose outcome time is later (acceptance check A7).
3. **Purge at boundaries.** Rule 1 purges H days of origins at the S1/S2 boundary and at the S2/S3 boundary; a later window starts scoring at its own first day, and fitting across a boundary is allowed only through rule 2.

### 2.4 Evidence ladder (methodology-R3)

Every entry states its rung on success: L0 mechanism; L1 in-sample screen (this PREREG); L2 replication (backcast, cross-asset, placebo); L3 forward vault; L4 approved real ramp. **Only L3 and L4 confirm.** Nothing in this PREREG goes beyond L2.

### 2.5 Benchmarks

- **V7ns**: the frozen V7 (`frozen/reverse_bot_v7.py`, imported, never edited) with short = 0, no interest on cash (`no_rf=True`), the range bid on (`share = 1`, the live default), costs `cex0` = 0% maker, 0% taker plus 2 bp slippage per side; capital 85 USD unless stated (250 and 1,000 USD where stated). Built by lib.py's port of `goal_research/vol_core/lib.py` (`run(ex, X, short, no_rf, capital, start, frozen)`).
- **v7z** (`share = 0`, no range bid) and **v7q** (`share = 0.25`): the shadow families created by research V0.06 test 4.
- **V7** (frozen, with short and interest): reference only.
- **Hold**: BTC bought at the first daily close of the window, no further cost.
- **Base rate**: the expanding (past-only) frequency of the event or target.
- **Forecast benchmarks (volatility).** `har5_cal` = the `mag_1d_cal` spec (`magnitude.features(D, cal=True)`: log rv, log 5-day and 22-day means, weekend and Monday terms; least squares on the log of the h-day volatility; refit every 90 rows from 730 rows; label-closed by n = i − h; rows from 2016-01-01) refitted on the RV5 target of 2.2. Its level forecast exp(ŷ), like `walk().pred`, is a median forecast: with a log-volatility residual SD s it under-predicts the variance by a factor of about exp(−2s²) (about 20-25% for typical residuals), and QLIKE punishes under-prediction, so an unbiased arm could clear a QLIKE bar on the bias alone. The **reference that every F-VOL and F-DIST arm must beat** is therefore `har5_cal_bc` = `har5_cal` with a walk-forward Duan smearing correction: variance forecast = exp(2ŷ) × the mean of exp(2ê) over the current fit's rows (ê the in-fit log residuals, label-closed per 2.3). Every log-linear arm and every add-on model gets the same correction, so no arm wins by the correction alone. `har5_cal` (uncorrected), the measured s and the smearing factor per refit, and the bot's own `mag_1d_cal` on rv1 are reported beside it. "HAR σ̂" anywhere in this file means √(the `har5_cal_bc` 1-day variance forecast).
- **Forecast benchmark (crash probabilities)**: **Layer 0** (2.7).
- **V0.10 behaviour**: the live rules as coded in V0.10: the maker-first core execution with a 4-hour fallback ("h4"); the envelope's loss limits on the **real harvest sleeves only** (`app/loop.py::hv_limits` and `_hv_real`: a daily loss above 5% of the account equity set at switch-on, or a 20% drawdown of the harvest books marked to market with flows taken out, pauses the harvest route and blocks promotion); the 3-strike-day demotion of a real sleeve (`app/authority.py`: its test fails 3 days in a row while the loop's standing against V7 is negative; its resting buy is cancelled and its free cash goes back to the core); and the authority freeze (a 20% drawdown of the whole account from its time-weighted peak, or a 5% loss in a day, freezes every raise, promotion and new authority; lowering goes on; only the owner lifts it). **None of these cuts core exposure or locks cash.**

### 2.6 Costs, minimum order, account sizes

- **Fees**: measured 0% maker and 0% taker (balance-verified). **Stress**: the declared 0.25% taker (applied to both sides, engine `cex25`). Where a note asks for it, 0.10% (`cex10`).
- **Spread**: the engine's 2 bp per side; execution tests use the CEX.IO half-spread from `alt_day` (2024-09-30 onward); before that, the candle estimator if microstructure_orderflow-H6 passes, else 2.2 bp (V0.04).
- **Minimum order**: 0.00026 BTC and 10 USD; where the engine hook allows, CEX.IO's real minimum max(10 USD, 0.00026 BTC × price) (gap_verify_added_direction_notes-H2).
- **Account sizes**: 85 USD (primary), 250 and 1,000 USD. Deposit paths: 25 USD a month from 85, 25 a month from 250, 50 a month from 1,000, unless an entry says otherwise.
- **Live CEX.IO withdrawal fees**: BTC 0.000075 BTC; USDT/USDC 1 USD on cheap chains (never the 0.0005 BTC documentation example).

### 2.7 Crash definitions (frozen before any predictor is conditioned on outcomes)

- Events (crash_tail_model §1 and R1): **E7** 7-day minimum return ≤ −1.0 σ (vol-scaled), **E30** ≤ −1.5 σ over 30 days, **F7** ≤ −10% within 7 days, **F30** ≤ −20% within 30 days, on daily closes (2.2). Declustering: an event day starting within H days (H = the horizon) of the previous one belongs to the same episode. The registry is built and hashed in batch L (`out/crash_registry.csv`, `out/crash_registry.sha256`) with the borderline set (events within ±0.25% of a threshold) listed, and checked by gap_verify_added_direction_notes-H4.
- **Layer 0** (benchmark): for F-events, filtered historical simulation (HAR σ̂ of 2.5 × empirical standardized residuals, expanding); for E-events, the expanding base rate × (σ̂ / trailing-365-day σ), the base rate counting only events whose horizon had closed (2.3). For non-BTC assets without intraday data, σ̂ = EWMA (λ = 0.94) of daily returns.
- **Flags** (each a binary at its own expanding 90th percentile, lagged one day, sign fixed a priori): F1 carry extreme; F2 leverage build-up; F3 run-up/explosiveness; F4 calm compression. Combination: logit P = logit P0 + β × (number of active flags), **β = +0.4 per flag, fixed, nothing fitted on BTC**. **A flag whose input does not exist on a day** (funding or premium before 2020, open interest before 2020-09, the basis before its first quarterly contract, DVOL before 2021-03-24, Binance trade counts before 2017-08-17) **is 0 on that day**, in research and in the live monitor; the expanding percentile starts on the input's first day, and a flag cannot be active before its input has 365 days of history (0 until then). Online recalibration (expanding Platt, label-closed per 2.3) is part of the model only where crash_tail_model-H8 says so.
- **States**: Amber = P above 1.25 × base rate; Red = P above 2 × base rate.

### 2.8 Statistics

- **Bootstrap**: stationary bootstrap (Politis-Romano); mean block from Politis-White (with the Patton-Politis-White correction) on the series under test, floor 10 days; 5,000 draws; seed = 20261216 + the entry's number. Crash tests: date-cluster bootstrap (episodes within 30 days, and co-crashes across assets, count once).
- **Return comparisons** (Sharpe, CAGR, MaxDD, CVaR 5% of daily returns vs a benchmark): paired stationary bootstrap. Sharpe differences: Ledoit-Wolf studentized time-series bootstrap (primary), fixed-b HAC (secondary).
- **Means of dependent series** (drifts, score differences, excess returns): HAC with the Bartlett kernel and **fixed-b critical values (b = 0.1)**; Newey-West with lag max(10, horizon) reported beside it.
- **Forecast comparisons**: Diebold-Mariano with the Harvey-Leybourne-Newbold correction and HAC (lag ≥ horizon − 1, at least 5); non-overlapping targets where the entry says so; **Model Confidence Set** (Hansen-Lunde-Nason, T_max statistic, 90%, stationary bootstrap) for horse races with three or more arms. QLIKE for variance forecasts, CRPS (2 × mean pinball over 99 quantiles) and interval score for distributions, log score (primary) and Brier with reliability/resolution for probabilities.
- **Multiple testing**: within each family, the **studentized Romano-Wolf StepM** with the stationary bootstrap (primary, FWER 5%), with **Holm** on the same p-values as a reported cross-check. Families that claim "something beats V7ns" (F-RISK, F-SLEEVE, F-SHORT, F-MULTI) first pass a **Hansen SPA** gate: no member passes if the family's SPA p ≥ 0.10. Across families no further alpha split is made, because no pass touches money and every pass needs L3 forward confirmation; the family-gate p-values are reported with a Holm adjustment across families as a disclosure.
- **Hurdles**: a claim that a rule raises return vs V7ns must also show |t| ≥ 3.0 (one pre-registered mechanism, Harvey-Liu-Zhu); t ≥ 3.8 if the rule came out of a grid or LLM-generated search (Chordia-Goyal-Saretto). This PREREG has no grids: every arm is listed and counted.
- **Seen ideas.** An arm whose idea was already tested on the same pre-vault data (research V0.06 tests 6 and 7, the C11 DVOL band, the core-shape gate) is labelled **seen** in its entry. Its earlier trials are counted (2.9), and its primary statistic (the DM t, or the bootstrap t of its Δlog-score or log ratio) must reach **t ≥ 3.8** in addition to the entry's own bar, whatever its metric. Seen arms: B2.1 (flag F1), B2.4 (B), B7.1 (e) and (j1, which cannot pass at all), B8.1 (the TxTfrCnt add-on), B9.3 (1); B4.3 is the core-shape blend shape and carries that family's PBO and N instead.
- **Deflated Sharpe**: for every Sharpe claim, `trials.Trials.dsr(sr, n, N, skew, kurt)` with N = this family's count in the research register plus the same family's `trials.BACKFILL` entries plus the earlier trials named in 2.9 for seen entries (no double count with BACKFILL), and the measured skew and kurtosis.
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

| family | members | planned arms | earlier or choice trials added to N (2.8; no series, so not in StepM/SPA) |
|---|---|---|---|
| F-CRASH (crash probability and tail-shape forecasts) | crash_tail_model-H1, -H2, -H4, -H5, -H8; derivatives_positioning-H12V; onchain_valuation-H1; sentiment_attention_news-H2; books_crypto-H13V (tail arm) | 21 | 2: research V0.06 test 7 (funding and premium 7-day means as a tail signal) for B2.1 (F1) and B2.4 (B) |
| F-SLEEVE (sleeve risk vs always-on / ungated / unpaused) | crash_tail_model-H6; tricks_lore-H4, -H7; sizing_risk_drawdown-H6; seasonality_calendar-H4 (event-guard arm) | 15 (+1 descriptive replay) | 9: the M* composition choices (B3) |
| F-RISK (core overlays vs V7ns) | sizing_risk_drawdown-H1; trend_momentum-H1; crash_tail_model-H7 | 6 (+4 descriptive component runs) | for B4.3: the core-shape gate's 21 counted variants and the 44 earlier core trials it lists; for B3.2's M* arm: the same 9 composition choices |
| F-FALLBACK (reduced-mode value input) | books_crypto-H11V | 3 | |
| F-CORECLAIM (descriptive) | methodology-H6 | 6 procedures | |
| F-EXEC (execution cost and fill models) | execution_small-H1, -H2, -H3; microstructure_orderflow-H4, -H6; venue_counterparty_risk-H2 | 12 | |
| F-SHORT (short leg vs core-only) | volatility_regimes-H4 | 2 | |
| F-VOL (point volatility forecasts vs `har5_cal_bc`) | volatility_regimes-H1; onchain_valuation-H13V; seasonality_calendar-H4, -H16V; books_crypto-H13V; microstructure_orderflow-H11V; sentiment_attention_news-H1; forward_data_plan-H2 | 33 | 8: research V0.06 test 6's five failed HAR candidates (jump, abs funding, OI change, crowd long/short, TxCnt change) for B7.1 (e, j1) and B8.1; C11's three DVOL-band horizons (1, 7, 30 days) for B9.3 (1) |
| F-DIST (distributions, bands, probabilities) | volatility_regimes-H3; forecast_science-H1, -H2, -H4, -H6 | 28 | |
| F-MULTI (multi-coin trend at matched risk) | multi_asset-H1V, -H2V | 2 | |
| descriptive (counted, no alpha, no family gate) | venue_decision_integrated-H1 (B6.1, 4 runs); the crash-buy replay of B4.2 (1) | 5 | |
| deterministic (no alpha, counted) | the 77 deterministic entries | one per entry (more where arms are listed) | |
| **total statistical arms** | 40 test_now entries | **122** (+4 descriptive component runs, +6 core-claim procedures, +5 descriptive runs) | |

Earlier and choice trials are registered with `kind='variant'` and a note naming their source (V0.06 test 6, V0.06 test 7, C11, the core-shape gate, "M* composition"), unless `trials.BACKFILL` already holds them.

### 2.10 Forward-vault plan

- **Vault** `vault_2026`, start 2026-12-13, made with `trials.Trials.make_vault('vault_2026', '2026-12-13', spec, eval_every_days=28)`. `spec` = this section, the list of shadow families and weight-0 sources created by passes in this PREREG, and their statistics; its hash is fixed when the vault is made (by the V0.11 code, on the owner's machine).
- **Fixed evaluation dates** (every 28 days): 2027-01-10, 2027-02-07, 2027-03-07, 2027-04-04, 2027-05-02, 2027-05-30, 2027-06-27, 2027-07-25, 2027-08-22, 2027-09-19, 2027-10-17, 2027-11-14, 2027-12-12, 2028-01-09, 2028-02-06, 2028-03-05, 2028-04-02, 2028-04-30, 2028-05-28, 2028-06-25, 2028-07-23, 2028-08-20, 2028-09-17, 2028-10-15, 2028-11-12, 2028-12-10 (26 looks, a 730-day box).
- **Promotion** (shadow families vs their V7ns twin): a group-sequential test on the daily difference with Lan-DeMets O'Brien-Fleming-type spending in information time, one-sided α = 0.05 over the 26 looks, fixed-b HAC variance; futility stop when conditional power < 10% at any look from the 13th. **Calendar floor**: no pass before 2027-06-27 and not before the forward window contains at least one top-decile realized-volatility episode (methodology-R15). If batch D5 shows that another boundary method keeps size better (methodology-H1, -H15V), the switch is written as an amendment before 2027-01-10.
- **Harm and kill**: an anytime-valid e-process read daily (the betting e-process if methodology-H3 validates it in D5, otherwise the Wang-Ramdas unknown-variance t e-process); kill at e ≥ 20.
- **Weight-0 forecast sources** (crash monitor, HAR add-ons, bands, fill models) are scored on the same dates (log score, QLIKE, CRPS or interval score vs their benchmark; for volatility sources, QLIKE on RV5 vs `har5_cal_bc`, 2.5; forecasts are scored only once their horizon has closed, 2.3); the crash monitor's calibration tolerance (crash_tail_model-H8) is checked on every third date (2027-03-07, 2027-05-30, 2027-08-22, 2027-11-14, ...).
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
- **Live parameters: shadow default plus an owner proposal, never a live change.** No outcome of this PREREG changes a live parameter by itself. Wherever an entry says that a result "sets", "switches", "feeds", "adopts", "raises" or "becomes the default or rule" for something the live bot uses (sleeve loss budgets, the short leg's liquidation buffer, bands, collars and the σ̂ source behind them, the decision feed, the warm-up, deposit deployment, the grading of sources (it feeds the authority and promotions), drift and change detectors and their thresholds, order expiry, money rules, custody sweeps, the rollback detector), the result produces only (i) a **shadow default** computed and logged beside the live value, and (ii) a **written proposal to the owner** with its evidence rung (2.4). The live value changes only after the owner's explicit approval, and a change that raises risk or loosens a limit also waits 24 hours (charter). Until L3 forward confirmation, a proposal can never loosen a conservative interim value (for example the interim loss budget max(1.5 × Gaussian ES99, 2-year historical ES99) of volatility_regimes-R5): the proposal is the stricter of the old and the new value. No entry may weaken an operational fuse (the freeze on raises, promotions and new authority; money-rule halts; "exits always pass"), and no entry may create a guard that blocks or delays an exposure-reducing sell (D9.1). Entries B1.4, B4.2, B5.6, B7.1-B7.3, B7.5, B9.1, D1.1, D1.2, D3.1, D5.2, D6.5, D6.6, D10.1, D10.6, D11.1-D11.5 restate this where they apply; where an entry's wording seems to say more, this bullet wins.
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
3. Daily frames: `daily_close(kind='engine'|'utc0')`, `rv1_daily()` (`magnitude.daily_rv`: 1-minute RV, cache in `research_V0.11/cache/`), `rv5_daily()` (the RV5 target of 2.2), `har_benchmark(h, target='rv5', smear=True)` for h = 1 and 7: the `mag_1d_cal` spec refitted on the target, `smear=False` giving `har5_cal` and `smear=True` giving `har5_cal_bc` (2.5), printing the residual SD s and the smearing factor at each refit; `closed_pairs(t_refit, origins, horizon)`, the label-closure filter of 2.3 that every fit in lib calls.
4. Engine: a port of `goal_research/vol_core/lib.py` (source transformation of the frozen engine with every pattern counted; band, minimum and target hook `X['f']`), the input build of `vol_core/build_inputs.py` (I, F, trips written to `research_V0.11/cache/`), and four new hooks that are neutral by default: (i) `bid_mask`, a daily 0/1 multiplier on range-bid buys; (ii) the price-dependent minimum max(10 USD, 0.00026 BTC × price); (iii) a value-percentile override for reduced-mode variants (port of `goal_research/core_risk_shape/scripts/onchain_build.py`, the C9b patch); (iv) a deposit stream (port of `synth/verify_added_direction_notes/code/dep_full.py`). The short-leg engine is a port of `extra/short_leg_small_venue/code/ilib_r.py` (`neutral_X`, `run_i`, X layout).
5. Benchmark series (2.5) at 85, 250 and 1,000 USD and at `cex0`, `cex10`, `cex25`: V7ns, v7z, v7q, V7, hold; saved to `research_V0.11/cache/bench_*.pkl` with their SHA-256.
6. Sleeve simulators: ports of `goal_research/zero_fee_edge/` (`load.py`, `sims.py`, `rules.py`: the crash-buy, −4% in 60 minutes, exit at +1% or after 240 minutes; the no-stop ladder, EMA-1440, g 2%, K 5) and `goal_research/vol_core/rangebid.py`; the harvest-ladder arithmetic of `tests/test_v81_harvest.py` (read, not modified).
7. Statistics of 2.8: stationary bootstrap and Politis-White block length; paired bootstrap of metric differences; Ledoit-Wolf studentized Sharpe-difference test; fixed-b HAC; DM-HLN; Clark-West; MCS; StepM; SPA; Holm; BH; DSR through `trials.Trials.dsr` with measured skew and kurtosis; PBO (CSCV); log score, Brier and its decomposition; CORP reliability with consistency bands; calibration slope and intercept; DeLong; Kupiec, Christoffersen and the Acerbi-Szekely ES test; CRPS and interval score; Kaplan-Meier with censoring; date-cluster bootstrap.
8. The crash registry of 2.7, frozen to `out/crash_registry.csv` and `out/crash_registry.sha256`.
9. `synthetic()`: stationary-bootstrap series of demeaned returns for development (2.13).

**Acceptance checks.** All must pass; otherwise no batch runs and RESULTS.md records why.
- A1. With neutral hooks the hooked engine reproduces the frozen engine's daily values exactly (max relative difference < 1e-9); `bid_mask` of all ones reproduces V7ns and all zeros reproduces v7z exactly.
- A2. V7ns, 2014-01-01 to 2025-12-08, 1,000 USD, `cex0`: CAGR within ±2 points of 71% and MaxDD within ±1.5 points of −65.5% (charter section 3). If `extra/goal_feasibility/out/series.pkl` still exists, the 85 USD V7ns daily returns correlate ≥ 0.999 with its `V7ns` series on common days.
- A3. `rv1_daily()` matches `data/research_cache/rv.csv` (the cache of `magnitude.daily_rv`, 1-minute RV) on common days (median absolute relative difference < 1%).
- A3b. `har_benchmark(h, target='rv1', smear=False)` reproduces `magnitude.walk(D, h, cal=True).pred` for h = 1 and 7 (max relative difference < 1e-9), which pins the port of the spec before it is refitted on RV5.
- A3c. `rv5_daily()` from the minute closes matches the sum of squared returns of the store's 5-minute frame, where the store has one (median absolute relative difference < 1%).
- A4. On 100 null simulations of 20 correlated zero-mean series, StepM, SPA and MCS keep the familywise error ≤ 7% (Monte Carlo tolerance) and DM-HLN keeps size ≤ 7%; fixed-b critical values reproduce the Kiefer-Vogelsang table at b = 0.1 to two decimals; Kaplan-Meier matches a hand-computed example.
- A5. gap_verify_added_direction_notes-H4 (below).
- A6. The trial wrapper refuses an unregistered call (a unit test in `research_V0.11/test_lib.py`).
- A7. Label closure (2.3): a unit test feeds every fit function in lib a pair whose outcome closes after the refit time and checks that it is dropped; a scorer given an origin later than window_end − H raises.

**L.1 gap_verify_added_direction_notes-H4 (deterministic): crash-registry robustness.** Episode counts and V7ns capture ratios change by at most 1 episode and at most 0.03 median capture across three pinned daily-close definitions: the engine's last 5-minute bar, the Bitstamp 00:00 UTC close, and the crash note's close file (`extra/crash_tail_model/out/btc_daily_close.csv`, if present). Data: Bitstamp minutes 2014-01-01 to 2026-12-08. Output: counts per event definition and era, median capture, sum-of-log capture. Pass: both tolerances met. Fail: the registry is kept on the engine close and the borderline set (±0.25% of a threshold) is printed beside every crash result. Consequence: the registry hash is frozen for all crash entries.

---

## 4. Batch B1: crash model, price/vol and implied-vol layers

Shared data: `lib.fred()` for NASDAQCOM (1971+), NIKKEI225 (1949+), DCOILWTICO (1986+), SP500 (FRED's 10-year window), VIXCLS, VXNCLS (2001+), OVXCLS (2007+); Binance spot daily klines for the alt block ETH, LTC, XRP, BNB, ADA, BCH, LINK, TRX (2018-06 onward, the crash note's transfer block); BTC daily closes and HAR σ̂ (`har5_cal_bc`, 2.5); Deribit DVOL daily (2021-03-24+) and Binance BVOL (2023-06-20+); the crash registry (2.7). Traditional assets use trailing-EWMA σ̂ (2.7). Every origin and recalibration obeys the horizon rule of 2.3 (H = 7 or 30 days). Family F-CRASH. Holm across the pooled traditional-market tests of this batch (H1, H2, H5); StepM across the BTC members of F-CRASH in B1 and B2 (Δlog-score vs Layer 0, date-cluster stationary bootstrap).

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
- **Pass →** the layer enters the passed-layers model M* (B3's second counted arm) and the weight-0 crash monitor (crash_tail_model-R6), scored on the vault dates. **Fail →** the layer is dropped from M*; M* uses the flags that pass in B1-B2, or Layer 0 alone. Either way, B3's primary gate model M0 contains F3 and F4, fixed a priori (B3).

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
- **Statement.** Layer 0 with online recalibration (expanding Platt on past forecast-outcome pairs whose horizon had closed by the refit time, 2.3; refit monthly) stays calibrated after the ETF break: reliability slope within [0.7, 1.3] and calibration-in-the-large within ±25% of the observed rate, in every BTC era (2014-17, 2018-21, 2022-23, 2024-01-11 onward); Layer 0 without recalibration does not.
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
- **Pass (below 1) →** an advisory note "post-flush: de-risking not urgent" is logged beside the core in shadow; it has no effect on any order, real or paper. It can never become a guard that blocks or delays a de-risking sell: "exits always pass" (D9.1, 2.12) is an invariant, and the earlier wording here (a shadow guard that blocks non-urgent de-risking sells for 4 hours) contradicted it. Any delay rule would need its own PREREG and the owner's approval. **Other outcomes →** recorded; nothing changes.

---

## 5. Batch B2: crash model, crypto flags and the Crypto Carry replication

Shared data: Binance funding (`data/research_cache/funding/`, 2020-01+), premium index (`.../premium/`), open interest (`.../metrics/`, 2020-09+), quarterly futures daily klines (lib enumeration; 2020-09+), Binance spot daily klines with number of trades (BTCUSDT, 2017-08+), Coin Metrics MVRV and supply (`frozen/cm_btc.csv`, lag 1 day), BTC daily closes and σ̂, the crash registry. Windows: the 2020 row of 2.3 for derivative inputs, the standard S1/S2 for Coin Metrics and Binance counts; origins and refits obey the horizon rule of 2.3 (H = 7 and 30 days, 1 and 3 months in B2.2, 90 days in B2.3, 30 days in B2.4). Missing inputs give flag = 0 (2.7). Family F-CRASH (StepM across BTC members with B1; Holm cross-check).

### B2.1 crash_tail_model-H4: unified crypto crash model (test_now)
- **Merged:** derivatives_positioning-H1 (flag F1), derivatives_positioning-H7 (flag F2).
- **Statement.** Layer 0 plus F1 carry extreme (annualized front-quarter basis, or the 30-day mean of funding as the pre-declared second proxy when the basis is missing, in its expanding top decile) plus F2 leverage build-up (30-day change of open interest in BTC terms minus the 30-day price change, in its expanding top decile), with β = +0.4 per active flag, gives better-calibrated P(F7) and P(F30) than Layer 0 on BTC and ETH pooled.
- **Sources.** BIS WP 1087 (Schmeling-Schrimpf-Todorov); derivatives_positioning §1, §6; Amberdata/K33 (weak).
- **Seen (F1).** F1's funding proxy re-tests the tail signal of research V0.06 test 7 on the same pre-vault data (P(drop ≥ 10% in 30 days) in the top decile: premium 7-day mean 64.7% vs 33.2%, t = 2.81; funding 7-day mean t = 1.10). That test failed because the old vault had no top-decile day. Its 2 trials are counted in F-CRASH (2.9) and the seen hurdle t ≥ 3.8 applies (2.8).
- **Data.** As above, BTC 2020-09+, ETH OI 2021-12+.
- **Metric.** Δlog-score vs Layer 0 per event; Brier reliability by era; date-cluster bootstrap.
- **Benchmark.** Layer 0 (with recalibration if B1.3 passes).
- **Pass.** Δlog-score CI excluding 0 and calibration-slope CI covering 1, in both 2020-09 to 2023-12 and 2024-01 to 2025-12-08 (origins per 2.3), **and** the pooled date-cluster-bootstrap t of Δlog-score over both sub-windows ≥ 3.8 (seen hurdle).
- **S3.** If F1 is never active in S3 (as funding and premium were not in V0.06 test 7), F1's own S3 check is recorded "S3 kill not applicable" (2.3); the S3 kill still applies to F2 and to the combined model where flags are active.
- **Trials.** 2 (F7, F30), plus the 2 earlier V0.06 test 7 trials in N.
- **Power.** About 25-40 date clusters: expected underpowered (labelled descriptive unless the pooled CI is decisive).
- **Pass →** F1 and F2 enter M*. **Fail →** they stay out; the crash monitor logs them at weight 0.

### B2.2 derivatives_positioning-H12V: post-publication replication of Crypto Carry Table 8 (test_now)
- **Merged:** crash_tail_model-H3.
- **Statement.** A high standardized annualized front-quarter basis predicts more negative realized skewness of daily spot returns over the next 1 and 3 months, and lower spot returns, after the paper's sample (from 2022-02).
- **Sources.** BIS WP 1087 (2023), Table 8 (OKEx skew −0.21*** at 1 month, −0.14*** at 3 months; returns −0.05***, −0.14***).
- **Data.** Coin-margined and USDT-margined quarterly klines (front quarter, roll 7 days before expiry) → annualized basis, standardized on an expanding window; BTC daily closes; **evaluation origins 2022-02-01 to 2025-12-08 − h** (the 1-month and 3-month windows close by 2025-12-08, 2.3; S3 kill-only on the same rule); ETH as a kill-only sign check.
- **Metric.** Regression of the next-1-month and next-3-month realized skewness (and return) on the basis, sampled on non-overlapping windows; HAC (Newey-West lag ≥ horizon in days) plus a block bootstrap; for overlapping long horizons the t is divided by √h (Hjalmarsson) as a cross-check.
- **Benchmark.** Zero slope.
- **Pass (replicates).** Same sign as the paper and p < 0.05 after Holm, for skewness at 1 or 3 months. The return regressions are reported and counted in the same Holm family as the failed funding/premium core filter (they cannot pass on their own).
- **Trials.** 6 (BTC: skew 1m, skew 3m, return 1m, return 3m; ETH: skew 1m, 3m).
- **Power.** About 46 non-overlapping months (1-month), 15 (3-month): descriptive for the 3-month horizon.
- **Pass →** F1's prior is the paper's; the crash monitor records the basis. **Fail →** F1's prior drops to [?]; B2.1's result is read with that label.

### B2.3 onchain_valuation-H1: valuation as a tail-risk predictor (test_now)
- **Statement.** An adaptive MVRV-Z (one fixed spec: 2-year trailing σ) plus the distance of price from realized price (CapMrktCurUSD / CapMVRVCur) predicts P(peak-to-trough drawdown ≥ 30% within the next 90 days) better than the base rate and better than the same model on price-only inputs (Mayer multiple, drawdown from the all-time high).
- **Sources.** Glassnode MVRV x Mayer bands; Grobys et al. 2026; onchain_valuation §1 (tail use untried).
- **Data.** Coin Metrics + BTC daily closes, origins 2014-01-01 to 2026-05-23 (S3 origins = 2025-12-09 to 2026-05-23); logistic refit quarterly, walk-forward, on rows whose 90-day outcome window had closed by the refit date (embargo 90 days, 2.3); the last S1 and S2 origins are 90 days before each window's end.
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
- **Seen ((B)).** The funding-or-premium half of the joint flag re-tests research V0.06 test 7 on the same pre-vault data (B2.1); its earlier trials are counted once in F-CRASH (2.9), and (B) carries the seen hurdle t ≥ 3.8 (2.8). (A) is not seen.
- **Data.** Binance spot BTCUSDT daily klines (number of trades), Bitstamp closes; origins (A) 2017-08 to 2025-12-08 − 30 days, (B) 2020-01 to 2025-12-08 − 30 days (2.3).
- **Metric.** Conditional probability ratio vs the base rate and vs the matched comparison group; 30-day block bootstrap.
- **Benchmark.** Base rate; (A) the high-return/no-spike group; (B) the larger single-flag ratio.
- **Pass.** Ratio ≥ 1.5 with CI excluding 1 in both S1 and S2 (and, for B, above the larger single-flag ratio, with the bootstrap t of the log ratio ≥ 3.8 pooled over S1 and S2).
- **S3.** If a flag has no active day in S3, its S3 check is recorded "S3 kill not applicable" (2.3).
- **Trials.** 2.
- **Power.** Few flag episodes (descriptive unless the CI is decisive).
- **Pass →** the flag enters M* (β = +0.4), not M0. A V7ns size cap on flag days is **not** tested here; it would need a later PREREG. **Fail →** recorded.

---

## 6. Batch B3: crash gating of short-vol sleeves, sleeve risk controls, the core cut

Shared infrastructure: the engine with `bid_mask` (L.4), the sleeve simulators (L.6), and two crash models, both frozen (hashes written to `out/m0.sha256` and `out/mstar.sha256`) before B3 runs:
- **M0, fixed a priori (primary).** Layer 0 of 2.7 without recalibration + F3 (run-up) + F4 (calm compression), each β = +0.4. Written now and used whatever B1-B2 show. All its inputs are BTC prices, which exist from 2011, so M0 is the same model in S1 and S2.
- **M\*, the passed-layers model (second counted arm).** Layer 0 (recalibrated if B1.3 passed) + every layer or flag that passed in B1-B2, each with β = +0.4 (the IV term with the sign fixed by B1.2); if nothing passed, M* = Layer 0. If M* equals M0, its arms are recorded "not run: identical to M0". Because the composition of M* is chosen on BTC S1/S2 crash outcomes and B3 is then judged on the same BTC S1/S2, **the 9 data-decided inclusion choices** (the B1.1 layer, F4b, the IV bottom-tail term, the IV top-tail term, recalibration, F1+F2, the MVRV flag, attention flag (A), joint flag (B)) are registered as 9 F-SLEEVE trials (`kind='variant'`, note "M* composition") and enter the DSR N of every M* arm (and of B3.2's M* arm in F-RISK).
- **Missing inputs.** A flag whose input does not exist on a day is 0 on that day (2.7). M*'s later inputs (funding and premium from 2020, open interest from 2020-09, DVOL from 2021-03-24, Binance trade counts from 2017-08) therefore make M* a different model in S1 than in S2.
- **Where each model is judged.** M0: S1 and S2. M*: in full in S2 (2022-01-01 to 2025-12-08), where all its inputs exist; in S1 only as **M\*_S1** = M* restricted to the inputs that exist on 2014-01-01 (Layer 0, F3, F4, F4b, the MVRV flag, whichever of them are in M*), and the S1 half of an M* pass refers to M*_S1. Days on which a later input was 0 are not counted as evidence for that input.
- Windows: S1, S2, S3 kill-only. Families: F-SLEEVE (SPA gate, then StepM on ΔCVaR vs the ungated/always-on benchmark) and F-RISK for B3.2. The primary verdict of B3.1 and B3.2 is the M0 arm; the M* arms are reported as a second, separately counted verdict.

### B3.1 crash_tail_model-H6: Amber/Red gate on short-vol sleeve buys (test_now)
- **Merged:** venue_decision_integrated-H5 (range bid on/off at 0, 0.10 and 0.25%), volatility_regimes-H5 (stress pause of the range buy).
- **Statement.** Pausing new short-vol sleeve buys (the range bid on idle cash; harvest-ladder bids) while the crash model's P(F7) is Amber or Red improves account CVaR and MaxDD vs always-on (V7ns) at CAGR ≥ V7ns − 1 point, and is no worse than always-off (v7z) on CAGR. Primary: with the a-priori model M0.
- **Sources.** crash_tail_model §4 (actions, priority (a)); `vol_targeted_core.md` (v7z MaxDD −49.0% vs −65.5%); research V0.06 test 4.
- **Data.** Engine V7ns at 85 and 1,000 USD, `cex0` and `cex25`, 2014-01-01 to 2026-12-08 (S3 kill-only); `bid_mask[t]` = 0 on gated days.
- **Arms.** Primary: G1-M0 (pause on M0 Amber or Red), G2-M0 (pause on M0 Red only). Second counted verdict: G1-M*, G2-M* (judged on M*_S1 in S1 and full M* in S2, see above). Reported (counted): the range bid on/off at `cex0`, `cex10`, `cex25` (venue_decision_integrated-H5).
- **Metric.** Account CAGR, MaxDD, CVaR 5% of daily returns; sleeve P&L inside crash windows.
- **Benchmarks.** V7ns (always on) and v7z (always off).
- **Pass.** For an arm: MaxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 point, in S1 and S2, and CAGR ≥ v7z's in S1 and S2; SPA gate of F-SLEEVE p < 0.10 and StepM p < 0.05 on ΔCVaR. An M* arm's pass is reported as "passed with a data-chosen model" and needs the M0 arm of the same pause rule not to have failed with the opposite sign in S2.
- **Trials.** 5 (G1-M0, G2-M0, G1-M*, G2-M*, the range-bid report), plus the 9 M* composition choices in F-SLEEVE's N.
- **Checks.** (a) placebo: the model's state series shifted by random 30-365 days; (d) the three cost levels.
- **Pass →** shadow family `v7g` (V7ns with the passing gate; M0 if both pass) in the loop, judged on the vault dates against v7z and V7ns; guard default "gate on" in shadow only (2.12). **Fail →** v7z remains the reference; the gate is recorded [N].

### B3.2 crash_tail_model-H7: core partial cut on Red (test_now, conditional)
- **Merged:** onchain_valuation-H2.
- **Runs.** The M0 arm always runs (M0 is fixed a priori; expected to fail, run once to close the question). The M* arm runs only if M* contains at least one layer or flag that passed in B1-B2 and differs from M0; otherwise it is recorded "not run: no crash input passed" or "not run: identical to M0".
- **Statement.** While the model's P(F30) is Red and V7ns is long, holding 50% of V7ns's target improves MaxDD and CVaR at CAGR ≥ V7ns − 1 point. Expected to fail; run once to close the question.
- **Sources.** crash_tail_model §4 break-even (p* = 0.48 for F30 windows vs a 0.33 base).
- **Data.** Engine with target hook `X['f'](E5) = 0.5·E5` on Red days, walk-forward from 2018 with the model frozen, 85 USD, `cex0` and `cex25`. The M* arm uses M*_S1 in 2018-2021 and full M* in S2 (B3 shared infrastructure).
- **Metric.** (i) Precision of Red days on F30 crash-window days (origins per 2.3); (ii) CAGR, MaxDD, CVaR vs V7ns.
- **Benchmark.** V7ns.
- **Pass.** Precision ≥ 0.48, and MaxDD and CVaR better at CAGR ≥ V7ns − 1 point in S1 (from 2018) and S2, and F-RISK SPA p < 0.10 with a Holm-adjusted bootstrap p < 0.05 on ΔCVaR, and |t| ≥ 3.0 on the CVaR difference.
- **Trials.** 2 (M0, M*), plus the 9 M* composition choices in F-RISK's N for the M* arm.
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

---

## 7. Batch B4: core risk overlays and the core claim on the V7ns engine

Shared infrastructure: the engine port (L.4) with the target hook `X['f'](E5, I)` (daily multiplier applied to the 5-minute target, rounded to 0.01 as in `vol_core/run_ctrl.py::scale_fn`), the benchmark series (L.5), and for B4.2 the harvest-sleeve simulator (L.6). Capital 85 USD unless stated; `cex0` and `cex25`. Families: F-RISK for B4.1 and B4.3 (SPA gate p < 0.10, then StepM; Holm cross-check), F-SLEEVE for B4.2, F-FALLBACK, F-CORECLAIM (descriptive).

### B4.1 sizing_risk_drawdown-H1: walk-forward shrunk-Kelly cap on the core (test_now)
- **Merged:** books_systematic-H1, books_systematic-H1V (SR-prior diagnostic), sizing_risk_drawdown-H9V (fat-tail check).
- **Statement.** Capping V7ns's exposure at a fraction of the growth-optimal Kelly fraction, estimated only from the past, lowers MaxDD and CVaR at CAGR ≥ V7ns − 1 point, and does so more efficiently (Calmar) than a fixed 0.75 × V7ns.
- **Sources.** MacLean-Thorp-Ziemba; Baker-McHale 2013; Rising-Wyner 2012; Carver 2020 (planning SR); Harvey-Liu.
- **Arms.** A: half-Kelly cap from the Harvey-Liu trial-adjusted SR prior (books_systematic-H1V prior (ii)), **estimated on S1 only and evaluated in S2 only**: SR_prior = the Harvey-Liu adjustment of V7ns's annualized Sharpe over 2014-01-01 to 2021-12-31, with N = the count of core-variant trials in `trials.BACKFILL` plus this family's arms; σ_V7ns = the annualized SD of V7ns daily returns over the same S1 window; cap = min(1, 0.5 × SR_prior / σ_V7ns), fixed from 2022-01-01. (The earlier draft fixed this cap for the whole run from 2014 with SR and σ from 2014-2025, which is the test period: look-ahead.) B: walk-forward, each 1 January from 2017, μ̂ and σ̂ of V7ns daily returns from an expanding window (at least 3 years), f̂ = μ̂ / σ̂², k* = Ŝ²T / (Ŝ²T + 1) (Ŝ the daily Sharpe, T the days), cap = min(1, 0.5 × k* × f̂). C: as B without the 0.5. Diagnostic only (not an arm, labelled in-sample): g(f) by block bootstrap at f ∈ {0.25, 0.5, 0.75, 1.0} with f* and half-f* under Carver's external planning SR 0.24 (one rule, one instrument), the Harvey-Liu prior and the backtest SR haircut by 25%; and f_emp = argmax mean log(1 + f·r) walk-forward vs the lognormal f* per year (H9V).
- **Data.** Engine V7ns daily returns 2014-2025-12-08; the cap applies from 2017 (B, C) or from 2022-01-01 (A).
- **Metric.** Log growth, CAGR, MaxDD, CVaR 5% of daily returns, time under water.
- **Benchmarks.** V7ns (cap 1.0), fixed 0.75 × V7ns, hold.
- **Pass.** MaxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 point, and Calmar better than the fixed-fraction line at equal MaxDD (interpolated between fixed fractions 0.5, 0.75, 1.0), in 2018-2021 and in 2022-2025-12-08 (arm A: in 2022-2025-12-08 only, so a pass of A rests on one window and is labelled descriptive, 2.8); F-RISK SPA and StepM on ΔCVaR.
- **Trials.** 3.
- **Checks.** (b) S0 backcast for arm A with its S1-estimated cap frozen (kill-only); B and C have no S0 check (their 3-year estimation window does not fit in S0); (d) the three cost levels.
- **Power.** MaxDD has a handful of cycles (descriptive for MaxDD); CVaR is the inferential metric.
- **Pass →** shadow family `v7k` in the loop, judged on the vault dates; the owner's card shows the range of f across priors. **Fail →** the card shows the f range only ("how much to bet" has no tested rule).

### B4.2 tricks_lore-H7: firing audit of the coded V0.10 sleeve limits (test_now)
- **Merged:** sizing_risk_drawdown-H3, re-scoped (see "Dropped" below).
- **What the code does** (`app/authority.py` docstring and `LIMITS = dict(max_dd_pct=20., max_day_loss_pct=5., strike_days=3)`; `app/loop.py::hv_limits` and `_hv_real`; 2.5): (1) **sleeve loss limits**: the envelope's daily loss limit (5% of the account equity set when the authority is switched on) and drawdown limit (20%) are measured on the real harvest sleeves only (the envelope allows only `harvest`), marked to market with flows taken out; a breach pauses the harvest route and blocks any promotion; (2) **strike days**: a real sleeve whose own test does not hold on 3 days in a row while the loop's standing against V7 is negative is paused; its resting buy is cancelled and its free cash goes back to the account, where the core takes it (`core_resize_on_budget`); (3) **the authority freeze**: a 20% drawdown of the whole account from its time-weighted peak, or a 5% loss in one day, freezes every raise, promotion and new authority, while lowering goes on; only the owner lifts it. None of the three cuts core exposure or locks cash.
- **Dropped (the core-with-deposits comparison).** The earlier draft modelled the envelope as a cash-locking account floor and compared (a) no envelope with (b) the envelope on V7ns with deposits, with a pass that would "relax the account-level floor". Under the coded rules the core with deposits is the same path with or without the envelope (the freeze stops only raises, promotions and new authority, which a V7ns backtest does not contain), so that comparison is degenerate and is not run; policies (c) fixed 0.75 × V7ns and (d) the Grossman-Zhou floor are dropped with it (0.75 × V7ns remains a benchmark of B4.1).
- **Fixed constraint.** No outcome of B4.2 may remove or loosen the authority freeze (3). It is an operational fuse on authority, AI and ladder raises during a drawdown, which no backtest here values; it is out of scope of every test in this PREREG (2.12).
- **Statement.** On the harvest sleeve, the coded limits (1) and (2) fire rarely and cost little, or they cut the sleeve's drawdown enough to be worth their cost; if not, the volatility-scaled alternative (e) does.
- **Sources.** tricks_lore-H7 (FTMO 5%/10% with floating losses counted; pod practice 5%/7.5%); Kaminski-Lo 2014; local drawdown-brake failure; sizing_risk_drawdown Derivation 5 (kept only as the reason the deposit lens was considered).
- **Policies.** (none) the harvest sleeve with no pause (benchmark); (b) the coded limits (1), plus the strike-day rule (2) where lib can recompute the route's own test walk-forward (otherwise (2) is recorded "not replayable" and (b) is (1) alone); (e) volatility-scaled sleeve limits: daily limit = 2.5 × the sleeve exposure's HAR daily σ̂ (2.5), drawdown soft 10% (no new entries) and hard 20% (pause).
- **Data.** Replays of the harvest sleeve (L.6, the arithmetic of `tests/test_v81_harvest.py`), 2016-01-01 to 2025-12-08 (S1 = 2016-2021, S2 = 2022-01-01 to 2025-12-08; S3 kill-only), at 85, 250 and 1,000 USD, equity marked to market including open lots, the day reset at 00:00 UTC. On a pause the sleeve's free cash goes to the V7ns core, as the code does, so the account-level effect includes the core's return on the released cash. The crash-buy shadow is replayed under the same limits as one descriptive run (the code does not put it under the envelope).
- **Metric.** Firings a year; sleeve CAGR cost; sleeve MaxDD and CVaR 5%; account-level P&L forgone after each pause (the sleeve P&L forgone minus the core's return on the released cash).
- **Decision rule.** Keep a coded limit as it is if it fires ≤ 3 times a year and costs ≤ 1 CAGR point of the sleeve, or cuts sleeve MaxDD by ≥ 25%, in S1 and S2. Otherwise propose (e) if (e) meets that criterion with StepM p < 0.05 within F-SLEEVE; otherwise report both.
- **Trials.** 2 in F-SLEEVE ((b), (e) against no pause), plus 1 descriptive run (crash-buy shadow).
- **Consequence →** a sleeve-limit change only as a shadow default and an owner proposal (2.12); the sleeve's live limits change only with the owner's approval and the 24-hour wait. The authority freeze (3) is unchanged by any outcome. **Neither criterion met →** the coded limits stay and the audit numbers go to the owner's risk card.

### B4.3 trend_momentum-H1: fixed 50/50 blend of V7ns with a literature trend ensemble (test_now; observation record of the core-shape blend family)
- **Merged:** trend_momentum-H1V (exact Zarattini rule and fidelity check).
- **Seen: this is the core-shape blend shape.** The core-shape gate (`research_notes/מחקר תחרותי לפי המטרה/gap_core_risk_shape_gate.md` §0.4-0.10) already ran C6 = 50/50 V7ns + R5, C7 = 50/50 v7z + R5 and C8 = 50/50 v7z + R3 on the same 2014-2025-12-08 data; the family failed on PBO 0.66-0.78 (bar < 0.25), and "trend blends and vol sizing cut drawdowns but cost 4-44 points of CAGR"; C8 was kept only as an observation record with no route to money. B4.3 differs only in the ensemble (four components instead of one), so it is judged as a new member of that family, not as a fresh mechanism: its PBO is computed over the whole family and its DSR counts the family's trials (Pass below).
- **Statement.** Averaging V7ns's daily target with a fixed literature ensemble (forecast combination, not replacement) lowers MaxDD by at least 8 points at CAGR ≥ V7ns − 1 point.
- **Sources.** Zarattini-Pagani-Barbon 2025; Carver (EWMAC); Hurst-Ooi-Pedersen; the bot's R3/R5 results.
- **Components** (published parameters, no tuning): the bot's trend references R3 and R5 as defined in trend_momentum.md; the Zarattini nine-lookback Donchian Combo with its ratcheting Donchian-midline trailing stop (lookbacks 5 to 360), binary-average form (exposure = share of the 9 models long); Carver EWMAC 4/16 + 8/32 + 16/64, long when the combined forecast is positive. Ensemble = mean of the component exposures; blend = 0.5 × V7ns target + 0.5 × ensemble, rounded to the 0.00026 BTC minimum at 85, 250 and 1,000 USD.
- **Fidelity gate (before any blend result).** The reimplemented Combo, 2015-01-01 to 2025-03-19, gross, must match the paper within ±0.10 Sharpe and ±3 points MaxDD (paper: 1.58 and 19%). A mismatch is fixed in code, never in parameters; if it cannot be matched, the Zarattini component is dropped and the result is labelled.
- **Data.** Engine with the target hook, 2014-2025-12-08, fees 0% and 0.25%.
- **Metric.** MaxDD, monthly CVaR 5%, CAGR, Sharpe. Each component alone vs V7ns is reported (4 descriptive runs, counted).
- **Benchmarks.** V7ns, hold, each component.
- **Pass.** MaxDD ≥ 8 points better than V7ns and CAGR ≥ V7ns − 1 point, 90% block-bootstrap CI of ΔMaxDD excluding 0, at both fee levels, in S1 and S2; F-RISK SPA and StepM; **and** the family PBO (CSCV, 16 contiguous blocks, Calmar, `cex0`, 85 USD) over C0, C1, C2, C3, C4, C5a, C5b, C6, C7, C8, C9a, C9b, C10a, C10b (as rebuilt by lib, B4.5 (3)) plus the B4.3 blend is < 0.25 (the gate's own G4 bar); **and** DSR ≥ 0.95 with N = F-RISK's count + `trials.BACKFILL` + the gate's 21 counted variants + the 44 earlier core trials it lists (35 vol_core, 9 competitive), without double counting what BACKFILL already holds. If the PBO bar fails, B4.3 is recorded as an observation record beside C8's, with no shadow family and no route to money.
- **Trials.** 1 (+4 descriptive), plus the core-shape trials in N.
- **Checks.** (b) S0; (c) cross-asset (trend is not BTC-specific; ETH, LTC, XRP, BNB, ADA with V7ns's price-only rule as the same-asset baseline); (d) specification curve.
- **Pass →** shadow family `v7b` in the loop; the continuous target triggers sizing_risk_drawdown-H4 (D11). **Fail (including on the family PBO) →** recorded as an observation record of the blend family; adopting a blend stays an owner risk-preference decision, as for C8.

### B4.4 books_crypto-H11V: a price-only value input for V7ns's reduced mode (test_now)
- **Merged:** books_crypto-H1 (variant b, price over a 4-year exponentially weighted VWAP, is arm 2).
- **Statement.** With the on-chain feed empty since 2026-05-24, V7ns runs in reduced mode (the C9b patch: value percentile from the Mayer ratio). A fixed-origin power-law residual percentile recovers at least half of the reduced mode's CAGR gap to full V7ns.
- **Sources.** Baquero-Menezes 2026 (power law best at 12-24 months in walk-forward DM; exponent origin-sensitive); Molnar 2026; Burger 2019.
- **Arms.** PL: OLS of log price on log(days since 2009-01-03) on all past daily closes (Coin Metrics `PriceUSD` before 2011-08-18 via `ext_d1`/`cm()`, Bitstamp after), refit on the first day of each quarter, expanding percentile of the residual. VWAP: price / exponentially weighted VWAP with span 1,461 days (Bitstamp daily volume), expanding percentile. Robustness (counted): PL with the origin moved to 2010-01-03.
- **Outcome-free gate (first).** The quarterly exponent path 2014-2026 is printed, and Spearman ρ between each arm's percentile and the MVRV percentile (2014-01 to 2026-05) must be ≥ 0.7 for that arm to run.
- **Data.** Engine runs C0 (full V7ns with MVRV), C9b-Mayer (current reduced mode), C9b-PL, C9b-VWAP, C9b-PL+1y (value-percentile override hook, port of `core_risk_shape/scripts/onchain_build.py`), 2014-01-01 to 2026-05-23 (S3 = 2025-12-09 to 2026-05-23, kill-only).
- **Metric.** CAGR, Sharpe and MaxDD gap to C0; correlation of the daily target exposure with C0.
- **Pass.** An arm recovers ≥ 50% of C9b-Mayer's CAGR gap to C0, with MaxDD no worse than C9b-Mayer + 2 points and exposure correlation with C0 ≥ C9b-Mayer's + 0.05, in S1 and S2; Holm across PL and VWAP; the robustness arm of the same sign. If C9b-Mayer's gap to C0 is below 1 CAGR point in both windows, the result is "no gap to recover" and nothing changes.
- **Trials.** 3.
- **Pass →** the arm is shadowed in the loop as the candidate reduced-mode fallback against the live Mayer fallback; switching the live fallback changes core exposure and needs the owner's approval and the 24-hour wait. **Fail →** the Mayer fallback stays.

### B4.5 methodology-H6: the core claim with dependence-robust tests (test_now, descriptive)
- **Merged:** books_systematic-H2 (Masters permutation), oss_bots_architecture-H7 (random-timing test), methodology-H7 (backcast rung).
- **Statement.** V7ns beats hold (earlier p = 0.005 for ΔSharpe +0.35, 2014-2025) under tests that respect dependence and the number of core variants tried.
- **Procedures.** (1) Ledoit-Wolf studentized time-series bootstrap of ΔSharpe V7ns − hold; (2) Hansen SPA of the core set against hold; (3) MCS (90%) over {V7ns, the B4.3 ensemble, hold, every core variant reproducible with lib (the C1-C8 set of `core_risk_shape/scripts/gate_is.py` and the `vol_core` specs)}; (4) Masters permutation: 1,000 permutations of whole daily returns (the 5-minute path rebuilt from permuted days; on-chain inputs kept by calendar date), V7ns rerun on each, ΔSharpe vs hold; (5) random timing: 10,000 random-timed position paths with V7ns's exposure-days and holding-period distribution, V7ns's Sharpe percentile; (6) backcast S0 at 0.25%: sign of ΔSharpe V7ns − hold and V7ns − ensemble.
- **Data.** Engine V7ns, hold, ensemble, 2014-01-01 to 2025-12-08 (S3 reported), 0% and 0.25%.
- **Report (no pass bar, no alpha).** Whether p ≤ 0.05 survives (1); SPA p (2); whether the MCS excludes hold and contains V7ns and the ensemble (3); permutation p (4); percentile > 97.5 (5); backcast sign (6).
- **Trials.** 6 procedures.
- **Consequence.** The numbers go into the owner's goal card and the report. If (1) or (4) gives p > 0.05, the report states that "V7ns beats hold" is not established at 5% with dependence-robust tests. No trading change.

---

## 8. Batch B5: execution fidelity on CEX.IO quotes

Shared data: CEX.IO bid/ask minutes (`cex_quotes()`, 2024-09-30 to 2026-12-09), Bitstamp minutes, Binance minutes (USD-adjusted by a rolling 60-minute median ratio), CEX.IO public trade prints (`cex_trades()`, 2024-10-01+); V7ns target-change events from the engine (days on which the frozen engine changes the core position; 2016-01-01 to 2025-12-08, about 137+) and the 66 events of research V0.04 (2022-01 to 2026-11; 39 were used for selection in V0.04, so they are labelled seen); the composite reference = median of Bitstamp, Binance (USD-adjusted) and the CEX.IO mid. **Split by date (2.3):** fit = events and quote data 2024-09-30 to 2025-06-30 (for entries that also use pre-quote events, every event before 2025-07-01 is in the fit/early window); **held out = 2025-07-01 to 2025-12-08**; S3 (2025-12-09 to 2026-12-09, including the V0.04 events after 2025-12-08 and the post-2026-11-21 slice) is kill-only and descriptive and never counts toward a pass. Horizons (minutes to 4 hours) follow 2.3. Family F-EXEC (Holm over its decision tests; most entries are calibrations or descriptive with a fixed decision rule).

### B5.1 execution_small-H1: immediate collared execution vs the maker-first chase at 0/0 fees (test_now)
- **Merged:** execution_small-H9V (non-fill clean-up cost model), patents_formal-H14V (fill bounds from real trade prints).
- **Statement.** At the measured 0% maker and 0% taker, executing core target changes at once (a limit IOC at the touch, collared to the composite reference ± 10 bp) costs less than the V0.10 maker-first chase (join or one tick inside, 15-minute reprice, 4-hour fallback "h4"). The break-even fee gap g* = taker − maker above which waiting pays is a few bp.
- **Sources.** research_V0.04 RESULTS B; `app/execlearn.py`; Almgren-Chriss; Harris 1998; Handa-Schwartz 1996; V0.05 smart entry.
- **Policies.** Immediate; h4 (`execlearn.simulate(side, o, h, l, c, wait_h=4, maker=0, taker=0, half_spread=hs)`); h1 (1-hour fallback).
- **Fill rules (evaluation conditions, not arms).** Strict trade-through; through by ≥ 5 bp; trade-through × P = 0.25; and for events from 2024-10-01 the two print bounds (lower: the opposite quote crosses the posted price; upper: a print at or through it).
- **Half-spread per event.** From `alt_day` (2024-09-30+), else 2.2 bp.
- **Metric.** Mean implementation shortfall vs the decision price (bp), split into fill and non-fill legs, day-block bootstrap CI; tracking error of the executed path vs paper V7ns; g*.
- **D_nf arm (H9V).** For W ∈ {5, 15, 60, 240} minutes, a join-the-touch limit with strict trade-through; on non-fill record the drift in the trade's direction D_nf; regress D_nf on log spread, 1-hour RV and a trend-strength dummy on the events before 2025-07-01 (pairs closed per 2.3); out-of-sample MAE vs a constant (fit-sample mean) on the held-out events 2025-07-01 to 2025-12-08.
- **Benchmark.** h4, h1 and paper V7ns (zero-cost fill at the decision).
- **Pass.** Nothing in the policy comparison is fitted, so it is judged on every pre-S3 event: immediate ≤ h4 under at least 2 of the 3 fill rules both on the events before 2025-07-01 and on the held-out events 2025-07-01 to 2025-12-08 (and not worse under the lower print bound where quotes exist). D_nf: MAE ≥ 10% lower on the held-out events for W = 60 and 240 (Holm over 4); otherwise H1 uses the constant. S3 events (including V0.04's events of 2025-12 to 2026-11) are reported, kill-only.
- **Power.** The held-out window has about 10-20 core events: the held-out half is descriptive (2.8), so a pass can create only the shadow below.
- **Trials.** 5 (1 + 4).
- **Pass →** default core execution = immediate collared IOC while the live fee gap g < g*, **in shadow first** (recorded beside each core order as `alt_px` and on the replay venue); the live switch is an execution-policy change that needs the owner's approval. **Fail →** maker-first stays; g* is still reported.

### B5.2 execution_small-H2: survival model of fill probability for minimum-size limits (test_now)
- **Merged:** patents_formal-H5.
- **Statement.** P(fill within 5 min, 15 min, 1 h, 4 h | distance δ, spread in ticks, 1-hour realized volatility, hour, weekend) is predictable and better calibrated than the unconditional Kaplan-Meier per δ and than the current minute trade-through rule. (The earlier post-2026-11-21 dummy is dropped: it has no variation before S3; the post-2026-11-21 slice is reported as a descriptive calibration check of the pre-S3 model.)
- **Sources.** Lo-MacKinlay-Zhang 2002; Maglaras-Moallemi-Wang 2022; Arroyo et al. 2023.
- **Data.** Hourly synthetic buy and sell limits at δ ∈ {join, +1 tick inside, −2, −5, −10 bp}; filled when the opposite quote crosses strictly; censored at 4 h. Model: Kaplan-Meier plus a discrete-time logistic hazard on 5-minute intervals (sklearn `LogisticRegression`, L2, C = 1.0), refit monthly walk-forward on orders whose 4-hour censoring window had closed by the refit time (2.3) (the declared substitute for Cox/AFT). Orders placed 2024-09-30 to 2025-06-30 (fit window) and 2025-07-01 to 2025-12-08 (held out).
- **Metric.** Integrated Brier score and calibration slope at the four horizons.
- **Benchmarks.** Unconditional KM per δ; the minute trade-through rule.
- **Pass.** IBS ≥ 10% better than the KM base rate and calibration slope within 0.8-1.2, in the fit window (walk-forward scores) and in the held-out window 2025-07-01 to 2025-12-08. S3, and within it the post-2026-11-21 slice, kill-only and descriptive.
- **Trials.** 1.
- **Pass →** the model is adopted for research fill accounting (sleeves and H1's maker leg) and scheduled for a forward check against ≥ 30 real fills on the owner's PC. **Fail →** the conservative quote-crossing rule stays.

### B5.3 execution_small-H3: the bias of minute-bar fill proxies (test_now)
- **Merged:** oss_bots_architecture-H6.
- **Statement.** Fills simulated from Bitstamp minute highs and lows overstate fills relative to CEX.IO quote crossing and to CEX.IO trade prints; maker-policy studies need a haircut.
- **Sources.** Lo-MacKinlay-Zhang 2002; local Bitstamp 80.2% vs CEX.IO 75.1%; live 6 of 158 vs 100% simulated.
- **Data.** The B5.2 synthetic orders, 2024-09-30 to 2025-12-08 for the decision rule (S3 and the post-2026-11-21 slice reported beside it), scored under (a) Bitstamp minute trade-through, (b) CEX.IO quote crossing, (b′) the CEX.IO print upper bound; (c) live FillAudit levels and real orders are forward (owner's PC).
- **Metric.** Fill-rate ratios (a)/(b) and (b′)/(b) and the 1-hour markout given a fill, per arm. For oss_bots_architecture-H6: every sleeve that passed a screen in earlier research is rerun with touch = fill, trade-through by ≥ 1 tick, and next-bar fill.
- **Decision rule (pre-set).** If (a)/(b) > 2, every maker-policy result (V0.04 B, execlearn studies, sleeve replays) is rerun with the haircut before any policy decision, including B5.1's maker leg. A sleeve result "survives" only if its sign and ≥ 50% of its P&L survive the conservative rule.
- **Trials.** 1.
- **Consequence.** The haircut (or "no haircut needed") is written into lib.py and used by every later fill simulation.

### B5.4 microstructure_orderflow-H4: the delay-cost curve of core trades (test_now, descriptive)
- **Statement.** The mean signed drift in the trade's direction from the V7ns decision time to +5 min, 15 min, 1 h, 4 h, 12 h and 24 h.
- **Sources.** V0.05 smart entry (6-66 bp dearer); Almgren-Chriss alpha decay.
- **Data.** Engine target-change events 2016-2025-12-08, Bitstamp minutes.
- **Metric.** Mean and median signed drift (bp) per delay, day-block bootstrap CI.
- **Benchmark.** The same statistic at 1,000 random times with the same side mix.
- **Decision rule (pre-set).** Drift(1 h) ≥ 2 bp with a CI excluding 0 → "urgent": every rule that waits more than 15 minutes is rejected a priori (seasonality_calendar-H1 and -H17V, patents_formal-H2 stay closed). A CI including 0 up to 4 h → windows up to 4 h are allowed for later PREREGs.
- **Trials.** 1.

### B5.5 microstructure_orderflow-H6: candle spread estimators as a time-varying cost model (test_now)
- **Statement.** Abdi-Ranaldo and Corwin-Schultz estimators from Bitstamp (and Binance) daily OHLC track CEX.IO's time-weighted daily half-spread.
- **Sources.** Brauneis et al. (JBF 2021); zero_fee_edge (flat 2 bp).
- **Data.** Truth: time-weighted daily CEX.IO half-spread; fit window 2024-09-30 to 2025-06-30, held out 2025-07-01 to 2025-12-08; S3 (2025-12-09 to 2026-12-09, with the post-2026-11-21 slice) kill-only and descriptive.
- **Metric.** Spearman ρ and calibration slope of each estimate against the truth.
- **Benchmark.** Constant 2 bp.
- **Pass.** ρ ≥ 0.5 in the fit window and in the held-out window, with overlapping slope CIs.
- **Trials.** 2.
- **Pass →** the cost model c_t = a + b·AR_t (fit on the fit window only) replaces the flat 2 bp for pre-2024-09 high-turnover backtests in this and later research; sleeve candidates are re-scored and rank changes reported (no promotion from this). **Fail →** flat 2 bp stays, with the measured CEX.IO distribution as a stress.

### B5.6 venue_counterparty_risk-H2: calibrated stale/offset execution guard (test_now, descriptive)
- **Merged:** patents_formal-H2 (basis-aware timing within a window).
- **Statement.** Delaying a core trade while CEX.IO is stale-and-off (no quote change for ≥ 15 min and |gap to the composite| ≥ 40 bp) or offset (hourly |gap| > 50 bp) beats immediate execution against the Bitstamp reference.
- **Sources.** microstructure_orderflow-R5/H4; local episode 2026-10-29 (close at +94 bp).
- **S3-informed thresholds.** The 40 bp and 50 bp were set from the 801-day quote file with the 2026-10-29/30 episode in view (venue_counterparty_risk §3: 12 stale-and-off runs, only one of them, 2025-11-10, before S3). They are kept as written, judged only on pre-S3 events, and reported beside a pre-listed sensitivity grid (stale-gap 25/40/60 bp, offset 35/50/75 bp) that never selects. If no pre-S3 decision event meets the guard condition, the guard arm is recorded "not testable before S3" and its S3 numbers are descriptive only.
- **Arms.** Guard: wait until clear, cap 6 h, then a limit IOC at reference ± 10 bp. Basis window (patents_formal-H2): within 60 minutes after the decision, execute when the CEX.IO mid is at least 2 bp cheap (buys) or rich (sells) vs the composite, else at the deadline.
- **Data.** Engine target changes with CEX.IO quotes: 2024-10-01 to 2025-06-30 and held out 2025-07-01 to 2025-12-08 (nothing is fitted; both pre-S3 windows must agree); S3 2025-12-09 to 2026-12-09 descriptive and kill-only.
- **Metric.** Execution price vs the Bitstamp close at the decision minute (bp, signed by side).
- **Benchmark.** Immediate execution at the CEX.IO quote.
- **Pass.** Mean improvement ≥ 1 bp per trade with a day-block CI excluding 0 over the pre-S3 events, the same sign in the held-out window, and no month worse by more than 5 bp; the value is reported in CAGR points (expected < 0.2). S3 episodes (including 2026-10-29/30) never count toward the pass.
- **Trials.** 2.
- **Power.** A few dozen events: descriptive.
- **Pass →** the guard is logged beside each core order in shadow (no real effect without the owner's approval, 2.12). **Fail or not testable →** recorded; the guard's live use stays a design choice of the venue-alarm ladder (venue_counterparty_risk-R1), labelled "untested before S3".

---

## 9. Batch B6: the short leg at real venues

Shared infrastructure: the short-leg engine port (`ilib_r.py`: `neutral_X`, `run_i`; collateral reserved from core cash, real funding where available, Binance funding before each venue's history; Binance funding is zero before 2019-09), lot rounding X[17], the funding loaders (L.2). In-sample window 2018-01-01 to 2025-12-08 (S1 = 2018-2021, S2 = 2022-2025-12-08), S3 kill-only. Family F-SHORT = B6.2 only (SPA gate, then StepM); B6.1 is a descriptive recomputation outside F-SHORT.

### B6.1 venue_decision_integrated-H1: single-venue screen on one set of assumptions (test_now, descriptive recomputation)
- **Merged:** instruments_venues-H2, short_leg_small_venue-H4.
- **Why descriptive.** This recomputes the gap study (gap_venue_decision_integrated Q1-Q2: +6.3 to +7.0 CAGR points raw, +1.4 to +1.7 under the central haircut; S1 p = 0.118) on the same data. The earlier draft's +3-point bar was set knowing that raw outcome, and the draft itself predicted the result ("the CAGR criterion passes and significance fails"). A pass bar here would be a seen result scored again, so B6.1 has no pass bar, no SPA gate and no F-SHORT trial.
- **Statement (reported, not tested).** Core-only V7ns (`share = 0`, no harvest sleeve) plus V7's short at a fine-lot venue, against core-only V7ns at CEX.IO 0%, on one set of assumptions.
- **Arms.** HL (spot 0.07%, perp 0.045%, HL funding from 2023-05-12); OKX (spot 0.10%, swap fee and funding per the note's Q1 table); OKX + Earn (OKX lending rate × 0.9 on idle cash, minus hazard 2%/yr × LGD 50%); A+ (CEX.IO Margin at the gap study's assumed rollover; replaced by H3's measured rollover when the owner supplies it privately). Fees and funding exactly as in `synth/venue_decision_integrated/code/venue_core_runs.py`; 1 bp slippage.
- **Report.** ΔSharpe by paired stationary bootstrap (mean block 20 days, 5,000 draws) with its CI and p, ΔCAGR, MaxDD, per arm in S1 and S2 (S3 reported, kill-only labelling), beside the gap study's numbers; any difference from the gap study is explained.
- **Benchmark.** Core-only V7ns at `cex0`.
- **Trials.** 4 runs, registered in family `descriptive` (counted, outside F-SHORT; 2.9).
- **Consequence.** The numbers go to the venue decision table and the owner's card. Nothing else changes: the forward shadow of the short (short_leg_small_venue-H1) is forward_only and does not depend on B6.1, and the venue decision stays with the owner.

### B6.2 volatility_regimes-H4: vol-scaled, squeeze-gated short leg (test_now)
- **Runs after** volatility_regimes-H11V (D13); its result is printed beside this one (the addendum narrowed the rationale to "vol scaling trims extreme returns").
- **Statement.** Scaling V7's short by min(1, σ* / σ̂_HAR) (σ̂_HAR = the HAR σ̂ of 2.5; σ* = expanding median of σ̂), or skipping new shorts when σ̂ is in its expanding top decile, cuts the short leg's worst 3-day loss by at least 30% while keeping at least 90% of the unscaled short's gain.
- **Sources.** Harvey et al. 2018; Baur-Dimpfl 2018; earlier short-leg study (1x short keeps 34-46% of the gap at CEX.IO Margin).
- **Arms.** S (scaled), Q (squeeze skip).
- **Data.** Frozen V7 with short via the short-leg engine, HL-like costs (perp 0.045% + 2 bp) and 0.10%, Binance funding, Bitstamp minutes.
- **Metric.** Share of the V7 − V7ns gap kept; worst 3-day and worst 30-day short-leg loss; Calmar of V7ns + short; diagnostic: sign of corr(r_t, ΔlogRV_{t+1}) by year.
- **Benchmark.** Unscaled 1x short; V7ns.
- **Pass.** Worst 3-day loss ≥ 30% smaller and ≥ 90% of the gain kept, at both cost levels, in S1 and S2; S3 of the same sign (kill-only).
- **Trials.** 2.
- **Pass →** the arm replaces the unscaled short in the forward-shadow spec. **Fail →** the unscaled short stays in the spec.

### B6.3 short_leg_small_venue-H3 (deterministic): ADL and forced-close robustness
- **Merged:** instruments_venues-H9.
- **What.** On V7 short crash days (open-to-low ≤ −8% on Bitstamp 5-minute bars, 2018-2026), force-close the short at a random time between the open and the low (seeded, 200 draws a day) and re-enter after 5 min, 1 h or the next UTC open; variant: force-close at the crash-day low with no re-entry for 24 h, crash days also tagged by an OI collapse (2020-09+).
- **Output.** Share of the S1-venue in-sample gain lost per re-entry rule; worst episode.
- **Decision rule.** Loss ≤ 25% of the gain with next-open re-entry → the short design is robust to ADL; otherwise venues with ADL are marked "ADL-exposed" in the venue decision table.

### B6.4 instruments_venues-H11V (deterministic): the 50% short at each venue's real lot rules
- **Merged:** instruments_venues-H1.
- **What.** Short size rounded down to the venue step and set to zero below the floor, evaluated at each day's price, at 85, 250 and 1,000 USD: Binance step 0.001 BTC with floor 50 or 100 USDT; Bybit 0.001 with 5 or 100 USDT; OKX 0.0001 BTC; Kraken 0.0001 BTC; Hyperliquid 10 USD; Coinbase US 0.01 BTC.
- **Output.** Share of S1's gain kept, MaxDD, worst episode per venue and size; the smallest account at which ≥ 80% of the gain is kept.

### B6.5 instruments_venues-H12V (deterministic): split-venue friction at measured costs
- **Merged:** instruments_venues-H10, short_leg_small_venue-H6 (the 1-day delay arm).
- **What.** CEX.IO spot core plus a perp short elsewhere with collateral moved by the owner per episode: 2 transfers at 1, 3.6 or 7 USD each, a 1-day delay at each move (the short starts and ends a day late), conversion cost 0, 0.10 or 0.25% per move; vs permanent parking of 50% at the perp venue (core sized on the rest); vs the single-venue arm of B6.1; at 85, 250 and 1,000 USD. Delay-only arm: SH shifted by one UTC day, HL funding, 85 and 250 USD.
- **Output.** ΔCAGR vs V7ns and vs single-venue; the account size at which the split breaks even.
- **Decision rule.** Delay-only keeps ≥ 80% of the gain and the worst episode is no worse by more than 2% of equity → "delay tolerable"; break-even sizes go to the venue decision table.

---

## 10. Batch B7: volatility, distribution and band forecasts

Shared data: Bitstamp minutes → 5-minute returns and the RV5 target (2.2, `rv5_daily()`), rv1 (`rv1_daily()`) where an arm uses it as a regressor, Binance BTCUSDT minutes as a second venue; the reference `har5_cal_bc` and the uncorrected `har5_cal` (2.5: the `mag_1d_cal` spec M1 refitted on RV5, refit every 90 rows, at least 730 rows of training), the bot's `mag_1d_cal` on rv1 reported; expanding walk-forward. Evaluation windows: S1 = 2018-01-01 to 2021-12-31 (2016-2017 burn-in), S2 = 2022-01-01 to 2025-12-08, S3 kill-only; origins end H before each window and every refit, recalibration and combiner uses label-closed pairs only (2.3). Families: F-VOL (B7.1) and F-DIST (B7.2-B7.6); MCS (90%) within each horse race, StepM within the family, Holm cross-check.

### B7.1 volatility_regimes-H1: forecaster horse race (test_now)
- **Merged:** forecast_science-H16V (equal-weight model combination), continuous_learning-H4 (online aggregation), ml_forecasting-H3 (GBM vs an augmented linear HAR with the same inputs).
- **Statement.** One pre-set arm forecasts next-day and next-7-day RV5 (2.2) better than the bias-corrected benchmark `har5_cal_bc` (2.5).
- **Sources.** Corsi 2009; Patton 2011 (QLIKE); Bollerslev-Patton-Quaedvlieg (HARQ); Patton-Sheppard 2015 (SHAR); Andersen-Bollerslev-Diebold (HAR-CJ); Hansen-Lunde 2005; Gaillard-Goude (BOA); Liu-Patton-Sheppard (5-minute RV).
- **Arms** (one spec each, no tuning; target RV5 for all): (b) the bot's input sampling: the `har5_cal` spec with rv1 regressors instead of RV5 regressors; (c) HARQ; (d) SHAR (positive and negative semivariances); (e) HAR-CJ (bipower-variation jump split, jump threshold 3 standard deviations); (g) GARCH(1,1) on daily returns; (g2) EGARCH(1,1); (k) Parkinson / Garman-Klass range model (log-HAR on the range estimator); (h) equal-weight combination of b, c, d, e, g, k (forecast_science-H16V); (i) online aggregation of the same members (BOA with a discount factor 0.99 on losses); (j1) augmented linear HAR with TxCnt, AdrActCnt, open interest, funding, premium and weekday dummies (2020-09+), **j2's baseline only: it cannot pass** (it bundles the failed V0.06 test 6 candidates, see Seen); (j2) GBM (2.8 settings, fitted on log RV5) with the same inputs as j1.
- **Levels.** Every log-linear arm (b, c, d, e, k, j1) and j2 gets the walk-forward Duan correction of 2.5; GARCH arms (g, g2) forecast the daily return variance and are scored on RV5 as they are, with the fit-window ratio mean(RV5)/mean(r²) reported; the combinations (h, i) combine the corrected variance forecasts.
- **Seen.** Research V0.06 test 6 added a jump term (t = 1.67 before the vault), abs funding (3.07), the OI change (3.12), the crowd long/short z (1.42) and the TxCnt change (0.18) to the same HAR on the same pre-vault data, and all failed. Arm (e) HAR-CJ re-uses the jump split: it is labelled seen and needs the seen hurdle t ≥ 3.8 (2.8). Arm j1 bundles the failed candidates; under V0.11's rule that S3 can only kill, it could now pass on the very data where they were already seen, so it serves only as j2's baseline. The 5 V0.06 trials are counted in F-VOL (2.9).
- **Metric.** QLIKE on the RV5 variance (primary) and MSE of log RV5, next-day and next-7-day; DM-HLN vs the reference; MCS 90%; secondary: the `mag_1d` hit rate vs its base rate.
- **Reference.** `har5_cal_bc` (2.5); `har5_cal` and the bot's `mag_1d_cal` (rv1) reported.
- **Pass.** An arm is in the MCS while `har5_cal_bc` is not, its QLIKE is ≥ 3% better than `har5_cal_bc` in S1 and S2, and its DM p < 0.05 after StepM in F-VOL (seen arm (e): DM t ≥ 3.8 as well); S3 of the same sign (kill-only). Arms j1 and j2 are evaluated from 2020-09 only; j1 cannot pass; j2 counts only if it also beats j1 (fair baseline).
- **Trials.** 11 (j1 counted as a run), plus the 5 earlier V0.06 test 6 trials in N.
- **Checks.** Binance BTCUSDT as the second venue (same sign required).
- **Pass →** the arm is logged as a weight-0 σ̂ source scored on the vault dates and may be shown on the risk card (display). Feeding sleeve bands and collars is a live-parameter change: shadow default and owner proposal only (2.12); never core exposure. **Fail →** `mag_1d_cal` stays.

### B7.2 volatility_regimes-H3: a calibrated tail model (VaR and ES) (test_now)
- **Merged:** forecast_science-H5 (asymmetric quantile tails), ml_forecasting-H4 (quantile GBM).
- **Statement.** A HAR-based conditional tail model gives correct VaR coverage and independence at 99% and 97.5% for both tails and lower tick loss than the Gaussian and historical benchmarks.
- **Sources.** McNeil-Frey 2000; Acerbi-Székely 2014; Christoffersen 1998; Ardia et al. (MSGARCH VaR); Trucíos-Taylor.
- **Arms.** Student-t × σ̂; HAR-EVT (GPD fitted to the worst 7.5% of standardized residuals, expanding); HAR-EVT with a 2-state HMM stress probability; CQR (separate 5%, 10%, 90%, 95% quantile regressions on HAR terms, realized semivariances and weekend, conformalized per side; a funding arm from 2020); quantile GBM (2.8 settings) on the same inputs.
- **Data.** Bitstamp daily returns 2014-2025-12-08 with the HAR σ̂ of 2.5 (RV5 target, bias-corrected); horizons 1 day and 5 days (7 days for the CQR arm); expanding fits (GPD, HMM, quantile regressions, conformal scores) use label-closed pairs only (2.3).
- **Metric.** Kupiec and Christoffersen tests (independence, conditional coverage); Acerbi-Székely ES test; quantile (tick) loss.
- **Benchmarks.** Gaussian × σ̂; historical 2-year simulation.
- **Pass.** Coverage and independence not rejected (p > 0.05) for both tails in S1 and S2, and lower tick loss than both benchmarks in S1 and S2 (MCS on tick loss; StepM in F-DIST). For display use, correct coverage and independence suffice (Trucíos-Taylor).
- **Trials.** 5.
- **Pass →** the model sets the risk card's worst day (display). For the sleeve loss budgets and the short leg's liquidation buffer it produces a shadow value and an owner proposal only (2.12): the proposal is the stricter of the model's value and the interim budget max(1.5 × Gaussian ES99, 2-year historical ES99) of volatility_regimes-R5, so a pass can never loosen the interim budget before L3 forward confirmation, and the interim budget stays live until the owner approves. **Fail →** the interim budget stays.

### B7.3 forecast_science-H1: proper scoring and recalibration of the magnitude sources (test_now)
- **Statement.** Scored by log score and Brier skill against climatology (the 60-day "above median" share known at t), `mag_1d`, `mag_7d` and `mag_1d_cal` have positive skill, and walk-forward isotonic or Platt recalibration lowers miscalibration (MCB) without losing discrimination (DSC).
- **Sources.** Gneiting-Raftery 2007; Dimitriadis-Gneiting-Jordan 2021 (CORP).
- **Data.** The sources' walk-forward probabilities recomputed with `magnitude.walk` (their own rv1 definition, 2.2), 2016-2025-12-08; the isotonic and Platt maps are refit walk-forward on label-closed pairs only (embargo 1 day for `mag_1d` and `mag_1d_cal`, 7 days for `mag_7d`; 2.3).
- **Metric.** Log score, Brier skill, CORP MCB and DSC with 90% consistency bands.
- **Benchmarks.** Climatology; the raw probabilities.
- **Pass.** BSS > 0 with DM-HLN p < 0.05 in S1 and S2; recalibrated MCB inside the consistency band and DSC not lower by more than 5%.
- **Trials.** 6 (2 recalibration methods × 3 sources).
- **Pass →** a proper-score grading is computed in shadow beside the current grading, and the recalibrated version is logged as a weight-0 source. Because grades feed the authority and promotions, switching the live grading is an owner proposal (2.12). **Fail →** recorded; grading is unchanged.

### B7.4 forecast_science-H2: distributional horse race scored by CRPS (test_now)
- **Merged:** forecast_science-H13V (arms g, h; coverage as a constraint), forecast_science-H3 (combiners), forecast_science-H14V (prediction about the linear pool).
- **Statement.** A pre-set distribution forecast of 1-day and 7-day returns beats the incumbent `allhz` FHS band on CRPS and keeps 80% coverage within ±2 points in each volatility tercile.
- **Sources.** Gneiting-Ranjan 2011; Romano et al. 2019 (CQR); Chernozhukov et al. 2010; Lichtendahl et al. 2013; Dudek et al. 2025; Aich et al. 2025; Hora 2004; Ranjan-Gneiting 2010.
- **Arms.** (a) allhz FHS with 30-day σ (incumbent, benchmark); (b) FHS scaled by the HAR σ̂ of 2.5; (c) EWMA-FHS (rangemodel recipe); (d) HAR quantile regression with rearrangement; (e) CQR on (d); (f) equal-weight quantile average of (a)-(e) (combiner i); (g) QRS (HAR-log point forecast plus residual-simulation quantiles); (h) rolling CQR (TCP-style). Combiners: (ii) equal-weight linear pool; (iii) beta-transformed linear pool fitted walk-forward; (iv) inverse-CRPS weights shrunk 50% toward equal; (v) last-90-day winner. Every combiner weight, fit and "winner" uses only forecasts whose 1-day or 7-day outcome had closed by the update time (2.3).
- **Data.** Bitstamp 5-minute data 2016-2025-12-08.
- **Metric.** CRPS (2 × mean pinball over 99 quantiles); interval score at 50% and 80%; PIT and Berkowitz; coverage by vol tercile.
- **Pass (a candidate).** In the MCS (90%) on CRPS while (a) is not, DM-HLN p < 0.05 vs (a) in S1 and S2, 80% coverage within ±2 points in each tercile; StepM in F-DIST. **Combiners:** (i) or (iii) not worse than the best single member chosen in 2018-2021 (DM p > 0.1) and better than the median member (p < 0.05) in S2. **Pre-registered predictions (graded, not passes):** (g) or (b) beats the conformal-only arms on interval score; (ii) beats (i) on CRPS only at horizons where the median member's PIT is too narrow.
- **Trials.** 11.
- **Pass →** the winner is logged as the weight-0 band source for the sleeves and the risk card. **Fail →** (a) stays.

### B7.5 forecast_science-H4: conformal PID control of band misses (test_now)
- **Merged:** volatility_regimes-H2 (plain ACI as a benchmark), ml_forecasting-H5 and ml_forecasting-H11V (the daily high-low band arm).
- **Statement.** A conformal PID controller with a scorecaster (integrator + quantile tracking + a linear model of the next nonconformity score on σ̂, the last 3 miss flags and weekend) removes the miss clustering of the bot's 1-hour, 4-hour and 1-day 80% bands (P(miss after miss) 24-29% in rangemodel).
- **Sources.** Angelopoulos-Candès-Tibshirani 2023; Gibbs-Candès 2021; Christoffersen 1998.
- **Data.** Bitstamp 5-minute data 2018-2025-12-08 (S1 = 2018-2021, S2 = 2022-2025-12-08). Every ACI, PID and scorecaster update uses a miss only once its band's horizon (1 h, 4 h, 1 day) has closed (2.3). Daily-band arm: next-day high-low band by ACI (γ = 0.005) around the HAR forecast, 2016-2025 with halves 2016-2020 and 2021-2025-12-08.
- **Metric.** Christoffersen LR_ind and LR_cc; P(miss after miss); interval score; coverage by vol tercile; for the daily arm, lower-tail and upper-tail miss rates separately.
- **Benchmarks.** The R53 band and the tercile band (rangemodel); plain ACI; for the daily arm, fixed k × σ_HAR (k fitted on 2014-2017) and the EWMA-σ band.
- **Pass.** P(miss after miss) ≤ 22%, LR_ind p > 0.05 in both windows, long-run coverage 79-81%, interval score not worse than R53 by more than 1%. Daily arm: interval score better than both benchmarks (DM-HLN p < 0.05) in both halves, coverage error ≤ 2 points every year.
- **Trials.** 4 (3 horizons + the daily arm).
- **Pass →** the bands are logged as weight-0 sources for the range sleeves and the risk card; their use in live sleeve bands is an owner proposal (2.12). **Fail →** recorded.

### B7.6 forecast_science-H6: calibrated touch (fill) probabilities (test_now)
- **Merged:** forecast_science-H15V (logistic state-dependent arm).
- **Statement.** The allhz/rangemodel touch levels (80/50/20%) and a dense grid (offsets 0.25 σ to 3 σ, horizons 1 h to 7 d) are calibrated probabilities with positive skill.
- **Sources.** Lo-MacKinlay-Zhang 2002; Fabre-Ragel 2023; Gneiting-Raftery 2007.
- **Data.** Bitstamp 5-minute data 2016-2025-12-08; touches from 1-minute highs and lows from 2018; the CEX.IO spread from `alt_day` where available.
- **Metric.** Brier skill and CORP MCB per horizon.
- **Benchmarks.** The reflection rule P(touch) = 2 × P(close beyond) from the same σ̂; a static historical touch frequency; and (arm 2) a logistic touch model on σ̂, spread, hour of day and offset fitted walk-forward on label-closed touches only (embargo = the touch horizon, up to 7 days; 2.3).
- **Pass.** allhz levels: BSS > 0 vs all three benchmarks (DM p < 0.05) in S1 and S2 with MCB inside the band. If the logistic arm wins instead, it replaces the FHS touch levels for fill accounting.
- **Trials.** 2.
- **Pass →** the winning touch model is used for fill and lock-up accounting in sleeve simulations. **Fail →** the reflection rule is used, labelled.

---

## 11. Batch B8: HAR add-ons from data on disk

Shared design: each add-on is added on its own to the `har5_cal` spec on the RV5 target (2.2, 2.5; log regression, refit every 90 rows walking forward, label-closed), lagged so it is known before the forecast, with the same walk-forward Duan correction as the reference; QLIKE vs `har5_cal_bc`, so a gain is never the bias correction; DM-HLN with HAC (lag 5 for 1 day, ≥ 6 for 7 days); origins end H before each window (2.3). Family F-VOL (StepM with B7.1 and B9; Holm within each entry as stated). Placebo (a) and specification checks (d) apply to every survivor.

### B8.1 onchain_valuation-H13V: on-chain add-ons at 1 day (test_now)
- **Merged:** onchain_valuation-H3, patents_formal-H3, books_crypto-H4 (fee surge as a fifth add-on).
- **Statement.** On-chain activity and flow add-ons improve the 1-day RV forecast (not longer horizons).
- **Sources.** Gao-Fam 2026 (DM 2.79 / 4.83 at 1 day, worse at 14 days); arXiv 2411.06327; SOC-Mamba 2026.
- **Add-ons** (from `frozen/cm_btc.csv`, lag 1 day): Δ30d log TxTfrCnt; 7-day exchange net inflow / supply ((FlowInExNtv − FlowOutExNtv) summed over 7 days / SplyCur); AdrActCnt deviation (log AdrActCnt minus its 90-day mean); Δ30d log HashRate; fee surge (7-day vs 90-day z-score of FeeTotNtv × PriceUSD).
- **Data.** 2016-01-01 to 2025-12-08 for every pass; 2025-12-09 to 2026-05-23 (the Coin Metrics part of S3) is kill-only.
- **Metric.** 1-day QLIKE (primary); 7-day QLIKE (secondary, no gain expected; a loss is reported).
- **Reference.** `har5_cal_bc` (2.5).
- **Pass.** DM p < 0.05 at 1 day after Holm over the 5 add-ons, in both sub-samples split at 2022-10-01 (2016-01-01 to 2022-09-30 and 2022-10-01 to 2025-12-08) and on the 2021-03-01 to 2025-12-08 sub-sample (rows that were not backfilled; see onchain_valuation-H14V in D13); **every sub-sample ends on 2025-12-08**, and 2025-12-09 to 2026-05-23 is kill-only; StepM in F-VOL. The TxTfrCnt term is labelled seen (the TxCnt change failed in V0.06 test 6 on the same pre-vault data) and needs DM t ≥ 3.8 (2.8).
- **Trials.** 5.
- **Pass →** a weight-0 context source; live use needs a working on-chain source on the owner's PC (the free feed is empty), flagged. **Fail →** recorded.

### B8.2 seasonality_calendar-H4: CPI and FOMC terms, and an event guard (test_now)
- **Statement.** CPI-day, FOMC-day and day-after-FOMC dummies improve the HAR forecast after 2021; a guard that pauses new sleeve entries and harvest bands from −2 h to +4 h around the CPI release (12:30/13:30 UTC by US DST) and the FOMC decision (18:00/19:00 UTC) lowers sleeve tail risk.
- **Sources.** FRL 2026 FOMC study; Kaiko CPI note; the bot's R23 (×2.79); against it: Lyócsa et al. 2020 (no response to scheduled US macro in an earlier sample).
- **Data.** Bitstamp 5-minute RV (RV5) 2016-2025-12-08; dates from `app/macro.py` (read-only, 2016+).
- **Metric.** QLIKE; DM HAC lag 5.
- **Reference.** `har5_cal_bc` (2.5).
- **Pass.** p < 0.05/3 with the same sign in S1 and S2; **the pass must hold in S2 (post-2021)**; a pass carried by pre-2022 data does not count. Guard (runs only if a dummy passes): replay of the range-harvest sleeve with and without the guard; pass if sleeve CVaR 5% and MaxDD are lower with P&L lost ≤ 10%.
- **Trials.** 3 in F-VOL; the guard is 1 trial in F-SLEEVE.
- **Checks.** (a) 1,000 pseudo-event dates.
- **Pass →** the dummies become a weight-0 source; the guard joins the sleeves' shadow configuration. **Fail →** recorded.

### B8.3 seasonality_calendar-H16V: NYSE-holiday and DST-aware US-session terms (test_now)
- **Merged:** seasonality_calendar-H8.
- **Statement.** (1) A next-day NYSE-holiday dummy (weekdays with US equity markets closed; holidays generated by rule and checked against NYSE's published list) improves the daily HAR; (2) for the intraday volatility clock, hour-of-day terms in New York time (DST-aware) beat hour-of-day terms in UTC for hourly RV.
- **Sources.** Aldhahi 2026 (naive contrasts significant for 100% of random dates; break in November 2021); JFEC 2024 periodicity.
- **Data.** Bitstamp 5-minute data 2016-2025-12-08.
- **Metric.** QLIKE (daily and hourly); DM HAC; matched-date contrasts.
- **Reference.** `har5_cal_bc` (daily, 2.5); the UTC hour-of-day intraday model (hourly).
- **Pass.** The real effect exceeds the 95th percentile of 1,000 pseudo-holidays drawn from same-month matched weekdays (for 1) or of 1,000 random DST-like shift dates (for 2), and DM p < 0.05/2 in the post-November-2021 sample (2021-11-01 to 2025-12-08), with the same sign before.
- **Trials.** 2.
- **Pass →** weight-0 calendar terms in the volatility clock. **Fail →** recorded.

### B8.4 books_crypto-H13V: signed USDT-peg stress as a volatility and tail input (test_now)
- **Merged:** books_crypto-H3, flows_macro_liquidity-H3, flows_macro_liquidity-H14V (intraday horizon).
- **Statement.** The implied USDT/USD rate (Binance BTCUSDT ÷ Bitstamp BTCUSD on the same minute, both minutes traded; daily median) carries volatility information through separate premium (USDT above 1) and discount (below 1) terms; a discount above 1% raises the 7-day crash probability.
- **Sources.** Lyons-Viswanath-Natraj (NBER w27136); Griffin-Shams 2020; 2026 depeg thesis.
- **Data.** Bitstamp and Binance minutes 2017-08-17 to 2025-12-08.
- **Arms.** Premium term and discount term (next-1-day and next-7-day RV); intraday arm: the change of the basis over the past 1 h and 6 h as a regressor for the next 1-h and 6-h RV (intraday HAR-RV).
- **Metric.** QLIKE, DM-HLN; tail ratio P(next-7-day return < −15% | discount > 1%) vs the base rate.
- **Reference.** `har5_cal_bc` (daily, 2.5); intraday HAR-RV without the basis.
- **Pass.** Daily: QLIKE gain ≥ 2% with p < 0.05 after Holm in at least 2 of 3 sub-periods (2017-08 to 2019-12, 2020-2022, 2023-01 to 2025-12-08), for either signed term. Intraday: p < 0.05 after Holm over the 2 horizons, same sign in 2017-2021 and 2022-2025, and the effect not explained by a pseudo-date placebo around 2024-01-11. Tail: ratio ≥ 2 with at least 5 events (F-CRASH).
- **Trials.** 4 in F-VOL, 1 in F-CRASH.
- **Pass →** a weight-0 volatility and stress input; a discount flag also enters the crash monitor at weight 0. **Fail →** recorded.

---

## 12. Batch B9: HAR add-ons from new public downloads

Shared design as in B8. Downloads (L.2): Binance spot BTCUSDT 1-minute and daily klines with taker-buy volume and number of trades (2017-08+); Deribit BTC DVOL hourly (2021-03-24+); Binance BVOL (2023-06-20+). If a download fails, the entry is "not run: data unavailable".

### B9.1 microstructure_orderflow-H11V: spread proxies, then an order-flow block (test_now)
- **Merged:** microstructure_orderflow-H1, microstructure_orderflow-H2.
- **Statement.** Stage 1: range-based spread proxies (Abdi-Ranaldo and Corwin-Schultz, daily from Bitstamp minute OHLC) add to `mag_1d` and the HAR when log volume and absolute return are already in the baseline. Stage 2, only after a stage-1 pass: an order-flow block (VPIN with exact taker sign and bulk-classified, Roll, Kyle λ, Amihud, from Binance 1-minute klines) adds further.
- **Sources.** Pindza 2026; Brauneis et al. 2021; Andersen-Bondarenko 2014 ([N] for VPIN after controls).
- **Data.** Bitstamp minutes 2014-2025-12-08 (stage 1); Binance BTCUSDT 1-minute klines 2017-08 to 2025-12-08 (stage 2).
- **Metric.** Out-of-sample log loss and Brier of the `mag_1d` target (the bot's rv1 definition); QLIKE of next-day RV5; expanding walk-forward, refit every 90 rows, label-closed (2.3).
- **Benchmark.** For log loss: `mag_1d` + log volume + absolute return. For QLIKE: `har5_cal_bc` + log volume + absolute return (same Duan correction).
- **Pass.** Stage 1: log-loss gain ≥ 1% and QLIKE gain ≥ 2% with DM p < 0.05 (2 tests, Holm), same sign in 2014-2019 and 2020-2025-12-08 (the note's halves; S3 kill-only). Stage 2: one block test, DM p < 0.05.
- **Trials.** 3.
- **Pass →** a weight-0 source for the prediction score; its use for sleeve bands, collar widths and CVaR is a shadow default and an owner proposal (2.12); never core sizing. **Fail →** recorded.

### B9.2 sentiment_attention_news-H1: residual attention from Binance trade counts (test_now)
- **Merged:** sentiment_attention_news-H12V (one GBM arm).
- **Statement.** Residual attention (log abnormal Binance trade count and volume, orthogonalized to lagged RV and lagged volume with a rolling regression on past data) improves next-day and next-7-day RV forecasts over the HAR; a pre-specified GBM with the same features beats the GBM without them.
- **Sources.** Shen-Urquhart-Wang 2019; Bleher-Dimpfl 2019; against: Urquhart 2018, Brauneis-Sahiner 2024 (fails in linear HAR, helps nonlinear models in 54% of cases).
- **Data.** Binance spot BTCUSDT daily klines 2017-08 to 2025-12-08.
- **Metric.** QLIKE and MSE of log RV; DM-HLN.
- **Benchmarks.** `har5_cal_bc` (2.5); the GBM without attention (2.8 settings, on log RV5 with the same correction).
- **Pass.** Linear: DM t ≥ 2 in favour in S1 (2018-2021) and S2, with QLIKE gain ≥ 2%. GBM: DM t ≥ 2 against both the GBM without attention and the HAR, in S1 and S2.
- **Trials.** 2.
- **Pass →** a weight-0 source scored on the vault dates next to `mag_1d`. **Fail →** recorded.

### B9.3 forward_data_plan-H2: implied volatility at the decision hour (test_now)
- **Merged:** derivatives_positioning-H3 (BVOL), derivatives_positioning-H11 (DVOL daily, i.e. the C11 spec as the benchmark), forecast_science-H11 (7- and 30-day band combination, secondary).
- **Statement.** DVOL from the last full hour before the core's daily decision, instead of the previous day's close (the C11 `dvolband` spec, which missed its 3% gate at about 2%), improves the 1-day RV forecast and the 1-day band.
- **Sources.** `dvolband.py` C11 result; FRL 2026 hourly-options paper (numbers unverified); Becker-Clements (implied vol inferior to model combinations for the S&P 500: a reason for a low prior on the combination arm).
- **Data.** Deribit BTC DVOL hourly 2021-03-24 to 2025-12-08 (DVOL windows of 2.3); BVOL 2023-06-20 to 2025-12-08; Bitstamp 5-minute RV.
- **Arms.** (1) HAR + DVOL at the decision hour; (2) HAR + BVOL (1-day and 7-day, walk-forward from 2024-06); (3) equal-weight log average of HAR σ̂ and DVOL (VRP-adjusted by the trailing IV/RV ratio) for the 7-day and 30-day bands.
- **Metric.** QLIKE of 1-day RV5 (2.2); interval score of the 1-day band; for (3), CRPS and 80% interval score.
- **Benchmarks.** (1) HAR + previous-day DVOL close (C11 V1 spec); (2) HAR alone; (3) HAR-FHS alone and DVOL-FHS alone. "HAR" here is `har5_cal_bc` on RV5 (2.5), and every HAR + IV model gets the same Duan correction.
- **Seen (arm 1).** Arm (1) re-times DVOL after C11's 1-day near miss (about 2% better against a 3% bar, 2022-01-01 to 2026-11-15) on overlapping data. It is labelled seen: C11's 3 horizon trials (1, 7, 30 days) are counted in F-VOL (2.9) and arm (1) needs HLN DM t ≥ 3.8 (2.8). Its S3 check is doubly contaminated (C11 also used 2025-12 to 2026-11) and is reported with that label.
- **Pass.** (1) QLIKE gain ≥ 3% with HLN DM t ≥ 3.8 (seen hurdle) in both DVOL windows and interval-score gain ≥ 3%; (2) QLIKE gain ≥ 2% with DM p < 0.05 (descriptive: short window); (3) beats both benchmarks with DM p < 0.05 over non-overlapping 7-day blocks (origins per 2.3).
- **Trials.** 3, plus the 3 earlier C11 trials in N.
- **Pass →** intraday DVOL becomes a weight-0 HAR input (the collector already records DVOL). **Fail →** recorded; DVOL stays a crash-monitor input only.

---

## 13. Batch B10: multi-asset trend at matched risk

Shared data: Binance spot daily klines for every USDT pair including delisted symbols (survivorship-free; data.binance.vision keeps delisted files), 2017-08 to 2025-12-08; Bitstamp ETH/USD from its first non-empty bar (2018-07-02) as a cross-check; real per-coin minimum orders (0.00026 BTC, 0.008 ETH, 10 USD). These require the owner to open other coins and to deposit (charter: "everything open", each recommendation marked with what it needs). Family F-MULTI (SPA gate, StepM; Holm cross-check).

### B10.1 multi_asset-H8 (deterministic): correlation gate
- **What.** ρ of the daily returns of the price-only trend rule R5 on BTC and on ETH, 2018-07 to 2025-12-08; lower- and upper-tail co-exceedance at 5% split into BTC-down and BTC-up months; the Sharpe gain predicted by the ρ formula.
- **Decision rule (pre-set).** If ρ ≥ 0.85 overall, or S_ETH < ρ × S_BTC, B10.2 is not run ("not run: gate") and saves its trial.

### B10.2 multi_asset-H1V: two-coin trend core at matched volatility (test_now)
- **Merged:** multi_asset-H1, trend_momentum-H6.
- **Statement.** V7ns on BTC plus R5 on ETH with a 50/50 risk budget (cash otherwise) has better MaxDD and CVaR than BTC-only R5 rescaled to the same realized volatility, at CAGR ≥ BTC-R5 − 1 point.
- **Sources.** Zarattini Tables 3-4 (ETH Sharpe 1.51 vs BTC 1.56; breadth gave no Sharpe gain); the in-repo ETH test; the note's ρ arithmetic.
- **Data.** Binance ETHUSDT 1d from 2017-08 (S1 2018-07 to 2021-12, S2 2022-2025-12-08); 250 and 1,000 USD (85 USD as a feasibility report); fees 0% and 0.25%.
- **Metric.** MaxDD, CVaR 5%, CAGR at equal realized volatility; ΔSharpe secondary only.
- **Benchmarks.** BTC price-only R5 at equal vol (primary); V7ns.
- **Pass.** MaxDD and CVaR better by ≥ 3 points at CAGR ≥ BTC-R5 − 1 (equal vol), bootstrap CI excluding 0, in S1 and S2; F-MULTI SPA and StepM.
- **Trials.** 1.
- **Pass →** shadow family `v7e`, conditional on the owner checking the ETH-USD fee at CEX.IO; books_systematic-H8 runs. **Fail →** recorded.

### B10.3 multi_asset-H2V: survivorship-free top-10 trend basket at matched risk (test_now)
- **Merged:** multi_asset-H2, trend_momentum-H5, trend_momentum-H5V.
- **Statement.** The same trend rule on a liquidity-ranked top-10 basket, rebuilt monthly by Zarattini's published universe rules, beats V7ns on Calmar at V7ns-matched volatility.
- **Sources.** Zarattini section 7 and Table 4 (top-20 net Sharpe 1.57 vs BTC-only 1.56: breadth lowers vol and MaxDD, not Sharpe); Mallela-Leonelli (crash dependence).
- **Universe rules (verbatim, fixed).** Listed ≥ 365 days; no stablecoins, wrapped tokens, NFT or fan tokens; 30-day median quote volume ≥ 2M USD; top N = 10 by that volume; exit if the 30-day median volume < 1M USD or the median absolute daily move < 0.5%; monthly rebalance; equal capital 1/N. Per-coin rule: the Zarattini nine-lookback Combo in binary-average form (as in B4.3).
- **Data.** 2019-01 to 2025-12-08 (S1 2019-2021, S2 2022-2025-12-08); costs 0.25% plus 4-6 bp spread; minimum 10 USD per coin; at 1,000 USD (feasibility report at 85 and 250).
- **Metric.** MaxDD, CVaR 5%, Calmar at V7ns-matched volatility; the 2022 and 2025 subperiods (and S3, kill-only).
- **Benchmark.** V7ns.
- **Pass.** Calmar ≥ V7ns's + 0.2 and MaxDD no worse at matched vol in S1 and S2, and not negative against V7ns in the 2022 and 2025 stress subperiods; F-MULTI SPA and StepM. PBO is not applicable to one fixed configuration; the specification curve (2.11 d: N ∈ {5, 10, 20}, weekly or monthly rebalance) replaces it and never selects.
- **Trials.** 1.
- **Pass →** shadow family `v7m`, conditional on the owner opening other coins and on deposits to about 1,000 USD; books_systematic-H8 runs. **Fail →** recorded.

### B10.4 books_systematic-H8 (deterministic, conditional): integer rounding of a small multi-coin book
- **Runs only if** B10.2 or B10.3 passes.
- **What.** Greedy minimum-tracking-error integer allocation (Carver) vs naive rounding at 250 and 1,000 USD with real per-coin minimums.
- **Decision rule.** Tracking error to the unrounded portfolio −30% vs naive with Sharpe within 0.05 → the greedy method is the rounding rule of the multi-coin shadow.

---

## 14. Deterministic batches: common rules

- Deterministic entries are simulations, guard checks under injected faults, or outcome-free diagnostics. They carry no alpha, but each is registered as a trial in family `deterministic` (2.9), with its output and its decision rule fixed below.
- **Guard entries (D8-D10)** test mechanisms that V0.11 is building. They run in a temporary copy of the bot under `research_V0.11/cache/botcopy/` (the originals in `app/` and `tests/` are never edited), using the existing harness: `tests/mock_cex.py`, `tests/mock_web.py`, `app/replayvenue.py`, `app/replay.py`, `app/scensim.py`, the fault catalogue of `tests/test_v9924e_gap.py` and `research_notes/מחקר תחרותי לפי המטרה/gap_invariant_fault_coverage.md` (faults F1a, F1b, F2 and the 22 primary faults), and property-based state machines with the `hypothesis` package (a copy exists at `goal_research/invariants/pylib`; install the same version into `research_V0.11/cache/pylib`). If V0.11 has not yet shipped a guard, the entry runs on a reference implementation in `research_V0.11/guards_ref.py`, and the same test then becomes the acceptance test of the V0.11 implementation. Market data for replays: Bitstamp and CEX.IO minutes as stated. **Pass** for a guard always means: the stated detection and false-alarm targets are met on every seed; one failing seed is a fail, and the seed is kept as a regression test.
- **Deposit and tax entries (D1, D2)** use the engine's deposit hook (L.4) on the full frozen engine with the BID track, and the tax kernel ported from `synth/after_tax_goal_by_rule_type/code/taxkern.py` and `synth/verify_added_direction_notes/code/taxlib.py`. Tax rule types are generic (F20, F40 flat; X20, X40 with exemption after one year; RR rates by holding period; B45 business income), as defined in gap_after_tax_goal_by_rule_type.md. Nothing assumes the owner's jurisdiction; any recommendation about lots or tax is a question for the owner's accountant.
- Windows: rolling start dates end so that no window reaches S3 unless stated; results on S3 are reported as kill-only.
- **CEX.IO quote data in deterministic entries** (D3.2, D3.4, D10.4, D11.1): false-alarm rates, ARL0 calibration, expected losses and every other number a decision rule reads come from 2024-09-30 to 2025-12-08 only; S3 (2025-12-09 to 2026-12-09, with the post-2026-11-21 slice) is reported beside them, descriptive and kill-only (a decision rule that fails in S3 is reported and blocks the proposal until reviewed). Injected synthetic faults may be placed on any day, S3 included, because their outcome is planted, but real S3 episodes never count as detections or as support. Thresholds set with S3 episodes in view are labelled S3-informed (2.3).
- **Consequences that touch the live bot** (deposit rules, custody sweeps, detectors, warm-up, feed, order expiry, money rules, rollback) are shadow defaults and owner proposals only (2.12).

## 15. D1: deposit policy

**D1.1 deposits_custody_tax-H1: deposit-deployment horse race.** Merged: tricks_lore-H5, out_of_box-H2, out_of_box-H3, volatility_regimes-H10. Policies: (a) invest each deposit at once at the V7ns target in whole lots (today's rule, benchmark); (b) DCA over 4 weeks; (c) buy-the-dip: hold the deposit until BTC is ≥ X% below its 52-week high, X ∈ {20, 40}%, no deadline; (c′) dip-or-deadline: until X% below the 30-day high or day D, X ∈ {5, 10, 15}%, D ∈ {10, 20} (6 cells); (d) value averaging (target path + the deposit each month; same expected contributions); (e) σ-tranching: when σ̂ is in its top tercile split the deposit into 4 daily tranches, else invest at once. Data: 85 USD + 25 USD a month, 4-year windows on monthly starts 2014-01 to 2021-11. Metric: terminal wealth for the same deposits (primary), unit-NAV MaxDD, BTC held, TWR. Decision rule: a policy replaces (a) only if it beats (a) in ≥ 60% of windows in both halves of the start dates, with 10th-percentile terminal ratio ≥ 0.98, and Holm-adjusted p < 0.05 on the paired window differences (block bootstrap over start months). Consequence: a proposal to the owner for the V0.11 deposit rule (2.12); the live default stays "invest at once at the target" unless the owner approves a passing arm (the earlier result, 95.4% of windows for (a) over (b), is the expected outcome).

**D1.2 deposits_custody_tax-H2: a large one-off deposit.** 1,000 USD lump into the V7ns target vs 12-month DCA, monthly starts 2014-01 to 2021-12, horizon 12 months after the DCA ends; one pre-registered conditional arm: DCA only when BTC is 20-70% below its all-time high at deposit time. Metric: terminal ratio lump/DCA and its 10th percentile, block bootstrap over start months. Decision rule: keep lump if it wins ≥ 65% of windows in both halves and the 10th percentile ≥ 0.80; the conditional arm replaces lump only if it beats lump on both. Consequence: a proposal to the owner for the large-deposit rule (2.12); nothing changes without the owner's approval.

**D1.3 deposits_custody_tax-H3: deposit-funded drift absorption.** Merged: out_of_box-H1. Rule: while the V7ns target is unchanged, overweights below 2× the band are not sold and deposits dilute them; sell only on a target cut or an overweight above 2× the band. Data: engine with deposits at 85 + 25, 250 + 25, 1,000 + 50 USD, 2014-2025-12-08. Metric: sell count, realized gains (FIFO), mean |exposure − target|, terminal wealth. Decision rule: sells −30%, terminal wealth ≥ −0.5% and mean tracking error ≤ +2 points vs the current band rule → the rule enters the shadow configuration.

**D1.4 out_of_box-H5: deposit-aware glide path (dial capped at 1.0).** Merged: sizing_risk_drawdown-H7. Policies: fixed dial 0.5, fixed 0.75, dial 1.0, and the glide dial = min(1, 0.75 × (1 + H/W)) with H = the next 36 months of planned deposits (undiscounted) and W = current equity. Data: the D1.1 deposit paths (10, 25, 50 USD a month from 85 USD). Metric: median and 10th-percentile terminal wealth; worst dollar drawdown as a share of cumulative deposits. Decision rule: glide beats fixed 0.75 on the median with a 10th percentile no worse than fixed 0.75 → reported to the owner as an option (no leverage is ever used).

## 16. D2: tax lots and after-tax comparisons (generic rule types)

**D2.1 gap_after_tax_goal_by_rule_type-H1: lot method on identical trades.** Merged: deposits_custody_tax-H4. FIFO vs HIFO vs TAXMIN (the specific lot that minimizes tax at each sale) on exact frozen-engine ledgers at 85, 85 + 25 and 1,000 USD, 2014-2025-12-08; rule types F20, F40, X20, X40, RR; annual netting with carry-forward where the rule type allows it; liquidation at the end. Metric: after-tax terminal wealth. Decision rule: ≥ +2% vs FIFO under a rule type → listed as a question for the owner's accountant (no default lot method is set without that answer; the expected size is +7% to +16% from gap_verify Q6).

**D2.2 deposits_custody_tax-H5: after-tax V7ns vs hold.** Merged: out_of_box-H6, gap_after_tax_goal_by_rule_type-H2. The flat rate t* at which V7ns's after-tax CAGR equals hold's (hold sold at the end, and hold never sold), FIFO and HIFO, plus a holding-period-discount variant; the no-loss-offset (20%, 40%) and average-cost-pooling rule types across 5-year windows from each month start 2014-01 to 2020-12, with and without 25 USD a month: P(V7ns after-tax > hold after-tax) and the median CAGR gap per rule type. Output only; a flag for the owner if t* < 50% under the never-sold variant.

**D2.3 gap_after_tax_goal_by_rule_type-H3: cost of a BID-off, low-turnover core.** Engine with and without the BID track (V7ns vs v7z) and with drift absorption (D1.3), 85 and 85 + 25 USD: disposals a year, pre-tax CAGR and MaxDD, after-tax gap under F20 and under B45. Output only (screening); v7z already passed pre-tax in V0.06 test 4.

**D2.4 gap_after_tax_goal_by_rule_type-H5: conditional hold sleeve.** Under an X40-type generic rule only: a 30% never-sold hold sleeve plus V7ns on the rest, the note's kernel (central and history rows, 0 and 25 USD a month). Decision rule: after-tax CAGR ≥ V-TAXMIN + 0.5 point at 3 and 5 years with MaxDD no worse than V-TAXMIN − 3 points → recorded as an option to raise privately with the accountant if the owner's rule type is of that kind (never stated in the repository).

**D2.5 out_of_box-H7: 0%-fee loss harvesting.** On simulated V7ns lots, sell a lot whose unrealized loss exceeds L ∈ {10, 20}% and rebuy at once, paying the CEX.IO spread (`alt_day`, else 2.2 bp). Metric: present value of deferred tax at generic flat 20% and 40% (discount 5% a year) minus spread cost. Output only, labelled an upper bound: wash-sale-type rules are not modelled, and legality is the accountant's question.

## 17. D3: custody, venue-loss math, venue alarms

**D3.1 deposits_custody_tax-H6: venue cap and sweep rule.** Merged: out_of_box-H15V. Sweep the excess E above a cap only when E > fee / (p × (1 − R)); inputs: hazard p ∈ {0.5, 1, 2, 5}% a year, loss-given-default ∈ {50, 100}% (R = 1 − LGD), sweep fee 0.000075 BTC, monthly or quarterly sweeps, the re-deposit delay; balance paths from the engine at 85 + 25 and 1,000 + 50 USD. Metric: expected loss avoided minus fees; alerts a year. Decision rule: the rule never alerts below break-even, alerts ≤ 4 times a year, and has positive expected value → the B* table per cell goes to the owner as a proposal for the V0.11 custody rule (the owner decides the inputs and approves the rule, 2.12).

**D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm.** Merged: books_crypto-H7, out_of_box-H12. Alarm L2a: the daily median CEX.IO-vs-composite gap beyond ±20 bp, or |gap| > 50 bp for ≥ 6 consecutive hours. **S3-informed thresholds:** they were set from all 801 quote days with the 2026-10-29/30 and 2026-11-21 episodes in view (2.3). Data: `alt_day` CEX.IO quotes with Bitstamp and Binance minutes; false alarms are counted on 2024-09-30 to 2025-12-08 only (S3 reported, descriptive, and the S3 episodes never count as detections); injected synthetic gap episodes of ±30, 60 and 100 bp lasting 6 to 72 hours at random times (on any day). A sensitivity grid (daily median ±15/20/30 bp; 40/50/75 bp for 6 h) is reported and never selects. Metric: false alarms a year; detection rate and delay for injected episodes. Decision rule: ≤ 0.5 false alarms a year (pre-S3) and 100% detection of injected gaps ≥ 60 bp lasting ≥ 12 hours → the alarm runs in shadow (alert only; freezing deposits or new buys needs the owner's approval). The real test is the note's forward one: ≤ 0.5 false alarms a year over the first 180 forward days with these thresholds frozen (venue_counterparty_risk-H1).

**D3.3 venue_counterparty_risk-H3: venue diversification at size.** V7ns daily returns 2014-2025-12-08 (stationary bootstrap), Poisson venue failures with p ∈ {1, 2, 5}% a year and LGD ∈ {50, 100}%, independent across venues; the second venue at 0.10-0.26% taker and 0.00006 BTC lots. Metric: median and 5% CVaR of 10-year terminal wealth, P(loss > 50% of the account), CAGR, at 85 and 1,000 USD. Decision rule: the split "pays" if the 5% CVaR improves ≥ 10% at a cost ≤ 0.5 CAGR points → a row in the venue decision table (the owner decides).

**D3.4 continuous_learning-H8: change detector on venue quality.** CUSUM and e-CUSUM on CEX.IO log half-spread and on the CEX.IO − Bitstamp mid basis. Metric: realized ARL0 on block-bootstrapped calm periods drawn from 2024-09-30 to 2025-12-08 only; delay to planted 2× spread widening and 20 bp basis jumps; the list of historical alarms, including S3's (the 2026-11-21 regime change; 2026-10-29), reviewed descriptively (S3 alarms are not evidence for the design). Decision rule: realized ARL0 within [0.7, 1.5] × the design (1 year) and median delay ≤ 1 day for the planted 2× spread → a venue-health alarm in shadow.

## 18. D4: short-leg cost screens and venue data

**D4.1 instruments_venues-H13V: inverse-ETF short leg.** Merged: instruments_venues-H3. A synthetic −1x daily-reset series from Bitstamp prices sampled at 16:00 America/New_York on NYSE trading days (DST-aware; holidays by rule), minus 1.02% a year, plus `rf_daily` on collateral, with a futures-roll sensitivity of {−5, 0, +5, +10}% a year; V7's short signal acted on at the next US close; 2018-2025-12-08. Output: share of the S1 short's gain kept per roll cell, worst episode. Requirement flagged: a broker with US ETF access (whether the owner has one is not assumed).

**D4.2 instruments_venues-H5: long puts as the short leg (synthetic screen).** Black-Scholes prices for 30-day ATM and 10% OTM puts in 0.01 BTC lots, bought on V7 short days, with IV = HAR-predicted RV × (1 + VRP), VRP ∈ {10, 25, 40}%, and an arm with real DVOL as IV (2021-03+). Output: share of S1's gain kept, premium spent a year, worst episode. Decision rule: ≥ 50% of the gain at VRP 25% → listed as a forward item (needs an options venue and about 500-1,000 USD).

**D4.3 short_leg_small_venue-H5: yield on idle quote cash at OKX.** Merged: instruments_venues-H8. V7ns 2022-01 to 2025-12-08 with OKX's historical USDT lending rate × 0.9 on cash, minus hazard {1, 2, 5}% a year × LGD 50% × the mean cash share, plus a −12% one-day mark on cash on 2023-03-11. Output: net ΔCAGR. Decision rule: ≥ +0.5 point a year at hazard 2% → a row in the venue decision table.

**D4.4 forward_data_plan-H7: is Binance funding a fair proxy for the fine-lot venues?** Hyperliquid (2023-05-12+) and Kraken PF (about 371 days) funding vs Binance BTCUSDT, aggregated to 8 hours and daily on overlap windows. Metric: mean and 95th-percentile difference in annualized carry; correlation of daily funding; the short leg's modelled funding P&L under each series (short-leg engine with `fund=` each series). Decision rule: mean difference ≤ 2 points a year and P&L difference ≤ 10% of the short's gain → Binance funding remains the backtest proxy; otherwise venue funding is used where it exists and the gap is reported.

**D4.5 goal_feasibility-H5: the short leg's risk value.** The goal_feasibility Monte Carlo (stationary bootstrap, L = 60, 10,000 paths, seed 7, central scenario) on lib-built V7ns, V7short_HL and V7short_KRapp series at 85 USD without deposits, plus a fixed cost per open/close episode of 2 × 1 USD. Metric: Δ P(cliff at 52 USD within 3 years) and Δ worst-10% 3-year MaxDD vs V7ns. Decision rule: both improve by ≥ 3 and ≥ 2 points → the risk value is stated in the owner's goal card.

## 19. D5: forward-test machinery A (sequential tests, variance, boundaries)

Null worlds for D5 and D6: stationary bootstrap (Politis-White block length) of real daily candidate-minus-V7ns series (v7z, v7q, V7 and the B4 candidates as reproduced by lib), demeaned; planted worlds add a constant drift at annual IR 1, 2 and 3; 10,000 runs unless stated; seeds fixed.

**D5.1 methodology-H1: promotion test.** Compare the shipped mSPRT (`app/seqtest.py`: normal mixture, plug-in variance, r = 0.1, e ≥ 20, min_n = 28), the horizon-calibrated mSPRT (e ≥ 4.0 and 5.0) and the group-sequential test with Lan-DeMets O'Brien-Fleming-type spending on the 13 and 26 vault looks (730-day box, futility bound). Metric: false pass within 365 and 730 days; power at IR 1/2/3; median day to pass. Decision rule: the GST keeps false pass ≤ 5% with power ≥ the mSPRT's at equal size → it is the vault's promotion test (as already written in 2.10).

**D5.2 methodology-H2: variance validity.** Merged: methodology-H16V. iid variance vs Newey-West (lag 10) vs non-overlapping weekly sums vs A/A-calibrated variance (placebo pairs: V7ns vs V7ns with a random 1-day entry delay). Metric: false-pass rate of fixed, GST and mSPRT tests in null worlds that keep autocorrelation and episodic zero days. Decision rule: iid > 5% in at least one real-series null while HAC or weekly ≤ 5% → iid variance is banned in research at once, and banning it in the loop is an owner proposal (2.12).

**D5.3 methodology-H3: a betting e-process for harm and kill.** Null: no predictable excess (E[x_t | past] ≤ 0), bounded excess; GARCH and bootstrap worlds. Metric: false-kill rate (must be ≤ α by Ville's inequality, checked numerically) and detection delay vs the plug-in mSPRT. Decision rule: valid and at least as fast → the harm e-process of 2.10.

**D5.4 methodology-H14V: fixed-b HAC.** Bartlett and QS kernels with b ∈ {0.1, 0.2} and fixed-b critical values vs Newey-West lag 10 with normal critical values vs weekly sums. Metric: false pass within 365/730 days; power at IR 1 and 2. Decision rule: fixed-b ≤ 5% false pass with power within 10% of Newey-West → fixed-b stays the standard (2.8).

**D5.5 methodology-H15V: group-sequential boundaries with estimated variance.** Lan-DeMets OBF-type spending in information time with t-based boundaries (or a first look no earlier than day 56) vs z boundaries calibrated by simulation; iid normal, t(3) and bootstrap nulls. Metric: false pass at each of the first three looks and overall; spending used vs α*(t). Decision rule: overall ≤ 5% and per-look spending inside the Monte Carlo band → the boundary method of 2.10 (amendment before 2027-01-10 if it differs).

**D5.6 methodology-H17V: mSPRT mixing scale.** r* from Johari et al. eq. (12) (≈ 0.13-0.17 for the prior effect scale and the box; checked against the typeset equation first) vs r = 0.1; iid, t(3), GARCH and bootstrap worlds; harm and promotion directions. Metric: power at IR 1/2/3 within 365/730 days at equal validity. Decision rule: ≥ 10% relative power gain with false pass ≤ nominal → r* in any mSPRT that is kept.

## 20. D6: forward-test machinery B

**D6.1 methodology-H4: variance reduction.** Merged: volatility_regimes-H9. (a) vol-scaled excess x_t / σ̂_t with the HAR σ̂ of 2.5; (b) excess regressed on same-day BTC return (beta-adjusted skill test) beside the raw money test; (c) σ̂-standardized paired differences with the false-positive rate on placebo pairs (a strategy vs itself with a random 1-day delay). Planted constant-Sharpe and constant-mean edges. Metric: median days to pass at equal false pass. Decision rule: ≥ 10% fewer days with false pass ≤ 5% → reported next to the raw test in the vault.

**D6.2 methodology-H5: StepM vs Holm.** The 143 loop rules' excess vs V7ns 2014-2025-12-08 as reproduced from `goal_research/self_loop/scripts` with lib (if they cannot be rebuilt, the F-VOL arm differences of this PREREG are used), demeaned, with planted edges (IR 0.5 and 1.0) on a random 10%; 200 seeds. Metric: FWER, power, FDR for BH/BY. Decision rule: StepM FWER ≤ 5% and power ≥ 1.2 × Holm → StepM stays primary; otherwise Holm becomes primary by amendment. Pre-registered expectation: the gain may be small (Schultzberg 2026).

**D6.3 methodology-H9: contamination discount of the old vault.** Simulate the recorded use of the old vault in null years drawn by stationary bootstrap from 2014-2025-12-08 (not the vault): the counted openings and their test counts as recorded (9.9.24: 28 frames; V0.03; V0.05: 30 positioning tests + 7 magnitude; V0.06: 4 tests + 7 candidates) plus the three earlier uncounted openings at their recorded counts. Output: the null 95th percentile of the best annualized SR and t; printed beside every S3 number (2.11 e).

**D6.4 methodology-H10: calibration of this program's own error rates.** 50 null worlds (candidate-minus-benchmark series demeaned) and 50 planted worlds (10% of the test_now arms of F-VOL, F-DIST, F-SLEEVE and F-RISK get planted effects at IR 0.5 and 1.0, or the equivalent QLIKE gain), run through this PREREG's gate stack (S1 and S2 rule, StepM/Holm, SPA gate, DSR, the seen hurdle, S3 kill). Metric: program FDR, FWER, power. Decision rule: FDR ≤ 10% and FWER ≤ 5% → verdicts stand as written; otherwise every family verdict in RESULTS.md carries the measured FDR and no pass creates a shadow until an amendment tightens the gate.

**D6.5 continuous_learning-H10V: harm CUSUM, replicated first.** Merged: continuous_learning-H1. Arms: the Philips-Yashchin-Stein replica (winsorized EWMA tracking-error σ, λ 0.10 and 0.20, reference at the midpoint of good and bad IR, threshold recalibrated by block bootstrap to ARL0 = 5 years, PYS restart rule) vs the note's design (plain EWMA σ, reference IR −2). Null: stationary bootstrap (mean block 10 days) of demeaned daily family-minus-V7ns series; planted IR −2, −3, −5. Decision rule: both arms within ARL0 × [0.7, 1.5] of design; the arm with the lower median delay at IR −3 is proposed as the loop's automatic-rollback detector (V0.11; shadow first, owner approval, 2.12).

**D6.6 continuous_learning-H11V: detector calibration needs standardization.** Merged: continuous_learning-H2. river's defaults implemented exactly (ADWIN δ 0.002, clock 32; Page-Hinkley δ 0.005, λ 50, α 0.9999, two-sided, min 30; DDM 2σ/3σ where a binary error stream exists) on raw vs σ̂-standardized inputs; block-bootstrapped daily and hourly V7ns excess returns 2014-2025-12-08. Metric: realized / design ARL0. Decision rule: standardized ratios within [0.7, 1.5] for all detectors and raw ratios outside that band for at least 2 of 3 → a proposal that every drift detector in the bot standardizes its input (V0.11): the standardized detectors run in shadow beside the live ones, and the switch, which changes detector sensitivity, needs the owner's approval (2.12).

## 21. D7: monitors and simulator calibration

**D7.1 continuous_learning-H12V: multi-stream alarm control.** Per-stream CUSUMs (ARL0 = 1 year, at most 6 pages a year) vs e-detectors with e-BH (error-over-patience control) on the streams volatility, spread, basis, tracking and feed (CEX.IO `alt_day`, Bitstamp, family equity); block-bootstrapped calm periods with planted 2× spread, 20 bp basis jump and volatility doubling. Metric: false alarms a year across streams; median delay per planted change. Decision rule: adopt e-BH if its false alarms are ≤ the benchmark's and its delay is not worse by more than 20%.

**D7.2 goal_feasibility-H3: walk-forward calibration of the simulator.** A stationary bootstrap built only on data up to year Y (Y = 2017 to 2024) gives the next year's V7ns MaxDD and TWR percentile ranks; 2025 is reported (S3 overlap). Metric: PIT ranks; Kolmogorov-Smirnov test against uniform. Decision rule: KS p > 0.10 and no more than two ranks outside [0.025, 0.975] → the simulator is labelled calibrated for goal cards; otherwise the card's bands are widened by the observed misses.

**D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card.** For exposure caps 1.0, 0.75 and 0.5 of V7ns: P(peak-to-trough drawdown ≥ 30, 50, 65% within 1, 3 and 6 years) and P(NAV ever below x of today's value), by stationary block bootstrap of V7ns daily returns 2014-2025-12-08, next to the GBM values. Output only (one counted run) → the owner's risk card in its two-number form (sizing_risk_drawdown-R4).

**D7.4 gap_verify_added_direction_notes-H2: small-account friction.** The engine with the price-dependent minimum hook, 32 quarterly starts 2018-2025, 1-year windows: mean and 10th percentile of the TWR gap between 85 and 10,000 USD. Output only → the friction term of the planning row.

## 22. D8: order-path guards under injected faults

**D8.1 rule_enforcement_reliability-H1: plan-bounded order check.** Before every send: side = sign(target − current) of the order's sleeve; size ≤ |target − current| + 1 lot (plus rounding); within the sleeve's approved budget; no second live order for the same intent; otherwise deny (not overridable). Data: V7ns daily targets 2014-2025-12-08 replayed at 85/250/1,000 USD with the minimum and lot rounding, plus the gap-study scenarios; injected: 10× size, sign flip, duplicate send, stale target, an old rule re-activated by a flag. Pass: 100% of injected faults denied, 0 false denials on the clean replay.

**D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure.** D8.1's "current" and every balance check count all orders already sent (acknowledged, unacknowledged and unknown) and resting stops at full size from the moment of sending. Harness: concurrent core and sleeve intents, ack delays 0-30 s, unknown outcomes, late fills after cancel, restarts. Metric: max of (exposure including fills) − (target + 1 lot); orders exceeding plan. Pass: both 0 across all seeds.

**D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor.** Per decision id, total quantity sent ≤ intended + 1 lot and child orders ≤ k; per rolling 10 minutes, notional sent ≤ planned change + 1 lot; on breach, deny further risk-adding orders for that decision and alert. Injected: Knight-type faults (fills not fed back so the sender repeats), duplicate fill processing, a stale-ack retry loop; clean V7ns replay at 85/250/1,000 USD. Pass: block within 1 cycle of fault onset; 0 false blocks on clean runs.

**D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids.** Merged: rule_enforcement_reliability-H8, patents_formal-H12V. Ids unique for all time (decision date, sleeve, leg, attempt epoch) plus a mandatory lookup-before-send before any resend; startup rebuilds every open intent from venue status by clientOrderId before any new order. Mock CEX.IO with kill points at every line of the send protocol (before journal write; after journal, before send; after send, before ack; after ack, before fill record; mid-cancel), 10,000 randomized kill schedules, restart delays {seconds, minutes, hours, days}, mock de-dup window {0, 1 min, 1 h, unlimited}. Pass: 0 duplicate exposures and 0 unresolved unknown orders after restart, for every de-dup window.

**D8.5 patents_formal-H7: order-rate and turnover throttle.** Cap orders a day and daily traded notional at a multiple of what the V7ns target change explains; breach → HALTED + alert. Data: simulated V7ns + sleeve order streams 2014-2026 (daily core on Bitstamp; sleeves on 5-minute bars) plus injected runaway loops (resend storm, flip-flop). Pass: false halts ≤ 1 per 5 simulated years; every injected loop stopped before its notional exceeds 1 lot beyond plan.

**D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes.** Trip the exposure and notional brake at (hard cap − the largest single order the bot can send); data-integrity halts auto-resume at most 2 times per rolling 24 h, the next needs the owner; money-rule halts never auto-resume. Injected: two sleeves firing in the same minute, partial fills, delayed balance updates, stale-data episodes, at 85/250/1,000 USD. Pass: no order crosses the hard cap; auto-resume count never exceeds 2 per 24 h; 0 auto-resumes after a money-rule halt.

## 23. D9: fail policy, restart and reconcile guards

**D9.1 rule_enforcement_reliability-H2: asymmetric fail policy.** A risk-adding order needs a complete, fresh plan (data quality, risk, on-chain age, config hash = the approved manifest); if any part is missing, stale or broken, entries are denied and exits always pass. Data: the gap-study harness (F1a, F1b, F2 and the 22 primary faults) + V7ns 2014-2025-12-08 with real historical gaps (Bitstamp minute gaps, Coin Metrics publication lags) replayed as staleness. Metric: detection steps for F1/F2; blocked exits; CAGR and MaxDD of V7ns with the delays. Pass: every fault detected, 0 blocked exits, CAGR cost ≤ 0.5 point.

**D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation.** A supervised loop restarts ≤ R times in T; beyond that the account goes REDUCING (exits allowed, no new risk), never a full block. Injected: F24 (`_guards` raises every step), F42 (executor hang), persistent exceptions in each supervised loop. Metric: minutes with exposure > target + 1 lot; blocked exposure-reducing sells; restarts per hour. Pass: 0 blocked reducing sells and 0 minutes above target + 1 lot after escalation.

**D9.3 rule_enforcement_reliability-H7: level-triggered reconcile.** Each cycle the executor acts on desired (core target + typed sleeve reservations) minus venue truth, not on event bookkeeping. Hypothesis state machine on the mock with dropped, duplicated and reordered fills and acks, late fills after cancel, restarts; CEX.IO replay for false alarms. Metric: cycles to converge after one lost event; max exposure error; duplicate exposure. Pass: convergence within 2 cycles, exposure error ≤ 1 lot, 0 duplicate exposure.

**D9.4 oss_bots_architecture-H9V: restart-persistent safety state.** Every guard's state (sleeve loss-budget peaks and "stopped, owner approval needed" flags, the daily order counter, HALTED and REDUCING states, override expiries, restart counter, model-expiry clocks) survives a crash or reboot unchanged. Kill at random points with restarts after 1 s to 24 h, across states where each guard is armed. Pass: 0 restarts after which a guard's state differs, 0 risk-adding orders that the pre-kill state would have denied.

**D9.5 oss_bots_architecture-H10V: safety computations fail closed.** When a safety input or computation (risk field, authority envelope, guardian stall check, profit/loss used by a kill rule, price-band reference, data age) raises, returns NaN/None or is "not ready", risk-adding orders are denied and an alert fires; exits still pass. One fault per function per run (raise, NaN, None, stale, not-ready), plus the clean V7ns replay for false denials. Pass: 0 risk-adding orders after any injection, 0 blocked exits, 0 false denials.

**D9.6 patents_formal-H11V: send-versus-confirm flow brake.** EWMAs of orders and cancels sent per window and of acks and fills received; halt (HALTED + alert) when the send/confirm ratio exceeds r or their co-movement breaks. Replay-venue runs 2017-2026 with the normal order stream; injected: a resend storm below D8.5's caps (one extra order per cycle), the venue stops acking, duplicate fill echoes, a cancel storm. Pass: every injected fault detected within 10 cycles; false halts ≤ 1 per simulated year.

## 24. D10: data-integrity and price guards

**D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision?** Bitstamp minutes + Binance BTCUSDT + Coin Metrics, 2014-2025-12-08; one corruption per run: a ±10% spike bar, a 2-hour stale repeat, a missing day, an on-chain value ×10 or stale for 4 days. Metric: share of days on which the V7ns target changes; detection and false-alarm rates of a cross-venue data-quality monitor. Decision rule: if a single corruption changes the daily target on > 1% of injected days, the V0.11 design is told that the data-quality gate must sit before the daily decision (not only before execution prices); the gate may only block or hold risk-adding changes, never an exposure-reducing sell (D9.1, 2.12).

**D10.2 rule_enforcement_reliability-H4V: SLO alerting.** Merged: rule_enforcement_reliability-H4. Burn-rate (multiwindow) alerts only for high-event SLOs (minute-level tracking within one lot, data freshness); the daily-decision SLO and the integrity SLO alert on every event, with integrity breaches acting as invariants (block risk-adding orders, then alert). Harness: gap-study replay (held-out part as in the gap study), the 22 primary faults, injected missed and late daily decisions. Metric: false alerts per account-week (pooled); detection delay per fault. Benchmark: the frozen g = 2 rule (0.45 pooled false alerts a week). Pass: false alerts below the benchmark and every primary fault detected no later than the benchmark.

**D10.3 patents_formal-H6: unexplained-P&L integrity brake.** Each cycle compare the actual equity change with position × price change plus recorded fills and flows; a residual above threshold → REDUCING/HALTED. Simulated V7ns ledger 2017-2026 on Bitstamp/CEX.IO minutes; injected: duplicate fill, missed fill, wrong side, wrong size (×10), an unexpected fee, an unrecorded partial fill, a balance API returning stale values. Pass: every injected fault detected within 1 cycle; false trips ≤ 1 per simulated year on the clean ledger.

**D10.4 patents_formal-H9V: dual-band dynamic collar.** Merged: patents_formal-H1 (arm A), microstructure_orderflow-H12V (reference robustness). An order (and the CEX.IO mid at send) must sit inside band 1 around the CEX.IO touch and band 2 around the composite reference; widths from the prior M intervals; a velocity check holds risk-adding orders. Arms: A static k × rolling 1-hour RV; B dynamic band; C dual band + velocity hold; reference variants for B and C: composite median vs Bitstamp alone vs Binance alone, scored on stress minutes (Bitstamp |60-minute return| above its expanding 99th percentile) by robust SD of deviations and false "stale" flags. Data: `alt_day` 2024-09-30 to 2025-12-08 for false alarms and stress-minute dispersion (S3 to 2026-12-09 reported, descriptive), Binance and Bitstamp minutes; injected: the H1 fault set, a CEX.IO-only quote spike, a reference-only spike. Pass: a pre-registered arm with false alarms ≤ 0.1% of decision points and ≥ 99% detection of injected price errors ≥ 1%; the composite reference is adopted if its stress-minute dispersion and false-flag counts are both lower than each single source's.

**D10.5 patents_formal-H13V: order-insensitive decision-replay hash.** At least 30 days of replay-venue journals (no account data), each replayed twice with permuted same-timestamp events and permuted API list order. Metric: false-mismatch rate of a raw hash vs the canonical hash; detection of injected single-field changes. Pass: canonical false mismatches 0 and 100% detection.

**D10.6 oss_bots_architecture-H4: warm-up invariance.** Recompute V7ns daily exposure on 2024-01-01 to 2026-12-08 from warm-ups of 100, 200, 400 and 800 days and from full history. Metric: share of days with |exposure difference| > 0.01. Pass: 0 days for the warm-up the live process uses; otherwise the smallest invariant length is proposed to the owner (2.12): a longer warm-up changes core exposure, so it runs in shadow beside the live warm-up until the owner approves, with the 24-hour wait if it raises exposure.

## 25. D11: execution and rounding simulations

**D11.1 execution_small-H4: exchange-side expiry as a dead-man's switch.** CEX.IO quotes 2024-09-30 to 2025-12-08 for the decision rule (S3 reported, descriptive); 1,000 random outage starts; a minimum-size buy and a sell resting at the touch stay T ∈ {20 min, 2 h}; filled if the opposite quote crosses; loss = signed reference move after the fill until the bot returns. Metric: expected loss per outage and extra actions an hour. Decision rule: T = 20 min cuts the expected loss by ≥ 50% at ≤ 3 extra actions an hour → GTD = reprice interval + 5 minutes is proposed as the V0.11 default (shadow first, owner approval, 2.12).

**D11.2 patents_formal-H8: V7ns on a blended feed.** Bitstamp + Binance minutes → daily closes 2017-08 to 2025-12-08 for the decision rule (2025-12-09 to 2026-11-30 reported, kill-only); V7ns signals on the median of the two vs on Bitstamp alone. Metric: share of days with a different target, flip rate, ΔCAGR and ΔSharpe. Decision rule (robustness, not an edge): decisions differ on < 2% of days and |ΔCAGR| < 1 point → the single-venue feed is acceptable; otherwise the blended feed is proposed to the owner and runs as a shadow decision feed beside the live one (it changes the core's targets, so the switch needs the owner's approval and the 24-hour wait, 2.12).

**D11.3 tricks_lore-H10: risk-at-stop gate by account size.** Sleeve replays 2016-2025-12-08 at 85, 250 and 1,000 USD with the minimum and lot rounding: block any sleeve order whose worst-case loss at its stop (or at a −20% gap for no-stop sleeves) exceeds 1% (and the 2% Elder variant) of equity. Metric: share of trades blocked; sleeve P&L; account CVaR 5% and worst month. Decision rule: CVaR 5% of the account improves ≥ 10% at ≤ 0.5 CAGR point → a candidate money rule proposed to the owner for V0.11 at the account sizes where it passes (2.12).

**D11.4 tricks_lore-H11V: lot-rounding buffer for the single-instrument core.** Merged: books_systematic-H5 (partial adjustment λ = 1/3), patents_formal-H4 (no-trade band). Arms: (a) nearest-lot rounding of the V7ns target; (b) trade only when |target − current| ≥ 1 lot (today's rule); (c) a 0.5-lot buffer; (d) partial adjustment, 1/3 of the gap a day; (e) a no-trade band of b% of equity (b ∈ {2, 5}%, b ≥ the minimum order). Data: Bitstamp daily 2014-2025-12-08, frozen V7ns targets, lot 0.00026 BTC, 85/250/1,000 USD, 0% fee + 2 bp half-spread and 0.25%. Metric: RMS tracking error of daily returns vs unrounded V7ns, trades a year, CAGR difference, orders a year. Decision rule: the arm with the lowest tracking error whose CAGR is within 0.3 point of unrounded and whose orders are not higher than (b) becomes the shadow default; (d) and (e) can only be adopted if they also pass at 0.25% (Holm over the arms).

**D11.5 books_systematic-H6V: cost speed limit for the 5-minute sleeves.** Annual cost in SR units = turnover × (half-spread + fee) / σ, with the CEX.IO half-spread from `alt_day` (or the B5.5 model) and fees 0% and 0.25%. Decision rule: a sleeve stays eligible only if its cost ≤ min(0.08, backtest pre-cost SR / 3) SR a year and its net SR CI is above 0; both thresholds are reported → sleeves that fail are proposed for shadow in the V0.11 configuration (an owner decision, 2.12).

**D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional).** Merged: sizing_risk_drawdown-H5. Runs only if B4.3 (the blend) passes. Policies: nearest lot, floor, hysteresis (trade when the gap ≥ 1 lot, to the band edge), error diffusion (carry the residual so the time-average exposure equals the target); band widths {1 lot, 2 lots, ±3% theory band, Carver ±10% forecast buffer, weekly calendar}; targets the blend and 0.5 × V7ns, at 250 and 1,000 USD. Metric: tracking error of the equity curve vs the unrounded target, CAGR gap, trades a year, dust events. Decision rule: the narrowest band within 0.3 CAGR point of frictionless with ≥ 50% fewer trades becomes the blend's shadow rounding rule.

## 26. D12-D14: pre-registered diagnostics (no selection)

**D12.1 trend_momentum-H3V: fast vs slow decay.** Merged: trend_momentum-H3. Zarattini's nine lookbacks, binary signals at cap 1, fees 0% and 0.25%; ΔSharpe vs hold before and after 2021-11 per lookback (Bitstamp daily 2015-01-01 onward; 2014 separately). Rule: fast lookbacks (≤ 20 days) lose ≥ 0.3 more ΔSharpe than slow with a bootstrap CI excluding 0 → a slow tilt is proposed for the forward ensemble by amendment; otherwise equal weights stay.

**D12.2 trend_momentum-H7: episode attribution of trend crash costs.** Whipsaw losses in pre-listed choppy windows vs return foregone in the 60 days after each major trough (troughs defined ex post as the largest drawdown troughs), for V7ns and each B4.3 component. Output only.

**D12.3 trend_momentum-H9V: drift attribution.** Rolling 2-year SR of V7ns, R3, R5 and the Combo regressed on the rolling 2-year SR of hold (non-overlapping blocks, and overlapping blocks with HAC). Output: slope, intercept (trend SR at zero drift), R²; used for the owner's forward expectations.

**D12.4 ml_forecasting-H9: beta vs timing of every timing source.** For each source (sleeves, board forecasters, V7ns): Jensen alpha on BTC returns, the Treynor-Mazuy timing coefficient, and a constant-exposure benchmark at the source's average exposure. Rule: a source keeps an "edge" label only if its excess over the constant-exposure benchmark is > 0 with a bootstrap CI excluding 0; otherwise its edge is labelled "average exposure".

**D12.5 books_systematic-H12V: skew of every module at matched horizons.** Daily, weekly, monthly and annual skew with 90% bootstrap CIs and the outlier-trimmed skew, for V7ns and each sleeve (5-minute logs from replays). Rule: a skew-based risk budget (books_systematic-R13) applies to a module only if its monthly and annual skew CIs are both entirely below 0.

**D13.1 volatility_regimes-H11V: return-volatility asymmetry by year.** EGARCH asymmetry term, SHAR (RS− vs RS+) and corr(r_t, ΔlogRV_{t+1}) per calendar year 2014-2025 (2026 reported), Bitstamp and Binance. Rule: if no year after 2014 shows the inverted asymmetry in at least 2 of 3 estimators, the inverted-asymmetry rationale is recorded as absent (B6.2 is read with that label; books_systematic-H3 stays closed).

**D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues.** Lee-Mykland jump tests with FDR control on 1- and 5-minute returns, Bitstamp and Binance 2018-2025-12-08, CEX.IO quotes where available. Output: share of days with a jump per venue and year, sign split by count and by size, two-venue coincidence within 5 minutes → the threshold of the jump sentinel (volatility_regimes-R4).

**D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment.** Recompute every board and magnitude feature that mixes timeframes with strict as-of joins (known strictly before the decision, plus publication lag); skill vs base rate (and QLIKE for the HAR) under current vs strict alignment, 2016-2025-12-08. Rule: |Δ hit rate| < 0.5 point and |ΔQLIKE| < 1% for every source = no leak; a larger drop is logged as a data fault and the source's record is re-graded.

**D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage).** For the 7 Coin Metrics columns the core uses: two-sample KS tests of levels, 30-day changes and the 7-day net-flow/supply feature, 2018-01 to 2021-01 (backfilled) vs 2021-03 to 2026-05 (near first-published), using `AssetCompletionTime`. No return outcome. Rule: a column with KS p < 0.01 on its changes is flagged; B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one.

**D14.1 onchain_valuation-H9: redundancy pruning.** Spearman ρ, outside halving windows, between log Puell and log(P/SMA365); between valuation momentum and V7's trend features; between S2F and time; NUPL vs MVRV (identity). Rule: ρ ≥ 0.9 → the metric is dropped from all future families (no trial spent on it again).

**D14.2 onchain_valuation-H12: is the VWAP155 proxy new information?** Agreement rate and ρ between "price > Bitstamp 155-day VWAP" and V7's trend sign / trend_100-200 features, 2014-2025-12-08. Rule: agreement < 80% → books_crypto-H8's return test may be registered in a later PREREG; otherwise both are dropped as redundant.

**D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (already run, outcome-free).** Recorded as a counting rule: every σ window of an MVRV-Z threshold rule counts as a separate trial in any future on-chain family.

**D14.4 books_systematic-H9V: timing luck and tranching.** (a) V7ns with the daily decision at each of 24 hourly clock times (Bitstamp 1- or 5-minute bars, 2014-2025-12-08, real 0.00026 BTC rounding): cross-hour SD of CAGR and MaxDD (diagnostic). (b) At 1,000 USD (250 USD as a feasibility report): 4 tranches deciding 6 hours apart, each holding 1/4 of the target, net of the extra trades and spread. Rule for (b): dispersion −50% with median CAGR not lower → tranching is listed for accounts ≥ 1,000 USD.

---

## 27. Not selected

The 263 hypotheses not selected (merged 114, forward_only 52, low_value 61, system 25, closed_failed 11) are listed with their reasons in `hypotheses.json`. Merged items run inside their host entry as named above. Items marked forward_only feed the forward plan (2.10) and the collector; items marked system go to the V0.11 systems design (rule bots, CI gates, owner-run security checks).

## 28. Amendments

None yet. Each amendment: date, the affected entries, what changes and why, and a statement that no outcome of the affected entries had been seen.

## 29. Review log

The adversarial review of this file (charter stage 4, 2026-12-16) raised the issues below. Every fix was made in place, before any run and before the commit of this file, so none of them is an amendment under section 28 (no outcome of any entry had been seen). Each line says what the issue was, what changed, and where.

**How the review was received.** The issue list reached this revision cut off in the middle of serious issue 8's fix text ("... only produces a shadow default pl"). Issues 1-8 are fixed below; issue 8's fix is completed from its stated intent (shadow default plus an explicit owner approval). No minor issues were in the text received, so none is listed as fixed or rejected; any minor issue in the part that was cut off must be raised again and will be handled under section 28 if this file has been committed by then.

| # | severity | issue | resolution | where |
|---|---|---|---|---|
| 1 | serious | The contaminated year S3 decided passes for CEX.IO work: the quote file runs 2024-09-30 to 2026-12-09 and S3 starts on its day 435 of 801, so the "last 40% held out" (2.3, B5.1, B5.6) and the "second time half" (B5.2, B5.5) fell almost entirely in S3; B5.1 also added V0.04 events up to 2026-11; B8.1's sub-samples ran to 2026-05-23; the 40/50 bp thresholds of B5.6 and D3.2 were set with the S3 episodes of 2026-10-29 and 2026-11-21 in view; table 2.3 said "S3 as above in every case" and contradicted itself. | **Fixed.** CEX.IO quotes, prints and every event set on them are split by date: fit 2024-09-30 to 2025-06-30, held out 2025-07-01 to 2025-12-08; S3 (with the post-2026-11-21 slice) is kill-only and descriptive. V0.04 events after 2025-12-08 never count toward a pass. B5.2 drops the post-2026-11-21 dummy (no variation before S3). B8.1: every sub-sample ends on 2025-12-08 and 2025-12-09 to 2026-05-23 is kill-only. B5.6 and D3.2 thresholds are labelled S3-informed, judged on pre-S3 data only, with a sensitivity grid that never selects; S3 episodes never count as detections; B5.6's guard arm is "not testable before S3" if no pre-S3 event meets its condition (the quote study found one, 2025-11-10). Table 2.3 now says "S3 as above unless the row says otherwise" and that every S1/S2 ends by 2025-12-08. The same rule was extended to the other CEX.IO-quote entries (D3.4, D10.4, D11.1) and to D11.2's feed comparison, which the review did not list. | 2.3, B5 shared data, B5.1, B5.2, B5.3, B5.5, B5.6, B8.1, section 14, D3.2, D3.4, D10.4, D11.1, D11.2 |
| 2 | serious | Forward-looking targets leaked across window ends (forecasts in the last H days of S2 were scored with S3 prices), and walk-forward refits had no purge: the "refit only on data before each forecast date" rule did not require labels to be resolved, so B1.3's Platt, B2.3's logistic, B7.3's recalibration, the B7.4 combiners, the B7.5 integrator and the B5.2 hazard could train on outcomes not yet known. | **Fixed.** A global horizon rule in 2.3: (1) the last scored origin of each window is window_end − H; (2) every refit, online update, recalibration and combiner weight uses only pairs whose horizon closed by the refit time (embargo = H, as `magnitude.walk`'s n = i − h); (3) this purges H days at the S1/S2 and S2/S3 boundaries. lib enforces it (`closed_pairs`, acceptance check A7). The expanding base rates and Layer 0 of 2.7 follow it too. Entries restate it where they fit or update. | 2.3, 2.7, L.3, A7, B1, B1.3, B2 shared, B2.2, B2.3, B2.4, B5.1, B5.2, B7 shared, B7.2-B7.6, B8 shared, B9.1, B9.3, 2.10 |
| 3 | serious | B4.1 arm A had look-ahead: its cap min(1, 0.5 × SR_prior / σ_V7ns) was fixed from 2014, but SR_prior and σ_V7ns came from V7ns's 2014-2025 returns, the test period. | **Fixed** with the reviewer's second option, which keeps the hypothesis's own prior (books_systematic-H1V prior (ii), Harvey-Liu): SR_prior and σ are estimated on S1 only (2014-2021) and arm A is evaluated in S2 only; a pass of A rests on one window and is labelled descriptive. Carver's external 0.24 stays in the (in-sample, labelled) diagnostic. The S0 check is kept for A only, as a backcast with the S1-estimated cap frozen. | B4.1 |
| 4 | serious | M* was chosen on the same BTC S1/S2 crash outcomes on which B3.1 and B3.2 then judged it, and it changed between windows (F1, F2, attention and the DVOL/VRP term exist only from 2017-2021), with missing inputs unspecified. | **Fixed.** B3's primary model is M0, fixed a priori (Layer 0 without recalibration + F3 + F4, β = 0.4), used whatever B1 shows; the passed-layers M* is a second counted arm in B3.1 and B3.2. The 9 data-decided M* inclusion choices are registered as F-SLEEVE trials (and enter F-RISK's N for B3.2's M* arm). A missing input means flag = 0, and a flag needs 365 days of its input (2.7). M* is judged in full in S2 and, in S1, only as M*_S1 (the inputs that exist on 2014-01-01). B3.2's M0 arm always runs. Trial counts updated (B3.1: 5, B3.2: 2). | 2.7, 2.9, B1.1, B2.4, B3 shared, B3.1, B3.2 |
| 5 | serious | The F-VOL benchmark had a definition error and a built-in bias: 2.2 called `magnitude.daily_rv` 5-minute RV, but it uses 1-minute returns, while B7 targeted 5-minute RV (level mismatch); and `walk().pred` = exp(OLS on log vol) is a median forecast that under-predicts the variance by about exp(−2s²), roughly 20-25%, so an unbiased arm could clear the 3% QLIKE bar from the bias correction alone. | **Fixed.** 2.2 now says rv1 = 1-minute RV and fixes one target for every F-VOL and F-DIST entry: RV5, the variance from 5-minute log returns. The benchmark `har5_cal` is the `mag_1d_cal` spec refitted on RV5, and the reference every arm must beat is `har5_cal_bc`, the same with a walk-forward Duan smearing correction; every log-linear arm and add-on gets the same correction, and the smearing factor and s are printed. Acceptance checks A3b (lib reproduces `magnitude.walk(D, h, cal=True).pred` on rv1 exactly) and A3c (RV5 computed two ways) were added. Arm (b) of B7.1, which was defined as "5-minute RV where the benchmark uses another sampling", became "the same spec with rv1 regressors". The bot's binary sources keep their rv1 definition where scored as the bot defines them. | 2.1 table, 2.2, 2.5, L.3, A3-A3c, B1 shared, B4.2 (e), B6.2, B7 shared, B7.1, B7.2, B7.4, B8 shared, B8.1-B8.4, B9.1-B9.3, D6.1, 2.10 |
| 6 | serious | Several entries repeated failed or seen tests without a materially new use: (a) B4.3 is essentially core-shape candidate C6, whose family failed on PBO 0.66-0.78; (b) B7.1 j1 bundles the V0.06 test 6 failures (abs funding, OI change, TxCnt; the jump for HAR-CJ), which could now pass on the same pre-vault data where they were seen at t = 3.07 and 3.12; (c) B9.3 arm 1 re-times DVOL after C11's 1-day near miss on the same window; (d) B2.1's F1 and B2.4 (B) re-test V0.06 test 7's tail signal, and the S3 kill is empty; (e) B6.1 recomputes the gap study with a +3 bar set knowing the raw outcome. | **Fixed.** (a) B4.3 is kept as an observation record of the core-shape blend family: a pass also needs the family PBO over C0-C10 plus B4.3 < 0.25 (the gate's G4 bar) and DSR ≥ 0.95 with the gate's 21 variants and 44 earlier core trials in N; otherwise it is recorded beside C8, with no shadow family. (b) j1 is only j2's baseline and cannot pass; arm (e) HAR-CJ is labelled seen (t ≥ 3.8); the 5 V0.06 test 6 trials are counted in F-VOL. (c) B9.3 arm 1 is labelled seen, C11's 3 trials are counted, and its bar is HLN DM t ≥ 3.8. (d) B2.1 (F1) and B2.4 (B) are labelled seen, V0.06 test 7's 2 trials are counted, and the 3.8 hurdle applies; where S3 has no active flag day the S3 check is recorded "S3 kill not applicable" (now a general rule in 2.3). (e) B6.1 is a descriptive recomputation with no pass bar, no SPA gate and no F-SHORT trial (4 runs in family `descriptive`). A general "seen" rule was added to 2.8 and the counts to 2.9. Extension not in the review: B8.1's TxTfrCnt add-on is the same idea as V0.06 test 6's TxCnt change, so it is labelled seen too. | 2.3, 2.8, 2.9, B2.1, B2.4, B4.3, B6 shared, B6.1, B7.1, B8.1, B9.3 |
| 7 | serious | B4.2 misdescribed the V0.10 envelope: in the code the 20% drawdown / 5% daily-loss freeze blocks raises, promotions and new authority while lowering goes on, and the envelope's loss limits and 3 strike days pause or demote the real harvest sleeve; neither cuts core exposure or locks cash. The test modelled (b) as a cash-locking floor and framed a pass as "relax the account-level floor", which would remove a freeze the backtest never valued. | **Fixed.** 2.5 now states what the code does (`app/authority.py` docstring and LIMITS; `app/loop.py::hv_limits` and `_hv_real`). B4.2's core-with-deposits comparison is dropped as degenerate, with policies (c) and (d). B4.2 is now the sleeve firing audit (tricks_lore-H7, now the host; sizing_risk_drawdown-H3 merged into it): the coded sleeve limits and a volatility-scaled alternative on the harvest sleeve, 2 trials in F-SLEEVE (plus a descriptive crash-buy replay), with the released cash going to the core as in the code. A fixed constraint says that no outcome of B4.2 may remove or loosen the freeze on raises, promotions and new authority. | 1 (batch table), 2.5, 2.9, B4.2, hypotheses.json |
| 8 | serious | Some consequences could change real-money parameters without an explicit owner-approval step: B7.2 (sleeve loss budgets and the liquidation buffer, which could loosen the conservative interim budget), B7.1 and B9.1 (a new σ̂ feeding sleeve bands and collars), D11.2 (the blended feed for the core's decision), D10.6 (a longer live warm-up), D1.1 and D1.2 (the deposit rule), B7.3 (the grading that feeds the authority and promotions), D6.6 (detector sensitivity); and B1.4's shadow guard blocked de-risking sells, against "exits always pass" (D9.1). | **Fixed.** A global rule in 2.12: any result that would change a live parameter produces only a shadow default and a written owner proposal; the live value changes only with the owner's explicit approval (and the 24-hour wait when it raises risk or loosens a limit); before L3 a proposal can never loosen a conservative interim value (the proposal is the stricter of old and new); no entry may weaken an operational fuse or create a guard that blocks or delays an exposure-reducing sell. B1.4's guard became an advisory note with no effect on orders. Each listed entry restates the rule, and the same wording was applied to the other entries that touch the live bot (B7.5, D3.1, D5.2, D6.5, D10.1, D11.1, D11.3, D11.5, B5.6). | 2.12, section 14, B1.4, B4.2, B5.6, B7.1, B7.2, B7.3, B7.5, B9.1, D1.1, D1.2, D3.1, D5.2, D6.5, D6.6, D10.1, D10.6, D11.1, D11.2, D11.3, D11.5 |

**Counts after the revision.** Statuses in `hypotheses.json` are unchanged in number (test_now 40, deterministic 77, merged 114, forward_only 52, closed_failed 11, low_value 61, system 25; total 380): tricks_lore-H7 became the test_now host of B4.2 and sizing_risk_drawdown-H3 became merged into it. Planned statistical arms: 122 (was 125: F-SLEEVE 11 → 15, F-RISK 9 → 6, F-SHORT 6 → 2), plus 15 descriptive runs (4 B4.3 components, 6 core-claim procedures, 4 B6.1 runs, 1 B4.2 crash-buy replay), plus the earlier and choice trials of 2.9 that enter N (2 + 9 + 8, and the core-shape gate's 21 + 44 for B4.3).
