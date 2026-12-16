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
