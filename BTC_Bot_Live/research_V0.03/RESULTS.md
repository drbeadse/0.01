# Results, V0.03 (run 2026-12-12, after research_V0.03/PREREG.md was committed)

Data: the 9.9.24 store, 8,052,007 Bitstamp minutes (2011-08-18 to 2026-12-08). Nothing was re-chosen after a result was seen. The
files are in research_V0.03/out/ (run by research_V0.03/r_v003.py).

## A. The 28 frames at the measured cost (a resting order 0%, a crossing one 0.25% plus slippage)
**No realizable percent in any of the 28 frames, in either variant.** The same with a maker fee of 0.10% and of 0.15% (sensitivity).
The vault (version 0.03, its second opening after 9.9.24) had nothing alive to score: 0 proposals.

What changed against 9.9.24 (0.25% on every order): some cells are no longer dead but "interesting" (good in the fit years, positive
in the hold year, under the bar):

| frame | 'open' (market in, limit out) | 'pull' (limit in under the open, limit out) |
|---|---|---|
| 2d | not decided | interesting: hold mean +0.06%, t 2.02 |
| 3d | not decided | interesting: +0.10%, t 1.36 |
| 1w | not decided | interesting: +0.09%, t 1.00 |
| 2w | interesting: +0.62%, t 0.40 | interesting: +0.33%, t 1.65 |
| 3w | interesting: +3.23%, t 1.65 | not decided |
| 1M | interesting: +3.83%, t 1.62 | interesting: +0.75%, t 1.88 |
| 2M | interesting: +12.98%, t 2.49 | interesting: +0.47%, t 2.08 |

Counts: 'open' 13 dead, 7 not decided, 4 interesting; 'pull' 8 dead, 9 not decided, 6 interesting. The long frames' "interesting" cells
mostly carry bitcoin's own rise in the hold year (holding for weeks or months), not a short-term edge; none passes its bar.

## B. R3 (D's harvest lots alone, frozen code) at both fees
| start | fee | passed (registered gate) | t of the lots | sleeve (from 1,000$) |
|---|---|---|---|---|
| 2022-01-01 | 0.25% (registered) | no | 0.43 | 874.14 |
| 2022-01-01 | 0% (measured) | no | 1.01 | 939.01 |
| 2016-01-01 | 0.25% | (described) | 11.13 | 3,268.18 |
| 2016-01-01 | 0% | (described) | 12.39 | 3,864.85 |

The measured fee helps R3 but does not make it pass: from 2022 the sleeve still ends below its 1,000$. The harvest's route test stays
"not holding", and with the authority on the harvest goes to the shadow after 3 days, as V0.02 does.

## C. The super-engine grid on the real minutes (open since 9.9.22.14)
324 cells (6 candles x windows x holding times x follow/fade), t bar 3.90. CEX.IO cost: 267 dead, 57 not decided, **0 alive**. Futures
venue cost: 211 dead, 113 not decided, **0 alive**. The floor: under 15 minutes the median move is at most 18% of the CEX.IO round
trip and 75% of a futures one; nothing that short can exist at these costs. The best cells (a 2-day momentum held a week) are "not
decided" with t at most 1.33.

## D, E. Two new forecasting models (pre-registered in section 6, before their first run)
| model | hold year skill vs base rate | t (bar 1.68) | hit | verdict |
|---|---|---|---|---|
| gbm28 (gradient-boosted trees) | -0.44% | -0.29 | 52.6% | not alive |
| analog2 (100 nearest days by candle shape) | -1.53% | -1.06 | 51.2% | not alive |

As written before the run: tomorrow's direction is close to a coin flip, and neither model beats the base rate out of sample. Both
stay on the board as graded rows without a vote; they gain weight only if their forward record earns it.

## What this means
The measured 0% fee did not create a realizable edge in the price alone (A, C), did not rescue the harvest's test (B), and two new
models did not predict tomorrow better than the base rate (D, E). The answers the bot can still reach are the forward ones: the loop's
families, the forecasts and the lessons over days that are no longer thrown away (V0.03's continuity), which is why that part matters
more than any of these studies.
