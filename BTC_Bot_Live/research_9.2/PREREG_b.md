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
