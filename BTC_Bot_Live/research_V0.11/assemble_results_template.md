# RESULTS: research_V0.11 (program level, assembled from every batch)

Assembled @@DATE@@ by `research_V0.11/assemble_results.py` from the batch result files `out/*/RESULTS_*.md`, in the batch order of PREREG section 1 (L, B1-B10, D1-D14, with D5b after D5). PREREG.md SHA-256 `@@PREREG@@` equals `out/prereg.sha256` (checked before and after the assembly; PREREG.md was not edited). The assembly ran no test, read no market data, read no S3 or forward-vault outcome, registered no trial and changed no verdict. Every number in sections 1 and 4-7 is quoted from a batch file or computed here by arithmetic on numbers printed in the batch files (marked "computed here"); section 2 copies each batch's verdict, family-test, consequence and verification-log sections verbatim, with an index of its deviations; section 3 lists every trial in the register.

**Evidence rung.** Everything here is at most L1 (in-sample screen) or L2 (replication; kill-only). Only the forward vault (L3) and an approved real ramp (L4) confirm (2.4). **No result of this PREREG changes a live parameter.** Every consequence is a shadow default, a weight-0 source, a forward record or a written owner proposal; a live change needs the owner's explicit approval and then the 24-hour wait, for tightenings too (2.12, charter section 6). Nothing here raises real-money risk.

**Headline.** Of the 40 statistical (test_now) entries, one arm passed: **B7.5-4h** (a conformal PID 4-hour band), and only at its pre-set evaluation phase; it becomes a weight-0 band source, labelled forward-descriptive, with no owner proposal. **No money arm passed, so no shadow family is created and D5b planned none.** The program's false-discovery calibration (D6.4) met its rule (FDR 0.000, FWER 0.000), so the verdicts stand as written and the tighter gate does not apply. Among the 77 deterministic entries, a set of order-path, restart and data guards met their tests as reference designs (shadow guards and acceptance tests for the V0.11 code), and a few owner reports and accountant questions follow; several results wait for an owner or architect decision (section 6).

## Contents

1. Program-level steps (D6 calibration, family verdicts, family corrections, cross-family Holm, D5b power and MDE, trial count)
2. Batch results in PREREG batch order (verbatim extracts, verification-log outcomes, deviation index)
3. Every trial in the register (2.9)
4. What passed and what it leads to
5. What failed or was inconclusive
6. Blockers and deviations
7. Forward-vault records to create

Source files:

@@FILES@@

`out/D2/RESULTS_D2_text.md` is a partial duplicate of `RESULTS_D2.md` (its sections from "Where the 85 + 25 USD calibration gap comes from" to the verification log, without the trial records); it is listed for completeness and is not copied again (D-RES-1).

## 1. Program-level steps

### 1.1 D6: the program's false-discovery calibration (printed next to every family verdict)

D6.4 (methodology-H10; `out/D6/program_fdr.json`): 50 null and 50 planted worlds that copy this PREREG's family structure (planned arm counts, S1 and S2 lengths, horizons), built only from series published before this PREREG and `lib.synthetic()`, run through the gate stack (S1 and S2 rule, family test, SPA gate, DSR and PBO bars, the 3.8 hurdles, the S3 kill). Monte Carlo SE of a 5% rate on 50 worlds: 0.031.

| gate | family test | FWER (max) | FDR (max) | power at IR 0.5 / IR 1.0 (share of planted arms passing) | null worlds with a pass |
|---|---|---|---|---|---|
| as written | **Holm (primary, D6.2)** | **0.000** | **0.000** | 0.000 / 0.089 | 0 of 50 |
| as written | StepM | 0.020 | 0.020 | 0.000 / 0.133 | 1 of 50 |
| tighter (D6.4) | Holm | 0.000 | 0.000 | 0.000 / 0.009 | 0 of 50 |
| tighter (D6.4) | StepM | 0.000 | 0.000 | 0.000 / 0.022 | 0 of 50 |

- **Decision (D6.4): FDR <= 10% and FWER <= 5% for the gate as written: met. The verdicts stand as written; the tighter gate (t >= 3.8 for every member of every family, StepM at FWER 1%, SPA p < 0.05) does not apply, and no pass is labelled descriptive-only (2.12).** The gate stack is conservative rather than leaky: at IR 1.0 only 8.9% of planted arms pass.
- **D6.2 (StepM vs Holm on the 143 loop rules, 200 seeds):** StepM's FWER 0.070 > 0.05 (point estimate, the convention fixed before the run), so **Holm is the primary family test in every family** (automatic, pre-specified); StepM is the cross-check everywhere below.
- **D6.3 contamination discount (2.11 e):** null 95th percentile of the best annualized SR and of the best t in one S3-like year with K = 145 tests: **2.59** (Newey-West t 2.94; K = 78: 2.49; K = 300: 2.73). Every S3 number in the batch files is printed beside it; an S3 t below 2.59 is consistent with selection noise.
- D6's modelling limits are in D-D6-6 (the entries' own extra conditions are not modelled; they can only remove passes, so the measured FWER and FDR are upper bounds in that respect).

### 1.2 Family verdicts

Holm is primary in every family (D6.2); StepM is the cross-check; the money families (F-RISK, F-SLEEVE, F-SHORT, F-MULTI) pass an SPA gate (p < 0.10) first; every pass also needs the arm's own conditions, the 3.8 hurdle where it applies, DSR >= 0.95 for a shadow family or a weight-0 money source, PBO < 0.25 in the money families, and the S3 kill (2.3, 2.8). **The D6.4 program FDR beside every verdict: gate as written FDR 0.000, FWER 0.000 (Holm primary); tighter gate not applied (its FDR 0.000).**

| family | members run (arms) | family gate | Holm (primary) result | DSR / PBO | arms passed | family verdict | D6.4 FDR / FWER |
|---|---|---|---|---|---|---|---|
| F-CRASH | B1.1 (2), B1.2 (2), B1.3, B1.4 (4), B2.1 (2), B2.2 (4 BTC + 2 ETH kill-only), B2.3, B2.4 (2, plus 2 co-primary from-origin readings), B8.4-tail: 23 Holm members | no SPA gate (forecast family) | final F-CRASH-wide Holm (computed here, table 1.3a): below 0.05 only B1.1-F4b 0.0092 (the flag **worsened** the log score) and B1.4-oiflush-E30 0.0352 (met its in-window rule, killed by the S3 rule); every other member 1.000 | DSR reported, no bar | 0 | **no member passes**; crash monitor keeps Layer 0 + F3/F4 at beta 0.4 fixed, labelled "uncalibrated" (B1.3) | 0.000 / 0.000 |
| F-SLEEVE | B3.1 (4 gate arms + range-bid report), B3.3 (4), B3.4 (3), B4.2-e, B4.2-off (+ B4.2-b decision rule, crash-buy shadow replay); B8.2 guard not run (gated) | SPA on the union of 25 cells: S1 0.0100, S2 0.0108 (met) | no run arm below 0.05 in both windows it needs (smallest within B3: B3.4-dd_stop 0.0178 in S1 but 0.5046 in S2); B4.2-e, -off 1.000 | DSR N 37: every required cell < 0.95 except the B3.4-dd_stop ladder cells (0.976 / 0.966 at B3's N), which fail P&L non-inferiority; PBO 0.000 (S2, 25 cells) | 0 | **no member passes**; coded V0.10 sleeve limits stay; audit numbers to the owner's risk card | 0.000 / 0.000 |
| F-RISK | B3.2-M0 (B3.2-M* not run: no crash input passed), B4.1-A, -B, -C, B4.3 (+ 4 descriptive component runs); also reported vs v7z | SPA S1 0.0002, S2 0.0000 (met) | Holm (5 arms): B4.1-A 0.0025 and B4.3 0.0306 met the family test; others 1.000 | DSR N 77: B4.1-A 0.714, B4.3 0.000 (both < 0.95); PBO 0.000 (S2, 6 cells); B4.3 blend-family PBO 0.643 (>= 0.25) | 0 (B4.1-A: CAGR 38.4% vs V7ns 43.7% in S2, outside the 1-point margin; B4.3: own rule and blend PBO) | **no member passes**; "how much to bet" has no tested rule; the blend stays an owner risk preference (observation record beside C8) | 0.000 / 0.000 |
| F-FALLBACK | B4.4-PL, B4.4-VWAP (+ PL+1y robustness) | no SPA gate | PL 1.000, VWAP 1.000 | DSR N 68: 0.183, 0.159 | 0 | **no member passes**; the Mayer (C9b) fallback stays. In S2 the price-only percentiles never enter the 0.10 / 0.90 bands, so the S2 targets carry no override (B4 fix round 2) | 0.000 / 0.000 |
| F-CORECLAIM | B4.5 (10 descriptive runs) | none (descriptive) | none | none | n/a | descriptive record for the owner's goal card | 0.000 / 0.000 |
| F-EXEC | B5.1 (policy + 4 D_nf), B5.2, B5.3, B5.4, B5.5 (2), B5.6 (2) | no SPA gate | Holm over the 6 arms with a decision p: B5.1-policy 0.0012 (own rule not met: the 5 held-out events go the other way), others >= 0.987 | none | 0 (B5.3 took its "no haircut needed" branch) | **no member passes**; maker-first chase (h4), flat 2 bp cost and the minute trade-through fill proxy stay | 0.000 / 0.000 |
| F-SHORT | B6.2-S, B6.2-Q | SPA S1 0.1688, S2 0.0938 (**not met**: S1 >= 0.10) | Holm max 0.903 / 1.000 | DSR: S >= 0.95, Q < 0.95 | 0 | **gate not met; no member passes**; the unscaled short stays in the forward-shadow spec | 0.000 / 0.000 |
| F-VOL | B7.1 (10 passable; j1 cannot pass), B8.1-B8.4 (14), B9.1-B9.3 (8; B9.1-s2 not run): 32 passable | no SPA gate | final Holm over 32: B8.3-holiday 0.0499 (failed its own pre-2021-11 sign condition), all others 1.000 | DSR reported, no bar | 0 | **no member passes**; `mag_1d_cal` and `har5_cal_bc` stay; no add-on becomes a weight-0 source | 0.000 / 0.000 |
| F-DIST | B7.2 (5), B7.3 (6), B7.4 (b-h, iii; ii, iv, v report-only), B7.5 (4), B7.6 (2): 26 Holm hypotheses | no SPA gate | Holm (largest over S1, S2): B7.5-4h 0.0224; B7.3 arms 0.0018-0.18 but every B7.3 arm fails its MCB-band and DSC conditions | DSR reported, no bar | **1: B7.5-4h**, at the pre-set 00 UTC phase only (fails at the 01, 02, 03 UTC phases and pooled) | **one weight-0 band source (B7.5-4h)**, no owner proposal (cross-family Holm 0.4023, not robust) | 0.000 / 0.000 |
| F-MULTI | B10.2-D, B10.2-V, B10.3 (U1; U2 not run) | SPA S1 0.4258, S2 0.5398 (**not met**) | Holm 1.000 | DSR N 3: all < 0.95 | 0 | **gate not met; no member passes** | 0.000 / 0.000 |
| descriptive | B6.1 (4 runs), B4.2 crash-buy replay | none | none | none | n/a | output for the venue decision table and the owner's card | 0.000 / 0.000 |
| deterministic | 77 entries (L.1, B6.3-B6.5, B10.1, B10.4, D1-D14) and D5b | decision rules per entry | Holm only for the p-value rules of D1.1 and D11.4 (cross-family list, 1.4) | none | see section 4 | per entry (section 2) | 0.000 / 0.000 |

### 1.3 Family corrections and the cross-family printout of the family gates (2.8 (iii))

Every family's correction was completed inside the batches: F-CRASH over B1, B2 and B8.4 (B2 fix round 1 and B8), F-SLEEVE and F-RISK over B3 and B4 (B4, with the F-SLEEVE gate on the union of members, B4 fix round 2), F-VOL over B7.1, B8 and B9 (B9), F-DIST in B7, F-EXEC in B5, F-SHORT in B6, F-MULTI in B10, F-FALLBACK in B4. Two pieces are recomputed here.

**1.3a Final F-CRASH-wide Holm (computed here).** B2 computed it with B8.4-tail at p = 1 (not yet run); B8.4-tail ran with p 0.0942. The adjusted values are unchanged for every member:

@@FCRASH@@

**1.3b Holm-adjusted family-gate p-values across families (computed here; 2.8 (iii)).** Construction (D-RES-2, an assembly interpretation): for the money families the SPA gate p (largest over the windows a pass needs); for the families without an SPA gate (2.8: forecast families and F-FALLBACK) the smallest Holm-adjusted member p in the direction a pass needs (a Holm global test of the family); Holm across the 9 families. **Printed only; it decides nothing**: no arm passes or fails on it, and no arm in any family met all its own conditions except B7.5-4h.

@@FGATE@@

### 1.4 Cross-family Holm on the proposal-producing arms (2.8 (i))

After batch L's power-table cut (L.11), the fixed list has 18 arms: B7.5-1h and B7.5-4h (every other statistical proposal arm was labelled descriptive-shadow before any B batch and left the list), D1.1's 11 policy cells and D11.4's 5 arms. The complete Holm over the 18 (`out/D11/D11.json`, cross_family): **B7.5-4h 0.4023, B7.5-1h 1.0000, every D1.1 and D11.4 arm 1.0000. Met by none.** So no owner proposal of a live change rests on a statistical result of this PREREG. (Deterministic outputs that are owner reports or accountant questions by their own entry text, such as D1.4 and D2.1, are outside this list and are listed in section 4 with their exact consequence.)

### 1.5 D5b: forward-vault power and minimum detectable effect per family

D5b (`out/D5b/RESULTS_D5b.md`) ran after the B batches, before any vault record is hashed, and read no forward data and no S3 outcome. Census: 165 B arms; 46 money-family arm records (29 failed, 15 ran, 2 archived); passes outside family deterministic: B7.5-4h only. D5 choices used: tLD boundaries (Lan-DeMets O'Brien-Fleming-type, t-based mapping of the fixed-b statistic, 26 looks), fixed-b HAC (Bartlett, b = 0.1; D5.4 did not confirm it), futility from look 13, calendar floor, return harm bound, harm e-process "bet" (under review, section 6), alpha / m with Maurer-Bretz recycling.

| family | shadow family or source created by a pass | D5b plan | power of the full rule within the 730-day box at half the in-sample effect (alpha 0.05) | MDE at 80% power | label |
|---|---|---|---|---|---|
| F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK | none (no pass) | none; 0 D5b family trials | n/a. Reference in D5's worlds (selects nothing): the risk rule (2.10 (a), (i) and (ii) jointly) never reaches 80% on the IR grid up to 4 (largest 0.593), so a risk family would need an in-sample IR on d_t above about 8 to avoid the forward-descriptive label; the return rule (2.10 (b)) has MDE80 IR 2.04-2.56 in the synthetic worlds, 2.48 in bs_V7, and is not reached (> 4) in the v7z and v7q bootstrap worlds | see the reference | n/a |
| F-DIST | **B7.5-4h**, a weight-0 band source | planned (endpoint and rule are interpretation D-D5b-2, pending owner or architect confirmation) | **0.036-0.146** (registered 00 UTC phase; in-sample IR 1.017, planted at 0.509) and 0.027-0.124 (four phases pooled; in-sample IR 0.850) across D5's seven worlds, on the in-sample scale | IR 1.66-2.10 on the in-sample scale (not reached in bs_v7z, bs_v7q) | **forward-descriptive** (scored and reported on every date; the vault alone cannot promote it) |
| F-CRASH, F-VOL, F-EXEC | none | none | n/a | n/a | n/a |

### 1.6 Trial count (2.9; computed here from `out/trials.jsonl` with `app/trials.py` count() semantics)

The register holds @@LINES@@ lines and **@@TOT@@ distinct keys** (a key counts once; a rerun under a new key counts again; archived keys stay counted). Of them: @@INFRA@@ infrastructure keys (benchmark builds, neutral checks; not trials of any family), @@VO@@ `vault_open` trials (vault_2025), @@EARL@@ earlier or choice trials registered here because `trials.BACKFILL` did not hold them (core-shape gate 21 + 44 in F-RISK and again in F-FALLBACK, C11's 3 DVOL horizons in F-VOL, the 9 M* composition choices in F-SLEEVE), and **@@OWN@@ trials run by this research** (@@HT@@ registered arms (kind test) and @@HV@@ reruns and variants, all counted).

| family | planned arms (2.9) | keys in the register | arms (test) | reruns / variants | earlier or choice | final status of the keys | BACKFILL lines mapped (2.9) | DSR N = keys + BACKFILL |
|---|---|---|---|---|---|---|---|---|
@@FAMROWS@@

- BACKFILL lines that enter no V0.11 family (2.9), printed for the program-level count: `direction` (V0.05: n = 30 and 1), `frames28` (9.9.24: n = 28). The full BACKFILL holds 15 lines (78 trials when each line counts its n).
- **Program-level count:** @@OWN@@ trials run by research V0.11 + @@EARL@@ earlier or choice trials registered here + 78 BACKFILL trials (of which 4 are old-vault openings) + @@VO@@ vault openings by this research.
- DSR N in the batch files was taken at each batch's run and can be smaller than the final N above where later batches registered more keys or where a batch left archived keys out (forecast families; DSR carries no bar there); the money families' N match (F-RISK 77, F-SLEEVE 37, F-FALLBACK 68, F-MULTI 3). No verdict depends on the difference.
- vault_2025 openings by this research: @@VAULTLIST@@.

**Hand-over to the V0.11 code work: `trials.BACKFILL` lines** (2.9; for the bot's own register; this research does not edit `app/`). One line per family with n = its keys here, and one line per vault opening (the bot's count() counts lines, not n, for vault openings):

```python
@@BFLINES@@
```

### 1.7 S3, the old vault and the forward vault

- S3 (2025-12-09 to 2026-12-08) was read kill-only by the batches that counted a `vault_open`; **no S3 number made any test pass**; S3 killed one arm that had met its in-window rule (B1.4-oiflush-E30; its S3 contradiction rests on one scored cluster). Thresholds set with S3 episodes in view are labelled S3-informed in their batches (B5.6, D3.2).
- **No batch read forward-vault data** (vault_2026, from 2026-12-13); D5b planned from S1 and S2 effects only.

## 2. Batch results in PREREG batch order

Each subsection names its source file and hash, gives the outcome of its verification log in one line, then copies the batch's own sections verbatim (headings demoted by two levels): its verdict (with the numbers per arm), summary or outcome where it has one, family tests, consequences and verification log; then an index of its deviations (id and first words). The full text of every deviation, the per-entry sections and the trial records stay in the batch file. Deviation entries indexed: @@DEVTOT@@ (@@DEVCOUNT@@).

@@BATCHES@@

## 3. Every trial in the register (2.9)

All distinct keys of `out/trials.jsonl`, in the order they were first written, with the final status line of each key (sr = its t or Sharpe where the batch recorded one; n = its observations). Infrastructure keys are listed for completeness; they are not trials of any family.

@@TRIALS@@

## 4. What passed and what it leads to

Consequence categories are those of 2.12: a shadow family judged on the vault dates; a weight-0 source; a guard default switched **in shadow**; a model adopted for research; a written owner proposal. **Nothing below changes a live value; nothing raises real-money risk without the owner's explicit approval and then the 24-hour wait.**

**Statistical entries (B batches)**

- **B7.5-4h (forecast_science-H4, F-DIST, powered): the only statistical pass, at the pre-set 00 UTC evaluation phase only.** Conformal PID control of the 4-hour 80% band: P(miss after miss) 0.219 / 0.209 (S1 / S2) against R53's 0.228 / 0.232, coverage 0.795 / 0.798 (90% CIs inside 78-82%), interval score 0.57% / 0.37% lower than R53's, F-DIST Holm 0.0224, S3 on the passing side. The same forecasts fail at the 01, 02 and 03 UTC phases, pooled over the four phases, with one more hour of feedback delay and without the scorecaster. **Leads to: a weight-0 band source only**, scored in the forward vault at all four 4-hour phases, label **forward-descriptive** (D5b: power 0.036-0.146 at half its in-sample effect); **no owner proposal** (cross-family Holm 0.4023, and not robust across phases); no band, collar or sigma-hat source of the bot changes.
- **B5.3 (execution_small-H3, powered): decision branch "no haircut needed"** (pooled (a)/(b) ratio 1.026): the minute trade-through fill proxy stays as the research fill model; nothing changes.
- **B10.1 (multi_asset-H8, deterministic gate): open**; it only allowed B10.2 to run.

**Deterministic entries whose rule was met**

- **Guards: reference designs become shadow guards and the acceptance tests of the V0.11 implementation** (section 14; tested on reference implementations in `guards_ref*.py`, because V0.11 has not shipped them; under 2.12 a "deny" on a sell is only an alert): D8.1 plan-bounded order check (stale targets are caught only through the decision-id match: every order must carry its decision id); D8.2 in-flight-inclusive exposure (after the D-D8-10 harness fix; holds against the target at each buy's send, so V0.11 needs a cancel-on-cut rule to hold against the target in force at fill); D8.3 order-flow conservation monitor; D8.4 intent-derived client order ids (safe only if no order reaches the venue more than 60 s after it is sent; V0.11 must bound transit on the venue side); D8.6 headroom kill threshold (headroom should be split per sleeve); D9.2 restart budget with exit-preserving escalation; D9.3 level-triggered reconcile; D9.5 fail-closed safety computations (on PREREG's five fault kinds; a hardened gate for missing or malformed decision values is added to the acceptance test); D9.6 send-versus-confirm flow brake; D10.4 dual-band dynamic collar, arm C (shadow; a collar proposal is the stricter of the live and the new value, day by day; the live 2% price pause stays; a quote-staleness check is still needed beside it); D10.5 order-insensitive decision-replay hash (for the daily replay check, shadow first). **Pending sign-off before use as shadow defaults:** D9.1 asymmetric fail policy (passed after fix round 1) and D9.4's corrected GuardStoreFix2 (section 6).
- **Design directives for V0.11 (no live change by themselves):** D10.1, the data-quality gate must sit before the daily decision and before data enter the refit history, and may only block or hold risk-adding changes; D10.6, the full price history must stay loaded (no shorter warm-up is invariant); D13.2, the R4 jump sentinel threshold z > 11.50 as a shadow default; D13.3, `top_vs_crowd` logged as a data fault and re-graded on the strict record, and two arena timing violations reported for the V0.11 code; D13.4, B8.1-type analyses report the 2021-03+ subsample beside the full one.
- **Shadow proposals (owner decision, then the 24-hour wait):** D11.2, the Bitstamp + Binance median feed as a shadow decision feed (its rule outcome was "decisions differ": different target on 9.42% of days); D11.5's cost speed limit: harvest ladder eligible (at 250 USD only while the fee is 0%), crash-buy eligible only while the fee is 0%, range bid "proposed for shadow", which duplicates the existing v7z / v7q shadow families and adds no new one.
- **Owner reports and accountant questions:** D1.4, the deposit-aware glide dial is reported to the owner as an option (median and p10 wealth above the fixed 0.75 dial at 10, 25 and 50 USD a month; no leverage; L1 in-sample); D2.1, HIFO and the specific-lot order (TAXMIN) are listed as a question for the owner's accountant under every generic rule type tested (F20, F40, X20, X40, RR); D2.2, owner flag raised: in-sample, after tax a never-sold hold beats V7ns (FIFO) at flat rates above about 45%, so "better than hold" depends on the owner's rule type, to be identified privately with an accountant (no jurisdiction is assumed here); D3.3, a second venue "pays" only at a 2% yearly failure hazard with 100% loss, the same at 85 and 1,000 USD (bookkeeping pass; opening a venue is the owner's decision).
- **Machinery for the vault and research:** D5.2, iid variance is banned in research (banning it in the loop is an owner proposal; the result depends on the null construction and is under review); D5.3, the betting e-process as the vault's harm and kill e-process (rests on the post-hoc sign-preserving construction; under review); D6.2, Holm primary; D6.3, the contamination discount; D6.4, verdicts stand; D7.2, the goal-feasibility simulator is calibrated for goal cards (KS p TWR 0.451, MaxDD 0.804; widening x1.05 / x1.17).
- **Diagnostics with a consequence for later PREREGs:** D12.4, edge labels for V7ns, crash-buy, ladder, p9_dir0, p9_dir0e, gbm28, analog2 (5 of the 7 rest on S1; gross of costs; the hourly p9 books are negative net of 2 bp per unit of turnover in S2); D14.1, Puell, S2F and NUPL are dropped from all future families (rho >= 0.9), valuation momentum is not dropped and must be counted if used; D14.2, the VWAP155 proxy is redundant with V7's trend (onchain_valuation-H12 and books_crypto-H8 dropped); D14.3, every sigma window of an MVRV-Z threshold rule counts as a separate trial.
- **Descriptive outputs for the owner's cards** (decide nothing): B4.5 core claim (V7ns vs hold dSharpe 0.344, Ledoit-Wolf t 2.75; permutation p 0.002; timing Sharpe at the 100th percentile of random-timed paths; but SPA over 41 cores p 0.207 and the 90% MCS does not exclude hold); B4.2 firing audit (account-level table); B6.1 venue screen; D7.3 drawdown card (P(drawdown >= 50% within 3 years) 34.2% bootstrap, 38.7% GBM); D7.4 small-account friction (85 vs 10,000 USD TWR gap -0.88 points a year, p10 -2.23); D12.2, D12.3; D14.4 (a) timing luck (the live 00:00 UTC clock ranks 2 of 24 decision hours, rank 1 in S2; cross-hour CAGR SD 6.62 points, median 62.0% against hour 0's 71.0%).

**Shadow families created: none.** D5b planned 0 families; the only new vault record is the weight-0 source B7.5-4h (section 7).

## 5. What failed or was inconclusive

Recorded as they came out; no variant of a failed test is retried in V0.11 (2.12). Power context: batch L labelled 91 of 124 statistical arms descriptive-shadow (82 by power below 50% at their effect of interest, 9 a priori), including every money arm, so most money-arm fails say little about effects of that size; the informative fails are the powered ones (most B8 arms 0.75-0.98, B9.3-3 0.995, B5.5 0.989, B7.4-iii, B7.5-1h, B7.6, B1.4-drop3sd-E30).

- **L.1** failed (E30 median capture moves 0.039 > 0.03 across close definitions): the registry stays on the engine close and its borderline set is printed beside every crash result.
- **B1** (crash layers): all 9 arms failed. F3+F4 and F4b layers, the IV/VRP terms and the recalibration stay out of M*; B1.3's calibration under regime shift failed (the monitor is labelled uncalibrated); B1.4-oiflush-E30 met its in-window rule and was killed in S3.
- **B2**: B2.1 (F1, F2) failed; B2.2 (Crypto Carry Table 8) **does not replicate** post-publication; B2.3 (valuation as a tail predictor) failed against the base rate; B2.4-A and -B failed under both event definitions.
- **B3**: all four Amber/Red gate arms (B3.1), the core partial cut (B3.2-M0; M* not run), the four uptrend dip-buy arms (B3.3) and the three sleeve risk controls (B3.4) failed.
- **B4**: the shrunk-Kelly cap (B4.1-A, -B, -C), the alternative sleeve limits (B4.2-e, -off; the coded limits also do not meet the keep criterion but stay), the 50/50 trend blend (B4.3) and the price-only value inputs (B4.4) failed.
- **B5**: immediate collared execution (B5.1) failed; the D_nf model arms were not testable (0 held-out non-fills); the fill-probability survival model (B5.2) and the candle spread estimators (B5.5) failed; the stale/offset guard (B5.6-guard) is not testable before S3, and its basis-window arm failed; B5.4 matched no pre-set branch (4-hour drift +27 bp, CI excludes 0).
- **B6**: the vol-scaled and squeeze-gated shorts (B6.2-S, -Q) failed; B6.3 records venues with ADL as ADL-exposed; B6.4 and B6.5 are output only and their "share of S1's gain" rules are undecidable (section 6).
- **B7**: every arm except B7.5-4h failed: the forecaster horse race (B7.1; `mag_1d_cal` stays), the tail models (B7.2; the interim loss budget stays), recalibration of the magnitude sources (B7.3), the CRPS horse race (B7.4; allhz FHS stays), B7.5-1h, -1d, -daily-hl, and the touch probabilities (B7.6; reflection rule stays).
- **B8**: all 15 arms failed (on-chain, CPI/FOMC, NYSE holiday and DST, USDT peg terms); the event guard was not run (gated). B8.3-holiday is a near miss recorded as a fail (post-2021-11 effect, zero before).
- **B9**: all 7 run arms failed; B9.1 stage 2 was not run (gated by stage 1). DVOL stays a crash-monitor input only.
- **B10**: B10.2-D, B10.2-V and B10.3 failed (F-MULTI gate not met); B10.4 not run (conditional).
- **D1**: all 11 deposit policies (D1.1), the lump-vs-DCA confirmation (D1.2) and drift absorption (D1.3) failed: deposits stay invested at once at the target.
- **D2**: the hold sleeve under an X40-type rule (D2.4) failed; 0%-fee loss harvesting (D2.5) is negative even as an upper bound.
- **D3**: the venue cap and sweep rule (D3.1), the slow solvency alarm (D3.2; two S3-placed injections masked by a real episode) and both venue-quality detectors (D3.4) failed.
- **D4**: puts as the short leg (D4.2) are not decidable on S1; OKX lending on idle cash (D4.3-a) **failed after fix round 1** (reading-dependent, section 6); Hyperliquid carry (D4.3-b), Binance funding as the proxy (D4.4) and the short leg's risk value (D4.5) failed; D4.1 is output only.
- **D5**: D5.1 (promotion test), D5.4 (fixed-b HAC; 2.8's standard stays as written), D5.5 (boundaries; LD-OBF stays) and D5.6 (mixing scale; r = 0.1 kept) did not meet their rules.
- **D6**: variance reduction (D6.1 a, b, c), the harm CUSUM (D6.5: no detector proposed) and detector standardization (D6.6) did not meet their rules.
- **D7**: multi-stream e-BH alarm control (D7.1) failed; both arms are far over their alarm budgets on the real streams.
- **D8.5** (plan-derived throttle) failed. **D9.4** failed for the registered GuardStore (pass withdrawn in fix round 2). **D10.2** (SLO burn-rate alerting) and **D10.3** (P&L integrity brake; balance-level reconciliation should be the primary ledger check) were not met.
- **D11**: the 20-minute GTD dead-man's switch (D11.1) is **inconclusive** (registered status failed is mechanical; it depends on the outage-length distribution); the risk-at-stop gate (D11.3) and the lot-rounding rules (D11.4: today's rule (b) stays) were not met; D11.6 was not run (its condition, a B4.3 pass, did not hold).
- **D12**: D12.1 (fast vs slow lookback decay) not met at 0% (equal weights stay; reading-dependent); D12.5 (the skew budget applies to no module).
- **D13.1**: the inverted return-volatility asymmetry is recorded ABSENT (two-sided reading; books_systematic-H3 stays closed).
- **D14.4 (b)**: tranching across 4 decision hours **failed after fix round 1** (one account; the registered pass rested on never-rebalanced sub-accounts); timing luck is accepted.

## 6. Blockers and deviations

**6.1 Decisions waiting for the owner, the coordinator or the architect** (each blocks only what it names; none changes a recorded verdict until made):

1. **Before any vault_2026 record is hashed:** the D5 review flags (harm e-process "bet" vs the Wang-Ramdas fallback, chosen under a null construction picked after D5's run 1 was read; the construction dependence of D5.2's ban; open point A2 on the worlds of a risk family's d_t) and D-D5b-2 (the endpoint and rule of the B7.5-4h source record). If the owner prefers another boundary or e-process, 2.10 requires the switch as a dated amendment before the first record is hashed.
2. **D9.1** (passed after its bug fix) and **D9.4's GuardStoreFix2** need sign-off before either serves as a shadow default or acceptance-test model.
3. **D4.3-a:** the reading of the 2023-03-11 "-12% one-day mark on cash" (realized, adopted: failed; temporary: a conditional pass at 85 and 250 USD, and even then the single-venue design's own fees outweigh the yield).
4. **B1 D-B1-3:** the daily open-interest flush reading (the arm fails either way; the in-window result must not be cited as evidence for a post-flush guard).
5. **D10.4:** the band-2 reference for the shadow collar (three-source median vs Bitstamp alone) is an open design choice.
6. **"S1's gain" in B6 and D4:** B6.3-B6.5, D4.1, D4.2 and D4.5 state their rules as shares of the 2020-21 short-leg gain, which was negative; B6.4's smallest-account output, B6.5-delay and D4.2 cannot be decided as written. Deciding them on another span needs a dated amendment (none written; PREREG.md not edited).
7. **Reading-dependent results** flagged for review before a later PREREG cites them: D12.1 (one-sided or 0.25%-only readings would propose the slow tilt), D12.4 (5 of 7 edge labels rest on S1; p9_dir0e's label depends on the S3 window), D13.1 (one-sided reading gives "present" in 2023), D14.2 (79.0% agreement with trend_200 alone, just under 80%), D14.4 (b), B8.3-holiday (the verifier's alternative sign reading), B7.5-4h (phase).
8. Recorded decisions: the A5 reading of batch L (coordinator decision D-L19: L.1's fail branch applied; the library accepted).

**6.2 Data not available (recorded "not run"; nothing substituted, 2.12):** trade.cex.io answered HTTP 403 to the research client, so the CEX.IO trade prints were not used (B5.1's upper print bound, B5.3's (b') arm, patents_formal-H14V's liquidity measure) and B10.3's CEX.IO universe (U2) was not run. arxiv.org is not an allowed host: D5.6's r* was not checked against the typeset equation, and batch L's Kiefer-Vogelsang coefficients are from recollection (cross-checked by Monte Carlo within 0.03; only the 95% value decides). OKX's public funding API returns about 3 months and never fed a backtest.

**6.3 lib.py defects found by later batches** (lib.py was not edited after batch L; each batch used a corrected copy in its own module and reported it): `lib.split_assets` assumes nanosecond index units, so under pandas 3 it split a coin on any daily move above 90% (B1 `split_assets_b1`, B10 `split_assets_b10`; B1.1 and B1.4 rerun); `lib.cex_quotes` staleness is always 0 under pandas 3 (D3 corrected copy, D3.4 rerun; B5 computed its own); `lib.replay_book` time units (D9, D10 corrected copies); `lib_stats.stepm` gives a zero-variance member the running maximum as its adjusted p (B6 report fix); `lib_stats.spa` returns p = 0 or an arbitrary value when no member beats its benchmark (B4, B8 corrected locally); `lib_stats.DDM` starts checks at n >= 30 instead of river's n > 30 (D6); `lib.dl` needed a corrected copy to fetch the OKX lending history (B6). These should be fixed in lib with a new acceptance run before any rerun of this program.

**6.4 Process deviations disclosed in the batches:** one read-only `git status` by the operator during the clean-up of B6 and of B10 (nothing changed; the research scripts ran no git command); blinding slips D-L5 (L.1's dry run printed before its registered run; counted as a rerun) and D-D5-13 (D5's last development check printed development decision notes); D5's registered null construction was chosen after run 1's results were read (D-D5-17; sensitivity reported); aborted first attempts were kept in the register as archived and counted (B3 fix round, B7, D2, D6, D10 and others); several batch verdicts were corrected in fix rounds (D4.3-a, D6.1 (c), D9.4, D14.4 (b), B6.3), each with counted reruns where results changed (2.14).

**6.5 Deviations of this assembly (2.14):**
- D-RES-1: `out/D2/RESULTS_D2_text.md` duplicates part of `RESULTS_D2.md`; it is listed with its hash and not copied again.
- D-RES-2: 2.8 (iii) does not define a family-gate p for families without an SPA gate; this file uses the smallest Holm-adjusted member p in the direction a pass needs, and prints the cross-family Holm for information only (1.3b).
- D-RES-3: the final F-CRASH-wide Holm is recomputed with B8.4-tail at its run p (0.0942) instead of B2's placeholder 1; no adjusted value changes (1.3a).
- D-RES-4: the trial count uses `trials.count()` semantics on the whole register, so archived keys (aborted attempts, superseded runs, the gated B8.2 guard and B9.1-s2) are counted; batch-time DSR N values in forecast families differ from it (1.6).
- D-RES-5: the assembly registers no trial (it runs no test and reads no outcome), and adds no `vault_open`.

**6.6 Deviation index:** every batch's deviations are indexed in section 2 (id and first words) and written in full in the batch files; @@DEVTOT@@ entries (@@DEVCOUNT@@).

## 7. Forward-vault records to create

For the V0.11 vault code on the owner's machine (`trials.Trials.make_vault`; this research edits nothing in `app/` and hashes no record). Each record's hash is fixed when it is made; its date and hash are written to `out/` and to the bot's vault record; each forward window starts on the UTC day after its own record is hashed (2.10). **Preconditions: the decisions of 6.1 item 1 are settled first.**

1. **Umbrella** `make_vault('vault_2026', '2026-12-13', spec, eval_every_days=28, first_eval='2027-01-10')`. Spec: PREREG 2.10 as written; the D5 choices as settled under 6.1 (tLD boundaries, fixed-b HAC b = 0.1, futility from look 13, calendar floor, return harm bound, kill at e >= 20 with the harm e-process chosen in review); alpha split alpha / m (Bonferroni) with Maurer-Bretz recycling and e-BH at 5% as the cross-check; **shadow families from this PREREG: none** (D5b planned 0); **weight-0 sources that could be raised above weight 0: B7.5-4h** (alpha per source 0.05 / m_sources, m_sources fixed in the umbrella spec); output discipline (pass / fail / futile and a coarse z or e bin only).
2. **`vault_2026_B7_5-4h`** (weight-0 band source, forecast_science-H4): start = the UTC day after the record is made and hashed; first_eval = the first 28-day grid date after the start (grid 2027-01-10, 2027-02-07, ...); box 730 days with the final look on the last grid date inside it; endpoint the interval score of the 4-hour 80% PID band against R53 (the bot's band), scored at all four 4-hour phases (00, 01, 02, 03 UTC origins), only after each band's horizon has closed; rule the 2.10 (b) form; benchmark R53; alpha share 0.05 / m_sources; power statement 0.036-0.146 (registered phase) / 0.027-0.124 (pooled) at half the in-sample effect; MDE80 IR 1.66-2.10 (in-sample scale); false harm stop not applicable (no money moves); label **forward-descriptive** (the vault alone cannot promote it; its record goes to the owner with that label).
3. **No shadow-family records** from this PREREG (no money arm passed).
4. **Scored on the vault dates without a promotable record** (2.10; outside D5b, D-D5b-6): the crash monitor at weight 0 (labelled uncalibrated by B1.3; its calibration tolerance checked on every third date: 2027-03-07, 2027-05-30, 2027-08-22, 2027-11-14, ...), its F1 and F2 flags at weight 0 (B2.1), the unscaled short-leg shadow (forward_only collection, short_leg_small_venue-H1), and v7z and v7q (the V0.06 shadow families). If the owner gives any of them a vault_2026 record that can promote, it needs its own D5b-type plan before its hash.
5. **Shadow logs beside live values (not vault records):** the passed reference guards D8.1, D8.2, D8.3, D8.4, D8.6, D9.2, D9.3, D9.5, D9.6, D10.4 (arm C) and D10.5, with D9.1 and D9.4-fix2 after sign-off; the R4 jump sentinel z > 11.50 (D13.2); the shadow decision feed (D11.2). Each is an acceptance test for the V0.11 implementation and an owner proposal for any live use (approval, then the 24-hour wait).
