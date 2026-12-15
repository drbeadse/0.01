# Market making / spread capture on CEX.IO BTC-USD at 0% fees with ~100 USD

PRE_HEADER_PLACEHOLDER

Scripts and raw data: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/market_making/` (scripts/, data/, out/).

---

## 0. PRE-REGISTRATION (frozen before the historical test)

### 0.1 Questions
- Q1 (descriptive, live sample, about 90 minutes on 2026-12-13): quoted spread distribution, top-of-book size, trade arrival rate and sizes, taker side split, share of prints at the touch, fill probability of a static quote at the best bid/ask and one tick inside, and markouts of hypothetical fills (1 s, 10 s, 60 s, 5 min) against the CEX.IO mid and the Bitstamp mid.
- Q2 (historical test of the economics): is the expected edge of a resting BTC-USD quote on CEX.IO positive after adverse selection, at 0% fees, and does an inventory-controlled quoting strategy with a 100 USD account and 0.00026 BTC lots make money per day net of inventory P&L?
- Q3 (fee stress): the same at 0.10% and 0.25% per side.

### 0.2 Data
- CEX.IO public trade prints (`get_trade_history`; `side` = taker side; a taker SELL fills a resting bid, a taker BUY fills a resting ask).
- CEX.IO 1-minute `bestBid` and `bestAsk` candles (`get_candles`, OHLC of the best quotes).
- Bitstamp 1-minute closes from the local store `/home/user/0.01/BTC_Bot_Live/data/hist/btc.sqlite` (read-only) as the external reference.
- Periods (UTC): in-sample IS = 2025-06-13 00:00 to 2025-12-12 23:59 (183 days). Held-out HO = 2025-12-13 00:00 to 2026-12-12 23:59 (the last 365 days), opened ONCE, after the strategy family and the selected parameters below are frozen on IS. The 90-minute live sample is descriptive and is not used for the hypothesis tests.

### 0.3 Hypothetical fill models
- Touch / penny-in-front (P1): we always quote one tick (0.1 USD) better than the best bid and best ask (never crossing). Every taker print fills our resting order on that side first, at print price +0.1 (maker buy) or -0.1 (maker sell), for min(print amount, our remaining lot). This is the most optimistic queue position (front of the queue) but the price is honest; it ignores that a competitor may re-penny us.
- Depth quotes (D-delta): bid = M_prev x (1 - delta), ask = M_prev x (1 + delta), with M_prev = CEX.IO mid at the close of the PREVIOUS minute (no look-ahead; the quote is up to 60 s stale, which is conservative, it can be picked off). Fill only if a taker print trades strictly THROUGH our price (taker SELL at p < bid, taker BUY at p > ask), filled at our price, for min(print amount, remaining lot). delta in {5, 10, 20} bp.

### 0.4 Metrics
- Edge per fill at horizon h: maker buy at price b: (M(t+h) - b)/b; maker sell at a: (a - M(t+h))/a, in bp, where M(t+h) = CEX.IO mid at the close of the first minute ending at or after t+h. Secondary: the same with the Bitstamp close (signed Bitstamp move, i.e. the information component).
- Daily P&L of the lot strategy: sum over fills of qty x price x edge. Inference by days (day-clustered t-statistic of the daily mean), not by fills.
- Inventory strategy (A-S style, Hummingbot-like): account 100 USD, start 50% BTC; lot 0.00026 BTC; reservation price r = M_prev x (1 - k_inv x x), x = (q - q_target)/lot in lots, q_target = 50% of equity in BTC; half-spread = max(delta_min, 1 tick); no quote on a side that would breach q >= 0 or cash >= 0; one lot per side at a time, re-quoted every minute (historical). Report daily mean P&L in USD and % of equity, P&L in EXCESS of a static 50% BTC holding (to strip BTC's own move), max drawdown, inventory range, fills per day.
- Fees: 0% (measured), and stress at 0.10% and 0.25% per side charged on every fill.

### 0.5 Hypotheses and thresholds
- H1 (primary, one test): P1 touch quoting, h = 5 min, CEX.IO mid, 0% fee: mean daily P&L > 0 with day-clustered t >= 2.5 on IS, AND then on HO (opened once) t >= 2.0.
- H1 secondary family: placements {P1, D5, D10, D20} x horizons {1, 5, 15, 60 min} = 16 cells (one is the primary). A secondary cell counts as positive only with |t| >= 3.0 (Bonferroni for 16 at one-sided 5% is about 2.73; rounded up).
- H2: inventory strategy grid on IS: delta_min in {touch (P1), 5, 10, 20 bp} x k_inv in {0, 1, 3 bp per lot} = 12 variants. The variant with the best IS mean daily EXCESS P&L is frozen and run once on HO. Pass = HO mean daily excess P&L > 0 with t >= 2.0 at 0% fee. Also reported: the same frozen variant at 0.10% and 0.25%.
- Variant count so far: 16 (H1 family) + 12 (H2 grid) = 28 pre-registered. Any later variant is added to the count in section 7.
- Failure is reported as clearly as success. If H1 fails, the conclusion is "no positive spread-capture edge at the touch after adverse selection", whatever the live sample looks like.

### 0.6 Known biases (stated before the run)
- P1 assumes front-of-queue at a new price level and that takers would still trade with us; a pegged liquidity provider may re-penny. Optimistic.
- Trade prints are historical: had our order been there, the counterparty and the competitor reaction could differ. Optimistic for fills.
- 1-minute mid resolution blurs the markout horizon by up to a minute.
- D-delta quotes are up to 60 s stale. Pessimistic (pick-off) for D-delta.

---

### 0.7 Amendment A (written 2026-12-13 ~22:12 UTC, still before any historical outcome was computed)
Reason: CEX.IO's public limit is 100 points per minute per IP, and the session's egress IP is evidently shared: almost every minute the budget was already used up within the first 3 seconds (HTTP 429), so only about 1-3 calls per minute got through. The trade-history endpoint also caps a page at 1,000 trades even when pageSize is larger. Downloading 548 days of trades plus 1-minute candles would have taken about 4 hours. The scope was therefore cut BEFORE looking at any outcome:
- IS = 2025-06-13..2025-06-28 (16 days, already downloaded) + 2025-10-13..2025-12-12 (61 days) = 77 days. The full 183-day IS 1-minute candles were downloaded and are used for the descriptive spread statistics.
- HO = seven 10-day blocks spread over the last 365 days, fixed now: 2025-12-13, 2026-02-12, 2026-04-14, 2026-06-14, 2026-08-14, 2026-10-14 (every 61 days), plus the most recent block 2026-12-03..2026-12-12 = 70 held-out days. They are still opened once.
- Added descriptive check (not a hypothesis test, 4 more cells): markouts of CEX.IO taker prints at 1 s, 10 s, 60 s and 300 s against Binance BTCUSDT 1-second closes (data.binance.vision), IS days 2025-11-29..2025-12-12, to measure the information content of CEX.IO taker flow at horizons the 1-minute candles cannot resolve.
- Variant count: 28 + 4 = 32.

### 0.8 Amendment B (written 2026-12-13 ~22:16 UTC, before any held-out data was downloaded or any further in-sample outcome was computed)
The shared IP budget allows only about one trade page (1,000 prints) per minute; October 2025 alone has about 2,000-3,000 prints per day. To finish in time:
- HO = the FIRST 5 days of each of the seven pre-specified blocks (2026-12-03, 2025-12-13, 2026-02-12, 2026-04-14, 2026-06-14, 2026-08-14, 2026-10-14) = 35 held-out days. HO is downloaded first and not analysed until the IS selection is frozen.
- IS = 2025-06-13..2025-06-28 (16 days) + 2025-10-13 onward up to the day reached when the download is stopped at about 23:40 UTC (a time rule, not a results rule). The only IS outcomes seen so far are a debugging run on the 16 June days (section 3.1), which is reported.

### 0.9 Amendment C (written 2026-12-13 ~22:25 UTC, after an EXPLORATORY run on the 16 June IS days and before any other IS day or any HO day was evaluated with it)
The pre-registered depth quotes (D-delta) use a 1-minute-old CEX.IO mid, so they can only show what a SLOW quoter gets. A quick exploratory run on June (section 3.3) repriced quotes every second from a fast external reference instead: Binance BTCUSDT 1-second close, 2 s old (latency), times a trailing 6-hour median of the CEX-print / Binance ratio (basis), with no look-ahead. That run gave positive markouts at 2-10 bp depth. The 12 cells of that run (4 depths x 3 horizons) are counted. To confirm or kill it, two hypotheses are added NOW:
- H3a: fast-reference quote at delta = 5 bp, horizon 60 s, daily P&L of a 0.00026 BTC lot > 0 with day-clustered t >= 2.0 on the full IS and then on HO (opened once).
- H3: full account simulation of fast-reference quoting (100 USD, 50% BTC start, lot 0.00026 BTC, constraints q >= 0 and cash >= 0, inventory skew r = R x (1 - k_inv x x)), grid delta in {2, 5, 10} bp x k_inv in {0, 2} bp per lot = 6 variants. The best variant by IS mean daily excess over the static 50% BTC hold at 0% fee is frozen and run once on HO. Pass = HO mean daily excess > 0 with t >= 2.0 at 0% fee. Fee stress at 0.10% and 0.25% is also reported.
- Data: Binance 1 s klines downloaded for every IS and HO day used.
- Variant count: 36 + 12 + 6 = 54.

### 0.10 Amendment D (written 2026-12-13 ~22:23 UTC, before any held-out day was analysed and with only the 16 June IS days evaluated)
CEX.IO's public WEBSOCKET answers the same `get_trade_history` / `get_candles` requests without the HTTP 429 that the shared REST budget produced. A downloader over the websocket at 50 requests per minute fetches the full periods in about 15 minutes. Amendments A and B, which only sub-sampled because of the REST limit, are therefore WITHDRAWN. The test reverts to the ORIGINAL periods of section 0.2: IS = 2025-06-13..2025-12-12 (183 days), HO = 2025-12-13..2026-12-12 (365 days, opened once). Amendment C (H3a/H3, fast-reference quoting) stays. Its Binance 1 s data is available only for the IS days 2025-06-13..06-28 and 2025-10-13..12-12 and the 35 HO days of amendment B. H3a/H3 are therefore evaluated on exactly those days: IS 77 days, HO 35 days. That set was fixed before any of those days was run.

### 0.11 Frozen choices before opening HO (written 2026-12-13 ~22:35 UTC; IS results are in section 3)
- H1 primary already FAILS at the IS stage (t = -9.5; it needed t >= 2.5). HO is still run once and reported.
- H2 frozen variant (best IS mean daily excess, though negative): delta_min = 20 bp, k_inv = 1 bp per lot, stale-minute quoting.
- H3 frozen variant: fast reference, delta = 5 bp, k_inv = 2 bp per lot.
- H3a: delta = 5 bp, h = 60 s (as pre-registered).
- Amendment E (added now, before HO): the IS check showed that the Binance-based mark flatters the edge (5.1 bp) compared with the venue-realizable CEX.IO 1-minute mid (2.5 bp at 5 min). It also showed that about 62% of the "fills" were quotes priced through the previous minute's CEX.IO touch, i.e. closer to taking a dislocated quote than to market making. A "real" HO pass of H3a/H3 therefore ALSO requires the edge against the CEX.IO mid at 5 min to be > 0 with day-clustered t >= 2.0 on HO. The robustness script (`h3a_check.py`) and its HO run add 1 cell. Variant count: 55.

### 0.12 Amendment F (written 2026-12-13 ~22:37 UTC, before ANY held-out day was analysed for any hypothesis)
The full 365-day HO cannot be downloaded in time: from January 2026 CEX.IO prints 15,000-25,000 trades per day, about 15-25 pages a day, and the full year would take about 2.5 hours even over the websocket. The HO sample for ALL hypotheses (H1, H2, H3a, H3) is therefore the 35 days of amendment B, fixed before any HO analysis: the first five days of the blocks starting 2025-12-13, 2026-02-12, 2026-04-14, 2026-06-14, 2026-08-14, 2026-10-14 and 2026-12-03. HO is opened once, on these days only. IS stays the full 183 days for H1/H2 and the 77 Binance days for H3a/H3.


---

## R2-0. RUN 2 PRE-REGISTRATION (written 2026-12-15, about 22:06 UTC, before any Run-2 outcome was computed)

Context. Run 1 (2026-12-13) ran the pre-registered tests of section 0 and opened 35 held-out (HO) days. Its write-up was never assembled into this file; it is assembled below, unchanged except for formatting. Run 2 adds three things and changes nothing in Run 1's frozen rules.

Data-integrity check done BEFORE this pre-registration (not an outcome test): the meaning of CEX.IO's trade `side`. On 2025-08-01..10 and 2025-11-01..10, SELL prints sat a median 1.07 / 3.36 bp BELOW the minute-open mid and BUY prints 0.22 / 1.84 bp ABOVE it; 99.6-99.8% of SELL prints were at or below the minute's best-bid high. `side` is the TAKER side, as Run 1 assumed (script `run2/scripts/sidecheck.py`).

### R2-L. Live sample 2 (descriptive; no pass/fail)
- Collected 2026-12-15 from about 22:03:30 UTC for 65 minutes (a Tuesday, 17:03 New York time). CEX.IO public websocket (book snapshot + increments, every trade), CEX.IO REST book every 5 s (cross-check), Bitstamp REST ticker every 1 s, Bitstamp REST book every 3 s and trades every 20 s (Bitstamp's websocket host is blocked by the session proxy).
- Measures: quoted spread distribution (ticks, bp), top-of-book size, depth within 1/5/10/20 bp, wide-spread episodes, trade arrival rate and sizes, taker side split, share of prints at the best price, fill probability of a static quote placed every 5 s at the best bid/ask (back of the visible queue) and one tick inside (front of a new level; not possible when the spread is 1 tick) at 10/60/300 s, and maker markouts at 1/10/60/300 s against the CEX.IO mid and the Bitstamp mid, for actual prints and for hypothetical fills.
- Quoting simulation on the sample (100 USD account, 50% BTC start, lot 0.00026 BTC, q >= 0 and cash >= 0):
  - reference: (a) CEX.IO mid; (b) Bitstamp mid x trailing 10-minute median CEX/Bitstamp basis (the fastest external reference reachable here);
  - half-spread: join the touch, 2, 5, 10, 20 bp, never crossing the visible opposite touch (post-only emulated);
  - inventory skew k_inv in {0, 2} bp per lot (A-S style reservation price);
  - re-quote every 2 s; a new quote is live 1 s after the decision (latency);
  - fills, conservative queue: a print fills us only after the visible size that was ahead of us at our price has traded (cancels never move us forward); a print through our price fills us; when the opposite touch moves to or through our resting price we are filled at our price (pick-off);
  - fees 0%, 0.10%, 0.25% per side. Output: P&L vs the static 50% hold, per hour and scaled per day, fills, inventory range, drawdown, 60 s markout per fill.
  - 2 x 5 x 2 = 20 variants. Descriptive only: one hour cannot test anything; no variant is "selected".

### R2-H. HO-2: an extension of the held-out confirmation on days never opened
- Today's held-out window is the last 365 days, 2025-12-15..2026-12-14. Run 1 opened 35 of them (five-day blocks). HO-2 = every 8th day from 2025-12-19 to 2026-12-11 that is not one of Run 1's 35 days, plus the two complete days after Run 1 (2026-12-13, 2026-12-14): 43 days, listed in `run2/ho2_days.txt` (weekdays balanced: 6-7 of each). Opened once.
- Only Run 1's frozen rules are run. No new selection on HO-2.
  - T1 = H1 primary (penny-in-front touch quote, edge at 5 min vs CEX.IO 1-minute mid, daily P&L of a 0.00026 BTC lot). Pass: mean > 0 with day-clustered t >= 2.3.
  - T2 = H3 frozen (fast reference Binance(t-2 s) x 6 h basis, delta 5 bp, k_inv 2 bp/lot, 100 USD account). Pass needs BOTH (i) mean daily excess over the 50% hold > 0 with t >= 2.3, AND (ii) the amendment-E realizable check: edge of the same 5 bp fills against the CEX.IO mid at 5 min > 0 with t >= 2.3.
  - t >= 2.3 is Bonferroni for 2 confirmations at one-sided 2.5% (2.24, rounded up).
  - Also reported, not tested: the share of T2 fills whose price crossed the previous-minute CEX.IO touch, per-day prints, spreads, fee stress at 0.10% and 0.25%, and the pooled 35 + 43 = 78 HO days.
- If T2 fails, the fast-reference lead is closed for good at this venue and account size.

### R2-C. Variant count
Run 1: 55 counted (about 60 with sensitivity runs). Run 2 adds 20 live simulation variants + 2 HO-2 confirmations = 77 counted.

### R2-A. Amendment (written 2026-12-15, about 22:20 UTC, after T1/T2 on HO-2 and before any data of the days below was downloaded)
Observation that motivates it (from days already opened): the touch edge turned POSITIVE on the most recent opened days. It was +4.02 bp in Run 1's 2026-12-03 block and +2.5 bp (notional-weighted) on HO-2's last four days (2026-11-20, 11-28, 12-13, 12-14). Meanwhile flow fell to about 330 prints and 3.4 BTC a day. Hypothesis: the round-lot latency arbitrageurs have left and the remaining flow is retail, as in June 2025.
- R2-H3 test days: the 21 days from 2026-11-15 to 2026-12-12 that neither Run 1 nor HO-2 opened (2026-11-15..19, 11-21..27, 11-29..12-02, 12-08..12-12). Opened once.
- Primary: P1 touch, edge at 5 min against the CEX.IO mid, daily P&L of a 0.00026 BTC lot > 0 with day-clustered t >= 2.4 (Bonferroni for 3 Run-2 tests).
- Mechanism check (reported, not tested): Binance BTCUSDT move in the maker's direction from 30 s to 1 s before each CEX.IO taker event (Run 1: -3.35 bp IS, -1.94 bp HO); share of round-lot events; prints and BTC per day.
- Whatever the result, P1 is the optimistic front-of-queue model. The live simulation with a conservative queue decides whether a positive touch edge is reachable by a newcomer behind the pegged liquidity provider.
- Variant count: 77 + 1 = 78.
