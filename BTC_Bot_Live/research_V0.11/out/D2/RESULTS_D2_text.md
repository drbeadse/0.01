## Where the 85 + 25 USD calibration gap comes from (post-run diagnostic, D-D2-11; decides nothing)

The exact-engine calibration (D-D2-9) puts the scaling kernel within 0.1-0.7% of the engine that really pays its taxes at 85 USD. At 85 + 25 USD the kernel is
8.4-9.3% high. A counted post-run diagnostic (b_D2_diag.py; infrastructure key "batch D2: post-run diagnostic ..."; out/D2/D2_calibration_diagnostic.json)
compared the two paths year by year (F20, FIFO). Ratio = the kernel's after-tax account / the exact engine's account:

| year end | 85 + 25: ratio | 85: ratio |
|---|---|---|
| 2016 | 1.0000 | 1.0000 |
| 2017 | 0.9999 | 1.0022 |
| 2018 | 0.9965 | 0.9986 |
| 2019 | 0.9968 | 0.9986 |
| 2020 | 0.9964 | 0.9982 |
| 2021 | **1.0945** | 0.9959 |
| 2022 | 1.0891 | 0.9956 |
| 2023 | 1.0882 | 0.9957 |
| 2024 | 1.0881 | 0.9956 |
| 2025-12-08 | 1.0843 | 0.9922 |

The gap is one event, not a drift.
- The 2020 tax (925 USD, about 1% of the account) was withdrawn from cash on 2021-01-01. That is below the engine's 2% band, so the engine did not sell, and its cash stayed slightly negative (about -800 USD on 2021-01-10).
- Negative cash blocks the range-bid track, which places one order at a time with all idle cash. The two accounts therefore took different range-bid round trips on 11-14 January 2021. The exact account bought at 35,937 and sold at 33,529 USD (1.44 BTC, about -3.5k USD). The pre-tax account bought at 33,466 and sold at 37,958 USD (2.01 BTC, about +9.0k USD). Each trade was about half of its account.
- Before that episode the two paths agree within 0.4%. After it the ratio stays between 1.084 and 1.095.

So the kernel is exact up to the engine's path dependence. A small change in cash timing can shift one all-cash range-bid round trip, and that moves after-tax wealth by up to about 9% at 85 + 25 USD. The "exact" engine run carries the same sensitivity, because how a real tax payment is funded is not specified. The scaling kernel stays the method of record (PREREG section 14 names the ported taxlib/taxkern kernels).

Read every 85 + 25 USD and 1,000 USD after-tax level in this file with that uncertainty of several percent. Ratios between lot methods on the same ledger are much less affected:
- HIFO uplift, exact engine vs kernel: +6.87% vs +7.62% (F20) and +14.05% vs +14.42% (F40) at 85 + 25 USD;
- +6.61% vs +6.98% and +13.50% vs +13.15% at 85 USD.

No D2 decision changes under the exact numbers: D2.1's +2% bar is met either way, and D2.2's flag rests on the 85 USD cells, where the calibration is within 0.7%.

## Reading the results

- **Everything here is in-sample history (L1), 2014-01-01..2025-12-08.** V7ns earned 71% a year pre-tax over this span (85 USD; MaxDD -65.5%). Its timing edge is not haircut anywhere except in D2.4's central row. The D2.2 window P(beat) numbers are therefore the optimistic "history" reading. Pre-tax, V7ns beats hold in 100% of the 84 five-year windows. The note's central row, with a 50% timing haircut, is the planning basis (gap_after_tax_goal_by_rule_type.md Q2).
- **D2.1 (lot method).** On identical trades, HIFO raises after-tax terminal wealth by +7.0 to +7.6% under F20 and +13.1 to +14.4% under F40. That matches gap_verify Q6's expected +7 to +16%. Under holding-period rules the effect is much larger: X20 +21.5 to +22.8%, X40 +55.7 to +60.3%, RR +32.5 to +34.2%.
  - The reason: under FIFO, V7ns realizes **0.0%** of its gains on lots held 365 days or more. Every disposed FIFO unit is younger than a year, so an exemption or reduced rate never applies. HIFO (and TAXMIN) leave the old low-basis lots in place until they are a year old, so 9-15% of realized gains become long-held.
  - TAXMIN (the rule-specific per-unit order) equals HIFO under the flat rules and adds 2.3 to 7.6 points of uplift under X and RR.
  - The 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD) gives the same daily paths and identical numbers (D-D2-13).
  - Both methods meet the +2% bar at all three sizes under every rule type. This is a question for the owner's accountant: which lot methods are permitted, and how a choice must be recorded at the time of sale. It is not a default.
- **D2.2 (V7ns vs hold after tax).**
  - **t\*.** Against a hold that is liquidated at the end, V7ns stays ahead up to a flat rate of 65% (FIFO) to 70% (HIFO) at 85 USD, and 67 to 74% at 85 + 25 USD.
  - **Never-sold hold.** Against a hold that is never sold (no tax ever), t\* is **45.2% (FIFO)** and 48.3% (HIFO) at 85 USD, and 46.9% / 50.8% at 85 + 25 USD. With the holding-period discount it is 45.2% / 54.5%. The FIFO discount cell equals the flat one because FIFO realizes no long-held gains.
  - **The pre-registered flag (t\* < 50% under never-sold hold) is raised.** In-sample, above a flat rate of about 45% on realized gains, a buy-and-never-sell hold ends with more after-tax wealth than V7ns traded with FIFO lots.
  - **Per 5-year window** (descriptive) the never-sold t\* is lower: median 37% (44% with 25 USD a month), and below 50% in 76% (71%) of windows. The full span's 2014-2017 compounding flatters V7ns.
- **D2.2 windows by rule type** (hold liquidated under the same rule):
  - The flat rules and average-cost pooling keep V7ns ahead in most windows: F20 89%, F40 77%, AVG20 89%, AVG40 77% without deposits; 100% / 90% with deposits. The weak windows are the starts in 2014-01..2017-06; P(beat) under F40 is 55% there.
  - **No loss offset at 40% reverses the result:** V7ns beats hold in 2.4% of windows (13.1% with deposits), with a median after-tax CAGR gap of -14.7 points (-7.5 with deposits).
  - No loss offset at 20%: 61% (58%), and only 26% (21%) in the first half.
  - **Reclassification (B45 for the bot, hold at F20): about a coin flip.** P 51% (46% with deposits), median gap +0.1 (+4.8) points; first half 24% (19%).
  - Under the 2.6 fixed-lot variant at 85 USD, 30 of the 168 window runs (starts 2018-2020) change slightly; every P(beat) and the part 1 t* values are unchanged and the median gaps move by at most 0.2 points (D-D2-13).
  - These rows extend the note's one-path no-offset result to 84 windows. The merged H2's informational flag ("P < 50% under any rule with offset at 20% or less") is printed only, not applied (it is not a PREREG rule): no rule with offset at 20% has P < 50% over all windows, but NO20 is at 26% in the first-half windows.
- **D2.3 (BID-off, low-turnover core).**
  - Turning the BID track off (v7z) cuts disposals from 26.1 to 14.1 a year at 85 USD, and from 33.7 to 15.7 with deposits. v7z plus D1.3's drift absorption gives 9.4 and 10.1 a year.
  - The cost is 3.5 to 4.1 points of pre-tax CAGR in-sample, with a better MaxDD (-60.5% vs -65.5%). The after-tax gap under F20 is -3.7 to -4.3 points.
  - The classification-hedge difference (v7z under F20 minus V7ns under B45) is **+9.1 points a year** at 85 USD (+9.0 with deposits). This is the full-span in-sample history figure from the exact ledgers, with no timing haircut. It is **not** the note's metric: the note set its informational ">= 2 points" on its central bootstrap row at 5 years (50% timing haircut), and that central-row figure was not computed here. The two are therefore not compared (D-D2-14). D2.3 is output only, so nothing depends on it.
  - That number is worth something only if (a) a business-income classification is a real risk for the owner, and (b) dropping the BID track would change it. Both are questions for the accountant. The research supplies the counts and the trade-off.
  - Drift absorption alone (V7ns + absorb) cuts core sells from 12.0 to 8.8 a year, with no measurable after-tax effect (+0.06 points), as D1.3 found.
- **D2.4 (30% never-sold hold sleeve, X40).**
  - It fails in every cell, as the note expected. The verdict rests on the central row, which fails under the registered 60-day block and under the Politis-White block alike (D-D2-15). At 3 and 5 years its median after-tax CAGR is 1.1 to 2.5 points *below* V-TAXMIN (the bar was +0.5), and its median MaxDD is 3.9 to 4.7 points deeper (the bar allowed -3).
  - Lot selection (TAXMIN) dominates the hold sleeve under X40, in line with the note's R4.
  - The reconstruction kernel meets the note's calibration bar (after-tax wealth within -1.5% to -3.1% of the exact kernel; long-held share within 0.3 points).
  - The counted variant with the Politis-White block (10 days, the floor) meets the rule only in the history row without deposits (+1.7 / +1.5 points, MaxDD -2.6 / -2.9 points). It fails the central row and every row with deposits. It decides nothing; the history-row result is sensitive to the block length. An "any cell" reading would be met there under that block only; the "all four cells" reading is this batch's own, fixed before the run, and every reading that includes the note's central cell gives "failed" (D-D2-15).
- **D2.5 (0%-fee loss harvesting).** Even as an upper bound (no wash-sale or matching rule), harvesting has **negative** net value at every size, rate and threshold: -0.7% to -0.0% of the PV of the tax (85 USD: -47 / -6 USD at 20%, L = 10 / 20%).
  - The reason: V7ns's lots are short-lived. Its own sells already realize losses within days, so harvesting only shifts small amounts across year ends. The reset bases (and FIFO reordering) give most of it back.
  - The spread cost (2.2 bp a side before 2024-09-30) is larger than the deferral.
  - The measured CEX.IO day-end half-spread from 2024-09-30 has a median of 0.01 bp, the same as B5's measurement (minutes: median 0.01 bp, mean 0.92 bp).

## Consequences (2.12)

- **D2.1:** HIFO and the specific-lot order (TAXMIN) are **listed as a question for the owner's accountant** under every generic rule type tested (F20, F40, X20, X40, RR). The question: are these methods permitted, and how must the lot chosen be recorded at each sale (gap_after_tax_goal_by_rule_type-R2, -R6)? No default lot method is set without that answer. The bot's tax ledger should be able to record the lot chosen at each sale either way.
- **D2.2:** output only. **Owner flag raised:** in-sample, a never-sold hold beats V7ns (FIFO) after tax at flat rates above about 45% (window median 37%). Under a no-loss-offset rule at 40%, V7ns loses to a liquidated hold in almost every 5-year window. Under a business-income reclassification it is a coin flip.
  - "Better than hold" therefore depends on the owner's rule type. The owner should identify the applicable row privately with an accountant (gap_after_tax_goal_by_rule_type-R1, -R3). The repository keeps only these generic rows.
- **D2.3:** output only. The counts and the trade-off go to the owner and the accountant as numbers: about 14 sells a year without the BID track (9-10 with drift absorption) against 26-34 with it, for about -3.5 to -4 points of pre-tax CAGR in-sample. No rule changes.
- **D2.4:** failed. No hold-sleeve option is recorded; lot selection is the better tool under an X40-type rule (gap_after_tax_goal_by_rule_type-R4 stands).
- **D2.5:** output only, upper bound, negative. No harvesting proposal; legality would be the accountant's question in any case.
- Nothing here changes a live value. Every item is at most a written note or question for the owner, kept generic in the repository (2.12, charter section 9). Evidence rung: L1 in-sample (2.4).

## Borderline results (stated; nothing re-chosen after the run)

- D2.2's flag rests on t\* = 45.2% (85 USD, FIFO, never sold), 4.8 points under the 50% bar. The HIFO cell (48.3%) is 1.7 points under it, and the 85 + 25 HIFO cell (50.8%) is just above it.
  - The 85 USD kernel is within 0.7% of the exact engine.
  - At 85 + 25 USD the kernel overstates V7ns's after-tax wealth by about 8.5% (D-D2-11). The exact-engine t\* there would be lower, not higher.
- D2.4's pw-block variant meets the rule in one cell (history, no deposits); the registered run meets it in none. The "all four cells" reading is this batch's own (D-D2-15). The verdict rests on the central row, which fails under both blocks, so no reading that includes the note's central cell would pass.

## Deviations and interpretations (2.14)

Interpretations D-D2-1..D-D2-9 were fixed in b_D2.py's docstring before the registered run (2.13); none was changed after it. D-D2-10 and D-D2-11 were added after the run, and D-D2-12..D-D2-16 in fix round 1 (see the Verification log). b_D2.py's docstring keeps the registered wording, because its hash is part of the trial keys. In short:

- **D-D2-1 Engine.** D1's switchable source transformation of lib_engine's hooked engine (b_D1.py imported read-only), with the BID share as a parameter (v7z) and D1.3's drift switch. Every arm and benchmark run is cut at its window end. The five neutral checks run lib_engine.run, which computes to the end of the store in memory, and compare only the days up to the window end; all five give a difference of 0 (wording corrected in fix round 1, D-D2-12). Fills are dated by the engine's own day of the bar.
- **D-D2-2 Tax kernel.** taxlib.after_tax was ported and extended with holding periods, the note's rule types, no-offset and average-cost pooling, and costs in basis and proceeds. **Deviation from taxlib:** taxlib scales every later fill and every later deposit by S after a tax payment, which understates wealth with deposits (4.5% too low on a synthetic check). The port tracks the after-tax account as m x the engine's, where deposits enter unscaled and are reconciled with a buy at the previous close. It is identical to taxlib without deposits and exact for a scale-invariant strategy with deposits. Real-engine accuracy: D-D2-9 / D-D2-11.
- **D-D2-3 D2.1.** TAXMIN follows PREREG's wording ("the specific lot that minimizes tax at each sale"): a rule-specific per-unit tax order, equal to HIFO under F rules. The note's rule-agnostic TAXMIN order is used only in D2.4, which PREREG ties to the note's kernel. The +2% bar is read as "at all three sizes".
- **D-D2-4 D2.2.**
  - t\* is computed on the full span (the windows are reserved for the rule-type rows), with a grid scan plus bisection. Every cell has exactly one sign change on the grid.
  - The note's extra flag condition (a 10-point forward haircut) is not in PREREG and is not applied.
  - Average-cost pooling has no same-day or 30-day matching.
  - Under no-offset, a disposal during the run is one sell order (net over its lots), and at liquidation each lot is a disposal (as nooffset.py).
  - The window P(beat) compares after-tax terminal wealth; the CAGR gap is TWR-based.
- **D-D2-5 D2.3.** Drift absorption is applied as D1.3's rule, also at 85 USD without deposits.
- **D-D2-6 D2.4. Deviation from 2.8's bootstrap convention:** the entry names the note's kernel and rows. They were run on the note's scenario bootstrap (mean block 60 days, 10,000 paths), with the seed from this research's convention (seed_of(204)). The Politis-White block (10 days) is a counted variant; see Borderline results.
  - The decision is read as "in all four cells at 3 and 5 years" (strict reading). PREREG does not say whether one cell is enough; this reading is this batch's own choice, fixed in b_D2.py's docstring before the run (D-D2-15).
  - The source series ends 2025-12-08. The note's ended 2026-12-08, which includes S3; S3 is not read here.
  - Timing measured here: 24.5 points a year (the note: 26.3-26.5).
- **D-D2-7 D2.5.** No tax feedback. The day-end CEX.IO half-spread comes from 2024-09-30, else 2.2 bp a side. Harvests happen at the daily close.
- **D-D2-8 Trials** as listed below. No D2 arm is on the proposal list of 2.8 (i). Fix round 1 added one counted variant (`D2-minorder`, D-D2-13) and `ran` lines for two infrastructure keys (D-D2-16).
- **D-D2-9 Exact engine calibration** (decides nothing): see the checks section.
- **D-D2-10 Aborted first attempt** (2026-12-17 11:46 UTC). The run crashed at the start of D2.2's windows: `deps_for` passed a tz-aware timestamp to `lib.T`.
  - D2.1 had been computed in memory only. Nothing was written, printed or inspected.
  - Its 9 keys (8 arms and the infrastructure key) were set to `archived` with that note, as D5 did for its aborted attempt. Its log, with the traceback, is out/D2/run_log_attempt1_aborted.txt.
  - The fix was to pass the dates as strings. The rerun has new keys because the code hash changed.
  - **Corrected in fix round 1 (verifier finding 5b).** The first report said the whole of main() was dry-run on a synthetic toy engine with a temporary register before the rerun. That cannot be verified from the files: the scratchpad copy it ran from no longer exists, and the repository copy b_D2_dryrun.py was written at 11:57, after the run (11:50-11:54). It is kept as an unverified process statement only, and nothing rests on it. What can be verified: the verifier recomputed the trial keys from the code on disk and they equal the registered rerun keys, so the code on disk is the code that ran.
- **D-D2-11 Post-run calibration diagnostic** (added after the run; decides nothing). It explains the D-D2-9 gap at 85 + 25 USD (section above) and is counted under its own infrastructure key. b_D2_diag.py holds its code (run from identical scratchpad copies) and the development neutral-check script.
- **D-D2-12 S3 wording (fix round 1, verifier finding 5a).** The first report said "every engine run is cut at its window end". Correct: every arm and benchmark run is cut at its window end. The five neutral checks call lib_engine.run, which runs to the end of the store; its S3 bars are computed in memory and filtered out before the comparison, and no S3 value reaches any output. 2.9 owes a vault_open only for reading S3 outcomes, so none was counted. Reworded in the header and in D-D2-1.
- **D-D2-13 2.6 minimum-order variant (fix round 1, verifier finding 1).** 2.6 asks for the hook result (price-dependent minimum) beside the fixed-lot default at 1,000 USD, and names the fixed lot as the reported variant at 85 USD. The registered run reported the defaults only. Fix round 1 reran every D2 arm with the other rule as one counted variant (`D2-minorder`, b_D2_fix1.py, 195 engine runs). Result:
  - At 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged.
  - At 85 and 85 + 25 USD every full-span path is identical too, so D2.1, D2.2 part 1, D2.3, D2.4 and D2.5 are unchanged.
  - Only 30 of D2.2's 168 window runs change (starts 2018-2020). Every P(beat) is unchanged; median gaps move by at most 0.2 points.
  - Every decision is the same. Details: the fix-round section above.
- **D-D2-14 D2.3 classification-hedge number (fix round 1, verifier finding 2).** The "v7z under F20 minus V7ns under B45" column is computed on the full-span in-sample history ledgers (exact, no timing haircut). The note defined its informational ">= 2 points a year" bar on its central bootstrap row at 5 years (50% timing haircut). The first report compared +9.1 points with that bar; that comparison is withdrawn. +9.1 is labelled as the history figure, and the central-row figure was not computed. D2.3 is output only, so no verdict changes.
- **D-D2-15 D2.4 decision reading (fix round 1, verifier finding 3).** The "all four cells" reading and the 60-day block / 10,000 paths (D-D2-6) were fixed in the docstring before the run, and the Politis-White block is a counted variant. With the registered block no cell meets the rule. Under the Politis-White block with an "any cell" reading, the history row without deposits would meet it. The central row (the note's own pre-set cell) fails under both blocks: 3 y / 5 y CAGR difference -1.64 / -1.82 points with MaxDD -3.87 / -4.09 points (60-day block), and -0.12 / -0.02 points with MaxDD -3.11 / -3.17 points (Politis-White block). Any reading that includes the central cell therefore gives "failed", and the verdict rests on that row. No rerun.
- **D-D2-16 Register status lines (fix round 1, verifier finding 4).** The development neutral-check key (b128ce005e35997d) and the benchmark-run key of the registered run (f487d8b6ab5fd3cc) were registered but never set to `ran`. Fix round 1 appended a `ran` line for each, with a note saying when it ran. The register is append-only, so the earlier lines stay as written.
- **Not modelled** (applies to arm and benchmark alike):
  - whole-lot rounding (as D-D1-14);
  - the bot's other sleeves (harvest, lab, swing, experiment), which add disposals and realized short-held P&L in the live bot, so the disposal counts here are a lower bound for the live account;
  - allowances, brackets, social charges, withholding and FX conversion;
  - wash-sale-type and same-day matching rules.

  Tax years are calendar years, with tax paid on 1 January out of the account. The liquidation is on paper at the 2025-12-08 close, without cost.
- No S3 value was read or printed and no vault_open was counted (D-D2-12). No download was made. At most one process with 2 numba threads was used, in the registered run and in fix round 1.
- lib.py, lib_engine.py and lib_stats.py were not edited. No lib bug blocked this batch. One small usability note for lib: `lib.T` raises on a tz-aware Timestamp, which is what caused D-D2-10. It was handled in b_D2.py.

## Verification log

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
