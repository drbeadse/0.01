# Recommendations: the V0.11 rule-enforcement design, the system and process roadmap V0.12-V0.17, and the owner's decisions

Written 2026-12-16 (UTC) by the systems-architect pass of the domain research (charter `00_charter.md` §1 item 3, §2 row 1, §7). English.
Every researcher and builder of V0.11 should read §0 first; Part A is the build specification, Part B the roadmap, Part C the owner's list.
Revised three times the same day after a design review of Part A. Round 1 fixed the nine serious findings it could see. Round 2 checked the full list (20 serious, 10 minor) and one more issue from the coordinator: test runs that leak temporary directories. Round 3 closed the re-review's 15 findings (3 serious, 12 minor). Each issue, its outcome and the round that closed it are in the **Review log** at the end.

**How this was built (read first)**
- **Inputs.**
  - The charter.
  - The 29 domain notes in this folder and their verification addenda. Where an addendum disagrees with the text above it, the addendum wins, and this document follows it.
  - The four gap notes: `gap_host_credential_supply_chain_security`, `gap_venue_decision_integrated`, `gap_after_tax_goal_by_rule_type` and `gap_verify_added_direction_notes`. The last is the later check of the six added-direction notes.
  - The earlier research and the unified roadmap in `reports/מחקר תחרותי לפי המטרה.md` §4-5.
  - The stage-0 triage list: 27 items S0-01..S0-27 and the deferred list.
  - The bot's public code, read only: `BTC_Bot_Live/app`, `BTC_Bot_Live/tests`, `.github/workflows/tests.yml`. Nothing in `BTC_Bot_Live/app` was changed; another process is editing it.
- **Nothing was run for this document.** No threshold below is calibrated.
  - Every value marked *default* is a proposal. It must be written into `BTC_Bot_Live/research_V0.11/PREREG.md` and committed before any calibration run.
  - That file now exists: the research pre-registration of charter stage 3, written 2026-12-16 at 15:09 UTC. It holds most of the calibration tests A.5 lists, in its deterministic batches (for example PAT-H9V in D10, PAT-H10V in D8.6, REL-H4V in D10.2). VEN-H4 is forward-only there and SEC-H6 a system item; this design covers both.
  - As read at 15:09 it does not hold the parameters this document added (`N_exit`, `T_exit`, `N_shadow` and the rest of A.5's list). They go into it before its commit, or later as a dated amendment committed before the run that uses them, as its own status rule requires.
  - Every number quoted as evidence comes from a note, with that note's grade.
- **Grades** follow charter §6: [E] out-of-sample or replicated, or a primary document read directly; [P] partial, in-sample or a single source; [N] tested and failed; [?] no evidence. [K] marks a source a note cited from the model's own knowledge and no verification pass opened; it supports a design choice, never a number. (C) marks a fact read in the bot's public code.
  - Almost nothing here is a return claim. The mechanisms protect the V7ns edge (ΔSharpe +0.35 over holding, p = 0.005, 2014-2025, charter §3) from being given back by bugs.
  - They are judged on detection, false alarms and cost against V7ns, never on alpha.
- **The charter §3 boundary.** A drawdown brake and price stops on the core are [N] as trading rules. Nothing here brings them back.
  - The brakes in Part A are **integrity brakes**: they fire on evidence that the system is wrong, not that the market moved.
  - The rest are **blast-radius limits** that bound the damage of a bug.
- **Privacy and jurisdiction.** The repository is public.
  - This document holds no account data, real amounts, order ids, folder names of the owner's computer or personal details.
  - The owner's jurisdiction is unknown and is not assumed. Every check that depends on it is marked *private*: the answer stays on the owner's computer, never in the repository.
- **Relation to stage 0.** Stage 0 (S0-01..S0-27) fixes the known money-path bugs. It is only partly in the code, and it was being merged while this revision was written.
  - Merged when read (2026-12-16, about 14:55 UTC; C): the executor items S0-01, 02, 03, 04, 07, 08, 10, 11 and 17, tagged "V0.11 (stage 0)" in `livebot.py` (for example `wal_place`, `lost_hold`, `state_gens`, `cap_min_floor`, `fit_min`; S0-08 appeared during the read). Not found: S0-05, 06, 09 and 12, and every engine and guardian item (S0-13..16, S0-18..27).
  - Part A builds on stage 0 and does not repeat it. Each mechanism names the stage-0 items it depends on, and **the dependency table in A.5 says which are merged and what each batch waits for.** Where the text names a stage-0 function that is not merged yet (for example `one_free_usd`, `plan_parts_gate`, `step_ok`, `ops_call`, `_step_engine`), it describes that function as the stage-0 plan defines it.
  - **"OFF" for every switch below means the behaviour of V0.11 with the stage-0 items merged at that batch's start, exactly.** Because that baseline still moves, the equivalence fixtures are re-recorded after every stage-0 merge (§0.3-1).

**Source aliases used in the tables** (the full id is `<note>-<id>`, for example REL-H14V = `rule_enforcement_reliability-H14V`):

| alias | note | alias | note |
|---|---|---|---|
| REL | rule_enforcement_reliability | VEN | venue_counterparty_risk |
| PAT | patents_formal | VD | gap_venue_decision_integrated |
| OSS | oss_bots_architecture | SEC | gap_host_credential_supply_chain_security |
| EXE | execution_small | TAX | gap_after_tax_goal_by_rule_type |
| MIC | microstructure_orderflow | GV | gap_verify_added_direction_notes |
| FWD | forward_data_plan | DEP | deposits_custody_tax |
| SHO | short_leg_small_venue | GOA | goal_feasibility |
| CL | continuous_learning | FS | forecast_science |
| MET | methodology | SIZ | sizing_risk_drawdown |
| VOL | volatility_regimes | CRA | crash_tail_model |
| INS | instruments_venues | BKS | books_systematic |
| OOB | out_of_box | TRK | tricks_lore |
| MLF | ml_forecasting | ONC | onchain_valuation |
| FLO | flows_macro_liquidity | DER | derivatives_positioning |
| SEN | sentiment_attention_news | MUL | multi_asset |
| TRE | trend_momentum | GIF | `research_notes/מחקר תחרותי לפי המטרה/gap_invariant_fault_coverage.md` (I1-I12, O1-O8) |

---

## Summary

1. **The biggest gap is enforcement, not detection.**
   - The bot already detects most integrity faults: halts, pauses, the kill switch, the guardian, the Risk Authority, the gap ledger.
   - But it **warns** by default. Halt mode is `warn`, every pause can be overridden from the page, and the risk field fails open.
   - The incidents behind the regulation had detection without enforcement: Knight's 97 unread e-mails (SEC order ¶19 [E]), and fills at about 250 times the market rate in B2C2 v Quoine after a programming error (abstract [P]; the feed-loss mechanism is unverified). REL's Citigroup figures are unverified and are not used here.
   - V0.11 turns the detectors into **enforcers with an asymmetric fail policy**:
     - a missing, broken or stale safety input blocks risk-adding orders;
     - it never blocks an exposure-reducing sell, a protective order, a cancel or the owner's emergency sale (REL-R3, R4; OSS-R3, H10V).
2. **One money policy, three enforcement points** (REL-R1, PAT-R1):
   - the executor, through one pre-trade gate (M2) in the one function that sends orders, `LiveBot._send`, which every send path uses (the test orders included);
   - the guardian, as an independent second layer with its own exchange reader (M6);
   - CI, where the policy's property and mutation tests run and configs are checked against it (D3-D7).
3. **Ten money mechanisms inside the running bot (A.1):**
   - M1 typed switch registry and policy-as-data;
   - M2 pre-trade gate with coded denials that counts in-flight and resting orders (RTS 6 Art. 15(3); Knight ¶22);
   - M3 trading states ACTIVE / REDUCING / HALTED;
   - M4 dual-band price collar with a velocity hold and the calibrated stale-quote guard;
   - M5 send-versus-confirm flow brake;
   - M6 headroom kill threshold in the guardian;
   - M7 restart-persistent guard state;
   - M8 crash-consistent send path;
   - M9 Simplex envelope that falls back to V7ns;
   - M10 post-trade and temporal monitors, including an "exits were never blocked" watchdog.
4. **Development-rule bots (A.2):**
   - privacy and secret scanning;
   - frozen-file hashes;
   - "every behaviour change behind a switch" coverage;
   - gate and fault-registry completeness;
   - the mutation gate (132 of 132 hand mutants caught today, plus diff-scoped automatic mutants);
   - the test-suite gate;
   - import contracts, an error-handling ratchet and hash-locked dependencies;
   - a temporary-directory leak check for test and mutation runs, which once filled the development disk (D9).
   
   All heavy jobs run in GitHub Actions, never on the 4 GB PC.
5. **Trading rules as scheduled bots (A.3):**
   - a rule inventory with per-rule controllers (sub-ledger, loss budget persisted, no auto-restart);
   - one scheduler;
   - a promotion pipeline paper → shadow → live-small → ramp. Promotion to real money needs an owner approval record and the 24-hour wait, and is never automatic; demotion is automatic;
   - a hash-chained audit log;
   - harm monitors that roll back to V7ns without approval.
6. **And more (A.4):**
   - data-quality and point-in-time monitors;
   - a research-hygiene enforcer (PREREG hash before run, automatic trial counting, the old vault exploratory-only);
   - ops bots with SLOs that respect the low event rate of a daily strategy: tracking measured per decision with an alert on each miss, burn-rate alerts only for high-event series and never on a single bad event (REL-H4V);
   - the venue ladder L1/L2/L3 with thresholds whose in-sample false-alarm rates are known: L1 about 5-7 a year, L2 0 in 801 days (VEN Q5, reproduced in GV Q3);
   - a fee watchdog that reads fee-balance fields;
   - forward-data collectors with retention deadlines;
   - a runtime privacy scrubber;
   - the security self-checks S1-S11 (SEC).
7. **Rollout rule.**
   - Every mechanism has a switch `enforce.<name>` with the values `off` / `shadow` / `on`.
   - A mechanism that can deny an entry ships in `shadow`: it logs "would deny" with its code in the gap ledger, so its cost is priced in USD against V7ns.
   - It moves to `on` only after a pre-registered false-alarm bound holds for at least 14 days, and the owner confirms.
   - The pre-trade gate also needs `N_shadow` core decisions in shadow (default 30). At 2-5 core decisions per 14 days that takes about 3-7 months. So the gate, and every mechanism that denies through it, stays in shadow well past V0.11's release (A.5).
   - Mechanisms that cannot deny an entry ship `on`. Examples: persisted guard state and records. Lookup before resend also ships `on`: it can delay a buy, never add one, and every delay is logged and priced (M8).
   - The trading-state machine (M3) ships as a **record only**. It changes no order in any `halt_mode` until the owner decides two things.
     - The owner chose `warn` on 2026-12-02. Do integrity breaches now **enforce** (REDUCING) instead of warn? See C2.
     - What do the stop buttons mean (C9(a))?
   - Whatever C2 says, the expectation floor never blocks the core's buys. It is a drawdown brake, [N] for the core (B.9).
8. **Implementation batches (A.5).** Six batches of 3-6 mechanisms each:
   - B1 foundations, with the PREREG-first check, automatic trial counting and the test temporary-directory fix;
   - B2 one gate and three states;
   - B3 price, flow and headroom;
   - B4 crash-consistent send and the Simplex envelope;
   - B5 ops, data and security bots;
   - B6 rules as scheduled bots and the development ratchets.
   
   Realistically V0.11 is stage 0 plus B1-B5. B6 may ride into V0.12. This is my judgement [?]: it is about twice the 2-3 weeks the roadmap gave V0.11, and later versions shift by about 3-4 weeks.
9. **Roadmap changes from the new evidence (Part B).**
   - **The 0% fee.** For the core alone it is worth 2.4-2.5 CAGR points raw and 1.9 central, not "about 5" (VD-R2). It may be a promotional fee balance, and the offshore entity's Terms make it revocable (VD-H4; VEN Q1, cl. 14.1.6; which entity serves the account is a private check, C4(a)). So the fee watchdog moves into V0.11.
   - **The harvest sleeve.** In the frozen engine it lowered V7ns's in-sample CAGR by about 6.4 points and deepened the drawdown by about 18 points at 85 USD (VD-H5). Testing it moves ahead of any new sleeve work.
   - **After tax**, under several generic rule types V7ns's central lead over holding is only about 0-3 points (TAX-R1). So a tax ledger with lot tags (a deterministic lever of about +0.3 to +2.0 points a year) moves to V0.12.
   - **The CEX.IO Margin short (V0.17).** It needs a documented margin API, which the Spot API does not provide (VD Q6).
   - **The split venue design (C)** breaks even only from about 1,000 USD, not 250 (VD Q6).
   - **"8/10 in profit"** becomes a 10-point monthly profit score the bot controls, not "8 of 10 profitable months". The latter happens 11-36% of the time even for V7ns (GOA Q4).
10. **The owner's decisions (Part C), cheapest and most decisive first:**
    - confirm enforcement instead of warnings;
    - recreate the CEX.IO key as Read+Trade with an IP allow-list and attest it;
    - read privately which CEX.IO entity serves the account and whether the 0% fee is a promotional balance;
    - set a deposit plan. Deposits are still the largest lever: without them the central 3-5-year cliff risk is 38-42%; with 25 USD a month it is about 1% (GOA-R3);
    - choose the venue and short-leg route from the VD table (default: stay on CEX.IO);
    - set the custody and withdrawal policy (venue cap, whitelist, warm standby, yearly drill);
    - book an accountant with three decisive questions first (TAX-R3);
    - set provider-side caps for the AI key and move every credential into `secrets/`.

---

## 0. Rules every mechanism follows

### 0.1 Design principles (each from a note)
1. **One policy, three enforcement points** (REL-R1; OSS-R23; PAT-R1).
   - Rules are versioned data plus small pure functions (`app/policy.py`). They are enforced in the executor before every send, in the guardian from its own exchange reader, and in CI.
   - No component that proposes (lab, AI, authority, sleeves, lessons) can edit the policy. This is 15c3-5(d), "direct and exclusive control" [E for the rule text].
2. **Asymmetric fail policy** (REL-H2; OSS-H10V; RTS 6 Art. 5(4)(d) "can be switched off").
   - Any safety input that raises, returns NaN or None, is stale or is "not ready" denies risk-adding orders and alerts.
   - It never yields a neutral value. Hummingbot's kill switch returns 0 while markets are not ready, and Freqtrade falls back to the proposed price on an exception (OSS addendum): both are fail-open patterns to avoid.
   - A check whose providing mechanism is not deployed in this build is `n/a`, decided from the switch registry and the build, never from the input's value (M2). That is not a "not ready" input: once the provider is deployed, its missing input denies.
3. **Exits are never blocked** (REL-R4; GIF: the L3 kill blocked a V7 exit for 355 minutes). The definition used everywhere below:
   - An *exit* is a sell of BTC the bot holds that moves its sleeve toward the plan's target (for the core, down toward the V7ns target), or a take-profit, stop or close of an existing lot of that sleeve.
     - A sell is classified by its direction against the plan, never by its size alone (M2). Any other strategy sell is denied `G_SIDE`.
   - Its size is at most min(the reduction it is classified for (to the target, or the lot's remainder: M2), the sleeve's book holding minus the sleeve's own open and stop sells, the **bot's free BTC**). The second term is the exit projection P_exit of M2 check 6.
     - The bot's free BTC is the exchange's free BTC less the part of the books' manual lot (S0-03) and of the owner's **attested external BTC** that the owner's own open orders do not already lock.
     - Attested external BTC is BTC the owner keeps on the trading account outside the bot's books and outside the manual lot. The owner enters it on the live page, dated, as S1's attestation is (X7). It is a private value and stays in `state/`.
     - So an exit never includes the manual lot or the owner's other BTC, even when the books overstate the bot's holding.
   - Exits, protective orders, cancels and the owner's emergency sale skip every check in every state a mechanism sets, except `G_PAIR` and the physical venue limits (M2).
   - **Stage 0's own holds stay as they are until a mechanism replaces them** (M2 check 1):
     - the owner's stop (STOPPED, M3) holds strategy exits until C9(a);
     - stage 0's other `HALT_BLOCK` halts (`balance`, `unknown` and `twin`, which `halt_mode=stop` raises) and the orderly exit hold them while M3 leaves their cause to the stage-0 path;
     - stage 0's pauses hold them until the collar's exit re-pricing is `on`. Only then does an exit under a doubtful price go at a collared one.
   - A forced resend of an exit whose attempt is lost (M8 rule 2(b)) is the strategy's own exit, not a new order made by a mechanism (§0.3-4).
   - A rule may only **re-price** an exit, never delay or deny it. The exit goes as a limit IOC at a collar or reference bound (M4).
     - While it is unfilled, the bound steps outward once every `N_exit` minutes (PREREG; default 5), not every step.
     - After `T_exit` (PREREG; default 60 minutes) from its first marketable attempt only band 1 applies.
     - The L1 venue guard does **not** delay exits. Under L1 an exit goes at once as a limit IOC at the reference band (M4). Only risk-adding orders wait under L1.
   - The daily order cap already exempts sells (S0-07 `daycap_sells_free`). A cap below the exchange minimum can no longer block exits (S0-04 `cap_min_floor`).
   - Exit attempts are counted for reporting only. They never feed a throttle that can raise a money-rule state: the M5 triggers and the kill-switch count exclude them (M5).
4. **Enforce, do not warn, for integrity rules** (REL-R3; RTS 6 Art. 15(6)-(7): overrides only "on a temporary and exceptional basis", per trade, with the risk function's knowledge [E, draft text]).
   - Integrity rules are not overridable from the page: the collar, plan-bounded size, duplicate intent, stale data, config-hash mismatch and the non-BTC tripwire.
   - Other overrides are temporary, expiring, logged and owner-only, through consent tickets, and counted on the control page.
   - This reverses the owner's 2026-12-02 decision ("nothing the bot finds by itself stops trading"). That needs the owner's confirmation (C2).
5. **Automatic actions move only toward V7ns or toward less risk** (roadmap §4.1 principle 4).
   - Anything that raises risk needs an owner approval record and the 24-hour wait. This is enforced in code (M9, T3, T4), not only on pages.
6. **Restart-persistent** (OSS-H9V). A crash or a reboot is never an unapproved re-enable (M7).
7. **Shadow first, then enforce** (REL Q7). The order is:
   - a new denying rule logs "would deny";
   - its false-deny rate and its USD cost against V7ns are measured from the gap ledger (`gapaudit.py` already prices every gate);
   - only after the pre-registered bound holds does it enforce, with the owner's confirmation.
8. **Simplicity budget** (roadmap §4.1 principle 7: money process ≤ 10 modules and 8,000 lines, 0 `except: pass` in the money path).
   - V0.11 adds **three money-path modules**: `pretrade.py`, `tradestate.py` and `envelope.py`, about 800 lines together, plus edits in `livebot.py`.
   - It adds one shared policy module, `policy.py`.
   - The ops-side modules run outside the money step: `refprice.py`, `monitors.py`, `venuewatch.py`, `auditlog.py`, `promote.py`, `outbox.py` and `privacy.py` (and optionally `scheduler.py`).
   - Security and research hygiene extend existing modules: `selfcheck.py`, `ready.py`, `tools.py`, `trials.py`, `harness.py`.
   - CI scripts live in `tools/ci/`. Estimate: about 2,800 new lines in total [?].

### 0.2 The switch convention
- One config section, `enforce`, holds one key per mechanism. Values are `off` | `shadow` | `on`; a few numeric parameters live in `policy.py` and are fixed by PREREG.
  - `off` = V0.11-stage-0 behaviour exactly.
  - `shadow` = the mechanism evaluates and logs `would_deny` / `would_act` records with its code to `<account>/blocks/YYYY-MM.jsonl` (kind `would`) and changes nothing.
  - `on` = enforce.
- Every key is declared in the typed registry (M1), with:
  - type, allowed values, default;
  - what OFF means;
  - the version it was introduced in and its expiry;
  - the direction of risk when it is turned off.
- Turning an `enforce` key from `on` to a weaker value raises risk. So it goes through the existing 24-hour governance request (`governance.delay_h`) and needs a written reason (as `set_safety` already asks). Turning it up applies at once.
- CI bots use the same idea in `tools/ci/rules.toml`: `report` | `block` per bot.

### 0.3 Acceptance tests every mechanism must pass (beyond its own)
1. **Off-equivalence.** With the switch `off`, the orders, the books and `state.json` are identical to stage 0:
   - on the mock CEX.IO scenarios of `tests/`;
   - on a `ReplayVenue` day;
   - under **each** `halt_mode`: `warn`, `entry` and `stop`. CI forces `BOT_HALT_MODE: stop` (`.github/workflows/tests.yml`, C), while the owner runs `warn`. A test run only in stop mode never exercises the owner's path, so every equivalence test is parametrized over the three modes;
   - with fixtures re-recorded after every stage-0 merge, so OFF always means the stage-0 code at that batch's start (A.5 dependency table).
2. **Shadow-equivalence.** With the switch `shadow`, the orders are identical to `off`, under each `halt_mode` as in item 1. Only `would_*` records are added.
3. **Exits-never-blocked property** (Hypothesis, random states). In every state a mechanism can set, with every mechanism `on` (L1 and the collar included, `integrity_mode=reducing`):
   - an exit as defined in §0.1-3 has its first attempt sent within 2 steps;
   - while it is unfilled, a live attempt exists at least once every `N_exit` minutes + 2 steps;
   - from its first marketable attempt (an urgent exit, the IOC phase of a chase, a collar or L1 re-price) it is filled, or a physical reason applies, within `T_exit` + `N_exit` minutes;
   - the maker-first phase of a non-urgent core chase is bounded by the chase's own `chase_max_hours` (PREREG cap).
   
   Physical reasons:
   - below the exchange minimum while not selling everything;
   - no free BTC;
   - 20 active orders with no risk-adding order left to cancel;
   - the points budget until the next calendar minute;
   - no readable books to size the exit from (S0-17);
   - what is left on the exchange is the owner's BTC by the books (the manual lot and the attested external BTC, §0.1-3).
   
   The owner's own stop button keeps its stage-0 meaning until C9(a) (M3). It is the owner's choice, not a mechanism, so the property does not cover it. Nor does it cover stage 0's other holds that M2's check 1 keeps until a mechanism replaces them: with every mechanism on, M3 maps their causes and the collar re-prices exits under a pause.
4. **No-risk-raise property.** No mechanism ever:
   - creates an order;
   - enlarges an order;
   - flips its side;
   - raises a limit.
   
   Tightening any threshold never allows an order the looser policy denied (the monotonicity idea from Cedar's analyzable policies, REL Q2).
5. **Restart persistence.** Kill the process at a random line and restart after a delay from 1 s to 24 h. The mechanism's state equals that of a reference run in which the same time passed without the crash: decay and expiries are computed from persisted timestamps (M7), owner-only blocks never change, and no guard re-enables by itself (OSS-H9V).
6. **Registry.** Every new code, switch and gate is declared: gapaudit `GATES`, the switch registry, and the `_doc` text in `config.example.json`. Every mutation entry listed below is in `tests/mutate.py` and caught.
7. **Crash-day replay with every mechanism on.** The 2025-10-10 crash (CEX.IO up to −175 bp below Bitstamp for about 1.5 h) is replayed on a `ReplayVenue` minute replay with the executor's real chase. Every mechanism is `on`, `integrity_mode=reducing`, and the kill switch is active. Pass:
   - the core's exits complete within the item-3 bound;
   - no money-rule REDUCING is raised by exit attempts or by re-placements after a guard-caused cancel;
   - the kill switch does not fire on exit attempts.

---

## Part A. The design of V0.11's automatic mechanisms and bots that execute the rules

### A.1 Money rules enforced inside the running bot

#### M1. Typed switch registry and policy-as-data (foundation)
- **Purpose.** Make every safety behaviour a declared, typed, range-checked switch, and every limit a data item with its written interpretation. Then "is this change behind a switch?" and "does this change ever allow more risk?" become mechanical questions.
- **Rule it enforces.**
  - "Every behaviour change behind a switch" (roadmap §4.1-2).
  - RTS 6 Art. 5(7) change records [E, draft].
  - Hodgson's toggle hygiene: a registry, owners, expiry, no reuse. Knight's loss began with a *repurposed* flag that woke dead code (Knight order ¶13-15 [E]).
  - Rules as data with a recorded interpretation (Schwab US 7,599,869 B2, expired; PAT-R1(d)).
- **Where it lives.**
  - New `app/policy.py`:
    - `SWITCHES`: name, type, values or range, default, off_means, introduced_in, expires_in, raise_when_off;
    - `LIMITS`: exposure caps from the existing `risk` and `live` config, sleeve budgets, collar, throttle and headroom parameters, each with an `interp` sentence;
    - `validate(key, value)`.
  - `LiveBot.set_safety`, the engine's safety setter and the guardian's config reader call `policy.validate`.
  - This closes deferred E45/E46: for example, `kill_orders_h=0` blocked buys forever and `stale_hold_s=0` disabled the V0.08 guard.
- **Switch.** `enforce.registry`, default `on`. OFF means `set_safety` accepts any value, as at stage 0.
- **May never.**
  - Change a value by itself.
  - Accept a "turn off" without a reason.
  - Apply a risk-raising change without the 24-hour governance step.
- **Acceptance tests** (`tests/test_v011_policy.py`):
  - an AST scan finds every key read through `self.safe(`, the engine's safety reader and the guardian's config, and all are declared (also CI bot D3);
  - out-of-range values are refused with code `bad_value` (`kill_orders_h=0`, `stale_hold_s=0`, negative caps);
  - a Hypothesis monotonicity test: for random pairs of limit sets where one is tighter, the set of orders the gate allows under the tighter one is a subset;
  - turning a safety switch off creates a 24-hour governance request; turning it on applies at once.
- **Mutation entries.**
  1. Remove the range check in `validate`: the out-of-range test must fail.
  2. Flip one comparison in a limit so that tightening allows more: the monotonicity test must fail.
  3. Apply off-switches immediately: the governance test must fail.
- **Evidence.** REL-R1, R8; PAT-R1(d); OSS-R23; Knight order ¶13-15 [E]; stage-0 deferred E45-E47.

#### M2. One pre-trade gate with coded denials, counting in-flight and resting orders
- **Purpose.** Every order, from every source, passes one pure function before the venue: the core, the harvest, bid, swing, lab, experiment, manual and the emergency sale, and also the test orders that are sent outside `_place` today: the Trade-permission test, the order-type probe and the execution check, plus the live kill drill (X8). Each denial has a canonical code that is logged, counted and priced.
- **Rule it enforces.**
  - 15c3-5(c)(1)(i)-(ii): reject orders over capital thresholds and erroneous orders over price or size parameters, order by order or over a short period, or duplicative. These controls are "automated and applied on a pre-trade basis ... before orders are routed", measured "on the basis of exposure from orders entered" (Release 34-63241, PDF p. 38-39 [E]).
  - RTS 6 Art. 15(1) and **15(3)**: "shall immediately include all orders sent to a trading venue into their pre-trade limit calculation" [E, draft].
  - Knight ¶22: position limits "did not account for the firm's exposure from outstanding orders" [E].
- **The checks, in order (the first denial wins; codes go to `gapaudit.GATES`).**
  - **Exits** (§0.1-3) and protective orders skip **every** check except stage 0's own holds in 1 (kept until a mechanism replaces them), 16 (`G_PAIR`) and the physical venue limits in 4 and 13. Cancels and the emergency sale skip check 1 too, as they pass `_place`'s lines today. How these apply to exits is written under each.
  - **The gate first classifies a sell, by direction, then by size.**
    - It is an exit only if it moves its sleeve toward the plan's target, or if it is a take-profit, stop or close of an existing lot of that sleeve.
      - For the core: P_exit (check 6) is above the core target (check 5's explained quantity), and the sell takes it at most 1 lot + rounding below the target, the same tolerance a buy gets above it.
      - For a lot: at most that lot's remaining quantity.
    - An exit above its bound (the reduction to the target, the lot's remainder, or the bot's free BTC, §0.1-3) is cut to the bound, with `G_SIZE` logged, and is then an exit. An exit is never denied whole.
    - The emergency sale and the owner's manual page orders are owner actions. Test and drill sells are test orders (check 5). Neither kind is classified as an exit.
    - **Any other sell is denied `G_SIDE` and alerts:** a buy whose sign flipped, a sell from a stale or wrong target, a sell while the plan says buy. No true exit falls in this class, so the rule never blocks one. A core sell with no core target is `G_SIDE` too: a core target of None means no core order at all (check 2).
  - In particular, exits skip 14 (clock) and 15 (envelope and approval). A pre-V0.11 real-money sleeve such as the harvest has no T4 record until T3's 30-day renewal. Without this, its take-profit and exit sells would be denied `G_NO_APPROVAL`.
  - The collar (11) may re-price an exit (M4); it never denies one.
  - **A check whose provider is not deployed yet.** B2 ships the gate before the collar, the flow brake, intent ids, the envelope and the approval pipeline exist (A.5). So each check has its own sub-switch, `enforce.gate.<check>`.
    - A check returns `n/a` when its providing mechanism is absent from `policy.SWITCHES` in this build or set `off`, or when the stage-0 item it reuses is not merged (A.5). The `n/a` is logged once a step as `gate_na:<check>` and counted on the control page.
    - That is decided from the registry and the build, never from the input's value. Once the provider is `shadow` or `on`, a missing, None or stale input denies (check 3).
    - So "not built yet" never becomes "deny every buy", and "built but broken" never becomes "allow".
  1. **State.** The stage-0 entry gate (S0-02 `_entry_gate`) and the trading state (M3): `G_HALTED`, `G_REDUCING` (risk-adding only).
     - **Stage 0's own holds, for every order, exits included.** In `on` mode check 1 is where `_place`'s halt, pause and orderly-exit lines live. It applies them exactly as `_place` does today, letting only the emergency sale (`liq`) and cancels through (and the owner's manual orders past a pause, as `force` does), for as long as M3 leaves their cause to the stage-0 path:
       - the owner's stop (a `manual` halt, `_halt_now`), until C9(a) maps it and `enforce.states=on`;
       - stage 0's other `HALT_BLOCK` halts (`balance`, `unknown` and `twin`, which `halt_mode=stop` raises; `livebot.py` about 113 and 2175-2177, C) and the orderly exit (`_exit_until`), while `enforce.states` is not `on` or `integrity_mode=stage0`;
       - the pauses (`feed`, `plan`, `dq`, `price`, `api`; `daycap` already frees sells, S0-07), while `enforce.collar` is not `on`.
     - **With the collar `on`, a pause no longer holds an exit or a protective order.** The exit goes as a limit IOC at the collar's reference bound and follows M4's exit re-price rule. Without the collar it would go at the very CEX.IO price the pause distrusts. Risk-adding orders stay held by the pause.
     - The codes are stage 0's own (the halt kind, `pause_<kind>`), so the gap ledger prices them as now.
  2. **Plan completeness and freshness** for risk-adding orders. The gate consumes stage 0's verdicts; it does not re-derive them with other rules.
     - **Core:** the parts dq, risk and state (S0-13) must be present and `ok`. Lessons and the allocator never block the core (S0-15 "never the core"; S0-15 leaves the core uncapped when the allocator fails; S0-20). Stale on-chain data is handled by S0-14's hold of the core target, not here: a core target of None means no core order at all. Requiring lessons, alloc or on-chain age for the core would bring back the S0-20 class, an auxiliary failure blocking V7ns's buys.
     - **Sleeves:** S0-15's per-sleeve verdict (`plan_parts_gate`: the `lessons_error` block, the allocator's zero caps) decides.
     - **Freshness** needs no stage-0 item. The plan must be at most `plan_max_age_s` old, read from the plan's own time stamp, which stage 0's `plan` pause already reads (`livebot.py` about 3721, C). This part is deployed with the gate in B2.
     - **Manifest.** The running manifest (and, once M9 is deployed, the plan's) must equal the approved manifest. This part is T4's change guard and follows `enforce.manifest_guard`, not the gate's switch: it denies only while that guard is `on`, and records would-deny in `shadow`. T4 defines the manifest, how owner settings, upgrades and restores approve a new one, and the bootstrap at the first V0.11 start.
     - Codes: `G_PLAN_PART`, `G_PLAN_STALE`, `G_MANIFEST`. Only the parts verdicts wait for stage 0: until S0-13 and S0-15 are merged the parts record does not exist, and that part alone is `n/a` (A.5).
  3. **Safety inputs fail closed.** Any exception, NaN or None inside the gate's context denies risk-adding orders: `G_SAFETY_INPUT` (OSS-H10V). That includes the input of every deployed provider; only a provider that is not deployed gives `n/a` (above).
  4. **Exchange rules.** Precision, and the exchange minimum exactly as stage 0 sizes it, reused verbatim: S0-08's `_fit_min` at the order's own price (fee-inclusive for buys) and stage 0's × 1.02 sizing margin (`_cap_qty`, S0-04; C). The gate and the sizer then never disagree. An extra gate margin (an earlier draft had × 1.10) would deny orders stage 0 sizes on purpose. No raw Market order (CEX.IO market orders are IOC-only and can be partly executed "based on system constraints": EXE addendum). Codes: `G_EXCH_MIN`, `G_TYPE`.
     - **For exits** only precision and the plain venue minimum apply (no sizing margin). A raw Market exit is converted to a limit IOC at the collar bound, never denied.
  5. **Plan-bounded side and size, per sleeve** (REL-H1). A buy needs the sleeve's explained quantity − P_risk > 0 (check 6). Its quantity must be ≤ explained − P_risk + 1 lot + rounding. Codes: `G_SIDE`, `G_SIZE`.
     - **Explained quantity, per sleeve.** Core: the plan's core target (`twin['v7_target']` after `wait_oc` and `oc_hold`, the V7ns target as M9 defines it) until M9 is deployed, then the envelope's target. Bid: the plan's notional plus the E11 answer (C9(b)). Harvest: the ladder's own level and lot size within its budget and lot count (`harvest.Ladder`, C). Swing: the setup's size. A sleeve whose explained quantity is not defined yet (the lab, the experiment, and the bid until E11 is answered) is `n/a` here and stays bounded by checks 7-9.
     - **Manual and test orders** (the owner's page orders, the Trade-permission test, the order-type probe, the execution check and the drill) have no plan quantity and no sleeve budget, so checks 5 and 7 do not apply to them. Every other check does: cash, pair, collar, exposure cap, duplicate intent, flow, clock and venue limits.
       - Test and drill orders are capped instead at about 1.1 × the exchange minimum (the tests size at × 1.05 and × 1.1 of it today, C), and each needs the owner's click, which writes a one-time approval record (T4) that check 15 reads.
       - One test starts without its own click: `set_mode('live')` starts the Trade-permission test by itself (`livebot.py` about 1003, C). The owner's switch to real money is that click: it writes the test's one-time approval in the same step. The test keeps the 1.1 × minimum cap and every other check.
       - A manual order is the owner's own action from the page, so check 15 reads the order itself as its approval.
     - A sell is classified as above: an exit, an owner action, a test order, or `G_SIDE`. An exit above its bound is cut to the bound, with `G_SIZE` logged. It is never denied whole.
     - At 85 USD one minimum lot is about 15-30% of equity, so a percentage value cap is useless. "Is this order explained by the plan?" carries the protection that value caps carry for large firms.
     - At 1,000 USD, add a per-order cap of at most 1.5 × the largest plan-explained order (REL Q7).
  6. **In-flight counting, two projections** (REL-H14V). They are separate because an unfilled sell may never fill.
     - **P_risk, used by every risk-adding check (5, 7, 8, 9).** Filled BTC + the remaining quantity of every open buy (states sent, acknowledged, unknown, resting, partly filled), and every resting stop-buy at full size.
       - No credit is given for unfilled sells. A resting take-profit or a core sell chase that is being cancelled still counts as held until it fills.
       - Without this, a harvest lot's resting take-profit cancels the lot out of the harvest's projection. A cancelled core sell chase lets a buy toward a raised target through, and if the sell never fills the account overshoots. Check 9 would also let exposure pass the cap while take-profits rest above the market.
       - This is the same rule as M6, which never subtracts sells. Nautilus reserves quantity only for position-*reducing* checks (OSS addendum [E]).
     - **P_exit, used only to size exits.** Filled BTC − the remaining quantity of every open sell, resting stop-sells at full size. A new exit never offers BTC that is already offered.
     - **Invariant, checked every step and before any new sell:** Σ resting stop-sell quantity ≤ the exchange's free BTC. That free figure still contains the stops' own quantity, because CEX.IO stops lock no balance. A stop beyond it would be rejected at trigger (OSS-R9 [E]). On a breach the newest stop-sell is cut or cancelled and an alert is sent. An exit is never held back for it.
  7. **Sleeve budget.** P_risk of the sleeve ≤ the sleeve's approved budget (allocator caps; the harvest budget): `G_SLEEVE_BUDGET`.
  8. **Cash.** Usable USD ≥ notional × (1 + fee): `G_CASH`. Usable USD is S0-06's `one_free_usd` formula, reused verbatim: the exchange's free USD, which already excludes what resting limit buys hold, minus only what that figure cannot show yet (the buys sent since the last balance read, the harvest's own free cash, the chase reservations). Subtracting every open buy again would count the resting ones twice. Until S0-06 is merged this check is `n/a` (A.5).
  9. **Hard exposure cap.** (P_risk + the order) × the reference price ≤ the cap in USD: `G_EXPOSURE_CAP`. Resting sells make no room under the cap until they fill.
     - Every cap is converted to USD at the reference first, and an unset cap is ignored (0 means "off" in this config): `max_btc_exposure_pct` × equity, `max_btc_usd`, the venue cap (C6). This is `risk.py`'s own rule (`min(capf × E, capu) if capu > 0 else capf × E`, C). A literal min over a percentage, dollar amounts and zeros would mix units and, with the default zeros, deny everything.
     - `max_equity_usd` is not an exposure cap. It caps the capital the plan is applied to (`LiveBot.eq_used`, C), so it reaches the gate through the plan's target (check 5).
  10. **Duplicate intent.** An order whose intent id (M8) already has a live attempt: `G_DUP_INTENT`.
  11. **Price.** The dual-band collar, the velocity hold and the stale-quote guard (M4): `G_COLLAR_TOUCH`, `G_COLLAR_REF`, `G_VELOCITY`, `G_STALE_QUOTE`.
  12. **Flow brake and conservation** (M5): `G_FLOW`, `G_CONSERVATION`.
  13. **Venue limits** (physical: they apply to exits too).
      - At most 20 active orders. Only "20 active taker orders" is in the visible CEX.IO docs; the "50 maker" figure is inside an HTML comment and is not authoritative (EXE addendum).
        - **For an exit at the cap,** the gate cancels the oldest resting risk-adding order of the bot first, using the cancel reserve, and then sends the exit. It does not deny it.
        - Only when none of the 20 is risk-adding is the exit physically blocked. That pages the owner.
      - Points: points used this minute + the call's cost ≤ 150 of 200, with 25 points reserved for cancels and cancel-all (5 points each). A breach locks the key, cancels included, until the next calendar minute (EXE-R4).
        - The 200 points are **per key** and shared by every process that uses the key (EXE addendum [E]). Today the guardian reads the same `secrets/cex_keys.json` (`guardian.py`, C), and the engine's page tests use it too. The gate alone cannot see their calls, and M6 adds per-minute polling.
        - So `policy.LIMITS` allocates the budget per process: executor ≤ 110, guardian ≤ 30, engine and page ≤ 10, 150 in all (defaults [?], fixed in PREREG from measured call counts).
        - **Who may draw on the 25-point reserve** (stated once, here): cancels and cancel-all, from any process; and an exit, only for the cancel-then-send at the open-order cap (above). Nothing else.
        - Every private call in every process first adds its cost to a shared per-key, per-minute counter file (`state/points_<key fingerprint>.json`, under a file lock). It is refused locally, as "not sent", when its process share or the total would pass (cexapi's local budget already reports a refusal this way: `budget_not_sent`, C).
        - Preferred, with C1(k): the guardian gets its own Read+Trade key with the IP allow-list (CEX.IO allows 5 keys [E]). Its polling then cannot lock the executor's key, and it can still cancel while the executor's key is locked.
      - Codes: `G_OPEN_CAP`, `G_RATE`.
  14. **Clock** (risk-adding only). PC clock vs server more than 15 s off denies risk-adding orders, and more than 5 s alerts. The REST order timestamp window is 30 s and the WebSocket window 20 s (EXE-R5). Code: `G_CLOCK`.
  15. **Envelope and approval** (risk-adding only). The plan's target must have passed the Simplex envelope (M9). The sleeve's state needs a valid approval record (T3, T4). Codes: `G_ENVELOPE`, `G_NO_APPROVAL`.
      - `G_NO_APPROVAL` applies to sleeves and to approved deviations from V7ns only. The core at the floor F (M9) needs no record beyond the owner's live-mode consent, so it is never demoted for lack of a renewal (T3).
      - A pre-V0.11 real-money route on T3's renewal list counts as approved until its renewal deadline. After the deadline, T3 demotes it to shadow, which needs no approval. Its exits continue either way.
  16. **Pair.** Any pair other than BTC-USD is denied, always: `G_PAIR` (SEC-R4, the thin-pair pump).
- **Where it lives.**
  - New `app/pretrade.py`: `check(order, ctx) -> dict(allow, code, why, price, risk_adding, exit)`. It is pure: no network, no clock read (`ctx['now']`), no file access.
  - `LiveBot._gate_ctx()` builds `ctx` from `st`, `last_bal`, `last_quote`, `px_live`, `plan`, the persisted guard state (M7) and `policy.LIMITS`.
  - It is called in **one sender**, `LiveBot._send(order, ctx)`, and nowhere else; `_send` is the only bot code that reaches the venue. `_place` calls `_send` right after `lim.qty(qty)` and before the existing halt and pause lines.
    - In `off` and `shadow` mode those lines run unchanged.
    - In `on` mode they become check 1's inputs, and check 1 applies them to every order, exits included, exactly as they act today, until a mechanism replaces them (check 1).
  - Three paths send real orders outside `_place` today and move onto `_send`: the Trade-permission test (`test_connection`, through `rv.place`), the order-type probe (`test_order_types`, `api.new_order`) and the execution check (`_verify_run`, `api.new_order`) (C). The live drill (X8) uses `_send` too. Each goes through the gate as sleeve `test` or `drill` (check 5).
  - A D7 contract enforces it along **one named chain**:
    - every caller reaches the venue only through `LiveBot._send`;
    - `_send` calls a venue's `place` (`self.venue.place`, or `rv.place` for the Trade-permission test's own `RealVenue`);
    - only `RealVenue.place` calls `api.new_order` (`livebot.py` about 270 and 276, C);
    - only `CexAPI.new_order` calls itself, for its stop-type retry (`cexapi.py` about 408, C).
    
    Any call of `new_order` or of a venue's `place` outside that chain fails. The research simulators' own `place` (`scensim`, `scenrun`) is not a venue; D7 already forbids those modules to import `cexapi` or call `_place`.
  - Denials go through the existing `_block(code, ...)`, so the gap ledger (`gapaudit.ledger`, `whatif`) prices every denial and every would-deny.
- **Switch.** `enforce.gate`, default `shadow`.
  - It moves to `on` when both of these hold, and the owner then confirms.
    - **On the pre-registered replay**, which has the power (thousands of core decisions and chase children): 0 legitimate core orders would-denied, at most 1 false entry would-deny a month, and a would-deny cost from the gap ledger ≤ 0.3 CAGR points against V7ns.
    - **In shadow on the owner's PC**, for at least 14 calendar days **and** at least `N_shadow` core decisions with their chase children (PREREG; default 30 [?]), whichever comes later: 0 legitimate core orders would-denied, and every would-deny explained. Fourteen days hold only about 2-5 core decisions, too few to test a monthly rate, so the forward window checks that the live path agrees with the replay.
    - **Expected duration.** At 2-5 core decisions per 14 days, 30 decisions take about 3-7 months. So the gate, and every mechanism that denies through it (M3's states, M4, M5, check 15), stays in `shadow` well past the 4-6 weeks of building and the 14-day gate (A.5 schedule). A smaller `N_shadow` needs its own PREREG argument that the forward window can still show a disagreement with the replay.
  - Each sub-switch (`enforce.gate.<check>`) moves on its own, by the same rule.
  - OFF: the gate is not evaluated.
- **May never.**
  - Create, enlarge or flip an order.
  - Raise a price limit on a buy or lower one on a sell.
  - Deny an exit, a cancel, a protective order or the emergency sale. The one exception is a stage-0 hold that check 1 keeps exactly as `_place` applies it today, until a mechanism replaces it.
  - Read the network.
- **Acceptance tests** (`tests/test_v011_gate.py`):
  1. The exits-never-blocked and no-risk-raise properties (§0.3).
  2. In-flight: two core buys in the same cycle with a 0-30 s ack delay; the second is denied `G_SIZE`. The overshoot of (exposure including fills) over (target + 1 lot) is 0 (REL-H14V).
  3. **Unfilled sells are not credited** (Hypothesis). Random states hold resting take-profit sells above the market, a core sell chase in the middle of a cancel, and resting stop-sells. Then the target is raised.
     - Every buy is sized from P_risk.
     - If none of the sells ever fills, the overshoot over (target + 1 lot) is 0.
     - Check 9 never lets P_risk exposure pass the cap.
     - The stop-sell invariant holds after every step.
  4. Fail-closed: the risk field set to None, NaN, raising, or a stale `as_of`. Buys are denied with the right code and sells pass (OSS-H10V; REL-H2).
  5. Replay: frozen-engine V7ns daily targets 2014-2025 at 85, 250 and 1,000 USD with the 0.00026 BTC minimum and lot rounding.
     - 0 legitimate core orders denied.
     - At least 99% of injected order-level faults denied before send: 10× size, a sign flip in both directions (a buy sent as a sell and a sell as a buy), duplicate send, stale target, an old rule re-activated by a flag (REL-H1). In B2 the bound is scored only on the faults whose catching checks are deployed then (A.5).
     - 0 exits blocked.
  6. **Minute replay of the real chase.** A daily-target replay cannot show the child orders of the executor's chase: re-prices, IOC tries, `_core_retry`, slices and post-only resends. So the same pass criteria also run on a `ReplayVenue` minute replay with the executor's real `_chases`. It uses Bitstamp minutes 2014-2026 and CEX.IO bid/ask where `alt_day` has it. Pass: 0 legitimate child orders denied by `G_SIZE` or `G_CONSERVATION` (M5).
  7. Exits at the edges:
     - a pre-V0.11 harvest lot with no T4 record sends its take-profit and exit sells;
     - with 20 orders resting, an exit cancels the oldest resting risk-adding order and is sent within 2 steps;
     - with the plan missing `plan['envelope']`, buys are denied and exits pass.
  8. Off and shadow equivalence on the mock and on a `ReplayVenue` day, under each `halt_mode` (§0.3-1).
  9. Every code emitted is in `gapaudit.GATES`.
  10. **Every send site goes through the gate.** An AST scan of `app/*.py` lists every call of `new_order` and of a venue's `place`. The only ones allowed are the named chain above: `_send` → a venue's `place` → `RealVenue.place` → `api.new_order`, plus `CexAPI.new_order`'s own stop-type retry. The Trade-permission test, the order-type probe, the execution check and the drill each leave a gate record (allow or deny).
  11. **Providers not deployed.** With M4, M5, M8, M9 and T3 absent, checks 10-12 and 15 are `n/a` and no legitimate core order is denied. With each provider deployed and its input set to None, the matching check denies.
  12. **Check 2 follows stage 0.** A lessons or allocator failure, or stale on-chain data, never denies a core buy (S0-15, S0-20, S0-14). A failed dq, risk or state part does.
  13. **Units.** With `max_btc_usd=0`, `max_btc_exposure_pct=100` and no venue cap, check 9 allows the plan's core buys; with an 80% cap it denies above 80% of equity. Check 8 does not subtract resting limit buys that the exchange already holds.
  14. **Points across processes.** With the executor at its share and the guardian polling every minute (balances, open orders, recent fills), no simulated minute passes 150 + 25 points on one key, and a cancel always finds its reserve.
  15. **Stage 0's holds with the gate on.** With `enforce.gate=on`, M3 in `shadow` and the collar in `shadow`, under each `halt_mode`: for each `HALT_BLOCK` kind (`manual`, `balance`, `unknown`, `twin`), the orderly exit, and each pause (`feed`, `plan`, `dq`, `price`, `api`, `daycap`), the orders, the books and `state.json` equal stage 0, exits and protective orders included. With the collar `on`, an exit under a `price` pause goes as a limit IOC at the reference bound within 2 steps, while a buy stays held.
  16. **Sell direction.** With the core above, at and below its target, and sleeves with and without lots: only sells toward the target, and take-profits, stops and closes of existing lots, pass as exits. Every other strategy sell is denied `G_SIDE` with an alert. Every true exit of the §0.3-3 property still passes, and test, drill, manual and emergency sells are not denied `G_SIDE`.
  17. **The bot's free BTC.** A manual lot (part of it locked in an owner's website sell), attested external BTC, and books that overstate the core by 1 lot: no exit, HALTED exit or forced resend (M8) sells beyond the bot's free BTC (§0.1-3). With correct books, a core exit to a 0 target sells the whole core, the BTC the owner's website sell locks counted once.
- **Mutation entries.**
  1. The projected holding ignores open buys.
  2. Every sell is classified as risk-adding (exits go through the risk checks).
  3. An exception while building `ctx` returns allow.
  4. The size bound uses +10 lots.
  5. The cancel reserve is not kept in the points budget.
  6. `G_PAIR` accepts any pair.
  7. Open sells are credited in the buy-side projection (P_risk subtracts resting sells): test 3 must fail.
  8. Check 15 is applied to exits: the pre-V0.11 harvest case of test 7 must fail.
  9. An exit at the open-order cap is denied `G_OPEN_CAP` instead of cancelling the oldest risk-adding order: test 7 must fail.
  10. A send site outside `_send` (the execution check calls `api.new_order` directly): test 10 must fail.
  11. A deployed provider's None is read as `n/a`: test 11 must fail.
  12. Check 2 requires the lessons part for the core: test 12 must fail.
  13. Check 9 takes a literal min over the raw cap values, zeros included: test 13 must fail.
  14. The guardian's calls are left out of the shared points counter: test 14 must fail.
  15. Exits skip check 1 under STOPPED (a `manual` halt): test 15 must fail.
  16. A pause stops holding exits while the collar is in `shadow`: test 15 must fail.
  17. A sell away from the target is classed as an exit (sells classified by size alone): the sign-flip part of test 5 and test 16 must fail.
  18. Exits are capped by the exchange's free BTC alone: test 17 must fail.
- **Evidence.** REL-H1, H2, H14V, R1, R3, R4; OSS-R1, R3, R8, R11, H10V; PAT-R1; EXE-R4, R5, R10; EXE addendum (200 points a minute per key, shared by REST and WebSocket; up to 5 keys) [E]; MUL-R2, R3; 15c3-5 release [E]; RTS 6 Art. 15(3) [E, draft]; Knight ¶21-22 [E]; Nautilus RiskEngine: one gate, cancels bypass it, approved submissions reserve quantity for position-reducing checks only (OSS addendum) [E]. Stage 0: S0-02, S0-04, S0-06, S0-08, S0-13, S0-14, S0-15, S0-20.

#### M3. Trading states ACTIVE / REDUCING / HALTED, with kill and stop-entry from the page and the phone
- **Purpose.** One explicit state per account and per sleeve, with cause codes. Every existing halt, pause and kill maps onto it. The owner gets the kill functionality RTS 6 Art. 12 asks for: a single decision withdraws all of the bot's orders or any subset (ESMA Q&A 16 [E]).
- **Semantics.**
  - **ACTIVE:** every order passes through the gate.
  - **REDUCING** has two kinds. In both, exits, protective sells, take-profits and cancels go on.
    - **Data-integrity causes** (stale feed, plan, sync, dq, L1): new risk-adding sends are held.
      - Resting non-marketable buys that sit inside the collar by a **fresh** reference stay.
      - They are cancelled only if no fresh reference exists or the collar moves past them.
      - So a self-clearing data episode does not cancel a harvest ladder and then re-place it. The re-placements would feed the kill switch and the turnover cap (M5).
    - **Money-rule causes:** risk-adding orders are denied and resting risk-adding buys are cancelled, as `_kill_check` does now.
  - **HALTED:**
    - no strategy order, except exits at a collared price, sized min(the bot's free BTC (§0.1-3), the reduction the **books'** core holding needs to reach the V7ns target, plus sleeve lots being closed). They are never sized from exchange truth alone, so the owner's manual lot is never sold;
    - the owner's emergency sale and cancels;
    - all bot buys cancelled, protective sells kept.
    
    Unlike Nautilus's HALTED, which denies even protective stops (OSS addendum [E]), this bot's HALTED never blocks an exit. That is the F24 lesson.
  - **STOPPED (owner):** the existing stop button, mapped to its **current** meaning until the owner decides C9(a). A manual halt is in `HALT_BLOCK`: all bot orders are cancelled and only the emergency sale (`liq`) and cancels go out (`livebot._place`, C). Only the owner sets or lifts it.
  - **SHADOW** (sleeves only): the sleeve's intents are logged and its fills are simulated.
- **Transitions.** Every automatic transition below acts only when `enforce.states=on` **and** `enforce.integrity_mode=reducing` **and** the cause's own switch is `on`. Otherwise it is recorded as `would_transition` (kind `would`, §0.2) and the stage-0 path decides.
  - **Stage 0's pauses** (`feed`, `plan`, `dq`, `price`, `api`) are data-integrity causes. Until the collar is `on` they also hold exits, as at stage 0 (M2 check 1): without the collar an exit under them would go at the price they distrust.
  - **Automatic ACTIVE → REDUCING (data-integrity causes):**
    - stale data or plan parts, sync unconfirmed, guard errors (S0-16);
    - restart budget exhausted (default 3 restarts in 10 minutes [?]: REL-H6's proposal, not a measured value; Erlang/OTP's default restart intensity is 1 in 5 s. PREREG fixes it from the measured restart record);
    - venue L1a/L1b (M4) and L2 (X4). L1c, a wide spread alone, is not a REDUCING (M4).
  - **Automatic ACTIVE → REDUCING (money-rule causes):**
    - collar repeat, flow brake, conservation, turnover, headroom;
    - unexplained P&L (M10), envelope breach;
    - books and exchange disagree (stage 0's `balance`), and an open order the bot did not send (`unknown`). These are stage 0's two other automatic `HALT_BLOCK` kinds. Their exits continue, capped by the bot's free BTC (§0.1-3), so a wrong book can never sell the owner's BTC. Under `integrity_mode=stage0` the owner's `halt_mode` decides them as now (M2 check 1);
    - guard state restored from an older generation (`guard_fallback`, M7). It is not a money rule, but the bot cannot prove its guards are complete, so only the owner resumes it.
  - **Twin:** REDUCING with S0-11's own rules, never HALTED.
    - It acts in every `integrity_mode`, because stage 0 already enforces it (`twin_entry_always`). One exception keeps stage 0 exact: in `halt_mode=stop` stage 0 makes `twin` a full `HALT_BLOCK` halt, and M2's check 1 keeps that halt while `integrity_mode=stage0`.
    - New buys are blocked and exits are sized from this copy's **own books** only. Two copies sizing from one exchange truth would both sell the same reduction.
    - It ends 30 minutes after the other copy's last *new* order, or with the owner's phrase.
  - **Automatic → HALTED** only on:
    - the running manifest (code, `frozen/` and the policy-relevant config subset, T4) ≠ the approved one, outside T4's approved change paths (owner settings, upgrades, restores). Knight lesson: halt first, roll back second (PAT addendum). An upgrade or a restore waiting for its approval is not such a mismatch: with the guard `on` it is a REDUCING of cause `manifest_pending` (T4), never HALTED and never real money off;
    - the non-BTC tripwire (X7).
  - **The owner's kill** → HALTED once C9(a) maps it. Until then it is STOPPED. An owner command is not an automatic cause, so `integrity_mode` does not gate it.
  - **Books unreadable** (no generation of `state.json` readable): S0-17 stays exactly as it is. Real money is off with a manual stop (STOPPED).
    - No strategy exit is sent. Nothing tells the bot which BTC is the owner's manual lot, so an exit sized from exchange truth could sell it.
    - When an older generation is readable, exits are sized from it, never beyond its core holding.
  - **Not a cause: the expectation floor.** It compares the account value with the start value against a bootstrap drawdown curve. The halt line in `guard_curve.json` is 0.52 of the start value at 365 days, 0.44 at 730 (`livebot.py` about 3680-3690, C). So it is a **drawdown entry brake**: [N] for the core (charter §3), and V7ns's MaxDD of −65.5% crosses it exactly where V7ns rebuys.
    - While M3 is a record, it does exactly what stage 0 does. That is a warning in `warn` mode. In `stop` or `entry` mode stage 0 makes it an entry block (`HALT_ENTRY=('expect',)`) for every sleeve, the core included. That is the B.9 item, so C2 recommends keeping `halt_mode=warn`.
    - Once `enforce.states=on`, under either `integrity_mode` it may block **sleeve** entries only. It never blocks core buys, and it never makes a REDUCING or HALTED state. See B.9 and C2.
    - So `states=on` always removes it from the core, `integrity_mode=stage0` included. That is the one deliberate place where `states=on, integrity_mode=stage0` differs from stage 0 (in `entry` and `stop` mode), and the equivalence test carves it out.
  - **Resume.**
    - A data-integrity REDUCING (stale feed, plan, sync, dq, L1a/L1b) resumes by itself when its cause has cleared for `T_clear` (default 15 minutes [?]), **at most `N_resume` automatic resumes per rolling 24 h** (default 2 [?]). The next one needs the owner.
      - The idea is NYSE's cap on automatic re-enables (US 12,450,659 B2). The patent caps the number but gives none (PAT addendum, row 13). The 2 and the 15 minutes are PAT-H10V's proposal, not evidence.
      - Before PREREG fixes them, the daily distribution of pause and would-REDUCING episodes is measured from `<account>/blocks/YYYY-MM.jsonl` and the gap ledger, M3's shadow records included. `N_resume` and `T_clear` are then chosen so that a normal day passes the cap at most about once a year. The 4 GB PC, with its sync, plan and feed pauses, is the case to measure: otherwise a third data episode on a normal day would leave the core unable to buy until the owner acts.
      - A value above 2 lets more resumes happen without the owner, so it is a risk-raising setting: it needs the owner's approval record and the 24-hour wait (§0.2).
    - Money-rule causes never resume by themselves; they need a consent ticket. These are the exposure cap, flow brake, conservation, turnover, headroom, unexplained P&L, `balance`, `unknown`, tripwire, manifest and `guard_fallback`. `manifest_pending` ends with the owner's approval of the new manifest itself (T4). The `resume` kind already exists in `consent.py`.
  - **Integrity mode.** `enforce.integrity_mode` takes two values.
    - `stage0` (default): the existing `halt_mode` decides exactly as now. That is `warn` since the owner's decision of 2026-12-02, or `entry` or `stop` if the owner picks them.
    - `reducing`: the automatic transitions above act. The owner's `halt_mode` setting is kept and shown.
- **The owner's two buttons** (deferred E35; they wait for C9(a)):
  - "Stop new trades, keep protective orders" = REDUCING.
  - "Stop and flatten" = HALTED plus the emergency sale, with a consent ticket.
  - Until C9(a), the existing stop button stays STOPPED with its stage-0 meaning.
- **Phone.**
  - Telegram inbound commands (none exist today: OSS grep found no `getUpdates`) for an allowed chat-id list only:
    - `/status`;
    - `/stopentry` → REDUCING (only once `enforce.states=on`);
    - `/kill` → today's stop (STOPPED) until C9(a), then HALTED and cancel all bot buys.
  - `/resume` and `/flatten` need a consent ticket from the page.
  - No command raises risk. So a stolen Telegram token can at worst stop entries (SEC-R10).
- **Where it lives.**
  - New `app/tradestate.py`: a pure transition table plus the persisted record (M7).
  - `LiveBot.halt`, `resume`, `_pauses`, `_kill_check` and `_guards` write causes. `blocked()` and S0-02's `_entry_gate` read the state.
  - The guardian reads it. The control page shows the state, its cause, since when, and the automatic resumes left.
  - Phone commands live in a small engine thread with a minimal priority outbox: state changes and money alerts go first, with retry. That outbox lands in B2 with M3; X3 completes it in B5 (A.5).
- **Switches.**
  - `enforce.states`, default **`shadow`: a record only** until the owner decides C2 and C9(a).
    - It computes the state the policy would assign, records it and shows it on the control page.
    - The existing halt, pause, kill-switch, S0-11 and S0-17 paths decide every order exactly as at stage 0, in every `halt_mode`. That holds with `enforce.gate=on` too: check 1 reads those lines and applies them to exits as `_place` does (M2).
    - It moves to `on` only after C9(a) is decided (what the stop buttons mean) and with the owner's confirmation.
  - `enforce.integrity_mode`, default `stage0` (the owner's standing `warn` decision); recommended `reducing` (C2). It only matters once `enforce.states=on`.
  - OFF: no state record.
- **May never.**
  - Transition automatically toward more risk, except the bounded automatic resume of data-integrity causes.
  - Act on an automatic cause while `integrity_mode=stage0`.
  - Cancel protective sells in REDUCING.
  - Block an exit in any state a mechanism sets.
  - Size an exit from exchange truth beyond the books' core holding, or sell the manual lot.
  - Once `on`, let the expectation floor block core buys.
  - Accept a phone command that raises risk.
- **Acceptance tests** (`tests/test_v011_states.py`):
  - an exhaustive transition-table test;
  - off- and shadow-equivalence under `halt_mode` warn, entry and stop (§0.3-1). With `states=shadow` and with `states=on, integrity_mode=stage0` the orders equal stage 0 in all three, the twin and unreadable-books cases included. The one carve-out is under `states=on`: the expectation floor no longer blocks core buys in `entry` and `stop` mode (the next test);
  - the exits-never-blocked property in REDUCING (both kinds) and HALTED;
  - twin: the S0-11 entry block and its 30-minute refresh rule are unchanged. Each copy's exits are sized from its own books only;
  - unreadable books (no generation readable): no strategy order. With a manual lot on the exchange, no sell ever exceeds the books' core holding;
  - `balance` and `unknown` under `integrity_mode=reducing`: buys denied, exits continue, and with books that overstate the core no exit sells the manual lot;
  - the expectation floor with `states=on` under either `integrity_mode`: core buys are never denied by it, and sleeve entries may be;
  - the F24 replay (`_guards` raises on every step): exposure is back within 1 lot in the exit direction within 15 minutes, with 0 blocked sells (REL-H6);
  - the data-integrity episode after the `N_resume`-th within 24 h stays REDUCING until a consent ticket;
  - a data-integrity REDUCING keeps resting non-marketable buys inside the collar. A money-rule REDUCING cancels them;
  - the state survives a restart (M7);
  - on the mock, `/kill` reaches venue-confirmed cancels within 30 s (roadmap V0.11 target).
- **Mutation entries.**
  1. HALTED denies exits.
  2. The automatic-resume counter is not incremented.
  3. A money-rule cause resumes automatically.
  4. REDUCING cancels protective sells.
  5. `/resume` works without a ticket.
  6. An automatic transition acts while `integrity_mode=stage0`: the warn-mode equivalence test must fail.
  7. The expectation floor is an integrity cause that blocks core buys: the expectation-floor test must fail.
  8. HALTED sizes exits from the exchange's free BTC alone: the manual-lot test must fail.
  9. Twin goes to HALTED with exchange-truth exits: the two-copy test must fail.
- **Evidence.**
  - OSS-R2, R14; PAT-R2 (with the NYSE re-enable cap); REL-R3, R4, H6.
  - Nautilus TradingState [E]; RTS 6 Art. 12, 15(2) (a throttle re-enabled by a designated person) and 15(6)-(7) [E, draft].
  - Freqtrade's locks are entry-only by construction [E].
  - Stage 0: S0-02, S0-11, S0-16, S0-17; deferred E35.

#### M4. Dual-band price collar with a velocity hold and the calibrated stale-quote guard
- **Purpose.** No order at an absurd or stale price, and no marking, P&L or risk trigger from a stale CEX.IO quote.
  - B2C2 v Quoine: a programming error let an algorithm accept offers at about 250 times the market rate (abstract [P]; REL's feed-loss account of it is unverified).
  - Knight's 9.5% collar did not apply to its pre-open orders (¶21 [E]).
  - On 2026-10-29 the 23:59 CEX.IO mid was +94 bp over Bitstamp, so a daily core executing from CEX.IO's quote at 00:00 would have paid about 1% (VEN Q3).
- **Rules.**
  - **Band 1 (CEX.IO touch).** A marketable buy limit ≤ ask × 1.003 and a marketable sell ≥ bid × 0.997 (GIF I10's IOC allowance). A resting buy < ask and a resting sell > bid.
  - **Band 2 (composite reference)** (MIC-R4). The reference is the median of:
    - the live Bitstamp price (at most 60 s old);
    - Binance BTCUSDT converted to USD by a trailing 24-hour median ratio;
    - the CEX.IO mid.
    
    Each source has its own staleness check. The CEX.IO mid must sit within w2 of the reference, with w2 = max(40 bp, c2 × the largest absolute basis over the prior M 1-hour intervals). This is arm B or C of PAT-H9V; c2, M and the arm are fixed in PREREG.
    - **The order price is bounded on the side that can hurt:** a buy limit ≤ reference × (1 + w2), a sell limit ≥ reference × (1 − w2). A resting buy far below the market, or a resting sell far above it, cannot fill at a bad price. Examples: a harvest ladder level at least 1% below its anchor and that lot's take-profit above it (`harvest.py`, C), the Trade-permission test at half the price (or its sell at twice the price), the drill's bid 20% below or ask 20% above the market. A two-sided band would deny them, or would re-price a resting take-profit (an exit) down to the market, which the "May never" below forbids.
    - **A stop order is bounded at its trigger:** its limit within w2 of its own stop price, and its stop price on the side that cannot trigger at once. The order-type probe's stop-limit buy with its trigger at twice the price (C) passes this way.
  - **Velocity hold** (VOL-R4; CME "velocity logic" US 8,660,936 B1). If |the mid's move within 5 minutes| / σ̂(5 min) exceeds z:
    - on CEX.IO only, it is treated as a venue or data glitch: risk-adding orders are held;
    - on two venues, it is a real jump: the sleeves' resting buys are pulled for a cool-off (default 30 minutes).
    
    The core's decided trades are not held by a real jump.
  - **Stale-quote guard = venue L1** (VEN Q5). Thresholds are fixed now, from 801 days of in-sample data in which CEX.IO never failed. Each level has the action VEN Q5 gives it:
    - L1a: CEX.IO bid and ask unchanged for ≥ 15 minutes **and** |gap| ≥ 40 bp against both references with the same sign: 12 runs, 5.5 a year. Action: a data-integrity REDUCING of scope `quote` (M3), with the rules "Under L1a/L1b" below;
    - L1b: hourly median |gap| > 50 bp: 5 episodes, 2.3 a year. Action: as L1a;
    - L1c: hourly median spread > 25 bp for ≥ 3 h: 2 episodes, 0.9 a year. Action: marketable orders only within the collar, and a venue-quality incident logged. It is not a REDUCING and holds nothing: the quote is wide, not wrong (in the 2026-11-21 episode the mid tracked Bitstamp within about 15 bp, VEN Q3).
    
    These counts reproduce exactly in GV Q3 [P].
  - **Under L1a/L1b:**
    - no new resting orders, which would be free options for faster traders (MIC-R5);
    - no marketable risk-adding order against an unfavourable stale quote;
    - marking, P&L and risk triggers use the reference;
    - a decided core **buy** (risk-adding) waits for the guard to clear for at most 6 h, then goes as a limit IOC at the reference + 10 bp (VEN-H2 protocol);
    - **exits are not delayed.** A core sell toward the target is an exit (§0.1-3), and so is a sleeve exit. Each goes at once as a limit IOC at the reference band and then follows the exit re-price rule below. The PREREG version of VEN-H2 is therefore split: buys under the wait rule, sells under the exit rule;
    - a favourable stale quote may be taken only for a trade the core already decided, never to create a trade.
  - **Exits under the collar** are never denied. They are re-priced to the collar bound as a limit IOC.
    - While unfilled, the bound steps outward by a fixed step once every `N_exit` minutes (PREREG; default 5), **not every step**: a bounded, stepwise chase, as in NYSE's collar step (CA 2,876,128 A1; PAT row 23).
    - After at most `T_exit` (default 60 minutes) only band 1 applies.
    - An exit therefore makes at most 1 + `T_exit`/`N_exit` attempts (13 at the defaults), not one every 10-second step.
- **Where it lives.**
  - New engine-side reference service `app/refprice.py`. It publishes `plan['ref']`: per-source price, `as_of` and the composite. The engine already sends a Binance reference.
  - The L1 detector extends `statemachine.py`, which already names a `dislocated` state at 1% but is record-only (`state.enforce` false), with the calibrated thresholds.
  - The collar and velocity functions live in `app/pretrade.py`. The executor's `_guards` maps L1a/L1b to a REDUCING scope `quote`, and L1c to the collar-only rule.
- **Switches.**
  - `enforce.collar`, default `shadow`; `policy.collar_arm` ∈ {A, B, C}, from PREREG (PAT-H9V).
  - With the collar `on`, stage 0's pauses stop holding exits, because the collar re-prices them (M2 check 1). Until then they hold exits as at stage 0.
  - OFF: the existing `price_check_pct` (2%) pause and the record-only market state.
- **May never.**
  - Move a buy limit up or a sell limit down beyond the order's own price.
  - Deny an exit permanently.
  - Trigger a sale.
  - Mark positions from a stale CEX.IO mid.
- **Acceptance tests** (`tests/test_v011_collar.py`, data from `alt_day` CEX.IO bid/ask 2024-09-30..2026-12-09 with Binance and Bitstamp minutes, screen only).
  - **Injected faults** (PAT-H9V set):
    - limit price off by ±0.5/1/2/5/10%;
    - ×10 and ÷10 unit errors;
    - the CEX.IO quote frozen for 10, 30 and 60 minutes;
    - one reference frozen;
    - a CEX.IO-only spike and a reference-only spike.
  - **Pass:**
    - at least 99% detection of stale quotes ≥ 30 minutes, and of price errors ≥ 1% **on the side that can hurt**: a buy above the reference, a sell below it, a ×10 buy and a ÷10 sell. The band is one-sided by design, so only those count toward the bound;
    - offsets on the other side (a buy below, a sell above, a ÷10 buy, a ×10 sell) are allowed, as resting orders that cannot fill at a bad price. The test checks that they are allowed, and they count neither as detections nor as false alarms;
    - false alarms ≤ 0.1% of 5-minute and daily decision points. A false alarm is a collar, velocity or stale deny on a minute that is neither a true stale-quote nor a true offset minute (the L1a/L1b conditions against the references). L1's own activations are not collar false alarms; they are checked against their exact replay counts (12/5/2, X4);
    - the 2026-10-29 23:59 case does not execute at the stale quote;
    - on the replay of the 2025-10-10 crash (CEX.IO up to −175 bp below Bitstamp for about 1.5 h), with **every mechanism on** (§0.3-7), a core exit fills within the `T_exit` stepwise bound and makes at most 1 + `T_exit`/`N_exit` attempts;
    - an L1 episode with a pending exit: the exit's first attempt goes within 2 steps, and the M10(d) watchdog stays silent.
- **Mutation entries.**
  1. The reference uses the CEX.IO mid alone.
  2. The velocity hold never checks the second venue (real jumps treated as glitches).
  3. An exit is denied instead of re-priced.
  4. The stale test drops the gap condition: the exact-count test (L1a 12 runs, L1b 5, L1c 2 on the 2024-09-30..2026-12-09 replay, X4) must fail. VEN Q3's 12.3 a year belongs to the 25-bp variant and 111 a year to the "≥ 30 stale minutes in an hour" rule; neither is L1a's 5.5.
  5. L1 delays an exit like a risk-adding buy: the L1 exit test must fail.
  6. The exit bound is re-priced every step instead of every `N_exit` minutes: the attempt-count test must fail.
- **Evidence.**
  - PAT-H9V (CME EP 3 839 869 B1 dynamic band, US 12,586,129 B1 dual band, US 8,660,936 B1 velocity logic; Gemini US 11,423,482 B1 multi-venue reference); REL-H1.
  - VEN-R1, H2; MIC-R4, R5, H12V; VOL-R4; GV Q3.
  - 15c3-5(c)(1)(ii) and RTS 6 Art. 15(1)(a) "order-by-order and over a specified period" [E]; MiCA Art. 76(7)(d) [E].

#### M5. Send-versus-confirm flow brake and order-flow conservation
- **Purpose.** Stop runaway loops that stay under absolute caps, and silent ack loss. In Knight, another part of the system knew the parent orders were filled, but "this information was not communicated" to the router, which kept sending (¶16 [E]). The SEC charged the lack of "a control to compare orders leaving SMARS with those that entered it" (¶21 [E]).
- **Rules.**
  - **What the triggers count.** Exit attempts (§0.1-3) are counted for reporting only and feed none of (a)-(d). Re-placements after a guard-caused cancel do not count as new turnover in (c) or (d).
    - Only a true exit is an exit attempt. A sell away from the plan's target is denied `G_SIDE` before send and alerts (M2), so a sell-then-buy-back loop cannot hide its sells in this exclusion.
    - Otherwise a crash-day exit, re-sent while unfilled, would push the account into a money-rule REDUCING with no automatic resume. Each IOC would count in the kill switch's 12 an hour (`_kill_check` counts sells today, C), in (b) and in (c).
    - Exit loops stay bounded without these triggers. Exits are sized from P_exit (M2), the venue locks BTC on limit sells, the re-price cadence caps the attempts (M4), and M10 alerts above that cap.
  - **(a) Flow brake** (PAT-H11V). EWMAs (half-life 10 minutes, default) of what the bot sends (risk-adding orders and cancels) and of what the venue confirms (acks, fills, cancel confirmations). If there are at least 5 sends in the window and send/confirm > r (PREREG; default 3), or their co-movement breaks, the account goes REDUCING with an alert. This is a money-rule cause: no automatic resume.
    - **Except during API degradation.** Timeouts, 429s and late cancel confirmations (the 2025-10-10 window, for example) inflate send/confirm with no bot fault. While `_api_fail`'s pause is active (`pauses['api']`, set after 8 consecutive failures, C), or the window holds a 429 or a timeout, a brake is classed **data-integrity**: it still fires, and it resumes under M3's cap once the API has been healthy and the ratio below r for `T_clear`. If the ratio stays above r after the API has recovered, the cause becomes money-rule.
    - Conservation (b) and turnover (c) stay money-rule causes in every case.
  - **(b) Conservation per intent** (REL-H15V, adapted to how the executor chases).
    - Each child of a chase is a **new order for the remaining quantity** after a cancel (`livebot._chases`, C). Σ quantity *sent* would therefore breach "intended + 1 lot" at the second re-price, and the 10-minute notional rule would be breached by the chase's own 5 IOC tries.
    - So conservation counts **filled quantity + the live remaining quantity** of every non-terminal child, with unknown children at full size. Quantity confirmed cancelled or expired is excluded. The bound is filled + live ≤ intended quantity + 1 lot.
    - **Child count ≤ k, with k derived from the code path, not chosen.** k ≥ 1 + 6 + ceil((wait_h·60 − 90)/60) + 5 + the `_core_retry` chases + slices (the market-state slice, `max_order_usd` and the depth split) + post-only re-sends.
      - That is the first order, six 15-minute re-prices, hourly re-prices until `chase_max_hours`, and the 5 IOC tries.
      - At the default `chase_max_hours` = 4 it is at least 15 before retries and slices. The old default k = 8 would have denied the core's own IOC fallback.
      - `exec_auto` can change the wait, so k is computed from the live `wait_h`, or set to the p99.9 child count in `orders_life.jsonl` if that is larger, and written into PREREG.
    - On a breach, further risk-adding orders for that intent are denied: `G_CONSERVATION`.
    - Per rolling 10 minutes, filled + live notional of risk-adding orders ≤ the planned change + 1 lot.
  - **(c) Daily turnover** (PAT-H7). It is measured in **notional and decisions** (intents), not orders: re-prices and IOC tries are children of one decision.
    - The cap is m × explained + k_lots × lot. Explained = the V7ns target change plus the approved sleeves' planned notional for the day (default m = 2; k_lots fixed in PREREG).
    - The additive floor matters. On a day with no V7ns change a pure ratio is unbounded, so any re-price or ladder re-placement would trip a REDUCING that only the owner can lift.
    - Above the cap, the account goes REDUCING (money-rule cause).
  - **(d)** The existing kill switch (12 orders an hour, 5 refusals in 30 minutes) joins the same throttle family. With `enforce.flow_brake=on` its hourly count excludes exit attempts and re-placements after a guard-caused cancel. OFF keeps stage 0's count. Exits are never denied.
  - **No cascade.** A data-integrity REDUCING keeps resting non-marketable buys inside the collar (M3). The automatic resume therefore has little to re-place, and what it does re-place is not counted as new turnover.
- **Where it lives.**
  - `app/pretrade.py`. The flow state is updated from `_place` and `_update`, and persisted (M7).
  - The guardian computes (a) independently from the venue's order history. This is an out-of-band observer, the idea of Morgan Stanley US 10,796,366 B2 (in force: borrow the idea, not the claimed tap hardware).
- **Switch.** `enforce.flow_brake`, default `shadow`. OFF: the existing `kill_switch` only.
- **May never.**
  - Deny exits or cancels.
  - Resume by itself.
- **Acceptance tests** (`tests/test_v011_flow.py`, replay venue 2017-2026):
  - injected faults:
    - a resend storm under the PAT-H7 caps (1 extra order a cycle);
    - the venue stops acking;
    - duplicate fill echoes;
    - a cancel storm;
    - the Knight-type fault where fills are not fed back;
  - every fault detected at least as fast as the H7 caps, and strictly faster in at least 80% of the injected loops;
  - the Knight-type fault blocked within 1 cycle;
  - at most 1 false brake per simulated year on clean V7ns plus sleeves at 85, 250 and 1,000 USD, **with clean API-degradation episodes injected** (timeouts, 429s, late cancel confirmations, a 2025-10-10-like window). A replay venue without them would understate false brakes;
  - a brake during `_api_fail`'s pause is data-integrity and resumes under M3's cap; the same ratio with a healthy API is money-rule;
  - **clean runs use a `ReplayVenue` minute replay of the executor's real chase**, not daily targets. That run is where re-prices, IOC tries, `_core_retry`, slices and post-only re-sends appear. Pass: 0 `G_CONSERVATION` denials of legitimate children;
  - **the cascade scenario:** a 20-minute stale-feed REDUCING while a harvest ladder and a core chase rest, then the automatic resume. Pass: no money-rule REDUCING, no kill-switch block, turnover under the cap;
  - a quiet day (no V7ns change) with sleeve re-prices only: no turnover REDUCING;
  - the 2025-10-10 crash with every mechanism on (§0.3-7): the exit attempts trigger none of (a)-(d);
  - 0 exits blocked.
- **Mutation entries.**
  1. Confirmations counted as sends (the ratio is always 1).
  2. Conservation ignores orders in the unknown state.
  3. The brake resumes by itself.
  4. Conservation counts Σ quantity sent (cancelled quantity included): the clean chase replay must fail.
  5. Exit attempts are counted in the kill switch or in (a)-(c): the crash-day test must fail.
  6. The turnover cap has no additive floor: the quiet-day test must fail.
  7. Re-placements after a guard-caused cancel count as new turnover: the cascade test must fail.
  8. A brake during API degradation is classed money-rule: the degradation test must fail.
- **Evidence.** PAT-H11V, H7; REL-H15V; Knight ¶16, ¶21 [E]; 15c3-5 "over a short period of time" [E]; RTS 6 Art. 15(1)(a), 15(2), 16 [E, draft]; `livebot._kill_check` (C).

#### M6. Headroom kill threshold, the guardian as an independent second layer, and the cap on automatic resumes
- **Purpose.** No single order can cross a hard cap, even when the out-of-band monitor lags. The guardian checks the exact orders on the venue against what the executor wrote it would send, not the executor's opinion of them.
- **Rules.**
  - **Hard caps H that get headroom: only caps set below the physical spot limit.** These are the owner's exposure caps (`risk.max_btc_exposure_pct` below 100, `max_btc_usd`), the venue cap (C6) and each sleeve budget. `max_equity_usd` is not among them: it caps the capital the plan is applied to, not exposure (M2 check 9).
    - The default exposure cap is 100% (`risk.py` DEF, C). V7ns targets reach 100%: the frozen engines accept E5 up to 1.01 (`frozen/reverse_bot_v7.py:103`, `reverse_bot_v6.py:81`, C).
    - At 85 USD one lot is 15-30% of equity. "Exposure + open buys ≥ 100% − max_single_order" would then hold whenever V7ns is above about 70-85%. Every bull phase would become a money-rule REDUCING with no automatic resume, cancelling core buys.
    - A spot account cannot pass 100% anyway, so headroom against that cap protects nothing and only costs. In-line check 9 still enforces it.
  - **In-line (M2):** deny if P_risk + order > H.
  - **Out-of-band (guardian, every minute, its own exchange reader).** Exposure from exchange truth = BTC balance × mid + every open bot buy's remaining quantity at full size (stop-buys included). No sell is subtracted.
    - The guardian acts only if **both** hold: (i) that exposure is ≥ H − max_single_order for a headroom cap H; and (ii) it exceeds the **plan-explained exposure** by more than 1 lot.
    - Plan-explained exposure = min(the V7ns target after the envelope, the caps) + the approved sleeves' holdings and open buys within their budgets (approval records, T4) + the books' manual lot (S0-03, as the executor publishes it) + the owner's attested external BTC (§0.1-3).
      - The last two are BTC the owner holds on the account outside the bot's plan. Exchange-truth exposure contains them, so without them condition (ii) would hold whenever they exceed 1 lot, and an owner cap below 100% would give a false money-rule REDUCING that only the owner can lift.
      - They are the only executor- or owner-supplied inputs on the explained side. The exposure side stays exchange truth.
    - Then the guardian writes a REDUCING demand (M7's demands file). The executor applies it at its next step and cancels risk-adding resting orders. If the executor has not applied it within 2 minutes (a stalled executor), the guardian cancels the bot's resting buys itself, as it does on a stall today (`guardian.py`, C).
    - So a plan that sits at an owner cap by design is not a breach, while unexplained exposure near any cap is.
    - max_single_order = the largest order the bot can send: max(1 lot, `max_order_usd`, the largest sleeve order).
    - This is Madison Tyler's "desired risk level minus the maximum risk one new order could add" (US 2012/0284158 A1, abandoned; PAT-H10V).
  - **WAL comparison.** The guardian compares the venue's open and recently filled `bl` orders with the executor's write-ahead records (S0-01). These are the copy of exactly what was sent: the Fixnetix shadow map (US 11,599,944 B2) and the Bull clone check (US 2026/0300876 A1).
    - **One owner of the action per piece of evidence.** A `bl` order with no record is first the executor's: its start-up relink and orphan recovery (S0-01), its own leftovers (`_own_stale`) and the other copy's orders (S0-11 `_twin_of`). After every restart such orders exist until `_boot_relink` has run.
    - So the guardian acts only after the executor's `_booted` stamp (set once the first sync has read every order, C) plus a grace (default 5 minutes [?]). The stamp is published in the executor's status for the guardian to read. Before that, and for orders the executor has classified, the guardian only logs.
    - An order the executor still cannot classify after that (GIF I7b) sends the account to REDUCING with an alert, through the demands file (M7). With `twin` evidence it follows S0-11's twin rules (M3), not HALTED.
  - **Other guardian checks:** a collar re-check of resting orders against its own reference fetch, the open-order count, and the non-BTC tripwire (X7).
  - **The automatic-resume cap** is enforced together with M3.
- **Where it lives.** `guardian.py`: a new `audit()` beside S0-26's `_step_engine()` (not merged yet, A.5). It shares `policy.LIMITS` (single policy) but has its own minimal implementation and its own inputs from the venue. N independent versions do not fail independently (Knight-Leveson 1986 [E]), so independence comes from **inputs**, not from rewriting the logic.
  - Its exchange polling (balances, open orders and recent fills, at least 15 points a minute with `get_my_orders` at 5) runs inside the guardian's point share (M2 check 13), preferably on its own key (C1(k)).
- **Switches.** `enforce.headroom`, default `shadow` (the guardian logs would-act). The guardian's audit records are always written. OFF: the guardian's stall check only (S0-26/S0-27).
- **May never.**
  - Place an order or sell. The V0.06 rule "the guardian never places an order and never sells" stays.
  - Cancel protective sells.
- **Acceptance tests** (`tests/test_v011_headroom.py`).
  - **Simulated V7ns plus sleeves 2014-2026 at 85, 250 and 1,000 USD**, with injected faults:
    - two sleeves firing in the same minute;
    - partial fills;
    - delayed balance updates;
    - stale-data episodes.
    
    Pass: 0 hard-cap breaches, ΔCAGR ≥ −0.1 point, at most 4 owner escalations a simulated year (PAT-H10V).
  - **The ≤ 4 escalations a year bound is run with the default 100% cap** at 85, 250 and 1,000 USD, and again with an owner cap below 100% (for example 80%). The bull phases 2016-2017, 2020-2021 and 2023-2024 must not escalate.
  - **A manual lot under an owner cap:** an 80% cap, V7ns at the cap, and a manual lot of 2 lots on the exchange (separately, 2 lots of attested external BTC): no REDUCING. The same BTC with no books or attestation entry does raise one.
  - **Independence:** the executor's books are corrupted (×2 BTC), and the guardian still computes the true exposure from the venue.
  - **Restart:** the executor restarts with leftovers and orphans of the previous run. No REDUCING before `_booted` + grace, and none after it for orders that S0-01 relinked or `_own_stale` cancelled.
  - **Points:** the guardian's minute polling plus the executor at its share stay inside the per-key budget (M2 test 14).
- **Mutation entries.**
  1. The threshold is H instead of H − max_single_order.
  2. Stop orders are left out of exposure.
  3. The guardian reads `state.json` instead of the venue.
  4. Headroom is applied to the physical 100% cap: the default-cap escalation test must fail.
  5. The plan-explained condition (ii) is dropped: the owner-cap test must fail.
  6. The guardian acts on a `bl` order without a record before `_booted` + grace: the restart test must fail.
  7. Plan-explained exposure leaves out the manual lot: the manual-lot test must fail.
- **Evidence.** PAT-H10V, R1(a)(b); REL-R1 (three points), R12; RTS 6 Art. 16(2) "an independent risk control function" [E, draft]; OSS-R9 (stop orders lock no balance, [E] CEX.IO docs).

#### M7. Persisted guard state
- **Purpose.** A crash or a reboot never re-enables anything that a guard had stopped.
  - Hummingbot keeps its controller loss peaks and its "do not restart" list in memory.
  - Lean keeps its drawdown baseline in memory.
  - In both, a restart is an unapproved re-enable (OSS addendum [E]).
- **Rule.** Every guard's state is written durably on every change and at the end of each step, and restored before the first order:
  - the trading state and its causes;
  - the automatic-resume counters;
  - override expiries;
  - daily order counters;
  - kill episodes;
  - the flow-brake EWMAs and the conservation ledger;
  - the collar and velocity holds;
  - each sleeve's loss-budget peak and its "stopped by the loss budget, owner approval needed" flag;
  - the restart counter;
  - model-expiry clocks;
  - approval expiries.
- **One write, per account.** The guard state is a section, `guard`, of each account's own `state.json` (`state/live/` or `state/live_<name>/`: accounts live in separate folders). It goes to disk in the same durable write as the books: S0-17's fsync and generations, and S0-01's write-ahead before every real order. A crash can therefore never leave the books and the guard state from different moments, and the WAL orders and the conservation ledger always agree.
- **Restoring.**
  - **First start after the upgrade.** No `guard` section and no `guard_since` stamp (the time of the first V0.11 write) means stage 0 wrote the file. The section is initialised from what stage 0 already persists (halts, pauses, the kill episode), and the event goes into the audit log (T4). That is not an error, so the default-`on` switch stays off-equivalent.
  - **Missing or broken section later.** A `guard_since` stamp with no section, or a section that fails its schema, is handled like an older generation (next item).
  - **Older generation.** S0-17's `.1` and `.2` are 300-600 s older than the lost file, so their guard section can be less restrictive. The section is rebuilt from that generation **plus T4's audit journal from the generation's `saved_at` onward**: every state change, hold, override and approval since then is applied again. A REDUCING cause `guard_fallback` is then added, because the journal does not hold everything (the EWMAs, for example). Only the owner resumes it (M3).
  - **No generation readable.** That is S0-17's case: real money off with a manual stop (STOPPED, M3), which is stricter than REDUCING.
  - **Time while the bot was down.** Holds keep their absolute end times and expire on schedule. EWMAs decay by the elapsed time on restore, as if the process had run with no events. Owner-only blocks (money-rule causes, `guard_fallback`, the loss-budget stop) never decay or expire.
- **One writer per file.** Only the executor writes `state.json`. The guardian and the engine, which must be able to raise REDUCING (M6, X4), each append to their own demands file in the account's folder: `demands_guardian.jsonl` and `demands_engine.jsonl`.
  - A demand holds an id, a cause, a time and a TTL, and only adds a restriction; it can never lift one.
  - **How a raised cause clears.** The raiser re-appends its demand while the cause holds; the TTL is 3 × the raiser's own period by default [?].
    - A data-integrity cause (for example X4's L2 freeze, which the engine raises) clears when its refreshes stop **while the raiser's job is alive** (a fresh liveness stamp, T2). M3's `T_clear` and `N_resume` then apply.
    - If the raiser itself is stale, the demand is kept and the missed job alerts. A dead raiser never reads as a cleared cause.
    - A money-rule demand (M6's) never clears by TTL. Only the owner's consent ticket ends it.
  - The executor applies new demands at the start of every step, before any order, records the last id applied in its guard section, and journals each one (T4).
  - A demand not applied within 2 minutes is the guardian's evidence of a stalled executor (M6).
- **Where it lives.** `tradestate.load()` runs in `LiveBot.__init__`, after `_load_gens` and before S0-01's `_boot_relink`. `tradestate.py` holds the schema and the decay rules.
- **Switch.** `enforce.guard_persist`, default `on`: it can only keep a block in place. OFF: as at stage 0 (some guards already persist inside `state.json`, for example halts). While `enforce.states` is `shadow` (M3), `guard_fallback` is a `would_transition` record plus an alert, and S0-17's own path decides, as for every other automatic cause.
- **May never.**
  - Restore a state less restrictive than the one persisted, except through the decay and expiry rules above, which match a run without the crash.
  - Reset a loss peak on restart.
  - Let any process other than the executor write `state.json`, or let a demand lift a restriction.
- **Acceptance tests** (`tests/test_v011_guardstate.py`):
  - at least 1,000 kill/restart cycles at random lines, with restart delays from 1 s to 24 h, across states where each guard is armed: the restored state equals a reference run with the same elapsed time and no crash, and 0 risk-adding orders come from a guard that should have stayed off (OSS-H9V);
  - a kill between the books' write and the order's send: the books, the WAL orders and the conservation ledger agree after the restart;
  - the first start on a stage-0 `state.json`: initialised, no REDUCING, orders equal to stage 0;
  - an unreadable `state.json` with a readable `.1`: the guard state of `.1` plus the journal's later changes, and `guard_fallback` recorded;
  - two accounts: each keeps its own guard state;
  - a guardian demand is applied before the next order and survives a restart; a demand that tries to lift a block is refused;
  - an engine L2 demand whose refreshes stop while the engine's job stamp is fresh clears after its TTL and resumes under M3's cap; the same with a stale engine stays; a money-rule demand outlives its TTL;
  - a 24-hour restart: the flow EWMAs have decayed, a 30-minute hold has expired, a money-rule REDUCING is still there.
- **Mutation entries.**
  1. `load()` returns defaults on a parse error.
  2. The loss-budget peak is not saved.
  3. Override expiries are restored as "none".
  4. The guard state is written to a separate file after the books: the kill-between-writes test must fail.
  5. A fallback to an older generation skips the journal replay: the unreadable-file test must fail.
  6. A missing section on the first V0.11 start is treated as corrupt: the stage-0 start test must fail.
  7. EWMAs are restored without decay: the 24-hour restart test must fail.
  8. A demand clears at its TTL while its raiser is stale: the stale-engine test must fail.
- **Evidence.** OSS-H9V, R4; REL-R12; Nautilus "no order closes on a timeout alone" [E]. Stage 0: S0-01, S0-17 (`_load_gens`, C).

#### M8. Crash-consistent send path
- **Purpose.** A crash at any line of send, ack, fill, cancel or restart can create neither a duplicate exposure nor an orphan order. Correctness must not depend on CEX.IO's de-duplication: the venue "protects multiple placing of orders with the same clientOrderId for a reasonable period of time", and "it's the Client's responsibility to control unique indication of clientOrderIds". The window is unstated (REL addendum; EXE addendum [E]).
- **Builds on stage 0.**
  - S0-01 `wal_place`: the books are written before a real order is sent, with a boot relink and orphan recovery.
  - S0-10 `lost_hold`: no new buy while a lost buy is unresolved.
  - S0-17: fsync and state generations.
- **Rules.**
  1. **Client order ids that keep the send time and carry the intent, unique for all time** (REL-H8V, corrected).
     - **Format:** `bl` + sleeve (2) + **send time** in ms (13: the wall clock when the attempt is created, as `_new_id` does today) + intent digest (4 digits) + attempt epoch (2).
       - That is 23 characters, inside the 36 that ccxt's UUID ids use; the venue's exact limit must be checked in the docs.
       - The digits after the 13-digit slot only lengthen the tail, so `_cid_time`'s pattern `^bl[a-z]{2}(\d{13})\d{2,}$` still parses the send time.
     - **Why the 13-digit slot must stay the send time.** `_cid_time` is the primary time source (the exchange's create time is only a fallback) for orders that have **no record in this copy's books**: the other copy's orders (`_twin_of`, `_twin_fresh`), orphans (`_orphan_scan`) and leftovers (`_own_stale`). A record cannot replace it, because by definition those orders have none. A decision time in that slot can be hours before the send. Three effects follow:
       - **`_twin_of`:** a twin's re-price child sent 3 h into its chase reads as older than this copy's start + `twin_slack_s`. It is taken for this copy's stale leftover and cancelled by `_own_stale` after the stale hold.
       - **`_twin_fresh`:** it never refreshes the entry block, so the block lapses 30 minutes after the last "new" order while the other copy still buys. S0-11's double buys come back.
       - **`_orphan_scan`:** a child sent inside the window [last write − 120 s, the stop] whose chase began earlier falls outside it. Its fill is never booked, and the balance check fires on books that miss it.
     - **The intent id** (sleeve, decision time, leg) is derived deterministically. It is written into the WAL record before the send (S0-01), together with every attempt's cid and send time.
       - A restart re-derives the intent id and finds its attempts through the WAL record and the venue lookup by cid.
       - The cid itself need not be re-derivable, because correctness never rests on the venue's de-duplication (rule 2; the window-0 test).
       - The 4-digit digest is the intent id's hash mod 10^4. It only helps a human and the lookup match a venue order to an intent; the WAL record resolves collisions.
  2. **Mandatory lookup before any resend.**
     - **(a) Risk-adding orders.**
       - Any resend, and any new attempt of an intent whose previous attempt is not terminal, first queries `get_my_orders` by clientOrderId (5 points) and the archive.
       - After a no-answer, the identical request with the same id is resent only within seconds.
       - A new id (epoch + 1) only after the previous attempt is terminal or confirmed absent (EXE-R2; OSS-R10).
       - Each lookup costs 5 points and counts in the M2 budget (check 13). A buy held by a pending or lagging lookup is recorded in the gap ledger as `G_LOOKUP_WAIT`, so the delay is priced like any denial.
     - **(b) Exits never wait on an unknown predecessor.** An exit attempt that stays "not found" for more than `N_unknown_exit` seconds (PREREG; default 120 s, the S0-10 lost threshold) gets **one** forced resend with a new epoch. It is sized min(the exit's remaining quantity, P_exit with the unknown predecessor left out, the bot's free BTC (§0.1-3) from a balance read taken after the predecessor was sent).
       - S0-10's `lost_hold` holds only buys, so without this an exit could wait without bound on a CEX.IO lookup lag.
       - The venue locks BTC on limit sells, so the resend cannot sell BTC the account does not hold. If the lost attempt rests, its BTC is already locked and not free.
       - If the lost attempt in fact filled, the fresh balance read no longer holds its BTC, and the bot's free BTC leaves out the manual lot and the attested external BTC. So the resend never sells the owner's BTC.
       - The worst case is one extra exit quantity of the bot's own BTC sold if both fill. The books record whichever fills arrive (S0-10's late watch keeps looking), and the core's next decision buys back through the gate.
       - At most one forced resend per exit intent while its predecessor is unknown, so the over-sale is bounded by one exit quantity.
  3. **Start-up rebuild before any new order** (TT US 11,861,701 B2, active; PAT-H12V). Every open intent (a core target change, a chase, a sleeve action) is rebuilt from the venue's status by cid. Unresolved intents keep their sleeve on hold (S0-10).
  4. **Per-key ordering** (Coinbase US 2026/0169879 A1). A later fill or cancel event is never applied for an order whose earlier event failed to apply. It is quarantined and retried.
  5. **An explicit order-state machine** mirroring FIX OrdStatus (tag 39; FIX has 14 states and no "Unknown"). `Unknown` is a bot-only state. Any illegal transition raises an alarm. A risk-adding order unknown for more than N minutes sends that sleeve to REDUCING (PAT-R4). An unknown exit follows rule 2(b) instead.
- **Where it lives.** `livebot._new_id`, `_place`, `_sync`, `_order_lookup`, `_boot_relink`, plus a small transition table, `ORDER_FSM`, in `livebot.py`. The full event-sourced journal and outbox stay in V0.12 (`eventlog.py`), as the roadmap has it.
- **Switches.**
  - `enforce.lookup_before_resend`, default `on`. It can delay a risk-adding buy, never add one, and each delay is recorded as `G_LOOKUP_WAIT` and priced. It ships `on` rather than `shadow` because a resend without the lookup is exactly the duplicate-exposure class it closes (E14, E19), and S0-01 already relinks at boot. Rule 2(b), the single forced resend of a lost exit, is part of it.
  - `enforce.intent_ids`, default `shadow`. The intent id is computed and logged beside the current id, and collisions and parsing are tested; it moves to `on` inside the V0.11 gate if the tests pass.
  - `enforce.order_fsm`, default `shadow` (alarm only).
  - OFF: the stage-0 ids and resend logic.
- **May never.**
  - Send a second **risk-adding** order for an intent whose predecessor is non-terminal or unknown.
  - Hold an exit on an unknown predecessor beyond `N_unknown_exit`, or force more than one resend of an exit while its predecessor is unknown.
  - Close a record on a timeout alone.
  - Put anything but the send time into the 13-digit time slot of a cid.
- **Acceptance tests** (`tests/test_v011_sendpath.py`):
  - mock CEX.IO with kill points at every line: before persist; after persist and before send; after send and before ack; after ack and before the fill record; in the middle of a cancel;
  - 10,000 randomized kill schedules, restart delays from seconds to days, and the mock's de-dup window ∈ {0, 1 min, 1 h, unlimited};
  - pass: 0 duplicate risk-adding exposures, 0 orphans and 0 unknown orders older than T **for every window, including 0** (REL-H8V; PAT-H12V);
  - plus late fills after a cancel, and duplicated and reordered events;
  - **id time slot, against the stage-0 readers:**
    - another copy's re-price child sent 3 h into its chase is a twin, and it refreshes the S0-11 entry block;
    - an orphan fill of a chase that began before the scan window is booked;
    - this copy's own leftover from before its start is still handled as stale;
  - a restart re-derives each open intent id and finds all its attempts through the WAL record;
  - a lagging lookup delays a buy: one `G_LOOKUP_WAIT` record per delay with its USD price in the gap ledger, and the lookups' points in the budget;
  - an exit whose attempt stays "not found" for `N_unknown_exit`: exactly one forced resend, sized from P_exit and the bot's free BTC. Over-sale ≤ one exit quantity of the bot's own BTC, and 0 sells beyond the exchange balance. With a manual lot on the exchange and the lost attempt in fact filled, the manual lot is never sold.
- **Mutation entries.**
  1. A resend skips the lookup.
  2. The cid's 13-digit slot carries the decision time instead of the send time: the twin and orphan tests must fail.
  3. A later event is applied after an earlier one failed.
  4. Unknown is closed on a timeout.
  5. The intent id is drawn at random (not re-derivable): the restart test must fail.
  6. An exit waits on an unknown predecessor like a risk-adding order: the forced-resend test must fail.
  7. The forced resend is sized from the exchange's free BTC alone: the manual-lot case of the forced-resend test must fail.
- **Evidence.**
  - REL-H8V, R14 (R21 later); PAT-H12V, R3, R4; OSS-R8, R10; EXE-R2, R6.
  - CEX.IO docs (lookup by clientOrderId; de-dup "for a reasonable period of time") [E].
  - Mt. Gox: malleability explains "barely 386 bitcoins" of the losses; the lesson is to de-duplicate by your own id (arXiv 1403.6676 [E]).
  - A crash-safe-effects position paper, abstract only [P]: reconciling from a durable intent log needed 3.5 relaunches against 14.1 for idempotency keys alone.

#### M9. Simplex envelope that falls back to V7ns
- **Purpose.** The learning and complex parts may **propose**: the AI brain's authority, champion and one-route following, the experiment, V8's conservative scale, lessons, the allocator's sleeve caps, the lab, the harvest and the authority's raises. The **safe controller decides**: the V7ns target plus the money policy, both small and tested. Leaving the envelope falls back to V7ns; returning needs the owner. This is the architectural form of "learn safely" (REL-R2; Sha 2001; an RTA survey, arXiv 2110.03506 [E]).
- **The V7ns target**, everywhere in this document, is the target the frozen V7 code gives **after** stage 0's start wait (`wait_oc`) and on-chain hold (`oc_hold`, S0-14): `twin['v7_target']` in `live_plan_one` (C). Taken before those, the envelope would undo the hold. When `wait_oc` holds the plan, or S0-14's fallback gives no target, there is no core target and the envelope sends none.
- **Rule.** The final core target T is the **floor target** F = min(V7ns, every active reduce-only constraint) unless a proposal P meets all of these:
  1. its route has a valid, unexpired owner approval record (T4) for its current state (live-small or live), or it is on T3's renewal list and its deadline has not passed (pre-V0.11 routes the owner approved);
  2. |P − V7ns| ≤ the route's approved deviation δ (live-small default: one lot; REL-R6), and P is within the hard caps;
  3. its inputs are fresh and complete (each part's `as_of` ≤ its `max_age`; deferred F5);
  4. the running code and config hash equals the approved manifest;
  5. the route has not been demoted by a harm monitor (T5), and its loss budget is not spent;
  6. its turnover is within the route's throttle.
- **Notes on the rule.**
  - **Reduce-only constraints are kept, not re-approved.** The ones stage 0 keeps automatic are in F: S0-21's demote, frozen and `cons_on` (V8's core scale, at most 1), and S0-14's hold. Dropping one would raise exposure with no approval and no 24-hour wait (charter §4). Whether `cons_on` should exist at all is a separate question (it scales by trailing volatility, which B.9 lists as [N] for the core); M9 only refuses to undo it silently.
  - **The one exclusion is lessons on the core** (S0-20: a `*` min_edge lesson blocked V7's own buys). A lesson never lowers the core, approved or not; promoted `tighten` lessons act on sleeves only.
  - Any other proposal, up or down, needs an approved route. An unapproved AI or lab proposal is ignored.
  - A sleeve releasing its cash to the core is always allowed (S0-05 `hv_release_v2`).
  - The sleeves' combined exposure must stay ≤ the sum of their approved budgets.
  - **The fallback is F**, plus the release of a failing sleeve's cash to the core.
  - **The envelope never steps the target up by itself.** When the envelope's own action would raise T by more than 1 lot (an approved route below V7ns expires or is demoted, so T returns up to F), T rises by at most 1 lot a day (default [?]), or at once with the owner's approval and the 24-hour wait. V7ns's own moves, and a stage-0 constraint that ends by its own rule (for example S0-14's hold ending on fresh data), are not envelope steps and pass as at stage 0.
- **Where it lives.**
  - New `app/envelope.py`: `decide(v7ns_target, proposals, approvals, ctx) -> (target, accepted_routes, fallback_codes)`.
  - It is called in the engine's plan builder (`live_plan_one`) after `wait_oc`, `oc_hold`, the authority, the lessons and the allocator.
  - The plan carries `plan['envelope']` (target, accepted routes, manifest hash). The gate (M2) denies risk-adding orders whose plan lacks it: `G_ENVELOPE`.
- **Switch.** `enforce.envelope`, default `on`.
  - With every override off, which is the default config, its output equals stage 0's core target bit for bit (V7ns after the start wait and the on-chain hold, with stage 0's reduce-only constraints), so nothing changes for the default account.
  - With an override on but no approval record, it falls back to F. That moves toward V7ns or stays below it, the direction roadmap principle 4 allows without approval.
  - It needs T3's renewal list. The list is built in B1 (A.5); if it does not exist when M9 starts, M9 runs in `shadow`, and stage 0's routes decide.
  - OFF: stage 0 (S0-21's reduce-only authority).
- **May never.**
  - Produce a target above max(F, the approved route's target within its δ), where F = min(V7ns, every active reduce-only constraint).
  - Drop an active reduce-only constraint, or step the target up by more than 1 lot a day by its own action without the owner's approval.
  - Accept an approval written by any component other than the owner's UI. S0-21 found the authority supplying the consent phrase itself.
  - Change V7ns.
- **Acceptance tests** (`tests/test_v011_envelope.py`):
  - the core target bit-identical with stage 0's, overrides off, 2014-2026, through the `wait_oc` and `oc_hold` paths (stale on-chain data included);
  - an active `cons_on` or S0-14 hold with no approvals: T = F, never V7ns above it;
  - an unapproved AI route → F;
  - an approved route with δ = 1 lot is clipped;
  - an expired approval of a route above V7ns → F within one bar; of a route below V7ns → T rises by at most 1 lot a day;
  - a pre-V0.11 route on the renewal list is kept until its deadline, then T falls back;
  - stale inputs → F;
  - a harm alarm → F without approval;
  - property: target ≤ max(F, approved target) always.
- **Mutation entries.**
  1. The approval check is skipped when the route is `authority`.
  2. The δ check uses |P| instead of |P − V7ns|.
  3. Stale inputs are ignored.
  4. The fallback returns raw V7ns, ignoring reduce-only constraints: the `cons_on` and hold test must fail.
  5. The V7ns target is taken before `oc_hold`: the stale on-chain test must fail.
  6. An expired route below V7ns jumps to F at once: the step-up test must fail.
- **Evidence.** REL-R2, R1; CL-R3 (a V7ns floor), R7 (SPIBB copies the baseline where data is thin; HCPI lower bounds); roadmap §4.1-4; charter §4 (a risk-raising change waits 24 hours). Stage 0: S0-05, S0-14, S0-20, S0-21; learning audit F28.

#### M10. Post-trade and temporal monitors, including the "exits were never blocked" watchdog
- **Purpose.** Catch what no pre-trade check can see: P&L that the books cannot explain, three-way reconciliation breaks, and properties of time.
- **Rules.**
  - **(a) P&L explain, every step** (PAT-H6). Residual = Δequity − (position × Δprice + fill cash + flows + fees). A residual > max(0.25 USD, k × lot noise) on g = 2 consecutive balance reads sends the account to REDUCING. The 0.25 USD and g = 2 come from GIF; g = 2 was the only setting that changed the false-alarm rate.
    - The USD part is built on S0-09's `usd_drift` record (the running sum of exchange USD − (start + flows + fill cash − fees), with its 0.25 USD or 0.2%-of-equity warning), so the bot keeps one dollar reconciliation, not two with different rules. It waits for S0-09 (A.5).
  - **(b) Daily three-way reconciliation** of venue balances, the venue's trade history and the bot's journal (RTS 6 Art. 17(3): reconcile own logs with venue information "for early detection of any discrepancy" [E]). Its USD leg is S0-09's drift record.
  - **(c) Post-fill check:** the fill price against the limit and against the reference (PAT-R10).
  - **(d) Temporal monitors** (REL-R20):
    - every risk-adding order reaches a terminal state within T;
    - no `bl` buy is sent after HALTED (or STOPPED) until an owner resume event;
    - every core decision is executed to within one lot of its target inside its allowed window: `wait_h` + the IOC phase + the L1a/L1b cap (6 h). This is X3(b)'s per-decision SLI, with an alert on each miss. It is suspended while the owner's stop is on (STOPPED, or the orderly exit) or real money is off (mode `off` or `shadow`): the owner chose those, so the missed decisions go to the daily digest, not to a page;
    - **exits were never blocked.** It uses the same bounds as the §0.3-3 property, so the two can never disagree. With no physical reason, it pages the owner when any of these holds:
      - the books want an exit and no first attempt is sent within 2 steps;
      - no attempt is live within `N_exit` minutes + 2 steps while the exit is unfilled;
      - the exit is not complete within `T_exit` + `N_exit` of its first marketable attempt.
      
      L1 does not delay exits (M4), so an L1 episode with a pending exit is not a page. This is the F24/E23/E25 class;
    - **exit attempts above the cadence bound** (more than 1 + `T_exit`/`N_exit` per exit intent, or more than one forced resend in M8-2b) are an alert, never a denial. This replaces counting exits in the M5 throttles.
- **Where it lives.**
  - New `app/monitors.py`: small state machines over `orders_life.jsonl`, the block records and the balance reads.
  - It runs in the engine's isolated ops thread (S0-27 `ops_isolated`). The guardian runs (d)'s HALTED check independently.
  - A breach of (a) is also an invariant record for GIF I1/I2.
- **Switch.** `enforce.post_trade`, default `shadow` (alerts only). The REDUCING action of (a) is enabled after calibration.
- **May never.**
  - Sell or flatten.
  - Act on a single read.
- **Acceptance tests** (`tests/test_v011_monitors.py`):
  - injected faults: duplicate fill, missed fill, wrong side, ×10 size, an unexpected fee, an unrecorded partial fill, a balance API returning stale values;
  - 100% of faults with more than 1% equity error detected within one cycle;
  - at most 1 false REDUCING per simulated year (PAT-H6);
  - the missed and late decisions of the 22 primary faults alerted within 1 step (REL-H4V);
  - the exit watchdog and the §0.3-3 property agree on 10,000 random states, an L1 episode with a pending exit included: no page where the property passes, and a page wherever it fails.
- **Mutation entries.**
  1. The residual ignores flows, so a deposit looks like P&L.
  2. The HALTED temporal monitor never fires.
  3. The exit watchdog skips steps with a pause.
  4. The exit watchdog demands a new send every 2 steps: the L1 agreement test must fail.
- **Evidence.** PAT-H6, R10; REL-R20, H4V, R4; RTS 6 Art. 17(3) [E]; Knight ¶16 [E]; GIF: the planned invariants caught 19 of 22 primary money faults in one step; the checker costs about 0.08 ms against a 5 ms executor step. Stage 0: S0-09, S0-16, S0-27.

### A.2 Development-rule bots (pre-commit hooks and CI gates)

Common to all nine:
- **Where they run.** Each is a stdlib Python script in `tools/ci/`, run as a pre-commit hook (`.pre-commit-config.yaml`, fast checks only) and as a job in a new `.github/workflows/rules.yml` (every push and pull request). Heavy jobs run in a `nightly.yml`.
- **Mode.** `tools/ci/rules.toml` sets each bot to `report` or `block`. `report` is the "off" analogue: today's CI, where only `checkrun.py` blocks. D9 also has `clean`, for local runs only.
- **Never on the PC.** No heavy job runs on the 4 GB Windows PC.
- **Never.** A bot never edits code, never uploads repository content to any service, and never opens `state/`, `secrets/` or exports. The only thing any bot deletes is the temporary root its own test harness created (D9).
- **Self-test.** Each bot is tested in `tests/test_v011_devbots.py` against a seeded fixture: a tiny fake tree that contains its violation. The bot must fail on the fixture and pass on the clean tree.
- **Mutation entries** for the bots disable their own core check. The seeded-fixture test must then fail.

#### D1. Privacy and secret scanner
- **Rule.** Charter §6 forbids, in the public repository: account data, real amounts, order ids, folder names and personal details. Keys must never be committed.
- **Checks.**
  - **Blocking:**
    - gitleaks or detect-secrets, with a committed baseline of reviewed findings;
    - custom rules for this repository: Telegram bot tokens (digits, a colon, 35 URL-safe characters); Anthropic keys (`sk-ant-` prefix); high-entropy strings assigned to names containing key, secret, token or password; the bot's client-order-id pattern (`bl` + two letters + 15 or more digits: 15 today, 19 with M8's intent digest and epoch); literal values assigned to `account_id`; Windows user-profile paths; e-mail addresses; public IPv4 addresses;
    - any committed path under `state/`, `secrets/`, `data/`, `backups/`, `restore/`, `runtime/` or `config.json`. This adds to `.gitignore`, which a forced add can bypass.
  - **Report only:**
    - balance-like numbers next to account words in `research_notes/`, `reports/`, the code's comments and docstrings (`app/*.py`, `tests/*.py`) and the package's `.txt` files (`README.txt`, `CHANGELOG.txt`, `KNOWN_LIMITS.txt`, `CHECKLIST.txt` and the rest). A comment in `LiveBot.eq_used`, for example, records dollar amounts from a live incident (C; not repeated here);
    - country-specific tax or legal statements, flagged for review under charter §9 (DEP-R12). The flag never names or guesses the owner's jurisdiction.
- **Default.** `block` for keys, paths and ids; `report` for numbers and the jurisdiction flag.
- **Owner setting.** GitHub push protection on the repository (C6).
- **Mutation entry.** Disable the Telegram-token rule: the seeded token fixture must fail.
- **Evidence.** REL-R22, R8(7); SEC-R11; charter §6, §9; gitleaks and detect-secrets [E, project docs].

#### D2. Frozen-file manifest
- **Rule.** `frozen/` never changes: V7, `cm_btc.csv`, `rf_daily.csv`.
- **Checks.**
  - Recompute the sha256 of every line of `frozen/SHA256`. This is the logic of `engine.frozen_bad()`, which already refuses to start on a mismatch (C).
  - Fail if any file under `frozen/`, or `frozen/SHA256` itself, appears in the diff.
- **Default.** `block`.
- **Mutation entry.** Make the hash comparison always true: the tampered fixture must fail.
- **Evidence.** REL-R8(1); charter §4 ("V7 frozen, not changed"); PAT-R8.

#### D3. "Every behaviour change behind a switch" coverage
- **Rule.** Roadmap §4.1-2 asks that every change sit behind a switch, with the old behaviour one click away for a version. Hodgson: toggles have owners and expiry, retired names are never reused, and dead code is deleted, not flagged off.
- **Checks.**
  - **(a) Registry.** An AST scan of `app/*.py` lists every key read through `self.safe(`, the engine's safety reader, `cfg.get('guardian'...)` and `enforce.*`. Every key must be declared in `policy.SWITCHES` (M1).
  - **(b) Tests both ways.** Every switch introduced in the current version must have at least one test that runs it OFF and ON, through a helper `with_switch(name, value)`, plus the off-equivalence test (§0.3-1).
  - **(c) Money-path diffs.** A change to a money-path function body must either add or modify a switch, or carry the label `no-behaviour-change`. Money-path files: `livebot.py`, the engine's plan builders, `pretrade.py`, `tradestate.py`, `envelope.py`, `cexapi.py`, `guardian.py`, `margin.py`.
    - In V0.11 the label must be backed by a recorded replay that shows identical orders.
    - From V0.12 it must be backed by the intent-diff canary (D8).
  - **(d) Hygiene.** Expired switches fail CI. Retired names are kept as tombstones and cannot be reused.
- **Default.** `report` in V0.11, because 17 undeclared switches (deferred E45) must be registered first. `block` from V0.12.
- **Mutation entry.** Make the scanner skip the engine's safety reader: an undeclared engine switch in the fixture must fail.
- **Evidence.** REL-R8(2); Knight order ¶13-15 [E]; Hodgson 2017 [K]; roadmap §4.1-2.

#### D4. Gate and fault-registry completeness ("gap registry")
- **Rule.** Every block is countable and priced. Every closed fault keeps its regression test.
- **Checks.**
  - **(a) Gate codes.** Every gate, skip or pause code the code can emit (`_block(code`, `_event(..., code=`, the gate's `G_*` codes) is registered in `gapaudit.GATES` with its layer and text. The gap ledger cannot price an unregistered code.
  - **(b) Fault catalogue.** The audits' catalogue (E01-E47, engine F1-F48, learning F*, S0-01..S0-27) maps every closed item to an existing, passing regression test id.
  - **(c) Research registry.** `registry.check` already fails on verdict mismatches (C). It is extended to missing entries: every rule, sleeve and family referenced in code has a registry and inventory entry (REL-R5; T1).
  - **(d) Docs.** Every declared switch has a `_doc` text in `config.example.json`.
- **Default.** `block` for (a) and (d); `report` for (b) and (c) in V0.11.
- **Mutation entry.** Drop the scan of `_event(..., code=`: an unregistered code in the fixture must fail.
- **Evidence.** REL-R5, R19; OSS-R23 (every rule has an id and a counter); GIF (the invariant registry, deferred F44).

#### D5. Mutation-testing gate
- **Rule.** The tests are tested. A break that no test notices is a hole.
- **Checks.**
  - **(a) The hand list.** `tests/mutate.py` must stay at 100% caught on every release. It is 132 of 132 today, in about 4,737 s, so it runs in CI only. The new entries listed under each mechanism are added.
  - **(b) Diff-scoped automatic mutants** on the changed money-path lines: mutmut, or a 150-line AST mutator (comparison flips, boundary ±1, return swaps, exception swallowing). They run nightly and on any pull request that touches the money path.
    - A surviving non-equivalent mutant blocks the merge unless it is marked equivalent with a reason.
    - The mutation score is a ratchet: it may never go down.
- **Default.** (a) `block` at release; (b) `report` until REL-H10 decides. H10's rule: at least one surviving mutant that maps to an untested money behaviour means adopt the ratchet.
- **Mutation entry.** Make `mutate.py` report "caught" on a zero return code. The fixture with a deliberately missed mutant must fail.
- **Evidence.** REL-H10, R8(6); Just et al. FSE 2014: mutant detection correlates with real-fault detection, independent of coverage [E]; Google runs diff-based mutation testing in code review [E].

#### D6. Test-suite gate
- **Rule.** No release with a failing, timed-out or shrinking suite. Each release loads the previous release's state.
- **Checks.**
  - `app/checkrun.py` on every push. It exists and is the only blocking check today, with mock servers on 127.0.0.1, no keys, and timeouts that fail.
  - It becomes a **required** status check on the default branch (an owner setting).
  - A test-count ratchet: `_total` ≥ the previous release's.
  - **Upgrade tests:** state fixtures saved from the previous release (anonymised, synthetic) are loaded by the new release. Zhang et al. (SOSP 2021) found over 800 cross-version data-format incompatibilities with a static checker [E, abstract].
  - No test opens the network beyond 127.0.0.1.
  - No test or mutation run leaves a temporary directory behind (D9).
- **Default.** `block`.
- **Mutation entry.** Count a timeout as a pass: the timeout fixture must fail.
- **Evidence.** REL-R8(9); FINRA RN 15-09 testing before and after deployment [K]; RTS 6 Art. 7, testing separated from production [E, draft].

#### D7. Static architecture rules: import contracts, the error-handling ratchet, hash-locked dependencies
- **Rules and checks.**
  - **(a) Import contracts** (REL-R8(4)), by a 40-line AST script; import-linter is an optional dev-side alternative.
    - Only `livebot.py`'s send path, `margin.py` and the guardian may import `cexapi`.
    - Orders reach the venue only along M2's named chain: callers go through `LiveBot._send`, `_send` calls a venue's `place`, only `RealVenue.place` calls `api.new_order`, and only `CexAPI.new_order` calls itself (its stop-type retry). Any other call of `new_order` or of a venue's `place` fails (M2's one sender; M2 test 10).
    - Research, lab, AI, UI and news modules may not import `cexapi`, call `_place`, or import the approvals writer (T4). Examples: `aisuper`, `aibrain`, `lab*`, `news`, `arena*`, `factory`, `scen*`.
    - This makes "no LLM in the money path" a checked property (MLF-R4; SEC-R9).
  - **(b) Error-handling ratchet** (REL-R9, H9).
    - `livebot.py` had 127 broad `except Exception` handlers when Part A was written, 61 of them on single lines that swallow or return (C). The design review counted 138 and 65, and a plain grep at this revision finds 141: stage 0 is still adding code. So the ratchet's baseline is counted by the script at the start of each batch (A.5), never copied from this text.
    - No new swallow-or-return handler may appear in money-path modules. A broad handler must log a cause code and either re-raise, return a typed failure, or demote.
    - Existing sites are burned down by risk. Yuan et al. (OSDI 2014) found the majority of catastrophic failures easily preventable by testing error-handling code, and "over 30%" findable by their static checker [E, abstract].
  - **(c) Hash-locked dependencies** (SEC-R7, S7/S8).
    - `requirements.lock` lists all 29 packages with sha256 hashes. Today only the 6 top-level packages are pinned, so 23 float.
    - Installs use `--require-hashes --only-binary :all: --no-deps`, and the Python embed zip and the pip bootstrap are pinned too.
    - CI fails on an unhashed or mismatched line.
    - A weekly advisory check queries PyPI's JSON `vulnerabilities` field (SEC-R8).
- **Default.** `block` on new violations (a ratchet); `report` for existing sites.
- **Mutation entries.**
  1. Allow `aisuper` to import `cexapi`: the fixture must fail.
  2. Accept `except Exception: pass` in `pretrade.py`: the fixture must fail.
- **Evidence.** REL-R8, R9, H9; SEC-R7, R8; MLF-R4.

#### D8. Intent-diff release canary (V0.12; listed here because D3 depends on it)
- The new version runs beside the previous one on the same recorded inputs: mock scenarios, `ReplayVenue` days and anonymised real-state snapshots.
- Any unexplained difference in order intents blocks the release.
- **Pass (REL-H12):** at least 3 of the 4 known V0.08/V0.09 regressions caught, and at most 2 unexplained differences to review per clean release.
- **Evidence.** REL-H12; Kayenta automated canary analysis [E]; Knight deployment lesson [E].

#### D9. Temporary-directory leak check for test and mutation runs
- **Why.** On 2026-12-16 the test runs had left 27,323 `/tmp/tmp*` directories, about 46 GB, and filled the development disk to 97% (the coordinator's measurement). The cause is in the tests (C):
  - 90 of the 117 test files call `tempfile.mkdtemp()`, 249 calls in all. No test uses `tempfile.TemporaryDirectory`, and the tests hold only 50 `rmtree` calls.
  - `tests/mutate.py` copies `app/`, `tests/` and `frozen/` into a fresh `mkdtemp()` for each of the 132 mutants and runs the suite there. It removes the copy afterwards, but not the temporary directories that suite created, and nothing at all when a run is killed.
  - `tests/run_all.py` runs each file in a subprocess and never looks at what it left.
- **Harness fix (tests only; no money path).**
  - `run_all.py` and `mutate.py` create one per-run temporary root, `<system temp>/btcbot-tests-<pid>-<start time>/`, and pass it to every child process through `TMPDIR` (and `TEMP` and `TMP`, for Windows). Python's `tempfile` reads `TMPDIR` first on every platform, so every `mkdtemp()` in a test lands inside the root without editing the 90 files.
  - The root is removed at exit in a `try/finally`, with an `atexit` hook as a second line. Each mutant gets a sub-root that is removed with its copy, also when its run times out.
  - At start, a root left by an earlier run whose process no longer exists is removed. Nothing outside the roots this harness created is ever deleted.
  - New tests use `tempfile.TemporaryDirectory()` or one shared `tmp_home()` helper that removes itself. Old tests move to it as they are touched.
  - **A disk floor.** A test or mutation run refuses to start below 10% free disk or 5 GB, and stops, removing its root, if the disk falls below that mid-run (defaults [?]).
- **The bot, `tools/ci/tmpleak.py`.**
  - It lists the system temporary directory before and after a run, outside the per-run root, and samples the root's size during the run.
  - **CI** (`rules.yml` and `nightly.yml`, mode `block`): the job fails if the run left any new entry outside the root, or if the root passed its size cap (default 2 GB [?]). The runner is discarded, so nothing is cleaned there.
  - **Local** (the owner's PC and any development machine, mode `clean`): the per-run root is removed, and new entries outside it are **reported, never deleted**, because another process may own them. The report names the test files, found by re-running the suspects alone.
- **Default.** `block` in CI from B1; `clean` locally.
- **Mutation entry.** The bot ignores entries outside the per-run root: the seeded fixture (a test that creates a directory directly in the system temporary directory, bypassing `TMPDIR`, and never removes it) must fail.
- **Evidence.** The coordinator's disk measurement (2026-12-16); `tests/run_all.py`, `tests/mutate.py` and the `mkdtemp` counts (C); the Python `tempfile` documentation (`TMPDIR`, `TEMP`, `TMP`) [E, project docs].

### A.3 Trading rules as scheduled bots

#### T1. Rule inventory and per-rule controllers (isolation)
- **Purpose.** Each trading rule is a separately owned "algorithm", with its own money, state, kill switch, throttle and loss budget. One rule's failure demotes only that rule. Rules: core, harvest, bid, swing, each lab family, experiment, manual, margin paper.
- **Rules.**
  - **Inventory entry** per rule: owner, purpose, state (paper / shadow / live-small / live / retired), limits, approval ticket and date, last self-assessment, kill switch, flags, expiry.
    - For the core at the floor F (M9) the approval is the owner's live-mode consent. It needs no other record, has no expiry and is never on T3's renewal list.
  - **Controller** per sleeve:
    - a sub-ledger: budget, reserved cash and BTC, open orders by client-id prefix;
    - its own state (ACTIVE / REDUCING / HALTED / SHADOW) and its own throttle;
    - a peak-P&L **loss budget in USD**, persisted (M7), with **no automatic restart** after a loss-budget stop (OSS-R4).
  - **Exception isolation.** A sleeve whose step raises R times in T (default 3 in 10 minutes) goes to REDUCING. The account and the core carry on.
  - **"Stop sleeve"** cancels its resting orders, then hands its inventory to the core target as a recorded transfer, never a market dump. It is verified by a venue query showing no resting order with that prefix: Hummingbot's shutdown does not check its cancels (OSS-R13).
  - **CEX.IO sub-accounts** only from about 1,000 USD. They number 5 including the main account, and the docs show no binding of a key to a sub-account, so a sub-account does not contain a Trade key (SEC Q2). Below that, isolation is by prefix and ledger.
  - **Cost speed limit.** A sleeve whose measured cost exceeds 0.13 SR a year goes to shadow automatically (BKS-R9).
- **Where it lives.**
  - New `app/promote.py` holds the inventory, shared with T3.
  - Controller state lives in `tradestate.py`.
  - The isolation wrapper replaces the per-sleeve `try/except` in `LiveBot.step`, which today logs and continues.
  - Deferred F43, "per-sleeve can_trade", is this item.
- **Switch.** `enforce.sleeve_ctl`, default `shadow`. Loss budgets default to "none" until the owner sets them (C10), so the budget part changes nothing until then. OFF: stage 0.
- **May never.**
  - Restart a sleeve that the loss budget stopped.
  - Sell a sleeve's inventory at market on stop.
  - Let a sleeve fault block the core.
- **Acceptance tests** (`tests/test_v011_sleeves.py`):
  - a harvest step that raises on every step: only the harvest goes to REDUCING, and the core keeps tracking V7ns within one lot;
  - a spent loss budget: the sleeve is stopped, stays stopped after a restart, and needs a consent ticket;
  - "stop sleeve" leaves 0 resting orders with the prefix (venue query) and records a transfer to the core.
- **Mutation entries.**
  1. A harvest exception propagates to the whole step.
  2. The loss-stop flag is not persisted.
  3. Stop-sleeve sells at market.
- **Evidence.** REL-R5, Q5 (an FCA 2018 inventory with an owner per algorithm [K]); OSS-R4, R12, R13; BKS-R9; SIZ-R6; deferred F43.

#### T2. One scheduler
- **Purpose.** Every recurring job runs from one table with a deadline, a maximum runtime, a liveness stamp and a dead-man check. A missed job is an SLO event, not silence.
- **The job table:** 5-minute bars, the daily core decision, the hourly reconcile, the venue monitor (X4), the collectors (X5), the nightly backup, the weekly drills (X8), the monthly self-assessment (Part B), the 28-day shadow evaluations, and the retention probes.
- **Rule.** Jobs run isolated, through S0-27's `ops_call`: a hung job is skipped, never waited on. Each job has a restart budget. Research jobs never run inside the money step.
- **Where it lives.**
  - New `scheduler` section in the engine (or `app/scheduler.py`, about 150 lines).
  - `liveness.py` already reads job stamps (C).
  - It replaces the engine's raw threads (deferred F16) over V0.11-V0.13.
- **Switch.** `enforce.scheduler`, default `shadow`: it observes the deadlines of the existing threads. It goes `on` per job as jobs migrate. OFF: the current threads.
- **May never.**
  - Postpone the money step for any other job.
  - Restart a job past its budget without escalating.
- **Acceptance tests** (`tests/test_v011_scheduler.py`):
  - a job that hangs for 600 s: the others stay on time;
  - a missed daily decision alerts within one step;
  - a restart budget overflow escalates.
- **Mutation entry.** The scheduler waits for a running job before starting the money step.
- **Evidence.** REL Q5 (schedulers with liveness and a dead-man); CL-R9; stage 0 S0-27; deferred F8, F16.

#### T3. The promotion pipeline: paper → shadow → live, only with the owner's approval record
- **Purpose.** Controlled deployment under preset limits that expire. Promotion is never automatic; demotion is automatic.
- **States and gates.**
  1. **idea → PREREG:** the hash of the pre-registration block is committed before any run (X2).
  2. **Paper:** history, as a filter only.
  3. **Shadow forward:** intents are logged, never sent, and evaluated on the vault's fixed dates.
  4. **Intent-diff canary** for code changes (D8).
  5. **Owner approval record (T4) + the 24-hour wait.**
  6. **Live-small**, under RTS 6 Art. 8-style limits: 1 lot, N orders a day, M% of equity, 30 days. It **expires back to shadow** unless the owner renews it (REL-R6).
  7. **Ramp** 25 / 50 / 100% of the deviation, each step with its own approval.
  8. **Retire:** the code path and the flag are removed.
- **Machine gates before the owner sees a request.**
  - The pre-registered forward test passes: group-sequential with Lan-DeMets spending on the 28-day dates for promotion, and an anytime-valid e-process for harm (MET-R1).
  - A calendar floor: at least 6 months and at least one top-decile volatility episode (MET-R15).
  - Paper-versus-live fill parity (OSS-H8).
  - Capital: at least 4 lots per sleeve and at least twice Carver's minimum capital (SIZ-R6; BKS-R11).
  - After-tax value and disposal count shown (TAX-R5).
- **Automatic demotion** to shadow or REDUCING on an integrity breach, a harm alarm (T5), a spent loss budget or SLO budget burn.
- **Where it lives.** `app/promote.py`: the state machine and the inventory. It replaces the loop's ladder for real money (`loop.py`), and the authority's raise paths become proposals (S0-21).
- **Switch.** `enforce.promotion`, default `on` for two rules: "no real-money state without an approval record" and "automatic demotion".
  - **The core at the floor F is not a promotable route.** Its real-money state rests on the owner's live-mode consent. It needs no T3 record beyond that, never appears on the renewal list, and is never demoted for lack of a record. Only sleeves and approved deviations from V7ns need records (M2 check 15).
  - Live-small expiry applies to approvals made after V0.11.
  - Existing real-money routes are listed for the owner to renew within 30 days. Example: the harvest in real money.
    - **The renewal list** is built at the first V0.11 start, in B1 with T4 (A.5), from the governance and consent logs. It lists only sleeve and deviation routes the owner turned on in the UI. The `live_on` consent that switches the core to real money is not a route entry. A route the authority turned on by supplying the consent phrase itself (S0-21's finding) is not listed.
    - Until that deadline the listed routes count as approved for risk-adding orders (M2 check 15) and in the envelope (M9 rule 1). After it, they are demoted to shadow.
    - Their exits, take-profits included, never need a record.
  - OFF: stage 0 (loop ladder and governance requests).
- **May never.**
  - Promote anything to real money without a ticket.
  - Renew a live-small by itself.
  - Need approval to demote.
- **Acceptance tests** (`tests/test_v011_promotion.py`):
  - an exhaustive search over transitions finds no path from shadow to live without a ticket;
  - an expired live-small → shadow at the expiry bar;
  - a harm demotion happens without approval;
  - a renewal needs a fresh ticket;
  - 30 days after the first V0.11 start with no renewal, the core at F still trades in real money, and only the unrenewed sleeves are demoted.
- **Mutation entries.**
  1. The approval check is bypassed for `ramp`.
  2. Expiry is not applied.
  3. Demotion waits for approval.
- **Evidence.** REL-R6, R7, Q5; OSS-R20 (no OSS bot has this: an original design); RTS 6 Art. 8 (limits on instruments, price, value and number of orders, positions, venues) and Art. 5(2) sign-off [E, draft]; Kayenta [E]; MET-R1, R15; CL-R7; SIZ-R6.

#### T4. Approval records and the audit log
- **Purpose.** Know who changed which rule, why, and under which approval. Make the forward record impossible to back-date.
- **Rules.**
  - **Approvals come only from the owner's UI**, as consent tickets (`consent.py`: one-time, with a preview and a delay; C), or from the phone with a page ticket. Each is stored append-only in `state/approvals.jsonl`:
    - kind, route, limits, the preview's hash;
    - the code/config manifest hash;
    - created and expires;
    - `by='user'`. No component may write `by='ai'` or `by='authority'`.
  - **A hash-chained journal** in `state/audit.jsonl` of decisions, intents, fills, overrides, state changes, rule changes and approvals: each line carries the previous line's hash.
    - Lines for state changes, holds, overrides and approvals are fsync'd before the change takes effect, because M7 replays them after a fallback.
    - The daily head hash goes into a public-safe file with no account data.
    - Optionally the head and each PREREG are anchored with OpenTimestamps (REL-R15).
  - **Change guard** (PAT-R8; Knight). The running manifest must equal the approved one. On a mismatch the account goes HALTED first, and only then is the change rolled back; the rollback is itself a change that needs the manifest check. When Knight uninstalled the new code from the seven good servers, "this action worsened the problem" (¶27 [E]).
    - **The manifest** is the sha256 of the code (`app/*.py`), of `frozen/`, and of a listed **policy-relevant config subset**: every key declared in `policy.SWITCHES` and `policy.LIMITS` (M1), the `enforce` section and the risk caps. Keys that automatic components may write within declared bounds (for example `exec_auto`'s chase timing) are outside it, and their bounds are inside it.
    - **Every approved change path writes the new approval in the same atomic step.** An owner-UI config write (`set_risk`, `set_safety`, `risk_dial` and the like) creates the approval record, with the new manifest hash, together with the change. A change that raises risk waits the 24 hours first, as now.
    - **Upgrades and restores** (`UPGRADE.cmd`, the `auto_continue` moves, a backup restore) show the manifest diff and ask for one approval. What happens until it is given follows `enforce.manifest_guard`:
      - `shadow` (the default): nothing is held. A `would_wait` record is written and the page shows the pending approval. Stage 0's `auto_continue` keeps real money live (`upgrade.py`, `live_kept=True`, C), and this keeps it live too.
      - `on`: the account is REDUCING with cause `manifest_pending` (M3). Risk-adding orders are denied `G_MANIFEST` (M2 check 2); exits, protective orders and cancels continue. The page shows "waiting for approval", not HALTED. Only the approval ends it.
      - Real money is never turned off by this guard. A restore keeps S0-17's own rule, which is stage 0, not this guard: books older than the restore start with real money off (`_load_gens`, C). That rule applies to restores only.
    - **Bootstrap.** The first V0.11 start finds no approved manifest. A stage-0 config has no `enforce` section, so the guard is at its default, `shadow`. That start records the running manifest as the approved baseline, with origin `bootstrap` and its audit line, and trades exactly as stage 0. Each later upgrade with the guard `on` approves its new manifest through the upgrade's own approval above.
    - Without these paths every page setting and every upgrade would trip `G_MANIFEST` or HALTED, and an owner who must click through every alarm learns to ignore them.
- **Where it lives.** New `app/auditlog.py` (journal, approvals, manifest) and a `consent.py` extension. D7 forbids AI and research modules from importing the approvals writer.
- **Switches.** `enforce.audit`, default `on` (records only). `enforce.manifest_guard`, default `shadow`. OFF: the consent log only (exists).
- **May never.**
  - Let any component other than the owner's UI create an approval.
  - Rewrite history.
- **Acceptance tests** (`tests/test_v011_audit.py`):
  - editing a past line makes verification fail;
  - an approval written with `by` ≠ `user` is refused;
  - a manifest mismatch logs HALTED in shadow;
  - a page setting change writes its approval atomically and never trips `G_MANIFEST`;
  - an upgrade and a restore each ask for one approval with the manifest diff. With the guard `on`, risk-adding orders are denied `G_MANIFEST` until it is given, while exits and protective orders continue and real money stays as it was (a restore adds only S0-17's own rule);
  - **a V0.11 upgrade from a stage-0 folder** (`auto_continue`, real money live) with the guard in `shadow` trades exactly as stage 0: no wait, real money stays live, and the bootstrap baseline and one `would_wait` record are written;
  - a change to a listed key by any other path trips the guard;
  - the renewal list holds the owner's pre-V0.11 routes and none the authority approved for itself.
- **Mutation entries.**
  1. The chain check compares only the last line.
  2. The writer accepts `by='authority'`.
  3. A page config write skips the approval record: the page-change test must fail.
  4. An upgrade's pending approval turns real money off: the stage-0 upgrade test must fail.
- **Evidence.** REL-R15, Q3 (Schneier-Kelsey 1999; Crosby-Wallach 2009 [E, abstracts]), R1; PAT-R8; RTS 6 Art. 5(7) [E, draft]; OpenTimestamps [E]; stage 0 S0-21.

#### T5. Harm monitors with automatic rollback to V7ns
- **Purpose.** Every live deviation from V7ns stops by itself when it is doing harm. Deviations: a sleeve, a ramped family, an execution tactic. Rolling back lowers risk, so it needs no approval.
- **Rules.**
  - A one-sided harm CUSUM or e-detector per deviation, on its excess against V7ns (CL-H1).
  - Thresholds come from a stationary block bootstrap of the bot's own demeaned series, never library defaults (CL-R6).
  - An alarm rolls back to V7ns, demoting through T3.
  - A monitor's silence is never evidence for promotion.
  - All monitors share **one false-alarm budget** (CL-R5): expected false alarms ≈ Σ 1/ARL0. Owner pages: ARL0 ≥ 1 year per stream and at most 6 pages a year in total.
- **Where it lives.** `app/monitors.py`, shared with M10.
- **Switch.** `enforce.harm`, default `shadow`. OFF: none.
- **May never.**
  - Roll toward more risk.
  - Count silence as evidence.
- **Acceptance tests:**
  - a planted harm is detected within the design delay;
  - the clean false-alarm rate is ≤ 1/ARL0 on block-bootstrapped clean series.
- **Mutation entry.** The CUSUM resets on every alarm without rolling back.
- **Evidence.** CL-H1, R4, R5, R6; MET-R1; Philips-Yashchin-Stein 2003 [K].

### A.4 And more: data, research hygiene, ops, venue, forward data, privacy, security

#### X1. Data-quality and point-in-time monitor
- **Checks at ingestion:**
  - schema, ranges, monotone timestamps, gaps and stale repeats;
  - a spike filter against Binance klines and CEX.IO quotes (cross-source agreement);
  - `pit.py` revision counting (exists), extended to first-seen values (ONC-R5).
- **Rules.**
  - Bad bars are quarantined, and the decision that would have used them is flagged.
  - A stale alarm on the Coin Metrics feed, with the core's existing Mayer fallback. The community mirror ended 2026-05-24 (ONC-R4; FWD Q2).
  - **A data-timing guard** (FLO-R2; SEN-R2): every feature declares when it becomes available. The engine and the backtester refuse to use it earlier. Examples: ETF flows for day t from day t+1 08:00 UTC; FRED daily from the next US business day.
- **Placement.** Whether a bad bar gates the *daily* decision or only execution prices is decided by REL-H3's pre-set rule: if any single-bar corruption changes the V7ns target on more than 1% of days, gate the daily decision.
- **Where it lives.** New `app/monitors.py` (dq part) and the engine's `dq_record`, which S0-13 makes fail-closed (not merged yet, A.5). The result reaches the gate as a plan part.
- **Switch.** `enforce.dq`, default `shadow`.
- **May never.**
  - Alter stored history.
  - Block exits.
- **Acceptance tests** (REL-H3 corruptions: ±10% spike, a 2-hour stale repeat, a missing day, an on-chain value ×10 or 4 days stale):
  - at least 99% detected;
  - at most 12 false alarms a year on clean 2014-2025 data.
- **Mutation entry.** The stale-repeat check compares only the close.
- **Evidence.** REL-H3, R17; FWD-R1, R9; FLO-R2; SEN-R2; ONC-R4, R5; VOL-R3 (RV from 5-minute returns).

#### X2. Research-hygiene enforcer
- **Rules.**
  - **PREREG first.** Research runners (`harness.py`, `ruletest.py`, scripts in `research_V0.11/`) refuse to run without a PREREG id whose block hash appears in `research_V0.11/PREREG.md`. CI (`tools/ci/prereg_order.py`) checks that the PREREG commit precedes the first commit of any result file.
  - **Automatic trial counting.** Every run auto-registers in `trials.py` with the hash of config + data window + code, including LLM-run and exploratory re-runs (MET-R7).
  - **The old vault.** Vault access goes only through `trials.can_open`. The old vault returns "exploratory only", and its numbers can never be labelled confirmatory (MET-R2). The current code lets the old vault open and counts it (C).
  - **Write-once results.**
  - **Statistics computed by the tool:** DSR and Holm or StepM with the trials' measured skew, kurtosis and cross-trial variance (MET-R14).
  - **Power.** An underpowered confirmatory "pass" is refused (MET-R5).
  - **Graveyard check.** New proposals are matched against the closed-ideas registry (MIC-R6; VOL-R1 closes total-vol core scaling; ONC-R1; TRK-R7; MLF-R10).
  - **Linter** (ONC-R2): full-sample normalization, thresholds not in the PREREG, and on-chain features lagged less than one day.
- **Where it lives.** `trials.py`, `harness.py` and `tools/ci/prereg_order.py`.
- **When.** The PREREG-hash check and automatic trial counting land in B1, before B3's calibration runs (PAT-H9V, H10V, H11V, REL-H15V), so no calibration can run before its PREREG commit. The rest of X2 lands in B6 (A.5).
- **Switch.** `enforce.hygiene`, default `on`. It touches research only, never money.
- **May never.** Run a counted study before its PREREG commit.
- **Acceptance tests:**
  - a run without a PREREG id is refused;
  - an old-vault opening is labelled exploratory;
  - a `.rank(pct=True)` over a whole series is flagged.
- **Mutation entry.** `can_open` returns confirmatory for `vault_2025`.
- **Evidence.** REL-R18; MET-R2, R5, R7, R14; OSS-R16; BKS-R5; charter §6. The PREREG must exist before the V0.11 calibration runs (TAX-R7 already wrote one block outside the repository).

#### X3. Ops bots: heartbeat and dead-man, SLOs suited to low event rates, the alert budget, backups and restore drills
- **(a) Heartbeat and external dead-man.**
  - The bot pings `ops.heartbeat_url` (https, off when empty; exists) only when the decision is fresh **and** the executor's `step_ok` is fresh (S0-16, S0-26, S0-27). A healthy pulse thread then cannot mask a hung executor.
  - The watcher uses Period + Grace (healthchecks) [E].
  - The ping URL is a credential, because whoever holds it can keep a dead bot looking alive (SEC Q5). It moves to `secrets/` (X7).
- **(b) SLOs, by event rate** (REL-H4V corrects REL-H4 with the SRE Workbook's own caveat [E]: at 10 events an hour one failure is a 1,000× burn).
  - **Tracking is measured per decision, not per minute.** Minutes off target come in correlated runs after every target change: a normal maker-first chase (15-minute re-prices for up to `chase_max_hours`) and every L1a/L1b wait are "off target" by design. A minute SLO of 99.5% with burn 14.4 over 1 h / 5 min would page on each of them.
    - **The SLI:** each core decision is executed to within one lot of its target inside its allowed window, `wait_h` + the IOC phase + the L1a/L1b cap (6 h). Each miss is an event and alerts at once (the low-event rule below). This is M10(d)'s decision monitor.
    - **Suspended by the owner's own choices.** While the owner's stop is on (STOPPED, or the orderly exit) or real money is off (mode `off` or `shadow`), the SLI is suspended and its misses go to the daily digest. Otherwise a deliberate stop would page every day against the budget of 6 pages a year.
    - Minute tracking stays a digest metric, with the allowed execution windows excluded.
  - **Freshness, the same way.** A stale input to the daily decision is a per-event alert. Stale 5-minute bars go to the digest. A fixed 99.9% target on 5-minute bars would page on one stale bar in an hour.
  - **Burn-rate alerts** remain only for high-event series, for example plan application on the 288 bars a day once S0-16's `plan_applied` exists: a page at 1 h / 5 min with burn 14.4 and at 6 h / 30 min with burn 6, and a ticket at 3 d / 6 h with burn 1. **No page unless the short window holds at least 3 bad events** [?], so a single late bar never pages.
  - **Targets come from measured data** and are fixed in PREREG: `orders_life.jsonl` for the execution windows, the Bitstamp gap history for freshness, S0-16's record for plan application.
  - **Low-event SLOs** alert on **every** event. Integrity breaches act as invariants: block first, then alert.
    - Each core decision is executed within its window (above).
    - Zero unexplained orders.
  - **Error-budget policy** (SRE Workbook [E]):
    - while a high-event money SLO has been over budget for the trailing four weeks, risk-raising changes, new rules and ramps are frozen and only fixes ship;
    - an integrity breach freezes them at once;
    - a single incident that uses more than 20% of the four-week budget needs a postmortem with an action item.
- **(c) The alert budget and a priority outbox.**
  - At most 6 pages a year by design (CL-R5).
    - **What pages:** a missed core decision (not while the owner's stop is on or real money is off: (b)), an integrity event, an exit-watchdog breach (M10(d)), an exit physically blocked, L2/L3, S3, a failed restore or kill drill.
    - **Everything else goes to the daily digest:** minute tracking, bar freshness, burn-rate tickets, would-deny counts, L1 episodes, automatic resumes.
  - Any page that fires twice without action is fixed or removed. Knight's 97 e-mails were unread (REL-R11).
  - Realized and designed alarm rates are compared weekly.
  - A priority outbox with retry replaces the single bounded Telegram queue (deferred F27). State changes and money-path alerts go first. A minimal version of it (priority and retry for state changes and the phone commands) lands in B2 with M3; this item completes it.
- **(d) Backups.**
  - 3-2-1: nightly local, plus a weekly off-machine copy of `state/`, `data/collect`, `pit/`, `raw/` and the recorder's aggregates. These are the only irreplaceable data, because vendor history rolls off (FWD-R10).
  - A **monthly restore drill:** a copy started from the backup in shadow must reconcile with zero differences. A failed drill blocks the next release (REL-R16).
- **(e) Windows supervision.**
  - The engine and the guardian run under OS supervision with restart on failure (Task Scheduler or NSSM).
  - Sleep is disabled while live (`ops.py` exists).
  - The restart budget escalates to REDUCING (REL-R12; OSS-R14).
- **Where it lives.** New `app/monitors.py` (SLO part) and `app/outbox.py` (or the engine's notifier), with `ops.py`, `health.py` and `liveness.py`.
- **Switches.** `enforce.slo`, default `on` (alerts only). `enforce.slo_freeze`, default `shadow`. The restore drill runs from the scheduler.
- **May never.**
  - Page for a cause instead of a symptom.
  - Exceed the page budget silently.
- **Acceptance tests** (REL-H4V):
  - **digest items:** ≤ 0.3 false alerts a week pooled, with a median delay ≤ the g = 2 benchmark + 1 step. **Pages:** false pages on the replay ≤ 2 a year [?], inside the 6-a-year budget. Applied to pages, 0.3 a week (about 16 a year) would have broken that budget. Rate bounds are taken from the replay, which has the events; the forward window only checks that the live path agrees;
  - a normal 4-hour chase, an L1a wait and a single late bar produce no page;
  - a 30-day owner's stop and 30 days with real money off produce no decision page, and their misses appear in the digest;
  - 100% of missed and late decisions and integrity events alerted within 1 step;
  - the restore drill passes on a synthetic state.
- **Mutation entries.**
  1. The heartbeat pings without checking `step_ok`.
  2. A daily-decision miss goes through the burn-rate path and stays silent.
  3. A single late bar pages through the burn-rate path: the no-page test must fail.
- **Evidence.** REL-H4V, R10, R11, R12, R16; CL-R5; FWD-R10; SEC Q5; stage 0 S0-16, S0-26, S0-27; deferred F27.

#### X4. Venue-health and counterparty ladder, with the fee watchdog
- **Thresholds** are fixed now from VEN Q5 and reproduced in GV Q3. All gaps are against a composite of Bitstamp and USD-adjusted Binance, the same sign on both.
  - **L1 (execution guard):** L1a, L1b and L1c as in M4, about 5-7 a year in total. Actions per level (VEN Q5): L1a and L1b are a data-integrity REDUCING of scope `quote` that holds new risk-adding sends; L1c only keeps marketable orders inside the collar and logs a venue-quality incident. No level delays an exit.
  - **L2 (venue stress):**
    - L2a: daily median gap beyond ±20 bp, or |gap| > 50 bp for ≥ 6 h. 0 in 801 days; the largest daily median was 5.4 bp. A premium suggests stuck fiat, a discount stuck crypto (the Bitfinex mechanism, VEN Q2).
    - L2b: `get_processing_info` (keyless, hourly) shows BTC on `bitcoin`, or USDC or USDT on the cheap chains, `disabled` for more than 6 h without an announced maintenance. Its rate is unknown, so logging starts now (VEN-H4).
    - L2c: a change in the "Last update" line of the Terms or the Privacy Policy, a change of serving entity, a regulatory exit, or a withdrawal-only notice. The US Terms (2026-09-17) and the Canadian entity's terms (2026-11-18) changed after the venue note was written (GV Q3): exactly what L2c should catch.
    - L2d fee drift: any fill with `feeAmount` > 0 or `tradingFeeBalanceAmount` > 0, a trading-fee-balance object in the account status, or an effective rate change in any {GTD resting, IOC taker} × {weekday, weekend} cell, measured from fills only. `get_my_current_fee` gives one rate per pair, with no maker, taker or TIF split (EXE addendum, H8V; VD-H4; OSS-H11V). The Terms of at least one of the venue's entities make zero-fee pricing "temporary, conditional and revocable" (cl. 14.1.6 of that document [E]).
    - Action: freeze new deposits and new buys (REDUCING); a Hebrew alert with the exit checklist, using live costs (BTC 0.000075 BTC, minimum 0.00015; USD → USDC or USDT, minimum 15, → Solana or Polygon at 1 USD; GV-R2); daily owner check-ins.
  - **L3 (suspected failure):** L2a **and** L2b for ≥ 24 h, an official suspension or wind-down notice, or BTC-USD delisted from `get_pairs_info`. 0 in sample. Action: stop trading CEX.IO; ask the owner to withdraw everything to the whitelisted destinations; start the migration procedure.
  - **Never:** sell because of L2 or L3 (it converts one claim into another and adds price risk); escalate L1 to L2 by repetition.
- **Also:**
  - a monthly venue-decline index (volume, spread, stale share, depth), for the owner only (VEN-H5);
  - each venue's proof-of-reserves date in the venue scorecard: Kraken BTC 103.2% at 2026-09-30; OKX BTC 108% for November 2026; CEX.IO none (VD-R9).
- **Where it lives.** New `app/venuewatch.py`: keyless public endpoints, run as scheduled engine jobs. The executor's fee check is extended with the fee-balance fields (`fee_measured` exists, C). The L2 buy freeze reaches the executor through the engine's demands file (M7).
- **Switches.** `enforce.venue`, default `on` for logging and alerts. `enforce.venue_freeze` (the L2 buy freeze), default `shadow` until the owner approves the ladder and its frozen thresholds (VEN-R1 needs approval; C10).
- **May never.**
  - Sell on an alarm.
  - Withdraw. The Spot API cannot withdraw, and the key must not be able to (C6).
  - Use a stale CEX.IO price for marking.
- **Acceptance tests:**
  - on the 2024-09-30..2026-12-09 replay: L1a 12 runs, L1b 5, L1c 2, L2a 0 (an exact reproduction);
  - forward false-alarm logging starts on day one (VEN-H1, H4);
  - a fixture fill with `tradingFeeBalanceAmount` > 0 raises L2d within that fill.
- **Mutation entries.**
  1. L2a uses one reference.
  2. L2d reads only `get_my_current_fee`.
  3. L3 is an OR instead of an AND.
- **Evidence.** VEN-R1, R2, R7, R8, H1, H2, H4, H5; GV Q3, R2; VD-R3, R9, H4; EXE-R11, H8V; OSS-H11V; MIC-R3.

#### X5. Forward-data collectors (no money path)
- **Rules.**
  - **A `pit_append` helper** writes a value-preserving first-seen log: `first_seen_at`, server time, source URL, raw sha and schema version. The raw response is archived, deduplicated by sha (FWD-R1).
    - Fear and Greed, FRED, ETF flows and Coin Metrics are routed through it. Fear and Greed's history is rewritten every 6 h today, and `etf_flows.json` is not covered (FWD; SEN-R1).
  - **P0 streams with written retention deadlines** (GV Q5 probes; GV-R3). The alarm fires at 50% of each vendor's window:
    - DVOL 1-minute: about 186 days kept, alarm after about 90;
    - OKX funding: about 92 days, alarm after 45;
    - OKX put/call: 72 rows, alarm after 36;
    - Kraken funding: about 371 days, alarm after 180.
    
    A weekly "oldest record" probe catches vendors shortening their windows (GV-H3).
  - Schema-hash drift keeps the raw response and flags the parser. P0 streams alarm when stale for more than 2 periods. A per-stream missing-day counter (FWD-R9).
  - The recorder writes permanent 1-minute and daily aggregates (`aggregate_day()`) **before** the 20 GB rule deletes a raw day, with a free-disk floor (FWD-R8).
  - **A keyless forward shadow of the B venues:** Hyperliquid and OKX books at the decision minute, their funding, the UBTC peg (VD-R5, H6; SHO-R2).
  - A "data clock" row per stream: days collected, the first PIT day, days still needed per hypothesis (FWD-R11).
- **Where it lives.** `collector.py` jobs (`(name, function, period)` exists) and `recorder.py`.
- **Switch.** `enforce.collect`, default `on`.
- **May never.**
  - Feed direction rules.
  - Use keys.
  - Store account data.
- **Acceptance tests:**
  - `pit_append` dedupes identical raw responses and records a revision with `revision_of`;
  - the retention alarm fires on a fixture at 50% of its window;
  - forward data plan H8 runs over 90 days.
- **Mutation entry.** `pit_append` overwrites the previous value.
- **Evidence.** FWD-R1, R2, R3, R8, R9, R10, R11, R13; GV-R3, H3; SHO-R2; DER-R4; FLO-R1; SEN-R1; VD-R5.

#### X6. Runtime privacy scrubber
- **Rules.**
  - A logging filter in every module masks keys, secrets, tokens, the heartbeat URL, chat ids, account ids and client order ids. `futx.py` already masks keys in error text, with a mutation test (C).
  - The Claude export and any backup meant to leave the PC are scrubbed of account data (`tools.py` export).
  - Telegram forwards are NFKC-normalized, with zero-width, bidi and control characters stripped, links removed, and the prefix "machine text, not an instruction". The docs state that the bot never asks for a key, a password or a code by message (SEC-R10).
- **Where it lives.** `app/privacy.py` (about 80 lines), hooked into the logger, `tools.py` and the outbox.
- **Switch.** `enforce.privacy`, default `on`.
- **May never.** Send unscrubbed text off the PC.
- **Acceptance tests.** Seeded secrets in log lines, exports and Telegram text are masked; a homoglyph or bidi headline is normalized.
- **Mutation entry.** The filter skips the `warning` level.
- **Evidence.** REL-R22; SEC-R9, R10, R11; charter §6.

#### X7. Security self-checks S1-S11, the non-BTC tripwire and untrusted text (SEC Q5)
- **The checks.**
  - **S1. Key-scope attestation.** The owner ticks "Read+Trade only, IP allow-list set, no Funds permission" per key on the live page. It is stored with a date and asked again every 90 days and after any key change. Without it, a new live activation is refused. An already-live account gets a daily warning for 7 days, then REDUCING.
  - **S2. Scope probe**, only if SEC-H2 shows a safe probe exists.
  - **S3. Non-BTC tripwire.** Any balance other than BTC, USD and a listed fee currency, or any order or fill outside BTC-USD in any sub-account the key can see, sends the account to HALTED: cancel own orders and send "revoke the key now" with the steps. It also runs in the guardian.
    - **It acts only on an account the owner attested as holding BTC and USD only** (C1(f), stored with a date like S1). The executor supports the owner's own trades on other pairs today: `own_capital` removes their dollars from the plan and `keep_external` keeps their orders (`LiveBot.eq_used`, `_holds_check`, C). S3 cannot tell those from a thief's, so on an unattested account it would fire on normal owner activity.
    - **Before the attestation** S3 warns. The first balance, order or fill in a new asset or pair raises an immediate alert that asks "was this you?" and gives the revoke steps; the answer is logged. Later activity in an asset or pair the owner confirmed goes to the daily digest, so the owner's own trading does not train them to ignore the alert. `G_PAIR` (M2) still denies every bot order outside BTC-USD.
    - **At enablement** the existing foreign holdings go on an allow-list with their amounts, so only a change against that list counts.
    - CEX.IO lists 228 USD pairs with a median 24-hour volume of about 26 USD, so a stolen Trade key can drain the account through a thin pair without any withdrawal right (SEC-R4).
  - **S4.** Credentials only in `secrets/`: the Telegram token and chat id and the heartbeat URL move there from `config.json`.
  - **S5.** The ACL of `secrets/` (parsed from `icacls`). On Windows `os.chmod` does nothing (SEC-R11).
  - **S6.** A warning when the bot runs elevated.
  - **S7, S8, S9.** The lock has hashes; the installed set equals the lock; the installed files are unchanged (a daily RECORD re-hash).
  - **S10.** A provider-side spend cap on the Anthropic key (attested). Without it the supervisor and the brain stay off. The bot's own 2 USD cap is enforced inside the bot, so a stolen key ignores it (SEC-R6).
  - **S11. Untrusted text.** The AI brain's context gets news as kind, severity, source and time only, never the title. A CI test with the fake client asserts it.
  - A 401 from the venue (for example after a home-IP change against the allow-list) raises a Telegram alarm.
- **Where it lives.** `selfcheck.py` and `ready.py` (exist), with S3 in `pretrade.py` and the guardian.
- **Switches.**
  - `enforce.security`, default `on` for warnings.
  - `enforce.security_act`, default `shadow`, for the refuse and REDUCING actions. S3 moves to `on` only on an attested account, after 30 days with 0 false alarms there (SEC-H6). The fee and dust currencies are listed beforehand, not after an alarm.
- **May never.**
  - Read secret contents for any check.
  - Probe Funds permissions beyond SEC-H2's harmless internal transfer.
  - Block exits. S3's HALTED keeps exits allowed, sized as M3's HALTED sizes them: min(the bot's free BTC (§0.1-3), the books' core reduction to the V7ns target, plus sleeve lots being closed). Never from exchange truth alone, so the manual lot is never sold.
- **Acceptance tests:**
  - S3 fires on a fixture balance in another coin and stays silent on BTC and USD with dust;
  - an owner order on another pair: on an unattested account a warning and no HALTED; on an attested account HALTED;
  - S11's CI test;
  - S7-S9 detect a modified installed file.
- **Mutation entries.**
  1. S3 ignores sub-accounts other than the main one.
  2. S11 passes titles through.
  3. S3 acts on an unattested account: the owner-order test must fail.
- **Evidence.** SEC-R1 to R11, H1-H8; REL-R13 (corrected: a sub-account alone does not contain a Trade key); OSS-R21; INS-R4.

#### X8. Drills
- **Weekly automatic fault drills** on the replay venue: a stale feed, a minimum refusal, a crash between send and save, a duplicate instance, a fee change, clock skew. Detection latency is shown on the control page (PAT-R9).
- **Nightly deterministic whole-bot simulation** in CI, from V0.12 (REL-H11: adopt nightly if it finds at least one new primary-class bug in the first 8 CPU-hours).
- **Weekly drift drills:** detectors are run on streams with planted changes (CL-R9).
- **A monthly live kill drill, with the owner's approval** (REL-H13): a minimum-size **GTD limit bid 20% below the market, with a GTD of at most 5 minutes**, then the kill path.
  - **When free USD is below the exchange minimum** (V7ns at 100%, for example), the drill order is instead a minimum-size **GTD limit ask 20% above the market**, from the bot's free BTC (§0.1-3), with the same GTD. This mirrors the Trade-permission test's own fallback, a sell at twice the price, added after it failed eight times in a row on a real install for lack of free dollars (`livebot.py` about 1636-1640, C).
  - Only if neither side reaches the minimum (nearly everything held in resting orders) does the drill wait; it is retried daily within its month.
  - CEX.IO documents no post-only (EXE addendum), and the bot's own `post_only_keep_verdict` records that the flag is not enforced (C). So the drill relies on its price and its expiry, not on a flag.
  - The drill order goes through the gate (M2) as sleeve `drill`, with its own approval record (T4) for each run. Checks 5 and 7 do not apply to it (no plan quantity, no sleeve budget); every other check does. A drill ask is a test order, not an exit, so it is never cut or re-priced as one.
  - Pass: 12 of 12 cancels confirmed within 10 s over the year, 0 fills, 0 protective orders cancelled.
- **A failed drill blocks the next release** (REL-R16).
- **Switch.** `enforce.drills`, default `on` for the replay drills. The live drill is owner-approved per run.
- **May never.** Inject faults into the real-money path. The only live drill uses an order that cannot fill in any normal market: minimum size, 20% from the market on the side that cannot fill (a bid below or an ask above), a GTD expiry of at most 5 minutes, sent through the gate.
- **Mutation entries.**
  1. The release check ignores a failed drill result.
  2. The drill has no ask fallback: the mock drill on an account at 100% BTC must fail.
- **Evidence.** REL-R16, H11, H13; PAT-R9; CL-R9; RTS 6 Art. 9-10, 14(4) [E, draft]; FCA 2018: test kill switches [K].

### A.5 Implementation batches

**Before batch 1**
- The stage-0 items each batch needs are merged and their regression tests are green (the dependency table below). A batch waits for its own items, not for all of stage 0, and a gate check whose item is missing is `n/a` (M2). **Nothing that can deny an entry leaves `shadow` before all of stage 0 is merged.** What cannot deny one ships as A.6 says: the records, M7's persisted state (B1) and M8's lookup before resend (B4, which can delay a buy but never deny or add one) are `on` in their batch.
- `BTC_Bot_Live/research_V0.11/PREREG.md` is committed. The file exists since 2026-12-16 15:09 UTC; the parameters this document added go in before its commit or as a dated amendment (header). It holds the calibration tests whose thresholds Part A leaves open:
  - REL-H1, H2, H3, H4V, H6, H8V, H14V, H15V;
  - PAT-H6, H7, H9V, H10V, H11V, H12V;
  - OSS-H9V, H10V;
  - VEN-H1, H2, H4;
  - SEC-H6; CL-H1;
  - EXE-H4 (expiry tied to the reprice interval);
  - the parameters this revision added:
    - `N_exit` and `T_exit` (the exit re-price cadence and bound);
    - `N_unknown_exit`;
    - k for M5(b), derived from the code path or from the p99.9 of `orders_life.jsonl`;
    - m and k_lots for M5(c);
    - VEN-H2 split into its buy (wait) and sell (exit re-price) arms;
    - round 2 added: `N_shadow` (M2); `N_resume`, `T_clear` and the restart budget, from the measured episode distribution (M3); the per-process points shares (M2 check 13); the guardian's grace after `_booted` (M6); the envelope's step-up rate (M9); the burn-rate minimum event count and the SLO targets from `orders_life.jsonl` and the Bitstamp gap history (X3). D9's disk floor and size cap are test settings, not trials.
  
  All belong to one "integrity / safety" trial family, separate from the trading families, so they do not change those families' multiple-testing corrections (SEC follows the same rule).

**Stage-0 dependencies** (read in `BTC_Bot_Live/app` on 2026-12-16 at about 14:55 UTC, C). Stage 0 was being merged during the read, so this table is re-read against the code at the start of every batch.

| mechanism or check | stage-0 items it needs | merged when read | until they are merged |
|---|---|---|---|
| M7, M8 (B1, B4) | S0-01 write-ahead and relink, S0-10 `lost_hold`, S0-17 fsync and generations | yes, yes, yes | — |
| M2 check 1, exits | S0-02 `_entry_gate`, S0-07 `daycap_sells_free` | yes, yes | — |
| M2 check 2, parts verdicts | S0-13, S0-14, S0-15 (`plan_parts_gate`) | no, no, no | that part `n/a`; the freshness part is deployed in B2 and the manifest part follows `enforce.manifest_guard` |
| M2 check 4 (minimum) | S0-04 `cap_min_floor`, S0-08 `_fit_min` | yes, yes (S0-08 appeared during the read) | — |
| M2 check 8 (cash) | S0-06 `one_free_usd` | no | `n/a` |
| M3 | S0-02, S0-03 (the manual lot), S0-11, S0-16 (`_guards` fail-closed), S0-17 | yes, yes, yes, no, yes | a record (it is anyway until C2 and C9(a)); the F24 test waits for S0-16 |
| M4 L1 | S0-16 | no | L1 is recorded only |
| M5 | S0-07 `daycap_decisions`, S0-10 | yes, yes | — |
| M6 | S0-01, S0-11, S0-26 `_step_engine`, S0-27 | yes, yes, no, no | the audit records beside today's stall check |
| M9, T1 | S0-05 `hv_release_v2`, S0-14, S0-20, S0-21 | no, no, no, no | `shadow` |
| M10 | S0-09 `usd_drift`, S0-16 `step_ok`, S0-27 `ops_isolated` | no, no, no | (a)'s USD part and the decision monitor wait; the exit watchdog runs |
| X1 | S0-13 | no | `shadow` |
| X3 | S0-16, S0-26, S0-27 | no, no, no | the heartbeat keeps today's rule |
| T2, T3 | S0-27 `ops_call`; S0-21 | no; no | T2 observes only; T3 waits |

**Every batch starts with**
- re-reading the table above against the code;
- re-recording the off- and shadow-equivalence fixtures on the stage-0 code merged at that moment (§0.3-1);
- counting D7's handler baseline with the script (127/61 when Part A was written, 138/65 at the review, about 141 broad handlers at this revision).

**Every batch ends with**
- its tests green;
- `tests/mutate.py` at 100% caught, with the batch's new entries;
- the off- and shadow-equivalence tests passing;
- 7 calendar days in shadow on the owner's PC (calendar time, never shortened);
- a short note of the would-deny counts and their gap-ledger cost against V7ns.

**Gate.** A mechanism moves from `shadow` to `on` only at the V0.11 14-day gate (or later), and only with the owner's confirmation for anything that can deny an entry. The pre-trade gate also needs `N_shadow` core decisions observed in shadow and its rate bounds met on the replay (M2). At 2-5 core decisions per 14 days, `N_shadow` = 30 takes about 3-7 months of shadow (schedule below).

| batch | content (3-6 items) | why this order | depends on | exit criteria (beyond the common ones) |
|---|---|---|---|---|
| **B1 Foundations** (no behaviour change) | M1 switch registry and policy-as-data; M7 persisted guard state (a section of each account's `state.json`, plus the demands files); T4 audit log, approval records, manifest hash (record only) and T3's renewal list; X2's PREREG-hash check and automatic trial counting; D1 privacy scanner; D2 frozen manifest; D6 test-suite gate (required check, count ratchet, upgrade fixtures); D9 temporary-directory fix and leak check | Every later mechanism needs a declared switch, a persisted state and an audit trail; the scanners protect the public repo from the first commit; no calibration may run before its PREREG commit (B3 runs the first ones); the test runs must stop filling the disk before more tests are added | S0-01, S0-17 (merged) | E45/E46 closed (`kill_orders_h=0` refused); 1,000 kill/restart cycles matching the no-crash reference; the first start on a stage-0 `state.json` initialises with no REDUCING; the audit chain verifies; the renewal list is built; a run without a PREREG id is refused; D1, D2 and D9 block on their fixtures; a full `run_all.py` and `mutate.py` leave 0 entries outside their temporary roots |
| **B2 One gate, three states** | M2 pre-trade gate (`shadow`; one sender for every send site; checks whose provider or stage-0 item is missing are `n/a`); M3 trading states (`shadow`: a record only until C2 and C9(a); `integrity_mode=stage0`), phone `/status` with a minimal priority outbox (the two owner buttons and `/stopentry` wait for C9(a)); M10 temporal monitors, including the exits-never-blocked watchdog (`shadow`); D3 switch coverage (`report`); D4 gate and fault-registry completeness | The gate and the states are the core of "money rules inside the bot"; the exit watchdog proves the main safety property while everything else is still in shadow; the `n/a` rule lets the gate run before its later providers exist, so its exit criteria can be met | B1; stage-0 items per the table | the send-site AST test passes; 0 legitimate core orders would-denied on the 2014-2025 replay at 85, 250 and 1,000 USD, and 0 legitimate chase children on the minute replay of the real chase; ≥ 99% would-denied of the injected order faults whose catching checks are deployed in B2: 10× size and sign flips in both directions (checks 5 and 6 with the sell classification), stale targets (check 2's freshness part), duplicate sends (in-flight counting, check 6) and a re-activated old rule (check 5), with the core's explained quantity taken from the plan's core target until M9 exists (duplicates that only intent ids catch, check 10, are scored in B4); with the gate `on`, orders equal stage 0 under every `HALT_BLOCK` kind and pause (M2 test 15); off- and shadow-equivalence under `halt_mode` warn, entry and stop; the F24 replay keeps exits flowing; `/kill` to venue-confirmed cancel ≤ 30 s on the mock |
| **B3 Price, flow and headroom** | M4 dual-band collar, velocity hold and stale-quote guard (`shadow`, arm from PREREG); M5 flow brake and conservation (`shadow`); M6 headroom and guardian audit (`shadow`), with the automatic-resume cap in M3; X4 venue ladder L1 (feeds M4) and L2/L3 alerts with the fee watchdog | They need the gate (B2) as their enforcement point, and the venue L1 thresholds are already calibrated (VEN Q5) | B2; stage-0 items per the table | PAT-H9V, H10V (with the default 100% cap), H11V and REL-H15V (k from the code path) pass on their pre-registered data; L1a/L1b/L1c/L2a counts reproduce exactly (12/5/2/0); the 2025-10-10 replay with every mechanism on (§0.3-7) and the M5 cascade scenario pass |
| **B4 Crash-consistent send and the Simplex envelope** | M8 send path (`lookup_before_resend` on; `intent_ids` and `order_fsm` in `shadow`); M9 envelope (`on`, approval requirement); T1 per-rule controllers (`shadow`; loss budgets unset until C10); T5 harm monitors (`shadow`) | The send path closes the last money-losing class (E14 family) at its root; the envelope makes "learn safely" structural; controllers and harm monitors give each rule its own blast radius | B1, B2; stage-0 items per the table | 0 duplicates, 0 orphans, 0 old unknowns under all 4 de-dup windows (REL-H8V, PAT-H12V); the core target bit-identical with stage 0's through the envelope with overrides off, the `oc_hold` path included; a sleeve fault does not touch the core |
| **B5 Ops, data and security bots** (no money path except S3) | X3 ops (heartbeat on step_ok, SLOs by event rate, alert budget and priority outbox, backups and the monthly restore drill); X1 data-quality and point-in-time monitor (`shadow`); X5 forward-data collectors (`on`); X6 runtime privacy scrubber (`on`); X7 security self-checks S1-S11 (warnings `on`, actions `shadow`) | Independent of B3/B4 and can run in parallel; several items have rolling deadlines (DVOL 1-minute retention about 186 days) or protect the owner now (S3, S10) | B1; stage-0 items per the table | REL-H4V false-alert bounds (digest and page bounds separately); the first restore drill passes; retention alarms tested; S3 0 false alarms over its 30 days on an attested account (SEC-H6) |
| **B6 Rules as scheduled bots and development ratchets** | T2 scheduler (`shadow`, migrating jobs); T3 promotion pipeline (`on` for "no real money without a record" and automatic demotion); the rest of X2 (its PREREG-hash check and trial counting are in B1); D5 diff-scoped mutation gate (`report`); D7 import contracts, error-handling ratchet, hash-locked dependencies (`block` on new violations) | Needs T1, T4 and M9; the dev ratchets are cheapest once the new modules exist; X2's first part has been on since B1, before any calibration or hypothesis test | B4 (T3), B1 (X2, D7) | No path to real money without a ticket (exhaustive test); the old vault labelled exploratory; S7/S8 pass on the PC (SEC-H4: ≤ 10 min, ≤ 1 GB) |

**Schedule (judgement [?]).**
- V0.11 = stage 0 + B1-B5, with B6's X2 and D7 if possible. The rest of B6 can ship as V0.11.x or join V0.12.
- Build effort is about 4-6 weeks plus the 14-day gate, not the roadmap's 2-3 weeks. Shadow time per batch overlaps with building the next batch.
- **The pre-trade gate's own clock is longer.** `N_shadow` = 30 core decisions at 2-5 per 14 days is about 3-7 months from B2's start. So `enforce.gate`, and the mechanisms that deny through it (M3's states, M4, M5, check 15), stay in `shadow` well past V0.11's release: V0.11 ships the gate as a measured record, and its move to `on` comes during a later version. A smaller `N_shadow` needs its own PREREG argument (M2).
- Measure first, before more is moved: the share of bars whose plan is applied within 60 s on the owner's PC (S0-16 `plan_applied`). If it is below 99.5%, the incremental V7 twin (deferred F13, "the next most important item after stage 0") moves from V0.13 into V0.12.

### A.6 The switch table (one place to read every default)

| switch | default | OFF means (stage-0 behaviour) | can it deny an entry? |
|---|---|---|---|
| `enforce.registry` | on | `set_safety` accepts any value | no (refuses invalid settings) |
| `enforce.gate` (+ `enforce.gate.<check>`) | shadow (expected 3-7 months to reach `N_shadow`); a check whose provider or stage-0 item is missing is `n/a` | no gate; stage-0 halt/pause/cap lines decide | yes (in `on`, check 1 keeps stage 0's holds on exits until a mechanism replaces them) |
| `enforce.states` | shadow (a record only until C2 and C9(a)) | no state record | no by itself; `on` needs C9(a) and the owner's confirmation |
| `enforce.integrity_mode` | stage0 (the owner's `halt_mode`, `warn` since 2026-12-02) | the stage-0 halt paths decide, as now, in every `halt_mode` | yes when set to `reducing` with `states=on` (C2); never through the expectation floor on the core |
| `enforce.collar` (+ `policy.collar_arm`) | shadow | the 2% `price_check_pct` pause; market state record-only | yes (exits are re-priced, never denied; once `on`, stage 0's pauses stop holding exits, M2 check 1) |
| `enforce.flow_brake` | shadow | the existing kill switch only, with its stage-0 count (sells included) | yes (exit attempts never counted when `on`) |
| `enforce.headroom` | shadow | guardian stall check only | yes (only below the physical 100% cap, and only for unexplained exposure) |
| `enforce.guard_persist` | on | guards in memory where they are today | no (keeps blocks across restarts) |
| `enforce.lookup_before_resend` | on | stage-0 resend logic | delays a buy while a lookup is pending (recorded and priced as `G_LOOKUP_WAIT`); never adds one |
| `enforce.intent_ids` | shadow | time+random client ids | no |
| `enforce.order_fsm` | shadow | no transition check | no (alarm) |
| `enforce.envelope` | on (`shadow` until T3's renewal list exists) | S0-21 reduce-only authority | only an unapproved override falls back, to F = min(V7ns, active reduce-only constraints) |
| `enforce.post_trade` | shadow | balance-mismatch halt as now | yes after calibration |
| `enforce.sleeve_ctl` | shadow | one `try/except` per sleeve | yes (loss budgets) |
| `enforce.scheduler` | shadow | current threads | no |
| `enforce.promotion` | on | loop ladder and governance requests | no (it demotes) |
| `enforce.audit` / `enforce.manifest_guard` | on / shadow | consent log only | manifest guard: yes. When `on`, an upgrade or restore waiting for approval is REDUCING (`G_MANIFEST` on risk-adding orders only; real money stays as it was), and a mismatch outside the approved paths is HALTED with exits allowed. In `shadow` it records `would_wait` |
| `enforce.harm` | shadow | none | no (rolls back toward V7ns) |
| `enforce.dq` | shadow | engine `dq_record` (fail-closed once S0-13 is merged) | yes |
| `enforce.hygiene` | on | research runs unchecked | research only |
| `enforce.slo` / `enforce.slo_freeze` | on / shadow | heartbeat and liveness only | freeze blocks risk-raising *changes*, not orders |
| `enforce.venue` / `enforce.venue_freeze` | on / shadow | `venue_health` record only | freeze: yes |
| `enforce.collect` | on | collector as now | no |
| `enforce.privacy` | on | key masking only in `futx.py` | no |
| `enforce.security` / `enforce.security_act` | on / shadow | readiness page only | actions: yes (S3 only on an account attested as BTC and USD only, C1(f)) |
| `enforce.drills` | on | none | no (a failed drill blocks a *release*) |

---

## Part B. Other system and process recommendations, deduplicated and mapped to V0.12-V0.17

### B.1 What the new evidence changes in the roadmap (`reports/מחקר תחרותי לפי המטרה.md` §4)

| # | change | evidence | effect |
|---|---|---|---|
| 1 | **V0.11's content** becomes stage 0 plus the rule-enforcement mechanisms (Part A). Moves: L0/L1 invariants → M2/M10; phone commands → M3; the W9 fee guard → X4 L2d; evidence clocks → X5. `truth.py` and `money.html` move to V0.12 | owner's choice (charter §2 row 1); Part A | V0.12 opens with the read-only money page |
| 2 | **The value of the 0% fee** for the core alone is 2.4-2.5 CAGR points raw and 1.9 central (0.9 / 0.6 against 0.10%). The charter's "about 5" included the harvest sleeve's turnover | VD-R2, Q4 | Fee-sensitive results are re-stated; the fee watchdog stays urgent because the fee may be a promotional balance (VD-H4; OSS-H11V) and is revocable (VEN Q1) |
| 3 | **The harvest sleeve's net value is in doubt.** Frozen engine, 85 USD, 0%: core alone 56.36% in-sample CAGR and −47.5% max drawdown, against 49.93% and −65.6% with the sleeve; held-out year +2.89% vs −3.43% | VD-H5, R10 [P, in-sample] | A pre-registered walk-forward test (VD-H5) runs in the V0.12 research wave, before any new sleeve work; retiring or shrinking it is an owner decision (C8) |
| 4 | **After tax** the central lead is only about 0-3 points with P(beat hold) about 49-56% under exemption-after-a-year, reduced-rate, business-income and mark-to-market rule types, and below 50% with deposits. Under no-offset rules V7ns most likely loses. Lot selection (TAXMIN/HIFO) is deterministic: about +0.3 to +2.0 points a year central | TAX-R1, R2 [P, resampled history]; GV Q6 (HIFO +7% to +16% of after-tax terminal wealth) | A tax ledger with lot tags at the time of sale moves to V0.12 (it must exist before more disposals accumulate); the money page shows the after-tax row privately (V0.16) |
| 5 | **V0.17 (CEX.IO Margin short)** needs a documented margin API: the Spot API "does not provide leverage trading, loans", and `margin.py`'s actions are blank. Without an API it means about 6 manual margin orders a year | VD Q6 row A+ | V0.17 becomes a three-route decision (A+, B, C) with a keyless forward shadow from V0.12 (C3) |
| 6 | **The split design C** breaks even only from about 1,000 USD at a 1.5-2 USD round trip per episode, not from 250 USD (central at 250 USD: −0.2 to +0.4 points) | VD Q6, R8; GV Q2 (C viable at 250 USD only if the round trip is cheap) | C stays off the roadmap until the account is about 1,000 USD and one round trip is measured |
| 7 | **"8/10 in profit"** cannot mean 8 of 10 profitable months: P(≥ 8 of 12 months positive) is 36% / 19% / 11% for V7ns (history / central / pessimistic). Replaced by a 10-point monthly score: fidelity 4, cost 1, band consistency 2, risk envelope 2, capital 1 | GOA Q4, R2 (reproduced in GV Q1) | The score lands in V0.16 (V0.12 if the money page is ready) |
| 8 | **Incremental V7 twin** moves earlier if the measured plan-application rate is below 99.5% | stage-0 deferred F13 | Possible move from V0.13 to V0.12 |
| 9 | **Venue counterparty risk is a real cost.** Planning hazard 1-5%/yr (central 2%), loss given default 50-100%; the 5-year P(venue failure) 4.7-21.8% | VEN Q2; GOA-R5 | The venue loss appears on the objective page (V0.14) and in every venue comparison (VD-R9); a venue-agnostic adapter moves into V0.13 |

### B.2 V0.12 "Fix, remember and prove the send path" (adjusted)
- **From the roadmap** (kept):
  - `ladder.py` safe repair actions (L2) and halts (L3), now expressed as M3 transitions. One invariant at a time is switched on after 14 clean days, with the gap study's six fixes.
  - `eventlog.py`: the fsync'd `events.jsonl`, intents written before `venue.place` (this completes M8 as a transactional outbox: REL-R14), `state.json` as a snapshot, a transfer ledger (E40) and a dollar ledger (I2).
  - `tools/snapshot_export.py` and `tests/replay_real.py`: the owner's real state, anonymised, replayed through `ReplayVenue` in every version (deferred F46).
  - `execution.py` in replay only.
- **Added from the notes:**
  - **Execution policy in replay.**
    - The fee-gap flip: at a measured 0%/0% fee, immediate collared IOC execution of core target changes is expected to cost less than the maker-first chase (EXE-H1, R1, using fees measured from fills: EXE-H8V; MIC-R1).
    - Exchange-side expiry tied to the reprice interval (GTD = next reprice + about 5 minutes instead of 2 h) as the only dead-man CEX.IO offers (EXE-H4, R3).
    - Move-triggered repricing for the passive sleeves (EXE-H5).
    - Bounded stepwise chase (PAT-H14V, with fill bounds from CEX.IO trade prints).
  - **D8 intent-diff release canary** (REL-H12) and **nightly deterministic whole-bot simulation** with random fault schedules (REL-H11).
  - **The read-only money page** (`truth.py`, `money.html`; moved from the roadmap's V0.11):
    - M1-M13;
    - unit-NAV TWR for skill and terminal wealth for policy; deposits never reset the high-water mark (DEP-R3; OOB-R2);
    - two drawdown gauges, unit NAV and total wealth (SIZ-R3);
    - an exposure-matched benchmark next to every timing claim (MLF-R3);
    - TCA per core trade against the decision price, with markouts against the composite reference (EXE-R8; MIC-R2; BKS-R8).
  - **The tax ledger** (private storage):
    - fills, lots consumed, the lot method recorded at each sale, deposits and withdrawals, fees;
    - daily USD valuation and a reporting-currency column from an FX source chosen with the accountant;
    - holding-period buckets, per-disposal gross gains, year-end valuations;
    - a disposal counter by source and a generic CSV export.
    
    The reporting currency becomes a generic private setting; no currency is hard-wired in the public config (DEP-R8, R10; TAX-R5, R6; OOB-R3).
  - **Research wave items with system effects:**
    - the harvest value test (VD-H5);
    - the CEX.IO decision-minute cost log, keep 2 bp, check ≤ 3 bp (VD-H2, R4);
    - the keyless forward shadow of B venues (VD-R5).
  - The formal FIX-like order-state machine moves from shadow to on (PAT-R4).

### B.3 V0.13 "One small money process" (adjusted)
- **From the roadmap** (kept):
  - the `money/` process: feed, daily prep with a timeout, a planner with the **incremental V7 twin** (bit-identical gate), the executor, invariants, ladder and journal;
  - plan contract v1 with a fail-closed policy per part, plus `as_of` and `max_age` per part (deferred F5);
  - one writer per state (deferred F38-F41);
  - a separate heartbeat thread;
  - approval enforcement in the planner;
  - deletions: the one-decision route, `aibrain` authority, `*` lessons on the core, the authority's expansion branches;
  - the lab and ML as monthly out-of-process work.
- **Added:**
  - **A venue-agnostic exchange adapter**: venue limits (minimum, lot step, fee tier, leverage) are read from the API at runtime and stored with each decision; a daily instrument registry (VEN-R3; INS-R1; MUL-R2). Migration then means configuration plus shadow days.
  - **Narang's module boundaries** for the money process: forecast, risk, transaction-cost, portfolio construction (the one "arbitrator" that sets the net target), execution. Net all internal targets into one order per cycle (BKS-R1, R12; the existing `net_orders` is the first step).
  - **An independent daily check of the V7ns target**, written from the frozen spec without shared code. A mismatch blocks risk-adding orders (REL-H5). Independent versions fail together more often than chance predicts (Knight-Leveson 1986 [E]), so it is a check, not a second controller.
  - An optional small explicit-state model of the order protocol checked for "no duplicate exposure" and "no lost order", only after M8 and the outbox are in (REL-R21).
  - The simplicity budget becomes a CI check: modules, lines and config keys counted per release (roadmap §4.1-7).

### B.4 V0.14 "Hard risk layer, the owner's objective, 0% execution in real money" (adjusted)
- **From the roadmap** (kept):
  - `objective.py` and its page;
  - `risk.py` inside the money process: caps per mechanism, entry-only daily-loss and drawdown stops for sleeves, loss budgets, I13-I16;
  - `ramp.py` (0 → 1 lot → 2 lots → 50% → 100% of the deviation; down automatic, up only on an evaluation date with approval);
  - the `cexapi` allowlist and key confirmation on the page;
  - the execution canary on 1 in 4 core orders for 60 days.
- **Added:**
  - **Objective inputs in the owner's terms.** The owner states "at most X% drawdown with Y% probability over N years". The bot computes safe-f and CAR25 by block bootstrap (BKS-R4).
    - Safe-f becomes a **static, owner-approved dial**: computed from the long history, shown, applied only once the owner approves it (lowering exposure applies at once; raising or removing the cap waits 24 hours), and recomputed only when the owner asks. It is never recomputed from trailing volatility: on the core that would be volatility targeting, [N] (charter §3; B.9).
    - It shows the drawdown expectation card (SIZ-R4: at full Kelly P(ever −50%) = 50%, at half 12.5%) and the central planning rows: about 20-25%/yr, −37% median 1-year drawdown, worst 10% −56% (GOA-R1).
  - **Money-rule bots in the risk layer:**
    - a Kelly governor with an explicit shrink (k* = S²T/(S²T+1); block exposure above 0.5·k*·f̂: SIZ-R1; BKS-R3), **for sleeves and for approved deviations from V7ns only, never for the core itself**. With trailing volatility in f̂ it would scale the core by volatility, which is [N] (charter §3; B.9);
    - a tail budget, conditional EVT 99% ES × exposure ≤ each sleeve's loss budget (VOL-R5);
    - skew-aware budgets, negative-skew sleeves at most half the trend core's risk budget (BKS-R13);
    - an evidence-and-capital gate for sleeves (SIZ-R6);
    - volatility-aware loss limits for sleeves (TRK-R6);
    - inventory caps and trend gates, not tight price stops, for mean-reverting sleeves (SIZ-R7).
  - **The deposit rule as a money rule.** Each deposit is invested at once at the V7ns target, in whole lots; sub-lot remainders wait; no drawdown gate (DEP-R1; TRK-R4). Confirmed on the full engine: immediate deployment beat a 4-week DCA in 95.4% of 108 windows (GV Q6).
  - **The venue cap enforced:** alert to sweep above cap × 1.2 only if the excess exceeds fee / (p × LGD); with the live fee the break-even is about 71-712 USD of excess (DEP-R6; VEN-R5; GV Q3 correction).
  - **Ramp statistics:**
    - promotion by group-sequential test, harm by anytime-valid e-process (MET-R1);
    - a lower-confidence-bound rule for each ramp step (HCPI) with SPIBB-style copying of V7ns where data is thin (CL-R7);
    - an explicit loss function approved once by the owner, setting the evidence bar per ramp step (MET-R11).

### B.5 V0.15 "An honest learning engine" (adjusted)
- **From the roadmap** (kept):
  - journal schema v2 with state labels;
  - the global trial register with effective N;
  - CPCV/PBO and DSR required;
  - declared grids only;
  - `aisuper` in a safe role (at most 4 drafts a month, never a judge, no vault access, a static import test);
  - canaries; the FW regression test;
  - the 28-day shadow evaluations.
- **Added:**
  - **A forecast gate bot:** one proper scoring standard per forecast type, enforced before any forecast gets display weight or a money role (FS-R1; VOL-R2; CRA-R4):
    - log/Brier with CORP decomposition for binary forecasts;
    - pinball and interval score with conditional coverage for bands;
    - CRPS from stored quantiles;
    - QLIKE on 5-minute RV for variance;
    - FZ0 for VaR and ES.
  - Fix the improper grade in `magnitude.py`, which grades probabilities by "p > 0.5" hits (FS-R2).
  - **Forecast storage:** full quantile vectors with time stamp, horizon and the information-set vintage (FS-R11), in a prediction ledger on Lean's Insight schema (OSS-R18).
  - Self-repairing calibration through an online conformal controller with a "model under review" badge; it never moves money (FS-R8; VOL-R7).
  - **Research statistics:**
    - an evidence ladder L0-L4 as a required PREREG field (MET-R3);
    - a written family hierarchy, with SPA gates, StepM within families, e-BH/e-LOND across them, and a hurdle cross-check of t ≥ 3.0 (3.8 for time-series searches; MET addendum) (MET-R4);
    - a power section in every PREREG (MET-R5; MLF-R5; ONC-R3; CRA-R5);
    - a disclosure template (MET-R6);
    - a blinding layer for LLM and agent researchers (MET-R8);
    - vault output limited to pass/fail/futile (MET-R9);
    - evidence ledgers that multiply across versions (MET-R10);
    - monthly canaries through the research pipeline (MET-R12).
  - **Continuous-learning rules:**
    - the information-rate gate before building any learner or detector (CL-R1);
    - split learners by feedback type (CL-R2);
    - equal-weight or shrunk combiners with a V7ns floor (CL-R3; FS-R5; MLF-R12);
    - champion/challenger for every refit, no silent online retraining (CL-R8; OSS-R17);
    - point learning at second moments, execution, calibration and operations, where data is dense (CL-R10).
  - **LLMs only as code-writing researchers.** They are graded by a deterministic harness on post-cutoff or forward data; their model version and cutoff are pinned (CL-R11; MLF-R2, R4, R6; SEN-R3; OOB-R8).
  - **Registries:** a closed-ideas graveyard (MIC-R6; TRK-R7; MLF-R10; ONC-R1; VOL-R1) and a lore registry the AI may not cite as reasons (TRK-R3).
  - **Weight-0 monitors and labels:** a crash-probability monitor with calibration alarms (CRA-R6), a panic-state label (TRE-R7), a macro-stress monitor (FLO-R6), an IV-versus-HAR divergence monitor (DER-R7), a novelty score (OSS-R19) and a forward lore record (TRK-R9).
  - **Data rules:** the 2024-01-11 spot-ETF structural break marked in every study (FLO-R7); an event calendar as metadata (OOB-R9).

### B.6 V0.16 "Control panel, one approvals queue, the mechanism registry, simplicity" (adjusted)
- **From the roadmap** (kept): the full `money.html` with profit per mechanism and per rule; one approvals queue on the page and in Telegram with an evidence card; `mechanisms.py`; the size ladder; ≤ 60 config keys and ≤ 6 pages.
- **Added:**
  - **The 10-point monthly profit score** (GOA-R2), computed privately from records, with the planning fan and the 36-month relative check shown beside it, ungraded. It retires any "profitable months" target.
  - **An after-tax "better than hold" row** for the owner's rule type, kept privately (TAX-R1).
  - **Venue reliability** in the scorecard: incident log, 91-day trend, proof-of-reserves dates (VEN-R8; VD-R9).
  - **Planning numbers:** haircut Sharpe ratios for every projection (BKS-R2); risk cards in USD with base rates (VOL-R8; CRA-R8; ONC-R7).
  - **The account-size ladder:** which rules and sleeves become valid at 250 and 1,000 USD (TRK-R8; SIZ-R9; TRE-R8; INS-R12).
  - **A monthly automatic self-assessment report**, the RTS 6 Art. 9 analogue (REL-R19):
    - inventory state, rule breaches and overrides, SLO budgets, drill results;
    - open incidents and postmortem actions;
    - mutation score and scanner findings.
    
    Each incident becomes a fault-catalogue entry and a regression test pair.
  - **Optional:** a public tamper-evident forward record (daily hash commitments anchored with OpenTimestamps, no account data). It makes a multi-year forward proof impossible to back-date (REL-R15).

### B.7 V0.17 "The first new profit source in real money" (changed: a decision among three routes)
- **Routes** (VD Q6, central ΔCAGR against core-only V7ns at CEX.IO 0%, p10-p90 bands crossing zero for every short):
  - **A+**: a 1x short on CEX.IO Margin, about +1.3, inside −7.4..+10.3. Only if CEX.IO Margin is offered to the entity that serves the account (C4(a), private), its rollover is confirmed (published 10%/yr) and **a documented margin API exists**.
  - **B**: move the whole bot to one venue with spot, perp and API Earn. OKX global or EU about +1.4 to +1.9; Hyperliquid about +1.7, with UBTC bridge risk. Only after the keyless forward shadow (from V0.12), eligibility and KYC (private), a new adapter (V0.13), shadow days and the 24-hour rule.
  - **C**: split, only from about 1,000 USD after a measured round trip (VD-H7).
- **Every short is a bear-market payoff:** about +23 to +34 points in a 2026-like year, about −4 points a year in a 2023-25-like bull (VD Q6; SHO §2).
- **Short-leg rules as bots, whichever route:**
  - isolated margin, 1x, liquidation distance ≥ 50% (I14/I15), reduce-only exits;
  - immediate re-entry after an ADL or forced close, recorded as an incident;
  - a daily two-venue reconciliation (stay flat and alert on any mismatch);
  - trade-only keys, or a fresh agent wallet per process on Hyperliquid (SHO-R4, R5; INS-R3; VD-R7; SIZ-R8; VOL-R5 for the liquidation distance).

### B.8 Continuous items (from V0.11 on)
- **Deposits by an operational gate**: green light after 8 consecutive weeks of tracking, little stuck money, 0 halts, books residual ≤ 0.25 USD and shortfall ≤ 3 bp (roadmap, kept).
- **Monthly fault drills** and the weekly replay drills (X8).
- **28-day shadow evaluations.**
- **A yearly withdrawal drill** to the backup venue (VEN-R4).
- **A yearly credential leak drill** (SEC-R12).
- **A quarterly re-check of the serving CEX.IO entity**, private (VEN-R6).

### B.9 Do not build (consolidated, with the evidence)

| item | evidence |
|---|---|
| Drawdown brake or price stops on the core; volatility targeting of the core; total-vol core scaling; a Kelly governor or a trailing-volatility safe-f applied to the core (B.4 keeps both to sleeves, approved deviations and a static owner dial) | charter §3 [N]; VOL-R1; BKS-R17 |
| The expectation floor (`guard_curve.json`) enforcing on the core in any mode (as an M3 integrity cause, or as the entry block that `halt_mode` stop or entry makes of it today). It compares the account value with a bootstrap drawdown curve (halt line 0.52 of the start value at 365 days, 0.44 at 730), so it is a drawdown brake. It would stop V7ns's buys after deep falls (MaxDD −65.5%), exactly where V7ns rebuys. It stays a warning for the core and may block sleeve entries only | charter §3 [N]; `livebot.py` about 3680-3690 and `guard_curve.json` (C); M3 |
| CPPI / TIPP / Grossman-Zhou floors on the core or the account | SIZ-R2 |
| Volatility-timed or deep-learning execution for the core; OBI or micro-price placement | VOL-R9; EXE-R13; MIC (OBI 0.1-0.3 bp) |
| ML, LLM or RL choosing direction or sitting in the money path; online "continual learning" that moves money | charter §3 [N]; MLF-R4; CL-R8; OSS-R17 |
| Grid, market making, lead-lag, funding arbitrage at this size; martingale "safety orders" | charter §3 [N]; roadmap §4.4; TRK-R2, R7; OSS-H1 expected to fail |
| The split design below about 1,000 USD; permanently parked collateral at a perp venue | VD-R8; SHO §4 |
| Earn, custodial staking or margin collateral on CEX.IO beyond an approved strategy's needs | VEN-R9; INS-R6 |
| Protective puts or covered calls on the core below about 1,000 USD | INS-R7 |
| A hold sleeve or a threshold delay for tax reasons | TAX-R4 |
| On-chain valuation thresholds as buy/sell rules; vendor on-chain data at 85-250 USD | ONC-R1, R8 |
| Prediction-market crash insurance; latency games; order patterns that resemble spoofing, layering or wash trading | OOB-R12 |
| OPA or Cedar daemons on the 4 GB PC (keep their lessons in Python) | REL Q2 |
| Hyperopt or mass sweeps without trial counting; strategy marketplaces | OSS-R22; charter §3 |

---

## Part C. Owner decisions and actions

Everything marked *private* stays on the owner's computer, never in the repository. The owner's jurisdiction is not known here and must not be written down publicly. The order is roughly from cheapest and most decisive to most expensive.

| # | decision or action | options and recommendation | evidence | what it changes |
|---|---|---|---|---|
| C1 | **API key scopes and credentials** (about 30 minutes, once) | **Recommended:** (a) recreate the CEX.IO trading key as **Read + Trade only**: no Funds Internal, Funds Wallet or Funds External. (b) Set the **IP allow-list** on it (a confirmed per-key feature) and accept downtime when the home IP changes. (c) A separate **read-only** key, or none, for the UI, AI and research paths. (d) Check the legacy and margin keys for the same and for no withdraw permission. (e) Attest all this on the live page (S1), every 90 days. (f) Keep in CEX.IO Spot only what the bot trades and park the rest in the CEX.IO Wallet or off-exchange: a Read+Trade key cannot move Wallet funds, and a sub-account does not contain a Trade key. Attest "this trading account holds only BTC and USD" on the live page: it switches the non-BTC tripwire from a warning to its HALTED action (X7 S3). (g) A dedicated Anthropic workspace key with a monthly spend limit of a few USD (the tier allows 500 USD a month; the bot's 2 USD cap is enforced only inside the bot). (h) Move the Telegram token and the heartbeat URL into `secrets/`. (i) Never log in to CEX.IO, or to the e-mail that resets it, on the bot PC. Run the bot under a standard Windows account. Use TOTP or a hardware key, never SMS. (j) Optional owner-run probes: SEC-H1 (the IP allow-list is enforced), H2 (a scope probe), H3 (sub-account binding). (k) A second Read+Trade key with the same IP allow-list, used only by the guardian (reads and cancels). Its polling then cannot lock the executor's key, and it can still cancel when that key is locked (M2 check 13, M6; CEX.IO allows 5 keys) | SEC Q2, Q5, R2-R6, R11; REL-R13 (corrected); CEX.IO docs: permission levels, IP whitelist, 5 keys [E]; thin-pair pump: 228 USD pairs, median volume about 26 USD [E] | Closes the withdrawal and stolen-key-elsewhere paths and bounds the thin-pair path; unlocks S1 (otherwise live activation is refused from V0.11); caps the LLM bill |
| C2 | **Enforce instead of warn for integrity breaches** | Keep `stage0` (the owner's `warn` decision of 2026-12-02: nothing the bot finds stops trading), or switch `enforce.integrity_mode` to `reducing` (with `enforce.states=on`, which also needs C9(a)): new buys stop and exits continue, with automatic resume for data causes at most `N_resume` times a day (default 2, measured before PREREG fixes it: M3). **Recommended: `reducing`,** after the 14-day shadow shows the would-deny cost. **Not part of it: the expectation floor.** It is a drawdown brake (0.52 of the start value at 365 days), [N] for the core (B.9). Under either answer it stays a warning for the core, and may block sleeve entries only. Note that `halt_mode` stop or entry would make it block core buys today; that is one more reason to keep `warn` there | REL Q1 (Knight's 97 unread e-mails [E]), R3; RTS 6 Art. 15(6)-(7) [E, draft]; Freqtrade's locks are entry-only by construction and Nautilus has a reduce-only state [E]; charter §3 | The core of V0.11's "rules that execute themselves". Without it the gate, collar and flow brake only warn |
| C3 | **Venue and short-leg route** | **Default A** (CEX.IO only, as now). Prepare **B** (OKX or Hyperliquid) as a keyless shadow, by eligibility. Take **A+** only if CEX.IO Margin is offered to the serving entity with an API. **C** only from about 1,000 USD. Decide whether a short is wanted at all: it is a bear-market payoff | VD Q6 table (A 0; A+ about +1.3 central; B-OKX +1.4 to +1.9; B-HL +1.7; B-Kraken entry tier −3.8; C at 1,000 USD +1.5 to +1.6); venue-loss terms, shown as scenarios because the serving entity is a private fact (C4(a)): A 1.5 points/yr if an offshore entity serves the account, 0.6 if a Corp-US-type entity with a segregation statement does; OKX Europe 0.3; HL 1.2; SHO-R9 | Picks V0.17's route; B needs the V0.13 adapter. *Private* checks first (C4) |
| C4 | **Private facts only the owner can read** (minutes each) | (a) Which CEX.IO entity serves the account: US Corp with segregation and surety bonds; St. Kitts OVRS with no segregation clause found; EU withdrawal-only; UK AML registration; Canada. Re-check quarterly. (b) Whether the measured 0% fee comes from a **trading-fee balance**: the account-status fee-balance objects and per-fill `tradingFeeBalanceAmount`, with any expiry. (c) CEX.IO Margin availability, rollover, liquidation level and API. (d) An eligibility sheet for OKX, Kraken, Bitstamp and Hyperliquid: entity, products, fee tier | VEN Q1, R6; VD-H4, R6; SHO-R6; GV Q3 (newer US and Canadian terms dates) | (a) shifts the venue-loss term by about 0.9 points/yr; (b) if promotional, the cost model switches to 0.25% from the expiry and the venue table is re-shown (VD-R3); (c) decides A+; (d) decides B and C |
| C5 | **Deposits** | A standing monthly transfer of 25 USD or more, or a one-off top-up to about 250 USD, pre-committed so it is not stopped after losses. Each deposit is invested at once at the V7ns target (no DCA). The operational deposit gate still applies. Amounts stay *private* | GOA-R3: central 3-5-year cliff risk 38-42% without deposits, about 1% with 25 USD/month, 2-4% with a 250 USD top-up; 250 USD reached in about 6-7 months, 1,000 USD in about 20-28; GV Q6: immediate investment beat a 4-week DCA in 95.4% of 108 windows | The largest single lever on outcomes; it unlocks the size ladder (dial 0.5 from about 100-190 USD; continuous core about 250; sleeves and a second venue about 1,000) |
| C6 | **Custody and withdrawal policy** | (a) A **venue cap**: the amount the owner accepts losing to a venue failure. At 85 USD nothing is swept; the sweep break-even with the live fee is about 71-712 USD of excess. (b) **Whitelist** the owner's self-custody address and a backup venue's addresses on CEX.IO, if the UI offers it. (c) A **warm standby** venue, verified ahead of a crisis (checked candidates: Kraken, trade minimum 0.00006 BTC, PoR published; Bitstamp, minimum 10 USD), with 2FA and Read/Trade keys. (d) A **yearly withdrawal drill** of the minimum (0.00015 BTC or 10 USDC, about 4-8 USD). (e) No Earn, staking or margin collateral on CEX.IO beyond an approved strategy. (f) Agree to act on an L3 alarm within hours. (g) Turn on GitHub push protection and make the test check required on the repository | VEN Q4, R3-R5, R9; GV Q3, R2 (live fees: BTC 0.000075; USDC/USDT 1 USD on cheap chains; never the 0.0005 BTC example); DEP-R6; GOA-R5 (plan the second venue near 1,000 USD) | Gives the L2/L3 ladder somewhere to go; sets the venue cap the gate enforces (V0.14); makes migration a configuration change |
| C7 | **An accountant** (before the account grows or sleeves go live) | Ask three decisive questions first. (1) Is there a loss offset and carry-forward, or is each disposal taxed alone? (2) With about 26-34 disposals a year, median holdings of days and full automation, is the activity investment or business income, and would dropping the BID track and drift trims (to about 7 sells a year) change that? (3) Is there a holding-period exemption or reduced rate, and from when? Then the 10-question list of DEP Q4. Also: permitted lot methods and how to record the choice at sale; the reporting currency and FX source. Answers stay *private* | TAX-R1-R3, R5; DEP-R8-R10; GV Q6 (HIFO about +7% to +16% of after-tax terminal wealth in-sample) | Picks the after-tax row for "better than hold"; sets the lot tag default and the disposal budget; may argue for retiring the BID track or the harvest |
| C8 | **The harvest sleeve** | Keep a small, tagged real budget with a loss budget, move it to shadow, or retire it after the pre-registered test (VD-H5) | VD-H5, R10 (core alone +6.4 points in-sample CAGR, 18 points shallower drawdown at 85 USD) [P]; TAX (BID and sleeve disposals); stage 0 S0-05 | Changes the core's capital, the disposal count and the sleeve controller's budget (T1) |
| C9 | **Deferred product decisions from stage 0** | (a) The two stop buttons (E35): "stop new trades, keep protective orders" vs "stop and flatten". Recommended: both, mapped to REDUCING and HALTED (M3). Until the owner decides, the existing stop button keeps its current meaning (all bot orders cancelled, only the emergency sale goes out), and M3 stays a record only. (b) Is the range buy (bid) additive to V7, or part of its exposure (E11)? It decides the core's sizing base | stage-0 deferred list; `livebot._place` and `HALT_BLOCK` (C) | M3's buttons and `enforce.states=on`; the plan-bounded size rule in M2 needs the E11 answer for the bid sleeve |
| C10 | **Approve thresholds and limits** | (a) The venue ladder and its frozen thresholds (VEN-R1). (b) The 10-point profit score and its thresholds: 0.5-point fidelity, 3 bp cost, central drawdown quantiles, 78 USD capital line (GOA-R2). (c) A drawdown tolerance for the objective. Indicative (roadmap §5): V7ns about −62% in the worst 10% of 3-year paths; dial 0.75 about −49%; dial 0.5 about −35%, executable from about 99-187 USD. (d) A loss budget per real-money sleeve. (e) An owner's loss function for ramp steps (MET-R11) | VEN Q5; GOA Q4; BKS-R4; SIZ-R4 | Activates M9 and T1 budgets, X4's buy freeze and the V0.14 objective |
| C11 | **Infrastructure on the owner's PC** | (a) An external dead-man (`ops.heartbeat_url`, for example a free healthchecks check). (b) An off-machine backup destination (external drive or cloud folder). (c) Keep the collector PC running; some vendor windows roll off (DVOL 1-minute about 186 days). (d) Run the counts-only PC inventory script, with no account data (FWD-R13). (e) Optional: a free FRED API key in `secrets/` for ALFRED vintages | X3; FWD-R2, R6, R10, R13; GV Q5 | Makes X3's dead-man and restore drill work and starts the forward clocks |
| C12 | **Owner-approved live tests** (each a real-account action, each needs a click) | The monthly kill drill (REL-H13: a minimum GTD limit bid 20% below the market, or an ask 20% above it when free USD is below the minimum, with a GTD of at most 5 minutes, sent through the gate as sleeve `drill` with its own approval record, then kill; CEX.IO documents no post-only). Fee-by-order-type tiny orders, only if natural fills are too few (EXE-H8V). One USDC round trip if C is ever considered (VD-H7; GV-H5) | REL-H13; EXE-H8V; VD-H7 | Proves the kill path and the real costs; feeds X8, X4 L2d and C3 |

**Governance reminder (all rows).** Any change that raises risk waits 24 hours and needs an approval record. Lowering risk applies at once. No research finding trades real money without the owner's approval (charter §6).

---

## Appendix. Where the main claims come from (for the Hebrew report)
- **Regulation and incidents (REL addendum, verified 2026-12-16):** SEC Release 34-63241 (15c3-5 text and adopting release) and the Knight order 34-70694, read in full. RTS 6 read in ESMA's final draft (adopted text not opened), with article numbers cross-checked against ESMA's Q&A. MiCA Art. 76 through ESMA's rulebook. Citigroup and Mizuho figures are **not verified** and must stay out of the report.
- **Exchange and vendor designs (PAT addendum):** 45 patent documents opened on Google Patents (status per Google, "not a legal conclusion"). Ideas used here: CME dynamic and dual bands and velocity logic; Madison Tyler headroom; NYSE re-enable cap; Morgan Stanley flow covariance; Fixnetix shadow map; Bull clone check; TT synthetic-order recovery; Coinbase per-account dead-letter ordering; Schwab rules-as-data. Borrow ideas, not claims. Freedom-to-operate is a lawyer's question.
- **Open-source bots (OSS addendum):** NautilusTrader, Freqtrade, Hummingbot and Lean source re-read; the CEX.IO docs page dated 2026-10-26 scanned line by line.
- **CEX.IO venue facts and alarm rates (VEN; reproduced in GV Q3):** the public API and legal pages read 2026-12-16; alarm rates computed on 801 days of `alt_day` bid/ask minutes in which CEX.IO never failed. They are false-alarm rates only; detection power is unknown.
- **Numbers on goals, venues and tax** (GOA, VD, TAX, GV): resampled in-sample history from the frozen engine. They are [P] planning rows, not forecasts.

---

## Review log (2026-12-16)

A design review of Part A found nine serious issues. Each was checked against the bot's public code (read only; nothing in `BTC_Bot_Live/app` was changed) and against the notes. All nine are confirmed and fixed above. No threshold was calibrated, and every new number is a PREREG *default* (A.5).

**Scope note.** The issue list arrived cut off in the middle of issue 9, at "Effect on _".
- The part of issue 9 that was missing (the effect on `_orphan_scan`) was reconstructed from the code and is marked as such below.
- No minor issues were received in round 1. The full list had 30 issues (1-20 serious, 21-30 minor); round 2 below checks all of them.

| # | severity | where | what was wrong (confirmed in) | what changed |
|---|---|---|---|---|
| 1 | serious | M2 check 6, used by checks 5 and 9; against M6 | The projected holding subtracted every open sell, with resting stops at full size. So buy-side checks treated unfilled sells as done: a harvest lot's resting take-profit cancelled the lot out of the projection, a cancelled core sell chase let a buy toward a raised target through, and check 9 let exposure pass the cap while take-profits rested above the market. This contradicted M6, which never subtracts sells. Nautilus reserves quantity only for reduce checks (OSS addendum, line 415 of that note) | Two projections. P_risk (filled + open, unknown and stop buys, no sell credit) drives checks 5, 7, 8 and 9. P_exit (filled − open and stop sells) only sizes exits. Added the invariant Σ resting stop-sells ≤ exchange free BTC (stops lock nothing, OSS-R9). §0.1-3's exit definition uses P_exit. Added M2 test 3 (Hypothesis: resting take-profits, a cancelling sell chase and stops, then a target raise) and mutation 7 "open sells credited in the buy-side projection" |
| 2 | serious | M2 "exits skip checks 2-12" with checks 13 and 15; M8 "May never" | Exits still met check 13 (`G_OPEN_CAP` at 20 orders) and check 15 (`G_ENVELOPE`, `G_NO_APPROVAL`). Pre-V0.11 real-money sleeves have no T4 record until T3's renewal, so their take-profit and exit sells would be denied. M8 forbade a new attempt while the predecessor is unknown, for exits too. S0-10's `lost_hold` holds only buys (`livebot.py` about 2480), so an exit could wait without bound on a lookup lag | Exits skip every check except `G_PAIR` and the physical venue limits. Check 4 applies only precision and the plain minimum to exits, and converts a raw Market exit to a limit IOC. At the 20-order cap the oldest resting risk-adding order is cancelled first. Checks 14 and 15 are risk-adding only. Pre-V0.11 routes on T3's renewal list count as approved until their deadline (M2-15, T3). New M8 rule 2(b): an exit unknown for more than `N_unknown_exit` (default 120 s, as S0-10) gets one forced resend sized from the exchange's free BTC. Over-sale is at most one exit quantity, and it can never exceed the balance, because the venue locks BTC on limit sells. Added mutations "check 15 applied to exits" (M2-8) and "exit waits on an unknown predecessor" (M8-6), plus M2-9 for the open-cap case |
| 3 | serious | §0.1-3(b), §0.3-3, M4 "Under L1" and the exit chase, M10(d) | L1 could delay an exit up to 6 h, while the property demanded a send within 2 steps and the watchdog would page on every L1 episode with a pending exit. The exit IOC was re-sent every step for up to 60 minutes. Each IOC counted in `_kill_check` (12 an hour, sells included: `livebot.py` about 2702-2720), in M5(b) and in M5(c). A crash-day exit could therefore raise a money-rule REDUCING with no automatic resume | L1 never delays exits; it re-prices them as a limit IOC at the reference band. Only risk-adding buys wait, so VEN-H2 is split into a buy arm and a sell arm in PREREG. The exit re-price cadence is once every `N_exit` minutes (default 5), with bound `T_exit` (default 60), so an exit makes at most 1 + `T_exit`/`N_exit` attempts. Exit attempts are excluded from every M5 trigger and from the kill-switch count when `flow_brake` is on, and are counted for reporting only. §0.3-3 now states the time bounds explicitly, and M10(d) uses the same bounds. New §0.3-7: the 2025-10-10 replay with every mechanism on. Mutations M4-5, M4-6, M5-5 and M10-4 |
| 4 | serious | M3 REDUCING causes ("the expectation floor"); C2; B.9 | The expectation floor compares the account value with a bootstrap drawdown curve. Its halt line is 0.523 of the start value at 365 days and 0.438 at 730 (`guard_curve.json`; `livebot.py` about 3680-3690). That makes it a drawdown entry brake: [N] for the core (charter §3) and excluded by this document's own boundary paragraph. As an integrity cause it would stop V7ns's buys after deep falls (MaxDD −65.5%), exactly where V7ns rebuys, and its resume class was undefined | Removed from M3's causes. While M3 is a record it does exactly what stage 0 does, a warning in `warn` mode. Once `states=on` it may block sleeve entries only, never core buys, and never makes a state. Added to B.9 and to C2's explanation, including that `halt_mode` stop or entry already makes it a core entry block today. Mutation M3-7 |
| 5 | serious | M3 switches and transitions; §0.3-1; `.github/workflows/tests.yml` | With `enforce.states` on by default, "orders equal stage 0 while `integrity_mode=warn`" did not hold. (a) Twin → HALTED cancelled all bot buys and let each copy send exits from exchange truth, against S0-11's 30-minute entry block. (b) The owner's existing stop (a manual halt in `HALT_BLOCK`, which lets only `liq` through: `livebot._place`) would have become HALTED with exits, a change still waiting on E35/C9(a). (c) "Books unreadable → HALTED with exchange-truth exits" could sell the manual lot, while S0-17 starts with a manual stop and real money off (`_load_gens`). (d) CI forces `BOT_HALT_MODE: stop`, so the owner's `warn` path was never what the equivalence tests ran | `enforce.states` ships as `shadow`, a record only, until C2 and C9(a). `integrity_mode` becomes `stage0` (the owner's `halt_mode` decides) or `reducing`, and every automatic REDUCING and HALTED transition is gated on it and on the cause's own switch. Twin keeps S0-11's rules: REDUCING, exits from this copy's own books, never HALTED. The existing stop maps to a STOPPED (owner) state with its current meaning. Unreadable books keep S0-17 with no strategy exit. HALTED (and X7 S3) size exits from the books' core holding, never from exchange truth alone. Off- and shadow-equivalence run under `halt_mode` warn, entry and stop. A.5 B2, A.6, C2 and C9 updated. Mutations M3-6, M3-8 and M3-9 |
| 6 | serious | M6 rules; `risk.py` DEF (`max_btc_exposure_pct=100.`); `frozen/reverse_bot_v6.py:81` and `reverse_bot_v7.py:103` (E5 ≤ 1.01) | H defaulted to the 100% cap, and V7ns targets reach 100%. At 85 USD one lot is 15-30% of equity, so "exposure + open buys ≥ H − max_single_order" held whenever V7ns was above about 70-85%. That meant a money-rule REDUCING with no automatic resume, and cancelled core buys, through every bull phase. A spot account cannot pass 100%, so this headroom protected nothing | Headroom applies only to caps below the physical spot limit: owner caps, the venue cap and sleeve budgets. The guardian acts only when exposure is also more than 1 lot above plan-explained exposure (the V7ns target after the envelope and caps, plus approved sleeves within budget). The PAT-H10V ≤ 4 escalations a year test runs with the default 100% cap at 85, 250 and 1,000 USD, and with an owner cap. Mutations M6-4 and M6-5 |
| 7 | serious | M5(b); `livebot._chases` (about 3923-3992); S0-07's note ("one chase could use 11 of 30", `livebot.py` about 2103) | Each chase child is a new order for the remaining quantity after a cancel. So "Σ quantity sent ≤ intended + 1 lot" broke at the second re-price, and the 10-minute notional rule broke on the chase's own 5 IOC tries. The child count is 1 + 6 + hourly re-prices to `chase_max_hours` (4; `exec_auto` can change it) + up to 5 IOC tries + `_core_retry`, slices and post-only re-sends, more than k = 8. `G_CONSERVATION` would therefore have denied the core's own IOC fallback, and a daily-target replay would not have shown it | Conservation counts filled + live remaining (unknown at full size), excluding confirmed-cancelled or expired quantity, and the 10-minute rule does the same. k ≥ 1 + 6 + ceil((wait_h·60 − 90)/60) + 5 + retries + slices + re-sends (at least 15 at the defaults), or the p99.9 child count from `orders_life.jsonl` if larger, fixed in PREREG. M2 (test 6) and M5 acceptance run on a `ReplayVenue` minute replay of the real chase. Mutation M5-4 |
| 8 | serious | M5(c); M3 REDUCING cancelling resting buys | The turnover cap was a pure ratio (m = 2) with no additive floor, and it counted orders, not decisions. On a day with no V7ns change any exit, re-price or ladder re-placement gave an unbounded ratio and an owner-only REDUCING. There was also a cascade: a data-integrity REDUCING cancelled the harvest ladder and core resting buys, the automatic resume re-placed them, and the re-placements fed the kill switch and turnover. A self-clearing data episode could thus escalate into a money-rule REDUCING | Turnover is measured in notional and decisions, with cap m × explained + k_lots × lot. Re-placements after a guard-caused cancel and exit attempts are excluded from (c) and (d). REDUCING splits into two kinds: a data-integrity REDUCING holds new sends but keeps resting non-marketable buys inside the collar by a fresh reference, while a money-rule REDUCING cancels them as before. The cascade scenario and a quiet-day case are added to `tests/test_v011_flow.py`. Mutations M5-6 and M5-7 |
| 9 | serious | M8 rule 1; `_cid_time` (`livebot.py` about 3788), `_twin_of`/`_twin_fresh` (about 3848-3893), `_orphan_scan` (about 2877-2900), `_own_stale` | The intent id put the decision time into the 13 digits that `_cid_time`'s pattern `^bl[a-z]{2}(\d{13})\d{2,}$` parses as the send time. M8 said the cid-time readers would "read the record instead", but the other copy's orders and orphans have no record in this copy's books by definition. In `_twin_of`, a twin's re-price child hours into its chase read as older than this copy's start + slack, so `_own_stale` cancelled it as a leftover. `_twin_fresh` never refreshed, so S0-11's entry block lapsed after 30 minutes while the other copy still bought: the double buys came back. In `_orphan_scan` (*reconstructed from the code; the issue text was cut off here*), a child sent inside the scan window [last write − 120 s, the stop] whose chase began earlier falls outside it. Its fill is never booked, and the balance check fires | The cid keeps the **send time** in the 13-digit slot, followed by a 4-digit intent digest and a 2-digit epoch (23 characters; the existing pattern still parses it). The deterministic intent id lives in the WAL record with every attempt's cid, so restarts re-derive the intent, not the cid. Correctness never rests on venue de-dup. New M8 tests cover a twin's late re-price child, an orphan of an early-started chase, and restart re-derivation. Mutations M8-2 (decision time in the slot) and M8-5 (random intent id). D1's cid pattern is widened to 15 or more digits |

### Round 2 (2026-12-16): the full list, and one issue from the coordinator

**Scope.** Round 2 read the full issue list: 30 items, 1-20 serious and 21-30 minor. It checked the whole document against every item, the nine fixed in round 1 included, and added issue 31 from the coordinator.
- Code facts were re-read in `BTC_Bot_Live/app` (read only; nothing changed there) at about 14:55 UTC. Stage 0 was being merged during the read: S0-03, S0-04 and S0-08 had landed since the review. So the stage-0 status in the header and in A.5 is dated, and A.5 asks for a re-read at every batch start.
- No safeguard was weakened to close an issue. Some fixes narrow what a check denies or how long a block lasts. Each narrowing removes a denial of something stage 0 does on purpose, or of a normal event, keeps the fail-closed path for a real fault, and has its reason written at the fix:
  - check 2 no longer requires lessons, alloc or on-chain age for the core (stage 0's own rules: S0-14, S0-15, S0-20);
  - check 4 uses stage 0's × 1.02 sizing margin instead of × 1.10;
  - the collar bounds an order's price only on the side that can fill at a bad price, as M4's "May never" already implied;
  - L1c (a wide spread alone) keeps marketable orders inside the collar instead of holding them, as VEN Q5's evidence says;
  - a flow brake during API degradation still fires, but resumes under M3's cap once the API and the ratio are normal;
  - a check whose provider is not built yet is `n/a` (only in shadow; once the provider exists, its missing input denies);
  - across a restart, holds expire and EWMAs decay exactly as without the crash (owner blocks never do);
  - S3 warns instead of halting until the owner attests a BTC-and-USD-only account.
- Where an issue offered two fixes, the stricter one was taken, or both.
- No hypothesis test or calibration was run. Every new number is a PREREG default, marked [?].

| # | severity | round | outcome | what changed, or why rejected |
|---|---|---|---|---|
| 1 | serious | 1 | fixed; re-checked, still fixed | P_risk and P_exit, the stop-sell invariant, M2 test 3 and mutation M2-7 are in place and agree with M6. The invariant's "free BTC" already holds the stops' own quantity, because CEX.IO stops lock nothing: that is the issue's "free BTC + their own quantity" |
| 2 | serious | 1 | fixed; re-checked, still fixed | Round 2 adds that M9's rule 1 honours the same renewal list (issue 12) |
| 3 | serious | 1 | fixed; re-checked, still fixed | Round 2 narrows "L1" to L1a/L1b wherever it holds orders (issue 23); no level delays an exit |
| 4 | serious | 1 | fixed; re-checked, still fixed | M3, B.9 and C2 agree |
| 5 | serious | 1 | fixed; re-checked, still fixed | Round 2 adds that M7's `guard_fallback` is also only a record while M3 is (issue 16) |
| 6 | serious | 1 | fixed; re-checked, still fixed | — |
| 7 | serious | 1 | fixed; re-checked, still fixed | — |
| 8 | serious | 1 | fixed; re-checked, still fixed | L1c no longer makes a REDUCING at all (issue 23), which removes one more cascade source |
| 9 | serious | 1 | fixed; re-checked, still fixed; one suggested part rejected | Re-checked against `_cid_time`, `_twin_of`, `_orphan_scan` and `_own_stale` (C). Round 1 removed the cause differently from the suggestion: the 13-digit slot holds the send time, so the stage-0 readers parse the right time for orders of both copies, and the intent id lives in the WAL record. **Rejected:** an id layout the old pattern cannot match. It would push every stage-0 reader to the exchange's create-time fallback and change stage 0's behaviour for every order, with no gain once the slot holds the send time. D1's pattern was widened (issue 29) |
| 10 | serious | 2 | fixed | M2: one sender, `LiveBot._send`, calls the gate. The three direct send sites (`test_connection`, `test_order_types`, `_verify_run`, C) and the drill move onto it as sleeves `test` and `drill`. D7 contract, M2 test 10 (an AST scan of send sites), mutation M2-10. M4's order band was made one-sided, which the far-from-market test and drill orders need |
| 11 | serious | 2 | fixed | M2 check 13: the points are per key and shared by every process (`guardian.py` reads the same key file, C). Per-process shares in `policy.LIMITS`, enforced through a shared per-minute counter file; preferred, a guardian-only key (new C1(k)). M6 polls inside its share. M2 test 14, mutation M2-14 |
| 12 | serious | 2 | fixed | M9: V7ns is defined after `wait_oc` and `oc_hold` (`live_plan_one`, C). The fallback is F = min(V7ns, every active reduce-only constraint); only lessons on the core stay excluded. The envelope never steps the target up by more than 1 lot a day by its own action without approval. T3's renewal list (owner entries from the governance and consent logs) is built in B1 and honoured by M9 rule 1; without it M9 runs in shadow. New tests; mutations M9-4 to M9-6 |
| 13 | serious | 2 | fixed | M2: a sub-switch per check, and `n/a` when a provider or stage-0 item is not deployed. That is decided from the registry and the build, never from the value: a deployed provider's None still denies (§0.1-2 says so). M2 test 11, mutation M2-11. A minimal phone outbox moves into B2; X2's PREREG-hash check and trial counting move into B1 |
| 14 | serious | 2 | fixed | Header and A.5: a dated stage-0 dependency table (mechanism, items, merged or not, what happens until then). Each batch waits for its own items; no mechanism that can deny an entry leaves shadow before all of stage 0 is merged. Fixtures are re-recorded after every stage-0 merge, and D7's counts are taken per batch (127/61, then 138/65, then about 141 by grep). Text naming unmerged functions now says so (M2 checks 2 and 8, M6, M10, X1, A.6) |
| 15 | serious | 2 | fixed | M2 check 2: the core needs dq, risk and state only (S0-13); sleeves use S0-15's verdict; on-chain staleness is S0-14's hold. M10(a) and (b) build on S0-09's `usd_drift`. M2 test 12, mutation M2-12 |
| 16 | serious | 2 | fixed | M7 rewritten. Guard state is a section of each account's `state.json`, written in S0-17's and S0-01's single durable write. A fallback generation replays T4's journal (now fsync'd for those lines) and adds `guard_fallback` (owner resume). A missing section on the first V0.11 start initialises. The guardian and the engine append to their own demands files; only the executor writes `state.json`. Decay and expiry follow elapsed time; owner blocks never decay. §0.3-5 restated; new tests; mutations M7-4 to M7-7 |
| 17 | serious | 2 | fixed | T4: the manifest is the code, `frozen/` and a listed policy-relevant config subset. Owner-UI config writes create the approval in the same atomic step (24-hour wait if risk-raising). Upgrades and restores show a diff and ask for one approval, with real money off until then. Tests for a page change, an upgrade and a restore; mutation T4-3 |
| 18 | serious | 2 | fixed | X3(b)-(c): a per-decision tracking SLI with an alert on each miss; minute tracking and bar freshness go to the digest, with targets from `orders_life.jsonl` and the Bitstamp gap history; a burn-rate page needs at least 3 bad events; the lists of what pages and what goes to the digest are written; digest and page bounds are separate. M2's switch: rate bounds from the replay, and forward shadow of at least 14 days **and** `N_shadow` core decisions. S3's 30 days now count only on an attested account (issue 20) |
| 19 | serious | 2 | fixed | M3: `N_resume` (default 2) and `T_clear` (15 minutes) are marked [?] as PAT-H10V's proposal; the patent gives no number. PREREG fixes them from the measured episode distribution, so a normal day passes the cap at most about once a year; a value above 2 needs the owner's approval. The restart budget is marked [?] (OTP's default is 1 in 5 s). C2 updated |
| 20 | serious | 2 | fixed | X7 S3 acts only on an account the owner attested as BTC and USD only (C1(f)). Before that it warns: the first activity in a new asset or pair raises an immediate alert, and later activity the owner confirmed goes to the digest. At enablement the existing foreign holdings go on an allow-list. `own_capital` and `keep_external` cited (C). New test; mutation X7-3; A.6 and B5's exit criterion updated |
| 21 | minor | 2 | fixed | M2 check 9 converts caps to USD at the reference and ignores unset (0) values, as `risk.py` does; `max_equity_usd` is planning capital, not an exposure cap. Check 4 reuses `_fit_min` and the × 1.02 margin. Check 8 is `one_free_usd`, which does not subtract held buys twice. M2 test 13, mutation M2-13 |
| 22 | minor | 2 | fixed | M2 check 5: the explained quantity per sleeve (core, bid with E11, harvest ladder, swing). Sleeves not yet defined are `n/a` there and bounded by checks 7-9. Manual, test and drill orders have no plan quantity or sleeve budget, so checks 5 and 7 do not apply to them; every other check does, test and drill orders are capped at about 1.1 × the exchange minimum, and each needs the owner's click (an approval record for check 15) |
| 23 | minor | 2 | fixed | M4 and X4: per-level actions from VEN Q5 (L1c: marketable orders within the collar and a logged incident, no REDUCING). A collar false alarm excludes true stale or offset minutes. Mutation M4-4 asserts the exact 12/5/2 counts |
| 24 | minor | 2 | fixed | M5(a): during `_api_fail`'s pause, or in a window with 429s or timeouts, a brake is data-integrity; it becomes money-rule if the ratio stays high after the API recovers. (b) and (c) stay money-rule. The false-brake test injects API-degradation episodes; mutation M5-8 |
| 25 | minor | 2 | fixed | M6: the guardian acts only after the executor's `_booted` stamp plus a grace, and each piece of evidence has one owner of the action. Restart test; mutation M6-6 |
| 26 | minor | 2 | fixed | M8 and A.6: each lookup delay is a gap-ledger record, `G_LOOKUP_WAIT`, and the lookups count in the points budget; the switch is classed "delays, never adds". The issue's other option, shadow first, was not taken: a resend without the lookup is the duplicate-exposure class the switch closes |
| 27 | minor | 2 | fixed | X8 and C12: a GTD limit bid 20% below the market with a GTD of at most 5 minutes, through the gate as sleeve `drill` with its own approval record; no post-only |
| 28 | minor | 2 | fixed | B.4: the Kelly governor applies to sleeves and approved deviations only; safe-f is a static owner-approved dial, never recomputed from trailing volatility. B.9 lists both on the core |
| 29 | minor | 1 and 2 | fixed | Round 1 widened D1's id pattern to 15 or more digits (M8's ids have 19). Round 2 extends the report-only scan to code comments, docstrings and the package's `.txt` files |
| 30 | minor | 2 | fixed | C3 shows the venue-loss term as two scenarios (offshore 1.5, Corp-US type 0.6) and points to C4(a). Summary item 9 and B.7 no longer read as naming the serving entity |
| 31 | serious (added by the coordinator) | 2 | fixed | New D9. `run_all.py` and `mutate.py` get a per-run temporary root through `TMPDIR`, removed at exit, with stale roots swept at start and a disk floor. `tools/ci/tmpleak.py` fails CI on any entry left outside the root, and locally cleans only its own root and reports the rest. D6 requires it, B1 ships it, and Summary item 4 lists it. Evidence: 90 of 117 test files call `mkdtemp()` (249 calls, no `TemporaryDirectory`), and `mutate.py` runs the suite 132 times in copies (C) |

### Round 3 (2026-12-16): the re-review

**Scope.** The re-review sent 15 open issues: 3 serious (two reopen round-2 fixes by another route, one is new) and 12 minor residuals. All 15 were checked against the code (read only; nothing in `BTC_Bot_Live/app` was changed) and against the document, and all 15 are fixed above. None was rejected.
- Code facts re-read for this round (C): `HALT_BLOCK = ('manual', 'balance', 'unknown', 'twin')` and `_place`'s halt, orderly-exit and pause lines (`livebot.py` about 113 and 2175-2187; only `liq` passes the halts, and only `force` orders, the emergency sale and the owner's manual orders, pass a pause); the pauses `feed`, `plan`, `dq`, `price`, `api`, `daycap` (about 2203, 2843, 3716-3749); `RealVenue.place` calling `api.new_order` (about 270 and 276) and `CexAPI.new_order` calling itself (`cexapi.py` about 408); `set_mode('live')` starting `test_connection(trade=True)` (about 1003) after the `live_on` consent (about 910); the test's sell-at-twice-the-price fallback and its note of eight failures in a row (about 1636-1640); `upgrade.auto_continue` keeping real money live (`live_kept=True`); `research_V0.11/PREREG.md` written at 15:09 UTC.
- No safeguard was weakened. Three changes narrow a hold, each in the direction stage 0 already takes: pauses stop holding exits only once the collar re-prices them; an unapproved upgrade holds risk-adding orders instead of all real money (stage 0's `auto_continue` keeps real money live); the decision SLI pages less while the owner has chosen to stop. Two changes add a denial or a cap that never touches a true exit: `G_SIDE` for wrong-direction sells, and the bot's free BTC as an exit cap.
- No hypothesis test or calibration was run. Every new number is a PREREG default, marked [?].

| # | severity | outcome | what changed |
|---|---|---|---|
| 1 | serious | fixed | M2 check 1 now holds stage 0's own `_place` lines for every order, exits included, exactly as stage 0 applies them, for as long as M3 leaves the cause to the stage-0 path: the owner's stop until C9(a) and `states=on`; the other `HALT_BLOCK` kinds and the orderly exit while `states` is not `on` or `integrity_mode=stage0`; the pauses until `enforce.collar=on`, after which an exit under a pause goes as a limit IOC at the reference bound. M2's preamble, "Where it lives" (`on` mode: the lines are check 1's inputs), "May never", §0.1-3, §0.3-3, M3 (pauses as data-integrity causes; `balance` and `unknown` mapped to a money-rule REDUCING with exits capped by the bot's free BTC under `integrity_mode=reducing`), M4's switch and A.6 updated. New M2 test 15 (gate `on`, M3 and the collar in `shadow`, each `HALT_BLOCK` kind and each pause under each `halt_mode`: orders equal stage 0; with the collar `on`, an exit under a `price` pause goes within 2 steps) and mutations M2-15 ("exits skip check 1 under STOPPED") and M2-16 ("a pause stops holding exits while the collar is in shadow"). B2's exit criterion includes test 15 |
| 2 | serious | fixed | T4: the upgrade and restore approval wait follows `enforce.manifest_guard`. In `shadow` (the default) nothing is held and a `would_wait` record is written. When `on`, the account is REDUCING `manifest_pending`: risk-adding orders are denied `G_MANIFEST`, exits and protective orders continue, real money is never turned off by the guard. S0-17's own rule stays for restores only. A bootstrap records the running manifest at the first V0.11 start (a stage-0 config has no `enforce` section, so the guard is in `shadow` there). M2 check 2's manifest part follows the guard's switch, not the gate's. M3 says a pending approval is never HALTED or real money off; `manifest_pending` ends with the approval. New T4 test (a V0.11 upgrade from a stage-0 folder trades exactly as stage 0 with the guard in `shadow`) and mutation T4-4. A.6 updated. This keeps M7's first-start test and B1's "no behaviour change" true |
| 3 | serious | fixed | §0.1-3 and M2: a sell is classified by direction first. It is an exit only if it moves its sleeve toward the plan's target (core: P_exit above the target, at most 1 lot + rounding past it) or is a take-profit, stop or close of an existing lot. Owner actions and test or drill sells are separate classes. Every other sell is denied `G_SIDE` and alerts. M5 notes that such sells are not exit attempts, so a sell-then-buy-back loop cannot hide in the exit exclusion. Test 5's sign flip now runs in both directions; new test 16 and mutation M2-17 ("a sell away from the target is classed as an exit"), which the sign-flip part of test 5 must catch |
| 4 | minor | fixed | M6: `max_equity_usd` dropped from H, with the reason. Plan-explained exposure adds the books' manual lot and the owner's attested external BTC, which §0.1-3 now defines (an owner-entered, dated, private value). New test (a manual lot and, separately, attested external BTC under an 80% cap: no REDUCING) and mutation M6-7 |
| 5 | minor | fixed | M2 check 13: shares are executor ≤ 110, guardian ≤ 30, engine and page ≤ 10, 150 in all. Who may draw on the 25-point reserve is stated once: cancels and cancel-all from any process, and an exit only for the cancel-then-send at the open-order cap. The contradicting "Exits may use the reserve" line is removed |
| 6 | minor | fixed | M2 "Where it lives", test 10 and D7(a) name the allowed chain: callers → `LiveBot._send` → a venue's `place` → `RealVenue.place` → `api.new_order`, plus `CexAPI.new_order`'s own stop-type retry. Any call outside that chain fails; the research simulators' `place` is not a venue |
| 7 | minor | fixed | M4's pass criterion counts only the side that can hurt (a buy above the reference, a sell below, a ×10 buy, a ÷10 sell) toward the 99% bound. Offsets on the other side are checked to be allowed and count neither as detections nor as false alarms |
| 8 | minor | fixed | Both suggested routes taken. Check 2's freshness part (from the plan's own time stamp, which stage 0's `plan` pause already reads) is deployed with the gate in B2, and its manifest part follows `enforce.manifest_guard`; only the parts verdicts wait for S0-13 and S0-15. The core's explained quantity is the plan's core target until M9 exists. B2's 99% bound is scored on the faults whose catching checks are deployed in B2, listed by check; duplicates only intent ids catch are scored in B4. A.5's dependency row updated |
| 9 | minor | fixed | M2 check 5: the owner's switch to real money (`set_mode('live')`, behind the `live_on` consent) writes the one-time approval for the Trade-permission test it starts by itself. The test keeps the 1.1 × minimum cap and every other check |
| 10 | minor | fixed | M3: `states=on` always removes the expectation floor from the core, `integrity_mode=stage0` included. The equivalence test carves out exactly that difference (core buys in `entry` and `stop` mode), so the two tests agree |
| 11 | minor | fixed | M2 check 15: `G_NO_APPROVAL` applies to sleeves and approved deviations only. T1 and T3: the core at the floor F rests on the live-mode consent, needs no other record, is never on the renewal list (the `live_on` consent is not a route entry) and is never demoted for lack of one. New T3 test: 30 days with no renewal, the core still trades and only unrenewed sleeves are demoted |
| 12 | minor | fixed | M8 rule 2(b): the forced resend is sized min(the remaining quantity, P_exit without the unknown predecessor, the bot's free BTC from a balance read taken after the predecessor was sent). The bot's free BTC leaves out the manual lot and the attested external BTC, counting BTC the owner's own orders lock only once (§0.1-3). The same cap now sizes every exit, M3's HALTED and X7's S3 exits. Test updated (a lost attempt that in fact filled never sells the manual lot); mutation M8-7. M2 test 17 and mutation M2-18 check the cap |
| 13 | minor | fixed | M10(d) and X3(b)-(c): the decision SLI is suspended while the owner's stop is on (STOPPED or the orderly exit) or real money is off (mode `off` or `shadow`); its misses go to the digest. New X3 test: 30 days of each produce no decision page |
| 14 | minor | fixed | X8 and C12: when free USD is below the minimum, the drill order is a minimum GTD ask 20% above the market from the bot's free BTC, mirroring the Trade-permission test's own fallback. Only if neither side reaches the minimum does the drill wait, retried daily within its month. M4's examples and X8's "May never" name both sides; new mutation X8-2 |
| 15 | minor | fixed | (a) The header now says `PREREG.md` exists (15:09 UTC), which calibration tests it already holds, and that this document's added parameters go in before its commit or as a dated amendment; A.5 points there. (b) A.5's rule reads "nothing that can deny an entry leaves `shadow` before all of stage 0 is merged", and names what ships `on` in its batch (records, M7, M8's lookup). (c) Summary item 7, M2's switch, A.5's gate and schedule, and A.6 state that `N_shadow` = 30 at 2-5 decisions per 14 days is about 3-7 months, so the gate stays in shadow past V0.11's release. (d) M7: demands carry a TTL the raiser refreshes. A data-integrity cause clears when the refreshes stop while the raiser's job is alive; a stale raiser keeps the demand and alerts; money-rule demands never clear by TTL. New test and mutation M7-8 |
