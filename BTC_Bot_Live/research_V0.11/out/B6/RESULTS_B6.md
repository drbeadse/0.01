# RESULTS_B6: batch B6, the short leg at real venues (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab before the run and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab after it (out/prereg.sha256; unchanged, never edited). Code: b6_short.py (the run; SHA-256 034168ff77606b8f...), b6_report.py (this file). lib*.py not edited. 577 engine runs, elapsed 537 s, at most 2 worker processes. The research scripts ran no git command; while cleaning up after the run the operator issued one read-only `git status` by mistake (output discarded, nothing changed; reported here for completeness).

**Fix round 1** (adversarial verifier: 1 serious and 5 minor findings; Verification log below): b6_fix1.py, one counted run on real data 2026-12-17T08:50:53Z to 2026-12-17T08:56:23Z UTC (PREREG.md SHA-256 before and after: 2b8d6648194dc2bf... / 2b8d6648194dc2bf..., unchanged; b6_short.py unchanged, SHA-256 034168ff7760 = the registered file; b6_fix1.py 20de7fd1fabb; lib*.py not edited). 348 engine runs, at most 2 worker processes. The serious finding (B6.5's 'split vs single venue' mixed the range-bid on/off effect into the venue comparison) was fixed by rerunning the split, its reference and the parking with a core matched to B6.1-HL (core-only, share 0; D-B6-13) as one counted variant trial; the registered B6.5 runs it builds on were reproduced (largest |difference| over 21 cells x 7 leaves 0.0e+00; 85 USD daily values of V7ns, core-only V7ns, the reference and B6.1-HL against the registered csv, which keeps 10 significant digits: largest relative difference 4.9e-10). B6.3 is now recorded **ADL-exposed** by PREREG's rule as written (its otherwise branch; no rerun, D-B6-14). One more vault_open was counted (B6.5's S3 rows were recomputed). No B6.1, B6.2 or B6.4 number or verdict changed; B6.5's outputs changed (the 'vs single venue' numbers and break-even sizes; the registered ones are kept below, marked superseded).

## Verdict

- **B6.1 venue_decision_integrated-H1 (descriptive recomputation, 4 runs in family `descriptive`, no pass bar).** Numbers per arm and window below, beside the gap study; they go to the venue decision table and the owner's card. Nothing else changes.
- **B6.2-S volatility_regimes-H4 (vol-scaled): FAILED.** Own rule met in all four cost x window cells: no; F-SHORT gate: no; DSR >= 0.95: yes; S3: kill not applicable (equal to the unscaled short on every S3 day); 2018-19 stresses: reversed (Delta CVaR between -5e-6 and 0, i.e. no effect, counted as a reversal by the strict rule). Label (power table): descriptive-shadow (power 0.280). Consequence: the unscaled short stays in the forward-shadow spec. Reasons: own rule not met in c1|S1, c1|S2, c2|S1, c2|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 0.903); reversed under a 2018-2019 funding stress.
- **B6.2-Q volatility_regimes-H4 (squeeze skip): FAILED.** Own rule met in all four cost x window cells: no; F-SHORT gate: no; DSR >= 0.95: no; S3: kill not applicable (equal to the unscaled short on every S3 day); 2018-19 stresses: not reversed. Label (power table): descriptive-shadow (power 0.280). Consequence: the unscaled short stays in the forward-shadow spec. Reasons: own rule not met in c1|S1, c1|S2, c2|S1, c2|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95.
- **B6.3 short_leg_small_venue-H3 (deterministic): failed - ADL-exposed** (fix round 1, D-B6-14): venues with ADL are marked "ADL-exposed" in the venue decision table. PREREG's rule as written: the S1 (2020-21) next-open loss is +3.49 pts/yr, not <= 0.25 x the S1 short-leg gain (-6.10 pts/yr arithmetic; 0.25 x = -1.53), so the rule's otherwise branch holds. Every other reading gives the same mark (share lost with next-open re-entry, bar 0.25): S2 0.746, S3 0.537, 2018-19 stresses 0.726 / 0.768, S1 + S2 pooled 2.330. This supersedes the registered "not decidable on S1 (no gain to keep)" (D-B6-6 fallback), which overrode the rule's explicit otherwise branch. Re-entry after 5 minutes loses 0.029 of the S2 gain, after 1 hour 0.114; closed at the day's low it gains.
- **B6.4 instruments_venues-H11V (deterministic): output only.** The pre-registered "smallest account with >= 80% of S1's gain" is undefined (the divisible short loses in S1 at every size). Descriptive, smallest of 85 / 250 / 1,000 USD keeping >= 80%: S2: Binance-50 250 USD, Binance-100 1000 USD, Bybit-5 250 USD, Bybit-100 1000 USD, OKX 85 USD, Kraken 85 USD, Hyperliquid 85 USD, Coinbase-US 1000 USD; 2018-19 (stress (i)): Binance-50 250 USD, Binance-100 1000 USD, Bybit-5 85 USD, Bybit-100 1000 USD, OKX 85 USD, Kraken 85 USD, Hyperliquid 85 USD, Coinbase-US 1000 USD.
- **B6.5-split instruments_venues-H12V (deterministic): output only** (fix round 1 for the venue comparison). Break-even size vs V7ns (share 1 on both sides, registered, matched): S1 > 5,000 USD in every cell (the short itself loses in S1); S2 1.0 USD/0.00%: 863 USD, 1.0 USD/0.10%: 3328 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: 3280 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD. **Split vs single venue with a matched core** (both core-only, share 0, as B6.1-HL; D-B6-13): S1 1.0 USD/0.00%: 108 USD, 1.0 USD/0.10%: 172 USD, 1.0 USD/0.25%: 461 USD, 3.6 USD/0.00%: 423 USD, 3.6 USD/0.10%: 598 USD, 3.6 USD/0.25%: 1689 USD, 7.0 USD/0.00%: 825 USD, 7.0 USD/0.10%: 1158 USD, 7.0 USD/0.25%: 3465 USD; S2 1.0 USD/0.00%: > 5000 USD, 1.0 USD/0.10%: > 5000 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: > 5000 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD. Split (core-only) vs core-only V7ns at CEX.IO: S1 1.0 USD/0.00%: > 5000 USD, 1.0 USD/0.10%: > 5000 USD, 1.0 USD/0.25%: > 5000 USD, 3.6 USD/0.00%: > 5000 USD, 3.6 USD/0.10%: > 5000 USD, 3.6 USD/0.25%: > 5000 USD, 7.0 USD/0.00%: > 5000 USD, 7.0 USD/0.10%: > 5000 USD, 7.0 USD/0.25%: > 5000 USD; S2 1.0 USD/0.00%: 155 USD, 1.0 USD/0.10%: 173 USD, 1.0 USD/0.25%: 206 USD, 3.6 USD/0.00%: 480 USD, 3.6 USD/0.10%: 532 USD, 3.6 USD/0.25%: 668 USD, 7.0 USD/0.00%: 940 USD, 7.0 USD/0.10%: 1022 USD, 7.0 USD/0.25%: 1289 USD. The registered "vs single venue" break-even sizes (S1 183-1,326 USD) are superseded: they came from the range bid being on in the split and off in B6.1-HL, not from the venue (decomposition in the B6.5 section). The matched S1 sizes reflect V7's short losing in 2020-21 (the one-day delay trimmed that loss), not low friction; in S2, where the short earns, the split's friction exceeds the CEX.IO core's fee advantage at every size on the grid. Permanent parking loses 13-15 points a year in S2 and about 60 in S1 against V7ns.
- **B6.5-delay (deterministic): ran** - not decidable on S1 at 85, 250 USD (no gain to keep). Descriptive only: kept 0.088 / 0.083 of the gain in S2 at 85 / 250 USD (worst episode -14.59 vs -12.32% of equity, more than 2 points worse), 0.869 / 0.948 in 2018-19 (stress (i)) and 0.958 / 0.941 in S3. **Inconsistency (fix round 1, D-B6-15):** B6.2 handles a non-positive reference gain by gain_arm >= gain_u - 0.1 |gain_u| (D-B6-5), B6.3-B6.5 by "not decidable" (D-B6-6); both were fixed before the run. Under B6.2's convention this arm would read "delay tolerable" in S1 at both sizes (-15.65 vs -15.88 CAGR pts at 85 USD, worst episode within 2 points), and so would the kept ratio of two losses (0.986), while the literal g >= 0.8 x g_ref reads "not tolerable"; the readings disagree, so the registered "not decidable" stands. In S2, where the gain is positive, the delay keeps only 0.088 of it at 85 USD.
- **Note for the owner / architect:** the deterministic decision rules of B6.3-B6.5 are stated as shares of "S1's gain", and B6 shared fixes S1 = 2020-2021, in which V7's short lost money (-6 pts/yr arithmetic, -16 CAGR points). B6.3 is decided anyway, because its rule has an otherwise branch and every reading agrees (ADL-exposed); B6.4's smallest-account output and B6.5-delay cannot be decided as written. In the source notes (short_leg_small_venue.md, instruments_venues.md) "S1" and "S1-venue" mean the gap study's scenario S1 (V7's short at a perp venue, in-sample 2018-2025, +8.81 pts/yr), not the 2020-21 window; PREREG's B6-shared line redefined it (verifier finding 6). The same will hit D4.1, D4.2 and D4.5. A dated amendment would be needed to decide these rules on another span (e.g. the S1-venue gain over S1 + S2); PREREG.md is not edited here.
- **Vault:** S3 outcomes were read (kill-only and reported), so one `vault_open` trial was counted (vault_2025); fix round 1 recomputed B6.5's S3 rows and counted one more (`vault_open` B6 fix1).

## Inputs from earlier batches

- Batch L: lib accepted (coordinator decision on A5: the L.1 fail branch applies; the registry stays on the engine close). B6 uses no 2.7 registry event; B6.3 prints its own borderline set (D-B6-12).
- D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded **ABSENT** (two-sided 5%; one-sided reading gives present in 2023, point-sign reading in 6 years; D-D13-3). B6.2 is read with this label: its rationale is only "vol scaling trims extreme returns".
- D6.2: Holm is the primary family test in every family (out/D6/family_test_primary.json); StepM is reported. D6.4: program FDR of the gate as written 0.0 (FWER 0.0, power 0.044); verdicts stand, no descriptive-only label. D6.3 contamination discount (2.11 e): an S3 annualized SR or t below 2.59 is consistent with selection noise (K = 145 openings).
- B5: no fill haircut and the flat 2 bp cost stay; B6 trades only at the daily decision (engine fills), so neither enters B6 directly.

## Engine equivalence (D-B6-1)

Largest relative difference of the daily account value (neutral hooks): neutral_vs_run_short 0.0e+00, hl_vs_run_short 0.0e+00, hl_vs_run_short_XA 0.0e+00, v7ns_85_vs_L5 0.0e+00, v7ns_1000_vs_L5 0.0e+00, ok True.

Inputs: Hyperliquid funding {'first': '2023-05-12 00:00:00.048000+00:00', 'last': '2026-12-09 23:00:00.030000+00:00', 'hours': 30822, 'days': 1308}; OKX USDT lending {'first': '2021-12-14 09:00:00+00:00', 'last': '2026-12-16 16:00:00+00:00', 'rows': 43871, 'first_day': '2021-12-14', 'mean_rate_x09': 0.037995265504939625}; sigma-hat switch date 2017-12-31.

## B6.1 venue_decision_integrated-H1: single-venue screen (descriptive recomputation)

Benchmark: core-only V7ns at CEX.IO 0% + 2 bp (share 0, no short). Each window is a fresh run from its first day at the stated capital (D-B6-2). Delta Sharpe: paired stationary bootstrap, mean block 20 days, 5,000 draws, one-sided p of H0 Delta <= 0 and two-sided p. S3 is kill-only and reported; its numbers sit beside the contamination discount (t 2.59).

**85 USD** (primary)

| arm | window | CAGR arm | CAGR bench | Delta CAGR | Sharpe arm | Sharpe bench | Delta Sharpe [95% CI] | p one / two | MaxDD arm | MaxDD bench | short split price / funding+borrow / fees / basis / conv (pts/yr) | episodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B6.1-HL | stress0 | 45.79 | 25.08 | +20.71 | 1.00 | 0.70 | +0.299 [-0.088, 0.807] | 0.104 / 0.208 | -41.72 | -41.26 | 16.65 / 0.00 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | stress10 | 44.36 | 25.08 | +19.28 | 0.98 | 0.70 | +0.279 [-0.105, 0.778] | 0.115 / 0.230 | -41.72 | -41.26 | 16.68 / -1.00 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | S1 | 134.18 | 149.91 | -15.73 | 1.86 | 1.99 | -0.129 [-0.437, 0.096] | 0.833 / 0.334 | -41.50 | -40.34 | -6.19 / 0.41 / -0.11 / -0.08 / 0.00 | 4 |
| B6.1-HL | S2 | 44.05 | 37.79 | +6.25 | 1.21 | 1.13 | +0.082 [-0.236, 0.473] | 0.325 / 0.651 | -34.03 | -29.39 | 5.20 / 0.48 / -0.16 / -0.00 / 0.00 | 12 |
| B6.1-HL | S3 | 34.93 | 2.89 | +32.03 | 1.37 | 0.24 | +1.127 [-0.113, 2.898] | 0.093 / 0.187 | -19.11 | -17.38 | 27.90 / 0.88 / -0.23 / -0.04 / 0.00 | 5 |
| B6.1-HL | IS | 63.34 | 56.36 | +6.98 | 1.33 | 1.25 | +0.077 [-0.124, 0.296] | 0.223 / 0.447 | -47.98 | -47.55 | 5.22 / 0.34 / -0.15 / -0.02 / 0.00 | 22 |
| B6.1-OKX | stress0 | 45.18 | 25.08 | +20.10 | 0.99 | 0.70 | +0.291 [-0.093, 0.793] | 0.107 / 0.214 | -41.76 | -41.26 | 16.41 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | stress10 | 43.81 | 25.08 | +18.73 | 0.97 | 0.70 | +0.272 [-0.110, 0.763] | 0.118 / 0.236 | -41.76 | -41.26 | 16.46 / -0.99 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | S1 | 133.77 | 149.91 | -16.14 | 1.86 | 1.99 | -0.132 [-0.439, 0.093] | 0.837 / 0.326 | -41.53 | -40.34 | -6.18 / 0.41 / -0.12 / -0.08 / 0.00 | 4 |
| B6.1-OKX | S2 | 43.47 | 37.79 | +5.68 | 1.21 | 1.13 | +0.073 [-0.237, 0.450] | 0.338 / 0.676 | -34.13 | -29.39 | 4.96 / 0.49 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX | S3 | 31.27 | 2.89 | +28.38 | 1.29 | 0.24 | +1.047 [-0.109, 2.735] | 0.098 / 0.196 | -19.01 | -17.38 | 25.55 / 0.45 / -0.23 / -0.04 / 0.00 | 5 |
| B6.1-OKX | IS | 62.93 | 56.36 | +6.57 | 1.32 | 1.25 | +0.072 [-0.131, 0.290] | 0.238 / 0.476 | -48.04 | -47.55 | 5.15 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-OKX-Earn | stress0 | 45.18 | 25.08 | +20.10 | 0.99 | 0.70 | +0.291 [-0.093, 0.793] | 0.107 / 0.214 | -41.76 | -41.26 | 16.41 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | stress10 | 43.81 | 25.08 | +18.73 | 0.97 | 0.70 | +0.272 [-0.110, 0.763] | 0.118 / 0.236 | -41.76 | -41.26 | 16.46 / -0.99 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | S1 | 133.77 | 149.91 | -16.13 | 1.86 | 1.99 | -0.132 [-0.439, 0.093] | 0.837 / 0.326 | -41.53 | -40.34 | -6.18 / 0.41 / -0.12 / -0.08 / 0.00 | 4 |
| B6.1-OKX-Earn | S2 | 44.09 | 37.79 | +6.30 | 1.22 | 1.13 | +0.085 [-0.227, 0.462] | 0.315 / 0.630 | -33.64 | -29.39 | 4.82 / 0.49 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX-Earn | S3 | 31.66 | 2.89 | +28.77 | 1.30 | 0.24 | +1.060 [-0.098, 2.752] | 0.096 / 0.192 | -18.88 | -17.38 | 25.52 / 0.45 / -0.23 / -0.03 / 0.00 | 5 |
| B6.1-OKX-Earn | IS | 63.40 | 56.36 | +7.04 | 1.33 | 1.25 | +0.079 [-0.123, 0.297] | 0.219 / 0.438 | -48.04 | -47.55 | 5.15 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-Aplus | stress0 | 44.42 | 25.08 | +19.34 | 0.98 | 0.70 | +0.280 [-0.105, 0.777] | 0.115 / 0.230 | -41.63 | -41.26 | 16.70 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | stress10 | 44.42 | 25.08 | +19.34 | 0.98 | 0.70 | +0.280 [-0.105, 0.777] | 0.115 / 0.230 | -41.63 | -41.26 | 16.70 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | S1 | 132.84 | 149.91 | -17.07 | 1.85 | 1.99 | -0.140 [-0.457, 0.086] | 0.841 / 0.318 | -41.78 | -40.34 | -6.23 / -0.45 / -0.26 / 0.00 / -0.06 | 4 |
| B6.1-Aplus | S2 | 41.92 | 37.79 | +4.13 | 1.17 | 1.13 | +0.039 [-0.285, 0.419] | 0.415 / 0.830 | -34.39 | -29.39 | 5.26 / -1.16 / -0.36 / 0.00 / -0.09 | 12 |
| B6.1-Aplus | S3 | 31.66 | 2.89 | +28.77 | 1.26 | 0.24 | +1.020 [-0.215, 2.765] | 0.108 / 0.216 | -19.14 | -17.38 | 28.23 / -1.77 / -0.53 / 0.00 / -0.14 | 5 |
| B6.1-Aplus | IS | 61.43 | 56.36 | +5.07 | 1.30 | 1.25 | +0.051 [-0.154, 0.268] | 0.304 / 0.607 | -47.88 | -47.55 | 5.24 / -0.94 / -0.33 / 0.00 / -0.08 | 22 |

**250 USD**

| arm | window | CAGR arm | CAGR bench | Delta CAGR | Sharpe arm | Sharpe bench | Delta Sharpe [95% CI] | p one / two | MaxDD arm | MaxDD bench | short split price / funding+borrow / fees / basis / conv (pts/yr) | episodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B6.1-HL | stress0 | 42.98 | 22.18 | +20.80 | 0.96 | 0.65 | +0.308 [-0.074, 0.810] | 0.096 / 0.192 | -41.89 | -41.95 | 16.66 / 0.00 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | stress10 | 41.64 | 22.18 | +19.46 | 0.94 | 0.65 | +0.289 [-0.091, 0.782] | 0.106 / 0.212 | -41.89 | -41.95 | 16.69 / -1.00 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | S1 | 129.76 | 145.55 | -15.79 | 1.82 | 1.96 | -0.132 [-0.441, 0.095] | 0.835 / 0.329 | -41.66 | -40.38 | -6.21 / 0.41 / -0.11 / -0.08 / 0.00 | 4 |
| B6.1-HL | S2 | 44.09 | 38.16 | +5.93 | 1.21 | 1.14 | +0.075 [-0.245, 0.466] | 0.339 / 0.678 | -33.83 | -29.16 | 5.23 / 0.48 / -0.16 / -0.00 / 0.00 | 12 |
| B6.1-HL | S3 | 33.40 | 2.28 | +31.11 | 1.32 | 0.21 | +1.104 [-0.144, 2.877] | 0.097 / 0.193 | -19.98 | -17.86 | 28.13 / 0.89 / -0.23 / -0.04 / 0.00 | 5 |
| B6.1-HL | IS | 62.11 | 55.10 | +7.01 | 1.31 | 1.23 | +0.078 [-0.123, 0.295] | 0.223 / 0.446 | -49.10 | -48.75 | 5.22 / 0.34 / -0.15 / -0.02 / 0.00 | 22 |
| B6.1-OKX | stress0 | 42.58 | 22.18 | +20.40 | 0.95 | 0.65 | +0.302 [-0.078, 0.802] | 0.100 / 0.200 | -41.94 | -41.95 | 16.59 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | stress10 | 41.25 | 22.18 | +19.08 | 0.93 | 0.65 | +0.284 [-0.095, 0.774] | 0.109 / 0.217 | -41.94 | -41.95 | 16.60 / -1.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | S1 | 129.31 | 145.55 | -16.24 | 1.82 | 1.96 | -0.135 [-0.444, 0.091] | 0.839 / 0.321 | -41.70 | -40.38 | -6.21 / 0.41 / -0.13 / -0.08 / 0.00 | 4 |
| B6.1-OKX | S2 | 43.62 | 38.16 | +5.45 | 1.21 | 1.14 | +0.067 [-0.252, 0.451] | 0.353 / 0.707 | -33.94 | -29.16 | 5.07 / 0.50 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX | S3 | 32.19 | 2.28 | +29.90 | 1.28 | 0.21 | +1.071 [-0.165, 2.833] | 0.101 / 0.203 | -19.97 | -17.86 | 27.79 / 0.48 / -0.25 / -0.04 / 0.00 | 5 |
| B6.1-OKX | IS | 61.77 | 55.10 | +6.67 | 1.30 | 1.23 | +0.074 [-0.128, 0.291] | 0.233 / 0.466 | -49.16 | -48.75 | 5.21 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-OKX-Earn | stress0 | 42.58 | 22.18 | +20.40 | 0.95 | 0.65 | +0.302 [-0.078, 0.802] | 0.100 / 0.200 | -41.94 | -41.95 | 16.59 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | stress10 | 41.25 | 22.18 | +19.08 | 0.93 | 0.65 | +0.284 [-0.095, 0.774] | 0.109 / 0.217 | -41.94 | -41.95 | 16.60 / -1.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | S1 | 129.32 | 145.55 | -16.23 | 1.82 | 1.96 | -0.135 [-0.444, 0.091] | 0.839 / 0.322 | -41.70 | -40.38 | -6.21 / 0.41 / -0.13 / -0.08 / 0.00 | 4 |
| B6.1-OKX-Earn | S2 | 44.46 | 38.16 | +6.29 | 1.22 | 1.14 | +0.084 [-0.233, 0.467] | 0.321 / 0.642 | -33.49 | -29.16 | 5.08 / 0.50 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX-Earn | S3 | 32.55 | 2.28 | +30.27 | 1.30 | 0.21 | +1.084 [-0.151, 2.843] | 0.098 / 0.197 | -19.85 | -17.86 | 27.75 / 0.48 / -0.25 / -0.04 / 0.00 | 5 |
| B6.1-OKX-Earn | IS | 62.23 | 55.10 | +7.13 | 1.31 | 1.23 | +0.080 [-0.122, 0.298] | 0.216 / 0.432 | -49.16 | -48.75 | 5.20 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-Aplus | stress0 | 41.72 | 22.18 | +19.54 | 0.94 | 0.65 | +0.290 [-0.090, 0.784] | 0.104 / 0.209 | -41.80 | -41.95 | 16.69 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | stress10 | 41.72 | 22.18 | +19.54 | 0.94 | 0.65 | +0.290 [-0.090, 0.784] | 0.104 / 0.209 | -41.80 | -41.95 | 16.69 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | S1 | 128.23 | 145.55 | -17.32 | 1.81 | 1.96 | -0.144 [-0.464, 0.082] | 0.845 / 0.309 | -41.94 | -40.38 | -6.24 / -0.45 / -0.26 / 0.00 / -0.06 | 4 |
| B6.1-Aplus | S2 | 41.90 | 38.16 | +3.74 | 1.17 | 1.14 | +0.031 [-0.293, 0.413] | 0.430 / 0.859 | -34.29 | -29.16 | 5.26 / -1.16 / -0.36 / 0.00 / -0.09 | 12 |
| B6.1-Aplus | S3 | 30.88 | 2.28 | +28.59 | 1.24 | 0.21 | +1.024 [-0.213, 2.764] | 0.107 / 0.215 | -19.62 | -17.86 | 28.23 / -1.77 / -0.53 / 0.00 / -0.14 | 5 |
| B6.1-Aplus | IS | 60.24 | 55.10 | +5.14 | 1.28 | 1.23 | +0.052 [-0.153, 0.268] | 0.297 / 0.594 | -48.99 | -48.75 | 5.23 / -0.94 / -0.33 / 0.00 / -0.08 | 22 |

**1000 USD**

| arm | window | CAGR arm | CAGR bench | Delta CAGR | Sharpe arm | Sharpe bench | Delta Sharpe [95% CI] | p one / two | MaxDD arm | MaxDD bench | short split price / funding+borrow / fees / basis / conv (pts/yr) | episodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B6.1-HL | stress0 | 42.05 | 21.75 | +20.30 | 0.95 | 0.64 | +0.303 [-0.079, 0.807] | 0.100 / 0.199 | -41.89 | -41.79 | 16.66 / 0.00 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | stress10 | 40.65 | 21.75 | +18.90 | 0.93 | 0.64 | +0.283 [-0.099, 0.775] | 0.111 / 0.222 | -41.89 | -41.79 | 16.68 / -1.01 / -0.15 / 0.00 / 0.00 | 6 |
| B6.1-HL | S1 | 129.04 | 144.80 | -15.76 | 1.82 | 1.95 | -0.132 [-0.441, 0.095] | 0.836 / 0.329 | -41.66 | -40.38 | -6.21 / 0.41 / -0.12 / -0.08 / 0.00 | 4 |
| B6.1-HL | S2 | 44.36 | 38.11 | +6.25 | 1.22 | 1.14 | +0.081 [-0.238, 0.472] | 0.326 / 0.652 | -33.83 | -29.16 | 5.23 / 0.48 / -0.16 / -0.00 / 0.00 | 12 |
| B6.1-HL | S3 | 33.35 | 1.42 | +31.93 | 1.31 | 0.17 | +1.147 [-0.110, 2.915] | 0.090 / 0.180 | -20.11 | -18.38 | 28.20 / 0.89 / -0.23 / -0.04 / 0.00 | 5 |
| B6.1-HL | IS | 61.79 | 54.81 | +6.97 | 1.30 | 1.23 | +0.079 [-0.123, 0.297] | 0.219 / 0.438 | -49.10 | -48.98 | 5.22 / 0.34 / -0.15 / -0.02 / 0.00 | 22 |
| B6.1-OKX | stress0 | 41.76 | 21.75 | +20.01 | 0.94 | 0.64 | +0.299 [-0.084, 0.803] | 0.103 / 0.206 | -41.94 | -41.79 | 16.66 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | stress10 | 40.35 | 21.75 | +18.60 | 0.92 | 0.64 | +0.279 [-0.104, 0.770] | 0.114 / 0.228 | -41.94 | -41.79 | 16.67 / -1.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX | S1 | 128.57 | 144.80 | -16.22 | 1.81 | 1.95 | -0.135 [-0.445, 0.091] | 0.839 / 0.322 | -41.70 | -40.38 | -6.21 / 0.41 / -0.13 / -0.08 / 0.00 | 4 |
| B6.1-OKX | S2 | 44.05 | 38.11 | +5.94 | 1.21 | 1.14 | +0.075 [-0.244, 0.463] | 0.339 / 0.678 | -34.01 | -29.16 | 5.21 / 0.50 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX | S3 | 32.44 | 1.42 | +31.02 | 1.29 | 0.17 | +1.120 [-0.129, 2.877] | 0.093 / 0.185 | -20.12 | -18.38 | 28.08 / 0.48 / -0.25 / -0.04 / 0.00 | 5 |
| B6.1-OKX | IS | 61.48 | 54.81 | +6.66 | 1.30 | 1.23 | +0.075 [-0.128, 0.293] | 0.230 / 0.460 | -49.16 | -48.98 | 5.22 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-OKX-Earn | stress0 | 41.76 | 21.75 | +20.01 | 0.94 | 0.64 | +0.299 [-0.084, 0.803] | 0.103 / 0.206 | -41.94 | -41.79 | 16.66 / 0.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | stress10 | 40.35 | 21.75 | +18.60 | 0.92 | 0.64 | +0.279 [-0.104, 0.770] | 0.114 / 0.228 | -41.94 | -41.79 | 16.67 / -1.00 / -0.17 / 0.00 / 0.00 | 6 |
| B6.1-OKX-Earn | S1 | 128.58 | 144.80 | -16.22 | 1.81 | 1.95 | -0.135 [-0.445, 0.091] | 0.839 / 0.322 | -41.70 | -40.38 | -6.21 / 0.41 / -0.13 / -0.08 / 0.00 | 4 |
| B6.1-OKX-Earn | S2 | 44.89 | 38.11 | +6.78 | 1.23 | 1.14 | +0.092 [-0.227, 0.478] | 0.307 / 0.614 | -33.54 | -29.16 | 5.22 / 0.50 / -0.17 / -0.00 / 0.00 | 12 |
| B6.1-OKX-Earn | S3 | 32.79 | 1.42 | +31.37 | 1.30 | 0.17 | +1.131 [-0.120, 2.889] | 0.092 / 0.183 | -20.01 | -18.38 | 28.04 / 0.48 / -0.25 / -0.04 / 0.00 | 5 |
| B6.1-OKX-Earn | IS | 61.94 | 54.81 | +7.12 | 1.31 | 1.23 | +0.081 [-0.121, 0.299] | 0.211 / 0.423 | -49.16 | -48.98 | 5.23 / 0.35 / -0.16 / -0.02 / 0.00 | 22 |
| B6.1-Aplus | stress0 | 40.75 | 21.75 | +19.00 | 0.93 | 0.64 | +0.285 [-0.098, 0.775] | 0.110 / 0.220 | -41.80 | -41.79 | 16.69 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | stress10 | 40.75 | 21.75 | +19.00 | 0.93 | 0.64 | +0.285 [-0.098, 0.775] | 0.110 / 0.220 | -41.80 | -41.79 | 16.69 / -1.01 / -0.35 / 0.00 / -0.10 | 6 |
| B6.1-Aplus | S1 | 127.53 | 144.80 | -17.27 | 1.81 | 1.95 | -0.144 [-0.464, 0.082] | 0.845 / 0.310 | -41.94 | -40.38 | -6.24 / -0.45 / -0.26 / 0.00 / -0.06 | 4 |
| B6.1-Aplus | S2 | 42.15 | 38.11 | +4.04 | 1.17 | 1.14 | +0.037 [-0.290, 0.417] | 0.419 / 0.838 | -34.18 | -29.16 | 5.26 / -1.16 / -0.36 / 0.00 / -0.09 | 12 |
| B6.1-Aplus | S3 | 29.77 | 1.42 | +28.35 | 1.20 | 0.17 | +1.033 [-0.211, 2.766] | 0.104 / 0.209 | -20.12 | -18.38 | 28.23 / -1.77 / -0.53 / 0.00 / -0.14 | 5 |
| B6.1-Aplus | IS | 59.90 | 54.81 | +5.09 | 1.28 | 1.23 | +0.052 [-0.152, 0.270] | 0.297 / 0.594 | -48.99 | -48.98 | 5.23 / -0.94 / -0.33 / 0.00 / -0.08 | 22 |

**Beside the gap study (IS 2018-01-01..2025-12-08, Delta CAGR points vs core-only V7ns):**

| arm | gap study 85 / 250 / 1,000 | this run, PREREG settings 85 / 250 / 1,000 | this run, gap-study settings at 85 | benchmark CAGR gap study / PREREG / gap-mode (85) |
|---|---|---|---|---|
| B6.1-HL | +6.98 / +7.01 / +6.97 | +6.98 / +7.01 / +6.97 | +6.98 | 56.36 / 56.36 / 56.36 |
| B6.1-OKX | +6.28 / +6.37 / +6.37 | +6.57 / +6.67 / +6.66 | +6.57 | 56.36 / 56.36 / 56.36 |
| B6.1-OKX-Earn | +7.18 / +7.29 / +7.28 | +7.04 / +7.13 / +7.12 | +7.48 | 56.36 / 56.36 / 56.36 |
| B6.1-Aplus | +5.07 / +5.14 / +5.09 | +5.07 / +5.14 / +5.09 | +5.07 | 56.36 / 56.36 / 56.36 |

Differences from the gap study, by construction: (1) OKX funding is the Binance-funding proxy (the gap study used OKX monthly funding from 2021-09, which lib cannot fetch; its own split shows OKX funding at +0.17 pts/yr against +0.35 for the Binance-type series, so the proxy should add about +0.2 pts/yr to the OKX arms); (2) Earn is paid on idle cash only and carries the 2%/yr x 50% hazard (the gap study paid it on all cash, no hazard); (3) CEX.IO cores (benchmark and A+) use CEX.IO's price-dependent minimum at 85 and 250 USD (the gap study: the frozen 10 USD); (4) the PREREG windows are fresh runs per window (the gap study: one 2018-2025 path), and 2018-19 is run only under the two funding stresses. The gap-study-settings column removes (2) and (3) on the gap study's own window; what is left against the gap study's number is (1) plus any data difference. Result: HL and A+ reproduce the gap study exactly at all three sizes, and the benchmark CAGR (56.36 at 85 USD) as well; OKX is +0.29 to +0.30 points above it in both settings (the Binance-funding proxy, as expected); OKX + Earn under the gap study's settings is +0.30 above it (the same proxy), and the PREREG's idle-cash Earn with the hazard takes 0.44 points off that. The gap study's S1 significance (p = 0.118) is not recomputed here (no pass bar).

## B6.2 volatility_regimes-H4: vol-scaled, squeeze-gated short leg (F-SHORT)

Core V7ns (range bid on) at CEX.IO; short at HL lot rules, Binance funding, basis, collateral reserved (D-B6-5). Arm S sizes each new short x min(1, sigma*/sigma-hat); arm Q skips new shorts while sigma-hat is above its expanding 90th percentile. Benchmark: the unscaled short (same account); V7ns beside. 85 USD decides; 1,000 USD reported. Worst k-day loss = minimum rolling k-day sum of the short leg's daily P&L over the previous day's account value (% of equity).

sigma-hat gate activity (share of days): stress0: scaled 49.7% (mean multiplier 0.853), Q gate on 6.0%; S1: scaled 56.7% (mean multiplier 0.853), Q gate on 5.7%; S2: scaled 18.0% (mean multiplier 0.969), Q gate on 0.4%; S3: scaled 15.8% (mean multiplier 0.973), Q gate on 0.3%.

**B6.2-S**

| cap | cost | window | gain arm (CAGR pts) | gain unscaled | kept | worst 3-day arm | worst 3-day unscaled | cut | worst 30-day arm / unscaled | Delta CVaR5 (acct) | t | p | Calmar arm / unscaled / V7ns | own rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | c1 | stress0 | +20.10 | +23.21 | 0.866 | -5.65 | -5.72 | 0.012 | -8.31 / -8.85 | -0.0000 | -0.30 | 0.693 | 0.39 / 0.46 / -0.02 | not met (w3_cut_30, gain_kept_90, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | stress10 | +19.08 | +22.00 | 0.867 | -5.68 | -5.76 | 0.013 | -8.47 / -9.04 | -0.0000 | -0.38 | 0.910 | 0.37 / 0.43 / -0.02 | not met (w3_cut_30, gain_kept_90, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | S1 | -8.48 | -15.93 | n/a | -6.06 | -8.70 | 0.303 | -10.94 / -15.41 | -0.0112 | -0.78 | 0.850 | 2.97 / 2.81 / 3.15 | not met (cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | S2 | +4.66 | +4.77 | 0.977 | -5.77 | -6.08 | 0.051 | -13.16 / -13.16 | +0.0126 | 1.00 | 0.257 | 1.53 / 1.53 / 1.67 | not met (w3_cut_30, cvar_p, cvar_t failed) |
| 85 | c1 | S3 | +34.23 | +34.23 | 1.000 | -3.83 | -3.83 | 0.000 | -4.79 / -4.79 | +0.0000 | n/a | 1.000 | 1.62 / 1.62 / -0.11 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | stress0 | +19.90 | +23.00 | 0.865 | -5.68 | -5.73 | 0.009 | -8.38 / -8.94 | +0.0001 | 0.36 | 0.203 | 0.35 / 0.41 / -0.05 | not met (w3_cut_30, gain_kept_90, cvar_p, cvar_t failed) |
| 85 | c2 | stress10 | +18.94 | +21.81 | 0.868 | -5.71 | -5.77 | 0.011 | -8.55 / -9.12 | -0.0005 | -1.56 | 0.957 | 0.33 / 0.39 / -0.05 | not met (w3_cut_30, gain_kept_90, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | S1 | -8.48 | -16.08 | n/a | -6.06 | -8.69 | 0.303 | -11.00 / -15.49 | -0.0000 | -0.24 | 0.814 | 2.68 / 2.51 / 2.86 | not met (cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | S2 | +4.57 | +4.67 | 0.979 | -5.78 | -6.13 | 0.057 | -13.19 / -13.19 | +0.0129 | 0.99 | 0.270 | 1.43 / 1.43 / 1.47 | not met (w3_cut_30, cvar_p, cvar_t failed) |
| 85 | c2 | S3 | +31.91 | +31.91 | 1.000 | -3.86 | -3.86 | 0.000 | -4.82 / -4.82 | +0.0000 | n/a | 1.000 | 1.71 / 1.71 / 0.04 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 1000 | c1 | S1 | -8.19 | -16.08 | n/a | -6.07 | -8.70 | 0.303 | -10.94 / -15.43 | -0.0111 | -0.78 | 0.855 | 2.96 / 2.79 / 3.13 | not met (cvar_better, cvar_p, cvar_t failed) |
| 1000 | c1 | S2 | +4.72 | +4.81 | 0.981 | -5.78 | -6.10 | 0.053 | -13.22 / -13.22 | +0.0126 | 1.01 | 0.216 | 1.54 / 1.54 / 1.68 | not met (w3_cut_30, cvar_p, cvar_t failed) |
| 1000 | c2 | S1 | -8.61 | -16.87 | n/a | -6.07 | -8.71 | 0.303 | -11.02 / -15.52 | -0.0000 | -0.13 | 0.827 | 2.64 / 2.47 / 2.83 | not met (cvar_better, cvar_p, cvar_t failed) |
| 1000 | c2 | S2 | +4.57 | +4.68 | 0.976 | -5.79 | -6.13 | 0.056 | -13.23 / -13.23 | +0.0126 | 0.99 | 0.148 | 1.43 / 1.43 / 1.47 | not met (w3_cut_30, cvar_p, cvar_t failed) |

**B6.2-Q**

| cap | cost | window | gain arm (CAGR pts) | gain unscaled | kept | worst 3-day arm | worst 3-day unscaled | cut | worst 30-day arm / unscaled | Delta CVaR5 (acct) | t | p | Calmar arm / unscaled / V7ns | own rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | c1 | stress0 | +23.21 | +23.21 | 1.000 | -5.72 | -5.72 | 0.000 | -8.85 / -8.85 | +0.0000 | n/a | 1.000 | 0.46 / 0.46 / -0.02 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | stress10 | +22.00 | +22.00 | 1.000 | -5.76 | -5.76 | 0.000 | -9.04 / -9.04 | +0.0000 | n/a | 1.000 | 0.43 / 0.43 / -0.02 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | S1 | -13.82 | -15.93 | n/a | -8.70 | -8.70 | -0.001 | -15.42 / -15.41 | -0.0601 | -1.13 | 0.910 | 2.86 / 2.81 / 3.15 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | S2 | +4.77 | +4.77 | 1.000 | -6.08 | -6.08 | 0.000 | -13.16 / -13.16 | +0.0000 | n/a | 1.000 | 1.53 / 1.53 / 1.67 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c1 | S3 | +34.23 | +34.23 | 1.000 | -3.83 | -3.83 | 0.000 | -4.79 / -4.79 | +0.0000 | n/a | 1.000 | 1.62 / 1.62 / -0.11 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | stress0 | +23.00 | +23.00 | 1.000 | -5.73 | -5.73 | 0.000 | -8.94 / -8.94 | +0.0000 | n/a | 1.000 | 0.41 / 0.41 / -0.05 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | stress10 | +21.81 | +21.81 | 1.000 | -5.77 | -5.77 | 0.000 | -9.12 / -9.12 | +0.0000 | n/a | 1.000 | 0.39 / 0.39 / -0.05 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | S1 | -8.48 | -16.08 | n/a | -8.71 | -8.69 | -0.002 | -15.52 / -15.49 | -0.0011 | -1.02 | 0.772 | 2.68 / 2.51 / 2.86 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | S2 | +4.67 | +4.67 | 1.000 | -6.13 | -6.13 | 0.000 | -13.19 / -13.19 | +0.0000 | n/a | 1.000 | 1.43 / 1.43 / 1.47 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 85 | c2 | S3 | +31.91 | +31.91 | 1.000 | -3.86 | -3.86 | 0.000 | -4.82 / -4.82 | +0.0000 | n/a | 1.000 | 1.71 / 1.71 / 0.04 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 1000 | c1 | S1 | -13.96 | -16.08 | n/a | -8.70 | -8.70 | 0.000 | -15.43 / -15.43 | -0.0600 | -1.14 | 0.841 | 2.83 / 2.79 / 3.13 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 1000 | c1 | S2 | +4.81 | +4.81 | 1.000 | -6.10 | -6.10 | 0.000 | -13.22 / -13.22 | +0.0000 | n/a | 1.000 | 1.54 / 1.54 / 1.68 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |
| 1000 | c2 | S1 | -8.71 | -16.87 | n/a | -8.71 | -8.71 | 0.000 | -15.52 / -15.52 | +0.0000 | 0.81 | 0.165 | 2.64 / 2.47 / 2.83 | not met (w3_cut_30, cvar_p, cvar_t failed) |
| 1000 | c2 | S2 | +4.68 | +4.68 | 1.000 | -6.13 | -6.13 | 0.000 | -13.23 / -13.23 | +0.0000 | n/a | 1.000 | 1.43 / 1.43 / 1.47 | not met (w3_cut_30, cvar_better, cvar_p, cvar_t failed) |

In S1 the account gains are dominated by path effects on the core (the core is sized on equity that includes the short's P&L, and the range bid's trips differ by cost level): B6.2-Q has almost the same short-leg P&L at c1 and c2 (-5.57 and -5.61 pts/yr) but gains of -13.82 and -8.48 CAGR points; three S1 cells coincide near -8.48 by this mechanism, not by construction.

cost c1 = core 0% + 2 bp, perp 0.045% + 2 bp; c2 = core 0.10% + 2 bp, perp 0.10% + 2 bp. Delta CVaR in percentage points of daily return (arm - unscaled; > 0 = less tail loss). The own rule needs cut >= 0.30, gain kept (D-B6-5), Delta CVaR > 0 with p < 0.05 and t >= 3.8, in S1 and S2 at both costs (85 USD).

**F-SHORT family gate** (Holm primary after D6.2; SPA gate p < 0.10; StepM reported):

| window | days | SPA p (lower/upper) | StepM adjusted p per cell (fix round 1: constant members n/a, D-B6-16) | StepM as registered (artifact on constant members) |
|---|---|---|---|---|
| S1 | 730 | 0.1688 (0.1218/0.1688) | B6.2-S\|c1 0.8762 (t 0.11), B6.2-S\|c2 0.1688 (t 1.52), B6.2-Q\|c1 0.9810 (t -1.15), B6.2-Q\|c2 0.9810 (t -0.56) | B6.2-S\|c1 0.8762 (t 0.11), B6.2-S\|c2 0.1688 (t 1.52), B6.2-Q\|c1 0.9810 (t -1.15), B6.2-Q\|c2 0.9810 (t -0.56) |
| S2 | 1437 | 0.0938 (0.0938/0.0938) | B6.2-S\|c1 0.0938 (t 1.37), B6.2-S\|c2 0.0938 (t 1.37), B6.2-Q\|c1 n/a (d_t identically 0), B6.2-Q\|c2 n/a (d_t identically 0) | B6.2-S\|c1 0.0938 (t 1.37), B6.2-S\|c2 0.0938 (t 1.37), B6.2-Q\|c1 0.0938 (t n/a), B6.2-Q\|c2 0.0938 (t n/a) |

StepM fix (D-B6-16): lib_stats.stepm gives a member whose d_t is identically 0 the t-value 0/0 = NaN; its bootstrap column is skipped by nanmax, so its step gives pk = 0 and the step-down copies the running maximum into its adjusted p (B6.2-Q in S2: registered 0.0938). Such a member equals its benchmark on every day and is never rejected: its adjusted p is undefined (read 1). Recomputed from out/B6/b6_daily_85usd.csv with the registered seed, block and 5,000 draws: S1: registered t and p reproduced (largest |t difference| 2.6e-07, p equal: yes, block 13.9 vs 13.9, SPA p 0.1688 vs 0.1688); S2: registered t and p reproduced (largest |t difference| 6.6e-08, p equal: yes, block 10.0 vs 10.0, SPA p 0.0938 vs 0.0938). With the constant members left out of the step-down the other cells keep their adjusted p (S1: B6.2-S|c1 0.8762, B6.2-S|c2 0.1688, B6.2-Q|c1 0.9810, B6.2-Q|c2 0.9810; S2: B6.2-S|c1 0.0938, B6.2-S|c2 0.0938). SPA is unaffected (a constant member gets omega = infinity and contributes 0). Holm, the primary test, already read 1.000 for B6.2-Q. No verdict changes. The edge case is reported to the batch-L owner (lib_stats.stepm, the t = mean / se line: a zero-variance member should get p = 1 and leave the step-down).

| arm | IUT p S1 / S2 | Holm S1 / S2 | gate met | DSR c1 / c2 (S2; N = 3) |
|---|---|---|---|---|
| B6.2-S | 0.4513 / 0.1567 | 0.9027 / 0.3135 | no | 0.9873 / 0.9882 |
| B6.2-Q | 0.8416 / 1.0000 | 0.9027 / 1.0000 | no | 0.1970 / 0.1970 |

Program FDR (D6.4) printed beside this family verdict: 0.0 (gate as written), verdicts stand.

**S3 and stress checks** (kill-only):

- B6.2-S: S3 c1: S3 kill not applicable: the arm equals the unscaled short on every S3 day; c2: S3 kill not applicable: the arm equals the unscaled short on every S3 day. Stress Delta CVaR stress0|c1: -0.0000 (reversed); stress0|c2: +0.0001; stress10|c1: -0.0000 (reversed); stress10|c2: -0.0005 (reversed). (S3 t-values sit beside the contamination discount 2.59.)
- B6.2-Q: S3 c1: S3 kill not applicable: the arm equals the unscaled short on every S3 day; c2: S3 kill not applicable: the arm equals the unscaled short on every S3 day. Stress Delta CVaR stress0|c1: +0.0000; stress0|c2: +0.0000; stress10|c1: +0.0000; stress10|c2: +0.0000. (S3 t-values sit beside the contamination discount 2.59.)

**Diagnostic: sign of corr(r_t, dlogRV5_t+1) by year** (from D13.1, out/D13/D13_1_asymmetry_by_year.csv; D13 label: inverted asymmetry ABSENT):

| venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Bitstamp corr | -0.047 | +0.061 | +0.043 | +0.027 | -0.019 | +0.041 | -0.019 | -0.072 | -0.073 |

## B6.3 short_leg_small_venue-H3: ADL and forced-close robustness (deterministic)

S1-venue reference (V7ns core + V7's 50% short at Hyperliquid, 85 USD; D-B6-6, D-B6-7). ADL - hold is the forced-out path's P&L minus the held short's (negative = the forced close costs). Share lost = - (draw-mean sum of ADL - hold) / the reference's arithmetic short-leg gain in the window.

| window | crash short-days | short-leg gain (arith. %, pts/yr) | 5 min: share lost [5-95%] | 1 h: share lost [5-95%] | next open: share lost [5-95%], pts/yr | worst day mean / worst draw (next open, % eq.) | variant at low, no re-entry 24 h: sum % eq. (share lost), OI-flush days |
|---|---|---|---|---|---|---|---|
| stress0 | 12 | 33.67 (16.86) | 0.023 [0.001, 0.048] | 0.086 [-0.014, 0.188] | 0.726 [0.485, 0.916], -12.24 | -4.00 / -7.10 | +16.26 (-0.483), 0 of 12 |
| stress10 | 12 | 31.70 (15.87) | 0.024 [0.001, 0.051] | 0.091 [-0.014, 0.200] | 0.768 [0.512, 0.970], -12.19 | -3.99 / -7.08 | +16.40 (-0.517), 0 of 12 |
| S1 | 6 | -12.21 (-6.10) | n/a [n/a, n/a] | n/a [n/a, n/a] | n/a [n/a, n/a], -3.49 | -2.82 / -4.30 | +23.20 (n/a), 1 of 6 |
| S2 | 12 | 22.36 (5.68) | 0.029 [-0.006, 0.059] | 0.114 [-0.013, 0.263] | 0.746 [0.467, 1.004], -4.24 | -3.84 / -6.07 | +15.89 (-0.711), 0 of 12 |
| S3 | 5 | 27.59 (27.67) | 0.013 [-0.006, 0.036] | 0.053 [-0.011, 0.118] | 0.537 [0.354, 0.697], -14.86 | -4.95 / -6.73 | +11.86 (-0.430), 1 of 5 |

S1 + S2 pooled (reference): 5min: ADL - hold -1.11% eq., share lost 0.109; 1h: ADL - hold -4.90% eq., share lost 0.483; next_open: ADL - hold -23.66% eq., share lost 2.330; variant_low: ADL - hold +39.09% eq., share lost -3.849.
OI-flush detector (B1.4's, copied): {'days': 20, 'days_scored': 1926, 'burn_in_end': '2021-09-01 00:00:00+00:00'}.

**Decision (fix round 1, D-B6-14).** Rule: Loss <= 25% of the gain with next-open re-entry -> robust; otherwise ADL-exposed (PREREG B6.3). Each reading of "the gain" (next-open re-entry; loss = - draw-mean sum of ADL - hold; robust if loss <= 0.25 x gain):

| reading | gain (arith. % of equity) | loss (% of equity) | share lost | robust (loss <= 0.25 x gain) |
|---|---|---|---|---|
| S1 2020-21 (PREREG B6 shared: the decision) | -12.21 | +6.98 | n/a (gain < 0) | no |
| S2 | +22.36 | +16.68 | 0.746 | no |
| S3 (kill-only, reported) | +27.59 | +14.82 | 0.537 | no |
| 2018-19 stress (i) | +33.67 | +24.44 | 0.726 | no |
| 2018-19 stress (ii) | +31.70 | +24.35 | 0.768 | no |
| S1 + S2 pooled | +10.16 | +23.66 | 2.330 | no |

Decision: **ADL-exposed: venues with ADL are marked "ADL-exposed" in the venue decision table** (status failed; every reading agrees: yes). The registered record "not decidable on S1 (no gain to keep) (D-B6-6 fallback; registered decision)" is superseded; the numbers are the registered run's (no rerun).

Crash short-days (open-to-low <= -8%) and the borderline set (short days within +-0.25 points of -8%):

| window | day | open-to-low % | short % of equity | opened that day | closed at next decision | 5 min / 1 h / next open mean (% eq.) | at low, 24 h | OI flush |
|---|---|---|---|---|---|---|---|---|
| stress0 | 2018-03-14 | -13.61 | 50.8 | no | no | -0.090 / -0.354 / -3.415 | 2.044 | no |
| stress0 | 2018-03-29 | -12.87 | 41.7 | no | no | -0.051 / -0.208 / -2.472 | 0.040 | no |
| stress0 | 2018-04-04 | -9.41 | 38.4 | no | no | -0.058 / -0.182 / -1.470 | 0.378 | no |
| stress0 | 2018-06-10 | -11.42 | 43.0 | no | no | -0.063 / -0.262 / -2.885 | 0.488 | no |
| stress0 | 2018-06-22 | -11.59 | 37.0 | no | no | -0.057 / -0.213 / -1.656 | 1.147 | no |
| stress0 | 2018-11-19 | -15.44 | 49.9 | yes | no | -0.082 / -0.375 / -4.003 | -3.758 | no |
| stress0 | 2018-11-20 | -14.78 | 43.1 | no | no | -0.083 / -0.252 / -2.259 | 3.718 | no |
| stress0 | 2018-11-24 | -15.19 | 38.4 | no | no | -0.058 / -0.234 / -3.738 | 2.794 | no |
| stress0 | 2018-11-25 | -8.43 | 34.0 | no | no | -0.055 / -0.176 / 2.345 | 4.038 | no |
| stress0 | 2018-11-26 | -10.66 | 34.8 | no | no | -0.058 / -0.162 / -1.714 | 1.250 | no |
| stress0 | 2018-11-30 | -9.23 | 37.4 | no | no | -0.067 / -0.237 / -1.863 | 2.455 | no |
| stress0 | 2018-12-03 | -8.78 | 35.7 | no | no | -0.046 / -0.235 / -1.311 | 1.670 | no |
| S1 | 2021-05-23 | -16.72 | 48.9 | no | no | -0.064 / -0.445 / -0.586 | 8.459 | no |
| S1 | 2021-05-28 | -9.49 | 50.0 | no | no | -0.080 / -0.233 / -1.527 | -0.695 | no |
| S1 | 2021-06-04 | -9.22 | 52.3 | no | no | -0.094 / -0.344 / -0.632 | 0.503 | no |
| S1 | 2021-06-08 | -8.18 | 43.5 | no | no | -0.051 / -0.188 / 0.464 | 7.167 | no |
| S1 | 2021-12-04 | -21.87 | 49.9 | yes | no | -0.110 / -0.984 / -2.825 | 6.700 | yes |
| S1 | 2021-12-13 | -8.68 | 46.0 | no | no | -0.055 / -0.158 / -1.873 | 1.070 | no |
| S2 | 2022-01-21 | -12.86 | 42.0 | no | no | -0.059 / -0.214 / -2.478 | -0.566 | no |
| S2 | 2022-01-24 | -9.09 | 35.8 | no | no | -0.066 / -0.257 / 1.627 | 3.537 | no |
| S2 | 2022-05-05 | -10.36 | 45.9 | no | no | -0.059 / -0.189 / -2.838 | 0.278 | no |
| S2 | 2022-05-09 | -11.89 | 37.0 | no | no | -0.055 / -0.237 / -2.663 | 0.987 | no |
| S2 | 2022-05-11 | -10.40 | 32.5 | no | no | -0.050 / -0.124 / -1.879 | 0.420 | no |
| S2 | 2022-05-12 | -12.58 | 30.4 | no | no | -0.073 / -0.287 / 0.684 | 5.133 | no |
| S2 | 2022-06-13 | -17.76 | 26.8 | no | no | -0.044 / -0.235 / -1.766 | 0.133 | no |
| S2 | 2022-06-15 | -9.25 | 21.1 | no | no | -0.035 / -0.205 / 1.304 | 1.001 | no |
| S2 | 2022-06-16 | -10.38 | 21.4 | no | no | -0.022 / -0.123 / -1.118 | 0.264 | no |
| S2 | 2022-06-18 | -13.91 | 19.5 | no | no | -0.033 / -0.154 / -0.455 | 2.773 | no |
| S2 | 2022-09-13 | -11.37 | 52.9 | no | no | -0.076 / -0.273 / -3.836 | 0.501 | no |
| S2 | 2025-03-03 | -9.79 | 59.4 | no | no | -0.082 / -0.253 / -3.264 | 1.432 | no |
| S3 | 2026-01-31 | -10.16 | 45.2 | no | no | -0.059 / -0.251 / -2.033 | 1.217 | no |
| S3 | 2026-02-05 | -14.80 | 37.2 | no | no | -0.075 / -0.245 / -4.018 | 4.044 | no |
| S3 | 2026-12-03 | -13.88 | 47.4 | no | no | -0.099 / -0.530 / -2.960 | 0.912 | no |
| S3 | 2026-12-04 | -21.15 | 42.1 | no | no | -0.078 / -0.268 / -4.948 | 1.087 | yes |
| S3 | 2026-12-05 | -10.88 | 36.8 | no | no | -0.051 / -0.160 / -0.863 | 4.604 | no |

Borderline: stress0: 2018-11-22 (-7.80%); S1: 2021-06-08 (-8.18%, crash day); S2: 2022-06-01 (-7.88%); S3: none. The stress windows share their days; stress (ii) differs only in the missed funding.

## B6.4 instruments_venues-H11V: the 50% short at each venue's real lot rules (deterministic)

Reference costs and funding at every venue (D-B6-8); only the lot step and floor differ. Kept = (CAGR(lot) - CAGR(V7ns)) / (CAGR(divisible) - CAGR(V7ns)).

| venue | window | kept 85 / 250 / 1,000 | gain (CAGR pts) 85 / 250 / 1,000 | divisible gain 85 / 250 / 1,000 | MaxDD 85 / 250 / 1,000 | worst episode % eq. 85 / 250 / 1,000 | skipped openings 85 / 250 / 1,000 |
|---|---|---|---|---|---|---|---|
| Binance-50 | stress0 | 0.000 / 0.984 / 0.997 | +0.00 / +24.27 / +24.28 | +23.26 / +24.67 / +24.35 | -56.81 / -48.64 / -48.65 | 0.00 / -4.69 / -4.88 | 166 / 0 / 0 |
| Binance-50 | stress10 | 0.000 / 0.957 / 0.988 | +0.00 / +22.44 / +22.83 | +22.06 / +23.44 / +23.11 | -56.81 / -48.62 / -48.65 | 0.00 / -4.79 / -4.93 | 166 / 0 / 0 |
| Binance-50 | S1 | n/a / n/a / n/a | -13.65 / -15.30 / -15.98 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -11.18 / -12.20 / -12.88 | 0 / 0 / 0 |
| Binance-50 | S2 | -0.328 / 1.040 / 0.993 | -1.58 / +4.83 / +4.78 | +4.83 / +4.64 / +4.81 | -27.78 / -30.52 / -30.98 | -10.98 / -11.15 / -12.10 | 187 / 0 / 0 |
| Binance-50 | S3 | 0.000 / 0.710 / 0.940 | +0.00 / +24.72 / +32.73 | +35.29 / +34.82 / +34.81 | -29.97 / -19.13 / -19.95 | 0.00 / -0.65 / -1.12 | 155 / 0 / 0 |
| Binance-100 | stress0 | 0.000 / 0.022 / 0.997 | +0.00 / +0.54 / +24.28 | +23.26 / +24.67 / +24.35 | -56.81 / -55.18 / -48.65 | 0.00 / -4.83 / -4.88 | 166 / 95 / 0 |
| Binance-100 | stress10 | 0.000 / 0.004 / 0.988 | +0.00 / +0.10 / +22.83 | +22.06 / +23.44 / +23.11 | -56.81 / -55.58 / -48.65 | 0.00 / -4.94 / -4.93 | 166 / 95 / 0 |
| Binance-100 | S1 | n/a / n/a / n/a | -13.65 / -15.30 / -15.98 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -11.18 / -12.20 / -12.88 | 0 / 0 / 0 |
| Binance-100 | S2 | 0.106 / 0.352 / 0.993 | +0.51 / +1.63 / +4.78 | +4.83 / +4.64 / +4.81 | -30.49 / -30.90 / -30.98 | -5.94 / -11.75 / -12.10 | 326 / 16 / 0 |
| Binance-100 | S3 | 0.000 / 0.388 / 0.940 | +0.00 / +13.51 / +32.73 | +35.29 / +34.82 / +34.81 | -29.97 / -20.07 / -19.95 | 0.00 / 0.70 / -1.12 | 155 / 102 / 0 |
| Bybit-5 | stress0 | 0.865 / 0.984 / 0.997 | +20.13 / +24.27 / +24.28 | +23.26 / +24.67 / +24.35 | -48.66 / -48.64 / -48.65 | -4.56 / -4.69 / -4.88 | 0 / 0 / 0 |
| Bybit-5 | stress10 | 0.796 / 0.957 / 0.988 | +17.56 / +22.44 / +22.83 | +22.06 / +23.44 / +23.11 | -48.66 / -48.62 / -48.65 | -4.68 / -4.79 / -4.93 | 0 / 0 / 0 |
| Bybit-5 | S1 | n/a / n/a / n/a | -13.65 / -15.30 / -15.98 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -11.18 / -12.20 / -12.88 | 0 / 0 / 0 |
| Bybit-5 | S2 | 0.243 / 1.040 / 0.993 | +1.17 / +4.83 / +4.78 | +4.83 / +4.64 / +4.81 | -30.50 / -30.52 / -30.98 | -9.82 / -11.15 / -12.10 | 3 / 0 / 0 |
| Bybit-5 | S3 | 0.000 / 0.710 / 0.940 | +0.00 / +24.72 / +32.73 | +35.29 / +34.82 / +34.81 | -29.97 / -19.13 / -19.95 | 0.00 / -0.65 / -1.12 | 155 / 0 / 0 |
| Bybit-100 | stress0 | 0.000 / 0.022 / 0.997 | +0.00 / +0.54 / +24.28 | +23.26 / +24.67 / +24.35 | -56.81 / -55.18 / -48.65 | 0.00 / -4.83 / -4.88 | 166 / 95 / 0 |
| Bybit-100 | stress10 | 0.000 / 0.004 / 0.988 | +0.00 / +0.10 / +22.83 | +22.06 / +23.44 / +23.11 | -56.81 / -55.58 / -48.65 | 0.00 / -4.94 / -4.93 | 166 / 95 / 0 |
| Bybit-100 | S1 | n/a / n/a / n/a | -13.65 / -15.30 / -15.98 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -11.18 / -12.20 / -12.88 | 0 / 0 / 0 |
| Bybit-100 | S2 | 0.106 / 0.352 / 0.993 | +0.51 / +1.63 / +4.78 | +4.83 / +4.64 / +4.81 | -30.49 / -30.90 / -30.98 | -5.94 / -11.75 / -12.10 | 326 / 16 / 0 |
| Bybit-100 | S3 | 0.000 / 0.388 / 0.940 | +0.00 / +13.51 / +32.73 | +35.29 / +34.82 / +34.81 | -29.97 / -20.07 / -19.95 | 0.00 / 0.70 / -1.12 | 155 / 102 / 0 |
| OKX | stress0 | 0.979 / 0.996 / 1.000 | +22.78 / +24.58 / +24.34 | +23.26 / +24.67 / +24.35 | -48.66 / -48.64 / -48.65 | -4.88 / -4.86 / -4.88 | 0 / 0 / 0 |
| OKX | stress10 | 0.982 / 0.998 / 0.999 | +21.65 / +23.39 / +23.10 | +22.06 / +23.44 / +23.11 | -48.66 / -48.62 / -48.65 | -4.92 / -4.95 / -4.95 | 0 / 0 / 0 |
| OKX | S1 | n/a / n/a / n/a | -15.81 / -16.05 / -16.02 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -12.82 / -12.89 / -12.92 | 0 / 0 / 0 |
| OKX | S2 | 0.993 / 0.987 / 0.999 | +4.79 / +4.58 / +4.81 | +4.83 / +4.64 / +4.81 | -30.93 / -30.97 / -31.05 | -12.05 / -12.18 / -12.33 | 0 / 0 / 0 |
| OKX | S3 | 0.893 / 0.990 / 0.994 | +31.51 / +34.45 / +34.60 | +35.29 / +34.82 / +34.81 | -18.85 / -19.63 / -19.98 | -1.13 / -1.20 / -1.23 | 0 / 0 / 0 |
| Kraken | stress0 | 0.979 / 0.996 / 1.000 | +22.78 / +24.58 / +24.34 | +23.26 / +24.67 / +24.35 | -48.66 / -48.64 / -48.65 | -4.88 / -4.86 / -4.88 | 0 / 0 / 0 |
| Kraken | stress10 | 0.982 / 0.998 / 0.999 | +21.65 / +23.39 / +23.10 | +22.06 / +23.44 / +23.11 | -48.66 / -48.62 / -48.65 | -4.92 / -4.95 / -4.95 | 0 / 0 / 0 |
| Kraken | S1 | n/a / n/a / n/a | -15.81 / -16.05 / -16.02 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -12.82 / -12.89 / -12.92 | 0 / 0 / 0 |
| Kraken | S2 | 0.993 / 0.987 / 0.999 | +4.79 / +4.58 / +4.81 | +4.83 / +4.64 / +4.81 | -30.93 / -30.97 / -31.05 | -12.05 / -12.18 / -12.33 | 0 / 0 / 0 |
| Kraken | S3 | 0.893 / 0.990 / 0.994 | +31.51 / +34.45 / +34.60 | +35.29 / +34.82 / +34.81 | -18.85 / -19.63 / -19.98 | -1.13 / -1.20 / -1.23 | 0 / 0 / 0 |
| Hyperliquid | stress0 | 0.999 / 0.999 / 1.000 | +23.23 / +24.66 / +24.34 | +23.26 / +24.67 / +24.35 | -48.66 / -48.64 / -48.65 | -4.88 / -4.88 / -4.88 | 0 / 0 / 0 |
| Hyperliquid | stress10 | 0.999 / 0.999 / 1.000 | +22.02 / +23.42 / +23.11 | +22.06 / +23.44 / +23.11 | -48.66 / -48.62 / -48.65 | -4.95 / -4.95 / -4.95 | 0 / 0 / 0 |
| Hyperliquid | S1 | n/a / n/a / n/a | -15.88 / -16.10 / -16.03 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -12.92 / -12.93 / -12.93 | 0 / 0 / 0 |
| Hyperliquid | S2 | 0.994 / 0.996 / 1.000 | +4.80 / +4.62 / +4.81 | +4.83 / +4.64 / +4.81 | -30.97 / -31.05 / -31.05 | -12.32 / -12.33 / -12.33 | 0 / 0 / 0 |
| Hyperliquid | S3 | 0.989 / 0.996 / 0.999 | +34.92 / +34.69 / +34.79 | +35.29 / +34.82 / +34.81 | -19.00 / -19.63 / -19.99 | -1.23 / -1.23 / -1.24 | 0 / 0 / 0 |
| Coinbase-US | stress0 | 0.000 / 0.678 / 0.968 | +0.00 / +16.73 / +23.58 | +23.26 / +24.67 / +24.35 | -56.81 / -48.68 / -48.65 | 0.00 / -2.54 / -4.45 | 166 / 0 / 0 |
| Coinbase-US | stress10 | 0.000 / 0.684 / 0.875 | +0.00 / +16.03 / +20.22 | +22.06 / +23.44 / +23.11 | -56.81 / -48.71 / -48.65 | 0.00 / -2.59 / -4.55 | 166 / 0 / 0 |
| Coinbase-US | S1 | n/a / n/a / n/a | +0.00 / -8.35 / -13.93 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | 0.00 / -7.48 / -11.48 | 66 / 0 / 0 |
| Coinbase-US | S2 | 0.000 / 0.000 / 0.886 | +0.00 / +0.00 / +4.27 | +4.83 / +4.64 / +4.81 | -25.73 / -25.73 / -29.61 | 0.00 / 0.00 / -12.10 | 379 / 379 / 0 |
| Coinbase-US | S3 | 0.000 / 0.000 / -0.119 | +0.00 / +0.00 / -4.15 | +35.29 / +34.82 / +34.81 | -29.97 / -30.36 / -30.82 | 0.00 / 0.00 / -4.69 | 155 / 155 / 152 |
| divisible | stress0 | 1.000 / 1.000 / 1.000 | +23.26 / +24.67 / +24.35 | +23.26 / +24.67 / +24.35 | -48.66 / -48.64 / -48.65 | -4.88 / -4.88 / -4.88 | 0 / 0 / 0 |
| divisible | stress10 | 1.000 / 1.000 / 1.000 | +22.06 / +23.44 / +23.11 | +22.06 / +23.44 / +23.11 | -48.66 / -48.62 / -48.65 | -4.95 / -4.95 / -4.95 | 0 / 0 / 0 |
| divisible | S1 | n/a / n/a / n/a | -15.89 / -16.10 / -16.03 | -15.89 / -16.10 / -16.03 | -46.81 / -46.86 / -46.93 | -12.93 / -12.93 / -12.93 | 0 / 0 / 0 |
| divisible | S2 | 1.000 / 1.000 / 1.000 | +4.83 / +4.64 / +4.81 | +4.83 / +4.64 / +4.81 | -30.99 / -31.05 / -31.05 | -12.34 / -12.34 / -12.34 | 0 / 0 / 0 |
| divisible | S3 | 1.000 / 1.000 / 1.000 | +35.29 / +34.82 / +34.81 | +35.29 / +34.82 / +34.81 | -19.00 / -19.63 / -19.99 | -1.24 / -1.24 / -1.24 | 0 / 0 / 0 |

Smallest account with >= 80% of S1's gain kept (grid 85, 250, 500, 1,000, 2,000, 5,000, 10,000 USD; the S1 kept share at each size):

| venue | smallest | kept on the grid |
|---|---|---|
| Binance-50 | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Binance-100 | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Bybit-5 | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Bybit-100 | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| OKX | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Kraken | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Hyperliquid | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| Coinbase-US | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |
| divisible | no size on the grid keeps 80% (or S1 gain not positive) | 85: n/a, 250: n/a, 500: n/a, 1000: n/a, 2000: n/a, 5000: n/a, 10000: n/a |

## B6.5 instruments_venues-H12V: split-venue friction at measured costs (deterministic)

Split = CEX.IO V7ns core + the HL short with the signal one day late, F USD per move (2 per episode) and conversion c per move (D-B6-9). Delta CAGR in points.

**Registered run (V7ns core, share 1, range bid on).** "Split vs V7ns", "parking vs V7ns" and "reference vs V7ns" compare share-1 accounts and stand. **The column "split vs single venue" and the break-even sizes "vs single venue" are superseded (fix round 1, verifier finding 1):** the single venue is B6.1-HL, a core-only (share 0) account at HL fees, so that column adds the range bid on/off effect to the venue comparison; the "single venue vs V7ns" column likewise compares a share-0 account with a share-1 one. They are kept here for the record only; the matched comparison follows the break-even table.

| F USD | c | window | split vs V7ns 85 / 250 / 1,000 | split vs single venue 85 / 250 / 1,000 (superseded: core mismatch) | parking vs V7ns 85 / 250 / 1,000 | reference (no delay, no cost) vs V7ns 85 / 250 / 1,000 | single venue vs V7ns 85 / 250 / 1,000 (superseded: share 0 vs share 1) |
|---|---|---|---|---|---|---|---|
| 1.0 | 0.00% | stress0 | +10.61 / +20.07 / +22.65 | -36.09 / -22.17 / -19.18 | +14.17 / +16.23 / +17.21 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 1.0 | 0.00% | stress10 | +9.41 / +19.21 / +21.30 | -35.87 / -21.69 / -19.13 | +12.76 / +14.85 / +15.83 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 1.0 | 0.00% | S1 | -17.66 / -16.56 / -15.99 | -4.17 / +1.70 / +1.94 | -64.75 / -61.18 / -61.60 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 1.0 | 0.00% | S2 | -5.32 / -1.45 / +0.10 | -6.50 / -2.55 / -1.11 | -14.16 / -14.14 / -14.20 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 1.0 | 0.00% | S3 | +21.31 / +28.77 / +32.41 | -17.04 / -8.59 / -5.76 | +36.09 / +37.00 / +37.33 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 1.0 | 0.10% | stress0 | +10.24 / +19.69 / +22.27 | -36.46 / -22.54 / -19.56 | +14.16 / +16.22 / +17.20 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 1.0 | 0.10% | stress10 | +9.04 / +18.69 / +20.93 | -36.24 / -22.21 / -19.50 | +12.75 / +14.84 / +15.82 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 1.0 | 0.10% | S1 | -18.11 / -17.04 / -16.46 | -4.61 / +1.22 / +1.47 | -64.72 / -61.15 / -61.57 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 1.0 | 0.10% | S2 | -5.76 / -1.86 / -0.32 | -6.94 / -2.96 / -1.53 | -14.15 / -14.13 / -14.19 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 1.0 | 0.10% | S3 | +20.62 / +28.24 / +31.84 | -17.74 / -9.13 / -6.33 | +36.07 / +36.98 / +37.31 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 1.0 | 0.25% | stress0 | +9.69 / +19.51 / +21.71 | -37.02 / -22.72 / -20.12 | +14.15 / +16.21 / +17.19 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 1.0 | 0.25% | stress10 | +8.57 / +18.12 / +20.37 | -36.71 / -22.78 / -20.06 | +12.74 / +14.83 / +15.81 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 1.0 | 0.25% | S1 | -18.78 / -17.73 / -17.15 | -5.28 / +0.53 / +0.78 | -64.66 / -61.09 / -61.51 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 1.0 | 0.25% | S2 | -6.37 / -2.39 / -0.94 | -7.55 / -3.49 / -2.15 | -14.14 / -14.12 / -14.18 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 1.0 | 0.25% | S3 | +19.89 / +27.45 / +31.00 | -18.47 / -9.92 / -7.17 | +36.04 / +36.95 / +37.28 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 3.6 | 0.00% | stress0 | -20.10 / +11.42 / +20.56 | -66.80 / -30.82 / -21.27 | +13.50 / +16.05 / +17.17 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 3.6 | 0.00% | stress10 | -28.35 / +10.04 / +19.21 | -73.62 / -30.86 / -21.22 | +12.13 / +14.69 / +15.79 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 3.6 | 0.00% | S1 | -22.90 / -18.34 / -16.44 | -9.41 / -0.08 / +1.49 | -62.50 / -60.41 / -61.41 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 3.6 | 0.00% | S2 | -25.50 / -6.51 / -1.14 | -26.68 / -7.62 / -2.35 | -13.64 / -13.97 / -14.16 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 3.6 | 0.00% | S3 | -10.58 / +18.02 / +29.74 | -48.94 / -19.34 / -8.43 | +34.91 / +36.61 / +37.23 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 3.6 | 0.10% | stress0 | -27.50 / +11.03 / +20.18 | -74.20 / -31.21 / -21.65 | +13.49 / +16.04 / +17.16 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 3.6 | 0.10% | stress10 | -28.54 / +9.65 / +18.83 | -73.82 / -31.25 / -21.60 | +12.12 / +14.68 / +15.79 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 3.6 | 0.10% | S1 | -23.36 / -18.80 / -16.90 | -9.86 / -0.54 / +1.03 | -62.46 / -60.37 / -61.38 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 3.6 | 0.10% | S2 | -26.12 / -6.94 / -1.56 | -27.30 / -8.05 / -2.78 | -13.63 / -13.96 / -14.15 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 3.6 | 0.10% | S3 | -11.02 / +17.51 / +29.15 | -49.38 / -19.86 / -9.02 | +34.89 / +36.59 / +37.21 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 3.6 | 0.25% | stress0 | -28.04 / +10.45 / +19.61 | -74.74 / -31.78 / -22.21 | +13.47 / +16.03 / +17.15 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 3.6 | 0.25% | stress10 | -30.10 / +9.08 / +18.27 | -75.37 / -31.82 / -22.16 | +12.10 / +14.67 / +15.77 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 3.6 | 0.25% | S1 | -24.06 / -19.51 / -17.60 | -10.56 / -1.25 / +0.34 | -62.41 / -60.32 / -61.32 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 3.6 | 0.25% | S2 | -26.91 / -7.74 / -2.19 | -28.09 / -8.85 / -3.40 | -13.61 / -13.95 / -14.13 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 3.6 | 0.25% | S3 | -11.68 / +16.74 / +28.32 | -50.04 / -20.62 / -9.85 | +34.86 / +36.56 / +37.19 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 7.0 | 0.00% | stress0 | -68.28 / -1.14 / +17.76 | -114.98 / -43.38 / -24.07 | +12.55 / +15.82 / +17.11 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 7.0 | 0.00% | stress10 | -69.82 / -2.38 / +16.40 | -115.10 / -43.28 / -24.02 | +11.23 / +14.47 / +15.74 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 7.0 | 0.00% | S1 | -29.63 / -20.39 / -17.02 | -16.14 / -2.13 / +0.92 | -59.38 / -59.38 / -61.16 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 7.0 | 0.00% | S2 | -82.05 / -14.69 / -2.80 | -83.23 / -15.79 / -4.01 | -12.91 / -13.73 / -14.10 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 7.0 | 0.00% | S3 | -53.13 / +3.97 / +26.22 | -91.49 / -33.39 / -11.95 | +33.25 / +36.09 / +37.11 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 7.0 | 0.10% | stress0 | -68.76 / -1.55 / +17.38 | -115.46 / -43.78 / -24.45 | +12.54 / +15.81 / +17.10 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 7.0 | 0.10% | stress10 | -70.32 / -2.71 / +16.03 | -115.60 / -43.61 / -24.40 | +11.22 / +14.46 / +15.73 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 7.0 | 0.10% | S1 | -30.08 / -20.85 / -17.48 | -16.59 / -2.59 / +0.45 | -59.34 / -59.34 / -61.13 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 7.0 | 0.10% | S2 | -82.06 / -15.16 / -3.22 | -83.24 / -16.26 / -4.43 | -12.90 / -13.73 / -14.09 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 7.0 | 0.10% | S3 | -53.48 / +3.44 / +25.68 | -91.84 / -33.92 / -12.49 | +33.23 / +36.07 / +37.09 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |
| 7.0 | 0.25% | stress0 | -69.48 / -2.08 / +16.81 | -116.18 / -44.32 / -25.02 | +12.52 / +15.79 / +17.09 | +23.23 / +24.66 / +24.34 | +46.70 / +42.23 / +41.83 |
| 7.0 | 0.25% | stress10 | -71.05 / -3.31 / +15.46 | -116.33 / -44.21 / -24.96 | +11.20 / +14.45 / +15.72 | +22.02 / +23.42 / +23.11 | +45.28 / +40.90 / +40.43 |
| 7.0 | 0.25% | S1 | -30.79 / -21.56 / -18.18 | -17.30 / -3.30 / -0.24 | -59.27 / -59.29 / -61.07 | -15.88 / -16.10 / -16.03 | -13.49 / -18.26 / -17.93 |
| 7.0 | 0.25% | S2 | -77.22 / -15.86 / -3.85 | -78.40 / -16.96 / -5.07 | -12.88 / -13.71 / -14.08 | +4.80 / +4.62 / +4.81 | +1.18 / +1.11 / +1.21 |
| 7.0 | 0.25% | S3 | -54.00 / +2.73 / +24.84 | -92.36 / -34.64 / -13.33 | +33.20 / +36.04 / +37.06 | +34.92 / +34.69 / +34.79 | +38.36 / +37.37 / +38.17 |

At 85 USD and 7 USD per move the transfers alone cost about 126 USD over S2 (18 moves), more than the starting capital; the account shrinks until some shorts fall below the 10 USD floor (9 episodes instead of 12), so the 7 USD rows at 85 USD are path-dependent and not monotonic in c.

**Break-even account size** (smallest size with split Delta CAGR >= 0; grid 85, 250, 500, 1,000, 2,000, 5,000 USD, log-interpolated):

| F USD | c | S1 vs V7ns | S1 vs single venue (superseded) | S2 vs V7ns | S2 vs single venue (superseded) |
|---|---|---|---|---|---|
| 1.0 | 0.00% | > 5000 USD | 183 USD (interpolated) | 863 USD (interpolated) | > 5000 USD |
| 1.0 | 0.10% | > 5000 USD | 200 USD (interpolated) | 3328 USD (interpolated) | > 5000 USD |
| 1.0 | 0.25% | > 5000 USD | 227 USD (interpolated) | > 5000 USD | > 5000 USD |
| 3.6 | 0.00% | > 5000 USD | 265 USD (interpolated) | 3280 USD (interpolated) | > 5000 USD |
| 3.6 | 0.10% | > 5000 USD | 366 USD (interpolated) | > 5000 USD | > 5000 USD |
| 3.6 | 0.25% | > 5000 USD | 674 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.00% | > 5000 USD | 581 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.10% | > 5000 USD | 766 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.25% | > 5000 USD | 1326 USD (interpolated) | > 5000 USD | > 5000 USD |

### B6.5 fix round 1: split vs single venue with a matched core (D-B6-13)

Both sides core-only (share 0, no range bid), as B6.1 defines its arms. Split (core-only) = CEX.IO core-only V7ns (0% + 2 bp, CEX.IO minimum rule) + the HL short one day late, F USD per move, conversion c (as registered otherwise); reference (core-only) = the same with no delay and no cost; parking (core-only) = core-only V7ns on half the capital + the parked perp half (as registered). Single venue = B6.1-HL unchanged (HL spot 0.07% + 1 bp core, 10 USD minimum, the same HL short). "vs core-only V7ns" = B6.1's benchmark (core-only V7ns at CEX.IO 0% + 2 bp). Delta CAGR in points; every cell a fresh run per window (D-B6-2).

| F USD | c | window | split vs core-only V7ns 85 / 250 / 1,000 | split vs single venue 85 / 250 / 1,000 | split vs its reference (own friction) 85 / 250 / 1,000 | parking vs core-only V7ns 85 / 250 / 1,000 | parking vs single venue 85 / 250 / 1,000 |
|---|---|---|---|---|---|---|---|
| 1.0 | 0.00% | stress0 | +10.21 / +19.00 / +20.75 | -10.50 / -1.80 / +0.44 | -11.02 / -2.33 / -0.10 | -4.38 / +4.51 / +5.61 | -25.09 / -16.29 / -14.69 |
| 1.0 | 0.00% | stress10 | +8.74 / +17.45 / +19.19 | -10.55 / -2.02 / +0.28 | -11.03 / -2.46 / -0.26 | -5.70 / +3.23 / +4.34 | -24.99 / -16.23 / -14.56 |
| 1.0 | 0.00% | S1 | -15.98 / -14.94 / -14.40 | -0.25 / +0.85 / +1.36 | -1.36 / -0.02 / +0.47 | -69.20 / -59.06 / -60.89 | -53.47 / -43.27 / -45.14 |
| 1.0 | 0.00% | S2 | -2.19 / +1.73 / +3.56 | -8.45 / -4.20 / -2.69 | -9.07 / -4.72 / -3.27 | -12.14 / -12.75 / -12.53 | -18.39 / -18.68 / -18.78 |
| 1.0 | 0.00% | S3 | +17.83 / +25.84 / +29.64 | -14.20 / -5.27 / -2.29 | -14.71 / -6.67 / -2.71 | +32.97 / +33.92 / +34.22 | +0.93 / +2.81 / +2.29 |
| 1.0 | 0.10% | stress0 | +9.74 / +18.56 / +20.31 | -10.97 / -2.24 / +0.01 | -11.48 / -2.76 / -0.54 | -4.39 / +4.50 / +5.61 | -25.09 / -16.29 / -14.69 |
| 1.0 | 0.10% | stress10 | +8.30 / +17.01 / +18.76 | -10.98 / -2.45 / -0.15 | -11.46 / -2.90 / -0.69 | -5.71 / +3.23 / +4.34 | -24.99 / -16.23 / -14.56 |
| 1.0 | 0.10% | S1 | -16.44 / -15.41 / -14.85 | -0.71 / +0.38 / +0.90 | -1.82 / -0.49 / +0.02 | -69.16 / -59.03 / -60.86 | -53.43 / -43.24 / -45.10 |
| 1.0 | 0.10% | S2 | -2.58 / +1.33 / +3.15 | -8.83 / -4.60 / -3.10 | -9.45 / -5.12 / -3.68 | -12.13 / -12.75 / -12.53 | -18.38 / -18.68 / -18.78 |
| 1.0 | 0.10% | S3 | +17.30 / +25.25 / +29.07 | -14.73 / -5.86 / -2.86 | -15.23 / -7.25 / -3.28 | +32.95 / +33.90 / +34.20 | +0.92 / +2.79 / +2.27 |
| 1.0 | 0.25% | stress0 | +9.10 / +17.77 / +19.66 | -11.61 / -3.03 / -0.64 | -12.12 / -3.55 / -1.18 | -4.39 / +4.50 / +5.60 | -25.10 / -16.30 / -14.70 |
| 1.0 | 0.25% | stress10 | +7.63 / +16.36 / +18.11 | -11.65 / -3.11 / -0.79 | -12.13 / -3.56 / -1.33 | -5.72 / +3.23 / +4.34 | -25.00 / -16.23 / -14.57 |
| 1.0 | 0.25% | S1 | -17.15 / -16.10 / -15.54 | -1.42 / -0.31 / +0.21 | -2.53 / -1.18 / -0.67 | -69.11 / -58.97 / -60.80 | -53.38 / -43.18 / -45.05 |
| 1.0 | 0.25% | S2 | -3.22 / +0.70 / +2.53 | -9.47 / -5.23 / -3.72 | -10.09 / -5.75 / -4.31 | -12.12 / -12.74 / -12.52 | -18.37 / -18.67 / -18.77 |
| 1.0 | 0.25% | S3 | +16.60 / +24.30 / +28.20 | -15.43 / -6.81 / -3.73 | -15.93 / -8.20 / -4.15 | +32.93 / +33.88 / +34.17 | +0.89 / +2.77 / +2.24 |
| 3.6 | 0.00% | stress0 | -20.48 / +9.31 / +18.55 | -41.18 / -11.49 / -1.75 | -41.70 / -12.02 / -2.30 | -4.78 / +4.44 / +5.60 | -25.49 / -16.35 / -14.70 |
| 3.6 | 0.00% | stress10 | -22.08 / +7.92 / +16.99 | -41.36 / -11.55 / -1.92 | -41.84 / -11.99 / -2.46 | -6.06 / +3.18 / +4.33 | -25.35 / -16.28 / -14.57 |
| 3.6 | 0.00% | S1 | -21.16 / -16.73 / -14.84 | -5.43 / -0.94 / +0.92 | -6.54 / -1.81 / +0.03 | -66.99 / -58.29 / -60.71 | -51.26 / -42.50 / -44.95 |
| 3.6 | 0.00% | S2 | -24.71 / -3.98 / +2.21 | -30.97 / -9.91 / -4.04 | -31.59 / -10.43 / -4.63 | -11.67 / -12.60 / -12.50 | -17.93 / -18.53 / -18.75 |
| 3.6 | 0.00% | S3 | -15.05 / +14.69 / +26.88 | -47.09 / -16.42 / -5.05 | -47.59 / -17.81 / -5.47 | +31.89 / +33.56 / +34.13 | -0.14 / +2.45 / +2.20 |
| 3.6 | 0.10% | stress0 | -20.98 / +8.86 / +18.12 | -41.68 / -11.94 / -2.19 | -42.20 / -12.47 / -2.73 | -4.78 / +4.44 / +5.60 | -25.49 / -16.36 / -14.71 |
| 3.6 | 0.10% | stress10 | -22.57 / +7.47 / +16.55 | -41.85 / -11.99 / -2.35 | -42.34 / -12.44 / -2.89 | -6.07 / +3.18 / +4.33 | -25.35 / -16.28 / -14.57 |
| 3.6 | 0.10% | S1 | -21.63 / -17.19 / -15.30 | -5.90 / -1.40 / +0.46 | -7.01 / -2.27 / -0.43 | -66.95 / -58.26 / -60.67 | -51.22 / -42.47 / -44.91 |
| 3.6 | 0.10% | S2 | -25.20 / -4.40 / +1.79 | -31.46 / -10.33 / -4.46 | -32.08 / -10.85 / -5.04 | -11.66 / -12.60 / -12.49 | -17.92 / -18.53 / -18.74 |
| 3.6 | 0.10% | S3 | -15.53 / +14.12 / +26.28 | -47.56 / -16.99 / -5.65 | -48.06 / -18.38 / -6.07 | +31.87 / +33.55 / +34.11 | -0.16 / +2.44 / +2.18 |
| 3.6 | 0.25% | stress0 | -21.71 / +8.19 / +17.46 | -42.42 / -12.61 / -2.84 | -42.94 / -13.14 / -3.39 | -4.79 / +4.44 / +5.59 | -25.50 / -16.36 / -14.71 |
| 3.6 | 0.25% | stress10 | -23.30 / +6.77 / +15.90 | -42.58 / -12.69 / -3.00 | -43.07 / -13.14 / -3.54 | -6.08 / +3.18 / +4.33 | -25.36 / -16.28 / -14.58 |
| 3.6 | 0.25% | S1 | -22.29 / -17.89 / -15.99 | -6.56 / -2.10 / -0.23 | -7.67 / -2.97 / -1.12 | -66.90 / -58.20 / -60.62 | -51.17 / -42.41 / -44.86 |
| 3.6 | 0.25% | S2 | -25.97 / -5.05 / +1.14 | -32.23 / -10.98 / -5.11 | -32.85 / -11.50 / -5.70 | -11.65 / -12.58 / -12.48 | -17.91 / -18.51 / -18.73 |
| 3.6 | 0.25% | S3 | -16.15 / +13.33 / +25.42 | -48.18 / -17.78 / -6.51 | -48.69 / -19.17 / -6.94 | +31.85 / +33.52 / +34.08 | -0.19 / +2.41 / +2.15 |
| 7.0 | 0.00% | stress0 | -64.39 / -3.44 / +15.62 | -85.10 / -24.23 / -4.68 | -85.61 / -24.76 / -5.23 | -5.34 / +4.36 / +5.58 | -26.05 / -16.44 / -14.72 |
| 7.0 | 0.00% | stress10 | -66.08 / -4.63 / +14.05 | -85.36 / -24.09 / -4.85 | -85.85 / -24.54 / -5.40 | -6.57 / +3.12 / +4.32 | -25.85 / -16.35 / -14.59 |
| 7.0 | 0.00% | S1 | -27.64 / -18.79 / -15.42 | -11.91 / -3.00 / +0.33 | -13.02 / -3.88 / -0.55 | -63.92 / -57.27 / -60.46 | -48.19 / -41.48 / -44.71 |
| 7.0 | 0.00% | S2 | -75.30 / -13.00 / +0.36 | -81.56 / -18.93 / -5.89 | -82.18 / -19.45 / -6.48 | -11.02 / -12.40 / -12.45 | -17.28 / -18.33 / -18.70 |
| 7.0 | 0.00% | S3 | -57.94 / +0.09 / +23.23 | -89.98 / -31.03 / -8.70 | -90.48 / -32.42 / -9.13 | +30.38 / +33.09 / +34.01 | -1.66 / +1.98 / +2.08 |
| 7.0 | 0.10% | stress0 | -64.88 / -3.66 / +15.18 | -85.59 / -24.45 / -5.12 | -86.10 / -24.98 / -5.67 | -5.35 / +4.35 / +5.58 | -26.06 / -16.44 / -14.73 |
| 7.0 | 0.10% | stress10 | -66.56 / -5.08 / +13.61 | -85.84 / -24.54 / -5.29 | -86.33 / -24.99 / -5.83 | -6.58 / +3.11 / +4.32 | -25.86 / -16.35 / -14.59 |
| 7.0 | 0.10% | S1 | -28.14 / -19.25 / -15.88 | -12.41 / -3.46 / -0.13 | -13.52 / -4.33 / -1.01 | -63.88 / -57.23 / -60.43 | -48.15 / -41.44 / -44.67 |
| 7.0 | 0.10% | S2 | -76.24 / -13.50 / -0.06 | -82.50 / -19.43 / -6.31 | -83.12 / -19.95 / -6.89 | -11.02 / -12.39 / -12.44 | -17.27 / -18.32 / -18.69 |
| 7.0 | 0.10% | S3 | -58.35 / -0.45 / +22.67 | -90.38 / -31.56 / -9.26 | -90.89 / -32.95 / -9.69 | +30.36 / +33.07 / +33.99 | -1.67 / +1.96 / +2.06 |
| 7.0 | 0.25% | stress0 | -65.62 / -4.38 / +14.52 | -86.33 / -25.17 / -5.78 | -86.85 / -25.70 / -6.33 | -5.36 / +4.35 / +5.57 | -26.07 / -16.45 / -14.73 |
| 7.0 | 0.25% | stress10 | -67.62 / -5.77 / +12.96 | -86.90 / -25.23 / -5.94 | -87.39 / -25.68 / -6.48 | -6.59 / +3.11 / +4.31 | -25.87 / -16.35 / -14.59 |
| 7.0 | 0.25% | S1 | -28.85 / -19.94 / -16.57 | -13.11 / -4.15 / -0.81 | -14.23 / -5.02 / -1.70 | -63.82 / -57.17 / -60.37 | -48.09 / -41.38 / -44.61 |
| 7.0 | 0.25% | S2 | -77.84 / -14.20 / -0.69 | -84.09 / -20.13 / -6.94 | -84.71 / -20.65 / -7.53 | -11.00 / -12.38 / -12.43 | -17.26 / -18.31 / -18.68 |
| 7.0 | 0.25% | S3 | -58.94 / -1.21 / +21.82 | -90.98 / -32.32 / -10.11 | -91.48 / -33.71 / -10.53 | +30.33 / +33.05 / +33.97 | -1.70 / +1.93 / +2.04 |

**The parts that do not depend on F and c** (Delta CAGR points; 85 / 250 / 1,000 USD):

| window | reference (core-only) vs core-only V7ns | single venue (B6.1-HL) vs core-only V7ns | core venue: reference (core-only) vs single venue | range bid alone: V7ns vs core-only V7ns | range bid with the short: reference (share 1) vs reference (core-only) |
|---|---|---|---|---|---|
| stress0 | +21.22 / +21.33 / +20.85 | +20.71 / +20.80 / +20.30 | +0.51 / +0.53 / +0.55 | -25.99 / -21.44 / -21.53 | -23.99 / -18.11 / -18.03 |
| stress10 | +19.77 / +19.91 / +19.44 | +19.28 / +19.46 / +18.90 | +0.49 / +0.45 / +0.54 | -25.99 / -21.44 / -21.53 | -23.74 / -17.92 / -17.86 |
| S1 | -14.62 / -14.92 / -14.87 | -15.73 / -15.79 / -15.76 | +1.11 / +0.87 / +0.89 | -2.24 / +2.47 / +2.18 | -3.50 / +1.29 / +1.01 |
| S2 | +6.88 / +6.45 / +6.83 | +6.25 / +5.93 / +6.25 | +0.62 / +0.52 / +0.58 | +5.07 / +4.82 / +5.04 | +3.00 / +2.99 / +3.02 |
| S3 | +32.54 / +32.50 / +32.36 | +32.03 / +31.11 / +31.93 | +0.50 / +1.39 / +0.43 | -6.32 / -6.25 / -6.24 | -3.95 / -4.07 / -3.81 |

**Decomposition of the registered (superseded) 'split vs single venue'** (F = 1 USD, c = 0; identical structure in every F, c cell): registered = split's own friction with the range bid on (split - reference, share 1) + range bid with the short (reference share 1 - reference core-only) + core venue (reference core-only - single venue). Largest |residual| over all 189 cells 1.4e-14 (CAGR differences on the same days add exactly).

| window | size | registered split vs single | own friction (share 1) | range bid with the short | core venue | matched split vs single (F = 1, c = 0) |
|---|---|---|---|---|---|---|
| stress0 | 85 | -36.09 | -12.61 | -23.99 | +0.51 | -10.50 |
| stress0 | 250 | -22.17 | -4.59 | -18.11 | +0.53 | -1.80 |
| stress0 | 1000 | -19.18 | -1.70 | -18.03 | +0.55 | +0.44 |
| stress10 | 85 | -35.87 | -12.61 | -23.74 | +0.49 | -10.55 |
| stress10 | 250 | -21.69 | -4.21 | -17.92 | +0.45 | -2.02 |
| stress10 | 1000 | -19.13 | -1.81 | -17.86 | +0.54 | +0.28 |
| S1 | 85 | -4.17 | -1.78 | -3.50 | +1.11 | -0.25 |
| S1 | 250 | +1.70 | -0.47 | +1.29 | +0.87 | +0.85 |
| S1 | 1000 | +1.94 | +0.04 | +1.01 | +0.89 | +1.36 |
| S2 | 85 | -6.50 | -10.11 | +3.00 | +0.62 | -8.45 |
| S2 | 250 | -2.55 | -6.07 | +2.99 | +0.52 | -4.20 |
| S2 | 1000 | -1.11 | -4.71 | +3.02 | +0.58 | -2.69 |
| S3 | 85 | -17.04 | -13.60 | -3.95 | +0.50 | -14.20 |
| S3 | 250 | -8.59 | -5.92 | -4.07 | +1.39 | -5.27 |
| S3 | 1000 | -5.76 | -2.38 | -3.81 | +0.43 | -2.29 |

**Break-even account size, matched core** (smallest size with Delta CAGR >= 0; grid 85, 250, 500, 1,000, 2,000, 5,000 USD, log-interpolated; the registered "vs single venue" sizes beside, superseded):

| F USD | c | S1 split vs core-only V7ns | S1 split vs single venue (matched) | S1 registered vs single (superseded) | S2 split vs core-only V7ns | S2 split vs single venue (matched) | S2 registered vs single (superseded) |
|---|---|---|---|---|---|---|---|
| 1.0 | 0.00% | > 5000 USD | 108 USD (interpolated) | 183 USD (interpolated) | 155 USD (interpolated) | > 5000 USD | > 5000 USD |
| 1.0 | 0.10% | > 5000 USD | 172 USD (interpolated) | 200 USD (interpolated) | 173 USD (interpolated) | > 5000 USD | > 5000 USD |
| 1.0 | 0.25% | > 5000 USD | 461 USD (interpolated) | 227 USD (interpolated) | 206 USD (interpolated) | > 5000 USD | > 5000 USD |
| 3.6 | 0.00% | > 5000 USD | 423 USD (interpolated) | 265 USD (interpolated) | 480 USD (interpolated) | > 5000 USD | > 5000 USD |
| 3.6 | 0.10% | > 5000 USD | 598 USD (interpolated) | 366 USD (interpolated) | 532 USD (interpolated) | > 5000 USD | > 5000 USD |
| 3.6 | 0.25% | > 5000 USD | 1689 USD (interpolated) | 674 USD (interpolated) | 668 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.00% | > 5000 USD | 825 USD (interpolated) | 581 USD (interpolated) | 940 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.10% | > 5000 USD | 1158 USD (interpolated) | 766 USD (interpolated) | 1022 USD (interpolated) | > 5000 USD | > 5000 USD |
| 7.0 | 0.25% | > 5000 USD | 3465 USD (interpolated) | 1326 USD (interpolated) | 1289 USD (interpolated) | > 5000 USD | > 5000 USD |

Matched split vs single venue on the break-even grid (Delta CAGR points; 85 / 250 / 500 / 1,000 / 2,000 / 5,000 USD):

| F USD | c | S1 | S2 |
|---|---|---|---|
| 1.0 | 0.00% | -0.25 / +0.85 / +1.20 / +1.36 / +1.45 / +1.50 | -8.45 / -4.20 / -3.20 / -2.69 / -2.43 / -2.28 |
| 1.0 | 0.10% | -0.71 / +0.38 / +0.74 / +0.90 / +0.99 / +1.04 | -8.83 / -4.60 / -3.61 / -3.10 / -2.84 / -2.69 |
| 1.0 | 0.25% | -1.42 / -0.31 / +0.04 / +0.21 / +0.30 / +0.35 | -9.47 / -5.23 / -4.22 / -3.72 / -3.46 / -3.31 |
| 3.6 | 0.00% | -5.43 / -0.94 / +0.30 / +0.92 / +1.22 / +1.41 | -30.97 / -9.91 / -5.99 / -4.04 / -3.10 / -2.54 |
| 3.6 | 0.10% | -5.90 / -1.40 / -0.16 / +0.46 / +0.76 / +0.95 | -31.46 / -10.33 / -6.42 / -4.46 / -3.51 / -2.96 |
| 3.6 | 0.25% | -6.56 / -2.10 / -0.85 / -0.23 / +0.07 / +0.26 | -32.23 / -10.98 / -7.05 / -5.11 / -4.14 / -3.58 |
| 7.0 | 0.00% | -11.91 / -3.00 / -0.87 / +0.33 / +0.93 / +1.29 | -81.56 / -18.93 / -9.87 / -5.89 / -3.98 / -2.89 |
| 7.0 | 0.10% | -12.41 / -3.46 / -1.33 / -0.13 / +0.47 / +0.83 | -82.50 / -19.43 / -10.29 / -6.31 / -4.40 / -3.31 |
| 7.0 | 0.25% | -13.11 / -4.15 / -2.01 / -0.81 / -0.22 / +0.14 | -84.09 / -20.13 / -10.94 / -6.94 / -5.05 / -3.93 |

**Reading (fix round 1).** The core venue alone favours the split: a CEX.IO core at 0% + 2 bp beats B6.1-HL's 0.07% + 1 bp core by +0.43 to +1.39 points a year (reference core-only vs single venue, every window and size). The split's own friction (one-day delay, transfers, conversion) decides the comparison. In S2, where the short earns, the friction is -3.79 to -2.87 points a year even at 500-5,000 USD with 1 USD per move and no conversion, more than the core-venue advantage there (+0.52 to +0.62); so in S2 the split does not break even against the single venue on the grid (> 5,000 USD in every F, c cell). In S1 the matched break-even sizes (108 to 3,465 USD) exist because V7's short lost money in 2020-21 and the one-day delay trimmed that loss: the own friction is +0.31 to +0.61 points at 500-5,000 USD (F = 1, c = 0). They are not evidence of low friction. Against core-only V7ns the split breaks even in S2 from 155 to 1,289 USD (S1: none on the grid, the short loses). These matched sizes replace the registered "vs single venue" sizes (S1 183-1,326 USD) for the venue decision table; S1 is the window PREREG names (B6 shared), and S2 is printed beside it.

**Delay-only arm** (signal one day late, HL funding, no transfer cost):

| window | size | gain delay (CAGR pts) | gain reference | kept | worst episode delay / reference (% eq.) | within 2 points |
|---|---|---|---|---|---|---|
| stress0 | 85 | +20.18 | +23.23 | 0.869 | -4.24 / -4.88 | yes |
| stress0 | 250 | +23.38 | +24.66 | 0.948 | -4.24 / -4.88 | yes |
| stress10 | 85 | +18.95 | +22.02 | 0.860 | -4.44 / -4.95 | yes |
| stress10 | 250 | +22.58 | +23.42 | 0.964 | -4.44 / -4.95 | yes |
| S1 | 85 | -15.65 | -15.88 | n/a | -14.07 / -12.92 | yes |
| S1 | 250 | -15.89 | -16.10 | n/a | -14.08 / -12.93 | yes |
| S2 | 85 | +0.42 | +4.80 | 0.088 | -14.59 / -12.32 | no |
| S2 | 250 | +0.39 | +4.62 | 0.083 | -14.59 / -12.33 | no |
| S3 | 85 | +33.47 | +34.92 | 0.958 | -1.49 / -1.23 | yes |
| S3 | 250 | +32.63 | +34.69 | 0.941 | -1.51 / -1.23 | yes |

Decision (S1's gain, B6 shared): not decidable on S1 at 85, 250 USD (no gain to keep) ({"85": {"tolerable": null, "note": "not decidable on S1 (no gain to keep)"}, "250": {"tolerable": null, "note": "not decidable on S1 (no gain to keep)"}}).

**Readings of the S1 rule with a negative reference gain (fix round 1, D-B6-15; no verdict change).** B6.2 reads "keeps >= 90% of the gain" as gain_arm >= gain_u - 0.1 |gain_u| (D-B6-5), B6.3-B6.5 record "not decidable" when the gain is not positive (D-B6-6); both were fixed before the run, so the batch is not consistent on this degenerate case. For B6.5-delay the readings disagree:

| size | gain delay / reference (S1, CAGR pts) | worst episode delay / reference (% eq.) | within 2 points | (a) g >= 0.8 x g_ref | (b) kept ratio g / g_ref >= 0.8 | (c) B6.2 convention g >= g_ref - 0.2 abs(g_ref) |
|---|---|---|---|---|---|---|
| 85 | -15.65 / -15.88 | -14.07 / -12.92 | yes | not tolerable | tolerable (0.986) | tolerable |
| 250 | -15.89 / -16.10 | -14.08 / -12.93 | yes | not tolerable | tolerable (0.987) | tolerable |

The registered "not decidable on S1" stands. Where the reference gain is positive (S2), the delay keeps 0.088 / 0.083 of it at 85 / 250 USD and the worst episode is more than 2 points worse, so the delay would not be tolerable there.

## Deviations and choices (2.14)

The choices the PREREG text leaves open were fixed in b6_short.py's docstring before the registered run; they are repeated verbatim:

```
D-B6-1 ENGINE. lib_engine has two engines: run_short (the short leg, ilib_r port; the core minimum is the frozen fixed 10 USD) and run
  (hook (ii): CEX.IO's price-dependent minimum, the 2.6 default at 85 and 250 USD, but no short leg). B6 needs both at once, plus four
  hooks no lib engine has. This module therefore builds its own engine by the same counted source transformation: the frozen engine,
  then lib_engine.SHORT_PATTERNS unchanged (imported, not copied), then the B6 patterns below, each counted (exactly one match). New
  hooks, neutral by default: (a) the minimum-order hook (ii) as in lib_engine.ENGINE_PATTERNS (minabs, minbtc); (b) SM, a per-bar
  multiplier on the size of a NEW short (B6.2-S scales by it; SM = 0 skips the opening, B6.2-Q; an open short is never resized, as V7's
  own short is sized once at entry); (c) X[18], a fixed USD fee charged at each collateral move (short open and rule close; B6.5);
  (d) X[19] = 1 pays the cash yield only on idle cash (cash minus the reserved collateral) and YX adds a per-day rate that may be
  negative (B6.1 OKX + Earn hazard); (e) in simulate, an SH override (B6.5's one-day delay) and a core-target hook E5 -> f(E5) applied
  after SH is computed (B6.5's parked perp sub-account holds no core). Equivalence (registered run, `check`): with neutral hooks and
  the fixed 10 USD minimum the engine equals lib_engine.run_short on the neutral and on an HL-like X (max relative difference of daily
  value < 1e-9), and with short = 0 and hook (ii) it equals the L.5 V7ns benchmark at 85 and 1,000 USD (2014-01-01 start).
D-B6-2 RUNS PER WINDOW. Every series is a fresh engine run that starts flat on its window's first day at the stated capital and is cut at
  the window's end (D-L18: the 2014-start L.5 paths describe a grown account): stress 2018-01-01..2019-12-31 under each funding stress
  ((i) zero, (ii) the short pays 10%/yr: -0.10/365 per day credited for 2018-01-01..2019-12-31), S1 2020-01-01..2021-12-31, S2
  2022-01-01..2025-12-08, S3 2025-12-09..2026-12-08 (kill-only, reported). Funding: Binance BTCUSDT daily sums (lib inputs) from
  2020-01; Hyperliquid daily sums of the hourly rates from 2023-05-12 with Binance before (B6.1); OKX = the Binance-funding proxy.
  The engine credits day D's funding sum at the first bar of D + 1 (frozen convention). No interest on cash (V7ns is no_rf; the bot
  earns none), except B6.1's OKX + Earn yield.
D-B6-3 MINIMUM ORDERS. Core at CEX.IO (V7ns, the B6.1 benchmark, A+, the B6.2-B6.5 cores): lib_engine.min_rule_X(capital) (85 and
  250 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD and above: the fixed 10 USD, as 2.6 and lib). Cores at another venue (B6.1 HL
  and OKX arms): max(10 USD (V7's own rule), the venue's spot minimum) = 10 USD (HL 10 USD; OKX minSz 0.00001 BTC, gap note Q1).
  The short's lot step and floor are the venue's (X[17], X[11], X[12]): HL step 0.00001 BTC, floor 10 USD; OKX step and minimum
  0.0001 BTC; CEX.IO Margin 0.00026 BTC and 10 USD (gap study venue_core_runs.py).
D-B6-4 B6.1 ARMS (venue_core_runs.py settings): core-only (share = 0), short = V7's 50% when the target <= 25%, collateral reserved,
  Binance premium basis on for the perps. HL: spot 0.07% + 1 bp, perp 0.045% + 1 bp, HL funding (Binance before 2023-05-12). OKX:
  spot 0.10% + 1 bp, swap 0.05% + 1 bp ([?] as the gap study), Binance-funding proxy. OKX + Earn: as OKX plus the OKX USDT lending
  rate (daily mean of lendingRate, 0 before its first day) x 0.9 on IDLE cash (cash minus the reserved collateral; the gap study paid
  it on all cash) minus hazard 2%/yr x LGD 50% (a -1%/yr daily rate on the same idle cash from the first lending day). A+: CEX.IO 0% +
  2.5 bp core (the gap study's measured slippage for CEX.IO), Margin short 0.10% + 2.5 bp per side, borrow 10%/yr, no funding, no
  basis, USD-USDT conversion 3.1 bp per leg. Benchmark: core-only V7ns at cex0 (0% + 2 bp, share 0, no short). Report at 85 (primary),
  250 and 1,000 USD per window, and a reconciliation window IS 2018-01-01..2025-12-08 (the gap study's) with the PREREG settings and,
  at 85 USD, with the gap study's own settings (frozen 10 USD core minimum everywhere, yield on all cash, no hazard; OKX funding is
  still the proxy: no OKX history can be fetched). Delta Sharpe: lib_stats.paired_boot(stat='sharpe', mean_block=20, B=5000, seed).
D-B6-5 B6.2. Core = V7ns (share = 1, range bid on). Short: HL lot rules, collateral reserved, basis on, Binance funding (proxy for the
  windows of B6 shared). Cost levels: (c1) core cex0 (0% + 2 bp), perp 0.045% + 2 bp; (c2) core cex10 (0.10% + 2 bp), perp 0.10% +
  2 bp ("HL-like costs and 0.10%"). sigma-hat = lib.sigma_hat (EWMA before the switch date, har5_cal_bc from it); the value at origin
  t is the forecast for t + 1 and acts on the decision of t + 1 (lib_engine.bar_of_day). sigma* = the expanding median of sigma-hat
  over its whole history (2.5: computed over the whole span; first value 2011-08). S: new short sized x min(1, sigma*_t / sigma-hat_t).
  Q: no new short while sigma-hat_t > its expanding 90th percentile (the short opens on the first later decision with SH on and the
  gate off). "Gain" = CAGR(V7ns + short) - CAGR(V7ns), same window and cost level; "keeps >= 90% of the gain" is read as gain_arm >=
  gain_unscaled - 0.1 |gain_unscaled| (equal to >= 0.9 x gain when the gain is positive; defined when it is not). Short-leg daily
  P&L = the engine's short accumulators (price incl. the unrealized change, funding/borrow, fees, conversion and transfer fees, basis,
  liquidation fee) / the previous day's account value; worst 3-day (30-day) loss = the minimum rolling 3-day (30-day) sum inside the
  window. "Worst 3-day loss >= 30% smaller": worst3_arm >= 0.7 x worst3_unscaled (both negative). Account CVaR 5%: paired stationary
  bootstrap of the account's daily returns, arm vs unscaled (lib_stats.paired_boot, 5,000 draws, Politis-White block, floor 10),
  p < 0.05 and t >= 3.8. All three own conditions at both cost levels in S1 and S2, at 85 USD (2.6 primary; 1,000 USD reported).
  Family F-SHORT (2 arms, both here): per window, SPA (lib_stats.spa) over the four arm x cost cells of d_t = min(r_u, 0)^2 -
  min(r_a, 0)^2 (2.8), p < 0.10; then Holm (primary for every family after D6.2's result, out/D6/family_test_primary.json) over
  the two arms' p-values, each arm's p = the largest over its two cost cells of the one-sided fixed-b HAC p of mean d_t; StepM
  reported. DSR >= 0.95 on each S2 cell (2.8: a pass changes the short's forward-shadow spec, a shadow configuration; L.11 did not
  plant it, which can only overstate power), N = the register's F-SHORT count + 1 (BACKFILL carry), var_sr = the measured
  cross-cell variance of the per-day Sharpe of d_t floored at 1/n. PBO: fewer than 4 arms, not computed (2.8). S3 (2.3): the S3
  Delta-CVaR must be > 0 at both cost levels ("S3 kill not applicable" where the arm's account equals the unscaled one on every S3
  day: its signal never acted); stress: a Delta-CVaR < 0 under either stress at either cost level kills (a zero is not a reversal).
  Label (out/power.csv): descriptive-shadow, so a pass creates only the forward-shadow spec change, no owner proposal (2.12).
  Diagnostic: the sign of corr(r_t, dlogRV5_t+1) by year from D13.1 (out/D13/D13_1_asymmetry_by_year.csv), printed with D13's label.
D-B6-6 S1-VENUE REFERENCE (B6.3-B6.5): V7ns core at CEX.IO (share 1, cex0, hook (ii)) plus V7's 50% short at Hyperliquid (perp 0.045%
  + 1 bp, HL lot rules, HL funding with Binance before 2023-05-12, basis, collateral reserved). "S1's gain" = the 2020-2021 gain
  (B6 shared), stressed 2018-2019 gains printed beside it; S2, S1 + S2 (2020-01-01..2025-12-08) and S3 reported. If the S1 gain is not
  positive, a decision rule stated as a share of the gain is recorded "not decidable on S1 (no gain to keep)".
D-B6-7 B6.3. V7 short crash days: days with a short open at the day's end in the reference run (85 USD) and (min 5-minute low of the
  engine day) / (open of its first 5-minute bar) - 1 <= -8%. Forced close at a uniformly drawn 5-minute bar between the first bar after
  the short's entry (the day's first bar when it was opened earlier) and the bar of the day's low (200 draws a day, seed_of(63) + day
  ordinal), at that bar's close; re-entry of the same quantity at the close 1 bar (5 min) or 12 bars (1 h) later, capped at the next
  day's decision bar, or at the next day's decision bar ("next UTC open"). If the reference closes its short at that decision (V7's
  rule), the forced-out path does not re-enter. ADL - hold = q (P_reentry - P_close) - extra fees (perp fee on the forced close and on
  the re-entry) - the day's funding missed when out at the next day's first bar; basis ignored. Variant: closed at the day's low, no
  re-entry for 24 h (288 bars). Share of the gain lost = - sum over the window's crash days of the draw-mean (ADL - hold) / the
  previous day's account value, divided by the reference's arithmetic short-leg gain over the window (sum of the daily short-leg P&L
  over the previous day's value); pts/yr beside it. OI-collapse tag: B1.4's registered OI-flush detector (b1_crash.oi_flush_days,
  copied here) on the crash days (2020-09+ data; its 365-day burn-in means no tag before 2021-09-01).
D-B6-8 B6.4. The reference's costs and funding at every venue (only the lot rule differs): Binance step 0.001 BTC, floor 50 or 100 USDT;
  Bybit 0.001, floor 5 or 100; OKX 0.0001 (minimum one step); Kraken 0.0001; Hyperliquid 0.00001 step, 10 USD floor (= the reference);
  Coinbase US 0.01. Share of S1's gain kept = (CAGR(lot) - CAGR(V7ns)) / (CAGR(divisible) - CAGR(V7ns)), same size and window; sizes
  85, 250, 1,000 USD in every window, plus 500, 2,000, 5,000, 10,000 USD in S1 only to locate the smallest account with >= 80% kept.
D-B6-9 B6.5. Split = the reference with SH shifted by one UTC day (the short opens and closes one decision late), a transfer fee F in
  {1, 3.6, 7} USD at each of the 2 moves of an episode (X[18]) and a conversion cost c in {0, 0.10, 0.25}% of the collateral moved
  (X[4]: notional at open, collateral plus P&L at close). Parking: two sub-accounts without rebalancing, V7ns on half the capital at
  CEX.IO and the other half as collateral at the perp venue shorting 1x its own equity when V7's signal is on (one initial move of
  F + c x half the capital, taken off the parked half's path by proportional scaling). Single venue = B6.1's HL arm. Sizes 85, 250,
  1,000 USD in every window, plus 500, 2,000, 5,000 in S1 and S2 for the break-even size (the smallest size at which the split's
  Delta CAGR vs V7ns, and vs single venue, is >= 0; log-size interpolation between grid points). Delay-only: the split at F = 0,
  c = 0 (SH shifted by one day, HL funding), 85 and 250 USD; "keeps >= 80% of the gain" on S1's gain, worst episode (short-leg P&L
  of an episode over the account value before it) no worse than the reference's by more than 2 points of equity.
D-B6-10 DOWNLOADS. lib.dl sends urllib's default User-Agent; www.okx.com's lending-rate history refused it (HTTP 403 on the second
  page) while a generic client name is answered. dl_b6 below is a corrected copy of lib.dl (same allowed hosts, cache directory,
  budget and log line in out/downloads.jsonl) with a generic User-Agent; lib.py is not edited. Hyperliquid funding came through lib.
D-B6-11 DATA COVERAGE. The local Binance funding and premium caches (lib inputs) end 2026-11-30, so in Binance-funded designs the last 8
  days of S3 carry zero funding and zero premium (S3 is kill-only and reported); Hyperliquid funding runs to 2026-12-09. The premium
  series has 37 zero days inside 2020-01..2026-11 (lib's short_bars fills missing days with 0); the basis term they touch is of the
  order of the premium itself (about 0.01-0.1% of notional) and is inherited from lib's short engine unchanged.
D-B6-12 BORDERLINE (coordinator decision on A5). B6 uses no 2.7 registry event; B6.3's crash days are the entry's own (open-to-low
  <= -8%). Its borderline set (short days with open-to-low within +-0.25 points of -8%) is printed beside its result all the same.
```

Choices of fix round 1, fixed in b6_fix1.py's docstring before its real run (after a synthetic `dev` run), repeated verbatim:

```
D-B6-13 B6.5 MATCHED CORE (finding 1, serious). The registered "split vs single venue" compared the split (V7ns core, share = 1, range bid on,
  CEX.IO cex0) with B6.1's HL arm (core-only, share = 0, HL spot 0.07% + 1 bp), so it mixed the range-bid on/off effect into a venue
  comparison. PREREG B6.5 names "the single-venue arm of B6.1" as the comparator, and B6.1 defines that arm as core-only (share = 0). The
  comparator is therefore kept exactly as B6.1-HL and the split side is matched to it: f1_split0|F|c = the registered split (SH one UTC
  day late, F USD per move, conversion c, HL short: perp 0.045% + 1 bp, HL lot rules, HL funding, basis, collateral reserved; CEX.IO cex0
  core with CEX.IO's minimum rule) with share = 0; f1_ref0 = the S1-venue reference with share = 0 (no delay, no cost); f1_park_core0 =
  core-only V7ns at CEX.IO on half the capital (parking's core half, the perp half b65_park_perp holds no core either way). The other
  reading the verifier offered (B6.1-HL's settings with share = 1) is not run: it would change B6.1's arm, and the range bid's trips exist
  in lib only at CEX.IO cost levels (cex0, cex10, cex25), so an HL-fee core with the range bid on has no consistent trip input.
  Benchmarks of the matched comparison: "vs V7ns" = core-only V7ns at CEX.IO cex0 (B6.1's benchmark, core0); "vs single venue" = B6.1-HL.
  So ref0 - single isolates the core venue (CEX.IO 0% + 2 bp and its minimum vs HL 0.07% + 1 bp and 10 USD), and split0 - ref0 the
  split's own friction (delay, transfers, conversion). Grid and break-even as D-B6-9 (85, 250, 1,000 USD in every window; 500, 2,000,
  5,000 USD in S1 and S2; log-size interpolation). The registered share = 1 split vs V7ns (share = 1) is matched and is kept; the
  registered "vs single venue" column and its break-even sizes are kept only as superseded, with the decomposition
  registered = (split - ref) [own friction, share 1] + (ref - ref0) [range bid on with the short] + (ref0 - single) [core venue].
  Trials (2.9, 2.14): one counted variant `B6.5-split-fix1` (family deterministic, note 'fix round 1') for the matched runs, one
  infrastructure key for the reproduction runs (V7ns, the share = 1 reference and the 1 USD / 0% split, every B6.5 cell; compared leaf by
  leaf with B6.json, expected identical) and for the StepM recomputation (D-B6-16), and one vault_open (B6.5's S3 rows are recomputed).
D-B6-14 B6.3 DECISION (finding 2). PREREG's rule has an explicit otherwise branch: "Loss <= 25% of the gain with next-open re-entry -> robust;
  otherwise venues with ADL are marked ADL-exposed". With S1's (2020-21) arithmetic short-leg gain negative, D-B6-6's fallback recorded
  "not decidable"; but the rule is decidable as written (the S1 next-open loss is positive, so it is not <= 0.25 x a negative gain) and it
  takes the otherwise branch. The PREREG text governs, so B6.3 is recorded "ADL-exposed" (register status failed under its registered key,
  no rerun: every number is the registered one). Every other reading is printed beside it (S2, S3, both 2018-19 stresses, S1 + S2 pooled;
  each share lost against 0.25); the decision does not depend on the reading. D-B6-6's fallback still governs B6.5-delay (D-B6-15).
D-B6-15 B6.5-DELAY (finding 3). Its rule ("keeps >= 80% of the gain and the worst episode no worse by more than 2 points -> delay tolerable")
  has no otherwise branch, and with a negative S1 gain its readings disagree: (a) literal multiplicative g_delay >= 0.8 x g_ref: no;
  (b) the kept ratio g_delay / g_ref >= 0.8 (two negatives): yes; (c) B6.2's convention (D-B6-5) g_delay >= g_ref - 0.2 |g_ref|: yes.
  Both D-B6-5 and D-B6-6 were fixed before the registered run; the registered "not decidable on S1" stands and the three readings are
  printed beside it (no verdict change).
D-B6-16 STEPM WITH CONSTANT MEMBERS (finding 4). lib_stats.stepm divides by the bootstrap SE; a member whose d_t is identically 0 (B6.2-Q in
  S2: its gate never acted) gets t = 0/0 = NaN, its Z column is all NaN, nanmax skips it, pk = 0 and the step-down copies the running
  maximum (0.0938) into its adjusted p. The correct reading is "undefined" (p = 1: a member that equals its benchmark is never rejected).
  The registered StepM is recomputed from out/B6/b6_daily_85usd.csv (85 USD, S1 and S2, the registered seed and 5,000 draws) to check the
  reproduction, then once more with the constant members left out of the step-down and given p = 1 (the same calendar-block resampling:
  the block is the registered one, passed explicitly). lib_stats is not edited; the edge case is reported to the batch-L owner. SPA is
  not affected (its omega of a constant member is set to infinity, so the member contributes 0); its p is recomputed as a check.
D-B6-17 FINDINGS 5 AND 6. The operator's one read-only `git status` (finding 5) is already disclosed; nothing else changes. The root cause of
  findings 2 and 3 (finding 6: PREREG's B6-shared line defines "S1's gain" as the 2020-21 gain, while the source notes mean the gap
  study's S1 scenario, the short at a perp venue in-sample 2018-2025) is recorded for the owner / architect; PREREG.md is not edited, and
  no rule is re-decided on another span.
```

Departures from the letter of the PREREG: (1) lib.dl's User-Agent was refused by www.okx.com, so the OKX lending history was fetched with a corrected copy of lib.dl in b6_short.py (D-B6-10; lib.py unchanged); (2) the local Binance funding and premium caches end 2026-11-30, 8 days before the end of S3 (D-B6-11); (3) B6 needs a short-leg engine with hook (ii) and four new hooks, built here by the same counted transformation and checked equal to lib's engines with neutral hooks (D-B6-1); (4) B6.2's DSR >= 0.95 condition is applied by 2.8 although L.11's world did not plant it (D-B6-5). No result was seen before the code was frozen; there was one registered run. Fix round 1 (after the verifier read the registered results): (5) B6.5's "vs single venue" comparison and its break-even sizes are rerun with a core matched to B6.1-HL (D-B6-13), a correction of the comparator, counted as one variant trial (2.9, 2.14); (6) B6.3 follows PREREG's rule as written (otherwise branch) instead of D-B6-6's fallback (D-B6-14); (7) StepM's adjusted p for members with identically zero d_t is read as undefined (D-B6-16). One fix-round run, results written once.

## Trial records (2.9)

out/trials.jsonl, lines written by this batch:

| kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| research | infrastructure | batch B6: engine equivalence check, V7ns and S1-venue reference runs per window (not a hyp | registered |  |  | 0a27a603718b8459 | infrastructure of batch B6 (D-L7 convention) |
| test | descriptive | B6.1-HL venue_decision_integrated-H1: batch B6 (the short leg at real venues) | registered |  |  | 03ec2bcbd7bcf8c5 |  |
| test | descriptive | B6.1-OKX venue_decision_integrated-H1: batch B6 (the short leg at real venues) | registered |  |  | 769a08f86e7b4f6f |  |
| test | descriptive | B6.1-OKX-Earn venue_decision_integrated-H1: batch B6 (the short leg at real venues) | registered |  |  | 0897f09aad079004 |  |
| test | descriptive | B6.1-Aplus venue_decision_integrated-H1: batch B6 (the short leg at real venues) | registered |  |  | 1e2077bc9c5f8bf9 |  |
| test | F-SHORT | B6.2-S volatility_regimes-H4: batch B6 (the short leg at real venues) | registered |  |  | 4d1fb6885665c755 |  |
| test | F-SHORT | B6.2-Q volatility_regimes-H4: batch B6 (the short leg at real venues) | registered |  |  | 8a040e1870585568 |  |
| test | deterministic | B6.3 short_leg_small_venue-H3: batch B6 (the short leg at real venues) | registered |  |  | f87d08d0c53749ea |  |
| test | deterministic | B6.4 instruments_venues-H11V: batch B6 (the short leg at real venues) | registered |  |  | 64c48dee80f8da6f |  |
| test | deterministic | B6.5-split instruments_venues-H12V: batch B6 (the short leg at real venues) | registered |  |  | 44cbabfba2ec579a |  |
| test | deterministic | B6.5-delay instruments_venues-H12V: batch B6 (the short leg at real venues) | registered |  |  | 96c48dfdfbac879d |  |
| vault_open | vault_2025 | vault opened: research_V0.11 B6 | ran |  |  | vault_open\|resea |  |
| test | descriptive | B6.1-HL venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4504 | 1437 | 03ec2bcbd7bcf8c5 | descriptive recomputation: no pass bar (B6.1) |
| test | descriptive | B6.1-OKX venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4143 | 1437 | 769a08f86e7b4f6f | descriptive recomputation: no pass bar (B6.1) |
| test | descriptive | B6.1-OKX-Earn venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.4811 | 1437 | 0897f09aad079004 | descriptive recomputation: no pass bar (B6.1) |
| test | descriptive | B6.1-Aplus venue_decision_integrated-H1: batch B6 (the short leg at real venues) | ran | 0.2153 | 1437 | 1e2077bc9c5f8bf9 | descriptive recomputation: no pass bar (B6.1) |
| test | F-SHORT | B6.2-S volatility_regimes-H4: batch B6 (the short leg at real venues) | ran | 1.0047 | 1437 | 4d1fb6885665c755 |  |
| test | F-SHORT | B6.2-S volatility_regimes-H4: batch B6 (the short leg at real venues) | failed | 1.0047 | 1437 | 4d1fb6885665c755 | own rule not met in c1\|S1, c1\|S2, c2\|S1, c2\|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 0.903); |
| test | F-SHORT | B6.2-Q volatility_regimes-H4: batch B6 (the short leg at real venues) | ran |  | 1437 | 8a040e1870585568 |  |
| test | F-SHORT | B6.2-Q volatility_regimes-H4: batch B6 (the short leg at real venues) | failed |  | 1437 | 8a040e1870585568 | own rule not met in c1\|S1, c1\|S2, c2\|S1, c2\|S2; F-SHORT gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); |
| test | deterministic | B6.3 short_leg_small_venue-H3: batch B6 (the short leg at real venues) | ran |  |  | f87d08d0c53749ea |  |
| test | deterministic | B6.4 instruments_venues-H11V: batch B6 (the short leg at real venues) | ran |  |  | 64c48dee80f8da6f | output only (no decision rule) |
| test | deterministic | B6.5-split instruments_venues-H12V: batch B6 (the short leg at real venues) | ran |  |  | 44cbabfba2ec579a | output only: break-even sizes go to the venue decision table |
| test | deterministic | B6.5-delay instruments_venues-H12V: batch B6 (the short leg at real venues) | ran |  |  | 96c48dfdfbac879d |  |
| variant | deterministic | B6.5-split-fix1 instruments_venues-H12V: batch B6 (the short leg at real venues), fix roun | registered |  |  | 051b4a7a91d1b1f6 | fix round 1 (verifier finding 1, serious): B6.5 split vs single venue rerun with a matched core (share = 0, as B6.1-HL): |
| research | infrastructure | batch B6 fix round 1: reproduction of registered B6.5 runs and the F-SHORT StepM recomputa | registered |  |  | 3c55c271381fa684 | infrastructure of batch B6 fix round 1 (D-L7 convention): reproduction runs and the StepM recomputation |
| vault_open | vault_2025 | vault opened: research_V0.11 B6 fix1 | ran |  |  | vault_open\|resea |  |
| variant | deterministic | B6.5-split-fix1 instruments_venues-H12V: batch B6 (the short leg at real venues), fix roun | ran |  |  | 051b4a7a91d1b1f6 | output only: matched-core (share 0) split vs single venue and its break-even sizes go to the venue decision table (fix r |
| test | deterministic | B6.3 short_leg_small_venue-H3: batch B6 (the short leg at real venues) | failed |  |  | f87d08d0c53749ea | fix round 1 (verifier finding 2): ADL-exposed: venues with ADL are marked "ADL-exposed" in the venue decision table; PRE |

## Verification log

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

## Files

- out/B6/B6.json (every number above), out/B6/RESULTS_B6.md (this file), out/B6/b6_daily_85usd.csv (daily account value and short-leg P&L of the 85 USD B6.1, B6.2 and reference runs), out/B6/run_log.txt.
- Fix round 1: out/B6/B6_fix1.json (every fix-round number and check), out/B6/b6_fix1_daily_85usd.csv (daily account value of the matched runs at 85 USD), out/B6/run_log_fix1.txt; out/B6/B6.json gained a `fix_round_1` key (summary; the registered content is kept); research_V0.11/b6_fix1.py.
- research_V0.11/b6_short.py, research_V0.11/b6_report.py; cache/b6_hl_funding.csv and cache/b6_okx_lending.csv (not committed; raw downloads in the scratch r2data cache, logged in out/downloads.jsonl).
