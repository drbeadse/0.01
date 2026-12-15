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
