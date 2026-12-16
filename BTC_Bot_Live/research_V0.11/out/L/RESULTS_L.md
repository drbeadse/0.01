# RESULTS_L: batch L, the shared library (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256). Run 2026-12-16. Code: lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py.

## Verdict

- **Acceptance checks: all pass** (table below). A1-A4 and A6-A10 pass. A5 is the run of L.1 itself.
- **L.1 (gap_verify_added_direction_notes-H4): FAIL.** Episode counts move by at most 1 for every definition, but the E30 median V7ns capture moves by 0.039 (> 0.03) between the engine close and the other two closes (one borderline E30 episode more on the 00:00 close). Pre-registered consequence applied: **the registry is kept on the engine close (out/crash_registry.csv, hash in out/crash_registry.sha256) and its borderline set (+-0.25% of a threshold, out/L/registry_borderline.json) must be printed beside every crash result.**
- **How A5 is read.** L.1 has its own fail branch (keep the engine-close registry, print the borderline set beside every crash result). That branch could never apply if A5 required an L.1 pass, so A5 is read as satisfied by running L.1 and applying its pre-registered consequence. If the owner reads A5 as requiring an L.1 pass, every later batch is blocked by this result; this is flagged, not decided silently.
- **Power table (L.11):** 124 arms written to out/power.csv with out/power.sha256 before any B batch. Labels: descriptive-shadow 82, powered 23, descriptive-shadow (a priori, 2.12) 9, report-only (no pass rule) 4, cannot pass (report-only) 3, kill-only check (no pass rule) 2, decision rule (no test) 1.
- **Proposal list of 2.8 (i) after the cut:** 2 of 42 statistical proposal arms stay (B7.5-1h, B7.5-4h); every other one is descriptive-shadow at its effect of interest and leaves the list. D1.1 (11 cells) and D11.4 (5 arms) are deterministic p-value rules outside the power table and stay (out/L/proposal_list.csv).
- **What the power table says.** No money arm (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) reaches 50% power at its effect of interest: the t >= 3.8 hurdle on Delta-CVaR in S2 (1,438 days) is met about 40% of the time at a 15% CVaR improvement with the published v7z - V7ns tracking noise, and the other conditions (v7z CAGR, MaxDD bars, DSR, PBO, both fee levels) cut it further. Their passes, if any, can create only forward shadow families. Powered arms are mostly add-ons to the HAR (B8), B7.5's 1-h and 4-h bands, B7.6, B9.3 (3), B5.3, B5.5 and B1.4's pooled 3-sigma-drop E30 arm.
- **Switch date (2.5):** 2017-12-31 (the first har5_cal_bc 1-day forecast is made at the end of that day). HAR / EWMA sigma-hat over the next 365 days: median 1.041 (p10 0.84, p90 1.36); EWMA on the day before 0.0693, first HAR 0.0909 (daily).
- **Vault:** batch L reads S3 outcomes (benchmarks and the registry run to 2026-12-08), so one vault_open trial is counted (vault_2025).

## Acceptance checks

| check | result | ok |
|---|---|---|
| A1 | neutral hooks reproduce the frozen engine (max rel. diff 0.0 in 4 configurations, ledgers equal); bid_mask ones = V7ns, zeros = v7z; deposit hook = frozen monthly deposits; value-percentile identity patch leaves E0 unchanged | yes |
| A2 | V7ns 2014-01-01..2025-12-08, 1,000 USD, cex0: CAGR 71.44% (71 +- 2), MaxDD -65.51% (-65.5 +- 1.5); 85 USD daily returns vs goal_feasibility series.pkl: corr 1.000000 (fixed 10 USD minimum) and 1.000000 (price-dependent minimum) | yes |
| A2b | S0 warm-up: first S0 day with a target 2011-08-19, usable S0 span 866 days -> S0 checks run | yes |
| A3 | rv1_daily vs data/research_cache/rv.csv: 5552 days, median abs rel diff 1.1e-15 | yes |
| A3b | har_benchmark(h, 'rv1', smear=False) vs magnitude.walk(D, h, cal=True).pred: max rel diff 0.0e+00 (h=1), 0.0e+00 (h=7) | yes |
| A3c | rv5_daily vs the store's 5m frame: 5551 days, median abs rel diff 0.0e+00 | yes |
| A4 | 100 null worlds of 20 correlated series: FWER StepM 0.03, SPA 0.03, MCS(alpha 0.05) 0.06 (<= 0.07; MCS at 90%: 0.10 vs nominal 0.10); DM-HLN size 0.052 (h=1), 0.058 (h=7); KV b=0.1 table to 2 decimals (MC cross-check max diff 0.023, D-L4); Kaplan-Meier hand example | yes |
| A5 | L.1 gap_verify_added_direction_notes-H4 ran: FAIL (see below); its pre-registered consequence is applied | yes |
| A6 | the trial wrapper refuses a call without a key and with an unregistered key; runs after registration; a rerun is registered again | yes |
| A7 | label closure: every walk-forward fit drops a pair whose outcome closes after the refit time; the scorer raises on an origin later than window_end - H | yes |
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

S1, S2 and S3 separately, and every cost level, are in out/L/benchmarks.json.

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

| arm | delta* (rule) | power at delta* | power at bar | MDE80 | label |
|---|---|---|---|---|---|
| B1.1-F3F4 | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B1.1-F4b | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B1.2-bottom | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B1.2-top | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B1.3 | 0 (c (coverage/calibration planted at the correct value)) | 0.000 |  |  | descriptive-shadow |
| B1.4-drop3sd-E7 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.376 | 0.020 | 0.4821 | descriptive-shadow |
| B1.4-drop3sd-E30 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.617 | 0.004 | 0.6144 | powered |
| B1.4-oiflush-E7 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.000 | 0.000 |  | descriptive-shadow |
| B1.4-oiflush-E30 | 0.6667 (c (two-sided ratio claim: 1/1.5)) | 0.000 | 0.000 |  | descriptive-shadow |
| B2.1-F7 | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B2.1-F30 | 0.4 (a) | 0.000 | 0.000 |  | descriptive-shadow |
| B2.2-BTC-skew1m | -0.105 (b) | 0.099 | 0.000 | -0.4494 | descriptive-shadow |
| B2.2-BTC-skew3m | -0.07 (b) | 0.101 | 0.000 |  | descriptive-shadow |
| B2.2-BTC-ret1m | -0.025 (b) |  |  |  | cannot pass (report-only) |
| B2.2-BTC-ret3m | -0.07 (b) |  |  |  | cannot pass (report-only) |
| B2.2-ETH-skew1m | -0.07 (b) |  |  |  | kill-only check (no pass rule) |
| B2.2-ETH-skew3m |  (b) |  |  |  | kill-only check (no pass rule) |
| B2.3 | 0.03 (c) | 0.010 | 0.000 |  | descriptive-shadow |
| B2.4-A | 1.75 (c) | 0.378 | 0.096 | 2.349 | descriptive-shadow |
| B2.4-B | 1.75 (c) | 0.173 | 0.056 | 2.556 | descriptive-shadow |
| B8.4-tail | 2.5 (c) | 0.035 | 0.028 | 8.684 | descriptive-shadow |
| B3.1-G1-M0 | 0.15 (c) | 0.170 | 0.100 |  | descriptive-shadow |
| B3.1-G1-Mstar | 0.15 (c) | 0.170 | 0.100 |  | descriptive-shadow |
| B3.1-G2-M0 | 0.15 (c) | 0.170 | 0.100 |  | descriptive-shadow |
| B3.1-G2-Mstar | 0.15 (c) | 0.170 | 0.100 |  | descriptive-shadow |
| B3.1-rangebid-report |  (-) |  |  |  | report-only (no pass rule) |
| B3.2-M0 | 0.15 (c) | 0.070 | 0.020 |  | descriptive-shadow |
| B3.2-Mstar | 0.15 (c) | 0.060 | 0.020 |  | descriptive-shadow |
| B3.3-crashbuy-A | 0.15 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.3-crashbuy-B | 0.15 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.3-ladder-A | 0.15 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.3-ladder-B | 0.15 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.4-delayed_stop | 0.3 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.4-cooldown | 0.3 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B3.4-dd_stop | 0.3 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B4.1-A | 0.15 (c) | 0.315 | 0.130 |  | descriptive-shadow (a priori, 2.12) |
| B4.1-B | 0.15 (c) | 0.175 | 0.020 |  | descriptive-shadow |
| B4.1-C | 0.15 (c) | 0.175 | 0.020 |  | descriptive-shadow |
| B4.2-b |  (-) |  |  |  | decision rule (no test) |
| B4.2-e | 0.15 (c) | 0.100 | 0.000 |  | descriptive-shadow |
| B4.2-off | 0.15 (c) | 0.150 | 0.050 |  | descriptive-shadow |
| B4.3 | 0.15 (c) | 0.025 | 0.000 |  | descriptive-shadow |
| B4.4-PL | 2.025 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B4.4-VWAP | 2.025 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B4.4-PL+1y | 2.025 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B5.1-policy | 2 (c) | 0.079 | 0.044 |  | descriptive-shadow (a priori, 2.12) |
| B5.1-Dnf-W5 | 0.15 (c) | 0.193 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |
| B5.1-Dnf-W15 | 0.15 (c) | 0.193 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |
| B5.1-Dnf-W60 | 0.15 (c) | 0.193 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |
| B5.1-Dnf-W240 | 0.15 (c) | 0.193 | 0.100 | 0.4059 | descriptive-shadow (a priori, 2.12) |
| B5.2 | 0.15 (c) | 0.480 | 0.216 | 0.2162 | descriptive-shadow |
| B5.3 | 2.5 (c) | 1.000 | 0.452 | 2.375 | powered |
| B5.4 | 3 (c) | 0.082 | 0.060 | 14.1 | descriptive-shadow |
| B5.5-AR | 0.75 (c) | 0.989 | 0.256 | 0.5579 | powered |
| B5.5-CS | 0.75 (c) | 0.989 | 0.256 | 0.5579 | powered |
| B5.6-guard | 1.5 (c) | 0.006 | 0.004 |  | descriptive-shadow (a priori, 2.12) |
| B5.6-basis_window | 1.5 (c) | 0.006 | 0.004 |  | descriptive-shadow (a priori, 2.12) |
| B6.2-S | 0.15 (c) | 0.275 | 0.000 |  | descriptive-shadow |
| B6.2-Q | 0.15 (c) | 0.275 | 0.000 |  | descriptive-shadow |
| B7.1-b | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-c | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-d | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-e | 0.045 (c) | 0.000 | 0.000 | 0.2071 | descriptive-shadow |
| B7.1-g | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-g2 | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-k | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-h | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-i | 0.045 (c) | 0.000 | 0.000 | 0.1908 | descriptive-shadow |
| B7.1-j1 | 0.045 (c) |  |  |  | cannot pass (report-only) |
| B7.1-j2 | 0.045 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.2-t | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.2-evt | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.2-evt_hmm | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.2-cqr | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.2-qgbm | 0.03 (c (coverage planted correct; tick loss: 3% lower where the bar is only lower)) | 0.000 | 0.000 |  | descriptive-shadow |
| B7.3-mag_1d-isotonic | 0.03 (c) | 0.496 | 0.000 | 0.06 | descriptive-shadow |
| B7.3-mag_1d-platt | 0.03 (c) | 0.496 | 0.000 | 0.06 | descriptive-shadow |
| B7.3-mag_7d-isotonic | 0.03 (c) | 0.003 | 0.000 |  | descriptive-shadow |
| B7.3-mag_7d-platt | 0.03 (c) | 0.003 | 0.000 |  | descriptive-shadow |
| B7.3-mag_1d_cal-isotonic | 0.03 (c) | 0.496 | 0.000 | 0.06 | descriptive-shadow |
| B7.3-mag_1d_cal-platt | 0.03 (c) | 0.496 | 0.000 | 0.06 | descriptive-shadow |
| B7.4-b | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-c | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-d | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-e | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-f | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-g | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-h | 0.03 (c) | 0.021 | 0.000 |  | descriptive-shadow |
| B7.4-iii | 0.03 (c (non-inferiority at no change; better than the median member at 3%)) | 1.000 | 0.000 | 0.0075 | powered |
| B7.4-ii |  (-) |  |  |  | report-only (no pass rule) |
| B7.4-iv |  (-) |  |  |  | report-only (no pass rule) |
| B7.4-v |  (-) |  |  |  | report-only (no pass rule) |
| B7.5-1h | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.902 | 0.904 |  | powered |
| B7.5-4h | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.864 | 0.840 |  | powered |
| B7.5-1d | 0 (c (independence and coverage planted correct; IS non-inferior at no change)) | 0.029 | 0.024 |  | descriptive-shadow |
| B7.5-daily-hl | 0.03 (c) | 0.046 | 0.000 |  | descriptive-shadow |
| B7.6-allhz | 0.03 (c) | 0.786 | 0.000 | 0.0425 | powered |
| B7.6-logistic | 0.03 (c) | 0.867 | 0.000 | 0.025 | powered |
| B8.1-txtfr | 0.03 (c) | 0.111 | 0.000 | 0.04167 | descriptive-shadow |
| B8.1-exflow | 0.03 (c) | 0.809 | 0.000 | 0.02971 | powered |
| B8.1-adract | 0.03 (c) | 0.809 | 0.000 | 0.02971 | powered |
| B8.1-hash | 0.03 (c) | 0.809 | 0.000 | 0.02971 | powered |
| B8.1-fee | 0.03 (c) | 0.809 | 0.000 | 0.02971 | powered |
| B8.2-cpi | 0.03 (c) | 0.902 | 0.000 | 0.02854 | powered |
| B8.2-fomc | 0.03 (c) | 0.902 | 0.000 | 0.02854 | powered |
| B8.2-fomc_next | 0.03 (c) | 0.902 | 0.000 | 0.02854 | powered |
| B8.2-guard | 0.15 (c) | 0.000 | 0.000 |  | descriptive-shadow |
| B8.3-holiday | 0.03 (c) | 0.972 | 0.000 | 0.0276 | powered |
| B8.3-dst | 0.03 (c) | 0.967 | 0.000 | 0.02763 | powered |
| B8.4-premium | 0.03 (c) | 0.748 | 0.028 | 0.03284 | powered |
| B8.4-discount | 0.03 (c) | 0.748 | 0.028 | 0.03284 | powered |
| B8.4-intraday-1h | 0.03 (c) | 0.979 | 0.000 | 0.02736 | powered |
| B8.4-intraday-6h | 0.03 (c) | 0.979 | 0.000 | 0.02736 | powered |
| B9.1-s1-logloss | 0.015 (c) | 0.001 | 0.000 | 0.03949 | descriptive-shadow |
| B9.1-s1-qlike | 0.03 (c) | 0.417 | 0.044 | 0.04 | descriptive-shadow |
| B9.1-s2 | 0.03 (c) | 0.000 | 0.000 | 0.04055 | descriptive-shadow |
| B9.2-linear | 0.03 (c) | 0.000 | 0.000 | 0.08222 | descriptive-shadow |
| B9.2-gbm | 0.03 (c) | 0.000 | 0.000 | 0.08409 | descriptive-shadow |
| B9.3-1 | 0.045 (c) | 0.302 | 0.000 | 0.06061 | descriptive-shadow |
| B9.3-2 | 0.03 (c) | 0.000 | 0.000 | 0.08164 | descriptive-shadow (a priori, 2.12) |
| B9.3-3 | 0.03 (c) | 0.995 | 0.000 | 0.02489 | powered |
| B10.2-D | 0.15 (c) | 0.165 | 0.000 |  | descriptive-shadow |
| B10.2-V | 0.15 (c) | 0.165 | 0.000 |  | descriptive-shadow |
| B10.3 | 0.15 (c) | 0.020 | 0.000 |  | descriptive-shadow |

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

- **lib.py**: paths and the windows of 2.3 (lib.WINDOWS, S0-S3), seeds (seed_of), the snapshot import (snap, check_snapshot: every batch calls it first), check_prereg, the register (register(), Register.register / require / update / vault_open; guarded entry points refuse unregistered keys), dl() for the allowed hosts; loaders minutes, binance_minutes, cex_quotes, daily_closes_ext, frame, cm(lag_days=1), rf, funding, funding_daily, metrics, premium; downloads binance_klines (asset ids split on reuse), quarterly_contracts / front_quarter / quarterly_klines, bvol, deribit_dvol, fred, cex_trades, hl_funding, kraken_funding, okx_funding (never a backtest input), okx_lending; daily frames daily_close(kind), rv1_daily, rv5_daily, har_benchmark(h, target, smear), ewma_sigma, sigma_hat (switch date), closed_pairs, check_origins, scored; the registry (crash_events, decluster, crash_registry, EVENTS); synthetic(); replay_book().
- **lib_engine.py**: run(ex, X, short, no_rf, capital, start, frozen, min_rule, inp, key=...) with hooks X['f'] (target), band/minabs/minfrac/minbtc (hook ii: the price-dependent minimum is the default below 1,000 USD), bid_mask (hook i), dep (hook iv; deposit_bars, monthly_deposits) and reduced_inputs(name, vp) (hook iii, C9b and value-percentile overrides); bench(name, capital, ex) for the L.5 series (cut at 2026-12-08); bar_of_day, scale_fn, engine_close; sleeves MinuteData, sleeve_crashbuy, sleeve_ladder (zero_fee_edge rules, minimum hook), harvest_sleeve (the frozen harvest arithmetic with the minimum hook), rangebid_pair; the short-leg engine run_short with neutral_X and the X layout of ilib_r.
- **lib_stats.py**: politis_white, sb_indices, paired_boot (cagr, maxdd, cvar, sharpe, mean), metrics, ledoit_wolf_sharpe, lrv, newey_west, fixedb_t (KV critical values), dm_hln, clark_west, qlike, crps_quantiles, interval_score, stepm, spa, mcs, holm, bh, dsr (var_sr required), var_sr_floor, sr_moments, pbo_cscv, log_score, brier, brier_decomp, pav, corp, calib_slope, logistic_fit, delong, kupiec, christoffersen, acerbi_szekely_z2, exact_poisson_lower, kaplan_meier, date_clusters, cluster_boot, the river-default detectors (ADWIN, PageHinkley, KSWIN, DDM, EDDM), GBM settings, and the label-closed walk-forward fits wf_ols, wf_logit, wf_platt, wf_isotonic, wf_base_rate, wf_quantile_pool.
- **lib_power.py**: the arms table (build_arms) and simulators behind out/power.csv; D5b can reuse the money-world generators.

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
- **D-L4 Fixed-b critical values.** lib uses the Kiefer-Vogelsang (2005) Bartlett polynomial (95% at b = 0.1: 1.866), which A4 checks against the table to two decimals. A Monte Carlo of the fixed-b limit (400,000 draws, T = 1,000; stable for T = 500-5,000) gives 1.843 at 95% (max difference 0.023 over the four levels). The paper could not be re-read from this machine; the coefficients are as recalled. The KV value is the larger (the conservative choice). fixedb_t's p-value comes from the simulated limit; its reject5 flag uses the KV value.
- **D-L5 Dry run of L.1.** To test the code path, L.1 was run once against a temporary register before the registered run, and its numbers were printed. No code or parameter was changed after it; the registered run (out/trials.jsonl) is the same deterministic computation.
- **D-L6 Setup crash and resume.** The registered setup stopped after L.1 on a type error in the template step (a numpy array used as a Series). The tail was re-run with 'b_L.py resume' without registering anything again and without re-running L.1 (its outputs were already written); the benchmarks and the registry were not rebuilt.
- **D-L7 Infrastructure registration.** The trial wrapper refuses any engine call without a registered key, including batch L's own benchmark and acceptance runs. They run under one key registered in family 'infrastructure' (not an F-* family, not a hypothesis test); the A6 unit test uses a temporary register.
- **D-L8 Earlier trials registered by batch L.** 2.9's earlier trials that trials.BACKFILL does not hold are registered once here (kind 'variant'): C11's 3 DVOL-band horizons (F-VOL) and the core-shape gate's 21 + 44 core trials (in F-RISK and again in F-FALLBACK, as 2.8 counts them for every arm of both families). V0.06 tests 6 and 7 are in BACKFILL ('magnitude' n = 7, 'tail' n = 2) and are not registered again. The 9 M* composition choices are data-decided in B1-B2 and are left to batch B3. Later batches must not register these again.
- **D-L9 Power table: approximations.** L.11's worlds are fixed in lib_power.py's docstring and written beside every arm in out/power.csv. Shortcuts in the simulation (not in any arm's own test): StepM and SPA by the critical value of the max of m equicorrelated (rho 0.5) normals (the arm is the family's strongest member); Delta-CVaR's t by the influence-function HAC SE (checked against the 1,000-draw paired bootstrap on 20 planted worlds: median t ratio 1.02); the MCS condition of B7.1 and B7.4 by its two-model equivalent (DM p < 0.05); DSR with var_sr at its floor 1/n (the measured cross-arm variance exists only after the runs); 1,000 worlds (200 for engine-based money arms), MDE80 from a coarser grid (150 / 60 worlds a point). The QLIKE noise scale is calibrated on the published V0.06 test 6 add-on results; tick loss, interval score and CRPS carry it over by their noise ratio to QLIKE on the benchmark-only pair har5_cal / har5_cal_bc (out/L/setup.json, templates.metric_ratio). Development of the table changed its world parameters before it was hashed (first draft: a priori tick-loss sigma_rel 3.0 and interval-score 1.5; independent seeds per arm); no arm outcome existed at any point. Other noise scales without any calibration are a priori and written per arm (for example B5.1's 60 bp per event). Sized descriptive MaxDD bars are not planted separately, which can only lower the power (more arms descriptive-shadow).
- **D-L10 Interpretations in the power table.** Where an entry is ambiguous the stricter reading was taken and written into the bar text of out/power.csv: B7.1 and B9.2 must hold at 1 and 7 days; B9.1 stage 2 needs both stage-1 tests; B7.3 needs MCB inside its 90% band (probability 0.9 under calibration); B1.3 needs every BTC era x event cell; B2.2 return arms and B7.1 j1 cannot pass; B2.2 ETH arms are kill-only; B3.1 range-bid report, B4.2 (b) and B7.4 (ii), (iv), (v) have no pass rule of their own.
- **D-L11 L.1 close definitions.** The 00:00 UTC close (last minute stamped on the day) and the crash note's close file (the store's 1d frame) agree exactly; the engine close is the close of the minute stamped 00:00 of the next day (the last minute of the engine's right-closed bin), one minute later.
- **D-L12 Register key of status lines.** The first Register.update wrote each status line (ran, failed) under a new key, which trials.count() would count as separate trials. Fixed in lib.py (status lines share the trial's key) and the two L.1 status lines already written in out/trials.jsonl were rewritten to the trial's key (noted in each line). No other line was touched.
- **D-L13 Registry end day.** The registry was first written from the engine close including 2026-12-09, a partial day in the store (minutes to 04:43 UTC). It was rebuilt the same hour from closes up to 2026-12-08 (lib_engine.engine_close now stops at LAST_FULL), before any batch used it; the hash in out/crash_registry.sha256 is the rebuilt file's. L.1 always used closes up to 2026-12-08. The benchmark pickles also end with the partial 2026-12-09 row: every consumer must cut at 2026-12-08 (lib_engine.daily_value does).

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch L registered:

| kind | family | name | status | key (first 16) |
|---|---|---|---|---|
| research | infrastructure | batch L: benchmark series, acceptance runs, registry and inputs (not a hypothesis test) | registered | e26d775b3aa394e9 |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | registered | e9e27c65f7838cc3 |
| vault_open | vault_2025 | vault opened: research_V0.11 L | ran | vault_open|resea |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | ran | e9e27c65f7838cc3 |
| test | deterministic | L.1 gap_verify_added_direction_notes-H4: crash-registry robustness | failed | e9e27c65f7838cc3 |
| variant | F-VOL | 3 lines: C11 (earlier trial, 2.9) | ran | earlier\|... |
| variant | F-RISK | 21 lines: core-shape gate (earlier trial, 2.9; the same 21 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-RISK | 44 lines: core-shape gate list (earlier trial, 2.9; the same 44 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-FALLBACK | 21 lines: core-shape gate (earlier trial, 2.9; the same 21 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |
| variant | F-FALLBACK | 44 lines: core-shape gate list (earlier trial, 2.9; the same 44 counted in F-RISK and F-FALLBACK) | ran | earlier\|... |

## Files

- research_V0.11/lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py
- out/prereg.sha256, app_snapshot.sha256, port_provenance.csv, trials.jsonl, downloads.jsonl, crash_registry.csv/.sha256, bench.sha256, power.csv/.sha256
- out/L/: acceptance.json, setup.json, L1.json, benchmarks.json, registry_borderline.json, family_spans.json, spans_by_arm.csv, proposal_list.csv, har5_cal_bc_refits_h1.csv / _h7.csv, templates.pkl, downloads_smoke.json, power_part*.csv, L.json
- cache/ (not committed): app_snapshot/, tests_snapshot/, I.pkl, F.pkl, trips.pkl, funding_binance.csv, reduced_C9b.pkl, rv1.csv, rv5.csv, fixedb_cv.json, bench_*.pkl
