# RESULTS_D12: batch D12, pre-registered diagnostics of the core and trend (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before the run, after it, and before and after fix rounds 1 and 2: 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab, unchanged). Code: b_D12.py (the registered run; SHA-256 73dbac9b8318ba2d..., not edited after the run), b_D12_fix1.py (fix round 1: one counted D12.1 rerun and a post-run descriptive check; SHA-256 00b84b2be55c7be8..., not edited after it), b_D12_fix2.py (fix round 2, after the adversarial verifier: one counted D12.1 variant with the Ledoit-Wolf studentized CI and one counted rerun of all D12.4 arms; SHA-256 1c4105b6b9f94d7a...), b_D12_report.py (this file). lib.py, b4_core.py and b_D13.py were imported, not edited. Registered run started 2026-12-17 15:25:27 UTC (194.7 s, 2 threads, no download); fix round 1 at 2026-12-17 15:39:14 UTC (347.9 s); fix round 2 at 2026-12-22 00:59:26 UTC (172.5 s, 2 threads, no download). Deterministic entries, family `deterministic` (PREREG sections 14 and 26). Reproduction checks inside the run: the six B4.3 engine runs reproduce out/B4/b43_daily_returns.csv (max |diff| 4.9e-11 on 4,724 days; the file has 10 significant digits) and the harvest sleeve reproduces B4.2's 'none' sleeve at 85 USD (max relative diff 4.8e-10). Reproduction checks in fix round 2: the D12.1 recomputation equals fix round 1 on all 544 leaves (max |diff| 0.0e+00); the D12.4 rerun reproduces every registered window (span, S1, S2, S3) of every source on all 2160 leaves (max |diff| 0.0e+00) and the stored daily file (max relative diff 4.9e-08, the file's 8 significant digits); the harvest again reproduces B4.2 (ok).

## Verdict

| entry | hypothesis | result (as pre-registered) | consequence | register status |
|---|---|---|---|---|
| D12.1 | trend_momentum-H3V (merged H3) | **rule not met at 0%** (G = 0.71; Ledoit-Wolf studentized 95% CI [-0.11, 1.52], the primary method of 2.8; percentile 95% CI [-0.11, 1.50]); met at 0.25% (G = 0.85; studentized [0.01, 1.69]; percentile [0.03, 1.66]); the pre-set reading needs both fees | **equal weights stay** in the forward ensemble (no amendment). Reading-dependent: see the flag below | failed (fix round 2 variant on the studentized CI; the registered run and fix round 1 gave the same on the percentile CI) |
| D12.2 | trend_momentum-H7 | output: over 8 major troughs the trend components forgo 1.93-2.34 log points of the 60-day rebounds and lose 0.52-0.88 in 16 choppy quarters; V7ns forgoes 0.48 and loses 0.26 | output only (feeds the owner's expectations and the H1 component discussion) | ran |
| D12.3 | trend_momentum-H9V | output: V7ns slope 0.72 (non-overlapping 2-year blocks, R² 0.84) / 0.68 (overlapping, NW24 SE 0.11); intercept (SR at zero drift) 0.59 / 0.68; components slope 0.77-0.96 | output only (owner's forward expectations) | ran |
| D12.4 | ml_forecasting-H9 | **edge**: V7ns, crash-buy, ladder, p9_dir0, p9_dir0e, gbm28, analog2; **edge killed in S3**: none; **average exposure**: range-bid, harvest-85, crowd_contra, top_vs_crowd, swing | labels as written; p9_dir0e's S3 kill is read on 2.3's Coin Metrics window (2025-12-09..2026-05-23: excess 26.8%/yr; after it 'S3 kill not applicable (inputs missing)'; on the full S3, the registered reading, it was 'edge killed in S3'); excess is gross of costs for the board sources (net of 2 bp per unit of turnover printed beside; break-even cost printed); reading-dependent for 5 of the 7 edge labels (S2 alone does not exclude 0) | passed (at least one source keeps an edge label; fix round 2 rerun; the registered run gave the same status) |
| D12.5 | books_systematic-H12V | no module has both its monthly and its annual skew 90% CI entirely below 0 (monthly skew is positive for V7ns, the crash-buy, the ladder and the harvest; negative but with a CI across 0 for the range bid) | **the R13 skew budget applies to no module** | failed (budget applies to none) |

Vault: D12.1, D12.2, D12.4 and D12.5 read S3 (2025-12-09..2026-12-08); one vault_open was counted for the run, one more for fix round 1 (D12.1 recomputed its S3 numbers) and one more for fix round 2 (D12.1 and D12.4 recomputed theirs). Every S3 number below is kill-only or descriptive; the contamination discount of D6.3 (2.11 e) is printed beside them: an S3 annualized Sharpe ratio or t below 2.59 is consistent with selection noise (D6.3, K = 145).

Crash registry: no D12 entry uses a crash-registry event (D12.2's troughs are price swing lows defined for this entry, not E/F events of 2.7), so the borderline set of L.1 does not apply here.

### Flags for the owner or the architect (reading-dependent results)

- **D12.1: the decision depends on two readings fixed before the run.** The rule ('fast lose >= 0.3 more Delta-Sharpe than slow with a bootstrap CI excluding 0') was read (a) at both fee levels and (b) with the two-sided 95% CI, because the hypothesis states a two-sided prior; both readings are written in b_D12.py's docstring, which predates the registered run. Under (a)+(b) the rule fails at 0% only (Ledoit-Wolf studentized 95% CI lower bound -0.111; the registered percentile CI gave -0.108) and equal weights stay. With a one-sided 5% reading (the 90% two-sided CI), G clears the bar at both fees (studentized 90% CI at 0%: [0.015, 1.398], one-sided p 0.050; at 0.25%: [0.144, 1.562]; percentile 90% CIs [0.02, 1.38] and [0.15, 1.53]) and the S3 statistic has the same sign at both fees (G_S3 0.37 / 0.58, studentized SE 0.69 / 0.72), so the slow tilt would have been proposed; reading the rule at 0.25% alone would also have proposed it on the symmetric studentized CI and the percentile CI, though not on the equal-tailed studentized CI ([-0.023, 1.667]). The rule also fails at the measured primary fee (0%) alone, so 'equal weights stay' holds under the two most natural readings (both fees, or the measured fee). The registered result is 'equal weights stay'. The point estimates say the decay after 2021-11 sits in the lookbacks of 5 to 30 days (loss 0.30 to 1.15 Delta-Sharpe across the two fees), while 60 to 360 days lost at most 0.08; the 30-day lookback is in SLOW by the entry's own split (<= 20 days fast), which lowers G. Owner or architect review is advised before any later PREREG cites D12.1 either way.
- **D12.4: 5 of the 7 edge labels rest on S1.** The rule was read on each source's whole pre-S3 span (fixed before the run). Read separately in S1 and S2 (both 95% CIs above 0), only V7ns and crash-buy keep the label; the ladder, p9_dir0, p9_dir0e, gbm28 and analog2 have S2 CIs that include 0. The board sources' excess is gross of costs (the entry fixes no cost model). Net of 2 bp per unit of one-way turnover on each source's own grid (the engine's slippage, 2.6; fix round 2, descriptive, decides nothing) the four board edge sources keep span CIs above 0 (lower bounds: p9_dir0 18.4, p9_dir0e 3.0, gbm28 7.7, analog2 6.7 %/yr), but the two hourly p9 books are negative net in S2 (p9_dir0 -15.7, p9_dir0e -14.5 %/yr). The post-run turnover check (decides nothing) shows that p9_dir0's hourly book turns over about 853 times a year one-way and breaks even at about 6.3 bp per unit of turnover and p9_dir0e at about 4.8 bp, both below the 0.25% declared taker fee; gbm28 and analog2 break even at about 24 bp. An 'edge' label here says the timing is not average exposure; it is not a claim that the source pays its costs.
- **D12.4: p9_dir0e's label depends on the S3 window (fix round 2, D-D12-11).** Its three Coin Metrics inputs end on 2026-05-23, and 2.3 cuts S3 for Coin Metrics sources there. On that window its S3 excess is 26.8%/yr (166 days, mean exposure 0.60), so it keeps 'edge'. On 2026-05-24..2026-12-08, after its on-chain inputs stop, the model runs with those features missing (mean exposure 0.47) and its excess is -29.9%/yr; this part is 'S3 kill not applicable (inputs missing)'. On the full S3 (the registered reading) it is -2.4%/yr, which would kill it. Read the 'edge' label with its other caveats: its S2 CI includes 0 (-0.2 [-15.5, 15.7]) and it breaks even at about 4.8 bp per unit of turnover. The register status (passed) does not depend on it.

## D12.1 trend_momentum-H3V: fast vs slow decay of the Zarattini lookbacks

Each lookback n is B4.3's fidelity-gated Zarattini model (entry when the close equals the n-day high, ratcheting Donchian-midline trailing stop), binary, cap 1, position known at the close and held over the next day; cost = fee + 2 bp per unit of exposure change. Engine close (Coin Metrics PriceUSD before 2011-08-18). Delta-Sharpe = SR(model) - SR(hold), annualized with 365 days. PRE = 2015-01-01..2021-10-31, POST = 2021-11-01..2025-12-08. Loss = dSR(PRE) - dSR(POST) (positive: the lookback lost after 2021-11). G = mean loss of {5, 10, 20} - mean loss of {30, 60, 90, 150, 250, 360}. Stationary bootstrap, independent in PRE and POST, the same draws for the ten series and both fees, 5,000 draws, mean block 10 days (the floor; Politis-White on the fast-minus-slow spread). Seed 20261216 + 1201 = 20262417. **Primary CI (fix round 2, D-D12-12): the Ledoit-Wolf studentized time-series bootstrap that 2.8 names for Sharpe differences.** G is a contrast of Sharpe ratios (hold cancels exactly in G), G = c'(SR_PRE - SR_POST) with c = 1/3 on {5, 10, 20} and -1/6 on {30..360}; per-day ratios with the population SD (Ledoit-Wolf 2008); SE by the delta method with a Bartlett HAC of lag b in each window (lib_stats.ledoit_wolf_sharpe's choice), the two windows independent; circular block bootstrap, block b = 10 days in each window, the same draws at both fees, 5,000 draws, seed 20262417; in each draw the natural block-bootstrap SE (block sums, as lib_stats.ledoit_wolf_sharpe) and t* = (G* - G) / SE*. CI = G +- q95(|t*|) SE (symmetric, Ledoit-Wolf 2008); the equal-tailed studentized interval and the registered percentile interval are printed beside. The rule is read on the symmetric studentized CI.

**0% fee + 2 bp** (hold SR: PRE 1.39, POST 0.44, 2015-2025 1.10, 2014 -0.72, S3 -1.13)

| lookback | dSR PRE | dSR POST | loss | loss 95% CI (percentile) | dSR 2015-2025 | dSR 2014 | dSR S3 (kill-only) | exposure 2015-2025 | changes/yr |
|---|---|---|---|---|---|---|---|---|---|
| 5 (fast) | 0.46 | -0.44 | 0.90 | [-0.08, 1.85] | 0.21 | 1.04 | 0.55 | 0.47 | 62.7 |
| 10 (fast) | 0.34 | -0.15 | 0.49 | [-0.54, 1.54] | 0.21 | 1.21 | 1.19 | 0.43 | 31.4 |
| 20 (fast) | 0.46 | -0.06 | 0.53 | [-0.50, 1.54] | 0.33 | 0.46 | 0.94 | 0.42 | 15.5 |
| 30 | 0.46 | 0.16 | 0.30 | [-0.71, 1.31] | 0.38 | 0.72 | 1.40 | 0.41 | 9.9 |
| 60 | -0.07 | 0.31 | -0.37 | [-1.39, 0.66] | 0.05 | 1.07 | 1.46 | 0.41 | 5.7 |
| 90 | -0.11 | 0.11 | -0.22 | [-1.26, 0.84] | -0.04 | -0.22 | 0.44 | 0.43 | 4.0 |
| 150 | -0.15 | -0.14 | -0.02 | [-1.04, 0.99] | -0.14 | 0.72 | -0.39 | 0.47 | 2.9 |
| 250 | -0.00 | -0.07 | 0.07 | [-0.90, 1.02] | -0.01 | 0.72 | 1.13 | 0.51 | 1.6 |
| 360 | -0.02 | 0.15 | -0.17 | [-1.13, 0.76] | 0.04 | 0.72 | 1.13 | 0.52 | 1.1 |

G = 0.706. **Ledoit-Wolf studentized (primary, 2.8):** SE 0.412 (HAC delta method), t = 1.71, 95% CI [-0.111, 1.523], 90% CI [0.015, 1.398]; equal-tailed 95% CI [-0.152, 1.497]; bootstrap p two-sided 0.094, one-sided (G > 0) 0.050 (G with the population SD: 0.7063). Registered percentile bootstrap (beside): SE 0.410; 95% CI [-0.108, 1.498]; 90% CI [0.022, 1.376]. Rule (G >= 0.3 and the 95% CI's lower bound > 0): **not met** on the studentized CI (not met on the percentile CI; not met on the equal-tailed studentized CI). Opposite direction (slow lost >= 0.3 more, CI below 0): not met. S3 (kill-only, PRE vs S3): G_S3 = 0.368 (studentized SE 0.687, 95% CI [-1.330, 2.067]; percentile SE 0.664, 95% CI [-0.849, 1.711]); S3 Delta-Sharpe of the flat lookbacks (250 and 360 held cash all of S3) equals minus hold's S3 Sharpe. Contamination discount (D6.3): 2.59.

**0.25% fee + 2 bp** (hold SR: PRE 1.39, POST 0.44, 2015-2025 1.10, 2014 -0.72, S3 -1.13)

| lookback | dSR PRE | dSR POST | loss | loss 95% CI (percentile) | dSR 2015-2025 | dSR 2014 | dSR S3 (kill-only) | exposure 2015-2025 | changes/yr |
|---|---|---|---|---|---|---|---|---|---|
| 5 (fast) | 0.17 | -0.98 | 1.15 | [0.14, 2.13] | -0.14 | 0.72 | -0.09 | 0.47 | 62.7 |
| 10 (fast) | 0.19 | -0.45 | 0.64 | [-0.42, 1.71] | 0.02 | 1.08 | 0.82 | 0.43 | 31.4 |
| 20 (fast) | 0.39 | -0.22 | 0.62 | [-0.43, 1.65] | 0.23 | 0.37 | 0.75 | 0.42 | 15.5 |
| 30 | 0.42 | 0.06 | 0.35 | [-0.67, 1.38] | 0.32 | 0.68 | 1.29 | 0.41 | 9.9 |
| 60 | -0.09 | 0.26 | -0.35 | [-1.38, 0.68] | 0.01 | 1.04 | 1.38 | 0.41 | 5.7 |
| 90 | -0.13 | 0.07 | -0.21 | [-1.25, 0.86] | -0.06 | -0.24 | 0.39 | 0.43 | 4.0 |
| 150 | -0.17 | -0.16 | -0.01 | [-1.04, 1.00] | -0.15 | 0.72 | -0.43 | 0.47 | 2.9 |
| 250 | -0.01 | -0.08 | 0.08 | [-0.90, 1.04] | -0.02 | 0.72 | 1.13 | 0.51 | 1.6 |
| 360 | -0.02 | 0.14 | -0.16 | [-1.13, 0.77] | 0.03 | 0.72 | 1.13 | 0.52 | 1.1 |

G = 0.853. **Ledoit-Wolf studentized (primary, 2.8):** SE 0.422 (HAC delta method), t = 2.02, 95% CI [0.012, 1.694], 90% CI [0.144, 1.562]; equal-tailed 95% CI [-0.023, 1.667]; bootstrap p two-sided 0.047, one-sided (G > 0) 0.028 (G with the population SD: 0.8530). Registered percentile bootstrap (beside): SE 0.420; 95% CI [0.025, 1.660]; 90% CI [0.150, 1.531]. Rule (G >= 0.3 and the 95% CI's lower bound > 0): **met** on the studentized CI (met on the percentile CI; not met on the equal-tailed studentized CI). Opposite direction (slow lost >= 0.3 more, CI below 0): not met. S3 (kill-only, PRE vs S3): G_S3 = 0.576 (studentized SE 0.719, 95% CI [-1.221, 2.375]; percentile SE 0.693, 95% CI [-0.693, 1.979]); S3 Delta-Sharpe of the flat lookbacks (250 and 360 held cash all of S3) equals minus hold's S3 Sharpe. Contamination discount (D6.3): 2.59.

**Decision: equal weights stay** (on the studentized CI; the registered percentile CI gave the same decision). The rule holds at 0.25% but not at 0%, and the pre-set reading needs both fees; the S3 kill therefore does not apply (it would not have killed: G_S3 > 0 at both fees). 2014 (reported separately): at 0% the fast lookbacks beat hold by 0.46-1.21 Sharpe in a year when hold's Sharpe was -0.72; the 150-360-day models held cash all year (Delta-Sharpe = minus hold's).

## D12.2 trend_momentum-H7: episode attribution of trend crash costs (output only)

Strategies at 85 USD cex0 from 2014-01-01 (engine): V7ns (the L.5 benchmark) and B4.3's components R3, R5, ZCombo (form a), EWMAC as the whole target with the range bid off; the B4.3 ensemble and blend are reference rows. Exposure = the engine's end-of-day exposure (in force during the day). Major troughs: zigzag swing lows (30% reversal) with a decline >= 50% from the preceding swing high, 2014-01-01..2025-12-08; reference: all-time-high drawdown troughs of depth >= 50%. Foregone F = hold's 60-day log return after the trough minus the strategy's (log points; positive = missed rebound). Choppy quarters: the lowest third (16 of 48) of calendar quarters 2014Q1..2025Q4 by Kaufman efficiency ratio of the daily close. Whipsaw W = the strategy's log return in the quarter minus that of a constant exposure at its own mean exposure in the quarter (negative = timing lost).

Major troughs (zigzag): 2014-04-10 (-60% from 2014-01-06); 2014-10-05 (-52% from 2014-06-03); 2015-01-14 (-60% from 2014-11-12); 2018-02-05 (-60% from 2018-01-06); 2018-12-15 (-62% from 2018-07-24); 2020-03-12 (-53% from 2020-02-14); 2021-07-20 (-53% from 2021-04-13); 2022-11-21 (-67% from 2022-03-29). Reference (all-time-high drawdowns >= 50%): 2015-01-14 (-85%); 2018-12-15 (-83%); 2021-07-20 (-53%); 2022-11-21 (-77%). No major trough has its 60 days in S3.

Choppy quarters (ER, BTC log return): 2015Q2 (0.056, 0.074); 2015Q3 (0.070, -0.108); 2016Q1 (0.026, -0.039); 2017Q1 (0.039, 0.102); 2018Q2 (0.032, -0.084); 2018Q3 (0.016, 0.032); 2019Q4 (0.074, -0.149); 2020Q1 (0.035, -0.108); 2021Q4 (0.023, 0.053); 2022Q1 (0.008, -0.017); 2022Q3 (0.011, -0.022); 2023Q2 (0.048, 0.068); 2024Q2 (0.074, -0.128); 2024Q3 (0.006, 0.011); 2025Q1 (0.071, -0.124); 2025Q3 (0.059, 0.063).

| strategy | foregone over 8 major troughs (log pts) | per trough | ATH reference (4 troughs) | whipsaw over 16 choppy quarters (log pts) | per quarter | whipsaw share of the two costs |
|---|---|---|---|---|---|---|
| V7ns | 0.485 | 0.061 | 0.322 | -0.260 | -0.016 | 0.35 |
| R3 | 1.929 | 0.241 | 1.004 | -0.521 | -0.033 | 0.21 |
| R5 | 2.279 | 0.285 | 1.234 | -0.560 | -0.035 | 0.20 |
| ZCombo | 2.326 | 0.291 | 1.226 | -0.644 | -0.040 | 0.22 |
| EWMAC | 2.339 | 0.292 | 0.906 | -0.880 | -0.055 | 0.27 |
| ensemble (reference) | 2.312 | 0.289 | 1.123 | -0.671 | -0.042 | 0.22 |
| blend (reference) | 0.872 | 0.109 | 0.569 | -0.404 | -0.025 | 0.32 |

Per trough: F (log points) / mean exposure over the 60 days / first day with exposure >= 0.5 (- = not within 60 days):

| trough | hold 60-day log return | V7ns | R3 | R5 | ZCombo | EWMAC | ensemble | blend |
|---|---|---|---|---|---|---|---|---|
| 2014-04-10 | 0.58 | 0.28 / 0.65 / 11 | 0.29 / 0.52 / 5 | 0.35 / 0.40 / 41 | 0.45 / 0.28 / 46 | 0.30 / 0.32 / 42 | 0.40 / 0.33 / 42 | 0.31 / 0.50 / 11 |
| 2014-10-05 | 0.14 | 0.10 / 0.51 / 43 | 0.16 / 0.24 / 41 | 0.19 / 0.14 / - | 0.17 / 0.08 / - | 0.35 / 0.17 / 39 | 0.22 / 0.15 / 39 | 0.15 / 0.35 / 39 |
| 2015-01-14 | 0.52 | 0.06 / 0.85 / 1 | 0.44 / 0.32 / 31 | 0.49 / 0.16 / 48 | 0.47 / 0.14 / 56 | 0.39 / 0.25 / 46 | 0.48 / 0.22 / 48 | 0.11 / 0.73 / 1 |
| 2018-02-05 | -0.04 | -0.25 / 0.51 / 1 | -0.02 / 0.43 / 9 | 0.01 / 0.23 / 27 | -0.01 / 0.12 / - | 0.25 / 0.17 / 15 | 0.06 / 0.23 / 15 | -0.21 / 0.45 / 1 |
| 2018-12-15 | 0.12 | 0.03 / 0.79 / 1 | 0.19 / 0.23 / 9 | 0.13 / 0.05 / - | 0.15 / 0.08 / - | 0.12 / 0.00 / - | 0.15 / 0.09 / - | 0.10 / 0.52 / 6 |
| 2020-03-12 | 0.56 | 0.03 / 0.78 / 1 | 0.51 / 0.42 / 29 | 0.49 / 0.22 / 44 | 0.49 / 0.24 / 55 | 0.53 / 0.35 / 28 | 0.51 / 0.31 / 28 | 0.06 / 0.71 / 1 |
| 2021-07-20 | 0.48 | 0.15 / 0.55 / 1 | 0.21 / 0.75 / 4 | 0.37 / 0.46 / 8 | 0.37 / 0.45 / 11 | 0.27 / 0.88 / 7 | 0.30 / 0.63 / 7 | 0.23 / 0.59 / 7 |
| 2022-11-21 | 0.36 | 0.07 / 0.77 / 1 | 0.17 / 0.34 / 22 | 0.24 / 0.17 / 52 | 0.23 / 0.22 / 52 | 0.13 / 0.18 / 24 | 0.19 / 0.23 / 24 | 0.13 / 0.50 / 19 |

Per choppy quarter: W (log points) / exposure changes:

| quarter | hold log return | V7ns | R3 | R5 | ZCombo | EWMAC | ensemble | blend |
|---|---|---|---|---|---|---|---|---|
| 2015Q2 | 0.074 | -0.014 / 5 | -0.006 / 35 | 0.023 / 10 | -0.020 / 7 | 0.066 / 3 | 0.017 / 11 | -0.006 / 8 |
| 2015Q3 | -0.108 | 0.109 / 15 | 0.038 / 33 | 0.013 / 12 | 0.017 / 12 | 0.037 / 1 | 0.018 / 12 | 0.113 / 15 |
| 2016Q1 | -0.039 | -0.097 / 9 | -0.011 / 42 | -0.063 / 16 | -0.045 / 30 | -0.170 / 6 | -0.085 / 21 | -0.097 / 17 |
| 2017Q1 | 0.102 | -0.135 / 17 | -0.036 / 28 | -0.050 / 22 | -0.087 / 34 | -0.230 / 3 | -0.102 / 27 | -0.137 / 29 |
| 2018Q2 | -0.084 | 0.131 / 14 | -0.017 / 42 | 0.010 / 21 | -0.026 / 28 | 0.035 / 2 | 0.001 / 50 | 0.064 / 37 |
| 2018Q3 | 0.032 | -0.126 / 21 | -0.077 / 46 | -0.045 / 17 | -0.064 / 26 | -0.149 / 4 | -0.084 / 54 | -0.105 / 42 |
| 2019Q4 | -0.149 | -0.023 / 20 | -0.082 / 35 | -0.010 / 10 | -0.011 / 23 | -0.080 / 2 | -0.046 / 43 | -0.029 / 39 |
| 2020Q1 | -0.108 | -0.158 / 27 | 0.060 / 32 | 0.043 / 18 | 0.036 / 33 | 0.125 / 2 | 0.065 / 46 | -0.153 / 38 |
| 2021Q4 | 0.053 | -0.038 / 18 | 0.008 / 47 | -0.089 / 28 | -0.084 / 34 | 0.154 / 2 | -0.001 / 59 | -0.029 / 40 |
| 2022Q1 | -0.017 | 0.154 / 17 | -0.043 / 43 | -0.055 / 19 | -0.049 / 29 | -0.138 / 5 | -0.071 / 51 | 0.097 / 43 |
| 2022Q3 | -0.022 | 0.021 / 12 | -0.095 / 38 | -0.087 / 19 | -0.095 / 30 | -0.288 / 6 | -0.140 / 54 | -0.060 / 34 |
| 2023Q2 | 0.068 | -0.039 / 14 | -0.021 / 38 | -0.054 / 17 | -0.048 / 32 | -0.037 / 4 | -0.039 / 55 | -0.047 / 34 |
| 2024Q2 | -0.128 | 0.049 / 19 | -0.074 / 48 | -0.073 / 18 | -0.055 / 32 | -0.096 / 5 | -0.074 / 57 | 0.017 / 47 |
| 2024Q3 | 0.011 | -0.038 / 16 | -0.073 / 46 | -0.079 / 20 | -0.044 / 32 | -0.105 / 5 | -0.075 / 57 | 0.016 / 49 |
| 2025Q1 | -0.124 | -0.069 / 14 | -0.086 / 44 | -0.015 / 15 | -0.060 / 37 | 0.012 / 4 | -0.038 / 56 | -0.050 / 47 |
| 2025Q3 | 0.063 | 0.014 / 3 | -0.006 / 35 | -0.030 / 15 | -0.009 / 29 | -0.015 / 3 | -0.014 / 52 | 0.002 / 39 |

Reading: for the four trend components the rebound missed after major troughs costs 2.7-4.1 times what whipsaw in choppy quarters costs (whipsaw share 0.20-0.27); V7ns is back at >= 0.5 exposure on the first day after 6 of the 8 troughs and forgoes a quarter or less of what the components forgo, while its whipsaw loss is half theirs or less. The blend sits between. This is the trade-off the H1 component choice faces; it is output only.

## D12.3 trend_momentum-H9V: drift attribution (output only)

Rolling Sharpe ratios (daily simple returns, 365-day annualization) of each series regressed on hold's. Non-overlapping: 2014-15, 2016-17, 2018-19, 2020-21, 2022-23, 2024-01-01..2025-12-08 (6 points, classical SE). Overlapping: 730-day windows ending on 121 month ends 2015-12-31..2025-11-30 and 2025-12-08 (Newey-West SE, lag 24; lag 36 beside). Engine runs at 85 USD.

**cex0** (hold's Sharpe 2014-01-01..2025-12-08: 0.93; this batch's engine reruns)

| series | full Sharpe | slope (non-overlap) | SE | intercept | SE | R² | slope (overlap) | NW24 SE | NW36 SE | intercept | NW24 SE | R² |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V7ns | 1.28 | 0.72 | 0.15 | 0.59 | 0.21 | 0.84 | 0.68 | 0.11 | 0.12 | 0.68 | 0.19 | 0.73 |
| R3 | 1.35 | 0.82 | 0.13 | 0.47 | 0.18 | 0.91 | 0.81 | 0.07 | 0.06 | 0.54 | 0.09 | 0.87 |
| R5 | 1.26 | 0.88 | 0.07 | 0.27 | 0.09 | 0.98 | 0.95 | 0.10 | 0.08 | 0.24 | 0.18 | 0.83 |
| ZCombo | 1.34 | 0.77 | 0.11 | 0.47 | 0.15 | 0.92 | 0.87 | 0.11 | 0.10 | 0.37 | 0.19 | 0.78 |
| EWMAC (reference) | 1.26 | 0.70 | 0.12 | 0.51 | 0.17 | 0.89 | 0.74 | 0.07 | 0.08 | 0.47 | 0.12 | 0.86 |
| ensemble (reference) | 1.31 | 0.82 | 0.07 | 0.40 | 0.09 | 0.97 | 0.87 | 0.07 | 0.06 | 0.38 | 0.11 | 0.87 |

**cex25** (hold's Sharpe 2014-01-01..2025-12-08: 0.93; the cex25 series are B4.3's published runs)

| series | full Sharpe | slope (non-overlap) | SE | intercept | SE | R² | slope (overlap) | NW24 SE | NW36 SE | intercept | NW24 SE | R² |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V7ns | 1.24 | 0.74 | 0.15 | 0.55 | 0.21 | 0.85 | 0.70 | 0.09 | 0.10 | 0.62 | 0.17 | 0.76 |
| R3 | 1.21 | 0.85 | 0.14 | 0.28 | 0.19 | 0.91 | 0.84 | 0.07 | 0.06 | 0.35 | 0.10 | 0.85 |
| R5 | 1.20 | 0.90 | 0.07 | 0.18 | 0.10 | 0.97 | 0.97 | 0.10 | 0.09 | 0.14 | 0.19 | 0.82 |
| ZCombo | 1.25 | 0.78 | 0.13 | 0.35 | 0.18 | 0.90 | 0.89 | 0.12 | 0.11 | 0.25 | 0.21 | 0.76 |
| EWMAC (reference) | 1.20 | 0.71 | 0.13 | 0.43 | 0.18 | 0.88 | 0.76 | 0.08 | 0.08 | 0.39 | 0.13 | 0.85 |
| ensemble (reference) | 1.23 | 0.84 | 0.09 | 0.29 | 0.12 | 0.96 | 0.89 | 0.08 | 0.07 | 0.27 | 0.13 | 0.85 |

2-year block Sharpe ratios (cex0): hold 0.00, 2.69, -0.04, 1.60, 0.19, 1.05; V7ns 0.41, 2.59, 0.38, 1.75, 1.34, 1.01; R3 0.79, 2.80, 0.24, 1.87, 0.78, 0.88; R5 0.34, 2.77, 0.39, 1.64, 0.38, 0.97; ZCombo 0.76, 2.69, 0.53, 1.69, 0.47, 0.89.

For the owner's forward expectations: about 72% of a change in BTC's own Sharpe ratio carries into V7ns's (overlapping: 68%), and V7ns's Sharpe at zero drift is about 0.59 (overlapping 0.68). Example: if hold's Sharpe halves from its 2014-2025 level of 0.93 to 0.47, the regression expects V7ns's 2-year Sharpe near 0.93 (against 1.28 in 2014-2025). The trend components lean more on drift (slopes 0.77-0.96, intercepts 0.24-0.54), close to Carver's 0.7-0.9 range for good trend converters (R5's overlapping slope is 0.96); the slopes and intercepts rest on six non-overlapping points and are imprecise.

## D12.4 ml_forecasting-H9: beta vs timing of every timing source

Per source on its own pre-S3 span: excess = mean(r - ebar R) x 365 with ebar = the source's mean daily exposure in the sample (the constant-exposure benchmark), stationary-bootstrap 95% CI; Jensen alpha (OLS r on R, x 365) and Treynor-Mazuy gamma (r on R and R²), Newey-West t (lag max(10, horizon)). Engine and sleeve sources include their simulators' 2 bp costs; the board sources are gross (no cost). Board calls: long when the call leans long (p >= 0.5; lean +1 for the crowd sources), each call holds 1/H of the book over its horizon; the crowd sources read the metrics row of t-2 (D13.3's strict join, the live collector's lag). Rule: 'edge' iff the span's excess > 0 with the 95% CI above 0, then the S3 kill (2.3); otherwise 'average exposure'. Rows marked (ref) and the next-call variants are reference rows and do not decide the status.

| source | label | span | days | ebar | mean return %/yr | average-exposure part %/yr | excess %/yr | 95% CI | fixed-b t | Jensen alpha %/yr (t) | beta | TM gamma (t) | excess S1 [95% CI] | excess S2 [95% CI] | excess S3, kill window (kill-only) | turnover/yr | break-even bp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V7ns | edge | 2014-01-01..2025-12-08 | 4360 | 0.68 | 68.1 | 43.8 | 24.3 | [12.2, 36.7] | 3.50 | 22.9 (3.58) | 0.70 | -0.18 (-0.79) | 23.0 [8.6, 38.0] | 23.9 [2.8, 47.1] | 26.0 [-3.2, 58.0] | 16 | 149.2 |
| range-bid | average exposure | 2014-01-01..2025-12-08 | 4360 | 0.06 | 5.9 | 4.1 | 1.8 | [-5.3, 9.1] | 0.49 | -1.1 (-0.26) | 0.11 | -0.47 (-2.73) | 1.3 [-8.2, 10.1] | 3.0 [-8.1, 15.6] | 4.3 [-28.5, 33.2] | 12 | 15.9 |
| crash-buy | edge | 2014-01-01..2025-12-08 | 4360 | 0.01 | 39.2 | 0.6 | 38.6 | [20.6, 59.2] | 2.63 | 39.5 (5.27) | -0.01 | 0.04 (0.14) | 53.5 [28.6, 80.9] | 7.8 [1.5, 14.4] | 7.9 [-1.5, 19.1] | 172 | 22.5 |
| ladder | edge | 2014-01-01..2025-12-08 | 4360 | 0.09 | 14.5 | 5.9 | 8.6 | [4.6, 13.3] | 2.37 | 7.7 (3.77) | 0.11 | -0.08 (-1.22) | 11.4 [5.6, 18.0] | 1.1 [-0.4, 2.5] | 0.6 [-0.3, 1.7] | 37 | 23.3 |
| harvest-85 | average exposure | 2016-01-02..2025-12-08 | 3629 | 0.39 | 28.5 | 29.8 | -1.3 | [-15.2, 12.0] | -0.20 | -3.1 (-0.45) | 0.41 | -0.44 (-2.12) | -14.9 [-36.4, 5.2] | 2.5 [-7.7, 12.7] | -0.3 [-1.2, 0.7] | 8 | -16.6 |
| harvest-1000 (ref) | average exposure | 2016-01-02..2025-12-08 | 3629 | 0.42 | 24.5 | 32.3 | -7.9 | [-21.0, 4.8] | -0.97 | -6.5 (-1.05) | 0.40 | -0.48 (-2.39) | -8.8 [-26.2, 7.7] | 0.3 [-14.9, 13.7] | 0.6 [-2.0, 3.6] | 7 | -113.6 |
| p9_dir0 | edge | 2016-01-01..2025-12-08 | 3630 | 0.59 | 98.9 | 45.3 | 53.5 | [35.4, 72.7] | 2.96 | 51.8 (6.04) | 0.61 | -0.49 (-3.58) | 87.7 [63.1, 113.3] | 1.9 [-16.4, 20.7] | 22.6 [0.2, 44.5] | 853 | 6.3 |
| p9_dir0 (next-call variant) | edge killed in S3 | 2016-01-01..2025-12-08 | 3630 | 0.59 | 127.9 | 45.3 | 82.5 | [60.2, 104.6] | 3.90 | 81.3 (7.63) | 0.60 | -0.34 (-2.27) | 122.8 [91.7, 155.3] | 21.6 [0.9, 42.4] | -10.9 [-45.0, 21.6] | 2179 | 3.8 |
| p9_dir0e | edge | 2016-01-01..2025-12-08 | 3630 | 0.60 | 79.6 | 46.1 | 33.5 | [17.9, 50.3] | 2.28 | 31.0 (3.88) | 0.63 | -0.80 (-5.14) | 57.4 [32.9, 81.4] | -0.2 [-15.5, 15.7] | 26.8 [-13.7, 67.6] (2.3 Coin Metrics window) | 703 | 4.8 |
| p9_dir0e (next-call variant) | edge | 2016-01-01..2025-12-08 | 3630 | 0.60 | 98.6 | 46.1 | 52.5 | [34.2, 70.7] | 3.72 | 48.7 (5.55) | 0.65 | -0.80 (-4.56) | 79.8 [54.1, 106.5] | 13.7 [-5.1, 33.5] | 19.4 [-38.0, 70.8] (2.3 Coin Metrics window) | 1658 | 3.2 |
| gbm28 | edge | 2014-01-02..2025-12-08 | 4359 | 0.65 | 69.7 | 41.8 | 27.9 | [10.2, 45.2] | 2.96 | 25.0 (2.79) | 0.70 | -0.21 (-0.77) | 33.9 [10.2, 58.6] | 15.8 [-6.5, 37.9] | 12.5 [-30.3, 53.1] | 115 | 24.3 |
| gbm28 (next-call variant) | edge | 2014-01-02..2025-12-08 | 4359 | 0.65 | 69.7 | 41.8 | 27.9 | [10.9, 45.4] | 2.96 | 25.0 (2.79) | 0.70 | -0.21 (-0.77) | 33.9 [9.6, 57.2] | 15.8 [-6.7, 37.1] | 12.5 [-32.7, 54.2] | 115 | 24.3 |
| analog2 | edge | 2014-01-02..2025-12-08 | 4359 | 0.70 | 70.2 | 44.7 | 25.5 | [9.1, 41.5] | 3.29 | 23.8 (2.70) | 0.72 | 0.39 (0.76) | 31.0 [9.4, 52.9] | 14.5 [-6.0, 35.9] | 17.4 [-15.1, 51.3] | 107 | 23.7 |
| analog2 (next-call variant) | edge | 2014-01-02..2025-12-08 | 4359 | 0.70 | 70.2 | 44.7 | 25.5 | [9.5, 41.6] | 3.29 | 23.8 (2.70) | 0.72 | 0.39 (0.76) | 31.0 [9.0, 52.8] | 14.5 [-6.6, 36.0] | 17.4 [-15.0, 50.9] | 107 | 23.7 |
| crowd_contra | average exposure | 2020-12-01..2025-12-08 | 1551 | 0.21 | 22.4 | 13.4 | 9.0 | [-7.6, 26.3] | 0.94 | 11.6 (1.45) | 0.17 | 0.37 (1.12) | 0.9 [-30.5, 34.1] (2.3 Binance window) | 14.9 [-1.5, 32.4] (2.3 Binance window) | 9.6 [-11.7, 31.8] | 10 | 87.5 |
| crowd_contra (next-call variant) | average exposure | 2020-12-01..2025-12-08 | 1519 | 0.21 | 32.4 | 14.3 | 18.1 | [-3.0, 40.0] | 1.66 | 20.9 (1.94) | 0.17 | 0.41 (1.17) | 18.6 [-18.2, 57.1] (2.3 Binance window) | 17.6 [-7.1, 45.2] (2.3 Binance window) | 11.3 [-12.3, 35.3] | 27 | 67.8 |
| top_vs_crowd | average exposure | 2020-12-01..2025-12-08 | 1551 | 0.24 | 20.5 | 15.8 | 4.7 | [-13.3, 23.2] | 0.48 | 8.0 (0.94) | 0.19 | 0.26 (0.76) | -2.0 [-34.7, 31.8] (2.3 Binance window) | 9.8 [-9.5, 31.6] (2.3 Binance window) | 12.0 [-7.7, 31.6] | 12 | 40.4 |
| top_vs_crowd (next-call variant) | average exposure | 2020-12-01..2025-12-08 | 1519 | 0.24 | 25.5 | 16.8 | 8.7 | [-13.1, 32.2] | 0.67 | 13.2 (1.26) | 0.18 | 0.54 (1.45) | 9.6 [-27.8, 49.9] (2.3 Binance window) | 8.1 [-16.2, 35.5] (2.3 Binance window) | 11.1 [-11.7, 33.6] | 33 | 26.5 |
| swing | average exposure | 2017-01-01..2025-12-08 | 3264 | 0.51 | 43.2 | 38.9 | 4.4 | [-15.4, 24.6] | 0.36 | 10.8 (1.20) | 0.43 | -0.36 (-1.56) | 7.7 [-22.3, 38.0] | 8.4 [-10.9, 29.4] | 0.0 [-39.5, 39.9] | 16 | 27.7 |
| swing (next-call variant) | average exposure | 2017-01-01..2025-12-08 | 3264 | 0.51 | 57.8 | 38.8 | 18.9 | [-4.7, 42.8] | 1.30 | 25.3 (2.13) | 0.43 | -0.48 (-1.23) | 17.0 [-20.2, 52.0] | 29.7 [6.1, 53.7] | -11.3 [-48.8, 27.4] | 185 | 10.2 |

S1 and S2 follow 2.3's window for each source's data: the standard split for every source except the two crowd sources and their variants, which read Binance metrics files and use 2.3's Binance window (S1 from the first call, 2020-12-01, to 2023-06-30; S2 2023-07-01..2025-12-08; fix round 2, D-D12-13; their standard-split numbers are in the last table below). S3 excesses are kill-only and are shown on each source's kill window: the full S3 for every source except p9_dir0e and its variant, whose Coin Metrics inputs end on 2026-05-23 (2.3's Coin Metrics window; D-D12-11). Contamination discount (D6.3) 2.59 in annualized Sharpe units. Turnover and break-even (post-run descriptive check, infrastructure, decides nothing; D-D12-8): one-way turnover a year on the source's own grid (engine sources and the harvest: from daily exposure, a lower bound; the ladder: lots of 1/5 of the starting sleeve, approximate); break-even = the extra one-way cost per unit of turnover at which the span's excess would be 0. Board sources recomputed: p9, gbm28, analog2, crowd_contra, top_vs_crowd, swing; not timing sources here: mag_1d, mag_7d, mag_1d_cal (volatility, not direction), ai / ai_local and arena_meta (not reproducible, D13.3), the board's v7 row (= V7ns); the other directional board sources and why they are not here: D-D12-5.

**S3 split at the end of the Coin Metrics data (2.3; fix round 2, D-D12-11).** Every source whose span has an edge label before S3 (the S3 kill applies only to them), on the full S3, on 2.3's Coin Metrics window and after it. The kill window is the full S3 unless the source reads Coin Metrics columns without a coded fallback; the column 'label, Coin Metrics window' applies that window to every source for comparison only.

| source | Coin Metrics inputs | kill window | S3 full: excess [95% CI] (ebar) | 2025-12-09..2026-05-23 | 2026-05-24..2026-12-08 | label, full S3 (registered reading) | label, Coin Metrics window | label as applied |
|---|---|---|---|---|---|---|---|---|
| V7ns | engine (MVRV, active addresses; coded fallback to the 200-day ratio) | 2025-12-09..2026-12-08 | 26.0 [-3.2, 58.0] (0.46, 365 d) | 24.6 [-15.5, 71.3] (0.41, 166 d) | 29.2 [-8.2, 73.7] (0.50, 199 d) | edge | edge | **edge** |
| crash-buy | none | 2025-12-09..2026-12-08 | 7.9 [-1.5, 19.1] (0.00, 365 d) | 13.2 [0.1, 31.0] (0.00, 166 d) | 3.5 [-9.8, 16.7] (0.00, 199 d) | edge | edge | **edge** |
| ladder | none | 2025-12-09..2026-12-08 | 0.6 [-0.3, 1.7] (0.05, 365 d) | 0.7 [-0.8, 3.0] (0.05, 166 d) | 0.5 [-0.6, 1.8] (0.05, 199 d) | edge | edge | **edge** |
| p9_dir0 | none | 2025-12-09..2026-12-08 | 22.6 [0.2, 44.5] (0.59, 365 d) | 16.8 [-13.6, 43.9] (0.59, 166 d) | 27.6 [-4.8, 60.6] (0.60, 199 d) | edge | edge | **edge** |
| p9_dir0 (next-call variant) | none | 2025-12-09..2026-12-08 | -10.9 [-45.0, 21.6] (0.59, 365 d) | 1.5 [-46.9, 49.0] (0.59, 166 d) | -21.1 [-67.0, 20.0] (0.60, 199 d) | edge killed in S3 | edge | **edge killed in S3** |
| p9_dir0e | CapMVRVCur, AdrActCnt, HashRate (no fallback; NaN after 2026-05-25) | 2025-12-09..2026-05-23 | -2.4 [-33.6, 28.1] (0.53, 365 d) | 26.8 [-13.7, 67.6] (0.60, 166 d) | -29.9 [-67.9, 6.2] (0.47, 199 d) (S3 kill not applicable: inputs missing) | edge killed in S3 | edge | **edge** |
| p9_dir0e (next-call variant) | as p9_dir0e | 2025-12-09..2026-05-23 | -19.6 [-65.1, 21.3] (0.53, 365 d) | 19.4 [-38.0, 70.8] (0.60, 166 d) | -55.2 [-121.1, 2.6] (0.47, 199 d) (S3 kill not applicable: inputs missing) | edge killed in S3 | edge | **edge** |
| gbm28 | none | 2025-12-09..2026-12-08 | 12.5 [-30.3, 53.1] (0.58, 365 d) | 43.6 [-5.7, 92.8] (0.52, 166 d) | -11.0 [-76.9, 47.6] (0.63, 199 d) | edge | edge | **edge** |
| gbm28 (next-call variant) | none | 2025-12-09..2026-12-08 | 12.5 [-32.7, 54.2] (0.58, 365 d) | 43.6 [-6.6, 91.0] (0.52, 166 d) | -11.0 [-75.8, 48.1] (0.63, 199 d) | edge | edge | **edge** |
| analog2 | none | 2025-12-09..2026-12-08 | 17.4 [-15.1, 51.3] (0.71, 365 d) | 4.9 [-32.1, 44.4] (0.70, 166 d) | 28.1 [-25.7, 79.4] (0.71, 199 d) | edge | edge | **edge** |
| analog2 (next-call variant) | none | 2025-12-09..2026-12-08 | 17.4 [-15.0, 50.9] (0.71, 365 d) | 4.9 [-32.5, 43.9] (0.70, 166 d) | 28.1 [-24.5, 78.1] (0.71, 199 d) | edge | edge | **edge** |

The engine sources (V7ns, and the range bid, harvest and swing, which are average exposure so the kill does not apply) also read Coin Metrics columns, but the frozen engine replaces a missing MVRV by the 200-day ratio (reverse_bot_v2.value_percentile), so its S3 path after 2026-05-23 is the bot's own coded behaviour, read on the full S3 as in B4; V7ns's label is the same on either window. p9_dir0e has no such fallback: after 2026-05-25 (the 2-day lag) its three on-chain features are missing and the model is a different, unvalidated one. The criterion was fixed by the inputs, not by the outcome, and the registered full-S3 reading is printed beside. p9_dir0's next-call variant reads no Coin Metrics column, so its full-S3 kill stands.

**Board sources net of 2 bp per unit of one-way turnover** (fix round 2, D-D12-13; descriptive, decides nothing, the entry fixes no cost model): the cost is charged on the source's own decision grid at each exposure change (the engine's 2 bp slippage, 2.6; the first exposure, and the first after a day without a call, is entered from cash); S1 and S2 as in the main table. Turnover here is per year of sample days, the unit in which the excess is annualized; for the crowd sources, which have 283 (next-call variants 315) days without a call in their span (dropped from their sample, as in the registered mapping), it is higher than the main table's calendar-year turnover.

| source | turnover per sample year (span) | gross excess span [95% CI] | net excess span [95% CI] | net S1 [95% CI] | net S2 [95% CI] |
|---|---|---|---|---|---|
| p9_dir0 | 853 | 53.5 [35.4, 72.7] | 36.4 [18.4, 55.5] | 70.9 [46.0, 95.7] | -15.7 [-33.9, 2.4] |
| p9_dir0 (next-call variant) | 2179 | 82.5 [60.2, 104.6] | 38.7 [17.6, 60.7] | 79.5 [50.6, 112.6] | -23.0 [-43.7, -2.9] |
| p9_dir0e | 703 | 33.5 [17.9, 50.3] | 19.3 [3.0, 35.2] | 43.3 [19.7, 67.5] | -14.5 [-30.0, 1.2] |
| p9_dir0e (next-call variant) | 1658 | 52.5 [34.2, 70.7] | 19.1 [1.6, 37.5] | 46.4 [21.0, 73.4] | -19.7 [-38.7, -1.1] |
| gbm28 | 115 | 27.9 [10.2, 45.2] | 25.6 [7.7, 43.8] | 31.7 [8.0, 55.5] | 13.3 [-8.5, 35.3] |
| gbm28 (next-call variant) | 115 | 27.9 [10.9, 45.4] | 25.6 [8.0, 42.9] | 31.7 [8.1, 55.4] | 13.3 [-8.5, 34.9] |
| analog2 | 107 | 25.5 [9.1, 41.5] | 23.3 [6.7, 39.9] | 28.8 [7.0, 50.9] | 12.4 [-8.1, 34.3] |
| analog2 (next-call variant) | 107 | 25.5 [9.5, 41.6] | 23.3 [7.1, 40.1] | 28.8 [6.9, 51.4] | 12.4 [-7.9, 33.4] |
| crowd_contra | 12 | 9.0 [-7.6, 26.3] | 8.7 [-7.5, 26.2] | 0.6 [-32.9, 34.8] | 14.7 [-2.1, 32.3] |
| crowd_contra (next-call variant) | 32 | 18.1 [-3.0, 40.0] | 17.4 [-3.3, 39.6] | 17.8 [-20.3, 56.3] | 17.1 [-6.9, 44.6] |
| top_vs_crowd | 14 | 4.7 [-13.3, 23.2] | 4.5 [-13.9, 23.3] | -2.3 [-35.7, 32.1] | 9.5 [-9.5, 30.5] |
| top_vs_crowd (next-call variant) | 39 | 8.7 [-13.1, 32.2] | 7.9 [-13.9, 30.8] | 8.7 [-29.6, 49.3] | 7.4 [-17.0, 33.9] |
| swing | 16 | 4.4 [-15.4, 24.6] | 4.1 [-14.9, 24.2] | 7.3 [-22.9, 36.8] | 8.1 [-11.0, 29.3] |
| swing (next-call variant) | 185 | 18.9 [-4.7, 42.8] | 15.2 [-8.8, 39.1] | 13.1 [-23.5, 49.4] | 26.3 [2.5, 49.9] |

**Crowd sources: 2.3's Binance window against the standard split** (fix round 2, D-D12-13). The labels read the whole span and are the same either way.

| source | S1 2.3 (2020-12-01..2023-06-30) | S2 2.3 (2023-07-01..2025-12-08) | standard S1 (2020-12-01..2021-12-31) | standard S2 (2022-01-01..2025-12-08) |
|---|---|---|---|---|
| crowd_contra | 0.9 [-30.5, 34.1] (659 d) | 14.9 [-1.5, 32.4] (892 d) | -8.7 [-48.5, 29.2] (396 d) | 15.1 [-2.3, 34.1] (1155 d) |
| crowd_contra (next-call variant) | 18.6 [-18.2, 57.1] (627 d) | 17.6 [-7.1, 45.2] (892 d) | 0.7 [-50.0, 50.5] (396 d) | 24.2 [2.2, 48.8] (1123 d) |
| top_vs_crowd | -2.0 [-34.7, 31.8] (659 d) | 9.8 [-9.5, 31.6] (892 d) | -9.2 [-47.4, 29.1] (396 d) | 10.5 [-8.6, 31.6] (1155 d) |
| top_vs_crowd (next-call variant) | 9.6 [-27.8, 49.9] (627 d) | 8.1 [-16.2, 35.5] (892 d) | -5.1 [-51.1, 40.4] (396 d) | 14.4 [-9.1, 39.4] (1123 d) |

Reading. V7ns earns about 24 points a year more than a constant exposure at its own average exposure (0.68), in S1 and in S2 separately; its Treynor-Mazuy gamma is not significant, so the excess is not convex timing but a lower beta with a positive alpha. The crash-buy's excess is timing in both windows (net of the simulator's 2 bp spread), but its S2 size is about a seventh of its S1 size. The ladder, p9_dir0, p9_dir0e, gbm28 and analog2 keep the label on the whole span while their S2 CIs include 0; net of 2 bp per unit of turnover the four board edge sources keep span CIs above 0, but the hourly p9 books are negative net in S2 and would not survive the declared 0.25% fee. p9_dir0e keeps its label on 2.3's Coin Metrics S3 window and would have lost it on the full S3 (the S3 after its inputs stop is not applicable); its excess after 2026-05-23 comes from a model running without its on-chain features. The range bid, the harvest, the two crowd sources and the swing are average exposure; the range bid and the harvest show negative Treynor-Mazuy gamma (t -2.73 and -2.12), the short-volatility shape a dip-buying sleeve is expected to have.

## D12.5 books_systematic-H12V: skew of every module at matched horizons

Non-overlapping blocks of 1, 7, 30 and 365 days anchored at the span's end (2025-12-08), returns compounded (the range bid, a difference of account returns, summed). Skew = adjusted Fisher-Pearson G1; 90% CI = stationary bootstrap of the block series (mean block max(Politis-White, ceil(10/h)), 5,000 draws); trimmed = G1 without the k = max(1, floor(1% n)) largest and smallest blocks; Bowley quartile skew and the overlapping-window skew for reference. Rule: the R13 skew budget applies only if the 30-day and 365-day CIs both lie entirely below 0.

| module | horizon | blocks | skew | 90% CI | trimmed | Bowley | overlapping |
|---|---|---|---|---|---|---|---|
| V7ns | 1 d | 4360 | -0.23 | [-1.23, 0.62] | 0.18 | 0.19 | n/a |
| V7ns | 7 d | 622 | 0.94 | [0.34, 1.46] | 0.89 | 0.14 | 0.91 |
| V7ns | 30 d | 145 | 2.18 | [1.17, 2.63] | 1.94 | 0.09 | 2.08 |
| V7ns | 365 d | 11 | 3.14 | [-0.62, 3.22] | 0.17 | -0.36 | 2.68 |
| range-bid | 1 d | 4360 | -1.71 | [-4.33, 0.80] | 1.20 | 0.00 | n/a |
| range-bid | 7 d | 622 | -0.84 | [-2.19, 1.22] | 0.98 | -0.16 | -0.75 |
| range-bid | 30 d | 145 | -1.92 | [-3.70, 2.14] | 1.46 | 1.00 | -0.55 |
| range-bid | 365 d | 11 | 0.00 | [-0.91, 0.83] | -0.44 | 0.16 | -0.60 |
| crash-buy | 1 d | 4360 | 1.84 | [-1.73, 5.16] | 3.23 | n/a | n/a |
| crash-buy | 7 d | 622 | 2.60 | [-0.52, 4.42] | 3.28 | 1.00 | 2.69 |
| crash-buy | 30 d | 145 | 2.87 | [2.07, 3.76] | 3.15 | 0.39 | 3.23 |
| crash-buy | 365 d | 11 | 1.28 | [0.03, 3.01] | 1.78 | 0.90 | 2.38 |
| ladder | 1 d | 4360 | 0.56 | [-1.17, 2.35] | 0.81 | 0.16 | n/a |
| ladder | 7 d | 622 | 1.82 | [0.55, 2.78] | 1.29 | 0.23 | 1.76 |
| ladder | 30 d | 145 | 1.28 | [0.35, 2.10] | 1.62 | 0.31 | 1.93 |
| ladder | 365 d | 11 | 2.24 | [-0.68, 2.64] | 0.02 | -0.23 | 1.54 |
| harvest-85 | 1 d | 3629 | -0.76 | [-2.17, 0.59] | 0.24 | 0.31 | n/a |
| harvest-85 | 7 d | 518 | -0.17 | [-0.94, 0.72] | 0.40 | 0.48 | -0.14 |
| harvest-85 | 30 d | 120 | 0.68 | [0.14, 1.17] | 0.83 | 0.61 | 0.28 |
| harvest-85 | 365 d | 9 | 0.66 | [-0.73, 1.57] | 0.38 | 0.50 | 1.12 |
| harvest-1000 (ref) | 1 d | 3629 | -1.00 | [-2.74, 0.66] | 0.13 | 0.12 | n/a |
| harvest-1000 (ref) | 7 d | 518 | -0.26 | [-1.05, 0.63] | 0.15 | 0.09 | -0.38 |
| harvest-1000 (ref) | 30 d | 120 | 0.01 | [-0.92, 0.96] | -0.10 | 0.05 | -0.08 |
| harvest-1000 (ref) | 365 d | 9 | -0.60 | [-1.65, 0.54] | -1.12 | -0.27 | -0.21 |
| v7z (ref) | 1 d | 4360 | 0.54 | [0.05, 1.05] | 0.20 | 0.17 | n/a |
| v7z (ref) | 7 d | 622 | 1.30 | [0.86, 1.67] | 1.03 | 0.18 | 1.37 |
| v7z (ref) | 30 d | 145 | 2.32 | [1.41, 2.76] | 2.13 | 0.25 | 2.15 |
| v7z (ref) | 365 d | 11 | 3.05 | [-0.44, 3.16] | 0.08 | -0.38 | 2.24 |

| module | span | R13 budget applies | S3 skew 1 d [90% CI] | S3 7 d | S3 30 d (12 blocks) |
|---|---|---|---|---|---|
| V7ns | 2014-01-01..2025-12-08 | no | -0.37 [-2.42, 1.85] | 0.00 [-1.94, 2.48] | -1.17 [-1.82, 0.92] |
| range-bid | 2014-01-01..2025-12-08 | no | -1.02 [-5.95, 5.98] | -3.83 [-4.11, 4.67] | -1.18 [-3.31, 3.14] |
| crash-buy | 2014-01-01..2025-12-08 | no | 4.35 [-3.65, 11.60] | 1.25 [-2.53, 5.06] | 2.15 [0.66, 3.12] |
| ladder | 2014-01-01..2025-12-08 | no | 0.55 [-0.96, 2.05] | 0.27 [-0.68, 1.01] | -0.71 [-1.64, 0.26] |
| harvest-85 | 2016-01-02..2025-12-08 | no | -0.48 [-1.13, 0.46] | 0.19 [-0.91, 1.08] | -0.62 [-1.58, 0.34] |
| harvest-1000 (ref) | 2016-01-02..2025-12-08 | no (reference row) | -0.49 [-1.12, 0.48] | 0.18 [-0.90, 1.07] | -0.64 [-1.57, 0.33] |
| v7z (ref) | 2014-01-01..2025-12-08 | no (reference row) | 1.70 [-0.03, 2.61] | 2.23 [-1.00, 3.08] | -0.00 [-0.91, 1.45] |

Reading. At the monthly horizon V7ns, v7z, the crash-buy, the ladder and the 85 USD harvest have positive skew with CIs above 0; the range bid's monthly skew is negative but its CI crosses 0; nothing is significantly negative at the monthly horizon, so the budget applies to no module. Daily skew is negative for V7ns, the range bid and the harvest (point estimates; CIs cross 0); for V7ns and the harvest it turns positive by the monthly horizon (Carver's pattern), while the range bid's stays negative at every horizon up to a month. The annual horizon has only 9-11 blocks; its CIs are wide and their upper ends sit near the point estimates (a small-sample percentile bootstrap of a skew), so the annual condition carries little information either way.

## Deviations and choices the PREREG leaves open (2.14)

- **D-D12-1 Choppy windows (D12.2).** The entry names 'pre-listed choppy windows' but the PREREG lists none. The list was fixed in b_D12.py before the run from BTC prices only, by a mechanical rule: the lowest third (16 of 48) of calendar quarters 2014Q1..2025Q4 by Kaufman efficiency ratio of the daily engine close; no strategy number was computed before it.
- **D-D12-2 Major troughs (D12.2).** 'Defined ex post as the largest drawdown troughs' gives no size. Fixed before the run: zigzag swing lows with a 30% reversal and a decline >= 50% from the preceding swing high (8 troughs, including the V-shaped 2020-03-12), with all-time-high drawdown troughs >= 50% (4) printed as the reference definition.
- **D-D12-3 Bars and paths of the sleeves (D12.4, D12.5).** D12.5 names '5-minute logs from replays'. The crash-buy and the ladder are the L.6 minute rules, so they replay on 1-minute Bitstamp bars (as B3.4, D-B3-4); the engine and the harvest run on 5-minute bars. The sleeves are one continuous path from 2014-01-01 (S1 reproduces B3.4's no-stop sleeve file exactly; in S2 the ladder differs from B3.4's because B3.4 restarted each window flat while here it carries its 2021 lots), sleeve-level fractions with the minimum-order check off (as B3.4); the harvest is B4.2's 'none' sleeve at 85 USD (1,000 USD reported).
- **D-D12-4 D12.1 readings.** Cost = fee + 2 bp per unit of exposure change (the engine's slippage, 2.6); the rule is read at both fee levels (the measured 0% and the declared 0.25%) and with the two-sided 95% CI because H3V states a two-sided prior; the S3 kill (2.3) applies only to a rule met at both fees. These readings decide the result (flag above). The CI method was the percentile stationary bootstrap in the registered run; fix round 2 adds the Ledoit-Wolf studentized CI that 2.8 names as primary (D-D12-12).
- **D-D12-5 D12.4 sources and mapping.** 'Board forecasters' = the directional board sources D13.3 recomputed (p9_dir0, p9_dir0e, gbm28, analog2, crowd_contra, top_vs_crowd, swing), extended to 2026-12-08; the crowd sources on D13.3's strict join (row t-2 on day t), because D13.3 found the current join a data fault for top_vs_crowd and the live collector has that lag. A long-leaning call holds a long position, any other call cash, each call 1/H of the book over its horizon (next-call variant reported); no cost model (the entry fixes none; see D-D12-8). The rule is read on each source's whole pre-S3 span with the S3 kill; S1 and S2 are reported (flag above). Each source starts at its first call: gbm28 and analog2 from 2014-01-02 (D13.3 scored them from 2016), p9 from 2016-01-01, swing from 2017-01-01, the crowd sources from 2020-12-01, the harvest from 2016-01-02. The next-call variants of gbm28 and analog2 equal their primary mapping (H = 1) and differ only in bootstrap draws. **Directional board sources not in D12.4 (fix round 2; listed after the verifier found them unnamed; adding sources cannot change the register status, which is passed):** comb1 / comb7 / comb30 (the combined direction forecast: not reproducible here, its learning layer app/learner.py with data/updates and learn/oos.pkl is outside the batch-L snapshot and its inputs are owner-PC files; D13.3 did not run it either); ai, ai_local and arena_meta (not reproducible: model calls and an owner key, the fear-and-greed index that is not reachable, a state-dependent population; D13.3); brain (app/brainshadow.py) and planner (the P9 plans of app/pathmodel.py: D13 ported only pathmodel's direction features for p9): plan sources (entry and exit levels, not a probability), modules outside the batch-L snapshot that would need porting, and a plan has no exposure mapping in the entry; scen4 / scen24 (app/scen.py, app/scenlive.py), analog_1d / 7d / 30d (app/analog.py) and the tf28_<frame> learners (app/learn28.py; only tf28.py is in the snapshot): modules outside the batch-L snapshot that would need porting with their walk-forward state, which D13.3 also did not recompute (out of scope there: no cross-timeframe join). These omissions are a scope limit of D12.4, not a finding about those sources.
- **D-D12-6 Exposures.** Engine sources (V7ns, v7z, components): the end-of-day exposure is taken as the exposure in force during the day (the daily target is set at the day's first bars from the previous close). Harvest: lots value / sleeve value at the previous close. Crash-buy: the day's share of minutes in position; ladder: the day's mean position value over equity. Range bid: the V7ns - v7z return and exposure differences. Only the mean exposure enters the constant-exposure benchmark, so the timing convention moves the D12.4 numbers by at most one day's exposure change in the mean.
- **D-D12-7 Bug found after the run, fixed with a counted rerun (D12.1).** b_D12's Sharpe functions returned 'missing' for an all-zero return series, so a lookback that held cash for a whole window had no Delta-Sharpe (2014: 150, 250, 360; S3: 250, 360) and G_S3 was missing. Fixed in b_D12_fix1.py (b_D12.py is unchanged): the Sharpe ratio of an all-zero series is 0 (cash, no cost). D12.1 was rerun once with the registered code, seeds and draws as a counted variant (2.9) plus one vault_open. Leaf-by-leaf against the registered result: 544 leaves, 36 missing values filled, 2 changed (the two S3 'same sign' flags, false only because G_S3 was missing), max |difference| on existing numbers 0.0e+00. The decision did not change (the rule fails at 0% in PRE vs POST, where no lookback was flat). The registered result is kept in D12.json under superseded.
- **D-D12-8 Post-run descriptive check (D12.4).** Added after the run and registered as infrastructure (decides nothing): one-way turnover and the break-even cost per unit of turnover of every D12.4 source, because the entry's excess is gross of costs for the board sources and an 'edge' label could otherwise be read as a money claim. No label was changed by it.
- **D-D12-9 D12.3 inputs.** cex0 uses this batch's engine reruns (which reproduce B4.3's files); cex25 uses B4.3's published cex25 component returns and the L.5 V7ns cex25 benchmark. D12.3 has no S3 part (the entry gives no window; section 14: windows end before S3).
- **D-D12-10 Seeds (a note, not a departure).** Seeds are lib.seed_of(1201..1205) = 20261216 + 1201..1205 for D12.1-D12.5, the convention D13 used (1301-1304).
- **D-D12-11 S3 kill window for Coin Metrics inputs (D12.4; fix round 2, found by the verifier after the outcomes were seen).** 2.3 cuts S3 for Coin Metrics sources at 2026-05-23 (lib.WINDOWS['coinmetrics']); the registered run read every source's S3 kill on the full S3. p9_dir0e (and its next-call variant) reads CapMVRVCur, AdrActCnt and HashRate (frozen/cm_btc.csv, last non-empty row 2026-05-23, lagged 2 days), with no coded fallback, so its S3 kill is now read on 2025-12-09..2026-05-23 and its S3 after 2026-05-23 is 'S3 kill not applicable (inputs missing)'. The engine sources keep the full S3 (the frozen engine's coded MVRV fallback, as in B4). This changes p9_dir0e's label from 'edge killed in S3' to 'edge' (and its variant's); no other label changes, and the register status (passed) does not change. 2.14: all D12.4 arms were rerun once as a counted variant (key 12f7d865e4a997b8) with the registered code and seeds; the registered windows reproduce exactly (0 of 2160 leaves changed, max |diff| 0.0e+00); the registered result is kept in D12.json under superseded. Both readings are printed (table above).
- **D-D12-12 Ledoit-Wolf studentized CI (D12.1; fix round 2).** 2.8 names the Ledoit-Wolf studentized time-series bootstrap as the primary method for Sharpe differences; the entry only says 'bootstrap CI', so 2.8's default applies, and the registered run used a percentile stationary bootstrap without recording the departure. Fix round 2 computes the studentized CI (method in the D12.1 section) as a counted variant (key 83933c3235aea83c) and reads the rule on it; the percentile CI is printed beside. The recomputation of D12.1 equals fix round 1 on all 544 leaves. The decision is the same: at 0% the studentized 95% CI is [-0.111, 1.523] (rule not met), at 0.25% [0.012, 1.694] (met); the rule needs both fees, so equal weights stay. The verifier's independent studentized stationary bootstrap gave [-0.088, 1.489] and [0.038, 1.659], the same decision.
- **D-D12-13 Reporting windows and costs of D12.4 (fix round 2).** (a) The crowd sources read Binance metrics files, so their S1 and S2 now follow 2.3's Binance window (S1 2020-09-01..2023-06-30 from their first call on 2020-12-01, S2 2023-07-01..2025-12-08; lib.WINDOWS['binance_deriv']) instead of the standard split, which the registered run used for every source; both are printed and no label depends on them (the labels read the whole span; the crowd sources are average exposure either way). gbm28, analog2 and swing keep the standard split: they run from 2014 or 2017 on Bitstamp prices and take Binance funding as one input among many (gbm28 and analog2 drop it by their own >50% coverage rule, D13.3); the funding cache ends on 2026-11-30, so the swing's last 8 S3 days run without it (the swing is average exposure, so the S3 kill does not apply to it). (b) Descriptive, decides nothing: the board sources' excess net of 2 bp per unit of one-way turnover on their own grid, with its bootstrap CI (seeds 20262420 + 100000 + 10 i + k, i the source's position, k the window). The whole-span reading of the edge rule and the gross-of-cost board sources remain reading choices fixed before the run.

## Trial records (2.9)

Register: out/trials.jsonl (written through trials.Trials). Every D12 line:

| time (UTC) | key | kind | family | name | status | n | note |
|---|---|---|---|---|---|---|---|
| 2026-12-17 15:25:27 | 8df008ddebf9680b | test | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | registered |  |  |
| 2026-12-17 15:25:27 | 1b4017f42eb21f4a | test | deterministic | D12.2 trend_momentum-H7: episode attribution of trend crash costs (batch D12) | registered |  |  |
| 2026-12-17 15:25:27 | a665d855b34ade5f | test | deterministic | D12.3 trend_momentum-H9V: drift attribution of trend Sharpe (batch D12) | registered |  |  |
| 2026-12-17 15:25:27 | 10936e11e056705d | test | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | registered |  |  |
| 2026-12-17 15:25:27 | 68f35c2be31badff | test | deterministic | D12.5 books_systematic-H12V: skew of every module at matched horizons (batch D12) | registered |  |  |
| 2026-12-17 15:25:27 | vault_open|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 | ran |  |  |
| 2026-12-17 15:28:42 | 8df008ddebf9680b | test | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | ran | 3995 | D12 run |
| 2026-12-17 15:28:42 | 1b4017f42eb21f4a | test | deterministic | D12.2 trend_momentum-H7: episode attribution of trend crash costs (batch D12) | ran | 8 | D12 run |
| 2026-12-17 15:28:42 | a665d855b34ade5f | test | deterministic | D12.3 trend_momentum-H9V: drift attribution of trend Sharpe (batch D12) | ran | 121 | D12 run |
| 2026-12-17 15:28:42 | 10936e11e056705d | test | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | ran | 69322 | D12 run |
| 2026-12-17 15:28:42 | 68f35c2be31badff | test | deterministic | D12.5 books_systematic-H12V: skew of every module at matched horizons (batch D12) | ran | 29058 | D12 run |
| 2026-12-17 15:28:42 | 8df008ddebf9680b | test | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed | 3995 | passed = slow tilt proposed; failed = equal weights stay |
| 2026-12-17 15:28:42 | 10936e11e056705d | test | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | passed | 69322 | passed = at least one source keeps an edge label; failed = none |
| 2026-12-17 15:28:42 | 68f35c2be31badff | test | deterministic | D12.5 books_systematic-H12V: skew of every module at matched horizons (batch D12) | failed | 29058 | passed = the R13 skew budget applies to at least one module; failed = none |
| 2026-12-17 15:33:26 | 616aa7d28f5e178b | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | registered |  | fix round 1 rerun (2.14): zero-variance Sharpe of a cash-only lookback |
| 2026-12-17 15:33:26 | b988f5d99f62ad52 | research | infrastructure | batch D12 post-run descriptive check: one-way turnover and break-even cost of the D12.4 timing sources; decides nothing | registered |  | after the registered D12 run; decides nothing |
| 2026-12-17 15:33:26 | vault_open|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 fix round 1 | ran |  |  |
| 2026-12-17 15:33:35 | 616aa7d28f5e178b | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | ran | 3995 | fix round 1 rerun |
| 2026-12-17 15:33:35 | 616aa7d28f5e178b | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed | 3995 | passed = slow tilt proposed; failed = equal weights stay (fix round 1 rerun) |
| 2026-12-17 15:39:14 | b988f5d99f62ad52 | research | infrastructure | batch D12 post-run descriptive check: one-way turnover and break-even cost of the D12.4 timing sources; decides nothing | ran | 20 | post-run descriptive check written to out/D12/D12.json (post_run_turnover); decides nothing |
| 2026-12-22 00:59:26 | 83933c3235aea83c | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | registered |  | fix round 2 (2.14): Ledoit-Wolf studentized CI of G, the primary method of 2.8 |
| 2026-12-22 00:59:26 | 12f7d865e4a997b8 | variant | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | registered |  | fix round 2 rerun (2.14): S3 kill on the 2.3 Coin Metrics window for sources without a fallback; D-D12-11, D-D12-13 |
| 2026-12-22 00:59:26 | vault_open|resea | vault_open | vault_2025 | vault opened: research_V0.11 D12 fix round 2 | ran |  |  |
| 2026-12-22 00:59:52 | 83933c3235aea83c | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | ran | 3995 | fix round 2: Ledoit-Wolf studentized CI |
| 2026-12-22 00:59:52 | 83933c3235aea83c | variant | deterministic | D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks (batch D12) | failed | 3995 | passed = slow tilt proposed; failed = equal weights stay (fix round 2: Ledoit-Wolf studentized CI, the primary method of 2.8) |
| 2026-12-22 01:02:19 | 12f7d865e4a997b8 | variant | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | ran | 69322 | fix round 2 rerun |
| 2026-12-22 01:02:19 | 12f7d865e4a997b8 | variant | deterministic | D12.4 ml_forecasting-H9: beta vs timing of every timing source (batch D12) | passed | 69322 | passed = at least one source keeps an edge label; failed = none (fix round 2 rerun) |

Counted: 5 deterministic tests (D12.1-D12.5), 3 deterministic variants (fix round 1: the D12.1 rerun; fix round 2: the D12.1 studentized CI and the D12.4 rerun), 1 infrastructure line (the post-run turnover check; decides nothing), 3 vault_open lines (vault_2025). D12 adds nothing to any F-* family N (deterministic family).

## Verification log

**Fix round 1** (before the adversarial verifier): the zero-variance Sharpe bug of D12.1 (D-D12-7: fixed, counted rerun, decision unchanged) and the post-run turnover check of D12.4 (D-D12-8: infrastructure, decides nothing).

**Fix round 2** (the adversarial verifier: five findings, all minor):

1. **D12.4: p9_dir0e's 'edge killed in S3' used the full S3 although its on-chain inputs come from Coin Metrics, for which 2.3 cuts S3 at 2026-05-23; the departure was not recorded.** Outcome: accepted and fixed (D-D12-11). All D12.4 arms were rerun as a counted variant; the registered windows reproduce exactly (0 changed leaves). The S3 kill of p9_dir0e and its variant is read on 2025-12-09..2026-05-23: excess 26.8%/yr (166 days), so the label is **edge**; 2026-05-24..2026-12-08 (-29.9%/yr, mean exposure 0.47 against 0.60) is 'S3 kill not applicable (inputs missing)'. The full-S3 reading (-2.4%/yr, 'edge killed in S3') is printed beside. The caveats go with the label: the S2 CI includes 0 ([-15.5, 15.7]) and break-even is about 4.8 bp per unit of turnover. The verifier's numbers (+26.8 / -29.9 / -2.4, exposure 0.60 to 0.47) are reproduced. V7ns (24.6 on the Coin Metrics window, 26.0 on the full S3) and the range bid keep their labels either way. The register status (passed) does not change.
2. **D12.1 built its CI with a plain percentile stationary bootstrap, while 2.8 names the Ledoit-Wolf studentized time-series bootstrap as primary for Sharpe differences; the departure was not recorded.** Outcome: accepted and fixed (D-D12-12). The studentized CI was computed as a counted variant and is now the CI the rule reads; the percentile CI is printed beside. 0%: G 0.706, SE 0.412, 95% CI [-0.111, 1.523], rule not met; 0.25%: G 0.853, SE 0.422, 95% CI [0.012, 1.694], met. The decision 'equal weights stay' does not change, in line with the verifier's own studentized bootstrap ([-0.088, 1.489] and [0.038, 1.659]).
3. **D12.4 coverage: the entry asks for every timing source, but the directional board sources scen4/scen24, analog_1d/7d/30d, the tf28 frame learners, brain/planner and comb1/7/30 were neither listed nor given a reason.** Outcome: accepted (D-D12-5 now lists each omitted directional source with its reason: not reproducible here, or an app module outside the batch-L snapshot that would need porting). No run: adding sources cannot change the register status (passed), and porting modules outside the snapshot is outside this batch's scope (2.1). The omission is stated as a scope limit, not a finding about those sources.
4. **D12.4: the crowd sources' S1/S2 used the standard split, not 2.3's Binance-metrics windows; optionally print the excess net of 2 bp per unit of turnover.** Outcome: accepted and fixed (D-D12-13) in the same counted D12.4 rerun: the crowd sources' S1 and S2 are now on 2.3's Binance window (main table; the standard split beside); no label changes (they are average exposure on both). The board sources' excess net of 2 bp per unit of one-way turnover is printed with its bootstrap CI (descriptive, decides nothing): span lower bounds p9_dir0 18.4, p9_dir0e 3.0, gbm28 7.7, analog2 6.7 %/yr, close to the verifier's approximations (18, 4, 8, 7). The whole-span reading and the gross-of-cost board sources stay as fixed before the run and flagged.
5. **D12.1: the verdict depends on readings fixed before the run (both fees; two-sided 95% CI); under 0.25% alone or a one-sided reading the rule would be met.** Outcome: no change needed (as the verifier says). The flag for the owner or architect stays and now carries the studentized numbers: the one-sided 5% reading (90% studentized CI) is met at both fees, the 0.25%-only reading is met (on the symmetric studentized and the percentile CI; not on the equal-tailed studentized CI), and the rule fails at the measured primary fee (0%) alone and at both fees, so 'equal weights stay' holds under the two most natural readings. The readings are in b_D12.py's docstring, written before the registered run.

## Files

- out/D12/D12.json: every number (entries: D12.1 with the studentized block, D12.4 from the fix round 2 rerun; superseded: the registered D12.1 and D12.4 results and fix round 1's D12.1; fix1 and fix2 with their leaf-by-leaf comparisons and checks; post_run_turnover; keys, keys_fix1, keys_fix2).
- out/D12/D12_1_lookbacks.csv (fix-round numbers, unchanged in fix round 2), D12_1_studentized.csv (fix round 2), D12_2_episodes.csv, D12_3_rolling_sr.csv, D12_4_sources.csv (fix round 2: every window, including S3_cm, S3_post_cm, S1_23, S2_23 and the net-of-2-bp rows), D12_4_daily.csv.gz (daily r, R and exposure of every D12.4 source; fix round 2 adds r_net2bp for the board sources), D12_5_skew.csv, run_log.txt.
- Code: research_V0.11/b_D12.py, b_D12_fix1.py, b_D12_fix2.py, b_D12_report.py.
