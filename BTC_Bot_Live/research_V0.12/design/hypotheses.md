# research_V0.12 design input: which hypotheses PREREG-2 should test

Written 2026-12-22 (UTC) as design input for PREREG-2 (`research_V0.12/PREREG.md`, for V0.12). Angle of this file: **which hypotheses to test**, chosen for the bot's goal and for testability. Method choices appear only where they decide whether a candidate can be tested at all.

**Designed after the V0.11 results were seen.** This file, and the PREREG-2 it feeds, were written after `research_V0.11/RESULTS.md` (assembled 2026-12-22 01:39 UTC) and the batch files under `research_V0.11/out/` had been read. Every choice below was made knowing those outcomes. The safeguards:
1. **No V0.11 arm re-enters because its estimate was close to a bar.** A failed V0.11 arm is re-tested only with a written design reason (a different benchmark, endpoint, construction or data), stated in its card.
2. **The effect of interest δ\* never comes from V0.11's estimate of the same arm.** It comes from the hypothesis's own row in the domain sweep (rule (b) of `research_V0.11/PREREG.md` 2.8) or from that section's defaults (rule (c)). Printed V0.11 dispersions are used only as a noise scale, and each such use is marked.
3. **Every re-test of a V0.11 hypothesis is a new trial in the same register** (`research_V0.11/out/trials.jsonl` semantics, `app/trials.py`). It registers under the V0.11 family name, and that family's V0.11 keys enter its N (section 7).
4. **S1 and S2 are now used for the third time** (by V0.06, by the core-shape gate and by V0.11; PREREG 2.3). S3 was opened 29 more times by V0.11 (RESULTS 1.6). Any in-sample result of PREREG-2 is an L1 screen at most. Only the forward vault (L3) confirms.

**What was computed for this file.** Nothing on market outcomes, and no market data file was opened. The computations were:
- `power_sketch.py` (beside this file; synthetic iid normal series; output in `power_sketch_out.md`);
- window-length arithmetic with `app/tf28.py` (`n_eff`, `sample_verdict`);
- arithmetic on numbers printed in the V0.11 files, marked "computed here".

**Privacy.** The repository is public. This file holds no account data, real amounts, order ids, names, folder names of the owner's computer, or jurisdiction. "85 USD" is the research model account of V0.11 (PREREG 2.6), not a statement about the real account.

**Citation keys.**
- "RESULTS x" = `research_V0.11/RESULTS.md` section x;
- "PREREG x" = `research_V0.11/PREREG.md` section x;
- "out/B4 B4.4" = `research_V0.11/out/B4/RESULTS_B4.md`, section B4.4;
- domain-sweep notes are named by file (folder `research_notes/למידת תחום הביטקוין והקריפטו/`);
- (C) marks a fact read in the bot's code.

---

## 0. The recommendation in one table

**14 statistical arms** (2 of them conditional), about 17 registered trials, because some arms have an in-sample run and a forward record. Two descriptive entries, and 14 deterministic or prerequisite entries. That is below the cap of 25 statistical arms. The order is by goal relevance × testability (section 6). "IS" means in-sample (S1, S2, with S3 kill-only); "FWD" means the forward vault.

| rank | id | question (short) | family | arms | can reach 50% power at δ* | consequence if it passes |
|---|---|---|---|---|---|---|
| 1 | A1 HV-MATCH | Does the real harvest sleeve earn more, or less, than its own day-by-day BTC exposure? | F-SLEEVE (re-test of B4.2-off) | 2 IS + 1 FWD record | IS: only if the tracking error is ≤ about 2%/yr at the sleeve (IR ≥ 1.0 under R-DOWN); measured in PREREG-2's batch L. FWD: no | drag: **owner proposal** to shrink or retire the sleeve (a lowering) and a **shadow family** "sleeve off"; positive: report only |
| 2 | A2 HV-GATE-IS | Does the R3 test gate on harvest buys cost or save money (reconstructed walk-forward)? | F-SLEEVE (new) | 2 IS ('buy', 'soft' vs 'gated') | IS: at IR ≥ 1.2 (POOL rule); IR unknown | evidence for A3 only; loosening needs A3 too (L3) |
| 3 | B2 CM-Q | Is the depth of counter-moves inside a candle (falls inside rises, rises inside falls) better forecast when the trend state is known? | F-DIST (new use) | 2 IS (4h, all four phases; 1d) + 1w descriptive | IS: yes at 4h (0.93-1.00); 1d 0.16-0.97 depending on noise | **weight-0 source**; owner risk card |
| 4 | A3 HV-GATE-FWD | Rule G1 as coded in `app/hvgate.py`: 'buy' and 'soft' vs 'gated' on live prices | F-SLEEVE (forward) | 2 FWD | FWD: only at IR ≥ about 2.1 (α 0.025) to 2.5 (α split) | **owner proposal** (as coded; never applied) |
| 5 | C3 TW-FILL | Does a twin with a fill model calibrated to market state track the real fills better than the static model? | F-EXEC | 1 FWD | FWD: yes if the real sleeve gives about 120-270 paired fills | **weight-0 source** (twin fill model) |
| 6 | A5 MM-OUT | Where the fixed 0.5% move changes a decision, does it change outcomes? (conditional on A4) | F-SLEEVE | 1 (IS + FWD), conditional | TOST equivalence: likely yes if it runs | owner card (choice is cost-free), or **owner proposal** |
| 7 | C4 TW-CAL | Does a twin that recalibrates its parameters to market state beat the fixed twin? (expected null) | F-TWIN (new) | 1 (IS kill screen + FWD) | no (expected null) | **owner proposal** only after L3 |
| 8 | D4 SL-FWD | Forward shadow of V7's short at a fine-lot perp venue (the V7 edge that V7ns lacks) | F-SHORT | 1 FWD | no: forward-descriptive (risk rule) | evidence for the owner's venue decision (**owner proposal**) |
| 9 | B3 CM-LADDER | A harvest twin whose buy spacing uses B2's conditional depth (only if B2-4h passes) | F-SLEEVE | 1 FWD, conditional | no: forward-descriptive | **shadow family** |
| 10 | D3 GF-BAND | Do forward monthly returns of the account and the twin fall inside V7ns's conditional band? (kill-only re-specification) | F-GOAL (new) | 1 FWD | weak (24 monthly points) | **weight-0** planning band for the scorecard |
| – | B2-1w, D2 CORE-24 | the 1w counter-move forecast; the core claim at all 24 decision hours | F-DIST, F-CORECLAIM | descriptive | n/a | owner card |

**Deterministic and prerequisite entries** (no α, counted), in the order they must run:
- **P0 (before any arm):**
  - fix the lib defects of RESULTS 6.3 and rerun the acceptance checks;
  - settle the D5 review flags (RESULTS 6.1 item 1);
  - C1 TW-FID (twin fidelity and shadow-equivalence);
  - F1 GUARD-ACC (the shipped V0.11 guards pass the reference tests of D8-D10);
  - C2 TW-SWITCH (operating characteristics of the two-way switch);
  - E2 EX-FEE (the fee regime the sleeve arms depend on).
- **P1:**
  - A4 MM-CENSUS (which decisions the 0.5% move changes);
  - B1 CM-CENSUS (counter-moves across the 28 frames, descriptive);
  - D1 CORE-PIT (can the live core return to V7ns's value input?);
  - E1 EX-LAG (decision-to-fill lag and its cost);
  - E3 GTD-OUT (D11.1 again, with the measured outage-length distribution);
  - E4 DEP-FID (deposit deployment fidelity);
  - F2 INT-CAL (the integrity parameters of recommendations.md A.5).
- **Optional, outside the set:** E5 EX-PAIR, a paired forward test of maker-first execution against immediate execution. Section 5.E explains why it is not recommended.

**What is deliberately absent.** The set has no new "beat V7ns" money arm and no new direction rule. Section 2 says why: nothing powered for it is left in the sweep. Beating V7ns is pursued in three ways:
- removing drags on the money already at work (A1-A3, A5);
- returning the live core to V7ns's own input (D1);
- the forward record of V7's short (D4), the only evidenced source of V7's lead over V7ns (charter §3: the short is worth +8.2 points a year).

---

## 1. Selection rules used here

| rule | what it says | why (source) |
|---|---|---|
| R-GOAL | First what moves real money now: the live core C9b-Mayer, the harvest sleeve with its R3 gate, core execution. Then the owner's open questions. Then new sources. | The goal is growth of the real account at controlled risk, beating hold and V7ns (charter §1). The live core has run in reduced mode since 2026-05-24 (PREREG 2.10). |
| R-POWER | An arm enters only if one of three things holds: (a) its in-sample power at δ* under the PREREG-2 pass rule is ≥ 0.5; (b) it is a forward record whose clock to 50% power is stated and is ≤ 730 days, or it is labelled forward-descriptive in advance; (c) it is deterministic. | V0.11 labelled 91 of 124 arms descriptive-shadow, among them every money arm (RESULTS 5). Money-arm power at δ* was 0.000-0.38 (`out/power.csv`; for example B3.3 0.000, B4.3 0.035, B4.1-A 0.380). At IR 1.0, only 8.9% of planted arms passed the V0.11 gate stack (RESULTS 1.1). |
| R-RETEST | A failed V0.11 arm re-enters only with a written design reason, never because its estimate was close. It counts in its V0.11 family. | Charter §6; PREREG 2.12 ("reopening needs a new mechanism and a new PREREG"). |
| R-DELTA | δ* comes from the domain-sweep row (rule b) or from the 2.8 default (rule c). It never comes from a V0.11 estimate of the same arm. | PREREG 2.8 power rules. |
| R-DOWN (a proposal for the PREREG-2 method) | An arm whose **only** consequence moves the account toward V7ns or toward less risk uses a two-sided Holm test at 5%, with S1, S2 and S3 of the same sign, in place of the t ≥ 3.8 hurdle. An arm that raises risk or departs from V7ns keeps t ≥ 3.8 (pooled over S1 ∪ S2, below) and needs L3 before any proposal. | recommendations.md §0.1-5 (automatic actions only toward V7ns or less risk) and B.4 (MET-R11: an explicit loss function sets the bar per step). The V0.11 stack was conservative, not leaky (FDR 0.000, RESULTS 1.1). V0.11 held B4.2-off, a lowering, to t ≥ 3.8 (PREREG B4.2); this is the change. It must be written before any run. |
| R-POOL (a proposal for the PREREG-2 method) | The t ≥ 3.8 hurdle is read once, on S1 ∪ S2 pooled. S1, S2 and S3 must each have the arm's sign. | Read in each window separately, the hurdle needs IR ≈ 2 for 50% power; pooled, IR ≈ 1.1 (section 3). |
| R-FRAMES | A frame-based arm is scored at every phase or anchor of its frame and judged pooled. A pass at one phase is not a pass. | B7.5-4h passed only at the 00 UTC phase and failed at 01, 02, 03 UTC and pooled (RESULTS 2.8). |
| R-CLOCK | Every money arm reports the 24-hour distribution of its benchmark beside hour 0. | Hour 0 ranks 2 of 24 (rank 1 in S2). The median CAGR over the 24 clocks is 62.0% against hour 0's 71.0% (RESULTS 2.26, D14.4 (a)). |
| R-ARMS | At most 25 statistical arms; one pre-set reading per arm; every robustness reading is counted. | The owner's brief; D14.3 ("every sigma window ... counts as a separate trial", RESULTS 4). |

---

## 2. What V0.11 says for the selection (each fact cited)

- **No money arm passed, and none could.** Every money arm was underpowered at its own effect of interest (RESULTS 5; `out/power.csv`). The only statistical pass is B7.5-4h, a weight-0 band source labelled forward-descriptive, at one phase only (RESULTS 4, 2.8). So V0.11's failures say little about effects of realistic size, but PREREG 2.12 still forbids re-testing them without a design reason.
- **The core claim is weaker than "V7ns beats hold".**
  - V7ns vs hold: dSharpe 0.344 (Ledoit-Wolf t 2.75); permutation p 0.002.
  - SPA over 41 cores: p 0.207. The 90% MCS does not exclude hold (RESULTS 4; B4.5 in RESULTS 2.5).
  - Hour 0 is one of the luckiest clocks (RESULTS 2.26).
- **The live core is not V7ns.** C9b-Mayer against full V7ns (C0), 85 USD cex0, CAGR (out/B4 B4.4):
  - S1: 92.9 vs 86.4;
  - S2: 27.1 vs 43.7 (16.5 points behind);
  - S3: −15.7 vs 7.5 (kill-only).

  The price-only replacements failed (B4.4). In S2 they never entered the value bands, so B4.4's S2 "recovery" measured dropping the override and is not a near miss (RESULTS 2.5, verification item 3).
- **The harvest sleeve's value is unresolved, because its benchmarks change exposure.**
  - B4.2-off (budget in the core, no sleeve) against the coded sleeve: S1 account CAGR 122.9 vs 102.3, ΔCVaR −0.652 points (t −6.15); S2 43.7 vs 42.0, ΔCVaR −0.079 (t −3.53) (RESULTS 2.5). The sleeve holds cash part of the time, so "off" is a higher-exposure account.
  - In the domain sweep, venue_decision_integrated-H5 found the sleeve lowered in-sample CAGR from 56.36% to 49.93% and deepened MaxDD from −47.5% to −65.6% (85 USD, cex0; `hypotheses.json`).
  - D11.5 found the harvest ladder's net SR 0.73 (90% CI 0.25-1.23), "eligible" at 85 USD (RESULTS 2.23).
  - V0.11 could not replay the strike-day rule or the R3 test gate; both were absent from every policy (out/B4 B4.2, D-B4-3).
  - The frozen harvest_walk chose k 1, m 2, widen 1 every January 2016-2026 at both fees (out/B4 B4.2).
  - The harvest's own R3 pass used 2022-01-01..2026-11-08 (app/harvest.py docstring (C)), so S2 is not fresh for the harvest either.
- **The range bid adds downside risk.** V7ns minus v7z: ΔCVaR −1.217 points (t −4.69) in S1 and −0.495 (t −3.15) in S2. v7z costs CAGR: 84.0 vs 86.4 in S1, 38.6 vs 43.7 in S2 (RESULTS 2.4, B3.1). This is a known risk/return trade-off with forward records already in place (RESULTS 7 item 4), so no new arm is proposed: it is an owner decision.
- **Dip-buys gated by trend (B3.3) were untestable as designed.** Power at δ* was 0.000 (`out/power.csv`). The fix round found 1,250 of 2,922 S1 days and 569 of 1,438 S2 days without idle cash at 85 USD (RESULTS 2.4, verification item 1).
- **Sleeve stops cut risk but cost P&L.** B3.4-dd_stop cut CVaR by 57-99% but failed P&L non-inferiority in every cell (RESULTS 1.2, 2.4).
- **Execution.**
  - B5.1 (immediate vs maker-first chase at 0/0 fees): power 0.079. The fit window favoured immediate execution; the 5 held-out events went the other way (RESULTS 2.6).
  - The paired per-event standard deviation implied by B5.1's fit-window confidence intervals is about 14 bp under rule R1 and about 20 bp under R2. Computed here from out/B5 B5.1: (0.96 + 2.96) / 2 / 1.645 × √139 = 14.0 bp. This is used below only as a noise scale.
  - After a V7ns target change the price keeps moving in the trade's direction: +27.25 bp at 4 h (95% CI 2.42-53.00), +65.74 bp at 12 h, +90.48 bp at 24 h (out/B5 B5.4).
  - The execution study timed orders one day after the engine's trade (`app/execlearn.events_from_v7`; out/B5, "Data and events").
- **Deposits.** D1.1 failed in 0 of 11 cells, D1.2 and D1.3 failed, and D1.4 (the glide dial) is an owner option (RESULTS 2.12). Immediate deployment beat a 4-week DCA in 95.4% of 108 windows (recommendations.md B.4, GV Q6).
- **Forward power is low by construction.**
  - O'Brien-Fleming power is about 0.39 at IR 1 over 730 days (PREREG 2.10).
  - The risk-family rule never reaches 80% on the IR grid up to 4; its largest power is 0.593. The return rule's MDE80 is IR 2.04-2.56 (RESULTS 1.5).
  - B7.5-4h's forward power is 0.036-0.146 (RESULTS 1.5).
- **Machinery and data still open.**
  - D11.1 (GTD dead-man's switch) is inconclusive until the outage-length distribution is measured (RESULTS 2.23).
  - The D5 review flags must be settled before any vault record is hashed (RESULTS 6.1 item 1).
  - lib defects must be fixed before reruns (RESULTS 6.3).
  - trade.cex.io refused the research client with HTTP 403 (RESULTS 6.2).
- **The 28 frames before V0.11 (9.9.24).** No realizable percentage was found on any frame at a 0.55-0.60% round trip. The walk-forward learner's gross per action was 0.0002-0.09% for frames up to 12 h; for 2 d-1 w the gross was mostly BTC's drift while held (`research_9.9.24/RESULTS.md`, bottom line and the learner table).

---

## 3. Power sketch (this design, outcome-free)

Full output: `power_sketch_out.md`. The model is iid normal, which is optimistic for fat-tailed, clustered differentials. PREREG-2's batch L must redo these numbers on `lib.synthetic` worlds before any outcome is seen. IR is the annualized mean over the annualized SD of the daily differential (365 days a year), with the fixed-b HAC t (Bartlett, b = 0.1).

Power of a money arm by pass rule:

| IR of d_t | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|
| V11 (t ≥ 3.8 in S1 and in S2) | 0.00 | 0.01 | 0.03 | 0.22 | 0.60 |
| POOL (t ≥ 3.8 pooled, same sign in S1, S2, S3) | 0.05 | 0.16 | 0.40 | 0.84 | 0.97 |
| DOWN (two-sided 0.05/6 pooled, same sign) | 0.11 | 0.31 | 0.61 | 0.90 | 0.97 |
| POOL, harvest span (S1 = 2016-2021) | 0.03 | 0.12 | 0.31 | 0.77 | 0.96 |
| DOWN, harvest span | 0.09 | 0.26 | 0.51 | 0.88 | 0.97 |

Forward power, `seqtest.judge` (mSPRT r = 0.1) read daily for 730 days:

| α | IR 1 | IR 2 | IR 3 | IR 4 |
|---|---|---|---|---|
| 0.025 (as coded in hvgate G1) | 0.07 | 0.44 | 0.89 | 1.00 |
| 0.00625 (vault α split over 8 records) | 0.02 | 0.27 | 0.78 | 0.98 |

Forecast arms, approximating the DM t by g√n/κ, with Holm over 2 arms and a pass needed in both S1 and S2. Power at g = 3% (the δ* of rule (c) for a 2% bar):

| frame | κ = 0.3 | κ = 0.5 | κ = 0.8 |
|---|---|---|---|
| 4h | 1.00 | 1.00 | 0.93 |
| 12h | 1.00 | 0.89 | 0.43 |
| 1d | 0.97 | 0.56 | 0.16 |
| 1w | 0.16 | 0.03 | 0.01 |

κ is 0.26-0.46 for QLIKE on BTC (forward_data_plan.md Q6). For a pinball-loss target it is not known, and batch L measures it on synthetic paths.

Paired execution events, effect 2 bp a trade: 303 events give 80% power at a paired SD of 14 bp, which is 21.6 years at 14 events a year. At an SD of 5 bp, 39 events suffice.

**What the sketch decides.**
- Under V0.11's per-window hurdle, no money arm with IR < 1.5 can pass. This is why every V0.11 money arm was descriptive-shadow.
- R-POOL and R-DOWN bring 50% power to IR ≈ 1.0-1.2. That is still a large effect for a sleeve or overlay, so each money arm's label depends on a tracking error that batch L must measure.
- Forward money records can only confirm effects with IR ≳ 2-3 within two years. Most forward records below are therefore labelled forward-descriptive in advance.
- Forecasts on frames of 4h to 1d are the only well-powered tests on the 28 frames; weekly and longer frames are descriptive.

---

## 4. The owner's items, turned into hypotheses (or not, with the reason)

| owner item | what PREREG-2 should test | what it should not test, and why |
|---|---|---|
| **The fixed 0.5% move policy** (`move_policy`, app/minmove.py (C)) | **A4 MM-CENSUS** first: the share of each decision the policy changes. **A5 MM-OUT** only if A4 finds ≥ 5% of money decisions changed: an equivalence test of the outcome. | No outcome test before the census, because the effect may be zero by construction. The harvest target is lv × (1 + max(m·vol, floor)) with m = 2 (out/B4 B4.2) and vol the SD of the last 30 daily log returns (app/harvest.py (C)). The floor binds only when vol < floor / m: 0.15% for stage 0 at the measured 0% (floor 0.3%), 0.25% for the policy (0.5%), 0.40% for stage 0 at the declared 0.25% (0.8%). That is a prior that such calm months are rare; it was not computed here. The other places the policy decides: the swing target, which has no stage-0 floor, and two reports with no money path (minmove.DECISIONS). |
| **The harvest R3 gate ledger and the softened gate** (app/hvgate.py H61-1..3 (C)) | **A2** in-sample (the R3 gate reconstructed walk-forward: 'buy', 'soft' vs 'gated'). **A3**: rule G1 forward, as coded. And first **A1**: does the sleeve itself earn its exposure? | A3 alone: it can confirm only IR ≳ 2-3 in two years (section 3). |
| **The two-way real/shadow layer with calibrating twins, proposals only** | **C1 TW-FID** (prerequisite), **C2 TW-SWITCH** (switch rules on synthetic worlds), **C3 TW-FILL** (the twin's fill model calibrated to market state), **C4 TW-CAL** (parameter recalibration; expected null). The twins are the forward instrument of A1, A3, A5 and B3. | Twins that *choose mechanisms* by market state: the market-state detector that switched mechanisms failed (charter §3). Every twin variant is a registered trial; at most 4 promotable twin variants at once (α split: PREREG 2.10). |
| **Counter-moves inside trends** ("rises within falls and falls within rises"; B3.3 failed) | **B1 CM-CENSUS** (descriptive, every frame with n_eff ≥ 30). **B2 CM-Q** (a magnitude forecast: does knowing the trend state improve the forecast of a candle's counter-move depth?). **B3 CM-LADDER** (conditional forward twin). | No money re-test of B3.3. Its power was 0.000. The family's prior is low ("gating to sideways lowered returns in 10 of 10 earlier tests", PREREG B3.3). Direction from price alone is closed (charter §3; 9.9.24). The counter-move's money use in the bot is the harvest ladder, which A1-A3 test. |
| **Deposit timing** | **E4 DEP-FID** only: deployment latency and the sub-lot remainder at the real minimum. | No timing arm: D1.1 failed 0/11, D1.2 and D1.3 failed (RESULTS 2.12). There is no new design reason. |
| **Execution at maker 0%** | **E1 EX-LAG** (decision-to-fill lag, costed with B5.4's drift curve), **E2 EX-FEE** (realized fee by order type and the fee-balance watch), **E3 GTD-OUT**. | The paired maker-vs-immediate test (E5) needs about 300 events at 2 bp (section 3), and the money at stake is a few bp a trade × about 14 core events a year. 155 target changes in 2016-2026 is the count in out/B5 "Data and events". |
| **The 28 frames** | B1 and B2 (frames 1h-1d powered; ≥ 1w descriptive; ≥ 4M "reported only" or "not decided" by `tf28.sample_verdict`), R-FRAMES (all phases), D2 CORE-24 and R-CLOCK (all 24 decision hours). | A re-run of 9.9.24's 276 cells at 0% fee. The fee change is a design reason, but every turnover-raising pass must also survive the declared 0.25% (PREREG 2.6), which 9.9.24 already failed at. Gross per action for frames up to 12 h was ≤ 0.09%, below spread plus drift (9.9.24). |

**n_eff per frame** (computed here with `tf28.n_eff` from the window lengths only; S1 = 2,922 days, S2 = 1,438 days):

| frames | S1 n_eff | S2 n_eff | status |
|---|---|---|---|
| 4h | 17,532 | 8,628 | measured |
| 1d | 2,922 | 1,438 | measured |
| 1w | 417 | 205 | measured |
| 1M | 96 | 47 | measured |
| 2M | 48 | 23.6 | S2 "reported only" |
| 4M | 24 | 11.8 | "reported only" |
| 1Y | 8 | 3.9 | "not decided" |

---

## 5. Candidate cards

Fields in each card:
- **Q**: the question.
- **Why**: why it serves the goal.
- **V0.11**: the link to V0.11 and how the trial is counted.
- **Data**, **Endpoint**, **Bench** (benchmarks), **Family**.
- **δ\***: the effect of interest, with its rule and source.
- **Power**: in-sample (IS) and forward (FWD).
- **If pass / if fail**: the consequence category.
- **Arms**: the number of arms.

### A. The money already at work: the harvest sleeve

**A1 HV-MATCH: the harvest sleeve against its own exposure** (rank 1)
- **Q.** Over S1h (2016-01-01..2021-12-31) and S2, is the sleeve's daily return different from an exposure-matched twin? The twin holds e_{d−1} (the sleeve's BTC share of sleeve value at the previous close) in BTC from close to close, and cash otherwise (no interest, as V7ns `no_rf`).
- **Why.** The sleeve trades real money. Every earlier verdict on it compared it with an account of different exposure (section 2), so none says whether the ladder's buying and selling add or lose money beyond its exposure. A drag found here moves the account toward V7ns (a lowering). The domain sweep put this test first in the V0.12 research wave, before any new sleeve work (recommendations.md B.1 row 3, B.2).
- **V0.11.** Re-test of B4.2-off (tricks_lore-H7) and of venue_decision_integrated-H5 (merged into B3.1's report). **Design reason:**
  - a new benchmark: exposure-matched instead of "budget in the core";
  - a new endpoint: the return difference instead of account CVaR, which mixed exposure with skill;
  - the R3 gate (A2) is in the construction; it was absent from every V0.11 policy (out/B4 B4.2).

  It registers in F-SLEEVE.
- **Data.**
  - Bitstamp 5-minute bars, with 2014-2015 as burn-in.
  - The B4.2 harvest port with its hooks (out/B4 B4.2), after the lib fixes of RESULTS 6.3.
  - The live lot rule N = min(20, ⌊value / (minimum × 1.02)⌋) with the PREREG 2.6 minimum.
  - 85 USD and 250 USD; fees of 0% + 2 bp and 0.25%.
- **Endpoint.** x_d = r_sleeve,d − e_{d−1} r_BTC,d, as an annualized mean with the fixed-b HAC t. Secondary: the d_t of PREREG 2.8 against the twin. Descriptive: the sleeve against hold, and the account (core + sleeve) against V7ns at the same capital, with the 24-clock band (R-CLOCK).
- **Bench.** The exposure-matched twin (primary); hold; V7ns; the live rule (the coded sleeve).
- **Family.** F-SLEEVE.
- **δ\*.** Rule (c): 2 points a year at the sleeve, either sign. For context, venue_decision_integrated-H5's −6.4 points was against a different-exposure account.
- **Power.**
  - IS: under R-DOWN the drag side has 0.51 at IR 1.0 and 0.26 at IR 0.75 (harvest span). With δ* = 2 points, IR ≥ 1.0 needs a tracking error ≤ 2%/yr at the sleeve. That tracking error is unknown; batch L measures it on synthetic minute paths and assigns the label before outcomes.
  - FWD: forward-descriptive (needs IR ≳ 2).
- **If pass (drag, S3 of the same sign).** A shadow family "sleeve off, budget at the core's exposure" and an **owner proposal** to shrink or retire the sleeve (a lowering; still approval and the 24-hour wait, PREREG 2.12).
- **If positive.** Report only. The sleeve stays as the owner set it, and any raise waits for L3.
- **Arms.** 2: 85 USD decides, 250 USD for the planned account size. Plus 1 forward record, scored and not promotable.

**A2 HV-GATE-IS: what the R3 gate costs or saves, reconstructed** (rank 2)
- **Q.** Reconstruct the R3 gate walk-forward on the ladder's own record from 2014, with the arithmetic of `registry.r3_remark` (C): closed lots plus open lots marked at each close. The gate is open when the mean is > 0, t ≥ 2.4 and at least 3 of the last 5 calendar years are positive; it can close only after at least 30 closed lots. Then compare, from 2016:
  - 'buy': buys whatever R3 says;
  - 'soft': a quarter lot while R3 fails and t > −1.96, raised to the minimum and never above the full lot (hvgate H61-3 (C));
  - 'gated': the live rule.
- **Why.** Since V0.08 the real harvest takes no new buy while R3 fails, and the V0.10 field run showed the gate closed for days (app/hvgate.py docstring (C)). The owner asked.
- **V0.11.** New: the gate was not replayable (out/B4 B4.2, D-B4-3). Closest V0.11 evidence: sleeve drawdown stops cut risk and cost P&L (B3.4-dd_stop, RESULTS 2.4). Registers in F-SLEEVE.
- **Data.** As A1.
- **Endpoint.** The daily sleeve-return difference (variant − 'gated'). Secondary: d_t. Descriptive: days closed, lots skipped, and the P&L of each closed episode.
- **Bench.** 'gated' (live); hold.
- **Family.** F-SLEEVE.
- **δ\*.** Rule (c): +2 points a year at the sleeve.
- **Power.** IS: loosening the gate raises risk, so R-POOL applies: 0.31 at IR 1.0 and 0.77 at IR 1.5 (harvest span). The difference is zero until the gate first closes, which dilutes IR; batch L labels the arm.
- **If pass.** Evidence for A3 only. A proposal to loosen the gate also needs A3's 'costs' verdict (L3; PREREG 2.12: nothing loosens before L3).
- **If 'gated' wins or the result is neither.** Report; the gate stays.
- **Arms.** 2. The reconstruction is one reading, fixed now.

**A3 HV-GATE-FWD: rule G1 forward, as coded** (rank 4)
- **Q.** H61-2/3 on live prices: 'buy' vs 'gated' and 'soft' vs 'gated'. Judged by RULE G1 (app/hvgate.py (C)): mSPRT r = 0.1, α 0.025 each, at least 28 days and 7 gate-closed days, on the 28-day grid from 2027-01-10. G1 was written 2026-12-17, before any live result.
- **Why.** It is the only route by which the gate can be loosened (L3).
- **V0.11.** None. The bot's register already counts the loop families `hv_r3_buy` and `hv_r3_soft`. PREREG-2 registers the same two trials once and hands them over without double counting.
- **Endpoint.** The daily excess return over 'gated'.
- **Bench.** 'gated'.
- **Family.** F-SLEEVE (forward).
- **δ\*.** Half of A2's in-sample IR (the D5b rule of PREREG 2.10). A2 is the in-sample run of the same comparison, which 2.10 allows for forward planning only.
- **Power.** FWD: 0.44 at IR 2 and 0.89 at IR 3 at α 0.025; 0.27 and 0.78 at a split α of 0.00625 (section 3). Forward-descriptive unless A2's in-sample IR is ≳ 4.
- **If pass.** 'costs' gives an **owner proposal** (as coded; never applied).
- **Arms.** 2.
- **Open point.** G1 uses its own α (0.05 over 2), while PREREG 2.10 splits α over every forward family. One must be chosen before the record is hashed.

**A4 MM-CENSUS: which decisions the fixed 0.5% move changes** (deterministic, P1)
- **Q.** For each decision listed in `minmove.DECISIONS`:
  - `hv_target` and `swing_target` (money);
  - `missed_need` and `cost_gate` (reports).

  Measure the share of decisions where the policy's value differs from stage 0, and the size of the difference. Two sources:
  - in-sample: a harvest replay of 2016-2025 at 0% and at 0.25%, counting lots whose target floor binds;
  - forward: the shadow ledgers that `minmove.record` writes.
- **Why.** The owner asked, and the census decides whether A5 can have any power (section 4).
- **Family.** Deterministic.
- **Consequence.** An owner report, and the gate for A5.

**A5 MM-OUT: outcomes where the policy changes decisions** (rank 6; conditional)
- **Runs only if** A4 finds ≥ 5% of money decisions changed, in-sample or in the first 90 forward days. Otherwise it is recorded "not run: the policy does not bind" (counted).
- **Endpoint.** The sleeve P&L difference, policy 'on' minus stage 0, on the same prices. In-sample replay plus a forward twin pair. TOST equivalence with a margin of ±1 point a year at the sleeve.
- **Bench.** The stage-0 threshold (live while `mode = shadow`).
- **Family.** F-SLEEVE.
- **δ\*.** 0, an equivalence claim; the margin is from rule (c)'s non-inferiority form.
- **Power.** Likely ≥ 0.5 if it runs: the difference is zero on most days, so its tracking error is small.
- **If equivalent.** Owner card: "the choice changes nothing measurable".
- **If different.** **Owner proposal**. Lowering a real-money floor waits 24 hours (`minmove.loosens()` (C)).
- **Arms.** 1.

### B. Counter-moves inside trends, across the 28 frames

**B1 CM-CENSUS: counter-move census** (deterministic, descriptive, P1; it runs after B2's specification is hashed, so it cannot shape B2)
- **Q.** For every frame with n_eff ≥ 30 in both windows (1m..1M), describe the depth of the counter-move inside each candle, by the trend state known at the candle's open:
  - dd_in in up-state candles and ru_in in down-state candles, scaled by σ̂ (`app/tf28.py` definitions: the certain fall or rise inside the candle from a price already printed);
  - by year and by volatility tercile, with which child frame made the counter-move (`candlex.decompose`).

  2M-6M are "reported only" and frames of 1Y and longer are "not decided" (`tf28.sample_verdict`).
- **Why.** The owner's question, answered by measurement and not by assumption. The same instruments showed that "a green candle made its low first" was wrong for about 13% of candles (9.9.24, candle structure).
- **Family.** Deterministic.
- **Consequence.** Owner card. No threshold anywhere may be set from it.

**B2 CM-Q: is counter-move depth better forecast with the trend state known?** (rank 3)
- **Q.** Parent frames 4h and 1d. The trend state s at the parent's open is up if the previous engine-day close is above its 200-day average (B3.3's gate B, PREREG B3.3), else down. The target is y = dd_in if s is up and ru_in if s is down, scaled by σ̂_P (HAR σ̂ of PREREG 2.5 × √(frame length / 1 day)). Two models, both expanding empirical quantiles of y/σ̂_P, label-closed (PREREG 2.3):
  - **cond**: uses only parents of the same state and target type;
  - **blind**: uses all parents of the same target type.

  Forecast 19 quantiles, τ = 0.05..0.95.
- **Why.**
  - It turns the owner's counter-move question into a magnitude forecast, the kind of question this market has repeatedly shown to be predictable (charter §3: magnitude predictable, direction not). It avoids direction, which is closed.
  - It tells the owner how deep a fall inside a rise, or a bounce inside a fall, typically is.
  - It is the input B3 needs to space harvest buys.
- **V0.11.** A new use. Related earlier trials enter its N: B3.3 (trend-gated dip-buys, F-SLEEVE), the 9.9.24 `frames28` BACKFILL line (n 28; its "pull" entries chose dip depths per frame), and B7.4 and B7.6 (distribution and touch forecasts, F-DIST). Registers in F-DIST.
- **Data.** Bitstamp minutes into tf28 frames, S1 and S2, S3 kill-only. 4h is scored at the four hourly anchors (00, 01, 02 and 03 UTC; `candlex` anchored windows) and pooled (R-FRAMES). 1d is scored on the engine day (PREREG 2.2).
- **Endpoint.** The mean pinball loss over the 19 τ (a CRPS approximation). Relative gain g = 1 − L_cond / L_blind.
- **Bench.** The trend-blind model. Its quantiles are also reported against the B7.5-4h band at 4h, with no pass rule.
- **Family.** F-DIST.
- **Pass.** g ≥ 2% and DM-HLN one-sided p < 0.05 after Holm over the 2 arms, in S1 and in S2, with S3 of the same sign. For 4h, every phase must also have the same sign.
- **δ\*.** Rule (c): g = 3%.
- **Power.**
  - IS: 4h ≥ 0.93 for κ ≤ 0.8. 1d: 0.97, 0.56 or 0.16 at κ 0.3, 0.5 or 0.8 (section 3). κ is measured in batch L on synthetic paths.
  - 1w (n_eff 417 / 205): ≤ 0.16, so descriptive only.
- **If pass.** A **weight-0 source**: counter-move quantiles by trend state, scored in the forward vault. It feeds B3 and the owner's risk card. No live band changes (PREREG 2.12).
- **If fail.** The trend state adds nothing to σ̂ for counter-move depth; recorded.
- **Arms.** 2, plus 1 descriptive run (1w).

**B3 CM-LADDER: conditional twin** (rank 9)
- **Runs only if** B2-4h passes. A forward harvest twin whose next buy level uses B2's conditional median depth × σ̂ in place of k·vol, with the 1% floor and the target rule unchanged.
- **Bench.** The live-rule twin.
- **Family.** F-SLEEVE.
- **δ\*.** Rule (c): +2 points a year.
- **Power.** FWD only: forward-descriptive (needs IR ≳ 2).
- **If pass.** A **shadow family**; any real use is an owner proposal after L3.
- **Arms.** 1.

### C. The two-way real/shadow layer

**C1 TW-FID: twin fidelity** (deterministic prerequisite, P0)
- **Q.** Does a twin running the live rule with the live configuration, on the same prices and with the measured fill model, reproduce the real account? Criteria:
  - the daily absolute value difference is ≤ 5 bp of equity on ≥ 95% of days;
  - the cumulative tracking error is ≤ 0.5 points a month over the first 90 days;
  - the twin passes off- and shadow-equivalence under each `halt_mode` (recommendations.md §0.3 items 1-2).
- **Source.** The 0.5-point monthly fidelity band from goal_feasibility.md R2, and paper-vs-live parity (oss_bots_architecture-H8).
- **Why.** Every twin comparison, and every proposal built on one, rests on it.
- **How it runs.** Computed privately on the owner's machine; only pass or fail is published.
- **If pass.** Twins may carry forward records.
- **If fail.** Every twin record is labelled "unfaithful" and supports no proposal.

**C2 TW-SWITCH: the two-way switch rules** (deterministic, synthetic, P0)
- **Q.** For the promotion rule (PREREG 2.10) and the demotion rules (the harm e-process with a kill at e ≥ 20, and the return harm bound), measure on `lib.synthetic` worlds, at the variance of the real-vs-twin differential that C1 measures:
  - the false-demotion rate over 730 days under the null (bound 5%);
  - the detection delay at IR −2.
- **Note.** It needs the D5 review flags settled first (RESULTS 6.1 item 1).

**C3 TW-FILL: a twin fill model calibrated to market state** (rank 5)
- **Q.** Does a twin fill model calibrated walk-forward on the real sleeve's own fills predict those fills better than the static 0.05% trade-through? The calibrated model sets the trade-through by volatility tercile and spread bucket, choosing among hvgate's 0.05%, 0.10% and 0.15% steps by the fill audit (C).
- **Why.** "Calibrate to market state" in its testable, data-dense form: learning where data is dense (recommendations.md B.5, CL-R10). It makes every twin comparison more faithful.
- **V0.11.** Related to B5.2 and B5.3 (F-EXEC). B5.3 found the minute trade-through proxy unbiased (pooled ratio 1.026, RESULTS 4). New. Registers in F-EXEC.
- **Endpoint.** For each real order, the Brier score of fill / no fill within the order's life and the MAE of fill time. Daily absolute twin-vs-real value error. A paired DM test.
- **Bench.** The static model.
- **Family.** F-EXEC.
- **δ\*.** Rule (c): 15% lower MAE (the B5.1 D_nf default, PREREG 2.8).
- **Power.** FWD: about 120-270 paired fills for 50%, at a per-fill dispersion of 1-1.5 × the mean loss. With about one fill a day, it is decisive within the 730-day box.
- **If pass.** A **weight-0 source**: the twin and research fill model (PREREG 2.12, "a model adopted for research").
- **Arms.** 1.

**C4 TW-CAL: a twin that recalibrates its parameters** (rank 7; expected null)
- **Q.** The harvest twin re-chooses k and m on the 28-day grid by the frozen harvest_walk on the trailing 365 days, instead of each January on all earlier years. Does it beat the fixed twin?
- **Why.** This is the owner's "twins that calibrate", in the only form the evidence allows. Market-state switchers failed (charter §3), and adaptive weights are expected not to beat a fixed blend (continuous_learning-H3). Forward proof is required for any adaptive version (continuous_learning-H9).
- **V0.11.** Not run there; new. Registers in the new family F-TWIN.
- **Endpoint.** The daily sleeve-return difference.
- **Bench.** The fixed twin.
- **Family.** F-TWIN.
- **δ\*.** Rule (c): +2 points a year.
- **Power.**
  - IS: as a kill screen (R-POOL 0.31 at IR 1). If its in-sample sign is negative, the forward record is not started (counted).
  - FWD: forward-descriptive.
- **If pass.** An **owner proposal** after L3 only; never automatic (recommendations.md §0.1-5, T3).
- **Arms.** 1: an in-sample run and a forward record.

### D. The core: fidelity, the claim, the short leg, the goal bands

**D1 CORE-PIT: can the live core return to V7ns's value input?** (deterministic, P1)
- **Q.** A free point-in-time realized cap (a pruned node or a cloud batch; forward_data_plan.md Q2, R7) can rebuild the MVRV expanding percentile. Does it reproduce the frozen Coin Metrics value on 2014-01-01..2026-05-23, with Spearman ≥ 0.98 and the same side of the 0.10 / 0.90 bands on ≥ 99% of days? Which inputs remain missing? Exchange flows have no free source (forward_data_plan.md Q2).
- **Why.** The live core has run C9b-Mayer since 2026-05-24 (PREREG 2.10). Its CAGR against V7ns was +6.5 points in S1 and −16.5 in S2 (out/B4 B4.4). Returning toward V7ns is a fidelity decision, not an alpha claim. The money test of C0 against C9b-Mayer cannot be powered: B4.4's arms had power 0.000 (`out/power.csv`).
- **Family.** Deterministic: a data-equivalence test; it reads no returns.
- **If pass.** An **owner proposal** to restore the value input; it is a core change, so it needs approval and the 24-hour wait. A partial restoration (MVRV without flows) is a new core variant: it is counted in F-FALLBACK and run as a forward-descriptive twin beside C9b-Mayer.

**D2 CORE-24: the core claim at every decision hour** (descriptive)
- **Q.** For each of the 24 decision hours (the engine of D14.4), the Ledoit-Wolf ΔSharpe of V7ns − hold and of C9b-Mayer − hold. Report the share of hours with one-sided p < 0.05, and the median.
- **Why.** "Beat hold", measured honestly: it gives R-CLOCK its benchmark band.
- **Family.** F-CORECLAIM: 48 runs, counted, no α.
- **Consequence.** The owner's goal card.

**D3 GF-BAND: forward calibration of the planning band** (rank 10)
- **Q.** goal_feasibility-H1, re-specified. The written pass (coverage ≥ 80% by a binomial lower bound over 24 months) would fail correctly calibrated bands about 71% of the time. Computed here: a 90%-covered band gives ≥ 23 of 24 months inside with probability about 0.29, and 23 of 24 is the least count whose one-sided 95% lower bound clears 0.80. The re-specification is a kill: the band fails if the upper 95% bound of its coverage is below 0.80, or if one side holds more than 2/3 of the misses.
- **Bench.** Nominal 90%.
- **Family.** F-GOAL (new).
- **Power.** Weak (24 monthly points). Computed here with exact binomial and Clopper-Pearson bounds: the kill fires when 15 or fewer of the 24 months fall inside the band. That happens with probability 0.000 at a true coverage of 0.9, 0.036 at 0.8, 0.275 at 0.7 and 0.672 at 0.6.
- **If it holds.** A **weight-0** planning band for item 3 of the 10-point scorecard (goal_feasibility.md R2).
- **If it is killed.** Widen the band by the pre-set rule (goal_feasibility-H1).
- **Arms.** 1 (forward).

**D4 SL-FWD: V7's short, forward** (rank 8)
- **Q.** short_leg_small_venue-H1, given a promotable record: a keyless shadow of V7's short at one fine-lot perp venue, with real public funding, fees and lot rounding. Measured: its tracking of the venue model, and d_t against the core-only twin.
- **Why.** The short is V7's lead over V7ns (charter §3: +8.2 points a year). It is scored today without a promotable record (RESULTS 7 item 4).
- **Family.** F-SHORT (V0.11 N 3).
- **δ\*.** Half of the venue model's in-sample d_t (the D5b rule).
- **Power.** FWD: forward-descriptive. The risk rule peaks at 0.593 on IR ≤ 4 (RESULTS 1.5).
- **If pass.** Evidence for the owner's venue decision (recommendations.md B.7 routes); an **owner proposal** only.
- **Arms.** 1.

### E. Execution and deposits (deterministic, except E5)

- **E1 EX-LAG** (P1).
  - For every core decision: the time from the engine's decision bar to the last fill, and the shortfall against the decision price. Each is costed with B5.4's drift curve (+27 bp at 4 h, +66 at 12 h, +90 at 24 h; out/B5 B5.4).
  - Also check whether any live path inherits the one-day timing of `execlearn.events_from_v7` (out/B5, "Data and events").
  - Consequence: an **owner proposal** if the mean lag cost exceeds 3 bp (the bound of venue_decision_integrated-H2).
- **E2 EX-FEE** (P0, forward).
  - The realized fee per order type from fills (execution_small-H8V), and the fee-balance watch (oss_bots_architecture-H11V).
  - Every sleeve result here assumes the measured 0%. If it lapses, the declared 0.25% applies (PREREG 2.6), and turnover-raising results must be read at that level.
- **E3 GTD-OUT.** D11.1 rerun with the bot's measured outage-length distribution, which RESULTS 2.23 names as the missing input.
- **E4 DEP-FID.**
  - The share of deposits invested at the V7ns target within one decision step.
  - The sub-lot remainder and its cost at the real minimum (deposits_custody_tax-R1; PREREG 2.6).
  - No timing arm (section 4).
- **E5 EX-PAIR** (optional; not in the recommended set).
  - The real order runs maker-first, and a shadow replays immediate collared execution on the recorded book, paired by event.
  - Re-test of B5.1 (F-EXEC). Design reason: real fills and a paired forward design; B5.1 had 5 held-out events and no CEX.IO prints (RESULTS 2.6, 6.2).
  - Power: 303 events at an SD of 14 bp (section 3), so forward-descriptive for many years. Recommended only if the fee regime changes (E2).

### F. Guards and integrity (deterministic, P0)

- **F1 GUARD-ACC.** The shipped V0.11 code must pass the injected-fault tests that its reference designs passed:
  - D8.1, D8.2, D8.3, D8.4, D8.6;
  - D9.2, D9.3, D9.5, D9.6;
  - D10.4 arm C and D10.5;
  - D9.1 and D9.4-fix2 after sign-off (RESULTS 4, 7 item 5);
  - plus recommendations.md §0.3 items 3-7: exits never blocked, no risk raise, restart persistence, registry, and the crash-day replay.

  It is counted in an "integrity / safety" family, kept separate from the trading families (recommendations.md A.5).
- **F2 INT-CAL.** The parameters that recommendations.md A.5 leaves to a pre-registered calibration, from the owner's own logs and published as aggregates only:
  - `N_exit`, `T_exit`, `N_unknown_exit`;
  - M5's k, m and k_lots;
  - `N_shadow`, `N_resume`, `T_clear` and the restart budget;
  - the points shares, the guardian's grace and the envelope's step-up;
  - the burn-rate minimum event count and the SLO targets.

  Same family as F1.

---

## 6. Ranking

Four scores, each 0-3. The score is G × T + C + O; prerequisites are ranked by run order, not by score.
- **G** (goal): 3 for real money at work now, 2 for a lever on the account's growth, risk or the measurement of the goal, 1 for indirect.
- **T** (testability): 3 for ≥ 50% power in-sample at δ*, 2 for possibly ≥ 50% depending on a nuisance batch L measures, 1 for forward-descriptive, 0 for untestable.
- **C** (cost): 3 for cheap, outcome-light and few trials.
- **O**: 1 if the owner asked.

| rank | id | G | T | C | O | score | statistical arms (trials) |
|---|---|---|---|---|---|---|---|
| 1 | A1 HV-MATCH | 3 | 2 | 2 | 1 | 9 | 2 (3) |
| 2 | A2 HV-GATE-IS | 3 | 2 | 2 | 1 | 9 | 2 (2) |
| 3 | B2 CM-Q | 1 | 3 | 2 | 1 | 6 | 2 (2) + 1 descriptive |
| 4 | A3 HV-GATE-FWD | 3 | 1 | 3 | 1 | 7 | 2 (2) |
| 5 | C3 TW-FILL | 2 | 2 | 2 | 1 | 7 | 1 (1) |
| 6 | A5 MM-OUT (conditional) | 2 | 2 | 2 | 1 | 7 | 1 (≤ 2) |
| 7 | C4 TW-CAL | 1 | 1 | 2 | 1 | 4 | 1 (2) |
| 8 | D4 SL-FWD | 2 | 1 | 2 | 0 | 4 | 1 (1) |
| 9 | B3 CM-LADDER (conditional) | 2 | 1 | 2 | 1 | 5 | 1 (≤ 1) |
| 10 | D3 GF-BAND | 2 | 1 | 3 | 0 | 5 | 1 (1) |
| – | E5 EX-PAIR (optional) | 1 | 1 | 2 | 1 | 4 | (1) |

B2 is ranked above A3 despite a lower score: A3's verdict cannot arrive within the box unless the effect is very large, while B2 answers an owner question in-sample with high power. A3 is kept anyway, because it is already coded and is the only L3 route for the gate.

Totals: 14 statistical arms (2 conditional), at most 17 trials, 2 descriptive entries (B2-1w, and D2 with 48 runs), and 14 deterministic entries.

**Forward α plan (to be fixed by PREREG-2 before any record is hashed).** Promotable forward families entering together:
- A3-buy, A3-soft, C4 (and A5, B3 if they start, each with its own later record; PREREG 2.10).

Weight-0 sources, with their own α split:
- C3, B2 (if it passes), and the existing B7.5-4h.

Forward-descriptive, scored with no α:
- A1-forward, D3, D4.

Keeping the promotable set at m ≤ 4 holds α/m at ≥ 0.0125 (section 3: A3 power 0.35 / 0.84 at IR 2 / 3).

---

## 7. Trial counting (register semantics of `research_V0.11/out/trials.jsonl`, `app/trials.py`)

- **The register.** PREREG-2 writes `research_V0.12/out/trials.jsonl` with the same fields:
  - `t`, `key`, `kind`, `family`, `name`, `by`, `status`, `sr`, `n`, `note`;
  - `key` = SHA-256 of the configuration, the data window and the code files, as PREREG 2.9.

  It reads `research_V0.11/out/trials.jsonl` read-only for N. Its first lines are V0.11's BACKFILL hand-over lines (RESULTS 1.6), so `count()` sees V0.11.
- **Re-tests.** A1 (re-test of B4.2-off and venue_decision_integrated-H5) and E5, if run (re-test of B5.1), register as kind `test` in the V0.11 family, with the note `retest of <V0.11 arm>; design reason: ...`.
- **Counted without being run.** A conditional arm that does not run (A5, B3) is registered and archived as "not run" and is counted, as V0.11 did for D11.6 (RESULTS 2.23).
- **Same trial, two registers.** Forward arms already counted by the bot's own register (A3 ↔ `hv_r3_buy`, `hv_r3_soft`) are one trial each. The hand-over to `trials.BACKFILL` must not double count them.
- **DSR N after V0.12** (V0.11 N from RESULTS 1.6, plus the V0.12 trials, plus the related earlier trials named in the cards):

| family | N |
|---|---|
| F-SLEEVE | 37 + up to 10 |
| F-DIST | 65 + 3, plus 28 `frames28` (BACKFILL) and the B3.3 keys as related searches |
| F-EXEC | 18 + 1 (+1 with E5) |
| F-SHORT | 3 + 1 |
| F-TWIN | 2 (new) |
| F-GOAL | 1 (new) |
| F-CORECLAIM | 12 + 48 runs (descriptive) |
| deterministic / integrity | 14 entries |

---

## 8. Not recommended for PREREG-2 (and why)

| item | V0.11 status | reason |
|---|---|---|
| B3.3 money re-test (crash-buy and ladder gated by trend) | failed; power 0.000 | No design reason gives it power at 85 USD: 1,250 of 2,922 S1 days without idle cash (RESULTS 2.4). Its prior was low before V0.11: "gating to sideways lowered returns in 10 of 10 earlier tests" (PREREG B3.3). Its question moves to B2 (magnitude) and A1-A3 (the harvest). |
| B3.4 sleeve stops, B4.2-e volatility-scaled limits | failed | The CVaR cut came with inferior P&L (RESULTS 2.4, 2.5). The R3 gate (A2) is the live analogue and is tested instead. |
| B4.1 shrunk-Kelly cap, B4.3 trend blend | failed | Risk/return trade-offs (B4.1-A: CAGR 38.4 vs 43.7 in S2; B4.3 blend-family PBO 0.643; RESULTS 2.5). An owner's static dial is a choice, not a test (recommendations.md B.4). |
| B4.4 price-only fallbacks | failed; power 0.000 | The S2 "recovery" was an artifact, not a near miss (RESULTS 2.5). D1 CORE-PIT asks the fidelity question instead. |
| B1, B2, B8, B9 crash flags and HAR add-ons | failed | Tail flags need about 85 episodes for a rate ratio of 2 (forward_data_plan.md Q6). Volatility add-ons do not reach the core's money path (volatility targeting of the core is [N], recommendations.md B.9). |
| B6.2, B10 short and multi-asset variants | failed; family gates not met | The F-SHORT and F-MULTI SPA gates were not met (RESULTS 1.2). The short is kept only as D4's forward record. |
| D1.1-D1.3 deposit timing | failed | 0 of 11 cells; 95.4% of windows favour immediate deployment (RESULTS 2.12; recommendations.md B.4). |
| A 9.9.24 re-run of the 28 frames at 0% fee | n/a (`frames28` BACKFILL, n 28) | Direction from price is closed (charter §3). Turnover-raising passes must survive the declared 0.25% (PREREG 2.6). Gross per action is ≤ 0.09% for frames up to 12 h (9.9.24). |
| B5.1 re-run in-sample | failed (power 0.079) | Same events; the only new data is S3, which is kill-only. See E5 for the forward version. |
| Choosing B7.5-4h's best phase | passed at 00 UTC only | Picking a phase after seeing results is data snooping. The forward record already scores all four phases (RESULTS 7 item 2). |
| D14.4 (b) tranching across hours | failed after the fix round | Reading-dependent; timing luck accepted (RESULTS 2.26). |
| A twin that switches mechanisms by market state | not tested | Charter §3 [N] (the regime detector that switched mechanisms failed). Only C4's pre-registered recalibration is allowed. |
| v7z / v7q (the range bid) | report-only; V0.06 families | The trade-off is already quantified (RESULTS 2.4) and the forward records exist (RESULTS 7 item 4). It is an owner decision. |
| Forward volatility sources (DVOL 1-minute, ETF first prints, F&G) | forward_only | These are weight-0 sources for sleeve bands only. They are outside the 25-arm budget; forward_data_plan.md Q6 gives their clocks. |

---

## 9. Open points for the PREREG-2 author and the owner

1. **R-DOWN and R-POOL** (section 1) change which money arms are testable at all. They are proposals for PREREG-2's method, motivated by V0.11's power table and not by any arm's estimate. They must be written and hashed before any run.
2. **The α of G1** (A3): the loop's own α (0.025 each) or the vault's α / m (PREREG 2.10). Decide before the record is hashed.
3. **Every in-sample arm here rests on the third use of S1 and S2.** For the harvest, S2 was also used by the R3 pass itself (app/harvest.py docstring (C)). A1 and A2 are L1 screens at most, and the forward records exist for that reason.
4. **The lib defects of RESULTS 6.3 must be fixed and accepted before any rerun.** A1-A3 use the B4.2 harvest port, B2 uses tf28 frames, and C2 uses lib_stats.
5. **The nuisance parameters that decide the labels** are measured on synthetic data before outcomes in PREREG-2's batch L:
   - the tracking errors of A1, A2 and C4;
   - κ for B2;
   - the fill dispersion of C3.
6. **Steps needing the owner's machine or a decision**, published as aggregates or pass/fail only:
   - C1, C3, D3, E1-E4 and F2 need the owner's machine;
   - D1 needs a data-source decision (node or cloud batch);
   - D4 needs a venue choice for the shadow.
