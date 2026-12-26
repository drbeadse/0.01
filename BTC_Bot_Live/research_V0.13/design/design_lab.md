1. The lab is a practice table: every hour the bot writes down what six fixed ways of buying and selling would have cost on CEX.IO's real book. It sends no order and asks the exchange for nothing extra.
2. Today's way (rest at the best price, up to 4 hours, then cross) is one of the six; one of the others does not wait at all.
3. Hours can teach the price of trading: the spread, the chance of a fill, the time until it, and the move after it.
4. Hours cannot teach where the price goes after the core's own decisions. Only decisions teach that, there are about 14 a year, and a difference of 0.02% would need more than 21 years.
5. So only two small improvements of today's way get a real test. The other three ways are a price list: they were tested before, and the rules forbid testing them again under a new name.
6. The first verdict can come after 84 good days, so 3 to 4 months after the start. A difference of 0.02% a trade is then normally seen.
7. What it is worth, honestly: 0.02% a trade is about 0.12 points a year on the whole account, 0.05% is 0.29, 0.10% is 0.59. This will not make the bot rich.
8. Its bigger use: a checked answer to "would this order really have been filled?", which the paper twin, the shadow ladders and the weekly lost-money account all need.
9. The forecast of the size of the move gets no order rule now. The lab only shows whether waiting costs something else on wild days than on calm days. Orders placed further away because of the forecast already failed.
10. A win can only become a card that you approve or refuse, with 24 hours after your click. One fact would matter more than any win here: whether the bot pays 0.25% or 0% when it crosses. It has not been measured.

---

# V0.13, item 1 (with item 2): the shadow execution lab

Design of 2026-12-24. It ran on no market data and changed no code. Paths are relative to `/home/user/0.01/BTC_Bot_Live` unless they are absolute. Line numbers are as of 2026-12-24, about 23:00 UTC; another job is writing the tree, so they can move.

Short names for sources

| short | file |
|---|---|
| B5 | `research_V0.11/out/B5/RESULTS_B5.md` |
| P | `research_V0.12/PREREG.md` |
| PS | `research_V0.12/design/power_sketch_out.md` |
| BR | `/tmp/claude-0/s/396923183262/scratchpad/v13/BRIEF_IDEAS.md`, with the owner session's answers of 22:55 UTC, which bind this design |
| INV | `/tmp/claude-0/s/396923183262/scratchpad/v13/inventory.md` |
| SIM | `/tmp/claude-0/s/396923183262/scratchpad/v13/lab_sim/` (`lab_power2.py` with `out_full.json`, `lab_power3.py` with `out_extra.json`): **synthetic series only**, about 100 seconds of one thread in all |
| arithmetic | calculated here from the numbers named beside it |

"bp" is a basis point, 0.01%.

## 1. The question, and what may not be asked

The lab asks: for the same small order at the same moment on CEX.IO's book, what does each fixed way of executing it cost, and is one of two untested variants cheaper than today's rule?

What was tested before, and what follows from it (P 2.9, l.317: a re-test that changes only a threshold, a lookback or a reading is not allowed)

| earlier test | how it ended | what the lab does with it |
|---|---|---|
| B5.1: at once against the 4 h maker-first chase, at the core's own decision times, fees 0/0 | At once was cheaper by 0.84, 6.68 or 8.18 bp in the fit window (n = 139), depending on the fill rule; 1.90 bp dearer on the 5 held-out events under the first rule. FAIL, class final (B5 l.58-64, l.101; P l.972-977) | "At once" is in the price list. The lab never claims that it beats waiting |
| TF-EXEC-W: rest for W, then cross | not selected: seen (P l.799) | 15 min and 1 h are in the price list, never a test |
| V0.05 test 4: a limit below the decision price by the forecast range | 6 to 66 bp dearer: failed (`research_V0.05/RESULTS.md` l.50-53) | No distance rule from the size forecast. This is a "not again", said plainly |
| R35: resting 0.3% to 2% away, 16 combinations | all failed (`app/registry.py` l.137-139) | No far-resting policy |
| B5.6 basis window; B5.5 spread estimators | failed, final | not used |
| E5: paired test on real decisions | "do not run", only again if the fee regime changes (P l.733) | Real decisions are shown with their count, without a verdict |
| R47 (cancel a resting buy when the leading venue falls), the dynamic collar width | already run forward elsewhere (INV section 1a) | not copied |
| V0.06 test 9: quote inside the spread, pegged to the reference | **never run**. Its registered path is "the replay venue on the user's recordings, then order against order" (`research_V0.06/PREREG.md` l.36) | The lab is the first half of that path. Counted once |

I found no earlier arm on the re-pricing step. Every file has it fixed at 15 minutes (a word search over the .md and .py files of all research folders). So a 5-minute step is a new question.

## 2. The six policies

All start at the same moment, with the same mid, for the same size: the exchange's minimum order. All have a common end: what is not filled at the end of the policy's wait crosses the book at the next book row. No policy waits longer than 4 hours, because after a decision the price has moved 27 bp against a waiting order by then (B5 l.217-222).

| id | the rule in one line | role |
|---|---|---|
| `today` | Rest at the bid (one tick above it when the spread is wider than two ticks); after 15 minutes move to the new best price if no longer at it, after 6 moves only every 60 minutes; cross after 4 hours. (Sell mirrored.) | the reference |
| `now` | Cross at the first book row after the start. **No waiting** | price list |
| `w15` | Like `today`, but cross after 15 minutes | price list |
| `w60` | Like `today`, but cross after 60 minutes | price list |
| `inside_peg` | Like `today`, but rest one tick inside the spread, moving to the middle as the 4 hours run out, never above the mean of Binance and Bitstamp less 1 bp | **test 1** (V0.06 test 9) |
| `r5` | Like `today`, but move after 5 minutes; after 6 moves every 20 minutes | **test 2** (new) |

- `today` is a frozen copy of `livebot._chases` (`app/livebot.py` l.8315-8432, defaults l.37: 10 s poll, 15 min, 4 h). By BR its wait is the **configured** one. `inside_peg` is a frozen copy of `_quote_alt` (l.8293-8313).
- The switches for both tests exist: `live.safety.quote_policy` and `live.reprice_minutes` (`app/policy.py` l.316, l.417). So a win needs no new code on the money path.
- `inside_peg` has a known weak side: when CEX.IO trades above the other two venues, its cap puts the buy below the best bid, and it may wait long. The lab prints how often that happened.
- `r5` sends at most 8 orders in its first hour (arithmetic: the first, 6 moves in 30 minutes, 1 more). The kill switch trips above 12 an hour (`kill_orders_h`).
- The parameters of `today` are part of the record's key. If the owner changes one (wait, step, order life), the record closes and a new one starts. Two different "todays" are never added together.
- What real life has and the copy has not: orders that expire after 2 hours (`chase_gtd_h`) are placed again at the same rule; the pause of buys around macro events is not copied, but such hours carry a mark; refusals and lost answers are not simulated.

## 3. Moments and sides

- **Every hour at hh:05:00 UTC, both sides.** The core's daily decision is at 00:05 (B5 l.44-45), so the lab stands on the same minute.
- **Both sides, not "the side of the day".** For every policy a buy and a sell start together. The trend of the market then cancels in the average. With one side a day, one rising month would be mixed into the cost of buying.
- **Every real decision as well**: the start of each real core chase, with its real side, the wait in force at that moment, and which core was in force: V7ns, or C9b-Mayer on a day without on-chain data (BR). These rows go to **their own table** and never into the hourly average.
- One policy's 4-hour window overlaps with the next three hours' windows. Section 7 deals with that by judging days and not hours.

## 4. When is a virtual order filled?

What the recorder has (`app/recorder.py` l.137-148, l.272-307): the book about every 15 s, with the best 5 levels and their sizes, stamped by the exchange; CEX.IO's trades polled every 30 s, by exchange second, with low, high, and volume by the aggressor's side.

**The main judge is strict.** A buy resting at p counts as filled at p only when, at least 5 seconds after it was placed and before it was moved:
- a trade second has a low **below** p (at least one tick) with seller-initiated volume, or
- a book row has its best ask **below** p.
A trade at exactly p does not count: our place in the queue is unknown. The sell is mirrored.

**Two more judges stand beside it, always:**
- the kinder one: filled as soon as the main judge **or** the queue rule of `app/replayvenue.py` (l.13-15, l.82-95) says so. In the queue rule the size in front at the level must trade first, and volume at exactly p counts half. The queue rule alone is not always kinder: a trade through p does not fill an order whose recorded queue was larger than that second's volume. Hence the "or";
- the harsher one: the price must pass p by 0.05%, the paper twin's own default (`app/hvgate.py` `THROUGH`, `app/twins.py` `THROUGH`).

Why three: in B5.1 the rule for a fill moved the cost of the 4-hour chase from 2.71 to 10.04 bp (B5 l.58-60). That is more than the policies differ. **A win must have the same sign under all three judges.**

**Crossing.** At the first book row at least 5 s after the moment, walking through the recorded levels for the minimum size, plus the taker fee. If there is no such row within 5 minutes, the hour is invalid **for all policies**.

**The bot's own orders.** Its real orders stand in the recorded book. Their size is taken off the level, and an hour in which a real order of the bot was at the best price is marked and left out of the main number.

**Prices further from the touch.** For each hour and side the lab also keeps how far the trades and the opposite quote went past the starting best price within 5, 15, 60 and 240 minutes. From these 8 numbers the fill share at any distance (2, 5, 10 bp and so on) can be read later. No seventh policy is needed. The committed curve to compare with, held-out CEX.IO window, 4 hours: 0.891 at the best price, 0.868 at 2 bp, 0.823 at 5, 0.757 at 10 (B5 l.155-176).

## 5. Checking the judge against the bot's real fills

Every real resting order in `orders_life.jsonl` (from sent to final) is replayed through the same three judges, with its own price, side and lifetime.

| | really filled | really not filled |
|---|---|---|
| judged filled | right | **too kind** (dangerous: paper looks better than life) |
| judged not filled | too strict | right |

Every share is taken over all checked orders.

- The table is kept apart for orders within 2 ticks of the best price and orders further away. The harvest's orders are mostly far away: they check "did the price come through", not the queue at the touch. The core has only a few orders at the touch a year. The page says on how many of each the check rests.
- **Pass:** at least 30 real orders, at least 10 of them not filled, and a "too kind" share whose 95% upper limit is at most 10%: 0 of 30, or 1 of 46 (arithmetic, binomial).
- **Fewer than 30:** the page says "not checked yet". The lab goes on, but no win may become a proposal.
- **Failed:** the harsher judge becomes the main one, from a new record with a new hash. The old record is not re-read with the better rule.

**TWF (V0.12) does something close. Decision: one shared table and one shared function, but two registrations.**
- The table of replayed real orders is written once. `twins.own_add` (`app/twins.py` l.122-131), TWF and the lab read the same rows, so three parts of the bot cannot hold three opinions about one order.
- TWF keeps its own question (does a fill rule that depends on volatility and spread beat the fixed 0.05%), its own slot in the error budget and its own verdict (P l.684-690). Merging would change a hashed registration. TWF will probably never decide: its power is 0.20 (`research_V0.12/out/L2_report.md` l.41, l.481), 0.146 on its own orders (section "TWF on its orders").
- The lab uses the table only as a yes-or-no check, never to fit its judge.

## 6. The primary number, and how it speaks for decisions

**Primary number.** For each valid hour and side:

cost(policy) = side x (average price paid - mid at the moment) / mid, in bp, plus the fee, with the unfilled rest closed by the rule of section 2.

difference = cost(policy) - cost(`today`). The day's value is the average over both sides and all valid hours that **started** on that UTC day.

- Fees: maker 0% (measured), taker **0.25%** (declared, not measured; it binds every decision, BR). The same table is printed with taker 0%. A win must hold at both.
- Beside it, never instead of it: fill share at 5, 15, 60, 240 minutes; median minutes to the fill; share closed by crossing and what that cost; the move 1 hour after a fill; the spread at the moment.

**What each kind of moment teaches**

| | every hour | only a real decision |
|---|---|---|
| spread, fee, fill chance, time to fill | yes | too few |
| move after a fill, cost of the unfilled rest when there is no trend | yes | too few |
| behaviour by the forecast size of the move | yes, one forecast a day | no |
| the drift in the trade's direction | **no**: at random times +1.91 bp in 4 h, interval [-7.85, 11.02] | **yes**: +27.25 bp in 4 h, [2.42, 53.00], n = 144 (B5 l.217-222) |

**How the two are put together.** The estimate for a decision has two parts, always printed as two lines:

1. *the hourly part*: the measured cost above;
2. *the drift part*: the same recorded hour is replayed a second time with B5.4's average path added to every quote and trade, in the direction of the order: +0.98 bp at 5 minutes, +3.55 at 15, +2.55 at 60, +27.25 at 240, straight lines between. The extra cost is the drift part. It is repeated with a path made of the lower 95% limits and one made of the upper ones (B5 l.217-222).

The sum is an estimate with its range, with the words "the drift part comes from 144 decisions of 2016-2025 that were already looked at". By BR it may be shown to the owner. **A proposal needs the hourly part to pass by itself.** In addition the sum may not turn against the variant at any of the three paths.

Why a replay and not a formula: the obvious short cut is the average slope of cost on the 4-hour move, times the drift. In SIM, with a steady drift of 27.25 bp in 4 h, the short cut gave 0.65 to 1.06 bp for `today` where the replay gave 1.56 to 2.86 bp. It is wrong by a factor of 2.4 to 2.8.

What to expect, from synthetic series only (SIM, `out_extra.json`): most resting orders fill within minutes, so they feel only a small part of the 27 bp.

| extra cost from the drift (bp) | lower path | centre | upper path |
|---|---|---|---|
| `now` | -0.15 | 0.05 | 0.24 |
| `w15` | -1.7 to -1.9 | 1.5 to 1.7 | 5.9 to 6.8 |
| `today` | -2.2 to -3.2 | 1.7 to 2.4 | 7.4 to 9.0 |
| `r5` | -2.1 to -3.0 | 1.4 to 2.2 | 6.2 to 8.1 |

Even the upper path costs less than a taker fee of 25 bp. If that fee is real, today's patience is right. If it is 0, B5.1 pointed the other way, but B5.1 is final and the lab may not reopen it.

**The limit of this construction.** It assumes that spread and fill behaviour are the same at decision moments as at other hours. The lab prints 00:05 beside the other 23 hours so that a gross difference shows. If decisions fall in special markets, only decisions can show it.

## 7. The statistics

**Unit: the UTC day.** Neighbouring hours share the same market for up to 4 hours, so 24 hours are not 24 facts. A day counts when at least 18 of its 24 hours are valid.

**A valid hour:** a book row within 30 s of the start, no hole in the book longer than 5 minutes in the 4 hours, no hole longer than 60 s in the first 30 minutes, both sides computed for all six policies. If one policy cannot be computed, the hour is dropped for all.

**Family: two tests**, `inside_peg` and `r5` against `today`, one-sided ("cheaper"), 5% for both together, so 2.5% each. They are registered under a V0.13 plan of their own in F-EXEC, not in PREREG-2's pools, whose slots are fixed. The three price-list policies are registered as descriptive, `retest_of` B5.1 / TF-EXEC-W, `seen=true`, and get intervals but no test.

**The bar. All of these must hold for a win:**
1. the outcome "no difference that matters" (below) is read first and does not hold. So the gain is not shown to be smaller than 2 bp, which is P's default effect for execution (l.277-283);
2. the daily differences have a t of at most **-5.0**, with an error that allows for neighbouring days (Bartlett weights over 30% of the days);
3. the plain daily t is also at most -3.75: F-EXEC's own bar for 32 counted trials (the 25 of P l.334, plus the two tests, the three price-list policies and the two readings of section 9; arithmetic with the formula of `app/trials.py` `dsr`, which gives 3.64 at 25);
4. the same sign under all three fill judges and at both taker fees;
5. the judge check of section 5 passed;
6. the decision estimate of section 6 does not turn at any of its three paths.

Why 5.0: eleven looks are allowed, and ordinary days are not independent. In SIM the largest value needed to keep a 2.5% error for the two tests was 4.38. With 5.0 the false wins were 0.0% to 1.8% per test. The rest is reserve, because real markets are rougher than a simulation.

**Why the three others may not be tested even by accident.** With a 0.25% taker fee the difference of `w15` or `w60` depends on how wild the weeks are (day-to-day correlation 0.2 to 0.55 in SIM). The same rule then gave false alarms in 8% to 25% of the runs. Their intervals are therefore made from blocks of 28 days and come with that warning.

**Outcomes**

| outcome | condition |
|---|---|
| cheaper | the six points above |
| **no difference that matters** | mean ± 5.0 x error lies inside ±2 bp. Today's rule stays, the question is closed. This is a full result |
| dearer | t at least +5.0 |
| too early | anything else |

**Looks.** On the loop's fixed 28-day dates (first 2027-01-10, `app/loop.py` l.522-527), from the first date with at least 84 valid days. A test stops at its first verdict. The last look is at 364 valid days, or 540 calendar days after the start; then it closes as "not decided". Between looks the page shows counts, coverage and the check of section 5, **not the differences**.

**Planning without peeking.** After 28 valid days the lab prints the scatter of the daily differences, without their mean or sign, and from it the expected month of the verdict.

**A test of the lab itself.** `today` on the odd hours against `today` on the even hours, with odd and even swapped every day. The true difference is about zero. If this pair ever reaches |t| of 5, every verdict is held back: the lab is broken.

## 8. How long until a verdict

**On real decisions alone it never comes.** Paired events needed for 80% power at a scatter of 14 bp, one-sided 5%: 303 for 2 bp (PS l.60-66), 49 for 5 bp, 13 for 10 bp (arithmetic). At 14 decisions a year that is 21.6, 3.5 and 0.9 years. The scatter of 14.36 bp per event is B5 l.103.

**On hours it comes at the first look, if the days are as quiet as in SIM.** SIM has four synthetic markets (yearly volatility 35% to 90%). In two of them an order at the best price fills after about 5 minutes in the median, as in CEX.IO's held-out window; in the other two after about 12, slower than anything measured (B5 l.155-176: 1 minute in the fit window, 5 held out).

| in SIM | `inside_peg` - `today` | `r5` - `today` |
|---|---|---|
| scatter of one order pair (bp) | 1.2 to 2.5 | 7.4 to 21.9 |
| scatter of a day (bp) | 0.2 to 0.4 | 1.1 to 3.2 |
| a 2 bp difference proven after 84 days | 100% | 88% to 100% |
| after 168 days | 100% | 99% to 100% |
| "no difference that matters" proven after 84 / 168 days | 100% / 100% | 76% to 100% / 97% to 100% |

SIM is too kind to `inside_peg`: it gives no reward for standing first in the queue and shows no traders who pick off a better quote. Its real scatter will be larger. The shares above are for one judge and one fee; a win needs all three judges and both fees, so the true chance is somewhat lower.

**So here is the time to a verdict by the scatter of a day, whatever causes it** (SIM, `out_extra.json`: valid days until 80% of the runs decide)

| scatter of a day | 2 bp | 5 bp | 10 bp | "no difference that matters" |
|---|---|---|---|---|
| 2 to 3 bp | 84 days, about 3 months | 84 | 84 | 84 |
| 5 bp | 168 days, about 6 months | 84 | 84 | 196 |
| 8 bp | 364 days, about 12 months | 84 | 84 | not in a year (62%) |
| 12 bp | not in a year (46%) | 168 days, about 6 months | 84 | not in a year (14%) |

Add the lost days. With 9 of 10 days valid, 84 days are 93 calendar days, and up to 28 more until the next fixed date: **3 to 4 months**.

**A verdict is not yet a proposal.** The check of section 5 needs 30 finished real orders, 10 of them unfilled. The core alone does not give that in a year at the touch. The harvest would give about 100 fills a year at 20 lots (P l.689), fewer with fewer lots or a closed gate. So a win can stand on the page for months with the words "proven on paper, judge not checked yet".

**What DX-EX must deliver for this plan** (P l.660), per window, fit and held-out never pooled:
1. the scatter per order of the cost of resting 15 min, 1 h and 4 h and then crossing, for buys, sells and the average of both;
2. the scatter and the one-day correlation of the daily paired differences between those waits;
3. the fill curve by minute under both of its fill rules, and the cost of closing the unfilled rest;
4. the spread at the starting moments, and the share of stale or missing minutes;
5. items 1 to 3 by thirds of the size forecast.

Points 3 and 4 are in its registered text. Points 1, 2 and 5 are not. DX-EX has not run, so they can still be added as printed descriptions, if its owner session agrees. If not, the lab plans from its own 28-day reading of the scatter (section 7).

DX-EX has no arm with a 5-minute step or an inside quote, so it cannot give the scatter of the two tests. It gives the scale. If item 2 shows a day's scatter above 8 bp for `w60` against 4 h, the plan is re-read before it is hashed. DX-EX starts at full hours and the lab at five past; I do not think that matters, but it is not measured.

## 9. Item 2: where the size forecast enters

**How long an order waits: measured, no rule.** Each day is put in the calm, middle or wild third by the forecast `mag_1d_cal` made **before** that day (`magnitude.jsonl` is written once a day before the outcome). The cut points are fixed at registration from the forecast's own past values, never from outcomes. One reading is registered as descriptive: is the difference `w15` - `today` another one on wild days than on calm days? `w60` stands beside it.
- After 364 days each third has about 121 days. The error of that comparison is then 0.3 to 0.5 bp in SIM if days were independent; they are not, and it can be up to three times as large. A real dependence of 3 to 5 bp would be visible, a smaller one perhaps not.
- It is still not a rule. "Short wait on wild days" would choose a mechanism by the state of the market. PREREG-2 excludes that for the twins (P l.647-649), and choices of this kind failed before (R19, R41x, R55, R57 in `app/registry.py`; P l.649). It would need a registration of its own, on days after it.
- Its worth has the same ceiling as section 10: it moves the same 5.9 turnovers a year.
- No extra policy has to run for this. The rows are the same.

**How far from the touch an order lies: no.** A distance from the forecast range failed (V0.05 test 4) and so did resting 0.3% to 2% away (R35). The lab shows the fill share by distance and by third (section 4, the 8 numbers), as a description for the twin.

**The harvest's target and the collar** are not in the lab. The dynamic collar already runs as a shadow. A harvest target from the forecast is for the harvest design to decide or to leave out (BR).

## 10. What a win is worth to this owner

The core turns the account over about **5.9 times a year** (arithmetic: 11.00 bp a year / 1.87 bp a trade, B5 l.103 and l.58).

| cheaper by | points a year, core | of 1,000 USD |
|---|---|---|
| 2 bp a trade | 0.12 | 1.2 USD |
| 5 bp | 0.29 | 2.9 USD |
| 10 bp | 0.59 | 5.9 USD |
| (for scale) the taker fee, 25 bp | 1.5 | 15 USD |
| (for scale) one missed decision of a day, about 90 bp (B5 l.217-222) | about 0.4 | about 4 USD |

- **The harvest gets nothing from a win.** Its level and target orders do not go through this chase. It has about 0.28 fills a day at 20 lots (P l.689), about 100 a year. With half the account in it that is about 2.6 account turnovers a year, so each bp would be worth 0.026 points if some later work found one.
- **Against "at once", today's rule is worth about 1.0 to 1.4 points a year if the taker fee is 0.25%** (arithmetic: 1.87 + 25 against 2.71 to 10.04 bp, times 5.9). The gain is already taken. The lab can only improve the edge of it.
- My expectation, not a result: `inside_peg` and `r5` most likely end as "no difference that matters". The half-spread was 0.01 bp in the median minute and reached 4 bp in only about 1 minute in 10 (B5 l.262), so there is seldom room inside.
- What justifies building it: the fill judge with its check (the twin's proposals rest on it), a price list for the lost-money account (item 3), and an early sign when CEX.IO's market changes. The fill share within an hour, all distances together, fell from 0.86 to 0.70 between two windows of the same research (B5 l.123-143).

## 11. What may be proposed, and what never

**May:** one card in the existing list (`app/proposals.py`), "change the quoting rule to `inside_peg`" or "move the order every 5 minutes instead of 15". On it: the difference with its range, the three judges, both fees, the number of real orders behind the check, the two parts of the decision estimate, the points a year. The owner clicks, then 24 hours pass, then the existing switch changes. One click goes back. If both pass, one card with the better one; the pair together was not tested.

**Never:**
- change an order, a wait, a price, a size, a side, a collar or a switch by itself;
- propose a shorter wait or "at once" for the core, whatever the price list shows (B5.1 is final). If the taker fee is measured at 0%, the fee regime has changed, and the owner may order E5 anew under its own registration (P l.733);
- feed `exec_study` or `exec_apply`, or be fed by them;
- turn the difference by forecast size into a rule;
- add the drift part to the test;
- show a difference between looks, or use hours from before its own hash.

## 12. The build

**Order**
- *Step 0, on the PC, counts and dates only (BR):* first day of CEX.IO recordings; valid hours per day; holes; number of the bot's finished resting orders, at the touch and further away, filled and not; which core and which wait were in force at each decision.
- *Step 1:* the module with its tests. *Step 2:* the V0.13 plan is hashed. *Step 3:* the record starts on the next UTC day. All of it after V0.11 is delivered; V0.11's scope does not change.
- *If there is less than needed:* fewer than 18 valid hours on more than half of the last 28 days: the recorder is repaired first and the record does not start. Fewer than 30 own orders: the record starts, the check says "not checked yet", no proposal.

**Module** `app/execlab.py`: pure functions over closed files. It has no network import, gets no venue object, no key and no executor, and writes only its own files.

**Thread.** One daily job, `JOBS.thread('exec_lab', ...)`, beside `markouts` and `venue_agg` (`app/engine.py` l.5496). The name goes into `health.RESEARCH` (l.53-55), so the job waits while a money step runs or its plans are being applied. It calls `HLT.checkpoint` after each hour of replay. No compiled code that holds the interpreter: that would freeze the money step too.

**Which files.** Day D is processed when the file of day D+1 is closed, so about 24 hours late. The lab then never reads a file that is being written. At most 3 days of backlog per run, oldest first.

**The exchange:** no request and no API point. Everything comes from what the recorder already fetches.

**Disk.** 48 rows a day with about 60 numbers each: about 17 KB a day, 6 MB a year before compression (my estimate). The market rows go to `data/record_agg/execlab/YYYY-MM.csv.gz`, which is already in the backup and never deleted. **Anything that shows the bot's own orders** (the real decisions, the check of section 5, the mark "own order at the best price") goes to the account's folder beside `orders_life.jsonl` and never into the shareable folder.

**Restart.** Rows are written first, then the day is entered in a done list by a temporary file and a rename. A crash in between leaves a day written twice; the reader keeps one row per (record, day, hour, side) and complains if the two differ.

**Gaps.** The PC off, CEX.IO not answering (after an error the recorder waits 60 s, l.306), a frozen exchange stamp (no new row): all show as holes and make the hour invalid by section 7. The page shows lost hours and **the size forecast of the lost days beside that of the kept ones**. If the wild days are the ones that are missing, the owner sees it.

**One small addition to a log** (no order is touched): `orders_life.jsonl` gets the wait in force and the name of the core on each "sent" line.

**Switch:** `enforce.exec_lab` = off | shadow, default shadow. There is no value that acts.

**Page:** one section on the execution page, with: days counted and days still needed, next look, coverage, the check of the judge, the price list (after the first look), the two verdicts, the decision estimate in two lines, the table of real decisions with its count beside 303. Fees appear only where the owner's setting shows fees (`fee_display_min_move`).

**The Hebrew card** (the numbers are examples)

> **מעבדת הביצוע (צל)**
> בכל שעה הבוט רושם מה היו עולות שש דרכים לקנות ולמכור על הספר האמיתי של CEX.IO. שום פקודה לא נשלחת.
> **מצב:** 41 ימים מלאים מתוך 84 שצריך לפני הבדיקה הראשונה. 3 ימים לא נספרו כי המחשב היה כבוי.
> **בדיקת אמת:** המעבדה נבדקה מול 24 פקודות אמיתיות, ובאף אחת לא הייתה אופטימית מדי. צריך 30.
> **הבדיקה הבאה:** 4.4.2027. עד אז ההפרשים לא מוצגים, כדי שלא נחליט מוקדם מדי.
> **כמה זה שווה:** שיפור של 0.02% לעסקה הוא בערך 0.12% מהחשבון בשנה.
> **מה יקרה אם דרך אחרת תנצח:** תקבל הצעה. בלי אישור שלך שום דבר לא משתנה.

After a verdict the third block becomes one of: "הדרך של היום נשארת: אין הבדל שמשנה" / "נמצאה דרך זולה יותר ב-X%, ההצעה מחכה לך" / "הדרך השנייה יקרה יותר. נסגר".

## 13. Decisions taken

| # | decision | alternative | why |
|---|---|---|---|
| 1 | Only `inside_peg` and `r5` are tested; three others are a price list | test all five | B5.1 is final and TF-EXEC-W is seen. With a 25 bp taker fee their false alarms were 8% to 25% in SIM |
| 2 | Both sides at every moment | the core's side of the day | one trend would sit in the average; the drift comes in separately, named |
| 3 | hh:05, 24 times a day | hh:00 like DX-EX; every 15 minutes | the core decides at 00:05. More moments share the same 4 hours and add little |
| 4 | Longest wait 4 h | 12 h or 24 h | after a decision the price runs away by 66 and 90 bp (B5 l.217-222) |
| 5 | Strict judge first, a kinder and a harsher one beside it, all three must agree | one best judge | the judge moved B5.1 by 7.3 bp, more than any policy gap |
| 6 | The drift is added by a second replay | cost slope times drift | the short cut was wrong by a factor of 2.4 to 2.8 in SIM |
| 7 | The hourly part must pass alone; the drift part may only stop a proposal | let the sum decide | BR; the drift is seen data, n = 144 |
| 8 | The unit is the day, at least 18 valid hours | the hour | the 4-hour windows overlap |
| 9 | First look at 84 days, bar 5.0 | 28 or 56 days, bar 2 to 3 | many looks and correlated days; the higher bar costs little time here |
| 10 | "No difference that matters" (inside 2 bp) is read before "cheaper" | any proven difference is a win | 1 bp is 0.06 points a year. A rule "the average must be 2 bp" would miss a true 2 bp half of the time |
| 11 | That outcome is a verdict and closes the test | run until something wins | otherwise chance wins in the end |
| 12 | Taker 0.25% binds, 0% beside it, both must hold | 0% as in B5 | BR: the taker fee is not measured |
| 13 | One table of real orders with TWF and the twins, separate registrations | merge TWF into the lab | TWF is hashed, asks another question, and has a power of 0.20 |
| 14 | No proposal before 30 real orders are checked | propose with a warning | a kind judge would sell a paper gain as real |
| 15 | Forecast size: thirds, description only | a policy "wait by forecast" | seen failures of the same kind; not one of the six |
| 16 | No distance policy; 8 numbers per row instead | orders at 2 and 5 bp like DX-EX | DX-EX measures it; far resting failed (R35) |
| 17 | Differences stay hidden between looks | a live chart | the owner or the program would act on noise |
| 18 | Closed files, once a day, in the research queue | live, beside the executor | nothing here is urgent, and nothing may slow the money step |
| 19 | The minimum order as size | the real size of each trade | one number for all days; the account is small. Larger orders are not covered |
| 20 | `r5` as the second test | a lead-venue cancel, a split over hours, a spread filter | R47 already runs; splitting failed (D14.4 b); a filter by market state is excluded |

## 14. Acceptance tests for the build

**Equalities that must hold**
1. `today` against the bot's real `_chases` on a fake clock and the same quotes: the same sequence of prices, times and crossings, for buys and sells, in 200 random books.
2. `inside_peg` equals `_quote_alt` for the same bid, ask, tick, references and elapsed time.
3. `w15` and `w60` equal `today` to the last digit in every hour in which the order is filled before their wait ends.
4. A mirrored market (prices reflected around the mid) turns each buy cost into the sell cost.
5. With a flat book and no trades: every resting policy costs exactly half the spread plus the taker fee at the end of its wait; `now` costs the same at the start.
6. The drift replay with a drift of zero equals the plain replay. With the centre path on a noise-free price and an order that never fills, the extra cost is 27.25 bp at 4 hours.
7. Day average = the average over the rows that are kept; the page, the card and the proposal show the same number.
8. The lab's judge and `twins` give the same answer for the same order at 0.05%.
9. The kinder judge never fills later than the main judge, and the harsher one never earlier. The queue part alone equals `replayvenue` on the same order and rows.
10. A second run of the same day changes no byte of the result.
11. A synthetic record with a planted -2 bp and SIM's scatter ends as "cheaper" in at least 80% of the runs by 168 days; one with 0 ends as "cheaper" in at most 2.5%.

**Faults that must be caught**
12. A trade at exactly the order's price: the main judge must not fill.
13. A trade in the first 5 seconds, or before the order was moved to that price: no fill.
14. A price that touches after the end of the wait: no fill; the rest has crossed.
15. A book row used before its own time stamp (look-ahead): the test shifts one row and must fail.
16. The size forecast of day D made on day D, or after it: refused.
17. A hole of 6 minutes in the book: the hour is invalid for all six policies, not only for the resting ones.
18. A day with 17 valid hours is not counted; one with 18 is.
19. A frozen exchange stamp for 10 minutes: a hole, not a flat price.
20. The same trade second twice across two polls: the volume is counted once in the queue rule or the hour is marked; the main judge is unchanged.
21. The bot's own order alone at the best price: its size is not a queue, and the hour is left out of the main number.
22. The program is killed between the rows and the done list: after the restart one row per key.
23. The raw day was deleted before it was processed: counted as lost, no crash.
24. A changed `chase_minutes`, `chase_max_hours`, `chase_gtd_h` or `quote_policy`: the record closes, a new key starts, nothing is added up.
25. A real decision's row in the hourly average: refused.
26. A decision row without the core's name or the wait in force: refused.
27. A look before 84 valid days, or on a date outside the 28-day grid: refused. The page and the API give no difference before a look.
28. A win under two judges only, or at one taker fee only, or with 29 checked orders, or with the check failed: no proposal.
29. A proposal for `now`, `w15` or `w60`: impossible, even with a planted 20 bp.
30. A verdict while odd against even hours is at |t| of 5: held back.
31. With all sockets blocked the job runs to its end. Its import tree holds no executor and no key reader. It leaves the exchange's point counter unchanged.
32. A money step that starts in the middle of the job: the job stops at its next checkpoint, within 1 second, and the step's duration is unchanged.
33. A row with a sign of the bot's own orders in `data/record_agg`: the privacy test fails.
34. `venueagg` and the backup work unchanged with the new folder.
35. The switch at off: no file, no job, no card.
36. The live waiting time does not change by itself: `exec_apply` with a study result of t = -5 changes nothing. (See section 15, point 2.)

## 15. What is not known

1. **The taker fee.** Declared 0.25%, not measured. It moves the price list more than everything else here.
2. **Whether the bot's automatic change of the wait is gone.** BR says it is repaired: the study only proposes. The file as I read it (`app/engine.py` l.3685-3697, saved 22:07 UTC) still sets the wait, and `execlearn.events_from_v7` (l.43-49) still places decisions a day late. The repair may simply not be in the tree yet. The record may not start before test 36 passes.
3. **How many days the PC has recorded, how many holes, and how many real orders exist.** Step 0 counts them.
4. **The real scatter of the two tests.** SIM is synthetic, with fill thresholds that I chose to look like B5.3. DX-EX gives the scale, and the 28-day reading the truth.
5. **The queue at the touch.** The main judge avoids the question by being strict. Real orders at the touch are few, so it may stay unchecked for more than a year.
6. **What happens between two book rows.** With 15 s between them, a quote that was gone within seconds is not seen. Trades by the second cover the fills, not the crossing price.
7. **Holes in the trades.** More than 1,000 trades between two polls, or a restart, leave a hole that the files do not show. It hides fills from every resting policy alike.
8. **Whether decision hours trade like other hours.** 14 a year cannot show it soon.
9. **The drift.** 144 decisions, already looked at, with a lower limit of 2.42 bp and an upper one of 53.00. On days on which C9b-Mayer is in force it was never measured.
10. **Orders larger than the minimum.** Not measured. If the account grows a lot, the lab must be run again with that size.
11. **A note on the sealed year.** While I checked citations, lines of B5 that belong to the sealed year were printed on my screen. No number and no choice in this design comes from them.
12. **How the error budget of V0.13 is split over its items.** This design uses 5% for its own two tests. If the programme has one common budget, the bar has room: 5.0 could go up without much loss of time at 5 bp or more.
