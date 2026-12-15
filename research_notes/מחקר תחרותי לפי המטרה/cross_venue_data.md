# Short-horizon signals that zero fees might make tradable: cross-venue lead-lag, CEX.IO book imbalance, Binance funding/premium as a regime filter

RESULTS_PLACEHOLDER

---

## 0. PRE-REGISTRATION (written 2026-12-15 22:22 UTC (file time), before any outcome below was computed)

Scripts and data: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/cross_venue/` (scripts/, data/, out/). No repository code is changed.
The live collector of this study started at 22:18:50 UTC (46 minutes); nothing from it has been analysed yet.

### 0.1 Data
- Minute store `/home/user/0.01/BTC_Bot_Live/data/hist/btc.sqlite` (read-only, `histstore.Store(ro=True)`): Bitstamp BTC/USD minutes, Binance BTCUSDT minutes (`alt binance`), CEX.IO BTC-USD best-bid and best-ask minute candles (`alt cex_bid`, `cex_ask`, 2024-09-30..2026-12-09; the close of a candle is the quote at the end of the minute).
- CEX.IO trade prints (taker side) already downloaded by the market-making study (`goal_research/market_making/data/hist_ws/trades3`), and Binance BTCUSDT 1-second klines from data.binance.vision for the days listed in `market_making/data/binance_all` (112 days) plus 2026-12-13 (fetched here).
- Live sample S13: the market-making study's collector, 2026-12-13 21:56:37..23:26:36 UTC (CEX.IO websocket book + trades; Bitstamp REST ticker every 1 s). Binance 1-second klines of that day from data.binance.vision.
- Live sample S15: this study's collector, 2026-12-15 22:18:50..23:04:50 UTC (CEX.IO websocket book snapshot + increments and every trade; Bitstamp REST ticker every 0.5 s, book every 2 s, last-minute trades every 10 s; CEX.IO REST book every 30 s as cross-check and round-trip latency). Binance live endpoints (api.binance.com, data-api.binance.vision, fapi.binance.com) are blocked by the session proxy, and data.binance.vision publishes a day only after it ends, so S15 has no Binance reference.
- Funding: Binance USDT-M BTCUSDT funding rate (8-hourly, monthly files 2020-01..2026-11) and premium-index 1-day klines (monthly files + daily files to 2026-12-14), data.binance.vision.

### 0.2 Periods
- Held-out (HO) = the last 365 days of each data set, opened once per hypothesis after the in-sample (IS) choices are frozen:
  - minute store and seconds data: IS = 2024-09-30..2025-12-09 (CEX.IO minutes begin 2024-09-30; seconds data: the 74 Binance-1s days 2025-06-13..06-28 and 2025-10-13..12-09), HO = 2025-12-10..2026-12-09 (seconds data: the HO days that have both CEX.IO prints and Binance 1 s).
  - funding / core: IS = 2020-01-01..2025-12-08, HO = 2025-12-09..2026-12-08 (aligned with the V7 runner's last full day). Disclosure: this year has been opened by at least five earlier studies, never for funding or premium.
- Live: S13 = discovery, S15 = confirmation (about 2.3 hours in total; descriptive power only).

### 0.3 Costs and execution
- Venue cost = the real CEX.IO bid/ask (a taker crosses the spread on entry and on exit) + fee f per side, f in {0 (measured), 0.10%, 0.25% (stress)}. Model cost (for comparison) = mid +/- 2 bp half-spread.
- Lot = 0.00026 BTC (the exchange minimum, about 11.7 USD at 45,000 USD; the task's "about 13 USD order").
- Latency: the bot polls every 5 or 10 s and an order executes 1.5 s after the decision (the middle of the given 1-2 s). Minute data cannot resolve seconds, so it is bracketed: T0 = execution at the signal minute's closing quotes (instant: an infeasible upper bound), T1 = execution at the next minute's closing quotes (60 s late: a lower bound for a 5-10 s poller).

### 0.4 Hypotheses
**L1, cross-venue lead-lag on minutes (the main test with power).** Gap g(t) = [ln R(t) - ln M(t)] - b(t), R = reference close (Binance BTCUSDT or Bitstamp), M = CEX.IO mid at the close of minute t, b(t) = median of [ln R - ln M] over minutes t-360..t-1 (at least 180 present). Rule: if g >= theta, buy at the CEX ask, sell at the CEX bid h minutes later; if g <= -theta, sell at the bid and buy back at the ask h minutes later (the account holds both BTC and USD). One position at a time per rule. Per-trade gross = ln(exit/entry) at the touch, net = gross - 2f. Daily P&L of one lot, day-clustered t (mean of daily P&L / its standard error; days with no trade count as 0).
- Primary: R = Binance, theta = 10 bp, h = 5 min, entry T1, f = 0. Pass: IS mean > 0 with t >= 3.0, then HO mean > 0 with t >= 2.0.
- Grid: R {Binance, Bitstamp} x theta {5, 10, 20} bp x h {1, 5, 15} min x entry {T0, T1} = 36 cells (the primary is one). A secondary cell passes only with IS t >= 3.0 (Bonferroni 36 one-sided 5% = 2.99) and HO t >= 2.0. A T0 cell can only show an upper bound; it can never be called tradable.
- Descriptive: cross-correlation of 1-minute mid returns at lags -3..+3, the error-correction slope (next-minute CEX mid return on g), gap size distribution and its persistence (share of |g| >= 10 bp minutes still >= 5 bp one minute later).

**L2, lead-lag in seconds, historical (descriptive, 2 cells).** For each CEX.IO print at second s: d_L = ln p - ln B(s - L) - basis (B = Binance 1-s close, basis = trailing 1-hour median of d_0, exclusive). L* = argmin over L in {0, 1, 2, 3, 5, 10, 20, 30, 60} s of median |d_L|, per day, IS and HO. And the catch-up: after a Binance 10-s move of at least 5 bp, the share of it that the next CEX.IO print has absorbed, by delay.

**L3, lead-lag in seconds, live (descriptive + a small test).** CEX mid from the reconstructed websocket book (seqId continuity checked, compared with the REST book). Cross-correlation of 5-s mid returns at lags -60..+60 s against Bitstamp (S13, S15) and Binance (S13); gap half-life. Poll simulation: every P in {5, 10} s the bot sees the reference mid (last Bitstamp ticker received by then; Binance 1-s close of the previous second) and the CEX book; if |g| >= theta it takes the CEX touch 1.5 s later; it exits H s after the decision, again 1.5 s after that decision, at the touch. theta {3, 5, 10} bp x H {10, 30, 60} s x P {5, 10} = 18 cells per reference (Bitstamp, Binance) = 36 cells. Live primary: Bitstamp, P = 5, theta = 5, H = 30: mean net per trade > 0 on S13 and on S15 (no significance claim is possible with about 2 hours).

**O, CEX.IO order-book imbalance.** Features at each book state: OBI1 = (bid size - ask size) / sum at the touch; OBI5 = the same over 5 levels; OBI10 = the same over the depth within 10 bp of the mid. Target: CEX mid change over the next h in {5, 10, 30, 60} s. Discovery on S13: Spearman rho for 3 features x 4 horizons = 12 cells, sampled every h seconds (non-overlapping). The cell with the largest |t| on S13 is the only one tested on S15: pass = same sign, one-sided p < 0.05. Tradability (2 cells): with that feature and horizon, polling every 5 s, take the CEX touch 1.5 s after a reading at or beyond the S13 80th/20th percentile (buy above, sell below) and exit at the touch h s later; pass = mean net per trade > 0 on S15 at f = 0. Also reported: is the typical mid move over h even as large as the spread?

**F, Binance funding / premium as a daily regime filter for the core.** F_d = mean of the funding rates settled on day d; P_d = premium-index close of day d; F7, P7 = trailing 7-day means; z = (x - trailing-365-day mean) / trailing-365-day sd.
- F-pred (4 cells): z(F7) and z(P7) against the next-1-day and next-7-day Bitstamp log return; OLS with Newey-West t (lag 7); pass |t| >= 2.5 on IS (Bonferroni 4) and same sign on HO.
- F-filter (4 variants) on the spot V7 core (V7ns, the frozen V7 code through the vol_core runner, cex0 = 0% fee + 2 bp slip): F1 F7 above its trailing-365-day 90th percentile -> target x 0.5; F2 the same -> 0; F3 P7 above its 90th percentile -> x 0.5; F4 F7 below its 10th percentile -> target = max(target, 0.5). Signal of day d applies from day d+1. The variant with the best IS Sharpe is frozen; pass = one-sided paired bootstrap p < 0.0125 against V7ns on IS AND Calmar not lower, then on HO Sharpe >= V7ns and MaxDD not worse by more than 2 points. Stress at 0.10% and 0.25% reported.

### 0.5 Variant count (pre-registered)
L1 36 + L2 2 + L3 36 + O 12 + 2 + F 4 + 4 = 96 counted cells. Any later variant is added in the results.

### 0.6 Known biases stated before the run
- Minute closes of three venues are not taken at the same instant (Bitstamp/Binance close = last trade of the minute; CEX close = the quote at the end). This creates spurious "lead" at lag 1 when a venue trades rarely; T1 entry removes the look-ahead but not the asynchrony.
- Binance BTCUSDT is USDT-quoted; the trailing median basis absorbs the slow USDT/USD drift.
- The poll simulation assumes our 0.00026 BTC fills at the touch (top size is checked), no queue, no rejection, no rate-limit (CEX.IO's public REST limit is shared on this machine's IP; the bot's own key has its own budget).
- Two live hours are one regime (a quiet US evening); results there are descriptive.

### 0.7 Addendum A (written 2026-12-15 about 22:31 UTC, after the L1 IS and HO runs, before any of the data below was downloaded)
- L1 forward check on the five days after the store ends, 2026-12-10..2026-12-14 (never seen by any study): CEX.IO best-bid/ask 1-minute candles (public websocket `get_candles`), Binance BTCUSDT 1-minute klines (data.binance.vision daily files) and Bitstamp 1-minute OHLC (REST). The same frozen L1 code and the 5 cells already reported in the robustness table (Binance 10/5 = the primary, Binance 5/5, 5/15, 10/15, Bitstamp 10/15, all T1). No pass/fail (5 days); reported as "sign kept / sign lost". Variant count +5 = 101 (+ 5 x 4 robustness cells already run: sides, one-tick slippage, quarters = 121).

### 0.8 Addendum B (written 2026-12-15 about 22:33 UTC, after the S13 discovery run, before the S15 sample was analysed)
- An "ideal poller" bound for L3: poll every 1 s, execution 0.5 s after the decision (much faster than the bot), theta {3, 5} bp x H {10, 30} s, against Binance on S13 and against Bitstamp on S13 and S15. Descriptive (it shows the ceiling a faster bot would face). +12 cells: count 133.
