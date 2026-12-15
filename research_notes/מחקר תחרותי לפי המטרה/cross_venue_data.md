# Short-horizon signals that zero fees might make tradable: cross-venue lead-lag, CEX.IO book imbalance, Binance funding/premium as a regime filter

Study date: 2026-12-15. Author: research subagent (cross-venue topic). Fees assumed: 0% maker and taker (measured on the account), stress at 0.10% and 0.25% per side. Order: 0.00026 BTC (exchange minimum, about 11.7 USD at 45,000 USD).

## שורה תחתונה (בעברית)

- **הפיגור קיים, אבל הוא קטן מדי וקצר מדי בשביל הבוט.** CEX.IO הולכת אחרי Binance (ואחרי Bitstamp), אף פעם לא להפך. ברוב הזמן הפיגור הוא 1-2 שניות בלבד: ב-75 מתוך 112 ימים היסטוריים מחירי העסקאות ב-CEX.IO הכי קרובים למחיר של Binance משנייה עד שתיים קודם, ובמדגם החי 72% מהתנועה המשותפת עוברת תוך 1-2 שניות, ורק 2.7% אחרי יותר מ-5 שניות. בוט שבודק כל 5-10 שניות ושולח פקודה אחרי 1-2 שניות מגיע אחרי שהפער כבר נסגר.
- **ברמת הדקה יש שארית מובהקת, אבל היא שווה סנטים.** הכלל הראשי (פער של 10bp מול Binance, קנייה או מכירה ב-CEX.IO דקה שלמה אחרי האות, יציאה אחרי 5 דקות) עבר את שני המבחנים: בתוך המדגם t=6.4, ובשנה השמורה t=3.1. אבל הרווח הוא רק +1.24bp לעסקה במחירי הקנייה והמכירה האמיתיים, כ-10.7 עסקאות ביום, כלומר **2.7 סנט ביום ללוט אחד** (כ-10 דולר בשנה). מבין התאים שעברו, הטוב ביותר מגיע לכ-9-10 סנט ביום ללוט, בעזרת 50-100 עסקאות ביום של 0.5-0.9bp כל אחת.
- **שלושה דברים הורגים את זה:** (1) עם מרווח מודל של 2bp לכל צד, כל התאים שעברו נותנים בערך 0 (בין -0.025 ל-+0.013 דולר ביום). (2) עמלה של 0.10% לצד הופכת כל תא ריאלי (T1) להפסד של 11-21bp לעסקה, ועמלה של 0.25% להפסד של 41-51bp. גם הגבול העליון הלא-ישים (T0, כניסה מיידית) מפסיד 2-19bp לעסקה ב-0.10%. (3) ב-5 הימים האחרונים (10-14.12) המרווח ב-CEX.IO התרחב ל-4bp בחציון. שני התאים עם סף של 5bp הפכו להפסד (-6 עד -7bp לעסקה), ושלושת התאים עם סף של 10bp נשארו חיוביים (+7.6 עד +14bp לעסקה, 4-7 עסקאות ביום, כ-7 סנט ביום ללוט). גם בשנה השמורה היתרון לא יציב: הרבעון הראשון היה שלילי לתאים של 5bp, ו-2024 עד אמצע 2025 היו שטוחים.
- **ספר הפקודות ב-CEX.IO לפעמים פשוט קפוא.** ב-15.12 בשעות 23:00-23:05 הוא עמד על 44,951.1/44,951.2 בזמן ש-Bitstamp ירד ב-20bp וחזר. הפער נסגר כי Bitstamp חזר, לא כי CEX.IO זז. מי שקנה או מכר ב-CEX.IO לא הרוויח מזה כלום.
- **חוסר איזון בספר (OBI): יש בו מידע, אבל אי אפשר לסחור בו.** OBI5 מנבא את 5 השניות הבאות: rho=0.17 במדגם הגילוי, ו-rho=0.115 עם p=0.004 באישור. אבל התנועה שהוא מנבא היא 0.1-0.3bp, והמרווח הוא 1.5-2.5bp. קנייה ומכירה לפיו הפסידו 1.5-2.6bp לעסקה בשני המדגמים.
- **Funding ו-premium של Binance לא עוזרים כמסנן לליבה.** הם לא מנבאים את התשואה של היום הבא או של 7 הימים הבאים: |t| הוא לכל היותר 0.8 בתוך המדגם, ובשנה השמורה הסימן של ה-funding אפילו מתהפך. אף מסנן לא ניצח את V7 הספוטי בתוך המדגם (הטוב ביותר: ΔSharpe +0.001, p=0.50). בשנה השמורה מסנן ה-premium יצא קצת יותר טוב, אבל אחרי שנכשל בשער של המדגם זה לא ראיה.
- **התשובה לשאלה:** אף אחד משלושת האותות לא גדול מספיק כדי להגדיל את החשבון בפקודות של כ-13 דולר. הדבר היחיד ששווה להמשיך הוא **מעקב צל (נייר) של פיגור CEX.IO מול Binance עם ההשהיה האמיתית של הבוט**, כי נתוני דקה לא יכולים להכריע איפה בין T0 ל-T1 הבוט באמת נמצא. במקביל, **שימוש בפער כבקרת בריאות וכבקרת תזמון לביצוע של הליבה**.

## Bottom line (English)

1. **Lead-lag is real and one-way, but mostly faster than the bot.** Binance (and Bitstamp) lead CEX.IO; CEX.IO never leads. On a typical day CEX.IO's prints sit 1-2 s behind Binance (the lag minimising the deviation was 1-3 s on 65/74 IS days and 26/38 HO days). In the live 90-minute Binance-referenced sample, 72% of the co-movement arrives at 1-2 s and only 2.7% after more than 5 s; the gap half-life is 1.4 s. A bot that polls every 5-10 s and needs 1-2 s to place an order arrives after most of it is gone.
2. **On minutes a statistically real residue survives, worth cents.** Pre-registered primary (Binance gap >= 10 bp, take the CEX.IO touch 60 s late, exit 5 min later): IS t = 6.42, HO t = 3.08, **passes**; +1.24 bp per trade at the real touch, 10.7 trades/day, **+0.027 USD per day per 0.00026 BTC lot** (about 10 USD a year). 9 of 18 realistic (T1) cells pass; the best earn +0.09-0.10 USD/day/lot from 50-100 trades a day at +0.45-0.9 bp each.
3. **It does not survive realistic frictions.** Under the task's 2 bp half-spread model all passing cells are about 0 (-0.025 to +0.013 USD/day/lot). At 0.10% per side every realistic (T1) cell loses 11-21 bp per trade (even the infeasible instant T0 bound loses 2-19 bp); at 0.25%, 41-51 bp. In the 5 newest days (2026-12-10..14) CEX.IO's spread doubled to a 4 bp median: the theta = 5 bp cells turned negative (-6 to -7 bp/trade) and only the theta = 10 bp cells kept a positive sign (+7.6 to +14 bp/trade, 4-7 trades/day, about +0.07 USD/day/lot). Within the HO year the edge varied by quarter (one negative quarter for the 5 bp cells), and 2024-09..2025-06 was flat.
4. **CEX.IO's book is sometimes simply frozen.** On 2026-12-15 23:00-23:05 it stood at 44,951.1 / 44,951.2 while Bitstamp fell 20 bp and came back. The gap closed by the reference returning, not by CEX.IO moving; a CEX.IO-only taker earned nothing.
5. **Book imbalance (OBI) is informative but not tradable.** OBI5 predicts the next 5 s (S13 rho 0.17, t 5.6; S15 confirmation rho 0.115, one-sided p 0.004), but the predicted move is 0.1-0.3 bp against a 1.5-2.5 bp spread; taking on it lost 1.5-2.6 bp per trade on both samples.
6. **Binance funding / premium is not a useful regime filter for the core.** No next-day or next-week return prediction (IS |t| <= 0.77; the funding sign flips in HO). None of 4 filters beats spot V7 on IS (best: premium-high half, dSharpe +0.001, p 0.50). The premium filter looked better on the HO year (Sharpe 0.13 vs 0.04), which after a failed IS gate is not evidence.
7. **Answer to the question:** no signal is large enough to grow the account with ~13 USD orders. Worth doing: a **forward shadow (paper) log of the CEX.IO-vs-Binance gap at the bot's real latency** (minute data only bracket the result between the T1 lower bound and the T0 upper bound; a verdict takes 4 to 100 days depending on where the bot lands), and **using the gap as a venue-health and core-execution timing check** (do not buy for the core when CEX.IO is rich against Binance; flag a frozen book).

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

### 0.7 Addendum A (written 2026-12-15 about 22:30 UTC, after the L1 IS and HO runs, before any of the data below was downloaded)
- L1 forward check on the five days after the store ends, 2026-12-10..2026-12-14 (never seen by any study): CEX.IO best-bid/ask 1-minute candles (public websocket `get_candles`), Binance BTCUSDT 1-minute klines (data.binance.vision daily files) and Bitstamp 1-minute OHLC (REST). The same frozen L1 code and the 5 cells already reported in the robustness table (Binance 10/5 = the primary, Binance 5/5, 5/15, 10/15, Bitstamp 10/15, all T1). No pass/fail (5 days); reported as "sign kept / sign lost". Variant count +5 = 101 (+ 5 x 4 robustness cells already run: sides, one-tick slippage, quarters = 121).

### 0.8 Addendum B (written 2026-12-15 about 22:31 UTC, after the S13 discovery run, before the S15 sample was analysed)
- An "ideal poller" bound for L3: poll every 1 s, execution 0.5 s after the decision (much faster than the bot), theta {3, 5} bp x H {10, 30} s, against Binance on S13 and against Bitstamp on S13 and S15. Descriptive (it shows the ceiling a faster bot would face). +12 cells: count 133.

---

## RESULTS (appended after the runs; nothing in section 0 was changed after an outcome was seen, except the timestamp correction of its heading and the two dated addenda)

Order of openings (file times in `out/`, UTC): L1 IS 22:24:32, L1 HO 22:24:55 (`L1_HO_OPENED`), L2 IS 22:26:06 then HO 22:26:19 (`L2_HO_OPENED`), live S13 discovery 22:27:48, F-pred IS 22:29:10 then HO 22:29:16, L1 robustness 22:29:41, F-filter IS (frozen F3) 22:29:42, addendum A forward days 22:30:43, F-filter HO 22:30:54 (`F_HO_OPENED`), addendum B ideal poller on S13 22:31:44, S15 confirmation last (23:05:13, after the collector stopped at 23:04:51). The F-filter outputs were first written by mistake into the vol_core study's folder (its `common.py` sets the output folder) and were moved, unchanged, into `out/`.

### L1. Lead-lag on minutes, 2024-09-30..2026-12-09 (CEX.IO best bid/ask vs Binance and Bitstamp)

Descriptive (IS = 2024-09-30..2025-12-09, HO = 2025-12-10..2026-12-09):

| measure | IS | HO |
|---|---|---|
| CEX.IO spread at the minute close, bp: p50 / p75 / p95 / mean | 0.01 / 2.22 / 8.33 / 1.84 | 1.34 / 3.87 / 7.00 / 2.25 |
| corr(CEX 1-min return at t, Binance return at t-k), k = 0 / +1 / +2 / +3 min | 0.923 / 0.082 / 0.025 / 0.003 | 0.860 / 0.177 / 0.052 / 0.027 |
| same, reverse direction (CEX leads Binance), k = -1 / -2 | -0.005 / 0.003 | -0.001 / -0.004 |
| corr(CEX at t, Bitstamp at t-k), k = 0 / +1 / +2 | 0.885 / 0.064 / 0.026 | 0.891 / 0.146 / 0.042 |
| error-correction slope: next-minute CEX mid return on the gap to Binance (t) | 0.196 (t 102) | 0.188 (t 134) |
| abs gap to Binance, bp: p50 / p90 / p99 | 1.3 / 5.1 / 12.3 | 2.5 / 6.3 / 11.1 |
| share of minutes with abs gap >= 5 / 10 / 20 bp | 10.3% / 1.9% / 0.22% | 19.4% / 1.5% / 0.32% |
| gaps >= 10 bp still >= 5 bp (same sign) one minute later | 82% | 73% |

Reading: the information flows one way. Binance (and Bitstamp) lead CEX.IO; CEX.IO never leads. About 19% of a gap closes per minute on average, and big gaps persist for minutes. The lagged correlation doubled from IS to HO (0.08 -> 0.18): CEX.IO became slower relative to Binance in 2026.

Trading rule, all 36 cells (one 0.00026 BTC lot, taker in and out at the real CEX.IO touch, f = 0; USD per day per lot; t = day-clustered; HO stress columns = mean net bp per trade):

| ref | theta bp | h min | entry | IS trades/day | IS gross bp/trade | IS USD/day/lot | IS t | HO trades/day | HO gross bp/trade | HO mid-to-mid bp | HO USD/day/lot | HO t | HO USD/day/lot, 2 bp half-spread model | HO net bp/trade at 0.10% | at 0.25% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| binance | 5 | 1 | T0 | 148.3 | +0.90 | +0.399 | 9.04 | 272.9 | +1.14 | +2.22 | +0.595 | 12.85 | -0.946 | -18.9 | -48.9 |
| binance | 5 | 1 | T1 | 95.2 | -0.62 | -0.127 | -4.48 | 184.1 | -0.65 | +0.85 | -0.229 | -8.89 | -1.121 | -20.6 | -50.6 |
| binance | 5 | 5 | T0 | 55.4 | +3.11 | +0.487 | 13.13 | 112.4 | +3.08 | +4.38 | +0.667 | 23.84 | +0.079 | -16.9 | -46.9 |
| binance | 5 | 5 | T1 | 49.8 | +0.56 | +0.102 | 3.94 | 101.5 | +0.46 | +2.08 | +0.090 | 4.13 | -0.376 | -19.5 | -49.5 |
| binance | 5 | 15 | T0 | 28.5 | +4.40 | +0.345 | 12.77 | 57.3 | +3.72 | +5.08 | +0.418 | 18.51 | +0.126 | -16.3 | -46.3 |
| binance | 5 | 15 | T1 | 27.3 | +1.52 | +0.124 | 5.42 | 54.7 | +0.88 | +2.56 | +0.097 | 4.83 | -0.148 | -19.1 | -49.1 |
| binance | 10 | 1 | T0 | 27.5 | +2.86 | +0.219 | 9.72 | 21.1 | +3.31 | +4.20 | +0.133 | 11.50 | +0.007 | -16.7 | -46.7 |
| binance | 10 | 1 | T1 | 18.4 | +0.51 | +0.033 | 3.57 | 15.4 | +0.03 | +1.31 | +0.002 | 0.35 | -0.078 | -20.0 | -50.0 |
| binance | 10 | 5 | T0 | 11.9 | +7.17 | +0.238 | 9.94 | 11.2 | +6.86 | +7.94 | +0.148 | 12.10 | +0.086 | -13.1 | -43.1 |
| binance | 10 | 5 | T1 **primary** | 11.0 | +2.84 | +0.093 | 6.42 | 10.7 | +1.24 | +2.70 | +0.027 | 3.08 | -0.025 | -18.8 | -48.8 |
| binance | 10 | 15 | T0 | 7.5 | +10.07 | +0.207 | 10.14 | 8.2 | +8.84 | +9.97 | +0.139 | 10.60 | +0.094 | -11.2 | -41.2 |
| binance | 10 | 15 | T1 | 7.3 | +4.83 | +0.101 | 6.48 | 8.0 | +2.66 | +4.15 | +0.042 | 3.55 | +0.003 | -17.3 | -47.3 |
| binance | 20 | 1 | T0 | 3.2 | +6.17 | +0.052 | 4.86 | 4.4 | +2.12 | +2.76 | +0.017 | 3.84 | -0.013 | -17.9 | -47.9 |
| binance | 20 | 1 | T1 | 2.1 | +2.38 | +0.013 | 2.72 | 2.5 | +1.12 | +1.94 | +0.005 | 2.30 | -0.011 | -18.9 | -48.9 |
| binance | 20 | 5 | T0 | 1.4 | +15.24 | +0.057 | 5.47 | 1.3 | +10.03 | +10.88 | +0.025 | 5.03 | +0.017 | -10.0 | -40.0 |
| binance | 20 | 5 | T1 | 1.3 | +8.02 | +0.029 | 3.72 | 1.2 | +4.74 | +5.88 | +0.011 | 3.11 | +0.004 | -15.3 | -45.3 |
| binance | 20 | 15 | T0 | 1.0 | +19.07 | +0.049 | 5.60 | 0.8 | +18.43 | +19.52 | +0.027 | 4.97 | +0.022 | -1.6 | -31.6 |
| binance | 20 | 15 | T1 | 1.0 | +8.30 | +0.022 | 3.02 | 0.7 | +9.09 | +10.57 | +0.013 | 3.21 | +0.009 | -10.9 | -40.9 |
| bitstamp | 5 | 1 | T0 | 140.1 | +0.58 | +0.286 | 6.87 | 232.6 | +1.04 | +2.22 | +0.488 | 9.80 | -0.794 | -19.0 | -49.0 |
| bitstamp | 5 | 1 | T1 | 95.9 | -0.72 | -0.131 | -5.11 | 159.4 | -0.69 | +0.88 | -0.198 | -7.57 | -0.953 | -20.7 | -50.7 |
| bitstamp | 5 | 5 | T0 | 61.3 | +1.90 | +0.364 | 9.49 | 99.9 | +3.17 | +4.50 | +0.612 | 21.96 | +0.096 | -16.8 | -46.8 |
| bitstamp | 5 | 5 | T1 | 56.1 | +0.10 | +0.062 | 2.29 | 90.7 | +0.48 | +2.15 | +0.090 | 4.25 | -0.318 | -19.5 | -49.5 |
| bitstamp | 5 | 15 | T0 | 34.8 | +2.30 | +0.251 | 8.46 | 52.9 | +3.69 | +5.07 | +0.384 | 17.12 | +0.116 | -16.3 | -46.3 |
| bitstamp | 5 | 15 | T1 | 33.5 | +0.36 | +0.066 | 2.71 | 50.7 | +0.75 | +2.47 | +0.082 | 3.79 | -0.143 | -19.2 | -49.2 |
| bitstamp | 10 | 1 | T0 | 25.6 | +2.40 | +0.174 | 7.93 | 17.6 | +1.71 | +4.03 | +0.073 | 3.57 | +0.000 | -18.3 | -48.3 |
| bitstamp | 10 | 1 | T1 | 17.6 | +0.56 | +0.035 | 3.45 | 12.2 | -1.20 | +1.22 | -0.016 | -1.16 | -0.062 | -21.2 | -51.2 |
| bitstamp | 10 | 5 | T0 | 12.0 | +5.79 | +0.198 | 8.64 | 8.6 | +6.36 | +8.32 | +0.108 | 9.26 | +0.071 | -13.6 | -43.6 |
| bitstamp | 10 | 5 | T1 | 11.2 | +2.48 | +0.084 | 6.25 | 8.0 | +0.99 | +3.10 | +0.021 | 2.21 | -0.011 | -19.0 | -49.0 |
| bitstamp | 10 | 15 | T0 | 8.2 | +7.50 | +0.171 | 8.58 | 6.1 | +9.21 | +10.84 | +0.111 | 9.22 | +0.082 | -10.8 | -40.8 |
| bitstamp | 10 | 15 | T1 | 8.0 | +3.71 | +0.086 | 5.61 | 6.0 | +2.94 | +4.87 | +0.038 | 3.74 | +0.013 | -17.1 | -47.1 |
| bitstamp | 20 | 1 | T0 | 3.5 | +5.06 | +0.046 | 4.13 | 4.4 | +2.20 | +2.92 | +0.017 | 4.23 | -0.012 | -17.8 | -47.8 |
| bitstamp | 20 | 1 | T1 | 2.3 | +2.54 | +0.015 | 2.52 | 2.5 | +0.81 | +1.72 | +0.004 | 1.64 | -0.012 | -19.2 | -49.2 |
| bitstamp | 20 | 5 | T0 | 1.5 | +14.02 | +0.055 | 5.04 | 1.3 | +8.47 | +9.59 | +0.021 | 5.11 | +0.013 | -11.5 | -41.5 |
| bitstamp | 20 | 5 | T1 | 1.4 | +7.68 | +0.028 | 3.59 | 1.1 | +2.45 | +3.84 | +0.006 | 2.18 | -0.000 | -17.5 | -47.5 |
| bitstamp | 20 | 15 | T0 | 1.0 | +19.46 | +0.053 | 4.94 | 0.7 | +11.89 | +13.41 | +0.018 | 3.95 | +0.014 | -8.1 | -38.1 |
| bitstamp | 20 | 15 | T1 | 1.0 | +11.60 | +0.032 | 3.71 | 0.7 | +2.56 | +4.28 | +0.005 | 1.40 | +0.002 | -17.4 | -47.4 |

- Primary (Binance, theta 10 bp, h 5 min, T1 = 60 s late): IS +2.84 bp/trade, 11.0 trades/day, +0.093 USD/day/lot, t = 6.42 (bar 3.0: pass); HO +1.24 bp/trade, 10.7 trades/day, +0.027 USD/day/lot, t = 3.08 (bar 2.0: pass). **The primary hypothesis passes.** Under the task's model cost (mid +/- 2 bp half-spread) the same trades give -0.025 USD/day/lot; at 0.10% per side -18.8 bp/trade (-0.38 USD/day/lot); at 0.25% -48.8 bp/trade (-0.99 USD/day/lot).
- Secondary T1 cells passing IS t >= 3.0 and HO t >= 2.0 at f = 0: 9 of 18 (Binance 5/5, 5/15, 10/5, 10/15, 20/5, 20/15; Bitstamp 10/5, 10/15, 20/5). Every one is negative at 0.10% and 0.25% per side (-10.9 to -19.5 bp/trade at 0.10%, -40.9 to -49.5 at 0.25%). Under the 2 bp half-spread model none earns more than +0.013 USD/day/lot.
- T0 (instant, infeasible) cells are 3-9x larger (HO up to +0.67 USD/day/lot for Binance 5/5, 112 trades/day at +3.1 bp). Most of the edge is in the first minute after the signal.
- Robustness (HO, `l1_robust.json`): buys and sells both positive (primary +1.50 / +1.01 bp); one extra tick (0.1 USD) per side costs only 0.02-0.03 bp (a tick is about 0.01-0.02 bp at 45-90k USD); spread at entry 1.2-1.6 bp on average. **Not stable in time**: by quarter, HO day-t of the primary = 0.6, 2.4, 2.5, 2.4; Binance 5/5 = -2.9, 3.1, 8.1, 5.8; IS quarters 2024-09..2025-06 were flat (t 0.3-1.0) and the IS edge came from 2025-06..2025-12. The edge is a recent and time-varying property of CEX.IO's quoting, not a constant.
- Power: per-trade sd is 14-33 bp. At the T1 means, t = 2 needs 600-4,000 trades (40-100 days); at the T0 means 40-180 trades (1-7 days).

Addendum A, forward days 2026-12-10..2026-12-14 (never seen; 7,200 minutes, all three venues complete): CEX.IO's spread widened to p50 4.02 bp, mean 4.78 bp (2x the HO year). Binance 10/5 (primary) +7.6 bp/trade, 7.2 trades/day, +0.068 USD/day/lot (daily: 0.001, 0.162, 0.164, 0.000, 0.012); Binance 10/15 +13.9 bp, +0.065; Bitstamp 10/15 +14.0 bp, +0.066; but Binance 5/5 -7.4 bp/trade (-0.29 USD/day/lot) and 5/15 -6.4 bp (-0.13). Sign kept for the three theta = 10 cells, lost for the two theta = 5 cells: with a 4-5 bp spread only the large gaps pay for the crossing.

### L2. Lead-lag in seconds, historical (CEX.IO prints vs Binance 1-second closes)

| | IS (74 days, 113,884 prints) | HO (38 days, 94,852 prints) |
|---|---|---|
| lag L* minimising the median abs deviation, days by L* = 0/1/2/3/5/10/20/30/60 s | 3/19/32/14/3/2/0/1/0 | 6/12/12/2/3/1/0/1/1 |
| share of days with L* >= 5 s | 8.1% | 15.8% |
| mean median abs deviation at L = 0/1/2/3/5/10/30/60 s, bp | 3.31/3.02/2.88/2.93/3.11/3.52/4.80/6.21 | 3.85/3.39/3.42/3.68/4.16/5.00/6.91/8.66 |
| after a gap >= 5 bp: share absorbed by the next same-side CEX print at 0-5 / 5-15 / 15-30 / 30-60 s | 13% / 21% / 27% / 27% | 10% / 14% / 22% / 20% |
| mean signed CEX print move toward Binance at those delays, bp | 1.6 / 2.9 / 3.1 / 3.0 | 1.3 / 2.0 / 2.3 / 2.1 |

Reading: CEX.IO's prices sit about 1-2 s behind Binance on a typical day. After a 5 bp gap, CEX prints move only 1-3 bp toward Binance in the following minute, the rest of the gap being noise in the basis or Binance moving back. The move a slow taker can still catch (2-3 bp) is about the size of a round-trip crossing at December 2026 spreads (4-5 bp).

### L3. Lead-lag in seconds, live

S13 (2026-12-13 21:56-23:26 UTC, quiet: Bitstamp-CEX abs gap p99 4.0 bp). Book reconstruction checked: 0 sequence gaps, best bid equal to the REST book in 98.9% and best ask in 99.4% of 177 comparisons. CEX.IO's public book updates once per second (p50 1.00 s, p90 1.01 s). Spread p50 0.02 bp (1 tick, 60% of the time) / p75 4.0 bp, mean 1.46 bp. A 0.00026 BTC market order never walked past the best level (top size p10 0.010-0.048 BTC). Only 10 CEX.IO prints in 90 minutes.
- Against Binance (1-s closes, data.binance.vision): share of the return covariance by lag (reference leads by k s): k = 0: 12%, 1: 44%, 2: 28%, 3-5: 6%; beyond 2 s 8.4%, beyond 5 s 2.7%, beyond 10 s 0.9%. Gap half-life 1.4 s.
- Against Bitstamp REST ticker: the ticker itself is 1.7 s old at receipt (p50; p90 2.7 s), so CEX.IO appears to lead it (peak at k = -1). A polled Bitstamp ticker is too slow to be a reference at the seconds scale.
- Poll simulation (P 5/10 s, 1.5 s latency): 0 trades at theta = 10 bp; at theta 3-5 bp mean gross -5.9 to +12.4 bp/trade on 2-31 trades (noise); the live primary (Bitstamp, P 5, theta 5, H 30) +2.58 bp on 4 trades.
- Addendum B, ideal poller (1 s, 0.5 s latency): all 8 cells negative at the touch, -0.5 to -2.5 bp/trade (12-78 trades): the mid moves 1-3 bp in the right direction, less than the crossing.

S15 (2026-12-15 22:18:51-23:04:51 UTC, this study's collector; Binance not reachable live, so Bitstamp only). Book checks: 2 snapshots (one websocket reconnect at 22:40:40, 3 s), 0 sequence gaps, best bid/ask equal to the 30-s REST book in 96.7% / 95.6% of 91 checks. Spread p50 2.09 bp, p75 3.15, p90 6.55, mean 2.54 bp (1 tick only 12% of the time, against 60% on S13). A 0.00026 BTC market order again never walked past the best level. CEX.IO REST round trip 0.16 s (p50), 0.73 s (max). Bitstamp ticker age 1.4 s (p50). 7 CEX.IO prints in 46 minutes.
- Covariance share with Bitstamp leading by more than 2 s: 18%, by more than 5 s: 7%, by more than 10 s: 3.7%; peak at lag 0. Abs gap p99 13.5 bp, gap half-life 8.2 s.
- The large gaps of S15 come from one episode that shows how CEX.IO really behaves: from 23:00:20 to past 23:05:30 the CEX.IO book stood still at 44,951.1 / 44,951.2 (same 0.0665 BTC on the bid; 3-14 BTC on the ask, confirmed by this study's REST book every 30 s and by the market-making collector's REST book every 15 s), while Bitstamp fell to 44,856 (-20 bp) and came back to about 44,936. CEX.IO did not follow; the gap closed by the reference returning. A taker on CEX.IO earned nothing from it (the 5 poll trades at theta 10 bp: -0.02 bp each, the spread).
- Poll simulation: 17 of 18 cells negative at the touch (-0.02 to -6.7 bp/trade; the other +0.8 bp on 6 trades); the live primary (Bitstamp, P 5, theta 5, H 30) -0.93 bp on 6 trades. Live primary: +2.58 bp on S13, -0.93 bp on S15: **fails** (it needed > 0 on both).
- Addendum B ideal poller (Bitstamp, 1 s, 0.5 s latency): 4 of 4 cells negative (-0.6 to -1.7 bp/trade, 13-44 trades).

### O. CEX.IO book imbalance

S13 discovery (12 cells, Spearman rho of the feature with the next-h mid return, non-overlapping samples):

| feature | h = 5 s | 10 s | 30 s | 60 s |
|---|---|---|---|---|
| OBI1 (touch) | 0.081 (t 2.7) | 0.049 (1.1) | 0.070 (0.9) | -0.069 (-0.6) |
| OBI5 (5 levels) | **0.169 (t 5.6)** | 0.164 (3.9) | 0.046 (0.6) | -0.034 (-0.3) |
| OBI10 (within 10 bp) | 0.137 (4.5) | 0.133 (3.1) | 0.133 (1.8) | 0.083 (0.8) |

Frozen: OBI5, h = 5 s, buy above the S13 80th percentile (0.366), sell below the 20th (-0.781). Trading it on S13 (poll 5 s, 1.5 s latency): 388 trades, mean mid move +0.32 bp in the predicted direction, but -1.47 bp per trade at the touch (se 0.14). The typical 5-s mid move is 1.19 bp (mean abs) against a mean spread of 1.46 bp; only 30% of 5-s moves exceed the spread.

S15 confirmation of the frozen cell (OBI5, h = 5 s): rho = +0.115, t = 2.70, n = 550, one-sided p = 0.0036: **the predictive sign is confirmed**. Trading it (same S13 thresholds, poll 5 s, 1.5 s latency): 296 trades, mid move +0.10 bp in the predicted direction, **-2.60 bp per trade at the touch** (se 0.17): **the tradability test fails**. On S15 the mean 5-s abs mid move was 1.18 bp against a 2.54 bp mean spread; only 22% of 5-s moves and 54% of 30-s moves exceed the spread at their start.
Conclusion for O: the book imbalance does carry information about the next 5-10 seconds (as in Cont, Kukanov and Stoikov's equity work), but on CEX.IO the move it predicts is a fraction of a basis point, one tenth of the cost of crossing. It cannot be traded by taking. It could only help a resting (maker) order decide which side to leave in the book, which the market-making study covers.

### F. Binance funding / premium as a regime filter

Data: 2,526 funding days (2020-01-01..2026-11-30), 2,532 premium days (to 2026-12-14). Median funding = 8.1% a year; funding negative on 12% of days.

F-pred (OLS slope in bp of next return per 1 sd of the z-score, Newey-West t, lag 7):

| signal, horizon | IS (2020-01..2025-12-08) | HO (2025-12-09..2026-12-08) |
|---|---|---|
| z(F7), next 1 day | +3.4 bp, t 0.53, rho -0.004 | -10.1 bp, t -1.02 |
| z(F7), next 7 days | +24.7 bp, t 0.75 | -76.4 bp, t -1.24 |
| z(P7), next 1 day | +3.8 bp, t 0.66 | +5.6 bp, t 0.42 |
| z(P7), next 7 days | +25.4 bp, t 0.77 | +21.8 bp, t 0.30 |

None of the 4 cells reaches |t| 2.5 on IS; the funding sign even flips in HO. **F-pred fails.**

F-filter on the spot V7 core (V7ns, frozen V7 code via the vol_core runner, reproduced to 0.0 USD against the stored V7ns series; flags were on 11% of days):

| variant | IS Sharpe / CAGR / MaxDD / Calmar (cex0) | IS dSharpe vs V7ns [90% CI], p | HO Sharpe / CAGR / MaxDD (cex0) | HO Sharpe at 0.10% / 0.25% |
|---|---|---|---|---|
| V7ns (control) | 1.389 / 72.4% / -46.9% / 1.54 | | 0.039 / -4.8% / -30.8% | 0.154 / -0.016 |
| F1 funding high -> x0.5 | 1.386 / 69.2% / -46.9% / 1.47 | -0.003 [-0.097, +0.101], 0.54 | -0.007 / -6.0% / -28.3% | 0.098 / -0.094 |
| F2 funding high -> 0 | 1.303 / 62.1% / -46.9% / 1.32 | -0.086 [-0.279, +0.107], 0.78 | -0.049 / -7.2% / -26.5% | 0.043 / -0.166 |
| F3 premium high -> x0.5 (IS-selected) | 1.390 / 69.5% / -46.9% / 1.48 | +0.001 [-0.091, +0.104], 0.50 | 0.129 / -1.6% / -27.8% | 0.244 / 0.055 |
| F4 funding low -> at least 0.5 | 1.353 / 69.7% / -46.9% / 1.49 | -0.036 [-0.087, +0.008], 0.88 | -0.008 / -6.3% / -30.8% | 0.046 / -0.132 |

F3 fails the IS gate (p 0.50 against 0.0125; Calmar 1.48 < 1.54). Its HO is better than V7ns (+3.2 CAGR points, MaxDD 3 points smaller) but a one-year difference after a failed gate is not evidence. **F-filter fails; nothing is adopted.**

### Trial count
Pre-registered 96 + addendum A 5 (+20 robustness cells) + addendum B 12 = 133 counted cells. L1 HO opened once; L2 HO opened once; F HO opened once (this year has now been opened at least six times in the repository's history, the first time for these signals). S15 analysed once, after S13.

### What this means for the goal (growing the real account)

1. **Zero fees do not turn these short-horizon signals into income.** The lead-lag residue a 5-10 s poller can reach is about 0.5-3 bp per trade at the touch in the HO year. That is 0.03-0.10 USD a day per 13-USD lot. If a single lot ran all year and every assumption held, that would be 10-35 USD a year on a 76-91 USD account, which looks large in percent. But it rests on a per-trade margin smaller than the current spread (4 bp median in December 2026). It also needs the 0% fee to last: at 0.10% per side the same trades lose about 0.4 USD a day per lot. And it is not stable from quarter to quarter. **Not a money candidate today.**
2. **What can change the picture is latency and measurement, not more back-testing.** Minute data give two bounds: the T1 lower bound (60 s late: +1.2 bp/trade for the primary) and the T0 upper bound (instant: +6.9 bp/trade, 0.15 USD/day/lot). The bot will land somewhere between them. Only a forward log at the bot's real cadence can tell where. Proposal for a zero-risk shadow module:
   - on every poll, record the Binance BTCUSDT mid (websocket or REST from the user's machine; it is blocked here), the CEX.IO book top and the gap;
   - record a hypothetical taker trade when |gap| >= 10 bp, and score it at the CEX.IO touch 1.5 s later and 5 minutes later;
   - verdict rule (fix before starting): after 600 trades (about 2-3 months at 8-10 a day), mean per-trade P&L > 0 with t >= 2.5, AND > 0 under the 2 bp half-spread model. If the bot sits near T0, the answer comes in under 2 weeks.
   - Until then, weight 0 and no money.
3. **Immediate, cheap uses of the same data:**
   - **core-execution timing:** when V7 needs to buy, do not take the CEX.IO ask while CEX.IO is 5+ bp rich against Binance; when selling, the reverse. This saves a few bp per core trade, at no risk.
   - **venue-health check:** a gap of 20+ bp lasting 2+ minutes, or an unchanged top of book for 2+ minutes while Binance moves 10+ bp, means a frozen or stale CEX.IO book (seen live on 2026-12-15 23:00-23:05). Pause core taker orders and alert.
   - **fee watchdog:** every lead-lag or OBI idea is negative at 0.10%. If the measured fee on any fill stops being 0, these ideas are off by construction.
4. **OBI is not a taker signal.** At most it could tilt which side a maker quote rests on. That belongs to the market-making study, which found no positive edge for resting quotes either.
5. **Funding/premium:** do not add them to the core. The forward value of the crowd-positioning data the bot already collects at weight 0 (V0.05-4) is not supported by this test.

### Caveats and gaps
- **No live Binance reference for S15:** the session proxy blocks api.binance.com, data-api.binance.vision and fapi.binance.com, and data.binance.vision publishes a day only after it ends. S15 used Bitstamp's REST ticker, which is itself 1.4-1.7 s old at receipt, so it understates CEX.IO's lag at the seconds scale. Bitstamp's websocket (ws.bitstamp.net) is also blocked.
- **Two quiet live samples (2.3 hours, US evening):** no 10 bp-plus gap occurred on S13. S15's only large gap was the frozen-book episode. The seconds-scale behaviour in fast markets, where the minute-level edge lives, was not observed live.
- **Minute bars cannot resolve the bot's 2-12 s delay.** T0 and T1 bracket it. The historical seconds data have CEX.IO prints but no quotes, and CEX.IO trades in only a few prints per hour in the live samples, so a seconds-level historical touch simulation was not possible.
- **Fill assumptions:** fills at the touch for 0.00026 BTC (top size always >= 0.01 BTC in the live books), no rejection, no rate limit. The bot's private key has its own 300 requests/min budget (CEX.IO docs), so 100-200 orders a day are feasible. The public REST limit is 100 points/min per IP. The public book updates once per second; the private API offers "more frequent order book updates" (docs), which may cut the lag a little.
- **Binance BTCUSDT is quoted in USDT.** The trailing 6-hour median basis absorbs the slow USDT/USD drift but adds noise at the start of fast moves.
- **The held-out year has been opened by at least six studies in the repository's history**, the first time for these signals. The forward days 2026-12-10..14 and the live S15 are the only virgin data here, and they are short.
- **F-filter was run only on the spot V7 core (V7ns)**, through the vol_core study's runner. It was not run on full V7 with its short sleeve, which a spot CEX.IO account cannot hold.

### Web sources
- CEX.IO Spot Trading API documentation (fetched directly): public API limit 100 points per minute per IP with HTTP 429; private default 300 requests per minute; the private API offers "more frequent order book updates"; order book websocket = snapshot + `order_book_increment`. https://trade.cex.io/docs/
- Cont, Kukanov and Stoikov, "The Price Impact of Order Book Events" (J. Financial Econometrics 2014): order-flow imbalance explains mid-price changes over short intervals linearly (average R2 65% on 50 NYSE stocks). This is a contemporaneous result, not an out-of-sample forecast. https://arxiv.org/abs/1011.6402 (search summary only; arXiv is blocked here).
- High-frequency lead-lag in the bitcoin market (Copenhagen Business School thesis): https://research-api.cbs.dk/ws/portalfiles/portal/59795067/612646_High_Frequency_Lead_Lag_Relationships_in_The_Bitcoin_Market.pdf ; a cross-exchange price-discovery working paper: https://arxiv.org/abs/2506.08718v1 ; intraday connectedness of Bitstamp, Coinbase, Kraken and others: https://www.mdpi.com/2227-9091/7/4/111 (search summaries only; none measures Binance vs CEX.IO at seconds).
- Funding rate and returns: He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures" https://arxiv.org/abs/2212.06888 (pricing, not return forecasting; search summary); Brave New Coin test, "loose" link: https://bravenewcoin.com/insights/testing-theory-is-perpetual-swap-funding-rate-predictive ; K33 Research, negative 30-day funding before strong 90-day returns, seven episodes: https://www.theblock.co/post/315831/perp-signal-bitcoin-bottom-bullish-year-end-k33 (search summaries only).
- Data: https://data.binance.vision (spot 1s and 1m klines, USD-M fundingRate monthly, premiumIndexKlines 1d), https://www.bitstamp.net/api/v2/ (ticker, order_book, transactions, ohlc), https://trade.cex.io/api/spot/rest-public and wss://trade.cex.io/api/spot/ws-public (get_order_book, get_candles, order_book_subscribe, trade_subscribe).

### Files
All under `/tmp/claude-0/s/396923183262/scratchpad/goal_research/cross_venue/`:
- scripts/: collect_xv.py (live collector), l1_minutes.py, l1_robust.py, l1_power.py, l1_forward.py, fetch_fresh.py, l2_seconds_hist.py, live_parse.py, live_check.py, live_an.py, f_funding.py
- out/: l1_is.json, l1_ho.json, l1_robust.json, l1_forward.json, l2_IS.json, l2_HO.json, S13.npz, S15.npz, live_S13.json, live_S13_ideal.json, live_S15.json, live_S15_ideal.json, f_pred_is.json, f_pred_ho.json, funding_daily.csv, f_filter_is.json, f_filter_ho.json, f_filter_eq.pkl; HO opening markers L1_HO_OPENED, L2_HO_OPENED, F_HO_OPENED
- data/: live/ (S15 raw: cex.raw, bs_tick.raw, bs_book.raw, bs_trades.raw, cex_rest_book.raw), dl_funding/, dl_premium/, dl_bin1s/, fresh/, fresh_bin/
- S13 raw data were reused from the market-making study's collector (`goal_research/market_making/data/ws/cex.raw`, `data/rest/`).
