# RESULTS_B3: batch B3, crash gating of short-vol sleeves, sleeve risk controls, the core cut (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab before the run and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab after it (out/prereg.sha256; unchanged). Run 2026-12-17 (UTC), 2.9 minutes, one process. Code: b3_sleeves.py (run), b3_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L and b1_crash.py of batch B1 (none edited). Code SHA-256 (first 12 hex): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b1_crash.py 89854ab46e6f, b3_sleeves.py 88a7cac93f2f, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5, reverse_bot_v7.py 33ca476ec094.

**Fix round 1** (adversarial verifier, 6 minor findings; Verification log below): b3_fix1.py, one counted run on real data 2026-12-17T04:17:06Z to 2026-12-17T04:21:15Z UTC (PREREG.md SHA-256 before and after: 2b8d6648194dc2bf... / 2b8d6648194dc2bf..., unchanged; b3_sleeves.py unchanged, SHA-256 88a7cac93f2f = the registered file; b3_fix1.py b782dfb7fc53). Finding 1 was a bug that changes results (in B3.3 a day with zero idle cash meant 'no minimum-order check', so the sleeve still entered), so all four B3.3 arms were rerun with the fix as 4 counted F-SLEEVE variant trials (plus 4 registrations of an aborted first attempt, also counted; D-B3-9), the F-SLEEVE family tests and verdicts were recomputed, and one more vault_open was counted (B3.3's S3 numbers were recomputed). B3.1, B3.2, B3.4, F-RISK and the registered (unfixed) B3.3 were recomputed by the same code path and are identical to the registered run (9435 numeric and text leaves compared, 0 differences, max |difference| 0.0e+00). **No verdict changed: every B3 arm still fails.** The B3.3 tables below are the fix-round numbers; the registered B3.3 table is kept at the end of the B3.3 section, labelled superseded.

Families F-SLEEVE (B3.1, B3.3, B3.4) and F-RISK (B3.2). Holm is primary in every family (D6.2), StepM the cross-check; the money families pass an SPA gate first. Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply, printed beside every family verdict. The crash registry stays on the engine close (L.1 failed; coordinator decision D-L19): every crash result below prints the registry's borderline set (+-0.25% of a threshold) beside it.

## Verdict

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

## Verification log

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

## Crash models M0 and M* (frozen before any arm ran)

- **M0** (primary, a priori): Layer 0 of 2.7 without recalibration + F3 + F4, beta +0.4 each. **M\*** = Layer 0 alone: no layer or flag passed in B1 or B2 (B1.1 F3+F4 and F4b, B1.2 bottom and top, B1.3 recalibration, B2.1 F1+F2, B2.3 MVRV, B2.4 (A) and (B) all failed), so M\* differs from M0 (the B3.1 M\* arms run) and M\*_S1 = M\*. The 9 composition choices are registered as 9 F-SLEEVE variant trials (note 'M* composition').
- Files and hashes: out/B3/m0_daily.csv (SHA-256 b15f86b514474fbcfa4f47531df5a3ca632f948099a2381dfb5dea0d61916416, out/m0.sha256), out/B3/mstar_daily.csv (f6e8134f3674283587eabdf6799128cf0436e45f759d894999f2ac363975813c, out/mstar.sha256), written before the arms were registered.
- Inputs recomputed with B1's own functions (b1_crash.build_panel, fhs_layer0) and checked against out/B1/btc_layer0_flags.csv (SHA-256 2825b7211851e879...): max |difference| L0_F7 0.0, L0_F30 0.0, F3 0.0, F4 0.0. Switch date 2017-12-31.

Share of days in each state (Amber or Red = P > 1.25 x the expanding base rate; Red = P > 2 x):

| model | event | window | days | Amber or Red | Red |
|---|---|---|---|---|---|
| M0 | F7 | S1 | 2922 | 18.1% | 2.8% |
| M0 | F7 | S2 | 1438 | 5.4% | 0.3% |
| M0 | F7 | S3 | 365 | 4.4% | 1.1% |
| M0 | F30 | S1 | 2922 | 10.9% | 0.6% |
| M0 | F30 | S2 | 1438 | 2.8% | 0.1% |
| M0 | F30 | S3 | 365 | 2.7% | 0.3% |
| Mstar | F7 | S1 | 2922 | 17.9% | 2.2% |
| Mstar | F7 | S2 | 1438 | 5.3% | 0.3% |
| Mstar | F7 | S3 | 365 | 4.4% | 1.1% |
| Mstar | F30 | S1 | 2922 | 10.3% | 0.6% |
| Mstar | F30 | S2 | 1438 | 2.8% | 0.1% |
| Mstar | F30 | S3 | 365 | 2.7% | 0.3% |

**Borderline set (registry, +-0.25% of a threshold; L.1 fail branch).** Borderline origins F7: S1 29, S2 13, S3 2; F30: S1 36, S2 7, S3 2 (dates in out/L/registry_borderline.json). With the borderline F7 event flags flipped in the base rate, the number of days whose B3.1 gate would change (reference only, no engine rerun): M0 G1 S1 1, S2 0; G2 S1 2, S2 1; M* G1 S1 1, S2 0; G2 S1 2, S2 0. B3.2's precision with borderline F30 flags flipped is in its section.

## B3.1 crash_tail_model-H6: Amber/Red gate on range-bid buys

Engine V7ns (short 0, no interest, range bid on), bid_mask = 0 on the day after a paused state. One path per configuration from 2014-01-01; primary configuration 85 USD cex0. Delta-CVaR = CVaR 5%(arm) - CVaR 5%(V7ns) of daily returns in percentage points (> 0 = better); t and one-sided p from the paired stationary bootstrap (5,000 draws). Conditions: cvar_better, cvar_p (p < 0.05), cvar_t (t >= 3.8), maxdd_better, cagr_ni (CAGR >= V7ns - 1), cagr_ge_v7z, risk_vs_v7z (MaxDD and CVaR no worse than v7z, or Calmar better).

Share of days with range bids paused: B3.1-G1-M0: S1 18.1%, S2 5.4%, S3 4.1%; B3.1-G1-Mstar: S1 17.9%, S2 5.3%, S3 4.1%; B3.1-G2-M0: S1 2.8%, S2 0.3%, S3 1.1%; B3.1-G2-Mstar: S1 2.2%, S2 0.3%, S3 1.1%.

| arm | config | window | CAGR arm / V7ns / v7z | MaxDD arm / V7ns / v7z | CVaR 5% arm / V7ns / v7z | dCVaR (pts) | t | p | mean d_t x1e6 (fixed-b t) | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|
| B3.1-G1-M0 | 85|cex0 | S1 | 84.1 / 86.4 / 84.0 | -63.7 / -65.5 / -60.5 | -6.67 / -7.40 / -6.19 | 0.730 | 3.25 | 0.0008 | 69.98 (2.85) | cvar_t, cagr_ni, risk_vs_v7z |
| B3.1-G1-M0 | 85|cex0 | S2 | 40.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.08 / -4.31 / -3.81 | 0.231 | 1.79 | 0.0506 | 18.42 (2.00) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-M0 | 85|cex0 | S3 | -23.6 / -4.8 / 1.4 | -30.4 / -30.8 / -18.4 | -4.14 / -4.17 / -2.21 | 0.029 | 1.16 | 0.1184 | 1.42 (1.39) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-M0 | 85|cex25 | S1 | 81.3 / 79.8 / 81.5 | -64.1 / -64.1 / -60.9 | -6.55 / -7.19 / -6.19 | 0.635 | 2.81 | 0.0034 | 61.16 (2.44) | cvar_t, maxdd_better, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-M0 | 85|cex25 | S2 | 38.7 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -3.94 / -4.03 / -3.82 | 0.090 | 1.50 | 0.0782 | 5.09 (1.77) | cvar_p, cvar_t, maxdd_better, cagr_ni |
| B3.1-G1-M0 | 85|cex25 | S3 | -21.4 / -5.6 / 0.0 | -32.1 / -32.7 / -18.6 | -3.95 / -3.90 / -2.21 | -0.048 | -0.40 | 0.7294 | -16.76 (-0.97) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-M0 | 1000|cex0 | S1 | 84.3 / 87.0 / 85.7 | -63.1 / -65.5 / -60.4 | -6.70 / -7.41 / -6.21 | 0.714 | 3.18 | 0.0008 | 69.36 (2.81) | cvar_t, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-M0 | 1000|cex0 | S2 | 40.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.08 / -4.31 / -3.81 | 0.231 | 1.79 | 0.0506 | 18.42 (2.00) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-M0 | 1000|cex0 | S3 | -23.6 / -4.8 / 1.4 | -30.4 / -30.8 / -18.4 | -4.14 / -4.17 / -2.21 | 0.029 | 1.16 | 0.1144 | 1.42 (1.39) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-M0 | 1000|cex25 | S1 | 81.5 / 80.4 / 82.9 | -63.6 / -63.6 / -61.0 | -6.58 / -7.20 / -6.22 | 0.620 | 2.74 | 0.0050 | 60.50 (2.40) | cvar_t, maxdd_better, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-M0 | 1000|cex25 | S2 | 38.7 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -3.94 / -4.03 / -3.82 | 0.090 | 1.50 | 0.0782 | 5.09 (1.77) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-M0 | 1000|cex25 | S3 | -21.4 / -5.6 / 0.0 | -32.1 / -32.7 / -18.6 | -3.95 / -3.90 / -2.21 | -0.048 | -0.40 | 0.7152 | -16.76 (-0.97) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-M0 | 85|cex0 | S1 | 80.9 / 86.4 / 84.0 | -65.5 / -65.5 / -60.5 | -7.20 / -7.40 / -6.19 | 0.198 | 1.82 | 0.0476 | 20.25 (1.61) | cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-M0 | 85|cex0 | S2 | 44.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.26 / -4.31 / -3.81 | 0.048 | 1.08 | 0.1786 | 2.67 (1.05) | cvar_p, cvar_t |
| B3.1-G2-M0 | 85|cex0 | S3 | -4.8 / -4.8 / 1.4 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | 0 (noise) | noise (0.00) | noise (0.6270) | 0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-M0 | 85|cex25 | S1 | 71.9 / 79.8 / 81.5 | -64.1 / -64.1 / -60.9 | -7.03 / -7.19 / -6.19 | 0.158 | 1.50 | 0.0786 | 15.19 (1.19) | cvar_p, cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-M0 | 85|cex25 | S2 | 42.8 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -4.00 / -4.03 / -3.82 | 0.030 | 1.00 | 0.1738 | 1.49 (1.06) | cvar_p, cvar_t |
| B3.1-G2-M0 | 85|cex25 | S3 | -5.6 / -5.6 / 0.0 | -32.7 / -32.7 / -18.6 | -3.90 / -3.90 / -2.21 | 0 (noise) | noise (0.00) | noise (0.4678) | -0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-M0 | 1000|cex0 | S1 | 81.5 / 87.0 / 85.7 | -65.5 / -65.5 / -60.4 | -7.22 / -7.41 / -6.21 | 0.198 | 1.82 | 0.0472 | 20.25 (1.61) | cvar_t, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-M0 | 1000|cex0 | S2 | 44.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.26 / -4.31 / -3.81 | 0.048 | 1.08 | 0.1784 | 2.67 (1.05) | cvar_p, cvar_t, maxdd_better |
| B3.1-G2-M0 | 1000|cex0 | S3 | -4.8 / -4.8 / 1.4 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | 0 (noise) | noise (-1.29) | noise (0.8982) | -0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-M0 | 1000|cex25 | S1 | 72.4 / 80.4 / 82.9 | -63.6 / -63.6 / -61.0 | -7.04 / -7.20 / -6.22 | 0.157 | 1.50 | 0.0788 | 15.19 (1.19) | cvar_p, cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-M0 | 1000|cex25 | S2 | 42.8 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -4.00 / -4.03 / -3.82 | 0.030 | 1.00 | 0.1748 | 1.49 (1.06) | cvar_p, cvar_t |
| B3.1-G2-M0 | 1000|cex25 | S3 | -5.6 / -5.6 / 0.0 | -32.7 / -32.7 / -18.6 | -3.90 / -3.90 / -2.21 | 0 (noise) | noise (0.70) | noise (0.3326) | 0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-Mstar | 85|cex0 | S1 | 82.6 / 86.4 / 84.0 | -63.7 / -65.5 / -60.5 | -6.70 / -7.40 / -6.19 | 0.705 | 3.27 | 0.0008 | 68.06 (2.84) | cvar_t, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-Mstar | 85|cex0 | S2 | 40.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.08 / -4.31 / -3.81 | 0.231 | 1.79 | 0.0506 | 18.42 (2.00) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-Mstar | 85|cex0 | S3 | -23.6 / -4.8 / 1.4 | -30.4 / -30.8 / -18.4 | -4.14 / -4.17 / -2.21 | 0.029 | 1.16 | 0.1140 | 1.42 (1.39) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-Mstar | 85|cex25 | S1 | 79.8 / 79.8 / 81.5 | -64.1 / -64.1 / -60.9 | -6.58 / -7.19 / -6.19 | 0.610 | 2.76 | 0.0046 | 59.18 (2.43) | cvar_t, maxdd_better, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-Mstar | 85|cex25 | S2 | 38.7 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -3.94 / -4.03 / -3.82 | 0.090 | 1.50 | 0.0782 | 5.09 (1.77) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-Mstar | 85|cex25 | S3 | -21.4 / -5.6 / 0.0 | -32.1 / -32.7 / -18.6 | -3.95 / -3.90 / -2.21 | -0.048 | -0.40 | 0.7280 | -16.76 (-0.97) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-Mstar | 1000|cex0 | S1 | 82.8 / 87.0 / 85.7 | -63.1 / -65.5 / -60.4 | -6.72 / -7.41 / -6.21 | 0.690 | 3.20 | 0.0012 | 67.44 (2.80) | cvar_t, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-Mstar | 1000|cex0 | S2 | 40.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.08 / -4.31 / -3.81 | 0.231 | 1.79 | 0.0506 | 18.42 (2.00) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-Mstar | 1000|cex0 | S3 | -23.6 / -4.8 / 1.4 | -30.4 / -30.8 / -18.4 | -4.14 / -4.17 / -2.21 | 0.029 | 1.16 | 0.1156 | 1.42 (1.39) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G1-Mstar | 1000|cex25 | S1 | 80.0 / 80.4 / 82.9 | -63.6 / -63.6 / -61.0 | -6.61 / -7.20 / -6.22 | 0.595 | 2.69 | 0.0056 | 58.52 (2.39) | cvar_t, maxdd_better, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G1-Mstar | 1000|cex25 | S2 | 38.7 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -3.94 / -4.03 / -3.82 | 0.090 | 1.50 | 0.0782 | 5.09 (1.77) | cvar_p, cvar_t, cagr_ni |
| B3.1-G1-Mstar | 1000|cex25 | S3 | -21.4 / -5.6 / 0.0 | -32.1 / -32.7 / -18.6 | -3.95 / -3.90 / -2.21 | -0.048 | -0.40 | 0.7142 | -16.76 (-0.97) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-Mstar | 85|cex0 | S1 | 80.8 / 86.4 / 84.0 | -65.5 / -65.5 / -60.5 | -7.22 / -7.40 / -6.19 | 0.185 | 1.85 | 0.0462 | 19.39 (1.62) | cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-Mstar | 85|cex0 | S2 | 44.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.26 / -4.31 / -3.81 | 0.048 | 1.08 | 0.1778 | 2.67 (1.05) | cvar_p, cvar_t |
| B3.1-G2-Mstar | 85|cex0 | S3 | -4.8 / -4.8 / 1.4 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | 0 (noise) | noise (0.50) | noise (0.3920) | 0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-Mstar | 85|cex25 | S1 | 71.6 / 79.8 / 81.5 | -64.1 / -64.1 / -60.9 | -7.05 / -7.19 / -6.19 | 0.144 | 1.49 | 0.0822 | 14.30 (1.18) | cvar_p, cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-Mstar | 85|cex25 | S2 | 42.8 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -4.00 / -4.03 / -3.82 | 0.030 | 1.00 | 0.1734 | 1.49 (1.06) | cvar_p, cvar_t, maxdd_better |
| B3.1-G2-Mstar | 85|cex25 | S3 | -5.6 / -5.6 / 0.0 | -32.7 / -32.7 / -18.6 | -3.90 / -3.90 / -2.21 | 0 (noise) | noise (-1.38) | noise (0.8652) | -0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-Mstar | 1000|cex0 | S1 | 81.4 / 87.0 / 85.7 | -65.5 / -65.5 / -60.4 | -7.23 / -7.41 / -6.21 | 0.185 | 1.85 | 0.0462 | 19.39 (1.62) | cvar_t, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-Mstar | 1000|cex0 | S2 | 44.4 / 43.7 / 38.6 | -25.7 / -25.7 / -29.2 | -4.26 / -4.31 / -3.81 | 0.048 | 1.08 | 0.1792 | 2.67 (1.05) | cvar_p, cvar_t |
| B3.1-G2-Mstar | 1000|cex0 | S3 | -4.8 / -4.8 / 1.4 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | 0 (noise) | noise (0.52) | noise (0.4554) | 0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| B3.1-G2-Mstar | 1000|cex25 | S1 | 72.2 / 80.4 / 82.9 | -63.6 / -63.6 / -61.0 | -7.06 / -7.20 / -6.22 | 0.144 | 1.49 | 0.0824 | 14.30 (1.18) | cvar_p, cvar_t, maxdd_better, cagr_ni, cagr_ge_v7z, risk_vs_v7z |
| B3.1-G2-Mstar | 1000|cex25 | S2 | 42.8 / 41.1 / 36.3 | -29.0 / -29.0 / -29.7 | -4.00 / -4.03 / -3.82 | 0.030 | 1.00 | 0.1748 | 1.49 (1.06) | cvar_p, cvar_t |
| B3.1-G2-Mstar | 1000|cex25 | S3 | -5.6 / -5.6 / 0.0 | -32.7 / -32.7 / -18.6 | -3.90 / -3.90 / -2.21 | 0 (noise) | noise (1.12) | noise (0.0480) | 0.00 (noise) | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |

**Seed sensitivity of G1's S2 cvar_p (fix round 1, finding 5; descriptive).** B3.1-G1-M0's S2 p of record is 0.0506 (the registered seed), on the 0.05 line. The same paired bootstrap (5,000 draws) repeated with 20 other seeds (20262247..20262266) on the recomputed series gives p 0.0388 to 0.0538 (median 0.0483; 15 of 20 below 0.05) and t 1.77 to 1.85; G1-M* the same (p 0.0388 to 0.0538). So the S2 cvar_p failure of the G1 arms depends on the seed and is not decisive. The verdict does not rest on it: in S2 both G1 arms fail cvar_t (t below 1.9 under every seed, bar 3.8) and cagr_ni (CAGR 40.4 against V7ns 43.7 - 1), and in S1 they fail cvar_t, cagr_ni and risk_vs_v7z. The p of record stays the registered seed's.

Orders (ledger rows 2014-01-01..2026-12-08, 85 USD cex0; the gate removes range-bid buys): B3.1-G1-M0: 546 vs V7ns 683; B3.1-G1-Mstar: 548 vs V7ns 683; B3.1-G2-M0: 665 vs V7ns 683; B3.1-G2-Mstar: 666 vs V7ns 683.

Range-bid sleeve P&L inside F7 crash windows (sum of daily log-return differences against v7z, 85 USD cex0; descriptive):

| arm | window | crash-window days | arm - v7z | V7ns - v7z |
|---|---|---|---|---|
| B3.1-G1-M0 | S1 | 759 | -0.6677 | -1.3906 |
| B3.1-G1-M0 | S2 | 228 | -0.1894 | -0.4441 |
| B3.1-G1-M0 | S3 | 45 | -0.3822 | -0.3884 |
| B3.1-G1-Mstar | S1 | 759 | -0.7333 | -1.3906 |
| B3.1-G1-Mstar | S2 | 228 | -0.1894 | -0.4441 |
| B3.1-G1-Mstar | S3 | 45 | -0.3822 | -0.3884 |
| B3.1-G2-M0 | S1 | 759 | -1.3949 | -1.3906 |
| B3.1-G2-M0 | S2 | 228 | -0.3788 | -0.4441 |
| B3.1-G2-M0 | S3 | 45 | -0.3884 | -0.3884 |
| B3.1-G2-Mstar | S1 | 759 | -1.4771 | -1.3906 |
| B3.1-G2-Mstar | S2 | 228 | -0.3788 | -0.4441 |
| B3.1-G2-Mstar | S3 | 45 | -0.3884 | -0.3884 |

**Range-bid report (venue_decision_integrated-H5; counted, no pass rule).** V7ns (range bid on) against v7z (off); dCVaR = CVaR(V7ns) - CVaR(v7z) in points (< 0: the range bid adds tail risk):

| config | window | CAGR on / off | MaxDD on / off | CVaR on / off | dCVaR (pts) | t | p (on better) |
|---|---|---|---|---|---|---|---|
| 85|cex0 | S1 | 86.4 / 84.0 | -65.5 / -60.5 | -7.40 / -6.19 | -1.217 | -4.69 | 1.0000 |
| 85|cex0 | S2 | 43.7 / 38.6 | -25.7 / -29.2 | -4.31 / -3.81 | -0.495 | -3.15 | 0.9964 |
| 85|cex0 | S3 | -4.8 / 1.4 | -30.8 / -18.4 | -4.17 / -2.21 | -1.961 | -1.82 | 0.9630 |
| 85|cex10 | S1 | 80.5 / 83.1 | -65.9 / -60.7 | -7.35 / -6.19 | -1.165 | -4.33 | 1.0000 |
| 85|cex10 | S2 | 41.0 / 37.7 | -27.5 / -29.4 | -4.21 / -3.82 | -0.398 | -2.74 | 0.9938 |
| 85|cex10 | S3 | -0.3 / 0.9 | -31.6 / -18.5 | -3.85 / -2.21 | -1.639 | -1.57 | 0.9304 |
| 85|cex25 | S1 | 79.8 / 81.5 | -64.1 / -60.9 | -7.19 / -6.19 | -0.998 | -4.21 | 1.0000 |
| 85|cex25 | S2 | 41.1 / 36.3 | -29.0 / -29.7 | -4.03 / -3.82 | -0.211 | -2.09 | 0.9664 |
| 85|cex25 | S3 | -5.6 / 0.0 | -32.7 / -18.6 | -3.90 / -2.21 | -1.684 | -1.58 | 0.9322 |
| 1000|cex0 | S1 | 87.0 / 85.7 | -65.5 / -60.4 | -7.41 / -6.21 | -1.200 | -4.63 | 1.0000 |
| 1000|cex0 | S2 | 43.7 / 38.6 | -25.7 / -29.2 | -4.31 / -3.81 | -0.495 | -3.15 | 0.9964 |
| 1000|cex0 | S3 | -4.8 / 1.4 | -30.8 / -18.4 | -4.17 / -2.21 | -1.961 | -1.82 | 0.9630 |
| 1000|cex10 | S1 | 81.1 / 84.5 | -65.9 / -60.7 | -7.36 / -6.22 | -1.146 | -4.27 | 1.0000 |
| 1000|cex10 | S2 | 41.0 / 37.7 | -27.5 / -29.4 | -4.21 / -3.82 | -0.398 | -2.74 | 0.9938 |
| 1000|cex10 | S3 | -0.3 / 0.9 | -31.6 / -18.5 | -3.85 / -2.21 | -1.639 | -1.57 | 0.9304 |
| 1000|cex25 | S1 | 80.4 / 82.9 | -63.6 / -61.0 | -7.20 / -6.22 | -0.979 | -4.16 | 1.0000 |
| 1000|cex25 | S2 | 41.1 / 36.3 | -29.0 / -29.7 | -4.03 / -3.82 | -0.211 | -2.09 | 0.9664 |
| 1000|cex25 | S3 | -5.6 / 0.0 | -32.7 / -18.6 | -3.90 / -2.21 | -1.684 | -1.58 | 0.9322 |

## B3.2 crash_tail_model-H7: core partial cut on Red

Arm M0: target x 0.5 on the day after an M0-Red day for P(F30) (a zero target stays zero). Arm and benchmarks from 2018-01-01 at 85 USD. S1' = 2018-01-01..2021-12-31. The M* arm is **not run**: M* contains no layer or flag that passed in B1-B2 (B3.2 Runs).

Precision (i): share of Red origins (window start .. window end - 30 days) whose next day is an F30 crash-window day (bar 0.48):

| window | origins | Red origins | share Red | precision (window days) | share with F30 event | Red origins with V7ns long next day | precision when long | borderline Red origins | F30-event share with borderline flags flipped |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1431 | 18 | 1.3% | 0.389 | 0.222 | 15 | 0.267 | 0 | 0.222 |
| S2 | 1408 | 1 | 0.1% | 1.000 | 0.000 | 0 | n/a | 0 | 0.000 |
| S3 | 335 | 0 | 0.0% | n/a | n/a | 0 | n/a | 0 | n/a |

| fee | window | CAGR arm / V7ns | MaxDD arm / V7ns | CVaR arm / V7ns | dCVaR vs V7ns (pts) | t | p | dCVaR vs v7z (pts), t | failed conditions |
|---|---|---|---|---|---|---|---|---|---|
| cex0 | S1 | 57.5 / 56.4 | -65.6 / -65.6 | -7.48 / -7.48 | -0.004 | -0.84 | 0.8770 | -1.608, -3.66 | precision, cvar_better, cvar_p, cvar_t |
| cex0 | S2 | 43.7 / 43.7 | -25.7 / -25.7 | -4.31 / -4.31 | 0 (noise) | noise (2.01) | noise (0.0344) | -0.495, -3.21 | cvar_t, maxdd_better (registered); read with the difference as exactly 0: cvar_better, cvar_p, cvar_t, maxdd_better |
| cex0 | S3 | -4.8 / -4.8 | -30.8 / -30.8 | -4.17 / -4.17 | 0 (noise) | noise (-0.37) | noise (0.7510) | -1.961, -1.80 | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |
| cex25 | S1 | 59.4 / 57.2 | -58.8 / -59.3 | -7.01 / -7.01 | -0.003 | -0.45 | 0.8550 | -1.127, -2.78 | precision, cvar_better, cvar_p, cvar_t |
| cex25 | S2 | 41.1 / 41.1 | -29.0 / -29.0 | -4.03 / -4.03 | 0 (noise) | noise (-1.28) | noise (0.9390) | -0.211, -2.11 | cvar_better, cvar_p, cvar_t, maxdd_better (registered); read with the difference as exactly 0: cvar_better, cvar_p, cvar_t, maxdd_better |
| cex25 | S3 | -5.6 / -5.6 | -32.7 / -32.7 | -3.90 / -3.90 | 0 (noise) | noise (0.85) | noise (0.2150) | -1.684, -1.61 | (S3: kill-only; contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise) |

Orders 2018-01-01..2026-12-08 (cex0): arm 465, V7ns 449.

**S2 is rounding noise, not path drift (fix round 1, finding 5).** The cut was in force on a day V7ns was long on 15 days of S1' and on 0 days of S2 (the single S2 Red origin was followed by a day on which V7ns was flat). The arm entered S2 with a larger account (523.67 against 508.80 USD at cex0), but its S2 daily returns equal V7ns's on all 1438 days to within 4.4e-16 (0 days differ by more than 1e-12; cex25 the same: 0 days, max 4.4e-16): the core's returns do not depend on the account size where the minimum order does not bind. So the S2 Delta-CVaR is 2.8e-17 (cex0), and its t 2.01 and one-sided p 0.034, the S2 cell's d_t p 0.0287 (F-RISK IUT and Holm), F-RISK's S2 SPA p 0.015 and StepM t 2.24 are floating-point noise: not an effect, and not drift either (the verifier's reading). Read with the difference as exactly 0, cvar_better and cvar_p also fail in S2 (cex0) and the S2 family gate carries no evidence (p = 1). In S1' the arm differs from V7ns on 215 days at cex0 (168 by more than 1e-6), from the 15 cut days and their after-effects. B3.2-M0's verdict (failed) does not depend on any of this: it fails precision in S1', and cvar_better, cvar_p and cvar_t there.

**Against v7z (fix round 1, finding 6).** 2.5 says every F-RISK arm is 'also run on and reported against v7z'. B3.2 reports the V7ns-based arm against v7z (the 'dCVaR vs v7z' column) and did not also apply the cut on the v7z engine. Not rerun: B3.2-M0 fails precision in S1' (0.389 on 18 Red origins, bar 0.48), a property of the model's Red days that no engine changes, so the arm fails whatever a v7z-engine run would show. For B4 (B4.1, B4.3): state which reading is used; the literal one runs each F-RISK overlay on the v7z engine as well.

## B3.3 tricks_lore-H4: buy the dip only in an uptrend

Gate A: V7ns long (target > 0 on the day); gate B: the previous close above its 200-day mean. Share of days with the gate open: A: S1 94.6%, S2 78.0%, S3 57.3%; B: S1 61.1%, S2 59.4%, S3 23.3%. Sleeve excess = daily sleeve P&L - (average exposure) x BTC daily return, %/yr; excess t = fixed-b HAC; sleeve MaxDD on the cumulated daily sleeve returns; account = V7ns + the sleeve on its idle cash (D-B3-3). Conditions: excess_ge, maxdd_30 (|MDD gated| <= 0.7 |MDD ungated|), excess_t_ge, cvar_better, cvar_p, cvar_t (account dCVaR). Pass at 85 USD at both fees in S1 and S2.

**Fix round 1 (finding 1; these numbers supersede the registered B3.3 run).** The sleeve trades the V7ns path's idle cash; a day on which that path held no idle USD at the previous close (the core fully invested, or the first day) now means **no new sleeve entry** (crash-buy signal or ladder lot), in the gated arms and in the ungated benchmark alike. The registered simulators read 0 idle USD as 'no minimum check', so the sleeve still entered on such days: those trades had account weight 0 (cash / value), but the sleeve-level excess, sleeve MaxDD and exposure included trades the account could not have paid for, and the ladder lots bought then changed which lots the ladder held later, on days with idle cash. Open positions and resting sells are not affected. The four arms were rerun with the registered code and seeds as 4 counted variant trials (D-B3-9).

| arm | account | fee | window | excess %/yr gated / ungated | excess t gated / ungated | sleeve MaxDD gated / ungated | exposure gated / ungated | account CVaR gated / ungated | account dCVaR (pts) | t | p | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B3.3-crashbuy-A | 85 | f0 | S1 | 24.78 / 27.64 | 2.17 / 1.99 | -19.1 / -22.3 | 0.005 / 0.006 | -7.32 / -7.33 | 0.012 | 1.01 | 0.2550 | excess_ge, maxdd_30, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f0 | S2 | 1.91 / 2.97 | 1.51 / 1.34 | -4.8 / -10.3 | 0.001 / 0.002 | -4.29 / -4.27 | -0.018 | -0.51 | 0.6988 | excess_ge, cvar_better, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f0 | S3 | 0.00 / 0.85 | 0.00 / 0.28 | 0.0 / -2.2 | 0.000 / 0.001 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2484 | (S3) |
| B3.3-crashbuy-A | 85 | f25 | S1 | -3.44 / -2.65 | -0.44 / -0.30 | -55.2 / -58.5 | 0.006 / 0.006 | -7.28 / -7.29 | 0.017 | 1.00 | 0.2556 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f25 | S2 | -0.39 / -1.86 | -0.33 / -0.83 | -6.3 / -12.8 | 0.001 / 0.002 | -4.04 / -4.05 | 0.015 | 0.48 | 0.2712 | cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f25 | S3 | 0.00 / -1.65 | 0.00 / -0.49 | 0.0 / -3.2 | 0.000 / 0.001 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2204 | (S3) |
| B3.3-crashbuy-A | 1000 | f0 | S1 | 24.78 / 27.64 | 2.17 / 1.99 | -19.1 / -22.3 | 0.005 / 0.006 | -7.33 / -7.34 | 0.012 | 1.01 | 0.2548 | excess_ge, maxdd_30, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f0 | S2 | 1.91 / 2.97 | 1.51 / 1.34 | -4.8 / -10.3 | 0.001 / 0.002 | -4.29 / -4.27 | -0.018 | -0.51 | 0.7058 | excess_ge, cvar_better, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f0 | S3 | 0.00 / 0.85 | 0.00 / 0.28 | 0.0 / -2.2 | 0.000 / 0.001 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2458 | (S3) |
| B3.3-crashbuy-A | 1000 | f25 | S1 | -3.44 / -2.65 | -0.44 / -0.30 | -55.2 / -58.5 | 0.006 / 0.006 | -7.29 / -7.31 | 0.017 | 1.00 | 0.2558 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f25 | S2 | -0.39 / -1.86 | -0.33 / -0.83 | -6.3 / -12.8 | 0.001 / 0.002 | -4.04 / -4.05 | 0.015 | 0.48 | 0.2712 | cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f25 | S3 | 0.00 / -1.65 | 0.00 / -0.49 | 0.0 / -3.2 | 0.000 / 0.001 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2222 | (S3) |
| B3.3-crashbuy-B | 85 | f0 | S1 | 21.53 / 27.64 | 2.07 / 1.99 | -8.0 / -22.3 | 0.003 / 0.006 | -7.30 / -7.33 | 0.023 | 0.54 | 0.2680 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f0 | S2 | 2.79 / 2.97 | 2.61 / 1.34 | 0.0 / -10.3 | 0.000 / 0.002 | -4.26 / -4.27 | 0.007 | 0.23 | 0.3812 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f0 | S3 | 0.00 / 0.85 | 0.00 / 0.28 | 0.0 / -2.2 | 0.000 / 0.001 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2484 | (S3) |
| B3.3-crashbuy-B | 85 | f25 | S1 | 4.88 / -2.65 | 0.99 / -0.30 | -17.1 / -58.5 | 0.003 / 0.006 | -7.18 / -7.29 | 0.116 | 1.83 | 0.0464 | cvar_t |
| B3.3-crashbuy-B | 85 | f25 | S2 | 1.63 / -1.86 | 2.67 / -0.83 | 0.0 / -12.8 | 0.000 / 0.002 | -4.01 / -4.05 | 0.048 | 1.19 | 0.1266 | cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f25 | S3 | 0.00 / -1.65 | 0.00 / -0.49 | 0.0 / -3.2 | 0.000 / 0.001 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2204 | (S3) |
| B3.3-crashbuy-B | 1000 | f0 | S1 | 21.53 / 27.64 | 2.07 / 1.99 | -8.0 / -22.3 | 0.003 / 0.006 | -7.32 / -7.34 | 0.026 | 0.64 | 0.2322 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f0 | S2 | 2.79 / 2.97 | 2.61 / 1.34 | 0.0 / -10.3 | 0.000 / 0.002 | -4.26 / -4.27 | 0.007 | 0.23 | 0.3812 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f0 | S3 | 0.00 / 0.85 | 0.00 / 0.28 | 0.0 / -2.2 | 0.000 / 0.001 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2458 | (S3) |
| B3.3-crashbuy-B | 1000 | f25 | S1 | 4.88 / -2.65 | 0.99 / -0.30 | -17.1 / -58.5 | 0.003 / 0.006 | -7.19 / -7.31 | 0.118 | 1.86 | 0.0418 | cvar_t |
| B3.3-crashbuy-B | 1000 | f25 | S2 | 1.63 / -1.86 | 2.67 / -0.83 | 0.0 / -12.8 | 0.000 / 0.002 | -4.01 / -4.05 | 0.048 | 1.19 | 0.1266 | cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f25 | S3 | 0.00 / -1.65 | 0.00 / -0.49 | 0.0 / -3.2 | 0.000 / 0.001 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2222 | (S3) |
| B3.3-ladder-A | 85 | f0 | S1 | -0.60 / 0.79 | -0.19 / 0.19 | -23.8 / -21.1 | 0.137 / 0.129 | -7.57 / -7.57 | 0.001 | 0.03 | 0.4402 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f0 | S2 | -0.18 / 0.52 | -0.09 / 0.30 | -15.8 / -14.6 | 0.109 / 0.105 | -4.43 / -4.42 | -0.010 | -1.31 | 0.9006 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f0 | S3 | -3.07 / -0.40 | -1.47 / -0.36 | -7.5 / -7.4 | 0.063 / 0.100 | -4.29 / -4.28 | -0.013 | -0.65 | 0.7854 | (S3) |
| B3.3-ladder-A | 85 | f25 | S1 | -3.58 / -2.34 | -0.84 / -0.51 | -30.1 / -27.4 | 0.157 / 0.149 | -7.48 / -7.48 | -0.007 | -0.41 | 0.6300 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f25 | S2 | -0.74 / -0.08 | -0.30 / -0.04 | -18.8 / -17.4 | 0.129 / 0.125 | -4.20 / -4.19 | -0.002 | -0.14 | 0.4752 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f25 | S3 | -3.68 / -0.74 | -1.48 / -0.51 | -8.8 / -9.0 | 0.074 / 0.118 | -4.05 / -4.06 | 0.006 | 0.27 | 0.3534 | (S3) |
| B3.3-ladder-A | 1000 | f0 | S1 | 2.20 / 2.99 | 0.47 / 0.59 | -18.0 / -16.8 | 0.134 / 0.129 | -7.63 / -7.62 | -0.011 | -3.40 | 0.9990 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f0 | S2 | -0.14 / 0.45 | -0.09 / 0.30 | -12.9 / -12.3 | 0.088 / 0.088 | -4.40 / -4.40 | -0.005 | -0.99 | 0.8742 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f0 | S3 | -2.53 / -0.36 | -1.48 / -0.37 | -6.2 / -6.4 | 0.052 / 0.086 | -4.27 / -4.26 | -0.007 | -0.46 | 0.7426 | (S3) |
| B3.3-ladder-A | 1000 | f25 | S1 | -1.37 / -0.59 | -0.28 / -0.12 | -23.6 / -22.4 | 0.157 / 0.151 | -7.53 / -7.52 | -0.014 | -3.86 | 0.9992 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f25 | S2 | -0.61 / -0.06 | -0.31 / -0.04 | -15.6 / -15.0 | 0.106 / 0.106 | -4.16 / -4.16 | 0.001 | 0.08 | 0.4352 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f25 | S3 | -3.10 / -0.66 | -1.49 / -0.52 | -7.5 / -7.9 | 0.062 / 0.103 | -4.02 / -4.03 | 0.010 | 0.55 | 0.2540 | (S3) |
| B3.3-ladder-B | 85 | f0 | S1 | -0.06 / 0.79 | -0.02 / 0.19 | -19.3 / -21.1 | 0.128 / 0.129 | -7.58 / -7.57 | -0.005 | -1.07 | 0.8398 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f0 | S2 | -0.75 / 0.52 | -0.34 / 0.30 | -16.7 / -14.6 | 0.110 / 0.105 | -4.43 / -4.42 | -0.016 | -1.67 | 0.9474 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f0 | S3 | -3.15 / -0.40 | -1.47 / -0.36 | -7.7 / -7.4 | 0.064 / 0.100 | -4.30 / -4.28 | -0.017 | -0.78 | 0.8172 | (S3) |
| B3.3-ladder-B | 85 | f25 | S1 | -3.18 / -2.34 | -0.77 / -0.51 | -24.4 / -27.4 | 0.145 / 0.149 | -7.45 / -7.48 | 0.024 | 0.91 | 0.1944 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f25 | S2 | -1.23 / -0.08 | -0.49 / -0.04 | -19.4 / -17.4 | 0.130 / 0.125 | -4.20 / -4.19 | -0.008 | -0.60 | 0.6816 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f25 | S3 | -3.78 / -0.74 | -1.48 / -0.51 | -9.1 / -9.0 | 0.075 / 0.118 | -4.05 / -4.06 | 0.002 | 0.07 | 0.4242 | (S3) |
| B3.3-ladder-B | 1000 | f0 | S1 | -0.03 / 2.99 | -0.01 / 0.59 | -19.5 / -16.8 | 0.142 / 0.129 | -7.63 / -7.62 | -0.014 | -0.79 | 0.7560 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f0 | S2 | -0.68 / 0.45 | -0.34 / 0.30 | -15.3 / -12.3 | 0.100 / 0.088 | -4.42 / -4.40 | -0.024 | -2.53 | 0.9878 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f0 | S3 | -2.90 / -0.36 | -1.48 / -0.37 | -7.1 / -6.4 | 0.059 / 0.086 | -4.29 / -4.26 | -0.023 | -1.04 | 0.8854 | (S3) |
| B3.3-ladder-B | 1000 | f25 | S1 | -3.44 / -0.59 | -0.76 / -0.12 | -22.0 / -22.4 | 0.162 / 0.151 | -7.51 / -7.52 | 0.010 | 0.34 | 0.3218 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f25 | S2 | -1.14 / -0.06 | -0.49 / -0.04 | -17.9 / -15.0 | 0.119 / 0.106 | -4.18 / -4.16 | -0.023 | -2.17 | 0.9792 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f25 | S3 | -3.50 / -0.66 | -1.48 / -0.52 | -8.4 / -7.9 | 0.070 / 0.103 | -4.04 / -4.03 | -0.008 | -0.34 | 0.5942 | (S3) |

Hold (BTC) per window: S1: CAGR 67.8%, MaxDD -83.4%; S2: CAGR 18.6%, MaxDD -67.0%; S3: CAGR -47.8%, MaxDD -55.6%.

Idle cash of the V7ns path at the previous close (fix round 1): days with none (no entry) and days with some but below the minimum order of 2.6 (85 USD: max(10 USD, 0.00026 BTC x the previous close); 1,000 USD: 10 USD):

| account, core fee | window | days | no idle cash | share | 0 < idle cash < minimum |
|---|---|---|---|---|---|
| 85|cex0 | S1 | 2922 | 1250 | 42.8% | 0 |
| 85|cex0 | S2 | 1438 | 569 | 39.6% | 0 |
| 85|cex0 | S3 | 365 | 75 | 20.5% | 0 |
| 85|cex25 | S1 | 2922 | 1205 | 41.2% | 0 |
| 85|cex25 | S2 | 1438 | 518 | 36.0% | 0 |
| 85|cex25 | S3 | 365 | 65 | 17.8% | 0 |
| 1000|cex0 | S1 | 2922 | 1250 | 42.8% | 0 |
| 1000|cex0 | S2 | 1438 | 569 | 39.6% | 0 |
| 1000|cex0 | S3 | 365 | 75 | 20.5% | 0 |
| 1000|cex25 | S1 | 2922 | 1205 | 41.2% | 0 |
| 1000|cex25 | S2 | 1438 | 518 | 36.0% | 0 |
| 1000|cex25 | S3 | 365 | 65 | 17.8% | 0 |

Entries 2014-01-01..2026-12-08 (crash-buy trades / ladder lots bought), registered run -> fix round 1, and the registered run's closed trades / lots that were entered on a day without idle cash:

| sleeve | gate | 85 f0 | 85 f25 | 1000 f0 | 1000 f25 | registered closed entries on zero-cash days (85 f0 / 85 f25) |
|---|---|---|---|---|---|---|
| crashbuy | ungated | 1043 -> 462 | 1043 -> 497 | 1043 -> 462 | 1043 -> 497 | 584 of 1043 / 549 of 1043 |
| crashbuy | A | 933 -> 395 | 933 -> 421 | 933 -> 395 | 933 -> 421 | 541 of 933 / 515 of 933 |
| crashbuy | B | 729 -> 263 | 729 -> 266 | 729 -> 263 | 729 -> 266 | 468 of 729 / 465 of 729 |
| ladder | ungated | 1055 -> 429 | 1054 -> 439 | 1122 -> 536 | 1122 -> 548 | 734 of 1052 / 712 of 1051 |
| ladder | A | 971 -> 363 | 970 -> 368 | 1050 -> 486 | 1050 -> 493 | 704 of 969 / 686 of 968 |
| ladder | B | 900 -> 347 | 899 -> 351 | 941 -> 396 | 941 -> 402 | 649 of 898 / 633 of 897 |

The verifier's note that the 2.6 minimum never binds in B3.3 holds for the crash-buy, whose order is the whole idle cash (no day has 0 < idle cash < minimum, table above; its 85 and 1,000 USD sleeves are identical). It does not hold for the ladder, whose lot is 1/5 of the idle cash: while the sleeve holds at least 1/5 of its budget in cash, a lot at 85 USD is refused when the idle cash is below 5 x the minimum (50 USD, or 5 x 0.00026 BTC x the price when that is larger), which is why the 85 USD ladder bought fewer lots than the 1,000 USD ladder in the registered run (1,055 against 1,122 ungated at 0% + 2 bp) and after the fix (429 against 536).

What changed (descriptive): the ungated ladder's S1 excess at 85 USD and 0% + 2 bp fell from 11.32 to 0.79 %/yr (excess t 3.41 -> 0.19) and its sleeve MaxDD went from -9.8% to -21.1%: most of the registered ladder's excess came from lots bought on days the core was fully invested, which the account could not fund. The ungated crash-buy's S1 excess fell from 53.51 to 27.64 %/yr. The account-level Delta-CVaR of the crash-buy arms is almost unchanged (those trades had account weight 0), while the ladder's account numbers moved more, because a refused lot changes which lots the ladder holds later, on days with idle cash.

**Registered run (superseded by fix round 1; kept for the record).** Same layout, with the minimum-order check skipped on days without idle cash:

| arm | account | fee | window | excess %/yr gated / ungated | excess t gated / ungated | sleeve MaxDD gated / ungated | exposure gated / ungated | account CVaR gated / ungated | account dCVaR (pts) | t | p | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B3.3-crashbuy-A | 85 | f0 | S1 | 49.09 / 53.51 | 2.57 / 2.60 | -26.4 / -26.4 | 0.012 / 0.013 | -7.32 / -7.33 | 0.012 | 1.01 | 0.2550 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f0 | S2 | 5.40 / 7.82 | 2.02 / 2.16 | -4.8 / -10.3 | 0.002 / 0.003 | -4.29 / -4.27 | -0.018 | -0.51 | 0.6988 | excess_ge, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f0 | S3 | 1.00 / 7.92 | 1.04 / 1.62 | 0.0 / -3.2 | 0.000 / 0.002 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2484 | (S3) |
| B3.3-crashbuy-A | 85 | f25 | S1 | -6.29 / -5.82 | -0.64 / -0.53 | -73.1 / -75.7 | 0.012 / 0.013 | -7.28 / -7.29 | 0.017 | 1.00 | 0.2556 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f25 | S2 | -0.58 / -1.97 | -0.31 / -0.69 | -6.3 / -12.5 | 0.002 / 0.003 | -4.04 / -4.05 | 0.015 | 0.48 | 0.2712 | cvar_p, cvar_t |
| B3.3-crashbuy-A | 85 | f25 | S3 | 0.50 / -1.10 | 1.04 / -0.18 | 0.0 / -6.5 | 0.000 / 0.002 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2204 | (S3) |
| B3.3-crashbuy-A | 1000 | f0 | S1 | 49.09 / 53.51 | 2.57 / 2.60 | -26.4 / -26.4 | 0.012 / 0.013 | -7.33 / -7.34 | 0.012 | 1.01 | 0.2548 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f0 | S2 | 5.40 / 7.82 | 2.02 / 2.16 | -4.8 / -10.3 | 0.002 / 0.003 | -4.29 / -4.27 | -0.018 | -0.51 | 0.7058 | excess_ge, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f0 | S3 | 1.00 / 7.92 | 1.04 / 1.62 | 0.0 / -3.2 | 0.000 / 0.002 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2458 | (S3) |
| B3.3-crashbuy-A | 1000 | f25 | S1 | -6.29 / -5.82 | -0.64 / -0.53 | -73.1 / -75.7 | 0.012 / 0.013 | -7.29 / -7.31 | 0.017 | 1.00 | 0.2558 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f25 | S2 | -0.58 / -1.97 | -0.31 / -0.69 | -6.3 / -12.5 | 0.002 / 0.003 | -4.04 / -4.05 | 0.015 | 0.48 | 0.2712 | cvar_p, cvar_t |
| B3.3-crashbuy-A | 1000 | f25 | S3 | 0.50 / -1.10 | 1.04 / -0.18 | 0.0 / -6.5 | 0.000 / 0.002 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2222 | (S3) |
| B3.3-crashbuy-B | 85 | f0 | S1 | 45.80 / 53.51 | 2.66 / 2.60 | -20.0 / -26.4 | 0.008 / 0.013 | -7.30 / -7.33 | 0.023 | 0.54 | 0.2698 | excess_ge, maxdd_30, cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f0 | S2 | 7.05 / 7.82 | 2.97 / 2.16 | -1.3 / -10.3 | 0.001 / 0.003 | -4.26 / -4.27 | 0.007 | 0.23 | 0.3812 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f0 | S3 | 0.00 / 7.92 | 0.00 / 1.62 | 0.0 / -3.2 | 0.000 / 0.002 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2484 | (S3) |
| B3.3-crashbuy-B | 85 | f25 | S1 | 2.27 / -5.82 | 0.31 / -0.53 | -45.5 / -75.7 | 0.008 / 0.013 | -7.18 / -7.29 | 0.116 | 1.84 | 0.0470 | cvar_t |
| B3.3-crashbuy-B | 85 | f25 | S2 | 2.71 / -1.97 | 2.71 / -0.69 | -1.8 / -12.5 | 0.001 / 0.003 | -4.01 / -4.05 | 0.048 | 1.19 | 0.1266 | cvar_p, cvar_t |
| B3.3-crashbuy-B | 85 | f25 | S3 | 0.00 / -1.10 | 0.00 / -0.18 | 0.0 / -6.5 | 0.000 / 0.002 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2204 | (S3) |
| B3.3-crashbuy-B | 1000 | f0 | S1 | 45.80 / 53.51 | 2.66 / 2.60 | -20.0 / -26.4 | 0.008 / 0.013 | -7.32 / -7.34 | 0.026 | 0.64 | 0.2332 | excess_ge, maxdd_30, cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f0 | S2 | 7.05 / 7.82 | 2.97 / 2.16 | -1.3 / -10.3 | 0.001 / 0.003 | -4.26 / -4.27 | 0.007 | 0.23 | 0.3812 | excess_ge, cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f0 | S3 | 0.00 / 7.92 | 0.00 / 1.62 | 0.0 / -3.2 | 0.000 / 0.002 | -4.17 / -4.28 | 0.116 | 1.06 | 0.2458 | (S3) |
| B3.3-crashbuy-B | 1000 | f25 | S1 | 2.27 / -5.82 | 0.31 / -0.53 | -45.5 / -75.7 | 0.008 / 0.013 | -7.19 / -7.31 | 0.118 | 1.87 | 0.0426 | cvar_t |
| B3.3-crashbuy-B | 1000 | f25 | S2 | 2.71 / -1.97 | 2.71 / -0.69 | -1.8 / -12.5 | 0.001 / 0.003 | -4.01 / -4.05 | 0.048 | 1.19 | 0.1266 | cvar_p, cvar_t |
| B3.3-crashbuy-B | 1000 | f25 | S3 | 0.00 / -1.10 | 0.00 / -0.18 | 0.0 / -6.5 | 0.000 / 0.002 | -3.90 / -4.07 | 0.168 | 1.06 | 0.2222 | (S3) |
| B3.3-ladder-A | 85 | f0 | S1 | 10.48 / 11.32 | 3.48 / 3.41 | -10.9 / -9.8 | 0.105 / 0.100 | -7.51 / -7.50 | -0.007 | -3.64 | 0.9988 | excess_ge, maxdd_30, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f0 | S2 | 0.68 / 1.15 | 0.71 / 1.37 | -7.1 / -6.4 | 0.057 / 0.057 | -4.36 / -4.36 | -0.003 | -0.84 | 0.8070 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f0 | S3 | -0.26 / 0.63 | -0.69 / 1.06 | -3.8 / -3.9 | 0.053 / 0.051 | -4.23 / -4.22 | -0.008 | -1.63 | 0.9310 | (S3) |
| B3.3-ladder-A | 85 | f25 | S1 | 6.40 / 7.20 | 2.87 / 2.88 | -14.0 / -12.8 | 0.122 / 0.117 | -7.36 / -7.35 | -0.009 | -4.09 | 1.0000 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f25 | S2 | 0.18 / 0.63 | 0.17 / 0.66 | -9.0 / -8.3 | 0.072 / 0.072 | -4.10 / -4.10 | 0.001 | 0.30 | 0.2590 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-A | 85 | f25 | S3 | -0.32 / 0.35 | -0.69 / 0.66 | -4.8 / -5.3 | 0.067 / 0.065 | -3.98 / -3.98 | -0.005 | -3.12 | 0.9982 | (S3) |
| B3.3-ladder-A | 1000 | f0 | S1 | 10.78 / 11.34 | 2.66 / 2.52 | -15.4 / -14.6 | 0.114 / 0.111 | -7.59 / -7.58 | -0.007 | -2.76 | 0.9918 | excess_ge, maxdd_30, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f0 | S2 | 0.64 / 1.09 | 0.71 / 1.38 | -6.6 / -6.0 | 0.054 / 0.054 | -4.36 / -4.35 | -0.002 | -0.66 | 0.7522 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f0 | S3 | -0.25 / 0.59 | -0.69 / 1.06 | -3.6 / -3.7 | 0.050 / 0.049 | -4.22 / -4.22 | -0.006 | -1.53 | 0.9310 | (S3) |
| B3.3-ladder-A | 1000 | f25 | S1 | 6.50 / 7.04 | 2.04 / 1.99 | -20.1 / -19.3 | 0.135 / 0.131 | -7.45 / -7.44 | -0.009 | -3.24 | 0.9980 | excess_ge, maxdd_30, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f25 | S2 | 0.17 / 0.60 | 0.17 / 0.66 | -8.5 / -7.9 | 0.068 / 0.068 | -4.09 / -4.10 | 0.002 | 0.48 | 0.2314 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-A | 1000 | f25 | S3 | -0.31 / 0.34 | -0.69 / 0.65 | -4.5 / -5.0 | 0.063 / 0.062 | -3.97 / -3.97 | -0.004 | -3.09 | 0.9978 | (S3) |
| B3.3-ladder-B | 85 | f0 | S1 | 9.96 / 11.32 | 2.76 / 3.41 | -10.4 / -9.8 | 0.103 / 0.100 | -7.51 / -7.50 | -0.005 | -1.86 | 0.9480 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f0 | S2 | 0.33 / 1.15 | 0.31 / 1.37 | -7.8 / -6.4 | 0.060 / 0.057 | -4.36 / -4.36 | -0.008 | -1.76 | 0.9406 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f0 | S3 | -0.28 / 0.63 | -0.69 / 1.06 | -4.1 / -3.9 | 0.057 / 0.051 | -4.23 / -4.22 | -0.012 | -1.97 | 0.9610 | (S3) |
| B3.3-ladder-B | 85 | f25 | S1 | 5.98 / 7.20 | 2.41 / 2.88 | -12.3 / -12.8 | 0.120 / 0.117 | -7.35 / -7.35 | 0.006 | 0.43 | 0.2784 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f25 | S2 | -0.17 / 0.63 | -0.14 / 0.66 | -9.8 / -8.3 | 0.076 / 0.072 | -4.11 / -4.10 | -0.005 | -1.16 | 0.8428 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 85 | f25 | S3 | -0.34 / 0.35 | -0.69 / 0.66 | -5.1 / -5.3 | 0.071 / 0.065 | -3.99 / -3.98 | -0.011 | -3.19 | 0.9986 | (S3) |
| B3.3-ladder-B | 1000 | f0 | S1 | 9.20 / 11.34 | 2.17 / 2.52 | -18.8 / -14.6 | 0.120 / 0.111 | -7.58 / -7.58 | -0.005 | -0.28 | 0.5540 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f0 | S2 | 0.32 / 1.09 | 0.31 / 1.38 | -7.5 / -6.0 | 0.058 / 0.054 | -4.36 / -4.35 | -0.008 | -1.90 | 0.9552 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f0 | S3 | -0.27 / 0.59 | -0.69 / 1.06 | -3.9 / -3.7 | 0.055 / 0.049 | -4.23 / -4.22 | -0.012 | -2.03 | 0.9676 | (S3) |
| B3.3-ladder-B | 1000 | f25 | S1 | 5.01 / 7.04 | 1.57 / 1.99 | -20.8 / -19.3 | 0.140 / 0.131 | -7.43 / -7.44 | 0.011 | 0.49 | 0.2778 | excess_ge, maxdd_30, excess_t_ge, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f25 | S2 | -0.16 / 0.60 | -0.14 / 0.66 | -9.4 / -7.9 | 0.073 / 0.068 | -4.10 / -4.10 | -0.006 | -1.53 | 0.9256 | excess_ge, maxdd_30, excess_t_ge, cvar_better, cvar_p, cvar_t |
| B3.3-ladder-B | 1000 | f25 | S3 | -0.33 / 0.34 | -0.69 / 0.65 | -4.9 / -5.0 | 0.069 / 0.062 | -3.98 / -3.97 | -0.012 | -3.20 | 0.9986 | (S3) |

## B3.4 sizing_risk_drawdown-H6: sleeve risk controls

Sleeve-level daily P&L (fraction of the sleeve), each window a separate run from flat (D-B3-4). CVaR cut = (CVaR arm - CVaR no stop) / |CVaR no stop| (bar >= 20%, with dCVaR p < 0.05 and t >= 3.8); P&L non-inferiority: the fixed-b 95% lower bound of mean(arm - no stop) >= -0.1 |mean(no stop)|.

Runs test (one-sided, fewer runs = clustered losses) on the no-stop trades, S1 + S2; the cooldown runs only where p < 0.10. The two-sided p is printed beside it (fix round 1, finding 4):

| venue | cell | trades | losses | runs | expected | z | p (one-sided) | p (two-sided) | lag-1 autocorrelation | cooldown run | same decision two-sided |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bitstamp | f0|crashbuy | 1025 | 136 | 223 | 236.9 | -1.89 | 0.0293 | 0.0586 | 0.059 | yes | yes |
| bitstamp | f0|ladder | 1134 | 0 | None | n/a | n/a | 1.0000 | 1.0000 | n/a | no | yes |
| bitstamp | f25|crashbuy | 1025 | 147 | 233 | 252.8 | -2.53 | 0.0058 | 0.0116 | 0.079 | yes | yes |
| bitstamp | f25|ladder | 1134 | 0 | None | n/a | n/a | 1.0000 | 1.0000 | n/a | no | yes |
| binance | f0|crashbuy | 798 | 90 | 167 | 160.7 | 1.12 | 0.8681 | 0.2639 | -0.040 | no | yes |
| binance | f0|ladder | 872 | 0 | None | n/a | n/a | 1.0000 | 1.0000 | n/a | no | yes |
| binance | f25|crashbuy | 798 | 93 | 167 | 165.3 | 0.29 | 0.6137 | 0.7726 | -0.010 | no | yes |
| binance | f25|ladder | 872 | 0 | None | n/a | n/a | 1.0000 | 1.0000 | n/a | no | yes |

The PREREG does not say whether the runs test is one- or two-sided; the one-sided test (clustered losses, the cooldown's premise) was fixed before the run (D-B3-4). The two-sided p gives the same run / not-run decision in every cell (finding 4).

**Re-entry after a delayed stop (fix round 1, finding 2; disclosed in D-B3-4, no rerun).** A stopped ladder lot becomes free and buys again the next minute if the price is still below its level, as a timed-out lot does in the frozen simulator. So the stopped ladder trades over and over: on Bitstamp S1 at 0% + 2 bp it closes 2,979 lots against 979 without the stop, of which only 366 are stops; most extra closes are +2% target sells of re-bought lots (the verifier's independent ladder simulation matches b34_sleeve_daily.csv to about 3e-11). This re-entry drives the 0.25% S1 cell (CVaR cut -103.6%). It decides nothing: the pass needs both sleeves, and the crash-buy delayed-stop cells fail on their own (CVaR cut -4.4% in S1 and +0.7% in S2 at 0% + 2 bp, against a 20% bar). The PREREG states no re-entry rule after a stop; a later PREREG should.

**Bars, windows and the family loss (fix round 1, finding 3; disclosed, no change).** B3.4 ran on 1-minute Bitstamp bars, not the 5-minute bars the entry names, because the frozen L.6 rules are minute rules and L.11's power worlds used minutes; each window was run separately from flat; and B3.4's family loss d_t is sleeve-level, while 2.8 defines d_t on the account (B3.4 names no account). All three are deviations from the letter (D-B3-4, D-B3-5). The verdicts hold either way: dd_stop fails P&L non-inferiority in every cell by a wide margin (the stop fires in the first weeks of each window), the cooldown's CVaR cut on the crash-buy is 5.6% / 7.5% against a 20% bar, and the delayed stop fails as above.

**Bitstamp** (primary):

| arm | sleeve | fee | window | mean P&L x1e4 arm / no stop | CVaR 5% arm / no stop (%) | CVaR cut | dCVaR t | p | NI lower bound x1e4 / margin x1e4 | worst DD arm / no stop (%) | trades arm / no stop | stops | dd stop day | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| delayed_stop | crashbuy | f0 | S1 | 14.503 / 14.947 | -1.814 / -1.738 | -4.4% | -0.88 | 0.8138 | -1.298 / -1.495 | -29.0 / -26.4 | 961 / 948 | 9 | - | cut_20, cvar_p, cvar_t |
| delayed_stop | crashbuy | f0 | S2 | 2.179 / 2.167 | -0.329 / -0.332 | 0.7% | 1.00 | 0.2380 | -0.009 / -0.217 | -10.1 / -10.3 | 78 / 77 | 1 | - | cut_20, cvar_p, cvar_t |
| delayed_stop | crashbuy | f0 | S3 | 2.142 / 2.142 | -0.167 / -0.167 | 0.0% | n/a | 1.0000 | 0.000 / -0.214 | -3.2 / -3.2 | 18 / 18 | 0 | - | (S3) |
| delayed_stop | crashbuy | f25 | S1 | -1.973 / -1.309 | -2.624 / -2.492 | -5.3% | -1.28 | 0.8858 | -1.552 / -0.131 | -80.5 / -75.7 | 961 / 948 | 9 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | crashbuy | f25 | S2 | -0.537 / -0.514 | -0.479 / -0.475 | -0.9% | -1.00 | 0.9210 | -0.062 / -0.051 | -12.8 / -12.5 | 78 / 77 | 1 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | crashbuy | f25 | S3 | -0.328 / -0.328 | -0.350 / -0.350 | 0.0% | n/a | 1.0000 | 0.000 / -0.033 | -6.5 / -6.5 | 18 / 18 | 0 | - | (S3) |
| delayed_stop | ladder | f0 | S1 | 5.169 / 5.561 | -1.259 / -1.261 | 0.1% | 0.03 | 0.4814 | -2.092 / -0.556 | -14.5 / -14.6 | 2979 / 979 | 366 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f0 | S2 | 1.919 / 3.357 | -1.510 / -2.161 | 30.1% | 4.02 | <0.0001 | -5.145 / -0.336 | -19.9 / -29.8 | 594 / 155 | 121 | - | pnl_ni |
| delayed_stop | ladder | f0 | S3 | -1.111 / -2.743 | -1.970 / -2.178 | 9.6% | 1.19 | 0.1466 | -3.661 / -0.274 | -14.4 / -21.7 | 136 / 23 | 33 | - | (S3) |
| delayed_stop | ladder | f25 | S1 | 1.743 / 4.828 | -3.164 / -1.554 | -103.6% | -6.56 | 1.0000 | -5.542 / -0.483 | -59.1 / -19.3 | 2965 / 979 | 365 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f25 | S2 | -2.544 / 2.632 | -2.285 / -2.274 | -0.5% | -0.06 | 0.5264 | -8.454 / -0.263 | -38.8 / -31.7 | 587 / 155 | 121 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f25 | S3 | -5.436 / -3.480 | -2.435 / -2.273 | -7.1% | -0.63 | 0.7524 | -6.311 / -0.348 | -25.2 / -22.8 | 136 / 23 | 33 | - | (S3) |
| cooldown | crashbuy | f0 | S1 | 14.039 / 14.947 | -1.642 / -1.738 | 5.6% | 0.94 | 0.1768 | -2.184 / -1.495 | -22.4 / -26.4 | 874 / 948 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| cooldown | crashbuy | f0 | S2 | 2.167 / 2.167 | -0.332 / -0.332 | 0.0% | n/a | 1.0000 | 0.000 / -0.217 | -10.3 / -10.3 | 77 / 77 | 0 | - | cut_20, cvar_p, cvar_t |
| cooldown | crashbuy | f0 | S3 | 2.142 / 2.142 | -0.167 / -0.167 | 0.0% | n/a | 1.0000 | 0.000 / -0.214 | -3.2 / -3.2 | 18 / 18 | 0 | - | (S3) |
| cooldown | crashbuy | f25 | S1 | -0.949 / -1.309 | -2.306 / -2.492 | 7.5% | 1.34 | 0.1010 | -0.744 / -0.131 | -72.6 / -75.7 | 874 / 948 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| cooldown | crashbuy | f25 | S2 | -0.514 / -0.514 | -0.475 / -0.475 | 0.0% | n/a | 1.0000 | 0.000 / -0.051 | -12.5 / -12.5 | 77 / 77 | 0 | - | cut_20, cvar_p, cvar_t |
| cooldown | crashbuy | f25 | S3 | -0.328 / -0.328 | -0.350 / -0.350 | 0.0% | n/a | 1.0000 | 0.000 / -0.033 | -6.5 / -6.5 | 18 / 18 | 0 | - | (S3) |
| dd_stop | crashbuy | f0 | S1 | 0.850 / 14.947 | -0.021 / -1.738 | 98.8% | 5.12 | <0.0001 | -24.053 / -1.495 | -3.2 / -26.4 | 31 / 948 | 0 | 2014-02-10 | pnl_ni |
| dd_stop | crashbuy | f0 | S2 | 0.682 / 2.167 | -0.142 / -0.332 | 57.3% | 2.05 | 0.0312 | -2.915 / -0.217 | -4.3 / -10.3 | 31 / 77 | 0 | 2022-09-13 | cvar_t, pnl_ni |
| dd_stop | crashbuy | f0 | S3 | 1.752 / 2.142 | -0.242 / -0.167 | -44.8% | -0.94 | 0.9022 | -1.150 / -0.214 | -4.6 / -3.2 | 12 / 18 | 0 | 2026-12-03 | (S3) |
| dd_stop | crashbuy | f25 | S1 | 0.317 / -1.309 | -0.032 / -2.492 | 98.7% | 5.58 | <0.0001 | -3.717 / -0.131 | -4.6 / -75.7 | 31 / 948 | 0 | 2014-02-10 | pnl_ni |
| dd_stop | crashbuy | f25 | S2 | -0.320 / -0.514 | -0.064 / -0.475 | 86.5% | 2.96 | 0.0030 | -1.214 / -0.051 | -4.6 / -12.5 | 4 / 77 | 0 | 2022-01-21 | cvar_t, pnl_ni |
| dd_stop | crashbuy | f25 | S3 | 0.103 / -0.328 | -0.267 / -0.350 | 23.7% | 0.92 | 0.2756 | -0.479 / -0.033 | -5.1 / -6.5 | 12 / 18 | 0 | 2026-12-03 | (S3) |
| dd_stop | ladder | f0 | S1 | -0.111 / 5.561 | -0.032 / -1.261 | 97.5% | 9.56 | <0.0001 | -8.452 / -0.556 | -4.7 / -14.6 | 12 / 979 | 0 | 2014-01-07 | pnl_ni |
| dd_stop | ladder | f0 | S2 | -0.302 / 3.357 | -0.073 / -2.161 | 96.6% | 7.40 | <0.0001 | -8.023 / -0.336 | -4.7 / -29.8 | 5 / 155 | 0 | 2022-01-10 | pnl_ni |
| dd_stop | ladder | f0 | S3 | -0.934 / -2.743 | -0.417 / -2.178 | 80.8% | 3.05 | 0.0042 | -6.717 / -0.274 | -4.9 / -21.7 | 6 / 23 | 0 | 2026-01-31 | (S3) |
| dd_stop | ladder | f25 | S1 | -0.152 / 4.828 | -0.037 / -1.554 | 97.6% | 9.83 | <0.0001 | -7.378 / -0.483 | -5.5 / -19.3 | 12 / 979 | 0 | 2014-01-07 | pnl_ni |
| dd_stop | ladder | f25 | S2 | -0.324 / 2.632 | -0.069 / -2.274 | 97.0% | 7.46 | <0.0001 | -7.514 / -0.263 | -4.9 / -31.7 | 5 / 155 | 0 | 2022-01-07 | pnl_ni |
| dd_stop | ladder | f25 | S3 | -1.099 / -3.480 | -0.429 / -2.273 | 81.1% | 2.96 | 0.0060 | -6.586 / -0.348 | -5.1 / -22.8 | 6 / 23 | 0 | 2026-01-31 | (S3) |
| inventory cap (benchmark, report) | ladder | f0 | S1 | 4.193 / 5.561 | -1.695 / -1.261 | -34.5% | -8.11 | 1.0000 | -2.894 / -0.556 | -18.9 / -14.6 | 571 / 979 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f0 | S2 | 2.769 / 3.357 | -2.210 / -2.161 | -2.2% | -0.54 | 0.6706 | -1.593 / -0.336 | -34.6 / -29.8 | 124 / 155 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f0 | S3 | -4.212 / -2.743 | -2.170 / -2.178 | 0.4% | 0.11 | 0.4022 | -3.434 / -0.274 | -21.1 / -21.7 | 12 / 23 | 0 | - | (S3) |
| inventory cap (benchmark, report) | ladder | f25 | S1 | 3.559 / 4.828 | -1.949 / -1.554 | -25.4% | -7.20 | 1.0000 | -2.556 / -0.483 | -21.2 / -19.3 | 571 / 979 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f25 | S2 | 2.128 / 2.632 | -2.267 / -2.274 | 0.3% | 0.07 | 0.4226 | -1.332 / -0.263 | -35.2 / -31.7 | 124 / 155 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f25 | S3 | -4.634 / -3.480 | -2.206 / -2.273 | 3.0% | 0.78 | 0.2482 | -2.729 / -0.348 | -21.6 / -22.8 | 12 / 23 | 0 | - | (S3) |

**Binance** (second venue, reported, no pass weight; windows 2017-08-17..2021-12-31, S2, S3 to 2026-11-30):

| arm | sleeve | fee | window | mean P&L x1e4 arm / no stop | CVaR 5% arm / no stop (%) | CVaR cut | dCVaR t | p | NI lower bound x1e4 / margin x1e4 | worst DD arm / no stop (%) | trades arm / no stop | stops | dd stop day | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| delayed_stop | crashbuy | f0 | S1 | 24.010 / 23.828 | -1.769 / -1.806 | 2.0% | 0.48 | 0.2392 | -0.524 / -2.383 | -19.0 / -23.6 | 721 / 708 | 4 | - | cut_20, cvar_p, cvar_t |
| delayed_stop | crashbuy | f0 | S2 | 3.272 / 3.191 | -0.318 / -0.334 | 4.8% | 1.00 | 0.2666 | -0.062 / -0.319 | -8.1 / -9.2 | 92 / 90 | 1 | - | cut_20, cvar_p, cvar_t |
| delayed_stop | crashbuy | f0 | S3 | 3.081 / 3.081 | 0.000 / 0.000 | 0.0% | n/a | 1.0000 | 0.000 / -0.308 | 0.0 / 0.0 | 11 / 11 | 0 | - | (S3) |
| delayed_stop | crashbuy | f25 | S1 | 1.387 / 1.611 | -2.747 / -2.702 | -1.7% | -1.45 | 0.9106 | -0.479 / -0.161 | -53.1 / -51.3 | 721 / 708 | 4 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | crashbuy | f25 | S2 | 0.064 / 0.054 | -0.461 / -0.463 | 0.5% | 1.00 | 0.2698 | -0.008 / -0.005 | -13.1 / -13.3 | 92 / 90 | 1 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | crashbuy | f25 | S3 | 1.529 / 1.529 | 0.000 / 0.000 | 0.0% | n/a | 1.0000 | 0.000 / -0.153 | 0.0 / 0.0 | 11 / 11 | 0 | - | (S3) |
| delayed_stop | ladder | f0 | S1 | 8.328 / 8.432 | -1.223 / -1.332 | 8.2% | 1.30 | 0.1070 | -2.144 / -0.843 | -18.3 / -11.7 | 1969 / 706 | 206 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f0 | S2 | 2.091 / 3.553 | -1.558 / -2.138 | 27.1% | 3.61 | 0.0002 | -4.911 / -0.355 | -20.0 / -30.4 | 598 / 166 | 120 | - | cvar_t, pnl_ni |
| delayed_stop | ladder | f0 | S3 | 0.340 / -1.423 | -1.471 / -1.664 | 11.6% | 0.99 | 0.1892 | -3.440 / -0.142 | -12.9 / -11.8 | 103 / 14 | 25 | - | (S3) |
| delayed_stop | ladder | f25 | S1 | 3.841 / 7.148 | -2.466 / -1.662 | -48.4% | -3.59 | 0.9990 | -6.156 / -0.715 | -49.6 / -14.7 | 1969 / 706 | 206 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f25 | S2 | -2.435 / 2.794 | -2.386 / -2.250 | -6.1% | -0.65 | 0.7428 | -8.549 / -0.279 | -42.5 / -32.1 | 585 / 166 | 120 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| delayed_stop | ladder | f25 | S3 | -2.666 / -1.867 | -1.705 / -1.703 | -0.1% | -0.01 | 0.5294 | -5.292 / -0.187 | -14.5 / -12.4 | 103 / 14 | 25 | - | (S3) |
| dd_stop | crashbuy | f0 | S1 | -0.053 / 23.828 | -0.036 / -1.806 | 98.0% | 4.43 | <0.0001 | -43.905 / -2.383 | -2.8 / -23.6 | 5 / 708 | 0 | 2017-08-22 | pnl_ni |
| dd_stop | crashbuy | f0 | S2 | -0.134 / 3.191 | -0.082 / -0.334 | 75.4% | 2.58 | 0.0088 | -5.268 / -0.319 | -4.9 / -9.2 | 10 / 90 | 0 | 2022-05-05 | cvar_t, pnl_ni |
| dd_stop | crashbuy | f0 | S3 | 3.081 / 3.081 | 0.000 / 0.000 | 0.0% | n/a | 1.0000 | 0.000 / -0.308 | 0.0 / 0.0 | 11 / 11 | 0 | - | (S3) |
| dd_stop | crashbuy | f25 | S1 | -0.209 / 1.611 | -0.054 / -2.702 | 98.0% | 4.80 | <0.0001 | -9.758 / -0.161 | -4.3 / -51.3 | 5 / 708 | 0 | 2017-08-22 | pnl_ni |
| dd_stop | crashbuy | f25 | S2 | -0.247 / 0.054 | -0.077 / -0.463 | 83.4% | 3.01 | 0.0028 | -1.561 / -0.005 | -5.0 / -13.3 | 8 / 90 | 0 | 2022-02-24 | cvar_t, pnl_ni |
| dd_stop | crashbuy | f25 | S3 | 1.529 / 1.529 | 0.000 / 0.000 | 0.0% | n/a | 1.0000 | 0.000 / -0.153 | 0.0 / 0.0 | 11 / 11 | 0 | - | (S3) |
| dd_stop | ladder | f0 | S1 | 0.002 / 8.432 | -0.049 / -1.332 | 96.3% | 6.49 | <0.0001 | -16.289 / -0.843 | -3.9 / -11.7 | 22 / 706 | 0 | 2017-08-22 | pnl_ni |
| dd_stop | ladder | f0 | S2 | -0.297 / 3.553 | -0.066 / -2.138 | 96.9% | 7.16 | <0.0001 | -8.283 / -0.355 | -4.6 / -30.4 | 5 / 166 | 0 | 2022-01-08 | pnl_ni |
| dd_stop | ladder | f0 | S3 | -1.066 / -1.423 | -0.439 / -1.664 | 73.6% | 4.03 | 0.0002 | -6.884 / -0.142 | -4.9 / -11.8 | 5 / 14 | 0 | 2026-01-31 | (S3) |
| dd_stop | ladder | f25 | S1 | -0.135 / 7.148 | -0.062 / -1.662 | 96.3% | 6.75 | <0.0001 | -13.860 / -0.715 | -4.9 / -14.7 | 22 / 706 | 0 | 2017-08-22 | pnl_ni |
| dd_stop | ladder | f25 | S2 | -0.325 / 2.794 | -0.069 / -2.250 | 96.9% | 7.26 | <0.0001 | -7.733 / -0.279 | -4.9 / -32.1 | 5 / 166 | 0 | 2022-01-08 | pnl_ni |
| dd_stop | ladder | f25 | S3 | -1.205 / -1.867 | -0.450 / -1.703 | 73.6% | 4.02 | 0.0002 | -6.764 / -0.187 | -5.1 / -12.4 | 5 / 14 | 0 | 2026-01-31 | (S3) |
| inventory cap (benchmark, report) | ladder | f0 | S1 | 5.686 / 8.432 | -1.946 / -1.332 | -46.1% | -4.44 | 1.0000 | -6.715 / -0.843 | -20.2 / -11.7 | 369 / 706 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f0 | S2 | 2.809 / 3.553 | -2.207 / -2.138 | -3.2% | -0.72 | 0.7562 | -1.798 / -0.355 | -34.9 / -30.4 | 126 / 166 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f0 | S3 | -1.922 / -1.423 | -1.702 / -1.664 | -2.3% | -2.12 | 0.9656 | -1.365 / -0.142 | -12.1 / -11.8 | 10 / 14 | 0 | - | (S3) |
| inventory cap (benchmark, report) | ladder | f25 | S1 | 4.676 / 7.148 | -2.243 / -1.662 | -35.0% | -4.32 | 0.9998 | -6.023 / -0.715 | -24.3 / -14.7 | 369 / 706 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f25 | S2 | 2.161 / 2.794 | -2.259 / -2.250 | -0.4% | -0.08 | 0.4752 | -1.507 / -0.279 | -35.5 / -32.1 | 126 / 166 | 0 | - | cut_20, cvar_p, cvar_t, pnl_ni |
| inventory cap (benchmark, report) | ladder | f25 | S3 | -2.250 / -1.867 | -1.722 / -1.703 | -1.1% | -1.31 | 0.9384 | -1.050 / -0.187 | -12.5 / -12.4 | 10 / 14 | 0 | - | (S3) |

## Family tests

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

## S3 (kill-only) and contamination

S3 = 2025-12-09..2026-12-08 is in-sample for every question (opened more than 10 times); B3 read it and counted one vault_open in the registered run and one more in fix round 1 (B3.3's S3 numbers were recomputed). Every S3 number above is kill-only and is printed beside the contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise. The S3 kill applies only to arms whose S1 and S2 rules were met; no B3 arm reached it.

## Consequences (2.12)

- **B3.1 (all four gate arms failed):** v7z remains the reference; the Amber/Red gate on range-bid buys is recorded [N]. No shadow family v7g is created, so D5b has no B3 family to plan.
- **B3.2-M0 failed; B3.2-Mstar not run:** the core partial cut on Red is recorded [N]; no variant is retried in V0.11.
- **B3.3 (all four arms failed, in the registered run and in fix round 1):** recorded; no gate is added to the sleeves' shadow configuration.
- **B3.4 (all three arms failed):** recorded; no control is added to the sleeves' shadow configuration or to the V0.11 money-rule candidate list.
- No result of B3 creates a shadow family, a weight-0 source, a guard default or an owner proposal.

## Observations (descriptive; they decide nothing)

- B3.1 G1 lowered tail risk against V7ns in both windows (Delta-CVaR +0.730 pts in S1, +0.231 in S2) but below the t >= 3.8 hurdle, at a CAGR cost of 2.3 points in S1 and 3.3 in S2 (the non-inferiority margin is 1 point), and v7z, which drops the range bid altogether, had a better (less negative) CVaR than every gate arm in S1 and S2.
- B3.1 in S3: G1's S3 CAGR is about 19 points below V7ns's almost entirely because of 2026-02-05/06: V7ns's range bid filled near the crash low on 02-05 and gained 14.8% on 02-06, while the paused arm stayed out. S3 is kill-only and no arm reached it.
- B3.2: M0 was Red for P(F30) on 18 scored origins in S1' and 1 in S2; S2's precision of 1.000 rests on that single origin, after which V7ns was not long, so the cut never acted in S2: the arm's S2 returns equal V7ns's to rounding (Delta-CVaR 0, its t and p are noise; fix round 1).
- B3.4 ladder: the frozen ladder buys lots of a fixed 1/5 of its starting budget, so a ladder whose equity has fallen carries more exposure relative to its equity. The delayed stop at 0.25% sells and re-buys lots (2,965 trades against 979 in S1), its equity stays near 1.0 instead of growing to about 3.8, and on 2020-03-12 it lost 34.7% of its equity against 8.8% without the stop; this is why its S1 CVaR is about twice the no-stop CVaR at 0.25% while it is unchanged at 0%.
- B3.4 drawdown stop: in every window the 5% stop fired early (S1: crash-buy 2014-02-10, ladder 2014-01-07; S2: January 2022 for three of the four cells, the crash-buy at 0% + 2 bp on 2022-09-13), after which the sleeve was flat for the rest of the window; its large CVaR cut is the CVaR of an idle sleeve, and it fails the P&L non-inferiority bound in every cell.
- B3.3 after fix round 1: refusing entries on days without idle cash removed 626 of 1055 ungated ladder lots and 581 of 1043 ungated crash-buy trades at 85 USD, 0% + 2 bp, and with them most of the ladder's measured excess (see the B3.3 section): the sleeves' registered sleeve-level edge leaned on trades placed while the core held no cash. Gate B (200-day mean) still cuts the crash-buy's sleeve drawdown most (S1 sleeve MaxDD -8.0% against -22.3% ungated at 0% + 2 bp) but at a lower excess at 0% + 2 bp, and no B3.3 arm comes near the account t >= 3.8.
- PBO over B3's 22 F-SLEEVE cells is 0.000 (fix round 1; registered 0.000) because the drawdown-stop cells (a stopped sleeve has no downside, so d_t >= 0 on every day) are the in-sample best and stay best out of sample; it decides nothing here, since no arm met its own conditions.
- B3.4 cooldown: the crash-buy's win/loss sequence on Bitstamp is clustered (one-sided runs-test p 0.029 at 0% + 2 bp, 0.006 at 0.25%), so the cooldown ran there; it changed the crash-buy's S1 CVaR by 5.6% / 7.5% (far from the 20% bar) and not at all in S2. On Binance the same test shows no clustering. The no-stop ladder never closes a losing lot, so the cooldown cannot act on it and was not run.

## Deviations and interpretations (2.14)

- **D-B3-1 B3.1 configuration and path.** The pass is decided on 85 USD cex0 (2.6: 85 USD primary, 0% measured fee); 85 USD cex25 and 1,000 USD at both fees are reported. One engine path per configuration from 2014-01-01 (the entry's data line), so at 85 USD the account has grown far above 85 USD by S2 and the price-dependent minimum rarely binds there (as the L.5 benchmarks, D-L18). The gate cannot add range-bid orders; the arm's ledger rows are compared with V7ns's and the cex25 condition would be added if the arm traded more (2.6).
- **D-B3-2 B3.2 reading.** 'Walk-forward from 2018' is read as arm and benchmarks starting at 2018-01-01 with 85 USD; precision (i) is the share of Red origins whose next day (the day the cut is in force) is an F30 crash-window day in the crash note's break-even definition (from which p* = 0.48 and the 0.33 base were computed), on origins up to window end - 30 days (2.3); the share of Red origins with F30_t = 1 is printed beside it. The precision condition is required in S1' and S2 (stricter reading).
- **D-B3-3 B3.3 account construction.** No entry fixes how a sleeve sits in the account. The sleeve trades the V7ns path's idle cash: account return = V7ns return + (cash / value at the previous close) x sleeve return, i.e. the sleeve is re-sized to the idle cash each day and does not compete with the core's or the range bid's orders (an approximation; the core path itself is unchanged). The minimum order of 2.6 is checked against the previous day's idle USD (crash-buy: the whole idle cash; ladder: the lot's 1/5 share); since fix round 1 a day without idle USD (or without a previous close, the first day) means no new sleeve entry, as the account could not fund it (the registered run skipped the check on such days: D-B3-9). Sleeve-level metrics (excess, sleeve MaxDD, exposure) are therefore those of a sleeve that enters only when the account has idle cash; between entries it is still re-sized daily to the idle cash at account level (weight 0 on days without cash). Gate A reads V7ns's daily target (days.target > 0, decided at the day's first bar from the previous close); gate B the previous engine close against its 200-day mean. The 'max drawdown' condition is applied to the sleeve's own cumulated daily returns (the metric list names sleeve excess, max drawdown and, separately, account CVaR). The pass is decided at 85 USD (primary); 1,000 USD is reported.
- **D-B3-4 B3.4 minutes, windows, stop definitions (deviation from the letter).** The entry names 'Bitstamp 5-minute bars' and 'sleeve rules frozen (L.6)'; the L.6 rules are minute rules, so every B3.4 sleeve runs on Bitstamp 1-minute bars (as L.11's power worlds), a deviation from the 5-minute bars of the entry. Each window is a separate run from flat, a choice the entry does not make (the drawdown stop's no-auto-restart acts within a window). The delayed stop's sigma-hat is the BTC daily sigma-hat of 2.5 (EWMA before 2017-12-31, har5_cal_bc after) in force at entry, as a fraction of the position; a stopped ladder lot is free to re-buy (the next minute, if the price is still below its level), as a timed-out lot in the frozen simulator; the PREREG states no re-entry rule after a stop, and this choice makes the stopped ladder trade over and over (Bitstamp S1, 0% + 2 bp: 2,979 closed lots against 979 without the stop, 366 of them stops; fix round 1, finding 2); a later PREREG should state the rule. The cooldown's runs test is one-sided (clustered losses) per sleeve x fee cell on the S1 + S2 no-stop trades; the no-stop ladder only exits at its +2% target, so it has no losing trade and cannot show clustering (p = 1). The inventory-cap benchmark, which the PREREG names without a size, is fixed at 3 of the ladder's 5 lots (report only; the crash-buy holds one position at a time, so its cap is the no-stop rule). The CVaR-cut condition follows L.11's operationalization (point cut >= 20% plus p < 0.05 and t >= 3.8 on Delta-CVaR against 0). Binance BTCUSDT minutes are reported as the second venue without pass weight.
- **D-B3-5 Partial families.** F-SLEEVE has 16 planned arms; B4.2 and B8.2's guard run later. As in D-B7-7, an arm's family condition is 'met' only if Bonferroni over the 16 planned arms is < 0.05 (an upper bound of the final Holm p) and the SPA gate over B3's cells is < 0.10, 'not met' if Holm among B3's own arms is >= 0.05 (a lower bound), else 'pending'. An arm's p is the largest p of the cells its pass needs (intersection-union: windows, fees, sleeves). SPA, StepM and PBO run over B3's member cells only; B3.4's d_t is sleeve-level (the sleeve's daily P&L as a fraction of the sleeve), a deviation from 2.8, which defines d_t on the account return: B3.4 names no account (fix round 1, finding 3); PBO therefore mixes account-level (B3.1, B3.3) and sleeve-level (B3.4) cells, which share the family's one loss form d_t. F-RISK has only B3.2-M0 here: its PBO needs 4 arms and is pending B4. DSR N = max(the planned count, F-SLEEVE 27 / F-RISK 77, the register's count + BACKFILL), var_sr = the variance of the per-day Sharpe ratios of B3's member cells in S2 (floored at 1/n); every required cell needs DSR >= 0.95.
- **D-B3-6 Models.** M0 and M* are built with B1's own functions and asserted equal to B1's published panel; the base rate counts every registry origin from 2011-08-18 whose 7- or 30-day horizon had closed (label closure, 2.3); a day without a probability or base rate is not gated. The models were built and hashed (out/m0.sha256, out/mstar.sha256) after the batch's infrastructure key was registered and before any arm was registered or run.
- **D-B3-7 Development.** The simulators and statistics were developed on synthetic minutes and synthetic engine paths with throw-away registers (2.13). On real data only neutral-hook runs were made before the registered run: the hooked engine with an all-green mask and with a unit target multiplier reproduced the L.5 V7ns benchmark exactly (max relative difference 0), an all-red mask reproduced v7z exactly, the generalized sleeve simulators reproduced lib_engine's sim_tp and sim_ladder exactly with every option neutral, and the model inputs reproduced out/B1/btc_layer0_flags.csv exactly; no arm outcome was computed or printed before the run.
- **D-B3-8 Post-run checks (no change, no rerun).** After the registered run two surprising cells were inspected for a simulator bug before this report was written: the 0.25% ladder delayed stop (S1 CVaR about twice the no-stop CVaR) and G1's S3 CAGR gap. Both are explained by the data and the frozen rules (the fixed 1/5-of-budget ladder lot; the 2026-02-05/06 range-bid fill and bounce; see Observations). Nothing was changed and nothing was rerun for them (the fix round, D-B3-9, came from the verifier's finding 1). The batch downloaded nothing (every input is on disk).
- **D-B3-9 Fix round 1: B3.3 zero idle cash (a bug that changes results; 2.14).** In the registered simulators the minimum-order test was 'capu > 0 and capu < minimum', so a day with 0 idle USD on the V7ns path skipped the test and the sleeve entered (finding 1). Fix: such days (and the first day, without a previous close) are passed to the unchanged simulators as 1e-300 USD, so the registered test refuses the entry; positive idle cash is passed unchanged and every minute of 2014-01-01..2026-12-08 was asserted to map to a V7ns day. All four B3.3 arms and their ungated benchmarks were rerun with the registered code path and seeds (b3_sleeves.run_b33) as 4 counted F-SLEEVE variant trials, registered before anything was computed; the F-SLEEVE family tests and every verdict were recomputed from the fixed cells; B3.3's S3 numbers were recomputed, so one more vault_open was counted. B3.1, B3.2, B3.4, F-RISK and the unfixed B3.3 were recomputed by the same code path and compared with B3.json leaf by leaf (0 differences); the registered F-SLEEVE tests reproduce except DSR, whose N rose from 27 to 30 with the register count. The first attempt of the fix run stopped at the fix script's own model-hash check before computing any arm (the check compared None with the registered hashes, because b3_sleeves.freeze_models(write=False) returns no hash; the models were identical); the check was corrected and the run repeated under new keys. The aborted attempt's 4 registrations stay counted (they raise N; b3_fix1_aborted.py marks them archived). The fixed numbers supersede the registered B3.3 numbers, which are kept in the B3.3 section.
- **D-B3-10 Runs test sidedness.** The PREREG does not say whether the cooldown's runs test is one- or two-sided; the one-sided test (fewer runs than independence implies: clustered losses, the cooldown's premise) was fixed before the run. The two-sided p is printed beside it and gives the same run / not-run decision in every cell (finding 4).
- **D-B3-11 B3.2 against v7z.** 2.5 says every F-RISK arm is 'also run on and reported against v7z'. B3.2 uses the reading 'reported against v7z': the V7ns-based arm is compared with v7z; the cut is not also applied on the v7z engine. Not rerun, because B3.2-M0 fails precision in S1' (a model property independent of the engine). B4 should state which reading it uses (finding 6).
- **D-B3-12 Rounding noise.** A Delta-CVaR with |est| < 1e-12 (fraction units) is treated as exactly 0 and its t and p as floating-point noise (they come from a studentized difference of about 1e-17): B3.2 in S2 and S3 at both fees (the arm's returns equal V7ns's within 4.4e-16 on every day) and B3.1 G2-M0 and G2-M* in S3. Such cells are marked 'noise'; the registered numbers and condition flags are kept beside the reading (finding 5). No verdict depends on it.

## Trial records (2.9)

72 lines appended to out/trials.jsonl by this batch (51 by the registered run, 21 by fix round 1: 4 variant registrations of the aborted first attempt and their 'archived' lines, 4 variant registrations of the fix run with their 'ran' and 'failed' lines, one vault_open), written through trials.Trials as research_V0.06/r_v006.py::count_vault:

| kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| research | infrastructure | batch B3: frozen crash models M0 and M* (Layer 0, flags, base rates, states; not a hypothe | registered |  |  | 339889d60b511b7a | infrastructure of batch B3 (D-L7 convention) |
| variant | F-SLEEVE | M* composition choice 1 of 9: B1.1 F3+F4 layer (B1.1-F3F4) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|0 | M* composition: excluded (B1.1-F3F4 failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 2 of 9: F4b (B1.1-F4b) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|1 | M* composition: excluded (B1.1-F4b failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 3 of 9: IV bottom-tail term (B1.2-bottom) (B3; earlier/choice trial, | ran |  |  | earlier|Mstar|2 | M* composition: excluded (B1.2-bottom failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 4 of 9: IV top-tail term (B1.2-top) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|3 | M* composition: excluded (B1.2-top failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 5 of 9: recalibration (B1.3) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|4 | M* composition: excluded (B1.3 failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 6 of 9: F1+F2 (B2.1-F7/F30) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|5 | M* composition: excluded (B2.1-F7/F30 failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 7 of 9: MVRV flag (B2.3) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|6 | M* composition: excluded (B2.3 failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 8 of 9: attention flag (A) (B2.4-A) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|7 | M* composition: excluded (B2.4-A failed in its batch); enters the DSR N of every M* arm (2.9) |
| variant | F-SLEEVE | M* composition choice 9 of 9: joint flag (B) (B2.4-B) (B3; earlier/choice trial, 2.9) | ran |  |  | earlier|Mstar|8 | M* composition: excluded (B2.4-B failed in its batch); enters the DSR N of every M* arm (2.9) |
| test | F-SLEEVE | B3.1-G1-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | registered |  |  | 63f156a5c52ba876 |  |
| test | F-SLEEVE | B3.1-G2-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | registered |  |  | 98903b67db3f8377 |  |
| test | F-SLEEVE | B3.1-G1-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | 38fd2044969adcf5 |  |
| test | F-SLEEVE | B3.1-G2-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | a25165da9e548240 |  |
| test | F-SLEEVE | B3.1-rangebid-report venue_decision_integrated-H5 (merged): batch B3 (crash gating of slee | registered |  |  | 0be648dbf600ee0f |  |
| test | F-RISK | B3.2-M0 crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, core | registered |  |  | 34042f6221d5b689 |  |
| test | F-RISK | B3.2-Mstar crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, c | registered |  |  | 0c70c5d145bfcf3c |  |
| test | F-SLEEVE | B3.3-crashbuy-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | registered |  |  | f7cc73419b7ac0a8 |  |
| test | F-SLEEVE | B3.3-crashbuy-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | registered |  |  | 7ab18d26a22c304a |  |
| test | F-SLEEVE | B3.3-ladder-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | registered |  |  | c596e40f158d92c4 |  |
| test | F-SLEEVE | B3.3-ladder-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | registered |  |  | 82a062cac27dd3a0 |  |
| test | F-SLEEVE | B3.4-delayed_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk  | registered |  |  | 7b0161c5d80e4685 |  |
| test | F-SLEEVE | B3.4-cooldown sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk cont | registered |  |  | f5a87ea7836ff7c5 |  |
| test | F-SLEEVE | B3.4-dd_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk contr | registered |  |  | a4be4fa34f626e9f |  |
| vault_open | vault_2025 | vault opened: research_V0.11 B3 | ran |  |  | vault_open|resea |  |
| test | F-SLEEVE | B3.1-G1-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | ran | 1.792 | 1438 | 63f156a5c52ba876 |  |
| test | F-SLEEVE | B3.1-G1-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | failed | 1.792 | 1438 | 63f156a5c52ba876 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.1-G2-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | ran | 1.0831 | 1438 | 98903b67db3f8377 |  |
| test | F-SLEEVE | B3.1-G2-M0 crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls, c | failed | 1.0831 | 1438 | 98903b67db3f8377 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.1-G1-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | ran | 1.792 | 1438 | 38fd2044969adcf5 |  |
| test | F-SLEEVE | B3.1-G1-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | failed | 1.792 | 1438 | 38fd2044969adcf5 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.1-G2-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | ran | 1.0831 | 1438 | a25165da9e548240 |  |
| test | F-SLEEVE | B3.1-G2-Mstar crash_tail_model-H6: batch B3 (crash gating of sleeves, sleeve risk controls | failed | 1.0831 | 1438 | a25165da9e548240 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.1-rangebid-report venue_decision_integrated-H5 (merged): batch B3 (crash gating of slee | ran | -3.149 | 1438 | 0be648dbf600ee0f |  |
| test | F-RISK | B3.2-M0 crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, core | ran | 2.0068 | 1438 | 34042f6221d5b689 |  |
| test | F-RISK | B3.2-M0 crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, core | failed | 2.0068 | 1438 | 34042f6221d5b689 | own rule not met; family not met; label descriptive-shadow |
| test | F-RISK | B3.2-Mstar crash_tail_model-H7: batch B3 (crash gating of sleeves, sleeve risk controls, c | archived |  |  | 0c70c5d145bfcf3c | not run: no crash input passed (B3.2 Runs; M* = Layer 0 differs from M0 but contains no layer or flag that passed in B1- |
| test | F-SLEEVE | B3.3-crashbuy-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | ran | -0.5133 | 1438 | f7cc73419b7ac0a8 |  |
| test | F-SLEEVE | B3.3-crashbuy-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | failed | -0.5133 | 1438 | f7cc73419b7ac0a8 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.3-crashbuy-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | ran | 0.2341 | 1438 | 7ab18d26a22c304a |  |
| test | F-SLEEVE | B3.3-crashbuy-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, c | failed | 0.2341 | 1438 | 7ab18d26a22c304a | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.3-ladder-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | ran | -0.8396 | 1438 | c596e40f158d92c4 |  |
| test | F-SLEEVE | B3.3-ladder-A tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | failed | -0.8396 | 1438 | c596e40f158d92c4 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.3-ladder-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | ran | -1.7569 | 1438 | 82a062cac27dd3a0 |  |
| test | F-SLEEVE | B3.3-ladder-B tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls, cor | failed | -1.7569 | 1438 | 82a062cac27dd3a0 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.4-delayed_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk  | ran | -1.0041 | 1438 | 7b0161c5d80e4685 |  |
| test | F-SLEEVE | B3.4-delayed_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk  | failed | -1.0041 | 1438 | 7b0161c5d80e4685 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.4-cooldown sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk cont | ran |  | 1438 | f5a87ea7836ff7c5 |  |
| test | F-SLEEVE | B3.4-cooldown sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk cont | failed |  | 1438 | f5a87ea7836ff7c5 | own rule not met; family not met; label descriptive-shadow |
| test | F-SLEEVE | B3.4-dd_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk contr | ran | 2.0521 | 1438 | a4be4fa34f626e9f |  |
| test | F-SLEEVE | B3.4-dd_stop sizing_risk_drawdown-H6: batch B3 (crash gating of sleeves, sleeve risk contr | failed | 2.0521 | 1438 | a4be4fa34f626e9f | own rule not met; family not met; label descriptive-shadow |
| variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | registered |  |  | 2f4076617ebfcbaa | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | registered |  |  | 5c9cba2482074051 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | 0e9236f2dc525502 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | d57edffa25b1c087 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | registered |  |  | 52e59adc2da34481 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | registered |  |  | 636c44692de26c02 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | 16eab3ee7c3b20b5 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | registered |  |  | dbba124ecb7e8d29 | fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped th |
| vault_open | vault_2025 | vault opened: research_V0.11 B3 fix round 1 | ran |  |  | vault_open|resea |  |
| variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | ran | -0.5133 | 1438 | 52e59adc2da34481 |  |
| variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | failed | -0.5133 | 1438 | 52e59adc2da34481 | own rule not met; family not met; label descriptive-shadow; fix round 1 (supersedes the registered B3.3 arm) |
| variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | ran | 0.2341 | 1438 | 636c44692de26c02 |  |
| variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | failed | 0.2341 | 1438 | 636c44692de26c02 | own rule not met; family not met; label descriptive-shadow; fix round 1 (supersedes the registered B3.3 arm) |
| variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | ran | -1.3073 | 1438 | 16eab3ee7c3b20b5 |  |
| variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | failed | -1.3073 | 1438 | 16eab3ee7c3b20b5 | own rule not met; family not met; label descriptive-shadow; fix round 1 (supersedes the registered B3.3 arm) |
| variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | ran | -1.668 | 1438 | dbba124ecb7e8d29 |  |
| variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | failed | -1.668 | 1438 | dbba124ecb7e8d29 | own rule not met; family not met; label descriptive-shadow; fix round 1 (supersedes the registered B3.3 arm) |
| variant | F-SLEEVE | B3.3-crashbuy-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | archived |  |  | 2f4076617ebfcbaa | aborted: the first fix-round attempt stopped at its own model-hash check (a bug in b3_fix1.py) before any arm was comput |
| variant | F-SLEEVE | B3.3-crashbuy-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk contro | archived |  |  | 5c9cba2482074051 | aborted: the first fix-round attempt stopped at its own model-hash check (a bug in b3_fix1.py) before any arm was comput |
| variant | F-SLEEVE | B3.3-ladder-A-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | archived |  |  | 0e9236f2dc525502 | aborted: the first fix-round attempt stopped at its own model-hash check (a bug in b3_fix1.py) before any arm was comput |
| variant | F-SLEEVE | B3.3-ladder-B-fix1 tricks_lore-H4: batch B3 (crash gating of sleeves, sleeve risk controls | archived |  |  | d57edffa25b1c087 | aborted: the first fix-round attempt stopped at its own model-hash check (a bug in b3_fix1.py) before any arm was comput |

## Files

- research_V0.11/b3_sleeves.py (registered run, unchanged), b3_fix1.py (fix round 1), b3_fix1_aborted.py (status lines for the aborted first fix attempt), b3_report.py (this report)
- out/m0.sha256, out/mstar.sha256; out/B3/: m0_daily.csv, mstar_daily.csv, B3.json (every registered number; its fix_round_1 key summarizes fix round 1), B3_fix1.json (every fix-round number and check), RESULTS_B3.md, b31_daily_returns.csv, b32_daily_returns.csv, b33_sleeve_daily.csv (registered B3.3, superseded), b33_sleeve_daily_fix1.csv (fix round 1), b34_sleeve_daily.csv, run_log.txt (both runs)
