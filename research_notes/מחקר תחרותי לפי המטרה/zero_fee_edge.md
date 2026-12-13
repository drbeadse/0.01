# Re-measuring the realizable edge at the real cost (0% maker / 0% taker + 2 bp half-spread)

Status: PRE-REGISTRATION written 2026-12-13 before any rule below was run on historical data. Results are appended under
"RESULTS" further down, after the pre-registration, exactly as they came out. Scripts and raw outputs:
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/zero_fee_edge/`.

What was looked at before writing this (descriptive only, no rule run): the store's span and per-year coverage
(8,052,007 Bitstamp minutes, 2011-08-18 12:37 to 2026-12-09 04:43 UTC; volume-0 minutes 24-99% of minutes in 2011-2016,
1-8% from 2017), the price at the start and end of each year, the CEX.IO bid/ask series in the store (2024-09-30 to
2026-12-09, 1,152,000 minutes), a CEX.IO API test (bestBid/bestAsk candles work; `lastPrice` is not supported) and the pair
rules from `get_pairs_info` (baseMin 0.00026 BTC, quoteMin 10 USD, price tick 0.1 USD, lot 1e-8 BTC).

## PRE-REGISTRATION

### Periods
- HELD-OUT (H): the last 365 days, minutes from 2025-12-09 04:44 UTC to 2026-12-09 04:43 UTC. Opened ONCE, after the
  finalists below are frozen and written into this file. Note: this is the same year as the bot's "old vault"
  (`trials.BACKFILL`), already opened four times by other studies for other hypotheses. None of the rules below was scored on
  it before as far as the repository shows (the closest are R38/R48-R50 "small trends and steps at 0%", whose definitions
  are not in the repo). This opening is the fifth opening of that year and is counted as such.
- VALIDATION (V): the 365 days before H (2024-12-09 04:44 to 2025-12-09 04:43). In-sample.
- FIT (F): for family F1 (the 28 frames) all history before V, exactly measure.py's convention (so the only change against
  9.9.24 / V0.03 is the cost). For families F2-F4 (minute rules): 2017-01-01 to the start of V. Earlier years are not used for
  selection: volume-0 minutes were 24-99% of all minutes in 2011-2016 and spreads were wide, which would fake short-horizon
  mean reversion (bid-ask bounce in trade prints).

### Costs (per side)
- Z (primary, the measured cost): fee 0% maker and 0% taker. A market (taker) order pays the CEX.IO half-spread, 2 bp. A resting
  limit pays nothing and fills at its own price. No slippage beyond the touch for orders up to 100 USD (the CEX.IO book had
  about 500 USD at the best ask when checked).
- S10 (stress): 0.10% fee on every side, maker and taker, plus 2 bp for takers.
- S25 (stress): 0.25% fee on every side plus 2 bp for takers (the declared base tier is 0.25% taker / 0.15% maker, so S25 is
  slightly pessimistic for maker legs).
In measure.py terms: costs.Costs(fee_side=f, slip={10:2e-4,100:2e-4,1000:2e-4,10000:2e-4}) with f = 0, 0.001, 0.0025.

### Fill rules on Bitstamp minutes (conservative)
- A signal uses closes up to minute t. A market entry happens at the open of minute t+1, at open x (1 + 2 bp).
- A limit sell at X fills only in a minute strictly after the entry minute, and only if that minute's high > X x (1 + 1 bp)
  (a 1 bp trade-through, against queue position and Bitstamp/CEX.IO basis noise). Fill price X.
- A limit buy at X fills only if the minute's low < X x (1 - 1 bp). Fill price X (or the minute's open x (1 + 2 bp) if the open is
  already below X, i.e. the order would cross).
- A time exit is a market sell at the close of the last minute x (1 - 2 bp).
- F1 reuses measure.py's own functions unchanged (strict > without the 1 bp, as registered in 9.9.24).

### Families and variants (each variant counts as one trial at each cost level)
- F1, the 28 frames (measure.frame_report, 100 USD order): 'open' (market buy at the candle's open, limit sell at entry x (1+p),
  else market sell at the close) and 'pull' (limit buy d under the open, limit sell p above the entry from a later minute, else
  market at the close). p (and d) chosen in F by measure.py (the highest lower bound among the quantile candidates), judged in V.
  28 x 2 = 56 variants. Also reported: gross moves, net moves and the excess over simply holding the candle (net - body).
- F2, mean reversion after an N-minute drop (long only, one position at a time):
  - F2a, volatility-scaled: buy if c_t / c_{t-N} - 1 <= -k sigma_N, where sigma_N = sigma_1 sqrt(N) and sigma_1 = the standard
    deviation of 1-minute log returns over the previous 1440 minutes. Exit at a limit entry x (1 + j sigma_N), else at market
    after T minutes. N in {5, 15, 60, 240}, k in {2, 3, 4, 6}, j in {0.5, 1, 2}, T in {N, 4N}: 96 variants.
  - F2b, fixed percent: drop x in {0.5, 1, 2, 4}%, target y in {0.1, 0.3, 1.0}%, N in {5, 15, 60, 240}, T in {N, 4N}: 96 variants.
- F3, breakout continuation (long only):
  - F3a: buy when c_t is above the highest high of the previous N minutes. Exit at a limit entry x (1 + j sigma_N), or (j = inf)
    no target, else at market after T. N in {15, 60, 240, 1440}, j in {1, 2, inf}, T in {N, 4N}: 24 variants.
  - F3b, Donchian: in when c_t > the highest high of the previous N minutes, out when c_t < the lowest low of the previous N/2.
    N in {1 day, 3 days, 1 week, 4 weeks}: 4 variants.
- F4, a long-only ladder around a moving anchor: K lots of 1/K of the capital; lot i rests as a buy limit at A x (1 - i g),
  i = 1..K, where A is the anchor of the previous minute; a filled lot rests as a sell limit at its fill x (1 + g).
  Anchor in {EMA of closes span 60 min, EMA span 1440 min, last-flat (A = the close while the ladder holds nothing; frozen
  while it holds anything)}; g in {0.10, 0.20, 0.35, 0.50, 1.0, 2.0}%; K in {3, 5} (5 is the most the minimum order allows on
  a ~80 USD account); a lot older than T_max is sold at market, T_max in {1 day, never}: 72 variants.
- Total per cost level: N = 56 + 192 + 28 + 72 = 348 variants. Bar t_required(348) = sqrt(2 ln 348) + 0.5 = 3.92
  (consensus._t_required / measure.t_required).

### Statistics
- F2-F4: a daily P&L series over every calendar day of the period, as a fraction of the account (single-position rules use
  the whole account per trade; the ladder uses 1/K per lot). Trade P&L is booked on its exit day; the ladder is marked to market
  at each day's close. Primary statistic: the t of the daily EXCESS over an exposure-matched hold, daily P&L - e x BTC's daily
  return, e = the strategy's average exposure in that period (beta from the trend is not an edge). Also reported: raw net t,
  trades, hit rate, mean per trade, annualized return, max drawdown, exposure.
- F1: measure.py's per-candle t of the net result, and separately the excess over holding the candle (net - body).
- Deflated Sharpe (trials.Trials.dsr, Bailey and Lopez de Prado) for each finalist with N = 348 and the variance of Sharpe
  across the variants of the same cost level.

### Finalists (frozen before H is opened), per cost level
- F2-F4: a variant is a finalist if its in-sample (F + V) excess t >= 3.92, its F-period excess mean > 0 and its V-period excess
  mean > 0. At most 5 per family (F2, F3, F4), the ones with the highest in-sample excess t.
- F1: a cell is a finalist if measure.py calls it 'alive' ('חי') with bar = 3.92 (V-year t >= 3.92 and F mean > 0).
- If a family has no finalist, its best in-sample variant is still shown on H as DESCRIPTIVE ONLY and cannot "survive".

### Confirmation on H (once)
- One-sided p of the held-out excess t (normal approximation) for every finalist of a cost level; Holm-Bonferroni across all
  finalists of that cost level at family-wise alpha = 0.05. SURVIVES = Holm pass and held-out excess mean > 0. Also reported:
  whether the held-out RAW net mean is > 0 (it can be negative in a falling year even for a true edge) and whether the held-out
  t clears 3.92.
- Primary verdict at Z. At S10 and S25 the whole selection is re-run at that cost (its own finalists), and the Z finalists are
  also shown at the higher cost with their parameters fixed.
- Each finalist is replayed on CEX.IO's own bid/ask minutes for H (signal from Bitstamp, as the bot sees it; buy at the ask,
  sell at the bid; a sell limit fills when the bid high > X, a buy limit when the ask low < X; fees per cost level).
- Robustness for finalists (reported, not a gate): entry one minute later; 0 bp and 3 bp trade-through; each year.

### Counting
Every run, including reruns after a bug, is appended to `trials.jsonl` in the scratch folder, and the final count is reported.

### FROZEN BEFORE OPENING H (written 2026-12-13, after the in-sample runs, before any held-out number was computed)
In-sample runs done: F1 (28 frames x 2 kinds x 3 cost levels, measure.frame_report), F2-F4 (292 variants x 3 cost levels x
F and V). One bug was found and fixed before freezing: the ladder could buy a lot with cash it no longer had (implicit leverage
after realized losses; seen as negative exposure at S25). Fixed (a lot spends min(1/K, cash)), the simulators were checked
against plain-Python references (`check_sims.py`, both match), and F2-F4 were re-run. The rerun is counted (72 ladder
variants x 3 levels re-scored); F2/F3 numbers did not change.

Finalists at Z (in-sample excess t >= 3.92, F and V excess means > 0, at most 5 per family):
| id | rule | family | in-sample excess t | F excess t | V excess t | daily SR | DSR (pre-registered: cross-sectional var of SR) |
|---|---|---|---|---|---|---|---|
| 167 | buy after a 4% drop in 60 min, sell at +1% or after 240 min | F2 | 5.63 | 5.53 | 1.44 | 0.099 | 0.00 |
| 190 | buy after a 4% drop in 240 min, sell at +1% or after 240 min | F2 | 4.66 | 4.53 | 1.08 | 0.082 | 0.00 |
| 267 | ladder, EMA-1440 anchor, g = 2%, K = 5, no time stop | F4 | 4.23 | 4.13 | 1.70 | 0.074 | 0.00 |
| 243 | ladder, EMA-60 anchor, g = 2%, K = 5, no time stop | F4 | 4.11 | 4.12 | 0.32 | 0.072 | 0.00 |
| 239 | ladder, EMA-60 anchor, g = 1%, K = 5, no time stop | F4 | 4.09 | 3.96 | 1.89 | 0.072 | 0.00 |
- F1: no cell is 'alive' at Z, S10 or S25 (Z: 12 dead, 22 not decided, 13 interesting; the 'open' cells pick a target so high it is
  almost never hit, i.e. they degrade to "hold the candle"). No F1 finalist.
- F3: no variant reaches 3.92 at any cost level (best: Donchian 1 week, 1.86 at Z). Shown on H as descriptive only.
- S10 and S25: NO finalist in any family (best at S10: ladder id 267, 3.65; MR id 167, 3.13. Best at S25: ladder 267, 2.70).
  So by the registered rule nothing can survive at 0.10% or 0.25%; the Z finalists are shown at those costs as a report.
- The pre-registered DSR is 0.00 for every finalist: the variance of daily Sharpe across the 292 variants (0.0159) is dominated by
  structurally losing high-turnover rules, which pushes the luck level to about 0.37 per day. A sensitivity with the null variance
  1/n (trials.dsr's default) is reported in RESULTS; it is not the registered number.
Holm on H: 5 finalists at Z, alpha 0.05 one-sided.

---

## RESULTS (appended after the run; nothing above was changed after the held-out year was opened)

### שורה תחתונה (בעברית)
- **עמלה 0% לא יוצרת יתרון במחיר לבדו.** ב-28 הטווחים (כלל היעד של measure.py) אין אחוז בר-מימוש גם בעלות 0% + 2bp מרווח:
  0 תאים "חיים" ב-0%, ב-0.10% וב-0.25%. העלות הנמוכה רק מצמצמת את ההפסד; היא לא הופכת אותו לרווח.
- **292 כללים מכניים חדשים** (חזרה לממוצע אחרי ירידה, פריצה, סולם/רשת סביב עוגן נע), כולם long-only: 5 עברו את הסינון
  בתוך המדגם ב-0% (2 כללי "קנה אחרי קריסה של 4%" ו-3 סולמות רחבים של 1%-2% בלי סטופ זמן). **אף אחד לא שרד בשנה הסגורה**
  (Holm, אלפא 0.05): הטוב ביותר, "קנה אחרי ירידה של 4% בשעה, מכור ב-+1% או אחרי 4 שעות", נתן +7.9% בשנה מעל החזקה מותאמת
  חשיפה, t = 1.59, p = 0.056, 18 עסקאות, בשנה שבה הביטקוין ירד 47%. הכיוון נשמר, העוצמה לא מספיקה.
- **ב-0.10% וב-0.25% לצד: אף כלל לא הגיע אפילו לסינון בתוך המדגם.** כלומר, אם המבצע של 0% ייגמר, גם המועמדים הקרובים נעלמים.
- **מה כן משתנה ב-0%:** מחיר הביצוע של הליבה (V7) כמעט אפס (2bp לצד, ובשנה האחרונה חצי המרווח החציוני ב-CEX.IO היה 0.67bp).
  זה פותח מחדש רעיונות שנפסלו בגלל תחלופה, למשל תקרת התנודתיות של V0.06 (נבדקה ב-0.25% לכל שינוי). זה לא נבדק כאן.

### Bottom line (English)
1. **F1, the 28 frames: still no realizable percent at the real cost.** 0 'alive' cells at Z, S10 and S25. In-sample at Z: 12 dead,
   22 not decided, 13 interesting. The 'open' rule picks a target so high it is almost never hit, so it degrades to "hold the
   candle minus 4 bp". The 'pull' rule (a limit buy under the open) loses even at zero fee on every frame up to 1h (V-year t from
   -9.2 at 5m to -1.2 at 30m): the limit fills when the price is falling through it (adverse selection).
2. **F2-F4, 292 minute rules: 5 finalists at Z, 0 at S10, 0 at S25. 0 survive the held-out year at any cost.**
3. **Why zero fee does not create an edge:** on a price path with no autocorrelation, any take-profit/limit rule has an expected
   value of about drift x time-in-market minus the spread paid (optional stopping). The fee only sets how negative that is.
   An edge needs autocorrelation. Here the data say: 5-15 minute dips CONTINUE (all 24 vol-scaled variants with N = 5 lose
   in-sample and on H, even at 0 fee). Breakouts of 15 min to 1 day mostly fail (19 of 24 negative in-sample, 21 of 24 on H, at 0 fee). Only rare, extreme drops
   (4% in 1-4 h) bounce, and only wide no-stop ladders (buy dips of 1-2%, hold until +1-2%) keep a small positive excess.

### F1: gross -> net -> realizable, per frame (Bitstamp, 100 USD order)
Costs in measure.py terms: Z = 0.02% (market in, limit out), 0.04% (market in and out), 0% (limit in and out). S10 = 0.22% / 0.24% /
0.20%. S25 = 0.52% / 0.54% / 0.50%. "up > cost" = share of candles whose open-to-high exceeds the market-in/limit-out cost.
V-year = 2024-12-09 to 2025-12-09 (in-sample hold). H = held-out year, parameters fixed in-sample.
| frame | candles before H | up p50 % | down p50 % | range p50 % | abs body p50 % | up > cost: Z / S10 / S25 (% of candles) | open @Z: p %, V-year net %, t | pull @Z: d %, p %, V net %, t | verdict Z open/pull | H net @Z open / pull (t) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 7,526,407 | 0.000 | 0.000 | 0.032 | 0.013 | 33.8 / 4.2 / 0.8 | 0.65, -0.0404, -498.89 | — | מת / — | -0.0395 (-449.34) / — |
| 5m | 1,505,281 | 0.049 | -0.055 | 0.166 | 0.068 | 61.3 / 16.3 / 4.1 | 1.43, -0.0404, -94.23 | 0.35, 0.32, -0.0011, -9.17 | מת / מת | -0.0400 (-89.08) / -0.0013 (-8.93) |
| 10m | 752,641 | 0.084 | -0.095 | 0.254 | 0.100 | 69.7 / 25.0 / 7.7 | 2.03, -0.0404, -46.72 | 0.50, 0.46, -0.0012, -5.02 | מת / מת | -0.0404 (-44.50) / -0.0015 (-4.88) |
| 15m | 501,760 | 0.110 | -0.127 | 0.321 | 0.126 | 73.4 / 30.9 / 10.6 | 2.45, -0.0405, -31.49 | 0.61, 0.56, -0.0010, -2.95 | מת / מת | -0.0408 (-30.04) / -0.0018 (-4.26) |
| 30m | 250,880 | 0.168 | -0.190 | 0.467 | 0.178 | 79.2 / 42.2 / 17.8 | 3.46, -0.0404, -15.68 | 0.87, 0.79, -0.0008, -1.18 | מת / מת | -0.0422 (-15.68) / -0.0021 (-2.45) |
| 1h | 125,440 | 0.252 | -0.281 | 0.683 | 0.250 | 84.0 / 53.9 / 27.5 | 4.92, -0.0411, -7.92 | 1.23, 1.14, -0.0022, -1.52 | מת / מת | -0.0455 (-8.56) / -0.0012 (-0.77) |
| 2h | 62,720 | 0.369 | -0.406 | 0.997 | 0.362 | 87.7 / 64.5 / 39.1 | 7.11, -0.0413, -4.03 | 1.77, 1.65, 0.0025, 0.98 | מת / לא הוכרע | -0.0515 (-4.77) / -0.0030 (-1.02) |
| 3h | 41,813 | 0.462 | -0.503 | 1.240 | 0.436 | 89.5 / 69.8 / 46.3 | 8.54, -0.0423, -2.73 | 2.20, 6.34, 0.0011, 0.27 | לא הוכרע / לא הוכרע | -0.0582 (-3.76) / 0.0020 (0.40) |
| 4h | 31,360 | 0.554 | -0.593 | 1.458 | 0.511 | 90.7 / 74.0 / 52.0 | 10.05, -0.0407, -1.97 | 2.53, 2.41, 0.0073, 1.38 | לא הוכרע / לא הוכרע | -0.0648 (-3.13) / 0.0033 (0.55) |
| 6h | 20,906 | 0.689 | -0.737 | 1.828 | 0.636 | 92.0 / 78.1 / 58.6 | 11.77, -0.0424, -1.37 | 3.13, 2.31, 0.0041, 0.62 | לא הוכרע / לא הוכרע | -0.0766 (-2.45) / 0.0010 (0.11) |
| 10h | 12,544 | 0.927 | -0.971 | 2.450 | 0.854 | 93.5 / 82.3 / 66.1 | 7.69, -0.0468, -0.91 | 4.06, 3.13, 0.0083, 0.84 | לא הוכרע / מעניין | -0.0986 (-1.84) / -0.0133 (-0.71) |
| 12h | 10,453 | 1.011 | -1.111 | 2.721 | 0.951 | 94.1 / 84.8 / 69.6 | 8.67, -0.0427, -0.68 | 4.54, 2.72, 0.0089, 0.79 | לא הוכרע / מעניין | -0.1098 (-1.78) / 0.0178 (0.88) |
| 1d | 5,227 | 1.535 | -1.587 | 4.085 | 1.501 | 95.6 / 88.8 / 77.5 | 12.91, -0.0461, -0.39 | 6.46, 9.36, 0.0470, 1.79 | לא הוכרע / מעניין | -0.1907 (-1.45) / -0.0271 (-0.76) |
| 2d | 2,613 | 2.321 | -2.290 | 6.113 | 2.263 | 97.4 / 92.8 / 84.1 | 33.09, -0.0549, -0.24 | 9.47, 13.16, 0.0704, 2.11 | לא הוכרע / מעניין | -0.3359 (-1.22) / -0.0586 (-0.49) |
| 3d | 1,742 | 2.947 | -2.906 | 7.838 | 2.999 | 97.1 / 93.7 / 88.1 | 33.60, -0.0523, -0.15 | 0.45, 33.60, 0.0174, 0.06 | לא הוכרע / מעניין | -0.4519 (-0.98) / -0.4049 (-0.93) |
| 1w | 747 | 5.376 | -4.134 | 12.683 | 5.173 | 98.0 / 94.7 / 91.3 | 39.28, -0.1168, -0.16 | 17.69, 4.81, 0.0925, 1.00 | לא הוכרע / מעניין | -1.0603 (-1.11) / 0.0721 (0.40) |
| 2w | 373 | 8.351 | -6.143 | 20.803 | 7.962 | 98.1 / 96.8 / 94.9 | 40.03, 1.1751, 0.77 | 16.52, 5.54, 0.3337, 1.67 | מעניין / מעניין | -1.2458 (-0.76) / 0.1096 (0.44) |
| 3w | 249 | 9.964 | -6.544 | 25.875 | 10.276 | 98.0 / 95.6 / 94.8 | 69.62, 3.7856, 1.94 | 33.59, 9.04, 0.0000, 0.00 | מעניין / לא הוכרע | -1.6564 (-0.53) / 0.5652 (1.00) |
| 1M | 172 | 13.878 | -9.140 | 35.156 | 13.761 | 99.4 / 98.8 / 97.1 | 69.01, 4.3931, 1.86 | 21.73, 13.33, 0.7730, 1.90 | מעניין / מעניין | -2.4903 (-0.56) / 1.0511 (0.85) |
| 2M | 86 | 24.494 | -13.674 | 51.826 | 22.699 | 98.8 / 98.8 / 97.7 | 100.19, 13.5200, 2.60 | 30.56, 4.72, 0.4722, 2.08 | מעניין / מעניין | -0.0449 (-0.00) / 0.9444 (1.00) |
| 4M | 43 | 44.535 | -17.031 | 88.136 | 33.414 | 97.7 / 97.7 / 95.3 | 34.98, 10.0995, 1.55 | 30.77, 27.26, 0.2850, 0.12 | לא הוכרע / לא הוכרע | -4.9507 (-0.63) / 13.6311 (1.00) |
| 6M | 28 | 67.015 | -22.349 | 146.487 | 49.417 | 96.4 / 96.4 / 96.4 | 23.11, 12.7440, 1.90 | 7.76, 1.92, 1.5066, 6.90 | לא הוכרע / לא הוכרע | — / — |
| 1Y | 14 | 147.184 | -20.277 | 289.807 | 107.520 | 100.0 / 100.0 / 100.0 | 37.45, 7.0587, 0.36 | 60.45, 593.67, -6.0521, -1.30 | לא הוכרע / לא הוכרע | — / — |
| 2Y | 7 | 37.615 | -66.517 | 575.676 | 57.982 | 100.0 / 100.0 / 100.0 | 35.98, -7.0223, -0.29 | 30.48, 35.98, 35.9795, 0.00 | לא הוכרע / לא הוכרע | — / — |
| 3Y | 5 | fewer than 8 candles | | | | | | | | |
| 4Y | 4 | fewer than 8 candles | | | | | | | | |
| 6Y | 2 | fewer than 8 candles | | | | | | | | |
| 8Y | 2 | fewer than 8 candles | | | | | | | | |

Reading: at zero cost the median move beats the cost from 5 minutes up (61% of 5m candles rise more than 2 bp from the open), but a
move that beats the cost is not an edge: the falls are as large, and no mechanical target captures more than it gives back. The
'open' cells on H lose about 4 bp a candle more than holding (their target is almost never reached). Every positive H cell is a
'pull' cell on a frame of 3 hours or more with t at most 1.0. This repeats 9.9.24 and V0.03 at the new cost; the conclusion
"no realizable percent from the price alone" does not change with a 0% fee.

### F2-F4 in-sample, by sub-family (Z unless stated)
| sub-family | variants | in-sample excess t: median / max / share > 0 | H excess t: median / share > 0 | trades in-sample (median) |
|---|---|---|---|---|
| F2a mean reversion, vol-scaled | 96 | -1.28 / 2.51 / 35% | -1.62 / 15% | 1,784 |
| F2b mean reversion, fixed % | 96 | -4.00 / 5.63 / 17% | -1.12 / 25% | 7,355 |
| F3a breakout + target/time | 24 | -6.07 / 0.93 / 21% | -2.96 / 12% | 12,712 |
| F3b Donchian 1d-4w | 4 | 1.43 / 1.86 / 100% | 0.44 / 75% | 310 |
| F4 ladder | 72 | 1.39 / 4.23 / 64% | 0.19 / 57% | 6,080 |
| same at S10: F2a / F2b / F3a / F3b / F4 | | max 1.14 / 3.13 / 0.02 / 1.67 / 3.65 | | |
| same at S25: F2a / F2b / F3a / F3b / F4 | | max 0.74 / -1.51 / -0.82 / 1.38 / 2.70 | | |

Structure (Z, in-sample): fixed-% mean reversion is negative for every drop of 0.5% and 1% (48/48 variants), mixed at 2%, and
best at 4%. Vol-scaled reversion at N = 5 min is negative in 24/24 variants and at N = 15 in 22/24. Ladders with a 1-day time stop
(selling after a fall) lose (median t -4.23); ladders with no time stop are positive in 36/36 variants in-sample AND in 36/36 on
H, but small (H median t 0.23). Wider steps are better (g = 2%: median in-sample t 2.59; g = 0.1%: -1.98). Rank correlation of
in-sample t and H t across the 292 variants: 0.82 (Z), 0.91 (S10), 0.93 (S25). That stability comes mostly from the cost
structure (high-turnover rules lose in both periods), not from a winning rule.

### The 5 finalists on the held-out year (2025-12-09 to 2026-12-09, BTC -47.25%), opened once
Holm: 5 finalists, one-sided, family-wise alpha 0.05 (thresholds 0.010, 0.0125, 0.0167, 0.025, 0.05).
| rule | cost | H excess t | one-sided p | Holm | excess %/yr | raw %/yr | trades | hit % | max DD % | CEX.IO replay: raw %/yr, excess t |
|---|---|---|---|---|---|---|---|---|---|---|
| MR: -4% in 60 min, +1% or 240 min | Z | 1.59 | 0.056 | fail | +7.90 | +7.80 | 18 | 88.9 | -3.2 | +5.59, 1.10 |
| | S10 | 0.90 | 0.18 | fail | +4.30 | +4.20 | 18 | | -4.6 | +2.19, 0.45 |
| | S25 | -0.21 | 0.58 | fail | -1.09 | -1.19 | 18 | | -6.7 | -2.89, -0.50 |
| MR: -4% in 240 min, +1% or 240 min | Z | 0.01 | 0.49 | fail | +0.12 | -0.45 | 47 | 66.0 | -10.7 | +1.33, 0.26 |
| | S10 | -0.93 | 0.82 | fail | -9.24 | -9.81 | 47 | | -14.5 | -8.23, -0.89 |
| | S25 | -1.91 | 0.97 | fail | -23.25 | -23.82 | 47 | | -24.4 | -22.55, -1.97 |
| ladder EMA-1440, g 2%, K 5, no stop | Z | 0.61 | 0.27 | fail | +4.20 | -10.98 | 23 | 100 | -22.6 | -12.97, 0.32 |
| | S10 | 0.48 | 0.31 | fail | +3.30 | -11.95 | | | -22.9 | -13.74, 0.23 |
| | S25 | 0.29 | 0.39 | fail | +1.95 | -13.41 | | | -23.4 | -14.90, 0.08 |
| ladder EMA-60, g 2%, K 5, no stop | Z | 0.62 | 0.27 | fail | +2.31 | -5.33 | 11 | 100 | -8.4 | -6.92, 0.27 |
| | S10 | 0.53 | 0.30 | fail | +1.85 | -5.79 | | | -8.8 | -7.22, 0.16 |
| | S25 | 0.38 | 0.35 | fail | +1.17 | -6.47 | | | -9.4 | -7.66, -0.01 |
| ladder EMA-60, g 1%, K 5, no stop | Z | 0.33 | 0.37 | fail | +1.39 | -15.00 | 23 | 100 | -21.1 | -16.20, 0.06 |
| | S10 | 0.12 | 0.45 | fail | +0.50 | -15.95 | | | -21.8 | -16.90, -0.11 |
| | S25 | -0.21 | 0.58 | fail | -0.83 | -17.36 | | | -22.9 | -17.96, -0.37 |
Average exposure on H: MR 60-min 0.2%, MR 240-min 1.1%, ladders 14%-31% (the ladders end the falling year holding lots bought
on the way down: "100% hit" counts only the lots that were sold). None clears 3.92; none passes Holm; 4 of 5 keep a positive
excess at Z. On CEX.IO's own bid/ask the MR rule keeps +5.6%/yr (17 trades), and the ladders lose about 1.2-2.0 points more than
on Bitstamp (fewer fills: 7-18 sells instead of 11-23).
Robustness on H at Z (not a gate): MR 60-min entry one minute later t 1.56, trade-through 0 bp 1.59, 3 bp 1.12. Ladders: 0 bp
0.33-0.62, 3 bp 0.29-0.57.
Descriptive only (not eligible to survive): Donchian 1 week, H raw +3.2%/yr against BTC -47%, excess +19.6%/yr, t 0.64. That is
trend following, the V7 core's own territory. The best H variants overall (MR -4% in 60 min with small targets, t 2.78) had
NEGATIVE in-sample t (-3.64): picking them now would be selection on the held-out year.

### What zero fee is worth to the near-misses (in-sample, Z vs stress)
| rule | in-sample excess t at Z / S10 / S25 | 2022-2025 only (Z): excess %/yr, t, trades | years of forward data for t = 2 / t = 3.92 at the 2022-2025 Sharpe |
|---|---|---|---|
| MR -4%/60 min | 5.63 / 3.13 / -1.51 | +7.8, 2.42, 77 | 2.7 / 10.3 |
| MR -4%/240 min | 4.66 / 0.16 / -6.34 | +12.2, 2.24, 226 | 3.1 / 12.1 |
| ladder EMA-1440 2% | 4.23 / 3.65 / 2.70 | +5.1, 1.35, 155 | 8.7 / 33.4 |
| ladder EMA-60 2% | 4.11 / 3.47 / 2.42 | +4.3, 1.76, 86 | 5.1 / 19.7 |
| ladder EMA-60 1% | 4.09 / 2.86 / 0.70 | +8.1, 2.86, 307 | 1.9 / 7.4 |
- The MR rules' in-sample strength comes mostly from 2017, 2018 and 2021 (excess +94%, +69%, +92% of the account in those years
  for the 60-min rule; +5% to +9% a year in 2022-2025). The edge, if real, has shrunk with Bitcoin's volatility.
- The ladders lose (in excess terms) in bear years (2018, 2022) and in the held-out year in raw terms; their excess is the price of holding lots
  bought on the way down.
- DSR: the registered version (luck level from the cross-sectional variance of Sharpe across the 292 variants) is 0.00 for all
  five. With the null variance 1/n (trials.dsr's default, a sensitivity, not the registered test): 0.996, 0.950, 0.873, 0.872,
  0.846. Harvey-Liu haircut at N = 348: t 5.63 -> 4.52, 4.66 -> 3.26, 4.23 -> 2.65, 4.11 -> 2.46, 4.09 -> 2.43.

### CEX.IO against Bitstamp (the venue the bot trades on)
Data: the store's CEX.IO bestBid/bestAsk minutes (2024-09-30 to 2026-12-09, 1,152,000 minutes, 0 holes), plus a fresh pull from
`trade.cex.io/api/spot/rest-public/get_candles` (2026-12-03 to 2026-12-13 22:15; identical to the store on the 8,642 overlapping
minutes, max difference 0.0) and fresh Bitstamp minutes from `www.bitstamp.net/api/v2/ohlc/btcusd/` (2026-12-09 to 12-13).
| measure | all 2024-09..2026-12 | V year | H year | fresh 2026-12-09..13 |
|---|---|---|---|---|
| basis, CEX mid vs Bitstamp close, bp: p5 / p50 / p95 | -5.1 / 0.0 / +6.4 | -5.2 / -0.3 / +5.3 | -5.1 / +0.6 / +7.1 | -2.7 / +1.3 / +4.9 |
| CEX spread at the minute's close, bp: p50 / p75 / p95 | 0.02 / 3.6 / 8.0 | 0.01 / 1.1 / 7.3 | 1.3 / 3.9 / 7.0 | 3.8 / 7.1 / 7.5 |
| half-spread mean, bp | | 0.57 | 1.13 | about 2 |
- Basis standard deviation 4.4 bp; autocorrelation 0.77 at 1 min, 0.23 at 60 min, 0.05 at a day: the venues drift apart for
  minutes, not for hours. In minutes when Bitstamp moved more than 1%: basis p5 / p95 = -45 / +33 bp. At the next minute after a
  4%-in-60-min trigger (276 cases): CEX ask open minus Bitstamp open p5 / p50 / p95 = -17 / +2 / +18 bp.
- The 2 bp half-spread used for Z is about right for December 2026 and pessimistic for the held-out year (mean 1.1 bp).
- Limit fills: a buy limit d under the minute's open, within 60 minutes. d = 5 bp: Bitstamp says filled 80.2%, CEX 75.1%, only
  Bitstamp 7.4%; d = 20 bp: 48.4% vs 44.2% (5.3% only Bitstamp); d = 100 bp: 5.3% vs 4.9%. Bitstamp minutes overstate CEX fills
  by about a tenth for targets of 5-20 bp, which is why the CEX replay of the ladders shows fewer sells.
- CEX.IO trades in only 14.6% of minutes (fresh data; median volume 0 BTC per minute, against 0.38 BTC on Bitstamp). A resting
  order there fills mostly when the quotes move through it; queue position at the touch was not modelled.

### Minimum order size (CEX.IO `get_pairs_info`: baseMin 0.00026 BTC, quoteMin 10 USD, tick 0.1 USD, lot 1e-8 BTC)
- At 47,500 USD a minimum lot is 12.4 USD (0.00026 BTC); at 90,000 USD it was 23.4 USD. The ~80 USD account fits 3-6 lots.
- Single-position rules (F2, F3) use the whole idle cash: feasible. A 4% crash-buy needs at least one lot of idle USD; when the V7
  core is fully invested there is none.
- A K = 5 ladder needs 5 lots = 62-117 USD of idle cash depending on the price: on an 80 USD account it fits only when the core is
  out of the market and the price is under ~61,500 USD; otherwise K = 3 or less. A lot of 16 USD at g = 2% earns 0.32 USD a round
  trip.
- In dollars on 80 USD over the held-out year: MR 60-min +6.2 USD (Bitstamp) / +4.5 USD (CEX replay); ladders -4 to -13 USD;
  BTC buy-and-hold -38 USD.

### Which rules survive
| cost per side | F1 (28 frames) | F2 mean reversion | F3 breakout / Donchian | F4 ladder |
|---|---|---|---|---|
| 0% + 2 bp half-spread | none | none (2 finalists, both failed H) | none (no finalist) | none (3 finalists, all failed H) |
| 0.10% | none | none (no finalist) | none | none (no finalist) |
| 0.25% | none | none (no finalist) | none | none (no finalist) |

### Count of trials
Per cost level 348 variants (56 F1 + 292 F2-F4), at 3 cost levels = 1,044 variant-cost cells. Plus one full re-score of the 72
ladder variants x 3 levels after the bug fix (216 cells), 7 rules x 3-4 robustness checks x 3 levels, and 5 descriptive
post-2022 runs. The held-out year was opened once by this study; it is the fifth opening of that year in the repository's
history. Log: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/zero_fee_edge/trials.jsonl`.

### What this means for the goal (growing the real account)
1. The 0% fee does not unlock a short-horizon, price-only edge. Spending more effort on minute/hour take-profit grids,
   dip-buying or breakout rules on the price alone is not where the account's growth will come from.
2. The 0% fee does change the cost of the CORE: trading V7's exposure now costs about 1-2 bp a side instead of 25-27 bp.
   Turnover-heavy refinements of the core that failed or were never tried because of cost should be re-tested at this cost
   under a new pre-registration: V0.06 test 5 (volatility cap, charged 0.25% a change), finer exposure steps, daily
   re-balancing toward the target, and maker-first execution with no time pressure. They need a new held-out period (the
   forward vault from 2026-12-13), because this year has now been opened five times.
3. Two near-misses are worth a forward shadow, not money: (a) the crash-buy (buy idle USD after -4% in 60 min, sell at +1% or
   after 4 h), held-out +7.9%/yr excess with exposure 0.2%; (b) a wide no-stop ladder on idle cash (g 1-2%), positive excess in
   36/36 no-stop variants on H but t below 1 and a 21-23% drawdown in the falling year. At their 2022-2025 strength, t = 2
   needs about 2-9 more years of data; t = 3.92 needs 7-33 years. They cannot be confirmed fast.
4. Every near-miss depends on the fee staying at 0%: at 0.10% none reaches the in-sample bar, at 0.25% the MR rules turn
   negative. The bot must check the fee charged on every fill and switch these off at once if it is no longer 0%.

### Caveats and gaps
- The held-out year is a single, unusual year (BTC -47%). Long-only rules lose in raw terms there almost whatever their edge.
  The excess-over-exposure-matched-hold statistic handles beta, not regime.
- This year was opened four times before by other studies. None of the rules here was scored on it before, as far as the
  repository shows (R38 and R48-R50 "steps at 0%" are not defined in the repo).
- Bitstamp minutes, not CEX.IO, are the long history. The CEX replay covers only the V and H years (2024-09 onward).
  bestBid/bestAsk candles give the extreme quotes of each minute; queue position, partial fills, and the spread inside a
  minute are not modelled. Taker slippage beyond the touch was assumed 0 for orders up to 100 USD (about 500 USD at the best
  ask when checked).
- The registered DSR (cross-sectional variance) is very harsh because the variant set contains structurally losing rules; the
  null-variance version is given as a sensitivity only.
- F1 reuses measure.py unchanged, including its strict-touch fill rule (no 1 bp trade-through) and its quantile candidates.
- Not studied here: market making (CEX.IO's spread was 1 tick in more than half the minutes of the V year, so there is little
  spread to earn), order-book or flow signals, other assets.

### Web sources
- CEX.IO fee tiers, base tier 0.25% taker / 0.15% maker for under 10,000 USD of 30-day volume (secondary sources; the official
  page was not reachable from here): https://www.daytrading.com/cex-io , https://www.bitdegree.org/crypto/tutorials/cex-io-fees ,
  https://tradersunion.com/brokers/crypto/view/cex.io/fees/
- CEX.IO pair rules (fetched directly): POST https://trade.cex.io/api/spot/rest-public/get_pairs_info {"pairs":["BTC-USD"]};
  candles: https://trade.cex.io/api/spot/rest-public/get_candles ; order book: .../get_order_book
- Intraday negative autocorrelation at 1-4 h in BTC, larger moves revert more (De Nicola, Ledger): https://ledger.pitt.edu/ojs/ledger/article/view/213
  (search summary only; the cost treatment was not verified). Turn-of-the-candle effect at 1-minute frequency:
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10015199/ (search summary only).
- arXiv and most documentation sites are blocked from this machine; the claims above come from search summaries where marked.

### Files
Scripts and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/zero_fee_edge/` (common.py, load.py, sims.py,
rules.py, check_sims.py, f1.py, run_is.py, robust_is.py, run_h.py, basis.py, venue.py, fetch_cex.py; f1_Z/S10/S25.json,
is_results.json, is_results_v1_buggy_ladder.json, finalists.json, robust_is.json, h_results.json, basis.json, dsr_power.json,
f1_table.md, trials.jsonl, cexapi_raw/recent.npz, bitstamp_raw/recent.npy).
