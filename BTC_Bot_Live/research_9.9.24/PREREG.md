# Pre-registration, 9.9.24 (written 2026-12-09, BEFORE any result on real data was computed)

State when this was written: the store `data/hist/btc.sqlite` was built and verified (minutes, hashes, the 27 derived frames), and the
code of every module below was finished and tested on synthetic data only. No function of measure.py, learn28.py, candlex.build or
gapaudit.py had been run on the real store. Everything below is fixed by this file; whatever comes out is reported, including "nothing".

## 0. The question
Does the market, in any of the 28 time frames, leave a percent that a mechanical pair of orders could have taken AFTER the fee of
0.25% a side and the slippage of the order's size? No target percent is set in advance: the candidates are the quantiles of what the
market itself did in the fit period.

## 1. Data
- Canonical price: Bitstamp BTC/USD one-minute candles (store table m1day), every minute the store holds.
- The 28 frames: 1m 5m 10m 15m 30m 1h 2h 3h 4h 6h 10h 12h 1d 2d 3d 1w 2w 3w 1M 2M 4M 6M 1Y 2Y 3Y 4Y 6Y 8Y, derived from the minutes
  (open first, high max, low min, close last, volume as an integer sum). Borders in UTC, as written in app/tf28.py.
- The venue: CEX.IO bid and ask one-minute candles (alt sources cex_bid, cex_ask), for the days the store holds. Never mixed into the
  canonical price.
- Binance BTCUSDT: for the basis report only. No decision reads it.
- Daily closes before the minutes begin: described only, not used by any gate.

## 2. Periods (app/measure.py `splits`, `P0`)
- Vault: the last 365 days of the store. Not read by anything in this run.
- Hold: the 365 days before the vault; at least 40 candles (or 40 window-widths), at most half of the candles before the vault.
- Fit: everything before the hold.
- The vault is scored ONCE for this version, after all other results are written, through `measure.vault_once` and the bot's one
  register (replay.Replay, `opens`). Only proposals that are alive before the vault are scored; nothing is re-chosen. Its bar is
  t_required(cells + number of earlier openings + 1) with a positive mean.

## 3. Costs (app/costs.py)
- Fee 0.25% a side (0.50% a round trip). No recorded order book exists in this environment, so slippage is ASSUMED and marked so:
  5 bp a side at 10, 100 and 1,000 dollars, 15 bp at 10,000 dollars. A market order pays it; a resting limit does not.
- Order sizes: 10, 100, 1,000, 10,000 dollars. The reference size is 100 dollars.

## 4. The order of the computation (requirement A)
1. Gross: open -> high, open -> low, range, close - open, and the three real legs, as full distributions: all the history before the
   vault, by year, by volatility third (from the past only).
2. Net: the same after the round-trip cost of each size, and the share of candles whose move is larger than the cost.
3. Realizable:
   - 'open': bought at the candle's open, sold by a limit p above it, else at the close. Candidates: the 25 quantiles `QP` of
     open -> high in the fit period (those above zero).
   - 'pull': a resting buy d under the open (d = the 9 quantiles `QD` of open -> low in the fit period), filled in the first minute
     that trades strictly under it; the target counts only from a strictly later minute. Needs the minutes; frames of a week and up
     run 'open' only.
   - The percent kept is the one whose mean net in the FIT period has the highest lower bound: mean - t_required(candidates) * se.
   - It is judged on the HOLD period. Bar: t_required(cells), cells = 28 frames x 2 entries x 4 sizes + 13 rolling frames x 4 sizes
     = 276, so the bar is sqrt(2 ln 276) + 0.5 = 3.85.
   - Verdicts: 'alive' = hold t >= bar and fit mean > 0. 'dead' = pooled mean + 2 se < 0. 'interesting' = fit t >= 2 and hold
     mean > 0. Otherwise 'undecided'. Fewer than 30 candles (or 30 independent windows) in either period: 'undecided'.
   - `realizable` = p only when the verdict is 'alive', the fit lower bound is positive and the hold mean is positive. Otherwise None,
     which is a legal answer and is shown as "none".
   - A tie (high and low in the same minute) is taken against the trade.
4. The venue (limit 4 of the plan), only for a proposal that is alive in 'open' or 'pull' on a calendar frame: the same pair of
   orders on CEX.IO's own prices in the hold period (bought at the ask, sold at the bid; fees only, plus the part of the assumed
   slippage that exceeds half the measured spread). A candle counts when its first minute is recorded and at least 90% of its minutes
   are. With at least 40 such candles: if the mean net there is not positive, the percent is withdrawn (the proposal becomes
   'interesting', paper only); if it is positive, the edge written down is the LOWER of the two means. With fewer than 40: said, and
   the proposal keeps its verdict with the note "not checked against CEX.IO". Rolling-window proposals are never checked on the
   venue and say so.

## 5. Sample size (app/tf28.py `sample_verdict`)
n (independent candles, or history length / frame length for rolling windows): 30 and up = measured; 10 to 30 = reported only, never
used by a decision; under 10 = undecided, weight 0. Frames from 1w up are also measured on rolling windows of the frame's length in
steps of one day, with n_eff = length of history / length of the frame.

## 6. Robustness (measure.sweep), for the reference size
Fee a side 0, 0.10, 0.15, 0.25, 0.40% x slippage x0, x1, x3 x entry delayed by 1 and 3 minutes x each year x each volatility third.
Reported: the break-even fee, and how many cells stay positive. It feeds the stamp and changes no verdict.

## 7. The stamp (app/stamp.py), fixed here
Score = evidence (40 x min(1, hold t / bar), only when t > 0 and n_eff >= 10) + realizable percent (20 when alive with a percent; 10
when 'interesting' with a positive mean) + robustness (20 x share of positive cells) + sample (10 from n_eff 30; 5 from 10) + data
quality (5 when the slippage is measured and not assumed; 5 when the store passed its last check). A from 80, B from 60, C from 40,
D below. ready = A or B, a positive net edge, and no lesson in force against it. The stamp records; it blocks nothing.

## 8. The learner on the 28 frames (app/learn28.py)
State of the last closed candle: third of the close inside its range x which extreme came first (high / low / unknown) x colour x
volatility third (60 candles back, past only) = 54 cells. Walk forward: every forecast is written from pairs that closed before it.
Prior weight 20, a lean needs a distance of 3 points from the base rate and 30 cases in the cell; a record needs 200 forecasts.
A frame is 'alive' only when acting on the lean earned a positive mean net of cost with t >= t_required(frames judged). Skill with a
positive gross only = 'interesting'. Its rows on the consensus board carry no vote until a weight lesson is promoted by a click.

## 9. Candle structure (app/candlex.py)
Descriptive, no gate: which extreme came first (measured from the minutes, never from the colour), how often the colour rule would
have been right, wicks, what the first k children say about the parent's close.

## 10. The lessons loop and the gap audit (app/lessons.py, app/gapaudit.py)
- A lesson passes its evidence test with n >= 30 and t >= t_required(number of lessons tried so far).
- Shadow -> ready: at least 20 cases over at least 14 days, with t above the same bar, with against without, on paper.
- Promotion only by a click. Mode c (the default): every lesson runs in shadow first. Mode a: a tightening lesson is in force at once.
- A gate's value in the ledger = losses avoided - gains missed, from the minutes after each block only, net of cost. A gate whose
  value is negative beyond t_required(gates judged) over at least 30 graded blocks "costs money". A rule gate that may be lifted
  gets a lesson whose samples are the what-ifs of its blocks (it then passes the same evidence test and shadow as any lesson);
  a gate that may not be lifted is a report only. Risk gates are never lifted by a lesson. A lesson in force whose shadow record
  turns against it at t <= -bar gets a proposal to retire; retiring is a click.
No account history exists in this environment, so this run reports the loop's state as empty; it is tested on synthetic data.

## 11. What is reported, whatever it is
Every frame, every size, both entries: gross, net, the chosen percent, fit and hold statistics, verdict, the venue check, the sweep,
the stamp; the learner's record per frame; the structure tables; the basis against Binance and CEX.IO; how long each step took.
Expected before running (plan, limit 1): no realizable percent on the short frames, because the typical move there is smaller than
the cost. If that is what comes out, that is the result.
