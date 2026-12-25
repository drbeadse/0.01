# INVENTORY for the four approved improvements (V0.13 design, step 1)

Written 2026-12-24, about 23:00 UTC. For the design agents (lab, lost, gate), the attackers and the planner.

How to read it
- Paths are relative to `/home/user/0.01/BTC_Bot_Live`. `PREREG` = `research_V0.12/PREREG.md`. `RES12` = `research_V0.12/RESULTS.md`. `RES11` = `research_V0.11/RESULTS.md`. `B5` = `research_V0.11/out/B5/RESULTS_B5.md`. `L2` = `research_V0.12/out/L2_report.md`.
- Line numbers of `app/*` are as of 2026-12-24 about 22-23 UTC. Another job is writing that tree, so they can move. Search the function name.
- Numbers come from committed result files, with file and line. No statistic was computed on prices or quotes for this inventory. The few lines marked **(arithmetic, mine)** only divide or scale numbers that a file states.
- "2.9 says" = what PREREG 2.9 (l.312-343), section 10 (l.645-650), section 15 (l.793-821) and A-2 (l.970-977) allow or forbid. Where it is my reading and not the text, it says "reading".

---

## 0. Facts that hold for all four items

### 0.1 The rule about re-tests, in short
- A re-test is registered with `kind='test'`, `retest_of` = the old arm, `seen=true`, and a note that names what is new: mechanism, endpoint, benchmark, data or design. "A re-test that changes only a threshold, lookback, refit schedule, span or reading is not allowed, unless the V0.11 fail rested on exactly that construction, reading or data defect" (PREREG l.317).
- A-2 is stricter for the class **final**: "never retried; reopening needs a new mechanism, which still counts in the same family" (l.974). B5.1's policy is in this class. B5.2 and B5.4 are **forward-only**: B5.2 needs the bot's own fills (TWF), B5.4 is scored on own fills (l.976).
- Every arm counts. Planning N: F-SLEEVE harvest 129, bar t 4.27 at the floor (l.331); F-EXEC 25, bar t 3.64 at the floor (l.334). New keys raise N. The bar for seen data is max(3.8, t_DSR) (l.260). An arm with power below 0.5 can only be an estimate (l.284).
- No outcome changes a live parameter. Before L3, a proposal may only lower risk or tighten. Anything that raises risk waits 24 hours after the owner's click (l.364-371). Moving harvest cash into the core counts as a risk raise (l.366).

### 0.2 How little a daily result can say
- Account-level money effects: smallest effect with 80% power is about 10-11 points a year over S1+S2, 17-42 points in a 24-month box, against the +1 point that matters. They are "never confirmed" (PREREG l.188).
- A forward daily record judged by the mixture SPRT (r 0.1, alpha 0.025, 730 days): power 0.02 at IR 0.5, 0.08 at 1, 0.22 at 1.5, 0.44 at 2, 0.89 at 3. With alpha split to 0.0125 the power at IR 2 falls to 0.35, at 0.00625 to 0.27 (`research_V0.12/design/power_sketch_out.md` l.18-29).

### 0.3 The fee, an open contradiction that decides item 1
- PREREG l.203: "the measured 0% maker and 0% taker plus 2 bp slippage a side (`cex0`) are primary. The declared 0.25% taker (`cex25`) binds every arm that trades more than its benchmark".
- The task text of this design job says maker 0% measured, taker 0.25%.
- `config.example.json` l.1322 (`exec_measure_v2`) speaks of a measured fee of 0% on a handful of fills, with only the maker fee known at that time.
- The bot itself keeps maker and taker apart (`livebot.fee_model_from` l.469-477, `fee_measured`): a taker fee counts as measured only after at least 2 taker fills checked against the balance; before that it uses the declared rate, else 0.25%. Whether taker fills have been measured on the real account is not known from the sources.
- So whether the taker fee is 0 or 25 bp for this account is **not settled in the sources**. It is larger than every other execution effect below. PREREG P0-E2 (l.490) was planned to answer it (realized fee per order type, and a fee-balance watch). P0 is deferred, not cancelled (PREREG section 16, l.827-836).
- Consequence for every design: print both levels. Never choose a policy whose win exists at only one of them without saying so.

### 0.4 What is installed
- V0.11 is not released. The last field run was V0.10 (`app/hvgate.py` docstring; `README.txt` top line). So the H61 ladders, the gate ledger, the twins, `venueagg` daily rows and the goal cards **may have no data at all** on the owner's PC. Records from V0.05-V0.10 code (listed in each item) should exist, if the switches were on and the PC ran.
- I did not look at the PC's data. "Exists since" below means "the code writes it since that version".
- KNOWN_LIMITS.txt l.12: data are collected only while the bot runs. A day with the PC off is missing for streams whose provider keeps no history (order books).

### 0.5 The live core is not the frozen rule
- While the Coin Metrics feed is empty the bot runs the reduced core C9b-Mayer, not full V7ns (PREREG l.195, l.789). In S2 the reduced core made 27.1% a year against 43.7% for V7ns (PREREG l.15; B4.4). No fallback passed (RES11 l.80).
- "Real decisions" of item 1 and "the core's own target path" of item 3 therefore have two versions. A design must say which one it uses.

### 0.6 Descriptive batches that are not run yet
- DX-MD, DX-EX, DX-HV, DX-PD, DX-ST are being written. `b_dx_core.py` l.25 fixes the row numbers (DX-EX 4, DX-HV 5). No DX-EX or DX-HV code file exists yet. No design may quote a number from them. A design may say which number it needs from them.

---

## 1. Shadow execution lab

### 1a. What was tested, how it ended, what 2.9 says

| id | what it asked | the number | how it ended | 2.9 says |
|---|---|---|---|---|
| V0.04 part B (`research_V0.04/RESULTS.md`) | how long should a core order wait before it crosses; 66 target changes 2022-2026 | at maker 0 / taker 0.25%: at once 27.2 bp, 15 min 12.72, 1 h = 4 h = 24 h 3.98 | today's maker-first with 4 h was chosen. The whole saving (about 25 bp) is the taker fee | seen. The timing was wrong by one day (B5 l.45, l.106, l.370). Re-run at the right time = B5.1 |
| V0.05 test 4 (`research_V0.05/RESULTS.md` l.50-53) | a limit below the decision price by the forecast range (137 changes since 2016) | 6 to 66 bp dearer than a limit at the decision price | failed. "today's policy is almost optimal" | forbidden under a new name: depth by size forecast |
| R35 (`app/registry.py` l.137-139) | a resting order 0.3% to 2% away for each core change, 16 combinations | in 2018-21 every wait lost 0.2% to 1% a change | failed, all 16 | forbidden: far resting |
| B5.1 (B5 l.51-106) | at the engine's own decision time, at 0/0 fees: at once against the 4 h maker-first chase | fit window n=139: immediate minus h4 = -0.84 bp, 90% interval [-2.96, 0.96] (R1), -6.68 (R2), -8.18 (R3). Held-out n=5, the other way (+1.90). Power 0.079 | FAIL, maker-first stays. Class **final** (A-2) | not to be repeated on these events. Only a new mechanism reopens it |
| B5.1 D_nf arms (B5 l.110-119) | which orders do not fill (static limits, 5/15/60/240 min) | non-fills 37/24/11/6 of 139; 0 held out | not testable | not run for want of data (A-2 l.977). May be rerun when own data exist, counted |
| B5.2 (B5 l.121-147) | a model of the fill chance from the state, on 191,960 hourly synthetic minimum-size limits | fill share in 240 min: fit 0.929, held 0.846; 60 min 0.862 / 0.700; 5 min 0.639 / 0.336. Brier gain 4.3% / 6.3% against a bar of 10%; slopes .54 / .45 | fail. The conservative quote-crossing rule stays | forward-only, on own fills: that is TWF |
| B5.3 (B5 l.149-195) | is the minute trade-through rule too kind | ratio pooled 1.026, held 1.070. Held-out fills at the join .8908, -2 bp .8683, -5 bp .8229, -10 bp .7566. Median minutes to fill: pooled 4, fit 2, held 10. Markout 1 h after a fill: -4.75 bp pooled, -6.90 held | no haircut needed | seen. DX-EX re-measures it (`retest_of` B5.3) |
| B5.4 (B5 l.211-224) | what a delay costs after a core decision, n=144 | 1 h +2.55 [-7.81, 13.24]; 4 h +27.25 [2.42, 53.00]; 12 h +65.74; 24 h +90.48 [18.13, 165.68]. **Random times**: 1 h +0.45, 4 h +1.91, 12 h -14.19, 24 h -17.58 | no pre-set branch; "a later PREREG cannot treat 4-hour windows as free" (l.371) | forward-only on own fills. The random-time column is the reason hourly orders cannot speak for decisions |
| B5.5 (B5 l.262 ff.) | spread estimators from daily candles as a cost model | Spearman near 0. Measured half-spread 2024-09-30..2025-12-08: median 0.01 bp, mean 0.92, p90 4.00, p99 4.59 | failed (powered), final | forbidden |
| B5.6 basis_window, guard | wait for a good Bitstamp/CEX.IO gap; a guard | basis_window failed; guard not testable before S3 | final / no data | basis_window forbidden |
| D14.4 (b) (RES11 section 5) | split the decision over hours (tranching) | failed | retry allowed only as DX-TR, optional (A-2 l.975) | not to be an arm of the lab |
| D11.1 | GTD 20 min against 2 h | inconclusive (-89% to +102%), depends on outage lengths | class N: DX-GT reruns it with the bot's own outage lengths | not inside the lab |
| D11.4 | lot rounding rules | not met, today's rule stays | final | forbidden |
| D10.4 arm C (RES11 l.2001, l.2012) | dynamic collar width | false alarms 0.044%, finds 99.29% of errors >= 1% | passed as a shadow guard. A proposal is only the stricter of live and new, day by day | exists already as a shadow; the lab must not add a second collar test |
| F3 = R47 (`app/registry.py` l.240-241; `research_9.9/PREREG_b.md` l.301-307) | cancel a resting buy when the leading venue falls | pass after 200 guarded orders if t >= 2.4 | forward, already running in the engine | exists. The lab may not copy it as a policy |
| V0.06 test 9 `inside_peg` | rest one tick inside the spread, pegged to the reference | none yet | already recorded as a shadow price beside each core order: `livebot._quote_alt` l.8293, field `alt_px` in `orders_life.jsonl` | already an open forward arm. If the lab uses it, link the two and count once |
| TF-EXEC-W (4 arms) | rest at the bid for W, then IOC, by frame | not run | not selected: "descriptive-shadow a priori and seen (B5.1 failed)" (PREREG l.799) | the lab's waits of 15 min, 1 h, 4 h are the same arms. Name them as such |
| E5, item O21 (PREREG l.733; `design/hypotheses.md` E5; `design/power_sketch_out.md` l.60-66) | paired test on real decisions: maker-first against at once | 2 bp needs about 303 paired events at SD 14 bp = about 21.6 years at 14 a year | decided: **do not run**, "revisit only if the fee regime changes" | do not claim a verdict on decisions from real decisions |
| DX-EX (PREREG l.660) | 5 runs (5m, 15m, 1h, 4h, 1d), F-EXEC, `retest_of` B5.3 and B5.4: rest at the join, -2, -5 bp on an hourly grid | not run | approved, next in line | this is the lab's in-sample twin. The lab should be its forward continuation with the same definitions |
| DX-EL (PREREG l.665) | time from the decision bar to the last fill, costed by B5.4's curve | not run (deferred) | a proposal only to remove an inherited timing defect or to tighten staleness | belongs to item 3 as much as to item 1 |
| TWF (PREREG l.684-690) | fill model calibrated on real sleeve fills, Brier per order | about 0.28 fills a day, about 200 in 730 days; power 0.20 (L2 l.41, l.481) | deferred; needs P0-C1; expected forward-descriptive | the lab's fill-rule check should feed TWF or say why not |

What 2.9 allows for item 1 (reading)
- **Allowed**: a forward measuring record on new data (the PC's own CEX.IO recordings) with a new unit (the hour), registered in F-EXEC as a descriptive entry, `retest_of` B5.1, B5.2 and B5.3, `seen=true`. It teaches the parts that every hour can teach: spread, fill chance, time to fill, the move after a fill.
- **Not allowed**: the same records used to say "at once beats waiting for core decisions". That is B5.1's question (final) and E5's (do not run). Random hours cannot answer it, because after a decision the price drifts in the trade's direction and at random times it does not (B5.4).
- **Open, for the attacker**: may a cost that is the *sum* of an hourly part (execution) and B5.4's part (drift, seen, n=144) support a proposal? I found no line that allows it or forbids it.
- The owner's approval on 2026-12-24 starts the design. It does not remove the counting or the re-test rule.

Numbers for the power plan (from committed files)
- Per-event RMS against the paper core: at once 2.60 bp, 4 h chase 14.36 bp, 1 h chase 14.39 (B5 l.103).
- Paired events for 80% power at 2 bp, one-sided 5%: 14 at SD 3, 39 at SD 5, 155 at SD 10, 303 at SD 14 (`power_sketch_out.md` l.60-66). The count scales with (SD / effect) squared. At SD 14: about 49 for 5 bp and 12 for 10 bp **(arithmetic, mine; no look, family or dependence penalty)**.
- An order of 4 h placed every hour overlaps with the three before it. So at most 6 independent 4 h blocks a day, and one a day for a 24 h order. Volatility clusters, so even these are not independent.
- **What a win is worth.** In B5.1's fit window the at-once policy cost 11.00 bp of account a year and the 4 h chase 16.53 (B5 l.103). The whole gap at 0/0 fees is about 5.5 bp = **0.055 points a year (arithmetic, mine)**. 11.00 / 1.87 bp per event gives about 5.9 full turnovers a year, so each 1 bp of cost per unit traded is about 0.06 points a year, and a taker fee of 25 bp about 1.5 points a year (arithmetic, mine). A missed day (B5.4, about 90 bp) costs far more than any policy choice.

### 1b. What the bot already records and shows

| what | where | since (code) | resolution | known gaps |
|---|---|---|---|---|
| CEX.IO book | `app/recorder.py` `cex_once` l.272, `_book10s` files, columns l.44-45: bid, ask, spread, depth at 0.1/0.5/1%, 5 levels with sizes on each side | version 7.6 | one snapshot every 15 s | after any CEX error the next poll waits 60 s (l.300-305); rows with ask <= bid are dropped; stream gaps are only in memory; nothing between snapshots |
| CEX.IO trades | `recorder.cex_once`, `_trades1s` files: one row a second with o/h/l/c, volume, buyer's and seller's volume, count | 7.6 | fetched every 30 s, stamped with the exchange second | after a restart the reader starts from the newest 1,000 trades (`cex_last_trade` lives in memory), so a hole can remain |
| Bitstamp and Binance trades and books | recorder, by WebSocket | 7.6 | trades 1 s; book rows every 10 s | reconnect gaps; a blocked source is marked and skipped |
| retention of the raw files | recorder `retention` l.204, `record_budget_gb` 20 (`config.example.json` l.220) | 7.6 | whole oldest days are deleted | the raw rows are **not** kept for good. The backup holds 14 days of them (l.911) |
| permanent rows | `app/venueagg.py` `aggregate`, `data/record_agg/<venue>/YYYY-MM.csv.gz` | V0.06 | one row a minute: mean mid, spread, depth, imbalance | a minute mean only: no best bid/ask extremes, no trades, no touch size. **A fill cannot be judged again from it** |
| life of the bot's own orders | `livebot._life` l.6522, `<acct>/orders_life.jsonl` | V0.06 | sent (bid, ask, spread, mid, age of the quote, Bitstamp, Binance, alt_px), each fill piece, cancel, final | only the bot's few real orders. Real count not known from the sources (the registry's MISSING note, l.245, speaks of about 10) |
| core chase | `livebot._chases` l.8315-8432, `_new_chase` l.8286, `_chase_end` l.6205, `chase_log` (last 300) | V0.04 | rests at bid+tick or bid, GTD 2 h, re-priced every 15 min, IOC at ask x 1.003 after `_wait_h()` hours (default 4) | the wait can be changed by the bot itself, see the traps |
| move after a fill | `app/markouts.py` `run`, `<acct>/markouts.jsonl`, `cost_report.json` | V0.06 | 1 s to 1 day | the 1 s and 10 s points come from a 15 s book |
| what a policy would have cost | `app/execlearn.py` `study`, engine `exec_study` l.3670 | 9.9.14 | Bitstamp minutes, half-spread fixed at 1.5 bp, daily | events placed **one day late** (B5 l.45); not CEX.IO |
| cost of a market order by size and hour | `app/execmodel.py` | 9.x | last 14 days, medians | descriptive |
| fill audit of levels | `app/fills.py`, `state/fill_audit.json` | 9.x | trade by trade on the Bitstamp tape | not CEX.IO, not real orders; verdict only at 200 |
| replay venue with a queue | `app/replayvenue.py` | V0.06 | needs recorded book and trades | queue rule: order waits behind the size at its price; seller volume counts whole below the price and half at it |

The CEX.IO quote history for research is 2024-09-30..2025-12-08 (PREREG l.660, l.788: 801 days with the later part). A fill-share shift between the fit and the held window is known (0.929 against 0.846). Stale minutes were 4.5% in 2025-07 and 1.8% in 2025-09 (RES12 l.13).

### 1c. What to reuse
- **Quotes and trades**: the recorder's files. No new poll, no new API points.
- **Fill rule**: `twins` / `hvgate.fills` (trade-through 0.05 / 0.10 / 0.15%) and `twins.THROUGH` table; `replayvenue` for the queue rule. Judge with two rules side by side, as DX-EX does (quote crossing, trade-through).
- **Order life**: write the lab's rows in the same shape as `orders_life.jsonl` (sent, fill pieces, final), so `markouts.py` and the page can read them.
- **Moments**: `livebot._new_chase` already stamps the start, mid0 and the decision cycle.
- **Winner**: a new row kind in `app/proposals.py` (pure `build`), 24 h governance where it raises risk.
- **Card**: the pattern of `app/goalcards.py` (`_card`, `_r` for research, `_o` for own numbers, "no data yet").
- **Definitions**: the ones of DX-EX, so in-sample and forward tables can be read side by side, never pooled (PREREG l.660).

### 1d. Traps
1. **Random hours do not speak for decision hours.** B5.4: at 4 h, +27 bp after a decision, +1.9 at random. Any average over all hours hides the main cost of waiting. The lab must never print one "cost of waiting" number that mixes both.
2. **`exec_apply` changes real money by itself.** Engine l.3685: when the study's choice is cheaper by t <= -2, the bot sets the waiting time itself (`LVB.set_exec_auto`, l.6154), and goes back only after at least 20 new core fills that cost over 2 bp more. The study reads its events one day late (the V0.04/B5 defect), prices them with whatever fee the bot holds at that moment (`exec_study` l.3670-3683), and is re-read every day with no look correction. The wait can go up to 24 h. This breaks "every result is only a proposal", and it moves "today's rule" under the lab's feet. The design must say what "today's rule" means (freeze it, or record the wait in force at each order) and must raise this with the owner.
3. **The queue of a small order.** A minimum order (about 13 USD) joins behind the size at its price. A snapshot every 15 s does not show how the queue moved. "Touched" is not "filled". B5.2's bar was already the conservative crossing rule.
4. **15 s snapshots.** A touch between two snapshots is not seen in the book; the trades (30 s poll) can show it, stamped by the exchange second. The two must be joined by exchange time, not by arrival.
5. **An outage hits every policy at the same moment**, so pairing cancels it. But an outage comes more often when the market moves, so missing hours are not random. Report the share of missing hours and the forecast size in them. Judge no policy on hours that it could not have traded.
6. **Overlap.** Hourly orders that live 4 h overlap. Use non-overlapping blocks or a block standard error. Never the raw n.
7. **Pairing.** All policies must start from the same mid at the same second with the same size and the same side. The unfilled rest needs one fixed rule for all, or the policies differ only in how they close.
8. **The fee decides.** At taker 25 bp the at-once policy loses by about 23 bp (V0.04). At 0/0 the fit window says the opposite sign, and is not significant under the kindest rule. A lab without a settled fee can only report both.
9. **Raw recordings are deleted at the budget.** The lab must keep its own small rows, because the minute means are not enough.
10. **The lab's result may touch the harvest too** (its level buys rest for days). Those are not the lab's policies: DX-HV and TWF own them.

---

## 2. Use of the size forecast

### 2a. What was tested, how it ended, what 2.9 says

What passed: the forecast itself. `mag_1d` in the vault t 5.59 (V0.05). `mag_1d_cal` stays the live version, no rival gained 3% (RES11 l.902-969, B7.1). Its Brier skill against climatology is positive (B7.3, .129 to .258), but **B7.3 failed**: the calibration error stays outside its 90% band, and recalibration did not repair it (RES11 l.908). So a rule may use the forecast's order (terciles), not its printed percent as a true probability. The harvest's target already scales with the 30-day volatility.

| id | what it asked | the number | how it ended | 2.9 says |
|---|---|---|---|---|
| MV0 (RES12 l.20-24) | does a fixed 0.5% floor ever bind on the target | 0 of 2,899 days, at 0.3%, 0.5% and 0.8% | MV1 not run. The target is twice the 30-day volatility | no floor test needed |
| V0.06 test 5 | cap the exposure by the forecast | growth 47.76% to 38.55%, largest fall -67.92 to -66.33 | failed | forbidden: exposure from size |
| B4.1 A/B/C, B4.2-e, B4.3 (RES11 l.657-760) | risk layers and harvest switch-off driven by the forecast | shrunk-Kelly 38.4 against 43.7 in S2; the others failed | final (A-2 l.974) | forbidden |
| R55 (`registry.py` l.213) | let the market state choose the family of rules | 3,775 against 6,642; 2,176 against 3,335; switched 30 to 40 times | failed | forbidden: state-dependent choice (PREREG l.649) |
| R41x (l.152) | recalibrate forecasts on the last 730 | 8 of 8 failed; it chased the last state | failed | forbidden |
| V0.05 test 4 | how far below the price to rest, by forecast range | 6 to 66 bp dearer | failed | forbidden: entry depth by size |
| R19 (`app/registry.py`) | harvest steps by 24 h, week or month volatility | 1,284 against 1,369; 2,032 against 2,432 | failed | forbidden |
| R57 | step size by volatility state | more money in both periods, largest fall 3.5 points worse | failed | forbidden |
| R61 | a 3% floor on the step | 2,380.5 against 2,382.4; 1,423 against 1,333 | failed | forbidden |
| R63 | steps x 1.5, 2, 3 | x2: 1,795 against 2,382; 1,345 against 1,333 | failed | forbidden |
| R51 (l.185) | a ladder with several entries at calibrated levels and a target for each lot | 0 of 4; targets were reached 75-89% of the time, but the lots not sold in 10 days lost more than all the gains | failed | forbidden; the best single warning for item 4 too |
| B7.6 (RES11) | probability that a level is touched | failed (powered) | final | forbidden as a fill or entry rule |
| CMQ (RES12 l.65-84) | depth of a counter-move from the forecast | gain 0.27% at 4 h, 0.37% at 12 h against a bar of 2% | failed: "the trend state adds nothing to sigma-hat" | CML-F (l.700) dies with it |
| TWC, section 10 (PREREG l.649, l.814) | choose k and m again every 28 days | not selected; "already failed four times" (R19, R57, R55, R41x) | excluded, even as a twin | forbidden |
| D10.4 arm C | collar width from the current state | passed as a shadow guard | runs as shadow in V0.11 | exists. Only the stricter value may be proposed |

What is left (reading)
- **How long an order waits, by forecast size.** The forecast appeared only as a covariate inside B5.2 (failed) and in the D_nf arms (not testable). No arm changed the wait. A rule that changes the wait by size is a re-test of the smart-entry idea with a new endpoint: allowed only if it is registered as new, `retest_of` V0.05 test 4 and B5.2, `seen`, counted in F-EXEC, with its own power. Inside the lab it may appear as a **descriptive stratum** (size tercile, known at the order's moment), not as a policy.
- **Harvest target from the forecast** instead of the 30-day volatility. That is a change of the lookback, which 2.9 forbids by name ("threshold, lookback, refit schedule"), and R19 and R57 already tried steps by a shorter volatility. A new mechanism would have to be named and pre-registered in a later PREREG, in F-SLEEVE. I found no such mechanism in the sources.
- **Collar width.** Already built (D10.4 arm C, shadow). Nothing to design again.

### 2b. What the bot records and shows
- `app/magnitude.py` (V0.05): once a day, before the outcome, one line in `state/magnitude.jsonl` with the day, the probability, the predicted percent and the threshold. The docstring says "Nothing here places, sizes or cancels an order". Daily resolution. A day the engine was off has no line.
- `mag_1d_cal` is a context line with weight 0. It is shown to the AI and in the weekly text (engine l.5657, l.7738), and stamped on records (l.8960).
- `app/refprice.py` has a second, separate log-HAR for the collar shadow. Do not confuse the two.
- The volatility the harvest really uses is the standard deviation of the last 30 daily log returns (`app/harvest.py`; PREREG l.498).

### 2c. What to reuse
- The forecast line from `state/magnitude.jsonl` that was written before the order's hour. Join by the day stamp, no interpolation.
- The lab's records of item 1, as a stratum. No new record.
- The collar shadow and its comparison, as it is.
- A card row in the `goalcards.py` pattern: "helps / does not help / too early", with the count.

### 2d. Traps
1. **Direction-free.** The forecast says how far, never which way. A design that sells more or buys less because the forecast is high is an exposure rule, and those failed.
2. **Size and fill are the same thing.** A big move fills more resting orders and moves them more. A stratum by size will show a better fill share and a worse move after the fill. That is not a win for a longer wait.
3. **Few distinct values.** One forecast a day, and it moves slowly. 24 hourly orders of one day are one value of the forecast, not 24.
4. **The forecast must be the one known then.** A recomputed forecast is look-ahead.
5. **The harvest target is already volatility-scaled** (twice the 30-day volatility). "Use the forecast for the target" replaces one volatility estimate by another. That is exactly what 2.9 forbids.
6. **Calibration drift**: `mag_1d_cal` is recalibrated over time. A stratum over 24 months mixes versions, so record the version.

---

## 3. Weekly account of lost money

### 3a. What was tested, how it ended, what 2.9 says

This is a bookkeeping item, not a test. 2.9 does not count a deterministic account of what happened. It does count any proposal the account makes, as soon as the proposal changes a rule.

| id | what it asked | the number | how it ended | for this item |
|---|---|---|---|---|
| B5.4 (B5 l.211-224) | cost of a delay after a decision | 1 h +2.6 bp, 4 h +27, 24 h +90 | no branch | the price list for "waiting" and "late decision" |
| D7.4 (RES11 l.1830; PREREG l.787) | what the minimum order and rounding cost a small account | mean -0.88 points a year, p10 -2.23 (32 starts). Before S3: -0.86, p10 -1.96 (28 windows, on the page's card) | reported only | the expected size of the "minimum order" row. Two numbers exist; cite one and name its windows |
| D11.4 | lot rounding rules | not met, today's rule stays | final | a "minimum order" cause cannot propose a rounding rule |
| D1.1 (named at PREREG l.667) | timing of deposits | failed 0 of 11 | final | a "deposits" cause cannot propose timing |
| DX-DP (PREREG l.667) | share of a deposit invested at the target within one decision step | not run (deferred) | owner card | the "deposits" row |
| DX-EL (PREREG l.665) | time from the decision to the last fill, costed by B5.4's curve | not run (deferred) | a proposal only if the mean lag cost is over 3 bp, direction fixed: remove a timing defect or tighten staleness | the "late decision" row, and the only allowed proposal from it |
| P0-C1 (PREREG l.481) | does the twin reproduce the real account | rule: daily gap <= 5 bp of equity on >= 95% of days, tracking error <= 0.5 points a month, 90 days | not run | the "not explained" row rests on it |
| HV (RES12 l.28-55) | harvest against its own exposure | own trading +1.2 points a year, not different from 0; half the money in the harvest costs 12-13 points a year of growth | estimate | the "harvest instead of core" row. It is a choice of exposure, not a mistake |
| B5.1 and E5 | which execution policy | see item 1 | final / do not run | the "waiting" row must not name a better policy |
| G1, HVG, H61 | what the gate costs or saves | no verdict yet | see item 4 | the "gate" row |
| monitors.decision_late, slo | a decision finished later than its window, or missed | alarm only | live since V0.11 | the "late" and "missed" causes |

### 3b. What the bot records and shows

| what | where | since (code) | resolution | known gaps |
|---|---|---|---|---|
| daily split of the gap to V7 | `app/attrib.py` `snapshot`, `build`; `state/attrib_days.jsonl` (last 1500), `state/attrib.json`; engine `attrib_daily` l.5974, page `attrib_view` l.7285, a line in the weekly report | V0.05 | one row a day, in points of the account | main account only. Causes: interest, short, exposure, costs, and a `rest` plug that holds the timing, the fill prices and V7's own fees. It already sums windows of 7 days, 30 days and all, and names the worst cause (`build` l.49-74). No dollars; no cause for waiting, misses, gates or minimum order |
| twin beside the real account | `app/twins.py` `mirror`; `state/twins/<acct>/record.json`: per day real, twin, paper, anchors, hours, through | V0.11 (not installed yet) | every 2 s step, stored per day, bp of the day's opening equity | a day with more than 30 minutes without both sides does not count. See trap 1 |
| equity | `livebot._equity_log`, `equity.csv` | early | every 300 s | price at the bot's own quote |
| orders, fills, cancels | `journal.csv`, `orders_life.jsonl` (V0.06), `cancels.csv` (V0.02), `chase_log` / `chase_end` | see left | per event | `chase_end` holds the missed dollars against the mid at the start of the chase |
| every order the bot did not send | `<acct>/blocks/YYYY-MM.jsonl` (`livebot._block` l.1255) | 9.9.24 | per event, at most one an hour per code | `gapaudit` prices them with a **hypothetical** round trip |
| what a gate would have made | `app/gapaudit.py` ledger, `app/missed.py` `state/missed/DAY.json` | 9.9.24 | daily, hindsight | different unit: a made-up trade, not account money |
| decisions | `app/decisions.py`, `state/decisions/YYYY-MM.jsonl` | 9.9.3 | every 5 minutes, hash-chained | - |
| late or missing decision | `monitors.decision_late` l.261 (window = wait + 6 h), alarm code `mon_decision_late` (livebot l.4969-4976); `slo` pages a missed day at once | V0.11 code | per decision | not installed yet |
| harvest lots, skipped buys | harvest state, hvgate ledger (H61-1) | V0.08 / V0.11 | per lot | the ledger may be empty before V0.11 |
| flows and hand trades | `flows` in the account state, the `manual` lot (`livebot._adopt_manual` l.8438) | V0.03+ | per event | a hand trade is adopted, not marked as a mistake |
| fees | `st['costs']` last 300 fills; `fee_measured` / `fee_check` against the balance | V0.02 | per fill | 300 fills only |

### 3c. What to reuse
- `attrib.py` as the top line. Keep its exact additive identity. Split its `rest` into named causes from the event files, and leave what is left as "not explained".
- The twins' daily record for the model gap (P0-C1). `goalcards.py` for the page. `proposals.py` for the row. `policy.py` for any threshold.
- The code names of `gapaudit.GATES`, so that one cause has one name everywhere. **Not** its dollar numbers.
- The export list O15: published numbers in bp and minutes, no dollars, no ids.

### 3d. Traps
1. **The mirror twin does not show what the bot lost.** It gets the same steps, the same quotes, the same plan, and copies hand acts and settings (`twins.GLOB`, anchors). A late or missing decision is late or missing on both sides. A gate that closed is closed on both. When the PC or the bot is off, both sides are off, and an anchor then copies the real books. So real minus mirror shows only the fill model's error. The twin supplies the "not explained by the model" band, not the causes. The causes must come from the paper core's target path (V7ns or C9b-Mayer, see 0.5) and the event files.
2. **Two questions, two comparators.** "Real against the paper core at the decision price" is money lost by execution, waiting, misses, gates, minimum order. "Real against V7" also holds the harvest, the short leg and interest. Mixing them counts the harvest twice.
3. **Do not add hindsight.** `gapaudit` and `missed.py` price trades that never happened. Adding them makes a total larger than the gap itself.
4. **Luck is not a cost.** The mean cost of a one-day miss is about 0.9% (24 h drift 90 bp, 95% interval **of the mean** 18 to 166, median only 29, n=144; B5 l.211-224). A single event can go either way and by much more. A week's sum is noise. Print the realized number and the expected number (B5.4) side by side, and let only the expected one drive a proposal.
5. **Too few events for the weekly statement.** About 14 core decisions a year is about 0.3 a week. Most weeks have none. A weekly table that says "largest cause" with nothing in it teaches the owner to act on noise. The design needs a minimum count and must say "too early" below it.
6. **"Largest cause becomes a proposal" is a search.** Choosing the largest of 8-10 causes every week and proposing against it is a multiple look, 52 times a year. Fix the threshold and the direction beforehand, as DX-EL does (over 3 bp mean, tighten only).
7. **The harvest row is the largest and is not a loss.** It costs 12-13 points of growth at half the money (RES12 l.46-55), and it lowered the largest fall. It is exposure the owner chose. It may be shown, never turned into "move cash to the core": that raises risk (PREREG l.366) and item 5 forbids the program from recommending it.
8. **Transfers.** Deposits and withdrawals move the equity. `perf_ratio` and the twin's daily true-up exist for this. A new sum that works on dollars alone will call a deposit a gain.
9. **Rounding to the cent.** The sum must close with a "not explained" row that is shown, with its size. If it is larger than the largest cause, no proposal.
10. **Personal numbers.** Dollars stay on the PC. Cards, exports and Telegram get bp or percent (O15).

---

## 4. Updating harvest gate and HVG

### 4a. What was tested, how it ended, what 2.9 says

| id | what it asked | the number | how it ended | 2.9 says |
|---|---|---|---|---|
| R3 (`app/registry.py` l.48-50, `R3_FILE`) | do the harvest's lots make money; t over lots, open lots marked | 246 closed lots, mean +4.39% each, t 48.8; with open lots +2.03%, t 3.83 | passed. It is the live gate | the live gate stays as it is |
| R3b | the same with fewer lots | 4 lots t 1.67, 8 lots 2.96, 20 lots 3.83 | descriptive | a small ladder's own record is weaker |
| the caveat of R3 (`registry.CAVEATS`) | is the test still passed at today's price | on the data up to 2026-11-16: t 1.85 < 2.4, open lots included; also not passed at 6 of 23 month-ends since 2025 | "does not pass today"; the live gate closes while it fails | shown to the owner |
| R18x, R18e | block harvest buys by a direction forecast | 1,314 and 1,350 against 1,369 | failed | forbidden: gating by direction |
| R14 (`registry.py` l.82) | does the imbalance of the recorded order book say where the price goes, by more than the fee | runs once a day on the owner's recordings from 7 days; no verdict in the sources | open | separate; a direction question, not a gate for this item |
| B3.3 (RES11 l.539-566) | gate dip buying | failed | final as stated (CMR re-tested it at event level and failed, RES12) | forbidden |
| B3.4 (stops, cooldown, dd_stop) | stop the sleeve after a fall | dd_stop cut the tail by 57-99% and cost money | final | an updating gate that closes after losses is close to this: name it |
| B4.2-b (RES11 l.664) | keep the harvest's coded pause limits? (a decision rule, not a test) | 474 paused days in S1, 772 in S2; tail change 0.069 points (t 1.65) and -0.023 (t -0.79) | the limits do not meet the keep criterion | pausing on a rule did not pay for itself |
| R19, R57, R55, R41x, R51 | recalibrated or state-dependent variants | all failed (numbers in 2a) | counted | forbidden |
| HV2 (RES12 l.57; `HV_RESULTS.txt` l.10-19) | do 'buy' and 'soft' beat 'gated' in-sample | "+0.00 ... not applicable: the reconstructed gate never closes": 0 of 2,899 days from 2018; 1,081 of 1,461 days in 2014-2017, before scoring starts; the nearest miss was one day of 2019 at t 2.48 against 2.4. Reference lots carry the 0.25% fee alone (HV-B, PREREG l.830) | not applicable | cannot be used as evidence for or against the gate |
| the live gate finding (RES12 l.59) | what does the live gate really look at | it re-marks 20 stored lots at today's price. A lot that hit its target never leaves; lots bought lower never enter. So it depends on the price alone. An updating gate "would loosen a gate in front of real money, so it can only start as a shadow, and only with the owner's approval" | the origin of item 4 | the shadow is allowed by the owner's approval; the live gate is not |
| the 2% branch (`HV_RESULTS.txt` l.64) | how often would `r3_remark`'s "rerun" answer appear | 43% of days in S1i, 36% in S2 | descriptive | in the live gate a "None" keeps buying open |
| G1 (`app/hvgate.py` RULE, written 2026-12-17) | the bot's own forward rule for 'buy' and 'soft' against 'gated' | false "costs" in the V7 bootstrap world 0.148 (PREREG l.356; `proposals.G1_FALSE`) | runs in the bot, first look 2027-01-10 | stays as it is (O13); not vault-grade |
| HVG (PREREG l.677-682) | the same comparison inside the program, exposure-matched | power 0.788 at IR 2 over 730 days, for information (L2 l.546-549) | forward-descriptive, unblinded, no alpha, no slot; **deferred, not cancelled** (section 16) | belongs to item 4, as the owner approved |
| HV2 power (L2 l.464-473) | could an in-sample test have seen the gate's value | median over 72 gate states: 'buy' 0.369 if the gate saves and 0.000 if it costs; 'soft' 0.619 if softening earns and 0.003 if it costs. The binding side is 0 | an estimate, not a test | a sign from history would be an estimate at best |

What is left (reading)
- A **forward, descriptive, unblinded** record of an updating gate is allowed: it is a new design (its record updates), `retest_of` HV2, related R18x, R18e, B3.4, seen, counted in F-SLEEVE and in the bot's family `harvest_gate`. The owner has approved the shadow.
- Not allowed: a gate that switches k, m or the state of the market (section 10), a stop after losses dressed as an update (B3.4, B4.2-b), or any version that opens real buying before L3.
- An in-sample replay of the updating gate: HV2's binding power was 0 and its gate never closed, so a replay can give shares of days closed and lots skipped, not a verdict. It would be a counted trial. A design must say if it wants one at all.

### 4b. What the bot records and shows
- **Live gate**: `registry.r3_remark` l.274-286 (`R3_REF_PX` 75,580; "rerun" when any stored open lot is over 2% up), `registry.recheck` l.289-305, `livebot._hv_test_now` l.7608, `livebot._hv_gate` l.7633. A closed gate stops buys only; open lots keep their sells.
- **H61-1 ledger** (V0.11): `hvgate` twin of the real ladder while the gate is closed; every skipped buy goes to the block log as `hv_test_would`. The last 20 episodes. `r3_log` keeps 400 days of the gate's state: steps, failed steps, lowest and highest t.
- **H61-2/3 ladders** (V0.11): 'gated', 'buy', 'soft', stepped by the executor on live prices, on the shadow budget. Families `hv_r3_gated/buy/soft` in the loop ledger, one value a day, kept 1,200 days (engine l.7371-7383). The last 200 closed lots are kept.
- **Page**: the panel shows the values and G1's provisional standing every day. The comparison is unblinded.
- **HVG**: not built. It is a program record (exposure-matched), to be made with V0.11's installation (section 16).
- Start of the data: V0.11 is not installed. If the first run comes in January 2027, G1's first look on 2027-01-10 has too few days (28 needed), so the first useful date is one or two grid dates later.

### 4c. What to reuse
- The trio itself: `hvgate.step`, `fills`, `trio_sync` (a new ladder forks from 'gated' and shares its history), `r3_log`, `compare`, `judge_day`. A fourth variant 'updating' = one more key in `VARIANTS`, one more family in `loop.FAM_OPT` with route None, one more line in the trial register.
- The record under the new gate: the 'buy' ladder (it buys always, so its lots keep updating). It exists already.
- The exposure-matched arithmetic of HV2 (PREREG l.547-554): m = (r_variant - r_gated) - (exposure difference the day before) x r_BTC.
- `proposals.py` with kind info and the G1 note, as today. The 24 h governance for anything that would open buying.
- The harm bound of the program (stop when the one-sided 95% upper bound is below -1 point a year) and HarmE (`monitors.py`), for display.

### 4d. Traps
1. **Closed lots prove nothing.** The ladder sells only at a profit. RES12 l.57: 761 of 761 closed lots won. On the tightest day of 2018 there were 283 closed lots at +7.6% and 20 open ones at -59%, together still +3.2% a lot, so the gate stayed open. R51 is the same lesson from another ladder. A gate that rests on the count or the mean of lots almost never closes once the record is long. The statistic must use the marked value of the open lots, or the ladder's daily value with BTC's part taken out.
2. **The current gate is not a test of the harvest.** It marks 20 stored lots at one price. While t < 2.4 it blocks buys. As soon as any stored open lot is more than 2% up, the answer is "rerun" (None), and `size_for` treats None as open. An updating gate answers a different question, so "they disagree" is expected and proves nothing.
3. **An updating record can stay closed for years.** A rolling record that holds a fall stays negative until the window forgets it. HV2's gate was closed on 1,081 of the 1,461 days of 2014-2017 (74%, arithmetic mine) and on none of the 2,899 after. A design needs a reopening rule, a minimum time open and closed (HOLD_S is 30 minutes in the ledger, because the live gate flips near t 2.4), and must show a long-fall case.
4. **In a long fall the record itself stops moving.** With the gate closed there are no new lots, only marks. If the record is the gated ladder's own, the gate can absorb itself: PREREG l.535 forbids that for HV2. The record must be the always-buying ladder. That one also stops moving once all its N lots are open: in a deep fall it holds a full, losing ladder and adds nothing until the price returns.
5. **Exposure.** 'buy' and 'updating' hold more BTC whenever 'gated' is closed. On a rising price they win for that reason alone. G1 compares raw daily returns, so it cannot tell "the gate costs money" from "more BTC in a rise". Print both, and judge on the matched one.
6. **More ladders, less power.** alpha 0.05 split over 3 comparisons is 0.0167 instead of 0.025. Power at IR 2 is then between 0.44 (at 0.025) and 0.35 (at 0.0125) (section 0.2). A verdict in 24 months is unlikely for any of them.
7. **The fixed rule may not be moved.** G1 is written and dated (2026-12-17). Adding 'updating' changes the number of comparisons, so it needs a new version (G2), written before its first result. V0.11 is not installed, so by the sources no ladder has data yet: the clean moment is before the installation. Once it runs, the page shows the paths every day and a later change of the rule is no longer blind. Whether G1 itself may be re-split is an open point for the attacker and the owner.
8. **`hvgate.step` is not the registered ladder.** Four differences (PREREG l.829, L2-23; L2 l.727-732): it re-prices, sizes and sets N with the step's own close; it places the next level only at the step after a fill; it buys a level above the market at the step's ask; it has no volume input. Keep all ladders on the same code, or the differences become the result.
9. **Lot size.** At a small budget a quarter lot is raised to the minimum order (hvgate docstring). Then 'soft' and 'buy' are nearly the same ladder. Count the days they really differ (`min_closed_days`).
10. **The first months may be one long closure.** The gate failed on the data up to 2026-11-16 (registry caveat), and the V0.10 field run showed it closed for days (`hvgate.py` docstring). Today's state is not known from the sources. If it is closed when the ladders start, 'gated' stays in cash and the first months compare "buying" with "not buying" in one price regime. One episode is one observation, whatever the number of days in it.
11. **A long fall.** The largest fall of the harvest as a whole was -47.1% in R3's own record (`app/harvest.py` docstring). A gate that reopens in a fall buys into it. The harm bound must be on the paper ladder, and the real gate must not follow it.

---

## 5. Not known (every design agent must treat these as unknown)
1. The taker fee of this account: 0% (PREREG 2.6) or 0.25% (task text). P0-E2 not run.
2. From which day the CEX.IO recordings exist on the PC, and their holes. The code starts them at version 7.6; the disk budget deletes the oldest days.
3. Whether the PC has any records of the V0.11 parts (twins, H61 ladders, gate ledger, daily book rows). V0.11 is not installed.
4. How many real orders and fills exist. The registry speaks of about 10.
5. The variance of hourly paired execution costs. DX-EX has not run. Only per-event numbers of the core (RMS 2.60 and 14.36 bp) are known.
6. Whether the twin reproduces the real account (P0-C1 not run). Every "not explained" row depends on it.
7. What the CEX.IO fill share is now. The shift of 2025 (0.929 to 0.846) is known. B5 l.129 prints a row for the sealed year too; that window is kill-only, so do not choose a policy, a wait or a bar from it. The lab must measure its own fill share forward.
8. Which wait is live now: the default 4 h, or a value that `exec_apply` set by itself.
9. Whether the owner's approval of item 4 covers a change of G1's version (a fourth ladder) before its first look on 2027-01-10.
10. The live core's path: C9b-Mayer or V7ns. Items 1 and 3 give different answers for the two.

## 6. Shared traps, one line each
- One moment, one side, one size for every policy; block errors for overlap; missing hours reported.
- Random hours measure execution. Only decisions measure drift, and those are 14 a year.
- An hourly record and a daily record are never pooled with an in-sample table.
- A count of closed harvest lots is not evidence.
- A cause in the lost-money account is not a test. The proposal it makes is one.
- Every new variant is a new trial, counted in its family, before it is looked at.
- Nothing here places, sizes, cancels or denies a real order. Every result ends as a proposal, and loosening waits 24 hours after the click.
