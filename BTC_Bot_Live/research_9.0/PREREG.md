# Pre-registration, 9.0 research round (written 2026-11-15 06:10 Israel time, before any result was computed)
Data: Bitstamp minute bars -> hourly bars, 2013-01-01 .. 2026-11-08. Features known at the open of each hour (returns 1h..168h, volatility
24h/168h and their ratio, range position 24h/168h, distance from the 24h/168h mean, volume ratio, hour and weekday). Model: sklearn
HistGradientBoosting with fixed settings, refit every 1 January on all earlier hours (walk-forward, 2018..2026). Judged: 2022-01-01 ..
2026-11-08. Secondary (reported): 2018..2021. Every variant is reported.

R12 "path prediction": P(the price touches +b before -b within T), on hours where one of them was touched (b, T) = (1%, 24h) and (2%, 48h).
R12d "direction": P(close after h hours > open now), h = 4 and 24.
  Baseline = the training years' frequency (climatology). Pass (per target) = Brier skill vs the baseline >= 1% AND t >= 2.4 on the
  daily means of the Brier difference (one value per day, so overlapping hours do not count twice).

R11 "order planner by expected profit": six plans (buy offset below the hour's open, target above the entry, stop below the entry):
  (0.5%, 1%, 1.5%), (0.5%, 2%, 2%), (1%, 1%, 2%), (1%, 2%, 2%), (2%, 2%, 3%), (2%, 3%, 3%). A buy limit rests 12 hours; after a fill
  the target and the stop rest 48 hours, then the lot is sold at the close. Inside one hour: a stop and a target in the same hour = the
  stop (the worse one); no target in the fill hour. Costs 0.25% per side, stop sold at 0.05% worse. A classifier per plan gives the chance of
  {no fill, target, stop, timeout}; EV = sum of chance x the class's mean result on the training years. Each hour, when one of 3 slots is
  free, the plan with the highest EV is placed if EV > 0.05%, with a third of the equity.
  Control = the same planner with the training years' frequencies instead of the model (no conditioning).
  Pass = ALL of: (a) mean net per trade > 0 with t >= 2.4 (filled trades, 2022+); (b) a positive sum in >= 3 of the 5 years; (c) final
  value above the control's. Reported also at 0.1% and 0.05% per side.

R16 "lessons": on each year's training trades of the R11 planner, a condition (volatility tercile x trend sign x 6-hour block of the day)
  with >= 20 trades, mean < 0 and t <= -2 becomes a lesson "do not place then" for the next year. Pass = the planner with the lessons
  beats the planner without them in final value AND in >= 3 of the 5 years.
R13 (fill model from the bot's own orders) is not run: the account has about 10 real orders. The 9.0 experience store collects them.
