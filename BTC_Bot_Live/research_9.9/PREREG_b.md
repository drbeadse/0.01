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

## Part n (written 2026-11-15 23:45 Israel time, before any result below; version 9.9, everything still open on the boards)
Costs as before unless a test says otherwise: spot 0.25% + 0.05% slippage per side on market and stop orders; limit fills pay no slippage and
need the price 0.05% through. Periods: 2018-01-01..2021-12-31 and 2022-01-01..2026-11-08 unless the data start later (then said). Start $1,000.
Every variant is reported. "Pass" for a sleeve that would get money: final above its baseline in BOTH periods, better in >= 3 of the 5 years
from 2022, max drawdown not worse by more than 2 points in either period, and a luck guard (a neighbouring variant also above in both periods).
Data: Bitstamp minutes (out/m1.pkl); V7's own days (v21/v7days.pkl); Binance funding 2020-01..2023-12 (8-hourly, summed per day) then the
daily funding of crypto-market-data from 2022-12-03 (value = mean 8-hour rate in %, a day = value / 100 x 3); its open interest and
liquidations from 2022-12-03; Coin Metrics daily prices for BTC and ETH to 2026-05-23.
R37 grid inside the core (board rec 38): V7 sets the target; a grid of step s anchored at the price of V7's last change buys 5% of equity at
  each level crossed down (limit) while exposure < target + w, and sells 5% at each level crossed up (limit) while exposure > target - w,
  w = 25 or 12.5 points, s = 3%, 5%, 8% (6 variants), on the minute path. Baseline: V7 core (R35 engine). Usual pass.
R44 carry on idle dollars (cap ה): V7's dollars (1 - target) are put in long spot + short perpetual of equal size and earn the day's funding.
  Cost on every change of the idle part: 0.30% spot + 0.07% perpetual per side, plus 0.10% per round trip for the spot-perpetual gap
  (an assumption: there is no history of the gap here). Variant A always on; variant B off while the last 7 days' funding sum is below 0.
  Periods 2020-01-01..2021-12-31 and 2022+. Baseline V7's own days. Usual pass (luck guard: A and B are neighbours).
  It needs a venue with perpetual swaps; whether the user's CEX.IO account has one is not known here.
R45 funding extremes as a signal (rec 3): z = today's funding against the last 90 days (at least 60). Variant H: z > +2 caps V7's target at
  50% for the next 7 days; variant L: z < -2 lifts it to at least 50% for 7 days; variant HL both. Neighbours: the same at 1.5 and 2.5.
  Days applied at the next day's open, 0.3% on every change. Baseline: V7's target on the same daily engine. Periods 2020-2021 and 2022+.
  Usual pass. Report only (one period, 2023+): the same with open interest change and liquidation extremes.
R46 bitcoin and ether (map: diversification): daily, Coin Metrics prices. A trend sleeve per coin: in when the close is above its 100-day
  mean, traded at the next close, 0.3% a side. Portfolios rebalanced monthly (0.3% on what moves): (i) V7 alone, (ii) 80% V7 + 20% ether
  trend, (iii) 80% V7 + 20% bitcoin trend (control). Periods 2018-2021 and 2022-01-01..2026-05-23. Pass = (ii) above (i) AND above (iii) in
  both periods, 3 of 5 years above (i), drawdown not worse by 2.
R51 a ladder with several entries at the day's calibrated levels (rec 13 and the comment on R33): each day at the open, from the day-type
  levels of R25b (rolling 730 days): buy limits E1 E2 E3 at the levels the low reaches with chance 70%, 50%, 30% (variant a) or 50%, 30%, 20%
  (variant b); every filled lot has its own target T = its price x exp(k x sigma), k = the level the day's high reaches with chance 50%
  (variant 1) or 30% (variant 2); a lot not sold in 10 days is sold at market. Each level uses a sixth of the sleeve's starting cash.
  Hourly path. Baseline: the harvest ladder (R3 rules) with the same $1,000. Pass = final above the harvest ladder in both periods, mean net
  per closed lot > 0 with t >= 2.4 in both periods, 3 of 5 years better, luck guard on the neighbouring variant.
R52 the signature library (rec 2): daily candles, zigzag at z = 1.56% (the day's median move). At every candle, from the candles before it:
  last day's return, 5-day return, 5-day against 30-day volatility, place in the 20-day range, weekday, funding z (2020+). Each in quintiles
  (cut points from 2016-2017). A signature = a feature quintile where the share of pivot lows is at least 1.3 x the base share in EVERY year
  2018..2025. Then the trade view: buy at the open of a signature day, sell 3 days later, 0.6% round trip. Pass = mean net > 0 with t >= 2.4
  in both periods. The same for pivot highs as a report (selling is not open in spot).
R53 one model for every horizon (rec 5): for every hour, the next 1 and 4 hours: the volatility now (EWMA, lambda 0.94) times the quantiles
  of the last 365 days' standardized moves. Pass (per horizon) = the 10-90% band holds 77% to 83% of outcomes and the 25-75% band 47% to 53%,
  in both periods.
R54 stress (rec 9), a report: V7 core, V7 with half its short, the harvest ladder, weekly momentum, the half-half basket and holding, through
  2020-03-01..2020-04-30, 2021-05-01..2021-07-31, 2022-05-01..2022-07-31, 2022-11-01..2022-12-31, 2024-08-01..2024-08-31: drawdown, worst day,
  days to the old peak. And a 3-day outage at each year's worst 3-day fall (V7 changes delayed 3 days). A sleeve whose worst stress drawdown is
  below -50% gets a warning in the product.
R55 which family wins next month (rec 15): the nine daily families of r9t. At each month start, the context (volatility third x 100-day
  trend, 6 contexts, from data before that day). The rule picks the family with the best mean month in that context so far (at least 12 such
  months, else V7). 0.3% on a switch. Baseline V7 core. Usual pass.
R56 size by certainty (rec 22): three signals known each morning: the last 7 days up, the close above its 100-day mean, volatility below its
  1-year median. All three: x 1.0 of V7's target; two: x 0.75; one: x 0.5; none: x 0.25. Next day's open, 0.3% on changes. Baseline V7's
  target on the same daily engine. Usual pass (luck guard: the factors 1/0.8/0.6/0.4).
R57 harvest steps by the market state (rec 25): the volatility third (from the last 365 days) sets the step multiplier: variant U low 0.75,
  mid 1, high 1.5; variant D low 1.5, mid 1, high 0.75. Baseline: the harvest ladder (k = 1). Usual pass, without the 5-year rule's luck
  guard (two variants that are opposites are not neighbours; a pass needs both periods and t is reported).
R58 red team of the sleeves that passed (rec 17), a report with a label: V7 core at double cost (0.5% + 0.1%), V7 core one day late, the
  harvest ladder at double cost, V7 with half its short at double cost. "Robust" = still above holding or the basket line (whichever the
  sleeve was judged against) in both periods.
R59 sensitivity of the sleeves that passed (rec 49), a report: the harvest ladder with the step multiplier 0.75 and 1.25 and the target
  multiplier 1.5 and 2.5; the half short at 40% and 60%. "Fragile" = a 25% change of a parameter moves the final by more than 20%.
R60 a second data source (rec 51), a report: weekly momentum (R39 rule, band 5.9%) and the 100-day trend rule on Bitstamp daily closes and on
  Coin Metrics daily prices, 2018-2021 and 2022..2026-05-23. "Source-sensitive" = the finals differ by more than 10%.

### Part n, addendum (written 2026-11-16 00:40, before any recording of the user's PC is read; nothing of it can run here)
F3 = R47 "protective cancel", forward on the user's recordings (rec 7, map: smart cancel). Once 7 days of second recordings exist, every
  paper buy order of the harvest ladder is replayed twice: as it is, and with the guard (cancel when the leading exchange of the recordings
  falls 0.3% within 10 seconds while CEX.IO has not yet moved, re-place 60 seconds later). Per order: the value 1 hour after the fill (or
  after the order's time had it not been cancelled). Pass after 200 guarded orders: mean gain per order > 0 with t >= 2.4. A pass leads to a
  written money test, never straight to money.
### Part n, results (2026-11-16 00:45)
R37: none of 6 passed. Best: step 8%, band 12.5 points: 6,699 against 6,602 (2018-2021) but 3,144 against 3,288 from 2022; the wider band
  lost more and had deeper drawdowns (-35% to -45% from 2022 against -30.6%). First run had a bug (it bought at levels not yet reached and
  sold at the buy level; 10^21 finals); fixed before reading any result, both runs kept (r99c_first_run_bug.*). Sanity: grid trades fall as
  the step grows (393, 255, 156 a year in 2018-2021).
R44: none passed. Carry earned 6.0% a year on the idle part in 2020-2021 and 2.2% from 2022, but cost 1.8% and 2.6% a year to move: from
  2022 4,040 (always on) and 3,642 (off when funding was negative) against V7's 4,114; 2020-2021 7,611 against 6,974.
R45: none of 9 passed. The best from 2022 (lift to 50% at z < -2) 3,235 against 3,306; the cap at z > +2 lost 20-25% from 2022.
  Report 2023+: after open interest fell sharply (z < -2, 52 days) the next 7 days rose 3.2% on average against 0.8% for all days; one
  period only, no gate.
R46: not passed. 80% V7 + 20% ether trend: 11,097 against 10,338 (2018-2021) but 2,911 against 3,524 from 2022 (ether trend alone 1,051).
R51: none of 4 passed. The targets were reached 75% to 89% of the time, yet the lots not sold in 10 days lost more than all the wins:
  mean net per lot -0.11% to -0.90% (t -1.2 to -3.8); finals 123 to 1,222 against the harvest ladder's 2,382 and 1,333.
R52: none. 64 feature quintiles tested; no quintile had a lift of 1.3 in every year (the best minimum over the years: 1.04).
R53: PASSED for 1 hour and 4 hours: the 10-90% band held 80.0% and 80.2% (1h), 79.7% and 80.0% (4h); the 25-75% band 50.1% to 50.4%.
  A range, not a direction (like R24).
R54 (report): worst stress drawdown: V7 core -28.5% (May-July 2021), V7 with half its short -28.5%, harvest -44.1% (Luna and 3AC), weekly
  momentum -44.0%, basket -51.7%, holding -52.2%. No sleeve below -50%. The 3-day outage cost V7 2.99% in 2022 and nothing in the other
  years (V7 did not change inside those windows).
R55: not passed: 3,775 against 6,642 (2018-2021), 2,176 against 3,335 from 2022.
R56: none passed: smaller drawdown (-21.6% against -30.2% from 2022) and less money (2,019 against 3,306).
R57: none passed. D (large steps when calm) was better in both periods (2,524 against 2,382; 1,428 against 1,333) but its drawdown in
  2018-2021 was 3.5 points worse (-51.7% against -48.2%).
R58 (report): V7 core is robust: double cost 6,214 and 3,011, one day late 5,200 and 3,221, both 4,898 and 2,951, all above holding
  (3,330 and 1,635). V7 with half its short is robust at double cost (6,473 and 2,636 against 3,438 and 1,585). The harvest ladder as a
  sleeve is below the basket line even at normal cost (2,382 and 1,333 against 3,362 and 1,580): its R3 pass is on the return of its lots.
R59 (report): nothing fragile: the harvest step and target multipliers move the final by -7.3% to +0.4%; the half short size by -1.3% to +1.2%.
R60 (report): weekly momentum is source-sensitive (16.7% and 14.7% between Bitstamp and Coin Metrics), the 100-day trend 17.8% in 2018-2021
  and 2.8% from 2022. Rules on daily closes move with the source's closing time; V7 could not be run on the second source here.

### Part n, addendum 2 (written 2026-11-16 01:30, before R61 was computed; every other result of part n had been seen)
R61 the smallest harvest step by cost (board rec 35): the harvest ladder (R3 rules) with its step floor raised from 1% to 3% (fee 0.25% +
  slippage, the round trip about 0.6%), and to 2% as the neighbour. Baseline: the ladder as it is. Pass = final above the baseline in both
  periods, drawdown not worse by 2, and mean net per closed lot not lower. Only a pass changes the real ladder.
### R61 result (2026-11-16 01:40): not passed. A 3% floor did better from 2022 (1,423 against 1,333; 4.50% against 4.23% per closed lot) but
  2018-2021 ended 0.08% lower (2,380.5 against 2,382.4); the 2% floor was equal in 2018-2021 (not above). The real ladder keeps its rule.

### Part n, correction (written 2026-11-16 about 06:05 Israel time, nothing re-run; the numbers are those already in r99d.json)
The R51 line of the results above says "mean net per lot -0.11% to -0.90%". That holds from 2022 (-0.11% to -0.58%) but not for
2018-2021, where variant b1 (entries at the 2/3/4 levels, target T2) had +0.12% per closed lot (t 0.76, 1,211 lots). b1 still ended at
1,222 against the harvest ladder's 2,382 (and 665 against 1,333 from 2022) and failed Level 1, so the verdict "none of 4 passed" stands.
Found by the 9.9 package test that reads r99d.json; the product texts were corrected the same day.

### Part n, addendum 3 (written 2026-11-16 about 06:20 Israel time): the factory's promotion rule, and what the seeds did on the history
Before the package was handed over, the five board seeds were run through the factory's gate on the Bitstamp daily closes (0.3% a side;
V7's own days as the report). Seen: trend n=100 5,328 / 2,166, breakout 55/20 7,471 / 1,808 and the volatility-capped trend 4,675 / 2,085
pass Level 1 (above hold 3,427 / 1,398 and the basket line 2,213 / 1,199 in 2018-2021 / from 2022, luck guard, sanity); the weekly rule
(2,725 / 1,812) and buying the dip (1,331 / 1,224) do not. None is above V7's days (10,338 / 4,242). The factory as built promoted an idea
to "candidate for a small-money experiment" on Level 1 plus 56 days of paper, so a rule far below V7 could have reached money. The rule is
now the convention already written in parts h and i: Level 1 = worth paper; Level 2 = Level 1 AND above V7 in both periods = candidate
against the core; and the paper drawdown is checked against V7's (not worse by more than 2 points), as the factory's own text said.
This changes no past verdict and was decided before any factory result on the user's computer exists.

### Part n, addendum 4 (written 2026-11-16 06:41 Israel time, before R52b is computed): R52's definition of a low was wrong, and R52b
Found while checking the live page: R52 marked lows with the candle-path zigzag (open-low-high-close inside each daily candle) at
z = 1.56%, the median daily move. Most daily candles span more than that, so the walk turns inside most candles: 2,294 "lows" and 2,232
"highs" in about 3,600 days. R52 therefore measured features before ordinary days, not before bottoms, and its result ("no signature")
is not evidence about bottoms. R52 stays in the record as run, with this note; its verdict is not used.
R52b (pre-registered now; nothing of it has been computed): daily closes from 2016; a low = a pivot low of the zigzag on CLOSES at 10%
(a fall of 10% from the last high and a rise of 10% from the low confirm it); the neighbour = 20%. A "low zone" = the pivot day and the
2 days before and after it (so a feature has to point at the area of the bottom, not the exact day). Features, cut points and years as
in R52: r1, r5, vr, pos (quintile cuts from 2016-2017) and the day of the week, known at the open of the day. Lift = share of low-zone
days in the quintile / share of low-zone days in all days of that year. A signature = lift >= 1.3 in every year 2018-2025 that has at
least 2 lows, at 10% AND at 20% (the luck guard). Reported: the number of lows per year at 10% and 20%, every lift, and for a
signature, the mean 10-day return after its days (0.3% a side) against all days. Passing changes nothing in money: a signature becomes
a factory idea and runs in paper. The live scanner page uses this definition from now on.

### R52b result (2026-11-16 06:43 Israel time): the signature rule passed for three features; the trade view shows no edge
Lows at 10%: 3 to 14 a year (2018-2025), the low zone is 11.3% of days; at 20%: 1 to 6 a year, 3.9% of days. Passed (lift >= 1.3 in
every year with >= 2 lows, at 10% and 20%): r5 lowest quintile (minimum lift 1.66 / 1.75), r1 lowest quintile (1.39 / 1.33) and pos
lowest quintile (1.37 / 1.58). The day of the week: none (0.92 to 0.94). The trade view: the mean 10-day return after those days, net of
0.3% a side, was 1.32% (r5), 1.24% (r1) and 0.55% (pos), against 1.32% for all days. So after a sharp fall the price is nearer a bottom
more often, but buying then did not earn more than buying on any day (the falls that continue cost as much as the bottoms give).
Report only, written after the result: counting only the 2 days before the low and the low day (what a buyer could act on), the minimum
lifts were r5 1.45 / 1.63, r1 1.46 / 1.44, pos 1.33 / 1.58: the effect is not only the days after the low.
As pre-registered: no money; r5's signature becomes a factory idea (template "lowq": hold n days after a 5-day return in its lowest
quintile of the last two years) and runs in paper; the live scanner uses the R52b definition.

### R52b in the factory (2026-11-16, report): the seed "lowq" (in for 10 days after a 5-day return in the lowest fifth of the last two
years) through the factory's gate on the same closes: 1,322 / 538 against hold 3,427 / 1,398. It fails Level 1 and goes to the waiting
room, as R52b's trade view said. The other five seeds as in addendum 3: three pass Level 1, none passes Level 2.

### Part n, addendum 5 (written 2026-11-16 06:47 Israel time, before R32 or R52c is computed)
R32 two floors and a profit splitter (board rec 26, the board's "accumulate dollars and bitcoin together"). Daily, V7's own daily target
(research v7days, the frozen V7), each period started fresh at half dollars and half bitcoin (500$ + 500$ of BTC), 0.3% a side on the
turnover. Baseline: V7's target from the same half-half start. F1: V7's target clipped so the BTC held never goes below the starting BTC
and the dollars never below 500$ (when the account is worth less than both floors, it holds the floors' own split). F2: as F1, and at
every month end half of the account's excess over the floors' value is added to the floors (a quarter to each, the BTC part at that
day's price). Neighbours (luck guard for F2): a quarter and three quarters of the excess. Pass = final above the baseline in both
periods AND drawdown from 2022 not worse by more than 2 points AND days above the basket line not fewer; for F2 also a neighbour above
the baseline in both periods. Reported: the BTC and the dollars at the end (two books). Only a pass could change money, through its own
test forward.
R52c derivatives near bottoms (board rec 3, "prediction before confirmation"): R52b's low zones at 10% (closes), daily, from 2023-01-01
(derivatives data from 2022-12). Features known at the open: funding z (90 days), the 1-day and 7-day change of open interest as z
(90 days), and long liquidations as z (90 days), each in quintiles cut on 2023; the same "lift" as R52b in each year 2023, 2024, 2025
with at least 2 lows. A signature = lift >= 1.3 in all three years; its 10-day forward return (0.3% a side) against all days is
reported. The order book's history does not exist before the recordings, so the book is not tested here.

### R32 and R52c results (2026-11-16 06:48 Israel time)
R32 as written cannot answer its question: the floors were the whole starting position (all the starting BTC and all 500$), so the
allowed band had zero width and the account never moved. F1 and F2 ended exactly on the basket line (2,213 / 1,199) against V7's 5,754 /
3,029 from the same half-half start: not passed, and not informative. R32b below asks the question with room to move.
R52c: one signature. The lowest fifth of the 7-day change of open interest (a sharp fall of open interest) came in a 10% low zone 2.31,
2.62 and 1.87 times as often as an ordinary day in 2023, 2024 and 2025 (low zones are 6.4% of days; 3, 7 and 5 lows). The 10 days after
those days earned 1.52% against 0.74% for all days (0.3% a side). Funding and long liquidations: no signature. Three years only, and
the factory's gate needs 2018-2021, where open interest has no history here; so it goes forward (F4 below), not to money.
### Part n, addendum 6 (written 2026-11-16 06:48 Israel time, before R32b is computed and before F4 has any data)
R32b: as R32, with the floors at 80% of the start (0.8 x the starting BTC and 400$), neighbours 70% and 90% (luck guard). F1b: fixed
floors. F2b: at every month end half of the excess over the floors' value is added to the floors (a quarter to each). Pass as R32: final
above V7 from the same half-half start in both periods, drawdown from 2022 not worse by more than 2 points, days above the basket line
not fewer, and a neighbour also above V7 in both periods.
F4 (forward, from the install): every day, the 7-day change of Binance open interest as a z over 90 days (the bot's own daily metrics
from data.binance.vision), and whether it is in the lowest fifth of the last 365 days. Each such day is recorded before its outcome with
the close; after 30 such days with their 10 days passed, pass = the mean 10-day return after them (0.3% a side) above the mean of all
recorded days, with t >= 2.4 on the difference. Passing makes it a candidate rule for paper, not money.

### R32b result (2026-11-16 06:49 Israel time): not passed; V7 alone already accumulates both
Floors at 80% of the start: 2,975 / 1,633 (fixed) and 2,270 / 1,217 (rising) against V7's 5,754 / 3,029 from the same half-half start;
70% and 90% the same way. The floors keep bitcoin that V7 would sell before a fall, so they cost more than they protect. The two books
answer the board's question instead: V7 alone, from 500$ + 500$ of BTC, ended 2018-2021 with 0.0622 BTC (started 0.0371) and 2,877$
(started 500$), and 2022+ with 0.0113 BTC (started 0.0105) and 2,271$: more of both in both periods. No floors in money.

### F4, report only (2026-11-16 06:50 Israel time, written after addendum 6; changes nothing in F4's rule)
F4's exact live rule replayed on Jan 2024 - Oct 2026 (OI known with the collector's 2-day lag, the cut rolling over 365 days): 209
signal days, the 10 days after them -0.08% on average against +0.20% for all 1,035 days (t -0.54). R52c's trade view (1.52% against
0.74%, cuts fixed on 2023, no lag) does not survive the live definition on these years. F4 still runs forward as written; expect little.

### Part n, addendum 7 (written 2026-11-16 09:04 Israel time, before R62 or R63 is computed; nothing of either has been seen)
Board recs 5 ("one model for all horizons: a distribution, not a number, calibrated"), the map's "path: which comes first, the target or
the stop", and rec 24 ("the large steps alone: a test of their own, written in advance").

R62, one model for all horizons. Data: Bitstamp minutes (out/m1.pkl) from 2016-12-01. sigma(t) = the square root of an EWMA of squared
one-minute log returns (half-life 1,440 minutes), known at t. For each horizon h in 1, 5, 15, 60, 240, 1,440, 10,080 and 43,200 minutes,
z = log(C[t+h] / C[t]) / (sigma(t) * sqrt(h)). The only fitted numbers are two per horizon: the 10th and 90th percentiles of z in the
calibration year (2016-12-01 to 2017-12-31). The band at t is C * exp(q * sigma * sqrt(h)). Start minutes are sampled every max(1, h/10)
minutes in every period. Part A passes when, for every horizon, the share of outcomes inside the band is within 80 +/- 3 points in both
2018-2021 and 2022+ (within 80 +/- 5 for 1 week and 1 month, which have few independent windows).
Part B (path): for h = 1 hour, 4 hours and 1 day and the barrier pairs (up, down) = (0.5,1), (1,1), (1,0.5), (1,2), (2,1) in units of
sigma*sqrt(h), the share of starts where the up barrier is touched first, the down barrier first, or neither within h (minute highs and
lows; a minute that touches both counts half to each). The predicted shares are those of the calibration year. Part B passes when every
cell (3 horizons x 5 pairs x 3 outcomes) is within 4 points of the prediction in both test periods.
Passing makes the model the product's distribution for every horizon and its path table the source of the targets' chances; it trades
nothing. Failing horizons or cells are shown as failed, and the existing per-horizon models (R53, the future map) stay.

R63, the large harvest steps alone. The harvest ladder of R57 (same code, same bars, 0.3% a side) with its step multiplied by a constant
k = 1.5, 2 and 3, against the current ladder (k = 1). Passes for a k only when: the final value is above the current ladder's in both
2018-2021 and 2022+, the maximum drawdown is not worse by more than 2 points in either period, at least 3 of the years 2022-2026 are
better, and (luck guard) at least one neighbouring k in the list passes the first two conditions too. The end bitcoin and dollars of
each are reported (two books). Passing makes it a paper idea in the factory, not money.

### R62 and R63 results (2026-11-16 09:12 Israel time; r99h.json, r99i.json)
R62 not passed. Part A, coverage of the 10-90 band (2018-2021 / 2022+): 1 minute 81.3 / 83.0, 5 minutes 79.9 / 76.5, 15 minutes 79.4 /
74.2, 1 hour 79.4 / 73.6, 4 hours 77.3 / 72.1, 1 day 74.8 / 69.5, 1 week 69.5 / 67.1, 1 month 63.0 / 63.7. Only 1 minute passes both
periods; 5 minutes to 4 hours pass 2018-2021 only. The misses are mostly below the band (1 day 2022+: 18.1% below, 12.4% above): one
volatility scaled by the square root of time is too narrow from hours up, and the calibration year's skew does not carry over. Part B
not passed: the largest cell error is 10.1 points at 1 hour, 13.2 at 4 hours and 18.5 at 1 day ("neither within h" is predicted too
often). So the product keeps its per-horizon models (R53 for 1 and 4 hours, which passed; the future map for days to a month), shows
R62's band beside them as a failed model, and weighs the models by their live score (the map's "many models").
R63 not passed. Larger steps cut the drawdown (2022+: -49.5%, -40.9%, -27.3% for k 1.5, 2, 3 against -55.2%) but not the money:
2018-2021 1,979 / 1,795 / 1,538 against 2,382; 2022+ 1,324 / 1,345 / 1,277 against 1,333; 2 of 5 years better for each. The large
steps keep more dollars and fewer bitcoin (2022+ per 1,000: k 3 ends 744$ and 0.0070 BTC against 143$ and 0.0157 BTC). Harvest unchanged.
