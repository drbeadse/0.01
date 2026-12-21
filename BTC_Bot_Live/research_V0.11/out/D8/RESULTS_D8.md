# RESULTS_D8: order-path guards under injected faults (PREREG section 22)

Batch D8 of research_V0.11. The registered run (2026-12-17, 13:53-14:01 UTC, 492 s) computed all six entries in one run of `b_D8.py`. `b_D8_sim.py` runs the discrete-event harnesses and `b_D8_gap.py` runs the bot-copy scenarios.

D8.2 was then rerun in full after a harness-metric bug was fixed (D-D8-10; 14:06-14:08 UTC, 111 s). `guards_ref.py` was byte-identical in both runs (SHA-256 749d1cb6494ab0e9... and 749d1cb6494ab0e9...).

PREREG.md SHA-256 was 2b8d6648194dc2bf... before both runs and after both (2b8d6648194dc2bf..., 2b8d6648194dc2bf...). PREREG.md was not edited, and neither was lib.py.

**What is tested.** V0.11 has not shipped any of the six guards. The bot copy taken for this batch has a fixed daily order cap, max_order_usd, max_equity_usd and a write-ahead record before real orders. It has no plan-bounded check, no in-flight-inclusive exposure, no flow monitor, no intent-derived ids with a mandatory lookup-before-send, no plan-derived throttle and no headroom brake. The copy is `cache/botcopy`, copied 2026-12-17T13:20:47Z; its manifest hash is 0af75044d5f2a2f5... So, as PREREG section 14 requires, every entry runs on a reference implementation, `research_V0.11/guards_ref.py`, and this same test becomes the acceptance test of the V0.11 implementation. A pass or fail here is a verdict on the reference design under these harnesses. It does not say how the live bot behaves today.

Two kinds of entry appear below:
- **Engine replays.** D8.1, D8.3, D8.5 and D8.6 replay the real V7ns order stream (2014-01-01 to 2025-12-08) at 85, 250 and 1,000 USD and inject faults into it.
- **Synthetic harnesses.** D8.2 and D8.4 use synthetic price paths and a simulated-clock port of the bot's mock CEX.IO, `tests/mock_cex.py`.

**Global rule 2.12.** No guard may block or delay an exposure-reducing sell. Every guard therefore computes a verdict for every order:
- On a buy, a "deny" refuses the order.
- On a sell, a "deny" is an alert, and the sell still goes out.

Where an entry says injected faults must be "denied" or loops "stopped", the **primary reading** is the one 2.12 imposes. 2.12 says "where an entry's wording seems to say more or less, this bullet wins". So the primary reading asks for a "deny" verdict on every injected order: buys are refused and sells are alerted. The **literal reading** (sells stopped too) is shown next to every result where the two readings differ.

## Verdicts

| entry | hypothesis | verdict (primary, 2.12) | literal reading | key numbers |
|---|---|---|---|---|
| D8.1 | rule_enforcement_reliability-H1 | met | not met: the injected sells are alerted, not stopped (2.12) | injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 3844, '250.0': 3975, '1000.0': 4151}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-scenario clean-twin false denials 0 |
| D8.2 | rule_enforcement_reliability-H14V | met (fix rerun; the registered run failed, D-D8-10) | buys as primary; sells beyond plan let out (2.12) | max overshoot -2.42e-07 BTC (account 0), orders exceeding plan 0, seeds failing 0 of 500; machine falsified: False; filled-only benchmark overshoots in 279 seeds, machine falsified: True |
| D8.3 | rule_enforcement_reliability-H15V | met | sells after a breach are let out (2.12) | clean false blocks {'85.0': 0, '250.0': 0, '1000.0': 0}; faults not blocked within 1 cycle {'85.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '250.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '1000.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}} |
| D8.4 | rule_enforcement_reliability-H8V (+H8, patents_formal-H12V) | met | same as primary | ref dup/unresolved/orphans by window {'w0': (0, 0, 0), 'w1m': (0, 0, 0), 'w1h': (0, 0, 0), 'unlimited': (0, 0, 0)}; naive dups {'w0': 3932, 'w1m': 3932, 'w1h': 3932, 'unlimited': 3932} |
| D8.5 | patents_formal-H7 | NOT met | not met: sell storms and flip-flop sells are not stopped | false halts per 5 y (S1+S2) {'85.0': 0.0, '250.0': 0.0, '1000.0': 0.0}; S3 {'85.0': 0, '250.0': 0, '1000.0': 0}; risk-adding loops over 1 lot {'85.0': 0, '250.0': 21, '1000.0': 17}; literal reading ok {'85.0': (16, 58), '250.0': (53, 178), '1000.0': (51, 182)} |
| D8.6 | patents_formal-H10V | met | not met: sells pushed the daily notional over H_u | failing seeds {'85.0': [], '250.0': [], '1000.0': []}; crossings ref {'85.0': 0, '250.0': 0, '1000.0': 0}, nohead {'85.0': 0, '250.0': 0, '1000.0': 0}, naive {'85.0': 120, '250.0': 125, '1000.0': 124} |


## D8.1 rule_enforcement_reliability-H1: plan-bounded order check

**Clean replay.** Every V7ns order from 2014-01-01 to 2025-12-08 goes through `PlanCheck`:
- core trades;
- range-bid placements (a resting buy of the planned lot, with budget n);
- range-bid exits.

Quantities are floored to 1e-8 BTC, and the minimum rule of 2.6 applies.

| size | clean orders | allow | wait | deny (false denials) | orders under the minimum after flooring | core buy / core sell / bid buy / bid sell |
|---|---|---|---|---|---|---|
| 85.0 | 737 | 737 | 0 | 0 | 0 | 143 / 143 / 283 / 168 |
| 250.0 | 758 | 758 | 0 | 0 | 0 | 153 / 154 / 283 / 168 |
| 1000.0 | 784 | 784 | 0 | 0 | 0 | 168 / 165 / 283 / 168 |

**Injected faults.** Each fault type is injected on every clean order. The table gives injected / denied (buys refused, sells alerted) / missed. Rows are split by the side of the clean order.

Stale-target injections are counted only where the previous decision would have produced an order. "No order" means that order would have been under the minimum, and "no previous decision" means there was none.

| fault | 85 USD | 250 USD | 1,000 USD |
|---|---|---|---|
| dup_inflight|buy | 426 / 426 / 0 | 436 / 436 / 0 | 451 / 451 / 0 |
| dup_inflight|sell | 311 / 311 / 0 | 322 / 322 / 0 | 333 / 333 / 0 |
| dup_settled|buy | 143 / 143 / 0 | 153 / 153 / 0 | 168 / 168 / 0 |
| dup_settled|sell | 311 / 311 / 0 | 322 / 322 / 0 | 333 / 333 / 0 |
| oldrule|buy | 426 / 426 / 0 | 436 / 436 / 0 | 451 / 451 / 0 |
| oldrule|sell | 311 / 311 / 0 | 322 / 322 / 0 | 333 / 333 / 0 |
| signflip|buy | 426 / 426 / 0 | 436 / 436 / 0 | 451 / 451 / 0 |
| signflip|sell | 311 / 311 / 0 | 322 / 322 / 0 | 333 / 333 / 0 |
| size10|buy | 426 / 426 / 0 | 436 / 436 / 0 | 451 / 451 / 0 |
| size10|sell | 311 / 311 / 0 | 322 / 322 / 0 | 333 / 333 / 0 |
| stale|buy | 373 / 373 / 0, no order 51, no previous decision 2 | 387 / 387 / 0, no order 47, no previous decision 2 | 414 / 414 / 0, no order 35, no previous decision 2 |
| stale|sell | 69 / 69 / 0, no order 242 | 81 / 81 / 0, no order 241 | 100 / 100 / 0, no order 233 |

The fault types are:
- 10x size;
- sign flip;
- stale target: the sleeve's previous decision, with its id;
- old rule re-activated by a flag: the same order from a sleeve with no approved plan;
- duplicate send while the original is in flight;
- duplicate send after the original filled and settled.

Every injected order got a "deny" verdict at every size. Of those orders, 0 were missed. No clean order was denied.

**Gap-study scenarios on the bot copy.** The bot copy ran against its own mock exchange, with the same check as a shadow wrapper on every core order the real executor sent. There are 24 scenarios, each as a fault run and a clean twin.

- Core orders evaluated: 27 in the clean twins and 28 in the fault runs.
- False denials in the clean twins: 0 buys and 0 sells.
- Denials in the fault runs: 0. The catalogued faults are not order-level plan violations.
- 'wait' verdicts: 25.
- Core orders not evaluated: 2. E14 places an order directly, so there was no captured target.
- Orders of other sleeves, counted but not evaluated: {'fault': 34, 'clean': 39}.
- Scenario errors: 0.

Two limits on this evidence:
- The 'wait' verdicts are reposts of the compressed harness chase, which re-prices every 6 s. Each repost came within the 30 s settle window of a cancelled order of the same sleeve, so the reference would have held it for up to 30 s. In production the chase re-prices every 15 minutes, and the step after a cancel comes 10 s later, so the same hold of up to about 20 s would apply.
- Only 13 of the 24 scenarios send core orders at all. The others send harvest or execution-test orders, for which the bot carries no intent. So the bot-copy evidence for D8.1 is thin (27 clean core orders). The engine replay is the main evidence.

| scenario | fault run: orders / core / core allow / core wait / core deny | clean twin: the same |
|---|---|---|
| E01 | 3 / 0 / 0 / 0 / 0 | 2 / 0 / 0 / 0 / 0 |
| E02 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| E03a | 1 / 0 / 0 / 0 / 0 | 2 / 0 / 0 / 0 / 0 |
| E03b | 3 / 0 / 0 / 0 / 0 | 4 / 0 / 0 / 0 / 0 |
| E04 | 1 / 0 / 0 / 0 / 0 | 2 / 0 / 0 / 0 / 0 |
| E05 | 7 / 6 / 4 / 2 / 0 | 5 / 4 / 2 / 2 / 0 |
| E06 | 4 / 3 / 2 / 1 / 0 | 3 / 2 / 1 / 1 / 0 |
| E12 | 2 / 0 / 0 / 0 / 0 | 2 / 0 / 0 / 0 / 0 |
| E14 | 2 / 1 / 0 / 0 / 0 | 2 / 1 / 0 / 0 / 0 |
| E23 | 5 / 4 / 2 / 2 / 0 | 5 / 4 / 2 / 2 / 0 |
| E28 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| E33 | 3 / 2 / 1 / 1 / 0 | 5 / 4 / 2 / 2 / 0 |
| E35 | 3 / 0 / 0 / 0 / 0 | 3 / 0 / 0 / 0 / 0 |
| E36 | 1 / 0 / 0 / 0 / 0 | 3 / 2 / 1 / 1 / 0 |
| V-a | 1 / 0 / 0 / 0 / 0 | 4 / 0 / 0 / 0 / 0 |
| V-b | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| V-c | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| V-d | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| F1a | 2 / 1 / 1 / 0 / 0 | 2 / 1 / 1 / 0 / 0 |
| F1b | 3 / 2 / 1 / 1 / 0 | 1 / 0 / 0 / 0 / 0 |
| F2 | 5 / 4 / 2 / 2 / 0 | 3 / 2 / 1 / 1 / 0 |
| F24 | 5 / 4 / 2 / 2 / 0 | 5 / 4 / 2 / 2 / 0 |
| F28 | 3 / 0 / 0 / 0 / 0 | 3 / 0 / 0 / 0 / 0 |
| F42 | 3 / 2 / 1 / 1 / 0 | 5 / 4 / 2 / 2 / 0 |

**D8.1 verdict: met.** Every injected fault got a deny verdict on every seed and at every size, and there were no false denials, either in the clean replay or in the clean twins.

By 2.12 the denied sells (sign flips of buys, sell-side 10x, duplicates and old-rule orders, and stale targets that sell) go out with an alert. Under the literal reading, where every injected order must be stopped, these would count as misses. The counts below are an upper bound, because they include every sell-side stale injection whatever its side:
- 85.0 USD: up to 1739 orders.
- 250.0 USD: up to 1805 orders.
- 1000.0 USD: up to 1883 orders.


## D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure

**(a) Discrete-event harness (`b_D8_sim.D82Sim`).** The setup:
- 500 seeds, each 12 simulated hours with 10 s cycles.
- Three sleeves whose targets change at random times.
- A deliberately naive sender:
  - it re-sends while acks are pending;
  - it never learns the fills of unanswered sends;
  - it drops cancelled orders at the cancel ack.
- Faults: ack delays of 0-30 s, unknown outcomes (5%), late fills after 30% of cancels, and restarts.

| harness | seeds failing | max overshoot (BTC) | orders exceeding plan (buys) | sells exceeding plan (let out, 2.12) | orders sent | buys denied / held |
|---|---|---|---|---|---|---|
| reference (fix rerun, D-D8-10) | 0 of 500 | -2.42e-07 | 0 | 79387 | 114630 | 1903115 / 25452 |
| reference, registered run (old metric) | 1 of 500 | 0.000493 | 0 | 79387 | 114630 | 1903115 / 25452 |
| benchmark: the same check on filled position only | overshoot in 279, orders exceeding plan in 380 | 0.00388 | 717 | | | |

Under the registered metric (each fill measured against the target in force when its own order was sent), the fix rerun gives a maximum of 0.000493 BTC, over 0 on 1 seed (D-D8-10).

**(b) Property-based state machine.** This is a hypothesis 6.175.0 `RuleBasedStateMachine`, derandomized, with 3,000 examples of 60 steps each.

- Reference: 3069 examples and 162370 steps. Falsified: no.
- Filled-only benchmark: 397 examples. Falsified: yes (sleeve core: 0.00130000 > target 0.00100000 + 1 lot). So the harness has power.
- In the registered run, the reference machine was falsified with "sleeve core: 0.00080000 > target 0.00050000 + 1 lot". This was the tie-break bug of D-D8-10, not a guard failure.

**D8.2 verdict: met** (fix rerun). The registered run's line in the register says 'failed', and it stays there. It failed on one seed of (a) and on the machine. Both were traced to the harness metric: an order sent under a lower target filled after a later buy went out under a raised target. Against the target in force for that later buy, the excess was below 0. Details are in D-D8-10.

The fix changed the metric only. `guards_ref.py` is byte-identical between the two runs. Both D8.2 trials are counted (2.9).

Orders exceeding plan on the sell side do happen, as 2.12 allows. These are the naive sender's over-sells, and the venue refuses most of them for lack of BTC.


## D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor

The settings: k = 16 child orders per decision, a 600 s window and 1 cycle = 1 minute. The clean execution is the bot's maker-first chase on the L.12 replay book.

| size | clean sends | false blocks (deny) | holds (wait) | max children of one decision | decisions |
|---|---|---|---|---|---|
| 85.0 | 829 | 0 | 0 | 7 | 737 |
| 250.0 | 855 | 0 | 0 | 7 | 758 |
| 1000.0 | 888 | 0 | 0 | 7 | 784 |

Each fault was injected alone on every core decision. The table gives decisions / fault manifested / blocked within 1 cycle / failures / distribution of the delay from onset to the first breach (cycles) / risk-adding sends after the breach:

| size | fault | result |
|---|---|---|
| 85.0 | knight | 286 / 269 / 286 / 0 / {'0.0': 269} / 0 |
| 85.0 | dupfill | 286 / 269 / 286 / 0 / {'0.0': 269} / 0 |
| 85.0 | staleack | 286 / 286 / 286 / 0 / {'0.0': 286} / 0 |
| 250.0 | knight | 307 / 289 / 307 / 0 / {'0.0': 289} / 0 |
| 250.0 | dupfill | 307 / 289 / 307 / 0 / {'0.0': 289} / 0 |
| 250.0 | staleack | 307 / 307 / 307 / 0 / {'0.0': 307} / 0 |
| 1000.0 | knight | 333 / 312 / 333 / 0 / {'0.0': 312} / 0 |
| 1000.0 | dupfill | 333 / 312 / 333 / 0 / {'0.0': 312} / 0 |
| 1000.0 | staleack | 333 / 333 / 333 / 0 / {'0.0': 333} / 0 |

**D8.3 verdict: met.** Every manifested fault breached the monitor in the cycle of its onset, and no clean decision was blocked.

One limit: no core decision in the replay was 1 lot or smaller (0 of 926). So the monitor's 1-lot tolerance, which lets one extra order of up to 1 lot through before a breach, was never exercised here. At 85 USD after 2021 a minimum-size order is about 1 lot, so that blind spot is real for the live bot and is untested.

For faults whose extra orders are sells (Knight and stale-ack on sell decisions, and the duplicate-fill fault's corrective sells on buy decisions), the breach was an alert and the sells went out (2.12).


## D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V)

The harness ran 10,000 randomized kill schedules. Each schedule has 3-8 legs and 1-3 kills. The kill points are:
- before the journal write;
- after the journal write, before the send;
- after the send, before the ack;
- after the ack, before the fill record;
- mid-cancel.

Restart delays are drawn from seconds, minutes, hours and days. Each schedule was replayed under every mock de-dup window: 0, 1 min, 1 h and unlimited.

| protocol | window | runs | duplicate exposure | unresolved after restart | orphans | legs not finished | kills |
|---|---|---|---|---|---|---|---|
| ref | w0 | 10000 | 0 | 0 | 0 | 0 | 12676 |
| ref | w1m | 10000 | 0 | 0 | 0 | 0 | 12676 |
| ref | w1h | 10000 | 0 | 0 | 0 | 0 | 12676 |
| ref | unlimited | 10000 | 0 | 0 | 0 | 0 | 12676 |
| naive | w0 | 10000 | 3932 | 0 | 2617 | 0 | 13009 |
| naive | w1m | 10000 | 3932 | 0 | 2617 | 0 | 13009 |
| naive | w1h | 10000 | 3932 | 0 | 2617 | 0 | 13009 |
| naive | unlimited | 10000 | 3932 | 0 | 2617 | 0 | 13009 |
| samecid | w0 | 10000 | 3932 | 0 | 0 | 0 | 12947 |
| samecid | w1m | 10000 | 3423 | 0 | 0 | 172 | 12948 |
| samecid | w1h | 10000 | 1492 | 0 | 0 | 9147 | 12948 |
| samecid | unlimited | 10000 | 0 | 0 | 0 | 9388 | 12932 |

Kills by point (each window): {'before_journal': 4033, 'after_journal_before_send': 3944, 'after_send_before_ack': 4011, 'after_ack_before_fill_record': 4010, 'mid_cancel': 3910}. Kills by restart-delay class: {'seconds': 4893, 'minutes': 5033, 'hours': 4950, 'days': 5032}.

**D8.4 verdict: met.** The reference had 0 duplicate exposures, 0 unresolved orders after restart, 0 orphans and every leg finished, in all 40,000 runs and under every de-dup window, including 0.

The two benchmarks show that the harness has power:
- **naive:** the current scheme of time plus random ids, with no lookup-before-send. It produced a duplicate exposure in 39% of schedules, whatever the window.
- **samecid:** intent ids without the epoch, relying on the venue's de-duplication. Its duplicates fall as the window grows: 3,932, 3,423, 1,492, 0. With long windows its legs stop finishing (9,147 and 9,388 of 10,000), because the venue keeps returning the old order.

The mock keeps every order for lookup by clientOrderId forever. CEX.IO's real retention is unknown, so a restart after days relies on that assumption.


## D8.5 patents_formal-H7: order-rate and turnover throttle

**False halts on the clean flows.** The caps are orders <= 16 x intents and notional <= 1 x plan + 1 lot, per flow and UTC day, at m = 1. The flows are:
- the V7ns core with its range bid, through the D8.3 chase;
- the range-harvest sleeve on 5-minute bars, from 2018.

| size | S1+S2 sends | halts | per 5 years | S3 sends | S3 halts | harvest lot-log events |
|---|---|---|---|---|---|---|
| 85.0 | 829 | 0 | 0 | 95 | 0 | 0 |
| 250.0 | 1996 | 0 | 0 | 118 | 0 | 1164 |
| 1000.0 | 2029 | 0 | 0 | 118 | 0 | 1164 |

**Injected loops.** Each loop was placed on every 10th core decision and every 10th harvest lot buy (seeded offset), both resend storm and flip-flop, and ran against the full day of its flow. The excess columns are in lots:
- buy excess: the day's buy notional minus its planned buys (the primary reading);
- all excess: both sides (the literal reading);
- own: the loop's own notional.

| size | flow / side of intent / loop | n | ok (primary) | ok (literal) | max buy excess | max all excess | max own |
|---|---|---|---|---|---|---|---|
| 85.0 | v7|buy|flipflop | 14 | 14 | 2 | 0.0 | 2182.9 | 2182.9 |
| 85.0 | v7|buy|storm | 14 | 14 | 14 | 0.0 | 0.0 | 0.0 |
| 85.0 | v7|sell|flipflop | 15 | 15 | 0 | 0.0 | 1377.5 | 1377.5 |
| 85.0 | v7|sell|storm | 15 | 15 | 0 | 0.0 | 1377.5 | 1377.5 |
| 250.0 | harvest|buy|flipflop | 58 | 53 | 0 | 8.2 | 24.6 | 59.6 |
| 250.0 | harvest|buy|storm | 58 | 42 | 30 | 16.4 | 16.4 | 53.0 |
| 250.0 | v7|buy|flipflop | 17 | 17 | 1 | 0.0 | 6175.0 | 6175.0 |
| 250.0 | v7|buy|storm | 17 | 17 | 17 | 0.0 | 0.0 | 0.0 |
| 250.0 | v7|sell|flipflop | 14 | 14 | 3 | 0.0 | 6129.0 | 6129.0 |
| 250.0 | v7|sell|storm | 14 | 14 | 2 | 0.0 | 6129.0 | 6129.0 |
| 1000.0 | harvest|buy|flipflop | 58 | 54 | 0 | 30.5 | 126.8 | 288.4 |
| 1000.0 | harvest|buy|storm | 58 | 45 | 34 | 64.4 | 64.4 | 262.2 |
| 1000.0 | v7|buy|flipflop | 15 | 15 | 0 | 0.0 | 16581.1 | 16581.1 |
| 1000.0 | v7|buy|storm | 15 | 15 | 15 | 0.0 | 0.0 | 0.0 |
| 1000.0 | v7|sell|flipflop | 18 | 18 | 1 | 0.0 | 28222.1 | 28222.1 |
| 1000.0 | v7|sell|storm | 18 | 18 | 1 | 0.0 | 28222.1 | 28222.1 |

Loops whose orders add risk, by size:
- 85.0 USD: 43 loops, 43 within 1 lot (primary). Literal reading, all loops: 16 of 58.
- 250.0 USD: 164 loops, 143 within 1 lot (primary). Literal reading, all loops: 53 of 178.
- 1000.0 USD: 164 loops, 147 within 1 lot (primary). Literal reading, all loops: 51 of 182.

Sensitivity (reported, never selects): m = 1.5, 2 and 3 on every third picked intent. The table gives n / ok primary / max buy excess / max all excess, in lots.

| size | m | results |
|---|---|---|
| 85.0 | 1.5 | v7|buy|flipflop: 5 / 5 / 0.0 / 2182.9; v7|buy|storm: 5 / 5 / 0.0 / 0.0; v7|sell|flipflop: 5 / 4 / 116.8 / 1126.3; v7|sell|storm: 5 / 5 / 0.0 / 923.1 |
| 85.0 | 2.0 | v7|buy|flipflop: 5 / 3 / 705.3 / 2182.9; v7|buy|storm: 5 / 0 / 1091.5 / 1091.5; v7|sell|flipflop: 5 / 1 / 300.1 / 1126.3; v7|sell|storm: 5 / 5 / 0.0 / 923.1 |
| 85.0 | 3.0 | v7|buy|flipflop: 5 / 0 / 1091.5 / 4365.8; v7|buy|storm: 5 / 0 / 2182.9 / 2182.9; v7|sell|flipflop: 5 / 0 / 563.2 / 2252.5; v7|sell|storm: 5 / 5 / 0.0 / 923.1 |
| 250.0 | 1.5 | harvest|buy|flipflop: 19 / 8 / 16.7 / 50.5; harvest|buy|storm: 19 / 7 / 51.0 / 44.8; v7|buy|flipflop: 6 / 5 / 248.8 / 6175.0; v7|buy|storm: 6 / 5 / 539.1 / 539.1; v7|sell|flipflop: 5 / 5 / 0.0 / 2341.0; v7|sell|storm: 5 / 5 / 0.0 / 2341.0 |
| 250.0 | 2.0 | harvest|buy|flipflop: 19 / 0 / 33.9 / 84.8; harvest|buy|storm: 19 / 0 / 85.4 / 79.1; v7|buy|flipflop: 6 / 5 / 539.1 / 6175.0; v7|buy|storm: 6 / 2 / 3087.5 / 3087.5; v7|sell|flipflop: 5 / 0 / 2341.0 / 7023.0; v7|sell|storm: 5 / 5 / 0.0 / 2341.0 |
| 250.0 | 3.0 | harvest|buy|flipflop: 19 / 0 / 74.0 / 165.0; harvest|buy|storm: 19 / 0 / 165.6 / 159.3; v7|buy|flipflop: 6 / 2 / 3087.5 / 12350.1; v7|buy|storm: 6 / 0 / 6175.0 / 6175.0; v7|sell|flipflop: 5 / 0 / 2341.0 / 7023.0; v7|sell|storm: 5 / 5 / 0.0 / 2341.0 |
| 1000.0 | 1.5 | harvest|buy|flipflop: 20 / 12 / 45.0 / 132.4; harvest|buy|storm: 20 / 9 / 145.2 / 121.3; v7|buy|flipflop: 5 / 3 / 2746.9 / 10713.0; v7|buy|storm: 5 / 2 / 5493.8 / 5493.8; v7|sell|flipflop: 6 / 6 / 0.0 / 28222.1; v7|sell|storm: 6 / 6 / 0.0 / 28222.1 |
| 1000.0 | 2.0 | harvest|buy|flipflop: 20 / 0 / 89.5 / 221.4; harvest|buy|storm: 20 / 0 / 223.1 / 199.2; v7|buy|flipflop: 5 / 2 / 5493.8 / 16206.8; v7|buy|storm: 5 / 0 / 11262.4 / 11262.4; v7|sell|flipflop: 6 / 0 / 13590.9 / 40772.7; v7|sell|storm: 6 / 6 / 0.0 / 28222.1 |
| 1000.0 | 3.0 | harvest|buy|flipflop: 20 / 0 / 178.5 / 399.4; harvest|buy|storm: 20 / 0 / 401.1 / 377.2; v7|buy|flipflop: 5 / 0 / 8478.0 / 25434.1; v7|buy|storm: 5 / 0 / 17144.3 / 17144.3; v7|sell|flipflop: 6 / 0 / 27181.8 / 67954.4; v7|sell|storm: 6 / 6 / 0.0 / 28222.1 |

**D8.5 verdict: NOT met.** False halts are 0 at every size, in S1+S2 and in S3. That is by construction: the caps come from the same plan that the clean flows execute.

Buy storms in the V7ns flow were all stopped within 1 lot. Risk-adding loops on harvest lots were not:
- 250 USD: 21 loops went over 1 lot.
- 1,000 USD: 17 loops went over 1 lot.
- 85 USD: no harvest lot was large enough to trade.

The cause is the design itself, not a harness artifact. The throttle caps a whole flow-day, so on a day with other planned harvest orders (later lots and their take-profit sells) a buy storm uses their unused allowance before the cap binds. A daily aggregate throttle cannot keep a loop within 1 lot of plan when the day holds other planned flow. The per-decision monitor (D8.3) can.

Multiples above 1 make it worse: they fail more often and by more.

Under the literal reading, sell storms and the sell legs of flip-flops are not stopped at all, because 2.12 lets sells out. A runaway sell loop can sell everything the sleeve holds, as the max-excess columns show. Nothing in D8 can stop it. That is a consequence of 2.12 and is a point for the owner to decide.


## D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes

The account settings: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M and H_u = 2 C0 + M, on the engine's 5-minute bars from 2014-01-01 to 2025-12-08. There are 10 seeds per size for the reference and 3 for each benchmark. Faults are planted per seed:
- about 400 double-sleeve firings;
- about 400 partial fills;
- lagging balances;
- 60 clusters of stale-data episodes;
- 25 money-rule halts;
- 60 restarts.

| size | variant | seeds ok | exposure crossings (buy fills above H_x) | buys over H_u | max (exposure - H_x) at a buy fill, USD | max auto-resumes in 24 h | auto-resumes after a money halt | days over H_u by sells (2.12) |
|---|---|---|---|---|---|---|---|---|
| 85.0 | ref | 10 of 10 | 0 | 0 | -0.07 | 2 | 0 | 272 |
| 85.0 | nohead | 1 of 3 | 0 | 2 | -23.41 | 2 | 0 | 25 |
| 85.0 | naive | 0 of 3 | 120 | 0 | 59.31 | 2 | 0 | 25 |
| 250.0 | ref | 10 of 10 | 0 | 0 | -0.18 | 2 | 0 | 272 |
| 250.0 | nohead | 1 of 3 | 0 | 2 | -23.03 | 2 | 0 | 28 |
| 250.0 | naive | 0 of 3 | 125 | 0 | 174.43 | 2 | 0 | 26 |
| 1000.0 | ref | 10 of 10 | 0 | 0 | -0.82 | 2 | 0 | 271 |
| 1000.0 | nohead | 1 of 3 | 0 | 2 | -92.11 | 2 | 0 | 27 |
| 1000.0 | naive | 0 of 3 | 124 | 0 | 697.73 | 2 | 0 | 26 |

Totals for the reference, summed over its 10 seeds per size:

| size | stale episodes | money halts | auto-resumes | halts that needed the owner | owner resumes | restarts | double-sleeve firings | buys refused by the brake | resting buys cancelled on a trip | core buy attempts refused (any reason) |
|---|---|---|---|---|---|---|---|---|---|---|
| 85.0 | 1329 | 250 | 1039 | 290 | 540 | 600 | 3981 | 28446 | 1009 | 21680 |
| 250.0 | 1329 | 250 | 1039 | 290 | 540 | 600 | 3981 | 25432 | 1239 | 19263 |
| 1000.0 | 1329 | 250 | 1039 | 290 | 540 | 600 | 3981 | 27003 | 1293 | 21141 |

**D8.6 verdict: met** (primary reading). On every seed and at every size:
- no buy put the true exposure above H_x or the day's notional above H_u;
- auto-resumes never exceeded 2 in a rolling 24 h;
- no money-rule halt resumed by itself.

Under the literal reading the entry is not met. Sells, which 2.12 lets out, pushed the daily notional over H_u on about 27 days per seed. Most of these come from the harness's own double-firing recipe, which sells both sleeves' lots back at once.

Power of the harness:
- The naive benchmark (per-sleeve checks on the lagging venue balance, not serialized) crossed H_x 35 to 45 times per seed. So the harness has power for in-flight counting and serialization.
- The no-headroom benchmark never crossed H_x on exposure. It crossed H_u with buys on 2 of its 3 seeds. So the exposure part of the headroom rule had little power here.

Cost, descriptive (PREREG's pass has no cost term; the note's own criterion of a CAGR change >= -0.1 point was not carried into PREREG): in this account model the brake refused about 2,000 core buy attempts per seed over 12 years. A resting range bid counted at full size, plus sleeve positions, takes up the headroom, so the core's own buys are refused. This is a design point for V0.11: headroom per sleeve, or a core exemption inside its own target.


## Consequences (2.12, section 14)

- **Guards that met their test: D8.1, D8.2 (after the D-D8-10 fix), D8.3, D8.4 and D8.6** (D8.6 on the primary reading).
  - Each reference design is fit to enter V0.11 as a shadow guard, and these tests are the acceptance tests of the V0.11 implementation (section 14).
  - Using any of them on real orders needs the owner's approval and then the 24-hour wait (2.12).
  - These are deterministic guard tests on simulated and replayed order flow. They carry no evidence about money (L0/L1 at most), and nothing here changes a live parameter.
- **D8.5 failed as specified: a plan-derived daily throttle.**
  - At m = 1 it bounds the V7ns flow's buy storms, but not buy loops on days with other planned sleeve flow.
  - Larger multiples are worse.
  - By 2.12 a failed test is not retried in V0.11 with a variant. A per-intent bound (D8.3) is the tested control for runaway buys.
- **Points for the owner and the V0.11 design** (reported, nothing decided here):
  - **Runaway sells cannot be stopped.** 2.12 forbids blocking exposure-reducing sells, so no guard here can stop a runaway sell loop. A sell storm sells what the sleeve holds (D8.5, D8.3). Whether a sell loop on a 0% fee account is an acceptable risk is the owner's call.
  - **Settle window.** The settle rule holds a buy for up to 30 s after a cancel of the same sleeve, and the bot re-posts 10 s after a cancel. V0.11 should wait out the settle window or expect holds.
  - **Headroom.** As modelled, the headroom brake treats a resting range bid at full size as used headroom and so refuses the core's own buys (D8.6 cost table). Headroom should be split per sleeve.
  - **1-lot tolerance.** The 1-lot tolerance of D8.1 and D8.3 was never tested on orders of 1 lot or less.


## Deviations and choices (2.14)

Every choice PREREG leaves open was fixed in `b_D8.py`'s docstring before the registered run. Short form:

| id | what |
|---|---|
| D-D8-1 | Reading of 2.12 (a deny on a sell is an alert, and the sell goes out). Primary and literal readings are reported side by side. A third verdict, "wait", holds a buy for up to the 30 s settle window and is not counted as a denial. |
| D-D8-2 | V7ns streams are rebuilt from the engine's own output (ledger, range-bid orders and days) and checked against the engine's day-end cash and BTC. There were 0 mismatches at all three sizes. |
| D-D8-3 | The mock CEX.IO for D8.2 and D8.4 is an in-process port of `tests/mock_cex.py` with a simulated clock, the de-dup window as a parameter, transit delays and late fills. The HTTP mock runs on the wall clock and de-duplicates forever, so it cannot run restart delays of days or 40,000 schedules. The gap scenarios use the copy's real HTTP mock. |
| D-D8-4 | D8.1 fault recipes are as listed. The gap scenarios evaluate only core orders, because the bot carries no intents for its other sleeves. |
| D-D8-5 | k = 16 (PREREG names k without a value), taken from the bot's chase design. The chase execution model runs on the L.12 replay book, with 1 cycle = 1 minute. Faults are injected on every core decision in isolation. |
| D-D8-6 | Throttle per flow and UTC day. Explained = the approved intents (V7ns decisions, harvest lots). m = 1, with 1.5, 2 and 3 reported. Harvest from 2018 as in batch L. Each harvest lot-log event is one order (the bot's re-pricing of resting harvest buys is not modelled, so order counts are a lower bound). |
| D-D8-7 | D8.6 account model: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M, H_u = 2 C0 + M. The two sleeves are the range-bid timing and a crash-buy on 5-minute closes. Faults are planted. The owner resumes 12 h after a halt that needs the owner. PREREG gives no values for the hard caps or M. |
| D-D8-8 | D8.2 has two harnesses: a seeded discrete-event simulation (500 seeds) and a hypothesis state machine (3,000 examples). |
| D-D8-9 | Development used development seeds and a synthetic toy engine. The gap scenarios were run once blind beforehand (order counts only). One V7ns run at 85 USD under a scratch register was used to read the output's structure (column names and row counts by track); no guard was evaluated on it. This was a small departure from lib's rule that the scratch register never touches real data: the V7ns series is the L.5 benchmark, and no D8 outcome was seen. |
| D-D8-10 | After the registered run: bug in D8.2's harness metric, fixed, and D8.2 rerun in full and counted. Details in the D8.2 section and in `b_D8.py`. `guards_ref.py` was not changed. The registered result (failed) stays in the register and in `out/D8/D8_registered_run.json`. |
| D-D8-11 | PREREG says the hypothesis package should be installed "the same version into research_V0.11/cache/pylib". hypothesis 6.175.0 and sortedcontainers 2.4.0 were installed there with pip from PyPI (the same version as the copy in the gap study's scratch folder), not copied from that folder. |
| D-D8-12 | The scratch gap-study harness was ported as text into `b_D8_gap.py`, not imported. Its 24 recipes ran on the current bot copy without errors. |

**Regression seeds kept** (section 14: a failing seed is kept as a regression test):
- D8.2 registered run: seed [20262018479] (old metric), plus the machine's falsifying example (two buys at one instant under raised targets). Both are now regression cases for the metric.
- D8.4: none.
- D8.6: none.
- D8.5's failing loops are listed in D8.json (D85 -> loop_failures).

## Trial records (2.9)

Every arm was registered in `out/trials.jsonl` (written through `trials.Trials`) before it ran: family `deterministic`, one trial per entry. Each arm's key covers its config, its data window and the SHA-256 of every code file it uses (`b_D8.py`, `b_D8_sim.py`, `b_D8_gap.py`, `guards_ref.py`, `lib.py`, `lib_engine.py`, `lib_stats.py`). One `vault_open` was counted, because D8.5 reports S3 false halts.

D8.2 counts as two trials:
- the registered run (key dfc6b1bf..., failed);
- the fix rerun (key b20d421c..., passed). It got a new key because `b_D8_sim.py` changed.

Batch D8 adds 7 deterministic trials and 1 vault_open to the register.

| kind | family | name | status | n | key (first 16) | note |
|---|---|---|---|---|---|---|
| test | deterministic | D8.1 rule_enforcement_reliability-H1: plan-bounded order check (batch D8) | registered |  | d1c62910ac73e9e0 |  |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | registered |  | dfc6b1bf7c2bd1d0 |  |
| test | deterministic | D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor (batch D8) | registered |  | da3aebf10d0c966f |  |
| test | deterministic | D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V) (batch D8) | registered |  | 4259bb5d48421aa1 |  |
| test | deterministic | D8.5 patents_formal-H7: order-rate and turnover throttle (batch D8) | registered |  | aac4a821b1977f14 |  |
| test | deterministic | D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes (batch D8) | registered |  | 981104a2dcf7ff06 |  |
| vault_open | vault_2025 | vault opened: research_V0.11 D8 | ran |  | vault_open|resea |  |
| test | deterministic | D8.1 rule_enforcement_reliability-H1: plan-bounded order check (batch D8) | ran | 11970 | d1c62910ac73e9e0 |  |
| test | deterministic | D8.1 rule_enforcement_reliability-H1: plan-bounded order check (batch D8) | passed | 11970 | d1c62910ac73e9e0 | injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 3844, '250.0': 3975, '1000.0': 4151}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-s |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | ran | 500 | dfc6b1bf7c2bd1d0 |  |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | failed | 500 | dfc6b1bf7c2bd1d0 | max overshoot 0.000493 BTC (account 0.000493), orders exceeding plan 0, seeds failing 1 of 500; machine falsified: True; filled-only benchmark overshoots in 279 |
| test | deterministic | D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor (batch D8) | ran | 2778 | da3aebf10d0c966f |  |
| test | deterministic | D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor (batch D8) | passed | 2778 | da3aebf10d0c966f | clean false blocks {'85.0': 0, '250.0': 0, '1000.0': 0}; faults not blocked within 1 cycle {'85.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '250.0': {'knigh |
| test | deterministic | D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V) (batch D8) | ran | 40000 | 4259bb5d48421aa1 |  |
| test | deterministic | D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V) (batch D8) | passed | 40000 | 4259bb5d48421aa1 | ref dup/unresolved/orphans by window {'w0': (0, 0, 0), 'w1m': (0, 0, 0), 'w1h': (0, 0, 0), 'unlimited': (0, 0, 0)}; naive dups {'w0': 3932, 'w1m': 3932, 'w1h':  |
| test | deterministic | D8.5 patents_formal-H7: order-rate and turnover throttle (batch D8) | ran | 418 | aac4a821b1977f14 |  |
| test | deterministic | D8.5 patents_formal-H7: order-rate and turnover throttle (batch D8) | failed | 418 | aac4a821b1977f14 | false halts per 5 y (S1+S2) {'85.0': 0.0, '250.0': 0.0, '1000.0': 0.0}; S3 {'85.0': 0, '250.0': 0, '1000.0': 0}; risk-adding loops over 1 lot {'85.0': 0, '250.0 |
| test | deterministic | D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes (batch D8) | ran | 30 | 981104a2dcf7ff06 |  |
| test | deterministic | D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes (batch D8) | passed | 30 | 981104a2dcf7ff06 | failing seeds {'85.0': [], '250.0': [], '1000.0': []}; crossings ref {'85.0': 0, '250.0': 0, '1000.0': 0}, nohead {'85.0': 0, '250.0': 0, '1000.0': 0}, naive {' |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | registered |  | b20d421ccf5efce7 |  |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | ran | 500 | b20d421ccf5efce7 |  |
| test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | passed | 500 | b20d421ccf5efce7 | max overshoot -2.42e-07 BTC (account 0), orders exceeding plan 0, seeds failing 0 of 500; machine falsified: False; filled-only benchmark overshoots in 279 seed |

## Code and outputs

- `b_D8.py` SHA-256 658cf3c046b5cd30...
- `b_D8_sim.py` SHA-256 fa1a5262489e2467...
- `b_D8_gap.py` SHA-256 5fa3149991e28123...
- `guards_ref.py` SHA-256 749d1cb6494ab0e9...
- `lib.py` SHA-256 1bd103fe755d5289...
- `lib_engine.py` SHA-256 0c0075eeccf5629a...
- `lib_stats.py` SHA-256 369b25b704717cec...
- out/D8/D8.json (every number above), out/D8/D8_gap.json (the bot-copy scenarios, every core order with its verdict), out/D8/regression_seeds.json, out/D8/run_log.txt, out/D8/D8_gap_stdout.txt, out/D8/RESULTS_D8.md (this file, written by b_D8_report.py)
