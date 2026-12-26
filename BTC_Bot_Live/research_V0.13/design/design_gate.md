1. Today's gate does not test the harvest. It is a price line: under about 68,583 dollars it stops the harvest's buys, above it lets them through, whatever the harvest has done since.
2. The new gate looks at the harvest's own trades of the last 12 months, on paper, with the move of Bitcoin taken out. It runs as a fourth paper ladder. No real order changes.
3. It closes when those trades clearly lose money, and it opens again by itself when they no longer do. It can change at most once in 28 days.
4. It turns the question round. Today the harvest must prove that it earns. There the gate must see harm. Proof is out of reach: eight years of history gave +1.2 points a year, and that cannot be told apart from zero.
5. So it will be open most of the time, almost like "always buy". It is not a protection against a fall. In a made-up year in which Bitcoin lost 70%, the harvest lost 20% of its money with today's gate and 49% with the new one.
6. Luck will rarely fool it. In 1,200 made-up worlds without any skill, no false proposal came in four years. In 600 worlds where the trades earn exactly zero, 3 came.
7. It needs about 6 months before the gate may decide anything, and then 5 to 21 months more before the first comparison counts (up to 3 years in a long fall). If the price stays above the line, the comparison never starts.
8. The most likely end is no proposal. A true advantage of 2 points a year was found in 1% of the made-up worlds after four years, one of 10 points in 33% to 47%.
9. If a proposal comes, it opens a gate, so it adds risk: your click, 24 hours, a second check, and never more than a quarter of the harvest's money in the extra buys. It goes back to today's gate by itself when harm shows.
10. A harvest target taken from the size forecast is left out. It is a second try of something that already failed, and the rules forbid it.

---

# V0.13, item 4 (with HVG, and item 2 for the harvest's target): the updating harvest gate, in shadow

Design of 2026-12-24. It read no price store and no quotes and changed no code. Paths are relative to `/home/user/0.01/BTC_Bot_Live` unless they are absolute. Line numbers are as of 2026-12-24, about 23:50 UTC. Another job is writing the tree, so they can move.

Short names for sources

| short | file |
|---|---|
| P | `research_V0.12/PREREG.md` |
| R12 | `research_V0.12/RESULTS.md` |
| HV | `research_V0.12/out/HV/` (`HV_RESULTS.txt`, `HV_estimates.csv`, `HV_years.csv`, `HV_lots.csv`) |
| L2 | `research_V0.12/out/L2_report.md`, `research_V0.12/out/power.csv` |
| PS | `research_V0.12/design/power_sketch_out.md` |
| INV | `/tmp/claude-0/s/396923183262/scratchpad/v13/inventory.md` |
| BR | `/tmp/claude-0/s/396923183262/scratchpad/v13/BRIEF_IDEAS.md`, with the owner session's binding answers of 22:55 UTC |
| SIM | `/tmp/claude-0/s/396923183262/scratchpad/v13/gate_sim/`: **synthetic series only**, about 8 minutes of one thread in all. Worlds in `worlds.txt`, results in `t2.txt` to `t5.txt` |
| arithmetic | calculated here from the numbers named beside it |

"Points a year" always means percent of the harvest's own money per year. The harvest is only a part of the account.

## 1. What today's gate really is

`registry.r3_remark` (l.274-286) takes 246 closed lots and 20 open lots of a stored record. It marks the 20 open lots at today's price and calculates t. Buying is allowed when t is at least 2.4. The record never changes. So only the price moves the answer. I solved the formula for the price, on the committed file `research_8.1/r3.json` (arithmetic):

| price in dollars | t | what the gate does |
|---|---|---|
| above 88,918 | no answer: a stored lot is more than 2% up ("rerun") | open, because "no answer" counts as open (`hvgate.size_for`) |
| 68,583 to 88,918 | 2.4 or more | open |
| under 68,583 | under 2.4 | closed |
| 65,059 | 1.84 (the caveat in `registry.py` says 1.85) | closed |
| 50,000 | 0.19 | closed |
| 30,000 | -1.05 | closed |
| 3,434 | -1.96 | the price at which "soft" would stop |

Three things follow.

- The gate cannot learn. A harvest that broke yesterday passes at 70,000. A harvest that has worked for a year fails at 68,000.
- The "soft" ladder is in practice "a quarter lot under 68,583". Its second limit (t under -1.96) is at 3,434 dollars.
- The gate still does something: it stops buying in deep falls. That is a choice about how much Bitcoin to hold, not a test. Section 6 shows what it is worth in a fall. The new gate gives this up, and the owner must know it.

A second fact about real money. When the test has failed for 24 hours, `livebot._hv_release` (l.8718, `hv_release_h`) moves the harvest's free cash into the core. The paper ladder "gated" keeps its cash and waits. So the paper ladders compare gates, not accounts. Section 10 says what that means for a proposal.

## 2. What was tested before, and what may not be asked again (P 2.9 l.317, section 10 l.645-650)

| earlier test | how it ended | what this design does with it |
|---|---|---|
| R18x, R18e: a gate from a direction forecast (`registry.py` l.89, l.108) | blocked more good buys than bad ones | no direction and no forecast in this gate |
| B3.4: stop after losses, cooldown, stop by fall (INV 4a) | cut the tail, cost money; final | **the nearest forbidden thing.** A gate that shuts because the open lots fell would be B3.4 again. So the statistic leaves out the move of the held lots (section 3.2). Test F3 proves it |
| B4.2-b: the pause limits (INV 4a) | did not meet the criterion to keep them | same |
| R19, R57, R55, R41x: steps or rules by the state of the market, re-fitted rules | failed | the gate never touches k, m, lot size or the target |
| HV2: 'buy' and 'soft' against 'gated' on history (R12 l.57) | no answer: the rebuilt gate was closed on 0 of 2,899 days from 2018, and on 1,081 of 1,461 days in 2014-2017 | this item is a `retest_of` HV2, `seen` = true, with new data (forward only) and a new statistic. **No replay on history is asked for** |

**The harvest's target from the size forecast (item 2).** It is a re-test of something that failed, so it is left out. The target is already a size rule: 2 times the 30-day volatility (MV0). Another measure of the same size is a change of the lookback, which P 2.9 forbids, and steps by other volatility measures failed in R19 and R57. The size forecast plays no part in this design at all.

## 3. The record under the new gate

### 3.1 Which record: a paper ladder of its own that always buys

- Name `ref`. The harvest's rule without any test gate, run by the same code (`hvgate.step`), on the same live steps, with the same k, m, widen and entry condition as the plan of the day.
- It always buys, so the gate cannot feed on its own silence. P l.535 forbids a gated ladder as its own record for that reason.
- 20 lots at every price, budget 10,000 paper dollars. R3's own test had 20 lots. With 4 lots the same test gave t 1.67 instead of 3.83 (INV 4a, R3b), so a small ladder is a weak record. The number 10,000 is my choice. It only has to be so large that the exchange's minimum never cuts the number of lots.
- **Why not the 'buy' ladder that exists?** It has the small shadow budget, its number of lots changes with the price, its history starts as a copy of 'gated', and it stops when the owner turns a switch. The trio also stays as it is (BR).
- **No start from history.** The record begins on the first UTC day after the hash of the V0.13 plan. The sealed year stays closed, and bars are not live steps (INV 4d trap 8).

### 3.2 Which number: the day's result with Bitcoin taken out

For each day d, at one instant, with the ladder's value V, its coins B and the price p:

x_d = (V_d − V_{d−1} − B_{d−1} × (p_d − p_{d−1})) / V_{d−1}

This is HV1's daily match: the sleeve against "the same Bitcoin share as yesterday" (P section 7). It has an exact second form, and the build must check it (test E1):

x_d × V_{d−1} = the sum over the day's fills of (value of the coins at the day's row − dollars paid), and for sales (dollars received − value of the coins at the day's row).

In plain words: **what the harvest's buys and sells of that day were worth at the end of the day, after fees.** A day without a fill gives exactly zero. A fall of the lots it already holds gives exactly zero.

Why this number

- **Closed lots prove nothing.** The ladder sells only at a profit: 761 of 761 closed lots won (R12 l.57). On the tightest day of 2018 the 20 open lots stood at −59%, and the average over all lots was still +3.2%. A gate on lots almost never closes, or stays shut for years: HV2's lot gate was closed on 74% of 2014-2017 and on 0% of the 2,899 days after.
- **The raw value of the ladder is mostly Bitcoin.** In SIM the raw gap between two ladders without any skill ran from −83 to +73 points (90% range, up to four and a half years, `t3.txt`).
- It is the number for which the programme has a measured history: HV1 +1.18 points a year, standard error 1.62 (R12 l.34, `HV_estimates.csv` l.2).

What this number does not see: a slow loss over many days in lots that are held. That is a loss of holding Bitcoin. The owner's budget and the loss limit are there for that, not this gate.

No correction for the "zero-skill mean". A ladder without skill shows −0.54 to −0.40 points a year with fees at zero (L2, table of zero-skill means). I leave that in. The gate asks about money after costs, and a ladder that loses its costs does lose money.

### 3.3 Fees

Maker: the account's measured fee. Taker: 0.25% until the account has measured its own (BR). The same x is shown at 0% beside it, but the gate never uses it. `hvgate.fills` takes the maker fee when the taker fee is missing (that happens when the switch `fee_measured` is off); `ref` must not do that (test F9). The fourth ladder uses the trio's fee model, so that it differs from 'gated' by the gate alone. Taker fills were 36 of 529 buys in eight years (HV_lots.csv), so this matters little.

### 3.4 The window: 13 blocks of 28 days (364 days)

| | why |
|---|---|
| blocks of 28 days | the programme's grid (`loop.RULES_L4`, first date 2027-01-10). Most days are zero, a block sums about 6 days with a trade, and sums over blocks need no assumption about neighbouring days |
| 13 blocks | about 78 days with a trade a year (618 in 2,899 days, HV), so the window holds more than twice the 30 that HV-a asks for (P l.831). The harvest's numbers k and m are chosen again once a year, so older trades can belong to other settings. And no closure can outlive its evidence by more than a year |
| not 26 or 65 | SIM, harm of 5 points a year, seen within 24 months: 44% to 73% with 13 blocks, 38% to 65% with 26, 11% to 37% with 65. After the harm ends the gate opens after 11 to 12 months (median) with 13 blocks, 19 to 23 with 26, and not within the 24 months simulated with 65 (`t2.txt`) |
| at least 6 blocks | half a year. With fewer, the scatter of the blocks is itself unknown |
| a block counts with at least 20 daily rows | a computer that is off makes no trades. Without this rule a switched-off month would look like a calm one |

### 3.5 The thresholds

Read only on a date of the 28-day grid, on the valid blocks of the window. Mean m and standard error s of the block sums, both in points a year. q is the 95% point of the t distribution with (blocks − 1) degrees of freedom: 2.015 for 6 blocks, 1.782 for 13.

| state | when | what the fourth ladder does |
|---|---|---|
| **not ready** | fewer than 6 valid blocks, or fewer than 30 days that matter in the window, or the last row is older than 36 hours | exactly what today's gate says (the stricter one) |
| **open** | ready, and not shut | buys the full lot |
| **shut** | ready, and m + q·s < −1 | no buys; open lots keep their sales |
| from shut back | only when m ≥ −1. Then "open" if ready, else "not ready" | |

A day "matters" when |x| is at least 2e-5 of the ladder (HV-a, P l.831).

Why −1: it is the programme's own harm bound (P l.352: stop when the one-sided 95% upper bound is under −1 point a year). One number for both directions: **it shuts when even the friendly end of the range is under −1. It opens when the middle is no longer under −1.** The distance between the two is q·s, so the noise itself sets how far apart they are.

## 4. The main decision: who must prove what

Today: no proof that it earns, no buying. New: no sign of harm, buying goes on. This is the loosening, and it is a choice. Statistics cannot make it.

Why the old burden cannot be kept in an updating gate

- The real scatter of x is about 4.6 points a year (1.621 × √7.94, arithmetic on `HV_estimates.csv` l.2).
- HV1's estimate is +1.18. To prove that with 80% power at 2.5% would take about 119 years. A true +5 would take 6.6 years, +10 about 1.6 (arithmetic: (2.80 × 4.57 / effect)²).
- The eight years give t = 0.73. A gate that asks for t 2.4 on x would have been shut nearly always. That is the same as ending the harvest, without saying so.

Why the new burden is weak too

- In SIM the half-width of the range is 4.2 to 7.7 points (medians, `t5.txt`). So the gate shuts only when the last year looks like −5 to −9 or worse.
- One point a year is about 15 bp on every fill (6.6 sleeves traded a year, arithmetic on HV_lots.csv). A harm of 10 points a year means 1.5% lost on every fill. **The gate sees a broken harvest. It does not see a slightly bad one.**

I still recommend it as a shadow. It watches the right thing, it cannot be fooled by the price level, and it tells the owner in numbers how little can be known.

## 5. How the gate behaves (SIM)

Three synthetic worlds with 300 paths of seven years each. "like" has the scatter of the real harvest (4.7 against 4.6), "calm" and "rise" are quieter. Ranges run over the three worlds; the third table uses "like" and "rise".

**When the trades are not harmful**

| truth, after costs | shuts, per year in the ready state | share of that time shut |
|---|---|---|
| 0 | 0.02 to 0.03 (once in 32 to 48 years) | 2% to 3% |
| −0.54 (no skill, normal costs) | 0.03 to 0.05 | 3% to 6% |

**When harm starts after two healthy years**

| truth, points a year | the same per fill | shut within 12 months | within 24 months |
|---|---|---|---|
| −5 | 0.76% | 28% to 51% | 44% to 73% |
| −10 | 1.5% | 48% to 76% | 55% to 86% |
| −20 | 3% | 50% to 82% | 57% to 89% |
| −40 | 6% | 51% to 83% | 57% to 89% |

It never reaches 100%: in some worlds the ladder is full and does not trade, so there is nothing to read. Then the state is "not ready" and today's gate applies.

**Can it open again on luck alone?** Yes. If the harm goes on, this is how often:

| truth that goes on | share of the ready time in which it is shut | closures that ended by the numbers although the harm went on |
|---|---|---|
| −2 | 12% to 23% | 61% to 70% |
| −5 | 62% to 81% | 30% to 41% |
| −10 | 91% to 97% | 1% to 14% |
| −20 | 98% to 99% | none seen |

A wrong opening lasts at least 28 days. At −5 points a year that costs about 0.4 points of the harvest (arithmetic).

**Flapping.** Three things stop it: one reading in 28 days, two different thresholds, and a window in which one block is only 1 of 13. In SIM the state changed 0.5 to 0.9 times a year, and at most 6 times in any 364 days (`t2.txt`, `t5.txt`). By construction 13 is the limit. Today's gate has no such brake: its ledger needs a half-hour hold (`HOLD_S`) because it flips near 2.4.

**A stricter bar?** L2's size-corrected value for a claim of harm is 2.877 (L2, table of critical values). It makes false closures nearly impossible (at most 0.004 a year) but finds a harm of 10 points within 12 months in 21% to 52% instead of 48% to 76%. A false closure costs little here, a missed harm more. So I use q.

## 6. A long fall

What happens, step by step

1. `ref` keeps buying one level at a time until all 20 lots are open. From an empty ladder with a daily volatility of 3% that takes a fall of about 46% (0.97 to the power of 20, arithmetic). A ladder that already holds lots is full much earlier: in SIM after about a month, at −13% to −18%.
2. A full ladder does not trade, so x is zero. The record goes to sleep. **A gate that asks about trades has nothing to say about a fall.** In SIM the sum of x over the fall was −0.1 to 0.0 points, while the ladder lost half its value.
3. Old blocks leave the window. When fewer than 30 days that matter are left, the state is "not ready", and today's gate decides. Under the line that means closed. So after a long sleep the fourth ladder does not buy again before the record has woken up. That takes about half a year of trades.

What it costs (SIM, `t4.txt`, medians of 50 paths; the harvest's own money)

| fall of Bitcoin in one year | always buy | today's gate | the new gate |
|---|---|---|---|
| −70% ("calm") | −53% | −20% | −49% |
| −82% ("calm") | −68% | −30% | −63% |
| −79% ("like") | −57% | −15% | −53% |

So today's price line, which is no test, does protect the harvest in a deep fall: in this table the new gate loses 29 to 38 points more. In the history the harvest's largest fall was −47.1% in R3's own record (`app/harvest.py` docstring).

**This gate must not be repaired into a crash stop.** That is B3.4, which failed and is final. What limits the loss is: the harvest's budget, the loss limit (`max_loss_pct`, 50 by default, `livebot.HV_DEF`) and the quarter rule of section 10.

## 7. The fourth ladder, and the comparison of all four

### 7.1 The ladders

| ladder | its gate | since | role |
|---|---|---|---|
| `gated` | today's price line | V0.11 | the base of every comparison |
| `soft` | a quarter lot under the line | V0.11 | HVG-soft, description only |
| `buy` | none | V0.11 | HVG-buy, description only |
| `updating` | section 3.5 | the day the gate is ready for the first time | U1, the only new test |

`updating` starts as a copy of `gated`, like every later ladder does today (`trio_sync`). While the gate is "not ready" it follows today's gate, so before that day the two would be the same ladder. `ref` is not a competitor. It is only the record.

### 7.2 One table, one instant, one price

**A gap in V0.11 that must be closed first.** HVG's number needs each ladder's Bitcoin share. The loop ledger keeps only one dollar value a day for each of the three, without the share and without the price (`engine.hv_gate_vals`, l.7474-7487). So HVG cannot be calculated from it. The new build writes one row a day for all five ladders:

`{d, t, mid, line: [steps, steps closed], state, F: [maker, taker, through], L: {name: [V, B, buys, sells, taker dollars, fx]}}`

`fx` is the sum over the day's fills from section 3.2. The row is written in the first step of a new UTC day, after all ladders made that step with the same quote.

### 7.3 With exposure taken out

For a ladder a against `gated` g (HV2's number, P l.560):

m_d = (r_a − r_g)_d − (e_a − e_g)_{d−1} × r_BTC,d = x_a,d − x_g,d

The raw gap is always shown split into two lines that add up: **"from holding more Bitcoin"** and **"from the trades"**. Only the second is judged.

| comparison | status |
|---|---|
| G1: buy, soft against gated, raw | unchanged: rule, dates, alpha 0.025 each, first look 2027-01-10 (BR). Printed beside, never combined. Its card keeps the note that it is not vault-grade (false pass 0.148, P l.356) |
| HVG-buy, HVG-soft: the same with m | as registered (P l.677-682): description, no alpha, no slot. Their first day is the UTC day after their hash, and not before the row of 7.2 exists |
| **U1: updating against gated, with m** | the only new test, below |
| updating against buy | description: what the closures of the new gate cost or saved |

### 7.4 The rule U1

| | |
|---|---|
| test | `seqtest.judge` (valid at every look), r = 0.1, on the daily m, against 0. HV2 centred m on its zero-skill mean; for 'buy' that is −0.15 to −0.01 points a year (L2), so 0 is the harder side for "ahead" |
| alpha | 0.025, one comparison, its own budget. "Ahead" and "behind" are each read at 0.025, as G1 does |
| when | only on a grid date, with at least 28 days and at least 30 days on which m matters |
| days that count | strictly after the UTC day on which the later of the two ladders started |
| **ahead** | m > 0, e ≥ 40, and the gate is ready and open on that date → a proposal (section 10) |
| **behind** | the reversed test passes → the shadow ends: "today's gate is better" |
| end | 26 grid dates (24 months) after the first allowed reading: "not decided". The table stays, the test is over. A new one needs a new plan |
| if `gated` is started again | U1 starts again. The old days are kept and not used |

Why 0.025 and not 0.05: U1 and G1's 'buy' ask the owner nearly the same thing, "drop the price line". The same luck can move both. With 0.025 all three rules together have at most 7.5% (sum of three, if each keeps its level). In SIM 0.05 would have given 1.8% false proposals instead of 0.5% at zero, and only 0 to 9 points more power.

It counts as one more trial in F-SLEEVE, `retest_of` HV2, `seen` = true. In the bot it has a family of its own, `harvest_gate_u`, so G1's haircut (`trials.count('harvest_gate')`) does not change by a single digit. The card shows both counts.

## 8. Can luck become a proposal? The whole chain

SIM ran everything together: the record, the gate, the fork, the daily table, the grid, U1. Time counts from the day the gate is ready.

| world | paths | U1 "ahead" within 12 months | 24 months | 48 months |
|---|---|---|---|---|
| no skill, normal costs; four worlds; the line at 0.8, 1.0 and 1.25 times the first price (`t3.txt`) | 1,200 | 0 | 0 | 0 |
| the trades earn exactly 0 after costs (`t4.txt`) | 600 | 0 | 0.2% | 0.5% (3 paths) |

That is about 0.13% a year, and with 3 cases in 600 the upper 95% limit is about 0.4% a year (arithmetic).

G1's own false alarms are not in this table. They are known to be higher in a world that rises like V7's (0.148).

## 9. How long, and how likely

**Time**

| step | how long | from |
|---|---|---|
| the gate may decide for the first time | the first grid date with 6 blocks and 30 days with a trade: about 6 months | 30 days at 78 a year = 141 days, 6 blocks = 168 days (arithmetic); SIM median 6 months |
| U1 may be read for the first time | another 5 to 21 months | 30 days on which the two ladders differ. All the time under the line: 5 months at 78 a year. In SIM, with the line closed part of the time: 17 to 32 such days a year. In a falling world 10 to 18, because full ladders do not trade; then it takes up to 3 years |
| in all | **11 to 27 months after the start** | sum |
| if the price stays above the line | **never.** The two ladders are then the same | section 1 |

One long closure is one price period, however many days it has. The card always shows the number of separate closures beside the number of days.

**Power** (SIM, `t4.txt`, 70 paths in each cell, so ±6 points; worlds "like" / "rise"; months after the gate is ready)

| true advantage of the trades, after costs | 12 months | 24 months | 48 months |
|---|---|---|---|
| 2 points a year | 1% / 1% | 1% / 1% | 1% / 1% |
| 5 | 9% / 14% | 17% / 19% | 20% / 20% |
| 10 | 23% / 31% | 29% / 40% | 33% / 47% |
| 20 | 40% / 50% | 49% / 57% | 53% / 61% |

HV1's best estimate is +1.2. **So a proposal is unlikely even if the harvest is as good as history says.** This item is worth building for two other reasons: the owner sees what each gate does, split into Bitcoin and trades; and a harvest that breaks is seen.

**What the owner reads before any verdict**

1. "X of 30 days with a trade" and "Y of 6 months": how far the gate is from being ready.
2. How many days each gate was closed, and in how many separate closures.
3. How many buys each gate skipped.
4. The Bitcoin share of each ladder, average and now.
5. The return and the largest fall of each ladder.
6. On grid dates only: the raw gap in its two parts, with the range. Between dates the last reading stays, with its date. Nobody should act on a number that moves every day.
7. The price at which today's gate opens and closes, calculated from the formula and not typed in.

## 10. If a proposal comes

**What it says.** "On paper, buying under the price line did not harm the harvest's trades, it helped. Proposal: replace the price line by the gate that watches the trades."

**What it is.** A row of kind "for information" in `proposals.py`. V0.13 has no value "on". For real money a later version must be built and tested, then comes the owner's click, then 24 hours, then everything is checked again: the gate ready and open, the last row fresh, U1 not turned to "behind". This is the bot's own path, like G1's (P l.678). The programme does not open a gate before its last stage (P 2.12), and the card says: not vault-grade.

**What it would change in real money**

- Under the line the harvest may buy again. It holds more Bitcoin in a fall.
- **Quarter rule:** the dollars in open lots that today's gate would have stopped may never be more than 25% of the harvest's money. 25% is the size the bot already uses for a softened gate (`hvgate.SOFT_SIZE`). The rule is on the sum and not on the lot, because at a small budget a quarter lot is under the exchange's minimum (`hvgate` docstring). The ladder never sells at a loss, so the extra loss can never be more than 25% of the harvest's money, even at a price of zero. At a price that halves it is at most 12.5%.
- The expected gain at HV1's estimate is about 0.3 points a year on the harvest's money (1.18 × 0.25, arithmetic), and HV1's range includes a loss (−15.9 to +5.8 with the size correction, −1.8 to +4.2 without, R12 l.34). **The larger effect is the additional Bitcoin, up or down.** The card must say this in its first lines.
- The budget is not raised. If the harvest's cash was already moved to the core (section 1), nothing comes back without a click of its own.

**What stops it again.** Each of these goes back to today's gate at once, without a click, because it lowers risk:

| what | when it is read |
|---|---|
| the gate itself shuts: then no buys at all | grid date |
| harm bound of the change: one-sided 95% upper bound of m, on blocks since the click, under −1 point a year (P l.352), from the 6th block | grid date |
| the harm e-process (`monitors.HarmE`) on −m reaches 20, after at least 28 days that matter | every day |
| the record is broken, older than 36 hours, or not ready | every step |
| the owner turns it off | at once |

Open lots are not sold. They wait for their target, as always. After such a stop today's 24-hour rule would move the free cash into the core, and that raises the risk there. So the "on" version must keep that cash aside (`enforce.hv_move_cash` = on). Otherwise a protection of the harvest buys Bitcoin in the core.

Honest limit: the harm bound is slow. In SIM the reversed test never fired within 48 months, also in worlds that lose 1 to 2 points a year. **What really protects is the quarter rule.**

**If the owner opens the line earlier through G1's proposal,** there is no gate at all. Then this gate would be stricter than what is in force, and turning it on would lower risk.

## 11. The build

**Order.** After V0.11 is delivered, never inside it (BR).

- *Step 0, on the PC, counts and dates only:* start of the three ladders, days with a value, closed days and closures so far, restarts, is a switch off, taker fee measured or not. No amounts.
- *Step 1:* code and tests. *Step 2:* the plan is hashed, and the rule's own hash (`U_RULE`) is written into the state. *Step 3:* rows from the next UTC day.
- *If there is less than needed:* the trio is off or was restarted: `ref` and the gate still start, U1 waits. The PC runs fewer than 20 of 28 days: the block does not count and the page says so. Nothing is filled in from candles.

**`app/hvgate.py`** (pure functions, no network, no key)

| new | what |
|---|---|
| `U_RULE` | every number of sections 3.5 and 7.4 in one dict, with version and hash. A change makes a new version and a new record |
| `u_fills(F, fee_model)` | the fill model of `ref`, with the taker at 0.25% until measured |
| `u_step(U, …)` | one step of `ref` and, once it exists, of `updating`, through the same `step()` |
| `u_row(U, T, t, q, F)` | the daily row of all five ladders. It only reads the trio |
| `u_x(rows, name)`, `u_m(rows, a, b)` | section 3.2 and 7.3 |
| `grid(day)` | the dates of `loop.RULES_L4` |
| `u_gate(rows, day, before)` | the state of 3.5, from the rows alone |
| `u_judge(rows, day)`, `u_harm(rows, day)`, `u_view(…)` | U1, the harm bound, the page |
| `line_price(row)` | the price at which today's gate changes |

State: `h['gate']['u']` = `{ref, updating, state, since, hash}`. Not in the trio: `repair()` throws unknown names out of it, and `VARIANTS`, `trio_sync`, `trio_step`, `judge_day` and `RULE` do not change by one letter. An older version of the bot ignores the key, so going back is safe. Only open lots stay in the state. Closed lots and rows go to files in the account's folder (`hv_gate_u/rows.jsonl`, `lots.jsonl`).

**`app/livebot.py`.** One switch, `live.safety.hv_updating_gate`: `off` or `shadow`, default `shadow`. No value `on`. One call at the end of the harvest's step, **after** the real ladder has finished, inside `try`. V0.11's trio runs before the real ladder (l.7478); the new part does not add to that. Main account only, like G1.

**`app/loop.py`.** Two families, `hv_u_ref` and `hv_u_updating`, in `FAM` and `FAM_OPT`, route None, passed False. They are display values. U1's state lives in `loop.st['hv_gate_u']`. `RULES_L4` and `eval_due` do not change.

**`app/engine.py`.** After `hv_gate_daily`: read the rows, on a grid date judge once, count the trial, write the card. `hv_gate_vals` gets the two display values.

**`app/policy.py`** the allowed values of the switch. **`app/proposals.py`** one row of kind info with the note.

**Load** (my estimates, to be measured on the PC before the switch goes to shadow)

| | |
|---|---|
| exchange | no request, no API point. It uses the quote the step already has |
| time | two more ladders through the code that now runs three. Limit 1 millisecond at the 99th percentile over 1,000 steps. Over it: off for the day, and a line on the health page |
| disk | about 350 bytes a day, so about 0.13 MB a year, and about 0.03 MB for closed lots |
| state file | at most 40 open lots, about 8 KB |
| orders | none. The functions get no venue and no executor |

**The page.** One block in the harvest panel that exists (`live.html`, `hv_gate_c`), under the three ladders: the state in one sentence; "ready" as X of 30 and Y of 6; the table of the four ladders (Bitcoin share, days closed, buys skipped, return, of which Bitcoin, of which trades, largest fall); U1's last reading with its date and the next one; one line on what this gate cannot do. No chart in the first version.

**The Hebrew card** (built with `goalcards._card`; the numbers are examples)

> **השער המתעדכן של הקציר (ניסוי על הנייר)**
> השער של היום בודק רק את המחיר: מתחת ל-68,583$ הקציר לא קונה, גם אם הוא עובד טוב. כאן נבדק שער אחר, שמסתכל על הקניות והמכירות של הקציר בשנה האחרונה, בלי ההשפעה של מחיר הביטקוין. כסף אמיתי לא זז.
> **מצב:** עוד לא מוכן. 17 ימי מסחר מתוך 30, ו-3 חודשים מתוך 6. עד אז הוא מתנהג כמו השער של היום.
> **מתי ייסגר:** כשהמסחר של השנה האחרונה מפסיד בבירור יותר מ-1% בשנה. **מתי ייפתח:** לבד, כשזה כבר לא כך. לכל היותר שינוי אחד ב-28 ימים.
> **מה הוא לא עושה:** הוא לא מגן מפני ירידה של הביטקוין. בירידה עמוקה הוא יחזיק יותר ביטקוין מהשער של היום, ויפסיד יותר.
> **הבדיקה הבאה:** 4.4.2027.
> **מה יקרה אם הוא יהיה טוב יותר:** תקבל הצעה. בלי אישור שלך שום דבר לא משתנה.

When it is ready, the second block becomes one of: "פתוח: אין סימן שהמסחר מפסיד. השנה האחרונה: 1.1% (הטווח: בין ‎-4% ל-6%)" / "סגור מ-4.4.2027: המסחר של השנה האחרונה הפסיד בבירור". After U1's first reading one line is added: "מול השער של היום: פער של 3.2%. מתוכו 2.9% כי הוא מחזיק יותר ביטקוין, ו-0.3% מהמסחר עצמו. רק החלק השני נבדק, והוא עוד לא הוכרע."

**A proposal, as it would read**

> **הצעה: להחליף את שער המחיר של הקציר.** על הנייר, במשך 19 חודשים, הקניות שהשער של היום עצר לא הזיקו לקציר, אלא עזרו.
> **מה ישתנה:** הקציר יוכל לקנות גם מתחת ל-68,583$, עד רבע מהכסף שלו. **זה מגדיל סיכון:** בירידה תחזיק יותר ביטקוין. לכל היותר תפסיד בגלל השינוי רבע מכספי הקציר.
> **כמה זה שווה:** בערך 0.3% בשנה על כספי הקציר, ולא בטוח.
> **מה יעצור את זה:** השער עצמו, גבול נזק שנקבע מראש, או לחיצה שלך.
> זו לא ראיה ברמה הגבוהה ביותר. אחרי אישור יש 24 שעות שבהן אפשר לבטל, והכול נבדק שוב.

## 12. Decisions taken

| # | decision | alternative | why |
|---|---|---|---|
| 1 | The gate must see harm | the harvest must prove it earns | proof of +1.2 needs about 119 years; the gate would be shut always. **This is the loosening. The owner should confirm it** |
| 2 | An own ladder `ref` that always buys, 20 lots, 10,000 paper dollars | the existing 'buy' ladder | small and changing number of lots, starts as a copy, may be switched off, and the trio stays untouched |
| 3 | The day's result with Bitcoin taken out | t over lots, open lots marked | closed lots always win. On history such a gate closed on 0% or on 74% of the days |
| 4 | the same | the ladder's value after a fall | that is B3.4, failed and final |
| 5 | Costs stay in, no centring | subtract the zero-skill mean | the question is money after costs |
| 6 | 13 blocks | 26 or 65 blocks, or all data | finds harm sooner, opens within a year; the harvest's settings are chosen yearly |
| 7 | −1 for closing and for opening | 0 for opening | one number, from the programme. In SIM the two differ little (`t2.txt`, "RE +0") |
| 8 | Normal 95% bar | size-corrected 2.877 | finds harm of 10 points much more often; a false closure is rare and cheap |
| 9 | "Not ready" means today's gate | "not ready" means open | without a fresh record nothing is loosened |
| 10 | A shut gate stays shut when the record gets thin | a thin record ends the closure | my first version did that. Harm would then end by itself when trades become rare |
| 11 | The fourth ladder starts when the gate is ready | at once | before that it would be a copy of 'gated' and only fill the table |
| 12 | U1 has 0.025 | 0.05 | it asks almost the same as G1's 'buy' |
| 13 | At least 30 days on which the two differ | 28 days of any kind | L2 found factors of 1,106 when two ladders hardly differ (table of critical values) |
| 14 | HVG gets its data from the new daily row | rebuild from lot lists | the loop ledger has no Bitcoin share. HVG has no deadline |
| 15 | No replay on history | count skipped buys 2018-2025 | HV2's power on the binding side was 0.000. It would be a counted trial without an answer |
| 16 | An own trial family in the bot | add to `harvest_gate` | otherwise G1's printed haircut changes |
| 17 | Quarter rule on the sum of the extra lots | quarter lots; a stop on losses | quarter lots are under the minimum order; a stop on losses is B3.4 |
| 18 | The test ends after 24 months | run on without end | an open test is a promise that nobody keeps |
| 19 | The gap is shown on grid dates only | every day | it moves with Bitcoin and invites action |
| 20 | No target from the size forecast | test it in the ladder | P 2.9 |

## 13. Acceptance tests

**Equalities that must hold**

- E1. For every ladder and day: x × V of the day before = `fx`, the sum over that day's fills (1e-9 relative), on 1,000 random paths with buys, sales, taker buys, days without a trade and days with the bot off.
- E2. A ladder without a fill: x is 0 (to 1e-12), at any move of the price.
- E3. Raw gap = Bitcoin part + trade part, every day and in the sum on the page.
- E4. `ref` = 'buy' started fresh with the same budget, 20 lots and the same fees: the same fills, to the last digit.
- E5. While the state is "not ready", `updating` after its start and `gated` give the same fills, and m is 0.
- E6. With today's gate always open and the new gate open, all four ladders are equal and U1 says "no days that differ".
- E7. With the switch at `shadow`, G1's output, the trio's state, `trials.count('harvest_gate')` and every real order are byte for byte those of `off`, on a recorded day of quotes.
- E8. `grid(day)` = `Loop.eval_due(day)` for 1,000 days in a row.
- E9. The state calculated again from the rows file = the state that was kept, after 10 random restarts.
- E10. `line_price` gives 68,583 and 88,918 on the committed `r3.json`, and `r3_remark` changes its answer within one dollar of them.
- E11. The simulation with the built functions gives the numbers of section 5 and 8 within their sampling error.

**Faults that must be caught**

- F1. A planted loss of 1.5% on each fill, after two healthy years: the gate shuts within 12 months in at least 45% of 200 paths of world "like" (SIM: 52%).
- F2. No loss: it is shut in at most 5% of the ready time (SIM: 2.3%).
- F3. A fall of 80% in 60 days without a new fill: the state does not change to shut. (Else it is B3.4.)
- F4. Closed lots with +5% each and trades that lose: the gate shuts. (Else it counts wins again.)
- F5. A gate that reads the lots of `updating` or `gated` instead of `ref`: the test fails.
- F6. A state change on a day that is not a grid date, or two within 28 days: impossible.
- F7. Shut, then only 10 days with a trade in the window and the mean still under −1: stays shut. The mean back over −1: opens, or "not ready" when the record is thin.
- F8. 19 rows in a block: it does not count. 5 valid blocks, or 29 days that matter: "not ready".
- F9. A fee model without a taker fee: 0.25% is used, not the maker fee.
- F10. The last row is 37 hours old: "not ready", and a line on the page.
- F11. A row with another price or another instant for one ladder: refused.
- F12. A row for a day that already has one, after a crash: one row stays.
- F13. A planted path in which `updating` only holds more Bitcoin in a rise: raw gap large, U1 undecided, no proposal.
- F14. A proposal outside a grid date, before 30 days that differ, or while the gate is not open: impossible.
- F15. `gated` started again in the middle: U1 starts again, no jump enters it.
- F16. One number of `U_RULE` changed: the hash differs, the old record closes, nothing is added up.
- F17. The value `on` for the switch, by page, by API or by file: refused.
- F18. A damaged `h['gate']['u']`: dropped, one log line, real ladder and trio go on. A version without this key starts from the same state file without an error.
- F19. An exception, a full disk or a delay of 50 ms planted in the new code: the real orders of that step are already done and do not change. After the limit is passed the part is off for the day.
- F20. All sockets blocked: it runs. No import of an executor, a key reader or a network module.
- F21. The card without the sentence "does not protect against a fall", or a proposal without "raises risk", the quarter and "24 hours": the text test fails.
- F22. An export or the shareable folder with a dollar value of the new files: the privacy test fails.
- F23. A day earlier than the day after the hash: refused.

## 14. What is not known

1. **Whether today's gate is open or closed now,** and how often it has changed since V0.11's ladders started. I read no state and no price. If the price stays above the line, this item gives no comparison.
2. **What the trio has recorded so far.** V0.11 was not installed by the sources I read. Step 0 counts.
3. **The real scatter of x on live steps.** 4.6 is from 5-minute bars of 2018-2025. My worlds have 15-minute steps, invented volatility, no jumps between steps and no queue. Two of the three have less scatter than reality, so for them the times and the power are too friendly. World "like" is the one to believe.
4. **The rate of 78 days with a trade a year** is an average over eight years. My worlds gave 45 to 89, and 20 in a falling one. Then the gate needs a year or more to be ready.
5. **Whether harm in the harvest looks like I planted it:** the same loss on each fill. A harvest that fails in another way, slowly in held lots, is not seen at all.
6. **What the price line has cost or saved in reality.** The history could not say (HV2). SIM says it saves in long falls, and by its nature it costs in recoveries. It is a view on Bitcoin, not a test.
7. **The taker fee.** 0.25% is declared, not measured.
8. **The fill model.** The paper ladders fill at the level when the price goes 0.05% through it. The execution lab (item 1) checks that against real fills. If its judge turns out too kind, `ref` is too kind as well, and the fill model must change before the hash or start a new record.
9. **How the released cash behaves** (section 1). The paper ladders do not show it. In real money a closed gate means more core, and a comparison of accounts would look different.
10. **The time the new part takes on the PC,** until it is measured.
11. **One chance in about 250 to 800 a year** of a false proposal is the result of my worlds, not a law. G1 beside it has its own, higher rate.

## 15. For the owner to decide

1. May the gate turn the burden round: buying goes on unless harm shows? It is only on paper now, but it is the idea that a proposal would bring to real money.
2. Today's gate is a price line and not a test. Do you want it to stay as what it is, a protection in deep falls, with an honest name on the page? This needs no test.
3. When the harvest's test fails for 24 hours, its free cash goes into the core and buys Bitcoin there. Should it be kept aside instead (`hv_move_cash`)?
