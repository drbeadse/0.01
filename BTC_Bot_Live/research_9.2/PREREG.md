# Pre-registration, 9.2 research round (written 2026-11-15 08:00 Israel time, before any result was computed)
Goal: one honest attempt to improve every part that was graded B, C or D in the 9.1 audit. One specification per part, written here first.
Costs: spot 0.25% + 0.05% slippage per side. Judged 2022-01-01 .. 2026-11-08; secondary 2016/2018 .. 2021 as written. All variants reported.

R22 (core, and "profit from swings without predicting them") "band rebalancing": V7's core target, checked every hour; when the BTC share drifts
  from the target by more than b of the equity (b = 2.5%, 5%, 10%) the core trades back to the target. Baseline = trades only when the target
  changes. Pass (per b) = ALL: final value higher from 2022; better in >= 3 of the 5 years; final value higher on 2016-2021 too; max drawdown
  not worse by more than 1 point.
R19 (harvest, B) "volatility-timed ladder": the hourly harvest ladder (k1 m2 widen1) with its step and target set every hour by
  vol = sqrt(0.4 x RV(24h) + 0.4 x RV(7d) + 0.2 x RV(30d)) (hourly realized variance scaled to a day; fixed weights, nothing fitted), against the
  same ladder with the 30-day daily volatility. Pass = ALL: final higher from 2022; better in >= 3 of 5 years; final higher on 2018-2021;
  max drawdown not worse by more than 2 points.
R6b (margin short, C) "half-size short": R6 with half of V7's short size. Chosen after seeing R6, so BOTH periods are gates:
  Pass = ALL, in 2022+ AND in 2016-2021: final higher than V7's core; max drawdown not worse by more than 2 points; and in 2022+ final still
  >= the core's with the best short trip removed.
R12e (forecasts, C and D) "richer model": the R12 targets (path +-1%/24h, path +-2%/48h, direction 4h, direction 24h) with 16 more features
  (returns 336h/720h, Parkinson volatility 24h, volatility of volatility, volume z-score, range position 720h, distance from the 30-day high and
  low, drawdown from the all-time high, up-hours in the last 24, day of month, and on-chain of the previous day: MVRV, 7-day exchange net flow /
  market cap, active addresses and hash rate 7d/30d) and the mean of two models (the same gradient boosting, and a logistic regression on
  standardized features). Pass (per target) = Brier skill >= 1% AND t >= 2.4 on daily means, from 2022. Reported: 2018-2021.
R11b (planner, D) "whitelist planner": no model. Each year, a (plan, market cell) pair is allowed when on all earlier years it has >= 60 days
  of trades with t >= 2 on daily means; an allowed plan is placed when a slot (of 3) is free, the one with the highest past mean first.
  Pass = ALL: mean net per filled trade > 0 with t >= 2.4 from 2022; a positive sum in >= 3 of 5 years; final value above 1000.
  Reported also at 0.1% and 0.05%.
R23 (understanding; no gate) "event study": the mean absolute hourly move in event hours against all other hours, from 2022: the hour after
  each funding time (00, 08, 16 UTC), the monthly expiry day (last Friday), weekends, the first and last day of a month, the US cash open
  (13:30-15:00 UTC on weekdays) and Fed decision days from 18:00 to 20:00 UTC. Reported as a ratio with Welch's t.
