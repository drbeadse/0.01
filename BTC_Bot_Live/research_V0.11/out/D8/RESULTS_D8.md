# RESULTS_D8: order-path guards under injected faults (PREREG section 22)

Batch D8 of research_V0.11. The registered run (2026-12-17, 13:53-14:01 UTC, 492 s) computed all six entries in one run of `b_D8.py`. `b_D8_sim.py` runs the discrete-event harnesses and `b_D8_gap.py` runs the bot-copy scenarios.

D8.2 was then rerun in full after a harness-metric bug was fixed (D-D8-10; 14:06-14:08 UTC, 111 s). `guards_ref.py` was byte-identical in both runs (SHA-256 749d1cb6494ab0e9... and 749d1cb6494ab0e9...).

PREREG.md SHA-256 was 2b8d6648194dc2bf... before both runs and after both (2b8d6648194dc2bf..., 2b8d6648194dc2bf...). PREREG.md was not edited, and neither was lib.py.

**Fix round 1** (adversarial verifier, 8 findings, all minor; each finding and its outcome are in the Verification log at the end). `b_D8_fix1.py` ran once (107 s). It did not edit `b_D8.py`, `b_D8_sim.py`, `b_D8_gap.py` or `guards_ref.py`. It reran three things, each registered as a counted variant trial (D-D8-13):
- the D8.1 engine replay, with the D-D8-4 recipe completed and a stale-target reading added. Every counter of the registered replay was reproduced exactly: {'85.0': True, '250.0': True, '1000.0': True};
- D8.2 harness (a), reference mode, 500 counted seeds, with readings against other targets added. Every aggregate of the verdict metric was reproduced exactly: True;
- a post-hoc D8.4 sensitivity with orders still in transit when the process is killed.

A small diagnostic (`b_D8_fix1_ties.py`, also a counted variant, 52.7 s) then explained one difference from the verifier's numbers: the tie convention of the 'target at fill time' reading.

The rest is text and records: the 'wait counted as denial' reading (arithmetic on D8_gap.json), the code hashes per run, the regression seeds and the link from the D8.2 fix rerun to the registered D8.2 trial. **No verdict changed.** The literal readings of D8.2 and D8.3 are now labelled 'not met', like those of D8.1, D8.5 and D8.6. PREREG.md SHA-256 before and after the fix round: 2b8d6648194dc2bf..., 2b8d6648194dc2bf....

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
| D8.1 | rule_enforcement_reliability-H1 | met (registered run, and the fix-round rerun with the completed recipe) | not met. (i) The injected sells are alerted, not stopped (2.12). (ii) With 'wait' counted as a denial (D-D8-1 does not): the engine replay still has 0 false denials, but the bot-copy clean twins have 13 of 27 clean core orders with 'wait' (9 buys held, 4 sells alerted), so 13 false denials. (iii) 888 of 1,424 stale-target injections (62%) are inside the plan's side, size and budget bounds. They are denied only through the decision-id match. | fix-round replay (recipe completed): injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 4012, '250.0': 4143, '1000.0': 4319}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-scenario clean-twin false denials 0 ('wait' not counted, D-D8-1). Registered run: injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 3844, '250.0': 3975, '1000.0': 4151}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-scenario clean-twin false denials 0 |
| D8.2 | rule_enforcement_reliability-H14V | met (fix rerun; the registered run failed, D-D8-10) | not met. (i) 79,387 sells beyond plan were let out (2.12). (ii) Against the target in force when the fill happens, 47 of 500 seeds overshoot (50 if target changes stamped at the fill's instant count as in force), max 0.00174 BTC (6.7 lots). Every one of those 51 fills follows a target cut while buys rest (51 of 51). A pre-trade check cannot prevent that. | max overshoot -2.42e-07 BTC (account 0), orders exceeding plan 0, seeds failing 0 of 500; machine falsified: False; filled-only benchmark overshoots in 279 seeds, machine falsified: True |
| D8.3 | rule_enforcement_reliability-H15V | met | not met: sells after a breach are let out (2.12) | clean false blocks {'85.0': 0, '250.0': 0, '1000.0': 0}; faults not blocked within 1 cycle {'85.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '250.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '1000.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}} |
| D8.4 | rule_enforcement_reliability-H8V (+H8, patents_formal-H12V) | met (if no order reaches the venue more than 60 s after it is sent; see the literal-reading cell) | same as primary, under an assumption the registered harness never tested: no order reaches the venue more than transit_s = 60 s after it is sent. Post-hoc probe (D-D8-13): with transit delays of 0-59 s, 0 duplicates in every window (0, 0, 0, 0). With delays of 61-600 s, 479, 479, 479, 479 of 3,466 schedules duplicate (windows 0, 1 min, 1 h, unlimited). | ref dup/unresolved/orphans by window {'w0': (0, 0, 0), 'w1m': (0, 0, 0), 'w1h': (0, 0, 0), 'unlimited': (0, 0, 0)}; naive dups {'w0': 3932, 'w1m': 3932, 'w1h': 3932, 'unlimited': 3932} |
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
| dup_settled_bidfill|buy (fix round 1) | 168 / 168 / 0 | 168 / 168 / 0 | 168 / 168 / 0 |

**Recipe gap, closed in fix round 1.** D-D8-4 says every fault type is injected on every clean order. In the registered run the "duplicate after settle" fault was injected on core trades and range-bid exits only, so the `dup_settled|buy` row counts core buys only (143, 153 and 168). It was not injected on the filled range-bid buys. The fix-round rerun injects it there too, 31 s after each fill. All of them were denied: 168 of 168, 168 of 168, 168 of 168 at 85, 250 and 1,000 USD. Every other counter of the registered replay was reproduced exactly.

The fault types are:
- 10x size;
- sign flip;
- stale target: the sleeve's previous decision, with its id;
- old rule re-activated by a flag: the same order from a sleeve with no approved plan;
- duplicate send while the original is in flight;
- duplicate send after the original filled and settled.

Every injected order got a "deny" verdict at every size. Of those orders, 0 were missed. No clean order was denied.

**What denies a stale target (fix round 1).** The reference check (guards_ref.PlanCheck) has two checks that are not in H1's or PREREG's list (side, size, budget, duplicate): `no_plan` (the old-rule fault) and `stale_decision` (the order does not carry the sleeve's current decision id). The stale-target recipe ("the previous decision, with its id") was fixed before the run (D-D8-4), so this is not tuning. But it means the 100% for stale targets comes from the id label, not from the plan bounds. To show this, each stale injection was checked again with the current decision's id and intent swapped in. "Inside the plan bounds" means it then passes every listed check (and the reference's balance check on sells).

| size | stale injections | denied | denied only for stale_decision | inside the plan bounds with the current id | of those: stale buys / stale sells | reasons left with the current id (count) |
|---|---|---|---|---|---|---|
| 85.0 | 442 | 442 | 278 | 278 (63%) | 225 of 361 / 53 of 81 | none: 278; budget,size: 119; side,size: 43; size: 1; budget,side,size: 1 |
| 250.0 | 468 | 468 | 291 | 291 (62%) | 233 of 377 / 58 of 91 | none: 291; budget,size: 120; side,size: 53; budget,side,size: 3; size: 1 |
| 1000.0 | 514 | 514 | 319 | 319 (62%) | 248 of 402 / 71 of 112 | none: 319; budget,size: 120; side,size: 67; size: 4; budget,side,size: 3; budget: 1 |

So stale-target detection rests on the decision-id match: 888 of 1424 stale injections (62%) are inside the plan's bounds and would pass a check without the id. (The verifier's scratch rerun found the same 278 of 442, 291 of 468 and 319 of 514.) The other 536 also fail at least one listed check (side, size or budget) against the current target. This is a requirement for V0.11: every order must carry the id of the decision it serves, and the check must compare it with the sleeve's current decision. A sender that labels a stale quantity with the current id would get through in those cases.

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

**'Wait' counted as a denial (fix round 1).** D8.1's 'met' depends on the pre-registered third verdict 'wait' (D-D8-1) not counting as a denial. Counted as a denial, the readings are:
- engine replay (PREREG's "clean replay"): still 0 false denials. There were 0 waits at every size ({'85.0': 0, '250.0': 0, '1000.0': 0}). The replay models each core trade as one order that fills at once, with no cancel and repost, so it cannot produce a wait;
- bot-copy clean twins: 13 of 27 clean core orders got 'wait' (buy: allow 10, wait 9; sell: allow 4, wait 4). That is 13 false denials: 9 buys held for up to 30 s and 4 sells alerted (they still go out, 2.12). The reasons are side and size, because the cancelled order is still counted in flight for the 30 s settle window.

PREREG's pass counts false denials "on the clean replay", which is the V7ns replay, so the verdict stands on a strict reading. Under the 'wait = denial' reading on the bot copy it would not. This is the settle-window clash listed under the owner points below.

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

**D8.1 verdict: met.** Every injected fault got a deny verdict at every size, in the registered run and in the fix-round rerun with the completed recipe, and there were no false denials, either in the clean replay or in the clean twins ('wait' not counted as a denial, D-D8-1). Two qualifications from fix round 1:
- stale targets are caught by the decision-id match. 62% of them are inside the plan bounds;
- with 'wait' counted as a denial, the bot-copy clean twins have 13 false denials. The engine replay still has 0.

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

**D8.2 verdict: met** (fix rerun). The registered run's line in the register says 'failed', and it stays there. It failed on one seed of (a) and on the machine. Both were traced to the harness metric: an order sent under a lower target filled after a later buy went out under a raised target. Against the target in force for that later buy, the excess was below 0. Details are in D-D8-10. Fix round 1 adds the 'target at fill time' reading, on which D8.2 is not met (below and in the verdict table).

The fix changed the metric only. `guards_ref.py` is byte-identical between the two runs. Both D8.2 trials are counted (2.9).

Orders exceeding plan on the sell side do happen, as 2.12 allows. These are the naive sender's over-sells, and the venue refuses most of them for lack of BTC.

**Readings against other targets (fix round 1).** PREREG's metric is "(exposure including fills) - (target + 1 lot)" and does not say which target. Harness (a) was rerun on the 500 counted seeds, reference mode, with three more readings. The verdict metric was reproduced exactly. All readings are taken at every buy fill unless the row says otherwise.

| reading | target used | seeds over 0 (of 500) | max (BTC) | max (lots) |
|---|---|---|---|---|
| fix metric (the verdict, D-D8-10) | the target when the sleeve's most recent buy, in send order, was sent | 0 | -2.42e-07 | below 0 |
| registered metric | the target when the fill's own order was sent | 1 | 0.000493 | 1.90 |
| **target at fill time** | the target in force when the venue processes the fill | 47 | 0.00174 | 6.69 |
| highest target between send and fill | the highest target in force between the fill's own order's send and the fill | 0 | -2.42e-07 | below 0 |
| send-time audit | at every buy the guard let out: true BTC + the unfilled rest of every buy that can still fill (in transit included) + the order, against the target at that send | 0 | -2.42e-07 | below 0 |

**Target at fill time: 47 of 500 seeds overshoot, max 0.00174 BTC (about 6.7 lots).** Of 8,924 buy fills, 51 are over this bound. In every one of them (51 of 51), the target in force at the fill is below the target in force when the sleeve's most recent buy was sent. So the target was cut while that buy (and any earlier ones) still rested. The guard's own promise holds at every send: the send-time audit and the highest-target reading are both below 0 on every seed. A pre-trade check cannot prevent these overshoots, because no order is sent after the cut. The worst case (seed 20262018023, sleeve core): a buy sent under a target of 0.002 BTC filled after the target was cut to 0 BTC.

The verifier's scratch rerun reported 50 of 500 seeds for this reading. A registered diagnostic (`b_D8_fix1_ties.py`, counted) shows why. The verifier's script takes the last target change stamped at or before the fill's time. In the harness, a cycle at time t processes the venue (arrivals and resting fills up to t) before it applies the target changes due at t. Counted by time stamp, the reading gives 50 seeds (max 0.00174 BTC). Counted by processing order, it gives 47. The 3 extra seeds (20262018006, 20262018255, 20262018322) are fills stamped at the same instant as a target cut and processed just before it (all 3 fills where the two conventions differ sit at a target-change instant). Either way, the cause is the same.

**Owner note (fix round 1).** In-flight counting does not cancel resting buys when a target is lowered. H14V bounds what a buy may add when it is sent, against the target at that moment. A later cut leaves the resting buys in place, and their fills can take the sleeve above the new target (here by up to about 6.7 lots, on a harness whose sender re-posts every 60 s). If V0.11 should keep exposure within the target in force at every moment, it needs a separate rule: cancel or reduce resting buys of a sleeve when its target drops below its in-flight position.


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

For faults whose extra orders are sells (Knight and stale-ack on sell decisions, and the duplicate-fill fault's corrective sells on buy decisions), the breach was an alert and the sells went out (2.12). So D8.3 is not met on the literal reading, where every fault must be blocked.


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

**Orders in transit at a kill (fix round 1).** D-D8-3 said the D8.2 and D8.4 mock has transit delays and late fills. That is true for D8.2 only. In D8.4 every order reaches the venue at the instant it is sent (`D84Run.ref_attempt` calls `venue.receive` at the send time), and the mock is built with no late fills. So no order was ever in transit at a kill, and the reference's rule "absent only if a lookup at least transit_s = 60 s after the send finds nothing" was never exercised. A post-hoc sensitivity (descriptive, counted, D-D8-13) reran the reference on the 10,000 counted schedules. In the 3,466 schedules with an 'after send, before ack' kill, the killed order reaches the venue d seconds after its send. The other schedules cannot differ from the registered run. Any order still in transit when the harness ends its run is delivered before the final audit.

| transit delay d | window | schedules | orders in transit at a kill | duplicate exposure | unresolved | orphans | legs not finished | orders that arrived after being marked absent (schedules) | max duplicate (BTC) |
|---|---|---|---|---|---|---|---|---|---|
| 0 s (control) | w0 | 3,466 | 2,840 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| 0 s (control) | w1m | 3,466 | 2,840 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| 0 s (control) | w1h | 3,466 | 2,840 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| 0 s (control) | unlimited | 3,466 | 2,840 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| U(0, 59) s | w0 | 3,466 | 2,844 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| U(0, 59) s | w1m | 3,466 | 2,844 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| U(0, 59) s | w1h | 3,466 | 2,844 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| U(0, 59) s | unlimited | 3,466 | 2,844 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| U(61, 600) s | w0 | 3,466 | 2,860 | 479 | 0 | 0 | 0 | 720 (696) | 0.006 |
| U(61, 600) s | w1m | 3,466 | 2,860 | 479 | 0 | 0 | 0 | 720 (696) | 0.006 |
| U(61, 600) s | w1h | 3,466 | 2,860 | 479 | 0 | 0 | 0 | 720 (696) | 0.006 |
| U(61, 600) s | unlimited | 3,466 | 2,860 | 479 | 0 | 0 | 0 | 720 (696) | 0.006 |

The control (d = 0) reproduces the registered result: 0 in every column. With d inside 60 s, the reference still has 0 duplicates. Beyond 60 s, 479 of 3,466 schedules (14%) end with duplicate exposure, in every de-dup window. Each attempt has its own id (the epoch), so the venue's de-duplication cannot catch the late copy. The verifier's scratch probe found 337 of 3,466 with other draws, and without delivering the orders still in transit at the end of the run. 198 orders in window 0 were delivered only by that final step.

**Assumption, stated (fix round 1).** D8.4's "met" holds only if **no order ever reaches the venue more than transit_s = 60 s after it is sent**. V0.11 must enforce that, or set transit_s above the longest delay with which the venue can still accept a sent request. A client-side timeout alone is not enough, because a request already on the wire can still arrive. What bounds the delay is the venue side: for example, a venue that rejects signed requests whose timestamp is older than a fixed window. Whether CEX.IO has such a window, and how long it is, was not checked here. Without a bound, a restart soon after a slow send can mark the order absent and send it again.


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
  - Qualifications from fix round 1, which do not change any verdict:
    - D8.1 catches stale targets through the decision-id match, not the plan bounds.
    - D8.2 holds against the target at each buy's send, not against the target in force when a resting buy fills.
    - D8.4 holds only if no order reaches the venue more than 60 s after it is sent.
  - Each reference design is fit to enter V0.11 as a shadow guard, and these tests are the acceptance tests of the V0.11 implementation (section 14).
  - Using any of them on real orders needs the owner's approval and then the 24-hour wait (2.12).
  - These are deterministic guard tests on simulated and replayed order flow. They carry no evidence about money (L0/L1 at most), and nothing here changes a live parameter.
- **D8.5 failed as specified: a plan-derived daily throttle.**
  - At m = 1 it bounds the V7ns flow's buy storms, but not buy loops on days with other planned sleeve flow.
  - Larger multiples are worse.
  - By 2.12 a failed test is not retried in V0.11 with a variant. A per-intent bound (D8.3) is the tested control for runaway buys.
- **Points for the owner and the V0.11 design** (reported, nothing decided here):
  - **Runaway sells cannot be stopped.** 2.12 forbids blocking exposure-reducing sells, so no guard here can stop a runaway sell loop. A sell storm sells what the sleeve holds (D8.5, D8.3). Whether a sell loop on a 0% fee account is an acceptable risk is the owner's call.
  - **Settle window.** The settle rule holds a buy for up to 30 s after a cancel of the same sleeve, and the bot re-posts 10 s after a cancel. V0.11 should wait out the settle window or expect holds. On the bot copy this gave 'wait' on 13 of 27 clean core orders (fix round 1).
  - **Headroom.** As modelled, the headroom brake treats a resting range bid at full size as used headroom and so refuses the core's own buys (D8.6 cost table). Headroom should be split per sleeve.
  - **1-lot tolerance.** The 1-lot tolerance of D8.1 and D8.3 was never tested on orders of 1 lot or less.
  - **Target cuts while buys rest (fix round 1).** In-flight counting does not cancel resting buys when a target is lowered. On D8.2's harness, 47 of 500 seeds end a fill above the target then in force (max 6.7 lots). If exposure must stay within the current target at every moment, V0.11 needs a cancel-on-cut rule.
  - **Transit bound (fix round 1).** D8.4's lookup-before-send is safe only if no order reaches the venue more than transit_s = 60 s after it is sent. V0.11 must enforce that bound on the venue side, or set transit_s above the longest delay with which the venue can still accept a request. A client timeout alone does not bound it.
  - **Decision ids (fix round 1).** D8.1's stale-target detection needs every order to carry the id of the decision it serves. 62% of the stale injections were inside the plan bounds and were caught only by the id.


## Deviations and choices (2.14)

Every choice PREREG leaves open was fixed in `b_D8.py`'s docstring before the registered run. Short form (corrections from fix round 1 are marked):

| id | what |
|---|---|
| D-D8-1 | Reading of 2.12 (a deny on a sell is an alert, and the sell goes out). Primary and literal readings are reported side by side. A third verdict, "wait", holds a buy for up to the 30 s settle window and is not counted as a denial. Fix round 1 adds the reading with "wait" counted as a denial (D8.1). |
| D-D8-2 | V7ns streams are rebuilt from the engine's own output (ledger, range-bid orders and days) and checked against the engine's day-end cash and BTC. There were 0 mismatches at all three sizes. |
| D-D8-3 | The mock CEX.IO for D8.2 and D8.4 is an in-process port of `tests/mock_cex.py` with a simulated clock and the de-dup window as a parameter. **Corrected in fix round 1:** transit delays (0-1 s) and late fills after cancel are used in D8.2 only. In D8.4 every order reaches the venue at the instant it is sent, and the mock has no late fills (p_late = 0). So no order is in transit at a kill, and D8.4 assumes that no order reaches the venue more than transit_s = 60 s after it is sent. That assumption was tested post hoc (D-D8-13). The HTTP mock runs on the wall clock and de-duplicates forever, so it cannot run restart delays of days or 40,000 schedules. The gap scenarios use the copy's real HTTP mock. |
| D-D8-4 | D8.1 fault recipes are as listed. The gap scenarios evaluate only core orders, because the bot carries no intents for its other sleeves. **Corrected in fix round 1:** (a) in the registered run the duplicate-after-settle fault was injected on core trades and range-bid exits only, not on the filled range-bid buys. The fix-round rerun adds those: 168 at each size, all denied. (b) The stale-target fault carries the previous decision's id. It is denied through the reference's `stale_decision` id check, which is not in H1's list. 62% of the stale injections are inside the plan bounds. |
| D-D8-5 | k = 16 (PREREG names k without a value), taken from the bot's chase design. The chase execution model runs on the L.12 replay book, with 1 cycle = 1 minute. Faults are injected on every core decision in isolation. |
| D-D8-6 | Throttle per flow and UTC day. Explained = the approved intents (V7ns decisions, harvest lots). m = 1, with 1.5, 2 and 3 reported. Harvest from 2018 as in batch L. Each harvest lot-log event is one order (the bot's re-pricing of resting harvest buys is not modelled, so order counts are a lower bound). |
| D-D8-7 | D8.6 account model: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M, H_u = 2 C0 + M. The two sleeves are the range-bid timing and a crash-buy on 5-minute closes. Faults are planted. The owner resumes 12 h after a halt that needs the owner. PREREG gives no values for the hard caps or M. |
| D-D8-8 | D8.2 has two harnesses: a seeded discrete-event simulation (500 seeds) and a hypothesis state machine (3,000 examples). |
| D-D8-9 | Development used development seeds and a synthetic toy engine. The gap scenarios were run once blind beforehand (order counts only). One V7ns run at 85 USD under a scratch register was used to read the output's structure (column names and row counts by track); no guard was evaluated on it. This was a small departure from lib's rule that the scratch register never touches real data: the V7ns series is the L.5 benchmark, and no D8 outcome was seen. |
| D-D8-10 | After the registered run: bug in D8.2's harness metric, fixed, and D8.2 rerun in full and counted. Details in the D8.2 section and in `b_D8.py`. `guards_ref.py` was not changed. The registered result (failed) stays in the register and in `out/D8/D8_registered_run.json`. This changed the metric after the outcome was seen. The verifier checked the change independently and judged it a harness-bug fix, not tuning. Fix round 1 also reports the other readings of the metric, including the 'target at fill time' reading, on which D8.2 is not met. |
| D-D8-11 | PREREG says the hypothesis package should be installed "the same version into research_V0.11/cache/pylib". hypothesis 6.175.0 and sortedcontainers 2.4.0 were installed there with pip from PyPI (the same version as the copy in the gap study's scratch folder), not copied from that folder. |
| D-D8-12 | The scratch gap-study harness was ported as text into `b_D8_gap.py`, not imported. Its 24 recipes ran on the current bot copy without errors. |
| D-D8-13 | Fix round 1, after the verifier's findings. `b_D8_fix1.py` (one run) and `b_D8_fix1_ties.py` (one run). The recipes were written before they ran, and no guard or verdict rule was changed. The reruns are four counted variant trials: D8.1-fix1, D8.2-fix1, D8.4-transit-fix1 and D8.2-fix1-ties. (1) The D8.1 engine replay at all three sizes, with the recipe completed and the stale-target reading added. The gap scenarios were not rerun: they inject no D8.1 fault, and the wait reading is arithmetic on D8_gap.json. (2) D8.2 harness (a), reference mode, 500 counted seeds, with the at-fill, highest-target and send-audit readings added. A diagnostic compares the processing-order and time-stamp conventions of the at-fill reading. (3) D8.4 with orders in transit at an after-send kill: d = 0 (control), U(0, 59) s and U(61, 600) s; reference protocol; the 3,466 affected schedules; every window. (4) Records: D8.json gets the added key `code_by_run` (nothing else changed); regression_seeds.json is completed. Every registered counter of the D8.1 replay and every aggregate of the D8.2 verdict metric was reproduced exactly (asserted). The note that `b_D8_fix1.py` tried to attach to the D8.2 fix rerun's register line was not written (see Trial records). |

**Regression seeds kept** (section 14: a failing seed is kept as a regression test). All are in out/D8/regression_seeds.json:
- D8.2, registered run (old metric): seed [20262018479]. Its values now: registered metric 0.000493 BTC, fix metric -3.47e-05 BTC, target at fill time -3.47e-05 BTC.
- D8.2, the machine's falsifying example. hypothesis stored no example, so it is kept as an explicit replay reconstructed from the recorded message: new_target(lvl=1), send(side=buy, q=5, verdict=allow), new_target(lvl=2), send(side=buy, q=3, verdict=allow). The guard's verdicts are ['allow', 'allow']. The fixed invariant holds: True. The registered invariant gives "sleeve core: 0.00080000 > target 0.00050000 + 1 lot", which is the recorded message.
- D8.2, target at fill time (fix round 1, descriptive): the 47 seeds over that bound, cause: target cut while buys rest.
- D8.5 failing loops (flow, side, loop, intent index j): 38 in all, 85.0 USD: 0; 250.0 USD: 21; 1000.0 USD: 17.
- D8.4 transit (fix round 1, descriptive): no failure for d = 0 or U(0, 59) s. For U(61, 600) s there are 1,916 failing (seed, window) pairs, the same 479 schedules in every window. D8_fix1.json and regression_seeds.json hold the first 400 pairs (100 schedules), because the run capped the list. The rest can be regenerated exactly with `b_D8_fix1.d84t_batch` on the counted seeds (the transit draws are seeded by the schedule's seed).
- D8.1 fix-round injections missed: 0. D8.4 registered: none. D8.6: none.

## Trial records (2.9)

Every arm was registered in `out/trials.jsonl` (written through `trials.Trials`) before it ran: family `deterministic`, one trial per entry. Each arm's key covers its config, its data window and the SHA-256 of every code file it uses (`b_D8.py`, `b_D8_sim.py`, `b_D8_gap.py`, `guards_ref.py`, `lib.py`, `lib_engine.py`, `lib_stats.py`). One `vault_open` was counted, because D8.5 reports S3 false halts.

D8.2 counts as two trials:
- the registered run (key dfc6b1bf..., failed);
- the fix rerun (key b20d421c..., passed). It got a new key because `b_D8_sim.py` changed.

The fix rerun b20d421c... **is the rerun of dfc6b1bf... (D-D8-10).** Its register line says kind `test` with no rerun note, because lib.Register marks only same-key reruns as `variant` with note `rerun`. Fix round 1 tried to attach this note to its register line. It could not: `trials.Trials.add` keeps one line per key and status and returned the existing `passed` line unchanged, so no line was written. The link is recorded here and in D8_fix1.json instead. Writing it under another status (for example `archived`) would have misstated the trial. The last clause of item (4) in `b_D8_fix1.py`'s docstring therefore did not take effect.

Fix round 1 adds four counted variant trials (family `deterministic`): D8.1-fix1 (passed), D8.2-fix1 (ran, descriptive), D8.4-transit-fix1 (ran, descriptive) and D8.2-fix1-ties (ran, descriptive).

Batch D8 adds 11 deterministic trials and 1 vault_open to the register: the 6 entries, the D8.2 fix rerun, and the 4 fix-round variants.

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
| variant | deterministic | D8.1-fix1 rule_enforcement_reliability-H1: engine replay rerun with the completed D-D8-4 recipe and the stale-target reading (batch D8 fix round 1) | registered |  | 2f28b46233763e3f | fix round 1 (D-D8-13): rerun of the D8.1 engine replay (recipe completed, stale reading); gap scenarios not rerun |
| variant | deterministic | D8.2-fix1 rule_enforcement_reliability-H14V: harness (a) rerun with the target-at-fill-time readings (batch D8 fix round 1) | registered |  | 3550b7297f7f6ac3 | fix round 1 (D-D8-13): rerun of D8.2 harness (a), reference mode, with added readings; descriptive, the verdict metric unchanged |
| variant | deterministic | D8.4-transit-fix1 rule_enforcement_reliability-H8V: orders in transit at a kill, post-hoc sensitivity (batch D8 fix round 1) | registered |  | 597da026ec739462 | fix round 1 (D-D8-13): post-hoc sensitivity, orders in transit at a kill; descriptive, no decision |
| variant | deterministic | D8.1-fix1 rule_enforcement_reliability-H1: engine replay rerun with the completed D-D8-4 recipe and the stale-target reading (batch D8 fix round 1) | ran | 14753 | 2f28b46233763e3f |  |
| variant | deterministic | D8.1-fix1 rule_enforcement_reliability-H1: engine replay rerun with the completed D-D8-4 recipe and the stale-target reading (batch D8 fix round 1) | passed | 14753 | 2f28b46233763e3f | fix round 1 (D-D8-13): injected missed {85.0: 0, 250.0: 0, 1000.0: 0} of {85.0: 4012, 250.0: 4143, 1000.0: 4319} (recipe completed: dup_settled on filled bid bu |
| variant | deterministic | D8.2-fix1 rule_enforcement_reliability-H14V: harness (a) rerun with the target-at-fill-time readings (batch D8 fix round 1) | ran | 500 | 3550b7297f7f6ac3 | reported, no decision; verdict metric reproduced; target at fill time: 47 of 500 seeds over, max 0.00174 BTC; send audit max -2.42e-07 |
| variant | deterministic | D8.4-transit-fix1 rule_enforcement_reliability-H8V: orders in transit at a kill, post-hoc sensitivity (batch D8 fix round 1) | ran | 41592 | 597da026ec739462 | reported, no decision; dup/unresolved/orphans/not done by window: {'d0': {'w0': (0, 0, 0, 0), 'w1m': (0, 0, 0, 0), 'w1h': (0, 0, 0, 0), 'unlimited': (0, 0, 0, 0 |
| variant | deterministic | D8.2-fix1-ties rule_enforcement_reliability-H14V: target-at-fill-time reading, processing order vs time stamp (batch D8 fix round 1, diagnostic) | registered |  | e62ef724356e7a8b | fix round 1 (D-D8-13): diagnostic of the at_fill tie convention; descriptive, no decision |
| variant | deterministic | D8.2-fix1-ties rule_enforcement_reliability-H14V: target-at-fill-time reading, processing order vs time stamp (batch D8 fix round 1, diagnostic) | ran | 500 | e62ef724356e7a8b | reported, no decision; at_fill seeds over: processing order 47, time stamp 50; differing fills 3, all at a target-change instant: True |

## Code and outputs

Three code states produced the numbers above. Which run produced which arm:

| run | arms it produced | b_D8.py | b_D8_sim.py | b_D8_gap.py | guards_ref.py | lib.py | lib_engine.py | lib_stats.py |
|---|---|---|---|---|---|---|---|---|
| registered run (2026-12-17 13:53-14:01) | D8.1 (replay and gap scenarios), D8.3, D8.4, D8.5, D8.6, and the registered (failed) D8.2 | 0bd7b10c71e125e3 | 889e695aa8a976aa | 5fa3149991e28123 | 749d1cb6494ab0e9 | 1bd103fe755d5289 | 0c0075eeccf5629a | 369b25b704717cec |
| D8.2 fix rerun (14:06-14:08) | D8.2 (verdict) | 658cf3c046b5cd30 | fa1a5262489e2467 | 5fa3149991e28123 | 749d1cb6494ab0e9 | 1bd103fe755d5289 | 0c0075eeccf5629a | 369b25b704717cec |
| fix round 1 (2026-12-22) | D8.1-fix1, D8.2-fix1, D8.4-transit-fix1, D8.2-fix1-ties | 658cf3c046b5cd30 | fa1a5262489e2467 | 5fa3149991e28123 | 749d1cb6494ab0e9 | 1bd103fe755d5289 | 0c0075eeccf5629a | 369b25b704717cec |

Fix-round files: `b_D8_fix1.py` 1985b244f2ef7558...; `b_D8_fix1_ties.py` aa5fe9e886f09596...; `b_D8_report.py` (this renderer) cbc9c469fe8f35d6.... The verifier reran D8.1, D8.3, D8.5 and D8.6 and the whole of D8.4 with the D8.2-fix-rerun code under a temporary register. All outputs matched D8.json, so the code change between the registered run and the D8.2 fix rerun touched no number outside D8.2. D8.json now carries the same table under `code_by_run`. Its key `code` still holds the D8.2 fix rerun's hashes.

- out/D8/D8.json (every number of the registered run and of the D8.2 fix rerun), out/D8/D8_registered_run.json (the registered run as written), out/D8/D8_gap.json (the bot-copy scenarios, every core order with its verdict), out/D8/regression_seeds.json, out/D8/run_log.txt, out/D8/D8_gap_stdout.txt, out/D8/D8_fix1.json (fix round 1: every new number, per-seed D8.2 readings), out/D8/D8_fix1_ties.json (the at-fill tie diagnostic), out/D8/stdout_fix1.txt (the fix-round run's output), out/D8/RESULTS_D8.md (this file, written by b_D8_report.py)

## Verification log

Fix round 1: the adversarial verifier found 8 issues, all minor. Each one and its outcome:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | D8.2 changed its metric after the outcome was seen (D-D8-10). The verifier accepts the fix, but one reading is not reported: against the target in force at fill time, 50 of 500 seeds overshoot (max 0.00174 BTC, about 6.7 lots), from target cuts while buys rest. | Fixed. Harness (a) was rerun (D8.2-fix1, counted). The verdict metric was reproduced exactly, and the readings table was added under D8.2. Target at fill time: 47 of 500 seeds by processing order, 50 by time stamp (the verifier's convention; a registered diagnostic shows the 3 extra seeds are fills at the instant of a cut). Max 0.00174 BTC (6.7 lots). All 51 fills over the bound follow a target cut while buys rested. The highest-target-between-send-and-fill reading and the send-time audit are below 0 on every seed. The owner note was added: in-flight counting does not cancel resting buys when a target is lowered. The literal-reading cell of D8.2 now says 'not met'. |
| 2 | minor | D8.1: every stale-target injection is denied only through the reference's decision-id check (stale_decision), which is not in H1's or PREREG's list. About 63% are inside the plan bounds. | Fixed. The D8.1 replay was rerun (D8.1-fix1, counted) with each stale injection checked again under the current id: 278 of 442, 291 of 468, 319 of 514 at 85, 250 and 1,000 USD (62% overall). These match the verifier's numbers. RESULTS now says that stale-target detection rests on the decision-id match, with a table and a V0.11 requirement. |
| 3 | minor | D8.1's "met" depends on 'wait' (D-D8-1) not counting as a denial. In the gap-scenario clean twins, 13 of 27 clean core orders got 'wait' (9 buys held, 4 sells alerted). The engine replay has 0 waits only because it models no cancel and repost. | Fixed. A 'wait counted as denial' reading was added to the D8.1 verdict row and section: engine replay 0, bot-copy clean twins 13 of 27 (9 buys, 4 sells), with why the replay cannot produce a wait. The verdict stays 'met' on PREREG's "clean replay" (V7ns), as the verifier also reads it. |
| 4 | minor | Five arms (D8.1, D8.3-D8.6) came from earlier code (b_D8.py 0bd7b10c..., b_D8_sim.py 889e695a...), but RESULTS and D8.json listed only the post-fix hashes. | Fixed. 'Code and outputs' has a table of the three code states and the arms each produced. D8.json gets the added key `code_by_run`; nothing else in D8.json changed (asserted). No number is affected, as the verifier's reruns showed. |
| 5 | minor | regression_seeds.json was overwritten by the D8.2 rerun and no longer held seed 20262018479, the machine's falsifying example or D8.5's failing loops. | Fixed. regression_seeds.json now holds: seed 20262018479 with its values under both metrics; the machine's example as an explicit replay (reconstructed from the recorded message, because hypothesis stored none; the replay gives exactly that message under the registered invariant and passes the fixed one); D8.5's 38 failing loops; the D8.2 at-fill seeds; and the D8.4 transit failures. |
| 6 | minor | D8.4's harness delivers every order at the instant it is sent, so the reference's 'absent only after transit_s' rule was never exercised; D-D8-3 wrongly says D8.4 has transit delays and late fills. Verifier probe: U(0,50) s 0 duplicates; U(61,600) s 337 of 3,466 schedules duplicate. | Fixed. D-D8-3 is corrected, and the assumption (no order reaches the venue more than 60 s after it is sent; V0.11 must enforce it) is stated under D8.4, in the verdict table and in the consequences. A post-hoc sensitivity was run (D8.4-transit-fix1, counted, descriptive). Control d = 0: 0 failures. U(0, 59) s: 0 duplicates in 3,466 schedules. U(61, 600) s: 479 of 3,466 schedules duplicate in every window. The verifier's 337 used other draws and did not deliver orders still in transit at the end of the run. |
| 7 | minor | The literal readings are labelled inconsistently: D8.2 (79,387 over-plan sells let out) and D8.3 (sells after a breach let out) are not met on the literal reading but were not labelled so. | Fixed. Both literal-reading cells now say 'not met', with the reason, like D8.1, D8.5 and D8.6. The D8.3 section says so too. |
| 8 | minor | Small recipe and record gaps: duplicate-after-settle was injected on core buys only, not on the 168 filled range-bid buys (D-D8-4 says every clean order); the D8.2 fix rerun is registered as kind 'test' with no rerun note. | Fixed in part. The recipe gap was noted, and closed: the D8.1-fix1 rerun injects the fault on every filled range-bid buy, 168 of 168 denied at each size. D-D8-4 is corrected. The register note could not be written: trials.Trials keeps one line per key and status, and using another status would misstate the trial. So the link 'b20d421c... is the rerun of dfc6b1bf... (D-D8-10)' is recorded in Trial records and in D8_fix1.json. |

No verdict changed. The final primary verdicts are: D8.1 met, D8.2 met (fix metric), D8.3 met, D8.4 met (under the stated transit assumption), D8.5 NOT met, D8.6 met. Literal readings: not met for D8.1, D8.2, D8.3, D8.5 and D8.6; D8.4 same as primary.
