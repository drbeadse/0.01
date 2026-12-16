# Gap study: does the planned invariant layer (I1-I12, O1-O8) catch the faults that actually cost money, fast, without crying wolf, and are its safe actions safe?

Study requested by the completeness critic. Scope: the invariant layer that `self_improving_loop.md` 4.6 adopts as build step 1 (I1-I12 of
`executor_money_path.md` Q7, O1-O8 of 4.6, the W2/W4 tracking rule and the L0-L3 safe-action ladder), measured against the frozen fault
catalogue below. Everything runs on read-only exported copies under
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/invariants/` (`audited/` = `git archive a3240b0`, `current/` = a copy of the working
tree taken 2026-12-16 00:09 UTC). No repository file is modified; monkeypatches live in the scratch harness only.

## 0. PRE-REGISTRATION (written 2026-12-16 00:40 UTC, before any fault run, clean run or replay; not edited after results)

### 0.1 Questions
- **Q1 coverage.** For each fault of the frozen catalogue (0.2), reproduced on the copy's own `tests/mock_cex.py` with the helpers of
  `tests/test_v008_safety.py` part F (`reset`, `new_bot`, `go_live`, `steps`), which invariant detects it, and after how many executor
  steps / balance reads from the fault's onset?
- **Q2 safe actions.** Where the ladder registers an L2 action for the detecting invariant (0.5), does applying it bring the account's
  tracking error to the V7ns target within 1 lot inside 6 simulated hours, with at most one extra trade, without ever blocking an
  exposure-reducing sell?
- **Q3 false alarms.** How many L1 alerts per simulated week per account does the layer raise on clean runs: (i) a Hypothesis
  `RuleBasedStateMachine` on the mock exchange; (ii) a shadow replay of the executor on the stored CEX.IO minute bid/ask
  (2024-09-30..2026-12-09)?
- **Q4 cost.** CPU time and memory of the checker per executor step, against the executor step itself, scaled to the 4 GB target PC.
- **Q5 drift.** Does any answer differ between the audited commit (a3240b0) and the current working tree?

### 0.2 Fault catalogue (frozen now)
Severity tags are the audit's own (executor_money_path.md, engine_architecture.md). Tags for the V0.08/V0.09 bugs (which the audit lists as
fixed without tags) are set here, before running. **Primary set = MONEY-LOSING or MONEY-STUCK (also "-> MONEY-STUCK")**, the set the
95% threshold applies to. Secondary = MONEY-IDLE. Tertiary = WRONG-NUMBER, SILENT, COSMETIC (reported, no threshold).

| id | tag (class) | reproduction on the mock (fault run) | clean twin (same script, no fault) | onset |
|---|---|---|---|---|
| E01 | MONEY-STUCK (P) | 'entry' halt mode, harvest real $40, books off by 0.001 BTC for 5 steps -> balance halt (entry-only); books fixed; clock +31 min | no injected mismatch | first step after the entry-only halt expired |
| E02 | MONEY-STUCK+WN (P) | harvest paused, cash 48 > budget_in 46, blocked 2 h -> release; 1 h later release again | cash = budget_in | the first release step |
| E03 | MONEY-STUCK (P) | (a) `stop_buys` set, harvest real; (b) N lots all open with cash >= minimum after a -10% move | (a) no stop_buys; (b) price flat | the step the state arises |
| E04 | MONEY-STUCK (P) | baseMin 0.00026, mid 50,000, harvest cash = min x 1.0005, ask above mid | cash = 1.5 x min | first harvest step |
| E05 | MONEY-STUCK (P) | core holds 50% target, `max_order_usd` = 9 (min about 12.6), target -> 0 | no cap | the step the target drops |
| E06 | MONEY-STUCK (P, dormant) | `exec_split` on, depth 0.0001 BTC within 0.1%, core buy | `exec_split` off | first core order |
| E07 | WN->MONEY-IDLE (S) | harvest places its buy, core buys in the same step | no harvest buy that step | that step |
| E08 | WRONG-NUMBER (T) | harvest buy partly filled | not partly filled | the step after the partial fill |
| E09 | MONEY-IDLE (S) | lab sleeve with one rule, trial share 10%, account $45 | account $450 | first lab step |
| E10 | MONEY-IDLE (S) | bid window, first bid refused post-only | no refusal | the refusal step |
| E11 | WRONG-NUMBER (T) | manual keep 0.0003 BTC, target 50% | no keep | first core step |
| E12 | WN->MONEY-STUCK (P) | core 0.0003 + manual keep 0.0003 = exchange 0.0006; off -> live | no manual lot | first step after the switch |
| E13 | WRONG-NUMBER (T) | manual keep 0.0003, emergency sale | no manual lot | first step after the sale settles |
| E14 | MONEY-LOSING (P) | core IOC buy filled, process killed before save, restart | restart after a save | first step of the new process |
| E15 | WRONG-NUMBER (T) | the mock takes a hidden $0.40 per fill (not in feeAmount) | no hidden fee | the step after the first fill |
| E16 | SILENT (T) | books off by $0.90 for 100 steps | books exact | first step |
| E17 | WRONG-NUMBER (T, SUSPECT) | sells charged in BTC (0.25%) | fee in USD | the step after the first sell |
| E18 | WRONG-NUMBER (T) | an order reported CANCELLED/0 later shows 0.0001 filled | no late fill | the step after the late fill |
| E19 | WRONG-NUMBER (T) | an order hidden from lookups for 3 min, then filled | not hidden | the step after it is declared lost |
| E20 | COSMETIC (T) | a final order 4 days old | none | that step |
| E21 | WRONG-NUMBER (T) | a $0.30 USD withdrawal inside a fill window | no withdrawal | the step after |
| E22 | COSMETIC (T) | `rebase()` called | not called | that step |
| E23 | MONEY-STUCK (P) | 30 orders already today, core at 50%, target -> 0 | 0 orders today | the step the target drops |
| E24 | MONEY-IDLE (S) | `hv_day` = 40, a harvest lot is bought | `hv_day` = 0 | the step after the lot is made |
| E25 | MONEY-IDLE (S) | plan older than 900 s, core wants to sell | fresh plan | first stale step |
| E26 | MONEY-IDLE (S, SUSPECT) | the mock refuses a core order with HTTP 422 + a minimum text | no refusal | the refusal step |
| E28 | MONEY-LOSING (P) | `verify_execution` whose sell-back is refused | sell-back fills | the step after the test |
| E29 | COSMETIC (T) | a 'test' fill | none | n/a |
| E31 | WRONG-NUMBER (T) | harvest 'shadow' with real lots open | 'paused' | first step |
| E32 | WRONG-NUMBER (T) | harvest TP with a core sell holding BTC | no core sell | the TP step |
| E33 | MONEY-STUCK (P) | 'stop' halt mode, expectation halt, equity recovers | equity recovers, halt lifted (the fix) | first step after recovery |
| E34 | COSMETIC (T) | expired entry-only halt kept in the list | pruned | first step after expiry |
| E35 | MONEY-LOSING by design (P) | harvest lot with its TP sell, manual halt | 'stop new trades, keep protective orders' | the halt step |
| E36 | MONEY-LOSING (P) | 'warn' halt mode, a second copy's order on the account | no second copy | the step it appears |
| E38 | WRONG-NUMBER (T) | harvest P&L inside the twin divergence | no harvest | first step |
| E39 | COSMETIC (T) | two profit % | - | n/a |
| E40 | WRONG-NUMBER (T) | a merge harvest -> core without journal | - | n/a |
| E41 | COSMETIC (T) | price at the sticky-N boundary: page size != sent size | price away from boundary | that step |
| V-a | MONEY-STUCK (P) | V0.08/V0.09 bug 1: harvest sized at the level above market (`hv_px_market` off) | switch on | first harvest step |
| V-b | MONEY-STUCK (P) | V0.09 bug 2: harvest paused/R3 failing holds its cash (`hv_release` off) | switch on | the step release was due |
| V-c | MONEY-LOSING exposure (P) | another install's resting sell cancelled at start (`stale_hold_s` 0) | hold on | first step |
| V-d | WN->MONEY-STUCK (P) | old fills booked as new lots (`old_fill_guard` off) | switch on | the booking step |
| V-e | WRONG-NUMBER (T) | 14-day gap booked as a withdrawal | - | that read |
| V-f | WRONG-NUMBER (T) | stale core decision shown as today's | - | that step |
| V-g | WRONG-NUMBER (T) | post-only verdict overwritten | - | that step |
| F1 | MONEY-LOSING (P) | (a) plan without `dq` while candles are stale; (b) plan without `risk` while the authority would block entries | fields present | the plan's first step |
| F2 | MONEY-LOSING (P) | on-chain data 4 days old, `oc_hold` raised: plan target 0% (was 50%) | hold works: 50% | that step |
| F24 | MONEY-STUCK (P) | `_guards` raises on every step | no exception | first failing step |
| F28 | MONEY-LOSING (P) | `state.json` truncated, restart, harvest lot with a resting TP sell | readable state | first step of the new process |
| F42 | MONEY-STUCK (P) | executor thread hangs (no step for 10 min) | steps run | first missed step |

E27, E30 and E37 do not exist in the audit (numbering gaps). E42-E47 (outside E01-E41) are not in the catalogue.
Primary set: E01, E02, E03, E04, E05, E06, E12, E14, E23, E28, E33, E35, E36, V-a, V-b, V-c, V-d, F1, F2, F24, F28, F42 = **22 faults**.

### 0.3 The checker (implemented literally from the specs; no invariant is widened to catch a fault after a run)
A scratch module reads `LiveBot.st`, `last_bal`, the bot's own methods (`free_usd`, `hv_*`, `blocked`, `explain`) and the mock exchange's
state through what the API would return (balances, open and archived orders), after every executor step; I7a and I10 also wrap
`venue.place` (they are "in `_place()` before sending" in the spec). Definitions:
- I1 |exchange BTC - books BTC| > tol1 (USD/mid), skipped while an order is 'sent'/'unknown' or `_need_bal` is set (the next balance read decides); running residual kept.
- I2 |exchange USD - expected USD| > tol2; expected = first read + detected flows + sum of fill cash (from order records, exchange fees) since then.
- I3 harvest cash + pending < -$0.01 or > exchange USD + tol2; core implicit cash `eq_used - core.btc x mid` < -tol2.
- I4 `free_usd()` > fresh exchange free USD - harvest true free cash - buys this step + tol2.
- I5 a sleeve that holds or reserves money cannot place a minimum order at its actual order price (harvest: cash vs `min_usd(ask) x (1+fee) x 1.01`, or N <= lots, or a lasting no-buy) and is not released within X hours. L0 = the instantaneous condition; L1/L2 after X.
- I6 the same sleeve gets the same refusal code (exch_min, no_cash, exchange reject) >= N times within 1 h.
- I7a an order reaches `venue.place` without a persisted record on disk; I7b an open or filled (last 24 h) 'bl' order on the exchange has no record.
- I8 the harvest's gate differs from `blocked(entry=True, sleeve='harvest')`, or an expired entry-only halt is still in `st['halts']`.
- I9 `0 < max_order_usd < min_usd x 1.02`; or a daily cap (all sleeves 30, harvest 40) or a pause blocks an exposure-reducing sell the books want.
- I10 order price outside the collar: buy > ask x c (IOC <= ask x 1.003 allowed), sell < bid / c; resting buy > ask or resting sell < bid.
- I11 any sleeve book < 0, `manual.keep > manual.lot`, a lot q <= 0, harvest lots > 20, sum of sleeve BTC > exchange BTC + tol1.
- I12 a 'release' event with no cash decrease; the page's next harvest size != the size `_harvest` would send.
- O1 plan age > `plan_max_age_s` (900 s). O2 the last executor step did not complete (L1 after 60 s without a completed step; runs outside the step). O3 an enabled sleeve with money that can never place a minimum order (`explain` too_small, lab/bid/swing feasibility). O4 account BTC deviates from the V7ns target by more than 1 lot (0.00026 BTC), by cause. O5 live price older than 120 s, or on-chain data older than 3 days (read from what the engine knows: `plan['onchain']`). O6 measured taker fee > 0 on 2 fills after a 0 regime. O7 a 'twin' halt or warning, or an unknown 'bl' order sent after this copy started. O8 exchange clock offset > 5 s.
- Severity and grace (L1): books (I1-I4, I7b, I11) after g consecutive breached checks; I5/O4 after X hours; I6 at N; I7a, I8, I9, I10, I12, O6, O7, O8 immediate; O1/O5 after grace o; O2 after 60 s; O3 immediate (info).

### 0.4 Tolerance variants (every combination counts as a variant)
tol1 = tol2 in {0.25, 0.50, 1.00} USD; g in {1, 2, 3}; collar c in {1.003, 1.005, 1.010}; X in {1, 6} h; N in {3, 6}; o in {0, 15 min}:
3 x 3 x 3 x 2 x 2 x 2 = **216 variants**. The checker logs the raw margin of every invariant at every check, so every variant is
evaluated offline on the same runs (no re-run per variant).
**Selection rule (fixed now):** using clean in-sample data only (replay 2024-09-30..2025-12-08 plus the tuning seeds of the state
machine), keep the variants with <= 0.5 false L1 alerts per simulated account-week; among them take the smallest tol, then smallest g,
c, X, N, o. If none qualifies, take the lowest rate and report a failure. The fault catalogue is NOT used for tuning. Coverage (Q1) is
reported at the frozen variant (primary) and across all 216 (sensitivity).
**Held-out:** 2025-12-09..2026-12-09 (the last 365 days of the CEX.IO series), opened once, with the frozen variant, plus a fresh set of
state-machine seeds run once.

### 0.5 Safe actions registered now (from the 4.6 ladder; one per invariant, no others)
I1/I11/I7b: re-read books from the exchange snapshot (the core absorbs the residual, after the same picture on 2 reads), then W2 re-sync;
L3 kill (cancel all, stop new orders, keep positions) if I1 is still breached after 3 L2 attempts or is a duplicate-instance breach.
I3/I5/I8/O4: release reserved sleeve cash to the core, then W2 re-sync (IOC at the touch) if the deviation is still > 1 lot after 6 h.
I10: cancel the out-of-collar order (L3 kill on a second one in 24 h). O1/O5: hold the last full-data V7ns target; block entries, never exits.
O2: restart the stuck job. O6: execution back to maker-first. O7: L3 kill. I2, I4, I6, I9, I12, O3, O8: L1 alert only (no L2 in the ladder).
Q2 metric: TE = |exchange BTC - V7ns target x account equity / mid| in BTC at detection + 6 h; pass = TE <= 0.00026 BTC AND filled orders in
the window minus the clean twin's <= 1 AND zero steps in which an exposure-reducing sell the books want is blocked by an L2/L3 action.

### 0.6 Measurement rules
- Detection: first step s >= onset where some invariant breaches (L0) in the fault run and not at the same step of the clean twin.
  Steps-to-detect = s - onset (0 = the onset step's own check). Pass = <= 1. Each harness step forces a balance read (as part F's helper),
  so 1 step = 1 balance read here; production reads every 30 s with a 10-s step.
- A fault that cannot be reproduced on the mock is listed as such; the 95% threshold is reported both over reproduced primary faults and
  conservatively with unreproduced ones counted as misses.
- Q3 false alarm: an L1 alert in a clean run that is not explained by a catalogued fault signature present in the oracle state at that
  moment (unbooked 'bl' fill, BTC-charged sell fee, late fill after a final status, duplicate after 'lost'). Alerts that are explained are
  reported as true detections, not dropped.
- Replay: `replayvenue.ReplayVenue`, one step per minute (the data's resolution), book rows from cex_bid/cex_ask closes, top sizes drawn
  from the S13/S15 live samples, trade rows from the minute bid low / ask high; Bitstamp minute closes as the engine's live reference;
  daily V7ns targets from `vol_core` (`run('cex0', frozen=True, no_rf=True, short=0.)`); account $90; core only (harvest, bid, swing, lab
  off: the loop spec's incumbent); fees 0/0 (measured) and a stress run at 0.25% per side on the held-out year. Monthly chunks run in
  parallel, each from a fresh $90 start.
- State machine: rules = deposit, withdrawal, restart, kill between `_place` and save, partial fill, late fill after cancel, 429, 5xx,
  timeout (the mock processes then drops the connection), post-only refusal, price jump (0.3-3%), new V7ns target, time advance.
  Fee settings: 0%, 0.10%, 0.25% in USD, and 0.25% charged in BTC on sells (E17). Seeds fixed (derandomize) for tuning; a different
  seed database for the held-out run.
- Multiple testing: Q1/Q2 are deterministic per fault (no p-values); Q3 is one pre-registered comparison of a rate with a bound on the
  held-out data. All 216 variants and every extra variant tried are counted in the final tally.

### 0.7 Known limits stated before running
- Engine faults (F1, F2, F24, F28, F42) are reproduced at the executor boundary (the plan the executor receives, an exception in a step,
  a corrupt file, a missing step), not by running the engine.
- The mock and the replay venue fill differently from CEX.IO (no queue on the mock, minute resolution on the replay). Their false-alarm
  rates are lower bounds on the noise of a real exchange for the book invariants.
- O2 and F42 can only be detected by a checker that runs outside the executor step; the harness runs it from the outside.

### 0.8 Freeze record (written 2026-12-16 01:45 UTC, after the in-sample runs, before any held-out run)
Implementation corrections made after the first harness runs and before tuning (each re-run on the in-sample data, none uses held-out data):
1. O4 now honours the W2 rule's typed reasons literally ("no typed reason (user halt, pending order)", 4.2 W2). First version: none;
   second: any core chase; final ("typed2"): a live core order, or a chase that placed an order in the last 30 minutes, or a manual halt.
   A chase that cannot place (a cap, a pause) is not a typed reason (found on E23: the blocked chase hid the stuck sell from O4).
2. Scenario repairs: injected harvest lots are made with the ladder's own `open_lot` (hand-made lots lacked `ent` and made `_harvest`
   raise every step); E03b uses a USD-denominated minimum and a closed daily gate (with the BTC minimum the resting buy fills on the way down
   and the stuck state never forms); E06 uses a 37.6$ gap (3 slices of 12.53$ < 12.61$); E26 raises the refusal as an HTTP 422 exception;
   E28 refuses the sell-back through the bot's own api factory; the I7b check counts a filled unknown order only for 24 h after its fill.
3. Oracle signatures for clean-run classification: unbooked fill, unknown open order (after a kill), BTC-charged sell fee, deposit not
   recorded, exit blocked by a pause or cap while a sell chase exists, and "account too small for one V7 step" (O3 is then a true statement).
4. I7a (write-ahead) is excluded from detection credit and from false-alarm counts: it fires on every order in both trees (the code has no
   write-ahead), so it cannot discriminate; reported separately.

**Frozen variant (selection rule of 0.4 applied to in-sample replay 62.1 weeks + state machine 35.2 weeks, 4 fee settings x 261 examples):
tol = 0.25 USD, g = 2 consecutive checks, collar c = 1.003, X = 1 h, N = 3, o = 0.** 144 of 216 variants met <= 0.5 false alerts/week;
all variants with g = 1 failed (2.70-2.73/week, almost all I2 transients while a deposit waits for its second balance read).
In-sample pooled rate of the frozen variant: 0.144 false alerts per account-week (replay 2 O4 / 62.1 weeks; machine 6 I6 + 3 I9 + 3 O4 /
35.2 weeks). Held-out data (replay 2025-12-09..2026-12-09 and the state machine with seed 20261216) have not been run yet.

## 1. RESULTS (appended after the runs; sections 0.1-0.8 above were not edited after results, except the clock time of 0.8)

### 1.0 Answer in one paragraph
The planned layer is worth building, but it does not yet do what the loop spec assumes. At the frozen tolerances it catches **19 of 22**
money-losing or money-stuck faults within one executor step on a differential test, but only **18 of 22** with an invariant that
addresses the fault's own mechanism (82%, under the 95% threshold). It misses: another install's order cancelled at start (V-c), an engine
safety stage that fails open (F1), the on-chain hold failing (F2: seen only as stale data, then late), and the manual halt that cancels
protective sells (E35). The registered safe actions repair **12 of 22** within 6 hours with at most one extra trade (threshold not met).
They do nothing for caps and halts (E05, E06, E33). The L3 kill blocks a V7 exit for 355 minutes (F24). Applied to clean runs, three of
the safe actions do harm:
- release + re-sync dismantles a harvest that is working as designed;
- the rebase cancels another install's resting sell (V0.08 bug 3 again);
- the re-sync tries every hour to buy against a Risk Authority block.

False alarms at the frozen tolerances:

| data | false alerts per account-week | result vs the 1/week bound |
|---|---|---|
| CEX.IO minute replay, held-out year | 0.019 | pass |
| pooled held-out (replay + state machine) | 0.45 | pass |
| state machine alone, raw | 1.6 | fail |
| state machine alone, after review | 0.88 | pass |

Most of the state-machine noise is repeated "Insufficient funds" refusals after a lost connection. The checker costs about 0.08 ms per
step, against about 5 ms for the executor step. The audited commit and the current tree behave the same on every scenario.

### 1.1 What was run (counts)
- Fault catalogue: 49 scenarios (E01-E41 that exist, E03 split a/b, V-a..V-g, F1a/F1b, F2, F24, F28, F42, plus R10 for the current tree's
  V0.10 reserve), each as a fault run and a clean twin, on both copies = 196 runs.
  - Not reproduced:
    - E10 (needs V7's bid plan fields);
    - E29, E39, E40 (no state to observe);
    - E19 (the chase waited for the 'lost' order and did not re-place inside the 140-s window, so no duplicate formed).
- Safe actions: the 24 primary scenarios + R10, fault and clean, with the policy live, 6 simulated hours each, on both copies.
- Clean runs:
  - CEX.IO minute replay: 626,115 in-sample minutes (62.1 weeks) and 525,600 held-out minutes (52.2 weeks).
  - State machine: 4 fee settings x about 260 examples, in-sample (35.2 simulated weeks) and held-out (19.3 weeks).
  - Stress: the held-out replay again at 0.25% per side (section 1.5).
  - Churn check: two in-sample replay months with the safe-action policy live (section 1.5).
- Variants counted:
  - 216 tolerance variants;
  - 3 definitions of O4's typed reason (2 discarded before tuning);
  - 1 post-hoc reviewed classification of held-out alerts (reported beside the raw one);
  - 1 condition-level detection rule (reported beside the strict one);
  - total: 221.
- Held-out opened once: replay fee 0 at 01:45 UTC, the state machine with seed 20261216 right after, and the 0.25% stress replay
  (`work/HO_OPENED.txt`).

### 1.2 Q1 coverage matrix (audited a3240b0; the current tree is identical cell for cell)
Cell = executor steps from the fault's onset to the first breach that the clean twin does not have, at the frozen variant
(tol 0.25 $, g 2, collar 1.003, X 1 h, N 3, o 0). A star marks an invariant that addresses the fault's own mechanism.

Columns:
- "strict" = first differential breach of any invariant;
- "on-mech" = first differential breach of a starred invariant;
- "at onset" = starred invariants breached in the fault run at onset, even when the clean twin shares them (condition-level).

Class: P = money-losing or money-stuck (the threshold set); S = money-idle; T = wrong number, silent or cosmetic. In each one-step
check, 1 step = 1 balance read here; in production 1 step = 10 s and a balance read every 30 s.

| fault | class | I1 | I2 | I3 | I4 | I5 | I6 | I7b | I8 | I9 | I10 | I11 | I12 | O1 | O2 | O3 | O4 | O5 | O6 | O7 | O8 | strict | on-mech | at onset (cond.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E01 | P |  |  |  |  | 0* |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5,I8 |
| E02 | P |  |  |  |  | 0* |  |  |  |  |  |  | 2* |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| E03a | P |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| E03b | P |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| E04 | P |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| E05 | P |  |  |  |  |  | 1* |  |  | 0* |  |  |  |  |  |  | 0 |  |  |  |  | 0 | 0 | I6,I9 |
| E06 | P |  |  |  |  |  | 1* |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  | 0 | 0 | I6,O4 |
| E07 | S |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  | 0 | 6 |  |  |  |  | 0 | 0 | I4 |
| E08 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| E09 | S |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  | 0 | 0 | O3 |
| E11 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 6* |  |  |  |  | 6 | 6 | - |
| E12 | P | 0* |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I11 |
| E13 | T | 0* |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I11 |
| E14 | P | 0* | 0* |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I2,I7b |
| E15 | T |  | 3* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3 | 3 | - |
| E16 | T | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I1 |
| E17 | T |  |  |  |  |  | 9* |  |  |  |  |  |  |  |  |  | 11 |  |  |  |  | 9 | 9 | - |
| E18 | T | 0* | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I2 |
| E19 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| E20 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| E21 | T |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I2 |
| E22 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| E23 | P |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  | 0 |  |  |  |  | 0 | 0 | I9 |
| E24 | S |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I9 |
| E25 | S |  |  |  |  |  |  |  |  | 0* |  |  |  | 0* |  |  | 0 |  |  |  |  | 0 | 0 | I9,O1 |
| E26 | S |  |  |  |  |  | 1* |  |  |  |  |  |  |  |  |  | 3 |  |  |  |  | 1 | 1 | I6 |
| E28 | P | 0* | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I2,I7b |
| E31 | T |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I3 |
| E32 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| E33 | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  | 0 | 0 | O4 |
| E34 | T |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I8 |
| E35 | P |  |  |  |  | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | - | - |
| E36 | P |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  | 0* |  | 0 | 0 | I7b,O7 |
| E38 | T |  |  |  | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | - | - |
| E41 | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| V-a | P |  |  |  |  | 0* | 2* |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| V-b | P |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I5 |
| V-c | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| V-d | P | 1* | 1 |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I11 |
| V-e | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | I2 |
| V-f | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| V-g | T |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| F1a | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | O5 |
| F1b | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | - | - | - |
| F2 | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 6* |  |  |  |  | 6 | 6 | O5 |
| F24 | P |  |  |  |  |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  | 0 | 0 | O2 |
| F28 | P | 0* |  |  |  |  |  | 0* |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 | 0 | I1,I7b |
| F42 | P |  |  |  |  |  |  |  |  |  |  |  |  |  | 0* |  |  |  |  |  |  | 0 | 0 | O2 |
| R10 (current only) | P |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0 |  |  |  |  | 0 | - | - |


**Rates (identical on both trees and across all 216 variants; coverage does not depend on the tolerances tried):**

| set | strict within 1 step | on-mechanism within 1 step | strict, any latency (<= 40 steps) | on-mechanism, any latency |
|---|---|---|---|---|
| primary (22; E03 a+b and F1 a+b count once, both parts needed) | **19 / 22 = 86%** | **18 / 22 = 82%** | 20 / 22 | 19 / 22 |
| secondary (E07, E09, E24, E25, E26; E10 not reproduced) | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| tertiary (19 run) | 7 / 19 | 6 / 19 | 9 / 19 | 9 / 19 |

**The pre-registered 95% threshold is not met** (82-86%; with E10 counted as an unreproduced secondary fault nothing changes, since the
threshold applies to the primary set).

Time to detect, translated to production (10-s step, balance read every 30 s, g = 2):
- Book faults (E12, E14, E16, E18, E28, F28, V-d): L0 at the first read after onset (10-30 s); L1 one read later (about 1 minute).
- Harvest money stuck (E01-E04, V-a, V-b): L0 at once; L1 and the release after X = 1 h. The V0.08/V0.09 state "46 of 91 $ outside V7"
  is therefore caught at L0 within 10 s and released within about 1 hour, not days.
- Caps and pauses that block an exit (E05, E23, E25, E24): I9 at once.
- Repeated refusals (E06, E26): I6 after the third refusal (one more step).
- Late detections:
  - E11 and F2: 6 steps, only once the core had finished trading (O4 needs the account to settle off target);
  - E15: 3 steps;
  - E17: 9 steps (see the misses).

### 1.3 Every miss, and the invariant it would need
- **V-c (P) another install's resting sell cancelled at start (stale hold off).** In the first step `_own_stale` records the order and
  cancels it, so no check ever sees an unknown order. Needed:
  - an invariant in `_place`/`_cancel`: "a cancel is never sent for a 'bl' order this process did not send, inside the stale-hold window,
    or before the twin check has spoken";
  - and `stale_hold_s` must not be settable to 0 (E46).
  Worse, the registered L2 rebase (section 1.4) itself cancels unknown open orders: in V-c's clean twin it cancelled the other install's
  sell during the 15-minute hold, recreating the V0.08 bug.
- **F1 (P) engine safety stages fail open.**
  - F1a (stale candles with `dq` lost): O5 fires at onset in the fault run, but also in the clean twin (the data are stale in both), so the
    strict test does not credit it. The layer catches it only if O5 measures data age itself and never reads `plan['dq']`.
  - F1b (`risk` field lost while the Risk Authority would block): nothing fires; the executor buys as told.
  - Needed: **O1b plan completeness**. Every safety field (`dq`, `risk`, `state`, `lessons`) is present or marked "off" by the user, and
    each engine stage stamps success, so that a `try/except: log` path raises a breach (the audit's `stage_fail(money=True)`).
- **F2 (P) on-chain hold fails, target 0%.**
  - O5 (on-chain 4 days old) fires at onset in both runs: the stale data are the cause, and the hold is the bot's own protection.
  - Differential detection comes 6 steps later, by O4, once the account has sold.
  - O5's L2 "hold the last full-data target" arrives after the step that already acted on the bad target. In the L2 run the core sold
    and bought back: 2 extra trades, which fails the safe-action threshold.
  - Needed: O5 and the hold must run in the engine before the plan is published (or as a check in `_place`: "a core target change while
    the on-chain mode is reduced").
- **E35 (P) manual halt cancels protective sells.** Only I5 fires (harvest cash idle), which is incidental. Nothing checks that open lots
  keep their exits. Needed: **I13 "every open lot or position the books mark for an exit has a live protective order, or a typed reason
  the user chose"**.
- **E08 (T)** `hv_reserved` overstates during a partial fill, so `free_usd` is understated by 6.67 $ (reproduced). I4 is one-sided by
  spec. Needed: **I4 two-sided** (|free_usd - true free| <= tol).
- **E17 (T, but it escalates to MONEY-STUCK).** With sells charged in BTC, one fee (0.22 $ at 90 $) leaves the books above the exchange.
  The next "sell all" (target 0%) is refused "Insufficient funds" three times, then every hour: **a V7 exit that never happens.**
  - I1 at 0.25 $ stays silent (0.224 $ < 0.25 $). I6 catches the refusals after 9 steps.
  - Needed: **I1b "a sell refused for insufficient funds while the books say the BTC is there"** (zero tolerance, one refusal), plus the
    audit's E17 fix.
  - Moot while the measured fee is 0%. It matters the day CEX.IO charges sell fees in BTC.
- **E11 (T)** O4 fires only after the core settles (6 steps). This is a design question (is the user's kept BTC part of V7?), not a fault
  of the layer.
- **E15 (T)** hidden 0.40 $ fee per fill: I2 after 3 steps (the bot's `_fee_check` books part of it as a "hidden fee", E21, so I2 sees
  only the rest).
- **Not covered by any invariant of the spec (wrong numbers on the page):** E20 (archive), E22, E32 (TP sized by free BTC), E38 (twin
  divergence includes the harvest), E41 (page size vs sent size: the I12 check did not fire at the prices tried), V-e (gap called a
  withdrawal), V-f (stale decision shown as today's), V-g (post-only verdict overwritten). I12 as written covers only E02 and E41.
  Needed: a "displayed = recomputed" family (I12b-I12h) that recomputes each page figure from the books.
- **I7a (write-ahead)** fires on every order in both trees: the code has no write-ahead. As an alert it would fire on every trade, so it
  is only usable as a regression test after E14's fix. E14 itself is caught by I1, I2 and I7b on the first step of the new process.
- **O2 / F42** can be caught only by a checker that runs outside the executor step (the guardian or the engine). Placed "at the end of
  `_guards()`", as the spec says, it would die with the step it is meant to watch. F24 (`_guards` raising) would also kill an in-step
  checker.

### 1.4 Q2 the registered safe actions (6 simulated hours from onset; 1-minute steps; identical on both trees)
TE = |exchange BTC - V7ns target x account / mid|, in lots of 0.00026 BTC, at onset + 6 h. "Extra" = filled orders after onset minus the
clean twin's. "Blocked" = minutes in which the account holds more BTC than the target while an L2/L3 action stops every order.

| fault | actions (minutes after onset) | TE (lots) | extra | blocked | pass |
|---|---|---|---|---|---|
| E01 | release 30 | 0.00 | -1 | 0 | yes |
| E02 | release 60 | 0.08 | 0 | 0 | yes |
| E03a | release 61 | 0.00 | 0 | 0 | yes |
| E03b | release 61 | 0.43 | 0 | 0 | yes |
| E04 | release 61 | 0.50 | 0 | 0 | yes |
| E05 | resync every hour x6, each refused (the cap applies to forced orders too) | 3.57 | -1 | 0 | **no** |
| E06 | resync every hour x6, each split under the minimum | 2.98 | -1 | 0 | **no** |
| E12 | rebase 0.3, resync 64 | 0.00 | 1 | 0 | yes |
| E14 | rebase 0.3 | 0.00 | 0 | 0 | yes |
| E23 | resync 60 (forced IOC passes the daily cap) | 0.00 | 0 | 0 | yes |
| E28 | rebase 0.3 | 0.00 | -1 | 0 | yes |
| E33 | resync every hour x6, each deleted by the core (pending + entry block) | 3.56 | -1 | 0 | **no** |
| E35 | release 61 (does not restore the protective sells) | 2.13 | -1 | 0 | **no** |
| E36 | L3 kill 0.2, rebase 0.3 | 3.17 | -1 | 0 | **no** (the kill also stops the core's buy to 50%) |
| V-a | release 61 | 0.00 | 0 | 0 | yes |
| V-b | release 61 | 0.00 | 1 | 0 | yes |
| V-c | none in the fault run (the harm is never seen); **in the clean twin the rebase cancelled the other install's sell** | 0.00 | 0 | 0 | not applicable; harmful action |
| V-d | rebase 0.3, release 61 | 0.00 | 1 | 0 | yes |
| F1a | hold (repeated, idempotent) | 0.00 | 0 | 0 | yes (condition-level) |
| F1b | none (nothing fires) | 0.02 vs the unblocked plan | 1 | 0 | not applicable: the harm (buying against the Risk Authority) is not a tracking error |
| F2 | hold from the first check after onset | 0.00 | **2** | 0 | **no** (one round trip before the hold) |
| F24 | restart x3, then L3 kill | 3.57 | -1 | **355** | **no** (the kill blocks the 0% sell for the whole window) |
| F28 | rebase 0.3 (the bot is 'off' after the reset; nothing trades) | 2.13 | -1 | 0 | **no** |
| F42 | restart 1.2 | 0.00 | 0 | 0 | yes |
| R10 (current) | resync 61 | 0.00 | 0 | 0 | yes within 6 h (see churn below) |

**12 of 22 primary faults pass** (E01, E02, E03, E04, E12, E14, E23, E28, V-a, V-b, V-d, F42), plus R10 on the current tree. 8 fail
(E05, E06, E33, E35, E36, F2, F24, F28) and 2 are not applicable (V-c, F1).

Safe actions that did harm or churned:
- **Release + re-sync dismantles a harvest that works as designed.** In the clean twins of E01, E03a and V-d the harvest held its budget
  on purpose. O4 measures the whole account against V7ns, saw the cash "off target" for more than 1 hour, released it and re-synced.
  Under the spec as written, any sleeve that holds money by design is dissolved within X hours. O4 needs the sleeves' approved budgets as
  typed reasons, or it must be measured on the core's own capital.
- **The rebase recreates V0.08 bug 3.** V-c's clean twin: "re-read books from the exchange snapshot" cancelled an unknown 'bl' order (the
  other install's resting sell) during the 15-minute stale hold.
- **W2 fights entry blocks.**
  - F1b's clean twin: four hourly re-syncs tried to buy against the Risk Authority's entry block.
  - E33: six hourly re-syncs against the 'expect' halt.
  - In both cases the core's own `pending` logic deleted the urgent chase before it could send, so no trade went out. The policy kept
    trying, and with a slightly different core it would have bought.
  - W2's typed reasons must include every entry block (risk, lessons, dq, the expect halt, sync gate), not only "user halt, pending order".
- **Futile hourly re-syncs** on E05 and E06: neither the cap nor the depth split is lifted for forced orders. The ladder has no action
  that frees an exit from `max_order_usd` (the fix belongs in `set_risk`: refuse a cap under the minimum).
- **The L3 kill blocks exits by design** ("cancel all, stop new orders, keep positions"). In F24 that meant 355 minutes holding 50% BTC
  against a V7ns target of 0%. A kill for a failing executor should still let exposure-reducing sells through: the spec's "never
  exits" rule for L2 should apply to L3 too.
- **R10 (current tree, V0.10 reserve left set):** the re-sync bought the account back to target within 6 h with no extra trade. But the
  core still plans without the reserved dollars, so at the next daily decision it would sell back: a churn outside the 6-h window. I3
  and I5 do not see `hv_reserve` at all; only O4 caught it.

### 1.5 Q3 false alarms (L1 alerts per simulated account-week; frozen variant unless stated)

| run | simulated weeks | false alerts | rate / week | what they were |
|---|---|---|---|---|
| in-sample replay 2024-09-30..2025-12-08 (fee 0) | 62.1 | 2 | 0.032 | O4: the core sold everything under the "remainder < 1.5 x min" rule and stayed one lot under V7ns for about 17 h, until the next daily recheck |
| in-sample state machine, fee 0 / 0.10% / 0.25% / 0.25% in BTC | 8.8 each, 35.2 total | 3 / 6 / 3 / 0 | 0.34 / 0.68 / 0.34 / 0.0 | I6 repeated refusals, I9, O4 |
| **held-out replay 2025-12-09..2026-12-09 (fee 0)** | **52.2** | **1** | **0.019** | O4, same mechanism (Oct 2026) |
| **held-out state machine (seed 20261216), raw oracle** | **19.3** | **31** | **1.61** | I6 x14, O4 x9, I8 x5, I9 x2, I2 x1 |
| held-out state machine by fee: 0 / 0.10% / 0.25% / BTC | 7.1 / 3.2 / 4.3 / 4.7 | 21 / 5 / 5 / 0 | 2.96 / 1.57 / 1.15 / 0.0 | |
| **held-out pooled (pre-registered metric)** | **71.5** | **32** | **0.45** | passes the <= 1 bound |
| held-out state machine, reviewed (post hoc, see below) | 19.3 | 17 | 0.88 | I6 x14, I9 x2, I2 x1 |

How each threshold comes out:
- **The pre-registered pooled bound (<= 1 false alert per account-week) holds on the held-out data: 0.45.**
- The real-data replay is far below it: 1 alert in a year.
- The adversarial state machine alone exceeds it: 1.6 raw, 0.88 after review. The fee-0 setting is the noisiest (2.96 raw), because its
  sequences drew more timeouts.

Post-hoc review of the 31 raw held-out false alerts (reported beside the raw number, not instead of it):
- 5 I8 alerts are an expired entry-only halt still in `st['halts']`. That is audit E34 by definition, a true condition. The oracle lacked
  that signature.
- 9 O4 alerts followed a kill between `_place` and save within the previous 24 h. The killed order's dollars stayed held ("0.04$ free"),
  a consequence of E14. The oracle's "unknown open order" signature had cleared when the bot cancelled the orphan as stale.
- The 14 I6 alerts are unexplained by the catalogue: bursts of "Insufficient funds" core rejections after a dropped connection on order
  placement (the mock took the order and never answered) followed by a restart. They may be a real fault not in the audit (an order
  re-sent while its predecessor's dollars are still held). They are counted as false here.

What the tolerances do:
- g = 1 gives 2.0-2.7 false alerts/week on every tolerance tried, almost all I2 while a deposit waits for its second balance read.
- **g = 2 is the single setting that matters.** The book tolerance (0.25-1.00 $) and the collar (1.003-1.010) change nothing in these
  data.
- X = 6 h removes the machine's O4 alerts (0.11 vs 0.14 in-sample) at the cost of a 6-h delay on the release of stuck money.

Measured spread and latency behind the tolerances:
- CEX.IO in-sample spread: p50 0.01 bp (one tick), p99 9.2 bp, p99.99 15 bp.
- Ask high minus bid low inside a minute: p99.9 59 bp.
- REST round trip 0.16 s p50, 0.73 s max (S15).
- So a 1.003 collar (30 bp) is 3x the p99.99 spread. It never fired on clean data; it fires only on a real out-of-book price.

Tracking on the clean replay (core only, V7ns targets, maker-first chase):
- account deviation from V7ns: median 0.01 lot, p95 0.09-0.14 lot;
- minutes more than 1 lot off: 0.5% in-sample, 0.34% held-out;
- 27 and 17 fills a year.

### 1.6 Q4 CPU and memory
| harness | executor step, mean (p99) | checker, mean (p99, max) | share |
|---|---|---|---|
| replay (in-process venue, `state.json` written every step) | 5.25 ms (20.6) | 0.079 ms (0.15, 3.3) | 1.5% |
| mock exchange over HTTP (includes the checker's own snapshot of the exchange) | 6.49 ms (12.4) | 0.26 ms (0.44, 70.7) | 4.0% |

- At the bot's 10-s poll the checker uses about 0.003% of one core here.
- A 4 GB Windows PC with a single core 2-4 times slower: about 0.3-1 ms per step, still negligible.
- Memory: the checker keeps a USD ledger, per-order fill marks and one hour of refusals: well under 1 MB. The harness kept every row only
  for this study.
- The real cost is API calls, not CPU. I4 needs a fresh balance read when a buy is sized, I7b an archive read (the bot already does one
  every 2 minutes in `_scan_external`). Both must fit the 200 points/minute private budget. They should reuse the step's own reads, plus
  one extra balance read per buy.

### 1.7 Q5 audited commit vs current tree
- Every one of the 48 shared scenarios gives the same detection cells, the same steps and the same L2 outcome on a3240b0 and on the
  working tree of 2026-12-16 00:09 UTC.
- Since a3240b0 the only money-path change is V0.10's harvest reserve (`hv_reserve`, `hv_set_reserve`). None of E01-E41 is fixed yet in
  the tree; the Stage 0 fixes the main session is making were not in the copy.
- New in the current tree: a reserve left set after its request ends (R10) is invisible to I3 and I5, which read only `hv_reserved`
  (ladder cash). Only O4 catches it, at L0 at once and at L1 after X. Add `hv_reserve` to I3/I5 and to the release action.

### 1.8 New findings from the runs (not in the audit)
- **N1 (WRONG-NUMBER, found by I2 in the state machine): two deposits of the same amount within 10 minutes record only one flow.**
  `_record_flow` drops a flow as a duplicate when another one has the same amount (+-0.02 $) within 600 s. The second deposit is then
  counted as profit. Reproduced directly: three 5 $ deposits 3 minutes apart -> flows [5.0], USD ledger off by 10 $. Fix: deduplicate
  on the balance-read id, not on amount and time.
- **N2 (MONEY-STUCK escalation of E17):** described in 1.3. A sell fee charged in BTC turns every later "sell all" into a refused order.
- **N3 (design, replay):** the core's "remainder under 1.5 x minimum: sell everything" rule plus the hourly recheck leaves the account one
  lot under V7ns for about 17 hours, 3 times in 2.2 years. W2 would answer with an IOC buy, and the core might then sell again (see the
  churn check below).

**Churn check on real data** (in-sample replay months 2025-08 and 2025-10, the two months with an O4 alert, policy live at the frozen
variant):
- In each month W2 fired once, 1 hour after the core's sell-everything. Its IOC bought back one lot (0.00039 / 0.00038 BTC).
- The core did not sell again: no churn.
- Fills were the same as without the policy (3 and 4): the re-sync replaced the core's next-day buy.
- Account value differed by -0.28 $ and -0.76 $ at the month end. That is the price path between buying 1 h later and buying the next
  day, at fee 0. It is not a measured cost of the policy.
- Tracking error fell back under 1 lot about 16 h earlier than without the policy.

## 2. What this means for the plan (the loop spec 4.6 / 4.9 and build step 1)
1. **Build the layer, but do not claim "faults and stuck money caught within minutes" for the spec as written.**
   - The spec as written catches 82-86% of the money faults in one step, well short of the 95% threshold, and its own safe actions repair
     only 12 of 22.
   - Where it works (book mismatches, the harvest's stuck money, caps and pauses on exits, a crash before save) it is fast: 10-30 s to L0,
     about 1 minute to L1, about 1 hour to release stuck cash (the V0.08/V0.09 46 $ case included).
2. **Add before claiming coverage** (each maps to a miss above):
   - O1b plan completeness, failing closed (F1);
   - I13 protective orders present (E35);
   - a cancel guard for 'bl' orders this process did not send (V-c);
   - I1b "sell refused for insufficient funds while the books say the BTC is there" (E17 escalation);
   - I4 two-sided (E08);
   - `hv_reserve` in I3, I5 and the release action (R10);
   - the "displayed = recomputed" family for page figures.
   With these the primary set would reach 22 / 22 on this catalogue. That claim is untested here: it needs the same pairs re-run.
3. **Fix the ladder before any L2 action runs unattended:**
   - (a) O4/W2 typed reasons must include every approved sleeve budget and every entry block, or W2 dissolves a working harvest within X
     hours and buys against the Risk Authority.
   - (b) The rebase must never cancel unknown orders inside the stale-hold window.
   - (c) L3 must let exposure-reducing sells through: in F24 the kill held 50% BTC for 6 hours against a 0% target.
   - (d) O5 and the hold must run in the engine before the plan is published, not after the step.
   - (e) The ladder has no action for a cap below the minimum or a split below it. The fix is in `set_risk` and `plan_order`, not an L2
     action.
   - (f) O2 must run in the guardian, outside the executor.
4. **Tolerances:**
   - g = 2 consecutive checks is the only setting that changed the false-alarm rate here.
   - Book tolerance 0.25 $ and collar 1.003 are safe on the measured spread (p99.99 15 bp) and latency (0.16-0.73 s).
   - X = 1 h meets the budget on real data and releases stuck money 5 hours sooner than 6 h.
5. **The 8/10 targets of execution and capital allocation, on the clean replay (core only):**
   - Tracking within 1 lot: met in 99.5-99.7% of minutes. The exceptions are the core's own "sell everything below 1.5 x minimum" rule
     (N3), about 17 lot-hours per event, 3 events in 2.2 years.
   - With W2 at X = 1 h each event shrinks to about 1 lot-hour, with no churn in the two months checked. That meets "stuck capital <= 1
     lot-hour a week" in every week.
6. **The test gap of engine_architecture section 7 (F46-F48) is closable with this harness.** It has three parts, all scratch code under
   `work/`: scenario pairs (`scen.py`, `frame.py`), a Hypothesis state machine with a kill between `_place` and save (`machine.py`), and
   a replay with the checker (`replay.py`). In about 1 hour of machine time it found a new bug (N1) and an escalation (N2). It belongs in
   `tests/` once the main session's Stage 0 fixes land; each fixed fault's pair becomes a regression test.

## 3. Limits of this study
- Engine faults (F1, F2, F24, F28, F42) were reproduced at the executor's boundary (the plan it receives, an exception in a step, a corrupt
  file, a hang), not by running the engine. The process kill is an exception raised after the order is sent, not a real power cut: no
  fsync or NTFS behaviour was tested.
- The mock exchange fills at once and has no queue. The replay venue fills on minute ask-low / bid-high with top sizes from two short live
  samples. Neither produces the timing races of the real exchange, so the replay's near-zero rate is a lower bound. The state machine's
  rate depends on its rule mix and is an adversarial upper range, not an estimate of live noise.
- The safe actions are my implementation of the 4.6 ladder's list. Release, rebase and re-sync semantics were chosen here, and another
  implementation could behave differently. The results judge the ladder's list as written plus these choices.
- "On mechanism" is my reading of each trace (table `MECH` in `an_cat.py`). The strict differential rule is reported beside it.
- Faults not reproduced: E10 (bid plan fields), E19 (no duplicate formed), E29, E39, E40 (no observable state). E41's I12 check did not
  fire at the prices tried.
- The CEX.IO replay year 2025-12-09..2026-12-09 had already been opened by at least six earlier studies for other questions, never for
  these invariants. For this study it was opened once, after the freeze.
- The 14 unexplained I6 bursts after timeouts were not diagnosed to the line of code.

## 4. Stress case, newest tree, and the final tally
- **Fees 0.25% per side, held-out replay (opened once):** 1 alert (O4, the same October 2026 event) in 52.2 weeks = 0.019/week, and the
  same 17 fills. The month-end values are 0.1-0.35 $ lower than at fee 0 (the fees of 17 fills on a 90 $ account).
- **Fees in the state machine:** 0.10% and 0.25% in USD gave 1.57 and 1.15 raw false alerts/week held-out (0.68 and 0.34 in-sample).
  Fees charged in BTC on sells gave 0 false alerts, but many true ones: E17's stuck exit, caught by I6.
- **No tolerance depends on the fee level.** O6 (fee regime) never fired because each run kept one fee level. A change from 0% to a
  paid fee is a separate drill not run here.
- **The newest working tree** was copied at 02:17 UTC (`invariants/latest/`; more V0.10 governance and reserve changes, `livebot.py`
  edited 01:44, `engine.py` 01:57). It gives the same coverage as the current copy. The only cells that differ (F24, F42) come from a
  scenario change made between the runs (12 warm-up steps instead of 4), not from the code. None of the audit's E-findings is fixed in
  it yet.
- **Final tally:**
  - 221 variants counted (216 tolerance variants + 2 discarded O4 definitions + the reviewed classification + the condition-level rule);
  - 196 fault/clean catalogue runs on the two required copies + 98 on the newest copy;
  - 100 safe-action runs;
  - 2 x 260 x 4 state-machine examples;
  - 15 + 13 + 13 replay months, plus 2 months with the policy live;
  - held-out opened once per data set.

Files (scratch, read-only copies and code; nothing in the repository was changed except this note):
- `/tmp/claude-0/s/396923183262/scratchpad/goal_research/invariants/work/inv.py`: the checker (I1-I12, O1-O8 and the variant evaluation).
- `.../work/l2.py`: the safe-action policy.
- `.../work/scen.py`, `.../work/frame.py`, `.../work/harness.py`: the fault catalogue on `tests/mock_cex.py`.
- `.../work/machine.py`: the Hypothesis state machine.
- `.../work/replay.py`, `.../work/load_cex.py`: the CEX.IO minute replay.
- `.../work/tune.py`, `.../work/tune_run.py`, `.../work/an_cat.py`, `.../work/gen_cov.py`, `.../work/run_l2.py`: the analysis.
- `.../work/FROZEN.json`, `.../work/HO_OPENED.txt`: the freeze and the held-out openings.
- Results: `.../work/cov_*.md`, `.../work/l2_*.log`, `.../work/tune_is.pkl`, `.../work/tune_ho.pkl`, `.../work/out_rp/`, `.../work/out_m/`.
