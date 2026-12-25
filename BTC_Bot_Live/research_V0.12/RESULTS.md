# Results of the batches after L2 (PREREG-2, V0.12)

One section per batch, in the order in which they ran. Every number comes from `out/<BATCH>/`; the readings that decide were fixed in `BATCHES_OWNER_SESSION.md` before the run. Statistics of public market data only.

## TF0: the data gate. Passed (2026-12-24, 11:35 to 11:46 UTC)

| Check | Result |
|---|---|
| TF0.1 full verify of the store | pass: 8,052,007 minutes from 2011 to 2026, none missing, no bad hash, no mismatch, volume and continuity kept in every frame |
| TF0.2 minutes without a trade | no year from 2018 on is above 5% (highest: 2023 with 3.9%), so no year leaves the intraday endpoints; equal to the table of section 2.1 |
| TF0.3 high and low in one minute | no frame above 10% (5m: 6.1% in 2018-2021 and 4.1% in 2022-2025; 1h and up: below 0.1%) |
| TF0.4 Bitstamp against CEX.IO, 2024-09-30..2025-12-08 | all 15 frames pass: kappa 0.853 (5m) to 0.962 (3d), median lag 0 minutes. No haircut and no "proxy not validated" label |
| TF0.5 quotes that stand still for 15 minutes or more | below 0.7% of the minutes in every month except 2025-07 (4.5%) and 2025-09 (1.8%); they leave the execution endpoints |
| TF0.6 phase grids | pass: 28 frames equal the stored candles, 119 other offsets obey the merge rules |

What it means: a test on Bitstamp candles speaks for CEX.IO candles too, in the sense of "did the price reach 0.5% up or down inside the candle". Kept beside it, without a say in the verdict: in the held window alone (from 2025-07-01) the two short frames agree less, 0.755 at 5m and 0.792 at 10m; every frame from 15m up stays above 0.82. This matters for HV, which replays the harvest on Bitstamp's 5-minute bars: its registered readings with a stricter fill rule stand beside its result for that reason. DX-EX measures its 5m row on CEX.IO quotes themselves.

An expectation that was wrong: `BATCHES_OWNER_SESSION.md` expected 1w to have an undefined kappa. It is defined (0.948, 61 candles).

## MV0: does the fixed 0.5% move change a decision? No (2026-12-24, 11:46 UTC)

The harvest's target is twice the 30-day volatility, and the policy only sets a floor below which it cannot fall. On 2,899 days (2018-01-01 to 2025-12-08) that floor never bound: 0 days for 0.5%, 0 days for the 0.3% that stands without the policy, and 0 days for the 0.8% that belongs to a 0.25% fee. So the policy would have changed no harvest target. The two thresholds that move no money (`missed_need`, `cost_gate`) differ by 0.01 and 0.05 points on every day, by arithmetic. The swing target is counted forward only.

By the rule of section 6 (at least 5% of days) MV1 is not run: "the policy does not bind". Its five keys are registered and archived, and they stay counted. The list of entries that can produce a proposal is therefore HV1 alone.

## HV: the harvest and its R3 gate. Estimates; nothing decided (2026-12-24, 18:01 to 18:03 UTC)

In plain words: over 2,899 days (2018-01-01 to 2025-12-08) the harvest's buying and selling neither added nor cost anything that can be told apart from chance, once its exposure to BTC is taken out. What the R3 gate costs or saves could not be measured, because the reconstructed gate never closed in those years.

By L2's power gate HV1 and HV2 are estimates (registered label: descriptive-shadow), so there is no pass, no fail and no proposal. The sealed year was not opened. "Points a year" is the mean daily difference times 365, in percent of the 500 USD sleeve; one point is 5 USD a year there. 1,000 USD account, 0% fee and 2 bp a side.

| HV1, the ladder less a twin with the same BTC share | Points a year | Size-corrected 90% | Nominal 90% |
|---|---|---|---|
| registered statistic | +1.2 (2018-2021 +2.1, 2022-2025 +0.3) | -15.9 to +5.8 | -1.8 to +4.2 |
| twin matched at every 5-minute bar | -0.3 | -15.6 to +3.9 | -1.1 to +0.5 |
| 85 USD account | +2.2 | -4.0 to +6.7 | -0.7 to +5.1 |
| 250 USD account | +1.2 | -8.2 to +5.9 | -1.8 to +4.2 |
| at the 0.25% fee | -0.5 | none | -3.3 to +2.3 |

- **Without any skill** the first line would read -0.5 to -0.4, not 0. The registered seen bar was out of reach from the start.
- **The far low end (-15.9)** is not something the prices show. It comes from L2.C's size factor of 5.72, measured in a group of synthetic worlds in which the ladder hardly traded (58 of 2,000 had a test). It is the registered number and stays the one quoted first.
- **One year carries the estimate:** 2021 +12.6, 2020 -7.1, every other year between -0.8 and +1.8. Without 2021 the mean is -0.5.
- **The line "time-weighted" in the files (+7.5, not centred) is no sign of skill.** Its twin's exposure already contains the buys made during a day's fall, so a ladder beats it without any skill.
- The four fill rules and the two start years: none of the 8 lies below its zero-skill mean, so nothing points to a drag either.

**The account, for orientation (exposure not matched, descriptive):**

| | 2018-2021: growth a year | largest fall | 2022-2025: growth a year | largest fall |
|---|---|---|---|---|
| V7ns with 1,000 USD | 57.3% | -65.5% | 43.1% | -25.7% |
| V7ns with 500 USD, harvest with 500 USD | 44.0% | -48.6% | 30.9% | -23.4% |
| the harvest alone | 25.6% | -44.6% | 14.0% | -34.4% |
| hold | 35.2% | -81.4% | 18.6% | -67.0% |

The harvest holds about 36% in BTC on average. Half the money in it lowered growth by 12 to 13 points a year against a full core; it cut the largest fall by 17 points in the first four years and by 2 in the last four.

**The R3 gate (HV2).** "+0.00" for 'buy' and 'soft' means "not measured", not "the gate is free": with a gate that is always open the three ladders are the same ladder. Closed days in the reconstruction: 0 of 2,899 on both record windows; 1,081 of the 1,461 days of 2014 to 2017, before the scoring starts; and one day of 2019 on which t was 2.48 against the bar of 2.4. The reconstruction counts lots. The ladder sells only at a target, so every closed lot is a win (761 of 761), and a fall shows only in the open lots, at most 20: on the tightest day of 2018 there were 283 closed lots at +7.6% and 20 open ones at -59%, together still +3.2% a lot.

**The live gate is another thing, and this is the useful finding.** From its code (`app/registry.py`, `app/hvgate.py`): it re-marks the 20 open lots of a stored record at today's price. Lots that would have reached their target never leave that record, lots bought lower down never enter it, and the record was stored when the ladder was full. So the live gate depends on price alone and stays closed as long as the price stays low, whatever the ladder has earned since. The 0 closed days above say nothing about how often it closes. Whether a gate on a record that is kept up to date would serve the bot better is an open question. It would loosen a gate in front of real money, so it can only start as a shadow, and only with the owner's approval.

- Notes: the bar stamped 00:00 (one in 288) uses the state of the close before, where the frozen backtest uses the state that its own close completes. The size factors were measured at the 0.05% fill, from 2018 and on the rolling record; the other fills, the same-bar form, the runs from 2020 and the expanding record borrow them. In the live rule the bar 2.4 meets the unrounded t and -1.96 the rounded one. The column t of `arms.csv` has no meaning for HV2. HV2 at 85 USD (+0.24, +0.22) is chance: the closed days before 2018 left the accounts slightly different. HV2 at 250 USD rests on 2 days that matter. The taker half-spread is the last fresh quote before the order (99.8% of the bars from 2024-09-30), else 2.2 bp; CM uses the day's mean. The skipped-buy tables ("1M" is 30 days) are empty.

## CM: counter-moves inside a trend. All four tests fail (2026-12-24, 18:05 to 18:08 UTC)

In plain words: after the price moves 0.5% against the 20-day trend, the rest of the candle does no better than any other minute of that trend. Knowing the trend makes the forecast of how deep a counter-move goes 0.3% to 0.4% more accurate, far less than the 2% asked for. There is nothing here to trade.

| CMR: what follows a 0.5% counter-move, against a matched control | Move towards the trend | Cost to cover | Events | Outcome |
|---|---|---|---|---|
| 4h, a dip in an up state | -0.9 bp | 8.1 bp | 19,693 | fail |
| 4h, a rise in a down state | -0.1 bp | 8.1 bp | 17,849 | fail |
| 1h, a dip in an up state | +1.0 bp | 8.2 bp | 117,426 | estimate |
| 1h, a rise in a down state | +0.3 bp | 8.2 bp | 112,123 | estimate |

- **4h:** seven parts of the rule are not met, and each one alone is enough: Holm p is 1.0, the two windows have opposite signs, and an effect of 0.10 of the remaining volatility lies outside all four intervals. The high seen bar is not what fails them: a bar of 1.645 would give the same outcome.
- **Cost:** only 10% to 13% of the events lie on days with a measured CEX.IO spread; the others use 2.2 bp a side. On the measured days the half-spread is about 1.0 bp and the cost about 6 bp. The outcome is the same.
- **Structural support:** not yet known; it follows after DX-PD and DX-ST.

| CMQ: does the trend improve the forecast of the depth? | Smaller forecast error | 90% interval | 2018-2021 | 2022-2025 | Outcome |
|---|---|---|---|---|---|
| 4h | 0.27% | -0.05% to 0.58% | 0.46% | 0.08% | fail |
| 12h | 0.37% | -0.10% to 0.83% | 0.69% | 0.04% | fail |

- **Parts not met:** the gain of at least 2%, and the S3 rule (in the sealed year both gains have the opposite sign: t -1.27 and -1.50, beside the discount t of 3.680, or 3.864 with Newey-West). The registered sentence for every fail: "the trend state adds nothing to sigma-hat for counter-move depth at this frame".
- **The Holm test itself was passed (p 0.032)**, with the registered block bootstrap. The printed interval contains zero because it uses the fixed-b standard error, which is about 1.5 times larger. About four fifths of the gain come from 2018 alone, and most of it looks like a repair of the volatility scale rather than knowledge of the trend.

Descriptive tables, without a test: counter-moves of 0.5% are a little rarer than in shuffled minutes in all six pairs (by 1 to 6 points, `CMD_Q1.csv`); a dip that is bought reaches its 0.5% target in the same candle about as often in a down state as in an up state, once the size of the candle's moves is taken out (`CMD_Q3.csv`; the two rates it prints first are raw); on daily candles under the 12-week trend the move goes on instead of turning back (few episodes, so nothing may be built on it); the census of 21 frames sets no threshold.

How to read four lines of the files:

- **Shuffled minutes.** The shuffled value is far from zero (for example -0.12 at 4h) and the real one is about zero. It is not support for the effect: in a random order the price comes back to the trend more often than in the real one. Neighbouring minutes that partly cancel each other would do that; this was shown on synthetic prices only.
- **"Data defect flagged" (Binance check, both 4h arms).** The signs differ because all four values are within one standard error of zero. Nothing points to a defect in the data.
- **"Power 0.0175" (1h).** It comes from synthetic worlds and a bar of 10.10. The real standard errors are 0.008 and 0.012 of the remaining volatility, so an effect of 0.15 would have been seen.
- **Correction:** `CMD_R1d.csv` and the printed line give 41 and 44 episodes. The right numbers are 24 and 25; the count took the day of the event instead of the day of the candle. The means are right, the episode-cluster interval beside them is slightly off, and nothing hangs on it.

Seeds of the shuffles: 20267233, 20267235, 20267237; of the bootstrap: 20267225. A price that meets a level to the cent is sometimes missed, because the code compares logarithms; in this run that moved one 1h event and the fifth decimal of two means. A reading in which an arm skips an event without a control skips it in the readings beside it too; there was no such event in the tested arms.

- **Label from DX-PD and DX-ST (2026-12-25):** "structural support: by DX-PD alone, not confirmed by DX-ST". DX-PD's departure needs no direction, and neither batch supports a turning back after a counter-move; see their section.

## The independent recomputation of HV and CM (2026-12-24, 18:08 to 18:29 UTC)

Two further readers computed the results again with code of their own, up to 2025-12-08, without starting the batches.

- **HV: agrees.** All 35 rows of the estimates to 1e-8 points, the ladders, the lots, the accounts, and the gate day by day (the live function gave the same state on all 5,124 pairs of day and record that could be fed to it).
- **CM: agrees.** 33 comparisons; the outcomes of the four tests follow from the numbers. The one wrong number is the count of episodes named above.
- **Not recomputed:** L2's factors, power figures and bars; the numbers of the sealed year in CM; the census and the cluster intervals.

Their full reports: `out/again_HV.json`, `out/again_CM.json`.

## DX-MD: how often a 0.5% move happens, and what a fixed 0.5% target earns. Descriptive (2026-12-25, 06:41 to 07:05 UTC)

In plain words: from 2018-01-01 to 2025-12-08 a move of 0.5% was common, its size could be told beforehand by the volatility forecast, and its direction was close to a coin toss in all 15 frames. A resting buy with a fixed target 0.5% above it reached that target often and still lost a little on average, about as much as it does in a synthetic market without any structure. No pass, no fail, no proposal; the sealed year was not read.

| Frame | reaches +0.5% | reaches -0.5% | up first | down first | buy at the open: target reached | mean of a filled buy |
|---|---|---|---|---|---|---|
| 15m | 9.5% | 10.2% | 9.0% | 9.7% | 6.0% | -10.8 bp |
| 1h | 27.6% | 28.5% | 24.3% | 25.5% | 22.8% | -10.4 bp |
| 4h | 54.2% | 54.7% | 41.3% | 42.4% | 49.8% | -10.1 bp |
| 12h | 73.0% | 73.3% | 47.7% | 48.8% | 70.1% | -10.0 bp |
| 1d | 81.7% | 81.1% | 49.0% | 50.1% | 79.7% | -11.9 bp |
| 1w | 93.5% | 93.5% | 46.4% | 53.6% | 92.7% | -19.2 bp |

"Mean of a filled buy": sold 0.5% higher or at the candle's end, 0% fee, 2 bp a side, the half-spread on a sale at the end. All start hours together; the candles of 5m to 1d overlap (1h has 69,576 separate ones, 1d 2,899).

- **A high hit rate is not a profit.** At 1d four buys of five reach the target and the mean is still negative: the fifth loses more than the four earn.
- **The loss is not taken by the market.** Worlds with the real volatility and a random direction read -8.7 to -12.4 bp in the same line. For the buy at the open up to 12h it is 4 bp of assumed cost, 0.6 to 2 bp of half-spread and 5 to 6 bp because the price at the end of the fill minute stands below the limit. What comes after the fill minute is -0.1 to +0.6 bp: nothing to earn and nothing to lose.
- **Buying 0.25% or 0.5% below the open** reads -6.5 to -10 bp up to 1d. That is not "better": the same worlds read about -9 there. What is left, 1 to 3 bp, passes the count of 45 cells once in 2022-2025 (2h, 0.25% below) and can come from the bounce between bid and ask.
- **Size can be told, direction cannot.** On the third of the days with the lowest forecast 1h reaches +0.5% in 11.7% of the candles, on the highest third in 46.2% (the thirds come from the whole span). Volatility and the candle's length explain 96% to 99.7% of the differences between the frames.
- **"Up first" is below one half in every frame and in both windows,** so no frame offers a buyer the better side. "Down first" stands out in both windows only at 5m to 30m, by 1.5 to 2.5 points of the candles that moved. It describes a candle after the fact.
- **2d, 3d and 1w are one observation, not three.** They start only at 00:00 UTC, on the same days, and name the same first move. In 2018 to 2021 the first half percent after 00:00 UTC was down on 55 of 100 days (4.2 standard errors; p 0.0006 after counting 24 start hours); from 2022 to 2025-12-08 on 52 of 100, which chance explains (p 0.98). It was noticed after the results were read. It is a description of the past and no rule; at most a column of the shadow execution lab.
- **From 1h on real candles reach +0.5% less often than their own minutes in random order,** by up to 10 points (4h, 2018-2021) and 3 points (2022-2025). The minutes undo each other in part. Whether that is the bounce between bid and ask or a real turning back is a question for DX-PD and DX-ST.

**What the text file of the run says badly** (the numbers are right; the file stays as it came out):
- "earned -10.4 bp a fill" is a loss, and it stands there without the yardstick of a market without structure.
- The times are estimates of what would happen if the candle did not end. "Half of the candles are up 0.5% after 3.2 h" means that they have touched it by then.
- "Within 1h" is 28.1% at 1d and 32.4% at 2d because of the start hour, not because of the length.
- "Right 100%" in the table of the candle's own fields is so by construction: these fields only answer when they are certain.
- `DX-MD_fills_from_2025_07.csv`: the ratio 1.070 was measured on orders at most 10 bp from the price. For buys 25 and 50 bp below and for candles of days its use is a guess.

**The independent recomputation agrees.** Another program (prices in whole cents, one scan for each start minute) gave the same 2,811 numbers of the main tables and all 510 printed ones; intervals to 0.2 points and 0.55 bp, shuffled minutes to 0.09 points. Not recomputed: the intervals and the shuffles of 12 of the 15 frames, the one-minute-later setting, the barrier formula except roughly, and the volatility forecast itself. Full report: `out/again_DX-MD.json`.

## DX-EX: how an order that rests on CEX.IO fills, and what resting costs. Descriptive (2026-12-25, 08:53 UTC)

In plain words: at the end of the data (July to 2025-12-08) an order that rested at the quote was filled within an hour in about four cases of five and within a day in 96 of 100. Whether resting pays depends on one number, the fee of an order that crosses: above about 6 bp resting is cheaper, at zero trading at once is cheaper. No pass, no fail, no proposal; the sealed year was not read. It is a simulation on quotes; no real fill was used.

The order at the quote that is live at once and lies still, window held (2025-07-01 to 2025-12-08), before any fee:

| Rests for | filled, when the quote has to go through the price | filled, by Bitstamp's trades | resting costs | trading at once costs | taker fee at which both cost the same |
|---|---|---|---|---|---|
| 5m | 39.4% | 63.1% | 2.8 bp | 1.3 bp | 3.9 bp |
| 15m | 60.1% | 77.6% | 4.4 bp | 1.3 bp | 5.1 bp |
| 1h | 78.1% (76.2 to 80.0) | 88.2% | 5.8 bp (5.4 to 6.4) | 1.3 bp | 5.8 bp (5.1 to 6.5) |
| 4h | 89.0% | 94.0% | 6.8 bp | 1.3 bp | 6.1 bp |
| 1d | 96.0% (95.5 to 96.5) | 97.7% | 6.9 bp (5.7 to 8.2) | 1.3 bp | 5.8 bp (4.4 to 7.4) |

"Resting costs" = the price paid against the mid at the decision; what did not fill crosses at the end. The last column is the recomputer's, from the registered numbers; by Bitstamp's looser rule it is 0.9 to 2.7 bp.

- **The taker fee decides.** At the declared 25 bp resting for an hour saves about 15 bp an order (14.3 to 15.9); at zero trading at once saves about 4.5 bp (4.1 to 5.0). What is known of the fee stands under "The taker fee" below.
- **The five rows are one measurement, not five.** The same orders, one fill curve cut at five ends (0.17 points apart at most). Nothing here belongs to a 5m or a 4h candle as such.
- **The window fit (2024-09-30 to 2025-06-30: 94.6% within an hour, 0.7 bp at once) must not be quoted for today.** CEX.IO's quotes changed their nature twice: about 8 bp of spread in October 2024, exactly one price step (0.1 USD) in 99% of the minutes from December 2024 to June 2025, then 2 to 5 bp on average and many minutes that do not move, a minute behind Binance. The candles cannot say why. It is no error in how the candles join: a minute opens where the one before closed.
- **A filled order reads -7.1 bp after an hour, and not all of that is bad luck.** About 3.2 bp follow from the definition (a fill needs the quote to go through the price; the mark is the mid). About 3.9 bp come from the slow quote: it catches up with a price that the other exchanges have already left. The market itself then moves only 0.4 bp more.
- **What it does not know:** the queue, partial fills, the size of the order, the minimum order, and a direction. The orders here are placed every hour on both sides. After a real decision the price can run the trade's way (V0.11's B5.4: +27 bp within 4 hours, 95% interval +2 to +53), and then an order that waits costs more than this table says.
- **It is not the bot's own order beyond the first minutes:** the core's order gets a new price after 15 minutes and crosses after the set wait.

**The taker fee.** The registration (2.6) calls 0% taker measured. That rests on two deliberate test orders that crossed the market in an earlier version: the exchange reported no fee for either, and the balance around them fits a fee of zero (indirect: it was read back from the balance log). The bot's own rule (two crossing fills checked against the balance by the present code) is not met yet, the exchange still declares 0.25%, and a fee waiver can end. So 0.25% goes on binding where the registration says so, and both columns are printed. The design papers in `research_V0.13` said "not measured"; they carry a correction.

**What the text file of the run says badly** (the numbers are right; the file stays as it came out):
- The first six lines set resting (+1.7 bp) beside trading at once (+0.7 bp) without "before fees".
- They mix two orders: "half of all", "was worth" and "had missed" belong to the order that is priced a minute earlier.
- "Fills by quotes are the careful rule" holds in held only; in fit Bitstamp's rule is the careful one.
- The column "divided by the ratio" (1.070, measured over 4 hours) is far too high at 5m and 15m, where the batch itself measures 1.26 to 1.90.
- "An unfilled one had missed +261.5 bp" stands on 1.7% of the orders.
- "2 bp a side and the 0.25% fee on every fill, resting or not" is the program's strict accounting, not the owner's fee.

**The independent recomputation agrees.** Another program (whole price steps, one table of orders by minutes) gave all 180 cells of the main table, both windows, both fill rules, the 300 rows of the other settings, the 1,920 rows of the scatter and V0.11's six published numbers. With exact price steps instead of the kept rounding 16 of 360 fill rates move, by at most 0.023 points. Not checked: any real fill, why the quotes changed, and the intervals of 5m, 15m and 4h. Full report: `out/again_DX-EX.json`. While looking up B5.3 its author saw the summary lines of V0.11 for the sealed year; none was used.

## DX-HV: how long the harvest ladder waits and holds, and how often it trades. Descriptive (2026-12-25, 08:54 UTC)

In plain words: the harvest ladder (20 lots, the owner's R3 rule, 1,000 USD account at the start of 2014) buys about once in five and a half days, in bunches. Half of the lots it buys are sold within a week. But the lots that an owner sees when he looks are the slow ones: 92 of 100 lots held at the end of a day belong to those that need more than a month. No pass, no fail, no proposal; the sealed year was not read. It is a simulation on Bitstamp's minutes; no real fill was used.

| | S1i (2018 to 2021) | S2 (2022 to 2025-12-08) |
|---|---|---|
| Fills a day, purchases and sales together | 0.345 (0.249 to 0.447) | 0.375 (0.274 to 0.475) |
| Purchases, and days between two of them on average | 252, 5.6 days | 277, 5.2 days |
| Wait after a purchase until the next one: half within | 20.8 hours | 1.0 day |
| Wait from the end of any day until the next purchase: half within (recomputer) | 9.4 days | 8.0 days |
| From purchase to sale: half within | 6.8 days | 5.8 days |
| Sold within a day / a week / 30 days | 24 / 50 / 71 of 100 | 18 / 54 / 75 of 100 |
| Lots open at the end of a day, average, and days with all 20 | 9.2, 12.5% | 8.9, 5.2% |

- **Two times for one question.** Purchases come in bunches: after one the next often follows within a day, and then nothing happens for a week or more. Who looks at the page on some day waits eight to nine days in half of the cases.
- **A full ladder is slow.** The average holding time is about 47 days, the median 6. Of the lots that stand at the end of a day half still need about 129 days or more. On days with all 20 lots, 98 of 100 are slow ones and they hold about three quarters of the ladder's money.
- **The number of lots decides how often it trades** (both windows together): 1 lot 0.018 fills a day, 2 lots 0.037, 4 lots 0.080, 8 lots 0.180, 20 lots 0.360. With 1 lot that is one purchase in about 111 days, and the ladder is full on 98% of the days: it does not wait for a price, it waits for a sale.
- **What keeps it from buying:** the quarterly meta gate. It kept buying shut for 28.5% of the time and ended all 74 orders that were withdrawn. The R3 gate was closed on no day of these windows (it came close once in S1i), so the equal rows "with the R3 gate" say nothing about what that gate costs. The same holds for the rows with the 0.25% fee and with k, m, widen fixed at 1, 2, 1: the yearly choice was 1, 2, 1 anyway.
- **What the fills add beyond the coins that are held:** +1.18 points a year at no fee, -0.48 at the declared 0.25%. This is HV's own number again. It is not the harvest's return, and +1.18 cannot be told from chance (HV: -1.8 to +4.2). The gap between the two fees is arithmetic: the ladder trades 6.6 times its money a year.

**What the text file of the run says badly** (the numbers are right; the file stays as it came out):
- The rows "account of 85 USD" and "account of 250 USD" began in 2014 and had grown to 2.3 to 7.6 times by the windows. They say nothing about somebody who starts small today: an 85 USD account gives its ladder 42.5 USD, and that allows 1 lot on nearly every day of 2025, not 19.8. The rows with a fixed number of lots are the ones to read, and their money is the ladder's own, half of the account.
- "How long the owner waits: 20.8 h" is the time after a purchase, not from any day.
- "Half of the lots reach their target within 6.8 days" is true for new lots only.
- The clock "one price" leaves out the 36 purchases at the market and does not say so; with them the median in S1i is 2.5 days, not 2.7.
- The table of the fills' worth has no interval, and "only the split between the two fees is new" is only half right (HV printed its own 0.25% row).

**The independent recomputation agrees.** A new ladder in plain code, written from section 7, gave 2,881 of 2,920 values equal to seven decimals; the other 39 were one column that its first pass read from the wrong ladder, and they agree too. Not checked: the frozen walk and the meta gate themselves (they were called, not written again) and the coverage of the intervals. Full report: `out/again_DX-HV.json`.

## DX-PD and DX-ST: is the inside of a candle a random walk? Descriptive (2026-12-25, 09:27 and 09:53 UTC)

In plain words: the inside of a candle differs clearly from a coin toss, but not in a way that can be traded. Highs and lows are made earlier and the close lies farther from the last extreme than chance gives. That says when the market is restless. It says nothing about up or down. No pass, no fail, no proposal; the sealed year was not read.

**DX-PD** compares the candles of Bitstamp's minutes with the same steps of 5 minutes (and of an hour) under random signs. It departs in all six frames (1h to 1d), in S1i (2018 to 2021) and in S2 (2022 to 2025-12-08):

| Candles of a day (all start times) | S1i, real | S1i, random signs | S2, real | S2, random signs |
|---|---|---|---|---|
| The high falls into the last tenth of the candle | 14.8% | 19.0% | 15.0% | 19.0% |
| The low falls into the last tenth | 12.3% | 19.0% | 13.7% | 19.0% |
| The close is within 0.1 sigma of the later extreme | 7.9% | 17.5% | 9.7% | 20.0% |
| High and low are both made at half time | 20.4% | 13.5% | 20.6% | 14.5% |
| The high comes before the low | 48.6% (47.1 to 50.1) | 50% | 49.9% (48.2 to 51.4) | 50% |

**DX-ST** asks whether moves go on or turn back, by variance ratios from 15 minutes to a week (1 = random walk). By its rule it does not depart: returns of 5 minutes do in both windows (p = 0.002 and 0.001), returns of an hour in S1i only (p = 0.027 and 0.57).

| Horizon | Ratio S1i | Ratio S2 |
|---|---|---|
| 15 minutes | 0.954 | 0.968 |
| 1 hour | 0.901 | 0.958 |
| 4 hours | 0.828 | 0.943 |
| 1 day | 0.829 | 0.955 |
| 1 week | 0.808 | 1.008 |
| 4 hours, from hourly returns | 0.922 | 0.979 |

- **The registered label for batch CM:** "structural support: by DX-PD alone, not confirmed by DX-ST". It was fixed before the run and stays. What has to stand beside it: DX-PD's departure needs no direction, and neither batch supports the idea that a price turns back after a counter-move. No arm of CM passed, so the label changes nothing.
- **How much is given back, by DX-ST's own ratios:** since 2022 about 0.7 bp over the three hours after a typical hour, and nothing after a typical day. A purchase and a sale cost 4 bp at 2 bp a side, before the half-spread.
- **Why the two batches differ.** Both texts name two harmless causes, a bounce between bid and ask and a volatility that rises after falls. **That explanation is wrong for the main pattern:** in the recomputer's synthetic worlds both move it the other way. A third cause gives nearly all of it: a volatility that rises after a net move in either direction, or at a new extreme. The next move there is a fair coin toss by construction, the variance ratios stay near 1, and folding up and down does not cancel it. The curve of small swings at 1h needs a bounce or a little turning back besides.
- **One number on the real minutes for that third cause,** fixed before it was read: after an hour with a net move the next hour is more volatile than after an equally long way without one (partial correlation +0.069 in S1i and +0.078 in S2, against -0.004 and +0.003 with random signs, SD 0.005). In S1i a bounce can be part of it. It makes the cause likely and does not prove it.
- **What nobody may conclude:** that a price at the high of the day tends to fall (the high of a candle is known only at its end), or that an open candle can be traded.

**What else the two text files say badly** (the numbers are right; the files stay as they came out):
- "The rule departs in 0 of 480 worlds without structure" reads like proof of a structure. None of those worlds had a volatility tied to the net move; the rule departs in 4 of 4 of the recomputer's when a tenth of the variance follows the trend.
- DX-ST: "the bounce between bid and ask can be all of it" is wrong for S1i, where hourly returns depart as well (p 0.027 on the same page). By Roll's estimate the bounce is about a third of the gap at 15 minutes and a seventh at 4 hours in S1i, and under a tenth in S2.
- Distances of 28 to 68 SDs are in the spread of random signs on one fixed volatility. In blocks of days the limit in the same unit is 10.0 and 5.5, not 3.45. The departure passes that too.
- "Walk 17.5%" is above the 16% of a Brownian motion because the forecast sigma is about a quarter larger than the volatility the day then has.
- The effect at 5 minutes became weaker since 2022. At 15 minutes that is the bounce; at 4 hours the bounce explains 2 of 11.5 points.

**The independent recomputation agrees.** Another program gave all 12 counts and shares of high first, 240 shares of the times, 692 of the curves, and 16 ratios with their z; 200 random paths and 500 draws of its own gave the same limits and p within chance. Ten lines on one candle a day (from 00:00 UTC, closes only) show the same departure (17.7% against 25.0%, 16.6% against 25.3%), so it is no artifact of the overlap. Not checked: the forecast sigma, the band from blocks of days, and the batches' own synthetic worlds. Full report: `out/again_DX-PD_DX-ST.json`.

**With this the batches approved on 2026-12-24 have all run:** TF0, MV0, HV, CM, DX-MD, DX-EX, DX-HV, DX-PD and DX-ST. None of them found an edge that passes its own test; what they found is in their sections (the size of moves can be told, the direction cannot; what waiting costs; how the harvest really behaves).

## Deviations and register

- D-V12-TF0-1, D-V12-TF0-2 and the six keys of batch TF that no longer exist: see `BATCHES_OWNER_SESSION.md`. 1m is always a tie, by construction, and is not listed in `out/TF0/gate.json`; a later batch leaves it out itself.
- During the run, for 43 seconds from 11:43:51 UTC, a helper of the owner's session wrote a later version of `v12_run.py` and `b_tf0.py` over the checked ones and put them back. The running process had loaded its code before that; `out/TF0/runtime.json` and the file hashes name the checked version, and nothing was written to the register meanwhile.
- The register's note of TFB-2h and TFB-12h says only that they were not run. What was new in them against B7.5: the frame, and all hourly phases pooled.
- D-V12-HV-1, D-V12-HV-2 and D-V12-CM-1 to -3: see `BATCHES_OWNER_SESSION.md` and each batch's `deviations.json`. That document says that a shuffled value as large as the real one would show that a CMR result is contained in the size of the candle's net move; the case did not arise.
- **Correction (2026-12-25), one column of `out/CM/CMD_Q3.csv`; no test, label or decision changes.** `fill_rate_times_the_ratio` multiplies the fill rate since 2025-07-01 by B5.3's held-out ratio 1.070. The ratio is the fill rate by Bitstamp's minute trade-through over the fill rate by CEX.IO's quote crossing (`research_V0.11/out/B5/B5_3_haircut.json`, "rule"), so Bitstamp's rate is too high by it and has to be divided. The right values are 0.139 (P1, 1h), 0.376 (P2, 4h) and 0.678 (P3, 1d), not 0.160, 0.431 and 0.776. The file stays as the run wrote it. The implementer of DX-EX found it; DX-MD's script had the same slip and is corrected before its run.
- CM opened the sealed year once, under its own register line, which is closed. HV did not open it.
- D-V12-DX-MD-1 (one counted key more, for the other settings): see `out/DX-MD/deviations.json`. DX-MD did not open the sealed year. Its recomputer, looking up the ratio 1.070, saw four averages of the sealed year that V0.11 had published; none was used.
- D-V12-DX-EX-1 to -4: see `out/DX-EX/deviations.json` and `BATCHES_OWNER_SESSION.md`. V0.11's B5.3 made again: 6 of 6 equal, so the table is adopted.
- D-V12-DX-HV-1 to -3: see `out/DX-HV/deviations.json` and `BATCHES_OWNER_SESSION.md`.
- D-V12-DX-PD-1 to -5 and D-V12-DX-ST-1 to -3: see each batch's `deviations.json` and `BATCHES_OWNER_SESSION.md`.
- D-V12-DX-PD-6 (after the run, 2026-12-25, 10:05 UTC): the owner's session asked the recomputer for one more descriptive number per window on S1i and S2, the partial correlation of an hour's net move with the next hour's volatility. Its definition was written down at 10:11 UTC and read once at 10:21 UTC, after the results of both batches were known. It is no arm, has no bar and changes no label; it is counted here as one more look.
