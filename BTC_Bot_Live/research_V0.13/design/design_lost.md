1. Every week the bot will show where your real account did worse, or better, than the core's own path on the same money, and split that difference by cause.
2. The causes add up to the whole difference, to the cent. What the bot cannot explain gets its own row, and that row is never hidden.
3. "Lost" is a comparison, not a mistake. The money in the harvest, your settings and your hand trades are shown apart as your choices, not as faults.
4. One week is mostly luck. A buy that was missed just before a fall shows as a gain. So each cause gets two numbers: what really happened, and what such a delay costs on average.
5. Only the average cost and the number of cases can start a proposal. The luck of a week never can.
6. In a simulation of "propose the largest real loss of the week", as it was first described, a healthy bot sent about 17 false proposals a year, or 31 with the harvest in the list. I changed that part.
7. With the new rule, a computer that misses 3 single days a year almost never makes a proposal (under 1% a year). One that misses 18 days a year makes one in the first year 98 times in 100.
8. The program will never propose to wait less, to open a gate, to take money out of the harvest, or to deposit more. These raise risk, were tested before, or are yours to decide.
9. What it is worth, honestly: a fault that makes the bot miss 12 days a year costs about 0.17 points a year. The bigger value is that you see the reason, and that a real fault cannot hide.
10. Dollars stay on your computer. Telegram gets percent only. Nothing here sends, changes or cancels an order.

---

# V0.13, item 3: the weekly lost-money account

Design of 2026-12-24. It ran on no market data and changed no code. Paths are relative to `/home/user/0.01/BTC_Bot_Live` unless they are absolute. Another job is writing the tree, so I name functions and not line numbers for `app/livebot.py` and `app/engine.py`.

Short names for sources

| short | file |
|---|---|
| B5 | `research_V0.11/out/B5/RESULTS_B5.md` |
| R11 | `research_V0.11/RESULTS.md` |
| R12 | `research_V0.12/RESULTS.md` |
| P | `research_V0.12/PREREG.md` |
| BR | `/tmp/claude-0/s/396923183262/scratchpad/v13/BRIEF_IDEAS.md`, with the owner session's binding answers of 22:55 UTC |
| INV | `/tmp/claude-0/s/396923183262/scratchpad/v13/inventory.md` |
| SIM | `/tmp/claude-0/s/396923183262/scratchpad/v13/lost_sim/`: `ident2.py` (the splitting rule, with `ident2_out.txt`; `ident.py` is its faulty first version), `bar.py` and `bar2.py` (the bar, with `bar_out.txt` and `bar2_out.txt`). **Synthetic series only**, one thread, under 7 minutes in all |
| arithmetic | calculated here from the numbers named beside it |

"bp" is a basis point, 0.01%. "Points" are percent of the account.

## 1. What is compared

### 1.1 Three paths, three jobs

| path | what it is | what it is used for |
|---|---|---|
| **real** | the account's value as the exchange reports it, without deposits and withdrawals | one side of the account |
| **paper core** | the target that the live bot follows, traded at its due time (00:05 UTC), in one trade, at the middle of the book, with no fee, no wait and no minimum order, **on the same money as the real account** | the other side. Every cause is a step between this path and the real one |
| mirror twin | `app/twins.py`: the same steps, plan and quotes, run through the fill model | **not** a side of the account. One line on the page: how well paper copies reality (P0-C1, P l.480-481) |

The brief said "between the real account and its twin" (BR item 3). That cannot work. The mirror gets the same late plan, the same closed gate and the same switched-off computer as the real account (INV 3d trap 1). So real minus mirror is always near zero, exactly on the days when money was lost.

"The core" is V7ns from the frozen engine, or C9b-Mayer only on days without on-chain data (BR, binding answers). Each day's record names which one was in force.

The comparison with V7 as a product (interest on idle cash, the short leg, V7's own fees) stays in `app/attrib.py`. It is a frame around this account and is never added to it (INV 3d trap 2).

### 1.2 The paper core, exactly

- The account day runs from 00:05 UTC to 00:05 UTC, because the frozen engine trades day D's target at D 00:05 (B5 l.45). So each account day has one decision, at its start.
- At 00:05 the paper core takes the target of the day. It trades only if the gap to the target is at least 2% of the money: V7's own band (`livebot._core`, `core_band`). Otherwise its share drifts with the price.
- Its coins for the day are: share × real account value at 00:05 ÷ price at 00:05. They do not change until the next 00:05, or until a deposit or withdrawal.
- It starts each day from the **real** value, not from its own. So there is no compounding term, and the row "lost" always speaks about the money that was really there.
- A deposit joins at the paper core's current share, at the price of the moment when the bot first saw it. A withdrawal leaves the same way.
- The price is the middle of CEX.IO's book in the first step at or after 00:05:00, if it came within 60 seconds. If the bot was off, it is the opening price of the bot's own 5-minute bar for 00:05. Then the day carries the mark "price from a bar".
- The paper core earns no interest, like the real account.

### 1.3 The unit

- Inside: whole numbers only. Satoshi for coins, millionths of a dollar for prices and money. Products are kept exactly, so nothing is rounded before it is shown.
- On the page on the PC: dollars and cents, with percent beside them.
- In Telegram and in any export: percent or bp of the account, never dollars (P l.727, O15).
- Weekly bp = the sum of the daily bp. Each day is divided by that day's opening value.

**The day in one line, which anyone can check by hand:**
lost = paper coins × (closing price − opening price) − (closing value − opening value − deposits + withdrawals)

In the reference program the total of a day is the same whether the day is stored as 1, 10, 60 or 300 rows (SIM, `ident2.py`).

## 2. The causes

### 2.1 Three blocks, thirteen rows and one count

| block | row | code | what it holds |
|---|---|---|---|
| A. Repair and friction | missed decision | `missed` | the core had an old target until the next 00:05 or longer |
| | late decision | `late` | the core took the day's target, but after 00:05 |
| | gate or cap | `gate` | the target was known, and a protection held the buy or made it smaller |
| | minimum order | `minimum` | a leftover too small to trade, or inside the band |
| | waiting | `waiting` | an order is at work, inside the configured wait (4 h by default) |
| | fault | `fault` | the target was known and something broke: order rejected or lost, exchange or price feed down, computer off with an order open, or the wait is over and the order is still not done |
| | fill price | `fill_price` | the price of the core's fills against the middle of the book. A resting order usually gains here |
| | fee | `fee` | fees of the core's fills |
| B. Your choices | harvest instead of core | `harvest` | what the paper core would have earned on the harvest's money, minus what the harvest earned |
| | your settings | `settings` | dial, conservative core, your cap, your pause or stop, a module that you moved to shadow, "limit only" after the wait, an experiment, another rule that you let choose the target, dollars that you hold in other orders |
| | other modules | `modules` | range buy, swing and lab: their own result with their fees |
| | hand trades | `hand` | coins and trades that the bot did not make |
| C. Not explained | not explained | `books` + `no_reason` | see 2.5 |
| (a count, not money) | not measured | `unmeasured` | hours in which the total itself is unknown, see 2.6 |

A minus sign means a gain. Every row can be a gain.

### 2.2 The ladder: how a difference gets its cause

The core's gap is not guessed from the outside. It is walked down a ladder. Each rung is a number of coins, and each difference between two rungs belongs to one row. At each stored row of the day, with ΔP the price change until the next stored row:

| rung | coins | the step down to it goes to |
|---|---|---|
| k0 | the paper core's coins on the whole account | |
| k1 | k0 × (account − harvest money) ÷ account. Harvest money = its coins, its cash and the money set aside for it (`hv_value`, `hv_reserve`) | `harvest` |
| k2 | the same, also without money over your cap and dollars held in orders that the bot did not send. Now the base equals `livebot.eq_used` | `settings` |
| k3 | k2 × your dial × your conservative scale | `settings` |
| k4 | the same formula, but with the target that the core **had taken** at that moment (`st.core.day`, `st.core.target`) | `missed` or `late` |
| k5 | the coins that the core really holds (`st.core.btc`) | the parts in 2.3 |

Then come the things that are not a gap: the result of the harvest's own coins (to `harvest`), of modules (to `modules`), of hand-held coins (to `hand`), and each fill's price and fee.

**Proof that the rows add up.** Each interval's total is k0·ΔP − (change of real value − flows). The steps k0→k1→…→k5 are neighbours, so their sum is k0 − k5 whatever the middle rungs are. The real change of value is all coins held × ΔP, plus quantity × (end price − fill price) for each fill, minus fees. So the rows cancel, and only what the exchange's own balance says differently from the order log is left. That is the row `books`. The middle rungs can be wrong, and then money sits in the wrong row, but the sum cannot be wrong.

**Checked on synthetic accounts** (SIM, `ident2.py`): 3,000 accounts of 60 days with random deposits, withdrawals, hand trades, partial fills, fees, late targets and price jumps up to a 4% scatter per interval. Every interval, day and account closed exactly. The largest `books` row of a clean account was under 0.000001 dollar. With balances shown in whole cents it was under 1 cent in 60 days. Of about 26,900 fills that I dropped from the log or wrote twice, `books` caught all but 4, and those were too small to see.

A first version failed twice, and both faults are now tests: a balance read must close one interval **and** open the next (else the cents pile up), and coins that a hand act took out of the core need their own rule (else a hand sale shows as "not explained").

### 2.3 The gap between the target and the coins held: the order of the rules

g = k4 − k5. The rules run from top to bottom. Each takes at most what is still left of g, and only in g's direction. Only gate codes of the kinds `block` and `cut` count; the kinds `would` and `note` held nothing.

| no. | condition, from the bot's own records | how much | row |
|---|---|---|---|
| 1 | coins moved by hand or adopted, and the core has not sized since (`adopted`, a fill with sleeve `manual`, a balance change that is a trade the bot did not send) | those coins | `hand` |
| 2 | a core order is open and is younger than the configured wait **that was in force when it started** | its unfilled rest | `waiting` |
| 3 | a core order is open and older than that wait | its unfilled rest | `limit_only` on → `settings`. Else the code that held it, through rule 4. Else `fault` with a reason: rejected, tries used up, lost, no price, computer off |
| 4 | the core's sizing says wait, blocked or cut (`_core_sized`), with a gate code | the part that was held | by the code's layer in `gapaudit.GATES`: `user` → `settings`. `data` and `exchange` → `fault`, except the codes `core_gap_small` and `core_min_flip` → `minimum`. All others (`risk`, `rule`, `budget`, `model`, `lesson`) → `gate` |
| 5 | what is left is at most the largest leftover that the bot's own rules can leave: the larger of 1.65 × the exchange minimum (`_core`: 1.5 × its 1.1 buffer), 2% of the core's money, and 10 dollars | all of it | `minimum` |
| 6 | anything else | all of it | `no_reason`, a part of "not explained" |

So a gate that closed because something was broken is a fault, and a pause that you clicked is your choice. Every code already has exactly one layer in the registry, so the same event has the same name everywhere. A code that is not in the registry goes to rule 6 and raises a line in the health page.

### 2.4 Missed or late

This is decided when the account day has closed, so it uses only facts:

- due = 00:05 UTC. taken = the moment when the core's record changed to the day (`st.core.day`).
- taken before the next 00:05 → the step k3→k4 of that day is `late`.
- not taken by then → it is `missed`, and it stays `missed` until the core takes a newer target.
- Each gets one reason, first match wins: `owner` (you had switched the account or the core off or paused it; this money goes to `settings`, and the day does not count in section 4), `pc_off` (no live step in the interval), `no_exchange` (steps without a price or without balances), `data_late` (the plan waited for on-chain data: `wait_oc`, `onchain_hold`, `standin`), `plan_late` (steps ran, data was there, no decision yet), `unknown`.
- `unknown` money goes to "not explained", not to `late`.

The core takes a target every day, also when the target does not change. So this clock is read about 365 times a year, not 14 times. Most of those days cost nothing. But they show whether the path is healthy. Section 4 uses that.

### 2.5 The row "not explained", and how it is watched

It has two parts that are shown apart, because they mean different things:

- `books`: the exchange's balance says something else than the order log. Causes: a missing or double fill, a fee that was not booked, a small transfer. The bot only calls a change a deposit above the larger of 50 cents and 0.5% of the account (`livebot.flow_of`), so a smaller one lands here.
- `no_reason`: the core held something else than its target by more than the limit of rule 5, and no record says why.

The rules on its size. These are choices, not measurements; the first build step reports what the PC really shows:

| check | limit | when it is broken |
|---|---|---|
| one day | the larger of 2 bp of the account and 5 cents | the day is marked "open" on the page |
| the last 28 days | at most 1 open day in 20, and the sum within 10 bp | the light "the account closes" goes red. **No cause may become a proposal**, and the page says "first find the hole" |
| the size of a cause | the row must be smaller than the realised amount of the cause that is about to be proposed, both summed in absolute daily amounts | no proposal |

### 2.6 Not measured

If the account's balance changed while no balance was read for more than 12 hours, and the order log does not explain the change, the bot calls it an "opening gap" and not a deposit (`livebot._record_flow`). Then trades and transfers cannot be told apart, and the total itself is unknown. Such an interval is left out of the sum, and the page shows its hours. If the balance did **not** change, a long break is measured like any other: the coins were there, and the price moved.

A long break is cut at each 00:05 with the bar's price, and at each fill with the fill's own price and exchange time. Cutting changes only which row gets the money, not the sum.

### 2.7 The hard cases, with made-up numbers

An invented account of 1,000 dollars at a price of 80,000 (SIM, `ident2_out.txt`):

| case | lost | rows |
|---|---|---|
| a gate held a 500 dollar buy, then the price fell 4% | −20.00 | gate −20.00: **a gain** |
| the same gate, the price rose 4% | 20.00 | gate 20.00 |
| a deposit of 400 during a 5% fall, the core on target | 0.00 | none. A deposit is never a result |
| half the core sold by hand at −2%, then the price went to −5% | −7.50 | hand −7.50: the owner's gain, not the bot's |
| 300 of 500 filled at the bid, then +1% | 1.96 | waiting 5.00, fill price −3.04 |
| computer off over a decision to sell everything, −9% | 90.00 | missed 90.00 |
| the same, but +6% | −60.00 | missed −60.00: luck, and still a fault |
| 6 dollars left under the minimum, +3% | 0.18 | minimum 0.18 |
| half the money in the harvest, which holds 100 dollars of coins, +5% | 7.50 | harvest 7.50 |
| 500 dollars bought at the ask with a 0.25% fee | 1.31 | fee 1.25, fill price 0.06 |

After a deposit the core invests it at once (`_record_flow` sets it pending). Until that order is filled the difference goes to the normal rows (waiting, gate, minimum) with the tag "deposit". A deposit too small for one order goes to `minimum`. This is DX-DP's question (P l.667), and it stays an owner card without any advice on when to deposit: timing of deposits passed 0 of 11 cells (P l.809, D1.1).

## 3. Luck

### 3.1 Two numbers for each cause

- **What happened**: the exact money of section 2.
- **What it costs on average**: the held-back share of the money × the price list below, over the hours in which it was held back.

The price list is B5.4: how far the price moved in the trade's direction after a decision (B5 l.215-222, 144 decisions, 2016-01-01 to 2025-12-08):

| hours after 00:05 | used here | 95% range of the mean in B5.4 |
|---|---|---|
| up to 1 h | 0 | −8 to +13 |
| 4 h | 27.25 bp | 2 to 53 |
| 12 h | 65.74 bp | 22 to 113 |
| 24 h and more | 90.48 bp | 18 to 166 |

Between the points it is a straight line. After 24 hours nothing is known, so the number stays at 90 and is shown as "at least, not measured further". Up to one hour it is zero, because B5.4 did not show a cost there (2.55 bp, range −8 to +13).

A part held from hour a to hour b costs list(b) − list(a). So the average costs of "late", "waiting" and "fault" on one trade also add up.

What is honest to say about this list:

- It is **seen data**. 39 of the 144 decisions had been looked at before. Without them the range includes zero at every delay (4 h: −5 to +64; 24 h: −13 to +184; B5 l.217-222).
- The registered rule of B5.4 reached no verdict (B5 l.224).
- The median at 24 h is only 29 bp. The mean comes from a few large moves.
- It is the average decision. A day on which a gate closes is not an average day, so for `gate` the number is only a scale.

Rows with a certain cost (`fee`, `fill_price`) have the same number in both columns. Rows of choice (block B) and "not explained" have no average number. For `minimum` the page shows the yearly figure on the friction card: −0.86 points a year on average, one year in ten worse than −1.96 (D7.4, 28 windows; R11 l.1830, `goalcards.FRICTION`). It was measured for one very small account size. For a larger account it is smaller; how much is not known.

**Luck = what happened − the average cost**, one line under block A.

### 3.2 Why real money can never judge a cause

From the ranges above, one decision scatters by about 155 bp at 4 h and 452 bp at 24 h (arithmetic: half range ÷ 1.96 × √144). To show that a missed day costs 90 bp, with 5% error and 80% power, takes about 154 missed days. For the 27 bp at 4 h it takes about 200 late trades. The core decides about 14 times a year (BR). So if every single decision were missed, it would take 11 years.

Missing a decision by one day costs 0.9% of the traded part on average, but the real result of a single one usually lies between −8% and +10% (arithmetic: 0.9 ± 1.96 × 4.52).

### 3.3 What happens with the rule as it was first described

SIM, `bar.py`: a healthy bot, no drift at all, so no cause has a real cost. Each week the largest **real** loss becomes a proposal.

| rule | false proposals a year |
|---|---|
| largest cause above 0, without the harvest | 31.5 |
| largest cause above 3 bp, without the harvest | 17.0 |
| largest cause above 3 bp, with the harvest | 30.8 |

The size of these numbers depends on my assumptions (a leftover of up to 6.5 dollars on an invented 1,000, half the money in the harvest). The direction does not. In the same runs the yearly sum of pure luck had a scatter of 212 bp, about 2 points.

## 4. When a cause becomes a proposal by itself

### 4.1 How often a cause is read

| view | what it may say |
|---|---|
| every week | the facts of the week. No sentence "the most expensive cause", no advice |
| every 28 days, on the loop's own dates (first 2027-01-10, `app/loop.py` l.140) | the bar below, over the last 26 weeks |
| since the start | the sums, with the luck line |

26 weeks hold about 7 decisions and 182 daily clock readings (arithmetic). A shorter window would hold too few decisions. A longer one would keep a repaired fault alive for a year.

### 4.2 The bar

A proposal needs **one** of the two bars, and all the conditions below them.

**Bar A, the daily clock** (`missed` and `late`, per reason). For each of the last 182 days, take the price list at that day's delay. Add up the days with this reason, divide by **182, always**, also when the record is shorter. The bar: **more than 3 bp**, from at least 2 separate episodes. Days in a row are one episode.

**Bar B, the real trades** (`missed`, `late`, `fault`, per reason). For each core trade in the last 26 weeks, take the price list at the delay of the last fill, minus the list at the configured wait if the order was waiting normally. Add up the trades with this reason, divide by their number or by 7, whichever is larger. The bar: **more than 3 bp**, from at least 2 separate trades.

The 3 bp comes from DX-EL (P l.665), which was registered before and is not chosen here. Bar B is DX-EL with two stricter conditions. Bar A is new: it must be written into PREREG-3 before the first record. What 3 bp means: 0.18 points a year at 5.9 turnovers a year (arithmetic: 11.00 ÷ 1.87 from B5 l.103 and l.58, × 3 bp).

In days, bar A means (SIM, `bar.py`, and arithmetic):

| delay | days needed in the last 182 |
|---|---|
| missed (24 h) | 7 |
| 12 h | 9 |
| 8 h | 12 |
| 4 h | 21 |
| 2 h | 61 |
| up to 1 h | never |

If the true cost were at the low end of B5.4's range (18 bp for a day), the same 3 bp would need 31 missed days. The page says so beside the number.

Conditions for both bars:

- the light "the account closes" is green, and at least 28 days are recorded;
- the cause is in the list of 4.4 with a fixed direction;
- no other `lost:` proposal is open. If several causes pass, the one with the largest **average** cost goes first;
- a proposal that you refused comes back only when its sum has doubled (`proposals.py` keeps the refusal until `sig` changes; `sig` = cause, reason and the doubling step).

So there can be at most 13 new rows in a year, and in a healthy bot there is practically none.

No price enters either bar. That is why luck cannot make a proposal.

### 4.3 How often it speaks, and how fast (SIM, `bar2.py`, 4,000 synthetic records of two years each)

"Cost" is the true average cost in points a year, at 14 decisions and 42% of the money per decision (arithmetic: 5.9 ÷ 14).

| bar A, daily clock | cost, points a year | proposal in year 1 | within 2 years | median month of the first |
|---|---|---|---|---|
| 1 missed day a year | 0.01 | 0.0% | 0.0% | - |
| 3 missed days a year | 0.04 | 0.4% | 0.8% | - |
| 6 | 0.09 | 11% | 24% | - |
| 12 | 0.17 | 73% | 95% | 7 |
| 18 | 0.26 | 98% | 100% | 5 |
| 26 | 0.38 | 100% | 100% | 4 |
| one break of about 7 days a year | 0.10 | 18% | 35% | - |
| 2 breaks of about 3 days a year | 0.09 | 26% | 51% | - |
| 4 h late, 12 days a year | 0.05 | 0.0% | 0.0% | - |
| 4 h late, 52 days a year | 0.23 | 99% | 100% | 5 |
| 30 minutes late every day | 0.00 | 0.0% | 0.0% | - |
| 2 h late every day | 0.53 | 100% | 100% | 3 |

| bar B, real trades | cost, points a year | proposal in year 1 | within 2 years |
|---|---|---|---|
| 1% of the decisions missed | 0.05 | 0.6% | 1.3% |
| 2% missed | 0.11 | 2.5% | 5.3% |
| 5% missed | 0.27 | 13% | 25% |
| 10% missed | 0.53 | 32% | 58% |
| 20% missed | 1.06 | 69% | 92% |
| 35% missed | 1.86 | 92% | 99.7% |
| 20% late by 4 h | 0.32 | 69% | 92% |
| every one late by 1 h | 0.00 | 0.0% | 0.0% |

What this shows: the daily clock finds a sick computer or a slow preparation in months. A fault that hits only the orders themselves needs years, because there are only 14 decisions a year. That is not a gap in safety. A single missed or late decision already gives an alarm at once (`app/slo.py`, `monitors.decision_late`). The account is not the alarm. It is the memory that says "this is the third time, and it has the same reason".

A holiday with the computer off can produce a row (18% to 26% a year). It is a true row: decisions do fall into holidays. Its button says "it was on purpose".

I changed the bar once, on synthetic runs only. The first form divided by the days recorded so far, and then two missed days in the first 56 were enough. A computer with 6 missed days a year would have made a proposal in 34% of first years. The fixed 182 lowers this to 11%.

### 4.4 What each cause may propose, with a direction fixed now

| cause and reason | the proposal | what your click does | the shadow test it starts |
|---|---|---|---|
| `missed` / `late`, `pc_off` | "The computer was off at 00:05 on N days." Three things to do: start with Windows, no sleep, a power plan | nothing in the bot. It marks the row "being handled" | **T-clock**: count the same reason in the next 12 weeks. Done = no new episode. No verdict on money |
| `late`, `data_late` | turn `enforce.late_target` from shadow to on: when the true target of the day arrives late and is **lower**, sell at once | the setting changes after 24 hours. It can only sell earlier, never buy (`livebot._late_target`) | it already runs in shadow and writes `late_target_would`. **T-late**: for each such day, hours saved × the price list. Shown with the row, at least 2 days needed |
| `missed` / `late`, `plan_late` or `no_exchange` | a repair request with the days and the step that was slow | opens the repair task. No setting | **T-path**: the repaired preparation runs beside the old one for 28 days. Pass: its delay is under 60 minutes on every one of those days, and both give the same target on every day |
| `fault`, any reason | a repair request with the recorded episode | opens the repair task | **T-replay**: the recorded episodes run through `app/replayvenue.py` on the repaired code. Pass: each ends inside the configured wait plus 15 minutes, and on 28 healthy recorded days not one order differs |
| `gate` | **never** a proposal. An information line: how many times, how many hours, what happened, what the average is | nothing | **S-gate**: a paper record of the same decision without the gate. It has no verdict: about 154 held days would be needed (3.2). Opening a gate raises risk and is not allowed before L3 (P l.366) |
| `waiting` | **never**. A link to the execution lab (item 1) | nothing | the lab. "Trade at once" against the 4 h wait failed and is final (B5 l.101, P l.974) |
| `minimum` | **never**. The friction card. Also never "deposit more" | nothing | none. Rounding rules failed and are final (D11.4, INV 3a) |
| `fee` | an information line if the measured fee of the week is not 0% for resting orders, or when a crossing fee is measured for the first time | nothing | P0-E2 (P l.489-490). The declared 0.25% stays in force until measured |
| `fill_price` | **never**. A link to the lab | nothing | the lab |
| `harvest` | **never**. A link to the harvest card of item 5 | nothing | none. Moving the harvest's money into the core raises risk (P l.367, INV 3d trap 7) |
| `settings`, `modules`, `hand` | **never** | nothing | none |
| not explained | "The account does not close": a line in the health page, not a proposal | nothing | none |

So only three of the thirteen rows can become a proposal: missed, late and fault. All three only repair or tighten. "The largest cause becomes a proposal by itself" (BR item 3) is therefore kept in this form: **the largest average cost among the causes that can be repaired.** If the largest row is a choice of yours, the page says that it is a choice.

Each proposal, and each T-test that it starts, is one line in the trial register (`trials.add`, kind `proposal` or `test`, family `lost`), written before the test's first look. The split itself is bookkeeping and is not a trial (INV section 6).

### 4.5 What was tested before and is not tested again

| idea | why it does not come back here |
|---|---|
| trade at once instead of waiting | B5.1, FAIL, final (B5 l.101, P l.974) |
| cross after a shorter wait | seen, not selected (INV section 1); belongs to the lab |
| rounding of small orders | D11.4, final |
| when to deposit | D1.1, 0 of 11 cells passed (P l.809) |
| close the harvest after losses | `dd_stop`, final (INV 4a, B3.4) |
| "what a gate cost" from invented round trips | `gapaudit` and `missed.py` price trades that never happened. Their code names are used, their dollars never |

## 5. What happens to `app/attrib.py`

| part | what happens |
|---|---|
| `snapshot()`, `state/attrib_days.jsonl`, the frame against V7 (gap, interest, short) | stays as it is |
| `exposure` and `costs` | stay in the table against V7, as totals |
| `rest` | gets a second line: how much of it the new account explains, and how much is V7 on paper against the paper core (V7's own fees, its bar price against CEX.IO's middle price) |
| `worst`, `worst_he`, "הכי יקר" in `text()` and in the page's last column | **removed**. They name a "most expensive" cause every week, also when it is luck |
| the fee sum in `engine.attrib_daily` | takes full-precision fees, and the late `fee` rows of the journal, which it does not count today |
| the weekly line | replaced by the message in 7.1 |

Two sums, one page, one sentence between them: "Against V7 on paper" and "Against the core's path on your money". They are never added.

## 6. The build

### 6.1 Parts

| part | what |
|---|---|
| `app/lostacct.py` (new) | `Feed` (copy in memory), `rows` (write), `split` (one interval, whole numbers), `close_day`, `bars`, `view`, `text`. Python's standard library only. Opens no key and no network |
| `app/livebot.py` | one call after `twin_feed` at the end of a real step, inside `try`. `_core_sized` keeps its record also when only this account needs it. No other line changes |
| `app/engine.py` | a job every 60 seconds that drains the feed (`JOBS.thread`), `close_day` once a day beside `attrib_daily`, `/api/lost`, the weekly line, `proposals_facts` and a branch `lost:` in `proposal_answer` (an unknown prefix gives an error today) |
| `app/proposals.py` | rows `lost:<account>:<cause>:<reason>` of a new kind `repair` (Hebrew: תיקון). The row for `late_target` has `gov` on, so its click waits 24 hours (P l.366: a tightening too) |
| `app/policy.py` | `enforce.lost_account`: `off` or `shadow`, default `shadow`. **It has no value `on`**, because there is nothing to act on. Parameters `lost.bar_bp` 3, `lost.window_d` 182, `lost.episodes` 2, `lost.day_bp` 2, `lost.day_usd` 0.05, `lost.sum_bp` 10 |
| `app/live.html` | the card of 7.2 above today's comparison with V7 |

### 6.2 What is stored

- The feed copies about 25 values per step: time, bid, ask, the balances, coins per module, the core's day, target, sizing answer, block code, open core order (rest, start, wait in force, reason), harvest value and reserve, foreign holds, cap, dial, scale, flows, fills at full precision. No API call. It uses the balance and quote that the step already has.
- A row goes to disk when something other than the price changes, and every 5 minutes. In between nothing is lost, because coins × price change is the same for one long interval or many short ones (1.3).
- `<account folder>/lost/rows-YYYY-MM.jsonl`, `days.jsonl` (one line per closed day, each with the hash of the line before), `view.json`.
- Size, estimated: 288 rows a day plus changes, about 450 bytes each, so about 0.13 MB a day and 50 MB a year before packing. Closed months are packed. A hard stop at 1 MB a day: then only the 5-minute rows are written and the day is marked.
- Work, estimated from the reference program: under 40 microseconds per interval there, the making of the random account included. So far below one second for a day of account.
- A closed day may be calculated again for 3 days, when a late fee or fill arrives. Then it is sealed. A later correction goes into `books` of the day on which it arrives.
- The fields are named so that `app/privacy.py` keeps them right: money ends in `_usd` and is masked in every export, shares end in `_bp`, counts are `n`.

### 6.3 Safety rules of the build

- The feed runs in the money step, so it gets a budget: at most 1 millisecond at the 99th percentile over 1,000 steps on the PC, measured before it is switched to `shadow`. It never waits, never takes a lock, never raises. If its queue is full it drops the oldest copy and counts the loss.
- Everything else runs outside the money step at low priority.
- The module has no reference to the exchange object, so it cannot send, change or cancel an order.
- With `off` the bot's state file and orders are byte for byte those of today.

### 6.4 Steps, each with its own check

1. **Read-only count on the PC.** Reports only counts and dates: first day of steps, holes over 30 minutes, days with a target and the delay in minutes, number of own core fills. No amounts. Old records are not used for the bar.
2. `split`, `close_day` and the acceptance tests of section 9, on synthetic accounts.
3. Feed and rows on the PC, 7 days. Look only at: does the account close?
4. Card and weekly message.
5. The text of the bars goes into PREREG-3 and is hashed. Only days after the hash count. Then `bars` is switched on.

This account belongs after the V0.11 delivery, not into it. **If the PC has fewer days or fills than hoped, nothing breaks:** the account starts at zero, needs no history, and says "too early" until 28 days are recorded.

The earliest possible proposal: 28 recorded days, and then the next date of the 28-day grid. With a start before 2027-01-10 that is 2027-02-07 (arithmetic). It would need 7 missed days by then.

## 7. What the owner sees

### 7.1 The weekly message (Monday, inside the existing weekly report)

A week with a decision:

> **לאן הלך הכסף, 4 עד 10 בינואר.** החשבון עשה 0.12% פחות מהמסלול של הליבה על אותו כסף.
> חיכוך ותיקונים: 0.05% (המתנה למחיר טוב 0.03%, מינימום הפקודה 0.02%). בממוצע דבר כזה עולה 0.02%, והשאר מזל.
> הבחירות שלך: 0.06% (קציר במקום ליבה). לא הוסבר: 0.01%.
> שבוע אחד הוא בעיקר מזל. אין הצעה.

A week in which the account did better:

> **לאן הלך הכסף, 11 עד 17 בינואר.** החשבון עשה 0.31% יותר מהמסלול של הליבה על אותו כסף.
> רוב ההפרש בא מקנייה שהגנה עצרה לפני ירידה. הפעם זה היה מזל טוב. זה לא אומר שההגנה תמיד משתלמת.

A quiet week:

> **לאן הלך הכסף, 18 עד 24 בינואר.** לא היו החלטות ולא תקלות. ההפרש 0.01%.

Not measured, or the account does not close:

> **לאן הלך הכסף, 25 עד 31 בינואר.** 31 שעות לא נמדדו, כי היתרה השתנתה בזמן שהבוט היה כבוי.
> או: יש 0.14% שהבוט לא מצליח להסביר. עד שזה ייפתר לא תהיה אף הצעה מהחשבון הזה.

Percent only. The sentence about luck stays in every message that names a cause.

### 7.2 The card on the page (on the PC only, dollars and percent)

Title: **לאן הלך הכסף**
Subtitle: **החשבון האמיתי מול המסלול של הליבה, על אותו כסף ובלי הפקדות ומשיכות**
Buttons: **7 ימים · 28 ימים · חצי שנה · מההתחלה**

Columns: **הסיבה · כמה פעמים · מה קרה בפועל · כמה זה עולה בממוצע · מה עושים עם זה**

| row | Hebrew name | text in the last column |
|---|---|---|
| | **חיכוך ותיקונים** | |
| `missed` | החלטה שהוחמצה | אם זה חוזר, תופיע הצעה לתיקון |
| `late` | החלטה שבוצעה באיחור | אם זה חוזר, תופיע הצעה לתיקון |
| `gate` | הגנה שעצרה או הקטינה קנייה | לידיעה. התוכנה לא תציע לפתוח הגנה |
| `minimum` | מינימום הפקודה של הבורסה | אין מה לתקן. כללי עיגול כבר נבדקו ונכשלו |
| `waiting` | המתנה למחיר טוב | נבדק במעבדת הביצוע |
| `fault` | תקלה בביצוע | אם זה חוזר, תופיע הצעה לתיקון |
| `fill_price` | מחיר הקנייה או המכירה מול אמצע הספר | נבדק במעבדת הביצוע |
| `fee` | עמלה | לידיעה |
| | **הבחירות שלך (לא תקלות)** | |
| `harvest` | קציר במקום ליבה | בחירה שלך. ראה כרטיס הקציר: פחות צמיחה וגם ירידות קטנות יותר |
| `settings` | ההגדרות שלך: חוגה, תקרה, השהיה | בחירה שלך |
| `modules` | מסלולים אחרים | בחירה שלך |
| `hand` | פעולות שעשית ביד | בחירה שלך |
| | **לא הוסבר** | אם זה גדל, קודם מחפשים את החור |
| | **סך הכול** | |

Under the table:

- **מזל:** ההפרש בין מה שקרה לבין מה שזה עולה בממוצע.
- **סימן מינוס הוא רווח:** החשבון עשה יותר מהמסלול של הליבה.
- **הממוצע** בא מ-144 החלטות של הליבה בשנים 2016 עד 2025. הטווח שלו רחב: החמצה של יממה עולה בין 0.2% ל-1.7% מהחלק שהיה צריך לעבור. אלה נתונים שכבר נבדקו, לא ראיה חדשה.
- **שעות שלא נמדדו:** N.
- **החשבון נסגר:** כן / לא.
- When too little is recorded: **מוקדם מדי. צריך 28 ימים, יש N.**

### 7.3 A proposal, as it would read

> **המחשב היה כבוי בזמן ההחלטה היומית**
> ב-9 מתוך 182 הימים האחרונים, ב-6 הזדמנויות שונות, המחשב היה כבוי ב-00:05 (שעון UTC) ולא קיבל את היעד של אותו יום.
> בממוצע זה עולה בערך 0.26% מהחשבון בשנה. הטווח רחב: בין 0.05% ל-0.5%.
> מה לעשות: להפעיל את הבוט עם Windows, ולבטל מצב שינה. שום פקודה לא משתנה.
> [סמן בטיפול] [זה היה בכוונה]

How the numbers of the example come out: 9 × 90.48 ÷ 182 = 4.47 bp per decision, × 14 decisions × 0.42 = 0.26 points a year. With B5.4's range, 18 and 166 bp, it is 0.05 and 0.48.

## 8. What leaves the PC

| what | where to | allowed by |
|---|---|---|
| the weekly message in percent of the account | the owner's Telegram | the same class as today's weekly line, which already gives points of the account |
| delays in minutes and their cost in bp, counts (DX-EL) | the unitless export | O15, approved (P l.727) |
| share of a deposit that was invested, and the leftover in percent (DX-DP) | the same | O15 |
| fee per order type in bp (P0-E2) | the same | O15 |
| **the thirteen rows, also in bp** | **nowhere** | O15's list does not name them. Only the owner can add them |
| dollars, balances, order numbers, folder names | nowhere | never |

## 9. Decisions, with the alternative and why

| no. | decided | the alternative | why |
|---|---|---|---|
| 1 | real against the paper core on the same money | real against the mirror twin (the brief) | the mirror is late, blocked and switched off together with the real account; it would show zero |
| 2 | both comparisons stay on the page, V7 as a frame, never added | one sum with V7's interest and short | it would count the harvest twice |
| 3 | the paper core starts from the real value each day at 00:05 | a paper account that runs on by itself | then a "lost" row would grow on old losses, and a deposit would need a second rule |
| 4 | a day is 00:05 to 00:05 UTC | the calendar day | one decision per day, at its start |
| 5 | a ladder of coins with fixed rungs | one label per day | several causes can act on one day, and the ladder closes by construction |
| 6 | order: decision path first, then the order | "the largest reason wins" | an order cannot be late if the target was not known yet; and no choice is made after seeing money |
| 7 | a protection that closed because something broke is a fault | all blocks in "gate" | the owner can repair a fault; he should not see it as the price of safety |
| 8 | the fill price has its own row | inside "waiting" | a resting order gains the spread; hidden inside waiting it would hide the cost of waiting |
| 9 | "not explained" comes from the exchange's balance, and has two parts | a remainder of the causes | a remainder that nobody can check is what `rest` is today |
| 10 | two numbers per cause, luck in its own line | only realised money | 154 missed days would be needed to judge from money |
| 11 | the price list is zero up to 1 h | 3.55 bp at 15 minutes, as B5.4 printed | otherwise a normal 15 minutes of preparation would pass the 3 bp bar by noise |
| 12 | the daily clock (bar A) next to the real trades (bar B) | real trades only, as DX-EL | 365 readings a year instead of 14 |
| 13 | always divide by 182 | divide by the days recorded | first form tried: 34% instead of 11% proposals at 6 missed days a year |
| 14 | read every 28 days | every week | 13 looks instead of 52, on the loop's own dates |
| 15 | only missed, late and fault can be proposed | the largest cause, whatever it is | the other directions raise risk or failed before |
| 16 | one open proposal, and a refusal holds until the sum doubles | all causes above the bar | fewer clicks; the owner is not worn down |
| 17 | twin fidelity (P0-C1) is not a condition | "no proposal if the twin fails" | no number here comes from the twin. P0-C1 still blocks everything that does |
| 18 | a feed of its own, by the twin's pattern | reading from the twin layer | if the owner switches the twins off, the account must go on |
| 19 | no value `on` | off, shadow, on | there is nothing it could act on |
| 20 | rows are not exported | export them in bp | not in the approved list; the owner decides |

## 10. Acceptance tests

### 10.1 Equalities that must hold

| id | test |
|---|---|
| E1 | the rows and the total are equal, to the last whole unit, for every interval, day, week and since the start, on 3,000 random accounts |
| E2 | the total of a day equals the hand formula of 1.3, calculated by a second function that knows nothing of the rows |
| E3 | the same day stored as 1, 10, 60 and 300 rows gives the same total |
| E4 | each balance read closes one interval and opens the next: with balances in whole cents, `books` stays at 1 cent or less over 60 days |
| E5 | a deposit or withdrawal alone, at any point of a fall or a rise, gives exactly 0 in all rows |
| E6 | moving coins between the bot's own books (`_merge_small`, adoption by the core) gives 0 at that moment |
| E7 | a bot that trades the target at 00:05, at the middle price, without a fee, gives 0 in every row |
| E8 | the ten cases of 2.7 give the numbers of that table |
| E9 | the shown cents of all rows add up to the shown total, and no row moves by more than 1 cent for it |
| E10 | the average costs of late, waiting and fault on one trade add up to the price list at the time of the last fill |
| E11 | a stop and restart of the bot at every possible row of a day gives the same closed day |
| E12 | every `block` or `cut` code in `gapaudit.GATES` leads to exactly one row, and no `would` or `note` code moves any money |
| E13 | with `enforce.lost_account` = off, orders, state file and API calls are byte for byte those of the version before; with `shadow`, the orders and API calls are also the same |
| E14 | `bars` gives the numbers of 4.3 on the same random seeds as `bar2.py` |

### 10.2 Faults that must be caught

| id | planted fault | what must happen |
|---|---|---|
| F1 | a fill is missing from the order log | `books` shows it on the same day, the day is marked open |
| F2 | a fill is written twice | the same |
| F3 | a late fee arrives a day after its fill | the day is calculated again and closes; after 3 days it goes to the day of arrival |
| F4 | a deposit under the bot's threshold | in `books`, not in a cause |
| F5 | a gate holds a buy, then the price falls 4% | `gate` shows a gain, the average column shows a cost, no proposal and no sentence that praises the gate |
| F6 | the computer is off from 23:00 to 09:00 over a decision | `late`, reason `pc_off`, 8 hours and 55 minutes; not `fault` and not `waiting` |
| F7 | off from 23:00 on day 1 to 22:00 on day 4, with a new target on day 2 | days 2 and 3 are `missed`, day 4 is `late` by 21 hours and 55 minutes, all priced from the bars, **one** episode |
| F8 | off for 13 hours, and the balance changed without an order in the log | "not measured", with the hours; no invented cause |
| F9 | off for 13 hours, balance unchanged | fully measured |
| F10 | the order fills in three parts, the last by crossing after 4 h | `waiting` falls with each part, `fill_price` has three terms, the fee only on the last |
| F11 | the wait was 4 h at the start of the order and was changed while it worked | the old value counts for this order |
| F12 | hand sale of core coins on the exchange's site | `hand` until the core sizes again, nothing in "not explained" |
| F13 | on-chain data is 5 hours late, and the target is lower | `late`, reason `data_late`; the shadow record of `late_target` names the same day |
| F14 | a gate code that the registry does not know | "not explained", and a line in the health page |
| F15 | the core holds less than its target, by twice the limit of rule 5, and no record says why | `no_reason`, not `minimum` |
| F15b | the owner pauses the account over a decision | `settings`; the day does not count in bar A or B |
| F16 | the harvest is stopped and its cash moves to the core | no result at that moment; the gap until it is invested is in block A |
| F17 | "not explained" is larger than the largest cause | no proposal, and the page says why |
| F18 | 52 weeks of a healthy bot with real price jumps | not one proposal |
| F19 | 6 missed days in 182, then a 7th | nothing at 6, a row at the next grid date after 7 |
| F20 | 7 missed days in one row | nothing: one episode |
| F21 | the owner refuses, and one more day is missed | the row stays away; it returns when the sum has doubled |
| F22 | two causes pass at once | only the one with the larger average cost |
| F23 | a changed sign anywhere in `split` | E1 may still hold, so E8 must fail. A mutation run over all signs and rungs must leave no survivor |
| F24 | the disk is full, or the row file has a half line | the bot trades on, the account marks the hole |
| F25 | the feed throws, or takes 50 ms | the step goes on; the feed switches itself off and says so |
| F26 | the export and the weekly message are searched for every amount of a test account | not found, in any spelling |
| F27 | an import of the exchange module in `lostacct.py` | the build fails |
| F28 | the plan names C9b-Mayer for 3 days | the paper core follows it on those days, and the record names it |
| F29 | the clock of the PC jumps by an hour | the interval is marked, no negative time, no row with a wrong sign |

## 11. What is not known

1. **How often anything happens.** I read no record of the PC. The number of late days, the normal delay after 00:05 and the number of own fills come from the first build step.
2. **Whether the price list is true in the future.** Its mean has a wide range, rests on seen data, and has no verdict. If the drift after decisions is really zero, then a late decision costs nothing on average, and these proposals repair something harmless. They still cost no money and add no risk.
3. **What a delay over 24 hours costs.** Not measured. The page says "at least".
4. **What a gate saves.** The average decision is not a gate day. This account cannot answer it, in any time that is useful.
5. **The real size of "not explained".** The limits (2 bp, 5 cents, 10 bp) are my choice. If the PC shows a larger normal value, the cause must be found first. The limit may be changed only before the hash.
6. **The crossing fee.** 0.25% is declared and not measured (BR). The fee row shows what was charged.
7. **How much the feed costs in the money step.** To be measured on the PC (6.3). If it is over 1 ms, it is not switched on.
8. **When on-chain data normally arrives.** If it usually comes after 00:05, "data late" is the normal state and not a fault. Then the paper core's due time is earlier than anyone could trade, and `data_late` belongs in a row of its own. Step 1 must show this before the bars are hashed.
9. **Bars against the exchange.** For days with the bot off, the 00:05 price comes from the bot's own bars and may differ a little from CEX.IO's middle price. The sum still closes. A few bp may sit in the wrong row.
10. **The false-proposal numbers** come from invented accounts with independent faults. Real faults come in clusters. The rule of 2 separate episodes helps, but I did not test every pattern.
11. While reading B5 I also saw table rows of the sealed year in the same file. No number and no choice here comes from them.

## 12. For the owner to decide

1. Is it right that the program proposes only repairs (missed, late, fault), and not simply "the largest cause"? This differs from the first wording.
2. May the thirteen rows, in bp and without dollars, go into the export that is read here? Without a click they stay on the PC.
3. Holidays: should there be a button "the computer will be off until…", so that those days do not count? I left it out, because a decision can fall into them all the same.
