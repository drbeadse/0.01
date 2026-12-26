# V0.13: build plan for the four improvements

Draft of 2026-12-25 (UTC). It belongs to `PREREG3_draft.md` (below "P3") and rests on the three designs `design_lab.md`, `design_lost.md`, `design_gate.md` with all 28 corrections of `settled.json`. Where a design and P3 differ, **P3 binds**. Paths are relative to `BTC_Bot_Live/`. Test ids: "LAB 12", "LOST F7", "GATE E3" are the numbers in the designs' own test lists; "N…" are new and come from the settlement.

## 1. Frame

- For the bot's version **after** V0.11. Nothing of this goes into V0.11, and V0.11's date does not move.
- Nothing here sends, changes or cancels an order. No new switch has a value `on`. The one value `on` that is mentioned, `enforce.late_target`, exists already and changes only by the owner's click plus 24 hours.
- No new request to the exchange.
- Every switch is `off` at the first install. The measuring batch (B6) turns them to `shadow`. This differs from the designs, which had `shadow` as default (settled issue 26).
- The module `app/lostacct.py`, the module `app/execlab.py` and the new functions in `app/hvgate.py` import no exchange, no key reader and no executor. A test fails the build if they do.
- Line counts below are estimates from the size of similar modules (`app/twins.py` 548 lines, `app/hvgate.py` 448, `app/goalcards.py` 149, `app/monitors.py` 314; test files 384 to 918 lines).

## 2. Order

| batch | what | needs first | code, lines | tests, lines |
|---|---|---|---|---|
| B0 | step 0 counter; proof that the wait no longer changes by itself; two fields in the order log | V0.11 delivered and installed | 150 | 200 |
| B1 | switches, common load budget, register families | B0's code | 150 | 200 |
| B2 | execution lab | B1; the recorder's files | 700 | 700 |
| B3 | lost-money account | B1; the twin feed as a pattern | 850 | 900 |
| B4 | updating gate and the daily row | B1; the trio of H61 | 450 | 600 |
| B5 | pages, cards, weekly text, proposals | B2, B3, B4 | 450 | 350 |
| B6 | independent check, install with everything `off`, measure, seven days | B5; the owner's install | 50 | 100 |
| B7 | P3 hashed, records start | B6 passed; the owner's decisions W1, W3, W8 | 20 | 50 |

B2, B3 and B4 touch different files, except one call each in `app/livebot.py` and `app/engine.py`. They can be built side by side in separate worktrees and joined one after the other. In all about 2,800 lines of code and 3,100 lines of tests.

**What each batch needs from V0.11 stage 2**

| part of V0.11 | state seen on 2026-12-25 00:28 UTC (tree not trusted) | used by |
|---|---|---|
| the repair of `exec_apply` and `execlearn.events_from_v7` | **not in the tree**: `app/engine.py` l.3776-3788 still sets the live wait, `execlearn.py` l.43-49 still places decisions one day late | B0, B2 |
| twin layer S2E: `twins.py`, the feed copy `LiveBot.twin_feed`, `own_add`, `own_through` | in the tree | B2 (shared rows of real orders), B3 (pattern of the feed) |
| goal cards S2F: `goalcards._card` | in the tree, "checkpoint, before its independent check" | B5 |
| recorder and daily book rows S2D: `recorder.py`, `venueagg.py`, retention | in the tree | B2 |
| `policy.py` enforce registry, `gapaudit.GATES` with one layer for each code, `_core_sized` | in the tree | B1, B3 |
| health queue: `health.RESEARCH`, `health.checkpoint`, `JOBS.thread` | in the tree | B2, B3 |
| `monitors.HarmE`, `seqtest.judge`, `loop.RULES_L4` | in the tree | B4 (display and U1) |
| late target shadow: `livebot._late_target`, event `late_target_would` | in the tree | B3 |

If V0.11's final check changes one of these, the batch that uses it is re-read first.

---

## 3. B0: step 0 and two small preconditions

**B0-1. Read-only counter** `tools/v13_step0.py`. The owner runs it with one click (`CHECK_V13.cmd`), or it runs once at the first start. It prints **counts and dates only**, no amount, no price, no order id:

1. first day of CEX.IO book and trade files; valid hours a day by P3's definition; holes over 5 minutes and over 12 hours;
2. finished resting orders of the bot: within 2 ticks of the best price and further away; filled and not; how many different decisions;
3. for each decision: which core was in force, which wait was in force;
4. days with a daily target, and the delay after 00:05 UTC in minutes;
5. minutes after 00:05 at which the day's own on-chain value was first in a plan;
6. the trio: start, days with a value, number of closures of the price line, restarts;
7. taker fee measured: yes or no.

**B0-2. The wait does not change by itself.** Test: `exec_apply` with a study result of t = −5 leaves the wait, the state file and the orders unchanged and writes a proposal; `events_from_v7` gives D 00:05 and not D+1. If V0.11 already has this, only the test is added.

**B0-3. Order log.** `orders_life.jsonl` gets two fields on each "sent" line: the wait in force and the name of the core in force. No order changes.

**Faults that must be caught**

- N1: the counter prints an amount, a price, an id or a folder name → the text scan fails.
- N2: `exec_apply` changes the wait → fails (LAB 36).
- N3: a "sent" line without the two fields → fails; an old line without them is read without an error.

**If the counts are small:** the table K6 to K8 of P3 says what happens. No batch waits for a certain number of orders.

## 4. B1: switches, budget, register

**`app/policy.py`**

| switch | values | first default |
|---|---|---|
| `enforce.exec_lab` | off, shadow | off |
| `enforce.lost_account` | off, shadow | off |
| `live.safety.hv_updating_gate` | off, shadow | off |
| parameters `lost.bar_bp` 3, `lost.window_d` 182, `lost.light_d` 28, `lost.episodes` 2, `lost.day_bp` 2, `lost.day_usd` 0.05, `lost.sum_bp` 10 | fixed numbers; part of the record key | |
| `v13.budget_ms` 1.0, `v13.budget_steps` 1000 | | |

**`app/shadowload.py`** (new, about 80 lines). `Budget.run(name, fn)` measures each new part inside a money step and adds the parts up. At the end of 1,000 steps: 99th percentile of the **sum** over 1 ms → all new parts off for the UTC day, one line on the health page. A part that throws is off for the day. It never waits and never takes a lock. The existing twins and the trio are measured beside it, but only the new parts are switched off.

**`app/trials.py` / the bot's register.** Families `lost` and `harvest_gate_u`. `trials.count('harvest_gate')` stays the same to the digit.

**`tools/ci/rules.toml`.** `[prereg] folders`: add `research_V0.13` (and `research_V0.12` if it is still missing). `tools/ci/switchcov.py` demands a test with an off and an on value for each new switch: the tests carry `off` and `shadow`.

**Faults**

- N4: three parts of 0.4 ms each: the sum is over the budget, all go off. A test that looks at each part alone would pass; this one must fail it.
- N5: the value `on` by page, by API and by file → refused for all three switches (GATE F17).
- N6: with all three `off`: orders, state file and API calls are byte for byte those of the version before, on a recorded day (LOST E13, GATE E7, LAB 35).

## 5. B2: the execution lab

**`app/execlab.py`** (new, pure functions over closed files)

| function | what |
|---|---|
| `RULE`, `key()` | every number of P3 "LAB", today's parameters (wait, step, order life, quote policy, state table and its switch), and the hash |
| `load_day(home, day)` | book and trade rows of day D and the first 4 hours of D+1; marks holes, frozen stamps, double seconds |
| `place(policy, side, …)` | the six price rules. `today` copies `livebot._chases`; `inside_peg` copies `livebot._quote_alt`, with the one-tick case |
| `judge_main`, `judge_kind`, `judge_hard` | the three fill judges |
| `hour(…)` | one hour: both sides, six rules, three judges, both fees, the 8 distance numbers, share under the cap, one-tick share, the drift replay on the four paths |
| `day_rows`, `day_value`, `valid` | the valid hour, the valid day, the average |
| `own_orders(…)` | LAB-J: the bot's real resting orders through the three judges, split at 2 ticks, with the number of different decisions |
| `orders_per_hour(…)` | orders the bot really sent, plus what `r5` or `inside_peg` would have added |
| `lrv`, `look(rows, day)` | the fixed-b error; the outcome order of P3; at most eleven looks |
| `view(rows, day)` | what the page may show between looks: counts, coverage, LAB-J, the blinded scatter |

**`app/engine.py`:** job `exec_lab` with `JOBS.thread`, once a day after midnight, at most three days of backlog, oldest first. **`app/health.py`:** the name in `RESEARCH`. `health.checkpoint` is called after each hour **and inside each hour, after each rule** (settled issue 26).

**Files:** `data/record_agg/execlab/YYYY-MM.csv.gz` for market rows (about 6 MB a year, estimate). Everything that shows the bot's own orders goes to the account's folder.

**Tests:** LAB 1 to 36 of the design, with these changes and additions

- LAB 2: also with a spread of exactly one tick: the price is the best price and no cap acts.
- LAB 11: on the seeds of `settle_sim/s2_lab.py`: at a scatter of 3 bp a true 5 bp ends as "cheaper" by 84 days in at least 80%; a true 0 ends as "cheaper" in at most 2.5%.
- LAB 28: 29 orders at the best price, **or 300 far orders and none at the best price**, or 30 orders from 5 decisions → no proposal.
- N7: "no difference" with five series inside ±2 bp and one outside → not this outcome. At the last look → "depends on the judge".
- N8: "cheaper" with t = −5.2 and a plain t of −3.6 → no.
- N9: a twelfth look → refused.
- N10: the state table or its switch changes → the record closes. An hour in the state "turbulent" with enforcement on carries the mark.
- N11: an hour with 9 real orders plus 4 of `r5` → counted as passed 12, no card for `r5`.
- N12: the fourth path equals 0.9 × plain + 0.1 × ten times the centre path, to the last digit.
- N13: a money step that begins in the middle of an hour of replay: the job stops at its next checkpoint, within 1 second (LAB 32 measured only between hours).
- N14: a mutation run over the sign, the side, the fee and the 5-second rule leaves no survivor.

**Risks**

| risk | answer |
|---|---|
| the replay slows the money step, same Python process | one low-priority job, checkpoints inside the hour, no compiled code that holds the interpreter; at most 3 days a run |
| the copy of the live rule drifts away from the live rule | LAB 1 and 2 compare against the real functions on 200 random books at every build |
| wild days are missing because the computer or the feed failed then | the page shows the size forecast of the lost days beside the kept ones |

## 6. B3: the lost-money account

**`app/lostacct.py`** (new, standard library only, whole numbers inside)

| function | what |
|---|---|
| `Feed` | a small copy per live step, in memory, no lock; a full queue drops the oldest and counts it |
| `rows` | writes a row when something other than the price changed, and every 5 minutes |
| `fills(day)` | the fills from the journal and `orders_life`, **not from the feed** (settled 6) |
| `paper(day)` | the paper core: own share from day to day, looks at 00:05 and at every look of the real core, hourly without one, 2% band; the day's own value set when known (settled 2, 3) |
| `rungs`, `split` | the ladder and the six rules; the interval cut at a fill with the middle of the book (settled 4) |
| `books(day)` | balance change less order log. A second function that never calls `split` (settled 7) |
| `clock(day)` | due, taken, arrived, reason |
| `close_day` | closes, seals after 3 days, chain of hashes |
| `light`, `bars` | the 28-day light with fixed limits; LOST-A and LOST-B over 182 days |
| `view`, `text` | page and message |

**`app/livebot.py`:** one call after `twin_feed`, inside `try`. `_core_sized` keeps its record also when only this account needs it. One line stores the moment at which a plan first carries the day's own value. **`app/engine.py`:** drain job every 60 seconds; `close_day` beside `attrib_daily`; `/api/lost`. After a restart: the frozen engine's targets for the days that were off, from the bars, marked.

**`app/attrib.py`:** `worst`, `worst_he` and the words "הכי יקר" leave `text()`, the weekly report and the page. The table against V7 stays. Late `fee` rows of the journal are counted.

**Files:** `<account folder>/lost/`: rows, days, view. About 50 MB a year before packing (estimate); hard stop at 1 MB a day.

**Tests:** LOST E1 to E14 and F1 to F29 of the design, with these changes and additions

- E1 compares the sum of the rows with the total **and** `books` with the second function.
- E5: 0 at the moment of a deposit. The example (1,000, target 50%, 400 more at −2.5% of a fall to −5%) gives −5.13 in the normal rows with the tag "deposit".
- E8: the case "300 of 500 filled at the bid, then +1%" gives waiting 2.00, fill price −0.04, total 1.96.
- E14: `bars` gives the table of P3 "LOST-B" on the seeds of `settle_sim/s1_lost.py`.
- F13: late on-chain data with a lower own value: the day changes on time, the second clock says late, reason `data_late`, only the repairable part counts. With a higher own value: nothing counts.
- F17: "not explained" at 1.9 bp a day for 28 days: the sum is over 10 bp, the light is red, no proposal. **Seven missed days without a change of target and the light green: a proposal** (the first text blocked this).
- N15: a perfect bot with a 50% target for 52 weeks, yearly volatility 80%: 0 open days.
- N16: a hard kill between a fill and the drain: the closed day has the fill, `books` stays under 1 cent.
- N17: an old target with a drifting share on a late day: only the step to the new target is *late*, not the drift.
- N18: the computer off for four days with a new target on day 2: the paper core uses the frozen engine's targets, marked "from bars".
- N19: a hand sale in two trades of unknown price → "not measured". A deposit in bitcoin → no result at that moment.
- N20: an order that is resting inside its wait at 3 hours: bar B counts 0. The same order done after 6 hours: list(6) − list(4).
- N21: `gapaudit` gets a code without a layer → the build fails.

**Risks**

| risk | answer |
|---|---|
| a wrong rung puts money in the wrong row and the sum still closes | E8, F-tests with known answers, mutation run over all rungs and signs (F23) |
| the light is red for weeks because of one hole | the page names the day; no limit is raised; nothing else of the bot depends on it |
| the owner reads one week as a verdict | the sentence about luck stands in every message that names a cause; no "most expensive cause" anywhere |
| the feed slows the money step | the common budget; the feed switches itself off |

## 7. B4: the updating gate

**`app/hvgate.py`** (pure functions; `VARIANTS`, `trio_sync`, `trio_step`, `judge_day`, `RULE` do not change by one letter)

| new | what |
|---|---|
| `U_RULE`, its hash | every number of P3 "GATE-U" and "GATE-U1" |
| `u_fills` | maker as measured, taker 0.25% **never** taken from the maker fee, trade-through 0.05% |
| `u_step` | one step of `ref`, `line20` and, once it exists, `updating`; 20 lots, 10,000 paper dollars each, through the same `step()` |
| `u_row` | the daily row of all six ladders. It only reads the trio |
| `u_x`, `u_m`, `u_const` | the day's number, the matched difference, the ladder against a constant share of the same average size |
| `u_gate` | the states, from the rows alone. Shut stays shut until ready again and m ≥ −1 |
| `u_judge` | U1, and "updating against `ref`" beside it |
| `line_price` | the price at which today's line changes, from the formula |

State: `h['gate']['u']` = `{ref, line20, updating, state, since, hash}`, outside the trio, because `repair()` drops unknown names there. Closed lots and rows go to files `hv_gate_u/` in the account's folder.

**`app/livebot.py`:** one call at the end of the harvest's step, **after** the real ladder, inside `try`, main account only. **`app/loop.py`:** three display families (`hv_u_ref`, `hv_u_line20`, `hv_u_updating`), no route, passed False. **`app/engine.py`:** after `hv_gate_daily`; on a grid date judge once and count the trial.

**HVG.** P2's HVG-buy and HVG-soft can be computed from `u_row`. Their hash is a step of P2, not of this batch.

**Tests:** GATE E1 to E11 and F1 to F23 of the design, with these changes and additions

- E4: `ref` = `buy` started fresh with the same budget and 20 lots.
- E6: also `line20` = `ref` while the price stays above the line.
- E11 and F1, F2: on the seeds of `settle_sim/s3_gate.py`: −10 from year 3 is shut within 12 months in at least 45% of the paths; at truth 0 it is shut in at most 5% of the time.
- F7 new: shut, then 13 blocks with only 10 days that matter: **still shut**, and the page says why. Then the record is ready and m = −0.5: open. The owner's click ends a closure and is logged.
- N22: the gate that reads `line20` or `updating` instead of `ref` → fails (GATE F5).
- N23: U1 "ahead" while "updating against `ref`" is near 0 → the card carries the sentence "the win belongs to the open line".
- N24: the card without "it does not protect against a fall", without "it does not say whether the harvest works", or with the word "proof" → the text test fails.
- N25: a synthetic market with long trends: `u_const` shows a large minus while the state is open. The page shows both numbers side by side.
- N26: G1's output on a recorded history is the same with and without this batch.

**Risks**

| risk | answer |
|---|---|
| the page makes a paper gate look like a tested one | fixed sentences, tested (N24); U1 is shown on grid dates only |
| three more ladders cost time in the step | the common budget |
| the size of x without skill on live steps is far below −1 and the gate shuts a normal harvest | P3 section 10, point 5. `line20` shows the same x; if both sit near the same minus, the card says that it is the cost of trading |

## 8. B5: pages, cards, texts, proposals

- **Execution page:** one section "מעבדת הביצוע (צל)": days counted and needed, next look, coverage, LAB-J in two lines (at the best price: X of 30; further away: Y, opens nothing), after the first look the price list and the two outcomes, the decision estimate in two lines, real decisions with their count beside 303. The card of `design_lab.md` section 12, with the line "בדיקת אמת" changed to orders **at the best price** and the line "כמה זה שווה" kept.
- **Money page:** the card "לאן הלך הכסף" of `design_lost.md` section 7, above the comparison with V7. Amounts only there.
- **Harvest panel:** one block under the trio. The card of `design_gate.md` section 11 with these sentences: "כאן נבדק אם הקניות והמכירות היו טובות או רעות עד סוף אותו יום" · "זה לא אומר אם הקציר עצמו משתלם" · "בירידה עמוקה הוא לא מגן" · "בחשבון האמיתי, כשהקציר סגור יממה, הכסף הפנוי שלו עובר לליבה". No gain is promised: "לא ידוע על רווח. ההערכות נעות בין ‎-0.5% ל-‎+1.2% בשנה על כספי הקציר".
- **Rename of today's gate** on every page (W4): "קו מחיר: הגנה בירידה, לא מבחן".
- **`app/proposals.py`:** kind `repair` (תיקון) with the prefix `lost:`; the lab's card with `gov` on; the gate's card with kind `info` only. `proposal_answer` in `app/engine.py` gets the branch `lost:` (an unknown prefix is an error today).
- **Weekly Telegram text:** the four texts of `design_lost.md` 7.1, percent only.
- **`app/privacy.py`:** new money fields end in `_usd` and are masked; the four own-order files are not in the shareable folder.

**Faults:** LAB 27, 29, 33; LOST F5, F18 to F22, F26; GATE F13, F14, F21, F22. N27: the UI test opens the three sections with an empty record, with half a record and with a verdict, at both page widths, without an overflow or an English word in the Hebrew text.

## 9. B6: independent check, install, measurement

1. An independent check of the text of P3 against the final code, and of each number against its script.
2. A full green test run, the mutation run over `lostacct.split`, `execlab` judges and `hvgate.u_gate`, all CI bots green.
3. Install with all three switches `off`. One day: orders and state as before.
4. Switches to `shadow` one after the other: the gate, the account, the lab. After each: 1,000 steps, sum of all new parts under 1 ms at the 99th percentile, with the twins and the trio running.
5. Seven days: does the account close every day? Does the lab have at least 18 valid hours on more than half of the days? Do the paper ladders step with every live step?
6. These seven days are **not** part of any record.

A failure here sends the batch back. No limit is raised to make it pass.

## 10. B7: hash and start

1. The owner approves P3 and the decisions that block (W1, W3, W8). W2, W4, W5, W6, W7 can come later.
2. K1 to K12 of P3 section 3 are filled in and written into the file.
3. First commit: `research_V0.13/PREREG.md` alone. Later commit: `research_V0.13/out/prereg.sha256`, and the scripts of the synthetic runs in `research_V0.13/design/`.
4. The hash of the file goes into the three rule dictionaries. Each record starts on the next UTC day.
5. HVG is hashed under P2 at the same time, if its own conditions (P2 section 12) hold.

**Fault:** N28: a row with a date before the start, or with another key → refused (LAB 24, 27; GATE F16, F23).

## 11. Risks of the whole build

| risk | answer |
|---|---|
| V0.11 is late, or its last check changes the parts in section 2 | nothing starts before it; the batch that uses the part is re-read |
| three new displays make the owner watch noise | differences are hidden between dates; the lost-money account never names a "most expensive cause"; one open proposal at a time |
| the bot becomes heavier and harder to check | about 2,800 lines in new modules, only a few lines in the money path; each part has an off switch that is tested byte for byte |
| most likely, no record ends in a proposal | said in advance. The gain is a checked fill judge, a list of the causes of lost money, and an honest name for the price line |
