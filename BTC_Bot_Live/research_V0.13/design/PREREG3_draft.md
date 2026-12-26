# research_V0.13: pre-registration (PREREG-3)

**Status: DRAFT of 2026-12-25 (UTC). Not approved by the owner, not hashed. No record of this plan has started. Nothing in it changes an order.**

Written for the bot's version after V0.11, from three designs (execution lab, lost-money account, updating harvest gate) and one attack on them with 28 issues. All 28 are settled; the list is in `settled.json` beside this draft. Paths are relative to `BTC_Bot_Live/` unless they are absolute.

- **This plan was designed after results were seen.** Its author read `research_V0.11/out/B5/RESULTS_B5.md`, `research_V0.12/RESULTS.md` (sections HV and CM), `research_V0.12/out/HV/` and `research_V0.12/PREREG.md`. The choice of questions, bars and policies is informed by them. So nothing on history is asked here. All three records are **forward only**, on the owner's computer, from days after their own hash.
- **What was seen by accident.** While reading B5 and the V0.12 results, table rows of the sealed year (2025-12-09 to 2026-12-09) stood on the screen, because they are in the same tables. The two earlier agents (designers and attacker) report the same. No number and no choice of this plan comes from them.
- **What was computed to write this file.** Synthetic series and arithmetic only. No price store and no quotes were opened. The scripts and outputs are in the session's working folder `v13/lab_sim`, `lost_sim`, `gate_sim`, `attack_sim` and `settle_sim`. The numbers of this file come from `settle_sim` where it says "SET", and from the designers' runs where it says "DES". They must be copied to `research_V0.13/design/` with this file.
- **Governing documents.** The charter wins over this file. `research_V0.12/PREREG.md` (PREREG-2, below "P2") is the method base: where this file is silent, P2 applies. This plan takes no slot and no error budget from P2's pools (P2 2.10), and changes no entry of P2.
- **Before any record.** (1) The owner approves this file and the blocking decisions of section 8. (2) Two commits, as in P2: first `research_V0.13/PREREG.md` alone, later `research_V0.13/out/prereg.sha256`. (3) The conditions of section 3 are met and written down. (4) Each record starts on the first UTC day after the later of the plan's hash and the hash of its own rule dictionary.
- **Privacy.** Public market data and unitless numbers only. No account data, amounts, order ids, names or places.
- **No edits** to `frozen/`, `research_V0.11/` or `research_V0.12/`. The bot's code is changed only by the build batches (`BUILD_plan.md`), never by a result of this plan.

Citation keys: **B5** = `research_V0.11/out/B5/RESULTS_B5.md`. **R12** = `research_V0.12/RESULTS.md`. **P2** = `research_V0.12/PREREG.md`. "l." = line. "bp" = 0.01%. "Points" = percent of the account a year, unless "of the harvest's money" is written.

---

## 0. What is selected

| id | what | kind | test |
|---|---|---|---|
| LAB-1 | the order rule `inside_peg` against today's rule | forward record, hourly | yes, one-sided 2.5% |
| LAB-2 | the order rule `r5` (move every 5 minutes) against today's rule | the same rows | yes, one-sided 2.5% |
| LAB-P | price list: cross at once, after 15 minutes, after 60 minutes | the same rows | none; seen before |
| LAB-S | does the cost of waiting depend on the forecast size of the move | the same rows | none; description |
| LAB-J | is the lab's fill judge right about the bot's real orders | the bot's own orders | a yes-or-no check, not a hypothesis |
| LOST-A | repair bar on the daily clock | counting rule | none; no α |
| LOST-B | repair bar on the real trades | counting rule | none; no α |
| GATE-U | the updating harvest gate, state by state | forward paper record | none; a rule with a harm bound |
| GATE-U1 | updating gate against today's price line, on paper | forward paper record | yes, one-sided 2.5% |

HVG-buy and HVG-soft stay what P2 made them (P2 l.677-682): description, no α, no slot, hashed under P2. This plan only gives them the daily row that they lack (GATE-U, "daily row").

## 1. The plan at a glance

| | the lab | the lost-money account | the updating gate |
|---|---|---|---|
| question | Is a small change of the resting rule cheaper? | Which fault keeps coming back, and what does it cost on average? | Does a gate that watches the harvest's own fills do better than a price line? |
| unit | the UTC day (average of up to 48 hourly pairs) | the account day 00:05 to 00:05 UTC | the UTC day; read in blocks of 28 days |
| units a month | about 27 days if 9 of 10 count | 30 clock readings, about 1.2 real decisions | about 6.5 days with a fill at 20 lots |
| first possible result | the first grid date with 84 valid days: 3 to 4 months at 9 valid days of 10 | the first grid date after 28 recorded days: 1 to 2 months | gate ready after 6 full blocks: about 6 months, later if the harvest trades rarely. U1: 6 to 16 months after that, or never |
| most likely end | "no difference that matters" | no proposal | "not decided" |
| worth, if it wins | 2 bp a trade = 0.12 points a year; 5 bp = 0.29; 10 bp = 0.59 | 12 missed days a year found = about 0.17 points | not known; estimates run from −0.5 to +1.2 points of the harvest's money |

Arithmetic for the first row of worth: the core turns over 5.9 times a year (11.00 bp a year / 1.87 bp a trade, B5 l.103 and l.58).

**An example calendar.** If all records start on 2027-02-01: the lost-money account can first propose on 2027-03-07; the lab's first look is 2027-05-30 (84 valid days at 9 of 10 end on 2027-05-05); the gate can first decide on 2027-07-25. The grid is 2027-01-10 plus every 28 days (`loop.RULES_L4`).

## 2. Global rules

### 2.1 Data

- Forward days on the owner's computer only. No day before the record's own hash is used, not even as a warm-up. The sealed year stays closed.
- The lab and the gate use what the bot records already. No new request to the exchange.
- A day that was not recorded is not filled in. It is counted as lost and shown.

### 2.2 Record keys

Each record has a key: the sha256 of its rule dictionary, together with the sha256 of this file. Any changed number, any changed parameter of "today's rule", any changed fill rule closes the record and starts a new one. Two keys are never added together.

### 2.3 Dates

Every reading that can lead to a verdict or a proposal happens only on the grid 2027-01-10 + 28k days. Between two dates the page shows counts and coverage. It does not show a difference between policies or between gates.

### 2.4 Fees

- Maker 0% (measured on balance-checked fills). Taker 0.25% (declared, **not measured**). The 0.25% binds. Every lab table is also printed at 0%. **Correction (2026-12-25):** "not measured" was too strong. Two deliberate test orders of an earlier version crossed the market, the exchange reported no fee for either, and the balance around them fits a fee of zero (indirect). The bot's own rule (two crossing fills checked by the present code) is not met yet and the exchange still declares 0.25%, so 0.25% goes on binding and nothing in this design changes.
- **If the taker fee is measured later (P0-E2):** in the lab the cost is linear in the fee, and a verdict already needs the same sign at 0% and at 0.25%. So any measured fee between them changes nothing. A measured fee above 0.25% closes the lab's record. In the gate the fee is fixed for the life of the record; a measured fee is shown beside it. In the lost-money account the row "fee" always shows what was really charged.

### 2.5 Error budget and register

| | α | trials added to the register |
|---|---|---|
| lab | 5% for LAB-1 and LAB-2 together, 2.5% each | F-EXEC: 7 (two tests, three price-list rules, two readings of LAB-S). 25 (P2 l.334) + 7 = 32; the deflated bar is t 3.75 (formula of `app/trials.py` `dsr`) |
| updating gate | 2.5% for U1 | F-SLEEVE: 3 (U1, the gate's own record, "updating against always buying"). 129 + 3 = 132; the bar 4.27 is printed only, because U1 is judged by an e-process |
| lost-money account | none | one line of kind `proposal` or `test` for each proposal and each check it starts, family `lost`, written before the first look of that check |

LAB-P is `retest_of` B5.1 and TF-EXEC-W, `seen` = true. LAB-1 is the first run of V0.06 test 9. GATE-U1 is `retest_of` HV2, `seen` = true. The bot's own register gets its own families (`harvest_gate_u`, `lost`), so that rule G1's count does not change by one digit.

### 2.6 False proposals a year, the whole chain

| source | false proposals when nothing is there |
|---|---|
| lab, both tests | 0.0% to 0.6% for each test and year in synthetic days (SET, 1,500 records a cell); the nominal ceiling is 2.5% each |
| updating gate U1 | 0 of 600 worlds without skill and 1 of 600 at exactly zero (SET, up to seven years each); DES: 3 of 600 in four years, about 0.13% a year |
| lost-money account | 0 by construction for luck: no price enters a bar. It counts faults that really happened |
| rule G1 (V0.11, not part of this plan) | 5% by its rule, 14.8% in a market that rises like V7's (P2 l.356). **G1 is the weak one** |

U1 and G1's two comparisons ask the owner nearly the same thing ("drop the price line"). Together they have at most 7.5% if each keeps its level.

### 2.7 Harm

- The lab and the lost-money account move no money and need no harm bound. The lab stops a policy at "dearer".
- The gate shuts itself at the programme's harm bound (P2 l.352), section 6.
- Any real change that ever follows a proposal goes back at once, without a click, if that lowers risk.

### 2.8 Consequences

- **No outcome of this file changes a live parameter.** A win is a card. The owner clicks, 24 hours pass, everything is checked again. One click goes back.
- P2 2.12 says that before stage L3 a proposal may only lower risk or tighten. Three cases:
  - repairs of the lost-money account tighten or change no setting: allowed;
  - a new resting rule of the lab changes neither the target, nor the size, nor the wait, nor a limit. It is neither looser nor tighter. It is **the one listed exception** of this plan and needs the owner's decision W7;
  - U1 would open a gate. **This plan creates no way to do that.** A win of U1 is an information card. A real use needs a later version, a later plan and the owner's click.
- A thing that failed before is not tested again under a new name (P2 2.9 and section 10). Section 7 lists where this bit.

### 2.9 Export

Only pass/fail, counts, minutes and bp leave the computer, and only what the owner's approved list O15 names (P2 l.727). The rows of the lost-money account are not in that list. They stay on the computer unless the owner adds them (W2). Telegram gets percent of the account, never amounts.

### 2.10 Load

All new shadow work of this plan inside one money step has **one common budget: 1 millisecond at the 99th percentile over 1,000 steps**, measured on the owner's computer with the twins, the trio and all new parts running. The switches are `off` at the first install. They go to `shadow` only after that measurement. A later run over the budget switches the new parts off for the day, with a line on the health page.

## 3. What must be known before the hash, and how it enters

These are rules. The answers may be filled in, the rules may not be changed after the answers are known.

| id | what | who gives it | how it enters |
|---|---|---|---|
| K1 | DX-EX, item "scatter": the day-to-day scatter of the paired difference "rest 60 minutes, then cross" less "rest 4 hours, then cross", averaged over buys and sells, for the fit and the held window | P2 batch DX-EX, **if** its owner session prints it (it is not in the registered text; asked for in W6) | S = the larger of the two windows. S ≤ 5 bp: plan as written. 5 < S ≤ 8: plan as written, and the page's expected month is taken from the row "8" of LAB's table. S > 8: the first look moves from 84 to 168 valid days, still at most eleven looks, the calendar end moves from 540 to 720 days. Nothing else changes. Not printed: plan as written |
| K2 | DX-EX, all other numbers (fill curves, waits, markouts, drift, spread) | the same | **They enter nowhere.** They never choose a policy, a wait, the main judge or a bar. If its two fill rules disagree, nothing changes: the lab needs all three judges anyway. The table is shown beside LAB-P as "history" |
| K3 | DX-HV: fills per day at 20 lots | P2 batch DX-HV | D = expected days with a fill in 364 days. If DX-HV prints only fills per day f, D = 364 × (1 − e^(−f)), which is an upper limit. D ≥ 60: plan as written. 30 ≤ D < 60: plan as written, and the page's expected month of "ready" is 364 × 30 / D days, at least 168. D < 30: the gate could never be ready; GATE-U is kept as a description and U1 is not started. Not run: D = 78, the gate design's count from V0.12's run. That count is not printed in a committed file; what is committed is 1,043 fills in 2,899 days at 20 lots, 131 a year (`out/HV/HV_lots.csv`, arithmetic) |
| K4 | DX-HV, all other numbers (times to the target, share of lots closed, lots open) | the same | They enter nowhere |
| K5 | the waiting time no longer changes by itself | a test on the final V0.11 tree: `exec_apply` with a study result of t = −5 changes nothing | Not passed: the lab's record may not start. **State on 2026-12-25 00:28 UTC: not passed.** `app/engine.py` l.3776-3788 still calls `set_exec_auto`, and `execlearn.events_from_v7` l.43-49 still places decisions a day late |
| K6 | the recordings on the computer | build step 0, counts and dates only | At least 18 valid hours on more than half of the last 28 days: the lab starts. Fewer: the recorder is repaired first |
| K7 | the bot's own finished resting orders at the best price | step 0 | Any number: the lab starts. Under the need of LAB-J: "not checked yet", no proposal |
| K8 | when the on-chain value of the day normally arrives | step 0, minutes only | On more than half of the days after 00:05 UTC: "data not there yet" becomes a row of its own, it is not a fault, and the proposal of LOST for late data is dropped. Otherwise as written |
| K9 | the closing of the lost-money account on seven real days | build batch B6 | Any day over the daily limit: the cause is found first. The limit is not raised. Records start after seven closed days |
| K10 | the two cut points of the size forecast | one run of the frozen function `magnitude.walk(…, h=1, cal=True)` over 2018-01-01 to 2025-12-08 | the 1/3 and 2/3 points of the forecast itself (field `p`), written into LAB-S before the hash. No outcome is read |
| K11 | the state of the trio (gated, buy, soft) on the computer | step 0, counts and dates | It enters nowhere. This plan's gate has its own pair of ladders |
| K12 | load | section 2.10 | over the budget: the switch stays `off`, the record does not start |

If DX-EX or DX-HV have not run when the owner wants the hash, the defaults above apply and the hash does not wait.

---

## 4. Batch LAB: the shadow execution lab

### LAB The question, the moments and the data

**Question.** For the same small order at the same moment on CEX.IO's book, what does each fixed rule cost, and is one of two untested variants cheaper than today's rule?

**Moments.** Every hour at hh:05:00 UTC, a buy and a sell together, for all six rules. Size: the exchange's minimum order. The core's real decisions (their side, the wait in force, which core was in force) go to a table of their own, never into the average.

**Data.** The bot's recorder: the book about every 15 seconds with the best five levels, CEX.IO's trades by exchange second. Day D is computed when day D+1 is closed.

**The six rules, word for word**

| id | rule | role |
|---|---|---|
| `today` | Rest at the bid (one tick above it when the spread is wider than two ticks); after 15 minutes move to the new best price if no longer at it, after 6 moves only every 60 minutes; cross after 4 hours. Sell mirrored. | reference |
| `now` | Cross at the first book row after the start. No waiting. | price list |
| `w15` | Like `today`, but cross after 15 minutes. | price list |
| `w60` | Like `today`, but cross after 60 minutes. | price list |
| `inside_peg` | Like `today`, but the price is this: when the spread is one tick, the best price. When it is wider, one tick inside the spread, moving to the middle as the 4 hours run out, **but never above the mean of Binance and Bitstamp less 1 bp**. Sell mirrored. | LAB-1 |
| `r5` | Like `today`, but move after 5 minutes; after 6 moves every 20 minutes. | LAB-2 |

- "Cross" = the first book row at least 5 seconds after the moment, through the recorded levels, plus the taker fee. No such row within 5 minutes: the hour is invalid for all rules.
- "Today's rule" is the configured rule (4 hours, 15 minutes). When the market-state part of the bot is enforced, it moves after 10 minutes in a turbulent market and after 5 in a crash or a dislocated one (`app/statemachine.py` l.28-30). The state table and its switch are part of the record key. Hours in which the live rule would not be 15 minutes carry a mark.

**When a virtual order is filled.** Three judges, always all three:

| judge | a buy resting at p is filled when, at least 5 seconds after it was placed and before it was moved |
|---|---|
| main | a trade second has a low **below** p with seller volume, or a book row has its best ask below p |
| kinder | the main judge says so, or the queue rule of `app/replayvenue.py` says so |
| harsher | the price passes p by 0.05% |

A trade at exactly p does not count for the main judge. The bot's own real orders are taken out of the recorded queue; an hour in which one stood at the best price is left out of the average.

**Valid hour:** a book row within 30 seconds of the start, no hole over 5 minutes in the 4 hours, none over 60 seconds in the first 30 minutes, both sides computed for all six rules. **Valid day:** at least 18 valid hours.

**Primary number.** cost = side × (average price paid − mid at the moment) / mid, in bp, plus the fee, the unfilled rest closed by the rule. Difference = cost(rule) − cost(`today`). The day's value is the average over both sides and all valid hours that started on that UTC day.

**Six series** for each test: three judges × two taker fees. The main series is the main judge at 0.25%.

**The error.** mean m, n valid days in order, K = the whole part of 0.30 n (at least 1), V = γ0 + 2 Σ (1 − k/(K+1)) γk for k = 1..K with divisor n, error = √(V/n), t = m / error.

**Looks.** The first grid date with at least 84 valid days, then every 28 days, **at most eleven looks**, and never after 364 valid days or 540 calendar days from the start. A test stops at its first verdict.

**Outcomes, read in this order at each look**

| outcome | condition | what follows |
|---|---|---|
| no difference that matters | in **all six** series m ± 5.0 × error lies inside ±2 bp | a full result. Today's rule stays. The question is closed |
| cheaper | main series: t ≤ −5.0 and the plain daily t ≤ −3.75; and all six means below 0 | "proven on paper". A proposal needs the list below |
| dearer | main series: t ≥ +5.0; and all six means above 0 | closed |
| depends on the judge | at the last look the main series alone would give one of the three, the six do not agree | closed, shown as such |
| not decided | anything else at the last look | closed |

**A proposal needs, besides "cheaper", all of these**
1. LAB-J is passed for orders at the best price;
2. the estimate for a real decision (LAB-D) does not turn against the rule on any of its four paths;
3. the self-test holds: `today` on odd hours against `today` on even hours (odd and even swapped every day) has never reached |t| 5. If it does, every verdict is held back;
4. for each recorded hour the count "orders the bot really sent, plus what this rule would have added" never passed 12, the bot's stop for new buys (`kill_orders_h`), and refusals counted the same way never reached 5 in 30 minutes;
5. the owner's decision W7 allows this kind of proposal.

If both rules pass, one card with the better one. The pair together was not tested.

**A blinded reading.** After 28 valid days the page prints the scatter of the daily differences, without mean or sign, and from it the expected month.

**How long it takes** (SET, synthetic days, the rule above with its first two conditions for "cheaper"; valid days until 80% of the records decide, then the share decided in 364 days)

| scatter of a day | days alike (corr.) | truth: no difference | 2 bp | 3 bp | 5 bp | 10 bp | false "cheaper" |
|---|---|---|---|---|---|---|---|
| 1.5 bp | 0 | 84, 100% | 84, 100% | 84, 100% | 84 | 84 | 0.00% |
| 3 | 0 | 84, 100% | 84, 100% | 84, 100% | 84 | 84 | 0.00% |
| 5 | 0 | 224, 98% | 168, 99% | 84, 100% | 84 | 84 | 0.07% |
| 8 | 0 | never, 63% | never, 75% | 196, 98% | 84 | 84 | 0.00% |
| 12 | 0 | never, 15% | never, 24% | never, 74% | 168, 99% | 84 | 0.07% |
| 3 | 0.3 | 140, 100% | 112, 100% | 84, 100% | 84 | 84 | 0.13% |
| 5 | 0.3 | 364, 81% | 280, 91% | 140, 100% | 84 | 84 | 0.40% |
| 8 | 0.3 | never, 25% | never, 53% | 308, 88% | 140, 100% | 84 | 0.33% |
| 12 | 0.3 | never, 2% | never, 21% | never, 52% | 252, 93% | 84 | 0.60% |

The table is for one series. A real verdict needs six, so it can only be slower. In whole synthetic markets the scatter was 0.1 to 1.9 bp for `inside_peg` and 1.5 to 2.2 bp for `r5` (SET). There, both tests ended as "no difference that matters" at 84 days in 24 of 24 records each. Real markets are rougher. DX-EX (K1) and the reading after 28 days show the truth.

**Harm bound:** none needed; no money moves.

### LAB-1 `inside_peg` against `today`

- **Why in.** V0.06 test 9, registered and never run (`research_V0.06/PREREG.md` l.36). Its path is "the replay venue on the user's recordings, then order against order". This is the first half.
- **Kinship, said plainly.** Its cap makes it, in part, a rule "wait until CEX.IO is cheap against the others". The basis window of B5.6 rested on the same idea, failed, and is final. Test 9 is older, was fixed before, and was never run, so it is allowed. It may not be changed into a wider basis rule afterwards. The Binance price is in USDT, so a move of USDT moves the cap.
- **What it really does.** In `livebot._quote_alt` the cap acts only when the spread is wider than one tick. The committed median half-spread is 0.01 bp (B5 l.262). That is one or two ticks, and the difference matters. In synthetic markets where the narrow spread is one tick, 0% to 7% of its orders started below the best price and the day's scatter was 0.14 to 0.45 bp. Where it is two ticks, 50% to 65% did, and the scatter was 0.85 to 1.87 bp (SET). So this test may end as "no difference" simply because the two orders are the same most of the time. That is a true answer.
- **Printed at every look:** the share of orders that started under the cap, and the share of moments with a one-tick spread.
- **Family** F-EXEC, one-sided 2.5%. **Effect of interest** 2 bp (P2 2.8 rule c).

### LAB-2 `r5` against `today`

- **Why in.** The 15-minute step was never tested. The bot already uses 10 and 5 minutes in two market states when that part is enforced, also untested.
- **Weak side.** It sends up to 8 orders in its first hour (arithmetic). The bot stops new buys above 12 orders an hour, counted over all its parts. Condition 4 above covers this.
- **Family** F-EXEC, one-sided 2.5%. **Effect of interest** 2 bp.

### LAB-P Price list: `now`, `w15`, `w60`

Shown from the first look on, with intervals from blocks of 28 days. No test, no verdict, no proposal, whatever they show. "At once" failed in B5.1 and is final (B5 l.101; P2 l.972-977). Crossing after 15 or 60 minutes was seen and not selected (TF-EXEC-W). With a 0.25% fee their differences follow the wildness of the weeks, and the test rule gave false alarms in 8% to 25% of synthetic runs (DES). If the taker fee is measured at 0%, the fee regime has changed, and the owner may order the paired test (P2's item E5) anew under its own plan (P2 l.733).

### LAB-D The estimate for a real decision

Two lines, never one: the hourly cost (measured), and the drift part. For the drift part the same recorded hour is replayed with a path added to every quote and trade, in the direction of the order. Four paths, straight between the points:

| path | 5 min | 15 min | 60 min | 240 min |
|---|---|---|---|---|
| centre (B5 l.217-220) | 0.98 | 3.55 | 2.55 | 27.25 |
| lower limits | −3.08 | −3.74 | −7.81 | 2.42 |
| upper limits | 4.72 | 10.63 | 13.24 | 53.00 |
| few large moves | 0.9 × (no path) + 0.1 × (ten times the centre path) | | | |

- The centre path makes waiting look cheaper than it was, because the real average comes from a few large moves (at 24 hours the median is 29 bp, the mean 90). In a synthetic market the drift cost `today` 0.83 bp and `r5` 0.52 on the centre path, and 2.13 and 1.20 on the fourth (SET). So the card calls the drift part a lower estimate.
- For `inside_peg` the drift part was 0.81 to 1.28 bp against 0.79 to 0.86 for `today` (SET). It is not better on decisions.
- The words on the card: "the drift part comes from 144 decisions of 2016 to 2025 that were already looked at". The sum is shown as an estimate with a range. It can stop a proposal. It can never make one.

### LAB-J The check of the judge

- Every finished real resting order of the bot is replayed through the three judges with its own price, side and life.
- **Only orders within 2 ticks of the best price count for a proposal.** Each order counts from its placement to its fill or its cancel, so one decision whose price was moved gives several. Pass: at least 30 such orders from at least 20 different decisions, at least 10 of the orders not filled, and the share "judged filled, really not filled" has a 95% upper limit of at most 10%: 0 of 30, or 1 of 46 (arithmetic, binomial).
- Orders further away (mostly the harvest's) are a separate table: "did the price come through". It opens nothing.
- Fewer than 30: "not checked yet". The record goes on. No proposal.
- Failed: the harsher judge becomes the main one in a **new** record with a new hash. The old rows are not read again with the better rule.
- **How long.** The core decides about 14 times a year. So 20 decisions take about a year and a half, and longer if few orders stay unfilled. **A proposal from this lab is unlikely soon, even after a win.**
- The rows of replayed orders are written once and shared with the twins and with TWF. TWF keeps its own question, slot and verdict (P2 l.684-690).

### LAB-S The size forecast (improvement 2)

- Each day belongs to the calm, middle or wild third by the forecast `mag_1d_cal` that was made **before** that day. Cut points: K10.
- One reading, once, at the last look: (`w15` − `today`) on wild days less the same on calm days; `w60` beside it. Interval from blocks of 28 days. No test, no rule, no proposal.
- "Wait less on wild days" would choose a mechanism by the state of the market. P2 section 10 excludes that. It would need its own plan on later days.
- The forecast sets no distance of an order (V0.05 test 4 failed: 6 to 66 bp dearer, `research_V0.05/RESULTS.md` l.50-53) and no target of the harvest (section 7).

---

## 5. Batch LOST: the weekly lost-money account

### LOST The question and the comparison

**Question.** Every week: how much more or less did the real account make than the core's own path **on the same money**, and through which cause? Every 28 days: does a fault that can be repaired keep coming back?

This is bookkeeping, not a hypothesis. It has no α. What is registered here is the split, fixed before the first day, and the two bars.

**Two paths**

- *Real*: the account's value as the exchange reports it, without deposits and withdrawals.
- *Paper core*: the target that the live bot follows (V7ns; C9b-Mayer only on days without on-chain data; the day's record names which), traded at the middle of CEX.IO's book, no fee, no wait, no minimum. It carries its own share of coins from day to day, and each account day starts from the **real** value of that moment. It looks at 00:05:00 UTC and then **at every look of the real core**; if the real core does not look for 60 minutes, it looks once an hour. It trades only when the gap is at least 2% of the money (V7's band).
- The mirror twin is not a side of this account. It is late, blocked and switched off together with the real account, so it would show zero on the days when money was lost.

lost of a day = paper coins × price change, summed over the day's intervals, less (closing value − opening value − deposits + withdrawals). A minus sign means the real account did better.

**Definitions that the designs left open, now fixed**

| case | rule |
|---|---|
| the core still has an old target | its rung is the coins that the old target gave, drifting. It is not "old target × today's money" |
| the computer was off | the paper core's daily targets are the frozen engine's own targets for those days, computed at the restart from the bars, marked "from bars". Prices for 00:05 come from the bot's 5-minute bar |
| hand sale with an unreadable price | the interval is "not measured". Nothing is guessed |
| deposit in bitcoin | valued at the middle of the book when first seen, booked as a deposit |
| deposit during a move | 0 at the moment of the deposit. What is not invested yet goes to the normal rows with the tag "deposit" |
| a fill inside an interval | the interval is cut at the fill, with the **middle of the book** at that time |
| fills after a crash | rebuilt from the journal and `orders_life` when the day is closed, not from memory |

**The thirteen rows**

| block | rows |
|---|---|
| A. repair and friction | missed decision, late decision, gate or cap, minimum order, waiting, fault, fill price, fee |
| B. your choices | harvest instead of core, your settings, other modules, hand trades |
| C | not explained |

plus a count of hours that were not measured.

**The ladder of coins, always in this order:** paper core on the whole account → without the harvest's money (*harvest*) → without money over the owner's cap and in foreign orders (*settings*) → times dial and conservative scale (*settings*) → with the target that the core had really taken (*missed* or *late*) → the coins that it really holds. The last gap is split by these rules, top to bottom, each taking only what is left:

1. coins moved by hand, not sized since → *hand*;
2. an open core order younger than the wait in force at its start → *waiting*;
3. an open core order older than that wait → *settings* if the owner's "limit only" is on, else the code that held it (rule 4), else *fault* with its reason;
4. the core's sizing says blocked or cut, with a code → by the code's one layer in `gapaudit.GATES`: user → *settings*; data and exchange → *fault*, except `core_gap_small` and `core_min_flip` → *minimum*; all others → *gate*;
5. the paper core and the real core are both inside the band of the same target, or the real core's next look is not due yet, or the rest is at most the larger of 1.65 × the exchange minimum, 2% of the core's money and 10 dollars → *minimum*;
6. anything else → *not explained* (`no_reason`).

**Not explained has two parts.** `no_reason` from rule 6, and `books`: the change of the exchange's balance less the order log. `books` is computed **by a second function that knows nothing of the ladder**. The closing test compares the two. The sum always closes; the split is only as good as the bot's own records.

**Missed or late**

- due = 00:05 UTC. taken = the moment the core took **the day's own value**. Before the next 00:05: *late*. Not by then: *missed*, until a newer target is taken.
- A day on which the core first took a stand-in value (late on-chain data) has a second clock: *arrived* = the first plan that carried the day's own value. The reason is `data_late`, only when the own value is **lower** (sales only). What counts for the bar is only the part that a repair can save: list(taken) − list(arrived).
- One reason each, first match wins: owner (goes to *settings*, does not count below), computer off, no exchange, late data, late plan, unknown. "Unknown" goes to *not explained*.

**Two numbers for each cause.** *What happened*: the exact money. *What it costs on average*: the delay, priced by one fixed list from B5.4 (B5 l.217-222, 144 decisions, seen data):

| hours after 00:05 | 0 to 1 | 4 | 12 | 24 and more |
|---|---|---|---|---|
| bp | 0 | 27.25 | 65.74 | 90.48 |

straight between. After 24 hours "at least, not measured further". The 95% range of a missed day is 18 to 166 bp. Luck = what happened − the average cost.

**The light "the account closes".** A day is open when |not explained| is over the larger of 2 bp and 5 cents. Over the last **28** days: green when at most 1 day is open and the sum is within 10 bp. These limits are fixed numbers. They are not compared with the money of a cause.

### LOST-A Bar on the daily clock

- For each of the last **182** days take the list at that day's delay (for late data the repairable part). Add the days with the same reason. Divide by 182, always, also when the record is shorter.
- **Bar: more than 3 bp, from at least 2 separate episodes.** Days in a row are one episode.
- In days: 7 missed days in 182; 9 at 12 hours; 12 at 8 hours; 21 at 4 hours; 61 at 2 hours; never at up to 1 hour (arithmetic).
- **Why 3 bp:** it is DX-EL's number, registered before (P2 l.665). It means 0.18 points a year. LOST-A is new. DX-EL itself stays as registered and gives its own export.

### LOST-B Bar on the real trades

- For each core trade of the last 182 days: list(delay of its last fill), less list(wait in force) when the order was resting inside its wait, never below 0. Only *missed*, *late* and *fault*. Add by reason, divide by the number of trades or by 7, whichever is larger.
- **Bar: more than 3 bp, from at least 2 trades.** This is DX-EL with two stricter conditions.

**Conditions for both bars:** the light is green; at least 28 days recorded; read only on a grid date; no other proposal of this account is open; among several the larger average cost first; a refused proposal comes back only when its sum has doubled. **No price enters a bar.** That is why luck cannot make a proposal.

**What each cause may propose, direction fixed now**

| cause | proposal | check that follows |
|---|---|---|
| computer off at 00:05 | three things to do in Windows. No setting of the bot | T-clock: no new episode in 12 weeks |
| late data, own value lower | `enforce.late_target` from shadow to on: sell at once. It can only sell earlier | T-late: hours saved × the list, at least 2 days; no verdict on money |
| late plan, no exchange | a repair task | T-path: the repaired path beside the old one for 28 days; under 60 minutes on every day and the same target on every day |
| fault, any reason | a repair task | T-replay: the recorded episodes end inside the wait plus 15 minutes, and 28 healthy days do not differ in one order |
| all other rows | **never** | none |

So only three of thirteen rows can become a proposal. If the largest row is the owner's choice, the page says that it is a choice.

**How often it speaks** (SET, 4,000 synthetic records of two years, every condition above inside)

| what is wrong | cost, points a year | proposal in year 1 | within 2 years | middle month of the first |
|---|---|---|---|---|
| nothing, or 1 missed day a year | 0 to 0.01 | 0.0% | 0.0% | |
| 3 missed days a year | 0.04 | 0.3% | 0.7% | |
| 6 | 0.09 | 10% | 23% | 13 |
| 12 | 0.17 | 72% | 94% | 7 |
| 18 | 0.26 | 98% | 100% | 5 |
| 26 | 0.38 | 100% | 100% | 4 |
| 4 hours late on 12 days a year | 0.05 | 0.0% | 0.0% | |
| 4 hours late on 52 days a year | 0.23 | 99% | 100% | 6 |
| 5% of the real trades missed | 0.27 | 13% | 26% | 13 |
| 10% | 0.53 | 34% | 59% | 11 |
| 20% | 1.06 | 70% | 92% | 7 |

A perfect bot kept the light green in every synthetic year (SET: 0.0% open days at targets of 25%, 50% and 75% and a yearly volatility of 50% and 80%). With the first rule, a paper core that looked only at 00:05, the light would have been red on 20% to 96% of the days.

**What money can never show here.** To prove from real money that a missed day costs 90 bp takes about 154 missed days; for 4 hours about 200 late trades (arithmetic from B5's ranges). The account is a memory, not a proof. A single missed decision is reported at once by the alarm that exists (`app/slo.py`).

**Stopping.** The weekly account has no end. The bars are read as long as the switch is on. A year without a proposal is a full result: "no fault came back".

**Harm bound:** none; no money moves.

---

## 6. Batch GATE: the updating harvest gate

### GATE-U The record, the number and the states

**Question.** Today's gate is a price line: under about 68,583 dollars it stops the harvest's buys, above 88,918 it has "no answer" and lets them through. The numbers follow from the formula in `app/registry.py` l.274-286 on the committed `research_8.1/r3.json` (arithmetic, confirmed by the attack). It never learns. What would a gate do that looks at the harvest's own fills of the last year?

**It is the loosening of a burden, said plainly.** Today: no proof that it earns, no buying. Here: no sign of harm, buying goes on. Statistics cannot choose between the two. The owner does (W3). It runs on paper only.

**The ladders.** Three new paper ladders, 20 lots each, 10,000 paper dollars, the bot's own `hvgate.step`, the same live steps, the same k, m, widening and entry condition as the plan of the day, trade-through 0.05%, maker as measured, taker 0.25%:

| name | gate | starts |
|---|---|---|
| `ref` | none, always buys | the day after the hash |
| `line20` | today's price line | the day after the hash |
| `updating` | the states below | when the gate is ready for the first time, as a copy of `line20` |

The trio of V0.11 (gated, buy, soft) and rule G1 are not touched. The trio has about 4 to 7 lots on its small paper budget. With so few lots the two gates would differ on 1 to 12 days a year (attack), so it cannot carry this comparison.

**Daily row.** In the first step of a UTC day, one instant and one price for all: `{day, t, mid, line: [steps, steps closed], state, fees, for each of the six ladders: value, coins, buys, sells, taker dollars, fx}`. HVG reads `buy`, `soft` and `gated` from it.

**The number.** For a ladder with value V, coins B and price p:

x_d = (V_d − V_{d−1} − B_{d−1} × (p_d − p_{d−1})) / V_{d−1}

This equals what the day's buys and sells were worth at the end of the same day, after fees. A day without a fill gives 0. A fall of the lots it holds gives 0.

**What x does not say.** It answers "were the fills good or bad by the end of the day". **It does not say whether the harvest works.** The harvest earns or loses by holding lots for days and weeks, and x takes that out. In synthetic markets with long trends the harvest lost 14 to 16 points a year against a constant share of bitcoin of the same average size, while x showed −1.7 and −1.2 and the gate was shut on only 15% and 7% of the dates. In a market that swings back, the harvest earned +7.4 while x showed −2.4 (SET, attack's worlds). So:
- the page calls x "were the fills good or bad by the end of the day";
- beside it, **without a verdict**, stands the ladder against a constant share of the same average size;
- a win of U1 is never described as a proof that the harvest helps.

**Blocks and window.** Blocks are the 28 days between grid dates. A block counts with at least 20 daily rows. The window is the last 13 blocks. A day matters when |x| ≥ 2e-5 (P2 l.831).

**States, read only on a grid date.** m and s = mean and standard error of the valid block sums, in points a year. q = the 95% point of the t distribution with (blocks − 1) degrees of freedom (2.015 for 6 blocks, 1.782 for 13).

| state | when | what `updating` does |
|---|---|---|
| not ready | not shut, and one of: fewer than 6 valid blocks, fewer than 30 days that matter in the window, the last row older than 36 hours | what today's price line says |
| open | ready, and not shut | buys |
| shut | ready, and m + q·s < −1 | no buys. Open lots keep their sales |
| from shut to open | **only when the record is ready again AND m ≥ −1** | |

A shut gate with a thin record stays shut, and the page says why. The owner may end a closure with a click; silence may not. The state can change at most once in 28 days.

**How it behaves** (SET, 300 paths of seven years in two synthetic worlds; the numbers are world 1 / world 2)

| truth after costs, points a year | shuts a year | share of the time shut | closures that opened again within 12 / 24 months |
|---|---|---|---|
| 0 | 0.015 / 0.018 | 1% / 2% | 74% / 73% and 81% / 91% |
| −2 | 0.050 / 0.076 | 6% / 13% | 48% / 39% and 73% / 63% |
| −5 | 0.200 / 0.211 | 38% / 63% | 20% / 12% and 44% / 29% |
| −10 | 0.180 / 0.162 | 92% / 97% | 1% / 0% and 5% / 3% |
| −20 | 0.152 / 0.153 | 99% / 100% | none |

The designers' first rule let a thin record end a closure. In their own runs 28%, 35%, 46% and 44% of the closures ended that way in one world and 11%, 26%, 32% and 20% in the other, at a harm of −2, −5, −10 and −20, while the harm went on. That way is closed now.

**How fast it sees harm that starts after two healthy years** (SET): −5 points a year: 18% to 23% within 12 months, 35% to 38% within 24. −10: 53% to 64% and 67% to 89%. −20: 62% to 89% and 72% to 95%. The designers' runs: 28% to 51% for −5 within 12 months. So **a loss of 5 points a year is seen within a year in one case out of two to five.**

**It is not a protection against a fall.** A full ladder does not trade, so x is 0 and the gate has nothing to say (DES, paper ladder, the harvest's own money):

| fall of bitcoin in a year | always buy | today's price line | this gate |
|---|---|---|---|
| −70% | −53% | −20% | −49% |
| −79% | −57% | −15% | −53% |
| −82% | −68% | −30% | −63% |
| −87% | −66% | −17% | −65% |

It loses 29 to 48 points more than today's line. The paper line keeps its cash. In the real account the cash of a harvest that is closed for 24 hours goes to the core and buys bitcoin there (`_hv_release`). So today's real line protects less than this table shows. The sentence stands on the card.

**This gate must not be repaired into a crash stop.** That is B3.4: failed, final.

### GATE-U1 The updating gate against today's price line

- **Why in, and kinship.** While it is ready and open, `updating` buys like `ref`. So U1 is close to HVG-buy ("buy against gated"), which P2 keeps as a description. It is a repeat of HV2 on new days with a new record. The owner's session allowed it on 2026-12-24 with a name and an error budget of its own.
- **Number.** m_d = x(`updating`) − x(`line20`): the difference with the bitcoin share taken out. The raw difference is shown in two lines that add up: "from holding more bitcoin" and "from the fills".
- **Test.** `seqtest.judge` (valid at every look), r = 0.1, one-sided α 0.025, against 0. Only on a grid date, with at least 28 days and at least 30 days on which |m| ≥ 2e-5, counted from the day after `updating` started.
- **Outcomes**

| outcome | condition | what follows |
|---|---|---|
| ahead | m > 0, e ≥ 40, and the gate is ready and open that day | an information card. **Read together with "updating against `ref`"**: when that is within its own range of 0, the card says "the win belongs to the open line, not to the updating gate" |
| behind | the reversed test passes | the shadow ends: "today's line is better" |
| not decided | 26 grid dates after the first allowed reading | the table stays, the test is over |
| never read | the two ladders differ on fewer than 30 days | shown as such. If the price stays above the line this is certain |

- **Power** (SET, 150 paths a cell, two worlds, the line at 1.25 times the first price; share "ahead" within 12 / 24 / 48 months after ready)

| true advantage of the fills, points a year | world 1 | world 2 |
|---|---|---|
| none (no skill), and exactly 0 | 0 / 0 / 0% | 0 to 0.7% |
| 2 | 0 / 0 / 0% | 2 / 2 / 3% |
| 5 | 1 / 3 / 3% | 7 / 9 / 11% |
| 10 | 7 / 11 / 11% | 23 / 31 / 31% |
| 20 | 23 / 29 / 29% | 39 / 47 / 50% |

  The first reading came 6 to 16 months after "ready" in the middle case, and **never** in 15% to 66% of the paths. "Behind" never fired. By P2's label rule (power 0.8) this record is **descriptive in all but name**: its α is reserved so that a lucky path cannot speak more often than 2.5%.
- **What history says, all readings** (R12 l.34-42, `out/HV/HV_estimates.csv`): the harvest's own fills +1.2 points a year (−1.8 to +4.2; with the size correction −15.9 to +5.8), of which 2018-2021 +2.1 and 2022-2025 +0.3. Matched at every 5-minute bar: −0.3 (−1.1 to +0.5). At a 0.25% fee: −0.5 (−3.3 to +2.3). Without 2021: −0.5. **No gain is known. The estimates run from −0.5 to +1.2.** The daily match is used here because it can be computed from one row a day. It scatters about four times as much as the bar-level match (standard error 1.62 against 0.43).
- **Stopping.** U1 ends at its first verdict or after 26 readings. The record GATE-U goes on as a display until the owner switches it off or its key changes.
- **Harm bound.** On paper: none needed. For a later real use the text of the gate design stands as a proposal for that later plan, not of this one: never more than a quarter of the harvest's money in lots that today's line would have stopped; back to today's line at once when the gate shuts, when the one-sided 95% upper bound of m since the click is under −1 point a year from the 6th block, when `monitors.HarmE` on −m reaches 20, or when the record is broken.

---

## 7. Forbidden, and not selected

**Forbidden for every record of this plan**

- to change an order, a wait, a price, a size, a gate, a budget or a switch by itself;
- to use days before the hash, bars in place of live steps for the gate, or the sealed year;
- to show a difference between two grid dates, or to read a test on another day;
- to change a bar, a judge, a window or a limit after the first day. A change is a new record;
- to add the drift part to a test, or to feed `exec_study` or `exec_apply` with the lab;
- to propose "at once" or a shorter wait, to open a gate, to take money out of the harvest, or to deposit more;
- to call a win of U1 a proof that the harvest helps.

**Where an idea fell under "not again under a new name"**

| idea | what happened before | here |
|---|---|---|
| trade at once instead of waiting | B5.1 failed, final | price list only |
| cross after a shorter wait | TF-EXEC-W seen, not selected | price list only |
| order distance from the size forecast | V0.05 test 4 failed | left out |
| resting 0.3% to 2% away | R35, 16 combinations failed | left out |
| **the harvest's target from the size forecast** | the target is already 2 × the 30-day volatility; another measure of the same size is only a changed lookback, and steps by volatility failed (R19, R57) | **left out: it would be a second try of something that failed** |
| stop the harvest after losses | B3.4 failed, final | the gate's number leaves the held lots out |
| gate from a direction forecast | R18x, R18e failed | no forecast in the gate |
| replay of the updating gate on history | HV2 had no power there | not asked |
| rounding of small orders, timing of deposits | D11.4, D1.1 failed | not proposed |
| paired test on real decisions (E5) | "do not run", 303 events at 14 a year | decisions are shown with their count |

## 8. What the owner decides

| id | decision | options | recommendation | blocks |
|---|---|---|---|---|
| W1 | the lost-money account proposes only repairs (missed, late, fault), not "the largest cause" as first worded | yes / the largest cause, whatever it is | **yes**: with the first wording a healthy bot sent 17 to 31 false proposals a year (DES) | LOST |
| W2 | the thirteen rows, in bp without amounts, in the export that is read here | yes / no | **no for now**; they are on the page anyway. Can be added with one click later | nothing |
| W3 | the gate turns the burden round: buying goes on unless harm shows | yes, on paper / no | **yes, on paper only** | GATE |
| W4 | today's price line stays, with an honest name: a protection in falls, not a test | keep and rename / remove | **keep and rename** | nothing |
| W5 | when the harvest is closed for 24 hours, its free cash | goes to the core as today / is kept aside (`enforce.hv_move_cash` on) | **keep it aside**: less bitcoin in a fall, and also less in a rise. It is the owner's choice of risk | nothing |
| W6 | ask DX-EX's owner session to print the scatter of the paired daily differences (K1) as a description, before DX-EX runs | yes / no | **yes**; without it the defaults apply | nothing |
| W7 | a new resting rule from the lab may be proposed although it is neither looser nor tighter (2.8) | yes / only after stage L3 | **yes**: target, size, wait and limits stay the same, and one click goes back | the lab's proposals, not its record |
| W8 | the error budget of 2.5: 5% for the lab, 2.5% for U1, none for the account | as written / one common 5% | **as written** | the hash |

Measuring the crossing fee is not a decision of this plan, but it is worth more than any win of the lab: if every trade crossed, 0.25% against 0% would be about 1.5 points a year (arithmetic, 25 bp × 5.9). P0-E2 does it at the next natural crossing.

## 9. What this plan cannot show

1. **Direction.** Nothing here forecasts where the price goes.
2. **The price after real decisions.** Only decisions can teach that, about 14 a year. A difference of 2 bp would need 303 of them, 21.6 years (P2 l.733).
3. **Whether the harvest should exist.** x does not see it, U1 does not prove it.
4. **What a protection saves.** A day on which a gate closes is not an average day, and 154 such days would be needed.
5. **Larger orders.** The lab uses the minimum order.
6. **A slow loss in lots that are held.** The gate is blind to it by construction.

## 10. Not known on 2026-12-25

1. The taker fee of the account.
2. The first day, the holes and the valid hours of the recordings; the number of own orders at the best price; the normal delay after 00:05; when on-chain data arrives; whether the price line is open now. Step 0 counts them.
3. The real scatter of the lab's daily differences. Every number here is from invented markets.
4. Whether the spread at narrow moments is one tick or two. LAB-1 depends on it.
5. The size of x without any skill on live steps. It was about −0.5 points a year on 5-minute bars at 0% fee and 2 bp a side (P2's L2 table; `HV_estimates.csv` l.2), and −0.4 to −3.9 in synthetic worlds with coarser steps and a 0.25% taker fee. If it is far below −1 on live steps, the gate will shut a harvest that has done nothing wrong but trade.
6. Whether the price list of LOST holds in the future. It is seen data with a wide range. If the drift is really zero, the repairs are harmless and useless.
7. The load of the new parts on the owner's computer.
8. What `inside_peg` and `r5` do to the queue in reality. A better quote can attract others.

## 11. Amendments

None. Every change after the hash is written here with its date, its reason, and what had been seen by then.

## 12. Review log

- 2026-12-24: three designs. 2026-12-25: one attack, verdict "needs changes", 28 issues (8 serious, 20 minor). All 28 taken, none refused; one of them (19, the lab's `inside_peg`) with a correction: the cap acts only when the spread is wider than one tick. Each issue, what was done and where it stands: `settled.json`.
- Still to come before the hash: an independent check of this text against the code of the final V0.11 tree, and of the numbers against the scripts.
