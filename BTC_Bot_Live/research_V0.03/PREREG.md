# Pre-registration, V0.03 (written 2026-12-12, BEFORE any result of this run was computed)

State when this was written: the store `data/hist/btc.sqlite` of 9.9.24 is the same (8,052,007 Bitstamp minutes, verified then). The
9.9.24 run used a fee of 0.25% a side for every order. Since then the user's real account showed, checked against its balance (V0.02,
livebot.fee_measured), a fee of **0%** on two resting limit orders (10.12 and 11.12). No taker fill was measured; the taker fee stays
the declared 0.25%. Nothing below has been run with these costs. Whatever comes out is reported, including "nothing", and nothing is
re-chosen after seeing it.

## 0. The questions
A. With the measured cost (a resting order pays 0%, a crossing order 0.25% plus the assumed slippage), does any of the 28 frames leave a
   realizable percent, by the rules of 9.9.24 (unchanged)?
B. Does R3 (D's harvest lots alone, frozen code, unchanged rules) hold when its buys and sells pay the measured 0%, as well as at the
   registered 0.25% (its original cost)?
C. The super-engine grid (superaudit.grid, 9.9.22) on the real minutes (open since 9.9.22.14), at its two registered venues. Its trades
   enter and leave at a candle's close, crossing the book, so the measured maker fee does not apply to it: CEX.IO's venue cost is the taker's.

## 1. Data and periods
Exactly as research_9.9.24/PREREG.md sections 1 and 2 (the same store, the same frames, the same fit / hold / vault split). The vault
of measure is opened ONCE for version 0.03 through replay.Replay (`version='0.03'`), after everything else is written; its bar counts
the earlier opening of 9.9.24.

## 2. Costs
- Measured: costs.Costs(fee_side=0.0025, fee_maker=0.0): a resting limit pays 0% and no slippage; a market order pays 0.25% plus the
  assumed slippage of 9.9.24 (5 bp at 10 to 1,000 dollars, 15 bp at 10,000). Reference size 100 dollars.
- Sensitivity (reported, not a gate): the same with a maker fee of 0.10% and of 0.15% (the public CEX.IO tiers the sources disagree on,
  9.2.21), in case the 0% is a promotion that ends.
- R3: FEE = 0.0025 (registered) and FEE = 0.0 (measured), slippage 0.0005 on the market legs as registered. Both starts of R3
  (2016-01-01 and 2022-01-01), as research_8.1/r3.py.

## 3. Gates (unchanged from where each was registered)
- A: measure.realizable as in 9.9.24: p* = argmax over the fit quantiles of (mean - t_required(len(grid)) * se); realizable only when the
  fit lower bound is positive, the hold mean is positive and the hold t passes its bar. Both variants: 'open' (bought at the open by a
  market order, sold by a resting limit) and 'pull' (bought by a resting limit below the open, sold by a resting limit): the second is
  the one the measured maker fee changes most.
- B: R3's own rule (research_8.1/PREREG.md): the harvest's yearly excess over holding, its sign in every year, and t of the lots.
- C: superaudit's own verdicts per cell (alive / interesting / dead / not decided), the bar rising with the cells tried.

## 4. What a result changes
Nothing in the bot changes because of this run by itself. On the user's computer the bot already measures every day with costs.json
built from the measured fee (V0.02); a frame that is realizable there feeds the stamp and, through a lesson (mode a or the authority),
the harvest's target. If B holds at 0%, the harvest's route test (R3) is rechecked on the user's computer with the measured fee.

## 5. Honest expectation, written before the run
A fee of 0% removes the cost barrier but creates no edge: in a market without direction a pair of resting orders makes about 0 on
average. The likely answers: A "maybe" for the 'pull' variant in some frames, "no" for 'open'; B better at 0% than at 0.25% but not
necessarily passing; C fewer cells dead, few or none alive.

## 6. Added before their first run (2026-12-12): two new forecasting models (9.9.17)
D. gbm28 (app/gbm28.py): the chance that tomorrow's daily close is above today's, from shallow gradient-boosted trees on the daily
   candles' returns, range, inner structure, place in the 7 and 30 day range, volatility, distance to the 50 and 200 day averages and the
   weekday. Walk-forward by year (each year's model fitted only on the years before it, at least 3). Fit = the years before the hold year.
E. analog2 (app/analog2.py): the share of the 100 nearest past days (same features, standardised on the training years, neighbours only
   from earlier years) whose next day closed higher.
The gate, the same for both and fixed here: the Brier score against the base rate of the same past; "alive" only when the hold year's
skill (1 - brier / brier_base) is above 0 with t >= t_required(1) = 1.68 over its days AND the fit years' skill is above 0. The vault
year is not scored. Whatever the verdict, each goes to the board as a graded row WITHOUT a vote (novote); weight only through the
board's own forward record and a promoted lesson. Expected, written before: both "not alive" (daily direction is close to a coin flip).
