# Pre-registration, 9.2 research round, part b (written 2026-11-15 after the results of part a, before any result below was computed)
Costs as in part a. Judged from 2022-01-01. Everything is reported.

R12e-live (no gate; the reference numbers of the live engine): R12e as the bot can run it: without the exchange net flow (the free live
  on-chain source does not carry it), the other 30 features and the same two models. Reported: Brier skill and t, the four targets.
  The walk-forward forecasts of this variant are the ones used by R18e and R4b.
R18e (gated harvest, D): the hourly harvest ladder (k1 m2 widen1, 30-day daily volatility) that buys only in hours whose 4-hour up-chance
  (R12e-live, made at the open of the hour) is at least 2 points above its base rate; sells are never gated. Against the same ladder
  without the gate. Pass = ALL: final higher from 2022; better in >= 3 of the 5 years; max drawdown not worse by more than 2 points.
R4b (continuous brain, D): R4's plan from the 200 most similar past hours (buy at the analogs' 25th-percentile low of the next 4 hours,
  target at their median high, exit after 4 hours), placed only in the hours of the same gate as R18e, instead of R4's own condition.
  Pass (R4's gate) = mean net per trade > 0 with t >= 2.4, and >= 3 of 5 years positive.
R24 (the map of the future; a calibration gate): paths by filtered historical simulation as written at the top of app/futuremap.py
  (a 0.06, b 0.92, long-run variance of 1095 days, blocks of 5 days, 400 paths per day). Every day from 2022: the 10%-90% band of the
  return after 7 and after 30 days, from data before that day only, against what happened.
  Pass = ALL: inside the band 75%-85% of the time at 7 days and 72%-88% at 30 days; below the band and above it each 6%-14% at 7 days
  and 4%-16% at 30 days.
R25 (levels by the type of day; R23 said weekends move 0.6 of the other days): the day's level multipliers (app/fwdplan.py) fitted on
  2016-2021 separately for Saturday-Sunday and for Monday-Friday, against one multiplier for all days. Measured from 2022 in each
  group: the mean absolute gap, in points, between the declared touch chance and the touch rate, over the 6 chances x 2 sides.
  Pass = ALL: the gap with separate multipliers is smaller in BOTH groups; and it is at most 2.5 points on average over the two groups.
  Reported: the touch rates on Fed decision days (too few days to fit).

## Part c (written 2026-11-15 after the result of R25, before the result below)
R25 found that from 2022 the weekend touch rates are far below the declared chances (the 20% level: 6.9% and 8.3%) and the weekday rates
above them (25.6%, 25.8%), and that multipliers fitted once on 2016-2021 by the type of day do not close the gap (the weekend effect
itself grew after 2021).
R25b "rolling levels by the type of day": for every day, the multipliers are the quantiles of the previous 730 days of the same type
  (Saturday-Sunday or Monday-Friday) only. 730 is a round number chosen here, not searched. Because this was chosen after seeing R25,
  BOTH periods are gates. Pass = ALL, in 2022+ AND in 2018-2021: the mean absolute gap (6 chances x 2 sides) is smaller than with the
  single 2016-2021 multiplier in both groups; and it is at most 2.5 points on average over the two groups.

Note (written after the runs): part a's PREREG.md says "16 more features" for R12e. The list in it has 15 (11 from price and volume, 4 on-chain);
the run used exactly that list. R12e-live uses 14 of them (without the exchange net flow): 31 features in all.

## Part d (written 2026-11-15 after seeing R24 and the first map on the page, before the result below)
R24's paths carry the mean daily move of the whole history since 2013 (a strong upward drift). On the page this shows as "62.7% chance
to end above today's price after 30 days", and in R24 as lopsided tails at 30 days (14.8% below the band, 9.8% above). The map is not
meant to lean in a direction.
R24b "paths without drift": R24 with the standardized moves centred on zero (the same shift for the close, the high and the low),
  nothing else changed. Pass = R24's own gate. It replaces R24's paths only if it passes AND the two tails at 30 days are closer to
  each other than in R24 (a gap below 5.0 points). Otherwise the paths stay as tested in R24.

## Part e (written 2026-11-15, before the result below): one test of an idea for the next version
R28 "mirror harvest" (profit from swings in both directions without margin): the hourly harvest ladder (k1 m2 widen1, 30-day daily
  volatility, the same code) run on the inverted price (1/price), with bitcoin as its cash: it sells a lot of bitcoin after each step UP
  and buys it back after the price falls back by the target. Measured in bitcoin, costs as everywhere. R3's gate, in bitcoin:
  Pass = ALL: mean net per closed lot > 0 with t >= 2.4; the sleeve (open lots marked to market + idle bitcoin) ends above its start;
  >= 3 of the 5 years positive. Reported: 2018-2021, and the sleeve's value in dollars against simply holding the same bitcoin.
  If it passes it becomes a shadow family in the next version; nothing in 9.2 trades it.
Note on R28 (written after a first run that made no trade from 2022): the ladder caps a lot at a tenth of the bar's volume times the
price; with the inverted price that cap is a thousand times smaller and blocked every entry. The cap never binds in the dollar runs,
so the run was repeated with the cap out of the way. Nothing else changed.

## Part f (written 2026-11-15 12:55, before any result below)
R30 "staircases in three sizes at once" (steps of several time scales together): three hourly harvest ladders with the same code
  (R3 rules, 30-day daily volatility, widen 1), each with a third of the budget: small steps (k 0.5, m 1), medium (k 1, m 2, today's),
  large (k 2, m 4). Against one ladder (k 1, m 2) with the whole budget. Costs 0.3% per side. Pass = ALL, R19's gate: final higher from
  2022; better in >= 3 of the 5 years; final higher on 2018-2021 too; max drawdown not worse by more than 2 points. Each size alone is reported.
M31 (measurement, no gate) "more dollars AND more bitcoin": an account that started half in dollars and half in bitcoin holds more of
  both at a later date only if its value is above the line of the untouched half-half basket (500 dollars + 500 dollars of bitcoin, never
  traded). For V7's core, V7 with half its short, the harvest ladder, the three-size ladder, holding and the 50/50 basket rebalanced
  monthly: the value at the end against that line, from 2016 and from 2022, and the share of days above it.

## Part g (written 2026-11-15 13:20, before any result below)
R33 "every crossing, both directions, no candle boundaries": a two-sided grid on one-minute bars from 2018. The account starts half in
  dollars and half in bitcoin. Price levels a step s apart (geometric, around the first price). Each time the price trades through the next
  level below, it buys; through the next level above, it sells; each trade brings the account back to half and half (a trade of about a
  quarter of a step of the account), so it never runs out of either coin. Inside a minute the path is open, low, high, close when the minute
  closed up and open, high, low, close otherwise; every level crossed on that path trades, not only the open or the close. A resting order
  fills only when the price trades 0.05% through it. Steps s: 0.3, 0.5, 0.75, 1, 1.5, 2, 3%; fee per side: 0.25% (the user's), 0.1%, 0.05%.
  Benchmarks: the untouched half-half basket ("the basket line") and half-half rebalanced on the first of each month (0.25% fee).
  Pass (per step, at the 0.25% fee only; the lower fees are reported as what a lower fee would open) = ALL: final value above the basket line
  from 2022 AND in 2018-2021; above the monthly rebalanced half-half in both; above the basket line in >= 3 of the 5 years from 2022.
  Reported for every case: trades per year, final value, max drawdown, and the bitcoin and the dollars held at the end against the start
  (the two ledgers).

### Part g, implementation fix (written 2026-11-15 13:45, after the first run and before the second)
The first run of R33 had a bug, found while checking why trades per year did not fall as the step grew: the path inside each minute
started at that minute's open, so the move from one minute's close to the next minute's open (5,430 such jumps above 0.3% since 2018) was
never walked, and a level jumped that way was never traded; after that, the grid's level index stayed away from the price and the grid
stopped trading in that direction. The fix walks the jump too (a resting order jumped over fills at its own level, which is no better than
the real fill), drops the check that held the level index back, and counts minutes that end more than one step from the level index (must be
0). The design, the steps, the fees, the benchmarks and the pass rule are unchanged. Both runs are reported; the second one decides.

## Part h (written 2026-11-15 13:55, before any result below)
R34 "wider steps": the same two-sided grid as R33 (second run, the fixed code), fee 0.25%, steps 5, 7.5, 10, 15, 20%. Same pass rule as R33.
R35 "small gaps as better entry prices for the core": the V7 core's own daily targets (v7days.pkl, unchanged). Baseline: each change of the
  target is traded at the open of the day's first minute at market (0.3% = fee plus slippage). Test: the same change is placed as a resting
  order x below the open for a buy (x above for a sell), filled only when the price trades 0.05% through it (fee 0.25%, no slippage); if not
  filled within W hours, it is done at market at that minute (0.3%). x: 0.3, 0.5, 1, 2%; W: 1, 4, 12, 24 hours. Nothing else changes.
  Reported: target changes per year, share filled, the mean price gain per change against the baseline open (in %), final value, max drawdown,
  and the bitcoin and the dollars held at the end.
  Pass (per x, W) = ALL: final value above the baseline from 2022 AND in 2018-2021; better than the baseline in >= 3 of the 5 years from 2022;
  max drawdown no worse than the baseline's by more than 2 points.

## Part i (written 2026-11-15 13:40, before any result below)
R38 "every time frame, with and without candle boundaries". The user's request: not only one-minute candles; every time frame (seconds,
  minutes, hours, days, weeks, months, years), several methods, both bound to the candles of that time frame and free of them.
  Time frames T: 1m, 5m, 15m, 1h, 4h, 1d, 1w, 1 month, 1 year. Seconds are not in the history (the finest history is one minute); they run
  later on the user's own recordings, with the same code. All execution is on the one-minute path (open, low, high, close when the minute
  closed up; open, high, low, close otherwise) and includes the jump from one minute's close to the next minute's open.
  Two modes for every T:
    bound = the levels and the signal come from the last COMPLETED candle of T (calendar candles: UTC hours and days, weeks from Monday,
            calendar months, calendar years); a market signal is acted on only at the first minute of a new candle;
    free  = the same length T, but a window that ends at the previous minute, from any minute (rolling); a market signal can act at any minute.
    (For T = 1m the two modes are the same by definition.)
  Methods (each in both modes and every T):
    mom   = momentum: long if the return over the window/candle is above +0.6%, out if below -0.6%, else unchanged (market order next minute);
    brk   = breakout: a resting stop buys at the window's/candle's high, a resting stop sells at its low;
    fade  = buy low, sell high: a resting limit buys at the low, a resting limit sells at the high (fills need 0.05% through);
    align = fade at T, but buys only while the momentum state of the time frame at least 24 times longer is long; exits at the high, or at
            market when that longer state turns out;
    vote  = all nine time frames together: the exposure is the share of the nine momentum states that are long (0 to 1), traded when it moves
            by 1/9 or more.
    mom, brk and fade also run long/short ("_ls"): the short side is half the account (-0.5), paper only, with a borrow cost assumed at 0.03%
    a day (about 11% a year; an assumption, not CEX.IO's rate).
  Costs: fee 0.25% per side; market and stop orders also pay 0.05% slippage; limit orders pay no slippage.
  Periods: 2018-2021 and 2022 to 2026-11-08 (windows look back into 2016-2017). Start: $1,000 all in dollars.
  Benchmarks: hold, the half-half basket line, and the V7 core on the same minute engine (R35 baseline: 6,602 and 3,288).
  Level 1 "worth paper" = ALL: final above hold AND above the basket line in both periods; above the basket line in >= 3 of the 5 years from
    2022; max drawdown from 2022 no worse than hold's.
  Level 2 "candidate against the core" = Level 1 AND final above the V7 core in both periods.
  Luck guard (about 130 cases are tried): a pass counts only if the same method and mode also passes Level 1 on a neighbouring time frame.
  Reported for every case: trades per year, fees paid per year, final value, max drawdown, share of days above the basket line, and the
  bitcoin and the dollars held at the end (two ledgers).

### Part i, results seen (2026-11-15 13:50) and one report-only run
R38 at the real costs: no case passed Level 1 (124 cases). The same cases with no fee and no slippage were run as a report only (r9p_gross.json,
not a pass test). At 1m to 1h those no-cost numbers are not trustworthy: they swing from total loss (fade) to absurd gains (breakout), which
shows they depend on the assumed order of the high and the low inside each minute and on stops filling exactly at the level; only the seconds
recordings can judge those time frames.

## Part j (written 2026-11-15 13:55, before any result below)
R39 "free windows need a wider dead band". Seen in R38: momentum on a free window changes many times a year because the window moves every
  minute and the dead band (0.6%) is the same for every window. R39 scales the band to each window: band = k x the median absolute return over
  T, measured only on data before 2018 (time frames up to 4h from the minutes of Dec 2016 to Dec 2017; 1d and longer from the days of 2013-2017).
  k: 0.25, 0.5, 1. Methods: mom, mom_ls (half short, borrow 0.03% a day) for 1d, 1w, 1 month, 1 year, both modes; vote over all nine time frames
  (each with its own scaled band), both modes. Everything else as in R38 (costs 0.25% + 0.05%, periods, Level 1, Level 2).
  Luck guard: a pass counts only if the same method and mode also passes Level 1 at a neighbouring k or a neighbouring time frame.

### Part j, results seen (2026-11-15 13:52)
R39: three cases passed Level 1 (mom bound 1w k1, mom_ls bound 1w k1, mom bound 1mo k0.25); none passed the luck guard; none passed Level 2.

## Part k (written 2026-11-15 14:05, before any result below; for version 9.3)
R40 "the weekly momentum beside V7, not instead of it". Daily values of the V7 core (the R35 minute engine, market at the day's first minute)
  and of R39's best case (momentum on the week candle, band 5.918% = 1 x the median weekly move before 2018). A share f of the account in
  the weekly sleeve, the rest in V7; f = 10, 20, 30%; the split is restored on the first day of every month, paying 0.3% on the amount moved.
  Pass (per f) = ALL: final above V7 alone in 2018-2021 AND from 2022; better than V7 alone in >= 3 of the 5 years from 2022; max drawdown no
  worse than V7's by more than 2 points in both periods.
R41 "learning from errors makes the forecast more accurate". The forecast is the bot's own combined direction forecast (selfcorr.combined,
  1, 7 and 30 days, without the learner layer, which is not available here), walk-forward from 2013. Three correctors, each using only
  outcomes already known on the day of the forecast:
    C1 recalibration: logit(p') = a + b logit(p), fitted on the last 730 graded forecasts, refitted every 30 days;
    C2 shrink where it errs: the error engine's contexts (volatility third x 100-day trend up/down = 6 contexts); in each context the forecast
       is pulled toward the base rate by the factor that minimised the past squared error there (0..1, needs 100 past cases, else the global one);
    C12 = C1 then C2.
  Pass (per corrector and horizon) = ALL: Brier score lower than the raw forecast in 2018-2021 AND from 2022; calibration error (mean gap
  between stated and seen, 10 bins) not higher in either period. A corrector is used live only for a horizon where it passed, and in the bot
  also only while its own live record keeps beating the raw forecast over the last 90 graded days.

### Part k, results (2026-11-15 14:20)
R40 failed for 10, 20 and 30%: the weekly sleeve moves with V7 (daily correlation 0.81) and is weaker, so every mix ends below V7 alone
  (from 2022: 3,220 / 3,148 / 3,072 against 3,288; better in 2 of 5 years). It stays a paper lead only.
R41: 1 of 9 passed: C2 (shrink toward the base rate in the contexts where the forecast erred) at 1 day, by a small margin (Brier 0.24958
  against 0.24982 in 2018-2021 and 0.25093 against 0.25128 from 2022). C1 (recalibration on the last 730 forecasts) made every horizon worse,
  most at 30 days (calibration error 15.9 points against 0.65): correcting from recent errors can chase the last regime. So the error engine
  measures and explains errors for every kind, and applies a correction only where it passed (1 day, C2) and only while its own live record
  keeps beating the raw forecast.

## Part l (written 2026-11-15 14:30, before any forward data; version 9.3)
F1 "the weekly momentum lead, forward". R39's best case (momentum on the week candle, band 5.918%, long or out, fee 0.25% + 0.05%) runs on
  paper from the first day version 9.3 runs on the user's PC, against the V7 paper account over the same days.
  After 90 days: pass = its return is at least V7's AND its max drawdown is not worse than V7's by more than 2 points. A pass makes it a
  candidate for a pre-registered allocation test, not money. Until then, and if it fails, it stays on paper (the loop family "mom_w").

## Part m (written 2026-11-15 17:20 Israel time, before any result below; version 9.4 "portfolio manager and steps")
Costs as before: spot 0.25% + 0.05% slippage per side (market and stop); limit fills pay no slippage and need the price 0.05% through.
Periods: 2018-01-01 .. 2021-12-31 and 2022-01-01 .. 2026-11-08. Start $1,000. No parameter is tuned on either period; every variant is reported.
Baseline everywhere: the V7 core in spot (the R35 minute engine, market at the day's first minute; 6,602 and 3,288).
Already answered, not run again:
  R43 "volatility targeting on V7" = R1's V8 candidate (V7's target scaled to a 40% volatility target): lower final value in 2022+ (2,619
    against 3,198) and in 2016-2021 (23,426 against 106,373). It cut drawdown and cost more profit than it saved.
  R36 "rebalance the half-half basket on a weight band" = R34 (fixed-step grid on the basket, steps 5% to 20%): none passed.
R42 "risk budget across the sleeves that passed" (V7 core, V7 with half its short (R6b), the harvest ladder (R3 rules)), the daily values of
  r9t.py. Each month's first day the weights are set and the cost is 0.3% of what moved:
    E: equal risk: weight of each sleeve proportional to 1 / its daily volatility over the last 90 days;
    E60: the same, with no sleeve above 60%;
    C: V7 with half its short 70% + harvest 30% (fixed).
  Pass "more profit" (per variant) = ALL: final above V7 core alone in 2018-2021 AND from 2022; better in >= 3 of the 5 years from 2022;
    max drawdown not worse than V7 core's by more than 2 points in either period.
  Reported (not a pass): final divided by |max drawdown| for each, against V7 core.
R48 "reload inside the trend" (steps): only while the V7 core holds bitcoin. On the minute path (O-L-H-C when close >= open, else O-H-L-C,
  with the jump from the last close), a step is tracked from the lowest price since the core last bought (or since the last reload):
    an up-step is confirmed when the price is X above that low; its top is the highest price since then;
    when the price falls z below the top, half of the core's bitcoin is sold (stop-market at top x (1 - z), slippage);
    it is bought back by whichever comes first: a limit at the sell price x (1 - z) (no slippage, needs 0.05% through), a stop-buy at the
    top x (1.002) (slippage), or the core's next change of target (then the core's own rule decides the whole position).
    After a reload the low resets to the reload price. X = 5% or 10%; z = 2% or 4%. 4 variants.
  Pass (per variant) = ALL: final above V7 core in 2018-2021 AND from 2022; better in >= 3 of the 5 years from 2022; max drawdown not worse by
    more than 2 points in either period. Luck guard: a pass counts only if a neighbouring variant (other X or other z) also has a final
    above V7 core in both periods.
R49 "the cost at which small trends pay" (a report, NOT a pass test, nothing goes to money from it): R38's long-only methods (mom 0, brk 2,
  fade 4, align 6) on 15m, 1h, 4h, 1d and 1w, bound and free, at fees of 0.25%, 0.15%, 0.10%, 0.05% and 0 per side (slippage 0.05% kept on
  market and stop orders). For each case: the highest fee at which it passes R38's Level 1, and whether a neighbouring time frame also passes
  Level 1 at that fee. 1m and 5m are left out: R38 showed their numbers depend on the order of the high and low inside each minute.
  Reading: a fee in this table is only a ceiling for a maker that always fills; real maker fills are measured from the recordings in 9.6.

### Part m, addendum (written 2026-11-15 17:55, before R50 was computed; R42, R48 and R49 had been seen, R50 had not)
R50 "do the steps of a staircase continue more than chance?" (the predictive question under R48, with a random-walk baseline).
  Time frames 15m, 1h, 4h, 1d, 1w, bound candles, path inside each candle O-L-H-C when close >= open, else O-H-L-C, plus the jump from the
  previous close. Zigzag on that path with threshold z = 1 x the time frame's median absolute candle move before 2018 (tfengine.MED).
  Event (long): a pivot low is confirmed (the price rises z above it) while the last pivot high is above the one before it AND the new pivot
  low is above the previous pivot low (an up-staircase). At that moment p = the confirmation price; target = the last pivot high x 1.002;
  stop = the new pivot low x 0.998. Outcome: 1 if the target is touched before the stop, 0 if the stop first; no touch within 50 candles is
  left out and counted. Expected under a random walk e = ln(p/stop) / (ln(target/p) + ln(p/stop)).
  Mirror event (short, a report only): the same for a down-staircase.
  Trade view (long): buy at p + 0.05%, sell at the target (limit, no slippage) or at the stop (- 0.05%), fee 0.25% each side.
  Pass (per time frame, long) = ALL, in 2018-2021 AND from 2022: mean(outcome - e) > 0 with t >= 2.4; the mean net trade result > 0 with
  t >= 2.4. Luck guard: a neighbouring time frame also has mean(outcome - e) > 0 in both periods.
  The code is app/steps.py of version 9.4 (the same function the bot runs live), so history and live use one definition.
F2 "the steps, forward" (from the first day 9.4 runs on the user's PC): the same events, graded live for 1h, 4h and 1d. After 100 graded
  long events in a time frame: pass = mean(outcome - e) > 0 with t >= 2.4 AND the mean net trade result > 0. A pass leads to a written money
  test with a small budget, never straight to money. Until then the steps page only identifies and measures.

### Part m, results (2026-11-15 18:05)
R42: none passed. Equal risk (E) gave the harvest up to 80% (2020, 2024) because it moves least, and the harvest earns least:
  2018-2021 4,192 against V7 core 6,745 (hourly engine); from 2022 2,863 against 3,248, with a smaller drawdown (-24.1% against -30.7%).
  Less risk for less money, not more profit.
R48: none passed. The reload after a fall of z from the top came by the limit (the fall went on) 41% to 53% of the time and by the stop
  (the price went back up) the rest: a coin flip that pays 0.6% plus the gap each time. Best from 2022: 2,974 against 3,288.
R49: no case of 15m, 1h, 4h, 1d or 1w passed Level 1 at any fee, 0% included (slippage 0.05% kept on market and stop orders). From 15m to
  4h even a zero fee leaves most of the money lost: the signals themselves do not predict, so a lower fee alone does not open small trends.
R50: none passed. Found while reading it: the random-walk share e is biased on candles with wicks (shuffled candles of the same time frame
  give +7 to +9 points against e), so the +3 to +5 points seen on real data are not continuation; against the shuffled candles the real
  staircases continued less from 15m to 4h (-0.2 to -4.2 points), the day +4.3 then -1.0, the week above it on 33 and 41 events. The trade view is negative everywhere except the day in 2018-2021 (+0.27%, t 1.9; -0.31% from 2022)
  and the week (33 and 41 events, t below 2).
### Part m, amendment of F2 (written 2026-11-15 18:05, before any forward data exists; prompted by the R50 check above)
F2 is judged on the trade view only: after 100 graded long events in a time frame, pass = mean net trade result > 0 with t >= 2.4.
The hit share is still shown, beside the shuffled-candle share of that time frame from R50, not against e.
