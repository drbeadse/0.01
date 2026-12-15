# Market making / spread capture on CEX.IO BTC-USD at 0% fees with about 100 USD

**Status: DONE.**
- **Run 1 (2026-12-13):** pre-registered tests H1, H2, H3a and H3 on 183 in-sample days and 35 held-out days, plus a live sample on a Sunday evening.
- **Run 2 (2026-12-15)** adds:
  - a second live sample on a Tuesday evening, with a conservative-queue quoting simulation;
  - HO-2, the frozen rules on 43 never-opened held-out days;
  - R2-H3, the "arbitrageurs have left" test on 21 never-opened days;
  - a mechanism study of the November 2026 regime change;
  - a literature update.
- Run 1's write-up was never assembled into this file before; it is included below unchanged except for headings.
- Every pre-registration is reproduced verbatim, with the time it was written.

Files:
- Scripts, raw data and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/market_making/`, with Run 1 in `scripts/`, `data/` and `out/`, and Run 2 in `run2/scripts/`, `run2/data/` and `run2/out/`.
- Run 1 main scripts: `collect_ws.py`, `collect_rest.py`, `dl_ws.py`, `hist_test.py` (H1), `hist_sim.py` (H2), `fastquote2.py` (H3a), `fastsim.py` (H3), `h3a_check.py`, `preprint.py`.
- Run 2 main scripts:
  - `run2/scripts/collect.py` (live collector);
  - `live2.py` (live analysis and simulation) and `simtable.py`;
  - `xcheck.py` (websocket book against REST snapshots) and `sidecheck.py` (meaning of the trade side);
  - `dl_ho2.py` (history over the public websocket and Binance 1 s klines);
  - `run_ho2_t1.py` and `run_days_t1.py` (T1 / R2-H3);
  - `fastsim_r2.py` and `h3a_check_r2.py` (T2);
  - `preprint_r2.py` (mechanism) and `late_account.py` (exploratory).

## TL;DR (עברית)

**תשובה: לא.** market making ולכידת ספרד ב-CEX.IO BTC-USD עם כ-100$ אינם כדאיים, גם בעמלה של 0%. אסור להפעיל את זה בכסף אמיתי.

זה נבדק בשתי ריצות:
- 183 ימי in-sample;
- 99 ימי held-out מתוך השנה האחרונה, כל יום נפתח פעם אחת בלבד;
- שתי שעות של נתונים חיים.

**ההוכחות:**
- **ציטוט ב-touch מפסיד אחרי adverse selection.** ב-43 ימי held-out חדשים (HO-2): 1.34- נקודות בסיס למילוי ו-5.47$- ליום ללוט (t=-3.1). ב-78 ימי ה-HO המאוחדים: t=-4.0. ציטוט לעומק מפסיד 11-18 נקודות בסיס למילוי.
- **מנגנון ההפסד:** עד אמצע נובמבר 2026, ה-takers ב-CEX.IO היו ארביטרז'רים מהירים. Binance זז נגד ה-maker ב-30 השניות שלפני כל עסקה: בין 0.35- ל-2.4- נקודות בסיס בכל רבעון של 2026, ועד 8.5- בעסקאות round-lot באמצע נובמבר.
- **ה"ליד" של ציטוט לפי מחיר ייחוס מהיר נכשל שוב.** בדיקת המחיר שאפשר באמת לממש נכשלה ב-HO-2 (t=1.54). 79% מה"מילויים" שלו הם בעצם עסקאות taker נגד ציטוט שלא התעדכן, והמילויים הפסיביים באמת מפסידים 2.7 נקודות בסיס כל אחד.
- **בדגימה החיה, עם הנחת תור שמרנית, כל וריאנט שנסחר הפסיד או יצא אפס.** הבדיקה כללה A-S/Hummingbot-like, הטיית מלאי, הצטרפות ל-touch ו-2 עד 20 נקודות בסיס, מול mid של CEX ומול Bitstamp. 93-100% מהמילויים היו "pick-off", כלומר המחיר עבר דרך הפקודה, עם markout של 0.8- עד 6.9- נקודות בסיס ב-60 שניות. עסקאות אמיתיות כמעט לא מגיעות לפקודה של מצטרף חדש.

**מה השתנה בנובמבר 2026 (תגלית חדשה):**
- בסביבות 21.11.2026 הארביטרז'רים עזבו. ה-adverse selection נעלם, ו-round lots כמעט נעלמו.
- הנפח קרס לכ-3 BTC ביום, כ-336 עסקאות.
- ה-touch הפך לחיובי: 1.8+ נקודות בסיס, אבל רק בניתוח post hoc ובמודל אופטימי של ראש התור. ההשערה שנרשמה מראש (R2-H3) נכשלה, כי החלון כלל את ימי השיא של הארביטראז'.
- **התקרה זעירה.** גם אם היינו הצד השני של כל עסקה בבורסה, ההכנסה ברוטו היא עד 0.53$ ליום בספרד המצוטט, ו-1.16$ ליום ב-5 נקודות בסיס. סימולציית חשבון אופטימית הרוויחה 0.28$+ ליום (t=1.66), שאינו מובהק.
- בשעה החיה, ספק הנזילות המקובע "קפא" 10-22 נקודות בסיס מעל Bitstamp במשך 19 דקות.

**עמלות:** כל עמלה הופכת הכול לשלילי.
- ב-0.10%: מ-0.5$- עד 2.3$- ליום לחשבון, ועשרות דולרים ליום בווריאנטים התכופים.
- ב-0.25%: מ-0.9$- עד 7$- ליום.

**מה כן לעשות:**
1. להשתמש ב-0% עמלה בביצוע של V7: taker מיידי כשהספרד הוא 1-2 ticks, וחלון maker קצר כשהספרד רחב.
2. לא לבנות MM.
3. אם רוצים להשאיר אופציה פתוחה, להריץ מצטט-צל בלי הון, עם כלל מעבר שנרשם מראש ל-30 יום (סעיף 6).

## TL;DR (English)

**Verdict: NO.** Passive market making / spread capture on CEX.IO BTC-USD with about 100 USD is not viable, even at the measured 0% fees. Do not deploy it with real money. Evidence from two runs: 183 in-sample days, 99 held-out days from the last 365 (each opened once), and two live hours.

- **Touch quoting loses after adverse selection.**
  - On 43 never-opened held-out days (HO-2): -1.34 bp per fill, -5.47 USD/day per lot (t -3.08).
  - Pooled 78 HO days: t -4.04.
  - Depth quotes (5-20 bp from a minute-old mid): -11 to -18 bp per fill.
  - Every pre-registered test failed: H1, H2, T1 and R2-H3 outright. H3a, H3 and T2 passed their nominal thresholds but failed the pre-registered realizable-price check.
- **The mechanism is latency arbitrage, and it peaked in November.**
  - Binance moved against the maker in the 30 s before CEX.IO taker events in every 2026 quarter: -1.8, -2.4, -1.1 and -0.35 bp.
  - It peaked at -4.1 bp (round lots -8.5 bp) on 2026-11-15..19.
- **The fast-reference "lead" is closed.**
  - Its nominal account P&L passed again (+1.17 USD/day, t 4.1), but the pre-registered realizable check failed again (+1.26 bp, t 1.54).
  - 79% of its "maker fills" were quotes priced through a stale CEX.IO touch, i.e. taker trades. Its genuinely passive fills lose 2.7 bp each.
- **Live, with a conservative queue, nothing earns.**
  - Tested: 20 A-S/Hummingbot-like variants on two samples: join or 2-20 bp, inventory skew 0 or 2 bp per lot, CEX-mid or Bitstamp reference, 2 s refresh and 1 s latency.
  - Every variant with fills lost against the 50% hold or was flat. A few small Run 1 gains came from inventory moves, with negative per-fill markouts.
  - 93-100% of fills were pick-offs (the price running through the quote), with 60 s markouts of -0.8 to -6.9 bp.
  - Real prints reached a newcomer's quote 0-2 times in 155 minutes. The venue printed about 10 trades and about 1,000 USD an hour.
- **New: the November 2026 regime change.**
  - Around 2026-11-21 the arbitrageurs left: the pre-print move is -0.10 bp and round lots are 1.4% of events.
  - Volume collapsed to about 3 BTC (about 140k USD) a day.
  - Touch markouts turned positive: +1.8 bp, but post hoc and under the optimistic front-of-queue model. The pre-registered R2-H3 failed because its window included the last arbitrage days.
  - The ceiling is tiny. Being the counterparty of every taker event would pay at most 0.53 USD/day gross at the quoted half-spread, or 1.16 at 5 bp. The optimistic account model makes +0.28 USD/day (t 1.66, not significant). Quotes from a stale mid lose (-0.47 USD/day).
  - Live, the pegged LP froze 10-22 bp above Bitstamp for 19 of 65 minutes, and nobody arbitraged it.
- **Fees.** Every variant turns negative at 0.10%: -0.5 to -2.3 USD/day for the account models, tens of USD/day for high-turnover quoting. At 0.25%: -0.9 to -7 USD/day.
- **Implications.**
  - Keep the 0% fee as an EXECUTION advantage for V7/core: take at 1-2 ticks; when the spread is wide, use a short-lived inside limit, then take.
  - Do not build MM.
  - At most, run a zero-capital shadow quoter with a pre-registered 30-day pass rule (section 6).

---

# PRE-REGISTRATIONS (verbatim, as written before the tests)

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

---

# RESULTS

## 1. What the venue looks like now: two live samples

### 1.1 Run 2 live sample (Tuesday 2026-12-15, 22:03:30-23:08:30 UTC = 17:03-18:08 New York)

**Data and integrity.**
- CEX.IO public websocket: 3,881 book increments (about 1 per second) and 0 sequence gaps over 3 snapshots, i.e. 2 reconnects.
- The websocket book matched 778 REST snapshots taken every 5 s: best bid 96%, best ask 95%, and both within 3 updates 99.7%.
- Trades: 10 prints on the websocket. A trade-history query for the same window afterwards returned the same 10, so none were missed.
- Bitstamp: REST ticker every 1 s (3,900 ticks). Bitstamp's websocket host is blocked by the session proxy.
- Polling stayed within CEX.IO's public limit: one REST book call every 5 s, plus the websocket.
- The Run 1 sample is re-analysed with the same Run 2 code for comparison. Its window is 90 minutes here, against 64.5 minutes in Run 1's own table (section 1.2).

| Measure | Run 2, Tue 2026-12-15 (65 min) | Run 1 re-analysed, Sun 2026-12-13 (90 min) |
|---|---|---|
| Quoted spread in ticks of 0.1 USD (5/25/50/75/90/95th pct, 1 s grid) | 1 / 1 / **60** / 119 / 236 / 323 | 1 / 1 / 1 / 192 / 193 / 205 |
| Quoted spread in bp (median / 90th pct / mean) | 1.33 / 5.21 / 1.81 | 0.02 / 4.03 / 1.46 |
| Share of time at 1 tick | **38%** | 60% |
| Spread between the 2nd levels (median) | 7.5 bp | 12.5 bp |
| Top-of-book size, BTC (10/50/90th pct), bid | 0.015 / 0.019 / 0.067 | 0.048 / 0.053 / 0.067 |
| Top-of-book size, BTC (10/50/90th pct), ask | 0.018 / 0.062 / **13.4** | 0.011 / 0.011 / 0.61 |
| Most frequent top order | bid 0.04763757 BTC (999 of 3,897 s); bid 0.06651316 (453 s) | bid 0.06673475 (1,244 s); ask 0.01054418 (3,675 s) |
| Median depth within 1 / 5 / 10 / 20 bp of mid, bid (BTC) | 0.016 / 0.32 / 0.52 / 0.90 | 0.053 / 0.054 / 1.50 / 1.92 |
| Median depth within 1 / 5 / 10 / 20 bp of mid, ask (BTC) | 0.054 / 0.11 / 1.90 / 1.90 | 0.011 / 0.61 / 0.61 / 1.64 |
| Wide-spread (> 1 tick) episodes | 81 per hour; median 10 s, 90th pct 59 s | 188 per hour; median 1 s, 90th pct 3 s |
| Touch price changes per minute (bid / ask) | 12.6 / 15.3 | 16.2 / 15.8 |
| CEX.IO mid minus Bitstamp mid, bp (5/25/50/75/95th pct) | 0.3 / 1.0 / 2.2 / **13.2 / 19.3** | -3.9 / -2.8 / -2.0 / 0.0 / 0.5 |
| corr(Bitstamp 1 s return, CEX.IO return L s later), L = -1 / 0 / +1 / +2 | 0.14 / 0.41 / 0.24 / 0.05 | 0.34 / 0.33 / 0.11 / 0.01 |
| After a Bitstamp 5 s move of at least 3 bp (n), CEX.IO moves the same way by... | n 124 (mean 4.4 bp): 1.9 bp in 5 s, 3.0 in 30 s, 4.9 in 125 s | n 126 (4.2 bp): 3.5 / 4.1 / 4.1 bp |
| Trade prints | **10 in 65 min (9.2 per hour)**, 0.023 BTC = 1,042 USD in total | 10 in 90 min (6.7 per hour), 0.019 BTC = 910 USD |
| Print size, BTC (10/25/50/75/90th pct) | 0.000004 / 0.00007 / 0.00056 / 0.0013 / 0.0034 | 0.00001 / 0.0001 / 0.00056 / 0.0019 / 0.0037 |
| Prints of at least one 0.00026 BTC lot | 50% | 70% |
| Taker side, BUY share | 80% | 20% |
| Prints at the best price / through it | 100% / 0% | 100% / 0% |
| Bitstamp move 30 s before a print, maker direction | -1.46 bp (n 10) | -1.62 bp (n 10) |
| Maker markout of the actual prints vs CEX.IO mid at 1 s / 10 s / 60 s / 300 s (bp) | **+1.45 / +2.68 / +3.72 / +0.51** (se 0.5 / 1.1 / 1.7 / 8.3) | +0.21 / +0.74 / +2.99 / +2.10 |
| Bitstamp move after the prints, maker direction, same horizons (bp) | -0.35 / +1.36 / +0.61 / -6.16 | +0.01 / +0.32 / +1.61 / +1.15 |

**Static quotes placed every 5 s, never repriced.** "Join" = at the best price, behind the whole visible queue. "Inside" = one tick better, at the front of a new level; that is impossible when the spread is 1 tick (586 of 1,556 placements in Run 2). A fill is a print through our price, a print after the queue ahead has traded, or a pick-off: the opposite touch reaching our price.

| Run 2 | Join: fill prob 10 s / 60 s / 300 s | of which by prints | Join markout vs CEX.IO mid at 1 / 10 / 60 / 300 s (bp) | Inside: fill prob 10 / 60 / 300 s | Inside markout 1 / 10 / 60 / 300 s (bp) |
|---|---|---|---|---|---|
| Value | 12.9% / 35.9% / 58.5% | 0% / 0.5% / 0.7% | **-2.3 / -3.0 / -4.0 / -8.1** (Bitstamp move: -1.2 / -1.9 / -2.9 / -6.9) | 23.1% / 54.0% / 77.3% | **-1.6 / -2.2 / -2.9 / -5.1** (Bitstamp: -1.4 / -2.0 / -2.9 / -5.3) |
| Run 1 re-analysed | 28.0% / 65.9% / 82.8%, prints 0-0.2% | | -2.3 / -2.1 / -2.3 / -2.2 | 23.8% / 57.7% / 78.3% | -1.8 / -2.0 / -2.2 / -1.9 |

**What the live hour shows.**
- **The pegged liquidity provider sometimes freezes away from the market.**
  - From 22:03 to 22:20, and again from 23:03, the touch was a static 1-tick pair: bid 45,201.5 (0.0476 BTC) against an ask 45,201.6 with **7-13 BTC**. It sat 10-22 bp ABOVE Bitstamp, while the second levels tracked Bitstamp.
  - For 29% of the hour (19 minutes) the best bid was at least 10 bp above the Bitstamp mid.
  - The only prints in that time were retail BUYS at the frozen ask, about 20 bp above fair. Nobody sold into the premium bid, which was worth about 3.7 USD against the Bitstamp mid. Whether that bid was executable was not tested.
  - This fits the historical finding that the arbitrageurs left in November 2026.
- **Between 22:21 and 23:00 the LP was absent.**
  - The book tracked Bitstamp within 1-3 bp, with a 1-7 bp spread.
  - BTC fell about 0.9% (45,290 to 44,890) in 15 minutes, and every resting bid was run over.
  - CEX.IO lags Bitstamp by seconds: after a 4.4 bp Bitstamp move, it had made 1.9 bp of it after 5 s and all of it after about 2 minutes.
- **Prints do not reach a newcomer's quote.**
  - Fills of joining quotes came almost entirely from pick-offs: 98.6-100% of join fills. Prints filled only 0-0.7% of join quotes.
  - Those fills were adverse at every horizon (-2 to -8 bp).
  - The 10 actual prints had POSITIVE maker markouts (+1.5 to +3.7 bp up to 60 s; tiny n). That is consistent with retail flow and no arbitrageurs, but the venue printed only about 1,000 USD in the hour.

### 1.2 Run 1 live sample (Sunday 2026-12-13, kept as written then)

Collected 21:56-23:01 UTC (64.5 min) from the CEX.IO public websocket. The order book is a snapshot plus about 1 increment per second, with 0 sequence gaps. Trades come from the websocket plus a REST poll every 60 s. The reference is the Bitstamp REST ticker, polled every 1 s (Bitstamp's websocket host is blocked here). Polling stayed within the documented public limit of 100 points/min.

| Measure | Value |
|---|---|
| Quoted spread, ticks of 0.1 USD (5/25/50/75/95th percentile) | 1 / 1 / 1 / 1 / 192 |
| Quoted spread, bp (median / 95th percentile / mean) | 0.021 / 4.01 / 0.39 |
| Share of time at 1 tick | 84.0% |
| Spread between the 2nd levels (median) | 12.3 bp |
| Most frequent top-of-book order | bid 0.06673475 BTC (32% of updates), ask 0.01054418 BTC (95%) |
| Median depth within 1 / 5 / 10 / 20 bp of the mid, bid | 0.0542 / 0.059 / 1.95 / 2.10 BTC |
| Median depth within 1 / 5 / 10 / 20 bp of the mid, ask | 0.0105 / 0.606 / 0.62 / 1.64 BTC |
| Wide-spread (>1 tick) episodes | 283 (263 per hour); duration median 1 s, 90th percentile 4 s |
| Best-bid price changes | 9.9 per minute; median size 1.03 bp |
| CEX.IO mid minus Bitstamp mid (25th / 50th / 75th percentile) | -3.00 / -2.35 / -2.00 bp |
| corr(Bitstamp 1 s return, CEX.IO return L s later), L = -1 / 0 / +1 / +2 | 0.28 / 0.30 / 0.09 / 0.04 (5 s buckets: 0 s 0.66, +5 s 0.11) |
| Trade prints | 9 (8.4 per hour), 0.0162 BTC in total |
| Print size, BTC (10th / 50th / 90th percentile) | 0.000009 / 0.000405 / 0.003798 |
| Taker buy share | 22% |
| Prints at the touch | 9 of 9 (each SELL print was at the best bid just before it, so `side` is the taker side) |
| Maker markout of the prints at 1 s: vs CEX.IO mid / Bitstamp move (n) | 0.01 / -0.02 bp (n=9) |
| Maker markout of the prints at 10 s: vs CEX.IO mid / Bitstamp move (n) | 1.34 / 1.05 bp (n=9) |
| Maker markout of the prints at 60 s: vs CEX.IO mid / Bitstamp move (n) | 4.13 / 2.84 bp (n=9) |
| Maker markout of the prints at 300 s: vs CEX.IO mid / Bitstamp move (n) | 2.44 / 1.75 bp (n=8) |
| Static quote fill probability, join the touch (10 s / 60 s / 300 s / 900 s) | 0.2% / 3.3% / 16.3% / 42.6% |
| Static quote fill probability, one tick inside (same horizons) | 0.9% / 4.2% / 17.2% / 43.4% |

Notes:
- "One tick inside" equals the touch whenever the spread is 1 tick: a bid one tick better would cross the ask.
- The static fills are almost all cases where the touch moved through a stale quote, not cases where a taker reached the back of the queue.

**Live quoting simulation.** The model:
- account 100 USD, 50% BTC at the start, lot 0.00026 BTC;
- re-quote every 2 s, with orders live 1 s after the decision;
- fills when a print trades through our price or exhausts the visible queue ahead of us;
- PICK-OFF fills when the opposite touch moves through a resting order. This is the upper bound of stale-quote exposure: a pegged LP re-quoting, or an arbitrageur, would trade against it.

| Quote | Fills: print / pick-off | Excess vs hold, USD (per day) | 60 s markout per fill |
|---|---|---|---|
| join touch | 0 / 230 | -0.626 (-13.99) | -2.23 bp |
| 5 bp | 0 / 3 | 0.023 (0.51) | -1.74 bp |
| 10 bp | 0 / 0 | 0.000 (0.00) | - |
| 20 bp | 0 / 0 | 0.000 (0.00) | - |

In 64 minutes, joining the touch would have been filled 0 times by prints and 230 times by pick-offs (upper bound), at -2.23 bp after 60 s. That is -0.63 USD in 64 minutes against the hold. The 5-20 bp quotes got 3 fills in total. Right now the venue is too thin for any quote to earn money, and the only fills on offer are the adverse ones.

### 1.3 Quoting simulation with a conservative queue (Run 2 code, pre-registered in R2-L; both live samples)
**Model.**
- Account: 100 USD, 50% BTC at the start, lot 0.00026 BTC, q >= 0 and cash >= 0, one order per side.
- Re-quote every 2 s; a new price goes live 1 s after the decision. An unchanged price keeps its queue place, as with Hummingbot's order-refresh tolerance.
- Post-only is emulated: no quote that would cross the visible opposite touch.
- Reference:
  - "CEX mid";
  - "Bitstamp x basis" (1 s REST Bitstamp mid times the trailing 10-minute median of the CEX/Bitstamp ratio).
- Quote:
  - "join touch" = the best price, but never through the reservation price;
  - "delta bp" = the reservation price +/- delta.
- Inventory skew (A-S style reservation price): r = ref x (1 - k_inv x (q - q_target)/lot), with k_inv in bp per lot.
- Fills:
  - a print trading through our price;
  - a print at our price only after the visible size ahead of us has traded (cancels never move us forward);
  - a pick-off when the opposite touch reaches our price.
- P&L is marked to the CEX.IO mid as excess over a static 50% BTC hold. "Per day" scales the sample linearly and is only an order of magnitude.
- Last column: the optimistic "prints only" model, which ignores pick-offs.

**Run 2 (65 min):**

| Reference | Quote | k_inv | Fills (prints / pick-offs) | Excess vs hold, USD in sample (scaled per day) | 60 s markout per fill (bp) | Inventory range (BTC) | Max DD of excess (USD) | At 0.10% (per day) | At 0.25% (per day) | Prints-only model, 0% (per day) |
|---|---|---|---|---|---|---|---|---|---|---|
| CEX mid | join touch | 0 | 81 (1 / 80) | -0.538 (-11.95) | -2.63 | 0.00059-0.00221 | 0.541 | -32.20 | -62.89 | +1.44 (1 fills) |
| CEX mid | join touch | 2 | 74 (1 / 73) | -0.420 (-9.32) | -2.86 | 0.00059-0.00215 | 0.422 | -28.51 | -57.20 | +1.44 (1 fills) |
| CEX mid | 2 bp | 0 | 46 (2 / 44) | -0.391 (-8.67) | -2.74 | 0.00084-0.00221 | 0.444 | -19.71 | -36.48 | +2.12 (2 fills) |
| CEX mid | 2 bp | 2 | 98 (2 / 96) | -0.299 (-6.64) | -2.56 | 0.00058-0.00188 | 0.303 | -33.17 | -68.95 | +0.27 (3 fills) |
| CEX mid | 5 bp | 0 | 14 (0 / 14) | -0.062 (-1.37) | -3.12 | 0.00111-0.00215 | 0.184 | -5.00 | -10.45 | +0.00 (0 fills) |
| CEX mid | 5 bp | 2 | 17 (0 / 17) | -0.064 (-1.41) | -4.43 | 0.00059-0.00137 | 0.070 | -5.82 | -12.43 | +0.00 (0 fills) |
| CEX mid | 10 bp | 0 | 1 (0 / 1) | -0.003 (-0.06) | -3.94 | 0.00085-0.00111 | 0.034 | -0.32 | -0.71 | +0.00 (0 fills) |
| CEX mid | 10 bp | 2 | 2 (0 / 2) | -0.016 (-0.36) | -6.91 | 0.00085-0.00111 | 0.034 | -0.87 | -1.65 | +0.00 (0 fills) |
| CEX mid | 20 bp | 0 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00111-0.00111 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| CEX mid | 20 bp | 2 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00111-0.00111 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| Bitstamp x basis | join touch | 0 | 73 (0 / 73) | -0.575 (-12.75) | -3.34 | 0.00039-0.00221 | 0.575 | -30.52 | -58.10 | +0.00 (0 fills) |
| Bitstamp x basis | join touch | 2 | 72 (0 / 72) | -0.367 (-8.14) | -3.58 | 0.00059-0.00215 | 0.375 | -27.77 | -56.76 | +0.00 (0 fills) |
| Bitstamp x basis | 2 bp | 0 | 49 (2 / 47) | -0.374 (-8.30) | -1.65 | 0.00084-0.00215 | 0.522 | -20.77 | -39.46 | +2.13 (2 fills) |
| Bitstamp x basis | 2 bp | 2 | 88 (2 / 86) | -0.215 (-4.77) | -2.96 | 0.00058-0.00215 | 0.313 | -27.08 | -59.36 | +0.27 (3 fills) |
| Bitstamp x basis | 5 bp | 0 | 12 (0 / 12) | -0.275 (-6.11) | -5.34 | 0.00111-0.00215 | 0.529 | -9.23 | -13.91 | +0.00 (0 fills) |
| Bitstamp x basis | 5 bp | 2 | 28 (2 / 26) | +0.003 (+0.06) | -1.41 | 0.00084-0.00215 | 0.142 | -7.17 | -18.08 | +0.00 (0 fills) |
| Bitstamp x basis | 10 bp | 0 | 4 (0 / 4) | -0.280 (-6.21) | +1.26 | 0.00111-0.00215 | 0.531 | -7.25 | -8.82 | +0.00 (0 fills) |
| Bitstamp x basis | 10 bp | 2 | 4 (0 / 4) | -0.091 (-2.01) | -5.44 | 0.00085-0.00137 | 0.136 | -3.05 | -4.61 | +0.00 (0 fills) |
| Bitstamp x basis | 20 bp | 0 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00111-0.00111 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| Bitstamp x basis | 20 bp | 2 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00111-0.00111 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |

**Run 1 sample (90 min, same code):**

| Reference | Quote | k_inv | Fills (prints / pick-offs) | Excess vs hold, USD in sample (scaled per day) | 60 s markout per fill (bp) | Inventory range (BTC) | Max DD of excess (USD) | At 0.10% (per day) | At 0.25% (per day) | Prints-only model, 0% (per day) |
|---|---|---|---|---|---|---|---|---|---|---|
| CEX mid | join touch | 0 | 252 (1 / 251) | -0.667 (-10.69) | -3.21 | 0.00001-0.00209 | 0.750 | -58.92 | -133.80 | -0.45 (2 fills) |
| CEX mid | join touch | 2 | 232 (1 / 231) | -0.558 (-8.93) | -2.94 | 0.00027-0.00209 | 0.606 | -54.64 | -122.99 | -0.45 (2 fills) |
| CEX mid | 2 bp | 0 | 137 (1 / 136) | -0.106 (-1.69) | -1.53 | 0.00000-0.00156 | 0.365 | -28.73 | -69.29 | -0.45 (1 fills) |
| CEX mid | 2 bp | 2 | 208 (0 / 208) | -0.568 (-9.09) | -2.14 | 0.00053-0.00183 | 0.571 | -50.52 | -114.27 | -0.45 (1 fills) |
| CEX mid | 5 bp | 0 | 14 (0 / 14) | +0.191 (+3.05) | -0.77 | 0.00053-0.00209 | 0.121 | +0.27 | -3.91 | +0.00 (0 fills) |
| CEX mid | 5 bp | 2 | 21 (0 / 21) | -0.019 (-0.30) | -3.44 | 0.00079-0.00157 | 0.048 | -4.48 | -11.58 | +0.00 (0 fills) |
| CEX mid | 10 bp | 0 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| CEX mid | 10 bp | 2 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| CEX mid | 20 bp | 0 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| CEX mid | 20 bp | 2 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| Bitstamp x basis | join touch | 0 | 248 (1 / 247) | -0.410 (-6.56) | -2.50 | 0.00000-0.00209 | 0.599 | -55.29 | -126.91 | -0.44 (1 fills) |
| Bitstamp x basis | join touch | 2 | 220 (1 / 219) | -0.575 (-9.21) | -3.01 | 0.00001-0.00183 | 0.623 | -52.44 | -117.60 | -0.44 (1 fills) |
| Bitstamp x basis | 2 bp | 0 | 107 (1 / 106) | -0.120 (-1.91) | -2.25 | 0.00000-0.00208 | 0.393 | -22.67 | -53.98 | -0.46 (1 fills) |
| Bitstamp x basis | 2 bp | 2 | 180 (0 / 180) | -0.513 (-8.21) | -2.66 | 0.00027-0.00183 | 0.516 | -43.81 | -98.03 | -0.46 (1 fills) |
| Bitstamp x basis | 5 bp | 0 | 18 (0 / 18) | +0.221 (+3.55) | -0.76 | 0.00001-0.00183 | 0.262 | -0.03 | -5.40 | +0.00 (0 fills) |
| Bitstamp x basis | 5 bp | 2 | 32 (1 / 31) | -0.094 (-1.51) | -1.74 | 0.00053-0.00157 | 0.137 | -8.30 | -18.44 | +0.00 (0 fills) |
| Bitstamp x basis | 10 bp | 0 | 1 (0 / 1) | +0.054 (+0.87) | -2.90 | 0.00079-0.00105 | 0.023 | +0.67 | +0.37 | +0.00 (0 fills) |
| Bitstamp x basis | 10 bp | 2 | 1 (0 / 1) | +0.054 (+0.87) | -2.92 | 0.00079-0.00105 | 0.023 | +0.67 | +0.37 | +0.00 (0 fills) |
| Bitstamp x basis | 20 bp | 0 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |
| Bitstamp x basis | 20 bp | 2 | 0 (0 / 0) | +0.000 (+0.00) | - | 0.00105-0.00105 | 0.000 | +0.00 | +0.00 | +0.00 (0 fills) |

Reading:
- **Run 2: every variant that trades loses against the 50% hold or is flat.** The best is +0.003 USD (Bitstamp reference, 5 bp, k_inv 2), which is zero.
- **Run 1: three variants end slightly positive** (5 bp k_inv 0 with either reference: +0.19 / +0.22 USD; Bitstamp 10 bp: +0.05 USD with 1 fill). Their per-fill markouts are negative (-0.8 bp), so the gain is the inventory's price move, not spread capture.
- **The fills are pick-offs.** Their 60 s markouts are -0.8 to -6.9 bp, except one variant at +1.3 bp on 4 fills. In 155 minutes of data a newcomer's quotes were filled by real prints 0-2 times per variant.
- **Quoting further away (10-20 bp) mostly means no fills.**
- **Inventory risk:** inventory swings between 0 and 0.0022 BTC, i.e. 0-100% of the account in BTC (start 0.0011 BTC = 50%), within an hour.
- **Fees:** at 0.10% the join/2 bp variants lose about 20-60 USD per day-equivalent, and at 0.25% about 36-134. Fees at that turnover would wipe the account in days.
- **Prints only:** only the optimistic model that ignores pick-offs shows small positive numbers (+0.3 to +2.1 USD per day-equivalent), and they rest on 1-3 fills.
- The task's A-S question, answered: a reservation-price skew of 2 bp per lot does not rescue any variant. The A-S optimal spread itself needs the fill intensity of prints at depth, and that cannot even be estimated from about 10 prints an hour.

### 1.4 The ceiling: what all of CEX.IO's flow could pay a market maker
- **Per fill.** One tick is 0.1 USD, which is 0.022 bp at 45k USD. A full 1-tick spread on a 0.00026 BTC lot is worth **0.000026 USD**. At a 5 bp half-spread, a fill earns 0.006 USD.
- **The live hour.** Suppose we had been the counterparty of EVERY print in the Run 2 hour, at the quoted half-spread, one lot per print. We would have earned **0.009 USD** gross before adverse selection, and 0.035 USD at a 5 bp half-spread. That is about 0.2-0.8 USD per day-equivalent.
- **The current regime (19 days from 2026-11-21).** Taking every taker event, about 176 a day, at the quoted half-spread earns at most **0.53 USD/day gross**, and **1.16 USD/day** at a 5 bp half-spread. That is before any pick-off, before the pegged LP's queue priority, and before inventory risk.
- **In earlier regimes** the flow was 20-60x larger but toxic. Touch and depth fills lost 1-18 bp each (section 3), so the ceiling was negative.

## 2. What the venue looked like historically (descriptive, no hypothesis)

### 2.1 In-sample, 2025-06-13..2025-12-12 (183 days)
- 415,743 prints (2,272 per day). Grouped into 258,797 taker events (same side, at most 1 s apart): 1,414 per day.
- Volume: 44.1 BTC per day, about 4.9 M USD per day. Taker buys are 56.8% of events.
- Event size: 10th percentile 0.00033 BTC, median 0.025 BTC, 90th percentile 0.064 BTC. 91% of events are at least 0.00026 BTC, our lot.
- Spread at minute close: median 1.08 bp, 75th percentile 4.2 bp, 95th 8.0 bp, 99th 9.6 bp. A 1-tick spread (0.1 USD) occurred in 39.9% of minutes, but the regime moved fast: 99.6% of minutes in June 2025, 87% in July, 24-28% in August-October, 10% in November.
- 1-minute mid return SD: 4.4 bp.

| Month | Taker events | BTC traded | Median event (BTC) | Most common sizes | Touch edge at 5 min (bp per fill) | Bitstamp move after, maker direction (bp) |
|---|---|---|---|---|---|---|
| 2025-06 (from 13th) | 4,655 | 34 | 0.0011 | 0.00013 (retail dust) | +0.35 | +0.30 |
| 2025-07 | 34,160 | 1,334 | 0.0176 | 0.05 (5,601), 0.135, 0.1 | -1.24 | -0.40 |
| 2025-08 | 46,274 | 1,671 | 0.0188 | 0.01875, 0.075, 0.025 | -1.65 | -1.61 |
| 2025-09 | 45,781 | 1,128 | 0.025 | 0.025 (13,763) | -1.49 | -1.40 |
| 2025-10 | 73,488 | 1,969 | 0.025 | 0.025 (20,871) | -1.38 | -1.50 |
| 2025-11 | 38,718 | 1,350 | 0.025 | 0.025 (12,692) | -2.43 | -4.25 |
| 2025-12 (to 12th) | 15,721 | 590 | 0.050 | 0.05 (6,029) | -2.89 | -3.96 |

Reading: until mid-2025 the flow was retail dust, and touch liquidity broke even (+0.35 bp). From July 2025 an algorithmic round-lot taker flow arrived, 20-60x the volume. It is informed relative to the minute-level external price, and the touch lost 1.2-2.9 bp per fill every month after that.

### 2.2 The latency-arbitrage signature (Binance 1 s data; 77 IS days and 35 HO days)
This is the move of Binance BTCUSDT in the MAKER's direction around each CEX.IO taker event. Negative means the move went the taker's way.

| Window | IS (82,280 events) | HO (54,315 events) |
|---|---|---|
| 30 s before to 1 s before the print | **-3.35 bp** | **-1.94 bp** |
| 5 s before to 1 s before | -1.32 bp | -0.76 bp |
| 1 s before to 5 s after | -0.16 bp | -0.16 bp |
| to 60 s after | -0.12 bp | -0.10 bp |
| to 300 s after | -0.13 bp | +0.06 bp |
| Round-lot takers only, 30 s before | -5.26 bp | -1.81 bp |

CEX.IO takers do not predict the global price; they REACT to it. They trade after Binance has moved and CEX.IO's quotes have not caught up. A resting quote on CEX.IO that is slower than Binance is exactly what they pick off. This is the mechanism behind every negative number below, and it matches the "toxic arbitrage" and stale-quote literature (section 5).

### 2.3 Fill probability of a static quote (IS, 52,692 random quote times every 5 minutes; the quote is not repriced)
| Horizon | Touch bid / ask (front of queue, upper bound) | 5 bp bid / ask | 10 bp | 20 bp |
|---|---|---|---|---|
| 1 min | 20% / 27% | 3.8% / 4.5% | 1.4% / 1.7% | 0.3% / 0.4% |
| 5 min | 52% / 65% | 17% / 19% | 9.5% / 10% | 3.5% / 3.6% |
| 15 min | 79% / 89% | 36% / 39% | 24% / 26% | 12% / 12% |
| 60 min | 98% / 99.5% | 63% / 66% | 52% / 54% | 35% / 35% |

Deep static quotes fill mostly because the price walks through them, which is adverse by construction. In June 2025 (retail regime) the touch numbers were 5.5% / 10% at 1 min. This is consistent with the bot's own measured 6 maker fills out of 158 orders ([reports/קידום הבוט למטרה העיקרית.md](/home/user/0.01/reports/קידום%20הבוט%20למטרה%20העיקרית.md)).

### 2.4 HO blocks (35 days; the flow keeps changing)
| Block (5 days) | Prints/day | BTC/day | Median event | Median spread (bp) | 1-tick share | Touch edge 5 min (bp) | D5 edge 5 min (bp) |
|---|---|---|---|---|---|---|---|
| 2025-12-13 | 1,110 | 33.7 | 0.050 | 4.45 | 9% | -6.30 | -13.9 |
| 2026-02-12 | 4,468 | 117.1 | 0.049 | 3.63 | 13% | +0.14 | -10.1 |
| 2026-04-14 | 5,266 | 47.8 | 0.0135 | 2.73 | 24% | -5.18 | -9.0 |
| 2026-06-14 | 3,531 | 108.1 | 0.050 | 0.84 | 43% | +0.13 | -15.1 |
| 2026-08-14 | 1,110 | 12.5 | 0.0096 | 0.02 | 54% | -0.09 | -12.7 |
| 2026-10-14 | 1,982 | 49.2 | 0.046 | 0.17 | 49% | -0.39 | -14.3 |
| 2026-12-03 (BTC -19.5% crash) | 782 | 18.5 | 0.0044 | 4.50 | 5% | +4.02 | -7.5 |

The live ticker on 2026-12-13 showed only about 2.5 BTC of 24-hour volume, an order of magnitude below every HO block.

### 2.5 Run 2: the venue over the held-out year and the November 2026 regime change (descriptive; HO-2 and R2-H3 days)
| Period (HO-2 days) | Days | Prints/day | BTC/day | Median spread at minute close (bp) | 1-tick share of minutes | Touch edge at 5 min (bp, notional-weighted) | Binance move 30 s before a taker event, maker direction (bp) | Of which round-lot events |
|---|---|---|---|---|---|---|---|---|
| 2025-12-19, 12-27 | 2 | 916 | 27.2 | 4.56 | 10% | -6.74 | | |
| 2026 Q1 | 10 | 9,624 | 124.1 | 1.49 | 23% | -0.53 | -1.81 (n 42,307) | -3.24 |
| 2026 Q2 | 11 | 4,822 | 101.0 | 1.76 | 36% | -3.01 | -2.36 (n 26,658) | -1.55 |
| 2026 Q3 | 10 | 2,083 | 42.6 | 0.02 | 49% | -1.06 | -1.10 (n 15,178) | -1.05 |
| 2026-10-03..11-12 | 6 | 1,999 | 37.6 | 0.02 | 53% | +0.02 | -0.35 (n 9,163) | -0.41 |
| 2026-11-15..19 (R2-H3 days) | 5 | 2,114 | 23.0 | 0.02 | 58% | about -9 | -4.06 over all 21 R2-H3 days; -8.5 for round lots | |
| 2026-11-21..12-14 (19 days) | 19 | 336 | 3.1 | 3-7 on most days | 0-21% on 14 of 19 days | +1.82 | **-0.10** (n 2,958) | 42 events only |

What changed over the year:
- **The pegged 1-tick liquidity provider took over the touch in mid-2026.** Median spreads fell to 1 tick (0.012-0.016 bp) and the touch edge moved toward zero: adverse selection at the touch shrank because the LP re-pegs quickly. Spread capture went to zero as well. One tick of 0.1 USD on a 0.00026 BTC lot is worth 0.000026 USD.
- **The round-lot latency arbitrage peaked in mid-November 2026, then stopped.** From 2026-11-21 the pre-print Binance move is zero and round lots vanish. Volume fell about 30-fold from the 2026 average, to roughly 3 BTC a day, close to the 2.5 BTC 24-hour volume seen on the live ticker on 2026-12-13.
- **This is the venue a market maker would face today:** a retail trickle of about 180 taker events a day, often wide spreads, and a pegged LP on some days.

## 3. Results of the pre-registered tests

### 3.1 Debug run, 16 June IS days (seen before the full IS; reported for completeness)
- Touch (P1) at 5 min: +0.33 bp per fill, +0.20 USD/day, t = 0.9.
- D5/D10/D20: -1.9 to -2.3 bp at 5 min.
- Stale touch account model: -0.41 USD/day (t = -2.6).
June was the retail regime, and even there nothing was significant.

### 3.2 H1: edge per fill of a 0.00026 BTC lot (day-clustered t)
| Cell | IS 183 d: edge bp (fills/day) | IS daily P&L USD (t) | HO 35 d: edge bp (fills/day) | HO daily P&L USD (t) |
|---|---|---|---|---|
| **P1 touch, 5 min (PRIMARY)** | **-1.65 (1,414)** | **-6.50 (t -9.5)** | **-1.12 (1,551)** | **-3.85 (t -2.6)** |
| P1 touch, 1 min | -1.25 | -4.94 (t -9.8) | -0.96 | -3.32 (t -2.7) |
| P1 touch, 15 min | -1.63 | -6.36 (t -10.7) | -0.88 | -3.51 (t -1.9) |
| P1 touch, 60 min | -1.58 | -6.07 (t -4.8) | -0.49 | -2.44 (t -1.2) |
| D5, 5 min | -11.2 (247) | -7.64 (t -8.9) | -11.5 (348) | -7.37 (t -6.0) |
| D10, 5 min | -12.0 (93) | -3.04 (t -6.8) | -12.3 (151) | -3.46 (t -4.8) |
| D20, 5 min | -13.4 (21) | -0.76 (t -3.4) | -12.2 (46) | -1.09 (t -2.5) |

The full 16-cell table is in `out/h1_pooled_is_full.json` and the HO pooling. Every IS cell is negative, and 15 of 16 have |t| >= 3.0.

**H1 FAILS:** IS t = -9.5 (it needed +2.5), confirmed negative on HO (t = -2.6). There is no positive spread-capture edge at the touch after adverse selection. With fees the touch strategy loses 45 USD/day (IS) at 0.10% and 104 USD/day at 0.25%, per lot traded continuously. That is meaningless at this account size; it only says the strategy is hopeless.

### 3.3 Exploratory: fast-reference quotes (June, 15 days)
Quotes at Binance(t-2 s) x trailing basis +/- delta:

| delta | Fills/day | 60 s edge (bp) | Daily USD (t) |
|---|---|---|---|
| 2 bp | 14.1 | +0.87 | 0.033 (1.6) |
| 5 bp | 2.9 | +6.5 | 0.042 (2.1) |
| 10 bp | 1.3 | +7.9 | 0.024 (2.2) |

This run motivated amendment C (H3a/H3).

### 3.4 H3a: fast-reference quote, edge per fill of a 0.00026 BTC lot (mark = Binance x basis)
| delta | IS 77 d: fills/day, edge 60 s, USD/day (t) | HO 35 d: fills/day, edge 60 s, USD/day (t) |
|---|---|---|
| 2 bp | 229, +1.88 bp, 1.08 (7.7) | 526, +1.87 bp, 1.85 (3.4) |
| **5 bp (pre-registered)** | **117, +5.14 bp, 1.50 (8.1)** | **340, +4.91 bp, 3.02 (4.4)** |
| 10 bp | 39, +10.3 bp, 1.00 (5.5) | 152, +9.6 bp, 2.59 (4.1) |
| 20 bp | 5, +20.4 bp, 0.27 (3.0) | 6, -15.0 bp mean / +14.7 median, -0.005 (0.0) |

**Robustness (amendment E): the same 5 bp fills marked against the CEX.IO 1-minute mid**, the price at which inventory can actually be unwound on the venue:

| | IS | HO |
|---|---|---|
| Edge at 5 min | +2.52 bp (median +1.12), 0.76 USD/day, **t = 4.3** | **+0.32 bp (median +0.14), 0.42 USD/day, t = 0.75** |
| Edge at 15 min | +3.13 bp (t 3.3) | +0.40 bp (t 0.5) |
| Edge at 60 min | +4.21 bp (t 2.2) | +0.03 bp (t 0.2) |
| Quote crossing the previous-minute CEX touch | 62% | 76% |
| Edge of fills inside the CEX spread / behind the touch | +1.2 / +0.4 bp | +2.5 / **-4.1** bp |
| Reference minus CEX mid, median | -2.2 bp | -5.1 bp |

HO by month (CEX-mid edge at 5 min):

| Month | 2025-12 | 2026-02 | 2026-04 | 2026-06 | 2026-08 | 2026-10 | 2026-12 |
|---|---|---|---|---|---|---|---|
| Edge (bp) | +2.6 | +0.6 | -1.6 | +1.0 | -0.5 | +3.4 | **-13.1** |

**H3a passes as pre-registered (Binance mark) but FAILS the amendment-E realizable check on HO.** The "edge" largely comes from the reference itself drifting from the venue mid: the trailing basis is a biased estimate of where CEX.IO actually trades. Most fills are quotes that would have crossed a stale CEX.IO touch, so a real order would have been a taker trade, not a maker fill.

### 3.5 H2: inventory-controlled stale quoting, 100 USD account (Hummingbot/A-S-like, quotes from the previous-minute venue mid)
IS grid, 0% fee. Daily excess over a static 50% BTC hold, t, fills/day, and the equity's maximum drawdown:

| delta_min \ k_inv | 0 | 1 | 3 |
|---|---|---|---|
| touch (0) | -0.51 (t -4.9), 170/d, DD 100% | -0.51 (t -4.9) | -0.51 (t -4.9) |
| 5 bp | -0.51 (t -6.9), 55/d, DD 100% | -0.51 (t -6.6) | -0.51 (t -6.1) |
| 10 bp | -0.42 (t -8.2), 27/d, DD 84% | -0.44 (t -8.8) | -0.47 (t -9.3), DD 94% |
| 20 bp | -0.108 (t -1.9), 7/d, DD 32% | **-0.105 (t -2.0) <- frozen** | -0.114 (t -2.7) |
| Continuous penny-in-front (sensitivity) | -0.51 (t -3.7), 884/d | | |

A -0.51 USD/day mean over 183 days means the account was wiped out: equity went to about 0 while the 50% hold ended at 92.7 USD. The 5-minute markout component explains it almost fully (-0.49 USD/day).

HO, frozen (20 bp, k_inv 1):

| Fee | Excess USD/day (t) | Max DD |
|---|---|---|
| 0% | **-0.20 (t -1.5)** | 9.9% |
| 0.10% | -0.51 (t -3.4) | 11.4% |
| 0.25% | -0.93 (t -4.8) | 14.3% |

IS fee stress for the frozen variant: equity 45.8 USD (0.10%) and 16.6 USD (0.25%) after 183 days, against 92.7 USD for the hold.

**H2 FAILS.**

### 3.6 H3: fast-reference quoting with a 100 USD account
IS grid (77 days, 0% fee). Excess USD/day over the 50% hold (t), fills/day, 300 s markout component (Binance mark):

| delta \ k_inv | 0 | 2 |
|---|---|---|
| 2 bp | +0.43 (3.3), 118/d, 0.54 | +0.26 (2.9), 181/d, 0.39 |
| 5 bp | +0.55 (4.0), 51/d, 0.59 | **+0.68 (5.6), 84/d, 0.85 <- frozen** |
| 10 bp | +0.30 (2.4), 13/d, 0.30 | +0.41 (3.7), 21/d, 0.46 |

HO, frozen (5 bp, k_inv 2), 35 days:

| Fee | Excess USD/day (t) | Fills/day | Days positive | Max DD (worst block) | Inventory range |
|---|---|---|---|---|---|
| 0% | **+0.81 (t 2.77)** | 176 | 77% | 12% | 0..0.00185 BTC (0..~100% of the account) |
| 0.10% | -1.91 (t -5.8) | | | | |
| 0.25% | -5.03 (t -5.8) | | | | |

Per-block excess, USD over 5 days: +0.13, **+13.76** (Feb 2026, 4,468 prints/day), +0.53, **+7.50** (Jun), +1.26, **+8.90** (Oct), **-3.79** (Dec 2026 crash).

IS fee stress: -0.81 USD/day (0.10%), -1.18 USD/day (0.25%).

**H3 passes its pre-registered threshold at 0% fee but fails the amendment-E robustness requirement.** The result is not accepted as a real edge, for five reasons:
1. The realizable-mark edge on HO is +0.3 bp with t = 0.75.
2. Three high-flow blocks carry the whole result.
3. The most recent block lost while the account bought into a 19.5% crash.
4. The fills assume historical takers would have hit our order; 70% wash volume on unregulated venues (section 5.4) would make that optimistic.
5. Any fee kills it.

### 3.7 Expected P&L per day for a 100 USD account: summary
| Strategy | 0% fee | 0.10% | 0.25% | Risk |
|---|---|---|---|---|
| Join/penny the touch, lot strategy (H1 P1) | -3.9 to -6.5 USD/day | ~-31 to -45 | ~-72 to -104 | bleeds the account in weeks |
| Stale A-S quoting, best variant (H2) | -0.10 (IS) / -0.20 (HO) USD/day | -0.51 | -0.93 | DD 10-32%; the other variants wipe the account |
| Fast-reference quoting (H3, frozen) | +0.68 (IS) / +0.81 (HO) USD/day nominal; realizable-mark edge about 0 on HO | -0.81 / -1.91 | -1.18 / -5.03 | DD 12% in 5 days; inventory 0-100%; crash losses |
| Hold 50% BTC (benchmark) | 0 by definition | | | BTC's own volatility |

### 3.8 Run 2: HO-2, 43 never-opened held-out days (pre-registered in R2-0; opened once on 2026-12-15)

Scripts: `run2/scripts/run_ho2_t1.py`, `run2/scripts/fastsim_r2.py`, `run2/scripts/h3a_check_r2.py`. These are Run 1's frozen scripts with only the data folder and output folder changed. Outputs: `run2/out/ho2_t1.json`, `run2/out/h3_ho2.json`, `run2/out/h3a_check_ho2_d5.json`.

**T1: touch quoting, the H1 primary rule (penny-in-front, 0.00026 BTC lot, edge at 5 min against the CEX.IO mid)**

| Sample | Edge per fill (bp) | Fills/day | Daily P&L, USD (t) | Days positive | At 0.10% fee | At 0.25% fee |
|---|---|---|---|---|---|---|
| HO-2, 43 days | **-1.34** | 2,218 | **-5.47 (t -3.08)** | 35% | -46.9 USD/day | -109.1 USD/day |
| Run 1 HO, 35 days | -1.12 | 1,551 | -3.85 (t -2.64) | | | |
| Pooled HO, 78 days | | | **-4.74 (t -4.04)** | | | |

Other cells on HO-2, 0% fee, edge at 5 min:
- D5: -11.6 bp per fill, -10.9 USD/day, t -4.5;
- D10: -11.5 bp, t -3.7;
- D20: -11.2 bp, t -2.9.

At 60 min only D20 turns slightly positive: +2.8 bp, t 0.27, not significant. Of the 16 cells, 15 are negative.

**T1 FAILS** (it needed t >= +2.3). Run 1's verdict is confirmed on fresh days: a resting quote at the CEX.IO touch loses after adverse selection.

**T2: fast-reference quoting, the H3 frozen rule (Binance(t-2 s) x 6 h basis, delta 5 bp, k_inv 2, 100 USD account restarted each day at 50% BTC)**

| Check | HO-2 result | Threshold | Verdict |
|---|---|---|---|
| (i) Excess over the 50% hold, USD/day | **+1.17 (t 4.08)**; 203 fills/day; 70% of days positive | > 0, t >= 2.3 | passes |
| (ii) Realizable: lot fills at 5 bp marked to the CEX.IO mid at 5 min | **+1.26 bp (median +0.56); +1.27 USD/day per lot; t 1.54** (41 days with fills) | > 0, t >= 2.3 | **fails** |
| Same at 15 min / 60 min | +0.51 bp (t 0.62) / **-4.21 bp** (t -1.16) | | |
| Share of fills whose quote crossed the previous-minute CEX.IO touch | **79%** (inside the spread 5%, behind the touch 16%) | | |
| Edge at 5 min of the 16% genuinely passive fills (quote behind the touch) | **-2.69 bp** | | |
| Fees 0.10% / 0.25% (account sim) | **-2.25 USD/day (t -4.3)** / **-6.98 USD/day (t -4.8)**; 2% / 0% of days positive | | |

**T2 FAILS**: it needed both (i) and (ii). Pooled with Run 1's HO (+0.32 bp, t 0.75 on 35 days), the realizable check is about t 1.65 on 78 days (Stouffer approximation).

Where the nominal profit of (i) comes from:
- It sits on a few high-flow days: 2026-01-12..02-05 (+4.8, +7.9, +5.0, +6.2 USD) and 2026-06-05 / 06-29 (+3.5, +3.8 USD).
- The latest five days earn -0.39, -0.09, -0.02 and +1.04 USD, plus a day with no fills, as CEX.IO's flow collapsed to 200-600 prints a day (section 2.5).
- 79% of the "fills" are a quote priced through a stale CEX.IO touch. A real order at that price executes at once as a TAKER against the stale quote, in a race with the round-lot arbitrageurs whose prints generated these fills.
- The genuinely passive part (16% of fills) loses 2.7 bp each.
- The intraday drawdown cannot be read from one-day spans (one equity mark per day); Run 1's five-day blocks showed 12%.

Conclusion: the lead is not a market-making edge. It is a latency-arbitrage taker edge seen through a simulator that cannot tell the two apart, and it is closed as a market-making strategy.

### 3.9 Run 2: R2-H3, the "arbitrageurs have left" hypothesis (21 never-opened days, 2026-11-15..12-12; amendment R2-A)

**Pre-registered result: R2-H3 FAILS.**
- Touch (P1), 5 min: **-5.44 bp per fill** (notional-weighted), **-3.18 USD/day per lot, t -1.92**; 57% of days positive. It needed t >= +2.4.
- Depth quotes, 5 min: D5 -12.1 bp (t -2.27), D10 -13.7 bp (t -2.30), D20 -18.6 bp (t -2.11).
- Fee stress for P1: -8.7 USD/day (0.10%) and -17.0 USD/day (0.25%).

**Why it failed: the window straddles a regime change.**
- 2026-11-15..19: heavy round-lot arbitrage. These days carried 981-4,016 prints a day and lost -4.9 to -11.4 bp per touch fill.
  - Over the 21 days, the Binance move in the 30 s before a CEX.IO taker event was -4.06 bp; for round-lot events it was **-8.5 bp**, the strongest latency-arbitrage signature in any period measured.
- From 2026-11-21: the flow collapsed to 215-446 prints a day.

**Exploratory, post hoc (the cut date was chosen after looking; do not treat it as evidence):** the 19 days from 2026-11-21 that are now opened, 16 of them R2-H3 days plus 11-28, 12-13 and 12-14 from HO-2.

| Measure, days from 2026-11-21 | Value |
|---|---|
| Prints / BTC per day | 336 / **3.1 BTC** (about 140k USD/day for the whole venue) |
| Binance move 30 s before a CEX.IO taker event, maker direction | **-0.10 bp** (n 2,958): the latency-arbitrage signature is gone |
| Round-lot events | 42 of 2,958 (1.4%), against 30-50% earlier in 2026 |
| Touch (P1) edge at 5 min, lot level | **+1.82 bp**; +0.40 USD/day per lot; t 4.06; 79% of days positive |
| Account sim, P1c continuous penny-in-front, 2-lot band, 100 USD, 0% fee | **+0.28 USD/day excess over the 50% hold (t 1.66)**; 127 fills/day; worst day -1.02 USD; at 0.10% **-1.39** (t -6.5); at 0.25% **-3.97** |
| Account sim, touch quote from the previous-minute mid (k_inv 1), 0% fee | **-0.47 USD/day (t -1.95)**; at 0.10% -1.68; at 0.25% -3.50 |
| Median quoted spread at minute close | 3.2-7.2 bp, with a 1-tick share of 0-21%, on 14 of the 19 days. The 1-tick pegged regime of July-November mostly ended, but it returns on some days (11-22, 11-27, 12-13) |

Reading:
- Since about 2026-11-21 CEX.IO looks like a small retail venue again: no latency arbitrage and wider spreads.
- Only the most optimistic queue model (we are first at every print, at a price one tick better than it) makes money: +0.28 USD/day, not significant.
- A quote that is up to a minute stale loses money.
- Any fee turns every variant negative.
- The live sample of section 1 is the forward check of this regime with a conservative queue.

### 3.10 Expected P&L per day for a 100 USD account: both runs together
| Strategy (model) | Sample | 0% fee, USD/day | 0.10% | 0.25% | Risk / notes |
|---|---|---|---|---|---|
| Touch, front-of-queue lot (H1 P1 / T1) | IS 183 d / HO 35 d / HO-2 43 d | -6.50 / -3.85 / -5.47 per lot (t -9.5 / -2.6 / -3.1) | -31 to -47 | -72 to -109 | bleeds within weeks |
| Touch, front-of-queue lot, late regime (post hoc) | 19 d from 2026-11-21 | +0.40 per lot (t 4.1, exploratory) | -1.92 | -5.40 | assumes we are first at every print |
| Touch account (P1c, 2-lot band), late regime | 19 d | +0.28 (t 1.66) | -1.39 | -3.97 | worst day -1.02; inventory 0-0.0018 BTC |
| Touch account from a stale mid (A-S-like), late regime | 19 d | -0.47 (t -1.95) | -1.68 | -3.50 | |
| Stale A-S quoting, frozen best (H2) | IS / HO | -0.10 / -0.20 | -0.51 | -0.93 | DD 10-32%; other variants wipe the account |
| Fast-reference quoting (H3 / T2) | IS 77 d / HO 35 d / HO-2 43 d | +0.68 / +0.81 / +1.17 nominal; realizable CEX-mid edge t 0.75 (HO) and 1.54 (HO-2) | -0.81 / -1.91 / -2.25 | -1.18 / -5.03 / -6.98 | 79% of fills are crossing quotes (taker-like); passive fills -2.7 bp |
| Conservative-queue live quoting (section 1.3) | 2 live hours | see section 1.3: negative or zero for every variant with fills | more negative | more negative | |
| Hold 50% BTC (benchmark) | | 0 by definition | | | BTC's own volatility |

## 4. Interpretation: why market making fails here, and what would have to change
- **No spread to capture at the touch now.** In the live book the touch spread is 1 tick, 0.02 bp, 83% of the time, held by two pegged orders. A 100 USD maker is behind 0.0667 BTC (bid) and 0.0105 BTC (ask), 256x and 40x our lot, on a venue printing about 8 trades an hour. Queue position is worth about the half-spread (section 5.2), and a newcomer has none.
- **When the spread is wide, the takers are faster.** Wide-spread windows last a median of 2 s (90% under 5 s, about 290 per hour). They are re-peg moments, not opportunities for a REST bot.
- **The adverse selection is latency arbitrage, not information.** CEX.IO takers trade after Binance has moved (section 2.2). Any quote slower than Binance is the counterparty they look for. The 1-minute stale quotes of H2 lose 11-13 bp per fill.
- **Inventory risk is the size of the account.** With a 0.00026 BTC minimum lot (12-27 USD depending on price) and a 100 USD account, 2-4 fills move the inventory from the 50% target to 0% or 100% BTC, at prices between 48k and 110k USD. The A-S skew cannot work at this granularity: k_inv barely changed anything in H2. The inventory swing is the whole P&L variance; see the -3.79 USD crash block in H3.
- **The zero fee is fragile, and the edge needed is larger than any plausible gain.** At 0.10% the break-even edge per fill is 10 bp, twice the best measured gross edge. When Binance went to zero fees in 2022, makers widened spreads and volume collapsed about 90% when the promotion ended (section 5.4).
- **What would change the verdict:**
  - (a) a front-of-queue position or a rebate, i.e. a CEX.IO market-maker programme (none found);
  - (b) sub-second co-located repricing off Binance, which a home PC on REST is not;
  - (c) a proven, venue-realizable edge from a forward shadow test of the fast-reference quoter, marked against the CEX.IO mid.

### 4.1 Run 2 update to the interpretation
- **Run 1's mechanism is confirmed on fresh days.** On HO-2, the touch loses 1.34 bp per fill and depth quotes lose 11-12 bp. The latency-arbitrage signature (Binance moving against the maker in the 30 s before a CEX.IO taker event) held through every quarter of 2026: -1.8, -2.4, -1.1 and -0.35 bp. It peaked at -4.1 bp (-8.5 bp for round lots) in mid-November.
- **The adverse selection then disappeared, and so did the flow.** From about 2026-11-21 there is no pre-print move, almost no round lots, about 3 BTC a day, and often wide spreads.
  - In this regime a resting quote's markout is no longer negative: +1.8 bp at the touch under the optimistic front-of-queue model, post hoc.
  - But the ceiling on what that flow can pay is tiny. Taking the other side of EVERY taker event at the quoted half-spread, one lot each, earns at most **0.53 USD/day gross**; at a 5 bp half-spread, **1.16 USD/day gross**.
  - That is before the pegged LP takes most of the prints, before pick-offs, and before inventory risk.
- **The fast-reference "lead" was a simulator artefact.** In both runs about 4 in 5 of its fills were quotes priced through a stale CEX.IO touch: in reality an immediate taker trade, racing the arbitrageurs. Its passive fills lose. The two leads were the same latency trade seen from two sides, and the professionals who ran it left the venue in November.

## 5. Literature and practitioner evidence

Access note: arxiv.org, docs.hummingbot.org and hummingbot.org are blocked from this session, so the papers below were read through search-engine summaries only, not in full. Each line says so where it applies.

### 5.1 Theory: what a quoting model can and cannot do
- **Avellaneda and Stoikov (2008)** set the template: quote around a reservation price r = s - q*gamma*sigma^2*(T-t), which leans away from inventory q, with a total spread gamma*sigma^2*(T-t) + (2/gamma)*ln(1 + gamma/k). Here k is the decay of fill intensity with distance from the mid. The model has no adverse selection: fills are assumed uninformed. "High-frequency trading in a limit order book", Quantitative Finance 8(3), 217-224 (DOI 10.1080/14697680701381228). This is a standard reference, cited from memory of the paper, not fetched.
- **Gueant, Lehalle and Fernandez-Tapia (2013)** solve the same problem with inventory limits and give closed-form approximations of the optimal quotes. This is the form Hummingbot's "Avellaneda" strategy uses in practice ([arXiv 1105.3115](https://arxiv.org/abs/1105.3115v5), search summary).
- **Implication here:** both models price inventory risk. Neither prices being picked off by better-informed or faster traders. On a venue whose quotes follow other venues, that pick-off risk is the main cost.

### 5.2 Empirical: adverse selection and fill probability in crypto
- **Albers, Cucuringu, Howison and Shestopaloff, Quantitative Finance 25(6), 2025** ("The good, the bad, and latency: exploratory trading on Bybit and Binance"; preprint "The Market Maker's Dilemma") ([IDEAS](https://ideas.repec.org/a/taf/quantf/v25y2025i6p919-947.html), [arXiv 2502.18625](https://arxiv.org/html/2502.18625v2); search summary). They ran live experiments with millions of orders on the Binance BTC perpetual. Their findings:
  - maker fill probability is negatively correlated with post-fill returns;
  - "commonly cited" simple maker strategies are unprofitable once fill dynamics are modelled;
  - a viable maker strategy needs a contrarian signal, trading against book imbalance;
  - the Binance BTC spread is almost always one tick.
- **Industry markouts** (cited in this repo's earlier data report): the average maker fill on Bybit, Binance and Hyperliquid marks out at about -0.48 bp before rebates. At the touch it is -0.72 bp; at the 5th level it is -0.33 bp, but deeper levels fill far less often ([reports/נתונים ומקורות לבוט ביטקוין.md](/home/user/0.01/reports/נתונים%20ומקורות%20לבוט%20ביטקוין.md)).
- **Queue value (Moallemi and Yuan 2017).** In large-tick markets, where the spread is one tick most of the time, a front-of-queue position is worth about as much as the half-spread. A newcomer at the back of the queue gets mostly the adverse fills ([Columbia PDF](https://drupalgsb-test.paas.cc.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf), search summary). This describes CEX.IO's current book, which is one tick wide about 80% of the time.
- **Stale quotes and latency.** Low latency lets liquidity providers revise stale quotes before they are picked off (Hoffmann 2014, cited in [arXiv 1806.05849](https://arxiv.org/pdf/1806.05849)). Short-lived "toxic arbitrage" across venues hits makers at stale prices ([arXiv 2502.18625](https://arxiv.org/html/2502.18625v2)). A bot on a home PC that re-quotes through REST every one to two seconds is the slowest participant on the venue.

### 5.3 Cross-venue structure: small venues follow
- **Makarov and Schoar (JFE 2020).** The common component of signed order flow explains about 80% of bitcoin returns. Within one country, price gaps between exchanges are usually below 1% ([LSE PDF](https://personal.lse.ac.uk/makarov1/index_files/CryptocurrencyMarkets.pdf), [RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:2:p:293-319); search summary). Prices are formed by flow on the big venues, and a small venue's quotes are a derivative of them.
- **Price-discovery shares are dynamic** across exchanges (Brandvold et al. 2015, [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2015/10/price-discovery-on-bitcoin-exchanges-digest-summary); search summary). CEX.IO has never been reported as a price-discovery venue.

### 5.4 Fees, zero-fee regimes and who captures the spread
- **Binance removed BTC fees in July 2022.** Galati (Journal of Banking and Finance 2024) uses the change as a natural experiment. Zero fees raised willingness to trade, but market makers *widened* spreads ([UNIBO PDF](https://cris.unibo.it/retrieve/ae1c7f77-aec4-4fa0-9733-60753ce00768/Galati2024_JBF.pdf), abstract only). Kaiko found that zero-fee volume reached about 85% of Binance's weekly BTC volume. Spreads were wider than average during that period, and volume fell about 90% when the promotion ended ([Kaiko](https://research.kaiko.com/insights/the-impact-of-binances-zero-fee-volume), [Kaiko](https://research.kaiko.com/insights/binance-volume-plummets-after-end-of-zero-fee-trading)). The lesson for this bot: a 0% fee attracts volume that disappears when the fee returns. A strategy whose edge exists only at 0% is a bet on the promotion lasting.
- **Wash trading.** Cong, Li, Tang and Yang (Management Science 2023) estimate that wash trades averaged over 70% of reported volume on unregulated exchanges ([NBER w30783](https://nber.org/papers/w30783), search summary). Some of CEX.IO's printed volume may not be fillable flow. This would make any print-based fill count optimistic.

### 5.5 Practitioner results (Hummingbot and others)
- **No controlled, independent study** of Hummingbot pure market making (PMM) profitability for small accounts was found. The evidence is anecdotal:
  - one academy post reports +17% in three days on a trending pair, with a loss on another pair;
  - a liquidity-mining participant described being "roughly break-even";
  - Hummingbot's liquidity-mining yields explicitly exclude trading gains and losses ([Hummingbot blog](https://hummingbot.org/blog/interview-with-liquidity-miner-dominator008/), [academy post](https://hummingbot.org/academy-content/sharing-is-caring-3-trading-pairs-i-picked/), [CoinAlpha / Hummingbot](https://hummingbot.org/blog/demystifying-liquidity-mining-rewards/); search summaries).
  - In those programmes, the money came from token rewards, not from spread capture.
- **Hummingbot PMM mechanics** (search summary of the docs): orders are refreshed every `order_refresh_time` (default about 10 s); an optional tolerance keeps orders in place; inventory skew changes order SIZES toward a target base share, not prices ([PMM configs](https://docs.hummingbot.org/strategy-configs), [inventory skew](https://hummingbot.org/strategy-configs/inventory-skew)). Ten-second refreshes on a follower venue are an open invitation to be picked off.
- **Raheman et al. 2022** (arXiv 2204.13265) back-tested Hummingbot-style agents. They found positive alpha only with well-chosen hyper-parameters and only in some regimes ([arXiv abs](https://arxiv.org/abs/2204.13265), search summary).
- **An unreviewed GitHub backtest** on BTC/USDT 1-second data found that frictions (slippage, lag, adverse selection) consumed about 147% of gross P&L for pure Avellaneda-Stoikov. For Cartea-Jaimungal variants with an alpha signal, the figure was about 11-12% ([README](https://raw.githubusercontent.com/Yaskoi/Optimal-Market-Making-on-Crypto-Markets/main/README.md), search summary; weak evidence).
- **No CEX.IO market-maker or rebate programme** was found in search. The fee schedule could not be confirmed from an official page: third-party sites list 0.15%/0.25% at entry, or a flat 0.25% ([TradersUnion](https://tradersunion.com/brokers/crypto/view/cex.io/fees/), [BitDegree](https://www.bitdegree.org/crypto/tutorials/cex-io-fees)). CEX.IO's own API documentation never mentions post-only (0 occurrences of "postOnly", "post only" or "post-only" in the downloaded https://trade.cex.io/docs/).
- **API limits** from the docs: public calls 100 points/min per IP; private calls 200 points/min per key; at most 50 active maker orders.


### 5.6 Additions from Run 2 (2026-12-15; search summaries only)
arxiv.org, docs.hummingbot.org and the CEX.IO support site (ctx98.freshdesk.com) did not resolve from this session, so the items below come from search-engine summaries.
- **Bieganowski and Slepaczuk (2026), "Explainable Patterns in Cryptocurrency Microstructure"** ([arXiv 2602.00776](https://arxiv.org/abs/2602.00776); search summary). The data are Binance Futures books and trades at 1 s for BTC, LTC, ETC, ENJ and ROSE, from 2022 to October 2025. The authors run a conservative top-of-book taker backtest and a fixed-depth maker backtest. In a flash-crash case study, the taker and maker strategies diverge, which they read as empirical support for adverse-selection theory. This is the pattern measured here: the fills a resting quote receives are the ones the price is about to run through.
- **Albers et al. (2025)** ([arXiv 2502.18625](https://arxiv.org/html/2502.18625v2); search summary) state the profitability condition directly: stale quotes become toxic when prices adjust with a lag larger than the taker fee. At CEX.IO's 0% taker fee every lag is "toxic", so the 0% fee helps the arbitrageurs who pick off quotes at least as much as it helps the quoter.
- **Cartea and Jaimungal's high-frequency market-making work** (SIAM J. Financial Math., [DOI 10.1137/130911196](https://doi.org/10.1137/130911196); search summary): quotes without a depth buffer for adverse selection "are likely to be driven out of the market". Here the buffer would have to exceed the 10-17 bp adverse move measured on depth fills (D5-D20 lose 11-12 bp at a 5-20 bp quote depth).
- **The A-S baseline on bitcoin.** A PLOS ONE paper backtests an Avellaneda-Stoikov baseline on 30 days of bitcoin-dollar L2 data and improves it with reinforcement learning ([PMC9767337](https://pmc.ncbi.nlm.nih.gov/articles/PMC9767337/); search summary). An unreviewed GitHub project on BTC/USDT 1 s data (July-December 2025) reports that frictions take 147% of the gross P&L of pure A-S ([README](https://raw.githubusercontent.com/Yaskoi/Optimal-Market-Making-on-Crypto-Markets/main/README.md)).
- **Hummingbot practitioner material.**
  - Hummingbot's own "Top beginner misconceptions about market making" page gives no profitability numbers. It stresses that fees matter at scale and advises scaling one bot at a time ([docs](https://docs.hummingbot.org/academy-content/top-beginner-misconceptions-about-market-making/); search summary).
  - The anecdote it links to: a 1,500 USD tight-spread bot lost about 300 USD (20%) in 20 minutes when the market trended through its quotes ([Substack](https://thecryptoquant.substack.com/p/how-i-lost-20-in-20-minutes); search summary).
  - Raheman et al. (2022) back-tested Hummingbot's implementation on Binance BTC/USDT for three months and report non-negative returns, with live trading left as future work ([arXiv 2204.13265](https://arxiv.org/pdf/2204.13265); search summary). That is a deep venue, not a follower venue like CEX.IO.
  - Still no independent, controlled live result for small-account pure market making was found.
- **Rebate programmes.** Real venues pay makers: Kraken's Liquidity Provider Program pays maker rebates of up to 0.020% ([Kraken](https://www.kraken.com/pro/liquidity-provider-program)), and WhiteBIT pays negative maker fees by volume tier ([WhiteBIT](https://docs.whitebit.com/guides/market-maker-overview)). No CEX.IO market-maker or rebate programme was found.
- **CEX.IO's fee schedule** is still unconfirmed from an official page. Third-party summaries give 0.15% maker / 0.25% taker at entry, falling with 30-day volume (e.g. 0.13%/0.23% above 10k USD), and some list 0% maker at the top tier ([TradersUnion](https://tradersunion.com/brokers/crypto/view/cex.io/fees/), [BitDegree](https://www.bitdegree.org/crypto/tutorials/cex-io-fees), [Finder](https://www.finder.com/cex-io-bitcoin-review)). The account's measured 0%/0% is therefore unusual for a 100 USD account and is most likely promotional.

## 6. Implications for the goal (grow the real account; beat holding BTC and frozen V7)

1. **Do not build passive market making into the bot with real money.** Both runs agree, on 183 in-sample days and 99 held-out days opened once, plus two live hours:
   - touch quoting loses after adverse selection (pooled HO t -4.0);
   - depth quotes lose 11-18 bp per fill;
   - the A-S/Hummingbot-style account models lose or, in the most optimistic queue model in the newest regime, make an insignificant +0.28 USD/day;
   - every variant is negative at a 0.10% fee.
   The goal asks for at least 8/10 in profit at controlled risk. Market making here cannot contribute to that.
2. **The 0% fee belongs in EXECUTION, not in a spread-capture strategy.** This repeats Run 1's recommendation, now with the late-2026 regime included:
   - for V7/core orders, take immediately when the spread is <= 2 ticks;
   - when the spread is wide (in the new regime it is often 3-7 bp), post at most one short-lived limit inside the spread and fall back to taking within seconds to minutes, not hours;
   - log every fill's 1 s / 10 s / 60 s / 5 min markout against the CEX.IO mid and Bitstamp, as the audit already requests;
   - re-evaluate maker-first if the fee returns. At 0.10%/0.25% a maker fill saves 10-25 bp, which outweighs a 1-3 bp markout.
3. **The late-2026 change deserves monitoring, not money.** The arbitrageurs left around 2026-11-21 and the touch edge turned positive (+1.8 bp, post hoc). The venue now trades about 3 BTC a day. If the user wants the option kept open, run a ZERO-capital shadow quoter that needs no API key and places no orders:
   - log every second a hypothetical bid and ask at the touch and one tick inside;
   - fill them only by the conservative queue rules of section 1.3: prints after the visible queue, prints through the price, and pick-offs;
   - mark the fills to the CEX.IO mid at 1 s / 10 s / 60 s / 5 min.
   Pre-registered pass rule: over 30 days, (a) an account-level excess over the 50% hold > 0 with t >= 2.5 at 0% fee, AND (b) a positive realizable 5-minute markout, AND (c) still positive with a 0.10% fee stress. Only then would a 1-lot live test with a hard daily stop be justified. The expected value of that path is small: the whole venue's daily flow, captured at a few bp, is worth cents to a dollar a day (section 1.4).
4. **The real lever for the account is elsewhere.** Spread capture at this account size has a ceiling of well under 1 USD/day even under optimistic fills. Directional and volatility-timing work (V7, the HAR magnitude model that passed its vault test) and execution cost are where basis points of real P&L can come from.
5. **The record for the "MM infeasible" verdict now has numbers.**
   - Adverse selection from latency arbitrage (until 2026-11-20).
   - A 1-tick pegged liquidity provider at the touch.
   - A minimum lot that is 12-15% of the account.
   - After November 2026, a venue too thin to pay.

### 6.1 Run 1 implications (kept from 2026-12-13). Items 1, 2 and 5 still hold. Item 3, the fast-reference shadow, is superseded: that lead is closed (section 3.8), and section 6 item 3 replaces it. Item 4, the fast-follower taker, is untested; its professionals left in November 2026.

1. **Do not build passive market making into the bot with real money.** Both pre-registered tests (H1, H2) fail decisively on IS and are confirmed on HO. The only surviving variant (H3) fails the realizable-price check. In the most optimistic reading it earns well under 1 USD/day, with large inventory swings and full dependence on a 0% fee that may be promotional. Its ceiling is far below what the goal needs, and its risk lands on the whole account.
2. **The real value of the 0% fee is in EXECUTION, and this study sharpens the rule.** The touch spread is 1 tick (0.02 bp) most of the time, and the taker fee is measured at 0%. Crossing the spread therefore costs almost nothing. Resting maker orders are filled preferentially when the price moves against them: latency arbitrage, -1.1 to -1.7 bp per touch fill, -11 bp for deeper stale orders. Recommendations for V7/core execution, to be confirmed by the execution logging the audit already asked for:
   - take immediately when the spread is <= 2 ticks;
   - if the spread is wide, wait seconds, not hours, for the pegged quotes to return (wide episodes last a median of 2 s);
   - keep maker orders only for size beyond the touch depth.
   This replaces the "maker-first with a 4-hour wait" logic for small orders. That logic was justified by a 0.25% taker fee that the account does not currently pay. The earlier V0.04 execution study found 3.98 bp for maker-first against 27.2 bp for immediate sending; the 27.2 bp was a 25 bp taker fee plus a 2.2 bp half-spread. At a measured 0% taker fee, immediate sending would cost about the 2.2 bp half-spread, below the 3.98 bp of maker-first. Retest this when the fee changes.
3. **Optional, zero capital: a shadow fast-reference quoter.** If the user wants to keep the MM lead alive:
   - log, every second, a hypothetical bid/ask at Binance(t-2 s) x basis +/- 5 bp;
   - count real CEX.IO prints that trade through it;
   - mark against the CEX.IO mid at 1 s / 10 s / 60 s / 5 min, not against Binance;
   - pre-register the pass rule: CEX-mid 5-minute edge > 0 with t >= 2 over 60 days.
   The cost is a Binance feed and about 1 public point per second. It needs no API key and no order. Only after that would a tiny live test, at 1 lot with a hard daily stop, be justified.
4. **A lead outside this study's scope (not tested).** Section 2.2 shows CEX.IO reacting to Binance with a lag measured in seconds to tens of seconds: -3.3 bp in the 30 s before prints. At a 0% TAKER fee, a fast-follower taker could, in principle, collect part of that move. The existing round-lot arbitrageurs already do this with better latency, and a home PC on REST would be last in line. It needs its own pre-registered study, with the CEX.IO 1-second book recorded forward, before any conclusion.
5. **Update the earlier "infeasible" verdict with numbers.** The repo's strategy landscape had rejected market making without venue measurement ([strategy_landscape.md](/home/user/0.01/research_notes/קידום%20הבוט%20למטרה%20העיקרית/strategy_landscape.md)). It was right, and the reason is now measured: adverse selection from latency arbitrage, a 1-tick pegged touch, and a minimum lot that is a large share of the account.

## 7. Variant count, failures and honesty notes (both runs)

**Variants and cells counted: 101.**
- Run 1: 55 (about 60 with its sensitivity runs; see the Run 1 notes below).
- Run 2:
  - 20 live-simulation variants on the Run 2 sample (pre-registered), and the same 20 on the Run 1 sample (a post-hoc replicate, descriptive);
  - T1 and T2 on HO-2;
  - R2-H3;
  - the post-hoc split from 2026-11-21;
  - 2 exploratory late-regime account simulations.
- Not counted as tests: fee-stress runs (reported, never selected on), the mechanism (pre-print) measurements, and the side-sign check.

**Failures, stated plainly:**
- Every pre-registered primary test failed: H1 (Run 1), H2 (Run 1), T1 (HO-2), T2 (HO-2: its realizable half failed) and R2-H3.
- H3/T2's "nominal" pass in both runs is an artefact: a simulator that counts a crossing quote as a maker fill.
- The only positive numbers in Run 2 (the post-hoc late regime) come from the optimistic front-of-queue model, and the account version is not significant (t 1.66).
- Nothing survives a 0.10% fee in either run.

**Protocol notes:**
- Run 2 wrote its pre-registration (R2-0) before any new outcome was computed. Its amendment (R2-A) was written after T1/T2 and before its own days were downloaded.
- HO-2's days were chosen by a fixed rule (every 8th day; weekdays balanced) that excluded the 35 days Run 1 had opened.
- The held-out year has now been opened on 35 + 43 + 21 = 99 days, each once. Further confirmatory use of these days is not allowed.

**Biases that remain:**
- Historical fills are print-based, a print would have hit us, which is optimistic. P1 assumes front of queue at every print.
- The fast-reference simulator cannot distinguish maker from taker fills.
- Day-level spans in HO-2 reset the account daily and hide intraday drawdown.
- The live sample is one hour per run.

### 7.1 Run 1 detail (kept from 2026-12-13)
- **Variants and cells counted: 55.**
  - 16 H1 cells and 12 H2 grid variants (pre-registered);
  - +4 Binance information cells (amendment A);
  - +12 exploratory fast-quote cells on June (amendment C);
  - +6 H3 grid variants;
  - +1 robustness cell (amendment E);
  - +4 more Binance information cells: the same check was run on the June days as well, see `out/binance_markout_june.json`.
  - Not counted as tests: the H2 "continuous penny-in-front" sensitivity run, the fee-stress runs (reported, not selected on), the pre-print latency description, and the live simulation. Counting all of them, about 60.
- **Failures, stated plainly:**
  - H1 (primary) failed: IS t = -9.5; HO t = -2.6, negative.
  - All 15 secondary H1 cells were negative; none positive.
  - H2 failed: every IS variant was negative; HO -0.20 USD/day.
  - H3a passed only with the Binance mark and failed the realizable CEX-mid check on HO.
  - H3 passed its threshold (t = 2.77), but not robustly.
  - Nothing survives a 0.10% fee.
- **Protocol changes.** Six amendments changed scope, all before the affected data was analysed:
  - the REST budget of the shared egress IP forced sub-sampling, which was then reverted when the websocket route was found;
  - the HO was finally set to 35 days because 2026 has 15-25k prints per day;
  - the HO was opened once for every hypothesis.
  - The IS for H1/H2 is the full 183 days. H3a/H3 use 77 IS days and 35 HO days, because Binance 1 s files were fetched only for those days.
  - One look at the 16 June IS days, for debugging and the exploratory fast-quote run, happened before the full IS. It is reported in sections 3.1 and 3.3.
- **Biases that remain:**
  - Historical prints are treated as fills that would have hit us. This is optimistic: queue position, a pegged LP re-pegging, and wash prints are all ignored.
  - The 1-minute venue mid blurs the horizons.
  - Day-end equity marks exclude the exit half-spread. That is small at 1 tick, but up to 4-5 bp in wide-spread blocks.
  - The fast-reference quoter assumes a constant 2 s delay and an instant post.

## 8. Gaps
- **Two live hours in total** (a Sunday and a Tuesday evening, both about 22:00-23:00 UTC). European and US daytime hours were not sampled. Markouts of actual prints in the live data rest on very few prints (section 1).
- **No historical order book.** Queue position and pick-offs were measured only live.
- **The late-2026 retail regime is only 3-4 weeks old.** Its touch edge rests on a post-hoc cut and on an optimistic queue model. It needs a pre-registered forward record before anything is concluded (section 6).
- **Fee status.** The 0%/0% fee could not be checked against an official page: cex.io's fee page, the support site (ctx98.freshdesk.com), docs.hummingbot.org and arxiv.org are blocked from this session, and those papers were read through search summaries only.
- **Not tested:** the fast-follower TAKER strategy (take stale CEX.IO quotes after a Binance move) at 0% taker fee. The arbitrageurs who did exactly that left in November 2026. That they left suggests the trade stopped paying or the venue changed, but this study did not test it.
- **Memory:** the user's memory index was empty, so no stored notes bore on this task.

### 8.1 Run 1 gaps (kept from 2026-12-13)
- **The live sample is short and thin.** It covers about one hour on a Sunday evening with 6-10 prints. It describes the book well but cannot measure markouts with any precision. Weekday US-hours behaviour was not sampled.
- **No historical CEX.IO order book.** Queue position and wide-spread episodes were only measured live. History has only 1-minute best quotes and prints, so fill realism rests on trade-through assumptions.
- **Not every HO day was used.** The HO is 35 of the 365 days, chosen in fixed blocks before analysis. 2026 is much busier than estimated (up to 25k prints/day), so a full-year confirmation remains to be done. The data path exists: `scripts/dl_ws.py` over the public websocket at 50-60 requests/min.
- **Fee status unverified from an official page.** cex.io/fee-schedule is not reachable from this session. The 0% maker and taker fees are as measured by the bot from balances (task facts); their permanence is unknown.
- **Blocked sources.** arXiv, Hummingbot docs and the hummingbot.org blog are blocked here. Those papers and pages were used through search-engine summaries only, as flagged in section 5.
- **Not tested:** wash-trade detection on CEX.IO prints, although Benford or round-size tests would be cheap with the downloaded data. Nor was the fast-follower TAKER lead from section 6, item 4.
- **Memory:** no stored user notes bore on this task; the memory index was empty.
