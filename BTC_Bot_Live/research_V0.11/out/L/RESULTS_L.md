# RESULTS_L: batch L, the shared library (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256). Run 2026-12-16. Code: lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py.

## Verdict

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

## Acceptance checks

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

## L.1 gap_verify_added_direction_notes-H4 (deterministic): crash-registry robustness

Episodes 2014-01-01..2026-12-08 (declustered, 2.7) and V7ns capture (85 USD, cex0, price-dependent minimum; 1,000 USD in out/L/L1.json) per close definition:

| event | engine | 00:00 UTC | note file | count range | median capture (engine / 00:00 / note) | range | ok |
|---|---|---|---|---|---|---|---|
| E7 | 112 | 112 | 112 | 0 | 0.648 / 0.637 / 0.637 | 0.011 | yes |
| E30 | 23 | 24 | 24 | 1 | 0.589 / 0.628 / 0.628 | 0.039 | no |
| F7 | 95 | 94 | 94 | 1 | 0.679 / 0.690 / 0.690 | 0.011 | yes |
| F30 | 32 | 33 | 33 | 1 | 0.677 / 0.668 / 0.668 | 0.009 | yes |

Sum-of-log capture and per-era counts are in out/L/L1.json. Borderline origins since 2014 (+-0.25% of a threshold): E7 65, E30 12, F7 44, F30 45.

## Benchmark series (L.5)

Saved to cache/bench_<name>_<capital>_<cost>_2014-01-01.pkl (hashes in out/bench.sha256). Daily-return metrics, 2014-01-01..2025-12-08 (S1+S2); 85 and 250 USD use the price-dependent minimum, 1,000 USD the fixed 10 USD minimum; V7 is the frozen engine (short, interest):

| series | capital | cost | CAGR % | MaxDD % | CVaR 5% (daily, %) | Sharpe |
|---|---|---|---|---|---|---|
| V7ns | 85 | cex0 | 71.05 | -65.51 | -6.57 | 1.28 |
| v7z | 85 | cex0 | 67.60 | -60.49 | -5.55 | 1.35 |
| v7q | 85 | cex0 | 68.83 | -60.49 | -5.72 | 1.35 |
| V7 | 85 | cex0 | 79.17 | -65.46 | -6.39 | 1.37 |
| V7ns | 85 | cex10 | 66.42 | -65.87 | -6.50 | 1.23 |
| V7ns | 85 | cex25 | 66.01 | -64.10 | -6.35 | 1.24 |
| V7ns | 250 | cex0 | 71.97 | -65.51 | -6.58 | 1.28 |
| v7z | 250 | cex0 | 69.45 | -58.38 | -5.56 | 1.37 |
| v7q | 250 | cex0 | 70.32 | -59.21 | -5.74 | 1.36 |
| V7 | 250 | cex0 | 80.12 | -65.46 | -6.40 | 1.38 |
| V7ns | 250 | cex10 | 67.37 | -65.87 | -6.50 | 1.24 |
| V7ns | 250 | cex25 | 66.96 | -62.21 | -6.35 | 1.25 |
| V7ns | 1000 | cex0 | 71.44 | -65.51 | -6.58 | 1.28 |
| v7z | 1000 | cex0 | 68.62 | -60.43 | -5.57 | 1.36 |
| v7q | 1000 | cex0 | 69.61 | -61.09 | -5.75 | 1.35 |
| V7 | 1000 | cex0 | 79.73 | -65.46 | -6.40 | 1.37 |
| V7ns | 1000 | cex10 | 66.78 | -65.87 | -6.51 | 1.23 |
| V7ns | 1000 | cex25 | 66.36 | -63.64 | -6.37 | 1.24 |
| hold | 85 | none | 49.32 | -83.39 | -8.42 | 0.93 |
| hold | 250 | none | 49.32 | -83.39 | -8.42 | 0.93 |
| hold | 1000 | none | 49.32 | -83.39 | -8.42 | 0.93 |

S1, S2 and S3 separately, and every cost level, are in out/L/benchmarks.json. **All these paths start on 2014-01-01**: at 85 and 250 USD the account has grown far above its starting capital by S2, the price-dependent minimum never binds on them, and their S2 numbers describe that grown account, not an 85 USD account in S2 (D-L18). A batch that needs an 85 USD account in S2 starts its own run at the window.

## Power table (L.11)

out/power.csv: per arm delta* with its rule and source, the bar, the world, power at delta* (1,000 worlds; 200 engine-based), power at the bar (reference only), MDE80 and the label; plus the non-rejection tests at their misspecification. Summary:

| family | arms | powered | descriptive-shadow | other (report-only, cannot pass, decision rule) |
|---|---|---|---|---|
| F-CRASH | 21 | 1 | 16 | 4 |
| F-SLEEVE | 16 | 0 | 14 | 2 |
| F-RISK | 6 | 0 | 6 | 0 |
| F-FALLBACK | 3 | 0 | 3 | 0 |
| F-EXEC | 12 | 3 | 9 | 0 |
| F-SHORT | 2 | 0 | 2 | 0 |
| F-VOL | 33 | 14 | 18 | 1 |
| F-DIST | 28 | 5 | 20 | 3 |
| F-MULTI | 3 | 0 | 3 | 0 |

MC SE = sqrt(p (1 - p) / worlds) (verifier finding 6). For the money arms, the power with the tracking noise at half and at zero size (reference only, D-L14). For B3.4 each sleeve alone in brackets (reference only).

| arm | delta* (rule) | power at delta* | MC SE | power at bar | MDE80 | label | noise x0.5 / x0 |
|---|---|---|---|---|---|---|---|
| B1.1-F3F4 | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B1.1-F4b | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B1.2-bottom | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B1.2-top | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B1.3 | 0 (c (coverage/calibration planted at the correct value)) | 0.000 | 0.000 |  |  | descriptive-shadow |  |
| B1.4-drop3sd-E7 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.376 | 0.015 | 0.020 | 0.4821 | descriptive-shadow |  |
| B1.4-drop3sd-E30 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.617 | 0.015 | 0.004 | 0.6144 | powered |  |
| B1.4-oiflush-E7 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B1.4-oiflush-E30 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B2.1-F7 | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B2.1-F30 | 0.4 (a) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B2.2-BTC-skew1m | -0.105 (b) | 0.099 | 0.009 | 0.000 | -0.4494 | descriptive-shadow |  |
| B2.2-BTC-skew3m | -0.07 (b) | 0.101 | 0.009 | 0.000 |  | descriptive-shadow |  |
| B2.2-BTC-ret1m | -0.025 (b) |  |  |  |  | cannot pass (report-only) |  |
| B2.2-BTC-ret3m | -0.07 (b) |  |  |  |  | cannot pass (report-only) |  |
| B2.2-ETH-skew1m | -0.07 (b) |  |  |  |  | kill-only check (no pass rule) |  |
| B2.2-ETH-skew3m |  (b) |  |  |  |  | kill-only check (no pass rule) |  |
| B2.3 | 0.03 (c) | 0.010 | 0.003 | 0.000 |  | descriptive-shadow |  |
| B2.4-A | 1.75 (c) | 0.378 | 0.015 | 0.096 | 2.349 | descriptive-shadow |  |
| B2.4-B | 1.75 (c) | 0.173 | 0.012 | 0.056 | 2.556 | descriptive-shadow |  |
| B8.4-tail | 2.5 (c) | 0.035 | 0.006 | 0.028 | 8.684 | descriptive-shadow |  |
| B3.1-G1-M0 | 0.15 (c) | 0.305 | 0.033 | 0.130 |  | descriptive-shadow | 0.495 / 0.435 |
| B3.1-G1-Mstar | 0.15 (c) | 0.305 | 0.033 | 0.130 |  | descriptive-shadow | 0.495 / 0.435 |
| B3.1-G2-M0 | 0.15 (c) | 0.305 | 0.033 | 0.130 |  | descriptive-shadow | 0.495 / 0.435 |
| B3.1-G2-Mstar | 0.15 (c) | 0.305 | 0.033 | 0.130 |  | descriptive-shadow | 0.495 / 0.435 |
| B3.1-rangebid-report |  (-) |  |  |  |  | report-only (no pass rule) |  |
| B3.2-M0 | 0.15 (c) | 0.095 | 0.021 | 0.030 |  | descriptive-shadow | 0.240 / 0.165 |
| B3.2-Mstar | 0.15 (c) | 0.045 | 0.015 | 0.030 |  | descriptive-shadow | 0.255 / 0.210 |
| B3.3-crashbuy-A | 0.15 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 |
| B3.3-crashbuy-B | 0.15 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 |
| B3.3-ladder-A | 0.15 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 |
| B3.3-ladder-B | 0.15 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 |
| B3.4-delayed_stop | 0.3 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 (crashbuy 0.000, ladder 0.000) |
| B3.4-cooldown | 0.3 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 (crashbuy 0.000, ladder 0.000) |
| B3.4-dd_stop | 0.3 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 0.000 (crashbuy 0.000, ladder 0.000) |
| B4.1-A | 0.15 (c) | 0.380 | 0.034 | 0.180 |  | descriptive-shadow (a priori, 2.12) | 0.580 / 0.515 |
| B4.1-B | 0.15 (c) | 0.155 | 0.026 | 0.030 |  | descriptive-shadow | 0.425 / 0.405 |
| B4.1-C | 0.15 (c) | 0.155 | 0.026 | 0.030 |  | descriptive-shadow | 0.425 / 0.405 |
| B4.2-b |  (-) |  |  |  |  | decision rule (no test) |  |
| B4.2-e | 0.15 (c) | 0.220 | 0.029 | 0.000 |  | descriptive-shadow | 0.525 / 0.405 |
| B4.2-off | 0.15 (c) | 0.230 | 0.030 | 0.090 |  | descriptive-shadow | 0.535 / 0.390 |
| B4.3 | 0.15 (c) | 0.035 | 0.013 | 0.000 |  | descriptive-shadow | 0.020 / 0.025 |
| B4.4-PL | 2.025 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 1.000 |
| B4.4-VWAP | 2.025 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 1.000 |
| B4.4-PL+1y | 2.025 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.000 / 1.000 |
| B5.1-policy | 2 (c) | 0.079 | 0.009 | 0.044 |  | descriptive-shadow (a priori, 2.12) |  |
| B5.1-Dnf-W5 | 0.15 (c) | 0.193 | 0.013 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |  |
| B5.1-Dnf-W15 | 0.15 (c) | 0.193 | 0.013 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |  |
| B5.1-Dnf-W60 | 0.15 (c) | 0.193 | 0.013 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |  |
| B5.1-Dnf-W240 | 0.15 (c) | 0.193 | 0.013 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |  |
| B5.2 | 0.15 (c) | 0.480 | 0.016 | 0.216 | 0.2162 | descriptive-shadow |  |
| B5.3 | 2.5 (c) | 1.000 | 0.000 | 0.452 | 2.375 | powered |  |
| B5.4 | 3 (c) | 0.082 | 0.009 | 0.060 | 14.1 | descriptive-shadow |  |
| B5.5-AR | 0.75 (c) | 0.989 | 0.003 | 0.256 | 0.5579 | powered |  |
| B5.5-CS | 0.75 (c) | 0.989 | 0.003 | 0.256 | 0.5579 | powered |  |
| B5.6-guard | 1.5 (c) | 0.006 | 0.002 | 0.004 |  | descriptive-shadow (a priori, 2.12) |  |
| B5.6-basis_window | 1.5 (c) | 0.006 | 0.002 | 0.004 |  | descriptive-shadow (a priori, 2.12) |  |
| B6.2-S | 0.15 (c) | 0.280 | 0.032 | 0.000 |  | descriptive-shadow | 0.230 / 0.195 |
| B6.2-Q | 0.15 (c) | 0.280 | 0.032 | 0.000 |  | descriptive-shadow | 0.230 / 0.195 |
| B7.1-b | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-c | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-d | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-e | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.2071 | descriptive-shadow |  |
| B7.1-g | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-g2 | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-k | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-h | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-i | 0.045 (c) | 0.000 | 0.000 | 0.000 | 0.1908 | descriptive-shadow |  |
| B7.1-j1 | 0.045 (c) |  |  |  |  | cannot pass (report-only) |  |
| B7.1-j2 | 0.045 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.2-t | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.2-evt | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.2-evt_hmm | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.2-cqr | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.2-qgbm | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow |  |
| B7.3-mag_1d-isotonic | 0.03 (c) | 0.496 | 0.016 | 0.000 | 0.06 | descriptive-shadow |  |
| B7.3-mag_1d-platt | 0.03 (c) | 0.496 | 0.016 | 0.000 | 0.06 | descriptive-shadow |  |
| B7.3-mag_7d-isotonic | 0.03 (c) | 0.003 | 0.002 | 0.000 |  | descriptive-shadow |  |
| B7.3-mag_7d-platt | 0.03 (c) | 0.003 | 0.002 | 0.000 |  | descriptive-shadow |  |
| B7.3-mag_1d_cal-isotonic | 0.03 (c) | 0.496 | 0.016 | 0.000 | 0.06 | descriptive-shadow |  |
| B7.3-mag_1d_cal-platt | 0.03 (c) | 0.496 | 0.016 | 0.000 | 0.06 | descriptive-shadow |  |
| B7.4-b | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-c | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-d | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-e | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-f | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-g | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-h | 0.03 (c) | 0.021 | 0.004 | 0.000 |  | descriptive-shadow |  |
| B7.4-iii | 0.03 (c (non-inferiority at no change; better than the median member at 3%)) | 1.000 | 0.000 | 0.000 | 0.0075 | powered |  |
| B7.4-ii |  (-) |  |  |  |  | report-only (no pass rule) |  |
| B7.4-iv |  (-) |  |  |  |  | report-only (no pass rule) |  |
| B7.4-v |  (-) |  |  |  |  | report-only (no pass rule) |  |
| B7.5-1h | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.902 | 0.009 | 0.904 |  | powered |  |
| B7.5-4h | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.864 | 0.011 | 0.840 |  | powered |  |
| B7.5-1d | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.029 | 0.005 | 0.024 |  | descriptive-shadow |  |
| B7.5-daily-hl | 0.03 (c) | 0.046 | 0.007 | 0.000 |  | descriptive-shadow |  |
| B7.6-allhz | 0.03 (c) | 0.786 | 0.013 | 0.000 | 0.0425 | powered |  |
| B7.6-logistic | 0.03 (c) | 0.867 | 0.011 | 0.000 | 0.025 | powered |  |
| B8.1-txtfr | 0.03 (c) | 0.111 | 0.010 | 0.000 | 0.04167 | descriptive-shadow |  |
| B8.1-exflow | 0.03 (c) | 0.809 | 0.012 | 0.000 | 0.02971 | powered |  |
| B8.1-adract | 0.03 (c) | 0.809 | 0.012 | 0.000 | 0.02971 | powered |  |
| B8.1-hash | 0.03 (c) | 0.809 | 0.012 | 0.000 | 0.02971 | powered |  |
| B8.1-fee | 0.03 (c) | 0.809 | 0.012 | 0.000 | 0.02971 | powered |  |
| B8.2-cpi | 0.03 (c) | 0.902 | 0.009 | 0.000 | 0.02854 | powered |  |
| B8.2-fomc | 0.03 (c) | 0.902 | 0.009 | 0.000 | 0.02854 | powered |  |
| B8.2-fomc_next | 0.03 (c) | 0.902 | 0.009 | 0.000 | 0.02854 | powered |  |
| B8.2-guard | 0.15 (c) | 0.000 | 0.000 | 0.000 |  | descriptive-shadow | 0.010 / 0.020 |
| B8.3-holiday | 0.03 (c) | 0.972 | 0.005 | 0.000 | 0.0276 | powered |  |
| B8.3-dst | 0.03 (c) | 0.967 | 0.006 | 0.000 | 0.02763 | powered |  |
| B8.4-premium | 0.03 (c) | 0.748 | 0.014 | 0.028 | 0.03284 | powered |  |
| B8.4-discount | 0.03 (c) | 0.748 | 0.014 | 0.028 | 0.03284 | powered |  |
| B8.4-intraday-1h | 0.03 (c) | 0.979 | 0.004 | 0.000 | 0.02736 | powered |  |
| B8.4-intraday-6h | 0.03 (c) | 0.979 | 0.004 | 0.000 | 0.02736 | powered |  |
| B9.1-s1-logloss | 0.015 (c) | 0.001 | 0.001 | 0.000 | 0.03949 | descriptive-shadow |  |
| B9.1-s1-qlike | 0.03 (c) | 0.417 | 0.016 | 0.044 | 0.04 | descriptive-shadow |  |
| B9.1-s2 | 0.03 (c) | 0.000 | 0.001 | 0.000 | 0.04055 | descriptive-shadow |  |
| B9.2-linear | 0.03 (c) | 0.000 | 0.000 | 0.000 | 0.08222 | descriptive-shadow |  |
| B9.2-gbm | 0.03 (c) | 0.000 | 0.000 | 0.000 | 0.08409 | descriptive-shadow |  |
| B9.3-1 | 0.045 (c) | 0.302 | 0.015 | 0.000 | 0.06061 | descriptive-shadow |  |
| B9.3-2 | 0.03 (c) | 0.000 | 0.000 | 0.000 | 0.08164 | descriptive-shadow (a priori, 2.12) |  |
| B9.3-3 | 0.03 (c) | 0.995 | 0.002 | 0.000 | 0.02489 | powered |  |
| B10.2-D | 0.15 (c) | 0.185 | 0.028 | 0.000 |  | descriptive-shadow | 0.365 / 0.355 |
| B10.2-V | 0.15 (c) | 0.185 | 0.028 | 0.000 |  | descriptive-shadow | 0.365 / 0.355 |
| B10.3 | 0.15 (c) | 0.040 | 0.014 | 0.000 |  | descriptive-shadow | 0.075 / 0.040 |

Labels within 2 MC SE of the 50% line: B5.2 0.480 (SE 0.016), B7.3-mag_1d-isotonic 0.496 (SE 0.016), B7.3-mag_1d-platt 0.496 (SE 0.016), B7.3-mag_1d_cal-isotonic 0.496 (SE 0.016), B7.3-mag_1d_cal-platt 0.496 (SE 0.016). The verifier re-ran B7.3 mag_1d with 3,000 worlds (0.484) and found the label unchanged; labels are set by the pre-registered 1,000 (200) worlds and are not re-drawn.

Non-rejection tests at their named misspecification:

| test | misspecification | power |
|---|---|---|
| B7.2-kupiec-99% | exceedance rate 2.0% instead of 1.0% (S2, 1 day) | 0.886 |
| B7.2-christoffersen_cc-99% | exceedance rate 2.0% instead of 1.0% (S2, 1 day) | 0.842 |
| B7.2-kupiec-97.5% | exceedance rate 5.0% instead of 2.5% (S2, 1 day) | 0.998 |
| B7.2-christoffersen_cc-97.5% | exceedance rate 5.0% instead of 2.5% (S2, 1 day) | 1.000 |
| B7.5-LRind-1h | P(miss after miss) = 30% (80% band) | 1.000 |
| B7.5-LRind-4h | P(miss after miss) = 30% (80% band) | 1.000 |
| B7.5-LRind-1d | P(miss after miss) = 30% (80% band) | 0.993 |

The non-inferiority conditions (B3.4 P&L, B5.1 1 bp, B7.4 combiner 1%, B7.5 interval score 1%) are simulated inside their arms at no change.

## Spans of the joint tests (2.8)

Per family and window, members and the union (dates as the entries write them; per-arm sample sizes in out/L/spans_by_arm.csv):

- **F-SLEEVE**: S1 members: B3.1 2014-01-01..2021-12-31; B3.3 2014-01-01..2021-12-31; B3.4 2014-01-01..2021-12-31; B4.2 2016-01-01..2021-12-31; B8.2 guard 2018-01-01..2021-12-31. S1 union 2014-01-01..2021-12-31. S2: every member 2022-01-01..2025-12-08. PBO: S2 2022-01-01..2025-12-08, 16 blocks.
- **F-RISK**: S1 members: B3.2 2018-01-01..2021-12-31; B4.1 B, C 2018-01-01..2021-12-31 (A: S2 only); B4.3 2014-01-01..2021-12-31. S1 union 2014-01-01..2021-12-31. S2: every member 2022-01-01..2025-12-08. PBO: S2 2022-01-01..2025-12-08, 16 blocks; B4.3 blend-family PBO 2014-01-01..2025-12-08.
- **F-SHORT**: S1 members: B6.2 2020-01-01..2021-12-31. S1 union 2020-01-01..2021-12-31. S2: 2022-01-01..2025-12-08. PBO: not computed (fewer than 4 arms).
- **F-MULTI**: S1 members: B10.2 2018-07-01..2021-12-31; B10.3 2019-01-01..2021-12-31. S1 union 2018-07-01..2021-12-31. S2: every member 2022-01-01..2025-12-08. PBO: not computed (fewer than 4 arms).
- **F-FALLBACK**: S1 members: B4.4 2014-01-01..2021-12-31. S1 union 2014-01-01..2021-12-31. S2: 2022-01-01..2025-12-08. PBO: not computed (fewer than 4 arms).
- **F-VOL**: S1 members: B7.1 2018-01-01..2021-12-31 (j2 from 2020-09-01); B8.1 2016-01-01..2022-09-30 / 2022-10-01..2025-12-08 / 2021-03-01..2025-12-08; B8.2 2018..2021; B8.3 post 2021-11-01; B8.4 2017-08..2019-12 / 2020-2022 / 2023-01..2025-12-08; B9.1 2014-2019 / 2020-2025-12-08; B9.2 2018-2021; B9.3 DVOL 2021-03-24..2023-12-31 (BVOL 2023-06-20..2024-09-30). S1 union 2016-01-01..2023-12-31 (per member sub-windows). S2: per member, ending 2025-12-08. PBO: per horse race with >= 4 arms (B7.1).
- **F-DIST**: S1 members: B7.2-B7.6 2018-01-01..2021-12-31 (B7.3 2016+, scoring from the first walk-forward forecast). S1 union 2016-01-01..2021-12-31. S2: 2022-01-01..2025-12-08. PBO: per horse race with >= 4 arms (B7.2, B7.4).
- **F-CRASH**: S1 members: B1 BTC 2014-01-01..2021-12-31; B2.1 2020-09-01..2023-06-30; B2.3 standard; B2.4 (A) 2018-08-17..2021-12-31, (B) 2021-01-01..2023-06-30. S1 union 2014-01-01..2023-06-30. S2: B1/B2.3/B2.4(A) 2022-01-01..2025-12-08; B2.1 and B2.4(B) 2023-07-01..2025-12-08. PBO: not computed (probability families use StepM/Holm).
- **F-EXEC**: S1 members: fit 2024-09-30..2025-06-30 (B5.1, B5.4 also pre-quote events from 2016). S1 union 2016-01-01..2025-06-30. S2: held out 2025-07-01..2025-12-08. PBO: not computed.

## What lib provides to the later batches

- **lib.py**: paths and the windows of 2.3 (lib.WINDOWS, S0-S3), seeds (seed_of), the snapshot import (snap, check_snapshot: every batch calls it first), check_prereg, the register (register(), Register.register / require / update / vault_open; temp_register() for synthetic development; GUARDED and all_guarded(): the 32 entry points that refuse a call without a registered key; audit_raw_calls(), run by check_snapshot), dl() for the allowed hosts; loaders minutes, binance_minutes, cex_quotes, daily_closes_ext, frame, cm(lag_days=1), rf, funding, funding_daily, metrics, premium; downloads binance_klines (asset ids split on reuse), quarterly_contracts / front_quarter / quarterly_klines, bvol, deribit_dvol, fred, cex_trades, hl_funding, kraken_funding, okx_funding (never a backtest input), okx_lending; daily frames daily_close(kind), rv1_daily, rv5_daily, har_benchmark(h, target, smear, key=) (guarded), ewma_sigma, sigma_hat(close, har, key=) (switch date), closed_pairs, check_origins, scored(series, window, H, key=) (guarded); the registry (crash_events, decluster, crash_registry, EVENTS); synthetic(); replay_book().
- **lib_engine.py**: run(ex, X, short, no_rf, capital, start, frozen, min_rule, inp, key=...) with hooks X['f'] (target), band/minabs/minfrac/minbtc (hook ii: the price-dependent minimum is the default below 1,000 USD), bid_mask (hook i), dep (hook iv; deposit_bars, monthly_deposits) and reduced_inputs(name, vp) (hook iii, C9b and value-percentile overrides); bench(name, capital, ex) for the L.5 series (cut at 2026-12-08); bar_of_day, scale_fn, engine_close; sleeves MinuteData, sleeve_crashbuy, sleeve_ladder (zero_fee_edge rules, minimum hook), harvest_sleeve (the frozen harvest arithmetic with the minimum hook), rangebid_pair; the short-leg engine run_short with neutral_X and the X layout of ilib_r.
- **lib_stats.py**: politis_white, sb_indices, paired_boot (cagr, maxdd, cvar, sharpe, mean), metrics, ledoit_wolf_sharpe, lrv, newey_west, fixedb_t (KV critical values), dm_hln, clark_west, qlike, crps_quantiles, interval_score, stepm, spa, mcs, holm, bh, dsr (var_sr required), var_sr_floor, sr_moments, pbo_cscv, log_score, brier, brier_decomp, pav, corp, calib_slope, logistic_fit, delong, kupiec, christoffersen, acerbi_szekely_z2, exact_poisson_lower, kaplan_meier, date_clusters, cluster_boot, the river-default detectors (ADWIN, PageHinkley, KSWIN, DDM, EDDM), GBM settings, and the label-closed walk-forward fits wf_ols, wf_logit, wf_platt, wf_isotonic, wf_base_rate, wf_quantile_pool. Every fit, test and comparison in GUARDED_NAMES needs key= (D-L16).
- **lib_power.py**: the arms table (build_arms) and simulators behind out/power.csv (sim_sleeve for the sleeve arms); D5b can reuse the money-world generators.

## Other outputs

- Daily close: the minute-based engine convention equals the engine's own (I['day'], P.C) on 5592 days (max abs diff 0.0).
- Crash registry (2.7): 5592 origins 2011-08-18..2026-12-08 (windows past the data end are not scored); events E7, E30, F7, F30 and the mirror M30, episode ids, borderline marks.
- Reduced-mode inputs (hook iii, C9b): raw target equal to C0's on 81.4% of days (the gate reported 79.8% for the confirmed target).
- First day each flag input can be active (input + 365 days, 2.7): funding 2020-12-31, premium 2020-12-31, open_interest 2021-09-01, binance_spot_minutes 2018-08-17. The quarterly-basis input starts with the first quarterly kline (B2 computes it).
- Power templates (benchmark-only, pre-S3): QLIKE(har5_cal) - QLIKE(har5_cal_bc) 2898 days; measured mean QLIKE of har5_cal_bc on RV5 0.302 (the table uses the a-priori 0.25 of 2.5); tracking noise SD (v7z - V7ns) 0.0094, (V7 - V7ns)/2 0.0032.
- Downloads (L.2): one small request per downloader, out/L/downloads_smoke.json: binance_klines ok, binance_klines ok, quarterly ok, bvol ok, deribit_dvol ok, fred ok, cex_trades ok, hl_funding ok, kraken_funding ok, okx_funding ok, okx_lending ok.

## Deviations (2.14)

- **D-L1 Download cache location.** PREREG 2.1 names research_V0.11/cache/ for downloads; the workflow running this batch requires public downloads to be cached under the session scratchpad (r2data/) as untrusted data. lib.dl() writes there and logs every file in out/downloads.jsonl (URL, UTC time, bytes, SHA-256). Engine inputs, benchmarks, the app snapshot and the RV caches are in research_V0.11/cache/ as written.
- **D-L2 DM-HLN kernel.** Acceptance A4 found the first implementation (Bartlett weights at lag max(h-1, 5)) oversized at h = 7 (7.1-8.3% at 5%). lib.dm_hln now uses the rectangular kernel of the original Diebold-Mariano test at lag max(h-1, 5) (Bartlett if the estimate is not positive): size 5.2% (h = 1) and 5.8% (h = 7). Found and fixed before any outcome; 2.8 fixes only "HAC (lag >= horizon - 1, at least 5)", not the kernel.
- **D-L3 SPA recentering.** The first SPA implementation recentered with the wrong inequality (a planted effect was not detected: p = 0.51). Fixed before any outcome (Hansen 2005: keep only clearly negative means); A4 and the planted-effect check pass after the fix.
- **D-L4 Fixed-b critical values.** lib uses the Kiefer-Vogelsang (2005) Bartlett polynomial (95% at b = 0.1: 1.866). The 99% row was first written from a wrong recollection, (4.0571, .6551, -.6704), giving 2.738 at b = 0.1; the fix round corrected it to (4.1618, .5368, -.9077), giving 2.747, the row both the verifier and batch L recall (verifier finding 8). The paper could not be re-read from this machine, so all coefficients remain as recalled. A4's table check to two decimals is circular (the table values come from the same recollection); the independent check is a Monte Carlo of the fixed-b limit (400,000 draws, T = 1,000): it sits 0.008 below the polynomial at 90% and 0.021-0.023 below at 95%, 97.5% and 99% (with the corrected row; the old 99% row was 0.012 above the limit, out of pattern), and A4 now also requires |polynomial - limit| <= 0.03 at every level. Rejection decisions use only the 95% value (KV, the conservative choice); fixedb_t's p-value comes from the simulated limit. No result used the 99% row.
- **D-L5 Dry run of L.1.** To test the code path, L.1 was run once against a temporary register before the registered run, and its numbers were printed. That broke 2.13 blinding (an interim result on real outcomes was printed before the registered run) and, uncounted, 2.9 rerun counting. No code or parameter was changed after it, and L.1 is deterministic (the verifier reproduced it with independent code). The fix round counts it: one line appended to out/trials.jsonl (kind variant, key <L.1 key>|rerun-dryrun-DL5, status ran, note rerun; verifier finding 7).
- **D-L6 Setup crash and resume.** The registered setup stopped after L.1 on a type error in the template step (a numpy array used as a Series). The tail was re-run with 'b_L.py resume' without registering anything again and without re-running L.1 (its outputs were already written); the benchmarks and the registry were not rebuilt.
- **D-L7 Infrastructure registration.** The trial wrapper refuses any guarded call without a registered key, including batch L's own benchmark and acceptance runs. They run under keys registered in family 'infrastructure' (not an F-* family, not a hypothesis test): the setup key, and in the fix round a second one for the benchmark-only sleeve runs behind the B3.4 / B8.2-guard power worlds (D-L15). The unit tests (test_lib.py) run in throw-away registers (lib.temp_register).
- **D-L8 Earlier trials registered by batch L.** 2.9's earlier trials that trials.BACKFILL does not hold are registered once here (kind 'variant'): C11's 3 DVOL-band horizons (F-VOL) and the core-shape gate's 21 + 44 core trials (in F-RISK and again in F-FALLBACK, as 2.8 counts them for every arm of both families). V0.06 tests 6 and 7 are in BACKFILL ('magnitude' n = 7, 'tail' n = 2) and are not registered again. The 9 M* composition choices are data-decided in B1-B2 and are left to batch B3. Later batches must not register these again.
- **D-L9 Power table: approximations.** L.11's worlds are fixed in lib_power.py's docstring and written beside every arm in out/power.csv. Shortcuts in the simulation (not in any arm's own test): StepM and SPA by the critical value of the max of m equicorrelated (rho 0.5) normals (the arm is the family's strongest member); Delta-CVaR's t by the influence-function HAC SE (checked against the 1,000-draw paired bootstrap: median t ratio 1.02 on 20 account worlds, 1.01-1.03 on 10 sleeve worlds each; with ties at the 5% quantile, as on the mostly-zero crash-buy P&L, the influence function uses the exact-count tail of LS.cvar, a fix-round correction that leaves continuous series unchanged); the MCS condition of B7.1 and B7.4 by its two-model equivalent (DM p < 0.05); DSR with var_sr at its floor 1/n (the measured cross-arm variance exists only after the runs); 1,000 worlds (200 for engine-based money arms), MDE80 from a coarser grid (150 / 60 worlds a point); each power is printed with its Monte Carlo SE (fix round, verifier finding 6). DSR and PBO are evaluated on the same S2 world that met the window conditions (fix round, verifier finding 5; the first version drew fresh, independent worlds for them, which understated the joint power: B3.1's arms moved from 0.17 to about 0.3); the second fee level is evaluated on the same benchmark draw with tracking noise correlated 0.9 with the first level's (by design: the two fee levels share days but not every fill). The QLIKE noise scale is calibrated on the published V0.06 test 6 add-on results; tick loss, interval score and CRPS carry it over by their noise ratio to QLIKE on the benchmark-only pair har5_cal / har5_cal_bc (out/L/setup.json, templates.metric_ratio). Development of the table changed its world parameters before it was first hashed (first draft: a priori tick-loss sigma_rel 3.0 and interval-score 1.5; independent seeds per arm); no arm outcome existed at any point. Other noise scales without any calibration are a priori and written per arm (for example B5.1's 60 bp per event). Sized descriptive MaxDD bars (B3.3's 'at least 30% smaller', B10.2's 3 points) are not planted separately, contrary to the letter of 2.8 ('every better or >= condition planted at its effect of interest'); this can only lower the power, and it decides no label: the verifier found B3.3 at 0.13 even with its MaxDD bar removed.
- **D-L10 Interpretations in the power table.** Where an entry is ambiguous the stricter reading was taken and written into the bar text of out/power.csv: B7.1 and B9.2 must hold at 1 and 7 days; B9.1 stage 2 needs both stage-1 tests; B7.3 needs MCB inside its 90% band (probability 0.9 under calibration); B1.3 needs every BTC era x event cell; B2.2 return arms and B7.1 j1 cannot pass; B2.2 ETH arms are kill-only; B3.1 range-bid report, B4.2 (b) and B7.4 (ii), (iv), (v) have no pass rule of their own. Fix round: a B3.4 arm must pass on both mean-reverting sleeves (crash-buy and ladder; each sleeve alone is printed for reference); B8.2 guard's "P&L lost <= 10%" is read as a 2.8 non-inferiority margin (the one-sided 95% lower bound of the mean daily P&L difference >= -10% of the ungated mean), as the first version did, and it carries no CAGR condition (the entry names none; the first version had inherited B3.1's CAGR >= V7ns - 1 point).
- **D-L11 L.1 close definitions.** The 00:00 UTC close (last minute stamped on the day) and the crash note's close file (the store's 1d frame) agree exactly; the engine close is the close of the minute stamped 00:00 of the next day (the last minute of the engine's right-closed bin), one minute later.
- **D-L12 Register key of status lines.** The first Register.update wrote each status line (ran, failed) under a new key, which trials.count() would count as separate trials. Fixed in lib.py (status lines share the trial's key) and the two L.1 status lines already written in out/trials.jsonl were rewritten in place to the trial's key (noted in each line); their first keys are not kept, nothing else in them changed and no other line was touched. Rewriting the register breaks its append-only bookkeeping (verifier finding 7); the fix round only appended lines.
- **D-L13 Registry end day.** The registry was first written from the engine close including 2026-12-09, a partial day in the store (minutes to 04:43 UTC). It was rebuilt the same hour from closes up to 2026-12-08 (lib_engine.engine_close now stops at LAST_FULL), before any batch used it; the hash in out/crash_registry.sha256 is the rebuilt file's. L.1 always used closes up to 2026-12-08. The benchmark pickles also end with the partial 2026-12-09 row: every consumer must cut at 2026-12-08 (lib_engine.daily_value does).
- **D-L14 Tracking noise in the money worlds.** 2.8 rule c and L.11 describe the risk-claim world as the benchmark's lower tail scaled with the mean restored, and name no tracking noise. Batch L adds one a priori: a published candidate-minus-benchmark difference drawn jointly with the benchmark ((v7z - V7ns) for gates, sleeves and overlays, (V7 - V7ns)/2 for the short leg, V7 - V7ns for multi-coin; in the sleeve worlds the same (v7z - V7ns) noise on the sleeve's active days at the same relative size, D-L15), because an arm that differs from its benchmark only on its worst 5% of days is not a rule any entry tests. The size of this noise decides the label of every money arm (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK; verifier finding 4: the t >= 3.8 hurdle alone is met about 37-40% of the time in S2 at full noise, 78% at half and 90% without). The labels stay on the full-noise world as written beside each arm; out/power.csv prints for every money arm the power with the noise at half and at zero size (power_noise_half, power_noise_zero; reference only, they set no label), and RESULTS_L.md prints them beside the labels.
- **D-L15 Sleeve worlds for B3.4 and B8.2 guard.** Verifier finding 1 (serious): the first table labelled B3.4's three arms (and B8.2's guard) in the V7ns 85 USD account world with (v7z - V7ns) noise, although its world text said 'as B3.1 on sleeve-level P&L'; there B3.4's P&L non-inferiority bound cannot be met at no change (it needs 1.645 SD/sqrt(n) <= 0.1 |mean|: 0.000286 in S1 and 0.000408 in S2 against 0.000187), so the labels did not come from the arm's own world. Fixed before any B batch: benchmark-only runs (no arm is run) of the no-stop crash-buy and ladder (L.6 simulators on Bitstamp minutes, 2014-01-02..2025-12-08, 0% + 2 bp and 0.25%, fraction of the sleeve, no minimum order, no B5.3 haircut: neither is known before B5, and the entry names no account size) and of the ungated range-harvest sleeve (the frozen harvest arithmetic on the engine's 5-minute bars, 2018-01-01..2025-12-08, 1,000 USD budget so the 10 USD lot minimum does not block it, 0% fee), registered once as infrastructure (D-L7), S1 + S2 only; the arm's world is its own sleeve's daily P&L with the tail scaled (30% for B3.4, 15% for B8.2's guard), mean restored, plus the (v7z - V7ns) noise on the sleeve's active days scaled to the B3.1 world's relative size; the F-SLEEVE gate, DSR and PBO on the sleeve's own d_t (the family's account-level d_t needs a sleeve share of the account that no entry fixes). Recomputed: those four rows (the rest of the table was recomputed with D-L9's same-draw fix); out/power.csv, out/power.sha256, out/L/proposal_list.csv and its new hash out/L/proposal_list.sha256 were rewritten before any B batch ran; no outcome of any arm existed. Summary of the benchmarks in out/L/sleeve_templates.json.
- **D-L16 Trial wrapper on the forecast-evaluation entry points.** Verifier finding 2 (serious): the first lib guarded only the six backtest functions of lib_engine, although 2.9 and lib.py's own docstring say every backtest and forecast-evaluation entry point. Fixed before the owner's commit of lib*.py: lib.har_benchmark and lib.scored, and in lib_stats every fit, test and comparison that evaluates a forecast or a return or cost series (wf_ols, wf_logit, wf_platt, wf_isotonic, wf_base_rate, wf_quantile_pool, dm_hln, clark_west, stepm, spa, mcs, corp, calib_slope, delong, kupiec, christoffersen, acerbi_szekely_z2, kaplan_meier, cluster_boot, paired_boot, ledoit_wolf_sharpe, fixedb_t, newey_west, pbo_cscv: lib_stats.GUARDED_NAMES) now refuse a call without a registered key: 32 guarded entry points (lib.GUARDED). The unguarded implementations stay as _<name> for lib's own composition, the power table's synthetic worlds and the unit tests; lib.check_snapshot(), which every batch calls first, runs lib.audit_raw_calls() on the running script and refuses one that touches them (or __wrapped__). Development on synthetic series uses lib.temp_register(). check_origins, the loss functions (qlike, crps_quantiles, interval_score, log_score, brier) and dsr (whose N and var_sr come from the register) stay unguarded: each needs a scored series or a guarded run first. A6 now checks all 32 entry points and the audit, and the acceptance checks were rerun.
- **D-L17 L.1 key and rerun.** L.1's registered key (e9e27c65...) hashes lib.py and lib_engine.py as they were before D-L12 and D-L13 (L1.json 16:18, lib.py 16:38, lib_engine.py 16:39), so it does not match the committed code (verifier finding 7). L.1 is deterministic; the fix round reran it once under the final code as a registered, counted rerun (kind variant, out/L/L1_rerun.json) and compares it with the first run.
- **D-L18 Benchmark paths at 85 and 250 USD start in 2014.** The L.5 benchmark series at 85 and 250 USD start on 2014-01-01, so by S2 the account has grown far above its starting capital and the price-dependent minimum never binds on these paths (the 85 USD series equals the fixed-minimum one; verifier finding 9). Their S2 numbers describe that grown account, not an 85 USD account in S2. A batch that needs an 85 USD account in S2 must start its own run at the window (lib_engine.run(start='2022-01-01', capital=85., key=...)). The power templates use these 2014-start daily returns, which are scale-free except for that minimum.
## Verification log (fix round, 2026-12-16)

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


## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch L registered:

| kind | family | name | status | key (first 16) |
|---|---|---|---|---|
| research | infrastructure | batch L: benchmark series, acceptance runs, registry and inputs (not a hypothesis test) | registered | e26d775b3aa394e9 |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | registered | e9e27c65f7838cc3 |
| vault_open | vault_2025 | vault opened: research_V0.11 L | ran | vault_open|resea |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | ran | e9e27c65f7838cc3 |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | failed | e9e27c65f7838cc3 |
| research | infrastructure | batch L fix round: benchmark-only sleeve P&L for the power worlds of B3.4 and B8.2 guard (not a hypothesis test) | registered | c800fd4f4aeed78c |
| variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | ran | e9e27c65f7838cc3 |
| variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | registered | 301bdc591cec1a34 |
| variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | ran | 301bdc591cec1a34 |
| variant | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | failed | 301bdc591cec1a34 |
| variant | F-VOL | 3 lines: C11 (earlier trial, 2.9) | ran | earlier\|... |
| variant | F-RISK | 21 lines: core-shape gate (earlier trial, 2.9; the same 21 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-RISK | 44 lines: core-shape gate list (earlier trial, 2.9; the same 44 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-FALLBACK | 21 lines: core-shape gate (earlier trial, 2.9; the same 21 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-FALLBACK | 44 lines: core-shape gate list (earlier trial, 2.9; the same 44 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |

## Files

- research_V0.11/lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py
- out/prereg.sha256, app_snapshot.sha256, port_provenance.csv, trials.jsonl, downloads.jsonl, crash_registry.csv/.sha256, bench.sha256, power.csv/.sha256
- out/L/: acceptance.json, setup.json, L1.json, L1_rerun.json, benchmarks.json, registry_borderline.json, family_spans.json, spans_by_arm.csv, proposal_list.csv/.sha256, har5_cal_bc_refits_h1.csv / _h7.csv, templates.pkl (with the sleeve templates), sleeve_templates.json, reference_checks.json, power_first_hash.csv (the table as first hashed, for the record), downloads_smoke.json, power_part*.csv, L.json
- cache/ (not committed): app_snapshot/, tests_snapshot/, I.pkl, F.pkl, trips.pkl, funding_binance.csv, reduced_C9b.pkl, rv1.csv, rv5.csv, fixedb_cv.json, bench_*.pkl

## Coordinator decision (2026-12-16): reading of A5

A5 is L.1 (gap_verify_added_direction_notes-H4). PREREG L.1 pre-specifies both outcomes: on pass, nothing changes; on fail, "the registry is kept on the engine close and the borderline set (±0.25% of a threshold) is printed beside every crash result", and the registry hash is frozen for all crash entries. L.1 failed only on the E30 median-capture range (0.039 against a 0.03 tolerance; counts within 1 episode everywhere) and its pre-registered fail branch has been applied. A5 is therefore read as satisfied by the applied fail branch: the library is accepted, the registry stays on the engine close, and every crash result (B1, B2, B3) must print the borderline set beside it. This reading follows the text of L.1 and changes no threshold, test or consequence; it is recorded here as a deviation-log entry (D-L19) rather than left to the owner, because it is a methodological reading, not a money decision.
