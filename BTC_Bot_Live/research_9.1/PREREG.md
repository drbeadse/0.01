# Pre-registration, 9.1 research round (written 2026-11-15 07:00 Israel time, before any result was computed)
R17 "are small moves predictable, at any time scale?"  Bitstamp minute closes, scales 1, 5, 15, 60, 240, 1440 minutes.
  For each scale and each period (2022-01-01 .. 2026-11-08 judged; 2018-2021 secondary): the lag-1 autocorrelation of log returns, and three
  causal rules that hold one bar: momentum (the sign of the previous bar), reversal (its opposite), and "after a big bar" (previous |return|
  above 2 standard deviations of the trailing 500 bars; the better of following or fading it is reported, which favours the rule).
  Reported: mean gross result per trade, t on daily means, and the break-even fee per side (mean gross / 2: a buy and a sell per trade).
  Pass (per scale and rule) = break-even fee >= 0.25% per side with t >= 2.4 in BOTH periods. Also reported against 0.1% and 0.05%.
  Reported for context (no gate): how many bars a day move more than 2 x fee + 0.1%, i.e. how many moves exist that a perfect forecast
  could take after costs, at each fee.
R18x (exploratory, NOT a gate: chosen after seeing R12d): the hourly harvest ladder (k1 m2 widen1, fee 0.3% per side with slippage) from 2022,
  plain against "buys only when the walk-forward 4-hour up-probability is at least 2 points above its base rate". Reported only; the live
  shadow comparison (families hv_h and hv_h_dir4 of the closed loop) is the test.
