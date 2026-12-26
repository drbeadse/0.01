# RESULTS_B4: batch B4, core risk overlays, the sleeve-limit firing audit and the core claim on the V7ns engine (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab before the run and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab after it (out/prereg.sha256; unchanged). Run finished 2026-12-17T08:37:38Z (UTC), 195.9 minutes, one main process (B4.5 (4): 2 worker processes, one thread each). Code: b4_core.py (run), b4_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b4_core.py 31eb2097037a, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5, reverse_bot_v2.py 0ce3de55cd1f, reverse_bot_v3.py 01b67196109c, reverse_bot_v4.py 1a6cd0a25227, reverse_bot_v5.py 318eb330587d, reverse_bot_v6.py f815acfc3cab, reverse_bot_v7.py 33ca476ec094.

**Fix round 1 (B4.2, found by batch B4 itself after the registered run and before this report; Verification log below).** The sleeve-level CAGR, MaxDD and CVaR of B4.2's decision rule were taken on the time-weighted index (flows out), whose capital base shrinks to the open lots when a pause sweeps the sleeve's cash to the core, so the policies were compared on different capital. b4_fix1.py reran all four B4.2 trials once as counted variants (2026-12-17T08:45:58Z, 108 s; b4_core.py unchanged, SHA-256 31eb2097037a = the registered file; b4_fix1.py 4c3ffc398cc1; PREREG.md SHA-256 before and after 2b8d6648194dc2bf... / 2b8d6648194dc2bf..., unchanged) with the sleeve metrics on the sleeve's own money, and counted one more vault_open. Everything else reproduced: 5814 B4.2 leaves compared, 6 differ (the keep-criterion and own-rule flags of (e) in S2 at 250 and 1,000 USD, which depend on the corrected sleeve metric; every account-level number is identical, max |difference| 0.0); the F-SLEEVE family tests are identical except the DSR N (33 -> 37: the 3 F-SLEEVE fix-round variants and B8.2's guard, which batch B8 registered while B4 ran). **No verdict changed.** The B4.2 tables below are the fix-round numbers; the registered sleeve metrics are kept beside them, labelled superseded.

**Fix round 2 (adversarial verification: eight minor findings; Verification log items 3-10).** b4_fix2.py (2026-12-17T09:38:58Z, 34 s; SHA-256 09e16f39c6c3; PREREG.md SHA-256 before and after 2b8d6648194dc2bf... / 2b8d6648194dc2bf..., unchanged) ran no simulation and computed no S3 number (every series cut at 2025-12-08; no vault_open counted). It (i) audits B4.4's inputs: in S2 none of the three price-only percentiles enters the frozen rule's 0.10 / 0.90 bands, so the three arms' S2 targets are identical and carry no value override at all (B4.4); (ii) runs F-SLEEVE's SPA and StepM on the union of the family's members as PREREG 2.8 says (the registered run used B4.2's 3 cells only): the union gate passes in both windows (SPA p 0.0100 / 0.0108), which changes no status because Holm over the run arms is 1.0 for both B4.2 arms; (iii) reruns B4.5 (1) at the 2.8 bootstrap floor (block 10) and wider blocks as 2 counted variants; (iv) checks the engine's start-day row. b4_core.py's module docstring lost one sentence that described the live account's allocation (public repo; D-B4-14): its SHA-256 is now 8ef88add5b11 (registered 31eb2097037a); its syntax tree with every docstring removed hashes to the registered file's value (56d4213a7f1a), so the code is unchanged. The B4.2 report now names the account-level table as the source of the owner's risk-card numbers, and B4.1-B / -C's first window is labelled 2018-21. **No verdict changed.**

Families F-RISK (B4.1, B4.3, with B3.2 from B3's files), F-SLEEVE (B4.2, with B3's arms), F-FALLBACK (B4.4), F-CORECLAIM (B4.5, descriptive). Holm is primary in every family (D6.2), StepM the cross-check; the money families pass an SPA gate first. Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply, printed beside every family verdict. B4 makes no crash result, so the crash registry's borderline set (L.1) does not apply here.

## Verdict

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

## Verification log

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

## B4.1 sizing_risk_drawdown-H1: walk-forward shrunk-Kelly cap on the core

Arm A (S1-estimated, frozen from 2022-01-01): V7ns 85 USD cex0, 2014-01-01..2021-12-31 (2922 daily returns): annualized Sharpe 1.345, t 3.81; Harvey-Liu (Bonferroni, trials.Trials.haircut) with N = 77: p 0.000142 -> adjusted 0.010910, t_adj 2.546; SR_prior 0.900; sigma 0.598; Kelly at the prior 1.504; **cap_A = 0.752**. The sample's first row is the engine's start day (2014-01-01, return 0); without it (fix round 2, item 8): n 2921, t 3.8052, cap 0.7520 (registered 0.7520).

Arms B and C (each 1 January, expanding V7ns daily returns from 2014-01-02):

| year | days | mu (daily) | sigma (daily) | f = mu / sigma^2 | daily Sharpe | k* | cap B | cap C |
|---|---|---|---|---|---|---|---|---|
| 2017 | 1096 | 0.00096 | 0.0251 | 1.523 | 0.0382 | 0.616 | 0.469 | 0.938 |
| 2018 | 1461 | 0.00256 | 0.0302 | 2.804 | 0.0848 | 0.913 | 1.000 | 1.000 |
| 2019 | 1826 | 0.00188 | 0.0303 | 2.049 | 0.0621 | 0.876 | 0.897 | 1.000 |
| 2020 | 2191 | 0.00192 | 0.0306 | 2.048 | 0.0627 | 0.896 | 0.917 | 1.000 |
| 2021 | 2557 | 0.00224 | 0.0315 | 2.266 | 0.0713 | 0.929 | 1.000 | 1.000 |
| 2022 | 2922 | 0.00220 | 0.0313 | 2.248 | 0.0704 | 0.935 | 1.000 | 1.000 |
| 2023 | 3287 | 0.00202 | 0.0302 | 2.217 | 0.0669 | 0.936 | 1.000 | 1.000 |
| 2024 | 3652 | 0.00202 | 0.0292 | 2.374 | 0.0692 | 0.946 | 1.000 | 1.000 |
| 2025 | 4018 | 0.00203 | 0.0287 | 2.462 | 0.0707 | 0.953 | 1.000 | 1.000 |
| 2026 | 4383 | 0.00186 | 0.0279 | 2.393 | 0.0666 | 0.951 | 1.000 | 1.000 |

Per window (85 USD, cex0; arms B and C are scored on 2018-01-01..2021-12-31 (2018-21) and S2, arm A on S2 only; Delta-CVaR in percentage points of daily CVaR 5%, > 0 = better; t and one-sided p from the paired stationary bootstrap, 5,000 draws). Conditions: maxdd_better, cvar_better, cvar_p, cvar_t (t >= 3.8), cagr_ni (CAGR >= V7ns - 1), calmar_above_line.

| arm | window | CAGR arm / V7ns / v7z / hold | MaxDD arm / V7ns / v7z | CVaR 5% arm / V7ns / v7z | log growth arm / V7ns | time under water % arm / V7ns | dCVaR | t | p | Calmar arm / line | equiv. to removing the range bid | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B4.1-A | S2 | 38.4 / 43.7 / 38.6 / 18.6 | -24.4 / -25.7 / -29.2 | -3.73 / -4.31 / -3.81 | 0.325 / 0.362 | 92.2 / 92.8 | 0.583 | 8.75 | 0.0000 | 1.579 / 1.578 | False | cagr_ni |
| B4.1-A | S3 (kill-only) | -5.0 / -4.8 / 1.4 / -47.8 | -27.3 / -30.8 / -18.4 | -3.83 / -4.17 / -2.21 | -0.051 / -0.049 | 95.6 / 95.9 | 0.334 | 3.28 | 0.0000 | -0.182 / -0.182 | True | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| B4.1-B | 2018-21 | 57.6 / 61.0 / 72.1 / 35.2 | -64.2 / -65.5 / -49.0 | -7.33 / -7.46 / -5.94 | 0.455 / 0.477 | 95.4 / 95.3 | 0.132 | 4.04 | 0.0004 | 0.898 / 0.892 | True | cagr_ni |
| B4.1-B | S2 | 43.7 / 43.7 / 38.6 / 18.6 | -25.7 / -25.7 / -29.2 | -4.31 / -4.31 / -3.81 | 0.362 / 0.362 | 92.8 / 92.8 | 0.000 | 0.00 | 1.0000 | 1.696 / 1.696 | True | cvar_better, cvar_p, cvar_t |
| B4.1-B | S3 (kill-only) | -4.8 / -4.8 / 1.4 / -47.8 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | -0.049 / -0.049 | 95.9 / 95.9 | 0.000 | 0.00 | 1.0000 | -0.156 / -0.156 | True | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| B4.1-C | 2018-21 | 61.2 / 61.0 / 72.1 / 35.2 | -65.5 / -65.5 / -49.0 | -7.46 / -7.46 / -5.94 | 0.477 / 0.477 | 95.3 / 95.3 | 0.002 | 1.03 | 0.1866 | 0.934 / 0.932 | True | cvar_p, cvar_t |
| B4.1-C | S2 | 43.7 / 43.7 / 38.6 / 18.6 | -25.7 / -25.7 / -29.2 | -4.31 / -4.31 / -3.81 | 0.362 / 0.362 | 92.8 / 92.8 | 0.000 | 0.00 | 1.0000 | 1.696 / 1.696 | True | maxdd_better, cvar_better, cvar_p, cvar_t, calmar_above_line |
| B4.1-C | S3 (kill-only) | -4.8 / -4.8 / 1.4 / -47.8 | -30.8 / -30.8 / -18.4 | -4.17 / -4.17 / -2.21 | -0.049 / -0.049 | 95.9 / 95.9 | 0.000 | 0.00 | 1.0000 | -0.156 / -0.156 | True | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |

Fixed fractions of V7ns (the line; the windows of arms B and C): 2018-21: 0.5: CAGR 40.7, MaxDD -59.8, Calmar 0.681, 0.75: CAGR 52.8, MaxDD -62.5, Calmar 0.844, 1.0: CAGR 61.0, MaxDD -65.5, Calmar 0.932; S2: 0.5: CAGR 32.7, MaxDD -23.0, Calmar 1.418, 0.75: CAGR 38.4, MaxDD -24.4, Calmar 1.578, 1.0: CAGR 43.7, MaxDD -25.7, Calmar 1.696.

The same caps on the v7z engine (share 0; 2.5 literal reading, reported): B4.1-A S2: dCVaR vs v7z 0.945 pts (t 13.10), CAGR 28.8 vs 38.6; B4.1-B 2018-21: dCVaR vs v7z 0.286 pts (t 5.30), CAGR 66.4 vs 72.1; B4.1-B S2: dCVaR vs v7z 0.000 pts (t 0.00), CAGR 38.6 vs 38.6; B4.1-C 2018-21: dCVaR vs v7z -0.000 pts (t -1.39), CAGR 72.0 vs 72.1; B4.1-C S2: dCVaR vs v7z 0.000 pts (t 0.00), CAGR 38.6 vs 38.6.

Ledger rows a year (cex0, whole path): B4.1-A 60.2 vs V7ns 52.8; B4.1-B 62.5 vs V7ns 52.8; B4.1-C 57.3 vs V7ns 52.8.

**Kelly diagnostic** (in-sample diagnostic (2014-01-02..2025-12-08), decides nothing; books_systematic-H1V, sizing_risk_drawdown-H9V). V7ns backtest Sharpe 1.276, sigma 0.533. g(f) = 365 x mean log(1 + f r) with stationary-bootstrap 90% CI (block 10.0): f 0.25: 0.161 [0.099, 0.226]; f 0.5: 0.305 [0.180, 0.434]; f 0.75: 0.430 [0.244, 0.623]; f 1.0: 0.537 [0.289, 0.793]. f* = SR / sigma and half-f* per prior: Carver planning SR 0.24: SR 0.240, f* 0.450, half 0.225; Harvey-Liu (N=77, 2014-2025 in-sample): SR 0.971, f* 1.820, half 0.910; backtest SR x 0.75: SR 0.957, f* 1.795, half 0.897. The owner's card shows this range of f across priors.

| year | f lognormal (mu / sigma^2) | f empirical (argmax mean log) | ratio | lognormal after 25% SR haircut | empirical after 25% SR haircut |
|---|---|---|---|---|---|
| 2017 | 1.523 | 1.46 | 0.959 | 1.142 | 1.11 |
| 2018 | 2.804 | 2.61 | 0.931 | 2.103 | 2.03 |
| 2019 | 2.049 | 1.98 | 0.966 | 1.537 | 1.51 |
| 2020 | 2.048 | 2.00 | 0.977 | 1.536 | 1.52 |
| 2021 | 2.266 | 1.92 | 0.847 | 1.699 | 1.55 |
| 2022 | 2.248 | 1.94 | 0.863 | 1.686 | 1.56 |
| 2023 | 2.217 | 1.93 | 0.870 | 1.663 | 1.55 |
| 2024 | 2.374 | 2.02 | 0.851 | 1.780 | 1.64 |
| 2025 | 2.462 | 2.07 | 0.841 | 1.846 | 1.70 |
| 2026 | 2.393 | 2.05 | 0.857 | 1.794 | 1.66 |

Share of years with f_emp < 0.8 f_lognormal: 0.00 (H9V's descriptive rule: R1's governor would use f_emp if this holds in most years).

## B4.2 tricks_lore-H7: firing audit of the coded V0.10 sleeve limits

Strike-day rule (2): not replayable: lib cannot recompute the route's own R3 test walk-forward; (b) = the loss limits (1) alone. Harvest k, m, widen re-chosen each January by the frozen harvest_walk at the sleeve's fee (cash 500, cap 0.1): f0 2016: k 1 m 2 widen 1, 2017: k 1 m 2 widen 1, 2018: k 1 m 2 widen 1, 2019: k 1 m 2 widen 1, 2020: k 1 m 2 widen 1, 2021: k 1 m 2 widen 1, 2022: k 1 m 2 widen 1, 2023: k 1 m 2 widen 1, 2024: k 1 m 2 widen 1, 2025: k 1 m 2 widen 1, 2026: k 1 m 2 widen 1; f25 2016: k 1 m 2 widen 1, 2017: k 1 m 2 widen 1, 2018: k 1 m 2 widen 1, 2019: k 1 m 2 widen 1, 2020: k 1 m 2 widen 1, 2021: k 1 m 2 widen 1, 2022: k 1 m 2 widen 1, 2023: k 1 m 2 widen 1, 2024: k 1 m 2 widen 1, 2025: k 1 m 2 widen 1, 2026: k 1 m 2 widen 1. Share of days with the frozen meta_gate open: 2016 67%, 2017 50%, 2018 70%, 2019 58%, 2020 88%, 2021 62%, 2022 38%, 2023 86%, 2024 74%, 2025 99%, 2026 49%.

Decision rule per window (keep a limit if it fires <= 3 times a year and costs <= 1 sleeve CAGR point, or cuts sleeve MaxDD by >= 25%). Sleeve metrics on the sleeve's own money (fix round 1: lots + its cash, released cash at 0 return, the core's return on it left out; the definition the decision was read on, chosen after the registered outcomes were seen); firings and paused days come from the coded rule's own time-weighted index and are the same in every definition. **The sleeve-level CAGR, MaxDD, CVaR, cost and MaxDD-cut columns are definition-dependent (next table) and are not for owner communication; the owner's risk card takes the account-level table below (core + sleeve + parked cash) and the firing counts and paused days** (fix round 2, item 4):

| account | fee | policy | window | firings / yr | paused days | sleeve CAGR none / policy | sleeve MaxDD none / policy | sleeve CVaR 5% none / policy | CAGR cost (pts) | MaxDD cut | keep criterion |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | f0 | b | S1 | 20.48 | 474 | 38.5 / 43.4 | -55.7 / -67.5 | -5.47 / -6.92 | -4.97 | -21.2% | not met |
| 85 | f0 | b | S2 | 30.21 | 772 | 7.0 / 15.1 | -19.4 / -61.5 | -1.85 / -5.44 | -8.14 | -216.5% | not met |
| 85 | f0 | e | S1 | 6.16 | 352 | 38.5 / 39.7 | -55.7 / -68.3 | -5.47 / -6.35 | -1.27 | -22.5% | not met |
| 85 | f0 | e | S2 | 2.28 | 549 | 7.0 / 12.9 | -19.4 / -45.0 | -1.85 / -3.59 | -5.94 | -131.9% | met |
| 85 | f0 | b_refresh | S1 | 3.33 | 368 | 38.5 / 40.1 | -55.7 / -59.4 | -5.47 / -5.82 | -1.68 | -6.5% | not met |
| 85 | f0 | b_refresh | S2 | 0.76 | 541 | 7.0 / 13.5 | -19.4 / -61.8 | -1.85 / -4.84 | -6.55 | -218.1% | met |
| 85 | f25 | b | S1 | 18.82 | 381 | 36.0 / 39.1 | -57.1 / -64.8 | -5.65 / -6.63 | -3.19 | -13.5% | not met |
| 85 | f25 | b | S2 | 26.65 | 732 | 6.1 / 12.6 | -21.1 / -56.5 | -2.07 / -4.98 | -6.50 | -167.2% | not met |
| 85 | f25 | e | S1 | 6.16 | 423 | 36.0 / 36.1 | -57.1 / -64.2 | -5.65 / -6.40 | -0.19 | -12.5% | not met |
| 85 | f25 | e | S2 | 2.28 | 549 | 6.1 / 11.0 | -21.1 / -45.6 | -2.07 / -3.64 | -4.84 | -115.7% | met |
| 85 | f25 | b_refresh | S1 | 3.66 | 431 | 36.0 / 37.3 | -57.1 / -62.0 | -5.65 / -6.00 | -1.31 | -8.5% | not met |
| 85 | f25 | b_refresh | S2 | 0.76 | 541 | 6.1 / 11.6 | -21.1 / -63.0 | -2.07 / -5.01 | -5.50 | -198.1% | met |
| 250 | f0 | b | S1 | 7.83 | 234 | 30.3 / 31.6 | -48.2 / -50.3 | -4.22 / -4.58 | -1.28 | -4.4% | not met |
| 250 | f0 | b | S2 | 17.01 | 621 | 11.5 / 13.0 | -54.5 / -69.1 | -4.02 / -5.83 | -1.48 | -26.8% | not met |
| 250 | f0 | e | S1 | 5.00 | 212 | 30.3 / 30.0 | -48.2 / -63.7 | -4.22 / -5.27 | 0.32 | -32.2% | not met |
| 250 | f0 | e | S2 | 2.28 | 549 | 11.5 / 12.7 | -54.5 / -43.9 | -4.02 / -3.49 | -1.15 | 19.4% | met |
| 250 | f0 | b_refresh | S1 | 1.50 | 194 | 30.3 / 31.8 | -48.2 / -49.5 | -4.22 / -4.45 | -1.45 | -2.7% | met |
| 250 | f0 | b_refresh | S2 | 0.76 | 541 | 11.5 / 13.2 | -54.5 / -60.1 | -4.02 / -4.65 | -1.69 | -10.2% | met |
| 250 | f25 | b | S1 | 6.49 | 228 | 27.9 / 28.8 | -48.5 / -50.6 | -4.26 / -4.56 | -0.88 | -4.2% | not met |
| 250 | f25 | b | S2 | 13.45 | 596 | 10.0 / 11.2 | -54.6 / -63.4 | -4.04 / -5.06 | -1.22 | -15.9% | not met |
| 250 | f25 | e | S1 | 5.33 | 214 | 27.9 / 27.8 | -48.5 / -64.2 | -4.26 / -5.33 | 0.10 | -32.4% | not met |
| 250 | f25 | e | S2 | 2.28 | 549 | 10.0 / 10.8 | -54.6 / -44.9 | -4.04 / -3.58 | -0.86 | 17.8% | met |
| 250 | f25 | b_refresh | S1 | 1.50 | 195 | 27.9 / 29.2 | -48.5 / -50.0 | -4.26 / -4.49 | -1.34 | -3.0% | met |
| 250 | f25 | b_refresh | S2 | 0.76 | 541 | 10.0 / 11.3 | -54.6 / -60.5 | -4.04 / -4.70 | -1.37 | -10.8% | met |
| 1000 | f0 | b | S1 | 6.66 | 222 | 27.6 / 28.9 | -48.2 / -49.7 | -4.14 / -4.46 | -1.29 | -3.3% | not met |
| 1000 | f0 | b | S2 | 13.71 | 604 | 11.5 / 13.0 | -54.5 / -67.3 | -4.02 / -5.58 | -1.49 | -23.4% | not met |
| 1000 | f0 | e | S1 | 5.00 | 212 | 27.6 / 28.8 | -48.2 / -64.8 | -4.14 / -5.32 | -1.16 | -34.4% | not met |
| 1000 | f0 | e | S2 | 2.28 | 549 | 11.5 / 12.7 | -54.5 / -44.3 | -4.02 / -3.52 | -1.22 | 18.8% | met |
| 1000 | f0 | b_refresh | S1 | 1.50 | 194 | 27.6 / 29.0 | -48.2 / -49.5 | -4.14 / -4.37 | -1.43 | -2.7% | met |
| 1000 | f0 | b_refresh | S2 | 0.76 | 541 | 11.5 / 13.2 | -54.5 / -60.1 | -4.02 / -4.65 | -1.69 | -10.2% | met |
| 1000 | f25 | b | S1 | 5.16 | 216 | 25.3 / 26.3 | -48.6 / -50.0 | -4.17 / -4.44 | -1.02 | -3.0% | not met |
| 1000 | f25 | b | S2 | 12.18 | 590 | 10.0 / 11.3 | -54.6 / -63.5 | -4.04 / -5.09 | -1.38 | -16.2% | not met |
| 1000 | f25 | e | S1 | 5.33 | 214 | 25.3 / 26.6 | -48.6 / -65.5 | -4.17 / -5.40 | -1.27 | -34.8% | not met |
| 1000 | f25 | e | S2 | 2.28 | 549 | 10.0 / 10.9 | -54.6 / -45.3 | -4.04 / -3.61 | -0.94 | 17.1% | met |
| 1000 | f25 | b_refresh | S1 | 1.50 | 195 | 25.3 / 26.7 | -48.6 / -50.0 | -4.17 / -4.40 | -1.34 | -3.0% | met |
| 1000 | f25 | b_refresh | S2 | 0.76 | 541 | 10.0 / 11.3 | -54.6 / -60.5 | -4.04 / -4.70 | -1.37 | -10.8% | met |

(b_refresh = (b) with the daily loss limit refreshed daily to 5% of the current account equity, as app/authority.py does: a sensitivity of the same run; the decision uses the PREREG wording, 5% of the equity at switch-on.)

**The keep criterion under the three definitions of the sleeve** (registered: the time-weighted index, superseded; fix round 1: the sleeve's own money, the definition the decision was read on, chosen after the registered outcomes were seen; post hoc: the sleeve's money with the core's return on its parked cash, out/B4/B4_posthoc.json, descriptive, decides nothing). The cost of a limit at sleeve level is not uniquely defined when the limit moves cash to the core and back: the time-weighted index compares a fully invested paused book with a no-pause book that carries idle cash; the own-money measure subtracts the core's gain that the resumed sleeve later invests, which levers its drawdowns; the parked-cash measure credits the sleeve with the core's return. The account-level table below has none of these problems. Every sleeve-level number in this section is definition-dependent and is not for owner communication.

| account | fee | policy | window | cost / cut / keep: registered | fix round 1 (decision) | post hoc (V + parked cash) |
|---|---|---|---|---|---|---|
| 85 | f0 | b | S1 | -20.20 / -11.3% / not met | -4.97 / -21.2% / not met | -16.69 / -5.5% / not met |
| 85 | f0 | b | S2 | -6.95 / -218.4% / not met | -8.14 / -216.5% / not met | -17.14 / -100.0% / not met |
| 85 | f0 | e | S1 | -7.53 / -9.6% / not met | -1.27 / -22.5% / not met | -6.25 / -7.3% / not met |
| 85 | f0 | e | S2 | -1.14 / -218.6% / met | -5.94 / -131.9% / met | -10.60 / -96.0% / met |
| 85 | f25 | b | S1 | -18.49 / 0.1% / not met | -3.19 / -13.5% / not met | -12.72 / 0.9% / not met |
| 85 | f25 | b | S2 | -7.25 / -193.9% / not met | -6.50 / -167.2% / not met | -15.38 / -77.8% / not met |
| 85 | f25 | e | S1 | -4.92 / -11.0% / not met | -0.19 / -12.5% / not met | -5.29 / -4.4% / not met |
| 85 | f25 | e | S2 | -0.86 / -192.9% / met | -4.84 / -115.7% / met | -9.52 / -72.3% / met |
| 250 | f0 | b | S1 | -6.53 / -18.1% / not met | -1.28 / -4.4% / not met | -6.61 / -12.7% / not met |
| 250 | f0 | b | S2 | 2.73 / -13.8% / not met | -1.48 / -26.8% / not met | -2.57 / 0.3% / not met |
| 250 | f0 | e | S1 | -4.77 / -19.6% / not met | 0.32 / -32.2% / not met | -3.76 / -18.5% / not met |
| 250 | f0 | e | S2 | 3.39 / -13.5% / not met | -1.15 / 19.4% / met | -6.07 / 30.2% / met |
| 250 | f25 | b | S1 | -5.76 / -16.7% / not met | -0.88 / -4.2% / not met | -4.25 / -13.5% / not met |
| 250 | f25 | b | S2 | 0.02 / -14.3% / not met | -1.22 / -15.9% / not met | -3.00 / -0.4% / not met |
| 250 | f25 | e | S1 | -5.33 / -18.8% / not met | 0.10 / -32.4% / not met | -4.37 / -18.4% / not met |
| 250 | f25 | e | S2 | 2.98 / -13.3% / not met | -0.86 / 17.8% / met | -5.67 / 33.3% / met |
| 1000 | f0 | b | S1 | -6.13 / -16.5% / not met | -1.29 / -3.3% / not met | -6.02 / -13.1% / not met |
| 1000 | f0 | b | S2 | 1.73 / -14.5% / not met | -1.49 / -23.4% / not met | -3.19 / -1.0% / not met |
| 1000 | f0 | e | S1 | -6.37 / -19.6% / not met | -1.16 / -34.4% / not met | -5.36 / -18.4% / not met |
| 1000 | f0 | e | S2 | 3.39 / -13.5% / not met | -1.22 / 18.8% / met | -6.07 / 30.2% / met |
| 1000 | f25 | b | S1 | -5.12 / -15.8% / not met | -1.02 / -3.0% / not met | -4.16 / -13.5% / not met |
| 1000 | f25 | b | S2 | -1.37 / -14.0% / not met | -1.38 / -16.2% / not met | -4.47 / 0.8% / not met |
| 1000 | f25 | e | S1 | -6.82 / -18.7% / not met | -1.27 / -34.8% / not met | -5.88 / -18.4% / not met |
| 1000 | f25 | e | S2 | 2.98 / -13.3% / not met | -0.94 / 17.1% / met | -5.67 / 33.3% / met |

At 85 USD and 0% (the decision cell) the coded limits (b) do not meet the keep criterion in S1 or S2 under any of the three definitions: they fire 20.5 and 30.2 times a year, and no definition shows a MaxDD cut (the pause stops new lots and moves cash; it never sells an open lot, and the ladder's drawdown is its open lots). (e) fails the criterion in S1 under every definition.

**Account level (core + sleeve + released cash): the source of the owner's risk-card numbers for B4.2** (it does not depend on how the sleeve is defined; identical in the registered run and fix round 1). Delta-CVaR in pts, t and p from the paired bootstrap; d_t mean x 1e6 with its fixed-b t:

| account | fee | comparison | window | CAGR a / b | MaxDD a / b | CVaR 5% a / b | dCVaR | t | p | d_t mean x1e6 (fixed-b t) | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | f0 | b_vs_none | S1 | 102.3 / 100.6 | -61.0 / -63.3 | -7.06 / -7.12 | 0.069 | 1.65 | 0.0522 | 9.69 (1.34) |  |
| 85 | f0 | b_vs_none | S2 | 42.0 / 42.3 | -25.4 / -25.6 | -4.23 / -4.21 | -0.023 | -0.79 | 0.7870 | -1.74 (-0.50) |  |
| 85 | f0 | b_vs_none | S3 (kill-only) | -7.2 / -5.5 | -31.7 / -31.0 | -4.21 / -4.18 | -0.030 | -2.98 | 0.9984 | -2.22 (-2.77) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | f0 | e_vs_none | S1 | 101.1 / 100.6 | -62.1 / -63.3 | -7.02 / -7.12 | 0.109 | 2.60 | 0.0014 | 12.73 (1.87) | keep_criterion, cvar_t |
| 85 | f0 | e_vs_none | S2 | 42.3 / 42.3 | -25.4 / -25.6 | -4.25 / -4.21 | -0.041 | -2.06 | 0.9752 | -3.00 (-1.25) | cvar_better, cvar_p, cvar_t |
| 85 | f0 | e_vs_none | S3 (kill-only) | -6.0 / -5.5 | -31.2 / -31.0 | -4.18 / -4.18 | -0.007 | -1.39 | 0.8856 | -0.69 (-1.95) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | f0 | off_vs_b | S1 | 122.9 / 102.3 | -65.5 / -61.0 | -7.71 / -7.06 | -0.652 | -6.15 | 1.0000 | -71.71 (-4.25) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 85 | f0 | off_vs_b | S2 | 43.7 / 42.0 | -25.7 / -25.4 | -4.31 / -4.23 | -0.079 | -3.53 | 1.0000 | -5.26 (-1.90) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 85 | f0 | off_vs_b | S3 (kill-only) | -4.8 / -7.2 | -30.8 / -31.7 | -4.17 / -4.21 | 0.039 | 2.69 | 0.0064 | 2.72 (2.74) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | f25 | b_vs_none | S1 | 94.3 / 92.9 | -58.5 / -58.6 | -6.79 / -6.85 | 0.056 | 1.27 | 0.0936 | 5.59 (0.86) |  |
| 85 | f25 | b_vs_none | S2 | 39.5 / 39.6 | -27.8 / -28.5 | -3.95 / -3.91 | -0.034 | -1.16 | 0.8944 | -1.57 (-0.51) |  |
| 85 | f25 | b_vs_none | S3 (kill-only) | -7.9 / -6.5 | -33.5 / -33.0 | -3.95 / -3.91 | -0.036 | -4.13 | 1.0000 | -2.51 (-2.80) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | f25 | e_vs_none | S1 | 93.4 / 92.9 | -59.0 / -58.6 | -6.79 / -6.85 | 0.063 | 1.35 | 0.0774 | 5.54 (0.89) | keep_criterion, cvar_p, cvar_t |
| 85 | f25 | e_vs_none | S2 | 39.6 / 39.6 | -28.1 / -28.5 | -3.96 / -3.91 | -0.050 | -2.31 | 0.9896 | -2.75 (-1.24) | cvar_better, cvar_p, cvar_t |
| 85 | f25 | e_vs_none | S3 (kill-only) | -6.9 / -6.5 | -33.1 / -33.0 | -3.92 / -3.91 | -0.004 | -0.56 | 0.6726 | -0.42 (-0.99) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | f25 | off_vs_b | S1 | 114.3 / 94.3 | -58.8 / -58.5 | -7.44 / -6.79 | -0.648 | -5.75 | 1.0000 | -62.43 (-3.27) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 85 | f25 | off_vs_b | S2 | 41.1 / 39.5 | -29.0 / -27.8 | -4.03 / -3.95 | -0.081 | -3.53 | 0.9994 | -5.30 (-1.99) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 85 | f25 | off_vs_b | S3 (kill-only) | -5.6 / -7.9 | -32.7 / -33.5 | -3.90 / -3.95 | 0.051 | 4.01 | 0.0000 | 3.46 (2.86) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f0 | b_vs_none | S1 | 100.4 / 100.0 | -63.0 / -63.4 | -6.85 / -6.84 | -0.006 | -0.38 | 0.6932 | 0.62 (0.24) |  |
| 250 | f0 | b_vs_none | S2 | 42.5 / 42.8 | -25.6 / -25.6 | -4.28 / -4.28 | 0.001 | 0.21 | 0.4320 | 0.06 (0.11) |  |
| 250 | f0 | b_vs_none | S3 (kill-only) | -5.6 / -5.3 | -31.1 / -31.0 | -4.18 / -4.17 | -0.009 | -3.74 | 1.0000 | -0.77 (-2.41) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f0 | e_vs_none | S1 | 100.2 / 100.0 | -63.0 / -63.4 | -6.80 / -6.84 | 0.041 | 1.70 | 0.0384 | 5.84 (1.62) | keep_criterion, cvar_t |
| 250 | f0 | e_vs_none | S2 | 42.8 / 42.8 | -25.5 / -25.6 | -4.27 / -4.28 | 0.012 | 3.39 | 0.0008 | 0.79 (1.76) | cvar_t |
| 250 | f0 | e_vs_none | S3 (kill-only) | -5.6 / -5.3 | -31.1 / -31.0 | -4.18 / -4.17 | -0.007 | -2.47 | 0.9904 | -0.64 (-2.07) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f0 | off_vs_b | S1 | 123.0 / 100.4 | -65.5 / -63.0 | -7.71 / -6.85 | -0.858 | -5.29 | 1.0000 | -91.34 (-3.25) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 250 | f0 | off_vs_b | S2 | 43.7 / 42.5 | -25.7 / -25.6 | -4.31 / -4.28 | -0.028 | -3.15 | 0.9996 | -1.86 (-1.66) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 250 | f0 | off_vs_b | S3 (kill-only) | -4.8 / -5.6 | -30.8 / -31.1 | -4.17 / -4.18 | 0.012 | 2.29 | 0.0170 | 0.88 (2.49) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f25 | b_vs_none | S1 | 92.7 / 92.4 | -58.3 / -57.8 | -6.54 / -6.53 | -0.013 | -0.66 | 0.7574 | -0.80 (-0.28) |  |
| 250 | f25 | b_vs_none | S2 | 40.0 / 40.1 | -28.4 / -28.6 | -4.00 / -4.00 | 0.000 | 0.08 | 0.4846 | 0.07 (0.15) |  |
| 250 | f25 | b_vs_none | S3 (kill-only) | -6.5 / -6.2 | -33.0 / -32.9 | -3.92 / -3.91 | -0.010 | -3.89 | 1.0000 | -0.77 (-2.23) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f25 | e_vs_none | S1 | 92.7 / 92.4 | -58.5 / -57.8 | -6.48 / -6.53 | 0.049 | 1.64 | 0.0396 | 5.62 (1.36) | keep_criterion, cvar_t |
| 250 | f25 | e_vs_none | S2 | 40.1 / 40.1 | -28.4 / -28.6 | -3.98 / -4.00 | 0.017 | 4.14 | 0.0000 | 1.07 (2.34) |  |
| 250 | f25 | e_vs_none | S3 (kill-only) | -6.5 / -6.2 | -33.0 / -32.9 | -3.91 / -3.91 | -0.005 | -1.10 | 0.8474 | -0.49 (-1.27) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | f25 | off_vs_b | S1 | 114.2 / 92.7 | -58.8 / -58.3 | -7.44 / -6.54 | -0.895 | -5.34 | 1.0000 | -88.40 (-2.88) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 250 | f25 | off_vs_b | S2 | 41.1 / 40.0 | -29.0 / -28.4 | -4.03 / -4.00 | -0.028 | -2.74 | 0.9958 | -1.84 (-1.55) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 250 | f25 | off_vs_b | S3 (kill-only) | -5.6 / -6.5 | -32.7 / -33.0 | -3.90 / -3.92 | 0.018 | 3.70 | 0.0000 | 1.20 (2.75) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f0 | b_vs_none | S1 | 100.0 / 99.7 | -63.3 / -63.7 | -6.86 / -6.85 | -0.008 | -0.51 | 0.7384 | 0.33 (0.14) |  |
| 1000 | f0 | b_vs_none | S2 | 42.7 / 42.9 | -25.6 / -25.6 | -4.28 / -4.28 | 0.001 | 0.17 | 0.4352 | 0.02 (0.05) |  |
| 1000 | f0 | b_vs_none | S3 (kill-only) | -5.5 / -5.3 | -31.1 / -31.0 | -4.18 / -4.17 | -0.008 | -3.71 | 1.0000 | -0.67 (-2.38) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f0 | e_vs_none | S1 | 100.0 / 99.7 | -63.1 / -63.7 | -6.79 / -6.85 | 0.058 | 2.53 | 0.0024 | 7.43 (2.01) | keep_criterion, cvar_t |
| 1000 | f0 | e_vs_none | S2 | 42.8 / 42.9 | -25.5 / -25.6 | -4.27 / -4.28 | 0.013 | 3.70 | 0.0002 | 0.88 (1.89) | cvar_t |
| 1000 | f0 | e_vs_none | S3 (kill-only) | -5.6 / -5.3 | -31.1 / -31.0 | -4.18 / -4.17 | -0.007 | -2.45 | 0.9906 | -0.62 (-2.11) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f0 | off_vs_b | S1 | 122.8 / 100.0 | -65.5 / -63.3 | -7.71 / -6.86 | -0.852 | -5.03 | 1.0000 | -91.19 (-3.12) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 1000 | f0 | off_vs_b | S2 | 43.7 / 42.7 | -25.7 / -25.6 | -4.31 / -4.28 | -0.025 | -3.25 | 1.0000 | -1.63 (-1.69) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 1000 | f0 | off_vs_b | S3 (kill-only) | -4.8 / -5.5 | -30.8 / -31.1 | -4.17 / -4.18 | 0.011 | 2.28 | 0.0170 | 0.76 (2.46) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f25 | b_vs_none | S1 | 92.2 / 92.0 | -58.4 / -57.9 | -6.54 / -6.52 | -0.013 | -0.75 | 0.7808 | -0.80 (-0.31) |  |
| 1000 | f25 | b_vs_none | S2 | 40.1 / 40.2 | -28.5 / -28.6 | -4.00 / -4.00 | 0.003 | 0.97 | 0.1740 | 0.25 (0.62) |  |
| 1000 | f25 | b_vs_none | S3 (kill-only) | -6.4 / -6.2 | -33.0 / -32.9 | -3.91 / -3.90 | -0.009 | -3.43 | 1.0000 | -0.70 (-2.17) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f25 | e_vs_none | S1 | 92.4 / 92.0 | -58.5 / -57.9 | -6.46 / -6.52 | 0.059 | 2.18 | 0.0058 | 6.37 (1.63) | keep_criterion, cvar_t |
| 1000 | f25 | e_vs_none | S2 | 40.1 / 40.2 | -28.4 / -28.6 | -3.99 / -4.00 | 0.018 | 4.31 | 0.0000 | 1.15 (2.38) |  |
| 1000 | f25 | e_vs_none | S3 (kill-only) | -6.4 / -6.2 | -33.0 / -32.9 | -3.91 / -3.90 | -0.006 | -1.18 | 0.8634 | -0.50 (-1.34) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | f25 | off_vs_b | S1 | 114.1 / 92.2 | -58.8 / -58.4 | -7.44 / -6.54 | -0.904 | -5.11 | 1.0000 | -90.24 (-2.82) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 1000 | f25 | off_vs_b | S2 | 41.1 / 40.1 | -29.0 / -28.5 | -4.03 / -4.00 | -0.028 | -3.05 | 0.9980 | -1.84 (-1.72) | cvar_better, cvar_p, cvar_t, maxdd_no_worse |
| 1000 | f25 | off_vs_b | S3 (kill-only) | -5.6 / -6.4 | -32.7 / -33.0 | -3.90 / -3.91 | 0.016 | 3.42 | 0.0000 | 1.09 (2.66) | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |

Account-level P&L forgone over the pause episodes (sleeve P&L forgone minus the core's return on the released cash; USD): 85 USD f0 S1: (b) 123 episodes, -312.01; (e) 37, -96.35; 85 USD f0 S2: (b) 119 episodes, -714.87; (e) 9, -153.92; 1000 USD f0 S1: (b) 40 episodes, -601.06; (e) 30, -497.25; 1000 USD f0 S2: (b) 54 episodes, -710.45; (e) 9, -1150.03.

Crash-buy shadow (descriptive, the coded limits (1) on a C/2 crash-buy sleeve; pause = no new entry):

| account | fee | window | firings / yr | paused days | trades limits / none | sleeve CAGR limits / none | sleeve MaxDD limits / none |
|---|---|---|---|---|---|---|---|
| 85 | f0 | S1 | 3.50 | 679 | 493 / 702 | 34.3 / 62.1 | -24.8 / -26.7 |
| 85 | f0 | S2 | 0.25 | 1438 | 0 / 77 | 0.0 / 8.0 | 0.0 / -10.3 |
| 85 | f0 | S3 | 1.00 | 365 | 0 / 18 | 0.0 / 7.9 | 0.0 / -3.6 |
| 85 | f25 | S1 | 0.17 | 1815 | 56 / 702 | -2.2 / -9.7 | -21.0 / -65.5 |
| 85 | f25 | S2 | 0.25 | 1438 | 0 / 68 | 0.0 / -2.5 | 0.0 / -12.5 |
| 85 | f25 | S3 | 1.00 | 365 | 0 / 17 | 0.0 / -1.9 | 0.0 / -6.7 |
| 250 | f0 | S1 | 3.50 | 679 | 493 / 702 | 34.3 / 62.1 | -24.8 / -26.7 |
| 250 | f0 | S2 | 0.25 | 1438 | 0 / 77 | 0.0 / 8.0 | 0.0 / -10.3 |
| 250 | f0 | S3 | 1.00 | 365 | 0 / 18 | 0.0 / 7.9 | 0.0 / -3.6 |
| 250 | f25 | S1 | 0.17 | 1815 | 56 / 702 | -2.2 / -9.7 | -21.0 / -65.5 |
| 250 | f25 | S2 | 0.25 | 1438 | 0 / 77 | 0.0 / -2.0 | 0.0 / -12.5 |
| 250 | f25 | S3 | 1.00 | 365 | 0 / 18 | 0.0 / -1.4 | 0.0 / -6.7 |
| 1000 | f0 | S1 | 3.50 | 679 | 493 / 702 | 34.3 / 62.1 | -24.8 / -26.7 |
| 1000 | f0 | S2 | 0.25 | 1438 | 0 / 77 | 0.0 / 8.0 | 0.0 / -10.3 |
| 1000 | f0 | S3 | 1.00 | 365 | 0 / 18 | 0.0 / 7.9 | 0.0 / -3.6 |
| 1000 | f25 | S1 | 0.17 | 1815 | 56 / 702 | -2.2 / -9.7 | -21.0 / -65.5 |
| 1000 | f25 | S2 | 0.25 | 1438 | 0 / 77 | 0.0 / -2.0 | 0.0 / -12.5 |
| 1000 | f25 | S3 | 1.00 | 365 | 0 / 18 | 0.0 / -1.4 | 0.0 / -6.7 |

## B4.3 trend_momentum-H1: fixed 50/50 blend of V7ns with a literature trend ensemble

**Fidelity gate (computed before any blend result).** Zarattini Combo (b), close to close, gross, 2015-01-01..2025-03-19 on the engine close: Sharpe 1.624 (paper 1.58 +- 0.10), MaxDD -18.8% (paper -19 +- 3), CAGR 29.1%, mean exposure 0.200: **met**. Ensemble members: R3, R5, ZCombo, EWMAC.

Mean exposure per window: R3 S1 0.594, S2 0.571, S3 0.363; R5 S1 0.473, S2 0.441, S3 0.240; ZCombo S1 0.411, S2 0.451, S3 0.231; EWMAC S1 0.564, S2 0.513, S3 0.364; ensemble S1 0.510, S2 0.494, S3 0.299.

Blend vs V7ns (Delta-MaxDD in points, > 0 = shallower; its 90% CI from the paired bootstrap; monthly CVaR 5% beside the daily one):

| account | fee | window | CAGR blend / V7ns / v7z / hold | MaxDD blend / V7ns | dMaxDD [90% CI] | CVaR 5% daily blend / V7ns / v7z | monthly CVaR 5% blend / V7ns | Sharpe blend / V7ns | dCVaR | t | p | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | cex0 | S1 | 84.5 / 86.4 / 84.0 / 67.8 | -62.4 / -65.5 | 3.1 [-2.8, 7.9] | -7.16 / -7.40 / -6.19 | -17.5 / -19.5 | 1.36 / 1.34 | 0.247 | 2.81 | 0.0046 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 85 | cex0 | S2 | 36.7 / 43.7 / 38.6 / 18.6 | -27.3 / -25.7 | -1.5 [-4.2, 5.3] | -4.11 / -4.31 / -3.81 | -9.5 / -10.1 | 1.07 / 1.17 | 0.201 | 3.02 | 0.0022 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 85 | cex0 | S3 (kill-only) | -7.8 / -4.8 / 1.4 / -47.8 | -27.4 / -30.8 | 3.4 [-3.0, 5.1] | -3.91 / -4.17 / -2.21 | -15.5 / -15.4 | -0.07 / 0.04 | 0.258 | 2.24 | 0.0126 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 85 | cex25 | S1 | 80.9 / 79.8 / 81.5 / 67.8 | -62.7 / -64.1 | 1.4 [-2.8, 9.7] | -6.82 / -7.19 / -6.19 | -16.7 / -18.0 | 1.35 / 1.30 | 0.366 | 3.23 | 0.0014 | dmaxdd_8, dmaxdd_ci, cvar_t |
| 85 | cex25 | S2 | 31.7 / 41.1 / 36.3 / 18.6 | -26.8 / -29.0 | 2.2 [-5.3, 4.6] | -3.77 / -4.03 / -3.82 | -10.8 / -11.0 | 1.02 / 1.16 | 0.257 | 2.95 | 0.0026 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 85 | cex25 | S3 (kill-only) | -10.2 / -5.6 / 0.0 / -47.8 | -29.7 / -32.7 | 3.1 [-3.6, 4.5] | -3.61 / -3.90 / -2.21 | -16.6 / -16.5 | -0.19 / -0.02 | 0.284 | 2.30 | 0.0072 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | cex0 | S1 | 87.2 / 87.8 / 84.0 / 67.8 | -62.4 / -65.5 | 3.1 [-2.7, 8.3] | -7.14 / -7.41 / -6.19 | -17.5 / -19.3 | 1.38 / 1.36 | 0.271 | 2.85 | 0.0042 | dmaxdd_8, dmaxdd_ci, cvar_t |
| 250 | cex0 | S2 | 36.7 / 43.7 / 38.6 / 18.6 | -27.3 / -25.7 | -1.5 [-4.2, 5.2] | -4.11 / -4.31 / -3.81 | -9.5 / -10.1 | 1.07 / 1.17 | 0.201 | 3.02 | 0.0022 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 250 | cex0 | S3 (kill-only) | -7.9 / -4.8 / 1.4 / -47.8 | -27.4 / -30.8 | 3.4 [-3.1, 5.1] | -3.91 / -4.17 / -2.21 | -15.5 / -15.4 | -0.07 / 0.04 | 0.258 | 2.24 | 0.0126 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 250 | cex25 | S1 | 81.7 / 81.4 / 81.5 / 67.8 | -62.7 / -62.2 | -0.5 [-3.2, 9.6] | -6.84 / -7.19 / -6.19 | -16.7 / -17.8 | 1.35 / 1.31 | 0.350 | 3.00 | 0.0022 | dmaxdd_8, dmaxdd_ci, cvar_t |
| 250 | cex25 | S2 | 31.7 / 41.1 / 36.3 / 18.6 | -26.8 / -29.0 | 2.2 [-5.3, 4.6] | -3.77 / -4.03 / -3.82 | -10.8 / -11.0 | 1.02 / 1.16 | 0.257 | 2.95 | 0.0026 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 250 | cex25 | S3 (kill-only) | -10.2 / -5.6 / 0.0 / -47.8 | -29.7 / -32.7 | 3.1 [-3.6, 4.5] | -3.61 / -3.90 / -2.21 | -16.6 / -16.5 | -0.19 / -0.02 | 0.284 | 2.30 | 0.0072 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | cex0 | S1 | 87.5 / 87.0 / 84.0 / 67.8 | -62.4 / -65.5 | 3.1 [-2.5, 8.5] | -7.14 / -7.41 / -6.19 | -17.5 / -19.5 | 1.39 / 1.35 | 0.271 | 2.84 | 0.0044 | dmaxdd_8, dmaxdd_ci, cvar_t |
| 1000 | cex0 | S2 | 36.7 / 43.7 / 38.6 / 18.6 | -27.3 / -25.7 | -1.5 [-4.2, 5.3] | -4.11 / -4.31 / -3.81 | -9.5 / -10.1 | 1.07 / 1.17 | 0.201 | 3.02 | 0.0022 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 1000 | cex0 | S3 (kill-only) | -7.9 / -4.8 / 1.4 / -47.8 | -27.4 / -30.8 | 3.4 [-3.1, 5.1] | -3.91 / -4.17 / -2.21 | -15.5 / -15.4 | -0.07 / 0.04 | 0.258 | 2.24 | 0.0126 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| 1000 | cex25 | S1 | 84.2 / 80.4 / 81.5 / 67.8 | -62.7 / -63.6 | 0.9 [-2.6, 10.5] | -6.82 / -7.20 / -6.19 | -16.7 / -17.9 | 1.38 / 1.30 | 0.383 | 3.24 | 0.0010 | dmaxdd_8, dmaxdd_ci, cvar_t |
| 1000 | cex25 | S2 | 31.7 / 41.1 / 36.3 / 18.6 | -26.8 / -29.0 | 2.2 [-5.3, 4.6] | -3.77 / -4.03 / -3.82 | -10.8 / -11.0 | 1.02 / 1.16 | 0.257 | 2.95 | 0.0026 | dmaxdd_8, dmaxdd_ci, cvar_t, cagr_ni |
| 1000 | cex25 | S3 (kill-only) | -10.2 / -5.6 / 0.0 / -47.8 | -29.7 / -32.7 | 3.1 [-3.6, 4.5] | -3.61 / -3.90 / -2.21 | -16.6 / -16.5 | -0.19 / -0.02 | 0.284 | 2.30 | 0.0072 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |

Each component alone (engine, the component as the whole target, range bid off) vs V7ns, 85 USD (4 counted descriptive runs):

| component | fee | window | CAGR comp / V7ns | MaxDD comp / V7ns | CVaR 5% comp / V7ns | Sharpe comp / V7ns |
|---|---|---|---|---|---|---|
| R3 | cex0 | S1 | 90.8 / 86.4 | -59.5 / -65.5 | -6.00 / -7.40 | 1.55 / 1.34 |
| R3 | cex0 | S2 | 23.1 / 43.7 | -30.3 / -25.7 | -3.51 / -4.31 | 0.83 / 1.17 |
| R3 | cex25 | S1 | 79.6 / 79.8 | -62.7 / -64.1 | -6.01 / -7.19 | 1.43 / 1.30 |
| R3 | cex25 | S2 | 14.7 / 41.1 | -35.0 / -29.0 | -3.53 / -4.03 | 0.60 / 1.16 |
| R5 | cex0 | S1 | 72.6 / 86.4 | -48.7 / -65.5 | -5.41 / -7.40 | 1.46 / 1.34 |
| R5 | cex0 | S2 | 16.3 / 43.7 | -27.5 / -25.7 | -3.14 / -4.31 | 0.71 / 1.17 |
| R5 | cex25 | S1 | 68.5 / 79.8 | -49.9 / -64.1 | -5.42 / -7.19 | 1.41 / 1.30 |
| R5 | cex25 | S2 | 13.2 / 41.1 | -29.3 / -29.0 | -3.15 / -4.03 | 0.60 / 1.16 |
| ZCombo | cex0 | S1 | 75.3 / 86.4 | -44.7 / -65.5 | -5.06 / -7.40 | 1.57 / 1.34 |
| ZCombo | cex0 | S2 | 16.2 / 43.7 | -23.9 / -25.7 | -3.12 / -4.31 | 0.70 / 1.17 |
| ZCombo | cex25 | S1 | 70.6 / 79.8 | -46.9 / -64.1 | -5.07 / -7.19 | 1.50 / 1.30 |
| ZCombo | cex25 | S2 | 11.5 / 41.1 | -26.6 / -29.0 | -3.14 / -4.03 | 0.54 / 1.16 |
| EWMAC | cex0 | S1 | 88.8 / 86.4 | -55.5 / -65.5 | -6.90 / -7.40 | 1.45 / 1.34 |
| EWMAC | cex0 | S2 | 22.0 / 43.7 | -47.2 / -25.7 | -4.29 / -4.31 | 0.75 / 1.17 |
| EWMAC | cex25 | S1 | 83.5 / 79.8 | -57.0 / -64.1 | -6.91 / -7.19 | 1.40 / 1.30 |
| EWMAC | cex25 | S2 | 17.6 / 41.1 | -49.1 / -29.0 | -4.31 / -4.03 | 0.64 / 1.16 |

**Blend-family PBO** (CSCV, 16 contiguous blocks, Calmar, cex0, 85 USD, 2014-01-01..2025-12-08, 12870 splits) over C0, C1, C2, C3, C4, C5a, C5b, C6, C7, C8, C9b, C9a, C10a, C10b, B4.3 blend: **0.643** (bar < 0.25; the core-shape gate's C0-C8 family had 0.66-0.78). Family members as rebuilt by lib (whole path 2014-01-02..2025-12-08):

| member | CAGR | MaxDD | CVaR 5% | Calmar | Sharpe |
|---|---|---|---|---|---|
| C0 | 71.0 | -65.5 | -6.57 | 1.084 | 1.28 |
| C1 | 67.6 | -60.5 | -5.55 | 1.117 | 1.35 |
| C2 | 68.8 | -60.5 | -5.72 | 1.138 | 1.35 |
| C3 | 65.1 | -59.5 | -5.35 | 1.093 | 1.35 |
| C4 | 51.6 | -49.4 | -4.80 | 1.044 | 1.26 |
| C5a | 27.6 | -25.3 | -1.97 | 1.093 | 1.48 |
| C5b | 37.1 | -37.2 | -3.00 | 0.997 | 1.37 |
| C6 | 65.1 | -60.9 | -6.24 | 1.069 | 1.25 |
| C7 | 59.2 | -48.7 | -5.02 | 1.214 | 1.34 |
| C8 | 65.6 | -49.4 | -5.30 | 1.326 | 1.37 |
| C9b | 68.1 | -62.5 | -6.86 | 1.090 | 1.20 |
| C9a | 64.8 | -65.0 | -6.72 | 0.997 | 1.20 |
| C10a | 69.2 | -64.9 | -6.74 | 1.065 | 1.23 |
| C10b | 66.4 | -67.5 | -6.63 | 0.984 | 1.22 |
| B4.3 blend | 67.1 | -62.4 | -6.34 | 1.075 | 1.26 |

Blend on the v7z engine (2.5 literal reading, reported): cex0 S1: dCVaR vs v7z 0.434 pts (t 2.32); cex0 S2: dCVaR vs v7z 0.322 pts (t 3.14); cex25 S1: dCVaR vs v7z 0.433 pts (t 2.31); cex25 S2: dCVaR vs v7z 0.319 pts (t 3.12).

Ledger rows a year: 85|cex0: blend 142.0 vs V7ns 52.8; 85|cex25: blend 127.7 vs V7ns 44.6; 250|cex0: blend 153.3 vs V7ns 54.4; 250|cex25: blend 139.7 vs V7ns 46.2; 1000|cex0: blend 164.1 vs V7ns 56.4; 1000|cex25: blend 151.3 vs V7ns 48.4.

## B4.4 books_crypto-H11V: a price-only value input for V7ns's reduced mode

**Outcome-free gate (first).** Spearman rho of each arm's percentile with the MVRV percentile, 2014-01-01..2026-05-23: PL 0.775 (4526 days) -> runs; PL+1y 0.756 (4526 days) -> runs; VWAP 0.948 (4526 days) -> runs.

Quarterly power-law exponent path (origin 2009-01-03), 2014-2026: 2014-01 6.531, 2014-04 6.866, 2014-07 6.968, 2014-10 6.977, 2015-01 6.843, 2015-04 6.623, 2015-07 6.394, 2015-10 6.182, 2016-01 6.020, 2016-04 5.886, 2016-07 5.776, 2016-10 5.684, 2017-01 5.606, 2017-04 5.559, 2017-07 5.561, 2017-10 5.607, 2018-01 5.718, 2018-04 5.815, 2018-07 5.862, 2018-10 5.881, 2019-01 5.862, 2019-04 5.814, 2019-07 5.806, 2019-10 5.816, 2020-01 5.798, 2020-04 5.775, 2020-07 5.750, 2020-10 5.733, 2021-01 5.734, 2021-04 5.784, 2021-07 5.824, 2021-10 5.851, 2022-01 5.884, 2022-04 5.894, 2022-07 5.885, 2022-10 5.854, 2023-01 5.813, 2023-04 5.781, 2023-07 5.756, 2023-10 5.729, 2024-01 5.710, 2024-04 5.703, 2024-07 5.702, 2024-10 5.695, 2025-01 5.695, 2025-04 5.697, 2025-07 5.698, 2025-10 5.701, 2026-01 5.696, 2026-04 5.680, 2026-07 5.661, 2026-10 5.639.

Origin 2010-01-03 (PL+1y): 2014-01 4.073, 2015-01 4.459, 2016-01 4.112, 2017-01 3.956, 2018-01 4.111, 2019-01 4.283, 2020-01 4.308, 2021-01 4.324, 2022-01 4.481, 2023-01 4.481, 2024-01 4.451, 2025-01 4.480, 2026-01 4.516 (every fourth quarter).

C9b-Mayer (the live reduced mode) against full V7ns (C0), 85 USD cex0:

| window | CAGR C0 / Mayer | gap (pts) | Sharpe C0 / Mayer | MaxDD C0 / Mayer | corr(target Mayer, C0) |
|---|---|---|---|---|---|
| S1 | 86.4 / 92.9 | -6.56 | 1.34 / 1.36 | -65.5 / -62.5 | 0.754 |
| S2 | 43.7 / 27.1 | 16.52 | 1.17 / 0.80 | -25.7 / -43.2 | 0.709 |
| S3 | 7.5 / -15.7 | 23.25 | 0.38 / -0.23 | -20.1 / -23.0 | 0.520 |

No gap to recover (gap < 1 point in both S1 and S2): False.

| arm | window | CAGR | MaxDD | Sharpe | gap to C0 CAGR / Sharpe / MaxDD | recovery of Mayer's gap | corr(target, C0) | mean daily log diff vs Mayer (pts/yr) | t | p | failed conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B4.4-PL | S1 | 89.6 | -61.5 | 1.36 | -3.26 / -0.013 / -4.0 | n/a | 0.782 | -1.72 | -0.38 | 0.6468 | recover_50, corr_plus_05, t_38 |
| B4.4-PL | S2 | 42.1 | -30.9 | 1.11 | 1.57 / 0.056 / 5.1 | 0.90 | 0.868 | 11.12 | 1.43 | 0.0906 | t_38 |
| B4.4-PL | S3 (kill-only) | -17.5 | -21.8 | -0.31 | 25.00 / 0.694 / 1.7 | -0.08 | 0.829 | -2.10 | -0.09 | 0.5430 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| B4.4-VWAP | S1 | 88.1 | -61.7 | 1.33 | -1.73 / 0.011 / -3.8 | n/a | 0.726 | -2.53 | -0.47 | 0.6908 | recover_50, corr_plus_05, t_38 |
| B4.4-VWAP | S2 | 39.7 | -32.2 | 1.06 | 3.92 / 0.107 / 6.4 | 0.76 | 0.868 | 9.45 | 1.39 | 0.0982 | t_38 |
| B4.4-VWAP | S3 (kill-only) | -17.9 | -23.0 | -0.31 | 25.37 / 0.694 / 2.9 | -0.09 | 0.829 | -2.55 | -0.23 | 0.6184 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |
| B4.4-PL+1y | S1 | 89.3 | -61.5 | 1.36 | -2.98 / -0.011 / -4.0 | n/a | 0.799 | -1.87 | -0.41 | 0.6548 | recover_50, corr_plus_05, t_38 |
| B4.4-PL+1y | S2 | 42.1 | -30.9 | 1.11 | 1.57 / 0.056 / 5.1 | 0.90 | 0.868 | 11.12 | 1.43 | 0.0906 | t_38 |
| B4.4-PL+1y | S3 (kill-only) | -17.5 | -21.8 | -0.31 | 25.00 / 0.694 / 1.7 | -0.08 | 0.829 | -2.10 | -0.09 | 0.5430 | contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise |

**Input audit (fix round 2, outcome-free; percentiles recomputed on prices cut at 2025-12-08, targets from the registered runs' cached inputs).** The frozen rule uses the value percentile only through its bands: below 0.10 the target is raised to at least 0.75, above 0.90 it is cut to at most 0.5. Days in the bands:

| percentile | S1 days < 0.10 / > 0.90 | S1 range | S2 days < 0.10 / > 0.90 | S2 range |
|---|---|---|---|---|
| PL | 11 / 213 of 2922 | 0.089-0.990 | 0 / 0 of 1438 | 0.139-0.724 |
| PL+1y | 0 / 244 of 2922 | 0.122-0.991 | 0 / 0 of 1438 | 0.154-0.737 |
| VWAP | 277 / 598 of 2922 | 0.001-1.000 | 0 / 0 of 1438 | 0.129-0.896 |
| Mayer (C9b-Mayer, the live reduced mode) | 290 / 53 of 2922 | 0.028-0.949 | 128 / 0 of 1438 | 0.018-0.843 |

**In S2 no price-only percentile enters a band, so none of the three arms uses its input in S2.** Their daily targets are identical on all 1438 S2 days (max abs difference 0.0) and equal C9b with no value override; they differ from C9b-Mayer's target on 119 S2 days, every one a day with Mayer's percentile below 0.10 (2022). Each arm's S2 'recovery' (PL 0.90, VWAP 0.76, PL+1y 0.90) therefore measures dropping Mayer's value override in the 2022 bear market, not a power-law or VWAP signal. The arms' S2 numbers still differ because the engine state carried in from S1 differs (the paths start 2014-01-01): VWAP's S2 daily returns equal Mayer's after 2022-11-19, while PL's differ from VWAP's on 330 S2 days through 2025-12-01; PL's and PL+1y's are identical in S2. In S1 the inputs do act: PL's target differs from Mayer's on 403 days, VWAP's on 685, and the two PL origins differ in band status on 42 days (in target on 23). The verdicts do not change: every arm fails t >= 3.8 in both windows.


F-FALLBACK: Holm over PL and VWAP on the one-sided bootstrap p of the mean log-return difference (largest over S1, S2): B4.4-PL p 0.6468, Holm 1.0000, DSR 0.183; B4.4-VWAP p 0.6908, Holm 1.0000, DSR 0.159; DSR N = 68. Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json); D6.4's tighter gate does not apply.

## B4.5 methodology-H6: the core claim with dependence-robust tests (descriptive)

**(1) Ledoit-Wolf studentized bootstrap of Delta-Sharpe (core - hold)**, 5,000 draws:

| core | fee | window | Sharpe core / hold | Delta-Sharpe | LW statistic | p one-sided | p two-sided | p <= 0.05 survives |
|---|---|---|---|---|---|---|---|---|
| V7ns | cex0 | 2014-01-01..2025-12-08 | 1.276 / 0.933 | 0.344 | 2.75 | 0.0030 | 0.0066 | True |
| V7ns | cex0 | S3 (reported) | 0.039 / -1.128 | 1.169 | 1.82 | 0.0294 | 0.0760 | True |
| V7ns | cex25 | 2014-01-01..2025-12-08 | 1.239 / 0.933 | 0.306 | 2.34 | 0.0088 | 0.0210 | True |
| V7ns | cex25 | S3 (reported) | -0.016 / -1.128 | 1.113 | 1.70 | 0.0418 | 0.1040 | True |
| C9b | cex0 | 2014-01-01..2025-12-08 | 1.204 / 0.933 | 0.272 | 2.65 | 0.0028 | 0.0086 | True |
| C9b | cex0 | S3 (reported) | -0.641 / -1.128 | 0.488 | 0.84 | 0.2090 | 0.4259 | False |
| C9b | cex25 | 2014-01-01..2025-12-08 | 1.121 / 0.933 | 0.188 | 1.85 | 0.0304 | 0.0670 | True |
| C9b | cex25 | S3 (reported) | -0.872 / -1.128 | 0.256 | 0.44 | 0.3423 | 0.6763 | False |

Block sensitivity (fix round 2, item 9; 2 counted variant trials): lib's Ledoit-Wolf test floors the block at 5 (Politis-White gave a shorter block, so 5 was used), while 2.8's bootstrap rule floors it at 10. p one-sided (cex0, 2014-01-01..2025-12-08) at blocks 5 (registered, reproduced exactly) / 10 / 20 / 40: V7ns 0.0030 / 0.0020 / 0.0028 / 0.0014 (LW statistic at block 10 2.76); C9b 0.0028 / 0.0042 / 0.0020 / 0.0048 (LW statistic at block 10 2.61). Without the engine's start-day row (2014-01-01: core 0, hold 3.1%): dSharpe V7ns 0.348 (p 0.0024; block 10: 0.0022), C9b-Mayer 0.276 (p 0.0036; block 10: 0.0044). The conclusion does not depend on either choice.

**(2) Hansen SPA** of 41 cores against hold (daily log-return difference, cex0, 85 USD, 4360 days): consistent p **0.2070** (lower 0.2012, upper 0.2070). Members: V7ns, C9b-Mayer, ensemble (B4.3), C1, C2, C3, C4, C5a, C5b, C6, C7, C8, C9a, C10a, C10b, vc:A_fix35_down, vc:A_fix35_two, vc:A_fix50_down, vc:A_fix50_two, vc:A_fix65_down, vc:A_fix65_two, vc:A_fix80_down, vc:A_fix80_two, vc:A_rel80_down, vc:A_rel80_two, vc:A_rel100_down, vc:A_rel100_two, vc:A_rel125_down, vc:A_rel125_two, vc:B_dd10_f5, vc:B_dd10_f0, vc:B_dd20_f5, vc:B_dd20_f0, vc:B_dd30_f5, vc:B_dd30_f0, vc:CL_b0, vc:CS_b0, vc:CL_b5, vc:CL_b10, vc:CL_b20, vc:Actrl_rv20_fix80_down.

**(3) Model Confidence Set** (90%, T_max, loss -log(1 + r)) over 42 members: included V7ns, C9b-Mayer, ensemble (B4.3), C1, C2, C3, C4, C5b, C6, C7, C8, C9a, C10a, C10b, vc:A_fix35_down, vc:A_fix35_two, vc:A_fix50_down, vc:A_fix50_two, vc:A_fix65_down, vc:A_fix65_two, vc:A_fix80_down, vc:A_fix80_two, vc:A_rel80_down, vc:A_rel80_two, vc:A_rel100_down, vc:A_rel100_two, vc:A_rel125_down, vc:A_rel125_two, vc:B_dd10_f5, vc:B_dd10_f0, vc:B_dd20_f5, vc:B_dd20_f0, vc:B_dd30_f5, vc:B_dd30_f0, vc:CL_b0, vc:CS_b0, vc:CL_b5, vc:CL_b10, vc:CL_b20, vc:Actrl_rv20_fix80_down, hold. Excludes hold: **False**; contains V7ns True, C9b-Mayer True, the ensemble True. Merged exact duplicates: vc:CL_b2 = V7ns, vc:CS_b2 = vc:CS_b0, vc:CS_b5 = vc:CS_b0, vc:CS_b10 = vc:CS_b0, vc:CS_b20 = vc:CL_b20. vol_core specs reproducible with lib: 31; not reproducible: V8_bot, V8_spot (app/v8cand.py is outside the snapshot).

**(4) Masters permutation** (1000 permutations of the engine days 2014-01-01..2025-12-08; inputs rebuilt and both cores rerun on each; cex0, 85 USD): V7ns: real Delta-Sharpe 0.347 (CAGR 71.1%), null mean -0.113 (SD 0.126, 95th pct 0.103; null mean CAGR 33.8%), **p 0.0020**; C9b: real Delta-Sharpe 0.275 (CAGR 68.1%), null mean -0.099 (SD 0.116, 95th pct 0.103; null mean CAGR 35.1%), **p 0.0030**. Identity check (the pipeline on the unpermuted path vs the engine path, max relative difference of daily values): V7ns 0.0e+00, C9b 0.0e+00.

Start-day artifact (fix round 2, item 8): the pipeline's pct_change drops each path's first window day, so the null's hold Sharpe varies across permutations (0.906-0.957, SD 0.0046; identity path 0.929) instead of being constant. With the hold Sharpe held at the identity value the exceedances are unchanged (1 and 2 of 1000; p 0.0020 / 0.0030; null 95th percentile 0.105 / 0.106).

**(5) Random timing** (10,000 paths permuting the runs of constant core target; position = the target in force, applied to the engine-close returns):

| core | fee | timing Sharpe (own target path) | percentile | > 97.5 | random mean / 97.5th pct | runs | mean exposure | engine Sharpe |
|---|---|---|---|---|---|---|---|---|
| V7ns | cex0 | 1.356 | 100.0 | True | 0.831 / 1.111 | 167 | 0.620 | 1.276 |
| V7ns | cex25 | 1.325 | 100.0 | True | 0.807 / 1.085 | 167 | 0.620 | 1.239 |
| C9b | cex0 | 1.257 | 99.9 | True | 0.839 / 1.103 | 168 | 0.635 | 1.204 |
| C9b | cex25 | 1.227 | 99.9 | True | 0.815 / 1.078 | 168 | 0.635 | 1.121 |

**(6) Backcast S0** (cex25, engine from 2011-08-19; the ML part of the target is active from 2011-10-01, A2b):

| core | days | Sharpe core / hold / ensemble | Delta vs hold (sign) | Delta vs ensemble (sign) |
|---|---|---|---|---|
| V7ns | 866 (2011-08-19..2013-12-31) | 2.395 / 2.024 / 2.526 | 0.371 (+) | -0.131 (-) |
| C9b | 866 (2011-08-19..2013-12-31) | 2.741 / 2.024 / 2.526 | 0.717 (+) | 0.215 (+) |

S3 (reported, kill-only reading, contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise): V7ns: Sharpe 0.039 vs hold -1.128; C9b: Sharpe -0.641 vs hold -1.128.

- **V7ns (V7ns):** 'this core beats hold' survives the dependence-robust tests at 5% ((1) and (4) both p <= 0.05).
- **C9b (C9b-Mayer, the live reduced mode):** 'this core beats hold' survives the dependence-robust tests at 5% ((1) and (4) both p <= 0.05).

## Family tests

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

## S3 (kill-only) and contamination

S3 = 2025-12-09..2026-12-08 (B4.4: 2025-12-09..2026-05-23) is in-sample for every question (opened more than 10 times); B4 read it and counted one vault_open. Every S3 number above is kill-only and printed beside the contamination discount (D6.3): an S3 t below 2.59 (NW10 2.94) is consistent with selection noise. The S3 kill applies only to arms whose S1 and S2 rules were met.

## Consequences (2.12)

- **B4.1-A failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.1-B failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.1-C failed:** "how much to bet" has no tested rule; the owner's card shows the f range across priors (B4.1 diagnostic).
- **B4.2-b:** coded limits do not meet the keep criterion. Whether (e) is proposed depends on B4.2-e below.
- **B4.2-e failed; B4.2-off failed:** neither criterion met: the coded limits stay and the audit numbers go to the owner's risk card (the account-level table, core + sleeve + parked cash, with the firing counts and paused days; the sleeve-level cost and MaxDD-cut columns are definition-dependent and are not for the card). The authority freeze (3) is unchanged by any outcome.
- **B4.3 failed:** recorded as an observation record of the core-shape blend family beside C8; adopting a blend stays an owner risk-preference decision.
- **B4.4:** the Mayer fallback stays.
- **B4.5 (descriptive):** the numbers go into the owner's goal card and the report; no trading change.
- No result of B4 creates a guard default or an owner proposal.

## Observations (descriptive; they decide nothing)

- **B4.1.** V7ns's own Kelly fraction is large (mu / sigma^2 between 1.52 and 2.80 on the expanding windows), so the walk-forward half-Kelly cap B binds only in 2017 (0.469) and 2019-2020 (about 0.9) and the full-Kelly cap C only in 2017; from 2021 both are 1 and B and C equal V7ns in S2. Arm A's Harvey-Liu cap (0.752) is almost the fixed 0.75 x V7ns: it cuts S2's daily CVaR 5% by 0.58 points (t 8.75) but costs 5.2 CAGR points, against the 1-point margin, and its Calmar equals the fixed-fraction line's. A risk cut bought by scaling exposure costs return roughly in proportion; the Kelly diagnostic puts half-Kelly at about 0.9 under the Harvey-Liu and haircut priors and 0.23 under Carver's planning SR.
- **B4.2.** At 85 USD the coded day limit (5% of the 85 USD equity at switch-on, 4.25 USD) becomes tight as the sleeve grows, so (b) fires 20.5 / 30.2 times a year in S1 / S2 and the route is paused on 772 of S2's 1,438 days; refreshed daily with the current equity (as the code does) it fires 3.3 / 0.8 times a year. The limits do not cut the ladder's drawdown under any definition, because a pause never sells an open lot. Turning the sleeve off (off) raises the account's CAGR in S1 (122.9 vs 102.3) but worsens its CVaR 5% (t -6.15): the half of the account in the sleeve holds idle cash much of the time. The crash-buy shadow under the same limits stops for good once its drawdown passes 20%: a paused sleeve cannot trade, so its index cannot recover (0 trades in S2).
- **B4.3.** The Zarattini Combo reimplementation matches the paper (Sharpe 1.62 vs 1.58, MaxDD -18.8% vs -19%). The blend lowers daily CVaR in both windows (t 2.81 and 3.02, below 3.8) but its MaxDD gain is 3.1 points in S1 and -1.5 in S2 (bar 8), it gives up 7.0 CAGR points in S2, and it trades about 2.7 times as often. The rebuilt blend family's PBO (0.643) repeats the core-shape gate's 0.66-0.78: which shape looks best in-sample does not carry over.
- **B4.4.** The live reduced mode (C9b-Mayer) beat full V7ns in S1 (CAGR 92.9 vs 86.4) and trailed it by 16.5 points in S2 and 23.2 in S3 (kill-only). PL and VWAP appear to close most of S2's gap (recovery 0.90 and 0.76) but trail Mayer in S1 and S3, and their mean daily log-return gains are far from the money-claim bar (t 1.43 and 1.39 in S2, bar 3.8). The power law's exponent drifted from about 6.5 (2014) to 5.6 (2026) and depends on the origin (about 4.1-4.5 from 2010-01-03), as Baquero-Menezes warn. **Caveat (fix round 2):** in S2 neither price-only percentile ever reaches the 0.10 / 0.90 bands (PL at most 0.724, VWAP at most 0.896), so in S2 every arm is C9b with no value override: the S2 'recovery' measures dropping Mayer's override in the 2022 bear market (Mayer's percentile was below 0.10 on 128 S2 days), not a power-law or VWAP signal, and PL's and VWAP's S2 numbers differ only through the engine state carried in from S1.
- **B4.5.** Both cores beat hold on Sharpe under the dependence-robust tests (Ledoit-Wolf p one-sided 0.0030 / 0.0028, permutation p 0.0020 / 0.0030; their timing beats every or almost every random-timed path), so 'the core beats hold' on risk-adjusted terms survives. On mean log growth it does not: the SPA of every core against hold has p 0.207 and the 90% MCS keeps hold. The core's edge over hold is in Sharpe (lower risk at similar growth), not in statistically separable growth. In S0 at 0.25% both cores beat hold; V7ns trailed the trend ensemble there and C9b-Mayer did not.

## Deviations and interpretations (2.14)

The choices below were fixed in b4_core.py's docstring before the registered run (the full text is there); each is a reading where the PREREG is silent or a departure from its letter:

- **INPUTS FROM EARLIER BATCHES.** B5.3: no haircut (out/B5/B5_3_haircut.json), so the harvest's frozen fill rule (a level fills when a bar's low trades through it by 5 bp) stays; B5.5 failed, so the engine's flat 2 bp spread stays. D6.2: Holm is primary in every family, StepM the cross-check (out/D6/family_test_primary.json). D6.4: program FDR printed beside every family verdict. D6.3: contamination discount beside every S3 number. B3: F-RISK member B3.2-M0 and the F-SLEEVE members' cells are rebuilt from out/B3/*.csv and out/B3/B3_fix1.json (no rerun of B3); B3.2-Mstar was not run.
- **GENERAL (D-B4-1).** Engine = lib_engine.run (V7ns: short 0, no interest, range bid on), 85 USD primary (2.6), price-dependent minimum at 85 and 250 USD, fixed 10 USD at 1,000 USD. Every engine path starts on 2014-01-01 unless an entry says otherwise, S1/S2/S3 are cut from it (as the L.5 benchmarks; at 85 USD the account has grown by S2, D-L18). The target hook is lib_engine.scale_fn ('down', a daily multiplier known at the previous close, product rounded to 0.01) for multipliers and a blend hook (rounded to 0.01) for blends. A difference series that equals its benchmark on every day to within 1e-12 is treated as exactly 0 (its Delta-CVaR, t and p are not computed: est 0, p 1; B3's D-B3-12 rounding-noise rule made explicit before the run). F-RISK's 2.5 rule ('also run on and reported against v7z') is applied in both readings: every F-RISK overlay is compared with v7z (the pass's 'CVaR also better than v7z's at CAGR >= v7z - 1' label), and is also run on the v7z engine (share 0) and reported.
- **B4.1 (D-B4-2).** The cap is a daily multiplier on V7ns's target. Arm A: SR_prior = trials.Trials.haircut (Harvey-Liu, Bonferroni) of V7ns's S1 t-ratio t = SR_day x sqrt(n) (85 USD cex0, 2014-01-02..2021-12-31 daily returns) with N = F-RISK's DSR N (max(77, register + BACKFILL) at the run), SR_prior = t_adj / sqrt(n) x sqrt(365); sigma = SD x sqrt(365) of the same returns; cap_A = max(0, min(1, 0.5 SR_prior / sigma)), in force from the bars of 2022-01-01. Arms B/C: each 1 January Y from 2017 the expanding V7ns daily simple returns from 2014-01-02 to Y-1-12-31: f = mu / sigma^2, S = mu / sigma, T = days, k* = S^2 T / (S^2 T + 1); cap = max(0, min(1, 0.5 k* f)) (B), max(0, min(1, k* f)) (C), in force from the bars of Y-01-01 (before 2017 the multiplier is 1). Benchmarks: V7ns (cap 1), fixed 0.5 / 0.75 x V7ns (the same hook with a constant multiplier), hold, v7z. Calmar line: the arm's Calmar must exceed the Calmar of the fixed-fraction line interpolated linearly in MaxDD between the points (MaxDD, Calmar) of fractions 0.5, 0.75 and 1.0 (beyond the ends: the nearest segment extended). Pass (per window: arm A S2 only; B, C 2018-01-01..2021-12-31 and S2): MaxDD better (point, descriptive); Delta-CVaR > 0 with one-sided paired-bootstrap p < 0.05 and t >= 3.8; CAGR >= V7ns - 1; Calmar above the line; F-RISK gate (SPA p < 0.10 in every window the pass names; Holm primary); F-RISK PBO < 0.25; DSR >= 0.95; S3 kill (2.3); label 'equivalent to removing the range bid' when CVaR is not also better than v7z's at CAGR >= v7z - 1. Turnover (2.6): if the arm has more ledger rows a year than V7ns its pass must hold at cex25 too. Diagnostic (in-sample, labelled, decides nothing): g(f) = 365 x mean log(1 + f r) of V7ns 2014-01-02..2025-12-08 at f in {0.25, 0.5, 0.75, 1.0} with stationary-bootstrap 90% CIs; f* = SR / sigma and f*/2 under Carver's SR 0.24, the Harvey-Liu prior on the whole in-sample span and the backtest SR x 0.75; H9V: per year Y >= 2017 the expanding f_emp = argmax_f mean log(1 + f r) (grid 0..5 step 0.01) vs mu / sigma^2, and both after a 25% SR haircut (mean cut by 25%). 2.11 checks (survivors only): (b) S0 for arm A (its frozen cap on S0, kill if the S0 Delta-CVaR is below -1 SE); (d) cost levels.
- **B4.2 (D-B4-3).** Account = capital C in {85, 250, 1000} USD on 2016-01-01; the harvest sleeve gets C/2 (the frozen D mode's hshare 0.5; no entry fixes the share), the V7ns core (engine, from 2016-01-01) C/2. (off) = V7ns at capital C (the sleeve's budget stays in the core). The sleeve is the frozen unified() D-mode harvest part (lib_engine. harvest_engine arithmetic, ported here with hooks; with every hook neutral it equals lib_engine.harvest_engine, checked on synthetic bars): k, m, widen re-chosen each January by the frozen harvest_walk at the sleeve's fee (cash 500, cap 0.1, as app/engine.py:: harvest_params), the frozen quarterly meta_gate (threshold 0.8, PARAM['gate']), vol = the previous day's 30-day SD, the live lot count N = min(20, floor(value / (minimum x 1.02))) (app/harvest.Ladder.n_allowed) with the 2.6 minimum (85/250 USD: max(10, 0.00026 BTC x price); 1,000 USD: 10). The route's own R3 test (the strike-day rule (2) and the V0.09 test gate) cannot be recomputed by lib: (2) is recorded 'not replayable' and (b) is the loss limits (1) alone; the R3 test gate is absent from every policy. Limits are evaluated once a day at the engine-day close (the day resets at 00:00 UTC): sleeve value V = cash + lots at the close; flows to and from the core are not profit or loss; day loss = max(0, -(V_d - V_{d-1} - net inflow_d)); time-weighted index with flows taken out, drawdown from its peak. (b): breach if the day loss > 5% of the account equity at switch-on (C, PREREG wording; app/authority.py refreshes it daily with the current equity: reported beside as a sensitivity, same run, decides nothing) or the drawdown > 20%. (e): breach if the day loss > 2.5 x sigma-hat_d x max(lots value at d-1's close, at d's close) (sigma-hat = lib.sigma_hat: EWMA before the switch date 2017-12-31, har5_cal_bc after, the forecast for day d) or drawdown > 20% (hard); drawdown > 10% = soft (no new lots, cash stays). A breach on day d pauses the route on day d + 1 (re-evaluated daily): no new lots; at the first bar of a paused day the sleeve's free cash moves to the core (open lots keep their sell orders; cash from lots sold while paused moves at the next paused day's first bar); at the first bar of the first unpaused day the released cash comes back. The released cash earns the V7ns core's daily return while it is in the core (an approximation: the core path itself is not rerun with deposits; as B3's D-B3-3). Firings = pause onsets (a breach day after a day without breach). Sleeve CAGR and MaxDD on the sleeve's time-weighted index (flows out). Account-level P&L forgone per pause episode = sleeve P&L forgone (none minus policy, over the paused days) minus the core's return on the released cash. Decision rule as written, evaluated at 85 USD (primary) cex0 for (b) and (off), cex0 and cex25 for (e); 250 and 1,000 USD reported. F-SLEEVE family: d_t on the account return ((e) vs none, (off) vs (b)); SPA and StepM over B4.2's cells; Holm (lower bound among the run arms: B3's 11 arms with their registered p from out/B3/B3_fix1.json plus B4.2's) / Bonferroni over the 16 planned arms (upper bound) as D-B3-5, because B8.2's guard has not run; PBO on S2 over the F-SLEEVE cells rebuilt from B3's files plus B4.2's; DSR N = max(27, register + BACKFILL). Crash-buy shadow (descriptive, 1 run): the L.6 crash-buy (-4% in 60 minutes, exit +1% or after 240 minutes) on Bitstamp minutes as a sleeve of C/2 with the 2.6 minimum, under the same limits (1) evaluated daily (paused day = no new entry), against no pause.
- **B4.3 (D-B4-4).** Components on px = Coin Metrics PriceUSD before the first engine day (V.build's own convention) + the engine close: R3 and R5 exactly as competitive/scripts/bench.py (the rows of the internal report); Zarattini Combo: for n in {5, 10, 20, 30, 60, 90, 150, 250, 360}, enter (flat -> long) when the close equals the n-day high of closes (including the day), stop = the n-day Donchian midline at entry, raised to the day's midline after each day it is not hit (never lowered), exit when the close is below the stop in force from the previous day; form (a) = share of the 9 models long; form (b) = mean of min(0.25 / sigma90, 2) x position (sigma90 = 90-day SD of daily log returns x sqrt(365)). Carver EWMAC: (EWMA(span f) - EWMA(span s)) / EWM SD of daily price changes (span 35) x the Systematic Trading scalars (4/16 7.5, 8/32 5.3, 16/64 3.75), each capped at +-20, long when their mean > 0. Ensemble = mean of the four exposures (R3, R5, Combo (a), EWMAC); blend target = round(0.5 E5 + 0.5 ensemble of the previous close, 2) on V7ns (range bid on). Fidelity gate first (no blend result exists then): Combo (b), close to close, gross, 2015-01-01..2025-03-19: Sharpe within 1.58 +- 0.10 and MaxDD within 19 +- 3 points; if not met, the code is checked against the paper's rule once; if no bug is found the Zarattini component is dropped (ensemble of three) and every B4.3 result is labelled. Components alone (4 counted descriptive runs): the engine with the component as the whole target, range bid off (share 0). Pass per window (S1, S2) and fee (cex0, cex25) at 85 USD: Delta- MaxDD >= 8 points and the 90% paired-bootstrap CI of Delta-MaxDD above 0 (descriptive conditions); Delta-CVaR p < 0.05 and t >= 3.8; CAGR >= V7ns - 1; F-RISK gate; F-RISK PBO (2.8) < 0.25 and the blend-family PBO (CSCV, 16 blocks, Calmar, cex0, 85 USD, 2014-01-02.. 2025-12-08) over C0, C1, C2, C3, C4, C5a, C5b, C6, C7, C8, C9a, C9b, C10a, C10b and the blend < 0.25; DSR >= 0.95; v7z label; S3 kill. The family as rebuilt by lib: C0 = V7ns, C1 = v7z, C2 = v7q, C3/C4/C5a/C5b = R3 / R5 / R5 x min(1, 0.25 / sigma30) / R5 x min(1, 0.40 / sigma30) as the whole engine target (share 0, the engine's 2% band; the gate used a daily simulator with a 13% band: a deviation from the gate's construction, needed to rebuild them with lib), C6 = 50/50 V7ns + R5 (share 1), C7 = 50/50 v7z + R5, C8 = 50/50 v7z + R3 (share 0), C9a (no on-chain columns), C9b (lib reduced mode), C10a / C10b (on-chain columns lagged 3 / 7 rows), each built with the frozen V.build on a modified copy of frozen/cm_btc.csv written to the scratch folder. 250 and 1,000 USD are reported. 2.11 checks for a survivor: (b) S0 at cex25; (c) cross-asset on ETH, LTC, XRP, BNB, ADA (Binance daily klines): blend of the asset's price-only V7 rule (frozen trend_basket) with the asset's ensemble vs the rule alone, daily close-to-close, 0.25%; (d) specification curve (lookbacks x 0.5 / x 1.5, the three cost levels, start 2014/2016/2018; the 24 decision hours are not available in the daily engine and are recorded not applicable).
- **B4.4 (D-B4-5).** Prices for the power law: Coin Metrics PriceUSD (frozen/cm_btc.csv, unlagged daily prices) before 2011-08-18, the engine close after. PL: OLS of log price on log(days since 2009-01-03) on all closes before the first day of each quarter (first fit when 365 closes exist), the residual of each day under the fit in force, its expanding percentile (pandas rank pct, min 365 residuals). PL+1y: origin 2010-01-03 (days counted from it; closes before it are dropped from the fit). VWAP: engine close / EW VWAP (span 1,461 days, pandas ewm adjust=True, Bitstamp daily BTC volume of the engine day) from 2011-08-18, expanding percentile (min 365). MVRV percentile = the frozen value_percentile's MVRV part (F['mvrv'] lagged one day, expanding rank, min 365). Gate: Spearman rho over 2014-01-01.. 2026-05-23 >= 0.7 or the arm is 'not run: gate'. Runs: lib_engine.reduced_inputs (C9b, value-percentile override) at 85 USD cex0 from 2014-01-01, cut at 2026-05-23 (S3 = 2025-12-09..2026-05-23). Pass per window (S1, S2): recovery = (CAGR_arm - CAGR_Mayer) / (CAGR_C0 - CAGR_Mayer) >= 0.5 (gap > 0); MaxDD >= MaxDD_Mayer - 2 points; corr(target, C0's) >= corr(Mayer's, C0's) + 0.05; t >= 3.8 of the paired- bootstrap mean daily log-return difference vs C9b-Mayer; Holm over PL and VWAP on the one-sided bootstrap p (max over windows) < 0.05; DSR >= 0.95 (sr = per-day Sharpe of the daily return difference, N = max(68, register)); PL+1y's mean difference of the same sign as PL's in S1 and S2; S3 kill on the mean difference. 'No gap to recover' if C9b-Mayer's CAGR gap to C0 < 1 point in both windows.
- **B4.5 (D-B4-6).** 2014-01-01..2025-12-08 at cex0 and cex25 (85 USD); S3 reported. (1) lib_stats.ledoit_wolf_sharpe (5,000 draws); the claim 'beats hold' is one-sided (p_one), p_two beside. (2) SPA (consistent p) of every core variant against hold on the daily log-return difference. (3) MCS 90% (T_max) on the daily loss -log(1 + r) over V7ns, C9b-Mayer, the B4.3 ensemble alone (engine, share 0), hold, C1-C10b and the vol_core specs reproducible with lib (A: HAR-ratio caps from magnitude.walk on rv1 with SPEC start 2012-01-01; B: the drawdown brakes on V7ns's equity; C: band / minimum variants; A_ctrl with rv20); V8_bot and V8_spot need app/v8cand.py, outside the snapshot, and are not reproducible; exact duplicates are merged. (4) Masters permutation: 1,000 permutations (seed lib.seed_of(45), permutation k from default_rng([seed, k])) of the engine days 2014-01-01..2025-12-08 (days before 2014 fixed, later days dropped): each day's 5-minute bars keep their intraday path relative to the previous close and their volumes; the frozen inputs are rebuilt on the permuted path by an exact port of V.build that trains gal_targets once and predicts with and without the on-chain features (C9b), on-chain inputs kept by calendar date; Prep, the cex0 range-bid replay and the engine rerun for V7ns and C9b-Mayer; statistic = Sharpe(core) - Sharpe(hold) of daily returns over the window; p = (1 + #{perm >= real}) / 1,001; the real statistic comes from the identity permutation of the same pipeline (checked against the engine paths). (5) random timing: 10,000 paths that permute the runs of constant core target (days.target) of the core over the window, position = previous day's target, applied to the engine-close returns (0.25%: cost on target changes); the core's own target path through the same arithmetic gives the like-for-like Sharpe whose percentile is reported (the engine Sharpe's percentile beside). (6) S0 backcast at cex25: engine from 2011-08-19 (A2b), cut at 2013-12-31; sign of Delta-Sharpe core - hold and core - ensemble (ensemble alone, engine, share 0).
- **FAMILY TESTS (D-B4-7).** d_t = min(r_b, 0)^2 - min(r_a, 0)^2. A cell's p = the one-sided fixed-b HAC p of its mean d_t; an arm's p = the largest over the cells and windows its pass names (intersection-union). F-RISK is complete here (B3.2-M0 from B3's files, cell 85|cex0, windows 2018-2021 / S2, as B3's own family test; B4.1-A S2; B4.1-B, -C 2018-2021 / S2; B4.3 S1 / S2 at cex0 and cex25): SPA per window on the union of days, Holm over the 5 run arms (primary), StepM cross-check, PBO on S2 over the 6 cells, DSR N = max(77, register + BACKFILL), var_sr = the variance of the per-day Sharpe ratios of the family's S2 cells (floored at 1/n). F-FALLBACK: Holm over PL and VWAP. F-CORECLAIM: descriptive (no alpha).
- **D-B4-8 lib_stats.spa with an observed statistic of 0 (lib defect, not edited).** Hansen's SPA p-value is P*(T* >= T); lib_stats.spa computes P*(T* > T). When every member is worse than its benchmark, T = 0 and lib's p can be anything between 0 and 1 (in development on synthetic series it returned 0.0 for an all-negative family, which would have read as a passed gate). b4_core.spa_p calls lib's guarded spa and sets the three p-values to 1 when T = 0 (the value of the '>=' definition, since T* >= 0 always); every SPA p in this file came through it, and lib's own p is kept beside it in B4.json ('lib_p'). Found and fixed before the registered run. B3's family gates are not affected in their verdicts (its F-SLEEVE windows had T > 0; its F-RISK S1 window had p 0.537 >= 0.10 either way). Reported for the owner / batch L: lib_stats.spa should use '>='. The adversarial verifier confirmed the defect (fix round 2, item 6); the coordinator or batch L should recheck every other batch's SPA gate with T = 0.
- **D-B4-9 Development and pre-run checks.** The simulators and statistics were developed on synthetic series with throw-away registers (b4_core.dev, dev_checks). On real data only inputs were computed before the run: the input-build port (b4_core.build_port) reproduced I['E0'] of V7ns and lib's reduced C9b E0 exactly (max |difference| 0), the quarter flags and the day map; the identity permutation reproduced the 5-minute prices to 1.6e-14 and a random permutation preserved the multiset of daily log returns (2.7e-15); the C9a input build ran once (E0 differs from V7ns's on 1,176 of 5,593 days: an input property) and the value-percentile override of lib_engine.reduced_inputs ran once with the PL percentile (E0 differs from C9b's on 683 days). B4.4's outcome-free gate (Spearman rho of each percentile with the MVRV percentile) was computed in that pre-run check (PL 0.775, PL+1y 0.756, VWAP 0.948: all >= 0.7); the PREREG fixes this gate as outcome-free and first, and the registered run recomputed it. No engine run of an arm, no harvest replay on real bars and no Sharpe, CVaR or permutation statistic on real data was computed before the run. A development-only bug (the C9a/C10 input cache tried to pickle the frozen Prep object) was fixed before the run.
- **D-B4-11 Fix round 1 (B4.2 sleeve metrics; a bug that changes results, 2.14).** The registered run measured the sleeve's CAGR, MaxDD and CVaR on the coded rule's time-weighted index (flows out), which compares a paused, fully invested book with a no-pause book carrying idle cash. b4_fix1.py reran all four B4.2 trials as counted variants (registered before anything was computed) with the sleeve's own money (released cash at 0 return); the breach trigger, every account-level number and the family tests are unchanged (leaf comparison in the Verification log). The registered numbers are kept in the B4.2 section, labelled superseded. A post-hoc third definition (parked cash with the core's return) is printed beside them as a descriptive sensitivity (b4_posthoc.py, no simulation, not a trial); the decision is the same under all three. The B4.2 keep-criterion flags of (e) in S2 at 250 and 1,000 USD change with the definition; (e)'s verdict, decided at 85 USD, does not.
- **D-B4-12 B4.4 with a negative gap in S1.** C9b-Mayer's CAGR was above C0's in S1, so 'recovers >= 50% of C9b-Mayer's CAGR gap' has no gap to recover there; the S1 recovery condition is recorded as not met (the run's rule: a recovery needs a positive gap). The arms fail on t >= 3.8 in both windows in any reading, so the verdict does not depend on it. 'No gap to recover' (both windows below 1 point) does not apply, because S2's gap is 16.5 points.
- **D-B4-13 F-SLEEVE's SPA and StepM on the union of the family (fix round 2; a departure from 2.8 corrected).** PREREG 2.8 runs a family's SPA and StepM per window on the union of its members' days. The registered run and fix round 1 ran F-SLEEVE's over B4.2's 3 cells only (stated in the D-B4-3 docstring but not listed as a departure from 2.8); B3's member cells entered only the PBO and DSR. Fix round 2 runs both on the union of B3's 22 cells and B4.2's 3 in S1 and S2 (each part first reproduces its own published gate). The union gate passes in both windows; no status changes, because Holm over the run arms is 1.0 for B4.2-e and B4.2-off and every B3 member was already 'not met' by Holm. B8.2's guard was not run (gated), so the membership is final. Not a new trial (a family test of registered arms).
- **D-B4-14 Privacy wording in b4_core.py (fix round 2).** One sentence of b4_core.py's module docstring (printed in D-B4-3) described the live account's allocation; it now cites only the frozen D mode's hshare 0.5. The file's SHA-256 changed; its syntax tree without docstrings is identical to the registered file's (checked by b4_fix2.py), so no code changed. The registered run's code hash in the header is the registered file's.
- **D-B4-15 Ledoit-Wolf block floor (fix round 2).** lib_stats.ledoit_wolf_sharpe (batch L) floors its block at 5 days; 2.8's bootstrap rule floors the mean block at 10. B4.5 (1) used lib's rule (block 5). Fix round 2 reports the same test at blocks 10, 20 and 40 as 2 counted variant trials (F-CORECLAIM, descriptive): every one-sided p stays below 0.005. Not edited in lib (batch L's).
- **D-B4-16 Engine start-day row (fix round 2, not rerun).** Engine paths that start on 2014-01-01 have a zero return on that day; it is in arm A's S1 sample (n 2922) and in B4.5 (1)'s series (hold +3.1% that day), and B4.5 (4)'s pct_change drops each permuted path's first window day. Checked without rerunning: cap_A is unchanged to 6 decimals, B4.5 (1)'s p one-sided moves by under 0.001, and the permutation exceedance counts are unchanged with the hold Sharpe held constant. Future runs should drop the start-day row.
- **D-B4-10 Concurrent register.** Other batches appended lines to out/trials.jsonl while B4 was prepared (873 lines at B4's start against 849 a few hours earlier); every DSR N and arm A's Harvey-Liu N were read from the register at run time as max(the planned count, the register's count + BACKFILL).

## Trial records (2.9)

| trial | family | status | sr (t) | n | key (first 16) |
|---|---|---|---|---|---|
| B4.1-A | F-RISK | failed | 8.75 | 1438 | 675c372969ab9b6c |
| B4.1-B | F-RISK | failed | 0.00 | 1438 | c06666a93b5ac023 |
| B4.1-C | F-RISK | failed | 0.00 | 1438 | 8adce91628cf40a9 |
| B4.2-b | F-SLEEVE | coded limits do not meet the keep criterion | -0.79 | 1438 | a20a91ed1892b4d9 |
| B4.2-e | F-SLEEVE | failed | -2.06 | 1438 | d7d2f8889b51e45c |
| B4.2-off | F-SLEEVE | failed | -3.53 | 1438 | b11bdfe7f3337f74 |
| B4.2-crashbuy-shadow | descriptive | ran | n/a | 0 | 2688b72d0bd362fd |
| B4.3 | F-RISK | failed | 3.02 | 1438 | 4ef086cd75ff3afb |
| B4.3-comp-R3 | F-RISK | ran | 3.46 | 1438 | cb5f00cec378de67 |
| B4.3-comp-R5 | F-RISK | ran | 4.66 | 1438 | 30c726a0b907d411 |
| B4.3-comp-ZCombo | F-RISK | ran | 4.47 | 1438 | 52e47bce40207997 |
| B4.3-comp-EWMAC | F-RISK | ran | 0.06 | 1438 | c9a6fee0f0aad096 |
| B4.4-PL | F-FALLBACK | failed | 1.43 | 1438 | 168eea7abf7e083a |
| B4.4-VWAP | F-FALLBACK | failed | 1.39 | 1438 | 34cd75d311c2dcd5 |
| B4.4-PL+1y | F-FALLBACK | ran (robustness arm) | 1.43 | 1438 | ea2f187c9b0c8adc |
| B4.5-1-V7ns | F-CORECLAIM | ran | 2.75 | 4360 | a4326ef7c320f4d8 |
| B4.5-1-C9b | F-CORECLAIM | ran | 2.65 | 4360 | e2c7e1c2c44d14f8 |
| B4.5-4-V7ns | F-CORECLAIM | ran | 0.35 | 1000 | 6b454b3a8d0adad7 |
| B4.5-4-C9b | F-CORECLAIM | ran | 0.28 | 1000 | bf6b4abce09ad208 |
| B4.5-5-V7ns | F-CORECLAIM | ran | n/a | 0 | 279411a0e370e698 |
| B4.5-5-C9b | F-CORECLAIM | ran | n/a | 0 | dd8e35327feca5d1 |
| B4.5-6-V7ns | F-CORECLAIM | ran | n/a | 0 | e92cd3f8cd018b37 |
| B4.5-6-C9b | F-CORECLAIM | ran | n/a | 0 | 578bf2abfab0ffb3 |
| B4.5-2 | F-CORECLAIM | ran | n/a | 0 | af62d34d188bf369 |
| B4.5-3 | F-CORECLAIM | ran | n/a | 0 | c0587d275f22e849 |
| B4.2-b (fix round 1 rerun, variant) | F-SLEEVE | coded limits do not meet the keep criterion | -0.79 | 1438 | 6866252c5640be40 |
| B4.2-e (fix round 1 rerun, variant) | F-SLEEVE | failed | -2.06 | 1438 | e8746da0b1bac4e5 |
| B4.2-off (fix round 1 rerun, variant) | F-SLEEVE | failed | -3.53 | 1438 | 1a23ae0ea211e88b |
| B4.2-crashbuy-shadow (fix round 1 rerun, variant) | descriptive | ran | n/a | 0 | 5540e023dc838872 |
| B4.5-1-V7ns (fix round 2 sensitivity: Ledoit-Wolf at blocks 10, 20, 40 and without the start-day row; variant) | F-CORECLAIM | ran (descriptive) | 2.76 | 4360 | b4016c45850ae8ce |
| B4.5-1-C9b (fix round 2 sensitivity: Ledoit-Wolf at blocks 10, 20, 40 and without the start-day row; variant) | F-CORECLAIM | ran (descriptive) | 2.61 | 4360 | c2bf706277286be2 |

Plus the infrastructure key c5a2066bab4910f9 (family 'infrastructure', not a hypothesis test) and two vault_open lines (vault_2025: the registered run and fix round 1; fix round 2 computed nothing after 2025-12-08 and counted none). Each trial has a 'registered' line, a 'ran' line and, where it has a verdict, a 'passed' / 'failed' line (or 'archived' for a trial not run), all under its own key (trials.count counts each once).

## Files

- research_V0.11/b4_core.py (the registered run; one docstring sentence reworded in fix round 2, code unchanged), b4_fix1.py (fix round 1), b4_fix2.py (fix round 2), b4_posthoc.py (post-hoc descriptive sensitivity), b4_report.py (this file)
- out/B4/B4_fix2.json (fix round 2: B4.4 input audit, the F-SLEEVE union gate with its reproduction checks, the start-day checks, the Ledoit-Wolf block sensitivity)
- out/B4/B4_fix1.json, b42_daily_fix1.csv (fix round 1: B4.2 with the sleeve-money metrics, the leaf comparison with the registered run); out/B4/B4_posthoc.json
- out/B4/B4.json (every number above), RESULTS_B4.md, run_log.txt; daily series: b41_daily_returns.csv, b41_multipliers.csv, b42_daily.csv, b43_daily_returns.csv, b43_family_daily_returns.csv, b43_exposures.csv, b44_daily_returns.csv, b45_permutations.csv
- out/trials.jsonl (appended), out/downloads.jsonl (appended only if a 2.11 cross-asset check ran)
