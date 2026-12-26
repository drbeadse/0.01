# Next programme after V0.11: "learn from every hour, not from a few trades a year" (owner's request 2026-12-24 about 22:00 UTC: "this direction is very important, one of the main goals of the system, the bot, trading, prediction and profit")

Approved by the owner on 2026-12-24 (about 22:00 UTC): the approved order goes on; a shadow test of an UPDATING harvest gate; and, in a second message, all four improvements (items 1 to 4 below), in addition to what was approved before. HVG belongs to item 4.
Everything here is design first: nothing touches real money, nothing runs on data before a registered plan that the owner approved, no change of V0.11's scope or date.

Measured facts that the design must start from (source in brackets):
- The core decides 144 times in 2016-01-01..2025-12-08, about 14 a year. After a decision the price moves in the trade's direction: 1 h +2.6 bp [-7.8, +13.2]; 4 h +27 [2, 53]; 12 h +66 [22, 113]; 24 h +90 [18, 166] (V0.11 B5.4). So: waiting up to an hour is not shown to cost, a missed decision of a day costs about 0.9%.
- A comparison of daily results needs a difference of about 10-11 points a year over S1+S2, 17-42 in a 24-month box, while +1 point a year matters (PREREG-2 line on L2, power.md 4.2, 5.2). So shadow variants judged by daily results cannot be told apart in a useful time.
- Harvest against core (V0.12 HV, 1,000 USD, 0% fee, exposure not matched): half the money in the harvest = 12-13 points a year less growth, largest fall smaller by 17 points (2018-2021) and by 2 (2022-2025). With exposure matched the harvest's own trading is +1.2 points a year, not distinguishable from 0.
- The live R3 gate rests on a stored record that never updates.
- Direction: no source passed. Size of the move: HAR holds, nothing improved it. Risk layers on the core driven by it failed (B4.1, B4.3).
- Bitstamp against CEX.IO: median lag 0 minutes; seconds: too few recorded days so far.
- Regime switching, re-choosing k and m, tranching of the decision hour, spread estimators: failed; not to be repeated (PREREG-2 section 10, V0.11 RESULTS).

Items to design (each: what is measured, on which data, unit count per month, power, bar, what it may change, what it can never change):
1. Execution lab in shadow on the owner's PC: at every hour (and at each real decision) virtual orders of a few fixed policies on the live CEX.IO book, same moment, same side for all (paired). Measure: cost against the mid at the decision, fill share, time to fill, cost of the unfilled rest. DX-EX gives the table and the variance for the power plan. A winner becomes a proposal only.
2. Where the size forecast may help: how long an order waits, how far the harvest's target lies, how wide the price collar is. Tested inside item 1 and the harvest replay, never as a direction or an exposure rule.
3. Weekly "lost money" account: every difference between the real account and its twin gets one cause (waiting, missed decision, late decision, gate, minimum order, fault, harvest instead of core, fee), in bp and dollars on the PC only. The largest cause becomes a proposal by itself (proposals.py), with the shadow test that would show the gain.
4. Updating harvest gate + HVG: shadow only.
5. Owner card: harvest against core split, with growth and largest fall side by side; no recommendation to raise risk by the program (PREREG-2 2.12).
6. New information instead of new rules: the owner's "BTC API" project when the material comes; seconds-level lead of other venues over CEX.IO from the PC's own recordings.

Answers of the owner's session to the inventory's open points (2026-12-24, 22:55 UTC), binding for the designs, the attack and the plan:
- exec_apply (the bot changes the real waiting time by itself): repaired in V0.11. The study gets the engine's own time (D 00:05 UTC) and only proposes; a wait set by an earlier version goes back to the configured one. So "today's rule" = the configured wait (4 h by default); the lab still records the wait in force at each real order.
- Fees: maker 0% is measured (balance-checked fills); the taker fee is NOT measured, the declared 0.25% holds for every decision, and results are also shown at 0%. A design may not rest on 0% taker. (Correction, 2026-12-25:) "not measured" was too strong. Two deliberate test orders of an earlier version crossed the market, the exchange reported no fee for either, and the balance around them fits a fee of zero (indirect). The bot's own rule (two crossing fills checked by the present code) is not met yet and the exchange still declares 0.25%, so 0.25% goes on binding and nothing in this design changes.
- "The core" = the target that the live bot follows (V7ns from the frozen engine; the C9b-Mayer fallback only on days without on-chain data). Each record names which of the two was in force.
- The updating gate: do not change rule G1's trio (gated, buy, soft) or its first look on 2027-01-10. The fourth ladder gets a record, a name and an error budget of its own, so the trio's power does not fall. It is built after V0.11, not into it.
- The sum of the lab's hourly cost and B5.4's drift after decisions may be shown to the owner as an estimate with its range; a proposal needs the lab's part to pass by itself and the drift part to be named as seen data (n = 144).
- The harvest target from the size forecast: if 2.9 forbids it, leave it out and say so in one sentence.
- The start of the PC's recordings, their holes and the number of own fills are read on the PC by the first build step, which reports only counts and dates; the plan says what happens when there are fewer than needed.
