# RESULTS: research_V0.11 (program level, assembled from every batch)

Assembled 2026-12-22 01:39 UTC by `research_V0.11/assemble_results.py` from the batch result files `out/*/RESULTS_*.md`, in the batch order of PREREG section 1 (L, B1-B10, D1-D14, with D5b after D5). PREREG.md SHA-256 `2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab` equals `out/prereg.sha256` (checked before and after the assembly; PREREG.md was not edited). The assembly ran no test, read no market data, read no S3 or forward-vault outcome, registered no trial and changed no verdict. Every number in sections 1 and 4-7 is quoted from a batch file or computed here by arithmetic on numbers printed in the batch files (marked "computed here"); section 2 copies each batch's verdict, family-test, consequence and verification-log sections verbatim, with an index of its deviations; section 3 lists every trial in the register.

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

| file | SHA-256 (first 16) | bytes | cites the PREREG hash |
|---|---|---|---|
| out/L/RESULTS_L.md | 7ac1694e49c76757 | 54284 | full |
| out/B1/RESULTS_B1.md | 12f0ba131f61bdc8 | 71256 | full |
| out/B2/RESULTS_B2.md | 1dc0a3aaa0d23f96 | 63811 | full |
| out/B3/RESULTS_B3.md | 10d3fbffcac44696 | 108056 | full |
| out/B4/RESULTS_B4.md | 7031ef08927b7e93 | 102582 | full |
| out/B5/RESULTS_B5.md | d12016b86ebed663 | 50707 | full |
| out/B6/RESULTS_B6.md | 65c66ae1644a811b | 107459 | full |
| out/B7/RESULTS_B7.md | f6340941714ccfd7 | 153172 | full |
| out/B8/RESULTS_B8.md | ed175722be490f09 | 55876 | full |
| out/B9/RESULTS_B9.md | 881e9d2d9406151c | 60654 | full |
| out/B10/RESULTS_B10.md | 96af1ebcd0e83b15 | 54255 | full |
| out/D1/RESULTS_D1.md | 6a016b2e46aa5c32 | 59601 | full |
| out/D2/RESULTS_D2.md | 45fc8f4424bec975 | 66938 | full |
| out/D3/RESULTS_D3.md | 5f9f4f17d18ac6ea | 84627 | full |
| out/D4/RESULTS_D4.md | bac73cc6f66f2dd9 | 125586 | full |
| out/D5/RESULTS_D5.md | 416ce0a31850ab93 | 111462 | full |
| out/D5b/RESULTS_D5b.md | 035b2e161fcd3718 | 59911 | full |
| out/D6/RESULTS_D6.md | cc69018a77616bec | 44196 | full |
| out/D7/RESULTS_D7.md | 00f11401f1d14c5a | 64560 | full |
| out/D8/RESULTS_D8.md | ba21dc5749cb0bf1 | 65976 | first 16 hex |
| out/D9/RESULTS_D9.md | ac04e6ee74248db4 | 59897 | full |
| out/D10/RESULTS_D10.md | 75df3159a283c094 | 65616 | first 16 hex |
| out/D11/RESULTS_D11.md | a74bf0363b1f1c41 | 75924 | full |
| out/D12/RESULTS_D12.md | 3333e3bb5eb52c03 | 64185 | full |
| out/D13/RESULTS_D13.md | 11115c946caa6a5e | 53762 | full |
| out/D14/RESULTS_D14.md | 3427c28a1d05c7e5 | 49248 | full |
| out/D2/RESULTS_D2_text.md | be9ddfa38b6a2be9 | 27550 | no (fragment) |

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

| member | p (as printed) | F-CRASH-wide Holm (23) |
|---|---|---|
| B1.1-F3F4 | 0.1900 | 1.0000 |
| B1.1-F4b | 0.0004 | 0.0092 |
| B1.2-bottom | 0.2667 | 1.0000 |
| B1.2-top | 0.2595 | 1.0000 |
| B1.3 | 1.0000 | 1.0000 |
| B1.4-drop3sd-E7 | 0.3763 | 1.0000 |
| B1.4-drop3sd-E30 | 0.7223 | 1.0000 |
| B1.4-oiflush-E7 | 1.0000 | 1.0000 |
| B1.4-oiflush-E30 | 0.0016 | 0.0352 |
| B2.1-F7 | 0.8640 | 1.0000 |
| B2.1-F30 | 0.9926 | 1.0000 |
| B2.2-BTC-skew1m | 0.5396 | 1.0000 |
| B2.2-BTC-skew3m | 0.2232 | 1.0000 |
| B2.2-BTC-ret1m | 0.6567 | 1.0000 |
| B2.2-BTC-ret3m | 0.3295 | 1.0000 |
| B2.2-ETH-skew1m | 0.3003 | 1.0000 |
| B2.2-ETH-skew3m | 0.5971 | 1.0000 |
| B2.3 | 0.5747 | 1.0000 |
| B2.4-A | 0.7694 | 1.0000 |
| B2.4-B | 0.7021 | 1.0000 |
| B8.4-tail | 0.0942 | 1.0000 |
| B2.4-A-fromorigin | 0.6795 | 1.0000 |
| B2.4-B-fromorigin | 0.1832 | 1.0000 |

**1.3b Holm-adjusted family-gate p-values across families (computed here; 2.8 (iii)).** Construction (D-RES-2, an assembly interpretation): for the money families the SPA gate p (largest over the windows a pass needs); for the families without an SPA gate (2.8: forecast families and F-FALLBACK) the smallest Holm-adjusted member p in the direction a pass needs (a Holm global test of the family); Holm across the 9 families. **Printed only; it decides nothing**: no arm passes or fails on it, and no arm in any family met all its own conditions except B7.5-4h.

| family | family-gate p | what it is | source | Holm across the 9 families |
|---|---|---|---|---|
| F-RISK | 0.0002 | SPA gate, largest over windows (S1 0.0002, S2 0.0000) | out/B4/RESULTS_B4.md | 0.0018 |
| F-SLEEVE | 0.0108 | SPA gate on the union of 25 cells, largest over windows (S1 0.0100, S2 0.0108) | out/B4/RESULTS_B4.md (fix round 2) | 0.0648 |
| F-SHORT | 0.1688 | SPA gate, largest over windows (S1 0.1688, S2 0.0938) | out/B6/RESULTS_B6.md | 0.5064 |
| F-MULTI | 0.5398 | SPA gate, largest over windows (S1 0.4258, S2 0.5398) | out/B10/RESULTS_B10.md | 1.0000 |
| F-FALLBACK | 1.0000 | smallest Holm-adjusted member p (B4.4-PL 1.0000, B4.4-VWAP 1.0000) | out/B4/RESULTS_B4.md | 1.0000 |
| F-CRASH | 0.0352 | smallest F-CRASH-wide Holm p in the direction a pass needs (B1.4-oiflush-E30; B1.1-F4b 0.0092 is in the harmful direction) | computed here (table 1.3a) | 0.1760 |
| F-VOL | 0.0499 | smallest final F-VOL Holm p over 32 passable members (B8.3-holiday) | out/B9/RESULTS_B9.md | 0.1996 |
| F-DIST | 0.0018 | smallest F-DIST Holm p, largest over S1 and S2 (B7.3-mag_1d_cal-platt; B7.5-4h 0.0224) | out/B7/RESULTS_B7.md | 0.0126 |
| F-EXEC | 0.0012 | smallest F-EXEC Holm p (B5.1-policy) | out/B5/RESULTS_B5.md | 0.0096 |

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

The register holds 1493 lines and **678 distinct keys** (a key counts once; a rerun under a new key counts again; archived keys stay counted). Of them: 29 infrastructure keys (benchmark builds, neutral checks; not trials of any family), 29 `vault_open` trials (vault_2025), 142 earlier or choice trials registered here because `trials.BACKFILL` did not hold them (core-shape gate 21 + 44 in F-RISK and again in F-FALLBACK, C11's 3 DVOL horizons in F-VOL, the 9 M* composition choices in F-SLEEVE), and **478 trials run by this research** (293 registered arms (kind test) and 185 reruns and variants, all counted).

| family | planned arms (2.9) | keys in the register | arms (test) | reruns / variants | earlier or choice | final status of the keys | BACKFILL lines mapped (2.9) | DSR N = keys + BACKFILL |
|---|---|---|---|---|---|---|---|---|
| F-CRASH | 21 (+2 earlier: V0.06 test 7, in BACKFILL `tail`) | 31 | 21 | 10 | 0 | archived 6, failed 25 | `tail` V0.06 test 7: 2 | 33 |
| F-SLEEVE | 16 (+1 descriptive replay; +9 M* composition choices) | 36 | 16 | 11 | 9 | archived 5, failed 19, ran 12 | `range_buy` V0.06 test 4: 1 | 37 |
| F-RISK | 6 (+4 descriptive component runs; +21 + 44 core-shape gate trials) | 75 | 6 | 4 | 65 | archived 1, failed 5, ran 69 | `range_buy` V0.06 test 4: 1; `vol_cap` V0.06 test 5: 1 | 77 |
| F-FALLBACK | 3 (+21 + 44 core-shape gate trials) | 68 | 3 | 0 | 65 | failed 2, ran 66 | - | 68 |
| F-CORECLAIM | 10 runs (descriptive) | 12 | 10 | 2 | 0 | ran 12 | - | - |
| F-EXEC | 12 | 17 | 12 | 5 | 0 | archived 5, failed 12 | `execution` V0.05 smart entry: 1 | 18 |
| F-SHORT | 2 | 2 | 2 | 0 | 0 | failed 2 | `carry` V0.05 cash and carry: 1 | 3 |
| F-VOL | 33 (+3 C11 DVOL horizons; V0.06 test 6 in BACKFILL `magnitude`) | 49 | 33 | 13 | 3 | archived 12, failed 34, ran 3 | `magnitude` V0.06 test 6 (n = 7): 7; `magnitude` mag_1d (V0.05): 1; `magnitude` mag_7d (V0.05): 1 | 58 |
| F-DIST | 28 | 63 | 28 | 35 | 0 | archived 35, failed 27, passed 1 | `magnitude` mag_1d (V0.05): 1; `magnitude` mag_7d (V0.05): 1 | 65 |
| F-MULTI | 3 | 11 | 3 | 8 | 0 | failed 3, ran 8 | - | 11 |
| descriptive | 5 | 6 | 5 | 1 | 0 | ran 6 | - | - |
| deterministic | 77 entries (more where arms are listed) + D5b one per planned family (0 planned) | 250 | 154 | 96 | 0 | archived 49, failed 88, passed 43, ran 70 | - | - |
| vault_2025 | - | 29 | 0 | 0 | 0 | ran 29 | 4 counted openings (9.9.24, V0.03, V0.05, V0.06): not in any N, they feed D6.3 | - |
| infrastructure | - | 29 | 0 | 1 | 0 | archived 2, ran 17, registered 10 | - | - |

- BACKFILL lines that enter no V0.11 family (2.9), printed for the program-level count: `direction` (V0.05: n = 30 and 1), `frames28` (9.9.24: n = 28). The full BACKFILL holds 15 lines (78 trials when each line counts its n).
- **Program-level count:** 478 trials run by research V0.11 + 142 earlier or choice trials registered here + 78 BACKFILL trials (of which 4 are old-vault openings) + 29 vault openings by this research.
- DSR N in the batch files was taken at each batch's run and can be smaller than the final N above where later batches registered more keys or where a batch left archived keys out (forecast families; DSR carries no bar there); the money families' N match (F-RISK 77, F-SLEEVE 37, F-FALLBACK 68, F-MULTI 3). No verdict depends on the difference.
- vault_2025 openings by this research: L (2026-12-16); D13 (2026-12-16); B5 (2026-12-16); B7 (2026-12-16); B7 fix round 1 (2026-12-17); B7 fix round 2 (2026-12-17); B1 (2026-12-17); B1 fix round 1 (2026-12-17); B2 (2026-12-17); B3 (2026-12-17); B3 fix round 1 (2026-12-17); B6 (2026-12-17); B8 (2026-12-17); B9 (2026-12-17); B4 (2026-12-17); B4 fix round 1 (2026-12-17); B6 fix1 (2026-12-17); D3 (2026-12-17); D4 (2026-12-17); D7 (2026-12-17); D8 (2026-12-17); D9 (2026-12-17); D11 (2026-12-17); D10 (2026-12-17); D12 (2026-12-17); D12 fix round 1 (2026-12-17); D12 fix round 2 (2026-12-22); D3 fix round 1 (2026-12-22); D3 fix round 2 (2026-12-22).

**Hand-over to the V0.11 code work: `trials.BACKFILL` lines** (2.9; for the bot's own register; this research does not edit `app/`). One line per family with n = its keys here, and one line per vault opening (the bot's count() counts lines, not n, for vault openings):

```python
    dict(kind='research', family='F-CRASH', name='research_V0.11 F-CRASH (register out/trials.jsonl)', by='backfill', status='failed', n=31, note='B1, B2, B8.4-tail; 0 passed (B1.4-oiflush-E30 killed in S3)'),
    dict(kind='research', family='F-SLEEVE', name='research_V0.11 F-SLEEVE (register out/trials.jsonl)', by='backfill', status='failed', n=36, note='B3, B4.2, B8.2 guard (not run); 0 passed; includes the 9 M* composition choices'),
    dict(kind='research', family='F-RISK', name='research_V0.11 F-RISK (register out/trials.jsonl)', by='backfill', status='failed', n=75, note='B3.2, B4.1, B4.3; 0 passed; includes the core-shape gate 21 + 44 earlier trials'),
    dict(kind='research', family='F-FALLBACK', name='research_V0.11 F-FALLBACK (register out/trials.jsonl)', by='backfill', status='failed', n=68, note='B4.4; 0 passed; includes the core-shape gate 21 + 44 earlier trials'),
    dict(kind='research', family='F-CORECLAIM', name='research_V0.11 F-CORECLAIM (register out/trials.jsonl)', by='backfill', status='ran', n=12, note='B4.5 descriptive runs (no alpha)'),
    dict(kind='research', family='F-EXEC', name='research_V0.11 F-EXEC (register out/trials.jsonl)', by='backfill', status='failed', n=17, note='B5; 0 passed'),
    dict(kind='research', family='F-SHORT', name='research_V0.11 F-SHORT (register out/trials.jsonl)', by='backfill', status='failed', n=2, note='B6.2; 0 passed'),
    dict(kind='research', family='F-VOL', name='research_V0.11 F-VOL (register out/trials.jsonl)', by='backfill', status='failed', n=49, note='B7.1, B8, B9; 0 passed; includes C11 3 earlier trials'),
    dict(kind='research', family='F-DIST', name='research_V0.11 F-DIST (register out/trials.jsonl)', by='backfill', status='passed', n=63, note='B7.2-B7.6; 1 passed (B7.5-4h, pre-set phase only; weight-0 source, forward-descriptive)'),
    dict(kind='research', family='F-MULTI', name='research_V0.11 F-MULTI (register out/trials.jsonl)', by='backfill', status='failed', n=11, note='B10.2, B10.3; 0 passed'),
    dict(kind='research', family='descriptive', name='research_V0.11 descriptive (register out/trials.jsonl)', by='backfill', status='ran', n=6, note='B6.1 and B4.2 crash-buy replay (no alpha)'),
    dict(kind='research', family='deterministic', name='research_V0.11 deterministic (register out/trials.jsonl)', by='backfill', status='ran', n=250, note='L.1, B6.3-B6.5, B10.1, B10.4, D1-D14, D5b (no alpha)'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 L', by='backfill', status='ran', note='research_V0.11 2026-12-16'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D13', by='backfill', status='ran', note='research_V0.11 2026-12-16'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B5', by='backfill', status='ran', note='research_V0.11 2026-12-16'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B7', by='backfill', status='ran', note='research_V0.11 2026-12-16'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B7 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B7 fix round 2', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B1 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B2', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B3', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B3 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B6', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B8', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B9', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B4', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B4 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 B6 fix1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D3', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D4', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D7', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D8', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D9', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D11', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D10', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D12', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D12 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-17'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D12 fix round 2', by='backfill', status='ran', note='research_V0.11 2026-12-22'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D3 fix round 1', by='backfill', status='ran', note='research_V0.11 2026-12-22'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: research_V0.11 D3 fix round 2', by='backfill', status='ran', note='research_V0.11 2026-12-22'),
```

### 1.7 S3, the old vault and the forward vault

- S3 (2025-12-09 to 2026-12-08) was read kill-only by the batches that counted a `vault_open`; **no S3 number made any test pass**; S3 killed one arm that had met its in-window rule (B1.4-oiflush-E30; its S3 contradiction rests on one scored cluster). Thresholds set with S3 episodes in view are labelled S3-informed in their batches (B5.6, D3.2).
- **No batch read forward-vault data** (vault_2026, from 2026-12-13); D5b planned from S1 and S2 effects only.

## 2. Batch results in PREREG batch order

Each subsection names its source file and hash, gives the outcome of its verification log in one line, then copies the batch's own sections verbatim (headings demoted by two levels): its verdict (with the numbers per arm), summary or outcome where it has one, family tests, consequences and verification log; then an index of its deviations (id and first words). The full text of every deviation, the per-entry sections and the trial records stay in the batch file. Deviation entries indexed: 437 (L 18, B1 17, B2 20, B3 12, B4 16, B5 15, B6 17, B7 20, B8 20, B9 19, B10 26, D1 19, D2 16, D3 14, D4 22, D5 21, D5b 11, D6 17, D7 17, D8 13, D9 17, D10 19, D11 14, D12 13, D13 13, D14 11).


### 2.1 Batch L: the shared library (lib.py) and L.1 gap_verify_added_direction_notes-H4

Source: `out/L/RESULTS_L.md` (SHA-256 7ac1694e49c76757..., 54284 bytes; cites the PREREG hash: full). Verification-log outcome: adversarial verification: 2 serious, 8 minor findings; fixed before any B batch ran (power table rebuilt for B3.4 / B8.2-guard in their own worlds, trial wrapper extended to 32 entry points); no power label changed; A5 reading decided by the coordinator (D-L19).

#### Verdict (L, verbatim)

- **Acceptance checks: all pass** (table below). A1-A4 and A6-A10 pass. A5 is the run of L.1 itself.
- **L.1 (gap_verify_added_direction_notes-H4): FAIL.** Episode counts move by at most 1 for every definition, but the E30 median V7ns capture moves by 0.039 (> 0.03) between the engine close and the other two closes (one borderline E30 episode more on the 00:00 close). Pre-registered consequence applied: **the registry is kept on the engine close (out/crash_registry.csv, hash in out/crash_registry.sha256) and its borderline set (+-0.25% of a threshold, out/L/registry_borderline.json) must be printed beside every crash result.**
- **How A5 is read (needs the owner's confirmation before B1 or B2 run).** L.1 has its own fail branch (keep the engine-close registry, print the borderline set beside every crash result). That branch could never apply if A5 required an L.1 pass, so A5 is read as satisfied by running L.1 and applying its pre-registered consequence; the crash note designs it the same way ('otherwise the registry lists borderline events ... before any crash-model test'). If the owner reads A5 as requiring an L.1 pass, every later batch is blocked by this result. Batch L does not decide this: **the owner confirms the A5 reading before B1 or B2 run** (verifier finding 3). The verifier rebuilt L.1 with independent code and got the same counts, captures and event flags (0 disagreements); the E30 change comes from a new onset on 2025-02-20 and an onset shift from 2022-10-29 to 2022-11-04, both in out/L/registry_borderline.json.
- **L.1 rerun under the final code (D-L17):** identical to the first run; registered as a counted rerun.
- **Power table (L.11):** 124 arms written to out/power.csv with out/power.sha256 before any B batch (first hash d18041ec9c4b...; rewritten in the fix round before any B batch, D-L9, D-L14, D-L15). Labels: descriptive-shadow 82, powered 23, descriptive-shadow (a priori, 2.12) 9, report-only (no pass rule) 4, cannot pass (report-only) 3, kill-only check (no pass rule) 2, decision rule (no test) 1.
- **Proposal list of 2.8 (i) after the cut:** 2 of 42 statistical proposal arms stay (B7.5-1h, B7.5-4h); every other one is descriptive-shadow at its effect of interest and leaves the list. D1.1 (11 cells) and D11.4 (5 arms) are deterministic p-value rules outside the power table and stay (out/L/proposal_list.csv).
- **What the power table says.** No money arm (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) reaches 50% power at its effect of interest (the highest is B4.1-A at 0.380, MC SE 0.034): the t >= 3.8 hurdle on Delta-CVaR in S2 (1,438 days) is met about 40% of the time at a 15% CVaR improvement with the published v7z - V7ns tracking noise, and the other conditions (v7z CAGR, MaxDD bars, DSR, PBO, both fee levels) cut it further. That label depends on the a-priori tracking noise (D-L14): with the noise at half size 3 money arms would reach 50% (B4.1-A, B4.2-e, B4.2-off), with no noise 4 (B4.1-A, B4.4-PL, B4.4-VWAP, B4.4-PL+1y); these are printed for reference and change no label. Passes of descriptive-shadow arms can create only forward shadow families. Powered arms are mostly add-ons to the HAR (B8), B7.5's 1-h and 4-h bands, B7.6, B9.3 (3), B5.3, B5.5, B7.4 (iii) and B1.4's pooled 3-sigma-drop E30 arm.
- **B3.4 and B8.2's guard in their own worlds (verifier finding 1, D-L15):** rebuilt on the no-stop / ungated sleeve's own daily P&L; power at delta* B3.4-delayed_stop 0.000, B3.4-cooldown 0.000, B3.4-dd_stop 0.000, B8.2-guard 0.000 (also about 0 at half and at zero noise and for each sleeve alone), so the labels stay descriptive-shadow, now from the arms' own worlds. Two things bind in B3.4's own world. (i) The P&L non-inferiority margin (10% of the no-stop mean) is narrower than the sampling error of the mean daily P&L difference: in S2 the margin is 0.51 x the 1.645-SE bound for the ladder at 0% + 2 bp, 0.39 at 0.25%, and 0.09 for the crash-buy at 0.25%, whose no-stop mean is about zero (-0.0001 a day). (ii) Even without that condition the arm needs CVaR t >= 3.8 and the family gate in both windows at both fees on both sleeves, and the crash-buy's P&L is zero on about 89% of days: the power would be only 0.005 for delayed_stop and dd_stop (crashbuy alone 0.005, ladder alone 0.160) and 0.000 for the cooldown (its runs-test gate, 0.10, caps it), reference only.
- **Switch date (2.5):** 2017-12-31 (the first har5_cal_bc 1-day forecast is made at the end of that day). HAR / EWMA sigma-hat over the next 365 days: median 1.041 (p10 0.84, p90 1.36); EWMA on the day before 0.0693, first HAR 0.0909 (daily).
- **Vault:** batch L reads S3 outcomes (benchmarks and the registry run to 2026-12-08), so one vault_open trial is counted (vault_2025).

#### Acceptance checks (L, verbatim)

| check | result | ok |
|---|---|---|
| A1 | neutral hooks reproduce the frozen engine (max rel. diff 0.0 in 4 configurations, ledgers equal); bid_mask ones = V7ns, zeros = v7z; deposit hook = frozen monthly deposits; value-percentile identity patch leaves E0 unchanged | yes |
| A2 | V7ns 2014-01-01..2025-12-08, 1,000 USD, cex0: CAGR 71.44% (71 +- 2), MaxDD -65.51% (-65.5 +- 1.5); 85 USD daily returns vs goal_feasibility series.pkl: corr 1.000000 (fixed 10 USD minimum) and 1.000000 (price-dependent minimum) | yes |
| A2b | S0 warm-up: first S0 day with a target 2011-08-19, usable S0 span 866 days -> S0 checks run; the target's ML part is active from 2011-10-01 (before it the target is the trend rule alone, the engine's fallback), so the S0 span with the full target is 823 days (still >= 365) | yes |
| A3 | rv1_daily vs data/research_cache/rv.csv: 5552 days, median abs rel diff 1.1e-15 | yes |
| A3b | har_benchmark(h, 'rv1', smear=False) vs magnitude.walk(D, h, cal=True).pred: max rel diff 0.0e+00 (h=1), 0.0e+00 (h=7) | yes |
| A3c | rv5_daily vs the store's 5m frame: 5551 days, median abs rel diff 0.0e+00 | yes |
| A4 | 100 null worlds of 20 correlated series: FWER StepM 0.03, SPA 0.03, MCS(alpha 0.05) 0.06 (<= 0.07; MCS at 90%: 0.10 vs nominal 0.10); DM-HLN size 0.052 (h=1), 0.058 (h=7); KV b=0.1 polynomial (99% row corrected, D-L4) to the table to 2 decimals and within 0.03 of the simulated fixed-b limit at every level (max diff 0.023); Kaplan-Meier hand example | yes |
| A5 | L.1 gap_verify_added_direction_notes-H4 ran: FAIL (see below); its pre-registered consequence is applied | yes |
| A6 | the trial wrapper: all 32 guarded entry points (6 backtests of lib_engine; har_benchmark and scored of lib; 24 fits, tests and comparisons of lib_stats, D-L16) refuse a call without a key and with an unregistered key; a backtest and a forecast evaluation run after registration; a rerun is registered again; a batch script calling an unguarded _<name> or __wrapped__ is refused by the audit that check_snapshot runs (b_L.py passes it) | yes |
| A7 | label closure: every walk-forward fit drops a pair whose outcome closes after the refit time; check_origins raises on an origin later than window_end - H and scored() drops such origins | yes |
| A8 | snapshot present, hashes match out/app_snapshot.sha256, every bot import resolves to the snapshot, app/ not on sys.path | yes |
| A9 | power.csv: 124 arms + 7 non-rejection rows, hash matches; dsr refuses a call without var_sr and every dsr call in the code passes it | yes |
| A10 | replay book reproduces alt_day bid/ask on all 1,152,000 quote minutes, Bitstamp close +- 2.2 bp before; app/replayvenue.py (snapshot) accepts it (post-only at the bid rests, a marketable buy fills) | yes |

Extra validations (test_lib.stats_closed_forms): DeLong AUC = Mann-Whitney exactly; PAV = sklearn isotonic; CRPS from 99 quantiles within 1% of the normal closed form; interval score, Kupiec, Christoffersen hand examples; PBO 0.70 on noise and 0.00 with one strong arm; Ledoit-Wolf HAC SE within 25% of the iid closed form; Politis-White short block on iid, long on AR(0.9); paired bootstrap; the river-default detectors (ADWIN, PageHinkley, KSWIN, DDM, EDDM) alarm within 400 points of a step (false alarms on a constant stream of 3,000 points: ADWIN 0, PageHinkley 1, KSWIN 6, DDM 0, EDDM 4).

#### Verification log (fix round, 2026-12-16) (L, verbatim)

The adversarial verifier's findings on batch L and what was done. No B batch had run; no arm outcome existed at any point.

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | serious | Power table: B3.4's arms (and B8.2's guard) were labelled in the V7ns account world, where B3.4's P&L non-inferiority bound cannot be met at no change; the world text said 'as B3.1 on sleeve-level P&L'. | Fixed (D-L15). Benchmark-only runs of the no-stop crash-buy and ladder (both fees) and the ungated harvest sleeve in S1 + S2 (registered as infrastructure); the four rows rebuilt on the arms' own sleeve P&L (lib_power.sim_sleeve). New power at delta*: B3.4-delayed_stop 0.000, B3.4-cooldown 0.000, B3.4-dd_stop 0.000, B8.2-guard 0.000; labels unchanged (descriptive-shadow), now from the arms' own worlds. The 10% P&L margin is narrower than the sampling error in that world, and without it B3.4 would still be only 0.005 for delayed_stop and dd_stop (crashbuy alone 0.005, ladder alone 0.160) and 0.000 for the cooldown (its runs-test gate, 0.10, caps it), reference only (see the verdict). The verifier's 0.59 'without pnl_ni' was in the V7ns account world, not the sleeve's. out/power.csv, out/power.sha256, out/L/proposal_list.csv and out/L/proposal_list.sha256 rewritten before any B batch; logged as D-L15. |
| 2 | serious | The trial wrapper covered only the six backtest functions; no forecast-evaluation entry point was guarded, and this was not listed as a deviation. | Fixed (D-L16). 32 guarded entry points: the 6 backtests, lib.har_benchmark and lib.scored, and 24 fits, tests and comparisons of lib_stats; check_snapshot() refuses a batch script that calls the unguarded versions (lib.audit_raw_calls). A6 extended to all of them and to the audit; acceptance rerun: pass. |
| 3 | minor | A5 is read as satisfied by running L.1 and applying its fail branch; that reading needs the owner. | Open for the owner: flagged in the verdict; the owner confirms the A5 reading before B1 or B2 run. Batch L does not decide it. |
| 4 | minor | Every money arm's label depends on the a-priori tracking-noise scale, which 2.8 rule c does not name. | Recorded as D-L14; out/power.csv and the table below print each money arm's power with the noise at half and at zero size. Labels stay on the hashed construction; at half noise 3 money arms would reach 50%, with no noise 4. |
| 5 | minor | sim_money drew DSR, PBO (and, partly, the second fee level) from fresh worlds instead of the world that passed. | Fixed (D-L9): DSR and PBO now use the S2 world that met the window conditions; the second fee level keeps the same benchmark draw with noise correlated 0.9 (by design). All money arms recomputed; no label changed. |
| 6 | minor | Some labels sit within Monte Carlo error of the 50% line. | Fixed: every power has its MC SE in out/power.csv (mc_se) and in the table below; the arms within 2 SE of 0.5 are listed under the table. Labels stay on the pre-registered number of worlds. |
| 7 | minor | Register and blinding bookkeeping: the D-L5 dry run was not counted; D-L12 rewrote two lines in place; L.1's key hashes code edited after the run. | Fixed: the dry run is now a counted rerun (one appended line, D-L5); the in-place rewrite is disclosed in D-L12 and the fix round only appended; L.1 was rerun once under the final code as a registered, counted rerun (D-L17): identical to the first run. |
| 8 | minor | A4's fixed-b check is circular and the 99% coefficients may be off. | Fixed as far as possible here (D-L4): the 99% row corrected to (4.1618, .5368, -.9077) (2.747 at b = 0.1 instead of 2.738); A4 now also requires the polynomial within 0.03 of the simulated limit at every level (max diff 0.023). The paper itself could not be read from this machine; re-check against it when possible. No decision used the 99% row. |
| 9 | minor | The 85 and 250 USD benchmark paths start in 2014, so their S2 numbers describe a grown account; the price-dependent minimum never binds on them. | Stated (D-L18 and under the benchmark table): batches that need an 85 USD account in S2 start their own run at the window. |
| 10 | minor | A2b's first S0 target day is the engine's trend-rule fallback. | Printed beside A2b: the ML part is active from 2011-10-01; the S0 span with the full target is 823 days, so 'S0 checks run' holds. |

The whole table was recomputed with the final code and the same seeds. Rows whose power at delta* changed: 17 (B3.1-G1-M0, B3.1-G1-Mstar, B3.1-G2-M0, B3.1-G2-Mstar, B3.2-M0, B3.2-Mstar, B4.1-A, B4.1-B, B4.1-C, B4.2-e, B4.2-off, B4.3, B6.2-S, B6.2-Q, B10.2-D, B10.2-V, B10.3), all money arms with a DSR or PBO condition (D-L9's same-draw fix); the four sleeve rows were recomputed in their new worlds (D-L15) and stay at 0.000, 0.000, 0.000, 0.000; every other row reproduced exactly. Label changes: none. The table's first hash was d18041ec9c4b9a4223e2612f608093bb66529d8c45dd9ea070bcf78ff6ae2276 (kept as out/L/power_first_hash.csv); the current one is in out/power.sha256.
Reference checks (out/L/reference_checks.json, no label): B3.4-delayed_stop with {'pnl_ni': False}: 0.005; B3.4-cooldown with {'pnl_ni': False}: 0.000; B8.2-guard with {'pnl_ni': False}: 0.060; B3.3-crashbuy-A with {'maxdd_cut': None}: 0.245; B3.3-ladder-A with {'maxdd_cut': None}: 0.245

#### Coordinator decision (2026-12-16): reading of A5 (L, verbatim)

A5 is L.1 (gap_verify_added_direction_notes-H4). PREREG L.1 pre-specifies both outcomes: on pass, nothing changes; on fail, "the registry is kept on the engine close and the borderline set (±0.25% of a threshold) is printed beside every crash result", and the registry hash is frozen for all crash entries. L.1 failed only on the E30 median-capture range (0.039 against a 0.03 tolerance; counts within 1 episode everywhere) and its pre-registered fail branch has been applied. A5 is therefore read as satisfied by the applied fail branch: the library is accepted, the registry stays on the engine close, and every crash result (B1, B2, B3) must print the borderline set beside it. This reading follows the text of L.1 and changes no threshold, test or consequence; it is recorded here as a deviation-log entry (D-L19) rather than left to the owner, because it is a methodological reading, not a money decision.

#### Deviations of L (index: id and first words; full text under "Deviations" in `out/L/RESULTS_L.md`)

- D-L1 Download cache location. PREREG 2.1 names research_V0.11/cache/ for downloads; the workflow running this batch requires public downloads to be cached under the session ...
- D-L2 DM-HLN kernel. Acceptance A4 found the first implementation (Bartlett weights at lag max(h-1, 5)) oversized at h = 7 (7.1-8.3% at 5%). lib.dm_hln now uses the ...
- D-L3 SPA recentering. The first SPA implementation recentered with the wrong inequality (a planted effect was not detected: p = 0.51). Fixed before any outcome (Hansen 2005: ...
- D-L4 Fixed-b critical values. lib uses the Kiefer-Vogelsang (2005) Bartlett polynomial (95% at b = 0.1: 1.866). The 99% row was first written from a wrong recollection, ...
- D-L5 Dry run of L.1. To test the code path, L.1 was run once against a temporary register before the registered run, and its numbers were printed. That broke 2.13 blinding ...
- D-L6 Setup crash and resume. The registered setup stopped after L.1 on a type error in the template step (a numpy array used as a Series). The tail was re-run with 'b_L.py ...
- D-L7 Infrastructure registration. The trial wrapper refuses any guarded call without a registered key, including batch L's own benchmark and acceptance runs. They run under ...
- D-L8 Earlier trials registered by batch L. 2.9's earlier trials that trials.BACKFILL does not hold are registered once here (kind 'variant'): C11's 3 DVOL-band horizons ...
- D-L9 Power table: approximations. L.11's worlds are fixed in lib_power.py's docstring and written beside every arm in out/power.csv. Shortcuts in the simulation (not in any ...
- D-L10 Interpretations in the power table. Where an entry is ambiguous the stricter reading was taken and written into the bar text of out/power.csv: B7.1 and B9.2 must hold at ...
- D-L11 L.1 close definitions. The 00:00 UTC close (last minute stamped on the day) and the crash note's close file (the store's 1d frame) agree exactly; the engine close is the ...
- D-L12 Register key of status lines. The first Register.update wrote each status line (ran, failed) under a new key, which trials.count() would count as separate trials. Fixed ...
- D-L13 Registry end day. The registry was first written from the engine close including 2026-12-09, a partial day in the store (minutes to 04:43 UTC). It was rebuilt the same ...
- D-L14 Tracking noise in the money worlds. 2.8 rule c and L.11 describe the risk-claim world as the benchmark's lower tail scaled with the mean restored, and name no tracking ...
- D-L15 Sleeve worlds for B3.4 and B8.2 guard. Verifier finding 1 (serious): the first table labelled B3.4's three arms (and B8.2's guard) in the V7ns 85 USD account world with ...
- D-L16 Trial wrapper on the forecast-evaluation entry points. Verifier finding 2 (serious): the first lib guarded only the six backtest functions of lib_engine, although 2.9 ...
- D-L17 L.1 key and rerun. L.1's registered key (e9e27c65...) hashes lib.py and lib_engine.py as they were before D-L12 and D-L13 (L1.json 16:18, lib.py 16:38, lib_engine.py ...
- D-L18 Benchmark paths at 85 and 250 USD start in 2014. The L.5 benchmark series at 85 and 250 USD start on 2014-01-01, so by S2 the account has grown far above its starting ...

### 2.2 Batch B1: crash model: price/vol and implied-vol layers (crash_tail_model-H1, -H2, -H8, -H5)

Source: `out/B1/RESULTS_B1.md` (SHA-256 12f0ba131f61bdc8..., 71256 bytes; cites the PREREG hash: full). Verification-log outcome: 4 minor; lib.split_assets unit bug fixed by a corrected copy, B1.1 and B1.4 rerun as counted variants; no verdict changed; D-B1-3 reading still awaits approval (the arm fails either way).

#### Verdict (B1, verbatim)

| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |
|---|---|---|---|---|---|---|---|
| B1.1-F3F4 | crash_tail_model-H1 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | pooled dLS -0.00185 (95% CI [-0.00446, 0.00089], p 0.1900, Holm-8 p 1.0000); crash - mirror +0.00263; BTC S1 +0.00282, S2 -0.00207; alts -0.00002; calibration not established |
| B1.1-F4b | crash_tail_model-H1 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | pooled dLS -0.00371 (95% CI [-0.00560, -0.00188], p 0.0004, Holm-8 p 0.0032); crash - mirror +0.00109; BTC S1 -0.00231, S2 -0.00000; alts -0.00466; calibration not established |
| B1.2-bottom | crash_tail_model-H2 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | sign found -; pooled dLS at that sign +0.00275; two-sided p 0.2667, Holm-8 p 1.0000; DVOL S1+S2 dLS +0.00302 |
| B1.2-top | crash_tail_model-H2 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | sign found +; pooled dLS at that sign +0.00195; two-sided p 0.2595, Holm-8 p 1.0000; DVOL S1+S2 dLS -0.00238 |
| B1.3 | crash_tail_model-H8 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | recalibrated: BTC cells meeting 4/16, decades 0.12; raw: 1/16, decades 0.50 |
| B1.4-drop3sd-E7 | crash_tail_model-H5 | descriptive-shadow | 0.376 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.044 (O 2367, E 2268.0; 95% CI [0.949, 1.139]; p 0.3763, Holm-8 p 1.0000) |
| B1.4-drop3sd-E30 | crash_tail_model-H5 | powered | 0.617 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.044 (O 1519, E 1455.2; 95% CI [0.828, 1.267]; p 0.7223, Holm-8 p 1.0000) |
| B1.4-oiflush-E7 | crash_tail_model-H5 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.002 (O 68, E 67.9; 95% CI [0.687, 1.286]; p 1.0000, Holm-8 p 1.0000) |
| B1.4-oiflush-E30 | crash_tail_model-H5 | descriptive-shadow | 0.000 | yes | **killed**: S3 O/E 15.336 (O 29, E 1.9; 2 trigger days in S3, scored post-trigger origins only after 2026-05-04 (one cluster); SE not estimable) | **failed** | CI below 1; O/E 0.274 (O 10, E 36.5; 95% CI [0.000, 0.685]; p 0.0016, Holm-8 p 0.0112) |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply.

- The Holm-8 and Holm-6 readings give the same decision for every arm at 5%.
- B1.4-oiflush-E30 met its rule in its scored window and failed on the S3 kill (2.3): killed: S3 O/E 15.336 (O 29, E 1.9; 2 trigger days in S3, scored post-trigger origins only after 2026-05-04 (one cluster); SE not estimable). Its trigger is the daily open-interest flush rule of D-B1-3, an interpretation fixed on synthetic data before the run whose approval by the owner or coordinator is still pending (the per-row reading of the entry's wording would flag almost every day). The in-window result depends on that reading and rests on 18 flush days in 14 date clusters and O = 10 event days; Layer 0's own O/E over every scored origin of the same window is 0.857 (context); label descriptive-shadow (power 0.000 at delta*). The in-window "CI below 1" is not evidence for a post-flush guard or advisory note and is not to be cited as such: the arm failed, it had no power at its effect of interest, and the S3 contradiction itself rests on one scored cluster.
- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.
- PREREG.md SHA-256 after the run and after fix round 1: 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged).

#### Family tests (F-CRASH) (B1, verbatim)

Holm over the batch's pooled tests (2.8; B1 shared). p = two-sided cluster-bootstrap p (B1.2: 2 min(p+, p-); B1.4: max of the bootstrap and exact Poisson p).

| arm | p | Holm-8 adjusted | Holm-6 adjusted (pooled traditional only) |
|---|---|---|---|
| B1.1-F3F4 | 0.1900 | 1.0000 | 0.9498 |
| B1.1-F4b | 0.0004 | 0.0032 | 0.0024 |
| B1.2-bottom | 0.2667 | 1.0000 | 1.0000 |
| B1.2-top | 0.2595 | 1.0000 | 1.0000 |
| B1.4-drop3sd-E7 | 0.3763 | 1.0000 | 1.0000 |
| B1.4-drop3sd-E30 | 0.7223 | 1.0000 | 1.0000 |
| B1.4-oiflush-E7 | 1.0000 | 1.0000 | (not in the 6) |
| B1.4-oiflush-E30 | 0.0016 | 0.0112 | (not in the 6) |

BTC members of F-CRASH in B1 (mean dLS vs Layer 0; B1.1 on the standard windows, B1.2 on the DVOL windows at the pooled sign). Holm is primary (D6.2), StepM the cross-check. No B1 pass uses this test (the BTC conditions of B1 are sign and calibration kill-only conditions); B2 runs the joint test over the BTC members of B1 and B2 from out/B1/btc_dlogscore_series.csv.

| window | member | one-sided p | Holm (B1 members) | StepM t | StepM adjusted p |
|---|---|---|---|---|---|
| S1 | B1.1-F3F4 | 0.3597 | 1.0000 | 0.75 | 0.6446 |
| S1 | B1.1-F4b | 0.9986 | 1.0000 | -2.45 | 0.9880 |
| S1 | B1.2-bottom | 0.2342 | 0.9366 | 1.17 | 0.3196 |
| S1 | B1.2-top | 0.8712 | 1.0000 | -1.02 | 0.9874 |
| S2 | B1.1-F3F4 | 1.0000 | 1.0000 | -2.53 | 0.9988 |
| S2 | B1.1-F4b | 1.0000 | 1.0000 | -1.49 | 0.9978 |
| S2 | B1.2-bottom | 0.6481 | 1.0000 | -0.67 | 0.9972 |
| S2 | B1.2-top | 0.9174 | 1.0000 | -1.77 | 0.9988 |

#### Verification log (B1, verbatim)

Adversarial verification of the registered run (4 findings, all minor). Each finding and what was done:

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | minor | lib.split_assets (batch L) splits TRXUSDT at 2024-12-03 with no gap: under pandas 3 the kline index is in ms and the median step (computed for ns) is 1e-06 days, so any daily move above 90% starts a new id; TRX's last 371 rows dropped out of the B1.1 alt block and the B1.4 pooled drop sample | **fixed** (counted rerun, 2.14) | corrected copy split_assets_b1 in b1_crash.py (lib.py not edited); B1.1 and B1.4 rerun as 6 counted variant trials plus one vault_open; B1.2 and B1.3 carried; every number without an alt input asserted identical (0 differences); alt block 553 blocks, F4b alt dLS -0.00466, F3F4 alt dLS -0.00002, drop triggers 417, O/E E7 1.0437 and E30 1.0439, as the verifier computed; no verdict changed; D-B1-16; reported to the coordinator and batch L (B10) |
| 2 | minor | 481 zero sum_open_interest rows in the Binance metrics cache, silently treated as missing by the flush rule and not mentioned in the data notes | **fixed** (documented; no rerun needed) | the treatment (masked as missing) was already in the registered code and stays; D-B1-17 and the data and B1.4 notes give the count, the dates, and the detection count under the log(0) reading (37 flush days vs 20, matching the verifier) |
| 3 | minor | B1.3's tolerance coded as abs(obs/pred - 1) <= 0.25; the literal reading abs(pred/obs - 1) <= 0.25 was not listed among the D-B1-8 interpretations | **fixed** (documented; no rerun needed) | D-B1-8 records the coded reading; both readings recounted from the stored cells: recalibrated 4/16 and 4/16, raw 1/16 and 1/16, decades 0.12 and 0.12 (raw 0.50 and 0.50); no cell differs; the B1.3 verdict is the same |
| 4 | minor | D-B1-3's daily open-interest flush rule makes the trigger much rarer than the per-row wording; the only arm that met its in-window rule (oiflush-E30) depends on it; the in-window "CI below 1" should not be cited as evidence for a post-flush guard | **open: needs the owner's or coordinator's approval** (documented; the verdict does not depend on it) | the implementer cannot approve its own interpretation: D-B1-3 now says approval is pending; the verdict notes and consequences say the in-window result depends on the reading and is not evidence for a post-flush guard or note; the S3 kill is stated to rest on one scored cluster (S3 trigger days 2026-05-04, 2026-12-04; scored post-trigger origins only after 2026-05-04); the arm stays failed whatever the approval |

For the coordinator and batch L (not changed by B1, which may not edit lib.py): lib.split_assets needs the unit-independent step before B10 runs, since B10 applies the rule to every USDT pair and would otherwise split any coin with a daily move above 90% without a gap. Seen in passing: lib.cex_quotes computes stale_min from index.asi8 // 60e9 and lib.replay_book computes t from index.asi8 // 1e9, both assuming nanoseconds while lib.minutes and lib.cex_quotes return second-unit indexes under pandas 3 (stale_min is then always 0); B1 uses neither, B5 computes its own staleness.

#### Consequences (PREREG B1.1-B1.4, 2.12) (B1, verbatim)

- **B1.1-F3F4: failed.** the F3 + F4 layer is dropped from M*.
- **B1.1-F4b: failed.** the vol-of-vol flag F4b is dropped from M*.
- Either way B3's primary gate model M0 contains F3 and F4 with beta = 0.4, fixed a priori (B3 shared), whatever B1 shows. The BTC Layer 0, flags and VRP flags used here are in out/B1/btc_layer0_flags.csv for B2 and B3.
- **B1.2-bottom: failed.** the IV term stays out of the crash model.
- **B1.2-top: failed.** the IV term stays out of the crash model.
- **B1.3: failed.** The crash monitor carries an explicit "uncalibrated" label and its alarm band is widened to the observed spread: BTC era x event obs/pred from 0.65 to 1.13 recalibrated (0.85 to 1.57 raw) over the 16 cells (weight-0 monitor setting; no live change, 2.12). M* is not required to carry the recalibration.
- **B1.4-drop3sd-E7: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-drop3sd-E30: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-oiflush-E7: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-oiflush-E30: CI below 1 in its window, then killed by the S3 rule (2.3), so failed.** No advisory note is logged; nothing changes. (A pass would only have logged an advisory note with no effect on any order.) The in-window result depends on the daily flush reading of D-B1-3 (approval pending) and is not evidence for a post-flush guard or note.
- M* composition choices decided by B1 (for B3, which registers the 9 choices, D-L8): F3 + F4 layer out; F4b out; IV/VRP bottom out; IV/VRP top out; recalibration not required. B2 decides the crypto flags.

#### Deviations of B1 (index: id and first words; full text under "Deviations" in `out/B1/RESULTS_B1.md`)

- D-B1-1 Download cache. Public downloads (FRED, Binance klines and BVOL files, Deribit DVOL) are cached under the session scratchpad (r2data/) through lib.dl and logged in ...
- D-B1-2 BVOL loading. lib.bvol concatenates every tick (~77 million rows with three text columns), which does not fit safely in this machine's 15 GB. b1_crash.bvol_daily reads ...
- D-B1-3 Open-interest flush, daily rule (interpretation, fixed on synthetic data before any real outcome). B1.4 defines the flush as "the 60-minute OI change below its expanding ...
- D-B1-4 Holm family (interpretation). "Holm across the pooled traditional-market tests of this batch (H1, H2, H5)" is applied to all 8 arms of B1.1, B1.2 and B1.4, as the hashed ...
- D-B1-5 Rows for trading-day series (interpretation). 2.7 converts horizons (x 5/7) and the trailing year (252 rows) for trading-day series. The flag windows use the same ...
- D-B1-6 B1.2 two-sided test (interpretation). "Pooled two-sided p < 0.05 (Holm) in one tail" with beta fixed at 0.4 and no assumed sign: the two signed models logit P0 + 0.4 x ...
- D-B1-7 B1.2 crypto sample (interpretation). "The same sign in the crypto DVOL sample" is judged on the DVOL windows S1 + S2 pooled (2021-03-24..2025-12-08), the one DVOL sample ...
- D-B1-8 B1.3 construction (interpretation). Cells use non-overlapping H-day blocks from each era's first scored origin (the power table's construction; the daily-origin version ...
- D-B1-9 B1.4 construction (interpretation). Post-trigger origins are rows t .. t + 29 (t .. t + 20 for trading-day series), starting at the close of the trigger day (the first ...
- D-B1-10 Layer 0 numerics (construction). Layer 0 for E-events needs 365 (252) label-closed origins with a defined event and is clipped to [0.001, 0.999] so that log scores exist ...
- D-B1-11 F-CRASH StepM across B1 and B2. B1 runs before B2, so the joint test over the BTC members of B1 and B2 cannot run here. B1 reports the B1 part (Holm primary per D6.2, ...
- D-B1-12 Placebo construction (interpretation). 2.11 (a): in each of 200 draws the lagged flags of every traditional asset are rolled (circularly) by the same random 30-365 ...
- D-B1-13 B1.3 S3 kill (interpretation). 2.3's sign rule has no sign for a calibration tolerance; a B1.3 pass would be killed if the S3 mean over the four events of ...
- D-B1-14 DSR. Not computed: 2.8's DSR bar applies to passes that create a shadow family or a weight-0 money source; B1's passes feed M* (B3 tests the money arms, with their own ...
- D-B1-15 Development (2.13). The pipeline was developed on synthetic series (every price series replaced by a stationary bootstrap of its demeaned log returns via lib.synthetic; ...
- D-B1-16 lib.split_assets unit bug (a bug found after the run; fix round 1; counted rerun). lib.split_assets (batch L) takes the median step of the kline index as ...
- D-B1-17 Zero open-interest rows (a data defect, documented in fix round 1). The Binance BTCUSDT metrics cache has 481 rows with sum_open_interest = 0 (2021-05-22..2026-10-15, on ...

### 2.3 Batch B2: crash model: crypto flags and the Crypto Carry replication (crash_tail_model-H4, derivatives_positioning-H12V, onchain_valuation-H1, sentiment_attention_news-H2)

Source: `out/B2/RESULTS_B2.md` (SHA-256 1dc0a3aaa0d23f96..., 63811 bytes; cites the PREREG hash: full). Verification-log outcome: 4 minor (+1 found in the fix round); B2.4 rerun under the from-origin event (co-primary) and B2.1 era Brier added; no verdict changed.

#### Verdict (B2, verbatim)

| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |
|---|---|---|---|---|---|---|---|
| B2.1-F7 | crash_tail_model-H4 | descriptive-shadow | 0.000 | no | not reached (rule not met); combined: same sign; F1: S3 kill not applicable; F2: same sign | **failed** | S1 dLS -0.00307 (95% CI [-0.01013, 0.00188], family Holm p 1.0000, slope 0.59); S2 dLS +0.00192 (95% CI [-0.00076, 0.00617], family Holm p 1.0000, slope 0.46); pooled t -0.41 (hurdle 3.8); calibration not established |
| B2.1-F30 | crash_tail_model-H4 | descriptive-shadow | 0.000 | no | not reached (rule not met); combined: contradicted in S3; F1: S3 kill not applicable; F2: contradicted in S3 | **failed** | S1 dLS -0.01286 (95% CI [-0.03050, -0.00000], family Holm p 1.0000, slope -0.02); S2 dLS +0.00124 (95% CI [-0.01088, 0.01217], family Holm p 1.0000, slope 1.55); pooled t -1.26 (hurdle 3.8); calibration not established |
| B2.2-BTC-skew1m | derivatives_positioning-H12V | descriptive-shadow | 0.099 | no | not reached (rule not met); same sign | **failed** | slope -0.1040 (HAC SE 0.1681, p HAC 0.5396, p boot 0.4607, n 46); Holm-2 p 0.5396, Holm-4 p 1.0000; ETH slope +0.1533 |
| B2.2-BTC-ret1m | derivatives_positioning-H12V | cannot pass (report-only) | n/a | no | not reached (rule not met) | **failed** (report-only: the return regressions cannot pass on their own (PREREG B2.2)) | slope +0.0238 (HAC SE 0.0377, p HAC 0.5316, p boot 0.6567, n 46); Holm-4 p 1.0000 |
| B2.2-ETH-skew1m | derivatives_positioning-H12V | kill-only check (no pass rule) | n/a | no | not reached (rule not met) | **failed** (kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon) | slope +0.1533 (HAC SE 0.1020, p HAC 0.1401, p boot 0.3003, n 46) |
| B2.2-BTC-skew3m | derivatives_positioning-H12V | descriptive-shadow | 0.101 | no | not reached (rule not met); same sign | **failed** | slope +0.7066 (HAC SE 0.3776, p HAC 0.0840, p boot 0.2232, n 15); Holm-2 p 0.4463, Holm-4 p 0.8926; ETH slope +0.2738 |
| B2.2-BTC-ret3m | derivatives_positioning-H12V | cannot pass (report-only) | n/a | no | not reached (rule not met) | **failed** (report-only: the return regressions cannot pass on their own (PREREG B2.2)) | slope +0.2360 (HAC SE 0.1848, p HAC 0.2239, p boot 0.3295, n 15); Holm-4 p 0.9886 |
| B2.2-ETH-skew3m | derivatives_positioning-H12V | kill-only check (no pass rule) | n/a | no | not reached (rule not met) | **failed** (kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon) | slope +0.2738 (HAC SE 0.3591, p HAC 0.4593, p boot 0.5971, n 15) |
| B2.3 | onchain_valuation-H1 | descriptive-shadow | 0.010 | no | not reached (rule not met); vs base: same sign; vs price-only: same sign | **failed** | S1 BSS vs base -0.0207 (p 0.5451), vs price-only +0.0390 (p 0.2531), family Holm p 1.0000; S2 BSS vs base -0.0226 (p 0.5747), vs price-only +0.1926 (p 0.0030), family Holm p 1.0000 |
| B2.4-A | sentiment_attention_news-H2 | descriptive-shadow | 0.378 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3) | **failed** | S1 R_base 1.61 (CI [1.04, 1.89], 31 events on 39 days, 8 blocks), R_match 1.59 (CI [0.71, 2.45]); S2 R_base 1.21 (CI [0.00, 2.07], 7 events on 12 days, 2 blocks), R_match 0.68 (CI [0.37, 1.17]); Holm-2 p 1.0000, F-CRASH ratio-member Holm p 1.0000 (fix round 1) |
| B2.4-A (from-origin event, co-primary; fix round 1) | sentiment_attention_news-H2 | descriptive-shadow (the power table's base rate is the from-origin event's) | 0.378 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3, from the flags alone) | **failed** (fails under both event definitions) | S1 R_base 1.12 (CI [0.24, 1.53], 14 events on 39 days, 8 blocks), R_match 5.03 (CI [0.60, 10.53]); S2 R_base 0.00 (CI [0.00, 0.00], 0 events on 12 days, 2 blocks), R_match 0.00 (CI [0.00, 0.00]); family p (F-CRASH ratio-member Holm) 1.0000 |
| B2.4-B | sentiment_attention_news-H2 | descriptive-shadow | 0.173 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3) | **failed** | S1 R_base 1.90 (CI [1.71, 2.03], 56 events on 60 days, 8 blocks), max single 1.91; S2 R_base 1.15 (CI [0.00, 1.65], 10 events on 18 days, 5 blocks), max single 1.38; Holm-2 p 1.0000, F-CRASH ratio-member Holm p 1.0000 (fix round 1); pooled log-ratio t 5.88 (hurdle 3.8) |
| B2.4-B (from-origin event, co-primary; fix round 1) | sentiment_attention_news-H2 | descriptive-shadow (the power table's base rate is the from-origin event's) | 0.173 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3, from the flags alone) | **failed** (fails under both event definitions) | S1 R_base 1.48 (CI [0.80, 2.63], 28 events on 60 days, 8 blocks), max single 1.53; S2 R_base 0.19 (CI [0.00, 0.83], 1 event on 18 days, 5 blocks), max single 0.48; family p (F-CRASH ratio-member Holm) 1.0000; pooled log-ratio t 0.53 (hurdle 3.8) |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply.

- B2.2 entry verdict: **does not replicate** (Crypto Carry Table 8, post-publication, 2022-02..2025-12-08).
- Arms whose pass depends on the Holm reading (B2-wide Holm >= 0.05): none.
- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.
- **B2.4 event definition (fix round 1; D-B2-8, D-B2-16, D-B2-19).** The entry writes only 'drawdown >= 15% within 30 days'. The registered primary event is the peak-to-trough drawdown (B2.3's wording); the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin. Both are now co-primary (the 'from-origin event' rows above), each against its own expanding base rate (mean in S1 / S2: peak-to-trough 0.512 / 0.495, from-origin 0.335 / 0.309). R_base(J) in S1 / S2: peak-to-trough 1.61 / 1.21 (A) and 1.90 / 1.15 (B); from-origin 1.12 / 0.00 (A) and 1.48 / 0.19 (B). The registered reference column (0.73 / 0.00 and 0.95 / 0.12) divided from-origin events by the peak-to-trough base rate and is superseded (D-B2-16). With the right base both definitions put S1 above 1 (the from-origin CIs include 1) and they part in S2, where the from-origin ratios are below 1 (A: 0 events on 12 J_A days in 2 blocks, a degenerate bootstrap CI; B: 1 event on 18 J_B days). **The sign of the S2 effect depends on the event definition, so an R_base above 1 under the peak-to-trough event must not be read as evidence that euphoria plus attention (A) or attention plus carry (B) raises crash risk.** Neither definition meets B2.4's rule in either arm, so the verdicts (failed, failed) do not depend on the definition.
- B2.4-B clears the seen hurdle under the peak-to-trough event (pooled t of log R_base 5.88 >= 3.8, driven by S1), but not under the from-origin event (t 0.53), and fails its window conditions: S2 R_base 1.15 with a CI that includes 1, and the joint flag is not above the larger single flag in S1 (1.897 vs 1.905) or S2 (1.153 vs 1.380). A hurdle met alone is not support (2.8).
- B2.3: the valuation model does not beat the expanding base rate in either window (BSS -0.0207 in S1, -0.0226 in S2), although it beats the price-only model in S2 (BSS +0.1926, one-sided p 0.0030); the pass needs both benchmarks in both windows.
- B2.2: post-publication BTC skew slopes are -0.104 (1 month, the paper's sign, p 0.540) and +0.707 (3 months, the opposite sign); the paper's OKEx in-sample values are -0.21 and -0.14. ETH slopes are +0.153 and +0.274. A failed replication (decay or no effect) is the recorded result.
- PREREG.md SHA-256 after the run: 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged).

#### Verification log (B2, verbatim)

Adversarial verification of the registered run: 4 findings, all minor. While fixing finding 1 the implementer found a bug in a reference column of the registered B2.4 tables (1b). Each item and what was done (fix round 1, b2_fix1.py):

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | minor | B2.4's primary event is the peak-to-trough drawdown (D-B2-8), while the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin; the headline R_base values change direction with the definition (registered 1.61 / 1.21 (A), 1.90 / 1.15 (B) against the from-origin reference 0.73 / 0.00, 0.95 / 0.12) | **fixed** (both B2.4 arms rerun under the from-origin event: 2 counted variant trials) | The from-origin event is co-primary in the verdict table, with full inference against its own base rate (D-B2-19): R_base S1 / S2 1.12 / 0.00 (A), 1.48 / 0.19 (B); B2.4-B's pooled t 0.53 (5.88 under peak-to-trough). The verdict notes now say that the sign of the S2 effect depends on the definition and that R_base above 1 is not evidence that euphoria plus attention raises crash risk. Neither definition meets the rule: B2.4-A failed, B2.4-B failed (unchanged). The registered peak-to-trough numbers were recomputed by the same code path with 0 differences. |
| 1b | minor (found in fix round 1) | The registered column 'ref: from-origin R_base' divided from-origin events by the expected count under the peak-to-trough base rate (mean base in S1 0.512 against 0.335 for the from-origin event), so the reference values (which the verifier reproduced) were too low, and part of the reported change of direction came from this denominator | **fixed** (D-B2-16) | Reproduced exactly, then replaced by the co-primary evaluation. With the right base both definitions give R_base above 1 in S1 (the from-origin CIs include 1); they part only in S2. The column decided nothing; it stays in the B2.4 tables labelled superseded. |
| 2 | minor | B2.4's family correction is Holm over its own 2 arms, more lenient than 2.8's rule that ratio members enter F-CRASH through Holm | **accepted; logged as a deviation** (D-B2-17), family-wide Holm printed | Holm over F-CRASH's 15 ratio and slope members and over all 23 F-CRASH arms (the from-origin variants included; B1.3 and B8.4's not-yet-run tail arm at p = 1): B2.4-A 1.000 / 1.000, B2.4-B 1.000 / 1.000, from-origin 1.000 / 1.000 (A) and 1.000 / 1.000 (B). B2.4's fix-round family p is the larger of Holm-2 and the 15-member Holm. No verdict changes. Later batches: B8.4's tail arm should enter the 15-member family. |
| 3 | minor | B2.1's secondary metric 'Brier reliability by era' was reported per window only, and the omission was not logged | **fixed** (D-B2-18; 2 counted variant trials, an identical recomputation) | Brier decomposition by BTC era (2018-21, 2022-23, 2024-01-11 onward, inside 2020-09-01..2025-12-08), pooled and per asset, in the B2.1 sections. The rebuilt blocks are identical to the registered run (dLS against b2_series.csv max abs difference 5.0e-11, the CSV's 10-digit rounding; Brier decompositions against B2.json 0.0e+00; BTC Layer 0 identical to B1's file). Reliability arm / Layer 0 by era: F7 0.0108 / 0.0073, 0.0043 / 0.0021, 0.0072 / 0.0103; F30 0.0490 / 0.0583, 0.0132 / 0.0125, 0.0071 / 0.0057. No pass depends on it. |
| 4 | minor | b2_crash.py's docstring gave the wrong ETH Layer 0 seeds (20261237 / 20261260; the code uses 20261244 / 20261267) | **fixed** (D-B2-20; documentation only) | Docstring corrected. The code's docstring-free AST hash equals the registered file's (3959f5b0cfde); the file's SHA-256 is now 0acfbb35beb5 (registered 2207d98641ca). No number changes. |

Seen in passing (for the coordinator and batch L; nothing changed here): the power table's base rate for B2.3 (DD30_90 in b_L.py dd_rate) is also the drop from the origin, while B2.3 writes 'peak-to-trough drawdown >= 30%'. B2.3 is scored on the peak-to-trough event as written; its power-table label (descriptive-shadow) stays as hashed, since no label changes after an outcome is seen (2.8). B2.3 failed on its point estimates (BSS against the base rate below 0 in S1 and S2), so the label decides nothing.

Final arm verdicts after fix round 1: B2.1-F7 failed, B2.1-F30 failed, B2.2 skew and return arms failed (does not replicate; ETH arms kill-only), B2.3 failed, B2.4-A failed and B2.4-B failed, each under both event definitions. Nothing changed from the registered run.

#### Family tests (F-CRASH) (B2, verbatim)

BTC forecast members of F-CRASH in B1 and B2 (mean loss statistics), per window, each member on its own window (2.8). Holm is primary (D6.2), StepM the cross-check (5,000 stationary-bootstrap draws on the union of block dates; B2.3 as 90-day block means of its two Brier differentials, its StepM p the larger). One-sided p: B1 members from out/B1/B1.json; B2.1 the cluster-bootstrap P*(dLS <= 0); B2.3 the larger of its two block-bootstrap P*(BSS <= 0).

| window | member | one-sided p | Holm (7 members) | StepM t | StepM adjusted p |
|---|---|---|---|---|---|
| S1 | B1.1-F3F4 | 0.3597 | 1.0000 | 0.74 | 0.8456 |
| S1 | B1.1-F4b | 0.9986 | 1.0000 | -2.33 | 0.9970 |
| S1 | B1.2-bottom | 0.2342 | 1.0000 | 1.03 | 0.6396 |
| S1 | B1.2-top | 0.8712 | 1.0000 | -1.03 | 0.9970 |
| S1 | B2.1-F7 | 0.8640 | 1.0000 | -0.98 | 0.9970 |
| S1 | B2.1-F30 | 0.9926 | 1.0000 | -1.39 | 0.9970 |
| S1 | B2.3 | 0.5451 | 1.0000 | -0.18 | 0.9906 |
| S2 | B1.1-F3F4 | 1.0000 | 1.0000 | -2.36 | 1.0000 |
| S2 | B1.1-F4b | 1.0000 | 1.0000 | -1.63 | 0.9998 |
| S2 | B1.2-bottom | 0.6481 | 1.0000 | -0.71 | 0.9990 |
| S2 | B1.2-top | 0.9174 | 1.0000 | -1.82 | 1.0000 |
| S2 | B2.1-F7 | 0.1804 | 1.0000 | 0.96 | 0.6638 |
| S2 | B2.1-F30 | 0.4765 | 1.0000 | 0.23 | 0.9434 |
| S2 | B2.3 | 0.5747 | 1.0000 | -0.09 | 0.9990 |

Holm-entering members (2.8: slopes and ratios):

| arm | own p | Holm (entry family) | Holm (cross-check) | B2-wide Holm (7 arms that can pass) | F-CRASH ratio/slope-member Holm (15; fix round 1) | F-CRASH-wide Holm (23; fix round 1) |
|---|---|---|---|---|---|---|
| B2.2-BTC-skew1m | 0.5396 | 0.5396 (2 skew arms) | 1.0000 (4 BTC regressions) | 1.0000 | 1.0000 | 1.0000 |
| B2.2-BTC-skew3m | 0.2232 | 0.4463 (2 skew arms) | 0.8926 (4 BTC regressions) | 1.0000 | 1.0000 | 1.0000 |
| B2.2-BTC-ret1m | 0.6567 | (report-only) | 1.0000 (4 BTC regressions) | (cannot pass) | 1.0000 | 1.0000 |
| B2.2-BTC-ret3m | 0.3295 | (report-only) | 0.9886 (4 BTC regressions) | (cannot pass) | 1.0000 | 1.0000 |
| B2.4-A | 0.7694 | 1.0000 (2 B2.4 arms; registered, D-B2-17) | | 1.0000 | 1.0000 | 1.0000 |
| B2.4-A (from-origin, co-primary) | 0.6795 | | | | 1.0000 | 1.0000 |
| B2.4-B | 0.7021 | 1.0000 (2 B2.4 arms; registered, D-B2-17) | | 1.0000 | 1.0000 | 1.0000 |
| B2.4-B (from-origin, co-primary) | 0.1832 | | | | 1.0000 | 1.0000 |
| B2.1-F7 | 0.8640 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |
| B2.1-F30 | 0.9926 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |
| B2.3 | 0.5747 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |

Fix round 1 (D-B2-17): the two family-wide readings use each arm's own p (B1: B1.json H.raw_p; B1.3 has no p (tolerance rule): 1; B2.1, B2.3: the largest one-sided p over S1, S2; B2.2: the arm p (max of HAC and bootstrap); B2.4: the largest over windows and comparisons; the tail arm of B8.4 has not run: 1 (conservative)). Ratio/slope members: B1.4-drop3sd-E7, B1.4-drop3sd-E30, B1.4-oiflush-E7, B1.4-oiflush-E30, B2.2-BTC-skew1m, B2.2-BTC-skew3m, B2.2-BTC-ret1m, B2.2-BTC-ret3m, B2.2-ETH-skew1m, B2.2-ETH-skew3m, B2.4-A, B2.4-B, B8.4-tail (not yet run), B2.4-A-fromorigin, B2.4-B-fromorigin. Every member of the 23: B1.1-F3F4 0.1900, B1.1-F4b 0.0004, B1.2-bottom 0.2667, B1.2-top 0.2595, B1.3 1.0000, B1.4-drop3sd-E7 0.3763, B1.4-drop3sd-E30 0.7223, B1.4-oiflush-E7 1.0000, B1.4-oiflush-E30 0.0016, B2.1-F7 0.8640, B2.1-F30 0.9926, B2.2-BTC-skew1m 0.5396, B2.2-BTC-skew3m 0.2232, B2.2-BTC-ret1m 0.6567, B2.2-BTC-ret3m 0.3295, B2.2-ETH-skew1m 0.3003, B2.2-ETH-skew3m 0.5971, B2.3 0.5747, B2.4-A 0.7694, B2.4-B 0.7021, B8.4-tail (not yet run) 1.0000, B2.4-A-fromorigin 0.6795, B2.4-B-fromorigin 0.1832. Members with an F-CRASH-wide Holm p below 0.05: B1.1-F4b 0.0092, B1.4-oiflush-E30 0.0352 (B1 arms whose B1 verdict, failed, rests on other conditions); no B1 or B2 verdict changes.

#### Consequences (PREREG B2.1-B2.4, 2.12) (B2, verbatim)

- **B2.1: failed.** F1 and F2 stay out of M*; the crash monitor logs them at weight 0.
- **B2.2: does not replicate.** F1's prior drops to [?]; B2.1's result is read with that label. The return regressions are report-only and the ETH arms kill-only sign checks.
- **B2.3: failed.** Valuation stays a display item ('no tail evidence').
- **B2.4-A: failed (under both event definitions, fix round 1).** Recorded; nothing changes.
- **B2.4-B: failed (under both event definitions, fix round 1).** Recorded; nothing changes.
- M* composition choices decided by B2 (for B3, which registers the 9 choices, D-L8): F1+F2 out, MVRV flag out, attention flag (A) out, joint flag (B) out. The daily BTC panel of B2's flags and model probabilities is in out/B2/b2_btc_flags_daily.csv.
- No live parameter changes (2.12); every B2 arm is descriptive-shadow, report-only or a kill-only check in the power table, so no pass of this batch could make an owner proposal.

#### Deviations of B2 (index: id and first words; full text under "Deviations" in `out/B2/RESULTS_B2.md`)

- D-B2-1 Download cache. Public downloads (Binance spot and quarterly futures klines, ETHUSDT funding and daily metrics) are cached under the session scratchpad (r2data/) through ...
- D-B2-2 B2.1 pooled sample (interpretation). The entry's statement and data line pool BTC and ETH; the power table modelled BTC alone. The pass conditions are applied to the ...
- D-B2-3 F1 construction (interpretation). 'Annualized front-quarter basis, or the 30-day mean of funding as the pre-declared second proxy when the basis is missing': the ...
- D-B2-4 F2 construction (interpretation). '30-day change of open interest in BTC terms minus the 30-day price change' = log(OI_t / OI_t-30) - log(P_t / P_t-30), OI = Binance ...
- D-B2-5 Family test (interpretation). B2 shared names StepM across the BTC members of F-CRASH in B1 and B2 with a Holm cross-check; D6.2 made Holm primary in every family ...
- D-B2-6 B2.2 construction (interpretation). 1 month = 30 days and 3 months = 90 days (calendar days of the BTC daily close); realized skewness = the sample skewness g1 = m3 / ...
- D-B2-7 B2.3 construction (interpretation). The realized-price distance is log(price / realized price) = log(CapMVRVCur); MVRV-Z = (CapMrktCurUSD - realized cap) / the SD of ...
- D-B2-8 Drawdown events of B2.3 and B2.4 (interpretation). B2.3 writes 'peak-to-trough drawdown'; B2.4 writes 'drawdown'. Both use the peak-to-trough drawdown of the daily-close ...
- D-B2-9 B2.4 construction (interpretation). Abnormal trade count = the residual of log(Binance daily trades) on log RV5 and log Binance volume of the previous day, with OLS ...
- D-B2-10 S3 kill readings. B2.1: the combined model where any flag is active in S3, and each flag alone where it is active (F1's own check is 'S3 kill not applicable' if F1 is ...
- D-B2-11 DSR. Not computed: 2.8's DSR bar applies to passes that create a shadow family or a weight-0 money source; B2's passes feed M* (B3 tests the money arms) and the weight-0 ...
- D-B2-12 Development (2.13). The pipeline was developed on synthetic outcome prices (the BTC engine close and the ETHUSDT close replaced by a stationary bootstrap of their ...
- D-B2-13 Borderline sets. The registry's borderline set (L.1 fail branch, D-L19) covers E7, E30, F7 and F30; it is printed beside B2.1 (F7, F30, BTC blocks). B2.3's and B2.4's ...
- D-B2-14 B2.3 S0 span. Check (b) 'S0 with Coin Metrics from 2011' is scored where the walk-forward model has a forecast: MVRV-Z needs 730 Coin Metrics rows of market cap (from ...
- D-B2-15 lib.split_assets (D-B1-16) does not affect B2. B2 reads Binance klines through lib.binance_klines, whose asset split has the unit bug B1 found; B2 drops the asset id ...
- D-B2-16 B2.4 reference column used the wrong base rate (bug, found in fix round 1). The registered 'ref: from-origin R_base' divided the from-origin events on joint-flag days by ...
- D-B2-17 B2.4 Holm family (interpretation, logged in fix round 1). The registered B2.4 family p is Holm over its own two arms. That choice was in the code before the run ...
- D-B2-18 B2.1 Brier reliability by era (omission in the registered run, fixed in fix round 1). The entry's metric line names 'Brier reliability by era'; the registered run ...
- D-B2-19 B2.4 co-primary event definitions (fix round 1, at the verifier's request). D-B2-8 made the peak-to-trough drawdown the only primary event. Because the entry writes only ...
- D-B2-20 Docstring seeds (fix round 1). b2_crash.py's docstring gave the ETH Layer 0 seeds as 20261237 / 20261260; the code uses SEEDS['B2.1'] + 7 / + 30 = 20261244 / 20261267. ...

### 2.4 Batch B3: crash gating of short-vol sleeves, sleeve risk controls, core partial cut (crash_tail_model-H6, -H7, tricks_lore-H4, sizing_risk_drawdown-H6)

Source: `out/B3/RESULTS_B3.md` (SHA-256 10d3fbffcac44696..., 108056 bytes; cites the PREREG hash: full). Verification-log outcome: 6 minor; B3.3 minimum-order bug fixed and its 4 arms rerun as counted variants; no verdict changed (every B3 arm fails).

#### Verdict (B3, verbatim)

| arm | hypothesis | label (power table) | power at delta* | own rule met | family (F-SLEEVE / F-RISK) | status | key numbers (85 USD, primary configuration) |
|---|---|---|---|---|---|---|---|
| B3.1-G1-M0 | crash_tail_model-H6 | descriptive-shadow | 0.305 | no | not met | **failed** | dCVaR S1 0.730 pts (t 3.25, p 0.0008), S2 0.231 pts (t 1.79, p 0.0506); CAGR S1 84.1 vs V7ns 86.4 vs v7z 84.0; S2 40.4 vs 43.7 vs 38.6; MaxDD S2 -25.7 vs -25.7 vs -29.2 |
| B3.1-G2-M0 | crash_tail_model-H6 | descriptive-shadow | 0.305 | no | not met | **failed** | dCVaR S1 0.198 pts (t 1.82, p 0.0476), S2 0.048 pts (t 1.08, p 0.1786); CAGR S1 80.9 vs V7ns 86.4 vs v7z 84.0; S2 44.4 vs 43.7 vs 38.6; MaxDD S2 -25.7 vs -25.7 vs -29.2 |
| B3.1-G1-Mstar | crash_tail_model-H6 | descriptive-shadow | 0.305 | no | not met | **failed** | dCVaR S1 0.705 pts (t 3.27, p 0.0008), S2 0.231 pts (t 1.79, p 0.0506); CAGR S1 82.6 vs V7ns 86.4 vs v7z 84.0; S2 40.4 vs 43.7 vs 38.6; MaxDD S2 -25.7 vs -25.7 vs -29.2 |
| B3.1-G2-Mstar | crash_tail_model-H6 | descriptive-shadow | 0.305 | no | not met | **failed** | dCVaR S1 0.185 pts (t 1.85, p 0.0462), S2 0.048 pts (t 1.08, p 0.1778); CAGR S1 80.8 vs V7ns 86.4 vs v7z 84.0; S2 44.4 vs 43.7 vs 38.6; MaxDD S2 -25.7 vs -25.7 vs -29.2 |
| B3.1-rangebid-report | venue_decision_integrated-H5 (merged) | report-only (no pass rule) | n/a | - | - | **ran** | V7ns (on) - v7z (off) dCVaR S1 -1.217 pts (t -4.69), S2 -0.495 pts (t -3.15) |
| B3.2-M0 | crash_tail_model-H7 | descriptive-shadow | 0.095 | no | not met | **failed** | precision S1' 0.389 (18 Red origins), S2 1.000 (1); dCVaR S1' -0.004 pts (t -0.84), S2 0.000 pts (t 2.01: rounding noise, the arm's S2 returns equal V7ns's within 4.4e-16 on every day; fix round 1) |
| B3.2-Mstar | crash_tail_model-H7 | descriptive-shadow | 0.045 | - | - | **not run** | not run: no crash input passed in B1-B2 |
| B3.3-crashbuy-A | tricks_lore-H4 | descriptive-shadow | 0.000 | no | not met | **failed** | (fix round 1) f0: excess S1 24.78 vs 27.64 %/yr, S2 1.91 vs 2.97; account dCVaR t S1 1.01, S2 -0.51; f25: excess S1 -3.44 vs -2.65 %/yr, S2 -0.39 vs -1.86; account dCVaR t S1 1.00, S2 0.48 |
| B3.3-crashbuy-B | tricks_lore-H4 | descriptive-shadow | 0.000 | no | not met | **failed** | (fix round 1) f0: excess S1 21.53 vs 27.64 %/yr, S2 2.79 vs 2.97; account dCVaR t S1 0.54, S2 0.23; f25: excess S1 4.88 vs -2.65 %/yr, S2 1.63 vs -1.86; account dCVaR t S1 1.83, S2 1.19 |
| B3.3-ladder-A | tricks_lore-H4 | descriptive-shadow | 0.000 | no | not met | **failed** | (fix round 1) f0: excess S1 -0.60 vs 0.79 %/yr, S2 -0.18 vs 0.52; account dCVaR t S1 0.03, S2 -1.31; f25: excess S1 -3.58 vs -2.34 %/yr, S2 -0.74 vs -0.08; account dCVaR t S1 -0.41, S2 -0.14 |
| B3.3-ladder-B | tricks_lore-H4 | descriptive-shadow | 0.000 | no | not met | **failed** | (fix round 1) f0: excess S1 -0.06 vs 0.79 %/yr, S2 -0.75 vs 0.52; account dCVaR t S1 -1.07, S2 -1.67; f25: excess S1 -3.18 vs -2.34 %/yr, S2 -1.23 vs -0.08; account dCVaR t S1 0.91, S2 -0.60 |
| B3.4-delayed_stop | sizing_risk_drawdown-H6 | descriptive-shadow | 0.000 | no | not met | **failed** | crashbuy f0: CVaR cut S1 -4.4% (t -0.88), S2 0.7% (t 1.00); crashbuy f25: CVaR cut S1 -5.3% (t -1.28), S2 -0.9% (t -1.00); ladder f0: CVaR cut S1 0.1% (t 0.03), S2 30.1% (t 4.02); ladder f25: CVaR cut S1 -103.6% (t -6.56), S2 -0.5% (t -0.06) |
| B3.4-cooldown | sizing_risk_drawdown-H6 | descriptive-shadow | 0.000 | no | not met | **failed** | crashbuy f0: CVaR cut S1 5.6% (t 0.94), S2 0.0% (t n/a); crashbuy f25: CVaR cut S1 7.5% (t 1.34), S2 0.0% (t n/a); ladder f0: not run; ladder f25: not run |
| B3.4-dd_stop | sizing_risk_drawdown-H6 | descriptive-shadow | 0.000 | no | not met | **failed** | crashbuy f0: CVaR cut S1 98.8% (t 5.12), S2 57.3% (t 2.05); crashbuy f25: CVaR cut S1 98.7% (t 5.58), S2 86.5% (t 2.96); ladder f0: CVaR cut S1 97.5% (t 9.56), S2 96.6% (t 7.40); ladder f25: CVaR cut S1 97.6% (t 9.83), S2 97.0% (t 7.46) |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply.

- B3.2-M0: turnover: arm 465 vs V7ns 449 ledger rows (cex0, 2018-01-01..2026-12-08); the pass must also hold at cex25 (2.6).
- B3.4-cooldown: not run in ladder|f0, ladder|f25 (runs test p >= 0.10): the arm cannot pass.
- **Fix round 1 (B3.3):** a day on which the V7ns path holds no idle cash now means no sleeve entry (the registered code skipped the minimum-order check on such days). The four B3.3 arms still fail: every arm fails the account Delta-CVaR condition t >= 3.8 at both fees in both windows (largest t 1.83 at 85 USD, 1.86 at 1,000 USD), and most also fail the excess and drawdown conditions. The verdicts of all other arms are unchanged, and every F-SLEEVE family status is still 'not met'.
- **Rounding noise (fix round 1, finding 5).** Where an arm's daily returns equal its benchmark's on every day of a window to within about 1e-15 (B3.2 in S2 and S3 at both fees; B3.1 G2-M0 and G2-M* in S3, every configuration), the printed Delta-CVaR is 0 up to rounding (|est| < 1e-12; here at most 3.5e-17) and its t and p are floating-point noise, not evidence. Such cells are marked 'noise' in the tables. This touches B3.2's S2 cvar_better and cvar_p and F-RISK's S2 SPA p 0.015 (see B3.2 and Family tests); no verdict depends on it.
- Every B3 arm was labelled descriptive-shadow (or report-only) by the power table of L.11 before any B batch ran, so even a pass could create only a forward shadow family, never a guard default or an owner proposal; none of B3's arms is on the cross-family proposal list of 2.8 (i) (out/L/proposal_list.csv), so no cross-family Holm applies.
- Failed conditions per arm and window are listed in each section below; every arm fails on its own conditions before the family tests are reached, except where stated.

#### Verification log (B3, verbatim)

Adversarial verification of the registered run: 6 findings, all minor. Each item and what was done (fix round 1, b3_fix1.py; report b3_report.py):

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | minor | B3.3: the minimum-order check treated zero idle cash as 'no check' (capu == 0 skipped it), so the sleeve still traded on days the V7ns path held no cash; account numbers unaffected (weight 0), but sleeve-level excess, MaxDD and exposure included trades the account could not pay for; D-B3-3 implied entries were checked against idle USD | **fixed** (a bug that changes results: all 4 B3.3 arms rerun as 4 counted variant trials, 2.14; F-SLEEVE family tests and verdicts recomputed; one vault_open) | A day without idle cash (or without a previous close) now means no entry: such days are passed to the unchanged registered simulators as 1e-300 USD, so their own check refuses the entry; every minute was asserted to map to a V7ns day. Days without idle cash: 1250 of 2922 in S1 and 569 of 1438 in S2 (85 USD cex0). Ungated entries at 85 USD, 0% + 2 bp: crash-buy 1043 -> 462, ladder 1055 -> 429. All four arms still fail (largest account dCVaR t 1.83 at 85 USD, bar 3.8); every F-SLEEVE status is still 'not met'. The note that the 2.6 minimum never binds holds for the crash-buy only: the ladder's lot (1/5 of idle cash) is refused below 5 x the minimum (B3.3 section). B3.1, B3.2, B3.4, F-RISK and the unfixed B3.3 were recomputed with 0 differences. |
| 2 | minor | B3.4: a stopped ladder lot is free and re-buys the next minute if the price is still below its level, so the stopped ladder trades over and over (2,979 closed lots against 979 at Bitstamp S1 f0, only 366 stops); this drives the 0.25% S1 cell (CVaR cut -103.6%) | **accepted, no rerun** (as the verifier advised; disclosed in D-B3-4) | Stated in the B3.4 section and D-B3-4, with the verifier's counts. Not verdict-relevant: the pass needs both sleeves and the crash-buy delayed-stop cells fail on their own (CVaR cut -4.4% S1, +0.7% S2 at 0% + 2 bp, bar 20%). Recorded for the next PREREG: state the re-entry rule after a stop. |
| 3 | minor | B3.4 ran on 1-minute Bitstamp bars, not the 5-minute bars the entry names; each window ran separately from flat; B3.4's family loss d_t is sleeve-level, while 2.8 says account-level | **accepted, no change** (as the verifier advised; all three disclosed) | D-B3-4 and D-B3-5 now call all three deviations from the letter and give the reasons (the frozen L.6 rules and L.11's power worlds are minute-based; the drawdown stop's no-restart acts within a window; B3.4 names no account). The verdicts hold either way: dd_stop fails P&L non-inferiority in every cell, the cooldown's CVaR cut is 5.6% / 7.5% against 20%. |
| 4 | minor | The cooldown gate's runs test is one-sided; the PREREG does not say one- or two-sided | **accepted; two-sided p printed** | The runs-test table now shows the two-sided p beside the one-sided p (both from the registered run): Bitstamp crash-buy 0.0293 / 0.0586 (f0) and 0.0058 / 0.0116 (f25), Binance 0.868 / 0.264 and 0.614 / 0.773, ladders 1 / 1. The run / not-run decision is the same in every cell (D-B3-10). |
| 5 | minor | Near-zero, seed-sensitive significance: B3.2 S2 'dCVaR 0.000 pts (t 2.01, p 0.034)' and F-RISK S2 SPA p 0.015 although the cut never acted in S2; B3.1-G1-M0's S2 cvar_p failure (p 0.0506) sits on the 0.05 line and depends on the seed | **fixed (notes and quantification)**; one correction to the diagnosis | B3.2: the cut never acted in S2 (0 days in force while V7ns was long), and the arm's S2 daily returns equal V7ns's on every day within 4.4e-16 (0 days differ by more than 1e-12), although its account was larger (523.67 vs 508.80 USD). So the S2 t, p, SPA p and StepM t are floating-point rounding noise, not path drift; read as exactly 0, cvar_better and cvar_p also fail in S2. The same noise sits in B3.2 S3 and in B3.1 G2's S3 cells; all are marked 'noise' (D-B3-12). G1: 20 other bootstrap seeds give S2 p 0.0388 to 0.0538 (15 of 20 below 0.05), t at most 1.85; the cvar_p failure is not decisive, the verdict rests on cvar_t and cagr_ni (S2) and cvar_t, cagr_ni, risk_vs_v7z (S1). No verdict changes. |
| 6 | minor | PREREG 2.5 says every F-RISK arm is 'also run on and reported against v7z'; B3.2 reports the arm against v7z but does not apply the cut on the v7z engine | **accepted, not rerun** (as the verifier advised) | Stated in the B3.2 section and D-B3-11: the reading used is 'reported against v7z'. A v7z-engine run cannot change the verdict, since B3.2-M0 fails precision in S1' (0.389 on 18 Red origins, bar 0.48), a model property. For B4: state which reading is used (the literal one also runs each F-RISK overlay on the v7z engine). |

Found during the fix round (disclosed, no verdict effect): the first attempt of the fix run stopped at the fix script's own model-hash check before any arm was computed (b3_sleeves.freeze_models(write=False) returns no hash, so the check compared None with the registered hashes; the models were not different). The check was corrected and the run repeated under new trial keys; the 4 registrations of the aborted attempt stay in the register and in every DSR N (marked 'archived' by b3_fix1_aborted.py), which raised F-SLEEVE's DSR N from 27 to 30 (D-B3-9).

Final arm verdicts after fix round 1: B3.1-G1-M0 failed; B3.1-G1-Mstar failed; B3.1-G2-M0 failed; B3.1-G2-Mstar failed; B3.1-rangebid-report ran; B3.2-M0 failed; B3.2-Mstar not run; B3.3-crashbuy-A failed; B3.3-crashbuy-B failed; B3.3-ladder-A failed; B3.3-ladder-B failed; B3.4-delayed_stop failed; B3.4-cooldown failed; B3.4-dd_stop failed. Nothing changed from the registered run (same).

#### Family tests (B3, verbatim)

**F-SLEEVE** (fix round 1: B3.3 cells fixed; the registered tests are summarized below the StepM list) (Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply).

- S1: 22 member cells of B3 on 2922 days (2014-01-01..2021-12-31); SPA consistent p 0.0092 (lower 0.0090, upper 0.0094); gate p < 0.10: yes (B3 members only; B4.2 and B8.2's guard have not run).
- S2: 22 member cells of B3 on 1438 days (2022-01-01..2025-12-08); SPA consistent p 0.0112 (lower 0.0112, upper 0.0112); gate p < 0.10: yes (B3 members only; B4.2 and B8.2's guard have not run).

| arm | p (IUT over its cells) S1 / S2 | Holm within B3 S1 / S2 | Bonferroni over the planned family S1 / S2 | family status | DSR (S2, per required cell) | DSR >= 0.95 |
|---|---|---|---|---|---|---|
| B3.1-G1-M0 | 0.0078 / 0.0378 | 0.0776 / 0.4159 | 0.1242 / 0.6050 | not met | 85|cex0 0.000 | no |
| B3.1-G1-Mstar | 0.0078 / 0.0378 | 0.0776 / 0.4159 | 0.1249 / 0.6050 | not met | 85|cex0 0.000 | no |
| B3.1-G2-M0 | 0.0731 / 0.1652 | 0.5779 / 1.0000 | 1.0000 / 1.0000 | not met | 85|cex0 0.000 | no |
| B3.1-G2-Mstar | 0.0722 / 0.1652 | 0.5779 / 1.0000 | 1.0000 / 1.0000 | not met | 85|cex0 0.000 | no |
| B3.3-crashbuy-A | 0.1362 / 0.5862 | 0.8174 / 1.0000 | 1.0000 / 1.0000 | not met | 85|f0 0.000; 85|f25 0.000 | no |
| B3.3-crashbuy-B | 0.4368 / 0.6183 | 1.0000 / 1.0000 | 1.0000 / 1.0000 | not met | 85|f0 0.000; 85|f25 0.000 | no |
| B3.3-ladder-A | 0.7146 / 0.9226 | 1.0000 / 1.0000 | 1.0000 / 1.0000 | not met | 85|f0 0.000; 85|f25 0.000 | no |
| B3.3-ladder-B | 0.9650 / 0.9557 | 1.0000 / 1.0000 | 1.0000 / 1.0000 | not met | 85|f0 0.000; 85|f25 0.000 | no |
| B3.4-delayed_stop | 0.9808 / 0.8351 | 1.0000 / 1.0000 | 1.0000 / 1.0000 | not met | crashbuy|f0 0.000; crashbuy|f25 0.000; ladder|f0 0.133; ladder|f25 0.000 | no |
| B3.4-cooldown | 0.1798 / 1.0000 | 0.8989 / 1.0000 | 1.0000 / 1.0000 | not met | crashbuy|f0 0.000; crashbuy|f25 0.000 | no |
| B3.4-dd_stop | 0.0016 / 0.0561 | 0.0178 / 0.5046 | 0.0258 / 0.8970 | not met | crashbuy|f0 0.000; crashbuy|f25 0.000; ladder|f0 0.976; ladder|f25 0.966 | no |

PBO (CSCV, 16 blocks, S2): 0.000 over 22 cells, 1438 days (12870 splits). DSR N = 30 (planned 27; register + BACKFILL 30).

StepM (cross-check) per window, studentized t and step-down adjusted p:

- S1: B3.1-G1-M0|85|cex0 t 3.07 p 0.0454; B3.1-G1-Mstar|85|cex0 t 3.08 p 0.0440; B3.1-G2-M0|85|cex0 t 1.72 p 0.3654; B3.1-G2-Mstar|85|cex0 t 1.68 p 0.3814; B3.3-crashbuy-A|85|f0 t 1.29 p 0.5292; B3.3-crashbuy-A|85|f25 t 1.43 p 0.4542; B3.3-crashbuy-B|85|f0 t 0.20 p 0.9158; B3.3-crashbuy-B|85|f25 t 1.60 p 0.3814; B3.3-ladder-A|85|f0 t -0.21 p 0.9516; B3.3-ladder-A|85|f25 t -0.75 p 0.9864; B3.3-ladder-B|85|f0 t -2.90 p 0.9996; B3.3-ladder-B|85|f25 t 0.83 p 0.8032; B3.4-delayed_stop|crashbuy|f0 t -1.16 p 0.9930; B3.4-delayed_stop|crashbuy|f25 t -1.52 p 0.9966; B3.4-delayed_stop|ladder|f0 t -0.89 p 0.9882; B3.4-delayed_stop|ladder|f25 t -2.18 p 0.9996; B3.4-cooldown|crashbuy|f0 t 0.99 p 0.7224; B3.4-cooldown|crashbuy|f25 t 1.32 p 0.5198; B3.4-dd_stop|crashbuy|f0 t 3.03 p 0.0478; B3.4-dd_stop|crashbuy|f25 t 3.22 p 0.0344; B3.4-dd_stop|ladder|f0 t 3.82 p 0.0114; B3.4-dd_stop|ladder|f25 t 3.97 p 0.0094
- S2: B3.1-G1-M0|85|cex0 t 1.81 p 0.2866; B3.1-G1-Mstar|85|cex0 t 1.81 p 0.2866; B3.1-G2-M0|85|cex0 t 0.99 p 0.6954; B3.1-G2-Mstar|85|cex0 t 0.99 p 0.6954; B3.3-crashbuy-A|85|f0 t -0.23 p 0.9562; B3.3-crashbuy-A|85|f25 t 0.91 p 0.6954; B3.3-crashbuy-B|85|f0 t -0.16 p 0.9562; B3.3-crashbuy-B|85|f25 t 1.53 p 0.3470; B3.3-ladder-A|85|f0 t -1.59 p 0.9816; B3.3-ladder-A|85|f25 t -1.12 p 0.9816; B3.3-ladder-B|85|f0 t -1.85 p 0.9816; B3.3-ladder-B|85|f25 t -1.54 p 0.9816; B3.4-delayed_stop|crashbuy|f0 t 1.01 p 0.6954; B3.4-delayed_stop|crashbuy|f25 t -1.01 p 0.9816; B3.4-delayed_stop|ladder|f0 t 2.72 p 0.0682; B3.4-delayed_stop|ladder|f25 t -0.61 p 0.9562; B3.4-cooldown|crashbuy|f0 t n/a p 0.9816; B3.4-cooldown|crashbuy|f25 t n/a p 0.9816; B3.4-dd_stop|crashbuy|f0 t 1.61 p 0.3410; B3.4-dd_stop|crashbuy|f25 t 2.16 p 0.1400; B3.4-dd_stop|ladder|f0 t 3.93 p 0.0112; B3.4-dd_stop|ladder|f25 t 3.93 p 0.0112

Registered run (superseded for the B3.3 cells): SPA p S1 0.0072, S2 0.0116; B3.3 arm p (IUT) S1 / S2: B3.3-crashbuy-A 0.1362 / 0.5862; B3.3-crashbuy-B 0.4368 / 0.6183; B3.3-ladder-A 0.9995 / 0.8318; B3.3-ladder-B 0.9957 / 0.9872; PBO 0.000; DSR N 27 (register + BACKFILL 22 then). Every family status was 'not met' then and is 'not met' now. The fix-round DSR N is 30: the register now also holds the 4 fix-round variants and the 4 registrations of the aborted first attempt (D-B3-9), so the DSR values above are slightly lower than the registered ones (e.g. B3.4-dd_stop ladder|f0 0.983 -> 0.976).

**F-RISK** (unchanged; recomputed in fix round 1 with 0 differences) (Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply).

- S1: 1 member cells of B3 on 1461 days (2018-01-01..2021-12-31); SPA consistent p 0.5372 (lower 0.1986, upper 0.5372); gate p < 0.10: no (B3 members only; B4.2 and B8.2's guard have not run).
- S2: 1 member cells of B3 on 1438 days (2022-01-01..2025-12-08); SPA consistent p 0.0150 (lower 0.0150, upper 0.0150); gate p < 0.10: yes (B3 members only; B4.2 and B8.2's guard have not run). **Rounding noise (finding 5):** the only member's S2 d_t is 0 up to floating-point rounding (the arm's S2 returns equal V7ns's within 4.4e-16 on every day), so this SPA p, the S2 IUT and Holm p below and the S2 StepM t are not evidence; read with d_t = 0 the S2 gate carries no evidence (p = 1). B3.2-M0's family status, 'not met', rests on S1 (p 0.7505).

| arm | p (IUT over its cells) S1 / S2 | Holm within B3 S1 / S2 | Bonferroni over the planned family S1 / S2 | family status | DSR (S2, per required cell) | DSR >= 0.95 |
|---|---|---|---|---|---|---|
| B3.2-M0 | 0.7505 / 0.0287 | 0.7505 / 0.0287 | 1.0000 / 0.1723 | not met | 85|cex0 0.308 | no |

PBO (CSCV, 16 blocks, S2): fewer than 4 compared cells in B3 (1): PBO pending the later members (2.8). DSR N = 77 (planned 77; register + BACKFILL 69).

StepM (cross-check) per window, studentized t and step-down adjusted p:

- S1: B3.2-M0|85|cex0 t -0.86 p 0.8180
- S2: B3.2-M0|85|cex0 t 2.24 p 0.0150

#### Consequences (2.12) (B3, verbatim)

- **B3.1 (all four gate arms failed):** v7z remains the reference; the Amber/Red gate on range-bid buys is recorded [N]. No shadow family v7g is created, so D5b has no B3 family to plan.
- **B3.2-M0 failed; B3.2-Mstar not run:** the core partial cut on Red is recorded [N]; no variant is retried in V0.11.
- **B3.3 (all four arms failed, in the registered run and in fix round 1):** recorded; no gate is added to the sleeves' shadow configuration.
- **B3.4 (all three arms failed):** recorded; no control is added to the sleeves' shadow configuration or to the V0.11 money-rule candidate list.
- No result of B3 creates a shadow family, a weight-0 source, a guard default or an owner proposal.

#### Deviations of B3 (index: id and first words; full text under "Deviations" in `out/B3/RESULTS_B3.md`)

- D-B3-1 B3.1 configuration and path. The pass is decided on 85 USD cex0 (2.6: 85 USD primary, 0% measured fee); 85 USD cex25 and 1,000 USD at both fees are reported. One engine ...
- D-B3-2 B3.2 reading. 'Walk-forward from 2018' is read as arm and benchmarks starting at 2018-01-01 with 85 USD; precision (i) is the share of Red origins whose next day (the ...
- D-B3-3 B3.3 account construction. No entry fixes how a sleeve sits in the account. The sleeve trades the V7ns path's idle cash: account return = V7ns return + (cash / value at ...
- D-B3-4 B3.4 minutes, windows, stop definitions (deviation from the letter). The entry names 'Bitstamp 5-minute bars' and 'sleeve rules frozen (L.6)'; the L.6 rules are minute ...
- D-B3-5 Partial families. F-SLEEVE has 16 planned arms; B4.2 and B8.2's guard run later. As in D-B7-7, an arm's family condition is 'met' only if Bonferroni over the 16 planned ...
- D-B3-6 Models. M0 and M* are built with B1's own functions and asserted equal to B1's published panel; the base rate counts every registry origin from 2011-08-18 whose 7- or ...
- D-B3-7 Development. The simulators and statistics were developed on synthetic minutes and synthetic engine paths with throw-away registers (2.13). On real data only ...
- D-B3-8 Post-run checks (no change, no rerun). After the registered run two surprising cells were inspected for a simulator bug before this report was written: the 0.25% ladder ...
- D-B3-9 Fix round 1: B3.3 zero idle cash (a bug that changes results; 2.14). In the registered simulators the minimum-order test was 'capu > 0 and capu < minimum', so a day with ...
- D-B3-10 Runs test sidedness. The PREREG does not say whether the cooldown's runs test is one- or two-sided; the one-sided test (fewer runs than independence implies: clustered ...
- D-B3-11 B3.2 against v7z. 2.5 says every F-RISK arm is 'also run on and reported against v7z'. B3.2 uses the reading 'reported against v7z': the V7ns-based arm is compared with ...
- D-B3-12 Rounding noise. A Delta-CVaR with /est/ < 1e-12 (fraction units) is treated as exactly 0 and its t and p as floating-point noise (they come from a studentized difference ...

### 2.5 Batch B4: core risk overlays, sleeve-limit firing audit, core claim (sizing_risk_drawdown-H1, tricks_lore-H7, trend_momentum-H1, books_crypto-H11V, methodology-H6)

Source: `out/B4/RESULTS_B4.md` (SHA-256 7031ef08927b7e93..., 102582 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (self-found, B4.2 sleeve metric) and fix round 2 (8 minor: F-SLEEVE gate on the union, B4.4 input audit, B4.5 block check); no verdict changed.

#### Verdict (B4, verbatim)

| arm | hypothesis | label (power table) | power at delta* | own rule met | family | status | key numbers (85 USD, primary configuration) |
|---|---|---|---|---|---|---|---|
| B4.1-A | sizing_risk_drawdown-H1 | descriptive-shadow (a priori, 2.12) | 0.380 | no | met | **failed** | S2: dCVaR 0.583 pts (t 8.75), CAGR 38.4 vs 43.7, MaxDD -24.4 vs -25.7 |
| B4.1-B | sizing_risk_drawdown-H1 | descriptive-shadow | 0.155 | no | not met | **failed** | 2018-21: dCVaR 0.132 pts (t 4.04), CAGR 57.6 vs 61.0, MaxDD -64.2 vs -65.5; S2: dCVaR 0.000 pts (t 0.00), CAGR 43.7 vs 43.7, MaxDD -25.7 vs -25.7 |
| B4.1-C | sizing_risk_drawdown-H1 | descriptive-shadow | 0.155 | no | not met | **failed** | 2018-21: dCVaR 0.002 pts (t 1.03), CAGR 61.2 vs 61.0, MaxDD -65.5 vs -65.5; S2: dCVaR 0.000 pts (t 0.00), CAGR 43.7 vs 43.7, MaxDD -25.7 vs -25.7 |
| B4.2-b | tricks_lore-H7 | decision rule (no test) | n/a | - | - | **coded limits do not meet the keep criterion** | S1: 20.48 firings/yr, 474 paused days, account dCVaR (b vs none) 0.069 pts (t 1.65), account CAGR 102.3 vs 100.6; S2: 30.21 firings/yr, 772 paused days, account dCVaR (b vs none) -0.023 pts (t -0.79), account CAGR 42.0 vs 42.3; sleeve-level CAGR cost / MaxDD cut (definition-dependent, not for the owner's card): S1 -4.97 pts / -21.2%, S2 -8.14 pts / -216.5% |
| B4.2-e | tricks_lore-H7 | descriptive-shadow | 0.220 | no | not met | **failed** | S1: 6.16 firings/yr, sleeve-level cost -1.27 pts (definition-dependent); S2: 2.28 firings/yr, sleeve-level cost -5.94 pts (definition-dependent); S1: account dCVaR 0.109 pts (t 2.60), CAGR 101.1 vs 100.6; S2: account dCVaR -0.041 pts (t -2.06), CAGR 42.3 vs 42.3 |
| B4.2-off | tricks_lore-H7 | descriptive-shadow | 0.230 | no | not met | **failed** | S1: account dCVaR -0.652 pts (t -6.15), CAGR 122.9 vs 102.3; S2: account dCVaR -0.079 pts (t -3.53), CAGR 43.7 vs 42.0 |
| B4.2-crashbuy-shadow | tricks_lore-H7 (descriptive) | descriptive | n/a | - | - | **ran** | S1: 3.50 firings/yr; S2: 0.25 firings/yr |
| B4.3 | trend_momentum-H1 | descriptive-shadow | 0.035 | no | met | **failed** | S1: dMaxDD 3.1 pts, dCVaR 0.247 pts (t 2.81), CAGR 84.5 vs 86.4; S2: dMaxDD -1.5 pts, dCVaR 0.201 pts (t 3.02), CAGR 36.7 vs 43.7; blend-family PBO 0.643 |
| B4.3-comp-R3 | trend_momentum-H1 (descriptive component run) | descriptive | n/a | - | - | **ran** | alone vs V7ns S2: CAGR 23.1 vs 43.7, MaxDD -30.3 vs -25.7 |
| B4.3-comp-R5 | trend_momentum-H1 (descriptive component run) | descriptive | n/a | - | - | **ran** | alone vs V7ns S2: CAGR 16.3 vs 43.7, MaxDD -27.5 vs -25.7 |
| B4.3-comp-ZCombo | trend_momentum-H1 (descriptive component run) | descriptive | n/a | - | - | **ran** | alone vs V7ns S2: CAGR 16.2 vs 43.7, MaxDD -23.9 vs -25.7 |
| B4.3-comp-EWMAC | trend_momentum-H1 (descriptive component run) | descriptive | n/a | - | - | **ran** | alone vs V7ns S2: CAGR 22.0 vs 43.7, MaxDD -47.2 vs -25.7 |
| B4.4-PL | books_crypto-H11V | descriptive-shadow | 0.000 | no | 1.0 | **failed** | S1: recovery n/a, mean log diff -1.72 pts/yr (t -0.38), corr 0.782; S2: recovery 0.90, mean log diff 11.12 pts/yr (t 1.43), corr 0.868 (S2: percentile never in the 0.10 / 0.90 bands, range 0.139-0.724: the S2 target is C9b with no value override, see B4.4) |
| B4.4-VWAP | books_crypto-H11V | descriptive-shadow | 0.000 | no | 1.0 | **failed** | S1: recovery n/a, mean log diff -2.53 pts/yr (t -0.47), corr 0.726; S2: recovery 0.76, mean log diff 9.45 pts/yr (t 1.39), corr 0.868 (S2: percentile never in the 0.10 / 0.90 bands, range 0.129-0.896: the S2 target is C9b with no value override, see B4.4) |
| B4.4-PL+1y | books_crypto-H11V | descriptive-shadow | 0.000 | no | - | **ran (robustness arm)** | S1: recovery n/a, mean log diff -1.87 pts/yr (t -0.41), corr 0.799; S2: recovery 0.90, mean log diff 11.12 pts/yr (t 1.43), corr 0.868 (S2: percentile never in the 0.10 / 0.90 bands, range 0.154-0.737: the S2 target is C9b with no value override, see B4.4) |
| B4.5-1-V7ns | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | dSharpe 0.344 (LW t 2.75, p one-sided 0.0030, two-sided 0.0066) |
| B4.5-1-C9b | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | dSharpe 0.272 (LW t 2.65, p one-sided 0.0028, two-sided 0.0086) |
| B4.5-4-V7ns | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | permutation p 0.0020 (real dSharpe 0.347, null mean -0.113, 95th pct 0.103, 1000 permutations) |
| B4.5-4-C9b | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | permutation p 0.0030 (real dSharpe 0.275, null mean -0.099, 95th pct 0.103, 1000 permutations) |
| B4.5-5-V7ns | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | timing Sharpe 1.36 at the 100.0th percentile of 10,000 random-timed paths (> 97.5: True) |
| B4.5-5-C9b | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | timing Sharpe 1.26 at the 99.9th percentile of 10,000 random-timed paths (> 97.5: True) |
| B4.5-6-V7ns | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | S0 at 0.25%: dSharpe vs hold 0.371, vs ensemble -0.131 |
| B4.5-6-C9b | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | S0 at 0.25%: dSharpe vs hold 0.717, vs ensemble 0.215 |
| B4.5-2 | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | SPA p 0.2070 over 41 cores |
| B4.5-3 | methodology-H6 | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | MCS 90% excludes hold: False; contains V7ns True, C9b-Mayer True, ensemble True |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply.

- B4.1-A: turnover: 60.2 vs V7ns 52.8 ledger rows a year: the pass must also hold at cex25 (2.6; checked in the cost-level check)
- B4.1-B: turnover: 62.5 vs V7ns 52.8 ledger rows a year: the pass must also hold at cex25 (2.6; checked in the cost-level check)
- B4.1-C: turnover: 57.3 vs V7ns 52.8 ledger rows a year: the pass must also hold at cex25 (2.6; checked in the cost-level check)
- B4.3: blend-family PBO 0.643 >= 0.25: recorded as an observation record of the blend family beside C8 (no shadow family, no route to money)

Every B4 statistical arm was labelled descriptive-shadow by the power table of L.11 before any B batch ran (B4.1-A a priori), so even a pass could create only a forward shadow family, never a guard default or an owner proposal; none of B4's arms is on the cross-family proposal list of 2.8 (i) (out/L/proposal_list.csv), so no cross-family Holm applies.

#### Verification log (B4, verbatim)

Fix round 1 (items 1-2, found by batch B4 itself) and fix round 2 (items 3-10, the adversarial verifier's findings).

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | serious (measurement) | B4.2: the sleeve CAGR, MaxDD and CVaR of the decision rule were computed on the time-weighted index with flows taken out. A pause sends the sleeve's free cash to the core, so the paused sleeve's index tracks its open lots alone while the no-pause index includes idle cash: the registered tables showed the limits raising the sleeve's CAGR by up to 20 points and deepening its MaxDD from -19% to -62% (85 USD, S2), which measures the cash sweep, not the limits | **fixed** (2.14: a bug that changes results; all 4 B4.2 trials rerun as counted variants, one more vault_open) | b4_fix1.py takes run_b42 from the unchanged b4_core.py and replaces only the sleeve-return function: sleeve money S = V + cumulative (released - returned) cash (released cash at 0 return; the core's return on it is the account-level effect, reported separately). The breach trigger keeps the coded time-weighted index. 5814 B4.2 leaves compared with the registered run: 6 differ, all (e) keep-criterion / own-rule flags in S2 at 250 and 1,000 USD; account-level numbers identical (max abs difference 0.0); F-SLEEVE identical except the DSR N (33 -> 37: the fix-round variants and B8.2's guard, registered by batch B8 meanwhile). Verdicts unchanged: (b) does not meet the keep criterion at 85 USD, (e) and (off) fail. |
| 2 | minor (disclosed) | The fix round's own-money measure has a distortion of its own: when a resumed sleeve gets back cash that grew in the core, the measure subtracts that gain, so later losses on lots bought with it look larger (the paused sleeves' MaxDD stays deeper than the no-pause sleeve's) | **disclosed, post-hoc sensitivity added (decides nothing)** | b4_posthoc.py recomputes the keep criterion with the parked cash and its core return counted as the sleeve's money, from the registered daily series (no simulation). The decision at 85 USD is the same under all three definitions (table in B4.2). |
| 3 | minor | B4.4: in S2 the PL percentile (both origins) never enters the 0.10 / 0.90 bands, the only place the frozen rule uses it, so PL's S2 'recovery 0.90' measures dropping Mayer's value override, not a power-law signal; RESULTS presented it as the power law closing most of the gap | **fixed** (caveat in the B4.4 section, the verdict table and the observation) **and extended** | b4_fix2.py audits the inputs (outcome-free; prices cut at 2025-12-08). S2 days below 0.10 / above 0.90: PL 0 / 0 (range 0.139-0.724), PL+1y 0 / 0 (0.154-0.737), **VWAP 0 / 0 (0.129-0.896)**, Mayer 128 / 0. The registered daily targets of PL, PL+1y and VWAP are identical on all 1438 S2 days (max abs difference 0.0) and differ from C9b-Mayer's on 119 S2 days, every one of them a day with Mayer's percentile in a band. So the verifier's 'only VWAP's 0.76 involves its input' does not hold either: VWAP's S2 percentile peaks at 0.896. The S2 gap between PL (0.90) and VWAP (0.76) comes from the engine state carried in from S1 (paths start 2014-01-01): VWAP's S2 daily returns equal Mayer's after 2022-11-19, PL's differ from VWAP's on 330 S2 days through 2025-12-01; PL and PL+1y are identical in S2 (max 2e-16). In S1 the two PL origins differ in band status on 42 days (the verifier's 42) and in target on 23. The verdict is unaffected (t 1.43 against 3.8). |
| 4 | minor | B4.2 fix round 1: the 'primary' sleeve-level measure (own money, released cash at 0 return) is itself distorted, was chosen after the registered outcomes were seen, and the sleeve-level numbers (MaxDD -61.5% vs -19.4%, 'MaxDD cut -216%', sleeve CAGR 15.1 vs 7.0) are artifacts of the measure | **fixed** (labels; no computation) | The account-level table (core + sleeve + parked cash) is named as the source of the owner's risk-card numbers, with the firing counts and paused days (the same under every definition). The sleeve-level CAGR-cost and MaxDD-cut columns are labelled definition-dependent and not for owner communication, in the B4.2 tables, the verdict table and the consequences. Fix round 1's definition is no longer called 'primary': it is the one the decision was read on, chosen after the registered outcomes were seen; the keep decision at 85 USD is the same under all three definitions. Its counted variants and extra vault_open are recorded under fix round 1. |
| 5 | minor | F-SLEEVE: SPA and StepM ran over B4.2's own cells only, not over the union of the family's members that PREREG 2.8 specifies; not listed as a deviation | **fixed** (2.14, D-B4-13) | b4_fix2.py rebuilds B3's 22 member cells for S1 and S2 from out/B3 and B4.2's 3 cells from out/B4/b42_daily.csv. Each part first reproduces its own published gate: B3's cells with B3's seed give B3's SPA p exactly (T within 1e-10, StepM t within 1e-09, StepM p identical); B4.2's cells give fix round 1's (T within 9e-08). On the union (B4's family seed): S1 25 cells on 2922 days, SPA p 0.0100; S2 25 cells on 1438 days, SPA p 0.0108 (B4.2-only, as registered: 0.0006 / 1.0000). The gate now passes in both windows; B4.2-e and B4.2-off stay 'not met' (Holm over the run arms 1.0 / 1.0, and both fail their own rules). B8.2's guard was not run (gated, out/B8/RESULTS_B8.md), so the family's membership is final. Every B3 member was already 'not met' by Holm in B3, so the union gate changes none of them. |
| 6 | minor | lib_stats.spa returns mean(Tb > T) with T floored at 0: when every member is worse than its benchmark (T = 0) the p-value is arbitrary; B4 corrected it locally to p = 1 | **no B4 change** (already corrected before the registered run, D-B4-8); **forwarded** | lib.py / lib_stats.py are batch L's and were not edited. The coordinator or batch L should recheck every other batch's SPA gate with T = 0 and apply p = 1 ('>=' definition). |
| 7 | minor | Privacy (public repo): the D-B4-3 text cited an allocation fact about the owner's real account | **fixed** (D-B4-14) | The sentence in b4_core.py's module docstring (from which RESULTS prints D-B4-3) now cites only the frozen D mode's hshare 0.5. b4_core.py's SHA-256 changed (31eb2097037a -> 8ef88add5b11); its syntax tree with every docstring removed hashes to the registered file's value (56d4213a7f1a, Python 3.13.18), checked by b4_fix2.py, so the code is unchanged. b4_fix1.py's guard names the registered hash; fix round 1 cannot be rerun anyway (it refuses once its trials are registered). |
| 8 | minor | Sample-edge artifacts: the engine's zero return on the start day (2014-01-01) is in arm A's S1 sample and in B4.5 (1)'s series (hold +3.1% that day); in B4.5 (4) pct_change drops each path's first window day, so the null's hold Sharpe varies across permutations | **accepted, checked; no rerun** (verdicts and descriptive conclusions unaffected) | cap_A with / without the row: 0.75198 / 0.75198 (t 3.8052 / 3.8052, n 2922 / 2921; V7ns return on 2014-01-01 0.0, hold 3.1%). B4.5 (1) without the row: dSharpe V7ns 0.348 (p one-sided 0.0024), C9b 0.276 (0.0036), registered 0.344 (0.0030) / 0.272 (0.0028). The permutation null's hold Sharpe ranges 0.906-0.957 over 1000 permutations (identity path 0.929); with the hold Sharpe held at the identity value the exceedances stay 1 and 2 (p 0.0020 / 0.0030, null 95th percentile 0.105 / 0.106), so the 3-hour permutation rerun was not done. Future runs should drop the start-day row. |
| 9 | minor | lib's Ledoit-Wolf Sharpe test uses a block floor of 5 (block 5 was used), while 2.8's general bootstrap rule has a 10-day floor | **no B4 change; sensitivity added** (2 counted variant trials, F-CORECLAIM) | B4.5 (1) p one-sided at blocks 5 (registered, reproduced exactly) / 10 (the 2.8 floor) / 20 / 40: V7ns 0.0030 / 0.0020 / 0.0028 / 0.0014; C9b-Mayer 0.0028 / 0.0042 / 0.0020 / 0.0048 (the verifier's scratch copy, another bootstrap draw, gave 0.0017 / 0.0027 / 0.0010 / 0.0020 for V7ns). Every reading is below 0.005; the descriptive conclusion does not depend on the block. Noted for batch L: lib_stats.ledoit_wolf_sharpe floors the block at 5, not 10. |
| 10 | minor | Labelling: in the B4.1 per-window table the rows marked 'S1' for arms B and C are 2018-2021 (W41), not the standard S1 of 2014-2021 | **fixed** | Relabelled '2018-21' in the verdict table, the per-window table, the fixed-fraction line and the v7z-engine line; F-RISK's 'S1' window is described as the union of 2018-2021 (B3.2-M0, B4.1-B, -C) and 2014-2021 (B4.3). |

#### Family tests (B4, verbatim)

**F-RISK** (complete: B3.2-M0 from B3's files, B4.1-A, -B, -C, B4.3; B3.2-Mstar was not run) (Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply). Its first window, labelled S1 below, is the union of each member's first window (2.8): 2018-01-01..2021-12-31 for B3.2-M0, B4.1-B and -C, 2014-01-01..2021-12-31 for B4.3; arm A has none.

- S1: 5 cells on 2922 days (2014-01-01..2021-12-31); SPA consistent p 0.0002 (lower 0.0002, upper 0.0002); gate p < 0.10: yes.
- S2: 6 cells on 1438 days (2022-01-01..2025-12-08); SPA consistent p 0.0000 (lower 0.0000, upper 0.0000); gate p < 0.10: yes.

| arm | p (IUT) per window | p (largest) | Holm (5 arms) | SPA gate in its windows | family status | DSR (S2 cells) | DSR >= 0.95 |
|---|---|---|---|---|---|---|---|
| B3.2-M0 | S1 0.7505, S2 1.0000 | 1.0000 | 1.0000 | True | not met | 85|cex0 0.000 | False |
| B4.1-A | S2 0.0005 | 0.0005 | 0.0025 | True | met | 85|cex0 0.714 | False |
| B4.1-B | S1 0.0039, S2 1.0000 | 1.0000 | 1.0000 | True | not met | 85|cex0 0.000 | False |
| B4.1-C | S1 0.1724, S2 1.0000 | 1.0000 | 1.0000 | True | not met | 85|cex0 0.000 | False |
| B4.3 | S1 0.0063, S2 0.0076 | 0.0076 | 0.0306 | True | met | 85|cex0 0.000; 85|cex25 0.000 | False |

PBO (CSCV, 16 blocks, S2, money-family d_t): 0.000 over 6 cells. DSR N = 77 (planned 77; register + BACKFILL 77).

StepM (cross-check): S1: B3.2-M0|85|cex0 t -0.92 p 0.8312; B4.1-B|85|cex0 t 5.16 p 0.0002; B4.1-C|85|cex0 t 1.13 p 0.2274; B4.3|85|cex0 t 3.94 p 0.0034; B4.3|85|cex25 t 3.51 p 0.0058 | S2: B3.2-M0|85|cex0 t n/a p 0.4694; B4.1-A|85|cex0 t 7.90 p 0.0000; B4.1-B|85|cex0 t 0.49 p 0.4246; B4.1-C|85|cex0 t 0.05 p 0.4694; B4.3|85|cex0 t 3.39 p 0.0030; B4.3|85|cex25 t 3.12 p 0.0038

**F-SLEEVE** (complete: B8.2's guard was not run (gated; out/B8/RESULTS_B8.md), so the run members are final: B3's 11 arms and B4.2's (e) and (off); Holm among them is the final Holm) (Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply).

Gate per PREREG 2.8, on the union of the members' days (fix round 2, D-B4-13; B3's 22 cells rebuilt from out/B3, B4.2's 3 from out/B4/b42_daily.csv; each part reproduces its own published gate exactly in p, T within 9e-08; B4's family seed):
- S1: 25 cells on 2922 days (2014-01-01..2021-12-31); SPA consistent p **0.0100** (lower 0.0096, upper 0.0100; T 4.05); gate p < 0.10: yes.
- S2: 25 cells on 1438 days (2022-01-01..2025-12-08); SPA consistent p **0.0108** (lower 0.0106, upper 0.0108; T 3.94); gate p < 0.10: yes.

As registered (superseded: B4.2's 3 cells only, not the union): S1: SPA p 0.0006; S2: SPA p 1.0000 [T = 0: p set to 1 (lib gave 0.5302)].

| arm | p (IUT) S1 / S2 | Holm among the run arms (final) | Bonferroni over 16 planned (registered upper bound) | SPA gate: union (fix round 2) / B4.2 only (registered) | family status | DSR (S2 cells) | DSR >= 0.95 |
|---|---|---|---|---|---|---|---|
| B4.2-e | 0.2057 / 0.8744 | 1.0000 | 1.0000 | True / False | not met | 85|f0 0.000; 85|f25 0.000 | False |
| B4.2-off | 0.9995 / 0.9553 | 1.0000 | 1.0000 | True / False | not met | 85|f0 0.000 | False |

PBO (CSCV, 16 blocks, S2) over 25 F-SLEEVE cells (B3's 22 rebuilt from out/B3 and B4.2's): 0.000. DSR N = 37. StepM on the union (cross-check; t, adjusted p): S1: B3.1-G1-M0|85|cex0 3.09 / 0.0490; B3.1-G1-Mstar|85|cex0 3.10 / 0.0484; B3.1-G2-M0|85|cex0 1.74 / 0.4042; B3.1-G2-Mstar|85|cex0 1.70 / 0.4192; B3.3-crashbuy-A|85|f0 1.28 / 0.6278; B3.3-crashbuy-B|85|f0 0.20 / 0.9362; B3.3-ladder-A|85|f0 -0.21 / 0.9804; B3.3-ladder-B|85|f0 -2.91 / 1.0000; B3.3-crashbuy-A|85|f25 1.42 / 0.5494; B3.3-crashbuy-B|85|f25 1.65 / 0.4192; B3.3-ladder-A|85|f25 -0.76 / 0.9964; B3.3-ladder-B|85|f25 0.85 / 0.8358; B3.4-delayed_stop|crashbuy|f0 -1.19 / 0.9986; B3.4-delayed_stop|crashbuy|f25 -1.56 / 0.9998; B3.4-delayed_stop|ladder|f0 -0.92 / 0.9972; B3.4-delayed_stop|ladder|f25 -2.23 / 1.0000; B3.4-cooldown|crashbuy|f0 0.98 / 0.7846; B3.4-cooldown|crashbuy|f25 1.32 / 0.6116; B3.4-dd_stop|crashbuy|f0 3.03 / 0.0554; B3.4-dd_stop|crashbuy|f25 3.22 / 0.0376; B3.4-dd_stop|ladder|f0 3.91 / 0.0132; B3.4-dd_stop|ladder|f25 4.05 / 0.0100; B4.2-e|85|f0 2.81 / 0.0772; B4.2-e|85|f25 1.23 / 0.6388; B4.2-off|85|f0 -5.05 / 1.0000 | S2: B3.1-G1-M0|85|cex0 1.79 / 0.3192; B3.1-G1-Mstar|85|cex0 1.79 / 0.3192; B3.1-G2-M0|85|cex0 0.99 / 0.8566; B3.1-G2-Mstar|85|cex0 0.99 / 0.8566; B3.3-crashbuy-A|85|f0 -0.24 / 0.9918; B3.3-crashbuy-B|85|f0 -0.16 / 0.9904; B3.3-ladder-A|85|f0 -1.57 / 1.0000; B3.3-ladder-B|85|f0 -1.83 / 1.0000; B3.3-crashbuy-A|85|f25 0.91 / 0.8566; B3.3-crashbuy-B|85|f25 1.54 / 0.4072; B3.3-ladder-A|85|f25 -1.11 / 1.0000; B3.3-ladder-B|85|f25 -1.52 / 1.0000; B3.4-delayed_stop|crashbuy|f0 1.01 / 0.8566; B3.4-delayed_stop|crashbuy|f25 -1.01 / 1.0000; B3.4-delayed_stop|ladder|f0 2.72 / 0.0650; B3.4-delayed_stop|ladder|f25 -0.61 / 0.9974; B3.4-cooldown|crashbuy|f0 n/a / 1.0000; B3.4-cooldown|crashbuy|f25 n/a / 1.0000; B3.4-dd_stop|crashbuy|f0 1.60 / 0.3950; B3.4-dd_stop|crashbuy|f25 2.18 / 0.1396; B3.4-dd_stop|ladder|f0 3.94 / 0.0108; B3.4-dd_stop|ladder|f25 3.94 / 0.0108; B4.2-e|85|f0 -1.88 / 1.0000; B4.2-e|85|f25 -2.20 / 1.0000; B4.2-off|85|f0 -3.38 / 1.0000. Every B3 member was already 'not met' by Holm in B3 (out/B3/B3_fix1.json), so the union gate changes no status in the family.

**F-FALLBACK**: see B4.4. **F-CORECLAIM**: descriptive (no alpha, no family gate).

#### Consequences (2.12) (B4, verbatim)

- **B4.1-A failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.1-B failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.1-C failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.2-b:** coded limits do not meet the keep criterion. Whether (e) is proposed depends on B4.2-e below.
- **B4.2-e failed; B4.2-off failed:** neither criterion met: the coded limits stay and the audit numbers go to the owner's risk card (the account-level table, core + sleeve + parked cash, with the firing counts and paused days; the sleeve-level cost and MaxDD-cut columns are definition-dependent and are not for the card). The authority freeze (3) is unchanged by any outcome.
- **B4.3 failed:** recorded as an observation record of the core-shape blend family beside C8; adopting a blend stays an owner risk-preference decision.
- **B4.4:** the Mayer fallback stays.
- **B4.5 (descriptive):** the numbers go into the owner's goal card and the report; no trading change.
- No result of B4 creates a guard default or an owner proposal.

#### Deviations of B4 (index: id and first words; full text under "Deviations" in `out/B4/RESULTS_B4.md`)

- D-B4-1 GENERAL: Engine = lib_engine.run (V7ns: short 0, no interest, range bid on), 85 USD primary (2.6), price-dependent minimum at 85 and 250 USD, fixed 10 USD at 1,000 USD. ...
- D-B4-2 B4.1: The cap is a daily multiplier on V7ns's target. Arm A: SR_prior = trials.Trials.haircut (Harvey-Liu, Bonferroni) of V7ns's S1 t-ratio t = SR_day x sqrt(n) (85 USD ...
- D-B4-3 B4.2: Account = capital C in {85, 250, 1000} USD on 2016-01-01; the harvest sleeve gets C/2 (the frozen D mode's hshare 0.5; no entry fixes the share), the V7ns core ...
- D-B4-4 B4.3: Components on px = Coin Metrics PriceUSD before the first engine day (V.build's own convention) + the engine close: R3 and R5 exactly as ...
- D-B4-5 B4.4: Prices for the power law: Coin Metrics PriceUSD (frozen/cm_btc.csv, unlagged daily prices) before 2011-08-18, the engine close after. PL: OLS of log price on ...
- D-B4-6 B4.5: 2014-01-01..2025-12-08 at cex0 and cex25 (85 USD); S3 reported. (1) lib_stats.ledoit_wolf_sharpe (5,000 draws); the claim 'beats hold' is one-sided (p_one), p_two ...
- D-B4-7 FAMILY TESTS: d_t = min(r_b, 0)^2 - min(r_a, 0)^2. A cell's p = the one-sided fixed-b HAC p of its mean d_t; an arm's p = the largest over the cells and windows its pass ...
- D-B4-8 lib_stats.spa with an observed statistic of 0 (lib defect, not edited). Hansen's SPA p-value is P*(T* >= T); lib_stats.spa computes P*(T* > T). When every member is ...
- D-B4-9 Development and pre-run checks. The simulators and statistics were developed on synthetic series with throw-away registers (b4_core.dev, dev_checks). On real data only ...
- D-B4-11 Fix round 1 (B4.2 sleeve metrics; a bug that changes results, 2.14). The registered run measured the sleeve's CAGR, MaxDD and CVaR on the coded rule's time-weighted ...
- D-B4-12 B4.4 with a negative gap in S1. C9b-Mayer's CAGR was above C0's in S1, so 'recovers >= 50% of C9b-Mayer's CAGR gap' has no gap to recover there; the S1 recovery ...
- D-B4-13 F-SLEEVE's SPA and StepM on the union of the family (fix round 2; a departure from 2.8 corrected). PREREG 2.8 runs a family's SPA and StepM per window on the union of ...
- D-B4-14 Privacy wording in b4_core.py (fix round 2). One sentence of b4_core.py's module docstring (printed in D-B4-3) described the live account's allocation; it now cites only ...
- D-B4-15 Ledoit-Wolf block floor (fix round 2). lib_stats.ledoit_wolf_sharpe (batch L) floors its block at 5 days; 2.8's bootstrap rule floors the mean block at 10. B4.5 (1) used ...
- D-B4-16 Engine start-day row (fix round 2, not rerun). Engine paths that start on 2014-01-01 have a zero return on that day; it is in arm A's S1 sample (n 2922) and in B4.5 ...
- D-B4-10 Concurrent register. Other batches appended lines to out/trials.jsonl while B4 was prepared (873 lines at B4's start against 849 a few hours earlier); every DSR N and ...

### 2.6 Batch B5: execution fidelity on CEX.IO quotes (execution_small-H1, -H2, -H3, microstructure_orderflow-H4, -H6, venue_counterparty_risk-H2)

Source: `out/B5/RESULTS_B5.md` (SHA-256 d12016b86ebed663..., 50707 bytes; cites the PREREG hash: full). Verification-log outcome: 3 minor; B5.1 D_nf arms rerun with the PREREG static limit; no verdict changed.

#### Verdicts (B5, verbatim)

| arm | hypothesis | label (power table, L.11) | own rule | Holm-adjusted p (F-EXEC) | verdict | consequence |
|---|---|---|---|---|---|---|
| B5.1-policy | execution_small-H1 | descriptive-shadow (a priori, 2.12) (power 0.079) | not met | 0.0012 | fail | maker-first chase (h4) stays; g* reported |
| B5.1-Dnf-W5 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W15 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W60 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W240 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.2 | execution_small-H2 | descriptive-shadow (power 0.480) | not met | n/a | fail | the conservative quote-crossing rule stays |
| B5.3 | execution_small-H3 | powered (power 1.000) | pooled (a)/(b) = 1.026 -> no haircut needed | 1.0000 | no haircut needed | no haircut needed: the minute trade-through rule stays (out/B5/B5_3_haircut.json) |
| B5.4 | microstructure_orderflow-H4 | descriptive-shadow (power 0.082) | no pre-set branch applies | 1.0000 | descriptive: no pre-set branch applies | no pre-set branch applies |
| B5.5-AR | microstructure_orderflow-H6 | powered (power 0.989) | not met | 1.0000 | fail | flat 2 bp stays, CEX.IO distribution as the stress |
| B5.5-CS | microstructure_orderflow-H6 | powered (power 0.989) | not met | 1.0000 | fail | flat 2 bp stays, CEX.IO distribution as the stress |
| B5.6-guard | venue_counterparty_risk-H2 | descriptive-shadow (a priori, 2.12) (power 0.006) | not testable | n/a | not testable before S3 | not testable before S3; live use stays a design choice of the venue-alarm ladder, "untested before S3" |
| B5.6-basis_window | venue_counterparty_risk-H2 | descriptive-shadow (a priori, 2.12) (power 0.006) | not met | 0.9870 | fail | recorded; untested-before-S3 label for live use |

F-EXEC Holm over the arms with a decision-test p (6 of 12; B5.2 is a calibration without a p; untestable D_nf arms and an untestable guard have none). D6.4 program FDR beside this family verdict: 0.000 (gate as written), tighter gate not applied.

| arm | raw p | definition |
|---|---|---|
| B5.1-policy | 0.0002 | second-smallest over R1-R3 of the one-sided p of H0 mean(immediate - h4) >= +1 bp, events before 2025-07-01 |
| B5.1-Dnf-W5 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W15 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W60 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W240 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.3 | 1.0000 | one-sided p of H0 pooled ratio <= 2 (log scale, day-block) |
| B5.4 | 0.6420 | two-sided p of mean drift(1 h) = 0 |
| B5.5-AR | 1.0000 | larger over fit / held of the p of H0 rho <= 0.5 |
| B5.5-CS | 1.0000 | larger over fit / held of the p of H0 rho <= 0.5 |
| B5.6-guard | n/a | one-sided p of H0 mean improvement <= 0 (pre-S3 buys) |
| B5.6-basis_window | 0.1974 | one-sided p of H0 mean improvement <= 0 (pre-S3 buys) |

#### Verification log (B5, verbatim)

Adversarial verification of batch B5 (one round, three minor findings, no serious finding). Each finding and its outcome:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | B5.1 D_nf arms (execution_small-H9V) simulated the 15-minute repricing chase, not the PREREG's static join-the-touch limit with strict trade-through; the choice was not logged under Deviations; it understates non-fills at W = 60 and 240. | **Fixed** (bug, D-B5-13). Code corrected to the PREREG policy (b5_execution.static_limit); B5.1's five arms rerun as counted variant trials (2.14, 2.9). Non-fills before 2025-07-01: static 37 / 24 / 11 / 6 vs chase 37 / 24 / 1 / 0 (W = 5 / 15 / 60 / 240); held out: static 0 / 0 / 0 / 0. Verdicts unchanged: every D_nf arm not testable (0 held-out non-fills), counted as failed, H1 uses the constant. Policy arm regression check: equal to the registered run; other verdicts and F-EXEC Holm p: unchanged. The verifier asked only for a deviation line; the code was fixed instead because the PREREG policy is implementable, so the departure was avoidable. |
| 2 | minor | oss_bots_architecture-H6 column (c) 'next-bar fill' is one extra minute of latency, not a conservative fill rule (the simulator already fills on the next bar); it raised P&L for the crash-buy finalists, so 'survives (c)' says little. | **Fixed** (report only, D-B5-14; D-B5-11 corrected). Column relabelled 'one extra minute of latency (not a stricter fill rule)'; the stricter rule is stated to be (b), trade-through by >= 1 tick, and survival is judged on (b); also stated that (b) is not stricter than the current simulator's own 1 bp trade-through rule. No number changed; every finalist survives (b). |
| 3 | minor | B5.2's fit-window walk-forward scores start at the first monthly refit, 2024-11-01 (242 of the fit window's days scored); not stated under Deviations. | **Fixed** (report only, D-B5-15). Deviation line added; verdict unaffected (IBS gains 4.3% / 6.3% vs the 10% bar; 240-minute slopes 0.54 / 0.45). |

Final arm verdicts after the fix round: B5.1-policy fail; B5.1-Dnf-W5 not testable, counted as failed; B5.1-Dnf-W15 not testable, counted as failed; B5.1-Dnf-W60 not testable, counted as failed; B5.1-Dnf-W240 not testable, counted as failed; B5.2 fail; B5.3 no haircut needed; B5.4 descriptive, no pre-set branch applies; B5.5-AR fail; B5.5-CS fail; B5.6-guard not testable before S3; B5.6-basis_window fail.

#### Deviations of B5 (index: id and first words; full text under "Deviations" in `out/B5/RESULTS_B5.md`)

- D-B5-1 CEX.IO trade prints unavailable. trade.cex.io answered the requests of lib.dl with HTTP 403 (its front end refuses the client; batch L's smoke test had fetched one page ...
- D-B5-2 Decision time. B5 places each core event at the engine's own trade bar, D 00:05 UTC (2.2: decision time = the frozen engine's daily decision). ...
- D-B5-3 Event set. Target-change days (execlearn's definition; 144 in 2016-01-01..2025-12-08). 5 of them were not traded by the engine at 85 USD (below the 10 USD minimum); they ...
- D-B5-4 Policy details the PREREG leaves open. immediate IOC re-sent each minute while the touch is outside the collar (cap 240 min); h4/h1 join the touch as execlearn does (one ...
- D-B5-5 Family gate. D6.2 made Holm primary: F-EXEC Holm over the arms with a decision-test p; arms with a pass rule and a test (B5.1, B5.5, B5.6) need Holm-adjusted p < 0.05 as ...
- D-B5-6 lib.py not edited. B5.3's consequence ("the haircut is written into lib.py") cannot be done by a later batch: lib.py is batch L's. The decision and multipliers are in ...
- D-B5-7 B5.2 S3 scoring. S3 (and its post-2026-11-21 slice) is scored with the pre-S3 model (all orders closed by 2025-12-09), following "a descriptive calibration check of the ...
- D-B5-8 B5.2 hazard specification. interval effects as 7 piecewise-constant bins of the 48 five-minute intervals (not 48 dummies), hour as sin/cos, continuous features ...
- D-B5-9 B5.5 estimator reading. "daily OHLC" taken literally (UTC-day bars of traded Bitstamp minutes, the two-day estimators with the pair (d-1, d) assigned to day d, ...
- D-B5-10 B5.6 details. stale = bid and ask unchanged inside the minute and versus the previous close for >= 15 consecutive minutes (venue_counterparty_risk Q3); gap and offset ...
- D-B5-11 oss_bots_architecture-H6 scope. the sleeves that passed a screen = the five zero_fee_edge finalists; column (c) = one extra minute of latency on every execution price, ...
- D-B5-12 D_nf testability. an arm needs >= 5 non-fill events before 2025-07-01 and >= 2 held out (a p-value needs two); otherwise "not testable" and H1 uses the constant.
- D-B5-13 D_nf limit policy (bug found after the run; fixed and rerun in fix round 1). PREREG B5.1 specifies the D_nf arm as "a join-the-touch limit with strict trade-through". ...
- D-B5-14 oss_bots_architecture-H6 column (c) relabelled (report only, no rerun). The current simulator already fills on the next bar (entry at the minute after the signal, exits ...
- D-B5-15 B5.2 walk-forward fit-window scoring span (report only). The hazard model's first monthly refit is 2024-11-01, so the fit-window walk-forward scores cover orders placed ...

### 2.7 Batch B6: the short leg at real venues (venue_decision_integrated-H1, volatility_regimes-H4; short_leg_small_venue-H3, instruments_venues-H11V, -H12V)

Source: `out/B6/RESULTS_B6.md` (SHA-256 65c66ae1644a811b..., 107459 bytes; cites the PREREG hash: full). Verification-log outcome: 1 serious, 5 minor; B6.5 split-vs-single-venue comparator matched and rerun; B6.3 recorded ADL-exposed (was: not decidable); no B6.1, B6.2 or B6.4 verdict changed; one read-only git status by the operator disclosed.

#### Verdict (B6, verbatim)

- **B6.1 venue_decision_integrated-H1 (descriptive recomputation, 4 runs in family `descriptive`, no pass bar).** Numbers per arm and window below, beside the gap study; they go to the venue decision table and the owner's card. Nothing else changes.
- **B6.2-S volatility_regimes-H4 (vol-scaled): FAILED.** Own rule met in all four cost x window cells: no; F-SHORT gate: no; DSR >= 0.95: yes; S3: kill not applicable (equal to the unscaled short on every S3 day); 2018-19 stresses: reversed (Delta CVaR between -5e-6 and 0, i.e. no effect, counted as a reversal by the strict rule). Label (power table): descriptive-shadow (power 0.280). Consequence: the unscaled short stays in the forward-shadow spec. Reasons: own rule not met in c1|S1, c1|S2, c2|S1, c2|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 0.903); reversed under a 2018-2019 funding stress.
- **B6.2-Q volatility_regimes-H4 (squeeze skip): FAILED.** Own rule met in all four cost x window cells: no; F-SHORT gate: no; DSR >= 0.95: no; S3: kill not applicable (equal to the unscaled short on every S3 day); 2018-19 stresses: not reversed. Label (power table): descriptive-shadow (power 0.280). Consequence: the unscaled short stays in the forward-shadow spec. Reasons: own rule not met in c1|S1, c1|S2, c2|S1, c2|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95.
- **B6.3 short_leg_small_venue-H3 (deterministic): failed - ADL-exposed** (fix round 1, D-B6-14): venues with ADL are marked "ADL-exposed" in the venue decision table. PREREG's rule as written: the S1 (2020-21) next-open loss is +3.49 pts/yr, not <= 0.25 x the S1 short-leg gain (-6.10 pts/yr arithmetic; 0.25 x = -1.53), so the rule's otherwise branch holds. Every other reading gives the same mark (share lost with next-open re-entry, bar 0.25): S2 0.746, S3 0.537, 2018-19 stresses 0.726 / 0.768, S1 + S2 pooled 2.330. This supersedes the registered "not decidable on S1 (no gain to keep)" (D-B6-6 fallback), which overrode the rule's explicit otherwise branch. Re-entry after 5 minutes loses 0.029 of the S2 gain, after 1 hour 0.114; closed at the day's low it gains.
- **B6.4 instruments_venues-H11V (deterministic): output only.** The pre-registered "smallest account with >= 80% of S1's gain" is undefined (the divisible short loses in S1 at every size). Descriptive, smallest of 85 / 250 / 1,000 USD keeping >= 80%: S2: Binance-50 250 USD, Binance-100 1000 USD, Bybit-5 250 USD, Bybit-100 1000 USD, OKX 85 USD, Kraken 85 USD, Hyperliquid 85 USD, Coinbase-US 1000 USD; 2018-19 (stress (i)): Binance-50 250 USD, Binance-100 1000 USD, Bybit-5 85 USD, Bybit-100 1000 USD, OKX 85 USD, Kraken 85 USD, Hyperliquid 85 USD, Coinbase-US 1000 USD.
- **B6.5-split instruments_venues-H12V (deterministic): output only** (fix round 1 for the venue comparison). Break-even size vs V7ns (share 1 on both sides, registered, matched): S1 > 5,000 USD in every cell (the short itself loses in S1); S2 1.0 USD/0.00%: 863 USD, 1.0 USD/0.10%: 3328 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: 3280 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD. **Split vs single venue with a matched core** (both core-only, share 0, as B6.1-HL; D-B6-13): S1 1.0 USD/0.00%: 108 USD, 1.0 USD/0.10%: 172 USD, 1.0 USD/0.25%: 461 USD, 3.6 USD/0.00%: 423 USD, 3.6 USD/0.10%: 598 USD, 3.6 USD/0.25%: 1689 USD, 7.0 USD/0.00%: 825 USD, 7.0 USD/0.10%: 1158 USD, 7.0 USD/0.25%: 3465 USD; S2 1.0 USD/0.00%: > 5000 USD, 1.0 USD/0.10%: > 5000 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: > 5000 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD. Split (core-only) vs core-only V7ns at CEX.IO: S1 1.0 USD/0.00%: > 5000 USD, 1.0 USD/0.10%: > 5000 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: > 5000 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD; S2 1.0 USD/0.00%: 155 USD, 1.0 USD/0.10%: 173 USD, 1.0 USD/0.25%: 206 USD, 3.6 USD/0.00%: 480 USD, 3.6 USD/0.10%: 532 USD, 3.6 USD/0.25%: 668 USD, 7.0 USD/0.00%: 940 USD, 7.0 USD/0.10%: 1022 USD, 7.0 USD/0.25%: 1289 USD. The registered "vs single venue" break-even sizes (S1 183-1,326 USD) are superseded: they came from the range bid being on in the split and off in B6.1-HL, not from the venue (decomposition in the B6.5 section). The matched S1 sizes reflect V7's short losing in 2020-21 (the one-day delay trimmed that loss), not low friction; in S2, where the short earns, the split's friction exceeds the CEX.IO core's fee advantage at every size on the grid. Permanent parking loses 13-15 points a year in S2 and about 60 in S1 against V7ns.
- **B6.5-delay (deterministic): ran** - not decidable on S1 at 85, 250 USD (no gain to keep). Descriptive only: kept 0.088 / 0.083 of the gain in S2 at 85 / 250 USD (worst episode -14.59 vs -12.32% of equity, more than 2 points worse), 0.869 / 0.948 in 2018-19 (stress (i)) and 0.958 / 0.941 in S3. **Inconsistency (fix round 1, D-B6-15):** B6.2 handles a non-positive reference gain by gain_arm >= gain_u - 0.1 |gain_u| (D-B6-5), B6.3-B6.5 by "not decidable" (D-B6-6); both were fixed before the run. Under B6.2's convention this arm would read "delay tolerable" in S1 at both sizes (-15.65 vs -15.88 CAGR pts at 85 USD, worst episode within 2 points), and so would the kept ratio of two losses (0.986), while the literal g >= 0.8 x g_ref reads "not tolerable"; the readings disagree, so the registered "not decidable" stands. In S2, where the gain is positive, the delay keeps only 0.088 of it at 85 USD.
- **Note for the owner / architect:** the deterministic decision rules of B6.3-B6.5 are stated as shares of "S1's gain", and B6 shared fixes S1 = 2020-2021, in which V7's short lost money (-6 pts/yr arithmetic, -16 CAGR points). B6.3 is decided anyway, because its rule has an otherwise branch and every reading agrees (ADL-exposed); B6.4's smallest-account output and B6.5-delay cannot be decided as written. In the source notes (short_leg_small_venue.md, instruments_venues.md) "S1" and "S1-venue" mean the gap study's scenario S1 (V7's short at a perp venue, in-sample 2018-2025, +8.81 pts/yr), not the 2020-21 window; PREREG's B6-shared line redefined it (verifier finding 6). The same will hit D4.1, D4.2 and D4.5. A dated amendment would be needed to decide these rules on another span (e.g. the S1-venue gain over S1 + S2); PREREG.md is not edited here.
- **Vault:** S3 outcomes were read (kill-only and reported), so one `vault_open` trial was counted (vault_2025); fix round 1 recomputed B6.5's S3 rows and counted one more (`vault_open` B6 fix1).

#### Verification log (B6, verbatim)

Adversarial verification of the registered run: 1 serious and 5 minor findings. Each item and what was done (fix round 1, b6_fix1.py; report b6_report.py):

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | serious | B6.5 "split vs single venue" (and its break-even sizes) mixed two cores: the split and its reference are V7ns with the range bid on (share 1, CEX.IO cex0), the single venue is B6.1-HL (core-only, share 0, HL spot 0.07%); the range-bid on/off effect dominated the column (e.g. S1 1,000 USD: reported +1.94 = own friction +0.04 + core mismatch +1.90), undisclosed, and the S1 break-even "183-1,326 USD" was headed for the venue decision table | **fixed** (comparator matched and rerun; one counted variant trial `B6.5-split-fix1`, one infrastructure key, one vault_open; 2.9, 2.14) | Split, reference and parking rerun core-only (share 0), as B6.1 defines its arms; B6.1-HL kept as the comparator (D-B6-13). 348 runs; the registered B6.5 cells they build on were reproduced exactly (largest absolute difference 0.0e+00). The registered gap decomposes exactly into own friction + range bid with the short + core venue (largest residual 1.4e-14); e.g. stress (i) 85 USD: registered -36.09 = own friction -12.61 + range bid with the short -23.99 + core venue +0.51. Matched "split vs single venue" and its break-even sizes now in the B6.5 section; the registered column and sizes are kept, marked superseded. No B6.1-B6.4 number or verdict changes. |
| 2 | minor | B6.3 recorded "not decidable on S1" through D-B6-6's fallback, although PREREG's rule ("Loss <= 25% of the gain ... otherwise ADL-exposed") takes its otherwise branch with the negative S1 gain, and every reading with a positive gain also gives ADL-exposed | **fixed** (decision recorded; no rerun) | B6.3 recorded ADL-exposed (status failed under its registered key, D-B6-14): S1 loss +3.49 pts/yr is not <= 0.25 x -6.10. Other readings: S2 0.746, S3 0.537, stresses 0.726 / 0.768, S1 + S2 2.330 (all > 0.25). The verdict line and the B6.3 section say so; the venue decision table gets the mark. |
| 3 | minor | A negative reference gain is handled inconsistently: B6.2 uses gain_arm >= gain_u - 0.1 abs(gain_u), B6.3-B6.5 "not decidable"; under B6.2's reading B6.5-delay would read "delay tolerable" in S1 while S2 keeps only 9% of the gain | **accepted, stated** (no verdict change, as advised) | The inconsistency and all three readings are printed beside the B6.5-delay result (D-B6-15): S1 85 USD (a) literal not tolerable, (b) kept ratio 0.986 tolerable, (c) B6.2 convention tolerable; the readings disagree, so the registered "not decidable" stands. S2 keeps 0.088. |
| 4 | minor | F-SHORT StepM printed adjusted p 0.0938 for B6.2-Q in S2, whose d_t is identically 0 (t = 0/0): a NaN artifact of lib_stats.stepm (pk = 0, running maximum carried) | **fixed in the report; lib_stats edge case reported to the batch-L owner** (lib_stats not edited) | Recomputed from the registered daily csv: registered StepM and SPA reproduced (S2 largest absolute t difference 6.6e-08, p equal: yes); the constant members print "n/a (d_t identically 0)" (p = 1); the other cells keep their adjusted p; SPA unaffected; Holm (primary) already 1.000 for B6.2-Q. No verdict changes. For batch L: in lib_stats.stepm a zero-variance member gets t = NaN and inherits the running max; it should get p = 1 and leave the step-down (D-B6-16). |
| 5 | minor | The workflow rule "no git commands" was broken once by the operator (one read-only `git status`); disclosed | **accepted** (no change beyond the disclosure) | The disclosure in the header stands; the research scripts, including b6_fix1.py, run no git command, and none was run in fix round 1. |
| 6 | minor (root cause, for the owner / architect) | In the source notes "S1's gain" / "S1-venue" mean the gap study's scenario S1 (V7's short at a perp venue, in-sample 2018-2025), not the 2020-21 window; PREREG's B6-shared line redefined it, which leaves the B6.3-B6.5 rules undecidable as written; D4.1, D4.2 and D4.5 will hit the same | **recorded for the owner** (no change; PREREG.md not edited) | Stated in the owner note of the Verdict section (D-B6-17). A dated amendment would be needed to decide these rules on another span (e.g. the S1-venue gain over S1 + S2). B6.3 is decided without it (otherwise branch, every reading agrees); B6.4's smallest-account output and B6.5-delay stay undecided. |

Final arm verdicts after fix round 1: B6.1-HL ran (descriptive); B6.1-OKX ran (descriptive); B6.1-OKX-Earn ran (descriptive); B6.1-Aplus ran (descriptive); B6.2-S failed; B6.2-Q failed; B6.3 failed (ADL-exposed; was: ran, not decidable); B6.4 ran (output only); B6.5-split ran (output only; venue comparison superseded by B6.5-split-fix1, ran); B6.5-delay ran (not decidable on S1).

#### Deviations of B6 (index: id and first words; full text under "Deviations" in `out/B6/RESULTS_B6.md`)

- D-B6-1 ENGINE. lib_engine has two engines: run_short (the short leg, ilib_r port; the core minimum is the frozen fixed 10 USD) and run
- D-B6-2 RUNS PER WINDOW. Every series is a fresh engine run that starts flat on its window's first day at the stated capital and is cut at
- D-B6-3 MINIMUM ORDERS. Core at CEX.IO (V7ns, the B6.1 benchmark, A+, the B6.2-B6.5 cores): lib_engine.min_rule_X(capital) (85 and
- D-B6-4 B6.1 ARMS (venue_core_runs.py settings): core-only (share = 0), short = V7's 50% when the target <= 25%, collateral reserved,
- D-B6-5 B6.2. Core = V7ns (share = 1, range bid on). Short: HL lot rules, collateral reserved, basis on, Binance funding (proxy for the
- D-B6-6 S1-VENUE REFERENCE (B6.3-B6.5): V7ns core at CEX.IO (share 1, cex0, hook (ii)) plus V7's 50% short at Hyperliquid (perp 0.045%
- D-B6-7 B6.3. V7 short crash days: days with a short open at the day's end in the reference run (85 USD) and (min 5-minute low of the
- D-B6-8 B6.4. The reference's costs and funding at every venue (only the lot rule differs): Binance step 0.001 BTC, floor 50 or 100 USDT;
- D-B6-9 B6.5. Split = the reference with SH shifted by one UTC day (the short opens and closes one decision late), a transfer fee F in
- D-B6-10 DOWNLOADS. lib.dl sends urllib's default User-Agent; www.okx.com's lending-rate history refused it (HTTP 403 on the second
- D-B6-11 DATA COVERAGE. The local Binance funding and premium caches (lib inputs) end 2026-11-30, so in Binance-funded designs the last 8
- D-B6-12 BORDERLINE (coordinator decision on A5). B6 uses no 2.7 registry event; B6.3's crash days are the entry's own (open-to-low
- D-B6-13 B6.5 MATCHED CORE (finding 1, serious). The registered "split vs single venue" compared the split (V7ns core, share = 1, range bid on,
- D-B6-14 B6.3 DECISION (finding 2). PREREG's rule has an explicit otherwise branch: "Loss <= 25% of the gain with next-open re-entry -> robust;
- D-B6-15 B6.5-DELAY (finding 3). Its rule ("keeps >= 80% of the gain and the worst episode no worse by more than 2 points -> delay tolerable")
- D-B6-16 STEPM WITH CONSTANT MEMBERS (finding 4). lib_stats.stepm divides by the bootstrap SE; a member whose d_t is identically 0 (B6.2-Q in
- D-B6-17 FINDINGS 5 AND 6. The operator's one read-only `git status` (finding 5) is already disclosed; nothing else changes. The root cause of

### 2.8 Batch B7: volatility, distribution and band forecasts (volatility_regimes-H1, -H3, forecast_science-H1, -H2, -H4, -H6)

Source: `out/B7/RESULTS_B7.md` (SHA-256 f6340941714ccfd7..., 153172 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (B7.6 logistic bug) and fix round 2 (adversarial: B7.6 label-closure fix, B7.5 phase robustness, B7.1 j1/j2 on the 2.3 windows); no verdict changed; B7.5-4h status stays passed but is labelled not robust across phases.

#### Summary (B7, verbatim)

- **B7.5-4h (conformal PID on the 4-hour 80% band; powered): registered status passed, but rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust).** At the evaluation phase fixed before the run (origins at 00, 04, ..., 20 UTC; logged now as D-B7-14) every condition holds: P(miss after miss) 0.219 / 0.209 (S1 / S2; 90% upper 0.236 / 0.226) against R53's 0.228 / 0.232; LR_ind p 0.0926 / 0.3993; coverage 0.795 / 0.798 with 90% CIs inside [78%, 82%]; interval score -0.0057 / -0.0037 relative to R53 (non-inferiority met); Holm-adjusted family p 0.0224; S3 on the passing side of every bound (P(m|m) 0.189, coverage 0.806). The same forecasts at the other three phases (S1 / S2): 01 UTC phase: P(m|m) 0.203 / 0.234, LR_ind p 0.8100 / <0.0001, fails S2: pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05; 02 UTC phase: P(m|m) 0.201 / 0.221, LR_ind p 0.4606 / 0.0066, fails S2: pmm_le_22, lr_ind_p_gt_05; 03 UTC phase: P(m|m) 0.185 / 0.231, LR_ind p 0.2277 / 0.0010, fails S2: pmm_le_22, lr_ind_p_gt_05. Pooled over all four phases (every hourly origin, lag 4 h) the PID's P(m|m) is 0.202 / 0.224 with LR_ind p 0.4385 / <0.0001 (R53 pooled 0.212 / 0.244; fails S2: pmm_le_22, lr_ind_p_gt_05). R53 itself is least clustered at the 00 UTC phase in S2 (P(m|m) by phase 00..03: 0.232, 0.259, 0.243, 0.245). The pass also rests on the scorecaster's use of the immediately preceding miss, which is legitimately known when the next band is issued: at the 00 UTC phase, one more hour of feedback delay gives P(m|m) 0.229 / 0.229 and LR_ind p 0.0075 / 0.0016 (fails S1: pmm_le_22, lr_ind_p_gt_05; S2: pmm_le_22, lr_ind_p_gt_05); without the scorecaster LR_ind p is 0.0090 / 0.0042 (fails S1: pmm_le_22, lr_ind_p_gt_05; S2: pmm_le_22, lr_ind_p_gt_05). The status stays 'passed' because the phase was fixed before the run and nothing is re-chosen after seeing outcomes; it is not presented as a robust pass. Consequence: a weight-0 band source only, to be scored in the forward vault at all four phases; no owner proposal rests on it (a restriction beyond 2.12 that only narrows the consequence; the cross-family Holm, 'pending D1, D11' when this was written, is now complete and not met: Holm over 18 = 0.4023, out/D11/RESULTS_D11.md).
- **B7.5 others fail:** the 1-hour PID lowers P(miss after miss) (0.214 / 0.238 vs R53 0.252 / 0.286) but LR_ind still rejects (p 0.0013 / <0.0001) and S2 is above 22%; the 1-day PID fails the coverage CI; the daily high-low ACI band does not beat k x sigma_HAR on the interval score.
- **B7.1 fails for every arm** (F-VOL; mag_1d_cal stays). The S1 leaders (equal-weight h, BOA i, HARQ c) do not hold in S2, where har5_cal_bc stays in the MCS and no arm gains 3%; GARCH and EGARCH, scored on RV5 as they are, under-predict it (fit-window mean(RV5)/mean(r^2) median 1.30); PBO at 7 days 0.85. j1 (cannot pass: it bundles the seen V0.06 candidates) gains 0.057 (1 day) and 0.099 (7 days) in S2 but not in S1; j2 does not beat j1. On PREREG 2.3's funding/premium/OI windows (S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08; fix round 2, D-B7-17) j2 also fails: S1 QLIKE gain vs har5_cal_bc j2 -0.021 vs j1 0.001 at 1 day and j2 -0.079 vs j1 0.045 at 7 days; 8 of 14 conditions not met (e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out).
- **B7.2 fails for every tail model** (the interim budget stays): several models have acceptable coverage in some cells, but no model's tick loss separates from both benchmarks (the MCS keeps the benchmarks in most cells) and the exceedance-rate CIs miss the margins in some cells.
- **B7.3 fails for every arm** (grading unchanged): mag_1d, mag_7d and mag_1d_cal have positive Brier skill against climatology in S1 and S2 (raw BSS 0.129..0.258, DM p < 0.05), but neither isotonic nor Platt recalibration brings MCB inside its 90% consistency band, and DSC falls by more than 5% in S1.
- **B7.4 fails** ((a) allhz FHS stays): no candidate keeps 80% coverage within 78-82% in every volatility tercile; the beta-transformed pool (iii) meets the combiner rule at 1 day but not the 1% non-inferiority margin at 7 days; (f) = (i) likewise.
- **B7.6 fails** (touch rule: reflection rule (labelled)): the allhz levels beat the reflection rule and the static frequency at most horizons, but their MCB is outside the band at the sub-day horizons in S1 and they do not beat the logistic benchmark at the sub-day horizons in S2; the logistic model does not win. Fix round 1 (D-B7-12) repaired the logistic fit and changed no verdict. Fix round 2 (D-B7-13) corrected the sub-day label closure of the logistic and reran B7.6: no verdict changed.
- Every B7 arm except B7.4-iii, B7.5-1h, B7.5-4h and the two B7.6 arms is descriptive-shadow in the power table (L.11), so even a pass would have created only a weight-0 source or shadow log.

#### Verdict (B7, verbatim)

Program error rates (D6.4, printed beside every family verdict): FDR 0.000, FWER 0.000 with Holm primary (D6.2); the tighter gate does not apply and no pass is descriptive-only. Family test: Holm (primary, D6.2), StepM reported as the cross-check.

| arm | hypothesis | family | power label (L.11) | verdict | why | consequence |
|---|---|---|---|---|---|---|
| B7.1-b | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 8 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-c | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 6 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-d | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-e | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 12 of 14 not met, e.g. S1_h1_gain_ge_3pct, S1_h1_seen_dm_t_ge_3.8, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_seen_dm_t_ge_3.8, S2_h1_mcs_in_ref_out | mag_1d_cal stays |
| B7.1-g | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-g2 | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-k | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-h | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 6 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-i | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 7 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct | mag_1d_cal stays |
| B7.1-j1 | volatility_regimes-H1 | F-VOL | cannot pass (report-only) | cannot pass (baseline of j2) | 5 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-j2 | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 14 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_j2_beats_j1 | mag_1d_cal stays |
| B7.2-t | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 43 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_tick_below_both, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-evt | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 44 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_kupiec, S1_h1_L0.025_lr_cc, S1_h1_L0.025_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-evt_hmm | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 44 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_tick_below_both, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-cqr | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 47 of 97 not met, e.g. S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin, S1_h1_R0.99_tick_below_both, S1_h1_R0.99_mcs_in_bench_out | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-qgbm | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 74 of 97 not met, e.g. S1_h1_L0.01_kupiec, S1_h1_L0.01_lr_cc, S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_kupiec | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.3-mag_1d-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_7d-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 4 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band, S2_dsc_not_lower_5pct | recorded; grading unchanged |
| B7.3-mag_7d-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d_cal-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d_cal-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.4-b | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 7 of 14 not met, e.g. S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-c | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 6 of 14 not met, e.g. S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_dm_vs_a_p_lt_.05, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-d | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-e | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_dm_vs_a_p_lt_.05, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-f | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82; combiner (i) rule: not met (2 of 6 not met, e.g. S2_h7_noninferior_1pct, S2_h7_better_than_median_member) | (a) allhz FHS band stays |
| B7.4-g | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 6 of 14 not met, e.g. S1_h1_mcs_in_a_out, S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-h | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 10 of 14 not met, e.g. S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_mcs_in_a_out | (a) allhz FHS band stays |
| B7.4-ii | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.4-iii | forecast_science-H2 | F-DIST | powered | fail | 1 of 6 not met, e.g. S2_h7_noninferior_1pct | (a) allhz FHS band stays |
| B7.4-iv | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.4-v | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.5-1h | forecast_science-H4 | F-DIST | powered | fail | 3 of 12 not met, e.g. S1_lr_ind_p_gt_.05, S2_pmm_le_22, S2_lr_ind_p_gt_.05 | recorded |
| B7.5-4h | forecast_science-H4 | F-DIST | powered | PASS at the pre-set 00 UTC phase only (not robust) | all conditions met at the pre-set phase; rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust) | weight-0 band source only, scored in the forward vault at all four 4-hour phases; no owner proposal rests on this result (not robust across phases: a restriction beyond 2.12 that only narrows the consequence) |
| B7.5-1d | forecast_science-H4 | F-DIST | descriptive-shadow | fail | 3 of 12 not met, e.g. S1_cov_ci_in_78_82, S2_pmm_ci_hi_le_25, S2_cov_ci_in_78_82 | recorded |
| B7.5-daily-hl | forecast_science-H4 | F-DIST | descriptive-shadow | fail | 4 of 12 not met, e.g. S1_is_better_than_kHAR, S1_is_better_than_kEWMA, S2_is_better_than_kHAR, year2018_cov_err_le_2pts | recorded |
| B7.6-allhz | forecast_science-H6 | F-DIST | powered | fail | 23 of 72 not met, e.g. S1_h60_mcb_in_band, S2_h60_bss_vs_logit_pos_dm, S1_h120_mcb_in_band, S2_h120_bss_vs_logit_pos_dm, S2_h120_mcb_in_band, S1_h240_mcb_in_band | see the touch rule |
| B7.6-logistic | forecast_science-H6 | F-DIST | powered | fail | 35 of 36 not met, e.g. S1_h60_brier_below_allhz_dm, S1_h60_mcb_in_band, S2_h60_brier_below_allhz_dm, S2_h60_mcb_in_band, S1_h120_brier_below_allhz_dm, S1_h120_mcb_in_band | see the touch rule |

**Touch rule for fill accounting (B7.6):** reflection rule (labelled).

**Cross-family Holm on proposals (2.8 (i)).** Of B7, only B7.5-1h and B7.5-4h stay on the proposal list after L.11; D1.1 (11 cells) and D11.4 (5 arms) have not run, so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p). Update (D11 fix round 1, 2026-12-22): D1.1 and D11.4 have since run; the complete Holm over the 18 arms (out/D11/D11.json, cross_family) gives B7.5-1h 1.0000 and B7.5-4h 0.4023, so neither is met; the cross-family column below is updated.

| arm | family-adjusted p (max over S1, S2) | Bonferroni x 18 | Holm within the 2 | cross-family | arm passed |
|---|---|---|---|---|---|
| B7.5-1h | 0.1502 | 1.0000 | 0.1502 | not met | no |
| B7.5-4h | 0.0224 | 0.4023 | 0.0447 | not met (complete Holm over 18: 0.4023; out/D11/RESULTS_D11.md) | yes |

B7.5-4h stays on the list with its registered (00 UTC phase) p, but whatever D1 and D11 give, no owner proposal will rest on it: its rule holds at 1 of 4 equally valid evaluation phases of the same forecasts and fails pooled (fix round 2, D-B7-14). A live band change would need the forward vault scored at every phase.

#### Verification log (B7, verbatim)

| # | severity | issue | outcome | where |
|---|---|---|---|---|
| 1 | serious | B7.5-4h passes only at the 00 UTC evaluation phase, a choice not in PREREG and not logged; fails at the other phases and pooled; rests on the scorecaster with zero-slack feedback. | Accepted. Logged as D-B7-14 (fixed in the code before the run). All four phases and the pooled lag-4 statistic are printed beside the pass (B7.5 section). Rule met by phase: 00 yes, 01 no, 02 no, 03 no; pooled no. Relabelled: 'rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust)'; the summary and verdict table state it, and that the scorecaster's use of the immediately preceding miss drives it (00 UTC phase, S1 / S2 LR_ind p: one more hour of delay 0.0075 / 0.0016; no scorecaster 0.0090 / 0.0042). Registered status kept (nothing re-chosen); consequence narrowed: weight-0 source scored at every phase in the vault, no owner proposal rests on it. | Summary, Verdict, B7.5, D-B7-14 |
| 2 | minor | B7.5 S1 drops origins where the tercile band is NaN (common-origin mask) without saying so. | Accepted. Rule stated (D-B7-15); each band also scored on its own origins. 4 h PID S1 on own origins: P(m|m) 0.2187 (CP upper 0.235), LR_ind p 0.1093, coverage 0.7950 [0.7896, 0.8004], IS vs R53 -0.0057 (registered: 0.2190, 0.0926). No verdict changes. | B7.5, D-B7-15 |
| 3 | minor | B7.6 sub-day logistic closure on day-floored origins let a refit train on outcomes closing up to h hours after it. | Accepted (bug). Closure now origin time + h <= refit time; 19680 training rows (summed over sides, horizons and refits) are no longer used; their outcomes closed up to 11.0 h after the refit. Both B7.6 arms rerun and counted (D-B7-13). Verdicts: B7.6-allhz failed, B7.6-logistic failed; touch rule reflection rule (labelled) (unchanged). | Fix round 2, B7.6, D-B7-13 |
| 4 | minor | j1 / j2 windows differ from the 2.3 funding/premium/OI windows; not logged; inconsistent with B7.2's CQR funding sub-arm. | Accepted. Logged as D-B7-17; j1 / j2 re-evaluated on the 2.3 windows (counted). j2: fail (8 of 14 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1); verdict unchanged. | B7.1, D-B7-17 |
| 5 | minor | CORP MCB consistency bands assume independent outcomes; anti-conservative with nested, overlapping events. | Accepted. Assumption stated (D-B7-18, B7.3 and B7.6 sections); a dependence-preserving (block-resampled) band printed beside the pre-set band for B7.6, which still decides (60 min: block band 0.000009 vs MCB 0.000357; 120 min: block band 0.000010 vs MCB 0.000329; 240 min: block band 0.000012 vs MCB 0.000362). No verdict rests on the MCB band alone: every B7.3 and B7.6 arm also fails a condition that does not involve it, so none changes. | B7.3, B7.6, D-B7-18 |
| 6 | minor | B7.5-1h / 4h / 1d trial records have sr None (2.9 needs a t or Sharpe). | Accepted. sr = the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins (1h 13.09; 4h 2.81; 1d 6.04); recorded on counted fix-round-2 records, the old rows archived (D-B7-16). | Trial records, D-B7-16 |
| 7 | minor | Two interpretations not logged: the PID scorecaster's sigma is 100 x the hourly EWMA sigma; B7.4 fits from 2014 while its data line says 2016. | Accepted. Logged as D-B7-19 and D-B7-20. Not rerun: the scorecaster input is the band's own scale (a model-input choice fixed before the run), and B7.4 is scored from 2018 with every candidate's worst S2 1-day volatility tercile outside [0.78, 0.82] (b 0.856, c 0.756, d 0.747, e 0.881, f 0.841, g 0.701, h 0.760). | D-B7-19, D-B7-20 |

#### Family tests (B7, verbatim)

F-DIST Holm (primary, D6.2) over the 26 hypotheses with a pass rule (B7.4-f enters twice: candidate rule and combiner (i) rule; the combiner rules name S2 only):

| member | p S1 | Holm S1 | p S2 | Holm S2 |
|---|---|---|---|---|
| B7.2-t | 1.0000 | 1.0000 | 0.9954 | 1.0000 |
| B7.2-evt | 1.0000 | 1.0000 | 0.9939 | 1.0000 |
| B7.2-evt_hmm | 1.0000 | 1.0000 | 0.9941 | 1.0000 |
| B7.2-qgbm | 1.0000 | 1.0000 | 0.9919 | 1.0000 |
| B7.2-cqr | 0.9808 | 1.0000 | 0.9981 | 1.0000 |
| B7.3-mag_1d-isotonic | 0.0002 | 0.0047 | <0.0001 | 0.0017 |
| B7.3-mag_1d-platt | 0.0001 | 0.0033 | <0.0001 | 0.0017 |
| B7.3-mag_7d-isotonic | 0.0113 | 0.1805 | <0.0001 | 0.0018 |
| B7.3-mag_7d-platt | 0.0070 | 0.1186 | <0.0001 | 0.0018 |
| B7.3-mag_1d_cal-isotonic | 0.0001 | 0.0033 | <0.0001 | <0.0001 |
| B7.3-mag_1d_cal-platt | <0.0001 | 0.0018 | <0.0001 | <0.0001 |
| B7.4-b | 0.6810 | 1.0000 | 0.0035 | 0.0602 |
| B7.4-c | 0.6408 | 1.0000 | 0.0664 | 0.9298 |
| B7.4-d | 0.0254 | 0.3816 | 0.0073 | 0.1169 |
| B7.4-e | 0.0426 | 0.5969 | 0.2309 | 1.0000 |
| B7.4-f | 0.0002 | 0.0047 | 0.0004 | 0.0080 |
| B7.4-g | 0.1701 | 1.0000 | 0.0002 | 0.0037 |
| B7.4-h | 0.9754 | 1.0000 | 0.8007 | 1.0000 |
| B7.4-f|comb | n/a | n/a | 0.1776 | 1.0000 |
| B7.4-iii|comb | n/a | n/a | 0.2668 | 1.0000 |
| B7.5-1h | 0.0005 | 0.0095 | 0.0100 | 0.1502 |
| B7.5-4h | 0.0012 | 0.0224 | 0.0005 | 0.0090 |
| B7.5-1d | 0.0618 | 0.8029 | 0.1333 | 1.0000 |
| B7.5-daily-hl | 0.9872 | 1.0000 | 0.8291 | 1.0000 |
| B7.6-allhz | 0.9043 | 1.0000 | 0.9984 | 1.0000 |
| B7.6-logistic | 1.0000 | 1.0000 | 0.9994 | 1.0000 |

StepM cross-check (one daily loss-differential series per member: B7.1 QLIKE vs the reference at 1 and 7 days; B7.2 summed 1-day tick loss vs Gaussian; B7.3 Brier vs climatology; B7.4 1-day CRPS vs (a); B7.5 interval score vs R53 (daily: vs kHAR); B7.6 1-day Brier vs reflection (allhz) and vs allhz (logistic)); StepM-adjusted p:

- F-VOL_S1 (1460 days): b_h1 1.0000, c_h1 0.0480, d_h1 0.8120, e_h1 0.2280, g_h1 1.0000, g2_h1 1.0000, k_h1 1.0000, h_h1 0.1295, i_h1 0.0805, j2_h1 1.0000, b_h7 1.0000, c_h7 0.0355, d_h7 0.1295, e_h7 0.7330, g_h7 1.0000, g2_h7 1.0000, k_h7 1.0000, h_h7 0.2300, i_h7 0.1295, j2_h7 1.0000
- F-DIST_S1 (1461 days): B7.2-t 1.0000, B7.2-evt 1.0000, B7.2-evt_hmm 1.0000, B7.2-cqr 0.2005, B7.2-qgbm 1.0000, B7.3-mag_1d-isotonic 0.0040, B7.3-mag_1d-platt 0.0025, B7.3-mag_7d-isotonic 0.0840, B7.3-mag_7d-platt 0.0470, B7.3-mag_1d_cal-isotonic 0.0025, B7.3-mag_1d_cal-platt 0.0025, B7.4-b 0.2785, B7.4-c 0.2005, B7.4-d 0.1390, B7.4-e 0.0805, B7.4-f 0.0010, B7.4-g 0.5590, B7.4-h 0.5590, B7.4-ii 0.0015, B7.4-iii 0.1045, B7.4-iv 0.0010, B7.4-v 0.0470, B7.5-1h 0.0015, B7.5-4h 0.2005, B7.5-1d <0.0001, B7.5-daily-hl 0.9995, B7.6-allhz 0.1340, B7.6-logistic 1.0000
- F-VOL_S2 (1437 days): b_h1 0.9990, c_h1 0.9910, d_h1 0.9995, e_h1 0.9965, g_h1 1.0000, g2_h1 1.0000, k_h1 1.0000, h_h1 0.9995, i_h1 0.9995, j2_h1 0.0055, b_h7 0.3035, c_h7 0.9995, d_h7 0.9980, e_h7 0.9995, g_h7 0.9995, g2_h7 1.0000, k_h7 1.0000, h_h7 0.9995, i_h7 0.9995, j2_h7 0.7015
- F-DIST_S2 (1438 days): B7.2-t 0.9085, B7.2-evt 0.8785, B7.2-evt_hmm 0.8995, B7.2-cqr 0.8705, B7.2-qgbm 1.0000, B7.3-mag_1d-isotonic <0.0001, B7.3-mag_1d-platt <0.0001, B7.3-mag_7d-isotonic <0.0001, B7.3-mag_7d-platt <0.0001, B7.3-mag_1d_cal-isotonic <0.0001, B7.3-mag_1d_cal-platt <0.0001, B7.4-b 0.0055, B7.4-c 0.0275, B7.4-d 0.0090, B7.4-e 0.0710, B7.4-f <0.0001, B7.4-g 0.0095, B7.4-h 0.9085, B7.4-ii <0.0001, B7.4-iii <0.0001, B7.4-iv <0.0001, B7.4-v 0.0250, B7.5-1h <0.0001, B7.5-4h 0.0305, B7.5-1d <0.0001, B7.5-daily-hl 0.9975, B7.6-allhz <0.0001, B7.6-logistic 1.0000

Deflated Sharpe of the loss-differential series (reported; not a bar for forecast arms): F-VOL:b: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:c: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:d: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:e: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:g: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:g2: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:k: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:h: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:i: DSR 0.000 (N 36, var_sr 0.01165); F-DIST:b: DSR 0.278 (N 65, var_sr 0.00313); F-DIST:c: DSR 0.027 (N 65, var_sr 0.00313); F-DIST:d: DSR 0.134 (N 65, var_sr 0.00313); F-DIST:e: DSR 0.013 (N 65, var_sr 0.00313); F-DIST:f: DSR 0.967 (N 65, var_sr 0.00313); F-DIST:g: DSR 0.084 (N 65, var_sr 0.00313); F-DIST:h: DSR 0.000 (N 65, var_sr 0.00313); F-DIST:ii: DSR 0.968 (N 65, var_sr 0.00313); F-DIST:iii: DSR 0.954 (N 65, var_sr 0.00313); F-DIST:iv: DSR 0.967 (N 65, var_sr 0.00313); F-DIST:v: DSR 0.064 (N 65, var_sr 0.00313).

#### Deviations of B7 (index: id and first words; full text under "Deviations" in `out/B7/RESULTS_B7.md`)

- D-B7-1 B7.2 CQR levels. The entry lists 5%, 10%, 90%, 95% quantile regressions, but its pass rule scores VaR at 99% and 97.5% for both tails; those levels cannot be scored from ...
- D-B7-2 B7.2 tests at h > 1. Overlapping h-day windows make hits dependent by construction, so the Kupiec, Christoffersen and Acerbi-Szekely tests at 5 and 7 days use ...
- D-B7-3 Corrected CORP. lib_stats.corp runs PAV over the forecasts in sorted order without pooling ties, so its recalibrated forecast is not a function of p (it matters for ...
- D-B7-4 B7.5 1-day band. rangemodel defines R53 and the tercile band for 1 and 4 hours only. The bot's 1-day band in this entry is the same recipe at 24 hours on the hourly ...
- D-B7-5 Unstated model settings fixed before the run (no search): every walk-forward model refits on the reference's schedule (90 rows, from 730; tail and quantile models from ...
- D-B7-6 The Acerbi-Szekely p-values simulate each origin's tail beyond VaR as an exponential excess matched to the arm's VaR and ES, not the arm's full predictive tail. This ...
- D-B7-7 F-VOL spans batches. B7.1's family condition is decided now only where the bounds agree (Bonferroni over the 33 planned F-VOL arms met = met; Holm among B7.1's 10 ...
- D-B7-8 Stricter readings (as D-L10): B7.1, B7.4 and B7.6 conditions must hold at every horizon they name; B7.2 needs Kupiec, LR_ind and LR_cc and the tick-loss MCS with both ...
- D-B7-9 Daily closes. All daily returns use the engine close (2.2). The B7.1 GARCH arms and the Garman-Klass range use the RV5 day (UTC minutes 00:00..23:59; close = the last ...
- D-B7-11 Failed first launch. The first registered launch (39 arms registered at 23:22:35 UTC, kind test) failed before producing any result: the B7.4/B7.6 worker task could not ...
- D-B7-12 Logistic touch fit (bug found after the run; fixed and rerun in fix round 1). The walk-forward logistic of B7.6 used an unsafeguarded Newton iteration; at the 1, 2 and 3 ...
- D-B7-10 Download cache and data: no download was needed (Binance BTCUSDT minutes are in alt_day). CEX.IO spreads for B7.6 come from alt_day where available (2024-09-30 on), else ...
- D-B7-13 B7.6 sub-day label closure (bug found by the verifier; fixed and rerun in fix round 2). wf_logit_warm applied lib.closed_pairs to day-floored hourly origins with H = ...
- D-B7-14 B7.5 4-hour evaluation phase (interpretation fixed in the code before the run, logged now). PREREG names no evaluation grid for the 4-hour band; the registered ...
- D-B7-15 B7.5 common origins (interpretation fixed in the code before the run, logged now). An origin is scored only where all four bands (R53, tercile, ACI, PID) exist, so the ...
- D-B7-16 B7.5 primary statistic in the register (2.9). The registered rows of B7.5-1h, 4h and 1d had sr = None. sr is now the S2 DM-HLN t of the per-origin interval-score ...
- D-B7-17 B7.1 j1 / j2 windows. The registered run scored j1 / j2 on S1 = 2020-09-01..2021-12-31 and S2 = 2022-01-01..2025-12-08 (reading the entry's 'evaluated from 2020-09 only' ...
- D-B7-18 CORP consistency bands assume independence. The MCB band of corp_pooled (B7.3, B7.6) resamples every outcome as an independent Bernoulli(p). B7.6 has 6 nested level ...
- D-B7-19 PID scorecaster sigma (interpretation fixed before the run, logged now). PREREG's scorecaster is 'a linear model of the next nonconformity score on sigma-hat, the last 3 ...
- D-B7-20 B7.4 fit start. B7.4's data line says Bitstamp 2016-2025-12-08; the B7.4 quantile and FHS members fit on rows from 2014-01-01 (shared inputs with B7.2, whose data line ...

### 2.9 Batch B8: HAR add-ons from data on disk (onchain_valuation-H13V, seasonality_calendar-H4, -H16V, books_crypto-H13V)

Source: `out/B8/RESULTS_B8.md` (SHA-256 ed175722be490f09..., 55876 bytes; cites the PREREG hash: full). Verification-log outcome: 3 minor; guard relabelled not run (gated), B8.3 alternative reading stated and not adopted; no verdict changed.

#### Summary (B8, verbatim)

- Passed: none. Pending the rest of F-VOL (B9): none. Every other arm failed (or, for the event guard, did not run).
- **B8.1**: txtfr failed; exflow failed; adract failed; hash failed; fee failed.
- **B8.2**: cpi failed; fomc failed; fomc_next failed; guard not run (gated).
- **B8.3**: holiday failed; dst failed.
- **B8.4**: premium failed; discount failed; intraday-1h failed; intraday-6h failed; tail failed.

#### Verdict (B8, verbatim)

| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | family condition | S3 | consequence |
|---|---|---|---|---|---|---|---|---|---|
| B8.1-txtfr | onchain_valuation-H13V | F-VOL | descriptive-shadow | 0.111 | **failed** | own rule not met: A_holm5_p_lt_.05, A_seen_dm_t_ge_3.8, B_holm5_p_lt_.05, B_seen_dm_t_ge_3.8, C_holm5_p_lt_.05, C_seen_dm_t_ge_3.8 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.1-exflow | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.1-adract | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.1-hash | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.1-fee | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.2-cpi | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.2-fomc | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S2_p_lt_.05/3, S2_gain_pos | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.2-fomc_next | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3, S2_gain_pos | not met | not reached (rule not met); S3 sign same | recorded |
| B8.2-guard | seasonality_calendar-H4 | F-SLEEVE | descriptive-shadow | 0.000 | **not run (gated)** | not run (gated): no B8.2 dummy met its own rule, and PREREG B8.2 runs the guard only if a dummy passes; trial register: archived with the reason (not counted in N) | - | - | recorded |
| B8.3-holiday | seasonality_calendar-H16V | F-VOL | powered | 0.972 | **failed** | own rule not met: pre_gain_pos | pending B9 | not reached (rule not met); S3 sign same | recorded |
| B8.3-dst | seasonality_calendar-H16V | F-VOL | powered | 0.967 | **failed** | own rule not met: post_p_lt_.05/2, pre_gain_pos | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-premium | books_crypto-H13V | F-VOL | powered | 0.748 | **failed** | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-discount | books_crypto-H13V | F-VOL | powered | 0.748 | **failed** | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.4-intraday-1h | books_crypto-H13V | F-VOL | powered | 0.979 | **failed** | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, H2_holm2_p_lt_.05, H2_gain_pos, pool_gain_gt_placebo_q95 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.4-intraday-6h | books_crypto-H13V | F-VOL | powered | 0.979 | **failed** | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, pool_gain_gt_placebo_q95 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-tail | books_crypto-H13V | F-CRASH | descriptive-shadow | 0.035 | **failed** | own rule not met: ci95_excludes_1 | not met | S3 kill not applicable (no discount day in S3) | recorded |

#### Family tests (B8, verbatim)

**F-VOL** (Holm primary, D6.2; members run so far: 24 = B7.1's 10 passable arms + B8's 14; B9 not run). An arm's family p is the largest one-sided p over the cells its pass needs (D-B8-12).

| arm | family p | cells | Bonferroni x 33 | Holm over the arms run so far | status |
|---|---|---|---|---|---|
| B8.1-txtfr | 0.9301 | A 0.8462, B 0.8905, C 0.9301 | 1.0000 | 1.0000 | not met |
| B8.1-exflow | 0.1041 | A 0.1041, B 0.1011, C 0.0430 | 1.0000 | 1.0000 | not met |
| B8.1-adract | 0.7281 | A 0.7281, B 0.0454, C 0.5227 | 1.0000 | 1.0000 | not met |
| B8.1-hash | 0.5793 | A 0.2325, B 0.5793, C 0.0840 | 1.0000 | 1.0000 | not met |
| B8.1-fee | 0.9047 | A 0.2325, B 0.9047, C 0.7465 | 1.0000 | 1.0000 | not met |
| B8.2-cpi | 0.9918 | S1 0.9918, S2 0.0666 | 1.0000 | 1.0000 | not met |
| B8.2-fomc | 0.6593 | S1 0.3668, S2 0.6593 | 1.0000 | 1.0000 | not met |
| B8.2-fomc_next | 0.9580 | S1 0.9317, S2 0.9580 | 1.0000 | 1.0000 | not met |
| B8.3-holiday | 0.0016 | post 0.0016 | 0.0515 | 0.0374 | pending B9 |
| B8.3-dst | 0.5740 | post 0.5740 | 1.0000 | 1.0000 | not met |
| B8.4-premium | 0.3017 | P1 0.6085, P2 0.0071, P3 0.3017 | 1.0000 | 1.0000 | not met |
| B8.4-discount | 0.6559 | P1 0.4184, P2 0.6559, P3 0.9521 | 1.0000 | 1.0000 | not met |
| B8.4-intraday-1h | 0.7881 | H1 0.7881, H2 0.5417 | 1.0000 | 1.0000 | not met |
| B8.4-intraday-6h | 0.5395 | H1 0.5395, H2 0.0127 | 1.0000 | 1.0000 | not met |

B7.1 members at their recorded p (max of S1, S2; out/B7/B7.json): B7.1-b 0.9598, B7.1-c 0.8842, B7.1-d 0.8986, B7.1-e 0.9666, B7.1-g 1.0000, B7.1-g2 1.0000, B7.1-k 1.0000, B7.1-h 0.9993, B7.1-i 0.9986, B7.1-j2 0.8449.

StepM cross-check, S1 (F-VOL window; daily loss differentials, hourly arms as daily means; 1461 days; 5,000 draws; mean block 10.0): B8.1-txtfr t -1.01 p_adj 0.9944, B8.1-exflow t 1.01 p_adj 0.8730, B8.1-adract t -0.66 p_adj 0.9926, B8.1-hash t 0.64 p_adj 0.9590, B8.1-fee t 0.66 p_adj 0.9590, B8.2-cpi t -2.65 p_adj 0.9988, B8.2-fomc t 0.34 p_adj 0.9710, B8.2-fomc_next t -1.47 p_adj 0.9944, B8.3-holiday t 0.09 p_adj 0.9716, B8.4-premium t 2.37 p_adj 0.0956, B8.4-discount t 0.78 p_adj 0.9460, B8.3-dst t -2.27 p_adj 0.9988, B8.4-intraday-1h t -0.86 p_adj 0.9944, B8.4-intraday-6h t -0.10 p_adj 0.9716.

StepM cross-check, S2 (F-VOL window; daily loss differentials, hourly arms as daily means; 1438 days; 5,000 draws; mean block 10.0): B8.1-txtfr t -1.14 p_adj 1.0000, B8.1-exflow t 1.78 p_adj 0.3216, B8.1-adract t 1.58 p_adj 0.4156, B8.1-hash t 0.14 p_adj 0.9934, B8.1-fee t -0.70 p_adj 0.9994, B8.2-cpi t 1.45 p_adj 0.4754, B8.2-fomc t -0.41 p_adj 0.9970, B8.2-fomc_next t -1.88 p_adj 1.0000, B8.3-holiday t 2.92 p_adj 0.0278, B8.4-premium t 2.38 p_adj 0.1080, B8.4-discount t -1.67 p_adj 1.0000, B8.3-dst t -0.01 p_adj 0.9952, B8.4-intraday-1h t -0.10 p_adj 0.9952, B8.4-intraday-6h t 2.24 p_adj 0.1330.

DSR (reported, no bar; S2 daily loss differential): B8.1-txtfr 0.000, B8.1-exflow 0.015, B8.1-adract 0.056, B8.1-hash 0.000, B8.1-fee 0.000, B8.2-cpi 0.006, B8.2-fomc 0.000, B8.2-fomc_next 0.000, B8.3-holiday 0.275, B8.4-premium 0.065, B8.4-discount 0.000, B8.3-dst 0.000, B8.4-intraday-1h 0.000, B8.4-intraday-6h 0.172 (N 45).

**F-CRASH (B8.4-tail)**: Holm over the 15 ratio/slope members (B1/B2 at their recorded p): 1.0000; over all 23 F-CRASH arms: 1.0000; status not met.

**F-SLEEVE (B8.2-guard)**: not run (gated): no dummy met its rule.

#### Verification log (B8, verbatim)

| # | severity | issue | outcome | where |
|---|---|---|---|---|
| 1 | minor | The event guard (B8.2-guard) was labelled 'failed' in the Summary and Verdict table (verdict text 'not run ... gated; counted'), although it never ran: the trial register has it archived, and PREREG B8.2 runs it only if a dummy passes. | Accepted. B8.json verdicts['B8.2-guard'] relabelled 'not run (gated)' (registered label 'failed' kept beside as status_registered_run); the Summary, Verdict table and F-SLEEVE line now read 'not run (gated)', and the text says archived, not counted in N. The register already had the guard's 'archived' line (after 'registered') and was not changed. Nothing rerun. | Summary, Verdict, Fix round 1 |
| 2 | minor | B8.3-holiday's near-miss fail depends on reading 'with the same sign before' as the sign of the QLIKE gain; under the matched-date contrast the pre sign agrees and the own rule would be met. | Accepted as a reporting point; verdict unchanged (the verifier agrees). The registered reading was fixed before the run (D-B8-8, docstring, code SHA 51db1256e58b) and stands: pre gain -0.00010 (DM -0.15), own factor -7.68e-05, from 2017-12-31 -0.00013 (DM -0.19): negative under every start and factor. The alternative (contrast pre -0.1663, SE 0.1539; post -0.5875) is now stated in the near-miss note and in Fix round 1, with what it would have led to (specification curve, family pending B9; at most 'ran'), and is not adopted: PREREG ties the sign to the DM-tested effect, the contrast is listed under Metric only, and choosing the reading after seeing which one advances the arm would be tuning on outcomes (2.12). No specification curve was run for it. | Reading (B8.3), Fix round 1, D-B8-8 |
| 3 | minor | Window starts differ by one origin: B8.1 A and B8.4 P1 include the first forecast origin 2017-12-31 (n 1734 and 730 at 1 day), while B8.2 S1 and B8.3 pre start at 2018-01-01, the start PREREG 2.5 gives for F-VOL scoring. | Accepted, report only (as the verifier advised); logged as D-B8-20. The registered cells stand; the 2.5-consistent cells (B8.1 A, B8.4 P1, both horizons) and the first-origin cells (B8.2 S1, B8.3 pre) are printed in Fix round 1 from forecasts that reproduce the registered cells exactly (max abs difference 0.0000). Own-rule changes: none; the largest change of a raw p between the two conventions is 0.0185 (B8.4-premium P1 at 7 days, p 0.6085 to 0.5900), of a Holm-adjusted p 0.0040 (B8.1-exflow A at 1 day, Holm p 0.5205 to 0.5165). | Fix round 1, D-B8-20, B8.1, B8.4 |

#### Deviations of B8 (index: id and first words; full text under "Deviations" in `out/B8/RESULTS_B8.md`)

- D-B8-1 USDT price convention. PREREG writes the implied USDT/USD rate as Binance BTCUSDT / Bitstamp BTCUSD, but names the terms by the price of USDT in USD (premium = USDT ...
- D-B8-2 Inputs that do not exist. 2.7's rule (an input that does not exist on a day is 0) is applied to the add-ons: the basis terms are 0 before 2017-08-17 and after a data gap ...
- D-B8-3 One Duan factor per refit (the reference's). The shared design asks for 'the same walk-forward Duan correction as the reference ... so a gain is never the bias ...
- D-B8-4 Calendar dummies. Dummies refer to the target day (t + 1), as magnitude's weekend and Monday terms (known in advance). Only scheduled CPI and FOMC dates of app/macro.py ...
- D-B8-5 B8.2 horizon and windows. B8.2 is evaluated at 1 day only (its DM HAC lag 5 is the 1-day lag). 'p < 0.05/3 with the same sign in S1 and S2' is read as p < 0.05/3 and a ...
- D-B8-6 NYSE closures. Holidays are generated by rule and the two published unscheduled closures (2018-12-05, 2025-01-09, national days of mourning, announced days ahead) are ...
- D-B8-7 Hourly models. PREREG names 'the UTC hour-of-day intraday model' (B8.3) and 'intraday HAR-RV' (B8.4) without a specification. Fixed here: hourly RV = squared 5-minute ...
- D-B8-8 B8.3 effect and placebos. The 'real effect' compared with the placebos is the relative QLIKE gain in the post-November-2021 sample. Pseudo-holidays: each closure ...
- D-B8-9 B8.4 daily horizons. The arms name next-1-day and next-7-day RV; as in D-B7-8 every named horizon must meet the condition: a sub-period counts if at both horizons the ...
- D-B8-10 B8.4 intraday. 'p < 0.05 after Holm over the 2 horizons, same sign in 2017-2021 and 2022-2025-12-08' is read as Holm-adjusted p < 0.05 and a positive gain in each half ...
- D-B8-11 B8.4 tail. Event: the engine close 7 days later below 85% of the engine close on the condition day. Base rate: the expanding, label-closed event share over origins from ...
- D-B8-12 Family tests. Holm primary (D6.2), StepM cross-check. An arm's family p = the largest one-sided p over its required cells (second smallest for 2 of 3). F-VOL is complete ...
- D-B8-13 DSR. DSR is printed for the F-VOL arms (N = 33 planned + 8 earlier + 2 + 2 BACKFILL magnitude lines = 45; var_sr across B8's arms, floored at 1/n); it is not a bar for ...
- D-B8-14 Survivor checks. 2.11 (a) and (d) run only for arms whose own rule is met (kill-only). B8.1 and B8.4 daily: the add-on circularly shifted by 30-365 days (200 draws); ...
- D-B8-15 S3. S3 gains are computed for every arm (descriptive; the kill applies only to candidates); one vault_open trial (vault_2025) is counted. B8.1's S3 is the Coin Metrics ...
- D-B8-16 lib_stats.spa at T = 0. lib_stats.spa returns p = mean(T* > T) with a strict inequality, so a single clearly worse member (T = 0) gets p = 0 instead of 1. B8 sets p = 1 ...
- D-B8-17 Event guard. The guard replays the frozen harvest arithmetic (lib_engine.harvest_sleeve) on the engine's 5-minute bars with batch L's benchmark settings (1,000 USD, 0% ...
- D-B8-19 Coin Metrics lag. At origin t (the end of day t) the B8.1 add-ons use Coin Metrics day t - 1 (lib.cm(lag_days=1) read on the origin's row, as B7's j1 did): a Coin ...
- D-B8-18 First forecast. The reference needs 730 rows from 2016-01-01, so every daily and hourly arm is scored from about 2018-01-01 even where a window starts earlier (B8.1 A ...
- D-B8-20 Window start by one origin (fix round 1). har5_cal_bc's first daily forecast origin is 2017-12-31 (target day 2018-01-01). Windows whose stated start is earlier (B8.1 A ...

### 2.10 Batch B9: HAR add-ons from new public downloads (microstructure_orderflow-H11V, sentiment_attention_news-H1, forward_data_plan-H2)

Source: `out/B9/RESULTS_B9.md` (SHA-256 881e9d2d9406151c..., 60654 bytes; cites the PREREG hash: full). Verification-log outcome: 4 minor; B9.1-s2 relabelled not run (gated by stage 1); no verdict or registered number changed.

#### Summary (B9, verbatim)

- Passed: none. Failed: the other 7 arms. B9.1-s2 was not run (gated by stage 1; recorded as not run, PREREG 2.12).
- **B9.1**: s1-logloss failed; s1-qlike failed; s2 not run (gated by stage 1).
- **B9.2**: linear failed; gbm failed.
- **B9.3**: 1 failed; 2 failed; 3 failed.
- F-VOL is complete with B9: Holm over its 32 passable members; B9 arms with adjusted p < 0.05: none; earlier members below 0.05: B8.3-holiday (each failed its own rule in its batch, so no verdict changes).

#### Verdict (B9, verbatim)

| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | F-VOL Holm | S3 | consequence |
|---|---|---|---|---|---|---|---|---|---|
| B9.1-s1-logloss | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.001 | **failed** | own rule not met: H1_gain_ge_0.01, H1_holm2_p_lt_.05, H2_gain_ge_0.01, H2_holm2_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.1-s1-qlike | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.417 | **failed** | own rule not met: H1_gain_ge_0.02, H1_holm2_p_lt_.05, H2_gain_ge_0.02, H2_holm2_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.1-s2 | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.000 | **not run (gated by stage 1)** | not run (gated by stage 1): neither stage-1 arm met its rule, and PREREG B9.1 runs stage 2 only after a stage-1 pass (both stage-1 arms, D-L10); the 1-minute klines were not downloaded; trial register: archived with the reason | not run (p = 1) | - | recorded |
| B9.2-linear | sentiment_attention_news-H1 | F-VOL | descriptive-shadow | 0.000 | **failed** | own rule not met: S1_h1_dm_ge_2, S1_h1_gain_ge_.02, S2_h1_dm_ge_2, S2_h1_gain_ge_.02, S1_h7_dm_ge_2, S2_h7_dm_ge_2, S2_h7_gain_ge_.02 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.2-gbm | sentiment_attention_news-H12V (merged) | F-VOL | descriptive-shadow | 0.000 | **failed** | own rule not met: S1_h1_vs_gbm0_dm_ge_2, S1_h1_vs_har_dm_ge_2, S2_h1_vs_gbm0_dm_ge_2, S2_h1_vs_har_dm_ge_2, S1_h7_vs_gbm0_dm_ge_2, S1_h7_vs_har_dm_ge_2, S2_h7_vs_gbm0_dm_ge_2, S2_h7_vs_har_dm_ge_2 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.3-1 | forward_data_plan-H2 | F-VOL | descriptive-shadow | 0.302 | **failed** | own rule not met: S1_qlike_gain_ge_.03, S1_qlike_dm_t_ge_3.8, S1_is_gain_ge_.03, S1_is_dm_t_ge_3.8_powerworld, S2_qlike_gain_ge_.03, S2_is_gain_ge_.03, S2_is_dm_t_ge_3.8_powerworld | not met | not reached (rule not met); S3 sign same | recorded; DVOL stays a crash-monitor input only |
| B9.3-2 | forward_data_plan-H2 | F-VOL | descriptive-shadow (a priori, 2.12) | 0.000 | **failed** | own rule not met: S1_h1_gain_ge_.02, S1_h1_p_lt_.05, S1_h7_gain_ge_.02, S1_h7_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded; DVOL stays a crash-monitor input only |
| B9.3-3 | forward_data_plan-H2 | F-VOL | powered | 0.995 | **failed** | own rule not met: S1_crps_vs_har_p_lt_.05, S1_crps_vs_dvol_p_lt_.05, S1_is80_vs_har_p_lt_.05, S1_is80_vs_dvol_p_lt_.05, S2_crps_vs_har_p_lt_.05, S2_crps_vs_dvol_p_lt_.05, S2_is80_vs_har_p_lt_.05, S2_is80_vs_dvol_p_lt_.05 | not met | not reached (rule not met); S3 sign not the same | recorded; DVOL stays a crash-monitor input only |

#### Family tests (B9, verbatim)

**F-VOL, complete** (Holm primary, D6.2; 32 passable members = B7.1's 10 + B8's 14 + B9's 8; D-B9-11). An arm's family p is the largest one-sided p over the cells its pass needs.

| arm | family p | cells | Bonferroni x 33 | Holm over F-VOL | status |
|---|---|---|---|---|---|
| B9.1-s1-logloss | 0.6076 | H1 0.5322, H2 0.6076 | 1.0000 | 1.0000 | not met |
| B9.1-s1-qlike | 0.5146 | H1 0.5146, H2 0.1206 | 1.0000 | 1.0000 | not met |
| B9.1-s2 | 1.0000 |  | 1.0000 | 1.0000 | not met |
| B9.2-linear | 0.9826 | S1_h1 0.1172, S2_h1 0.8253, S1_h7 0.2094, S2_h7 0.9826 | 1.0000 | 1.0000 | not met |
| B9.2-gbm | 0.9795 | S1_h1_vs_gbm0 0.9700, S1_h1_vs_har 0.9667, S2_h1_vs_gbm0 0.3163, S2_h1_vs_har 0.9092, S1_h7_vs_gbm0 0.9795, S1_h7_vs_har 0.9599, S2_h7_vs_gbm0 0.7422, S2_h7_vs_har 0.9791 | 1.0000 | 1.0000 | not met |
| B9.3-1 | 0.3147 | S1_qlike 0.3147, S2_qlike <0.0001, S1_is 0.0023, S2_is 0.0130 | 1.0000 | 1.0000 | not met |
| B9.3-2 | 0.9642 | S1_h1 0.3556, S2_h1 0.0191, S1_h7 0.9642, S2_h7 0.0243 | 1.0000 | 1.0000 | not met |
| B9.3-3 | 0.9562 | S1_crps_vs_har 0.7797, S1_crps_vs_dvol 0.7951, S1_is80_vs_har 0.9562, S1_is80_vs_dvol 0.7786, S2_crps_vs_har 0.2413, S2_crps_vs_dvol 0.8292, S2_is80_vs_har 0.6402, S2_is80_vs_dvol 0.8950 | 1.0000 | 1.0000 | not met |

Final F-VOL Holm of the B7.1 and B8 members (no verdict depends on it; each failed its own rule): B7.1-b 1.0000, B7.1-c 1.0000, B7.1-d 1.0000, B7.1-e 1.0000, B7.1-g 1.0000, B7.1-g2 1.0000, B7.1-k 1.0000, B7.1-h 1.0000, B7.1-i 1.0000, B7.1-j2 1.0000, B8.1-txtfr 1.0000, B8.1-exflow 1.0000, B8.1-adract 1.0000, B8.1-hash 1.0000, B8.1-fee 1.0000, B8.2-cpi 1.0000, B8.2-fomc 1.0000, B8.2-fomc_next 1.0000, B8.3-holiday 0.0499, B8.3-dst 1.0000, B8.4-premium 1.0000, B8.4-discount 1.0000, B8.4-intraday-1h 1.0000, B8.4-intraday-6h 1.0000.

StepM cross-check, S1 (F-VOL window; B9's per-origin loss differentials at 1 day, B9.3-3 weekly; 1460 days; 5,000 draws; mean block 10.0): B9.1-s1-logloss t -0.12 p_adj 0.8210, B9.1-s1-qlike t 0.97 p_adj 0.4124, B9.2-linear t 1.21 p_adj 0.3696, B9.2-gbm t -1.91 p_adj 0.9578, B9.3-1 t 1.32 p_adj 0.3696.

StepM cross-check, S2 (F-VOL window; B9's per-origin loss differentials at 1 day, B9.3-3 weekly; 1437 days; 5,000 draws; mean block 10.0): B9.1-s1-logloss t -0.25 p_adj 0.8294, B9.1-s1-qlike t 0.02 p_adj 0.8280, B9.2-linear t -0.81 p_adj 0.8294, B9.2-gbm t 0.47 p_adj 0.8174, B9.3-1 t 1.52 p_adj 0.3550, B9.3-2 t 0.53 p_adj 0.8174, B9.3-3 t 0.67 p_adj 0.8064.

DSR (reported, no bar; S2 loss differential): B9.1-s1-logloss 0.003, B9.1-s1-qlike 0.006, B9.2-linear 0.002, B9.2-gbm 0.022, B9.3-1 0.180, B9.3-2 0.022, B9.3-3 0.500 (N 45).

#### Verification log (B9, verbatim)

| # | severity | finding | outcome | where |
|---|---|---|---|---|
| 1 | minor | B9.2's pre-registered secondary metric 'MSE of log RV' (PREREG B9.2 Metric) was never computed or reported, and no deviation was logged. | Fixed. MSE of log RV computed for both arms, both horizons, S1 and S2 (and GBM without attention vs har5_cal_bc), with B7.1's definition and without the Duan factor, after reproducing the registered B9.2 forecasts (max abs. diff 0.0e+00). Logged as D-B9-17. No arm meets its rule under any MSE reading (confirmed); verdicts unchanged (both failed). The no-Duan columns agree with the verifier's own recomputation (GBM with vs without attention: S1_h1 -4.1% (DM -2.21), S2_h1 +3.1% (DM 2.06), S1_h7 -11.1% (DM -2.45), S2_h7 +0.1% (DM 0.03)). | Fix round 1 (1); D-B9-17; B9.json fix_round_1.mse_b92 |
| 2 | minor | B9.1-s2 was shown as 'failed' in the verdict table and in B9.json, while PREREG 2.12 records a gated arm as 'not run' with its reason. | Fixed. B9.json verdicts['B9.1-s2'].status is now 'not run (gated by stage 1)' (registered label kept beside as status_registered_run); the verdict table and the summary say so. The trial register line was already 'archived' with the reason; family p stays 1. | Verdict table; Summary; D-B9-19; B9.json verdicts |
| 3 | minor | B9.3 (2)'s benchmark was changed from 'HAR alone' to 'HAR + availability dummy' (D-B9-15). | No change needed (as the verifier says). The literal comparison is now read against the arm's own rule: met False (S1 fails at both horizons), so the verdict is the same under both benchmarks. D-B9-15 and D-B9-16 are flagged for the coordinator as program-level method notes, not B9 results. | Fix round 1 (3); Reading |
| 4.1 | minor | D-B9-2 said B9.1 H1 is scored from 2018-01-01; the first scored origin is 2017-12-31 (n = 730). | Fixed. D-B9-2 corrected. The registered cells stand; the PREREG 2.5-consistent H1 cells (origins from 2018-01-01, n = 729) are printed with both stage-1 rules re-read: rule changes none. Logged as D-B9-18 (1). | D-B9-2; D-B9-18; Fix round 1 (2) |
| 4.2 | minor | D-B9-3 and the docstring said log volume uses 'traded (flag-0) minutes', but the code uses flag != 1 (flags 0, 2, 3), which is what PREREG 2.1 prescribes. | Fixed in RESULTS (D-B9-3 corrected; the spread proxies' daily OHLC uses the same minutes). The registered b9_addons.py docstring is left as run because its SHA-256 is part of every B9 trial key; the correction is recorded here and in b9_fix1.py. The minute counts by flag show no flag-2 or flag-3 minute in 2014-01-01..2025-12-08 (flag 0 5673839, flag 1 604561), so the two descriptions select the same minutes there and no number changes. | D-B9-3; D-B9-18 (2); Fix round 1 (2) |
| 4.3 | minor | The StepM cross-check covers only B9's arms, not all of F-VOL. | Done (optional fix). A StepM over the whole F-VOL family was added (S1 29 members, S2 31), with inputs checked against the registered files. Rejections at 5%: S1 none; S2 B7.1-j2, B8.3-holiday (B7.1-j2: S2 t 2.91, p_adj 0.0488; B7.1-j2 was already rejected in S2 by B7's own StepM (1 day, p_adj 0.0055) and failed its own rule (every S1 condition, 'j2 beats j1' in both windows and the 7-day PBO bar); B8.3-holiday: S2 t 2.90, p_adj 0.0492; B8.3-holiday was already rejected in S2 by B8's own StepM (p_adj 0.0278) and failed its own rule (the pre-2021-11 sign, D-B8-8)). Holm stays primary (D6.2); no verdict depends on it. | Fix round 1 (4); D-B9-18 (3) |

Final arm verdicts after fix round 1 (unchanged): B9.1-s1-logloss failed; B9.1-s1-qlike failed; B9.1-s2 not run (gated by stage 1); B9.2-linear failed; B9.2-gbm failed; B9.3-1 failed; B9.3-2 failed; B9.3-3 failed.

#### Deviations of B9 (index: id and first words; full text under "Deviations" in `out/B9/RESULTS_B9.md`)

- D-B9-1 Shared design inherited from B8. B9's shared design is B8's (PREREG section 12). B8's fixed choices carry over unchanged: the add-on models use the reference's ...
- D-B9-2 B9.1 rows and halves. The mag_1d and har5_cal benchmarks have rows from 2016-01-01 and 730 rows of training, so their first forecast origin is 2017-12-31 (target day ...
- D-B9-3 B9.1 regressors. PREREG names 'log volume' and 'absolute return' without units: log volume = log of the UTC day's Bitstamp volume in BTC over every minute except the ...
- D-B9-4 B9.1 pass and stage 2. Stage-1 pass per arm: in each half gain >= its bar and the Holm-adjusted one-sided DM p over the two stage-1 tests of that half < 0.05 (the power ...
- D-B9-5 B9.2 residual attention and the GBM. 'A rolling regression on past data' is fixed as an OLS on the last 365 valid daily rows before t (at least 90) of log trades_t (log ...
- D-B9-6 Late-starting implied-vol inputs. DVOL starts on 2021-03-24 and BVOL on 2023-06-20, years after the reference's rows. 2.7's rule (an input that does not exist is 0) is ...
- D-B9-7 Decision hour and the C11 benchmark. V7ns decides and trades at D 00:05 UTC (B5's D-B5-2), so 'the last full hour before the core's daily decision' for an origin at the ...
- D-B9-8 B9.3 (1) band and pass reading. The 1-day band is the C11 FHS band: past 1-day engine-close log returns divided by the implied daily vol at their own origin, the 10th ...
- D-B9-9 B9.3 (2) windows. 'Walk-forward from 2024-06' is read as scoring from 2024-06-01 on the BVOL windows of 2.3 (S1 2024-06-01..2024-09-30, as L.11's 120 days; S2 ...
- D-B9-10 B9.3 (3) construction. Decided at 7 days on non-overlapping 7-day origins (the pass text and L.11's world); the 30-day band is reported on non-overlapping 30-day origins ...
- D-B9-11 F-VOL family complete. B9 is the last F-VOL batch, so the family test is final: Holm over F-VOL's 32 passable members (B7.1's 10 at the larger of their S1 / S2 family p, ...
- D-B9-12 Survivor checks. 2.11 (a) and (d) run only for an arm whose own rule is met (kill-only). (a): the add-on circularly shifted by a random 30-365 days (200 draws), the ...
- D-B9-13 S3. S3 (2025-12-09..2026-12-08) is computed for every arm (descriptive; the kill applies only to candidates), so one vault_open trial is counted (vault_2025: B9). B9.3's ...
- D-B9-15 Availability dummy in the benchmark. Found on synthetic data before the run (12 null worlds: real BVOL, DVOL and Binance inputs against bootstrapped Bitstamp outcomes). ...
- D-B9-16 DM t of nested add-ons with a level shift (method note). The same null worlds showed that when two add-on models differ by a nearly constant level (slightly different ...
- D-B9-14 BVOL loader. lib.bvol() keeps every index tick of every day in memory (about 100 million rows for 2023-06..2026-12), so B9 reads the daily files one at a time and keeps ...
- D-B9-17 MSE of log RV for B9.2 (fix round 1, verifier finding 1). PREREG B9.2's Metric line reads 'QLIKE and MSE of log RV; DM-HLN'. The registered run computed and reported ...
- D-B9-18 Window start of B9.1 H1 and the minute flags (fix round 1, verifier finding 4). (1) The registered H1 cells of both stage-1 arms start at the first forecast origin ...
- D-B9-19 Label of the gated stage 2 (fix round 1, verifier finding 2). The registered run wrote verdicts['B9.1-s2'].status = 'failed' (its verdict text already said 'not run'), ...

### 2.11 Batch B10: multi-asset trend at matched risk (multi_asset-H8, -H1V, -H2V, books_systematic-H8)

Source: `out/B10/RESULTS_B10.md` (SHA-256 96af1ebcd0e83b15..., 54255 bytes; cites the PREREG hash: full). Verification-log outcome: 8 minor; timing, fixed-lot and rebalance-cost readings run as counted variants; no verdict changed; one read-only git status by the operator disclosed.

#### Verdicts (B10, verbatim)

| arm | entry | family | verdict | label (out/power.csv) | power at delta* |
|---|---|---|---|---|---|
| B10.1 | multi_asset-H8 (deterministic gate) | deterministic | gate open: B10.2 runs | n/a | n/a |
| B10.2-D | multi_asset-H1V | F-MULTI | failed: own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000) | descriptive-shadow | 0.185 |
| B10.2-V | multi_asset-H1V | F-MULTI | failed: own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95 | descriptive-shadow | 0.185 |
| B10.3 | multi_asset-H2V | F-MULTI | failed: own rule not met in U1|f0|S1, U1|f25|S1, U1|f0|S2, U1|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95; negative against V7ns in a stress subperiod; not testable in U2: the CEX.IO pair list could not be downloaded (2.1: recorded, no other source substituted); a pass needs both universes | descriptive-shadow | 0.040 |
| B10.4 | books_systematic-H8 (deterministic, conditional) | deterministic | not run (conditional) | n/a | n/a |

D6.4 program FDR printed beside every family verdict (out/D6/program_fdr.json): gate as written FDR 0.0, FWER 0.0, power 0.044; tighter gate applies: False; descriptive-only: False. Primary family test (D6.2): holm.
All three F-MULTI arms are labelled descriptive-shadow in the power table (power below 50% at delta*), so even a pass could create only a forward shadow family, never an owner proposal (2.12). B10 uses no event of the 2.7 crash registry, so the borderline set of L.1 does not apply here.

#### Family F-MULTI (SPA gate, Holm primary, StepM cross-check, DSR) (B10, verbatim)

| window | cells | days | span | SPA p (consistent) [lower, upper] |
|---|---|---|---|---|
| S1 | 10 | 1277 | 2018-07-04..2021-12-31 | 0.4258 [0.2736, 0.4258] |
| S2 | 10 | 1438 | 2022-01-01..2025-12-08 | 0.5398 [0.3864, 0.5398] |

| arm | p (max over cells) S1 / S2 | Holm-adjusted S1 / S2 | StepM max adj. p | SPA gate (< 0.10 both) | gate met | DSR (S2 cells) | DSR needed | label |
|---|---|---|---|---|---|---|---|---|
| B10.2-D | 0.9588 / 0.9150 | 1.0000 / 1.0000 | 0.9566 | no | no | 250|f0|S2: 0.037, 250|f25|S2: 0.020, 1000|f0|S2: 0.030, 1000|f25|S2: 0.027 | no | descriptive-shadow |
| B10.2-V | 0.6846 / 0.6497 | 1.0000 / 1.0000 | 0.8706 | no | no | 250|f0|S2: 0.380, 250|f25|S2: 0.091, 1000|f0|S2: 0.316, 1000|f25|S2: 0.090 | yes | descriptive-shadow |
| B10.3 | 0.4502 / 0.6448 | 1.0000 / 1.0000 | 0.8374 | no | no | U1|f0|S2: 0.371, U1|f25|S2: 0.100 | yes | descriptive-shadow |

DSR N = 3 (the register's F-MULTI count; no BACKFILL line maps to F-MULTI, 2.9). PBO not computed (fewer than 4 arms; B10.3 is one configuration, its specification curve replaces PBO). The S2 d_t of each cell: out/B10/b10_dt_daily.csv. D6.4 program FDR beside this verdict: 0.0 (tighter gate applies: False).

#### Verification log (B10, verbatim)

Adversarial verification of the registered B10 run (eight findings, all minor) and the outcome of fix round 1:

| # | finding | severity | outcome |
|---|---|---|---|
| 1 | ETH sleeve and basket fill at the close that produces their signal; the engine sleeves act a bar later (arm-favourable, not named) | minor | Fixed: named as an arm-favourable timing difference (D-B10-6, D-B10-23). Measured: the engine fills at the close of the first 5-minute bar of the next day (every core trade of the check run), so the gap is one 5-minute bar; Binance next-open vs close is about 1 bp. A one-day-lag reading (8 + 8 + 4 cells, counted variants) meets no own rule. Verdicts unchanged. A future rerun should fill on the next day's first 5-minute bar. |
| 2 | The 2.6 fixed-lot default at 1,000 USD not reported | minor | Fixed: the 2.6 default (10 USD minimum on every order, arm and benchmark) reported for B10.2-D, B10.2-V and B10.3 at 1,000 USD, both fees, S1 and S2 (12 cells, counted variants; D-B10-24). Close to the registered cells (largest differences printed in Finding 2); none meets its own rule. |
| 3 | Daily 50/50 rebalance uncosted, arm-favourable | minor | Fixed: labelled arm-favourable (D-B10-5) and charged at the cell fee + 2 bp on an upper bound of the induced trading (16 cells, counted variants; D-B10-25). Cost at most about 0.5% of the book a year; dCVaR moves by at most 0.005 percentage points; no own-rule condition changes and no cell meets its own rule (Finding 3). |
| 4 | Turnover column mixes units (ETH half whole-run total) | minor | Fixed: ETH-half orders counted inside [w0, w1] and annualised like the other columns, at 85, 250 and 1,000 USD; the B10.3 basket column, which had the same mix, recounted the same way (D-B10-26). |
| 5 | One read-only git status run during the registered run's clean-up | minor | No change needed: already disclosed (Process notes). This fix round ran no git command. PREREG hash unchanged before and after the fix run. |
| 6 | B10.3 U2 not run (trade.cex.io HTTP 403) | minor | No change: recorded under 2.1 with no source substituted; the verdict "failed" stands because U1, a necessary condition, fails in all 4 cells (and in every fix-round reading). B10.3 was never tested in the universe the owner can trade; a re-test needs the pair list supplied and is counted. |
| 7 | Universe from a fixed hand-written list (D-B10-1), residual survivorship risk | minor | No change for this verdict: the risk is stated in D-B10-1 (a delisted coin missing from the list can never enter). No allowed host lists the bucket; a future rerun can enumerate symbols if an allowed source appears. |
| 8 | B10.3 85 USD rows: V7ns CAGR 0.0 is an artifact of the matched-volatility rule | minor | Fixed: V7ns unscaled CAGR printed beside those rows, and the paragraph names the 0.0 as an artifact of the rule; the rows decide nothing. |

Final verdicts after fix round 1 (unchanged): B10.1 gate open; B10.2-D failed; B10.2-V failed; B10.3 failed (U1 fails, U2 not run); B10.4 not run (conditional).

#### Deviations of B10 (index: id and first words; full text under "Deviations" in `out/B10/RESULTS_B10.md`)

- D-B10-1 Universe enumeration: data.binance.vision's bucket listing is served from a host outside the allowed list, so "every USDT pair" is replaced by a fixed candidate list of ...
- D-B10-2 Exclusion readings: stablecoins include fiat and pegged tokens (PAXG); wrapped tokens include staking receipts; NFT tokens = NFT or NFT-collection tokens (APENFT), not ...
- D-B10-3 lib.split_assets unit bug (the one B1 fixed as split_assets_b1): corrected copy split_assets_b10 in b10_data.py; lib.py not edited. BCC -> BCHABC is a fork (BCHSV was ...
- D-B10-4 Prices: BTC sleeves through the engine on Bitstamp (V7ns; R5 as the whole engine target, B4.3's C4 construction); ETH and the basket coins on Binance 1d klines; Bitstamp ...
- D-B10-5 "50/50 risk budget" read as equal capital, two halves of C/2 rebalanced daily without cost; the never-rebalanced sum reported beside. The uncosted daily rebalance ...
- D-B10-6 Daily simulator: signal at close t traded at close t (+- 2 bp or the 20 bp stress), 2% band of the slot value, real per-coin minimums, no sells below the minimum (dust), ...
- D-B10-7 Engine minimum: the price-dependent CEX.IO minimum at every capital (B10 shared's real per-coin minimums), arm and benchmark alike. PREREG 2.6 makes the fixed lot the ...
- D-B10-8 Fresh runs per window started 60 days early (trailing sigma-hat on the first window day); B10.2 S1 starts when ETH's R5 exists (no warm-up; sigma-hat over >= 20 ...
- D-B10-9 Matched volatility as written (B10 shared) on net daily returns; the scaling's own rebalancing is not costed; a zero-sigma side sets the target to 0.
- D-B10-10 B10.2 must pass at 250 and 1,000 USD (stricter reading of an entry that names both sizes but no size in its pass); 85 USD feasibility only.
- D-B10-11 MaxDD "CI excluding 0" = the 95% paired stationary-bootstrap percentile CI.
- D-B10-12 Universe mechanics (rebalance at month-end closes and the run's first close; exit floor applied at entry; no incumbent preference; daily exits; delisting exits at the ...
- D-B10-13 U2 membership by any of an asset's names; today's CEX.IO list (look-ahead in membership, as the PREREG states).
- D-B10-14 Stress subperiods: both dCVaR and the cumulative return difference >= 0 (stricter reading).
- D-B10-15 F-MULTI on the matched-vol d_t: SPA per window over all run member cells, each arm's p the max over its cells, Holm primary (D6.2), StepM reported, DSR only binding for ...
- D-B10-16 S3 computed only for an arm meeting every S1 / S2 condition and the family gate; vault_open only then.
- D-B10-17 B10.1 on gross close-to-close rule returns; co-exceedance at whole-span quantiles, split by BTC-down / BTC-up calendar months.
- D-B10-18 Specification curve: >= 70% of the 6 specs with the main spec's dCVaR sign in every universe x fee x window (kill-only, survivors).
- D-B10-19 Turnover reported per cell; the pass already needs both fee levels (2.6).
- D-B10-20 B10.4 construction (naive nearest-lot rounding vs Carver greedy on the trailing 60-day covariance), only if a pass.
- D-B10-21 The CEX.IO pair list (U2) is requested only through lib.dl (urllib's default client). If the site refuses it, the failure is recorded and U2 is not run (2.1: no other ...
- D-B10-22 Bitstamp ETH/USD: the downloaded daily bars are non-empty from 2017-08-16, not from 2018-07-02 as the parenthesis of B10 shared says (that date looks like the in-repo ...
- D-B10-23 (fix round 1, finding 1) Execution timing: the simulator's same-close fill is named as an arm-favourable timing difference (one 5-minute bar against the engine); a ...
- D-B10-24 (fix round 1, finding 2) The 2.6 default at 1,000 USD (lib_engine's fixed 10 USD minimum on every BTC engine run of the account, and a flat 10 USD minimum in the ...
- D-B10-25 (fix round 1, finding 3) The daily 50/50 rebalance charged at the cell fee + 2 bp on (x_BTC-half + x_ETH-half) x /r_BTC-half - r_ETH-half/ / 4 a day (band ignored: an ...
- D-B10-26 (fix round 1, finding 4) Orders counted inside [w0, w1] a year for the ETH half and the B10.3 basket, like the BTC half and the benchmarks (a copy of sim_book that ...

### 2.12 Batch D1: deposit policy (deposits_custody_tax-H1, -H2, -H3, out_of_box-H5)

Source: `out/D1/RESULTS_D1.md` (SHA-256 6a016b2e46aa5c32..., 59601 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (6 minor; D1.3 rerun) and fix round 2 (D1.2 ratio path rerun, complete cross-family Holm); no verdict changed.

#### Verdict (D1, verbatim)

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D1.1-b | (b) DCA over 4 weeks | failed (a) stays | wins 0.0% / 10.6%; p10 ratio 0.9656; median ratio 0.9819; Holm p 1.0000 |
| D1.1-c20 | (c) dip 20% below the 52-week high | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.8476; median ratio 0.9534; Holm p 1.0000 |
| D1.1-c40 | (c) dip 40% below the 52-week high | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.4365; median ratio 0.7802; Holm p 1.0000 |
| D1.1-c'5-10 | (c') 5% below the 30-day high or day 10 | failed (a) stays | wins 14.6% / 17.0%; p10 ratio 0.9729; median ratio 0.9926; Holm p 1.0000 |
| D1.1-c'5-20 | (c') 5% below the 30-day high or day 20 | failed (a) stays | wins 8.3% / 23.4%; p10 ratio 0.9710; median ratio 0.9888; Holm p 1.0000 |
| D1.1-c'10-10 | (c') 10% below the 30-day high or day 10 | failed (a) stays | wins 18.8% / 8.5%; p10 ratio 0.9025; median ratio 0.9921; Holm p 1.0000 |
| D1.1-c'10-20 | (c') 10% below the 30-day high or day 20 | failed (a) stays | wins 8.3% / 0.0%; p10 ratio 0.9016; median ratio 0.9831; Holm p 1.0000 |
| D1.1-c'15-10 | (c') 15% below the 30-day high or day 10 | failed (a) stays | wins 29.2% / 10.6%; p10 ratio 0.9027; median ratio 0.9945; Holm p 1.0000 |
| D1.1-c'15-20 | (c') 15% below the 30-day high or day 20 | failed (a) stays | wins 6.2% / 2.1%; p10 ratio 0.8981; median ratio 0.9849; Holm p 1.0000 |
| D1.1-d | (d) value averaging (g = 25%/yr) | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.6995; median ratio 0.7951; Holm p 1.0000 |
| D1.1-e | (e) sigma-tranching | failed (a) stays | wins 2.1% / 23.4%; p10 ratio 0.9900; median ratio 0.9971; Holm p 1.0000 |
| D1.2-lump | 1,000 USD lump vs 12-month DCA: keep lump? | failed (keep-lump rule not met) | lump wins 72.9% / 64.6%; p10 lump/DCA 0.822; median 1.227 |
| D1.2-cond | conditional DCA (start 20-70% below the ATH) | failed (lump stays) | in-bucket C > lump 45.8% / 40.0% (n 24 / 35); p10 C/lump 0.562 |
| D1.3-absorb | deposit-funded drift absorption | failed (band rule stays) | 85+25: core sells -30.1%, TW 0.89%, TE +0.10 pts; 250+25: core sells -29.9%, TW 0.71%, TE +0.11 pts; 1000+50: core sells -31.5%, TW 1.11%, TE +0.10 pts |
| D1.4-glide | deposit-aware glide dial vs fixed 0.75 | passed (reported to the owner as an option) | 10 USD/mo: median 3,872 vs 2,839, p10 2,088 vs 1,849; 25 USD/mo: median 7,894 vs 5,891, p10 4,161 vs 3,723; 50 USD/mo: median 14,814 vs 10,759, p10 7,549 vs 6,691 |

- **D1.1:** 0 of 11 policy cells meet the within-entry rule; every cell fails, so the live deposit rule stays "invest at once at the target" (policy (a)).
- **D1.2:** keep-lump rule NOT met (wins >= 65% in both halves: no; p10 >= 0.80: yes); conditional arm does not replace lump.
- **D1.3:** not met at all three sizes, so failed (the source note's test, D-D1-13; per size below). The fix-round rerun reproduces every registered D1.3 number exactly; the 1,000 + 50 USD price-dependent-minimum variant gives the same path as the fixed lot (decides nothing).
- **D1.4:** glide vs fixed 0.75 met at all three deposit levels (per level below).
- Every consequence is an owner proposal at most (2.12). D1.1 and D1.2 are in-sample screens on overlapping 4-year and 2-year windows (L1 in 2.4).

#### Consequences (2.12) (D1, verbatim)

- **D1.1:** every alternative deposit policy fails; the live rule stays "invest each deposit at once at the V7ns target" (deposits_custody_tax-R1). No proposal is needed;
  the owner report states the result. No D1.1 cell enters the cross-family Holm as a candidate (none met its own rule).
- **D1.2:** no change. Owner report: lump for a large one-off deposit is the incumbent; its pre-registered confirmation failed by one window in the second half; DCA12 and the
  conditional DCA were not better. In this engine the lump/DCA12 comparison is settled when the DCA period ends: the 12 months after it leave the ratio unchanged in 85 of
  96 starts (at most 0.28% in the others) and the result the same (D-D1-19).
- **D1.3:** the drift-absorption rule does **not** enter the shadow configuration (failed: the sells bar is missed at 250 + 25 USD).
  D2.3 reuses the rule: its after-tax comparison should rest on realization timing (D1.3 section) or D2's tax kernel, not on the change of the total realized gain.
- **D1.4:** the glide dial is **reported to the owner as an option** (decision rule met at all three deposit levels; no leverage; the dial goes below 1 only when the account
  exceeds three times the next 36 months of planned deposits). It is not a live change: real use needs the owner's explicit approval and then the 24-hour wait (2.12). The
  deposit plan (H) belongs in the bot's private state (deposits_custody_tax-R4).
- Evidence rung: L1 in-sample screen (2.4); nothing here is confirmed beyond that.

#### Verification log (D1, verbatim)

##### Fix round 1

Findings of the adversarial verifier on the first D1 report (6, all rated minor) and what was done in fix round 1 (b_D1_fix1.py, one run, 2026-12-17):

1. **D1.3 "no tax deferral" rests on a metric that cannot measure deferral** (every D1.3 run is in cash on 2025-12-08, so total FIFO realized = TW - deposits). Outcome:
   accepted and fixed (D-D1-10). The conclusion is withdrawn. D1.3 was rerun at the registered sizes as a counted variant (D1.3-absorb-fix1); every registered number was
   reproduced exactly (max abs difference 0, decisions equal). Timing measures were added (realized gains by year, PV at 5% a year, PV ratio, generic taxable base with
   carry-forward and its PV, year-end cumulative realized and unrealized gains, the split at the last buy). Result: the rule defers realized gains only negligibly
   (gain-weighted realization about 3 days later at every size; the PV of realized gains and of the taxable base changes about as much as terminal wealth). The D1.3 verdict
   is unchanged (failed). A note for D2.3, which reuses D1.3, is added under Consequences.
2. **"No S3 day was computed" overstates what was done.** Outcome: accepted (D-D1-12). Reworded in the header, D-D1-1 and the closing deviation bullet: no S3 value was read
   or printed; the three neutral checks, the engine set-up and the input series span the full store, with every comparison cut at the window end. No vault_open is owed
   (2.9: only reading S3 outcomes counts one). b_D1.py's docstring keeps the registered wording (its hash is part of the trial keys).
3. **D1.3 framed as open to "owner or architect review".** Outcome: accepted (D-D1-13). The "at all three sizes" reading is now attributed to the source note's proposed
   test (deposits_custody_tax.md, H3 row), D1.3 is recorded as failed without a review flag, and the 250 USD near miss (157 -> 110 core sells, -29.94%) stays a descriptive
   remark.
4. **D1.3 omitted the 1,000 + 50 USD price-dependent-minimum variant (2.6).** Outcome: fixed (D-D1-11). Run as a counted variant (D1.3-absorb-1000p): the same daily path as
   the fixed lot (max abs difference 0 USD), rule conditions YYY; it decides nothing. D-D1-7 now states the identity at all three sizes.
5. **Whole-lot rounding of PREREG D1.1 (a) is not modelled and was not listed.** Outcome: accepted (D-D1-14): deviation line added; it applies symmetrically to the benchmark
   and every policy; nothing rerun.
6. **sr is empty on the D1.2-lump, D1.2-cond, D1.3-absorb and D1.4-glide status lines.** Outcome: accepted (D-D1-15): these deterministic rules have no t statistic; noted
   under Trial records; no t is computed after the fact and the register lines are left as written (append-only).

##### Fix round 2

Findings of the adversarial verifier on the report after fix round 1 (4, all rated minor; the fourth informational) and what was done (b_D1_fix2.py, one run, 2026-12-22):

1. **Latent bug in trial_records(): the substring "batch D1" also matches batches D10, D11, D12 and D14.** Outcome: accepted and fixed (D-D1-16). Before fix round 2
   registered anything, the old filter selected 124 register rows and the strict filter 54 (lines 1067-1120, contiguous), the same rows as the table of the
   first report. The report now selects by the D1 keys or the pattern `batch D1(?!\d)`; the rebuilt table below holds those 54 rows plus fix round 2's
   2 rows (56 in all).
2. **Deviation numbering does not match b_D1.py's docstring labels; the D-D1-3 remark was written after the run.** Outcome: accepted, wording fixed (D-D1-17): the
   paragraph that opens "Deviations and interpretations" maps each D-D1-n to the docstring's label and names the remarks written after the run. No rerun.
3. **Cross-family Holm still reported as bounds although D11 has run.** Outcome: accepted and updated (D-D1-18): the complete Holm over the 18 arms is read from
   out/D11/D11.json, checked against this batch's p-values and recomputed independently (max abs difference 0); every D1.1 cell has Holm p 1.0, not met; the
   bounds are marked moot. Nothing changes.
4. **Informational: the D1.2 lump/DCA12 ratio stops changing once the DCA period ends.** Outcome: checked with a counted rerun (D1.2-lump-fix2, D-D1-19) and stated in the
   D1.2 section and under Consequences. The rerun reproduces every registered D1.2 number (terminal values to 3.6e-12 USD; statistics and decisions exactly). The claim
   holds for the decision statistics: at S + 12 and S + 18 months - 1 day the wins (35 / 31 of 48), p10 (0.8220) and median (1.2266) equal the registered ones. Per start it
   is exact to 1e-9 in 85 of 96 starts; in 11 starts the ratio still moves, by at most 0.28% (no win flips). The keep-lump miss does not depend on the
   reading of the horizon.

Final verdicts after both fix rounds (unchanged): D1.1 all 11 cells failed ((a) stays; cross-family Holm complete: not met); D1.2-lump failed (keep-lump rule not met by
one window); D1.2-cond failed; D1.3-absorb failed; D1.4-glide passed (reported to the owner as an option).

#### Deviations of D1 (index: id and first words; full text under "Deviations" in `out/D1/RESULTS_D1.md`)

- D-D1-17 the numbers below: the choices of D-D1-1, -2, -4, -5 and -6 here are the docstring's D-D1-1 (ENGINE), D-D1-2 (D1.1), D-D1-3 (D1.2), D-D1-4 (D1.3) and D-D1-5
- D-D1-7 are named in its ENGINE and entry paragraphs; D-D1-8 is its unlabelled development paragraph; D-D1-9's choice (bounds while
- D-D1-4 (the 2 USD difference between the minimum rules), D-D1-7 (identical paths) and D-D1-9 (the bounds coincide). D-D1-10..15 were added in fix
- D-D1-1 , D-D1-5, D-D1-7 or D-D1-9, the corrected text is given below and b_D1.py (registered) is left as it is.
- D-D1-2 D1.1. The initial 85 USD is the existing account (invested by V7ns in every policy); only the 25 USD deposits follow the policy. Deposits at S + 1 .. S + 47 months,
- D-D1-3 Overlapping windows. Consecutive 4-year windows share 47 of 48 months, but the Politis-White block is capped at min(3 sqrt(n), n/3), about 29 start months for 95
- D-D1-5 D1.3. "Target unchanged" is read as "not below the previous decision's target" (a target rise with an overweight under 2 x the band is also absorbed); "sell only
- D-D1-6 D1.4. H = 36 x the monthly deposit (the continuing plan, rolling, undiscounted); W = the engine's equity at the decision; target x dial rounded to 0.01 only when
- D-D1-8 Development on real data. Before the registered run, a development infrastructure key (1d4de6424338caea, registered in out/trials.jsonl) ran the neutral and
- D-D1-9 Cross-family Holm (2.8 (i)). At the registered run D11.4 had not run, so each D1.1 cell's cross-family status was given by bounds (Holm over the 13 arms with a
- D-D1-10 D1.3 realization timing (fix round 1, verifier finding 1). The registered "no tax deferral" rested on the total FIFO realized gain, which equals terminal
- D-D1-11 1,000 + 50 USD price-dependent minimum (fix round 1, verifier finding 4). 2.6 asks for the hook result beside the fixed-lot default at 1,000 USD; the registered
- D-D1-12 S3 wording (fix round 1, verifier finding 2). The registered text said "no S3 day is computed". Correct: no S3 value was read or printed; the three neutral
- D-D1-13 D1.3 reading (fix round 1, verifier finding 3). "At all three sizes" comes from the source note's proposed test (deposits_custody_tax.md, H3 row), transcribed by
- D-D1-14 Whole lots (fix round 1, verifier finding 5). PREREG D1.1 (a) says "invest each deposit at once at the V7ns target in whole lots". Lot-step rounding is not
- D-D1-15 Empty sr (fix round 1, verifier finding 6). 2.9 asks for sr (a t or a Sharpe) on the status lines. The rules of D1.2-lump, D1.2-cond, D1.3-absorb and
- D-D1-16 Trial-record filter (fix round 2, verifier finding 1). b_D1_report.py selected register rows whose name contains "batch D1", which also matches the rows
- D-D1-18 Cross-family Holm complete (fix round 2, verifier finding 3). Read from out/D11/D11.json (cross_family.primary, the 18 arms); its D1.1 and B7.5 p-values
- D-D1-19 D1.2 post-DCA ratio path (fix round 2, verifier finding 4, informational). A counted rerun of the D1.2 engine runs (D1.2-lump-fix2, family deterministic,

### 2.13 Batch D2: tax lots and after-tax comparisons, generic rule types (gap_after_tax_goal_by_rule_type-H1, -H3, -H5, deposits_custody_tax-H5, out_of_box-H7)

Source: `out/D2/RESULTS_D2.md` (SHA-256 45fc8f4424bec975..., 66938 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (6 minor; 2.6 minimum-order variant) and fix round 2 (D2.5 verdict cells only); no verdict changed.

#### Verdict (D2, verbatim)

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D2.1-HIFO | HIFO vs FIFO on identical trades | passed: listed as a question for the accountant under F20, F40, X20, X40, RR | F20: 85 +7.0%, 85+25 +7.6%, 1000 +7.3%; F40: 85 +13.1%, 85+25 +14.4%, 1000 +13.8%; X20: 85 +22.8%, 85+25 +21.5%, 1000 +22.8%; X40: 85 +60.3%, 85+25 +55.7%, 1000 +60.2%; RR: 85 +33.4%, 85+25 +32.5%, 1000 +34.2%; 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD): the same daily path and every number identical (max abs difference 0) |
| D2.1-TAXMIN | TAXMIN vs FIFO on identical trades | passed: listed as a question for the accountant under F20, F40, X20, X40, RR | F20: 85 +7.0%, 85+25 +7.6%, 1000 +7.3%; F40: 85 +13.1%, 85+25 +14.4%, 1000 +13.8%; X20: 85 +25.1%, 85+25 +25.0%, 1000 +25.2%; X40: 85 +64.2%, 85+25 +63.3%, 1000 +64.3%; RR: 85 +36.0%, 85+25 +35.3%, 1000 +36.6%; 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD): the same daily path and every number identical (max abs difference 0) |
| D2.2 | after-tax V7ns vs hold: t*, 5-year windows | ran (output only); flag t* < 50% (never sold): **RAISED** | t* 85 FIFO flat sold 65.2%; t* 85 FIFO flat never_sold 45.2%; t* 85+25 FIFO flat sold 66.7%; t* 85+25 FIFO flat never_sold 46.9%; 2.6 variant (fixed 10 USD at 85 USD): t* and flag unchanged; 30 of 168 window runs differ (starts 2018-2020); all P(beat) values unchanged, median gaps within 0.20 pts |
| D2.3 | BID-off / low-turnover core (output only) | ran (screening) | 85 USD: sells/yr V7ns 26.1, v7z 14.1, v7z+absorb 9.4; after-tax gap v7z(F20) - V7ns(B45) +9.11 pts/yr (full-span in-sample history ledgers, no timing haircut; not the note's central-row 5-year metric, D-D2-14); pre-tax gap v7z - V7ns -3.46 pts/yr |
| D2.4-HS30 | 30% never-sold hold sleeve vs V-TAXMIN under X40 | failed; the fail rests on the central row, which fails under the registered 60-day block and under the Politis-White block alike (D-D2-15) | central, no deposits: CAGR diff 3 y -1.64 / 5 y -1.82 pts (bar +0.5), MaxDD diff 3 y -3.87 / 5 y -4.09 pts (bar -3); all four cells: not met; registered block: no cell meets the rule; Politis-White block (counted variant): central row not met |
| D2.5-L10 | 0%-fee loss harvesting at L = 10% (upper bound) | ran (output only) | 85 USD: net PV value (share of the PV of tax without harvesting) -47 USD (-0.7%) at 20%, -35 USD (-0.3%) at 40%; harvests/yr 11.0; 2.6 minimum-order variant: every number identical (max abs difference 0) |
| D2.5-L20 | 0%-fee loss harvesting at L = 20% (upper bound) | ran (output only) | 85 USD: net PV value (share of the PV of tax without harvesting) -6 USD (-0.1%) at 20%, -4 USD (-0.0%) at 40%; harvests/yr 3.9; 2.6 minimum-order variant: every number identical (max abs difference 0) |

Every consequence is at most a question for the owner's accountant or an owner report (2.12); nothing live changes, and no lot method or rule type is set by this research. Evidence rung: L1 in-sample (2.4).

#### Consequences (2.12) (D2, verbatim)

- **D2.1:** HIFO and the specific-lot order (TAXMIN) are **listed as a question for the owner's accountant** under every generic rule type tested (F20, F40, X20, X40, RR). The question: are these methods permitted, and how must the lot chosen be recorded at each sale (gap_after_tax_goal_by_rule_type-R2, -R6)? No default lot method is set without that answer. The bot's tax ledger should be able to record the lot chosen at each sale either way.
- **D2.2:** output only. **Owner flag raised:** in-sample, a never-sold hold beats V7ns (FIFO) after tax at flat rates above about 45% (window median 37%). Under a no-loss-offset rule at 40%, V7ns loses to a liquidated hold in almost every 5-year window. Under a business-income reclassification it is a coin flip.
  - "Better than hold" therefore depends on the owner's rule type. The owner should identify the applicable row privately with an accountant (gap_after_tax_goal_by_rule_type-R1, -R3). The repository keeps only these generic rows.
- **D2.3:** output only. The counts and the trade-off go to the owner and the accountant as numbers: about 14 sells a year without the BID track (9-10 with drift absorption) against 26-34 with it, for about -3.5 to -4 points of pre-tax CAGR in-sample. No rule changes.
- **D2.4:** failed. No hold-sleeve option is recorded; lot selection is the better tool under an X40-type rule (gap_after_tax_goal_by_rule_type-R4 stands).
- **D2.5:** output only, upper bound, negative. No harvesting proposal; legality would be the accountant's question in any case.
- Nothing here changes a live value. Every item is at most a written note or question for the owner, kept generic in the repository (2.12, charter section 9). Evidence rung: L1 in-sample (2.4).

#### Verification log (D2, verbatim)

The adversarial verifier reviewed the first D2 report and raised six findings, all rated minor. Fix round 1 (b_D2_fix1.py, one run, 2026-12-17 12:17-12:21 UTC) handled them as follows. PREREG.md was checked unchanged before and after.

1. **2.6 hook result at 1,000 USD missing for D2.1 and D2.5.** Outcome: **fixed** (D-D2-13).
   - Every D2 arm was rerun with the other minimum-order rule of 2.6, as one counted variant (`D2-minorder`). That is the price-dependent minimum at 1,000 USD and, for completeness, the fixed 10 USD lot at 85 and 85 + 25 USD.
   - At 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged. This matches the verifier's own check.
   - At 85 USD only 30 of D2.2's 168 window runs change, with no change to any P(beat), t* or decision.
2. **D2.3's +9.1 points compared with a bar defined on another metric.** Outcome: **fixed** (D-D2-14).
   - +9.1 is now labelled as the full-span in-sample history figure (no timing haircut) and is no longer compared with the note's central-row ">= 2 points" bar.
   - The central-row figure was not computed. D2.3 is output only, so no verdict changes.
3. **D2.4 bootstrap convention and "all four cells" reading.** Outcome: **accepted, no rerun** (D-D2-15).
   - The verdict line now says the fail rests on the central row, which fails under both the 60-day and the Politis-White block.
   - D-D2-6 now names the "all four cells" reading as this batch's own choice, fixed before the run.
   - With the registered block no cell meets the rule, so D2.4 fails under every reading.
4. **Two infrastructure keys never set to `ran`.** Outcome: **fixed** (D-D2-16). `ran` lines were appended for b128ce005e35997d (development neutral checks) and f487d8b6ab5fd3cc (benchmark runs).
5. **Wording.** Outcome: **fixed**.
   - (a) "Every engine run is cut at its window end" is now "every arm and benchmark run is cut at its window end; the neutral checks run lib_engine.run and are filtered to the window" (D-D2-12). This is in the header and D-D2-1; b_D2.py's docstring keeps the registered wording because its hash is in the keys.
   - (b) The claimed dry run of main() before the rerun cannot be verified from the files. It is now stated as unverified, and nothing rests on it (D-D2-10). The verifier's recomputed keys show that the code on disk is the code that ran.
6. **Two numbers rounded differently in the summary and the verdict table.** Outcome: **fixed**.
   - X20 85 + 25 HIFO is +21.547% unrounded (+21.55% at two decimals), so +21.5% at one decimal. RR 1,000 HIFO is +34.24995% unrounded (+34.25% at two decimals), so +34.2% at one decimal. The first summary had rounded the two-decimal figures a second time.
   - The reading now says "X20 +21.5 to +22.8%" and "RR +32.5 to +34.2%", the same as the verdict table.
   - A check of the other one-decimal figures in the reading against the unrounded values in D2.json found one more case of the same kind: the D2.4 pw-block history cell at 5 years is +1.549 points (+1.55 in the table), so +1.5, not +1.6. It is corrected. Every other figure checked was rounded once.

A second verifier pass raised two findings, both rated minor. Fix round 2 (2026-12-22) changed only b_D2_report.py (the two D2.5 cells of the verdict table and one header sentence) and this log. No arm was rerun, no market data was read, out/D2/D2.json and out/D2/D2_fix1.json are unchanged, and D2 appended no line to out/trials.jsonl. PREREG.md was checked unchanged (SHA-256 2b8d6648...28014ab) before and after.

7. **One share of the PV of tax given for two rates in the D2.5 verdict cells.** Outcome: **fixed**.
   - The D2.5-L10 cell read "-47 USD at 20%, -35 USD at 40% (-0.3% of the PV of tax)". The -0.3% is the 40% share only. The D2.5-L20 cell had the same layout ("-0.0%", also the 40% share).
   - From out/D2/D2.json (85 USD), L = 10%: net -46.73 USD against a PV of tax of 6,352.8 USD at 20% (-0.74%), and -35.36 USD against 12,705.6 USD at 40% (-0.28%). L = 20%: -5.86 USD (-0.09%) at 20% and -4.45 USD (-0.04%) at 40%. These match the verifier's re-derivation.
   - b_D2_report.py now prints one share per rate, at one decimal like the D2.5 detail table: L = 10%: -47 USD (-0.7%) at 20%, -35 USD (-0.3%) at 40%; L = 20%: -6 USD (-0.1%) at 20%, -4 USD (-0.0%) at 40%. RESULTS_D2.md was regenerated from it. The D2.5 detail table and the reading ("-0.7% to -0.0%") were already correct and are unchanged. The arm is output only, so no verdict depends on it.
8. **Verifier disclosure: 5 rows of the full-store V7ns benchmark ledger dated 2026-12-03 to 2026-12-09 (S3) were printed by one of the verifier's own exploratory scripts.** Outcome: **noted; not a D2 defect; no change to D2; the register decision is left to the coordinator.**
   - The read happened in the verifier's script, not in any D2 code. D2's code still reads and prints no S3 value (D-D2-12), and no D2 number or verdict depends on the rows (the verifier's later scripts cut at 2025-12-08).
   - PREREG owes one `vault_open` (in `vault_2025`) for "any batch that reads S3 outcomes" (2.3; the register line is set out in 2.9). D2 did not read them, so this batch appends no `vault_open` line: a line written under D2's name would record a read that D2 did not make. Whether the program-level register counts the verifier's read as one opening is the coordinator's decision under 2.9, as the verifier says.
   - For the coordinator: if it is counted, it enters only the `vault_2025` count that feeds the contamination discount (D6.3), not any family's N (2.9). S3 is already kill-only and was already opened more than 10 times (PREREG 2.3). The rows are V7ns benchmark rows, not a candidate's, and they end on 2026-12-09, before the forward vault starts on 2026-12-13, so the forward vault was not touched.

Final verdicts after fix rounds 1 and 2 (unchanged):
- D2.1-HIFO and D2.1-TAXMIN: passed. Each is listed as a question for the accountant under F20, F40, X20, X40 and RR.
- D2.2: ran, output only. The t* < 50% (never sold) flag is raised.
- D2.3: ran, output only (screening).
- D2.4-HS30: failed. The fail rests on the central row.
- D2.5-L10 and D2.5-L20: ran, output only. Both are upper bounds with negative net value.

#### Deviations of D2 (index: id and first words; full text under "Deviations" in `out/D2/RESULTS_D2.md`)

- D-D2-1 D-D2-9 were fixed in b_D2.py's docstring before the registered run (2.13); none was changed after it. D-D2-10 and D-D2-11 were added after the run, and D-D2-12..D-D2-16 ...
- D-D2-2 Tax kernel. taxlib.after_tax was ported and extended with holding periods, the note's rule types, no-offset and average-cost pooling, and costs in basis and proceeds. ...
- D-D2-3 D2.1. TAXMIN follows PREREG's wording ("the specific lot that minimizes tax at each sale"): a rule-specific per-unit tax order, equal to HIFO under F rules. The note's ...
- D-D2-4 D2.2.
- D-D2-5 D2.3. Drift absorption is applied as D1.3's rule, also at 85 USD without deposits.
- D-D2-6 D2.4. Deviation from 2.8's bootstrap convention: the entry names the note's kernel and rows. They were run on the note's scenario bootstrap (mean block 60 days, 10,000 ...
- D-D2-7 D2.5. No tax feedback. The day-end CEX.IO half-spread comes from 2024-09-30, else 2.2 bp a side. Harvests happen at the daily close.
- D-D2-8 Trials as listed below. No D2 arm is on the proposal list of 2.8 (i). Fix round 1 added one counted variant (`D2-minorder`, D-D2-13) and `ran` lines for two ...
- D-D2-9 Exact engine calibration (decides nothing): see the checks section.
- D-D2-10 Aborted first attempt (2026-12-17 11:46 UTC). The run crashed at the start of D2.2's windows: `deps_for` passed a tz-aware timestamp to `lib.T`.
- D-D2-11 Post-run calibration diagnostic (added after the run; decides nothing). It explains the D-D2-9 gap at 85 + 25 USD (section above) and is counted under its own ...
- D-D2-12 S3 wording (fix round 1, verifier finding 5a). The first report said "every engine run is cut at its window end". Correct: every arm and benchmark run is cut at its ...
- D-D2-13 2.6 minimum-order variant (fix round 1, verifier finding 1). 2.6 asks for the hook result (price-dependent minimum) beside the fixed-lot default at 1,000 USD, and names ...
- D-D2-14 D2.3 classification-hedge number (fix round 1, verifier finding 2). The "v7z under F20 minus V7ns under B45" column is computed on the full-span in-sample history ...
- D-D2-15 D2.4 decision reading (fix round 1, verifier finding 3). The "all four cells" reading and the 60-day block / 10,000 paths (D-D2-6) were fixed in the docstring before the ...
- D-D2-16 Register status lines (fix round 1, verifier finding 4). The development neutral-check key (b128ce005e35997d) and the benchmark-run key of the registered run ...

### 2.14 Batch D3: custody, venue-loss math, venue alarms (deposits_custody_tax-H6, venue_counterparty_risk-H1, -H3, continuous_learning-H8)

Source: `out/D3/RESULTS_D3.md` (SHA-256 5f9f4f17d18ac6ea..., 84627 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (lib.cex_quotes staleness bug; D3.4 rerun) and fix round 2 (6 minor; D3.1 (iii) on expected values, D3.3 Monte Carlo replicates); no verdict changed.

#### Verdict (D3, verbatim)

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D3.1 | venue cap and sweep rule (deposits_custody_tax-H6, merged out_of_box-H15V) | failed: 0 of 32 cells meet the rule on both balance paths. It fails on condition (ii) in every cell, on the owner re-deposit requests that the core's sells of swept BTC force: with quarterly checks the sweeps alone stay at <= 4 a year, but every core sell of swept BTC needs a re-deposit, which takes owner actions to 8 in the worst year (mean 5.3-5.4 a year; more than 4 in 8 of 12 years); monthly checks also exceed 4 on sweeps alone (12 a year). | cells failing (ii) owner actions <= 4/yr: 32/32; (iii) EV > 0 on expected values (D-D3-11): 0/32 (registered realized-delay reading: 7/32); (i) break-even: 0/32 |
| D3.2 | slow solvency-signature alarm L2a (venue_counterparty_risk-H1, merged books_crypto-H7, out_of_box-H12) | failed | pre-S3 false alarms 0.00/yr (bar 0.5); detection of injected gaps >= 60 bp lasting >= 12 h 99.97% (bar 100%); S3: 0.00 false alarms/yr (ok). Both misses are S3-placed (-100 bp, 12 h, from 2026-10-29 21:36 and 2026-10-30 02:07): the real multi-phase S3 episode (a +32 to +103 bp premium from 22:00 to 03:00, then a +84 bp excursion at 09:00) cancels the injected discount and splits the 6-hour run (at most 5 hot hours); pre-S3-placed detection 3961/3961 (see D-D3-10: under section 14's reading the rule is met on pre-S3 data and the S3 masking blocks the proposal until reviewed) |
| D3.3 | venue diversification at size (venue_counterparty_risk-H3) | passed (register bookkeeping): the split pays in 4 of 24 rows, all at p 2%/LGD 100% and only through the median shift (the single venue's CVaR5 is 0; friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path)). H3 as worded (pays at 1,000 USD, not at 85) is not supported: the same rows pay at both sizes | 85 USD: 2/12; 1000 USD: 2/12 (rows = 3 hazards x 2 LGD x 2 fees); Monte Carlo: the 4 paying rows pay in 8 of 8 replicate seeds; the p 1%/LGD 100% rows (at 1,000 USD and at 85 USD) are within Monte Carlo noise of the 0.5-point bar (see the MC table) |
| D3.4-cusum | change detector on venue quality, CUSUM (continuous_learning-H8) | failed (fix round 1; run 1 the same) | realized ARL0 spread 0.013 y, basis 0.006 y (bar [0.7, 1.5] y); median delay for a planted 2x spread 19.0 h (bar 24 h) |
| D3.4-ecusum | change detector on venue quality, e-CUSUM (continuous_learning-H8) | failed (fix round 1; run 1 the same) | realized ARL0 spread 0.013 y, basis 0.009 y (bar [0.7, 1.5] y); median delay for a planted 2x spread 28.0 h (bar 24 h); the ARL band was unattainable by design: c = the design ARL is a lower bound on ARL0, and iid N(0, 1) gives ARL0 7.5 y (spread) and 20.2 y (basis) |

#### Owner summary (D3, verbatim)

- **D3.1 custody sweep (failed).** No sweep rule qualifies. Moving profits above the money put in off CEX.IO pays its fees in expectation in every cell, but the core keeps selling BTC, and each sale of BTC that sits off the venue first needs the owner to send it back. With quarterly sweeps that means up to 8 owner actions a year (about 5.3-5.4 on average) against the limit of 4; monthly sweeps alone are 12 a year. So D3.1 fails on the re-deposit requests forced by the core's sells, not on the sweep alerts. Nothing goes to you as a custody proposal. (The cap used is the money put in so far; a different cap would need its own run.)
- **D3.2 slow solvency alarm L2a (failed as registered).** No false alarm before S3 or in S3, and every injected gap of >= 60 bp lasting >= 12 hours placed before S3 was caught (3961/3961). Two injected gaps placed on 2026-10-29/30 were missed because the real CEX.IO price swings of that night cancelled them. The alarm does not go to shadow without a review; the real test is 180 forward days. Design lesson: a real price offset in the opposite direction can hide a solvency signal.
- **D3.3 second venue (passed only as bookkeeping).** Splitting the core across two venues costs about 2 CAGR points before any failure. It "pays" under the rule only if a venue fails 2% a year and loses everything; then the single-venue median falls and the split comes out ahead. The result is the same at 85 and 1,000 USD, which contradicts the note's claim that it pays only at 1,000 USD. Whether to open a second venue is your decision; your eligibility is not assumed.
- **D3.4 venue-quality change detectors (both failed).** They would alarm every few days, not once a year. The e-CUSUM version could not have passed even on ideal data, because of how its threshold was set. Neither goes to shadow, and a new design needs a new pre-registration.

#### Verification log (D3, verbatim)

**Fix round 1** (after the registered run): the lib.cex_quotes staleness bug (D-D3-9). Outcome: fixed. D3.4 was rerun with a corrected copy, the reruns are counted as variant trials, and neither verdict changed.

**Fix round 2** (adversarial review of fix round 1: six minor findings, no serious one; the verifier independently reproduced the D3.1 replay, the D3.3 historical CAGRs, every D3.4 number and every other D3.2 number):

| # | finding (severity) | outcome |
|---|---|---|
| 1 | D3.1's "failed" rests on counting owner re-deposit requests as alerts in (ii); under a sweeps-only reading every quarterly cell meets (ii) (minor) | **fixed**: the verdict line and the new Owner summary now say that D3.1 fails on the re-deposit requests forced by the core's sells (quarterly: sweeps <= 4 a year, actions up to 8); monthly cells also fail on sweeps alone (12 a year). The pre-set reading (D-D3-4, the stricter one, matching out_of_box-H15V) stands; the post hoc sensitivity table is kept as it was and decides nothing |
| 2 | D3.1 (iii) included a realized, path-dependent delay cost, not logged under 2.14 (minor) | **fixed**: logged as D-D3-11; (iii) is now read on expected values (E[delay cost] = 0, driftless), with the realized delay cost, its driftless SD and the registered EV beside. D3.1 was rerun (variant trial; reproduction exact, max rel. difference 0.0e+00); (iii) holds in all 32 cells; the verdict is unchanged (0 of 32 cells: (ii) fails everywhere) |
| 3 | D3.3 "passed" rests on choices fixed before the run and on Monte Carlo luck; no MC error reported; H3 as worded is not supported (minor) | **fixed**: 8 replicate seeds per capital (D-D3-13, variant trial, decides nothing): the 4 paying rows pay in 8 of 8 replicates each; the table labels them "pays only through the median shift at p 2%/LGD 100%; friction before failure about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path)"; the p 1%/LGD 100% rows (1,000 and 85 USD) are marked as within Monte Carlo noise of the 0.5-point bar; the verdict line and the reading now say that H3 as worded is not supported. The register's "passed" stays the pre-set bookkeeping |
| 4 | The e-CUSUM arm could not meet its ARL0 band even on ideal data (c = the design ARL) (minor) | **fixed** (reporting): stated in the verdict line, in the D3.4 section and as D-D3-12; no rerun (a recalibrated c would be a new design; new PREREG, 2.12) |
| 5 | Fix round 1 read S3 again but added no second vault_open; the program count is inconsistent across batches (minor) | **fixed**: added 'vault opened: research_V0.11 D3 fix round 1' and, because fix round 2 reads S3 for item 6, '... D3 fix round 2' (D-D3-14). This follows the per-run convention of most batches; the coordinator may collapse them to one per batch |
| 6 | RESULTS credited the 2026-10-30 00:00-03:30 +103 bp offset alone for the two S3-placed D3.2 misses (minor) | **fixed**: the narrative is corrected from my own recomputation of the hourly composite gap (table in D3.2, matching the verifier's numbers): the multi-phase S3 episode (22:00-03:00 premium, then a +84.5 bp excursion at 09:00) cancels the injected discount and splits the run at 5 hot hours. Verdict and both readings (D-D3-10) unchanged |

#### Deviations of D3 (index: id and first words; full text under "Deviations" in `out/D3/RESULTS_D3.md`)

- D-D3-1 (common). Quote grid every UTC minute from 2024-09-30 00:00 to the last CEX.IO quote minute; gap definitions are the source note's (venue_counterparty_risk.md Q3/Q5, its ...
- D-D3-2 (D3.2). Daily median over >= 720 minutes, hourly medians over >= 30 minutes; the 6-hour branch on hourly medians (the note's computation) with one sign through the run; ...
- D-D3-3 (D3.4). Hourly streams (mean log half-spread with a 1e-7 floor, crossed minutes dropped; median gap vs Bitstamp); trailing 168-hour median baseline; scale = SD over the ...
- D-D3-4 (D3.1). Cap = the money put in so far (the owner's cap is unknown); swept BTC stays in the core's position off the venue (out_of_box-H15V); check at month or quarter ...
- D-D3-5 (D3.3). Second venue charged its taker fee on every fill (maker included) + 2 bp, as the engine's cex10/cex25 levels, with a 0.00006 BTC minimum and no USD floor; ...
- D-D3-6 (D3.3 minimum at 1,000 USD). PREREG 2.6 makes the fixed 10 USD lot the default at 1,000 USD. D3.3 compares venues by their own lot rules, so its primary run applies ...
- D-D3-7 (D3.1 owner cap). The decision rule needs a cap, which is the owner's choice and unknown; the run uses the money put in so far (D-D3-4). The B* table itself does not ...
- D-D3-8 (downloads). none: no download was needed (all inputs are on disk), so the download log is unchanged.
- D-D3-9 (bug after the run: lib.cex_quotes staleness; fix round 1). lib.cex_quotes computes stale_min from index.asi8 // 60e9, which assumes nanoseconds; under pandas 3.0.5 the ...
- D-D3-10 (D3.2 decision reading). D3.2 places injections "on any day" and asks for 100% detection; section 14 says decision numbers on CEX.IO quotes come from pre-S3 data, with ...
- D-D3-11 (D3.1 condition (iii) read on realized outcomes; fix round 2). PREREG's D3.1 metric is "expected loss avoided minus fees" and its rule asks for "positive expected ...
- D-D3-12 (D3.4 e-CUSUM threshold not calibrated to the band; found after the run, no rerun). D-D3-3 set the e-CUSUM threshold c equal to the design ARL, which is the e-detector's ...
- D-D3-13 (D3.3 Monte Carlo error; fix round 2). The registered D3.3 run used one seed per (start, capital) and reported no Monte Carlo error. Fix round 2 adds 8 replicate seeds ...
- D-D3-14 (vault-open count convention; fix round 2). The registered run counted one vault_open for the batch (2.9's literal wording), although fix round 1 and its post-run ...

### 2.15 Batch D4: short-leg cost screens and venue data (instruments_venues-H13V, -H5, short_leg_small_venue-H5, forward_data_plan-H7, goal_feasibility-H5)

Source: `out/D4/RESULTS_D4.md` (SHA-256 bac73cc6f66f2dd9..., 125586 bytes; cites the PREREG hash: full). Verification-log outcome: 1 serious, 5 minor; **D4.3-a changed from PASSED to FAILED** under the realized reading of the 2023-03-11 mark (coordinator or architect may overrule); labels of D4.4 and D4.5 corrected.

#### Verdict (D4, verbatim)

- **D4.1 instruments_venues-H13V, the inverse-ETF short leg (deterministic): output only (no decision rule); status `ran`.** The share of the S1 short's gain kept is **not decidable on S1**: the S1-venue reference short loses in 2020-21 (gain -15.88 CAGR points at 85 USD; -16.10 at 250, -16.03 at 1,000). Per roll cell at 85 USD, the ETF short's gain vs V7ns (CAGR points; S1 / S2 / 2018-19 / IS) and the share of the reference gain kept where that gain is positive: c -5%/yr: -16.42 / +3.17 (kept 0.66) / +20.55 (kept 0.88 vs stress (i), 0.93 vs (ii)) / +6.44 (kept 0.77); c +0%/yr: -15.95 / +3.95 (kept 0.82) / +21.25 (kept 0.92 vs stress (i), 0.96 vs (ii)) / +7.17 (kept 0.86); c +5%/yr: -15.48 / +4.72 (kept 0.98) / +21.96 (kept 0.95 vs stress (i), 1.00 vs (ii)) / +7.89 (kept 0.95); c +10%/yr: -15.01 / +5.54 (kept 1.15) / +22.66 (kept 0.98 vs stress (i), 1.03 vs (ii)) / +8.62 (kept 1.03). Worst ETF episode at 85 USD (c 0, S1 / S2): -13.51% / -5.94% of equity. Requirement flagged: a broker with US ETF access and fractional shares (whether the owner has one is not assumed).

- **D4.2-HAR instruments_venues-H5, ATM puts (decision cell 1,000 USD, 0.01 BTC lots, VRP 25%):** **not decidable on S1** (S1 reference gain -16.03 CAGR points at 1,000 USD; the put arm's S1 gain -24.56); nothing listed. Readings that decide nothing: ratio of the two S1 gains 1.53; B6.2's convention (gain_arm >= gain_ref - 0.5 |gain_ref|) not met; S2 share kept -0.48; S12 share n/a; 2018-19 shares 0.23 / 0.24; S3 share 0.00.
- **D4.2-HAR instruments_venues-H5, 10% OTM puts (decision cell 1,000 USD, 0.01 BTC lots, VRP 25%):** **not decidable on S1** (S1 reference gain -16.03 CAGR points at 1,000 USD; the put arm's S1 gain -20.48); nothing listed. Readings that decide nothing: ratio of the two S1 gains 1.28; B6.2's convention (gain_arm >= gain_ref - 0.5 |gain_ref|) met; S2 share kept -0.47; S12 share n/a; 2018-19 shares 0.16 / 0.16; S3 share 0.00.
  D4.2-HAR register status `ran` (not decidable on S1 (no gain to keep); nothing listed).
  Under the alternative conventions (D-D4-R6) the outcome is the same, nothing listed: read literally (gain_arm >= 0.5 x gain_ref = -8.02) both put types fail (ATM -24.56, OTM -20.48), which would make the register status `failed` instead of `ran`; under B6.2's convention the OTM put meets the S1 bar, but S1 and S2 are both pass windows (B6 shared) and its S2 share is -0.47 (S2 reference gain positive), and its S3 estimate is 0 (no put is bought at S3 prices: a zero S3 estimate kills, 2.3).

- **D4.2-DVOL (descriptive arm, IV = DVOL, from 2021-03-24): ran.** Gain vs V7ns at 1,000 USD with lots (S1d / S2 / S12d): ATM -12.41 / +1.57 / -2.94, OTM -8.74 / +0.64 / -1.94 CAGR points; reference gains -15.23 / +4.81 / -0.11.

- **D4.3-a short_leg_small_venue-H5, OKX lending on idle cash: FAILED (fix round 1; the registered run recorded PASSED).** The verdict turns on how PREREG D4.3's "plus a -12% one-day mark on cash on 2023-03-11" is read (verifier finding 1). **Read as a realized loss** (12% of the cash held at the end of 2023-03-11 is lost and stays lost; the reading this fix round adopts, D-D4-R1): net Delta CAGR at hazard 2% (2022-01..2025-12-08) 85 USD -0.99 points (bar +0.5); 250 USD -1.08 points (bar +0.5) (1,000 USD -1.09); gross -0.61 / -0.70 / -0.71; the mark costs 6.2% of the account at 85 and 250 USD (cash share 0.52 that day). **Read as a valuation that recovers the next day** (the registered D-D4-8): 85 USD +1.10; 250 USD +1.10, a pass only "conditional on the 2023-03-11 mark being temporary". S3 has no mark day: +0.41 / +0.40 under both readings. Which reading the text binds is the coordinator's / architect's decision under 2.14; the batch adopts the realized one because the PREREG lists the mark as a term of net Delta CAGR, the entry's only output, the merged hypothesis asks for a yield "net of ... a depeg stress", and arm (b) of the same entry uses the same phrase as a realized loss that enters its decision cell. Under either reading the yield does not cover the single-venue design's own costs, which the registered arm does not charge (D-D4-R2): with the core at a 0.10% spot fee the net is -1.49 (85) / -1.61 (250 USD) even with the temporary mark, and a one-time move of the account at 3.6 USD + 0.10% alone gives -0.52 (85) / +0.53 (250 USD). No row in the venue decision table under the adopted reading; if the coordinator / architect keeps the temporary reading, the row is the conditional one drafted under the owner notes. Printed beside the V0.05 cash-and-carry result (`trials.BACKFILL` carry: 'cash and carry (V0.05)', status failed, note '3-5% in 2025-26, as the interest'); the bot earns no interest on idle cash (`no_rf`), so the yield is compared with 0.

- **D4.3-b Hyperliquid carry on idle cash: FAILED.** Net Delta CAGR in the decision cell (hazard 2%, peg mark -5% at peg hazard 2%, 3.6 USD transfer, 0.10% conversion; 2023-05-12..2025-12-08): 85 USD -48.58 points (peg hazard 1%: -48.57; S3 -42.99); 250 USD -17.42 points (peg hazard 1%: -17.42; S3 -13.14); sizes meeting the rule: none. No row. Compared with 0 (no_rf), beside the same BACKFILL carry line.

- **D4.4 forward_data_plan-H7, Binance funding as the proxy: FAILED.** Hyperliquid (2023-05-12..2025-12-08): mean difference +8.17 points a year (bar |.| <= 2), daily correlation 0.721, funding P&L difference -0.039 points a year against a short-leg gain of -3.13 (ratio n/a, bar 0.10) -> Hyperliquid funding is used where it exists (from 2023-05-12) and the gap is reported; its S3 part: rule not met in S3 (same direction as WHL): mean difference +2.16 points a year against +8.17 on WHL (label corrected in fix round 1; the registered text said 'contradicted in S3 (kill-only)'). Kraken PF (S3 only, 2025-12-11..2026-11-30): mean difference +0.15, P&L difference -0.125 vs gain 17.73 -> not contradicted in S3 (S3-only evidence cannot support the proxy, 2.3). The verdict is the same if the short's gain is taken as a CAGR gain instead of the arithmetic short-leg P&L (D-D4-R6): Hyperliquid fails the mean-difference condition on its own (+8.17 > 2), so no gain convention can make it pass.

- **D4.5 goal_feasibility-H5, V7short_HL: FAILED.** Improvement in P(cliff at 52 USD within 3 years) / in the worst-10% 3-year MaxDD, points, bars 3 / 2: S1 source -5.8 / -4.5, S2 source -8.1 / -6.3; both windows met: False; stress improvements (cliff / MaxDD) +0.1 / -3.8 under stress (i) and -0.5 / -4.1 under (ii): a stress improvement is negative (True), i.e. mostly the same sign as the negative S1 and S2 effects, not a reversal of them; S3 improvements +2.6 / +10.6: both positive (True), i.e. opposite in sign to the S1 and S2 effects. Both kill rules apply only to a variant that passed S1 and S2 (B6 shared, 2.3), so they are moot here (labels corrected in fix round 1; the registered text said 'reversed under a 2018-19 stress: True; S3 of the same sign: True'). TWR drawdown instead of the account drawdown (D-D4-R6): S1 -0.2, S2 +1.1 (bar 2): fails too, and the cliff condition fails in both windows; same verdict. Pooled S12 source (decides nothing): -8.6 / -4.6.
- **D4.5 goal_feasibility-H5, V7short_KRapp: FAILED.** Improvement in P(cliff at 52 USD within 3 years) / in the worst-10% 3-year MaxDD, points, bars 3 / 2: S1 source -6.0 / -4.7, S2 source -8.7 / -6.8; both windows met: False; stress improvements (cliff / MaxDD) -0.2 / -4.0 under stress (i) and -0.9 / -4.4 under (ii): a stress improvement is negative (True), i.e. mostly the same sign as the negative S1 and S2 effects, not a reversal of them; S3 improvements +2.2 / +9.6: both positive (True), i.e. opposite in sign to the S1 and S2 effects. Both kill rules apply only to a variant that passed S1 and S2 (B6 shared, 2.3), so they are moot here (labels corrected in fix round 1; the registered text said 'reversed under a 2018-19 stress: True; S3 of the same sign: True'). TWR drawdown instead of the account drawdown (D-D4-R6): S1 -0.3, S2 +0.7 (bar 2): fails too, and the cliff condition fails in both windows; same verdict. Pooled S12 source (decides nothing): -9.0 / -4.9.
  D4.5 register status `failed`; no risk value is stated in the goal card.

- **Vault:** counted (S3 outcomes read, kill-only and reported; Kraken funding lies inside S3); one `vault_open` trial (vault_2025). S3 numbers below are kill-only and sit beside the contamination discount of D6.3 (an S3 annualized SR or t below 2.59 is consistent with selection noise).

- **Borderline (coordinator decision on A5):** D4 uses no 2.7 crash-registry event and no crash-day definition, so there is no borderline set to print.

- **Consequences (2.12):** nothing in D4 changes a live parameter. D4.2 can only list a forward item, D4.3 only adds a row to the venue decision table (moving cash is the owner's decision), D4.4 only fixes which funding series later backtests use, D4.5 only states a risk value in the owner's goal card. After fix round 1 no D4 entry adds anything: D4.3-a's row exists only if the coordinator / architect keeps the temporary reading of the 2023-03-11 mark, and then only as the conditional row drafted under the owner notes.

#### Verification log (D4, verbatim)

Fix round 1 (2026-12-22; b_D4_fix1.py, 95 counted engine runs). Findings of the adversarial verifier on the first D4 report and their outcomes.

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | serious | D4.3-a, the batch's only PASS, holds only because PREREG D4.3's "-12% one-day mark on cash on 2023-03-11" was read as a valuation that recovers the next day (D-D4-8), under which the term cannot change net Delta CAGR, the entry's only output; arm (b) reads the same phrase as a realized loss (D-D4-9); RESULTS did not say the pass depends on this. | **Fixed; verdict changed to FAILED (D-D4-R1).** Both readings computed with fresh registered engine runs rather than by rescaling (D4.3-a-fix1): temporary +1.10 / +1.10 (85 / 250 USD, registered numbers reproduced, max abs difference 0); realized -0.99 / -1.08 (1,000 USD -1.09, gross -0.71). The verifier's estimates (1,000 USD gross -0.75, net -1.13; 85 USD about -1.24) match a pure rescale of the registered path after the mark; the engine path is not a pure rescale (end value 0.9442 of the temporary run's at 85 USD against 0.9377 for a rescale; 0.9416 against 0.9404 at 1,000 USD; likely because the loss raises the BTC share until V7ns's next rebalance and BTC rose after 2023-03-11, an inference not decomposed), so the exact figures are a little less negative; the cash share that day and the marked day's return match the verifier's (0.497 and -5.06% at 1,000 USD). Every reading fails the +0.5 bar except the temporary one. The batch adopts the realized reading (the mark is a term of net Delta CAGR; the merged hypothesis asks for a yield net of a depeg stress; arm (b) uses the same phrase as a realized loss in its decision cell) and records it as a 2.14 departure from D-D4-8; the coordinator / architect may confirm it or keep the registered reading, in which case the pass is labelled "conditional on the 2023-03-11 mark being temporary" and the venue-table row (drafted in the owner notes) carries that label and the fee and transfer sensitivity. Why the two arms read the phrase differently is explained in the D4.3 section. Register: D4.3-a-fix1 `failed`; one `failed` line appended to the original D4.3-a key. |
| 2 | minor | The D4.1 tracking-gap table was labelled IS 2018-01-01..2025-12-08 but held the S3 episodes too (closes to 2026-12-10). | **Fixed (D-D4-R4).** Re-cut from the same NAV arrays (D4.1-track-fix1, no engine run): IS (c 0) 21 episodes, mean +1.18, median -0.07, 5th / 95th pct -3.84 / +6.79 (the verifier's own 21, +1.18, -0.07, -3.84, +6.79); S3 printed separately (4 closed episodes); the registered table is kept, relabelled 2018-01-01..2026-12-10 (IS + S3), and reproduced (max abs difference 0). Descriptive; no verdict changes. |
| 3 | minor | Two D4.5 labels said the opposite of the numbers: 'reversed under a 2018-19 stress: True' and 'S3 of the same sign: True' compared the stress and S3 improvements with 0, not with the observed (negative) S1 and S2 effects. | **Fixed (D-D4-R5), wording only.** The verdict lines now print the stress and S3 improvements and say that the stress improvements are mostly of the same sign as the negative S1 and S2 effects (not a reversal) and that the S3 improvements are positive (opposite in sign), and that both kill rules apply only to a variant that passed S1 and S2, so they are moot. The registered D4.json keeps its field names (stress_reversed = any stress improvement < 0; s3_same_sign = both S3 improvements > 0). Verdict unchanged (FAILED for both variants). |
| 4 | minor | D4.4 labelled Hyperliquid's S3 part 'contradicted in S3' although its S3 gap has the same sign as the decision window's (2.3 keeps the label for an opposite-sign S3 effect more than 1 SE from zero). | **Fixed (D-D4-R5), wording only.** Relabelled "rule not met in S3 (same direction as WHL)" (HL3 mean difference +2.16 against +8.17 on WHL). The register note never carried the label. Verdict unchanged (FAILED: Hyperliquid's own funding is used where it exists). |
| 5 | minor | The D4.3-a venue-table row lacked the scale of the caveat that the arm earns OKX lending while the core keeps CEX.IO's 0% fee and pays no transfer. | **Fixed (D-D4-R2).** A sensitivity table (D4.3-a-sens-fix1, 42 engine runs; decides nothing): core at a 0.10% spot fee, net at hazard 2% -1.49 / -1.61 / -1.63 (85 / 250 / 1,000 USD, temporary mark; the verifier's 1,000 USD -1.63 reproduced); a one-time 3.6 USD + 0.10% move alone -0.52 / +0.53 / +0.94; both readings and all four transfer cells printed. The draft venue-table row carries these numbers next to the +1.10. |
| 6 | minor | Conventions disclosed but affecting readability: D4.2-HAR registered `ran` although the literal share rule fails for both put types; D4.5's worst-10% MaxDD is the account drawdown (with drag and costs) while goal_feasibility's is a TWR drawdown; D4.4's short gain is arithmetic while D4.1 and D4.2 use CAGR gains. | **Fixed (D-D4-R6), one sentence each, no rerun.** D4.2-HAR: under the literal rule both types fail (status would be `failed`, not `ran`); under B6.2's convention OTM meets S1 but its S2 share is negative and its S3 estimate 0; nothing is listed under any reading. D4.5: the TWR improvement fails too (S1 negative, S2 below 2), and the cliff condition fails in both windows. D4.4: Hyperliquid fails the mean-difference condition on its own (+8.17 > 2), so no gain convention changes it. The register status of D4.2-HAR stays `ran` (B6's D-B6-15 precedent). |

Fix round 1 checks (differences only): mark engine with no mark vs b_D4's engine, max relative difference of the daily value 0 (85 and 1,000 USD at cex0, 85 USD at cex10); days before 2023-03-11 identical in the realized runs (0); arm (b) and the registered arm (a) cells reproduced as above.

#### Deviations of D4 (index: id and first words; full text under "Deviations" in `out/D4/RESULTS_D4.md`)

- D-D4-1 ENGINE. The B6 engine (b6_short: the frozen engine, lib_engine.SHORT_PATTERNS, then b6_short.ENG_B6_PATTERNS, all imported, not copied: CEX.IO's price-dependent core ...
- D-D4-2 WINDOWS (B6 shared, D-B6-2). Every series is a fresh engine run from its window's first day at the stated capital, cut at the window's end: stress 2018-01-01..2019-12-31 ...
- D-D4-3 "S1's GAIN" AND A NON-POSITIVE GAIN. "S1's gain" = CAGR(reference) - CAGR(V7ns) on 2020-2021 (B6 shared), the reference being B6's S1-venue reference (D-B6-6): V7ns core ...
- D-D4-4 MINIMUM ORDERS (2.6). Core: lib_engine.min_rule_X(capital) (85, 250 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD: the fixed 10).
- D-D4-5 D4.1 ETF. NYSE trading days 2017-12-01..2026-12-10: weekdays minus the full-day holidays by rule (b8_addons.nyse_closures_by_rule, copied: New Year (observed; not when ...
- D-D4-6 D4.2 PUTS. Black-Scholes with r = 0 and forward = spot (the engine's 5-minute close), put on 1 BTC notional; ATM K = S, 10% OTM K = 0.9 S, 30 calendar days. Bought at ...
- D-D4-7 D4.2 SIZE AND DECISION CELL. At 85 and 250 USD a 0.01 BTC lot exceeds V7's short notional at every price since 2018, so the lot arms buy nothing there; the rule's own ...
- D-D4-8 D4.3 (a) OKX LENDING. V7ns (cex0) with the OKX USDT lendingRate (daily mean of the hourly history, cache/b6_okx_lending.csv, B6) x 0.9 as its cash yield, paid on all ...
- D-D4-9 D4.3 (b) HYPERLIQUID CARRY. The core is V7ns at CEX.IO; the account's value (and the core's target base) is CEX.IO cash + BTC + the Hyperliquid balance + cash in ...
- D-D4-10 D4.4 FUNDING PROXY. Series: Binance BTCUSDT (lib.funding, to 2026-11-30), Hyperliquid (cache/b6_hl_funding.csv from lib.hl_funding; 8-hourly prints of the 8-hour rate ...
- D-D4-11 D4.5 MONTE CARLO (port of goal_feasibility code/mc.py and mc2.py, scratch, read once). Series at 85 USD, fresh per window, hook (ii): V7ns; V7short_HL (goal_feasibility ...
- D-D4-12 DATA. Downloads none expected: Hyperliquid funding and OKX lending come from B6's caches (fetched through lib.hl_funding and B6's logged client); Kraken ...
- D-D4-13 BORDERLINE (coordinator decision on A5). D4 uses no 2.7 registry event and no crash-day definition, so there is no borderline set to print (stated in RESULTS_D4.md).
- D-D4-14 TRIALS. One registered trial per entry and listed arm: D4.1, D4.2-HAR, D4.2-DVOL, D4.3-a, D4.3-b, D4.4, D4.5 (family deterministic), each updated `ran` and then, where a ...
- D-D4-15 ABORTED ATTEMPT 1 (logged after it happened, 2.14). The first registered run (12:52-12:55 UTC) crashed in the D4.2 put-array construction (the array Black-Scholes ...
- D-D4-R1 D4.3 (a) THE 2023-03-11 MARK IS READ AS A REALIZED LOSS (verifier finding 1, serious). D-D4-8 read PREREG D4.3's "plus a -12% one-day mark on cash on 2023-03-11" as a ...
- D-D4-R2 D4.3 (a) VENUE FEE AND TRANSFER SENSITIVITY (verifier finding 5; reported, decides nothing). The registered arm earns OKX lending on the cash while the core still trades ...
- D-D4-R3 D4.3 (b) RERUN (2.14: a fix that changes an entry's results reruns all its arms). Arm (b)'s code is unchanged; it is rerun through b_D4's own engine and analysis and ...
- D-D4-R4 D4.1 TRACKING-GAP TABLE BY WINDOW (verifier finding 2). The registered table was labelled "IS 2018-01-01..2025-12-08" but its episodes ran on the NYSE closes to ...
- D-D4-R5 LABELS (verifier findings 3 and 4; numbers unchanged). D4.5: the registered flags compared the stress and S3 improvements with 0 (improvement claimed > 0), not with the ...
- D-D4-R6 CONVENTIONS (verifier finding 6; no rerun). Each verdict is stated under the alternative convention the verifier names: D4.2-HAR's literal share rule, D4.5's TWR ...
- D-D4-R7 TRIALS. Registered before any run (family deterministic, kind variant): D4.3-a-fix1 (arm (a) rerun, both readings), D4.3-a-sens-fix1 (D-D4-R2), D4.3-b-fix1 (D-D4-R3), ...

### 2.16 Batch D5: forward-test machinery A (methodology-H1, -H2, -H3, -H14V, -H15V, -H17V)

Source: `out/D5/RESULTS_D5.md` (SHA-256 416ce0a31850ab93..., 111462 bytes; cites the PREREG hash: full). Verification-log outcome: verification round 2: 1 serious (null-construction dependence, chosen after run 1 was read) and minor findings; joint-world bug fixed and every arm rerun; construction sensitivity reported; D5.2 and D5.3 adoptions marked for owner or architect review.

#### Verdict (D5, verbatim)

| entry | decision rule met | consequence |
|---|---|---|
| D5.1 methodology-H1 (promotion test) | no | condition not met in every published-series world (table D5.1) |
| D5.2 methodology-H2 (+H16V, variance validity) | yes | iid variance is banned in research at once; banning it in the loop is an owner proposal (2.12) |
| D5.3 methodology-H3 (betting e-process) | yes | the betting e-process is the harm e-process of 2.10 |
| D5.4 methodology-H14V (fixed-b HAC) | no | the rule for keeping fixed-b is not met (table D5.4) |
| D5.5 methodology-H15V (boundaries) | no | no candidate is valid in every D5.5 world; 2.10 stays as written (LD-OBF) and the size distortion is reported; the t-based form (tLD) is used for the operating characteristics below |
| D5.6 methodology-H17V (mSPRT mixing scale) | no | r = 0.1 is kept (gain below 10% or validity not met) |

**Dependence on the null construction (fix round, F1; read with every verdict above).** The bootstrap worlds are the only decision worlds of D5.1, D5.2 and D5.4 and part of those of D5.3, D5.5 and D5.6. The verdicts above use the registered sign-preserving construction (D-D5-2), which was chosen after run 1's results had been read (D-D5-17) and is not the construction section 19 names. The same decision rules applied to the same bootstrap days under run 1's active-day shift (A) and under section 19's literal construction (C: dust-level days snapped to 0, constant demeaning, constant drift) give (section "Null-construction sensitivity"; post hoc, selects nothing):

| entry | run 1, active shift (A) | section 19 literal (C) | registered, sign-preserving (P) |
|---|---|---|---|
| D5.1 | not met | not met | not met |
| D5.2 | met | not met | met |
| D5.3 | not met (wr) | not met (wr) | met (bet) |
| D5.4 | not met | not met | not met |
| D5.5 | not met (tLD) | not met (tLD) | not met (tLD) |
| D5.6 | not met | not met | not met |

Entries whose verdict or choice differs across the three constructions: D5.2, D5.3. **D5.3's adoption of the betting e-process as the harm and kill e-process of 2.10 rests on the post-hoc sign-preserving construction** (run 1 selected wr, the literal construction selects wr); it is marked for owner or architect review before D5b runs and before any family's vault record is hashed (D5_choices.json, key review). Under A and C, wr is only 2.10's mechanical fallback: in the V7 world no harm e-process is valid under either (false kill within 730 days, bet / mSPRT / WR: A 0.271 / 0.289 / 0.242, C 0.422 / 0.474 / 0.470), because both constructions turn V7's zero and interest-only days into same-sign stretches in the harm direction (table S2: return harm bound 0.362 under A and 0.586 under C). So neither construction shows that WR is better than the betting e-process, only that the V7 null it builds is unusable for the harm side. **D5.2's ban of iid variance also rests on the construction**: it is met under P (iid variance fails only in V7: GST 0.077, mSPRT 0.148) and under A, but not under C, where in v7z and v7q every variance estimator, NW and weekly sums included, exceeds 5% in the GST and the mSPRT (table S3), because of the constant windows C creates. The ban only removes a tool from research, and its loop version is an owner proposal anyway (2.12), but it is under the same review. The other choices written for D5b (tLD boundaries, fixed-b variance, r = 0.1) are 2.10 as written; no D5 rule switches them under any of the three constructions.

Choices written for D5b and the vault specs (out/D5/D5_choices.json): boundary method **tLD**; harm e-process **bet**; variance: fixed-b HAC, Bartlett, b = 0.1 (2.8) -- D5.4 did not confirm it; see RESULTS_D5.md; iid variance banned in research: True; r* adopted: False.

**D5b** (post-B, per family) is not run by this batch: its inputs (the B batches' in-sample family effects) do not exist yet. It runs after the B batches that create shadow families and before any family's vault record is hashed, with the choices above (b_D5.d5b_plan is a stub that refuses to run).

#### Verification log (D5, verbatim)

Round 2 (adversarial verifier, 2026-12-16): each issue and its outcome in the fix round.

Hand edits after the fix run (documentation only; no number was changed; b_D5_report.py was not edited after the run, so the code SHA-256 in Files is the one that ran): the verdict caveat gained the D5.2 and V7 harm-side sentences; the Reading gained the V7 harm-side bullet; the pair-world wording in the OC note, A1 and D-D5-18 now says what the saturated rows describe; the Run history's change of the pair rows is split into rates and days; D-D5-17 names the Run history section; D-D5-13 says the development check ran twice, not once; A8 and row 1 below name the per-construction verdict of D5.2. D5_choices.json's review key gained the matching D5.2 and harm-side notes.

| # | severity | issue | outcome |
|---|---|---|---|
| 1 | serious | The published-series decision worlds depend on the null construction, which was chosen after run 1's results had been read (D-D5-17) and departs from section 19; prop_demean's docstring and D-D5-2 claimed it keeps every structural feature (it doubles the skewness of x for v7z and v7q and flips V7's); the 'fixed-b very conservative' finding and A6(a) rested on it; D5.3's verdict flipped between constructions; no sensitivity analysis. | Fixed (disclosure; registered arms unchanged): section 'Null-construction sensitivity' with S1 moments, S2 two-sided sizes for P, A, C and C0, S3 decision-relevant numbers for A, C and P (C = section 19's literal construction, all arms rerun on the same bootstrap days as counted variants); verdicts per construction beside the verdict table (D5.3: A not met (wr), C not met (wr), P met (bet)); prop_demean docstring and D-D5-2 corrected; A6(a) and the run-2 'very conservative' reading restated as construction-dependent with the lower-tail (harm-side) sizes; D5.3's adoption of bet marked for owner or architect review before D5b and before any vault record is hashed (verdict caveat, D5_choices.json key review); D5.2's ban (met under P and A, not under C) flagged the same way; under A and C no harm e-process is valid in the V7 world, so their wr is 2.10's mechanical fallback, not evidence for WR (verdict caveat); D-D5-20. |
| 2 | minor | Bug: joint_world planted the IR on d with the raw d's SD instead of the world's (about 61x for v7z and v7q); A1's diagnosis incomplete; d5b_plan defaulted to these worlds. | Fixed: joint_world scales by sd_d_w (the world's own SD); every arm rerun as a counted variant (2.14); unchanged arms reproduce run 2 exactly (True); A1 corrected (the bug plus saturation whenever c >= 1, i.e. IR 2-3 in all three pair worlds); d5b_plan has no default worlds; D-D5-18. |
| 3 | minor | A4: "28-38% of crossing runs are not promoted" were shares of all runs. | Fixed: A4 now gives the share of crossing runs (computed from the fix-round rows) and labels the shares of all runs. |
| 4 | minor | The proportional plant reshapes the alternative; its strength (c) was not stated. | Fixed: c per world and IR in the D5.1 power table, beside the D5.4 table, in table S1 and in D-D5-2; the saturation at c >= 1 is stated. |
| 5 | minor | Section 19's 143 loop rules are not used by D5 and not mentioned. | Fixed: deviation D-D5-19 (not rebuilt by D5; the rebuild is D6.2's; adding them now would be post hoc). |
| 6 | minor (record) | Blinding slip D-D5-13, r* unchecked against the typeset equation (D-D5-6), aborted attempt counted (D-D5-16). | No change beyond what was disclosed; r* is still unchecked against the paper (arxiv.org is not an allowed host). D-D5-13 gains the fix round's development note. |
| 7 | none | Verification summary (hashes, slicing, verdict booleans, key numbers reproduce independently). | Nothing to fix. The fix run reproduces run 2 exactly for every unchanged arm, and the tails table's P rows reproduce the registered fixed-test numbers (max abs difference 0.0e+00). |

#### Deviations of D5 (index: id and first words; full text under "Deviations" in `out/D5/RESULTS_D5.md`)

- D-D5-1 seqtest snapshot. app/seqtest.py is not among the modules batch L snapshotted (lib does not import it). D5 copied it once, read-only, to cache/D5_snapshot/seqtest.py ...
- D-D5-2 Structural zero days: demeaning and planting in proportion to each day's magnitude. The published difference series are exactly 0 on 70%, 68% and 57% of days (v7z, v7q, ...
- D-D5-3 Identical days. /r_a - r_b/ < 1e-9 is set to exactly 0 in x and d: the engine value series carry float noise down to 1e-16 (and d down to 1e-21).
- D-D5-4 Zero-variance looks. A look or fixed test whose variance estimate is <= 1e-18 is uninformative (t = 0); lib.fixedb_t would divide by 1e-300. The mSPRT keeps seqtest's ...
- D-D5-5 Vectorized statistics. The variance estimators, fixed-b and Newey-West t, the mSPRT, the e-processes and the GST are re-implemented in b_D5.py for 10,000 x 730-day paths ...
- D-D5-6 r* not checked against the typeset equation. arxiv.org is not an allowed host, so Johari et al. eq. (12) could not be read here; r* uses the methodology note's reading, ...
- D-D5-7 Operational readings fixed before the run (PREREG leaves them open): (a) looks: a family starting on a grid date looks at days 28, 56, ..., 728 (26 looks, information ...
- D-D5-8 Betting e-process with an unknown scale. C4 clipped at +-6 known SDs; the vault does not know the SD, so D5's betting e-process uses B_t = 6 x the running SD of the past ...
- D-D5-9 A/A placebo (methodology-H16V) construction. V7ns reconstructed as exposure_t x BTC return_t (the hold series of batch L; correlation 0.9925 with the engine's V7ns ...
- D-D5-10 Wang-Ramdas e-process. The closed-form scale-invariant normal mixture (Lai), prior delta ~ N(0, 1/c), c = 1/0.1^2 = 100, two-sided mixture with the harm-sign condition ...
- D-D5-11 Fixed-horizon critical values. Bartlett: the KV polynomial of lib (b = 0.1: 1.866, b = 0.2: 2.092). QS: lib simulates a limit that is not in batch L's cache, so D5 ...
- D-D5-12 Alpha split across families. Reported only (no D5 decision rule names it); no futility and no floor, so the FWER printed is an upper bound for the full rule.
- D-D5-13 Development and blinding (2.13). The code was developed on synthetic series in throw-away registers (lib.temp_register) at 500-1,000 runs. The code paths of the ...
- D-D5-14 D5b not run. D5b is a post-B step (section 19, 2.10); b_D5.d5b_plan is a stub that refuses to run. Open point for D5b: 2.10 names the family's in-sample mean d_t and ...
- D-D5-15 Sample. Worlds use S1 + S2 (2014-01-01..2025-12-08) at 85 USD, cex0; S3 is not read (no vault_open). The 85 USD paths start in 2014 (D-L18); the difference series are ...
- D-D5-16 Aborted first attempt. The first registered run was stopped by this batch after 2 of 19 worlds (iid, t3; nothing printed but timings) when the pre-run validation showed ...
- D-D5-17 World-construction bug found after run 1; all arms rerun (2.14). Run 1 (complete, registered, every arm) demeaned the published difference series by subtracting the mean ...
- D-D5-18 Bug F2 (found by the round-2 verifier): the planted IR on d_t in the published-pair joint worlds was scaled by the wrong SD; all arms rerun (2.14). joint_world planted d ...
- D-D5-19 The 143 loop rules are not among D5's worlds. Section 19's preamble lists "the 143 loop rules where D6.2 can rebuild them" among the published series for the null worlds ...
- D-D5-20 Null-construction sensitivity (fix round F1; post hoc, counted). The round-2 verifier showed that the decision-world numbers depend on how the published series is made ...
- D-D5-21 IR scale on the x side. Single bootstrap worlds, the J_ x side and the lib.synthetic() worlds scale the planted IR by the raw published series' SD; the SD of the ...

### 2.17 Batch D5b: forward-vault power and MDE per family (post-B step of D5)

Source: `out/D5b/RESULTS_D5b.md` (SHA-256 035b2e161fcd3718..., 59911 bytes; cites the PREREG hash: full). Verification-log outcome: two rounds; round 1 census and wording, round 2 plan rescaled to the in-sample (long-run) scale as one counted variant; the label (forward-descriptive) did not change.

#### Outcome (D5b, verbatim)

- **Shadow families to plan: 0.** No arm of B1-B10 in a money family (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) passed (46 money-family arm records in the register: 2 archived, 29 failed, 15 ran). So D5b plans no family: section 19 and 2.9 count one D5b trial per family it plans, so zero family trials; the umbrella record of vault_2026 lists no shadow family from this PREREG, and no alpha share is assigned to one. B3, B8 and B9 say so in a batch-level sentence of their own RESULTS files; the other 7 (B1, B2, B4, B5, B6, B7, B10) have no batch-level statement of what enters the vault, so their census rests on the register, cross-checked against their quoted verdict lines (census below).
- **One weight-0 source record planned: B7.5-4h** (the only passed arm of B1-B10 outside family deterministic; B7: a weight-0 band source, no owner proposal, scored in the forward vault at all four 4-hour phases). 2.10 gives each weight-0 source that could be raised above weight 0 a vault record whose spec carries 'power statement and label (D5b)'; section 19 defines D5b's computation only for risk and return families, so this plan is an interpretation (D-D5b-2) for owner or architect confirmation before the record is hashed. Endpoint: the interval score of the 4-hour 80% band against R53 (2.10's score for bands); rule: the 2.10 (b) form. In-sample effect (S1 + S2): annual IR 1.017 (registered 00 UTC phase; interval score 0.49% lower than R53's) and 0.850 (four phases pooled; interval score 0.29% lower); planted at half: IR 0.509 / 0.425 on the in-sample (long-run) scale of each world (fix round 2, D-D5b-10). Other ways of combining S1 and S2 give other in-sample IRs (up to 1.65 unhalved: S2 only, pooled); at half of each, the power on the in-sample scale is at most 0.259 in any world, so the label does not depend on the combination (D-D5b-3). Planted unhalved (not the 2.10 rule), the power stays below 0.80 in every world (largest 0.790: S2 only, pooled, in bs_V7; within Monte Carlo error of 0.80 (SE 0.004)); the smallest MDE80 on the in-sample scale is 1.66 (bs_V7), not fix round 1's 2.04 in D5's units. **Power of the full rule within its 730-day box at alpha 0.05: 0.036-0.146 (registered) and 0.027-0.124 (pooled) across D5's seven worlds (fix round 2, in-sample scale; the registered run's D5-unit figures were 0.044-0.146 and 0.034-0.124). Label: forward-descriptive** (power below 0.80 in every world: registered True, pooled True; at any smaller alpha share the power is lower still). MDE at 80% power: see the B7.5-4h section. False harm stop at a zero return difference: not applicable (no money moves).
- **D5 review flags** (D5_choices.json, review): the harm e-process (bet, chosen under the post-hoc sign-preserving construction; WR is 2.10's fallback), the worlds of a risk family's d_t (open point A2) and the construction dependence of the published-series worlds are still open for the owner or architect. With no family to plan they change no D5b number; the source plan prints its power and MDE under both e-processes (kill as a competing stop) and in every D5 world, and its label is the same in all of them.

#### Vault spec fields written by D5b (for the V0.11 vault code; this research edits nothing in app/) (D5b, verbatim)

- **Umbrella `vault_2026`**: shadow families from this PREREG: none (D5b planned 0). Weight-0 sources that could be raised above weight 0 from this PREREG: B7.5-4h; alpha per source 0.05 / m_sources (Bonferroni, Maurer-Bretz recycling), m_sources fixed by the umbrella spec.
- **`vault_2026_B7_5-4h`** (start: the UTC day after its record is hashed; first_eval: the first grid date after that): endpoint the interval score of the 4-hour 80% PID band vs R53, scored at all four 4-hour phases (B7); benchmark R53 (the bot's band); alpha share 0.05 / m_sources; power statement: power of the 2.10 (b)-form rule within 730 days at half the in-sample effect 0.036-0.146 (registered phase) / 0.027-0.124 (pooled) at alpha 0.05 across D5's worlds (plant on the in-sample scale of each world, fix round 2); MDE80 IR 1.66-2.10 on the in-sample scale (not reached on the grid in bs_v7z, bs_v7q) at alpha 0.05; false harm stop: not applicable; label: **forward-descriptive**; endpoint and rule are interpretation D-D5b-2, pending owner or architect confirmation. Precondition: the D5 review flags (D-D5b-5) and D-D5b-2 are settled by the owner or architect before this record, or any other vault record, is hashed.

#### Verification log (D5b, verbatim)

**Round 1.** Adversarial verification of batch D5b (first round; six findings, all minor, no serious finding). Each finding and its outcome:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | The census counted only F-CRASH, F-VOL and F-DIST passes as weight-0 sources and left out F-EXEC, though 2.10 lists fill models among the weight-0 forecast sources scored in the vault (latent; no effect today). | **Fixed** (D-D5b-8). F-EXEC added to b_D5b.FORECAST; every B family is now classified (money, forecast, or no vault record) with a run-time assertion, and a pass in a family without a vault consequence must be a reviewed one (B10.1 only). Census rerun in fix round 1: F-EXEC passes 0 (asserted), shadow-family passes 0, weight-0 sources B7.5-4h: equal to the registered run. No simulated number depends on the census, so no simulation was rerun and no trial added (2.14). |
| 2 | minor | B5's quoted 'consequence line' was a table-row prefix, not a statement of what B5 creates, so 'found verbatim' proved nothing for B5. | **Fixed.** B5's RESULTS file has no batch-level statement of what enters the vault, so the B5 row is now labelled 'checked by the register only', and its quotes are the verdict and consequence cells of the B5 arms whose pass would create a forward item (B5.1-policy: fail, maker-first stays; B5.2: fail, the quote-crossing rule stays; B5.6-guard: not testable before S3; B5.6-basis_window: fail), all found verbatim in the fix round. The register carries the B5 census: no F-EXEC arm has a final status of passed (finding 1). |
| 3 | minor | D5b ran before the owner or architect review that D5_choices.json requests 'before D5b runs' (harm e-process bet vs WR, the A2 worlds, the iid ban); disclosed as D-D5b-5; no D5b number depends on it. | **No change to the numbers** (as the verifier advised). D-D5b-5 and the vault spec field now state that the review (with D-D5b-2) is a precondition before any vault record, vault_2026_B7_5-4h included, is hashed. |
| 4 | minor | The in-sample IR depends on how S1 and S2 are combined, and this was not said (origin weights 1.017 / 0.850; inverse-variance 1.169 / 1.270; S2 alone 1.393 / 1.646; registered / pooled). | **Fixed** (D-D5b-3 and a combination table in the B7.5-4h section). Re-derived in fix round 1 from B7.json's S1 and S2 entries (largest relative difference from the registered run's effect 0e+00): origin weights IR 1.017 / 0.850, inverse-variance 1.169 / 1.270 (t 3.286 / 3.570), S2 alone 1.393 / 1.646: the verifier's numbers. The largest unhalved IR (1.65) is below the smallest MDE80 (2.04); the label is forward-descriptive under every combination. The planted IR is not re-chosen. (Round 2 put the MDE80 on the in-sample scale: the smallest is then 1.66, bs_V7; see round 2, finding 1, and D-D5b-3.) |
| 5 | minor | The D5b trial record ends at 'ran'; 2.9 asks for 'ran, then passed or failed'; the label is carried only in the note. | **Accepted, stated** (D-D5b-9 and the Trial records section): a D5b plan record has no pass criterion and so no passed or failed outcome; its last status stays 'ran' and no outcome line was added (an invented pass or fail would misstate it; the register is append-only). |
| 6 | minor | The wording 'IS gain vs R53 ... -0.49%' gave a negative number the name 'gain'. | **Fixed** (report wording): the Outcome now says 'interval score 0.49% lower than R53's' (pooled 0.29% lower); the effect table's column reads 'IS rel. to R53 (negative = PID lower, i.e. better)' and the MDE column 'MDE80 as IS reduction vs R53'. |

**Round 2.** Second adversarial verification of batch D5b (two findings, both minor, no serious finding). Each finding and its outcome:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | In the autocorrelated worlds (ar02 and the published-series bootstraps) the in-sample IR (fixed-b HAC, long-run SE) and the planted IR or MDE80 (each world's marginal SD) are on different scales; in ar02 the planted 0.509 is about 0.415 on the in-sample scale, so ar02's power at the planted effect is understated (0.113, about 0.14 matched) and its MDE80 overstated (2.56 and 1.24%, about 2.09 and 1.01%). The label does not change. Fix: report the ar02 and bootstrap-world MDE80 and planted IR on the long-run scale, or state the mismatch; no rerun needed for the label. | **Fixed, with a counted rerun** (D-D5b-10; fix round 2). Each world's long-run scale was computed (analytic; checked on D5's own paths, largest |empirical / analytic - 1| 0.019); the plant of every world was set to the planted IR on the in-sample scale and the record's single-series simulation rerun (one counted variant trial, key 3bdf207a74cbb418, 2.14: the fix changes reported results); iid, t3 and GARCH reproduce the registered numbers exactly. ar02, registered reading, alpha 0.05: power 0.113 -> 0.136 (plant level 0.623 in D5 units), MDE80 2.56 -> 2.09, as an interval-score reduction 1.24% -> 1.01% (the verifier estimated about 0.14, 2.09 and 1.01%). The bootstrap worlds, which the verifier named but did not compute: their demeaned series are negatively autocorrelated, so at small plants the in-sample scale reads higher than D5's units and the power at the planted IR falls (registered reading: bs_v7z 0.049 -> 0.039; bs_v7q 0.044 -> 0.036; bs_V7 0.115 -> 0.100); at larger plants the proportional plant adds long-run variance, so the MDE80 falls further than in ar02 (bs_V7 2.48 in D5 units, 1.66 on the in-sample scale), and the smallest MDE80 over the worlds is 1.66 (bs_V7), not t3's 2.04 as the verifier and fix round 1 had it. The label is unchanged: forward-descriptive, power at the planted IR at most 0.146 (registered) and 0.124 (pooled) in any world, and at most 0.259 at half of any S1 + S2 combination. Fix round 1's statement that even the largest unhalved IR is below every MDE80 now holds only narrowly on the in-sample scale (largest unhalved 1.646 vs smallest MDE80 1.66; largest unhalved power 0.790 in bs_V7; within Monte Carlo error of 0.80 (SE 0.004)) and is reworded (D-D5b-3, Outcome). The registered run's numbers stay in D5b.json and in the tables marked 'registered run'. |
| 2 | minor | The consequence-quote cross-check claims more than it shows for B1, B4 and B10 (B1's quotes were 2 of its 9 verdicts; B4's quote says nothing about shadow families or weight-0 sources; B10's is a sentence about power-table labels): the RESULTS sentences 'For every batch but B5 the quote is the batch's own statement of what it creates' and 'Every B batch but B5 says the same in its own RESULTS file' overstate. The census itself rests on the register and is correct (165 B arms; 46 money-family arms: 29 failed, 15 ran, 2 archived; passes only B7.5-4h and B10.1). | **Fixed** (D-D5b-11). Applying the same test to every batch, only B3, B8 and B9 state at batch level what they create; B1, B2, B4, B5, B6, B7 and B10 are now marked 'register' (b_D5b.QUOTE_SCOPE), and their quotes are their verdict and consequence lines (B1: all 9 arm verdicts; B2: each entry's verdict; B4: each entry's consequence bullet and B4.4's verdict cells; B6: both F-SHORT verdicts; B7: each entry's summary line; B10: the B10.1-B10.3 verdict rows), all found verbatim (asserted in fix round 2). The two sentences now say which batches have a batch-level statement and that the other seven rest on the register. The census rerun in fix round 2 is unchanged (165 B arms; shadow-family passes 0; weight-0 source passes B7.5-4h). |

#### Deviations of D5b (index: id and first words; full text under "Deviations" in `out/D5b/RESULTS_D5b.md`)

- D-D5b-1 (scope; no departure). D5b plans the shadow families created by a pass (section 1 run order: 'each family created by a pass'; section 19; 2.9: 'one per family it ...
- D-D5b-2 (interpretation, for owner or architect confirmation before the record is hashed). 2.10's first bullet gives each weight-0 source that could be raised above weight 0 a ...
- D-D5b-3 (data). B7 did not save the per-origin interval scores, and recomputing B7.5's bands would rerun a B7 arm and read S3. The in-sample effect is therefore recovered from ...
- D-D5b-4 (worlds). The source plan uses D5's seven single-series worlds as D5's return-rule operating characteristics do, including the published-series bootstraps with D5's ...
- D-D5b-5 (D5 review flags). D5_choices.json asks for owner or architect review 'before D5b runs': the harm e-process (bet vs WR), the worlds and null construction for a risk ...
- D-D5b-6 (outside scope). Items that may enter the vault without being created by a pass of this PREREG (the unscaled short-leg shadow, B6.2's fail branch; the crash monitor's ...
- D-D5b-7 (reproduction as an input check). The run rebuilds D5's worlds with D5's code and seeds and asserts that D5's registered OC rows are reproduced (largest /difference/ ...
- D-D5b-8 (census sets; bug found by the verifier, latent, fixed in fix round 1). The registered run counted only F-CRASH, F-VOL and F-DIST passes as weight-0 sources, but 2.10 ...
- D-D5b-9 (trial status; 2.9). 2.9 updates every arm after its run to 'ran, then passed or failed'. A D5b record is a plan: it has no pass criterion, so it has no passed or failed ...
- D-D5b-10 (planting scale; a bug found by the second verification round, fixed in fix round 2 with a counted rerun, 2.14). 2.10 plants half the in-sample effect. The in-sample IR ...
- D-D5b-11 (consequence quotes; second verification round, finding 2; report wording and the quote check, no number changes). Fix round 1's census section said that for every batch ...

### 2.18 Batch D6: forward-test machinery B (methodology-H4, -H5, -H9, -H10, continuous_learning-H10V, -H11V)

Source: `out/D6/RESULTS_D6.md` (SHA-256 cc69018a77616bec..., 44196 bytes; cites the PREREG hash: full). Verification-log outcome: 2 serious, 4 minor; D6.1 (c) relabelled not met; exposure-alignment bug fixed and D6.1 and D6.6 rerun as counted variants; the switch to Holm stands.

#### Verdict (D6, verbatim)

| entry | decision rule met | consequence |
|---|---|---|
| D6.1 methodology-H4 (a) vol-scaled excess | no | not reported as a faster test (rule not met) |
| D6.1 methodology-H4 (b) beta-adjusted skill test | no | not reported as a faster test (rule not met) |
| D6.1 (c) volatility_regimes-H9: sigma-standardized differences (placebo false-pass part and (a)'s days part) | no | rule not met (D-D6-16): false-pass part, the placebo false pass of (a)'s statistic, 0.0232 (<= 0.05: yes); days part = (a)'s: not met. **The sigma-standardized test is not reported next to the raw test in the vault, and no later batch may cite (c) as a reason to do so.** |
| D6.2 methodology-H5 (StepM vs Holm) | no | **Holm becomes primary in every family of this PREREG (automatic, pre-specified)** |
| D6.3 methodology-H9 (contamination discount) | descriptive | null 95th percentile of the best annualized SR 2.59 and best t 2.59 (K = 145; K = 78: 2.49; K = 300: 2.73); out/D6/contamination_discount.json, printed beside every S3 number with its sensitivity rows |
| D6.4 methodology-H10 (program error rates) | yes | written gate: FDR 0.000, FWER 0.000; verdicts stand as written |
| D6.5 continuous_learning-H10V (harm CUSUM) | no | no detector is proposed: note design outside ARL0 x [0.7, 1.5] |
| D6.6 continuous_learning-H11V (detector standardization) | no | no proposal (rule not met) |

**Program FDR (D6.4), to be printed next to every family verdict in RESULTS.md:** gate as written (holm primary) FDR 0.000, FWER 0.000; tighter gate FDR 0.000, FWER 0.000 (out/D6/program_fdr.json).

Inputs: published pairs over 4360 days 2014-01-01..2025-12-08 (85 USD, cex0): v7z SD 0.00940, active share 0.303, PW block x 42.3, d 10.0; v7q SD 0.00717, active share 0.315, PW block x 41.9, d 10.0; V7 SD 0.00633, active share 0.431, PW block x 10.0, d 50.4. HAR sigma-hat switch date 2017-12-31. Validation before the run (synthetic data, guarded lib calls): {"stepm_max_abs_diff": 2.220446049250313e-16, "spa_abs_diff": 2.220446049250313e-16, "pbo_abs_diff": 0.0, "fixedb_mean_t_max_abs_diff": 4.440892098500626e-16, "fixedb_icept_t_max_abs_diff": 7.771561172376096e-16, "ok": true}; ADWIN lib vs numba alarm counts [[0, 0], [1, 1], [0, 0], [1, 1], [0, 0], [1, 1]]; Page-Hinkley [[1, 1], [6, 6], [16, 16], [2, 2], [6, 6], [20, 20]]; DDM river transcription vs numba [[1, 1], [3, 3], [0, 0], [1, 1], [1, 1], [3, 3]] (lib_stats.DDM on the same streams: [0, 3, 0, 1, 1, 3]); PYS R transcription vs numba (alarms, first) [[114, 114, 26, 26], [121, 121, 1, 1], [119, 119, 16, 16], [101, 101, 29, 29]]. Exposure alignment (D-D6-13): corr(exposure x BTC return, engine V7ns return) 0.9925 with exposure[t] (used now, as D5) and 0.9664 with exposure[t-1] (the main run and the D-D6-11 rerun).

#### D6.4 methodology-H10: calibration of this program's own error rates (D6, verbatim)

50 null and 50 planted worlds (the first half of the planted worlds at IR 0.5, the second at IR 1.0; 9 planted arms per planted world: F-VOL 3, F-DIST 3, F-SLEEVE 2, F-RISK 1). Family test primary per D6.2: **holm**. Monte Carlo SE of a 5% rate on 50 worlds: 0.031.

| gate | family test | FWER null worlds | FWER planted worlds | FDR planted worlds | FWER (max) | FDR (max) | power IR 0.5 | power IR 1.0 | null worlds with a pass |
|---|---|---|---|---|---|---|---|---|---|
| written | stepm | 0.020 | 0.000 | 0.000 | 0.020 | 0.020 | 0.000 | 0.133 | 1 of 50 |
| written | holm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.089 | 0 of 50 |
| tight | stepm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.022 | 0 of 50 |
| tight | holm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.009 | 0 of 50 |

Per-family pass rate of null arms in null worlds (gate as written, holm): F-CRASH 0.0000, F-DIST 0.0000, F-EXEC 0.0000, F-FALLBACK 0.0000, F-MULTI 0.0000, F-RISK 0.0000, F-SHORT 0.0000, F-SLEEVE 0.0000, F-VOL 0.0000.

Decision: FDR <= 10% and FWER <= 5% for the gate as written (point estimates, D-D6-14): **met: verdicts stand as written**.

#### Verification log (adversarial verification of D6, fix round) (D6, verbatim)

- 1 (serious) D6.1 (c) verdict did not follow the rule. **Fixed.** (c) is now judged by both parts of D6.1's rule (D-D6-16): placebo false pass of (a)'s statistic 0.0232 (<= 0.05: yes) and (a)'s days condition (not met; (a)'s cell ratios v7z CM 0.77; v7z CS 0.75; v7q CM 0.79; v7q CS 0.79; V7 CM 1.00; V7 CS 1.00) -> **not met**; also not met in the main run and the D-D6-11 rerun (corrected decisions printed in the D6.1 section). The verdict table, the summary and the trial records are corrected (a 'failed' line on the two earlier (c) keys; the D-D6-13 (c) trial is 'failed'), with the sentence that no later batch may cite (c) as a reason to report the sigma-standardized test beside the raw one. On the fragility of the false-pass part: the verifier's draws in the mis-aligned world (0.045-0.060) are superseded; in the corrected world it is 0.0232 (SE 0.0015), read against 0.05 (D-D6-14).
- 2 (serious) Off-by-one exposure alignment. **Confirmed and fixed** (D-D6-13): corr(exposure x R, engine V7ns return) 0.9925 at lag 0 vs 0.9664 at lag 1 on this machine. Every D6.1 arm and every D6.6 arm rerun on the same seeds as 11 counted variant trials. D6.1 placebo false pass (raw / a / b): mis-aligned 0.0352 / 0.0477 / 0.0367 -> corrected 0.0173 / 0.0232 / 0.0183; pair worlds unchanged (identical). D6.6 PH std ratio daily 1.55 -> 1.51, hourly 1.82 -> 1.71; ADWIN std daily 0.16 -> 0.09, hourly 0.01 -> 0.01; DDM std daily 0.54 -> 0.53, hourly 0.12 -> 0.07. Verdicts: D6.1 (a) not met, (b) not met, (c) not met; D6.6 not met (main run: not met). D-D6-8's wording is corrected.
- 3 (minor) 'every one of the 6 cells' reading not listed. **Fixed** (D-D6-15): listed as an interpretation fixed before the run; the pooled reading is printed for information: (a) 420 vs raw 532 days pooled (ratio 0.79; 10% fewer: yes), median cell ratio 0.79; (b) 504 vs 532 (ratio 0.95; no), median cell ratio 0.94. The verdicts as pre-specified stand.
- 4 (minor) '<= 5%' read two ways. **Fixed** (D-D6-14): one convention for D6, the point estimate against the nominal value; D6.1 now uses 0.05 with the pre-run band 0.0543 printed beside (no D6.1 decision changes); D6.2 unchanged (0.070 > 0.05; a band at 200 seeds, 0.080, would have kept StepM and is not used, as disclosed). The switch to Holm stands.
- 5 (minor) Provenance and trial fields. **Fixed**: D-D6-12 now lists every code hash, including the unrecorded b_D6_report.py baee0b2e1666 that rendered the superseded 19:59 file, and every rendering appends its hashes to D6.json log.renders (this file: b_D6.py 94d9522e5780, b_D6_report.py 04c08bd3a711). n: the D-D6-13 D6.6 rows carry n (32,120,000 bootstrap observations); the main run's D6.6 rows got an 'archived' line with n. sr: **not filled, with reason** (D-D6-17): a deterministic D6 arm has no t or Sharpe, as in D5; the decision statistic is in each row's note.
- 6 (minor) D6.3 test counts. **No change needed**: K = 145 (literal, counts the three uncounted openings twice, the conservative choice) stays primary with K = 78 and K = 300 printed beside it; D-D6-5 now also says that V0.03's 324-cell grid is not counted. The verifier's re-derivation with lib.synthetic itself (2.57 and 2.68 against 2.59 for V7 | rho 0.3; 2.29 against 2.34 for v7z | 0.3) is within the Monte Carlo spread of the different random streams (D-D6-9).

#### Deviations of D6 (index: id and first words; full text under "Deviations" in `out/D6/RESULTS_D6.md`)

- D-D6-1 Seeds. 2.8 says seed = 20261216 + the entry number; the D entries have no single number, so D6.k uses 20261216 + 600 + k (D5 used + 5 for its batch).
- D-D6-2 Demeaning. The published pairs are demeaned on their active (non-zero) days, as D5 did, so the structural zero days (family and V7ns in the same position) stay exactly ...
- D-D6-3 D6.1. 'Pass' = D5's promotion test as D5 chose it (tLD), without futility and floor; 'equal false pass' = a constant multiple of each arm's boundaries; arm (c) merges ...
- D-D6-4 D6.2. The loop rules are rebuilt on lib's engine close and lib's V7ns at 1,000 USD (the loop used goal_research/competitive's daily close and vol_core's V7ns); IR 0.5 ...
- D-D6-5 D6.3. The PREREG adds 'the three earlier uncounted openings at their recorded counts' to the four counted openings; app/trials.py and research_V0.06/RESULTS.md say those ...
- D-D6-6 D6.4 is a model of the gate stack, not a rerun of every entry's own conditions: each arm is a studentized mean of a synthetic loss-differential series with its sample ...
- D-D6-7 D6.5. The PYS replica follows cusumActMgr.R on the daily difference x_t instead of monthly log excess returns, with lambda 0.10 / 0.20 per day as written; harm good IR 0 ...
- D-D6-8 D6.6. 'V7ns excess returns' = V7ns over hold, built as (exposure in force - 1) x BTC return for days and hours, with the exposure in force on day t = the frozen engine's ...
- D-D6-9 D6.3 draws its null years with lib.synthetic's construction vectorized (b_D6.synth_fast: the same standardization, stationary bootstrap and common-factor mixing; a ...
- D-D6-10 Aborted first attempt. The first registered start stopped while building the D6.6 inputs (pandas 3 keeps this index at a non-nanosecond resolution, so the epoch-day ...
- D-D6-11 Bug found after the first run, D6.1 rerun (2.14). Arm (b)'s null (the full-sample intercept removed on every day) turns a window of structural-zero days into a small ...
- D-D6-12 Code edited after the main run (provenance; extended in the fix round). SHA-256 (first 12 hex) of b_D6.py / b_D6_report.py: main run (its 17 keys) ccb17cfa058d / ...
- D-D6-13 Exposure alignment bug (found by the verification), D6.1 and D6.6 rerun (2.14). published() set the exposure in force on day t to exposure[t-1]; in the frozen engine ...
- D-D6-14 One convention for '<= 5%' across D6 (verification). The PREREG writes 'false pass <= 5%' (D6.1), 'FWER <= 5%' (D6.2, D6.4) and 'FDR <= 10%' (D6.4), and ...
- D-D6-15 Interpretation of D6.1's days condition: '>= 10% fewer median days at equal false pass in every one of the 6 primary cells (3 published pairs x 2 edge types at IR 2)'. ...
- D-D6-16 D6.1 (c) relabelled (verification). (c) is (a)'s statistic on the placebo pairs, so it is judged by both parts of D6.1's rule: placebo false pass <= 5% and (a)'s days ...
- D-D6-17 Trial fields (2.9). sr = 'its t or Sharpe': a deterministic arm of D6 has neither, so sr is left empty on every D6 row (as D5 did) and each row's note carries its ...

### 2.19 Batch D7: monitors and simulator calibration (continuous_learning-H12V, goal_feasibility-H3, sizing_risk_drawdown-H8V, gap_verify_added_direction_notes-H2)

Source: `out/D7/RESULTS_D7.md` (SHA-256 00f11401f1d14c5a..., 64560 bytes; cites the PREREG hash: full). Verification-log outcome: 7 minor; documentation only, nothing rerun, no number or verdict changed.

#### Verdict (D7, verbatim)

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D7.1 | multi-stream alarm control (continuous_learning-H12V) | failed: per-stream CUSUMs stay the planned budget | false alarms a year across the 5 streams (pre-S3 calm bootstrap): e-BH 475.40 vs CUSUM 570.07 (ok); median delays e-BH vs CUSUM: volatility doubling 11 h vs 9 h (worse by more than 20%); 2x spread 28 h vs 20 h (worse by more than 20%); 20 bp basis jump 1 h vs 1 h (ok). The benchmark's realized total exceeds the 6-page cap. S3 (kill-only): false alarms e-BH 392.81 vs CUSUM 473.58 a year; rule not met there. Neither arm keeps its own budget on the real streams: the benchmark realizes 114x its design total of 5 a year (95x the 6-page cap), e-BH 95x its nominal 5 a year (post-run diagnostic below). The fail holds under every reading checked (12 readings: the Gaussian and the bootstrap-calibrated benchmark, A = 1, 5 and 6, PREREG's rule and the source note's 6-page / 25% rule; met in 0); the 2x-spread condition alone decides it in every reading; the volatility condition is borderline (11 vs 9 h, one hour at hourly resolution; fix round 1). |
| D7.1-ref | reference arms (no decision) | ran | see the D7.1 tables (e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM) |
| D7.2 | walk-forward calibration of the simulator (goal_feasibility-H3) | passed: calibrated for goal cards | 8 PIT ranks (2018-2025, 2025 to 2025-12-08): KS p TWR 0.451, MaxDD 0.804 (bar > 0.10); ranks outside [0.025, 0.975]: TWR 1 [2018], MaxDD 1 [2023] (bar: at most 2 over both); widening TWR x1.05, MaxDD x1.17. Per-metric reading: calibrated |
| D7.2-ref | the goal_feasibility simulator's own setting (block 60, 10,000 paths) | ran (no decision) | KS p TWR 0.549, MaxDD 0.778; outside TWR 1, MaxDD 1; would be calibrated |
| D7.3 | drawdown-expectation card (sizing_risk_drawdown-H8V) | ran (output only, one counted run) | cap 1.0: P(drawdown >= 50% within 3 y) bootstrap 34.2% vs GBM 38.7% (-4.5 points: the card may show either; the bootstrap numbers are given); P(NAV below 50% of today within 3 y) 5.9% |
| D7.4 | small-account friction (gap_verify_added_direction_notes-H2) | ran (output only) | TWR gap 85 vs 10,000 USD, price-dependent minimum: mean -0.88 points, p10 -2.23 (32 starts as stated; 4 windows reach S3); pre-S3 28 windows: mean -0.86, p10 -1.96 |
| D7.4-ref | fixed 10 USD minimum (no decision) | ran | mean -0.56, p10 -1.56 (32); the source note's Q1: mean -0.55, p10 -1.57 |

#### Verification log (D7, verbatim)

Fix round 1 (adversarial verifier of D7; 7 findings, all minor). Each finding and its outcome. No finding changed a number of the registered run or a verdict; nothing was rerun (D-D7-R9).

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | D7.1: the Gaussian Brook-Evans benchmark does not meet its own PREREG specification on the real streams (ARL0 = 1 year, at most 6 pages a year), so the decision compares two arms that are both about 100x over budget; RESULTS said the benchmark exceeds the cap but not that the fail holds under every reading. | Fixed: robustness table and a bold sentence under the D7.1 decision, and a clause in the verdict line. The fail holds in all 12 readings: against the calibrated CUSUM e-BH fails the false-alarm condition (475.4 > 184.0) and the spread delay (28/8 = 3.50); at A = 1 it fails on delays (volatility 12/9 = 1.33, spread 32/20 = 1.60), at A = 6 too (volatility 11/9 = 1.22, spread 27/20 = 1.35); under the source note's rule it fails on pages (475.4 > 6) and spread (28/20 = 1.40 > 1.25). The verifier's numbers are reproduced exactly from D7.json. |
| 2 | minor | D7.1: the volatility-doubling delay condition is borderline (11 vs 9 h, ratio 1.22 against 1.20) and moves with Monte Carlo noise; the two arms' medians are over different plant sets (each arm drops its own confounded plants). | Fixed (text): the D7.1 decision now states that the 2x-spread condition alone decides the fail (it fails in every reading, asserted when the report is rendered) and that the volatility condition is borderline, quotes the verifier's independent 12 vs 9 h and 11 vs 9 h as theirs, and gives the confounded-plant counts per arm. No rerun: the verdict does not depend on the volatility condition. |
| 3 | minor | D7.1: "the same budget" (D-D7-R1, A = 5) is not an equal effective false-alarm rate: on iid data e-BH at A = 5 is about 8x more conservative than the CUSUM, which by construction explains part of its longer delays. | Fixed: sentence (a) added to the D7.1 reading (iid: CUSUM 4.88 a year vs e-BH A = 5 0.58; the verifier's independent check 4.86 vs 0.63). A comparison at equal realized rates is not run (it would set a level after the outcome was seen). |
| 4 | minor | D7.1: the L1 thresholds that define the calm hours (40 bp, 50 bp, 25 bp from D3.4 and venue_counterparty_risk Q5) are S3-informed under PREREG 2.3, and RESULTS_D7 did not say so. | Fixed: an "S3-informed thresholds (2.3), calm-hour definition only" paragraph at the top of D7.1. The 25 bp of L1c, which 2.3 does not name, is labelled S3-informed too because it comes from the same quote study. They affect only which hours count as calm (359 hours left out); no decision threshold uses them. |
| 5 | minor | D7.1: the tracking stream does nothing by construction: the EWMA tracking-error SD collapses during runs of exactly-zero v7z - V7ns differences, z explodes, and the fit-window scale is huge. | Fixed (text): sentence (b) added to the D7.1 reading. It names this as a design defect of D-D7-R2 that any V0.11 monitor of the family tracking error must avoid (a floor on sigma or a scale on non-zero days only). The mechanism was confirmed in b_D7.py (the variance recursion decays by 0.94 a day on zero days). Numbers: zero days 43.3%, scale 31.97, 0.85 alarms a year pre-S3 and 0.00 in S3. No rerun: no change is planted on the stream. |
| 6 | minor | D7.2: the primary uses the PREREG 2.8 block (Politis-White, floor 10), while the goal cards' simulator uses block 60, and the 8-rank set includes 2025 cut at 2025-12-08 although PREREG says "2025 is reported"; both are disclosed in D-D7-R4 and every alternative reading also passes. | No change needed (the verifier asks for none): D-D7-R4 and the rank-set table already give the block-60 reference (KS p 0.549 / 0.778), the 2018-2024 ranks (0.607 / 0.740) and the full calendar 2025 (0.451 / 0.636); all are calibrated, and the D7.2 reading already says that with 8 ranks a pass is weak evidence. The "calibrated" label stands. |
| 7 | minor | D7.3: the source note asks for bootstrap intervals; the brackets are Monte Carlo Wilson intervals that leave out the uncertainty of the 12-year history (disclosed, with S1-only and S2-only rows beside). | No change needed. The optional addition was made: a 'History uncertainty dominates' sentence under the owner's card (cap 1, 3 y, drawdown >= 50%: 34.2% pooled vs 45.9% S1-only and 4.2% S2-only). |

#### Deviations of D7 (index: id and first words; full text under "Deviations" in `out/D7/RESULTS_D7.md`)

- D-D7-R1 (D7.1, e-BH level). PREREG names "e-detectors with e-BH (error-over-patience control)" without a level. The primary level is the benchmark's own design total (5 false ...
- D-D7-R2 (D7.1, feed and tracking streams). PREREG lists the streams and sources but not their statistics: feed = Bitstamp against USD-adjusted Binance, tracking = v7z - V7ns ...
- D-D7-R3 (D7.1, plants on bootstrap paths). "Block-bootstrapped calm periods with planted ..." is read as planting into the bootstrap paths (D3.4 planted on the real series). The ...
- D-D7-R4 (D7.2, 2025 and the miss count). 2025's year is cut at 2025-12-08 for the decision (342 days); the full calendar 2025 is reported, kill-only. "No more than two ranks ...
- D-D7-R5 (D7.3, caps). "Exposure caps 1.0 / 0.75 / 0.5 of V7ns" is read as a fixed fraction of V7ns's exposure (r_c = c r, cash at 0%), Derivation 3's fraction c; the x levels of ...
- D-D7-R6 (D7.4, S3 windows). The 32 stated starts include 2025's four, whose 1-year windows reach S3 (section 14: results on S3 are reported as kill-only); both the 32-window and ...
- D-D7-R7 (counting). Three counted reference trials (D7.1-ref, D7.2-ref, D7.4-ref, kind `variant`) were added beside the four entries, so every reported variant is in the ...
- D-D7-R8 (post-run diagnostic). After the registered run, b_D7_diag.py computed descriptive statistics of the D7.1 standardized streams (autocorrelation, tails) to explain why ...
- D-D7-R9 (fix round 1, documentation only). The adversarial verifier's 7 minor findings were answered by text and by a table that re-reads the registered D7.1 rows (Verification ...
- D-D7-1 D7.1: STREAMS. Hourly UTC grid from 2024-09-30 00:00 to the last CEX.IO quote minute (lib.cex_quotes, Bitstamp minutes
- D-D7-2 D7.1: DETECTORS. Design ARL0 = 1 year per stream: 8,766 observations for the hourly streams, 365.25 for the daily tracking
- D-D7-3 D7.1: EVALUATION. False alarms: 5,000 stationary-bootstrap paths of 8,766 hours (1 year) drawn jointly (one index per hour
- D-D7-4 D7.2: Series: V7ns daily returns from batch L's benchmark days (85 USD, cex0, hash checked), first return 2014-01-02. For
- D-D7-5 D7.3: V7ns daily returns 2014-01-02..2025-12-08 (85 USD, cex0). Exposure cap c of V7ns (c in 1.0, 0.75, 0.5) = c x V7ns's
- D-D7-6 D7.4: lib_engine.run (V7ns: short 0, no interest, range bid on, cex0) from each of 32 quarterly starts 2018-01-01..2025-10-01,
- D-D7-7 COMMON: D7.1, D7.2 (full-2025 rank) and D7.4 (2025 windows) read S3, so one vault_open trial is counted for the batch (2.9).
- D-D7-8 REGISTER STATUS: D7.1 passed iff its decision holds; D7.2 passed iff "calibrated"; D7.3 and D7.4 'ran' with note "output only";

### 2.20 Batch D8: order-path guards under injected faults (rule_enforcement_reliability-H1, -H14V, -H15V, -H8V, patents_formal-H7, -H10V)

Source: `out/D8/RESULTS_D8.md` (SHA-256 ba21dc5749cb0bf1..., 65976 bytes; cites the PREREG hash: first 16 hex). Verification-log outcome: 8 minor; D8.1, D8.2 and a D8.4 transit probe rerun as counted variants; no verdict changed; literal readings labelled not met.

#### Verdicts (D8, verbatim)

| entry | hypothesis | verdict (primary, 2.12) | literal reading | key numbers |
|---|---|---|---|---|
| D8.1 | rule_enforcement_reliability-H1 | met (registered run, and the fix-round rerun with the completed recipe) | not met. (i) The injected sells are alerted, not stopped (2.12). (ii) With 'wait' counted as a denial (D-D8-1 does not): the engine replay still has 0 false denials, but the bot-copy clean twins have 13 of 27 clean core orders with 'wait' (9 buys held, 4 sells alerted), so 13 false denials. (iii) 888 of 1,424 stale-target injections (62%) are inside the plan's side, size and budget bounds. They are denied only through the decision-id match. | fix-round replay (recipe completed): injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 4012, '250.0': 4143, '1000.0': 4319}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-scenario clean-twin false denials 0 ('wait' not counted, D-D8-1). Registered run: injected missed {'85.0': 0, '250.0': 0, '1000.0': 0} of {'85.0': 3844, '250.0': 3975, '1000.0': 4151}; clean denials {'85.0': 0, '250.0': 0, '1000.0': 0}; gap-scenario clean-twin false denials 0 |
| D8.2 | rule_enforcement_reliability-H14V | met (fix rerun; the registered run failed, D-D8-10) | not met. (i) 79,387 sells beyond plan were let out (2.12). (ii) Against the target in force when the fill happens, 47 of 500 seeds overshoot (50 if target changes stamped at the fill's instant count as in force), max 0.00174 BTC (6.7 lots). Every one of those 51 fills follows a target cut while buys rest (51 of 51). A pre-trade check cannot prevent that. | max overshoot -2.42e-07 BTC (account 0), orders exceeding plan 0, seeds failing 0 of 500; machine falsified: False; filled-only benchmark overshoots in 279 seeds, machine falsified: True |
| D8.3 | rule_enforcement_reliability-H15V | met | not met: sells after a breach are let out (2.12) | clean false blocks {'85.0': 0, '250.0': 0, '1000.0': 0}; faults not blocked within 1 cycle {'85.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '250.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}, '1000.0': {'knight': 0, 'dupfill': 0, 'staleack': 0}} |
| D8.4 | rule_enforcement_reliability-H8V (+H8, patents_formal-H12V) | met (if no order reaches the venue more than 60 s after it is sent; see the literal-reading cell) | same as primary, under an assumption the registered harness never tested: no order reaches the venue more than transit_s = 60 s after it is sent. Post-hoc probe (D-D8-13): with transit delays of 0-59 s, 0 duplicates in every window (0, 0, 0, 0). With delays of 61-600 s, 479, 479, 479, 479 of 3,466 schedules duplicate (windows 0, 1 min, 1 h, unlimited). | ref dup/unresolved/orphans by window {'w0': (0, 0, 0), 'w1m': (0, 0, 0), 'w1h': (0, 0, 0), 'unlimited': (0, 0, 0)}; naive dups {'w0': 3932, 'w1m': 3932, 'w1h': 3932, 'unlimited': 3932} |
| D8.5 | patents_formal-H7 | NOT met | not met: sell storms and flip-flop sells are not stopped | false halts per 5 y (S1+S2) {'85.0': 0.0, '250.0': 0.0, '1000.0': 0.0}; S3 {'85.0': 0, '250.0': 0, '1000.0': 0}; risk-adding loops over 1 lot {'85.0': 0, '250.0': 21, '1000.0': 17}; literal reading ok {'85.0': (16, 58), '250.0': (53, 178), '1000.0': (51, 182)} |
| D8.6 | patents_formal-H10V | met | not met: sells pushed the daily notional over H_u | failing seeds {'85.0': [], '250.0': [], '1000.0': []}; crossings ref {'85.0': 0, '250.0': 0, '1000.0': 0}, nohead {'85.0': 0, '250.0': 0, '1000.0': 0}, naive {'85.0': 120, '250.0': 125, '1000.0': 124} |

#### Consequences (2.12, section 14) (D8, verbatim)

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

#### Verification log (D8, verbatim)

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

#### Deviations of D8 (index: id and first words; full text under "Deviations" in `out/D8/RESULTS_D8.md`)

- D-D8-1 Reading of 2.12 (a deny on a sell is an alert, and the sell goes out). Primary and literal readings are reported side by side. A third verdict, "wait", holds a buy for ...
- D-D8-2 V7ns streams are rebuilt from the engine's own output (ledger, range-bid orders and days) and checked against the engine's day-end cash and BTC. There were 0 mismatches ...
- D-D8-3 The mock CEX.IO for D8.2 and D8.4 is an in-process port of `tests/mock_cex.py` with a simulated clock and the de-dup window as a parameter. Corrected in fix round 1: ...
- D-D8-4 D8.1 fault recipes are as listed. The gap scenarios evaluate only core orders, because the bot carries no intents for its other sleeves. Corrected in fix round 1: (a) in ...
- D-D8-5 k = 16 (PREREG names k without a value), taken from the bot's chase design. The chase execution model runs on the L.12 replay book, with 1 cycle = 1 minute. Faults are ...
- D-D8-6 Throttle per flow and UTC day. Explained = the approved intents (V7ns decisions, harvest lots). m = 1, with 1.5, 2 and 3 reported. Harvest from 2018 as in batch L. Each ...
- D-D8-7 D8.6 account model: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M, H_u = 2 C0 + M. The two sleeves are the range-bid timing and a crash-buy on 5-minute closes. Faults ...
- D-D8-8 D8.2 has two harnesses: a seeded discrete-event simulation (500 seeds) and a hypothesis state machine (3,000 examples).
- D-D8-9 Development used development seeds and a synthetic toy engine. The gap scenarios were run once blind beforehand (order counts only). One V7ns run at 85 USD under a ...
- D-D8-10 After the registered run: bug in D8.2's harness metric, fixed, and D8.2 rerun in full and counted. Details in the D8.2 section and in `b_D8.py`. `guards_ref.py` was not ...
- D-D8-11 PREREG says the hypothesis package should be installed "the same version into research_V0.11/cache/pylib". hypothesis 6.175.0 and sortedcontainers 2.4.0 were installed ...
- D-D8-12 The scratch gap-study harness was ported as text into `b_D8_gap.py`, not imported. Its 24 recipes ran on the current bot copy without errors.
- D-D8-13 Fix round 1, after the verifier's findings. `b_D8_fix1.py` (one run) and `b_D8_fix1_ties.py` (one run). The recipes were written before they ran, and no guard or verdict ...

### 2.21 Batch D9: fail policy, restart and reconcile guards (rule_enforcement_reliability-H2, -H6, -H7, oss_bots_architecture-H9V, -H10V, patents_formal-H11V)

Source: `out/D9/RESULTS_D9.md` (SHA-256 ac04e6ee74248db4..., 59897 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (D9.1 Coin Metrics rule bug: failed -> passed, pending sign-off) and fix round 2 (**D9.4 pass withdrawn -> failed** under a multi-kill harness; GuardStoreFix2 passes, pending sign-off).

#### Verdicts (D9, verbatim)

| entry | hypothesis | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D9.1 | rule_enforcement_reliability-H2 asymmetric fail policy | **passed after fix round 1, pending the owner's or architect's sign-off** (registered run: failed, from a bug in its Coin Metrics rule, D-D9-11; not to be cited as passed before that sign-off) | F1a, F1b, F2 detected at the onset step (0 steps; F1a and F2 by their stale input, F2's clean twin flagged the same way); 0 blocked exits in 24 scenario pairs; CAGR cost 0.00 pt at 85 USD (registered run 1.10 pt); candle staleness 0 by construction on this store. F2's harm (the wrong sell) is not prevented |
| D9.2 | rule_enforcement_reliability-H6 restart budget, REDUCING | **passed** | 9 supervised scenarios: 0 minutes above target + 1 lot after escalation (measured); blocked reducing sells 0 by construction (the wrapper refuses only buys), and 0 of 4 REDUCING exit sells errored or unfilled (measured); every persistent fault escalated (minute 4, F42 minute 8); 3 restarts in the hour |
| D9.3 | rule_enforcement_reliability-H7 level-triggered reconcile | **passed** (all 5 seeds; the registered reading counts in-flight orders) | lost events converged within 2 cycles 1008/1008; max in-flight-inclusive error 0.992 lot; 0 duplicate exposure; replay false alarms 0 (no event fault in the replay). Venue-only error (descriptive): max 40.2 lots, above 1 lot at 2,446 of 40,651 settled cycle ends (resting orders are never repriced) |
| D9.4 | oss_bots_architecture-H9V restart-persistent safety state | **failed** for the registered GuardStore (fix round 2; the registered run's pass is withdrawn: its harness never reloaded after a restarted process had written) | multi-kill harness: 4,061 of 24,000 restarts with a differing state, 420 risk-adding buys allowed that the pre-kill state denies (registered single-kill harness: 0 of 6,000). Corrected GuardStoreFix2 (counted variant D9.4-fix2): 0 / 0 of 24,000 restarts and 0 / 0 of 6,000 cycles; a change to the system under test after its failure was seen: shadow default and acceptance-test model only with the owner's or architect's sign-off |
| D9.5 | oss_bots_architecture-H10V fail-closed safety computations | **passed** (on PREREG's five fault kinds; verdict unchanged) | 1,500 injected runs: 0 buys sent, 0 exits blocked, 0 alerts missing; clean replay 286 decisions: 0 false denials (close to structural: the reference computations return fresh values). Added to the acceptance test (descriptive here): a missing, malformed or empty decision value; the reference gate fails it (38 buys sent, 375 buys and 375 sells end in an exception out of the gate, 0 of 18 cells pass); a hardened gate passes it (18 of 18) |
| D9.6 | patents_formal-H11V send-versus-confirm flow brake | **passed** | false halts 0 in 8.31 simulated years; resend 50/50, noack 50/50, echo 50/50, cancel_storm 50/50 detected within 10 cycles |

All six are deterministic guard entries (family `deterministic`, no alpha). A pass makes the reference guard a **shadow default** and the test its **acceptance test** for the V0.11 implementation (section 14); any live use is an owner proposal with the 24-hour wait (2.12). D9.4 failed for the registered GuardStore: it must not be used as the shadow default or the acceptance-test model; GuardStoreFix2 (b_D9_fix2.py) passes both harnesses but needs the owner's or architect's sign-off first, and D9.4's acceptance test is now both harnesses plus test_d9_regress.py. No result here weakens an exit: every guard refuses only risk-adding orders. The coordinator's crash-registry rule (print the borderline set beside every crash result) does not apply: D9 has no crash result.

#### Verification log (D9, verbatim)

Adversarial verification of this report after fix round 1 (8 findings: 1 serious, 7 minor). Each finding and its outcome:

| finding | outcome |
|---|---|
| 1 (serious) D9.4: the GuardStore loses state after a torn write and a second restart; the harness never reloads after the restarted process writes. | **Accepted, fixed, rerun (D-D9-12).** Reproduced (double-crash scenario). Multi-kill harness added and counted: the registered store fails (4,061 of 24,000 restarts differ, 420 wrong buy verdicts) → **D9.4 failed** for the registered guard, its registered pass withdrawn (a 'failed' line added to its register row). Corrected store GuardStoreFix2 passes both harnesses (0 / 0 of 24,000; 0 / 0 of 6,000) as counted variant D9.4-fix2, pending sign-off. Failing seed kept as a regression test (d94_regression_cycles.json, test_d9_regress.py, 5 tests pass). GuardStore is not to be used as the shadow default or the acceptance-test model. |
| 2 (minor) D9.1 fix round 1 turned a fail into a pass after the outcome was seen; needs sign-off. | **Accepted.** The registered failure stays in the register; the verdict reads "passed after fix round 1, pending the owner's or architect's sign-off", and D9.1 is not to be cited as passed before written confirmation. No rerun. |
| 3 (minor) D9.1 (b): the "Bitstamp minute gaps" half is empty: st_px hard-coded to zeros. | **Accepted (D-D9-13).** RESULTS now says candle staleness is 0 by construction on this store. Descriptive sensitivity run (900 s and 3 h trade-free runs): 3 core buy decisions denied (2015-01-07..09, the Bitstamp halt), CAGR cost 0.000 pt in both, because V7ns's own volume cap already blocked trading on those days. Decides nothing. |
| 4 (minor) D9.1 (a): F2 and F1a detected only through stale input; F2's clean twin flagged identically; F1a never exercised the refusal path. | **Accepted, disclosure.** Added to D9.1 (a) and to the verdict line; F2's harm (the wrong sell) is not prevented, stated wherever D9.1 is cited. The pre-run reading (D-D9-2) is unchanged. No rerun. |
| 5 (minor) D9.2: "blocked reducing sells" is 0 by construction. | **Accepted (D-D9-14).** Column relabelled "0 by construction"; measured count beside it from the registered logs: 0 of 4 REDUCING exit sells errored or unfilled (the logs are complete). The verdict rests on the measured minutes above target + 1 lot after escalation (0). No rerun. |
| 6 (minor) D9.5: the SafetyGate fails open when a decision key is missing or malformed. | **Accepted (D-D9-16).** Confirmed on the reference gate (risk without block_entries or empty: buys sent with no alert; the other five computations make the gate raise, for sells too). Decision-key faults added to the V0.11 acceptance test; a hardened reference gate passes them and keeps the registered D9.5 numbers. D9.5 verdict unchanged (PREREG's five fault kinds; an amendment would be needed). The clean replay's 0 false denials is disclosed as close to structural. |
| 7 (minor) D9.3: convergence and error count in-flight orders; resting orders are never repriced; replay 0 false alarms by construction. | **Accepted (D-D9-15).** State machine rerun (counted, descriptive) with the venue-only error beside it; registered counts reproduced exactly. Venue-only error reaches about 38-40 lots and exceeds 1 lot at about 6% of settled cycle ends; a V0.11 reprice or time-out rule and a venue-only check are added to the acceptance-test notes. D9.3 verdict as registered. |
| 8 (minor) D-D9-10: the lib defect (replay_book stamps t = 61; cex_quotes stale_min = 0) reaches other batches. | **Accepted, passed on.** D9 used its own corrected replay_book_d9 and reads no stale_min, so no D9 number is affected. For the coordinator: tell batch L, and audit every batch that reads lib.cex_quotes' stale_min or calls lib.replay_book (D3 reported it as D-D3-9; D10.5 and D11 are likely affected). lib.py not edited (batch L only). |

#### Deviations of D9 (index: id and first words; full text under "Deviations" in `out/D9/RESULTS_D9.md`)

- D-D9-1 The reference guards are in guards_ref_d9.py, not guards_ref.py, because batch D8 was editing guards_ref.py at the same time. Same role (section 14).
- D-D9-2 The gap-study harness was ported into d9gap/ (unchanged but for ROOT) so the batch does not import scratch code at run time. Plans carry dq, risk, onchain and manifest ...
- D-D9-3 D9.1 (b): the engine gate is a per-bar stale mask written in b_D9.py (lib_engine untouched); candle staleness cannot occur at an engine bar (bars exist only where ...
- D-D9-4 D9.2 runs one supervised executor on the bot copy with the engine, feed and guardian loops modelled in the driver; the REDUCING exit path uses the venue client directly. ...
- D-D9-5 D9.3 uses an in-process mock venue with mock_cex's semantics, not the HTTP mock, because message-level faults (dropped, duplicated, reordered, late events) cannot be ...
- D-D9-6 D9.4 runs on the reference GuardStore in a scratch folder (deleted); kills are exceptions at chosen points.
- D-D9-7 D9.5 tests the reference SafetyGate wrapper; the six computations on the clean replay are reference versions built from the engine's state.
- D-D9-8 D9.6: the brake's co-movement test counts unmatched messages (including new orders no intent explains), a reading of "co-movement breaks"; D8.5's caps are taken from ...
- D-D9-9 One vault_open counted (D9.3 reads the S3 quote slice and S3 targets, reported only).
- D-D9-10 lib.replay_book (L.12) is broken under pandas 3.0.5: every row is stamped t = 61 (the minute index is datetime64[s] and lib divides asi8 by 109), and days before ...
- D-D9-11 Fix round 1, a bug found after the registered run: D-D9-3's publication rule meant to treat the 2021-02-26 backfill stamps as nominal, but its 30-day window let the last ...
- D-D9-12 Fix round 2, D9.4 (serious finding): the registered GuardStore loses guard state after a torn journal write followed by a second restart, and the registered harness (one ...
- D-D9-13 Fix round 2, D9.1 (b): candle staleness is 0 by construction on this store (every minute is stored; trade-free minutes are zero-volume minutes), so the "Bitstamp minute ...
- D-D9-14 Fix round 2, D9.2: "blocked reducing sells" relabelled as 0 by construction; a measured count (REDUCING exit sells that errored or did not fill, from the registered ...
- D-D9-15 Fix round 2, D9.3: the state machine rerun (D9.3-fix2-venue, descriptive) with the venue-only error beside the registered in-flight-inclusive one; every registered count ...
- D-D9-16 Fix round 2, D9.5: decision-key faults (missing, malformed, empty) added to the acceptance test for V0.11 and probed descriptively on the reference gate ...
- D-D9-17 Fix round 2, no code: D9.1's pass after fix round 1 still needs written sign-off; the F1a and F2 detection caveats are disclosed in D9.1; the lib defect of D-D9-10 is ...

### 2.22 Batch D10: data-integrity and price guards (rule_enforcement_reliability-H3, -H4V, patents_formal-H6, -H9V, -H13V, oss_bots_architecture-H4)

Source: `out/D10/RESULTS_D10.md` (SHA-256 75df3159a283c094..., 65616 bytes; cites the PREREG hash: first 16 hex). Verification-log outcome: fix round 1: D10.4 reference-robustness bug fixed and rerun; the composite reference (H12V) adoption withdrawn; D10.2 diagnostics; no other verdict changed.

#### Verdicts (D10, verbatim)

| entry | hypothesis | verdict | key numbers |
|---|---|---|---|
| D10.1 | rule_enforcement_reliability-H3 | decision rule met: the data-quality gate must sit before the daily decision | share of injected days whose confirmed target changes (to 2025-12-08): spike_up 97.4%; spike_dn 98.1%; stale2h 89.7%; missing 98.1%; oc_x10 89.1%; oc_stale4 93.6% |
| D10.2 | rule_enforcement_reliability-H4V (+H4) | NOT met | pooled false alerts/week: H4V 3.496 vs frozen g = 2 rule 0.779 on the same runs (published 0.45); every primary fault no later: yes; with burn windows padded to full length (D-D10-19) H4V 2.834, still above; 73% of H4V's false tracking pages start in a run's first hour |
| D10.3 | patents_formal-H6 | NOT met | faults detected within 1 cycle at 85 USD: duplicate 47%, missed 47%, wrong_side 52%, size_x10 73%, fee 71%, partial 43%, stale_balance 47%; false trips/yr 0.00 |
| D10.4 | patents_formal-H9V (+H1, microstructure_orderflow-H12V) | met by arm C; composite reference (H12V) not adopted | arm A: false alarms 0.000%, detection of errors >= 1% 84.25% per point, 84.09% per order; arm B: false alarms 0.032%, detection of errors >= 1% 98.81% per point, 98.76% per order; arm C: false alarms 0.044%, detection of errors >= 1% 99.29% per point, 99.26% per order; arm C meets the bars on every reference tested on the main window; per kind it detects 97% of +-1% CEX.IO spikes and 43% of stale quotes >= 1% off (pooled pass); composite reference (H12V: median of Bitstamp and Binance-adjusted, D-D10-18): not adopted on the main window, not adopted in S3 (main: 4.57 bp, 19 flags vs Bitstamp 3.82 bp, 14) |
| D10.5 | patents_formal-H13V | met on permuted recorded journals (a property of the hash; the bot was not re-executed) | canonical false mismatches 0 of 60; raw 60 of 60; detection 192 of 192 |
| D10.6 | oss_bots_architecture-H4 | met | live warm-up = full history (0 days by the full-path check); days with |exposure diff| > 0.01 at 85 USD: W100 194, W200 285, W400 327, W800 282; smallest invariant W None |

#### Consequences (2.12, section 14) (D10, verbatim)

These are deterministic guard tests on replayed and simulated data. They carry no evidence about money (L0/L1 at most). Nothing here changes a live parameter. Using any reference guard on real orders needs the owner's approval and then the 24-hour wait (2.12).

- **D10.1:** the decision rule is met: the V0.11 design is told that the data-quality gate must sit before the daily decision (and before data enter the history the model is refit on), not only before execution prices. The gate may only block or hold risk-adding changes, never an exposure-reducing sell (D9.1, 2.12). The monitor numbers inform the gate's design; PREREG sets no bar for them.
- **D10.2:** not met. Burn-rate paging of the minute-level tracking SLO raises more false alerts than the frozen 1-hour O4 rule on the same runs. Most of H4V's false tracking pages begin in a run's first hour (the burn windows are short of checks there), but with padded windows it is still worse (D-D10-19). The frozen g = 2 layer stays the default. Per 2.12, no variant is retried in V0.11. The daily-decision check (alert when the day's decision is late or missing) is a separate point for the design: the frozen layer has none, and the injected missed decisions show the gap.
- **D10.3:** not met. The equity-level P&L brake catches a quantity fault within 1 cycle only when the fill price sat far enough from the mark, and misses small unexpected fees for good. Balance-level reconciliation (books BTC and USD against the venue's, as the gap study's I1/I2) catches every quantity fault and the stale read at once; it should be the primary ledger check, with the P&L brake as a complement for value losses above its tolerance. Per 2.12, no variant of the brake is retried in V0.11.
- **D10.4:** met by C on H9V's band-2 reference (the three-source median), and by C on every reference tested on the main window. Arm C may enter V0.11 as a shadow guard. Under 2.12, a collar proposal is the stricter of the live and the new value day by day, and the live static 2% price pause stays until the owner approves. Caveats:
  - Its detection pass is pooled over the fault kinds. Read alone, the +-1% CEX.IO-only spikes (97%) and the stale quotes at least 1% off (43%) are below 99%. A quote-staleness check is still needed beside it.
  - H12V's composite reference (median of Bitstamp and Binance-adjusted, no CEX.IO quote) is **not adopted**, on the main window or in S3 (D-D10-18). The adoption reported before was built into a composite that contained the CEX.IO mid being measured, and it is withdrawn.
  - The stress-minute rule therefore gives no support to a composite. Among the single sources it favours Bitstamp on the main window.
  - Bitstamp alone, though, false-blocks most clean orders when the Bitstamp feed itself spikes or freezes (the reference-fault rows), while the three-source median does not.
  - The band-2 reference for the shadow guard is therefore an open design choice for the owner's review, not a result of this test.
- **D10.5:** met, as a property of the hash: the canonical form absorbs the reordering of recorded same-timestamp records and API lists and detects single-field changes. It can serve as the hash of the R5 daily replay check (shadow first). Whether the bot's own re-execution reproduces its journal when inputs arrive in another order was not tested, and the evidence on order fields is thin (2 trading days in the month).
- **D10.6:** met for the live loader (full history). No shorter warm-up is invariant, so there is nothing to propose. The finding to carry forward: the full history must stay loaded.

#### Verification log (D10, verbatim)

##### Fix round 1 (2026-12-22)

Findings of the adversarial verifier on the first D10 report (1 serious, 4 minor). What was done:
- one counted rerun of D10.4 (D-D10-18, key d63e81a04d1d069d);
- one descriptive fix-round script, `b_D10_fix1.py`, which decides nothing (D-D10-19, D-D10-20).
PREREG.md was unchanged before and after (SHA-256 2b8d6648194dc2bf...). lib.py, app/ and tests/ were not touched.

1. **(serious) D10.4's composite-reference adoption was self-referential.** Outcome: **accepted, fixed, rerun (D-D10-18)**.
   - The sub-test scored the median of Bitstamp, Binance-adjusted and the CEX.IO mid, the very quote whose deviation it measures. The bound |mid - median| <= min(|mid - Bitstamp|, |mid - Binance-adjusted|) held on every minute: 0 violations in 1,140,140 grid minutes of both windows, and the mid was itself the composite on 23.9% of them, as the verifier found.
   - The rule now scores H12V's own composite, the median of Bitstamp and Binance-adjusted. Main window: 4.57 bp and 19 flags, against Bitstamp's 3.82 bp and 14, so not adopted. S3: 3.93 bp and 5 flags, against 3.81 bp and 6, so not adopted.
   - With the note's 60-minute adjustment (sensitivity): 3.73 bp and 17 flags, not adopted. These match the verifier's figures.
   - Every other D10.4 number reproduced exactly (0 of 3,789 values differ). The verdict for the collar arms is unchanged: met by arm C, which also meets the bars on Bitstamp alone, Binance alone and H12V's composite on the main window (in S3 it misses them on Binance alone, whose minutes are partly missing).
   - The adoption statement, the D10.4 consequence and the key numbers are corrected. The RESULTS text now states the self-reference bound.
2. **(minor) D10.5 passes by construction; the replays were record permutations, not bot re-executions.** Outcome: **accepted, disclosed; the optional re-execution was not done.**
   - The D10.5 section and the verdict table now say that the replays permute recorded journal records and that the bot was not re-executed.
   - They also say that 0 false mismatches follows from sorting every record and every list of dicts, and that the consequence is narrowed to the hash's properties.
   - Re-driving the bot with permuted API lists was not done, because it would have had almost nothing to permute: 2 orders in the month, and one book row a minute.
3. **(minor) D10.4's pass depends on pooling all fault kinds.** Outcome: **accepted, stated.**
   - The D10.4 section, its verdict and the verdict table now give the per-kind detection of arm C: the +-1% CEX.IO-only spikes and the stale quotes at least 1% off, both below 99% when read alone. The pooled reading was fixed before the run (D-D10-10).
   - D-D10-16 and D-D10-17 are now labelled as changes made after D10.4 outcomes were visible, both in the direction of a stricter rule.
4. **(minor) D10.2: the start-of-run caveat of the burn-rate pager.** Outcome: **accepted, measured (D-D10-19); the verdict stands.**
   - 73% of H4V's 124 false tracking pages in the held-out machine runs begin in a run's first hour. The runs are short: median 84 checks, 1.5 h.
   - With padded windows H4V gives 120 false alerts in 42.3 weeks (2.834 a week; 118 of them in the machine runs). That is still above the frozen rule's 0.779, so 'NOT met' stands.
   - The registered counts were reproduced first (equal). The verifier's 118 equals the machine-run count here; with the replay's 2 the pooled count is 120, which gives the 2.834 a week that both report.
5. **(minor) The register lines of D10.2, D10.3 and D10.6 have no n.** Outcome: **accepted, fixed in RESULTS (D-D10-20).** The observation counts are given under Trial records. The register is append-only and was not edited.

#### Deviations of D10 (index: id and first words; full text under "Deviations" in `out/D10/RESULTS_D10.md`)

- D-D10-1 Common: lib_engine V7ns; "target" = the confirmed Ec; 2.12 reading (a deny on a sell is an alert); one vault_open for the batch (S3 slices of D10.2, D10.3, D10.4 and ...
- D-D10-2 D10.1 corruptions: on a grid every 14 days (seeded offset), each kind on each day. The spike and stale bars sit at the day's closing minute, because a bar inside the day ...
- D-D10-3 D10.1 target rebuild by a fast path with clean-fit reuse, checked exactly. Primary reading of "changes the target": any decision day to 2025-12-08. The direct days and ...
- D-D10-4 D10.1 monitor checks and thresholds (a)-(e), fixed a priori. PREREG sets no bar, so the numbers are reported only. The note's bar is printed beside.
- D-D10-5 D10.2 runs on the gap study's saved per-check logs, with both policies on the same runs. The CEX.IO windows of 2.3 apply: the pre-registered pool is the replay held-out ...
- D-D10-8 H4V mapping: tracking SLO = O4, data SLO = O1/O5, burn-rate pages; integrity (I7b, O7, I10) and decision SLO alert on every event; every other invariant keeps the frozen ...
- D-D10-9 D10.3 ledger, mark, brake (level form, g = 2, 0.25 USD), fault recipes, deposits recorded one read late.
- D-D10-10 D10.4 grid, reference construction, decision points, arm parameters (k 3; c 2, M 24; velocity 2%/5 min), fault recipes, error pool, stress minutes.
- D-D10-11 D10.5 driver, journal content, permutations, canonical form, injections.
- D-D10-12 lib.replay_book is broken under pandas 3.0.5 (found by D9). D10 uses replay_book_d10, a corrected copy with the same rows. lib.py is not edited.
- D-D10-13 D10.6 reading: the live loader keeps the full history, so a warm-up W is a history starting W days before 2024-01-01 that then expands. The exposure metric is ...
- D-D10-14 First registered run (14:56 UTC): D10.5 imported the bot copy into the batch process. lib's snapshot guard then refused every later store read, so five arms raised ...
- D-D10-15 In that rerun D10.3 raised at its first line: a tz-aware end date passed to lib_engine.monthly_deposits. Fixed and rerun, counted.
- D-D10-16 D10.4's error pool was coded with a log threshold, which dropped the +1% limit and +1% spike injections. That contradicts D-D10-10. Fixed to the relative error and rerun ...
- D-D10-17 D10.4 detection had been counted per decision point (either of its two faulty orders flagged). D-D10-10 does not state the unit, and each faulty order is an injected ...
- D-D10-18 Verification round 1. D10.4's reference-robustness sub-test (H12V) scored a composite that contained the CEX.IO mid whose deviation it measures, so its adoption was ...
- D-D10-19 Verification round 1 (`b_D10_fix1.py`, descriptive, decides nothing): D10.2's start-of-run share of H4V's false tracking pages and H4V with every burn window padded to ...
- D-D10-20 Verification round 1: the observation counts of the register lines without n (D10.2, D10.3, D10.6) are given in the trial table below. The register is append-only, so no ...
- D-D10-6 and D-D10-7 were never assigned (the docstring goes from D-D10-5 to D-D10-8); no choice is missing from the table.

### 2.23 Batch D11: execution and rounding simulations (execution_small-H4, patents_formal-H8, tricks_lore-H10, -H11V, books_systematic-H6V, sizing_risk_drawdown-H4)

Source: `out/D11/RESULTS_D11.md` (SHA-256 a74bf0363b1f1c41..., 75924 bytes; cites the PREREG hash: full). Verification-log outcome: 6 minor; no entry rerun; D11.1 labelled inconclusive (registered status failed is mechanical); cross-family Holm completed.

#### Verdict (D11, verbatim)

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D11.1 | execution_small-H4: GTD 20 min vs 2 h as a dead-man's switch | inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution); registered status 'failed' (mechanical), no GTD proposal | E(loss) per outage 2 h 1.481 bp, 20 min 1.332 bp, reduction 10.0% (90% CI -89%..102%); with a fixed outage length: 30 min -121.0%, 2 h 65.0%, 8 h 120.3%; extra actions 0.11/h; S3 rule not met |
| D11.2 | patents_formal-H8: V7ns on a Bitstamp + Binance median feed | not met (blended feed proposed as a shadow decision feed) | different target on 9.42% of days (286 of 3036); dCAGR -5.44 pts, dSharpe -0.068 (85 USD cex0, 2017-08-17..2025-12-08); kill window violates |
| D11.3-k1 | tricks_lore-H10: risk-at-stop gate at 1% of equity | not met in any cell | R@85: dCVaR 17.5%, CAGR cost 1.90 pts, blocked 100%; H@85: dCVaR 0.2%, CAGR cost 0.08 pts, blocked 64%; CB@85: dCVaR -12.1%, CAGR cost 0.61 pts, blocked 59%; LD@85: dCVaR 0.0%, CAGR cost 0.00 pts, blocked n/a |
| D11.3-k2 | tricks_lore-H10: risk-at-stop gate at 2% (Elder) of equity | not met in any cell | R@85: dCVaR 17.5%, CAGR cost 1.90 pts, blocked 100%; H@85: dCVaR 0.3%, CAGR cost 0.01 pts, blocked 9%; CB@85: dCVaR -9.7%, CAGR cost 0.48 pts, blocked 40%; LD@85: dCVaR 0.0%, CAGR cost 0.00 pts, blocked n/a |
| D11.4-a | tricks_lore-H11V: (a) nearest lot of the target | not met | 85 USD cex0: TE 1.64%/yr, dCAGR -0.890 pts (90% CI -1.78..-0.15), orders 100.7/yr vs (b) 98.4; cross-family p 1.0000 |
| D11.4-c | tricks_lore-H11V: (c) 0.5-lot buffer | not met | 85 USD cex0: TE 1.36%/yr, dCAGR -0.079 pts (90% CI -0.92..0.75), orders 120.1/yr vs (b) 98.4; cross-family p 1.0000 |
| D11.4-d | tricks_lore-H11V: (d) partial adjustment 1/3 a day | not met | 85 USD cex0: TE 7.25%/yr, dCAGR -7.607 pts (90% CI -14.03..-2.51), orders 153.3/yr vs (b) 98.4; cross-family p 1.0000 |
| D11.4-e2 | tricks_lore-H11V: (e) no-trade band 2% of equity | not met | 85 USD cex0: TE 1.67%/yr, dCAGR -0.899 pts (90% CI -1.76..-0.12), orders 27.3/yr vs (b) 98.4; cross-family p 1.0000 |
| D11.4-e5 | tricks_lore-H11V: (e) no-trade band 5% of equity | not met | 85 USD cex0: TE 1.92%/yr, dCAGR -0.228 pts (90% CI -1.53..1.08), orders 16.5/yr vs (b) 98.4; cross-family p 1.0000 |
| D11.5-R | books_systematic-H6V: range bid (inside V7ns) | 85 USD: not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow; the shadow proposal duplicates the existing v7z/v7q shadow families (D-D11-11) | cost 0.0117 SR/yr vs limit 0.0800; net SR 0.28 (90% CI -0.09..0.70); 250 USD: not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow; 1000 USD: not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow |
| D11.5-H | books_systematic-H6V: harvest ladder (live N) | 85 USD: eligible | cost 0.0026 SR/yr vs limit 0.0800; net SR 0.73 (90% CI 0.25..1.23); 250 USD: eligible only while the fee is 0%; 1000 USD: eligible |
| D11.5-CB | books_systematic-H6V: crash-buy (-4%/60 min, +1% or 240 min) | 85 USD: eligible only while the fee is 0% | cost 0.0444 SR/yr vs limit 0.0800; net SR 1.82 (90% CI 1.11..2.58); 250 USD: eligible only while the fee is 0%; 1000 USD: eligible only while the fee is 0% |
| D11.5-LD | books_systematic-H6V: no-stop ladder (EMA-1440, g 2%, K 5) | 85 USD: not testable at this size (the 8.5 USD lot is below the minimum on every day; registered 'failed' is mechanical) | cost n/a SR/yr vs limit n/a; net SR n/a (90% CI n/a..n/a); 250 USD: eligible only while the fee is 0%; 1000 USD: eligible only while the fee is 0% |
| D11.6 | sizing_risk_drawdown-H4 (+ -H5): lot rounding for a continuous target | not run | condition not met: B4.3 failed (blend-family PBO 0.643, out/B4/RESULTS_B4.md); registered and archived |

- **D11.4 shadow default by account size:** 85 USD: (b) stays (today's rule), 250 USD: (b) stays (today's rule), 1000 USD: (b) stays (today's rule). Cross-family Holm over the 18 proposal arms of 2.8 (i), now complete: met by none (details in the D11.4 section).
- Program FDR (D6.4, gate as written, Holm primary): 0.000, FWER 0.000; D6.4's tighter gate does not apply (out/D6/program_fdr.json), printed beside the proposal arms of D11.4.
- D6.3 contamination discount (2.11 e): under K = 145 tests a year the null 95th percentile of the best annualized SR / t is 2.59 (Newey-West t 2.94); none of D11's S3 numbers is a Sharpe or t claim, they are kill-only and descriptive.

#### Consequences (2.12) (D11, verbatim)

- D11.1: no proposal; the 2 h GTD stays. The result is inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution): it does not show that a 20-minute GTD fails to help; a later PREREG needs the bot's measured outage-length distribution (D-D11-10).
- D11.2: decisions differ: the blended feed is proposed as a shadow decision feed (owner approval and the 24-hour wait).
- D11.3: no money rule proposed.
- D11.4: shadow default 85 USD: (b) stays (today's rule), 250 USD: (b) stays (today's rule), 1000 USD: (b) stays (today's rule); an owner proposal only where the arm also meets the cross-family Holm (met: none).
- D11.5: proposed for shadow (owner decision): R@85, R@250, R@1000; for the range bid (R) the proposal comes from its net-SR CI including 0, not from cost (cost 0.0117 SR a year against the 0.08 limit), and it duplicates the existing v7z/v7q shadow families (V7ns without, or with a quarter-size, range bid), so it adds no new shadow family (D-D11-11); LD@85 is not testable at this size (no shadow proposal from it).
- Nothing here changes a live parameter: every consequence is a shadow default plus a written owner proposal, with the owner's approval and the 24-hour wait (2.12). No guard here delays an exposure-reducing order.

#### Verification log (D11, verbatim)

##### Fix round 1

Findings of the adversarial verifier on the first D11 report (6, all rated minor) and what was done in fix round 1 (b_D11_fix1.py, one run, 2026-12-22; first run on synthetic series under a throw-away register, which reads no outcome data). No D11 entry was rerun and no registered number changed: the registered keys were recomputed from the current b_D11.py and lib files and are equal (yes); PREREG's SHA-256 is unchanged before and after. No S3 data were read (the D11.4 returns end on 2025-12-08; other numbers come from D11.json), so no vault_open is owed. 15 register lines were added (listed under Trial records).

1. **D11.1's 'not met' depends on an assumed outage-length distribution and is a noisy point estimate.** Outcome: accepted (D-D11-10). The mechanical verdict and the register status ('failed') stay; RESULTS, the verdict table and the consequences now label D11.1 "inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution)". Numbers (D11.json, unchanged): reduction 10.0% (90% CI -89%..102%); fixed D = 30 min -121.0%, 2 h 65.0%, 8 h 120.3%; S3 (kill-only) -233.8%. The verifier also confirmed that the distribution was fixed before the single run (file time before the run start; one run, no rerun) and re-derived E(loss) 1.4811 / 1.3324 bp and S3 -233.8% with its own reader.
2. **D11.5 counts the range bid among the "5-minute sleeves", so it proposes shadowing part of the live V7ns benchmark; the trigger is the net-SR CI, not cost.** Outcome: accepted, wording fixed (D-D11-11); no rerun. The D11.5 decision, the verdict table and the consequences now say that the range bid passes the cost limit (0.0117 against 0.08 SR a year) and is "not eligible" only because its net-SR CI includes 0 (-0.09..0.70 at 85 USD), and that the proposal duplicates the existing v7z (share 0) and v7q (share 0.25) shadow families (PREREG 2.5) and adds no new one. The reading itself (D-D11-6) was fixed before the run and is kept.
3. **The harvest ladder's net run never applies the half-spread.** Outcome: accepted, noted (D-D11-12); no rerun. Checked on the stored numbers: pre-cost SR = net SR at 0% in every H cell (yes); the analytic spread cost is 0.0026, 0.0030, 0.0021 SR a year (85, 250, 1,000 USD) and is charged in the cost line, so the cost verdicts are right; the net-SR CI's lower end minus that cost stays > 0 at 0% and 0.25% in every H cell (smallest 0.146). No verdict changes.
4. **Register gaps.** Outcome: fixed (D-D11-13). (a) A 'ran' line was added for the infrastructure registration 872091a1 (the reference runs and equivalence checks of the registered run). (b) D11.4's sr: trials.Trials.add() does not write a second line with the same key and status, so each arm's sr is on a counted variant D11.4-x-sr-fix1 ('ran'; decides nothing): the TOST t of |dCAGR| < 0.3 point, the smallest over the arm's sizes and cost levels (a -1.365 at 250 USD cex0, c 0.442 at 85 USD cex0, d -2.260 at 1000 USD cex0, e2 -1.698 at 250 USD cex25, e5 -1.423 at 250 USD cex25), recomputed with the registered bootstrap from the registered daily returns; every registered dCAGR, p and CI reproduced (max abs difference 0.0e+00). PREREG 2.9 asks for "its t or Sharpe", so the t is used rather than the Holm p (the Holm p by size and the cross-family p are in each variant's note). These 5 variants raise the deterministic family's count by 5 (conservative; the family carries no alpha). (c) The post-run checks' first run under a throw-away register is now recorded as a counted infrastructure variant ('ran'; its printed output was not kept; the registered run of the same checks is key 2d6189f0). (d) One infrastructure registration for this fix round.
5. **PREREG 2.6's deposit paths were not applied to D11.3 and D11.4 (nor D11.2 and D11.5), and this was not listed.** Outcome: accepted (D-D11-9): recorded as an interpretation, static capital at each size as in B4.2, whose account D11.3 copies; nothing rerun. Not measured: with deposits the account outgrows the minimum order sooner, so the 85 and 250 USD rows describe the static account.
6. **Wording and labels.** Outcome: fixed (D-D11-14). (i) D11.4 at 85 and 250 USD: "(b) stays" is now stated as the default (no arm eligible and (b) not within 0.3 point of U), not as the lowest TE among eligible arms; at 1,000 USD (b) is within 0.3 point and the only candidate. (ii) D11.5-LD at 85 USD is labelled "not testable at this size" (lot 8.5 USD below the minimum on 3630 of 3630 days) and removed from the shadow-proposal list; its registered 'failed' is mechanical. (iii) RESULTS_B7.md: B7.5-4h's cross-family column now reads "not met (complete Holm over 18: 0.4023)", and the two sentences that said "pending D1, D11" note that the list is complete (exact string replacement, each found once; SHA-256 8c41fb9f109c -> f6340941714c). B7.json and b7_report.py were not edited, so a regeneration of RESULTS_B7.md would restore the old wording; the complete Holm lives in out/D11/D11.json (cross_family) and RESULTS_D1.md.

#### Deviations of D11 (index: id and first words; full text under "Deviations" in `out/D11/RESULTS_D11.md`)

- D-D11-1 COMMON: Windows: decisions on data up to 2025-12-08 (2.3); S3 is read only where the entry names it (D11.1 quotes 2025-12-09..
- D-D11-2 D11.1: Quotes: CEX.IO best bid/ask minute OHLC (alt_day). Reference = B5's composite: per minute the median of the Bitstamp
- D-D11-3 D11.2: Blended minutes on Bitstamp's minute grid: OHLC = the mean (the median of two) of Bitstamp and Binance USD-adjusted as in
- D-D11-4 D11.3: Sleeves replayed (the V0.10 sleeve set the earlier batches replay; all are no-stop sleeves, so the worst case is the
- D-D11-5 D11.4: The single-instrument core = the V7ns core track alone (share 0: no range bid, which is a sleeve with its own orders)
- D-D11-6 D11.5: Sleeves: the four of D11.3 (the "5-minute sleeves" of the note are the range bid and the harvest on 5-minute bars;
- D-D11-7 D11.6: Not run: its condition (B4.3 passes) is not met; registered and archived with that reason (B3.2-Mstar's convention).
- D-D11-8 REGISTER: Status lines (2.9): D11.1 'passed' = its decision rule met on pre-S3 data (the S3 reading in the note); D11.2
- D-D11-9 DEPOSITS (finding 5). PREREG 2.6's deposit paths (25 USD a month from 85 and 250, 50 a month from 1,000, "unless an entry says
- D-D11-10 D11.1 LABEL (finding 1). The mechanical verdict stays (the rule is not met; status 'failed'; no GTD proposal), but the result is
- D-D11-11 D11.5-R PROPOSAL (finding 2). Wording only: the range bid's "proposed for shadow" comes from its net-SR CI including 0, not from
- D-D11-12 D11.5-H NET SERIES (finding 3). The harvest kernel (b_D11.hv_d11, B4.2's) has no half-spread input and fills at its limit
- D-D11-13 REGISTER (finding 4). (a) A 'ran' line for the infrastructure registration 872091a1 (it ran in the registered run,
- D-D11-14 WORDING (finding 6). (i) D11.4 shadow default: where no arm is eligible and (b) is not within 0.3 point of U (85 and 250 USD),

### 2.24 Batch D12: diagnostics: core and trend (trend_momentum-H3V, -H7, -H9V, ml_forecasting-H9, books_systematic-H12V)

Source: `out/D12/RESULTS_D12.md` (SHA-256 3333e3bb5eb52c03..., 64185 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1 (D12.1 zero-variance bug, counted rerun) and fix round 2 (5 minor; studentized CI for D12.1, D12.4 rerun with the Coin Metrics S3 window for p9_dir0e); no verdict changed.

#### Verdict (D12, verbatim)

| entry | hypothesis | result (as pre-registered) | consequence | register status |
|---|---|---|---|---|
| D12.1 | trend_momentum-H3V (merged H3) | **rule not met at 0%** (G = 0.71; Ledoit-Wolf studentized 95% CI [-0.11, 1.52], the primary method of 2.8; percentile 95% CI [-0.11, 1.50]); met at 0.25% (G = 0.85; studentized [0.01, 1.69]; percentile [0.03, 1.66]); the pre-set reading needs both fees | **equal weights stay** in the forward ensemble (no amendment). Reading-dependent: see the flag below | failed (fix round 2 variant on the studentized CI; the registered run and fix round 1 gave the same on the percentile CI) |
| D12.2 | trend_momentum-H7 | output: over 8 major troughs the trend components forgo 1.93-2.34 log points of the 60-day rebounds and lose 0.52-0.88 in 16 choppy quarters; V7ns forgoes 0.48 and loses 0.26 | output only (feeds the owner's expectations and the H1 component discussion) | ran |
| D12.3 | trend_momentum-H9V | output: V7ns slope 0.72 (non-overlapping 2-year blocks, R² 0.84) / 0.68 (overlapping, NW24 SE 0.11); intercept (SR at zero drift) 0.59 / 0.68; components slope 0.77-0.96 | output only (owner's forward expectations) | ran |
| D12.4 | ml_forecasting-H9 | **edge**: V7ns, crash-buy, ladder, p9_dir0, p9_dir0e, gbm28, analog2; **edge killed in S3**: none; **average exposure**: range-bid, harvest-85, crowd_contra, top_vs_crowd, swing | labels as written; p9_dir0e's S3 kill is read on 2.3's Coin Metrics window (2025-12-09..2026-05-23: excess 26.8%/yr; after it 'S3 kill not applicable (inputs missing)'; on the full S3, the registered reading, it was 'edge killed in S3'); excess is gross of costs for the board sources (net of 2 bp per unit of turnover printed beside; break-even cost printed); reading-dependent for 5 of the 7 edge labels (S2 alone does not exclude 0) | passed (at least one source keeps an edge label; fix round 2 rerun; the registered run gave the same status) |
| D12.5 | books_systematic-H12V | no module has both its monthly and its annual skew 90% CI entirely below 0 (monthly skew is positive for V7ns, the crash-buy, the ladder and the harvest; negative but with a CI across 0 for the range bid) | **the R13 skew budget applies to no module** | failed (budget applies to none) |

Vault: D12.1, D12.2, D12.4 and D12.5 read S3 (2025-12-09..2026-12-08); one vault_open was counted for the run, one more for fix round 1 (D12.1 recomputed its S3 numbers) and one more for fix round 2 (D12.1 and D12.4 recomputed theirs). Every S3 number below is kill-only or descriptive; the contamination discount of D6.3 (2.11 e) is printed beside them: an S3 annualized Sharpe ratio or t below 2.59 is consistent with selection noise (D6.3, K = 145).

Crash registry: no D12 entry uses a crash-registry event (D12.2's troughs are price swing lows defined for this entry, not E/F events of 2.7), so the borderline set of L.1 does not apply here.

##### Flags for the owner or the architect (reading-dependent results)

- **D12.1: the decision depends on two readings fixed before the run.** The rule ('fast lose >= 0.3 more Delta-Sharpe than slow with a bootstrap CI excluding 0') was read (a) at both fee levels and (b) with the two-sided 95% CI, because the hypothesis states a two-sided prior; both readings are written in b_D12.py's docstring, which predates the registered run. Under (a)+(b) the rule fails at 0% only (Ledoit-Wolf studentized 95% CI lower bound -0.111; the registered percentile CI gave -0.108) and equal weights stay. With a one-sided 5% reading (the 90% two-sided CI), G clears the bar at both fees (studentized 90% CI at 0%: [0.015, 1.398], one-sided p 0.050; at 0.25%: [0.144, 1.562]; percentile 90% CIs [0.02, 1.38] and [0.15, 1.53]) and the S3 statistic has the same sign at both fees (G_S3 0.37 / 0.58, studentized SE 0.69 / 0.72), so the slow tilt would have been proposed; reading the rule at 0.25% alone would also have proposed it on the symmetric studentized CI and the percentile CI, though not on the equal-tailed studentized CI ([-0.023, 1.667]). The rule also fails at the measured primary fee (0%) alone, so 'equal weights stay' holds under the two most natural readings (both fees, or the measured fee). The registered result is 'equal weights stay'. The point estimates say the decay after 2021-11 sits in the lookbacks of 5 to 30 days (loss 0.30 to 1.15 Delta-Sharpe across the two fees), while 60 to 360 days lost at most 0.08; the 30-day lookback is in SLOW by the entry's own split (<= 20 days fast), which lowers G. Owner or architect review is advised before any later PREREG cites D12.1 either way.
- **D12.4: 5 of the 7 edge labels rest on S1.** The rule was read on each source's whole pre-S3 span (fixed before the run). Read separately in S1 and S2 (both 95% CIs above 0), only V7ns and crash-buy keep the label; the ladder, p9_dir0, p9_dir0e, gbm28 and analog2 have S2 CIs that include 0. The board sources' excess is gross of costs (the entry fixes no cost model). Net of 2 bp per unit of one-way turnover on each source's own grid (the engine's slippage, 2.6; fix round 2, descriptive, decides nothing) the four board edge sources keep span CIs above 0 (lower bounds: p9_dir0 18.4, p9_dir0e 3.0, gbm28 7.7, analog2 6.7 %/yr), but the two hourly p9 books are negative net in S2 (p9_dir0 -15.7, p9_dir0e -14.5 %/yr). The post-run turnover check (decides nothing) shows that p9_dir0's hourly book turns over about 853 times a year one-way and breaks even at about 6.3 bp per unit of turnover and p9_dir0e at about 4.8 bp, both below the 0.25% declared taker fee; gbm28 and analog2 break even at about 24 bp. An 'edge' label here says the timing is not average exposure; it is not a claim that the source pays its costs.
- **D12.4: p9_dir0e's label depends on the S3 window (fix round 2, D-D12-11).** Its three Coin Metrics inputs end on 2026-05-23, and 2.3 cuts S3 for Coin Metrics sources there. On that window its S3 excess is 26.8%/yr (166 days, mean exposure 0.60), so it keeps 'edge'. On 2026-05-24..2026-12-08, after its on-chain inputs stop, the model runs with those features missing (mean exposure 0.47) and its excess is -29.9%/yr; this part is 'S3 kill not applicable (inputs missing)'. On the full S3 (the registered reading) it is -2.4%/yr, which would kill it. Read the 'edge' label with its other caveats: its S2 CI includes 0 (-0.2 [-15.5, 15.7]) and it breaks even at about 4.8 bp per unit of turnover. The register status (passed) does not depend on it.

#### Verification log (D12, verbatim)

**Fix round 1** (before the adversarial verifier): the zero-variance Sharpe bug of D12.1 (D-D12-7: fixed, counted rerun, decision unchanged) and the post-run turnover check of D12.4 (D-D12-8: infrastructure, decides nothing).

**Fix round 2** (the adversarial verifier: five findings, all minor):

1. **D12.4: p9_dir0e's 'edge killed in S3' used the full S3 although its on-chain inputs come from Coin Metrics, for which 2.3 cuts S3 at 2026-05-23; the departure was not recorded.** Outcome: accepted and fixed (D-D12-11). All D12.4 arms were rerun as a counted variant; the registered windows reproduce exactly (0 changed leaves). The S3 kill of p9_dir0e and its variant is read on 2025-12-09..2026-05-23: excess 26.8%/yr (166 days), so the label is **edge**; 2026-05-24..2026-12-08 (-29.9%/yr, mean exposure 0.47 against 0.60) is 'S3 kill not applicable (inputs missing)'. The full-S3 reading (-2.4%/yr, 'edge killed in S3') is printed beside. The caveats go with the label: the S2 CI includes 0 ([-15.5, 15.7]) and break-even is about 4.8 bp per unit of turnover. The verifier's numbers (+26.8 / -29.9 / -2.4, exposure 0.60 to 0.47) are reproduced. V7ns (24.6 on the Coin Metrics window, 26.0 on the full S3) and the range bid keep their labels either way. The register status (passed) does not change.
2. **D12.1 built its CI with a plain percentile stationary bootstrap, while 2.8 names the Ledoit-Wolf studentized time-series bootstrap as primary for Sharpe differences; the departure was not recorded.** Outcome: accepted and fixed (D-D12-12). The studentized CI was computed as a counted variant and is now the CI the rule reads; the percentile CI is printed beside. 0%: G 0.706, SE 0.412, 95% CI [-0.111, 1.523], rule not met; 0.25%: G 0.853, SE 0.422, 95% CI [0.012, 1.694], met. The decision 'equal weights stay' does not change, in line with the verifier's own studentized bootstrap ([-0.088, 1.489] and [0.038, 1.659]).
3. **D12.4 coverage: the entry asks for every timing source, but the directional board sources scen4/scen24, analog_1d/7d/30d, the tf28 frame learners, brain/planner and comb1/7/30 were neither listed nor given a reason.** Outcome: accepted (D-D12-5 now lists each omitted directional source with its reason: not reproducible here, or an app module outside the batch-L snapshot that would need porting). No run: adding sources cannot change the register status (passed), and porting modules outside the snapshot is outside this batch's scope (2.1). The omission is stated as a scope limit, not a finding about those sources.
4. **D12.4: the crowd sources' S1/S2 used the standard split, not 2.3's Binance-metrics windows; optionally print the excess net of 2 bp per unit of turnover.** Outcome: accepted and fixed (D-D12-13) in the same counted D12.4 rerun: the crowd sources' S1 and S2 are now on 2.3's Binance window (main table; the standard split beside); no label changes (they are average exposure on both). The board sources' excess net of 2 bp per unit of one-way turnover is printed with its bootstrap CI (descriptive, decides nothing): span lower bounds p9_dir0 18.4, p9_dir0e 3.0, gbm28 7.7, analog2 6.7 %/yr, close to the verifier's approximations (18, 4, 8, 7). The whole-span reading and the gross-of-cost board sources stay as fixed before the run and flagged.
5. **D12.1: the verdict depends on readings fixed before the run (both fees; two-sided 95% CI); under 0.25% alone or a one-sided reading the rule would be met.** Outcome: no change needed (as the verifier says). The flag for the owner or architect stays and now carries the studentized numbers: the one-sided 5% reading (90% studentized CI) is met at both fees, the 0.25%-only reading is met (on the symmetric studentized and the percentile CI; not on the equal-tailed studentized CI), and the rule fails at the measured primary fee (0%) alone and at both fees, so 'equal weights stay' holds under the two most natural readings. The readings are in b_D12.py's docstring, written before the registered run.

#### Deviations of D12 (index: id and first words; full text under "Deviations" in `out/D12/RESULTS_D12.md`)

- D-D12-1 Choppy windows (D12.2). The entry names 'pre-listed choppy windows' but the PREREG lists none. The list was fixed in b_D12.py before the run from BTC prices only, by a ...
- D-D12-2 Major troughs (D12.2). 'Defined ex post as the largest drawdown troughs' gives no size. Fixed before the run: zigzag swing lows with a 30% reversal and a decline >= 50% ...
- D-D12-3 Bars and paths of the sleeves (D12.4, D12.5). D12.5 names '5-minute logs from replays'. The crash-buy and the ladder are the L.6 minute rules, so they replay on 1-minute ...
- D-D12-4 D12.1 readings. Cost = fee + 2 bp per unit of exposure change (the engine's slippage, 2.6); the rule is read at both fee levels (the measured 0% and the declared 0.25%) ...
- D-D12-5 D12.4 sources and mapping. 'Board forecasters' = the directional board sources D13.3 recomputed (p9_dir0, p9_dir0e, gbm28, analog2, crowd_contra, top_vs_crowd, swing), ...
- D-D12-6 Exposures. Engine sources (V7ns, v7z, components): the end-of-day exposure is taken as the exposure in force during the day (the daily target is set at the day's first ...
- D-D12-7 Bug found after the run, fixed with a counted rerun (D12.1). b_D12's Sharpe functions returned 'missing' for an all-zero return series, so a lookback that held cash for ...
- D-D12-8 Post-run descriptive check (D12.4). Added after the run and registered as infrastructure (decides nothing): one-way turnover and the break-even cost per unit of turnover ...
- D-D12-9 D12.3 inputs. cex0 uses this batch's engine reruns (which reproduce B4.3's files); cex25 uses B4.3's published cex25 component returns and the L.5 V7ns cex25 benchmark. ...
- D-D12-10 Seeds (a note, not a departure). Seeds are lib.seed_of(1201..1205) = 20261216 + 1201..1205 for D12.1-D12.5, the convention D13 used (1301-1304).
- D-D12-11 S3 kill window for Coin Metrics inputs (D12.4; fix round 2, found by the verifier after the outcomes were seen). 2.3 cuts S3 for Coin Metrics sources at 2026-05-23 ...
- D-D12-12 Ledoit-Wolf studentized CI (D12.1; fix round 2). 2.8 names the Ledoit-Wolf studentized time-series bootstrap as the primary method for Sharpe differences; the entry only ...
- D-D12-13 Reporting windows and costs of D12.4 (fix round 2). (a) The crowd sources read Binance metrics files, so their S1 and S2 now follow 2.3's Binance window (S1 ...

### 2.25 Batch D13: diagnostics: data integrity and gates (volatility_regimes-H11V, -H12V, ml_forecasting-H14V, onchain_valuation-H14V)

Source: `out/D13/RESULTS_D13.md` (SHA-256 11115c946caa6a5e..., 53762 bytes; cites the PREREG hash: full). Verification-log outcome: minor findings; EGARCH optimizer bug fixed and D13.1 rerun as a counted variant; reading dependence of the ABSENT label disclosed; no verdict changed.

#### Verdict (D13, verbatim)

- **D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded as ABSENT.** No year 2015-2025 shows the inverted asymmetry in at least 2 of the 3 estimators (two-sided 5%, Bitstamp, with the Binance same-sign check). Consequence (PREREG D13.1): B6.2 is read with this label; books_systematic-H3 stays closed. 2026 (S3) is reported only. The label depends on the two-sided reading (D-D13-3): with one-sided 5% tests the same rule gives present (years [2023]), and with point signs only present (years [2015, 2016, 2017, 2019, 2021, 2023]); only the label B6.2 prints depends on it (books_systematic-H3 stays closed either way).
- **D13.2 volatility_regimes-H12V: jump calibration produced.** R4 sentinel threshold (shadow default for the V0.11 design, 2.12): z > 11.50; at it single-venue alarm days are 0.97% (Bitstamp), 0.69% (Binance), 0.00% (CEX.IO), two-venue alarm days 5.21% against a measured joint-jump-day rate of 85.37% (Lee-Mykland with FDR, 5-minute, Bitstamp and Binance within 5 minutes).
- **D13.3 ml_forecasting-H14V: the rule fails for top_vs_crowd.** top_vs_crowd: hit rate 40.66% under the current join, 39.37% under the strict one (d -1.28 points); logged as a data fault and re-graded on the strict record (top_vs_crowd). 12 source rows recomputed under current and strict alignment; every other one is within the tolerance. The other board sources are classified in the inventory (not run, with reasons, or out of scope because they join no daily or on-chain input). Two timing violations were found in code that could not be scored here, both in the arena: it reads Coin Metrics rows from 00:00 of the next day, before they are published, and it reads the Binance daily metrics (oi, taker, top) with a 1-day lag while the collector holds only the file of two days earlier, the D-1 against D-2 join that failed the rule for top_vs_crowd (see D13.3; the second was added in the verification round).
- **D13.4 onchain_valuation-H14V: flagged CapMVRVCur, AdrActCnt, HashRate, SplyCur, ex_flow (7-day net flow / supply).** Rule: KS p < 0.01 on 30-day changes (and the 7-day net-flow feature). Consequence: B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one (B8.1 already requires it in its pass rule).
- **Vault:** D13.1 reports 2026 and D13.4 reads Coin Metrics rows of its S3 (2025-12-09..2026-05-23), so one vault_open trial is counted (vault_2025).

#### Verification log (D13, verbatim)

Findings of the adversarial verifier on the first D13 report (all rated minor) and what was done:

1. **D13.1 EGARCH optimizer bug (3 of 13 Bitstamp years not at the maximum; 2015 an unmoved start).** Outcome: fixed (D-D13-11): exact-score multi-start fit with unmoved ends rejected, the invertible region, a polish and a regular-maximum gate, checked on 48 synthetic years; D13.1 rerun in full as a counted variant; the tables, the leverage observation (Bitstamp 2014 added) and the CSV are corrected; the first run's D13.1 result is kept in D13.json under "superseded". The three optima now equal the verifier's. The verdict (absent) is unchanged.
2. **The "absent" verdict depends on the two-sided reading, and this was not disclosed.** Outcome: accepted: the verdict line and D-D13-3 now state that a one-sided 5% reading gives "present" (2023, EGARCH and SHAR on Bitstamp, same signs on Binance) and that the point-sign reading also gives "present"; both readings are computed in the rerun and printed beside the rule. The recorded label stays "absent" (the two-sided rule was fixed before the first run).
3. **The R4 sentinel threshold theta* = 11.50 sits on a knife-edge.** Outcome: accepted: the margin (28 single-venue alarm days of 2899 on Bitstamp against a bar of 28.99) and the non-monotonicity are stated next to theta*, with the advice to read the shadow default as about 11-12. No number changes, so D13.2 is not rerun.
4. **The arena inventory row omits the metrics_daily D-1 against D-2 timing.** Outcome: accepted (D-D13-13): the row and the D13.3 verdict line are amended. The arena is not run, so no number changes and D13.3 is not rerun.
5. **The D13 trial records omit n.** Outcome: accepted (D-D13-12): from the D13.1 rerun every status line carries n; the earlier lines are left as written (append-only register, n enters no count).

#### Deviations of D13 (index: id and first words; full text under "Deviations" in `out/D13/RESULTS_D13.md`)

- D-D13-1 Crash fix and counted rerun. The registered run crashed in D13.2 (a pandas accessor in the jump summary: `.year` on a Series) and in D13.3 (a tz-naive against tz-aware ...
- D-D13-2 Daily close in D13.1. The three estimators use the close at the end of the RV5 day (the 00:00 UTC close, 2.2's robustness variant), not the engine close: the engine ...
- D-D13-3 "Shows the inverted asymmetry" (D13.1). PREREG says "shows"; the hypothesis's own note says "a significant inverted sign". Read as: at least 2 of 3 estimators inverted ...
- D-D13-4 Choices PREREG leaves open in D13.2. Lee-Mykland window K = ceil(sqrt(252 x returns a day)) (the paper's rule: 270 at 5 minutes, 603 at 1 minute), no ...
- D-D13-5 Scope of D13.3. "Every board and magnitude feature that mixes timeframes" was read as every source of engine.consensus_sources and of the decision board. Sources were ...
- D-D13-6 Coin Metrics publication times. Rows of the February-2021 backfill have no first-publication time; the strict joins give them their date + the 99th percentile of the ...
- D-D13-7 D13.4 details. 30-day changes are log changes (as the core's features), both ends in the same sample; the effective-sample KS p and the tail shares are reference columns ...
- D-D13-8 Download location (as D-L1). No download was needed for D13 (all inputs on disk).
- D-D13-9 Second fix and rerun of D13.3. Reading the first rerun's D13.3 output showed two implementation errors against the module's own pre-run specification: (a) the p9 strict ...
- D-D13-10 Tolerance rule, not a test. D13.3's rule is a fixed tolerance (/d hit/ < 0.5 point), not a significance test. For the crowd sources, about 700 leans of 7 days (about 100 ...
- D-D13-11 EGARCH optimizer fix and counted rerun of D13.1 (verification round). The verifier found that in 3 of 13 Bitstamp years the first run's EGARCH fit was not the maximum of ...
- D-D13-12 n in the trial records (verification round). Section 2.9 asks for n (and sr) on the status line after a run; the first D13 status lines had neither. From the D13.1 rerun ...
- D-D13-13 Arena inventory row (verification round). The D13.3 inventory row of the arena named only the Coin Metrics timing; it also reads metrics_daily.csv (oi, taker, top) with ...

### 2.26 Batch D14: diagnostics: on-chain pruning and timing luck (onchain_valuation-H9, -H12, -H15V, books_systematic-H9V)

Source: `out/D14/RESULTS_D14.md` (SHA-256 3427c28a1d05c7e5..., 49248 bytes; cites the PREREG hash: full). Verification-log outcome: fix round 1: **D14.4 (b) changed from passed to failed** after the construction fix (one account with tranches re-sized to 1/4); other verdicts unchanged.

#### Verdict (D14, verbatim)

| entry | hypothesis | result (as pre-registered) | consequence | register status |
|---|---|---|---|---|
| D14.1 | onchain_valuation-H9 | Spearman rho on 2014-01-01..2025-12-08 outside halving windows: Puell (issuance) vs P/SMA365 **0.968**; S2F vs time **0.991**; NUPL vs MVRV **1.000** (identity); valuation momentum VM1 / VM2 vs V7's trend features (largest) **0.793 / 0.763** (both with trend_100) | **Puell, S2F and NUPL are dropped from all future families** (rho >= 0.9); **valuation momentum is not dropped** (rho < 0.9: it stays a candidate and must be counted if a later family uses it) | passed (at least one metric dropped) |
| D14.2 | onchain_valuation-H12 (merged books_crypto-H8) | 'price > VWAP155' agrees with sign(trend_100) on **89.6%** of days and with sign(trend_200) on 79.0%; larger agreement 89.6% >= 80%; rho(log P/VWAP155, trend_100) = 0.930 | **redundant: onchain_valuation-H12 and books_crypto-H8 are dropped** (no return test in a later PREREG). Reading-dependent: see the flag | failed (redundant) |
| D14.3 | onchain_valuation-H15V | counting rule recorded; the reproduction check matches the note: the sigma windows differ at 2 of 4 tops (2017, 2021) | **every sigma window of an MVRV-Z threshold rule counts as a separate trial (at least 3) in any future on-chain family** | ran |
| D14.4 (a) | books_systematic-H9V | 24 decision hours, 85 USD cex0: CAGR 49.0..71.7% (median 62.0%), **cross-hour SD 6.62 points**; MaxDD -76.6..-63.9%, **SD 3.39 points**; hour 0 (live clock) CAGR 71.0%, rank 2 of 24 | diagnostic (feeds the owner's expectations; see the flag on hour 0) | ran |
| D14.4 (b) | books_systematic-H9V | **fix round 1 (D-D14-10, supersedes the registered construction):** one account whose 4 tranches each hold 1/4 of the account at their own decisions, 1,000 USD, vs the 24 single hours: SD of CAGR 3.15 vs 6.49 (ratio **0.484**), SD of MaxDD 1.09 vs 3.39 (ratio **0.320**), median CAGR 62.00% vs 62.69% at cex0: not met (median CAGR 0.69 points lower); at cex25 ratios **0.521** / 0.392, median 58.68% vs 56.95%: not met (CAGR SD ratio 0.521 > 0.5) | **tranching is not listed; timing luck accepted** (2.12: nothing changes the live core either way). Reading-dependent: of the 7 readings computed, only 'sub-accounts' (the registered construction, which departs from the PREREG wording) meets the rule; see the flag | failed (fix round 1; the registered 'passed' line is archived as superseded) |

##### Flags for the owner or the architect

- **D14.4 (a): the live 00:00 UTC clock is one of the luckiest of the 24.** At 85 USD cex0 hour 0 earns 71.0% a year (MaxDD -65.5%: the charter's V7ns figures of about 71% and -65.5%), rank 2 of 24 over 2014-01-01..2025-12-08 (rank 8 in S1, **rank 1 in S2**: 43.7% against a cross-hour median of 29.5%). The median over the 24 clocks is 62.0% and the worst hour (11:00) 49.0%. Earlier research chose V7's design on the 00:00 UTC clock with these same years (2.3: S1 and S2 are not fresh), so part of hour 0's lead may be in-sample fit rather than a property of that hour; the cross-hour median and spread are the less optimistic basis for the owner's expectations (a diagnostic, it changes nothing).
- **D14.4 (b): tranching is not listed; the registered pass did not survive the construction fix (fix round 1).** The registered run summed 4 sub-accounts that each started with 1/4 of the capital and were never brought back to 1/4 (D-D14-7). By 2025-12-08 the tranche weights inside an account had drifted to 0.09..0.50 (1,000 USD, cex0; 0.12..0.51 at cex25), so the account was no longer '4 tranches each holding 1/4 of the target', and summing compounding books adds return that does not come from tranching. That construction met the rule at both costs (cex0 SD ratios 0.418 / 0.364, median gap +0.33 points; cex25 0.456 / 0.421, +2.15). Rerun as one account in which each tranche is re-sized to 1/4 of the account at each of its decisions (D-D14-10; the re-sizing trades are real orders, charged with fees and spread), the spread across clocks falls but the rule is not met: at cex0 both SD ratios pass (0.484 / 0.320) but the tranched median CAGR is 0.69 points below the single-hour median; at cex25 the median is 1.73 points higher but the CAGR SD ratio is 0.521, above 0.5. The pooled account (one core inventory at the mean of the 4 targets, which nets the tranches' changes and drift into one order) fails at cex0 (median gap -0.86 points) and meets it at cex25. The verifier's four periodic-reset readings (the sub-books' returns set back to 1/4 after each day, month, quarter or year close, re-sizing not charged) all fail (cex0 median gaps -0.33..-0.16 points; cex25 CAGR SD ratios 0.520..0.530). Only the never-rebalanced sub-accounts pass. So, read as PREREG section 26 words it, tranching is not listed (register: failed); the label 'reading-dependent' records that one computed reading, the superseded construction, passes. (1) What tranching does at 1,000 USD in one account: it roughly halves the spread across clocks (CAGR SD 3.15 vs 6.49 points, MaxDD SD 1.09 vs 3.39 at cex0) without raising the typical outcome (median CAGR 62.00% vs 62.69% at cex0), and the schedule that contains the live hour ({0, 6, 12, 18}) earns 61.8% against hour 0's 71.4% at 1,000 USD cex0. It places about 4.1 times as many orders (190 vs 47 a year) at about the same proportional cost (0.28% vs 0.27% of mean value a year at cex0; 4.10% vs 3.99% at cex25), because the fees are proportional. (2) Caveats that apply to every reading: every book starts on 2014-01-01 and compounds (a 1,000 USD single-hour book ends at a median of 335 thousand USD on 2025-12-08), so the 0.00026 BTC minimum, which first exceeds 10 USD in 2021, hardly ever bound differently from the 10 USD minimum at 250 or 1,000 USD (the 'fixed' rows equal the price-rule rows exactly in the registered construction, and within 0.034 points of CAGR in the one-account reading, whose re-sizing orders are smaller). The test therefore does not measure the minimum-order friction of a 1,000 USD account today, which was the hypothesis's reason for a cost-aware test: at the 2025-12-08 close of 90639 USD the minimum is 23.6 USD, 9.4% of a 250 USD tranche (2.4% of a single 1,000 USD book), against V7ns's 2% rebalancing band. Each SD is taken over only 6 schedules (an SD from 6 values has a relative standard error of about 30%), and the deciding margins are small (cex25 CAGR SD ratio 0.521 against 0.5; cex0 median gap -0.69 points), so this fail means 'not shown', not 'shown harmful'. A later PREREG that wants a cost-aware tranching test at 1,000 USD should use rolling start dates or a capped account size (so the minimum binds as it would today) and a dispersion measure with more than 6 draws. The 250 USD feasibility report fails too in one account (cex0: median CAGR 2.88 points lower; cex25: CAGR SD ratio 0.537 > 0.5).
- **D14.2 is reading-dependent.** The pre-registered reading takes the larger of the two agreements (V7's trend sign = sign(trend_100) or sign(trend_200)): 89.6% with trend_100, so the proxy is redundant. Read against sign(trend_200) alone, the agreement is 79.0%, just under 80%, and the proxy would count as new information. Taking the mean of the two agreements (84.3%) also gives 'redundant'; only the reading 'must agree with both' would make the proxy new information. The other numbers point to redundancy: the continuous rho of log(P/VWAP155) with trend_100 is 0.930, and the state agrees with the trend basket's majority on 95.0% of the days without a tie.
- **D14.1: two readings matter.** (1) Puell's drop rests on the pre-registered halving exclusion: on all days rho = 0.857, because the issuance step after each halving is the only thing Puell adds to P/SMA365. (2) Valuation momentum is not dropped, but its proxy uses MVRV alone (CryptoQuant's P&L index also uses SOPR, which the frozen file does not have; D-D14-2); its largest rho is with trend_100 (0.793 / 0.763). A later on-chain family that uses valuation momentum must count it as a trial and should report its correlation with V7's trend features.

#### Verification log (D14, verbatim)

Adversarial verification of the registered run (4 findings) and what was done about each:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | serious | D14.4 (b)'s 'passed' (tranching listed for accounts >= 1,000 USD) rested on 4 sub-accounts that were never brought back to 1/4 (D-D14-7), against PREREG section 26's 'each holding 1/4 of the target'; the sub-accounts drift to weights 0.09..0.51 and the summed account's median-CAGR margin comes from summing compounding books. With the tranches reset to 1/4 the rule fails at both costs. | **Fixed (2.14), verdict changed.** Treated as a construction bug: every D14.4 (b) arm was rerun with one account whose tranches each hold 1/4 of it at their decisions (D-D14-10), as one counted variant (key b410bd0305d0c845); the registered line is archived. Result: rule not met (cex0: median CAGR 0.69 points lower; cex25: CAGR SD ratio 0.521 > 0.5): **tranching is not listed**. The verifier's reset readings were recomputed and reported (all fail), with a pooled one-account reading (fails at cex0) and the registered construction (the only reading that passes); D14.4 (b) is labelled reading-dependent for that reason. The one-tranche engine reproduces all 288 registered books (marks within 5.0e-08, metrics identical), the sub-account reading reproduces the registered (b) numbers exactly, and on synthetic data the multi-tranche engine equals an independent implementation of the specification. |
| 2 | minor | D14.2's 'redundant' depends on the reading (larger of the two agreements); disclosed and fixed before the run; the verifier's independent rebuild matched every number. | **Accepted, no rerun.** The mean-of-the-two reading (84.3%, also 'redundant') was added to the flag; only 'must agree with both' (79.0%) would make the proxy new information. |
| 3 | minor | D14.4 (b) does not test minimum-order friction at 1,000 USD (every book starts in 2014 and compounds, so the 0.00026 BTC minimum never binds differently from 10 USD), and its SDs rest on 6 schedules. Both disclosed. | **Accepted, no rerun.** The caveats now sit next to the D14.4 (b) verdict and flag (which is a fail, so no owner item goes forward); the flag records that the fail means 'not shown' and that a later PREREG should use rolling start dates or a capped account size and a dispersion measure with more than 6 draws. |
| 4 | minor | 'No input after engine day 2025-12-08 was read' was loose: lib's cached V7ns series (all minutes) and the full Coin Metrics file (to 2026-05) were loaded and then truncated. | **Fixed (wording and inputs).** The header now says that no data after engine day 2025-12-08 entered any computation and names what was truncated on load. The fix-round rerun reads a Coin Metrics copy cut at 2025-12-08 and no cached series (D-D14-11); its inputs equal the full-file build (clocks 0 and 23) and its books equal the registered ones, so nothing after the cut affected D14.4. |

#### Deviations of D14 (index: id and first words; full text under "Deviations" in `out/D14/RESULTS_D14.md`)

- D-D14-1 9 were fixed in b_D14.py's docstring before the registered run; none was made after a D14 outcome was seen. D-D14-10 and D-D14-11 are the fix round's (b_D14_fix1.py's ...
- D-D14-2 Valuation momentum proxy. CryptoQuant's P&L index (MVRV, NUPL, LTH/STH SOPR) has unpublished weights and SOPR is not in frozen/cm_btc.csv, so valuation momentum is ...
- D-D14-3 D14.2 construction and reading. VWAP155 from Bitstamp minutes: typical price (H+L+C)/3 x BTC volume over 155 engine days, flag-1 minutes weightless, zero-volume days ...
- D-D14-4 D14.3. The entry is a counting rule ('already run'); it is registered as one deterministic line with status ran. The reproduction check (tops = max PriceUSD per cycle ...
- D-D14-5 Decision clock. 'The daily decision at each of 24 hourly clock times' is read as moving V7's whole daily clock (features, model, confirmation, range-bid windows, target ...
- D-D14-6 Minimum order. 'Real 0.00026 BTC rounding' = lib's hook (ii), max(10 USD, 0.00026 BTC x price) per order, at every capital and in every tranche (the entry's own wording, ...
- D-D14-7 Tranches (registered; superseded by D-D14-10). Each tranche is an independent V7ns sub-account on 1/4 of the capital (own core orders, own range bid, own minimum, fees ...
- D-D14-8 Reading of rule (b). 'Dispersion -50%' read as (a) defines dispersion, the cross-schedule SD of both CAGR and MaxDD, each at most half that of the 24 single hours; ...
- D-D14-9 Common clock and the cut. Books on different clocks are compared at each real UTC day's engine close, valued from the run's ledger (cash and BTC after every fill up to ...
- D-D14-10 Tranches, fix round 1 (decides D14.4 (b)). One account; tranche k decides at hour o + 6k on its own clock, keeps its own core BTC and range bid, and at each of its ...
- D-D14-11 Inputs of the fix-round rerun. Coin Metrics from a copy of frozen/cm_btc.csv cut at 2025-12-08 (scratch, deleted after the run; frozen/ not edited); a zero interest ...

## 3. Every trial in the register (2.9)

All distinct keys of `out/trials.jsonl`, in the order they were first written, with the final status line of each key (sr = its t or Sharpe where the batch recorded one; n = its observations). Infrastructure keys are listed for completeness; they are not trials of any family.

| # | key (first 16) | kind | family | name | final status | sr | n |
|---|---|---|---|---|---|---|---|
| 1 | e26d775b3aa394e9 | research | infrastructure | batch L: benchmark series, acceptance runs, registry and inputs (not a hypothesis test) | registered |  |  |
| 2 | e9e27c65f7838cc3 | test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | failed |  | 262 |
| 3 | earlier\|C11\|0 | variant | F-VOL | C11 DVOL band horizon 1 days (earlier trial) | ran |  |  |
| 4 | earlier\|C11\|1 | variant | F-VOL | C11 DVOL band horizon 7 days (earlier trial) | ran |  |  |
| 5 | earlier\|C11\|2 | variant | F-VOL | C11 DVOL band horizon 30 days (earlier trial) | ran |  |  |
| 6 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 1 of 21 (earlier trial) | ran |  |  |
| 7 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 2 of 21 (earlier trial) | ran |  |  |
| 8 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 3 of 21 (earlier trial) | ran |  |  |
| 9 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 4 of 21 (earlier trial) | ran |  |  |
| 10 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 5 of 21 (earlier trial) | ran |  |  |
| 11 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 6 of 21 (earlier trial) | ran |  |  |
| 12 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 7 of 21 (earlier trial) | ran |  |  |
| 13 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 8 of 21 (earlier trial) | ran |  |  |
| 14 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 9 of 21 (earlier trial) | ran |  |  |
| 15 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 10 of 21 (earlier trial) | ran |  |  |
| 16 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 11 of 21 (earlier trial) | ran |  |  |
| 17 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 12 of 21 (earlier trial) | ran |  |  |
| 18 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 13 of 21 (earlier trial) | ran |  |  |
| 19 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 14 of 21 (earlier trial) | ran |  |  |
| 20 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 15 of 21 (earlier trial) | ran |  |  |
| 21 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 16 of 21 (earlier trial) | ran |  |  |
| 22 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 17 of 21 (earlier trial) | ran |  |  |
| 23 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 18 of 21 (earlier trial) | ran |  |  |
| 24 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 19 of 21 (earlier trial) | ran |  |  |
| 25 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 20 of 21 (earlier trial) | ran |  |  |
| 26 | earlier\|coreshap | variant | F-RISK | core-shape gate counted variant 21 of 21 (earlier trial) | ran |  |  |
| 27 | earlier\|core44\|F | variant | F-RISK | earlier core trial 1 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 28 | earlier\|core44\|F | variant | F-RISK | earlier core trial 2 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 29 | earlier\|core44\|F | variant | F-RISK | earlier core trial 3 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 30 | earlier\|core44\|F | variant | F-RISK | earlier core trial 4 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 31 | earlier\|core44\|F | variant | F-RISK | earlier core trial 5 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 32 | earlier\|core44\|F | variant | F-RISK | earlier core trial 6 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 33 | earlier\|core44\|F | variant | F-RISK | earlier core trial 7 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 34 | earlier\|core44\|F | variant | F-RISK | earlier core trial 8 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 35 | earlier\|core44\|F | variant | F-RISK | earlier core trial 9 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 36 | earlier\|core44\|F | variant | F-RISK | earlier core trial 10 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 37 | earlier\|core44\|F | variant | F-RISK | earlier core trial 11 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 38 | earlier\|core44\|F | variant | F-RISK | earlier core trial 12 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 39 | earlier\|core44\|F | variant | F-RISK | earlier core trial 13 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 40 | earlier\|core44\|F | variant | F-RISK | earlier core trial 14 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 41 | earlier\|core44\|F | variant | F-RISK | earlier core trial 15 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 42 | earlier\|core44\|F | variant | F-RISK | earlier core trial 16 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 43 | earlier\|core44\|F | variant | F-RISK | earlier core trial 17 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 44 | earlier\|core44\|F | variant | F-RISK | earlier core trial 18 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 45 | earlier\|core44\|F | variant | F-RISK | earlier core trial 19 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 46 | earlier\|core44\|F | variant | F-RISK | earlier core trial 20 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 47 | earlier\|core44\|F | variant | F-RISK | earlier core trial 21 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 48 | earlier\|core44\|F | variant | F-RISK | earlier core trial 22 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 49 | earlier\|core44\|F | variant | F-RISK | earlier core trial 23 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 50 | earlier\|core44\|F | variant | F-RISK | earlier core trial 24 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 51 | earlier\|core44\|F | variant | F-RISK | earlier core trial 25 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 52 | earlier\|core44\|F | variant | F-RISK | earlier core trial 26 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 53 | earlier\|core44\|F | variant | F-RISK | earlier core trial 27 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 54 | earlier\|core44\|F | variant | F-RISK | earlier core trial 28 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 55 | earlier\|core44\|F | variant | F-RISK | earlier core trial 29 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 56 | earlier\|core44\|F | variant | F-RISK | earlier core trial 30 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 57 | earlier\|core44\|F | variant | F-RISK | earlier core trial 31 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 58 | earlier\|core44\|F | variant | F-RISK | earlier core trial 32 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 59 | earlier\|core44\|F | variant | F-RISK | earlier core trial 33 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 60 | earlier\|core44\|F | variant | F-RISK | earlier core trial 34 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 61 | earlier\|core44\|F | variant | F-RISK | earlier core trial 35 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 62 | earlier\|core44\|F | variant | F-RISK | earlier core trial 36 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 63 | earlier\|core44\|F | variant | F-RISK | earlier core trial 37 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 64 | earlier\|core44\|F | variant | F-RISK | earlier core trial 38 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 65 | earlier\|core44\|F | variant | F-RISK | earlier core trial 39 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 66 | earlier\|core44\|F | variant | F-RISK | earlier core trial 40 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 67 | earlier\|core44\|F | variant | F-RISK | earlier core trial 41 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 68 | earlier\|core44\|F | variant | F-RISK | earlier core trial 42 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 69 | earlier\|core44\|F | variant | F-RISK | earlier core trial 43 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 70 | earlier\|core44\|F | variant | F-RISK | earlier core trial 44 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 71 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 1 of 21 (earlier trial) | ran |  |  |
| 72 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 2 of 21 (earlier trial) | ran |  |  |
| 73 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 3 of 21 (earlier trial) | ran |  |  |
| 74 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 4 of 21 (earlier trial) | ran |  |  |
| 75 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 5 of 21 (earlier trial) | ran |  |  |
| 76 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 6 of 21 (earlier trial) | ran |  |  |
| 77 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 7 of 21 (earlier trial) | ran |  |  |
| 78 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 8 of 21 (earlier trial) | ran |  |  |
| 79 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 9 of 21 (earlier trial) | ran |  |  |
| 80 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 10 of 21 (earlier trial) | ran |  |  |
| 81 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 11 of 21 (earlier trial) | ran |  |  |
| 82 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 12 of 21 (earlier trial) | ran |  |  |
| 83 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 13 of 21 (earlier trial) | ran |  |  |
| 84 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 14 of 21 (earlier trial) | ran |  |  |
| 85 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 15 of 21 (earlier trial) | ran |  |  |
| 86 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 16 of 21 (earlier trial) | ran |  |  |
| 87 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 17 of 21 (earlier trial) | ran |  |  |
| 88 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 18 of 21 (earlier trial) | ran |  |  |
| 89 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 19 of 21 (earlier trial) | ran |  |  |
| 90 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 20 of 21 (earlier trial) | ran |  |  |
| 91 | earlier\|coreshap | variant | F-FALLBACK | core-shape gate counted variant 21 of 21 (earlier trial) | ran |  |  |
| 92 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 1 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 93 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 2 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 94 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 3 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 95 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 4 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 96 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 5 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 97 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 6 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 98 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 7 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 99 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 8 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 100 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 9 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 101 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 10 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 102 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 11 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 103 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 12 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 104 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 13 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 105 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 14 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 106 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 15 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 107 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 16 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 108 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 17 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 109 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 18 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 110 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 19 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 111 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 20 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 112 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 21 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 113 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 22 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 114 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 23 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 115 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 24 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 116 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 25 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 117 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 26 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 118 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 27 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 119 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 28 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 120 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 29 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 121 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 30 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 122 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 31 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 123 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 32 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 124 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 33 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 125 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 34 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 126 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 35 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 127 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 36 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 128 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 37 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 129 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 38 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 130 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 39 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 131 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 40 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 132 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 41 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 133 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 42 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 134 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 43 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 135 | earlier\|core44\|F | variant | F-FALLBACK | earlier core trial 44 of 44 (35 vol_core, 9 competitive) | ran |  |  |
| 136 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 L | ran |  |  |
| 137 | c800fd4f4aeed78c | research | infrastructure | batch L fix round: benchmark-only sleeve P&L for the power worlds of B3.4 and B8.2 guard (not a hypothesis ... | registered |  |  |
| 138 | e9e27c65f7838cc3 | variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | ran |  |  |
| 139 | 301bdc591cec1a34 | variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | failed |  | 262 |
| 140 | 60d4445a7ee7c134 | test | deterministic | D13.1 volatility_regimes-H11V: return-volatility asymmetry by year | failed |  |  |
| 141 | f5feb869141b9782 | test | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | ran |  |  |
| 142 | 3b58892baf154bf0 | test | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | ran |  |  |
| 143 | fad21623092fb9d7 | test | deterministic | D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage) | ran |  |  |
| 144 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D13 | ran |  |  |
| 145 | 2f6b3c0a4c31f60f | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | archived |  |  |
| 146 | 6476e2306b82bce1 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | archived |  |  |
| 147 | 33cb467c0cacbe5b | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | archived |  |  |
| 148 | ed67237506a1a33c | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | archived |  |  |
| 149 | 211d1a776245f6b8 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | archived |  |  |
| 150 | dfd2748983f6e214 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | archived |  |  |
| 151 | 0adf76b81e68389f | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | archived |  |  |
| 152 | 6d702683dbcb56ee | variant | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | ran |  |  |
| 153 | b2fbc352bd605fb6 | variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | failed |  |  |
| 154 | eb9669f4f488d215 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 155 | 19f4d36b6d67f1ca | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed |  | 10000 |
| 156 | 353dc58f254bf947 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 157 | 0cb388f5c21b44a8 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 158 | 40bcc8173168bae0 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 159 | 3bce9c2ec5d89645 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 160 | 0eb2f9298857caf0 | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran |  | 10000 |
| 161 | e942a5646db25ab5 | variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | failed |  |  |
| 162 | 913a88850f0692de | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 163 | ccc58b2b509afa55 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed |  | 10000 |
| 164 | cc9d1f78b55f4cd5 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | passed |  | 10000 |
| 165 | 5dd8c45027948579 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 166 | 6f8f363ec1f80c2e | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 167 | c8b54878afe67803 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 168 | ebba0e2e56b41eb1 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran |  | 10000 |
| 169 | 5a0b271514610169 | test | deterministic | D6.1 methodology-H4 [a vol-scaled]: batch D6 (forward-test machinery B) | archived |  |  |
| 170 | a5627699c4f3f4ee | test | deterministic | D6.1 methodology-H4 [b beta-adjusted]: batch D6 (forward-test machinery B) | archived |  |  |
| 171 | c91b7c90bcc96f91 | test | deterministic | D6.1 methodology-H4 [c sigma-standardized placebo]: batch D6 (forward-test machinery B) | archived |  |  |
| 172 | 3cd8875d1674d332 | test | deterministic | D6.2 methodology-H5 [StepM vs Holm]: batch D6 (forward-test machinery B) | archived |  |  |
| 173 | af11f55e2d7a89fd | test | deterministic | D6.3 methodology-H9 [discount]: batch D6 (forward-test machinery B) | archived |  |  |
| 174 | aade783b2161eb1b | test | deterministic | D6.4 methodology-H10 [gate as written]: batch D6 (forward-test machinery B) | archived |  |  |
| 175 | 291ce3ad1842409f | test | deterministic | D6.4 methodology-H10 [tighter gate]: batch D6 (forward-test machinery B) | archived |  |  |
| 176 | 269a01cfc5d00acd | test | deterministic | D6.5 continuous_learning-H10V [PYS replica]: batch D6 (forward-test machinery B) | archived |  |  |
| 177 | 600f5bfaddefdc50 | test | deterministic | D6.5 continuous_learning-H10V [note design]: batch D6 (forward-test machinery B) | archived |  |  |
| 178 | d964c2db52ec3b31 | test | deterministic | D6.6 continuous_learning-H11V [ADWIN raw]: batch D6 (forward-test machinery B) | archived |  |  |
| 179 | 1d9d028a1e49c2cc | test | deterministic | D6.6 continuous_learning-H11V [ADWIN std]: batch D6 (forward-test machinery B) | archived |  |  |
| 180 | 721c77e8cd9a7905 | test | deterministic | D6.6 continuous_learning-H11V [PH raw]: batch D6 (forward-test machinery B) | archived |  |  |
| 181 | eecdc8c5aee9aef7 | test | deterministic | D6.6 continuous_learning-H11V [PH std]: batch D6 (forward-test machinery B) | archived |  |  |
| 182 | 175079aa152aee07 | test | deterministic | D6.6 continuous_learning-H11V [DDM raw]: batch D6 (forward-test machinery B) | archived |  |  |
| 183 | 0ff7d338212345b8 | test | deterministic | D6.6 continuous_learning-H11V [DDM std]: batch D6 (forward-test machinery B) | archived |  |  |
| 184 | aa54c3fbb01e8794 | test | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting raw]: batch D6 (forward-test machinery B) | archived |  |  |
| 185 | 25f92ffc315f89f0 | test | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting std]: batch D6 (forward-test machinery B) | archived |  |  |
| 186 | 9ff1099321096f83 | test | deterministic | D6.1 methodology-H4 [a vol-scaled]: batch D6 (forward-test machinery B) | failed |  | 10000 |
| 187 | c975bf1d2a762f92 | test | deterministic | D6.1 methodology-H4 [b beta-adjusted]: batch D6 (forward-test machinery B) | failed |  | 10000 |
| 188 | ebba2d9fa49d511e | test | deterministic | D6.1 methodology-H4 [c sigma-standardized placebo]: batch D6 (forward-test machinery B) | failed |  | 10000 |
| 189 | 1b262d58fd9155a1 | test | deterministic | D6.2 methodology-H5 [StepM vs Holm]: batch D6 (forward-test machinery B) | failed |  | 200 |
| 190 | 31bbfd9cdaed873f | test | deterministic | D6.3 methodology-H9 [discount]: batch D6 (forward-test machinery B) | passed |  | 10000 |
| 191 | e76ee328acd89bea | test | deterministic | D6.4 methodology-H10 [gate as written]: batch D6 (forward-test machinery B) | passed |  | 100 |
| 192 | c817e3c8f09d6c18 | test | deterministic | D6.4 methodology-H10 [tighter gate]: batch D6 (forward-test machinery B) | passed |  | 100 |
| 193 | 29e9c10c7d0ed6d1 | test | deterministic | D6.5 continuous_learning-H10V [PYS replica]: batch D6 (forward-test machinery B) | passed |  | 14600000 |
| 194 | e2b061a2db439b73 | test | deterministic | D6.5 continuous_learning-H10V [note design]: batch D6 (forward-test machinery B) | failed |  | 14600000 |
| 195 | c2a55d2c15f78ca1 | test | deterministic | D6.6 continuous_learning-H11V [ADWIN raw]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 196 | ae31027e2099e96e | test | deterministic | D6.6 continuous_learning-H11V [ADWIN std]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 197 | d8d5ee170467a2a4 | test | deterministic | D6.6 continuous_learning-H11V [PH raw]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 198 | b98be92f35bdc044 | test | deterministic | D6.6 continuous_learning-H11V [PH std]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 199 | 931008301c80125c | test | deterministic | D6.6 continuous_learning-H11V [DDM raw]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 200 | ad0d3630bddd1fc8 | test | deterministic | D6.6 continuous_learning-H11V [DDM std]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 201 | 6581143fe769685b | test | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting raw]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 202 | 79d936cae4052c67 | test | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting std]: batch D6 (forward-test machinery B) | archived |  | 32120000 |
| 203 | b785ba2ffeb5bf4a | variant | deterministic | D6.1 methodology-H4 [a vol-scaled]: batch D6 rerun after the D-D6-11 fix | failed |  | 10000 |
| 204 | cca34da4e1523e4e | variant | deterministic | D6.1 methodology-H4 [b beta-adjusted]: batch D6 rerun after the D-D6-11 fix | failed |  | 10000 |
| 205 | e50fd8ca99f34068 | variant | deterministic | D6.1 methodology-H4 [c sigma-standardized placebo]: batch D6 rerun after the D-D6-11 fix | failed |  | 10000 |
| 206 | bb8c5c3ba1862ceb | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 207 | fbc5ee16d61383da | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 208 | 40d33acf06731518 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed |  | 10000 |
| 209 | 68a617e4ddfa5046 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 210 | ecbd567b493f2f4c | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | passed |  | 10000 |
| 211 | 30fa3703ab477ff8 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 212 | 9cb2c82d9c9a2e50 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 213 | af2e407d4099312e | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 214 | 1f4c63c9251f58e0 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 215 | 2cd86b651b271d31 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 216 | c57287d79c31bbce | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed |  | 10000 |
| 217 | e022801e8a3de642 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A), null-construction sensitivity | ran |  | 10000 |
| 218 | 66a9f8bcdeb31a0d | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran |  | 10000 |
| 219 | be9cc39d088d9add | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A), null-construction ... | ran |  | 10000 |
| 220 | b533f8d8a994e150 | variant | deterministic | D13.1 volatility_regimes-H11V: return-volatility asymmetry by year | failed |  | 4015 |
| 221 | 20507da66845582f | variant | deterministic | D6.1 methodology-H4 [a vol-scaled]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 10000 |
| 222 | 87d3391e4f6e0a6f | variant | deterministic | D6.1 methodology-H4 [b beta-adjusted]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 10000 |
| 223 | 8bab510b944d4284 | variant | deterministic | D6.1 methodology-H4 [c sigma-standardized placebo]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 10000 |
| 224 | a33e0016994baf1d | variant | deterministic | D6.6 continuous_learning-H11V [ADWIN raw]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | passed |  | 32120000 |
| 225 | 5289de969a56f180 | variant | deterministic | D6.6 continuous_learning-H11V [ADWIN std]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 32120000 |
| 226 | 25aab98d0479ab73 | variant | deterministic | D6.6 continuous_learning-H11V [PH raw]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | passed |  | 32120000 |
| 227 | e0d7c0578ed135af | variant | deterministic | D6.6 continuous_learning-H11V [PH std]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 32120000 |
| 228 | 6fba7374634e595a | variant | deterministic | D6.6 continuous_learning-H11V [DDM raw]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | passed |  | 32120000 |
| 229 | 0dded732da2de5e8 | variant | deterministic | D6.6 continuous_learning-H11V [DDM std]: batch D6 rerun after the D-D6-13 fix (exposure alignment) | failed |  | 32120000 |
| 230 | 9341d26058d0ae26 | variant | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting raw]: batch D6 rerun after the D-D6-13 fix (exposure ... | passed |  | 32120000 |
| 231 | 0c1984a5d7d57070 | variant | deterministic | D6.6 continuous_learning-H11V [PH no-forgetting std]: batch D6 rerun after the D-D6-13 fix (exposure ... | failed |  | 32120000 |
| 232 | 73c8ef6d109135f8 | test | F-EXEC | B5.1-policy execution_small-H1: batch B5 (execution fidelity on CEX.IO quotes) | archived | 0.7064 | 139 |
| 233 | 306efb30e2ee8c35 | test | F-EXEC | B5.1-Dnf-W5 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | archived |  | 0 |
| 234 | 9727dcf0c481a5c5 | test | F-EXEC | B5.1-Dnf-W15 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | archived |  | 0 |
| 235 | 20065311455061f3 | test | F-EXEC | B5.1-Dnf-W60 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | archived |  | 0 |
| 236 | f13b0d817a1f9a85 | test | F-EXEC | B5.1-Dnf-W240 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | archived |  | 0 |
| 237 | b473822c533b864d | test | F-EXEC | B5.2 execution_small-H2: batch B5 (execution fidelity on CEX.IO quotes) | failed | 7.6604 | 38600 |
| 238 | 61a3a43055da1e19 | test | F-EXEC | B5.3 execution_small-H3: batch B5 (execution fidelity on CEX.IO quotes) | failed | -323.2423 | 104310 |
| 239 | c03fc6c210be52f8 | test | F-EXEC | B5.4 microstructure_orderflow-H4: batch B5 (execution fidelity on CEX.IO quotes) | failed | 0.4698 | 144 |
| 240 | 120604281a117bea | test | F-EXEC | B5.5-AR microstructure_orderflow-H6: batch B5 (execution fidelity on CEX.IO quotes) | failed | -6.4201 | 161 |
| 241 | cad5fe69bd3f16ce | test | F-EXEC | B5.5-CS microstructure_orderflow-H6: batch B5 (execution fidelity on CEX.IO quotes) | failed | -5.9891 | 161 |
| 242 | 6ce99f09d2af4f0e | test | F-EXEC | B5.6-guard venue_counterparty_risk-H2: batch B5 (execution fidelity on CEX.IO quotes) | failed |  | 7 |
| 243 | 299a72bf237ab09d | test | F-EXEC | B5.6-basis_window venue_counterparty_risk-H2: batch B5 (execution fidelity on CEX.IO quotes) | failed | 0.8099 | 7 |
| 244 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B5 | ran |  |  |
| 245 | cc3695c0ab36ddd8 | variant | F-EXEC | B5.1-policy execution_small-H1: batch B5 (execution fidelity on CEX.IO quotes) | failed | 0.7064 | 139 |
| 246 | 0bf67b04b6c3e784 | variant | F-EXEC | B5.1-Dnf-W5 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | failed |  | 0 |
| 247 | e447356c2d52a589 | variant | F-EXEC | B5.1-Dnf-W15 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | failed |  | 0 |
| 248 | f8c6db0375a54d19 | variant | F-EXEC | B5.1-Dnf-W60 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | failed |  | 0 |
| 249 | 8c6dee47336a85af | variant | F-EXEC | B5.1-Dnf-W240 execution_small-H9V (merged): batch B5 (execution fidelity on CEX.IO quotes) | failed |  | 0 |
| 250 | c1cbe74f9599ef9b | test | F-VOL | B7.1-b volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 251 | 5db65f24d1701b3c | test | F-VOL | B7.1-c volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 252 | 75c497a5ef54c619 | test | F-VOL | B7.1-d volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 253 | 01ee0da2a5ed4a94 | test | F-VOL | B7.1-e volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 254 | 061ef21e8f986121 | test | F-VOL | B7.1-g volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 255 | 06ad77c43d36cf72 | test | F-VOL | B7.1-g2 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 256 | 45a3ada3c912fcac | test | F-VOL | B7.1-k volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 257 | 05ae63e859c7e32e | test | F-VOL | B7.1-h volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 258 | 33bf6495bdb27845 | test | F-VOL | B7.1-i volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 259 | 4ea3adfe4dada2b3 | test | F-VOL | B7.1-j1 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 260 | f50d6eb23b5a5579 | test | F-VOL | B7.1-j2 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 261 | a9921b742f4b3284 | test | F-DIST | B7.2-t volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 262 | 90819af2fe4ddbfd | test | F-DIST | B7.2-evt volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 263 | d3c2d8c9d266d33e | test | F-DIST | B7.2-evt_hmm volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 264 | f0cef44f03b3b0de | test | F-DIST | B7.2-cqr volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 265 | d320526838169569 | test | F-DIST | B7.2-qgbm volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 266 | f1806d9df46b3383 | test | F-DIST | B7.3-mag_1d-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 267 | 092995d54e57c4ac | test | F-DIST | B7.3-mag_1d-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 268 | 7c30ddf3c9ecf9d3 | test | F-DIST | B7.3-mag_7d-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 269 | 96cac01d2cd1c33e | test | F-DIST | B7.3-mag_7d-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 270 | 724f619e52e33663 | test | F-DIST | B7.3-mag_1d_cal-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 271 | 89e6f35a950e3ca7 | test | F-DIST | B7.3-mag_1d_cal-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 272 | aa069520c2ea9275 | test | F-DIST | B7.4-b forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 273 | 5812b60788515c26 | test | F-DIST | B7.4-c forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 274 | 8e82c3a364aac1d0 | test | F-DIST | B7.4-d forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 275 | e2423c0248184239 | test | F-DIST | B7.4-e forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 276 | ddce3905b7cd3eae | test | F-DIST | B7.4-f forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 277 | 06f57ca776bba831 | test | F-DIST | B7.4-g forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 278 | d8e1c1ec2b288811 | test | F-DIST | B7.4-h forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 279 | 9db35f6316957e06 | test | F-DIST | B7.4-ii forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 280 | 0310f931a5c6b8c4 | test | F-DIST | B7.4-iii forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 281 | 87dcd7762ab1ec3c | test | F-DIST | B7.4-iv forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 282 | 2f975abf80a64c62 | test | F-DIST | B7.4-v forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 283 | e509437d3dcf2973 | test | F-DIST | B7.5-1h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 284 | a0997594289baf1d | test | F-DIST | B7.5-4h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 285 | 50369ceb0f32ed29 | test | F-DIST | B7.5-1d forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 286 | bef75b92bfab5fc2 | test | F-DIST | B7.5-daily-hl forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 287 | 39cf5406aa962908 | test | F-DIST | B7.6-allhz forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 288 | 34b74b0d410a2d08 | test | F-DIST | B7.6-logistic forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived |  |  |
| 289 | d125d73745efb60c | variant | F-VOL | B7.1-b volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -0.805 | 1437 |
| 290 | dbf339b9b37a22c1 | variant | F-VOL | B7.1-c volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -0.2284 | 1437 |
| 291 | dc11335a479d0188 | variant | F-VOL | B7.1-d volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -1.2742 | 1437 |
| 292 | 91883fc1d95d0e33 | variant | F-VOL | B7.1-e volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -0.5283 | 1437 |
| 293 | 83ccf7d5b3049aec | variant | F-VOL | B7.1-g volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -8.0157 | 1437 |
| 294 | 3ec00315598cd110 | variant | F-VOL | B7.1-g2 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -8.7697 | 1437 |
| 295 | 8baaa87963461a4f | variant | F-VOL | B7.1-k volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -7.8606 | 1437 |
| 296 | e27913f3b8c3859b | variant | F-VOL | B7.1-h volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -3.2058 | 1437 |
| 297 | 4210509bbd550fc2 | variant | F-VOL | B7.1-i volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | -2.9991 | 1437 |
| 298 | dee6c73139143db1 | variant | F-VOL | B7.1-j1 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | 7.8192 | 1437 |
| 299 | eb7c7591bcb162f6 | variant | F-VOL | B7.1-j2 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | 3.0578 | 1437 |
| 300 | fe85e89e5b57287d | variant | F-DIST | B7.2-t volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | failed | 0.1335 | 1437 |
| 301 | 79aa5d1f5a0ed6ef | variant | F-DIST | B7.2-evt volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | failed | 0.1026 | 1437 |
| 302 | 713f02587cdd514e | variant | F-DIST | B7.2-evt_hmm volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | failed | 0.1479 | 1437 |
| 303 | a7956a3134e1c509 | variant | F-DIST | B7.2-cqr volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | failed | -1.3531 | 1431 |
| 304 | 3880dd2dc0e2d911 | variant | F-DIST | B7.2-qgbm volatility_regimes-H3: batch B7 (volatility, distribution and band forecasts) | failed | -2.1029 | 1437 |
| 305 | dce9239fb390280a | variant | F-DIST | B7.3-mag_1d-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 5.072 | 1437 |
| 306 | 8750d8e9a58144b2 | variant | F-DIST | B7.3-mag_1d-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 5.3619 | 1437 |
| 307 | cdd880afb9b1cd9f | variant | F-DIST | B7.3-mag_7d-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 3.9585 | 1431 |
| 308 | 97a5a89f3bf8686d | variant | F-DIST | B7.3-mag_7d-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 4.0385 | 1431 |
| 309 | 8ad0a8f80ed0a90a | variant | F-DIST | B7.3-mag_1d_cal-isotonic forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 7.9407 | 1437 |
| 310 | 3c64f261cf6cb6b5 | variant | F-DIST | B7.3-mag_1d_cal-platt forecast_science-H1: batch B7 (volatility, distribution and band forecasts) | failed | 8.1389 | 1437 |
| 311 | 8e441fb58ae7aa58 | variant | F-DIST | B7.4-b forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 4.5101 | 1437 |
| 312 | 1f800c1f5d1e55e7 | variant | F-DIST | B7.4-c forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 3.2922 | 1437 |
| 313 | 7218d6787ee28a3b | variant | F-DIST | B7.4-d forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 3.6972 | 1437 |
| 314 | dbfbf5645b4e0f28 | variant | F-DIST | B7.4-e forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 2.7032 | 1437 |
| 315 | 103ec4d9f621e0f5 | variant | F-DIST | B7.4-f forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 5.9655 | 1437 |
| 316 | d206d25fc08d6c63 | variant | F-DIST | B7.4-g forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 3.7073 | 1437 |
| 317 | 7625d12b7e5dd18d | variant | F-DIST | B7.4-h forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 0.3176 | 1437 |
| 318 | 0719f7855d3e8aa7 | variant | F-DIST | B7.4-ii forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 5.992 | 1437 |
| 319 | 63cdc971d46c8035 | variant | F-DIST | B7.4-iii forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 6.1379 | 1437 |
| 320 | 16eea2545c802251 | variant | F-DIST | B7.4-iv forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 5.9642 | 1437 |
| 321 | 32566be82299c296 | variant | F-DIST | B7.4-v forecast_science-H2: batch B7 (volatility, distribution and band forecasts) | failed | 3.7499 | 1437 |
| 322 | 784824366ac09cb6 | variant | F-DIST | B7.5-1h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  | 34512 |
| 323 | 80c3fea074a5e0b8 | variant | F-DIST | B7.5-4h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  | 8628 |
| 324 | 31888948869a1350 | variant | F-DIST | B7.5-1d forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | archived |  | 1438 |
| 325 | b01b3273bbe670be | variant | F-DIST | B7.5-daily-hl forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | failed | -0.9508 | 1437 |
| 326 | b384c677a5c093d6 | variant | F-DIST | B7.6-allhz forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived | 4.7895 | 1437 |
| 327 | b21d8f69720f92d9 | variant | F-DIST | B7.6-logistic forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived | -5.7402 | 1437 |
| 328 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B7 | ran |  |  |
| 329 | 888b43a0b34d4cdb | variant | F-DIST | B7.6-allhz forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived | 4.7895 | 1437 |
| 330 | 1b16f803e6c9711f | variant | F-DIST | B7.6-logistic forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | archived | -3.2238 | 1437 |
| 331 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B7 fix round 1 | ran |  |  |
| 332 | d31aa16430fcac2f | variant | F-VOL | B7.1-j1 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | 9.4329 | 891 |
| 333 | 264e1fc26794057f | variant | F-VOL | B7.1-j2 volatility_regimes-H1: batch B7 (volatility, distribution and band forecasts) | failed | 3.937 | 891 |
| 334 | 337dfffb954a2e6a | variant | F-DIST | B7.5-1h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | failed | 13.0874 | 34512 |
| 335 | 8445c70dd1dcf68d | variant | F-DIST | B7.5-4h forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | passed | 2.8094 | 8628 |
| 336 | bd2ce52743951eed | variant | F-DIST | B7.5-1d forecast_science-H4: batch B7 (volatility, distribution and band forecasts) | failed | 6.0364 | 1438 |
| 337 | 99ee6de7121c4d95 | variant | F-DIST | B7.6-allhz forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | failed | 4.7895 | 1437 |
| 338 | a326f2c765e93926 | variant | F-DIST | B7.6-logistic forecast_science-H6: batch B7 (volatility, distribution and band forecasts) | failed | -3.2238 | 1437 |
| 339 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B7 fix round 2 | ran |  |  |
| 340 | 0e9c592f9256523d | test | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/vol and implied-vol layers) | archived | -1.3434 | 1923 |
| 341 | 3efca2f803d1da2f | test | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/vol and implied-vol layers) | archived | -3.9562 | 1923 |
| 342 | 15a6fc7d764a590e | test | F-CRASH | B1.2-bottom crash_tail_model-H2: batch B1 (crash model, price/vol and implied-vol layers) | failed | 1.1022 | 606 |
| 343 | b70a5085a013ab95 | test | F-CRASH | B1.2-top crash_tail_model-H2: batch B1 (crash model, price/vol and implied-vol layers) | failed | 1.1317 | 606 |
| 344 | cb70bb7b6825d998 | test | F-CRASH | B1.3 crash_tail_model-H8: batch B1 (crash model, price/vol and implied-vol layers) | failed |  | 1524 |
| 345 | 08fa7292fd737c38 | test | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | archived | 0.9254 | 11152 |
| 346 | 9ece1491886d4916 | test | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | archived | 0.4002 | 11129 |
| 347 | 4b528caabd42b9f9 | test | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | archived | 0.011 | 469 |
| 348 | d83c16e1ac2ea4ae | test | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | archived | -3.9708 | 469 |
| 349 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B1 | ran |  |  |
| 350 | 7cc58c8e6d108618 | variant | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/vol and implied-vol layers) | failed | -1.3434 | 1923 |
| 351 | 11e22997960c1b2d | variant | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/vol and implied-vol layers) | failed | -3.9562 | 1923 |
| 352 | 9abc6c71a0e2cb4a | variant | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | failed | 0.8941 | 11235 |
| 353 | 5bb9444be0442787 | variant | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | failed | 0.3924 | 11189 |
| 354 | 27b44deab59bef3c | variant | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | failed | 0.011 | 469 |
| 355 | f52a5de405a885b4 | variant | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, price/vol and implied-vol layers) | failed | -3.9708 | 469 |
| 356 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B1 fix round 1 | ran |  |  |
| 357 | eab89e03adf94f64 | test | F-CRASH | B2.1-F7 crash_tail_model-H4: batch B2 (crash model, crypto flags and the Crypto Carry replication) | failed | -0.4063 | 548 |
| 358 | 200ed54cb1305536 | test | F-CRASH | B2.1-F30 crash_tail_model-H4: batch B2 (crash model, crypto flags and the Crypto Carry replication) | failed | -1.2558 | 126 |
| 359 | ad5b7068d4fded68 | test | F-CRASH | B2.2-BTC-skew1m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | -0.6182 | 46 |
| 360 | a70041b79ba40009 | test | F-CRASH | B2.2-BTC-skew3m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 1.8714 | 15 |
| 361 | e0bd72204c262169 | test | F-CRASH | B2.2-BTC-ret1m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 0.6305 | 46 |
| 362 | 8ebae8b28fa4b2c0 | test | F-CRASH | B2.2-BTC-ret3m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 1.2772 | 15 |
| 363 | b2100e837fc651bb | test | F-CRASH | B2.2-ETH-skew1m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 1.5024 | 46 |
| 364 | ed40b0f4f4e259fe | test | F-CRASH | B2.2-ETH-skew3m derivatives_positioning-H12V: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 0.7626 | 15 |
| 365 | 3e17a7ca1d7f4176 | test | F-CRASH | B2.3 onchain_valuation-H1: batch B2 (crash model, crypto flags and the Crypto Carry replication) | failed | -0.1483 | 4180 |
| 366 | 98774fb0498e98f5 | test | F-CRASH | B2.4-A sentiment_attention_news-H2: batch B2 (crash model, crypto flags and the Crypto Carry replication) | failed | 2.117 | 2611 |
| 367 | 53bd50174e801e64 | test | F-CRASH | B2.4-B sentiment_attention_news-H2: batch B2 (crash model, crypto flags and the Crypto Carry replication) | failed | 5.8759 | 1743 |
| 368 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B2 | ran |  |  |
| 369 | 07ae49d8e83887d6 | variant | F-CRASH | B2.1-F7-era crash_tail_model-H4: batch B2 (crash model, crypto flags and the Crypto Carry replication), fix ... | failed | -0.4063 | 548 |
| 370 | 3cda5983d456b196 | variant | F-CRASH | B2.1-F30-era crash_tail_model-H4: batch B2 (crash model, crypto flags and the Crypto Carry replication), fix ... | failed | -1.2558 | 126 |
| 371 | d9c5c871e77ad63f | variant | F-CRASH | B2.4-A-fromorigin sentiment_attention_news-H2: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | -0.297 | 2611 |
| 372 | 468960932136a28d | variant | F-CRASH | B2.4-B-fromorigin sentiment_attention_news-H2: batch B2 (crash model, crypto flags and the Crypto Carry ... | failed | 0.5252 | 1743 |
| 373 | 339889d60b511b7a | research | infrastructure | batch B3: frozen crash models M0 and M* (Layer 0, flags, base rates, states; not a hypothesis test) | registered |  |  |
| 374 | earlier\|Mstar\|0 | variant | F-SLEEVE | M* composition choice 1 of 9: B1.1 F3+F4 layer (B1.1-F3F4) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 375 | earlier\|Mstar\|1 | variant | F-SLEEVE | M* composition choice 2 of 9: F4b (B1.1-F4b) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 376 | earlier\|Mstar\|2 | variant | F-SLEEVE | M* composition choice 3 of 9: IV bottom-tail term (B1.2-bottom) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 377 | earlier\|Mstar\|3 | variant | F-SLEEVE | M* composition choice 4 of 9: IV top-tail term (B1.2-top) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 378 | earlier\|Mstar\|4 | variant | F-SLEEVE | M* composition choice 5 of 9: recalibration (B1.3) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 379 | earlier\|Mstar\|5 | variant | F-SLEEVE | M* composition choice 6 of 9: F1+F2 (B2.1-F7/F30) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 380 | earlier\|Mstar\|6 | variant | F-SLEEVE | M* composition choice 7 of 9: MVRV flag (B2.3) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 381 | earlier\|Mstar\|7 | variant | F-SLEEVE | M* composition choice 8 of 9: attention flag (A) (B2.4-A) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 382 | earlier\|Mstar\|8 | variant | F-SLEEVE | M* composition choice 9 of 9: joint flag (B) (B2.4-B) (B3; earlier/choice trial, 2.9) | ran |  |  |
| 383 | 63f156a5c52ba876 | test | F-SLEEVE | B3.1-G1-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 1.792 | 1438 |
| 384 | 98903b67db3f8377 | test | F-SLEEVE | B3.1-G2-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 1.0831 | 1438 |
| 385 | 38fd2044969adcf5 | test | F-SLEEVE | B3.1-G1-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 1.792 | 1438 |
| 386 | a25165da9e548240 | test | F-SLEEVE | B3.1-G2-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 1.0831 | 1438 |
| 387 | 0be648dbf600ee0f | test | F-SLEEVE | B3.1-rangebid-report venue_decision_integrated-H5 (merged): batch B3 (crash gating of sleeves, sleeve risk ... | ran | -3.149 | 1438 |
| 388 | 34042f6221d5b689 | test | F-RISK | B3.2-M0 crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 2.0068 | 1438 |
| 389 | 0c70c5d145bfcf3c | test | F-RISK | B3.2-Mstar crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | archived |  |  |
| 390 | f7cc73419b7ac0a8 | test | F-SLEEVE | B3.3-crashbuy-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | -0.5133 | 1438 |
| 391 | 7ab18d26a22c304a | test | F-SLEEVE | B3.3-crashbuy-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 0.2341 | 1438 |
| 392 | c596e40f158d92c4 | test | F-SLEEVE | B3.3-ladder-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | -0.8396 | 1438 |
| 393 | 82a062cac27dd3a0 | test | F-SLEEVE | B3.3-ladder-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | -1.7569 | 1438 |
| 394 | 7b0161c5d80e4685 | test | F-SLEEVE | B3.4-delayed_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | -1.0041 | 1438 |
| 395 | f5a87ea7836ff7c5 | test | F-SLEEVE | B3.4-cooldown sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed |  | 1438 |
| 396 | a4be4fa34f626e9f | test | F-SLEEVE | B3.4-dd_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk controls, core cut) | failed | 2.0521 | 1438 |
| 397 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B3 | ran |  |  |
| 398 | 2f4076617ebfcbaa | variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | archived |  |  |
| 399 | 5c9cba2482074051 | variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | archived |  |  |
| 400 | 0e9236f2dc525502 | variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | archived |  |  |
| 401 | d57edffa25b1c087 | variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | archived |  |  |
| 402 | 52e59adc2da34481 | variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | failed | -0.5133 | 1438 |
| 403 | 636c44692de26c02 | variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | failed | 0.2341 | 1438 |
| 404 | 16eab3ee7c3b20b5 | variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | failed | -1.3073 | 1438 |
| 405 | dbba124ecb7e8d29 | variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix ... | failed | -1.668 | 1438 |
| 406 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B3 fix round 1 | ran |  |  |
| 407 | 0a27a603718b8459 | research | infrastructure | batch B6: engine equivalence check, V7ns and S1-venue reference runs per window (not a hypothesis test) | registered |  |  |
| 408 | 03ec2bcbd7bcf8c5 | test | descriptive | B6.1-HL venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4504 | 1437 |
| 409 | 769a08f86e7b4f6f | test | descriptive | B6.1-OKX venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4143 | 1437 |
| 410 | 0897f09aad079004 | test | descriptive | B6.1-OKX-Earn venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4811 | 1437 |
| 411 | 1e2077bc9c5f8bf9 | test | descriptive | B6.1-Aplus venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.2153 | 1437 |
| 412 | 4d1fb6885665c755 | test | F-SHORT | B6.2-S volatility_regimes-H4: batch B6 (the short leg at real venues) | failed | 1.0047 | 1437 |
| 413 | 8a040e1870585568 | test | F-SHORT | B6.2-Q volatility_regimes-H4: batch B6 (the short leg at real venues) | failed |  | 1437 |
| 414 | f87d08d0c53749ea | test | deterministic | B6.3 short_leg_small_venue-H3: batch B6 (the short leg at real venues) | failed |  |  |
| 415 | 64c48dee80f8da6f | test | deterministic | B6.4 instruments_venues-H11V: batch B6 (the short leg at real venues) | ran |  |  |
| 416 | 44cbabfba2ec579a | test | deterministic | B6.5-split instruments_venues-H12V: batch B6 (the short leg at real venues) | ran |  |  |
| 417 | 96c48dfdfbac879d | test | deterministic | B6.5-delay instruments_venues-H12V: batch B6 (the short leg at real venues) | ran |  |  |
| 418 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B6 | ran |  |  |
| 419 | c5a2066bab4910f9 | research | infrastructure | batch B4: frozen inputs (B4.1 caps, B4.2 gate and walk choices, C9a/C10a/C10b inputs, B4.4 percentiles, ... | registered |  |  |
| 420 | 675c372969ab9b6c | test | F-RISK | B4.1-A sizing_risk_drawdown-H1: batch B4 (core risk overlays, sleeve limits, core claim) | failed | 8.7514 | 1438 |
| 421 | c06666a93b5ac023 | test | F-RISK | B4.1-B sizing_risk_drawdown-H1: batch B4 (core risk overlays, sleeve limits, core claim) | failed | 0.0 | 1438 |
| 422 | 8adce91628cf40a9 | test | F-RISK | B4.1-C sizing_risk_drawdown-H1: batch B4 (core risk overlays, sleeve limits, core claim) | failed | 0.0 | 1438 |
| 423 | a20a91ed1892b4d9 | test | F-SLEEVE | B4.2-b tricks_lore-H7: batch B4 (core risk overlays, sleeve limits, core claim) | ran | -0.785 | 1438 |
| 424 | d7d2f8889b51e45c | test | F-SLEEVE | B4.2-e tricks_lore-H7: batch B4 (core risk overlays, sleeve limits, core claim) | failed | -2.0626 | 1438 |
| 425 | b11bdfe7f3337f74 | test | F-SLEEVE | B4.2-off tricks_lore-H7 (harvest on/off arm): batch B4 (core risk overlays, sleeve limits, core claim) | failed | -3.5337 | 1438 |
| 426 | 2688b72d0bd362fd | test | descriptive | B4.2-crashbuy-shadow tricks_lore-H7 (descriptive crash-buy replay): batch B4 (core risk overlays, sleeve ... | ran |  | 0 |
| 427 | 4ef086cd75ff3afb | test | F-RISK | B4.3 trend_momentum-H1: batch B4 (core risk overlays, sleeve limits, core claim) | failed | 3.0218 | 1438 |
| 428 | cb5f00cec378de67 | variant | F-RISK | B4.3-comp-R3 trend_momentum-H1 (descriptive component run): batch B4 (core risk overlays, sleeve limits, core ... | ran | 3.4568 | 1438 |
| 429 | 30c726a0b907d411 | variant | F-RISK | B4.3-comp-R5 trend_momentum-H1 (descriptive component run): batch B4 (core risk overlays, sleeve limits, core ... | ran | 4.6553 | 1438 |
| 430 | 52e47bce40207997 | variant | F-RISK | B4.3-comp-ZCombo trend_momentum-H1V (descriptive component run): batch B4 (core risk overlays, sleeve limits, ... | ran | 4.4655 | 1438 |
| 431 | c9a6fee0f0aad096 | variant | F-RISK | B4.3-comp-EWMAC trend_momentum-H1 (descriptive component run): batch B4 (core risk overlays, sleeve limits, ... | ran | 0.0611 | 1438 |
| 432 | 168eea7abf7e083a | test | F-FALLBACK | B4.4-PL books_crypto-H11V: batch B4 (core risk overlays, sleeve limits, core claim) | failed | 1.4271 | 1438 |
| 433 | 34cd75d311c2dcd5 | test | F-FALLBACK | B4.4-VWAP books_crypto-H11V (H1 variant b): batch B4 (core risk overlays, sleeve limits, core claim) | failed | 1.389 | 1438 |
| 434 | ea2f187c9b0c8adc | test | F-FALLBACK | B4.4-PL+1y books_crypto-H11V (robustness): batch B4 (core risk overlays, sleeve limits, core claim) | ran | 1.4271 | 1438 |
| 435 | a4326ef7c320f4d8 | test | F-CORECLAIM | B4.5-1-V7ns methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran | 2.7548 | 4360 |
| 436 | e2c7e1c2c44d14f8 | test | F-CORECLAIM | B4.5-1-C9b methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran | 2.6533 | 4360 |
| 437 | 6b454b3a8d0adad7 | test | F-CORECLAIM | B4.5-4-V7ns methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran | 0.3475 | 1000 |
| 438 | bf6b4abce09ad208 | test | F-CORECLAIM | B4.5-4-C9b methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran | 0.2755 | 1000 |
| 439 | 279411a0e370e698 | test | F-CORECLAIM | B4.5-5-V7ns methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 440 | dd8e35327feca5d1 | test | F-CORECLAIM | B4.5-5-C9b methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 441 | e92cd3f8cd018b37 | test | F-CORECLAIM | B4.5-6-V7ns methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 442 | 578bf2abfab0ffb3 | test | F-CORECLAIM | B4.5-6-C9b methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 443 | af62d34d188bf369 | test | F-CORECLAIM | B4.5-2 methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 444 | c0587d275f22e849 | test | F-CORECLAIM | B4.5-3 methodology-H6: batch B4 (core risk overlays, sleeve limits, core claim) | ran |  | 0 |
| 445 | 5a23b0311f234e8d | test | F-VOL | B8.1-txtfr onchain_valuation-H13V: batch B8 (HAR add-ons from data on disk) | failed | -1.4773 | 2898 |
| 446 | 1d78b93cc741d3e9 | test | F-VOL | B8.1-exflow onchain_valuation-H13V: batch B8 (HAR add-ons from data on disk) | failed | 1.259 | 2898 |
| 447 | e65820f462cb65af | test | F-VOL | B8.1-adract onchain_valuation-H13V: batch B8 (HAR add-ons from data on disk) | failed | -0.6073 | 2898 |
| 448 | bb2db7e17c1f927c | test | F-VOL | B8.1-hash onchain_valuation-H13V: batch B8 (HAR add-ons from data on disk) | failed | -0.2001 | 2898 |
| 449 | fe8d28e95a71b0e0 | test | F-VOL | B8.1-fee onchain_valuation-H13V: batch B8 (HAR add-ons from data on disk) | failed | -1.3097 | 2898 |
| 450 | e7acb6cbc88a3014 | test | F-VOL | B8.2-cpi seasonality_calendar-H4: batch B8 (HAR add-ons from data on disk) | failed | -2.4035 | 2898 |
| 451 | 8a88a873f12013cb | test | F-VOL | B8.2-fomc seasonality_calendar-H4: batch B8 (HAR add-ons from data on disk) | failed | -0.4106 | 2898 |
| 452 | 1d28dac39e45bdab | test | F-VOL | B8.2-fomc_next seasonality_calendar-H4: batch B8 (HAR add-ons from data on disk) | failed | -1.7288 | 2898 |
| 453 | be44e69822c77f89 | test | F-SLEEVE | B8.2-guard seasonality_calendar-H4: batch B8 (HAR add-ons from data on disk) | archived |  |  |
| 454 | a9c2ce1215715328 | test | F-VOL | B8.3-holiday seasonality_calendar-H16V: batch B8 (HAR add-ons from data on disk) | failed | 2.9605 | 1498 |
| 455 | 89c8646fa05ddcf9 | test | F-VOL | B8.3-dst seasonality_calendar-H16V: batch B8 (HAR add-ons from data on disk) | failed | -0.1866 | 35976 |
| 456 | 5e6a001a5c1ab285 | test | F-VOL | B8.4-premium books_crypto-H13V: batch B8 (HAR add-ons from data on disk) | failed | 0.5196 | 2898 |
| 457 | 750b65d6474773f4 | test | F-VOL | B8.4-discount books_crypto-H13V: batch B8 (HAR add-ons from data on disk) | failed | -0.4014 | 2898 |
| 458 | f50fe67522b6e932 | test | F-VOL | B8.4-intraday-1h books_crypto-H13V: batch B8 (HAR add-ons from data on disk) | failed | -0.8 | 69576 |
| 459 | ed5ee3c83deb5ce9 | test | F-VOL | B8.4-intraday-6h books_crypto-H13V: batch B8 (HAR add-ons from data on disk) | failed | -0.0993 | 69571 |
| 460 | f5337f53a43d920d | test | F-CRASH | B8.4-tail books_crypto-H13V: batch B8 (HAR add-ons from data on disk) | failed | 1.1607 | 87 |
| 461 | f7f454dbdaaf02be | research | infrastructure | batch B8: shared inputs, the har5_cal_bc reference and the intraday reference (not a hypothesis test) | ran |  |  |
| 462 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B8 | ran |  |  |
| 463 | eafad1aa66804985 | test | F-VOL | B9.1-s1-logloss microstructure_orderflow-H11V: batch B9 (HAR add-ons from new public downloads) | failed | -0.2731 | 2898 |
| 464 | e24829d5e6c6922d | test | F-VOL | B9.1-s1-qlike microstructure_orderflow-H11V: batch B9 (HAR add-ons from new public downloads) | failed | -0.0365 | 2898 |
| 465 | 73e07d5a40c87556 | test | F-VOL | B9.1-s2 microstructure_orderflow-H11V: batch B9 (HAR add-ons from new public downloads) | archived |  |  |
| 466 | 8ac50aa54f28c050 | test | F-VOL | B9.2-linear sentiment_attention_news-H1: batch B9 (HAR add-ons from new public downloads) | failed | -2.1122 | 2898 |
| 467 | 5b34c5d98fc2d44e | test | F-VOL | B9.2-gbm sentiment_attention_news-H12V (merged): batch B9 (HAR add-ons from new public downloads) | failed | -2.0449 | 2898 |
| 468 | baff3ff8374e45d3 | test | F-VOL | B9.3-1 forward_data_plan-H2: batch B9 (HAR add-ons from new public downloads) | failed | 0.4827 | 1720 |
| 469 | a8c4e265936bc23b | test | F-VOL | B9.3-2 forward_data_plan-H2: batch B9 (HAR add-ons from new public downloads) | failed | -1.8186 | 555 |
| 470 | 1a59af54db7201c4 | test | F-VOL | B9.3-3 forward_data_plan-H2: batch B9 (HAR add-ons from new public downloads) | failed | -1.7251 | 202 |
| 471 | ea1947763151a46b | research | infrastructure | batch B9: shared inputs, the har5_cal_bc and mag_1d references and the downloads (not a hypothesis test) | ran |  |  |
| 472 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B9 | ran |  |  |
| 473 | 8fdb7422fc15abfc | research | infrastructure | batch B10: data build (Binance klines, splits and joins, universes, CEX.IO pairs) and the V7ns benchmark ... | registered |  |  |
| 474 | 5f2c363301d3d6b8 | test | deterministic | B10.1 multi_asset-H8: batch B10 (multi-asset trend at matched risk) | passed |  | 2715 |
| 475 | 2ab32370615b46d0 | test | F-MULTI | B10.3 multi_asset-H2V: batch B10 (multi-asset trend at matched risk) | failed | 0.4966 | 1438 |
| 476 | 3945aaf66bc16848 | test | F-MULTI | B10.2-D multi_asset-H1V: batch B10 (multi-asset trend at matched risk) | failed | -1.6365 | 1438 |
| 477 | 3d48ac6540e80ea4 | test | F-MULTI | B10.2-V multi_asset-H1V: batch B10 (multi-asset trend at matched risk) | failed | -0.1762 | 1438 |
| 478 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B4 | ran |  |  |
| 479 | 6866252c5640be40 | variant | F-SLEEVE | B4.2-b tricks_lore-H7: batch B4 fix round 1 rerun (sleeve metrics on the sleeve's own money) | ran | -0.785 | 1438 |
| 480 | e8746da0b1bac4e5 | variant | F-SLEEVE | B4.2-e tricks_lore-H7: batch B4 fix round 1 rerun (sleeve metrics on the sleeve's own money) | failed | -2.0626 | 1438 |
| 481 | 1a23ae0ea211e88b | variant | F-SLEEVE | B4.2-off tricks_lore-H7 (harvest on/off arm): batch B4 fix round 1 rerun (sleeve metrics on the sleeve's own ... | failed | -3.5337 | 1438 |
| 482 | 5540e023dc838872 | variant | descriptive | B4.2-crashbuy-shadow tricks_lore-H7 (descriptive crash-buy replay): batch B4 fix round 1 rerun (sleeve ... | ran |  | 0 |
| 483 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B4 fix round 1 | ran |  |  |
| 484 | 051b4a7a91d1b1f6 | variant | deterministic | B6.5-split-fix1 instruments_venues-H12V: batch B6 (the short leg at real venues), fix round 1 (matched core, ... | ran |  |  |
| 485 | 3c55c271381fa684 | research | infrastructure | batch B6 fix round 1: reproduction of registered B6.5 runs and the F-SHORT StepM recomputation (not a ... | registered |  |  |
| 486 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 B6 fix1 | ran |  |  |
| 487 | 4012db7a0035f321 | research | infrastructure | batch B8 fix round 1: one-origin window-start readings of the registered B8 daily forecasts (not a hypothesis ... | ran |  |  |
| 488 | 8b78a3c2765c51d8 | research | infrastructure | batch B10 fix round 1: reproduction of the registered B10.2 / B10.3 cells, timing input checks, in-window ... | ran |  |  |
| 489 | f4e0bc3ccea4cb12 | variant | F-MULTI | B10.2-D-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: ETH / basket ... | ran | -1.7581 | 1438 |
| 490 | 8e98a9bace8b55c5 | variant | F-MULTI | B10.2-V-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: ETH / basket ... | ran | -0.5457 | 1438 |
| 491 | 6a6dd1d840d5cc2b | variant | F-MULTI | B10.3-lag1-fix1 multi_asset-H2V: batch B10 (multi-asset trend at matched risk), fix round 1: ETH / basket ... | ran | 0.2952 | 1438 |
| 492 | c112ba31bfb5e96a | variant | F-MULTI | B10.2-D-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: PREREG 2.6 ... | ran | -1.6269 | 1438 |
| 493 | bbe66ae8dfaa26cc | variant | F-MULTI | B10.2-V-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: PREREG 2.6 ... | ran | -0.1751 | 1438 |
| 494 | 88bcd4fa4cea1543 | variant | F-MULTI | B10.3-fixlot-fix1 multi_asset-H2V: batch B10 (multi-asset trend at matched risk), fix round 1: PREREG 2.6 ... | ran | 0.5032 | 1438 |
| 495 | d97f8a77558f0127 | variant | F-MULTI | B10.2-D-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: the daily ... | ran | -1.6377 | 1438 |
| 496 | 9e9838567f412023 | variant | F-MULTI | B10.2-V-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-asset trend at matched risk), fix round 1: the daily ... | ran | -0.1774 | 1438 |
| 497 | 301f9399ce80a064 | research | infrastructure | batch B9 fix round 1: MSE of log RV for B9.2, one-origin H1 reading of B9.1, whole-F-VOL StepM cross-check ... | ran |  |  |
| 498 | b4016c45850ae8ce | variant | F-CORECLAIM | B4.5-1-V7ns methodology-H6: batch B4 fix round 2 sensitivity (Ledoit-Wolf block at the 2.8 floor and wider; ... | ran | 2.7631 | 4360 |
| 499 | c2bf706277286be2 | variant | F-CORECLAIM | B4.5-1-C9b methodology-H6: batch B4 fix round 2 sensitivity (Ledoit-Wolf block at the 2.8 floor and wider; ... | ran | 2.6051 | 4360 |
| 500 | 60ae23f8727bebfd | test | deterministic | D5b B7.5-4h (forecast_science-H4) weight-0 band source: forward-vault power and MDE (batch D5b, post-B step ... | ran |  | 10000 |
| 501 | 1d4de6424338caea | research | infrastructure | batch D1: development neutral checks (the D1 engine with its switches off vs lib_engine.run; timing); not a ... | registered |  |  |
| 502 | 50eb37edfd1308ff | test | deterministic | D1.1-b deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -4.7711 | 95 |
| 503 | 3dbf0bb5aeeb236b | test | deterministic | D1.1-c20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -3.5259 | 95 |
| 504 | 692b5fa5237851a0 | test | deterministic | D1.1-c40 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -3.7574 | 95 |
| 505 | 86122b0e2b2e9cc4 | test | deterministic | D1.1-c'5-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.9065 | 95 |
| 506 | dac28ef7820a355f | test | deterministic | D1.1-c'5-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.9474 | 95 |
| 507 | 61faf416ff89a90b | test | deterministic | D1.1-c'10-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.4374 | 95 |
| 508 | b5a3b442742a0dfb | test | deterministic | D1.1-c'10-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.9591 | 95 |
| 509 | 8bcb81c2a934ecda | test | deterministic | D1.1-c'15-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.2707 | 95 |
| 510 | 0dbc4bec3afd1e69 | test | deterministic | D1.1-c'15-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.7721 | 95 |
| 511 | 1e94ca8ba2ce905b | test | deterministic | D1.1-d deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -8.6233 | 95 |
| 512 | 9ac01bcf560dacdc | test | deterministic | D1.1-e deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -1.8427 | 95 |
| 513 | bb561c88ed508049 | test | deterministic | D1.2-lump deposits_custody_tax-H2: batch D1 (deposit policy) | failed |  | 96 |
| 514 | 30c376ac475800d2 | test | deterministic | D1.2-cond deposits_custody_tax-H2: batch D1 (deposit policy) | failed |  | 96 |
| 515 | a9bc2a953f9cb999 | test | deterministic | D1.3-absorb deposits_custody_tax-H3: batch D1 (deposit policy) | failed |  | 3 |
| 516 | c6d132871ff7e9c7 | test | deterministic | D1.4-glide out_of_box-H5: batch D1 (deposit policy) | passed |  | 285 |
| 517 | 8886accf20f77869 | variant | deterministic | D1.1-d-g0 deposits_custody_tax-H1: value averaging with target growth 0 (sensitivity beside cell d; decides ... | ran | -11.3336 | 95 |
| 518 | b605079d6a04b34e | research | infrastructure | batch D1: benchmark runs (policy (a), lump, DCA12, band rule, fixed dials, V7ns) and inputs (closes, ... | registered |  |  |
| 519 | 96bb02ca74d79e09 | variant | deterministic | D1.3-absorb-fix1 deposits_custody_tax-H3: batch D1 fix round 1, rerun of D1.3 at the registered sizes with ... | ran |  | 5 |
| 520 | fd8088c7e41e65e3 | variant | deterministic | D1.3-absorb-1000p deposits_custody_tax-H3: batch D1 fix round 1, 1,000 + 50 USD with the price-dependent ... | ran |  | 1 |
| 521 | 2b48ee8f02b98aec | research | infrastructure | batch D1 fix round 1: band-rule benchmark reruns of D1.3 (not a hypothesis test) | registered |  |  |
| 522 | b128ce005e35997d | research | infrastructure | batch D2: development neutral checks of the D2 engine wrapper (share switch, cut at the window end) vs ... | ran |  |  |
| 523 | 480421318c8d91d6 | test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, generic rule ... | archived |  |  |
| 524 | 0c28054d77e70321 | test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, generic rule ... | archived |  |  |
| 525 | b0312c41b052553a | test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  |
| 526 | 4468299daefb823d | test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  |
| 527 | 96008a7055e0857b | test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, generic rule ... | archived |  |  |
| 528 | e24906c3a5ee74e4 | test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  |
| 529 | e308db36fe1c28d6 | test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  |
| 530 | 34cc157a1344e735 | variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean block ... | archived |  |  |
| 531 | 12bc6d88d74a66dc | research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstrap inputs, ... | archived |  |  |
| 532 | cb2108a53d980f65 | test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, generic rule ... | passed |  | 3 |
| 533 | 0f453dd6bd415d6c | test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, generic rule ... | passed |  | 3 |
| 534 | 7e5056ab365cc0b0 | test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 168 |
| 535 | 43cc1439e95c8460 | test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 8 |
| 536 | 0e0b82d38841f303 | test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, generic rule ... | failed |  | 10000 |
| 537 | cbdf2085d3cdbb46 | test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 3 |
| 538 | 7455a7ee3314fd6a | test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 3 |
| 539 | e0188c45a6e4ef0f | variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean block ... | ran |  | 10000 |
| 540 | f487d8b6ab5fd3cc | research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstrap inputs, ... | ran |  |  |
| 541 | ae574db59e9adc67 | research | infrastructure | batch D2: post-run diagnostic of the exact-engine calibration gap of the tax kernel at 85 + 25 USD (year-end ... | ran |  |  |
| 542 | 628e4425d224af32 | variant | deterministic | D2-minorder gap_after_tax_goal_by_rule_type-H1/-H3/-H5, deposits_custody_tax-H5, out_of_box-H7: every D2 arm ... | ran |  | 195 |
| 543 | 69a7f1be0e1f21eb | test | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | failed |  | 32 |
| 544 | 3d8402c29b78957b | test | deterministic | D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm L2a (batch D3) | failed |  | 12600 |
| 545 | ec2673266c6a12f4 | test | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | passed |  | 24 |
| 546 | c169c93d684d3f2c | test | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | failed |  | 3000 |
| 547 | e1c95da7b07876ab | test | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | failed |  | 3000 |
| 548 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D3 | ran |  |  |
| 549 | 14d26eb8fb9adf2d | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and S1-venue reference ... | archived |  |  |
| 550 | 364734747f67130c | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 551 | 5e084542357671f4 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 552 | 42c2cedcfafadc3a | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 553 | dd86e8c20e842e10 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 554 | 4fc4522f98e12f41 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 555 | 22f4c49a271de4bd | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 556 | 37888cad1494dcd9 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | archived |  |  |
| 557 | 42d980177a2f41b2 | variant | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | failed |  | 3000 |
| 558 | 227152634a0f399b | variant | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | failed |  | 3000 |
| 559 | 5d22a4eb751e9c93 | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and S1-venue reference ... | ran |  |  |
| 560 | 3b475531203f9bc3 | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | ran |  | 72 |
| 561 | 1df05719277b0170 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | ran |  | 180 |
| 562 | faa4c73cb261f12d | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | ran |  | 40 |
| 563 | 8d60cff863cab5ba | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | failed |  | 6 |
| 564 | 2132564e3d077d68 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | failed |  | 36 |
| 565 | 47e2b46144bbe175 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | failed |  | 18 |
| 566 | 793318d7187d335f | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | failed |  | 14 |
| 567 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D4 | ran |  |  |
| 568 | 7964ed7fd06858bb | test | deterministic | D7.1 continuous_learning-H12V: multi-stream alarm control: e-detectors with e-BH vs per-stream CUSUMs (batch ... | failed |  | 5000 |
| 569 | 5b25ee244707ad79 | variant | deterministic | D7.1-ref continuous_learning-H12V: reference arms: e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated ... | ran |  | 5000 |
| 570 | 3f1f1da7a0942e22 | test | deterministic | D7.2 goal_feasibility-H3: walk-forward calibration of the simulator (batch D7) | passed |  | 8 |
| 571 | 6032d059da28344f | variant | deterministic | D7.2-ref goal_feasibility-H3: reference: the goal_feasibility simulator's own block 60 days, 10,000 paths ... | ran |  | 8 |
| 572 | 50e63399b7086676 | test | deterministic | D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card (output only) (batch D7) | ran |  | 4359 |
| 573 | 5fecefc6843ac488 | test | deterministic | D7.4 gap_verify_added_direction_notes-H2: small-account friction (output only) (batch D7) | ran |  | 32 |
| 574 | 5d0826c92bc2a457 | variant | deterministic | D7.4-ref gap_verify_added_direction_notes-H2: reference: fixed 10 USD minimum at both sizes (reported, no ... | ran |  | 32 |
| 575 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D7 | ran |  |  |
| 576 | 9853004967ae11d3 | variant | deterministic | D7.1-diag continuous_learning-H12V: post-run descriptive diagnostic of the stream statistics (batch D7) | ran |  |  |
| 577 | d1c62910ac73e9e0 | test | deterministic | D8.1 rule_enforcement_reliability-H1: plan-bounded order check (batch D8) | passed |  | 11970 |
| 578 | dfc6b1bf7c2bd1d0 | test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | failed |  | 500 |
| 579 | da3aebf10d0c966f | test | deterministic | D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor (batch D8) | passed |  | 2778 |
| 580 | 4259bb5d48421aa1 | test | deterministic | D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V) ... | passed |  | 40000 |
| 581 | aac4a821b1977f14 | test | deterministic | D8.5 patents_formal-H7: order-rate and turnover throttle (batch D8) | failed |  | 418 |
| 582 | 981104a2dcf7ff06 | test | deterministic | D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes (batch D8) | passed |  | 30 |
| 583 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D8 | ran |  |  |
| 584 | b20d421ccf5efce7 | test | deterministic | D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure (batch D8) | passed |  | 500 |
| 585 | 9cdcfa3c465daeea | test | deterministic | D9.1 rule_enforcement_reliability-H2: asymmetric fail policy (batch D9) | failed |  | 24 |
| 586 | 7367b82aef986fe4 | variant | deterministic | D9.1-ref rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2 (reported, no decision) ... | ran |  |  |
| 587 | 928b5b8da92c4d55 | test | deterministic | D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation (batch D9) | passed |  | 9 |
| 588 | 89bab77398863e24 | variant | deterministic | D9.2-ref rule_enforcement_reliability-H6: no budget, no REDUCING; V0.11 guards_failclosed (reported, no ... | ran |  |  |
| 589 | 905ec10c01a702b0 | test | deterministic | D9.3 rule_enforcement_reliability-H7: level-triggered reconcile (batch D9) | passed |  | 1548 |
| 590 | 1e976b4e1154a41e | variant | deterministic | D9.3-ref rule_enforcement_reliability-H7: event-driven executor benchmark on the same sequences (reported, no ... | ran |  |  |
| 591 | 5541344159a987a5 | test | deterministic | D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9) | failed |  | 6000 |
| 592 | 585ca1ee07ed5907 | test | deterministic | D9.5 oss_bots_architecture-H10V: safety computations fail closed (batch D9) | passed |  | 1500 |
| 593 | c15ea069abe61584 | test | deterministic | D9.6 patents_formal-H11V: send-versus-confirm flow brake (batch D9) | passed |  | 200 |
| 594 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D9 | ran |  |  |
| 595 | c43988c8b8a8e779 | variant | deterministic | D9.1-fix1 rule_enforcement_reliability-H2: asymmetric fail policy, rerun after the D-D9-11 bug fix (batch D9 ... | passed |  | 24 |
| 596 | 21fb75274b88d1c1 | variant | deterministic | D9.1-ref-fix1 rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2, rerun with the entry ... | ran |  |  |
| 597 | 8f74527e81707133 | test | deterministic | D11.1 execution_small-H4: exchange-side expiry (GTD 20 min vs 2 h) as a dead-man's switch | failed |  | 1000 |
| 598 | 614ca0bad2f6d2be | test | deterministic | D11.2 patents_formal-H8: V7ns signals on a blended Bitstamp + Binance feed | failed |  | 3036 |
| 599 | f0f1e14f0ee6858b | test | deterministic | D11.3-k1 tricks_lore-H10: risk-at-stop gate for sleeve orders at 1% of equity | failed |  | 12 |
| 600 | 32c8469db2177c27 | test | deterministic | D11.3-k2 tricks_lore-H10: risk-at-stop gate for sleeve orders at 2% of equity (Elder) | failed |  | 12 |
| 601 | e422f0aa9e56b682 | test | deterministic | D11.4-a tricks_lore-H11V: (a) nearest lot of the target | failed |  | 4360 |
| 602 | 3ed1f7c2dabb703d | test | deterministic | D11.4-c tricks_lore-H11V: (c) 0.5-lot buffer | failed |  | 4360 |
| 603 | 32b63442a88a17c0 | test | deterministic | D11.4-d tricks_lore-H11V: (d) partial adjustment 1/3 a day | failed |  | 4360 |
| 604 | da924a05ea69fb32 | test | deterministic | D11.4-e2 tricks_lore-H11V: (e) no-trade band 2% of equity | failed |  | 4360 |
| 605 | e8939eeb729f8ca2 | test | deterministic | D11.4-e5 tricks_lore-H11V: (e) no-trade band 5% of equity | failed |  | 4360 |
| 606 | 79adc63db29e04df | test | deterministic | D11.5-R books_systematic-H6V: cost speed limit: range bid (inside V7ns) | failed |  | 3629 |
| 607 | e99f87e71ce0e499 | test | deterministic | D11.5-H books_systematic-H6V: cost speed limit: harvest ladder (live N) | passed |  | 3629 |
| 608 | 69721eed2ea8f1ad | test | deterministic | D11.5-CB books_systematic-H6V: cost speed limit: crash-buy (-4%/60 min, +1% or 240 min) | passed |  | 3629 |
| 609 | f802fd651cf23d7d | test | deterministic | D11.5-LD books_systematic-H6V: cost speed limit: no-stop ladder (EMA-1440, g 2%, K 5) | failed |  | 3629 |
| 610 | 77aa9279a226ff89 | test | deterministic | D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional on B4.3) | archived |  |  |
| 611 | 872091a1b80537c0 | research | infrastructure | batch D11: reference runs (unrounded core, today's rule, ungated sleeves, Bitstamp-feed V7ns, sleeve cores) ... | ran |  |  |
| 612 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D11 | ran |  |  |
| 613 | bde4cc89141738b9 | test | deterministic | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D10) | ran |  |  |
| 614 | 530edc4c43b9387b | test | deterministic | D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4) (batch D10) | failed |  |  |
| 615 | da410d8a7c660738 | test | deterministic | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | ran |  |  |
| 616 | 8fc5d13b4ccd9b70 | test | deterministic | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V) ... | ran |  |  |
| 617 | 5ff496d076c8d7d3 | test | deterministic | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | ran |  |  |
| 618 | 1aa271ebcdcd341d | test | deterministic | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | ran |  |  |
| 619 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D10 | ran |  |  |
| 620 | 2d6189f046664199 | research | infrastructure | batch D11 post-run descriptive checks (85 vs 1,000 USD identity, range-bid trip P&L by year, ladder lot vs ... | ran |  |  |
| 621 | 11a300f818d8cb08 | variant | deterministic | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D10) | passed |  | 1866 |
| 622 | c60aefd2cacfb203 | variant | deterministic | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | ran |  |  |
| 623 | 37fbef60e3b915e6 | variant | deterministic | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V) ... | passed |  | 125223 |
| 624 | 9d778e450c9e9940 | variant | deterministic | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | passed |  | 60 |
| 625 | df30d129857ed215 | variant | deterministic | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | passed |  |  |
| 626 | 8df008ddebf9680b | test | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed |  | 3995 |
| 627 | 1b4017f42eb21f4a | test | deterministic | D12.2 trend_momentum-H7: episode attribution of trend crash costs (batch D12) | ran |  | 8 |
| 628 | a665d855b34ade5f | test | deterministic | D12.3 trend_momentum-H9V: drift attribution of trend Sharpe (batch D12) | ran |  | 121 |
| 629 | 10936e11e056705d | test | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | passed |  | 69322 |
| 630 | 68f35c2be31badff | test | deterministic | D12.5 books_systematic-H12V: skew of every module at matched horizons (batch D12) | failed |  | 29058 |
| 631 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 | ran |  |  |
| 632 | 616aa7d28f5e178b | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed |  | 3995 |
| 633 | b988f5d99f62ad52 | research | infrastructure | batch D12 post-run descriptive check: one-way turnover and break-even cost of the D12.4 timing sources; ... | ran |  | 20 |
| 634 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 fix round 1 | ran |  |  |
| 635 | ac764df76b9ceac8 | test | deterministic | D14.1 onchain_valuation-H9: redundancy pruning of on-chain metrics (batch D14) | passed |  | 3265 |
| 636 | 069b8277bf70e311 | test | deterministic | D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information (batch D14) | failed |  | 4360 |
| 637 | f7df9ca182d4f1a4 | test | deterministic | D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule) (batch D14) | ran |  | 5259 |
| 638 | 96f63514b95c8c05 | test | deterministic | D14.4 (a) books_systematic-H9V: timing luck of V7ns across 24 decision hours (batch D14) | ran |  | 4360 |
| 639 | da232322764f4490 | test | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | archived |  | 4360 |
| 640 | f712f6ff8eee920b | variant | deterministic | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | failed |  |  |
| 641 | 288e2c3b38ea5fd1 | variant | deterministic | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V) ... | passed |  | 125223 |
| 642 | e353568ec98b35f4 | variant | deterministic | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V) ... | passed |  | 125223 |
| 643 | 3bdf207a74cbb418 | variant | deterministic | D5b B7.5-4h (forecast_science-H4) weight-0 band source: forward-vault power and MDE (batch D5b, post-B step ... | ran |  | 10000 |
| 644 | cde2836e22fcdb86 | variant | deterministic | D1.2-lump-fix2 deposits_custody_tax-H2: batch D1 fix round 2, rerun of D1.2 (lump and DCA12, both minima) for ... | ran |  | 96 |
| 645 | ed7e2bd9dad9f016 | variant | deterministic | D11.4-a-sr-fix1 tricks_lore-H11V: (a) nearest lot of the target: register sr (TOST t) recomputed in fix round ... | ran | -1.3648 | 4360 |
| 646 | eb66644f5b98d8e1 | variant | deterministic | D11.4-c-sr-fix1 tricks_lore-H11V: (c) 0.5-lot buffer: register sr (TOST t) recomputed in fix round 1; decides ... | ran | 0.4418 | 4360 |
| 647 | edc8cc7f90fb2c1c | variant | deterministic | D11.4-d-sr-fix1 tricks_lore-H11V: (d) partial adjustment 1/3 a day: register sr (TOST t) recomputed in fix ... | ran | -2.2601 | 4360 |
| 648 | 799d98cbe7dbf807 | variant | deterministic | D11.4-e2-sr-fix1 tricks_lore-H11V: (e) no-trade band 2% of equity: register sr (TOST t) recomputed in fix ... | ran | -1.6982 | 4360 |
| 649 | a003c9fdf794dd0a | variant | deterministic | D11.4-e5-sr-fix1 tricks_lore-H11V: (e) no-trade band 5% of equity: register sr (TOST t) recomputed in fix ... | ran | -1.4228 | 4360 |
| 650 | 7ac167174484dcf6 | variant | infrastructure | batch D11 post-run descriptive checks: first run under a throw-away register during verification (uncounted ... | ran |  |  |
| 651 | 68bec290d9251161 | research | infrastructure | batch D11 fix round 1: register corrections and relabels after verification (findings 1-6); decides nothing | ran |  |  |
| 652 | 83933c3235aea83c | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed |  | 3995 |
| 653 | 12f7d865e4a997b8 | variant | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | passed |  | 69322 |
| 654 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 fix round 2 | ran |  |  |
| 655 | 97e5a5b91398f77e | variant | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | failed |  | 32 |
| 656 | 3ad64ffcc1a79b48 | variant | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | ran |  | 192 |
| 657 | c658ab3a8fc07763 | research | infrastructure | batch D3 fix round 2: descriptive check of the S3 composite gap of 2026-10-29/30 behind the two D3.2 misses; ... | ran |  |  |
| 658 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D3 fix round 1 | ran |  |  |
| 659 | vault_open\|resea | vault_open | vault_2025 | vault opened: research_V0.11 D3 fix round 2 | ran |  |  |
| 660 | 24e5505589df1ac2 | variant | deterministic | D9.4-fix2-orig oss_bots_architecture-H9V: the registered GuardStore on the multi-kill harness (batch D9 fix ... | failed |  | 24000 |
| 661 | 7d868b3e09572023 | variant | deterministic | D9.4-fix2 oss_bots_architecture-H9V: the corrected GuardStore (torn-tail repair) on the registered and the ... | passed |  | 30000 |
| 662 | b314c73ad6891855 | variant | deterministic | D9.1-sens-c900 rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 900 s (descriptive) ... | ran |  |  |
| 663 | 7c7c3e8d5f134c07 | variant | deterministic | D9.1-sens-c3h rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 3 h (descriptive) ... | ran |  |  |
| 664 | fead46bd7e892011 | variant | deterministic | D9.3-fix2-venue rule_enforcement_reliability-H7: state machine rerun with the venue-only error (descriptive) ... | ran |  |  |
| 665 | 2dd0df162229a093 | variant | deterministic | D9.5-keyprobe-ref oss_bots_architecture-H10V: decision-key faults on the reference SafetyGate (descriptive) ... | ran |  |  |
| 666 | 23cf7a3759f5af7a | variant | deterministic | D9.5-fix2-hardened oss_bots_architecture-H10V: hardened SafetyGate on the registered grid, clean replay and ... | ran |  |  |
| 667 | d63e81a04d1d069d | variant | deterministic | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V) ... | passed |  | 125223 |
| 668 | 6c1389d3e09e22cd | research | infrastructure | batch D10 fix round 1: D10.2 start-of-run and padded burn-window diagnostics, register observation counts ... | ran |  | 1046 |
| 669 | 6c0288c7200b567a | research | infrastructure | batch D4 fix round 1: inputs, mark-engine identity checks, V7ns benchmark reruns (not a hypothesis test) | ran |  |  |
| 670 | d79811460e1313d6 | variant | deterministic | D4.3-a-fix1 short_leg_small_venue-H5: arm (a) OKX lending rerun: the 2023-03-11 -12% mark read as a realized ... | failed |  | 9 |
| 671 | cd2e59fa3d6f3e9e | variant | deterministic | D4.3-a-sens-fix1 short_leg_small_venue-H5: arm (a) sensitivity: core at a 0.10% spot fee and a one-time ... | ran |  | 42 |
| 672 | 15ab7e4880e84487 | variant | deterministic | D4.3-b-fix1 short_leg_small_venue-H5: arm (b) Hyperliquid carry rerun, code unchanged (D-D4-R3, 2.14: every ... | failed |  | 36 |
| 673 | e121904ac205bd5f | variant | deterministic | D4.1-track-fix1 instruments_venues-H13V: tracking-gap table re-cut by window, IS and S3 separately (D-D4-R4), ... | ran |  | 0 |
| 674 | 2f28b46233763e3f | variant | deterministic | D8.1-fix1 rule_enforcement_reliability-H1: engine replay rerun with the completed D-D8-4 recipe and the ... | passed |  | 14753 |
| 675 | 3550b7297f7f6ac3 | variant | deterministic | D8.2-fix1 rule_enforcement_reliability-H14V: harness (a) rerun with the target-at-fill-time readings (batch ... | ran |  | 500 |
| 676 | 597da026ec739462 | variant | deterministic | D8.4-transit-fix1 rule_enforcement_reliability-H8V: orders in transit at a kill, post-hoc sensitivity (batch ... | ran |  | 41592 |
| 677 | e62ef724356e7a8b | variant | deterministic | D8.2-fix1-ties rule_enforcement_reliability-H14V: target-at-fill-time reading, processing order vs time stamp ... | ran |  | 500 |
| 678 | b410bd0305d0c845 | variant | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | failed |  | 4360 |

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

**6.6 Deviation index:** every batch's deviations are indexed in section 2 (id and first words) and written in full in the batch files; 437 entries (L 18, B1 17, B2 20, B3 12, B4 16, B5 15, B6 17, B7 20, B8 20, B9 19, B10 26, D1 19, D2 16, D3 14, D4 22, D5 21, D5b 11, D6 17, D7 17, D8 13, D9 17, D10 19, D11 14, D12 13, D13 13, D14 11).

## 7. Forward-vault records to create

For the V0.11 vault code on the owner's machine (`trials.Trials.make_vault`; this research edits nothing in `app/` and hashes no record). Each record's hash is fixed when it is made; its date and hash are written to `out/` and to the bot's vault record; each forward window starts on the UTC day after its own record is hashed (2.10). **Preconditions: the decisions of 6.1 item 1 are settled first.**

1. **Umbrella** `make_vault('vault_2026', '2026-12-13', spec, eval_every_days=28, first_eval='2027-01-10')`. Spec: PREREG 2.10 as written; the D5 choices as settled under 6.1 (tLD boundaries, fixed-b HAC b = 0.1, futility from look 13, calendar floor, return harm bound, kill at e >= 20 with the harm e-process chosen in review); alpha split alpha / m (Bonferroni) with Maurer-Bretz recycling and e-BH at 5% as the cross-check; **shadow families from this PREREG: none** (D5b planned 0); **weight-0 sources that could be raised above weight 0: B7.5-4h** (alpha per source 0.05 / m_sources, m_sources fixed in the umbrella spec); output discipline (pass / fail / futile and a coarse z or e bin only).
2. **`vault_2026_B7_5-4h`** (weight-0 band source, forecast_science-H4): start = the UTC day after the record is made and hashed; first_eval = the first 28-day grid date after the start (grid 2027-01-10, 2027-02-07, ...); box 730 days with the final look on the last grid date inside it; endpoint the interval score of the 4-hour 80% PID band against R53 (the bot's band), scored at all four 4-hour phases (00, 01, 02, 03 UTC origins), only after each band's horizon has closed; rule the 2.10 (b) form; benchmark R53; alpha share 0.05 / m_sources; power statement 0.036-0.146 (registered phase) / 0.027-0.124 (pooled) at half the in-sample effect; MDE80 IR 1.66-2.10 (in-sample scale); false harm stop not applicable (no money moves); label **forward-descriptive** (the vault alone cannot promote it; its record goes to the owner with that label).
3. **No shadow-family records** from this PREREG (no money arm passed).
4. **Scored on the vault dates without a promotable record** (2.10; outside D5b, D-D5b-6): the crash monitor at weight 0 (labelled uncalibrated by B1.3; its calibration tolerance checked on every third date: 2027-03-07, 2027-05-30, 2027-08-22, 2027-11-14, ...), its F1 and F2 flags at weight 0 (B2.1), the unscaled short-leg shadow (forward_only collection, short_leg_small_venue-H1), and v7z and v7q (the V0.06 shadow families). If the owner gives any of them a vault_2026 record that can promote, it needs its own D5b-type plan before its hash.
5. **Shadow logs beside live values (not vault records):** the passed reference guards D8.1, D8.2, D8.3, D8.4, D8.6, D9.2, D9.3, D9.5, D9.6, D10.4 (arm C) and D10.5, with D9.1 and D9.4-fix2 after sign-off; the R4 jump sentinel z > 11.50 (D13.2); the shadow decision feed (D11.2). Each is an acceptance test for the V0.11 implementation and an owner proposal for any live use (approval, then the 24-hour wait).
