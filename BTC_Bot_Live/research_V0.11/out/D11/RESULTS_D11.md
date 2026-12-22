# RESULTS_D11: batch D11, execution and rounding simulations (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before and after the run: unchanged). Code: b_D11.py (run), b_D11_post.py (post-run descriptive checks, decide nothing), b_D11_fix1.py (fix round 1), b_D11_report.py (this file). lib*.py not edited; app/, frozen/ and tests/ not touched; no download (all inputs on disk). Runtime 4.3 min, one process (OpenMP 2 threads). Fix round 1 (b_D11_fix1.py, one run, 18 s; PREREG unchanged after it: yes): six minor findings of the adversarial verifier, no D11 entry rerun, registered numbers reproduced exactly where recomputed; see the Verification log at the end.

Section 25 of PREREG (D11.1-D11.6), deterministic entries (family `deterministic`, 2.9; section 14). The batch read S3 (D11.1's S3 quotes and D11.2's kill-only window), so one vault_open trial was counted (vault_2025, research_V0.11 D11). Every number a decision rule reads comes from data up to 2025-12-08; S3 numbers are kill-only and descriptive. D11 makes no crash result, so the crash registry's borderline set (L.1 fail branch) does not apply here.

## Verdict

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

## Implementation checks (before any arm)

The D11 engine is a source transformation of lib_engine's hooked engine with five switches that are neutral at 0 (the D11.4 core arms, the D11.3 range-bid lot rounding and gate). With every switch off it reproduces lib_engine.run exactly, with the run cut at 2025-12-08 (max abs difference of the daily value; ledger rows):

| run | same days | max abs diff | ledger rows equal |
|---|---|---|---|
| v7ns_85_cex0_2014 | yes | 0.0 | yes |
| v7z_85_cex0_2014 | yes | 0.0 | yes |
| v7z_1000_cex25_2014 | yes | 0.0 | yes |
| v7ns_250_cex0_2016 | yes | 0.0 | yes |

Sleeve kernels with lot rounding and gate off vs the originals on a synthetic minute path (no real outcome): ladder vs lib_engine.sim_ladder max abs diff 1.14e-12 (buys equal: yes); crash-buy vs b4_core.cb_lim 2.27e-13 (exits equal: yes); harvest vs b4_core.hv_sim 0.00e+00 (buys equal: yes). D11.2: the blended-feed pipeline with the Binance weight 0 reproduces batch L's E0 exactly (equal: yes, max abs diff 0.0).

## D11.1 execution_small-H4: exchange-side expiry as a dead-man's switch

Design (D-D11-2): 1,000 outage starts per window drawn uniformly among the minutes whose next 24 h all have CEX.IO quotes; outage length log-uniform on [10 min, 24 h]; at the start the bot has just placed a minimum-size buy at the bid open and a sell at the ask open, GTD T after; fills on strict quote crossing at the order's price; loss = the signed composite-reference move from the fill to the bot's return (bp of the order's price), 0 if unfilled; per outage the mean of the two orders. Extra actions an hour from the V0.10 chase in normal running on the same starts.

**2024-09-30..2025-12-08 (decision).** 1000 outages (from 624,675 eligible start minutes); outage length median 120 min (quartiles 32-431).

| case | E(loss) 2 h (bp) | E(loss) 20 min (bp) | reduction | reduction 90% CI (outage bootstrap) | orders filled 2 h / 20 min | markout 2 h (bp) | markout 20 min (bp) | P(loss > 20 bp) 2 h / 20 min | E(loss) USD at min size 2 h / 20 min |
|---|---|---|---|---|---|---|---|---|---|
| main (log-uniform D) | 1.481 | 1.332 | 10.0% | -89%..102% | 85.0% / 76.8% | 5.500 | 4.820 | 25.9% / 23.4% | 0.00816 / 0.00770 |
| fixed D = 30 min (sensitivity) | 0.044 | 0.096 | -121.0% | -250%..11% | 81.1% / 77.2% | 3.796 | 3.618 | 14.3% / 14.3% | 0.00019 / 0.00041 |
| fixed D = 120 min (sensitivity) | 0.735 | 0.257 | 65.0% | -6%..401% | 89.2% / 77.2% | 4.981 | 3.779 | 28.8% / 25.8% | 0.00396 / 0.00186 |
| fixed D = 480 min (sensitivity) | 1.126 | -0.229 | 120.3% | -13%..712% | 89.2% / 77.2% | 5.372 | 3.293 | 37.2% / 31.8% | 0.00580 / -0.00148 |
| reference = Bitstamp alone | 1.535 | 1.356 | 11.7% |  | 85.0% / 76.8% | 5.518 | 4.837 | 25.9% / 23.4% |  |

| GTD | actions | resting minutes | expiries | reprices | fills | actions per hour |
|---|---|---|---|---|---|---|
| T120 | 3719 | 21091 | 1 | 859 | 1998 | 10.58 |
| T20 | 3758 | 20946 | 78 | 840 | 1998 | 10.76 |
| Tprop | 3749 | 21101 | 47 | 851 | 1998 | 10.66 |

Extra actions an hour with T = 20 min: 0.11; with the proposal GTD = reprice interval + 5 min: 0.09.

**2025-12-09..2026-12-08 (S3, kill-only, descriptive).** 1000 outages (from 524,160 eligible start minutes); outage length median 113 min (quartiles 35-400).

| case | E(loss) 2 h (bp) | E(loss) 20 min (bp) | reduction | reduction 90% CI (outage bootstrap) | orders filled 2 h / 20 min | markout 2 h (bp) | markout 20 min (bp) | P(loss > 20 bp) 2 h / 20 min | E(loss) USD at min size 2 h / 20 min |
|---|---|---|---|---|---|---|---|---|---|
| main (log-uniform D) | 0.358 | 1.197 | -233.8% | -1375%..132% | 77.5% / 64.0% | 6.216 | 6.071 | 21.8% / 17.8% | 0.00162 / 0.00539 |
| fixed D = 30 min (sensitivity) | 0.088 | 0.097 | -10.0% | -145%..120% | 70.3% / 64.8% | 5.419 | 5.027 | 12.0% / 11.8% | 0.00015 / 0.00022 |
| fixed D = 120 min (sensitivity) | 1.692 | 1.190 | 29.7% | -15%..131% | 83.7% / 64.8% | 7.955 | 6.120 | 25.1% / 20.6% | 0.00617 / 0.00429 |
| fixed D = 480 min (sensitivity) | 0.604 | 2.095 | -246.9% | -1406%..33% | 83.7% / 64.8% | 6.867 | 7.025 | 34.5% / 27.3% | 0.00241 / 0.00783 |
| reference = Bitstamp alone | 0.202 | 1.066 | -428.5% |  | 77.5% / 64.0% | 6.226 | 6.081 | 21.7% / 17.8% |  |
| post-2026-11-21 slice (43 outages) | -1.708 | -4.984 | n/a |  | 88.4% / 81.4% | 5.528 | 1.044 | 26.7% / 25.6% |  |

| GTD | actions | resting minutes | expiries | reprices | fills | actions per hour |
|---|---|---|---|---|---|---|
| T120 | 4908 | 37407 | 4 | 1452 | 1993 | 7.87 |
| T20 | 5063 | 37314 | 323 | 1370 | 1997 | 8.14 |
| Tprop | 5037 | 37862 | 255 | 1391 | 1993 | 7.98 |

Extra actions an hour with T = 20 min: 0.25; with the proposal GTD = reprice interval + 5 min: 0.20.

**Decision (as written):** expected loss at 2 h > 0: yes; 20 min cuts it by >= 50%: no; <= 3 extra actions an hour: yes -> **not met: no GTD proposal from this entry**. S3 (kill-only): the same rule is not met in S3. D6.3 contamination discount (2.11 e): under K = 145 tests a year the null 95th percentile of the best annualized SR / t is 2.59 (Newey-West t 2.94); none of D11's S3 numbers is a Sharpe or t claim, they are kill-only and descriptive.

**Label (fix round 1, D-D11-10): inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution).** The mechanical verdict stands (rule not met; no GTD proposal), but it is not evidence that a 20-minute GTD does not help: the reduction is a noisy point estimate (10.0%, 90% outage-bootstrap CI -89%..102%, which contains both 0 and the 50% bar), and it depends on the outage-length distribution, which PREREG does not give (D-D11-2 chose log-uniform on [10 min, 24 h] before the run, with no rerun): on the same starts a fixed length of 2 h gives 65.0% and 8 h 120.3% (both >= 50% as point estimates; their CIs -6%..401% and -13%..712% contain 0), while 30 min gives -121.0%. A decision on exchange-side expiry needs the distribution of the bot's own outage lengths (its logs), fixed before any rerun (a later PREREG).

## D11.2 patents_formal-H8: V7ns on a blended feed

Design (D-D11-3): the blended minute OHLC = the mean (median of two) of Bitstamp and Binance USD-adjusted by the rolling 60-minute median ratio (4,876,158 minutes blended, from 2017-08-17); V.build on the blend gives the targets; the engine runs V7ns with those targets and Bitstamp execution, at 85 USD (primary) and 1,000 USD, cex0, from 2014-01-01 (paths identical before 2017-08-17).

Raw daily target E0: differs on 281 of 3036 days (9.26%) in 2017-08-17..2025-12-08, on 0 of 1324 days before 2017-08-17; 5-day confirmed target: 286 of 3036 days (9.42%); kill window E0 11.76%, confirmed 10.64%.

| size | window | days with a different target | target changes / yr (Bitstamp / blend) | change days not common | CAGR % (Bitstamp / blend) | dCAGR pts (90% CI) | Sharpe (Bitstamp / blend) | dSharpe | MaxDD % (B / blend) | core trades (B / blend) | < 2% / |dCAGR| < 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 USD | 2017-08-17..2025-12-08 | 286 / 3036 (9.42%) | 14.5 / 15.0 | 82 of 164 | 69.61 / 64.17 | -5.44 (-13.25..1.96) | 1.263 / 1.195 | -0.068 | -65.5 / -64.6 | 237 / 247 | no / no |
| 85 USD | 2025-12-09..2026-11-30 (kill-only) | 38 / 357 (10.64%) | 11.2 / 12.3 | 13 of 18 | 12.91 / 7.40 | -5.51 (-17.43..5.76) | 0.544 / 0.383 | -0.161 | -20.1 / -20.1 | 17 / 18 | no / no |
| 1000 USD | 2017-08-17..2025-12-08 | 286 / 3036 (9.42%) | 14.5 / 15.0 | 82 of 164 | 69.61 / 64.17 | -5.44 (-13.25..1.96) | 1.263 / 1.195 | -0.068 | -65.5 / -64.6 | 237 / 247 | no / no |
| 1000 USD | 2025-12-09..2026-11-30 (kill-only) | 38 / 357 (10.64%) | 11.2 / 12.3 | 13 of 18 | 12.91 / 7.40 | -5.51 (-17.43..5.76) | 0.544 / 0.383 | -0.161 | -20.1 / -20.1 | 17 / 18 | no / no |

Before 2017-08-17 the two engine paths are identical (max abs value difference 0.0 at 85 USD, 0.0 at 1,000 USD).

**Decision (as written, 85 USD cex0):** decisions differ: the blended feed is proposed as a shadow decision feed (owner approval and the 24-hour wait). This is a robustness result, not an edge: the blended feed's in-sample CAGR is -5.44 points against Bitstamp's (90% CI -13.25..1.96); what the rule records is that V7ns's daily decisions depend on the venue feed on about 9% of days. A switch of the live feed needs the owner's approval and the 24-hour wait (2.12). D6.3 contamination discount (2.11 e): under K = 145 tests a year the null 95th percentile of the best annualized SR / t is 2.59 (Newey-West t 2.94); none of D11's S3 numbers is a Sharpe or t claim, they are kill-only and descriptive.

## D11.3 tricks_lore-H10: risk-at-stop gate for sleeve orders

Design (D-D11-4): every sleeve is a no-stop sleeve, so the worst case is a -20% gap and the gate blocks a buy whose 0.20 x notional exceeds k x the account equity at that moment. (R) range bid inside V7ns at capital C; (H, CB, LD) a sleeve of C/2 beside a V7ns core of C/2 (B4.2's account), 2016-01-01..2025-12-08, cex0, lot rounding to 0.00026 BTC and CEX.IO's minimum in both arms. Only buys are gated. Decision per cell: account CVaR 5% better by >= 10%, CAGR cost <= 0.5 point, and the one-sided paired-bootstrap p of dCVaR Holm-adjusted over the 24 cells < 0.05 (2.8).

| sleeve | USD | k | sleeve entries (no gate -> gate) | share of trades blocked | sleeve P&L USD | account CVaR 5% (%) | CVaR improvement | p | Holm p (24) | account CAGR % | CAGR cost (pts) | worst month % | MaxDD % (descriptive) | rule met |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| range bid (inside V7ns) | 85 | 1% | 156 -> 0 | 100% (460 blocked placements) | -498.50 -> 0.00 | -6.618 -> -5.462 | 17.5% | <0.0002 | <0.0002 | 87.31 -> 85.41 | 1.895 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
|  | 85 | 2% | 156 -> 0 | 100% (460 blocked placements) | -498.50 -> 0.00 | -6.618 -> -5.462 | 17.5% | <0.0002 | <0.0002 | 87.31 -> 85.41 | 1.895 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
|  | 250 | 1% | 156 -> 0 | 100% (460 blocked placements) | -1,468.28 -> 0.00 | -6.619 -> -5.463 | 17.5% | <0.0002 | <0.0002 | 87.32 -> 85.45 | 1.867 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
|  | 250 | 2% | 156 -> 0 | 100% (460 blocked placements) | -1,468.28 -> 0.00 | -6.619 -> -5.463 | 17.5% | <0.0002 | <0.0002 | 87.32 -> 85.45 | 1.867 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
|  | 1000 | 1% | 156 -> 0 | 100% (460 blocked placements) | -5,857.05 -> 0.00 | -6.619 -> -5.463 | 17.5% | <0.0002 | <0.0002 | 87.26 -> 85.59 | 1.673 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
|  | 1000 | 2% | 156 -> 0 | 100% (460 blocked placements) | -5,857.05 -> 0.00 | -6.619 -> -5.463 | 17.5% | <0.0002 | <0.0002 | 87.26 -> 85.59 | 1.673 | -22.7 (2020-03) -> -19.3 (2021-05) | -65.5 -> -49.0 | no |
| harvest ladder (live N) | 85 | 1% | 280 -> 100 | 64% (340 blocked days) | 174.80 -> 70.43 | -6.001 -> -5.988 | 0.2% | 0.4256 | 1.0000 | 74.93 -> 74.85 | 0.083 | -20.5 (2020-03) -> -21.7 (2020-03) | -61.7 -> -63.7 | no |
|  | 85 | 2% | 280 -> 256 | 9% (250 blocked days) | 174.80 -> 167.42 | -6.001 -> -5.983 | 0.3% | 0.3424 | 1.0000 | 74.93 -> 74.93 | 0.006 | -20.5 (2020-03) -> -20.7 (2020-03) | -61.7 -> -62.0 | no |
|  | 250 | 1% | 373 -> 373 | 0% (0 blocked days) | 228.70 -> 228.70 | -5.916 -> -5.916 | 0.0% | 1.0000 | 1.0000 | 74.82 -> 74.82 | 0.000 | -21.1 (2020-03) -> -21.1 (2020-03) | -62.7 -> -62.7 | no |
|  | 250 | 2% | 373 -> 373 | 0% (0 blocked days) | 228.70 -> 228.70 | -5.916 -> -5.916 | 0.0% | 1.0000 | 1.0000 | 74.82 -> 74.82 | 0.000 | -21.1 (2020-03) -> -21.1 (2020-03) | -62.7 -> -62.7 | no |
|  | 1000 | 1% | 685 -> 685 | 0% (0 blocked days) | 2,617.93 -> 2,617.93 | -5.999 -> -5.999 | 0.0% | 1.0000 | 1.0000 | 74.86 -> 74.86 | 0.000 | -22.2 (2020-03) -> -22.2 (2020-03) | -63.6 -> -63.6 | no |
|  | 1000 | 2% | 685 -> 685 | 0% (0 blocked days) | 2,617.93 -> 2,617.93 | -5.999 -> -5.999 | 0.0% | 1.0000 | 1.0000 | 74.86 -> 74.86 | 0.000 | -22.2 (2020-03) -> -22.2 (2020-03) | -63.6 -> -63.6 | no |
| crash-buy (-4%/60 min, +1% or 240 min) | 85 | 1% | 779 -> 317 | 59% (227 blocked days) | 977.56 -> 202.05 | -5.246 -> -5.881 | -12.1% | 1.0000 | 1.0000 | 75.56 -> 74.95 | 0.608 | -22.6 (2020-03) -> -21.2 (2020-03) | -57.4 -> -62.8 | no |
|  | 85 | 2% | 779 -> 471 | 40% (155 blocked days) | 977.56 -> 364.28 | -5.246 -> -5.757 | -9.7% | 1.0000 | 1.0000 | 75.56 -> 75.08 | 0.479 | -22.6 (2020-03) -> -20.3 (2020-03) | -57.4 -> -61.1 | no |
|  | 250 | 1% | 779 -> 314 | 60% (224 blocked days) | 2,923.45 -> 603.66 | -5.238 -> -5.884 | -12.3% | 1.0000 | 1.0000 | 75.54 -> 74.92 | 0.619 | -22.6 (2020-03) -> -21.2 (2020-03) | -57.4 -> -62.8 | no |
|  | 250 | 2% | 779 -> 452 | 42% (168 blocked days) | 2,923.45 -> 1,123.46 | -5.238 -> -5.747 | -9.7% | 1.0000 | 1.0000 | 75.54 -> 75.06 | 0.478 | -22.6 (2020-03) -> -20.3 (2020-03) | -57.4 -> -61.0 | no |
|  | 1000 | 1% | 779 -> 313 | 60% (224 blocked days) | 11,771.42 -> 2,396.79 | -5.231 -> -5.885 | -12.5% | 1.0000 | 1.0000 | 75.47 -> 74.85 | 0.627 | -22.6 (2020-03) -> -21.2 (2020-03) | -57.3 -> -62.9 | no |
|  | 1000 | 2% | 779 -> 461 | 41% (158 blocked days) | 11,771.42 -> 4,375.24 | -5.231 -> -5.756 | -10.0% | 1.0000 | 1.0000 | 75.47 -> 74.98 | 0.493 | -22.6 (2020-03) -> -20.3 (2020-03) | -57.3 -> -61.2 | no |
| no-stop ladder (EMA-1440, g 2%, K 5) | 85 | 1% | 0 -> 0 | n/a (no entries) (0 blocked days) | 0.00 -> 0.00 | -5.971 -> -5.971 | 0.0% | 1.0000 | 1.0000 | 74.79 -> 74.79 | 0.000 | -21.7 (2020-03) -> -21.7 (2020-03) | -63.8 -> -63.8 | no |
|  | 85 | 2% | 0 -> 0 | n/a (no entries) (0 blocked days) | 0.00 -> 0.00 | -5.971 -> -5.971 | 0.0% | 1.0000 | 1.0000 | 74.79 -> 74.79 | 0.000 | -21.7 (2020-03) -> -21.7 (2020-03) | -63.8 -> -63.8 | no |
|  | 250 | 1% | 891 -> 748 | 16% (122 blocked days) | 397.20 -> 326.05 | -5.804 -> -5.851 | -0.8% | 0.8374 | 1.0000 | 74.87 -> 74.85 | 0.019 | -20.4 (2020-03) -> -20.9 (2020-03) | -61.4 -> -62.3 | no |
|  | 250 | 2% | 891 -> 877 | 2% (20 blocked days) | 397.20 -> 390.22 | -5.804 -> -5.821 | -0.3% | 0.9994 | 1.0000 | 74.87 -> 74.87 | 0.002 | -20.4 (2020-03) -> -20.4 (2020-03) | -61.4 -> -61.5 | no |
|  | 1000 | 1% | 896 -> 753 | 16% (122 blocked days) | 1,694.06 -> 1,408.40 | -5.799 -> -5.845 | -0.8% | 0.8380 | 1.0000 | 74.80 -> 74.78 | 0.019 | -20.3 (2020-03) -> -20.8 (2020-03) | -61.3 -> -62.2 | no |
|  | 1000 | 2% | 896 -> 878 | 2% (25 blocked days) | 1,694.06 -> 1,658.08 | -5.799 -> -5.809 | -0.2% | 0.6778 | 1.0000 | 74.80 -> 74.80 | 0.002 | -20.3 (2020-03) -> -20.4 (2020-03) | -61.3 -> -61.4 | no |

**Decision (as written):** the rule is met in no sleeve x size cell: no money rule is proposed from D11.3.

## D11.4 tricks_lore-H11V: lot-rounding buffer for the single-instrument core

Design (D-D11-5): the V7ns core track alone (share 0) on the frozen targets and decision bars, 2014-01-01..2025-12-08, lot 0.00026 BTC, CEX.IO's minimum max(10 USD, 1 lot) at every size. TE = RMS of the daily return difference against the unrounded core (U) at the same cost level. p = the TOST equivalence p of |dCAGR| < 0.3 point (paired stationary bootstrap), the largest over the cost levels the arm's pass names, Holm over the 5 arms per size; the one-sided non-inferiority reading (dCAGR > -0.3) is printed beside and decides nothing.

**85 USD.**

| cost | arm | TE (%/yr) | CAGR % | dCAGR vs U (pts) | dCAGR 90% CI | p TOST / p NI | orders/yr | turnover/yr | mean |exp - target| (pts) | MaxDD % | TE gain vs (b): mean d (x1e-6; p) |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | unrounded (target every decision) | 0 (reference) | 68.50 |  |  |  | 218.4 | 7.20 | 0.35 | -60.6 |  |  |
| cex0 | (b) trade when |gap| >= 1 lot (today's rule) | 1.638 | 67.64 | -0.865 | -1.73..-0.13 | 0.8808 / 0.8808 | 98.4 | 7.17 | 0.77 | -60.5 |  |  |
| cex0 | (a) nearest lot of the target | 1.639 | 67.61 | -0.890 | -1.78..-0.15 | 0.8832 / 0.8832 | 100.7 | 7.17 | 0.79 | -60.5 | -0.001 (p 0.9626) |  |
| cex0 | (c) 0.5-lot buffer | 1.361 | 68.42 | -0.079 | -0.92..0.75 | 0.3232 / 0.3232 | 120.1 | 7.20 | 0.72 | -58.3 | 0.228 (p 0.0866) |  |
| cex0 | (d) partial adjustment 1/3 a day | 7.246 | 60.89 | -7.607 | -14.03..-2.51 | 0.9660 / 0.9660 | 153.3 | 6.41 | 6.07 | -55.3 | -13.649 (p 1.0000) |  |
| cex0 | (e) no-trade band 2% of equity | 1.674 | 67.60 | -0.899 | -1.76..-0.12 | 0.8860 / 0.8860 | 27.3 | 6.59 | 0.88 | -60.5 | -0.033 (p 0.9988) |  |
| cex0 | (e) no-trade band 5% of equity | 1.918 | 68.27 | -0.228 | -1.53..1.08 | 0.4624 / 0.4624 | 16.5 | 6.34 | 1.09 | -60.5 | -0.273 (p 0.9950) |  |
| cex25 | unrounded (target every decision) | 0 (reference) | 65.60 |  |  |  | 218.4 | 7.21 | 0.35 | -61.2 |  |  |
| cex25 | (b) trade when |gap| >= 1 lot (today's rule) | 1.632 | 65.05 | -0.556 | -1.59..0.37 | 0.6742 / 0.6742 | 95.5 | 7.17 | 0.77 | -60.9 |  |  |
| cex25 | (a) nearest lot of the target | 1.631 | 64.98 | -0.627 | -1.67..0.29 | 0.7178 / 0.7178 | 98.9 | 7.18 | 0.79 | -61.0 | 0.000 (p 0.4420) |  |
| cex25 | (c) 0.5-lot buffer | 1.371 | 65.18 | -0.424 | -1.12..0.21 | 0.6384 / 0.6384 | 117.0 | 7.20 | 0.72 | -59.9 | 0.215 (p 0.0840) |  |
| cex25 | (d) partial adjustment 1/3 a day | 7.163 | 58.98 | -6.625 | -12.76..-1.68 | 0.9538 / 0.9538 | 150.7 | 6.41 | 6.06 | -55.5 | -13.328 (p 1.0000) |  |
| cex25 | (e) no-trade band 2% of equity | 1.668 | 65.16 | -0.449 | -1.52..0.51 | 0.6034 / 0.6034 | 27.3 | 6.60 | 0.88 | -60.9 | -0.033 (p 0.9990) |  |
| cex25 | (e) no-trade band 5% of equity | 1.913 | 65.93 | 0.324 | -0.96..1.66 | 0.5146 / 0.2152 | 16.5 | 6.35 | 1.09 | -60.9 | -0.273 (p 0.9950) |  |

| arm | p (TOST, max over its costs) | Holm p (5 arms) | p NI | Holm p NI | point conditions | eligible | eligible (NI reading, decides nothing) |
|---|---|---|---|---|---|---|---|
| (a) nearest lot of the target | 0.8832 | 1.0000 | 0.8832 | 1.0000 | cex0: within no, NI no, orders <= (b) no | no | no |
| (c) 0.5-lot buffer | 0.3232 | 1.0000 | 0.3232 | 1.0000 | cex0: within yes, NI yes, orders <= (b) no | no | no |
| (d) partial adjustment 1/3 a day | 0.9660 | 1.0000 | 0.9660 | 1.0000 | cex0: within no, NI no, orders <= (b) no; cex25: within no, NI no, orders <= (b) no | no | no |
| (e) no-trade band 2% of equity | 0.8860 | 1.0000 | 0.8860 | 1.0000 | cex0: within no, NI no, orders <= (b) yes; cex25: within no, NI no, orders <= (b) yes | no | no |
| (e) no-trade band 5% of equity | 0.5146 | 1.0000 | 0.4624 | 1.0000 | cex0: within yes, NI yes, orders <= (b) yes; cex25: within no, NI yes, orders <= (b) yes | no | no |

(b) within 0.3 point of U at cex0: no. **Shadow default at 85 USD: (b) stays (today's rule)** (by default: no arm is eligible and (b) itself is not within 0.3 point of U at cex0, so no arm qualifies). Under the non-inferiority reading (decides nothing) the choice would be: (b) stays.

**250 USD.**

| cost | arm | TE (%/yr) | CAGR % | dCAGR vs U (pts) | dCAGR 90% CI | p TOST / p NI | orders/yr | turnover/yr | mean |exp - target| (pts) | MaxDD % | TE gain vs (b): mean d (x1e-6; p) |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | unrounded (target every decision) | 0 (reference) | 68.50 |  |  |  | 218.4 | 7.20 | 0.35 | -60.6 |  |  |
| cex0 | (b) trade when |gap| >= 1 lot (today's rule) | 0.657 | 69.54 | 1.035 | 0.28..1.97 | 0.9084 / 0.0154 | 128.8 | 7.19 | 0.52 | -58.4 |  |  |
| cex0 | (a) nearest lot of the target | 0.657 | 69.52 | 1.016 | 0.27..1.95 | 0.9054 / 0.0158 | 130.5 | 7.19 | 0.53 | -58.4 | -0.000 (p 0.8214) |  |
| cex0 | (c) 0.5-lot buffer | 0.501 | 68.71 | 0.213 | -0.04..0.51 | 0.2974 / 0.0062 | 144.3 | 7.20 | 0.51 | -60.3 | 0.050 (p 0.0380) |  |
| cex0 | (d) partial adjustment 1/3 a day | 5.649 | 62.21 | -6.288 | -11.46..-2.16 | 0.9702 / 0.9702 | 195.6 | 6.43 | 3.88 | -57.8 | -8.625 (p 1.0000) |  |
| cex0 | (e) no-trade band 2% of equity | 0.752 | 69.45 | 0.954 | 0.15..1.96 | 0.8822 / 0.0260 | 30.0 | 6.60 | 0.64 | -58.4 | -0.037 (p 0.9994) |  |
| cex0 | (e) no-trade band 5% of equity | 1.240 | 69.39 | 0.889 | -0.23..2.13 | 0.8006 / 0.0554 | 17.3 | 6.34 | 0.87 | -59.4 | -0.303 (p 0.9962) |  |
| cex25 | unrounded (target every decision) | 0 (reference) | 65.60 |  |  |  | 218.4 | 7.21 | 0.35 | -61.2 |  |  |
| cex25 | (b) trade when |gap| >= 1 lot (today's rule) | 0.658 | 66.73 | 1.126 | 0.38..2.05 | 0.9252 / 0.0134 | 126.9 | 7.20 | 0.53 | -58.9 |  |  |
| cex25 | (a) nearest lot of the target | 0.658 | 66.75 | 1.141 | 0.39..2.07 | 0.9304 / 0.0126 | 127.4 | 7.20 | 0.53 | -58.9 | 0.000 (p 0.3444) |  |
| cex25 | (c) 0.5-lot buffer | 0.504 | 65.73 | 0.125 | -0.05..0.33 | 0.0498 / 0.0022 | 143.8 | 7.21 | 0.51 | -61.0 | 0.049 (p 0.0372) |  |
| cex25 | (d) partial adjustment 1/3 a day | 5.603 | 59.99 | -5.614 | -10.58..-1.59 | 0.9612 / 0.9612 | 194.4 | 6.43 | 3.86 | -58.3 | -8.482 (p 1.0000) |  |
| cex25 | (e) no-trade band 2% of equity | 0.753 | 66.85 | 1.244 | 0.45..2.25 | 0.9400 / 0.0110 | 29.9 | 6.60 | 0.65 | -58.9 | -0.037 (p 0.9994) |  |
| cex25 | (e) no-trade band 5% of equity | 1.239 | 66.92 | 1.319 | 0.21..2.58 | 0.9170 / 0.0194 | 17.3 | 6.35 | 0.87 | -59.9 | -0.302 (p 0.9964) |  |

| arm | p (TOST, max over its costs) | Holm p (5 arms) | p NI | Holm p NI | point conditions | eligible | eligible (NI reading, decides nothing) |
|---|---|---|---|---|---|---|---|
| (a) nearest lot of the target | 0.9054 | 1.0000 | 0.0158 | 0.0632 | cex0: within no, NI yes, orders <= (b) no | no | no |
| (c) 0.5-lot buffer | 0.2974 | 1.0000 | 0.0062 | 0.0310 | cex0: within yes, NI yes, orders <= (b) no | no | no |
| (d) partial adjustment 1/3 a day | 0.9702 | 1.0000 | 0.9702 | 0.9702 | cex0: within no, NI no, orders <= (b) no; cex25: within no, NI no, orders <= (b) no | no | no |
| (e) no-trade band 2% of equity | 0.9400 | 1.0000 | 0.0260 | 0.0780 | cex0: within no, NI yes, orders <= (b) yes; cex25: within no, NI yes, orders <= (b) yes | no | no |
| (e) no-trade band 5% of equity | 0.9170 | 1.0000 | 0.0554 | 0.1108 | cex0: within no, NI yes, orders <= (b) yes; cex25: within no, NI yes, orders <= (b) yes | no | no |

(b) within 0.3 point of U at cex0: no. **Shadow default at 250 USD: (b) stays (today's rule)** (by default: no arm is eligible and (b) itself is not within 0.3 point of U at cex0, so no arm qualifies). Under the non-inferiority reading (decides nothing) the choice would be: (b) stays.

**1000 USD.**

| cost | arm | TE (%/yr) | CAGR % | dCAGR vs U (pts) | dCAGR 90% CI | p TOST / p NI | orders/yr | turnover/yr | mean |exp - target| (pts) | MaxDD % | TE gain vs (b): mean d (x1e-6; p) |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | unrounded (target every decision) | 0 (reference) | 68.50 |  |  |  | 218.4 | 7.20 | 0.35 | -60.6 |  |  |
| cex0 | (b) trade when |gap| >= 1 lot (today's rule) | 0.140 | 68.61 | 0.105 | -0.00..0.23 | 0.0014 / <0.0002 | 156.1 | 7.20 | 0.39 | -60.4 |  |  |
| cex0 | (a) nearest lot of the target | 0.138 | 68.61 | 0.105 | 0.00..0.22 | 0.0002 / <0.0002 | 156.2 | 7.20 | 0.39 | -60.4 | 0.000 (p 0.1678) |  |
| cex0 | (c) 0.5-lot buffer | 0.085 | 68.48 | -0.016 | -0.08..0.05 | <0.0002 / <0.0002 | 173.1 | 7.20 | 0.37 | -60.6 | 0.003 (p 0.0044) |  |
| cex0 | (d) partial adjustment 1/3 a day | 5.571 | 61.92 | -6.580 | -11.62..-2.55 | 0.9772 / 0.9772 | 233.4 | 6.43 | 3.47 | -59.5 | -8.497 (p 1.0000) |  |
| cex0 | (e) no-trade band 2% of equity | 0.442 | 68.62 | 0.124 | -0.21..0.48 | 0.1982 / 0.0292 | 32.7 | 6.60 | 0.54 | -60.4 | -0.048 (p 1.0000) |  |
| cex0 | (e) no-trade band 5% of equity | 1.177 | 69.19 | 0.687 | -0.31..1.80 | 0.7348 / 0.0702 | 17.6 | 6.34 | 0.86 | -59.8 | -0.374 (p 0.9988) |  |
| cex25 | unrounded (target every decision) | 0 (reference) | 65.60 |  |  |  | 218.4 | 7.21 | 0.35 | -61.2 |  |  |
| cex25 | (b) trade when |gap| >= 1 lot (today's rule) | 0.142 | 65.75 | 0.148 | 0.05..0.26 | 0.0044 / 0.0002 | 155.4 | 7.21 | 0.39 | -61.0 |  |  |
| cex25 | (a) nearest lot of the target | 0.142 | 65.75 | 0.144 | 0.04..0.26 | 0.0034 / 0.0002 | 155.5 | 7.21 | 0.39 | -61.0 | -0.000 (p 0.8330) |  |
| cex25 | (c) 0.5-lot buffer | 0.088 | 65.62 | 0.013 | -0.05..0.09 | <0.0002 / <0.0002 | 173.1 | 7.21 | 0.37 | -61.2 | 0.003 (p 0.0066) |  |
| cex25 | (d) partial adjustment 1/3 a day | 5.530 | 59.58 | -6.023 | -10.90..-2.07 | 0.9702 / 0.9702 | 231.7 | 6.43 | 3.48 | -59.9 | -8.374 (p 1.0000) |  |
| cex25 | (e) no-trade band 2% of equity | 0.440 | 65.99 | 0.383 | 0.06..0.76 | 0.6688 / 0.0030 | 32.7 | 6.60 | 0.54 | -61.0 | -0.048 (p 1.0000) |  |
| cex25 | (e) no-trade band 5% of equity | 1.177 | 66.72 | 1.118 | 0.14..2.26 | 0.8922 / 0.0210 | 17.6 | 6.35 | 0.86 | -60.3 | -0.374 (p 0.9990) |  |

| arm | p (TOST, max over its costs) | Holm p (5 arms) | p NI | Holm p NI | point conditions | eligible | eligible (NI reading, decides nothing) |
|---|---|---|---|---|---|---|---|
| (a) nearest lot of the target | 0.0002 | 0.0008 | <0.0002 | <0.0002 | cex0: within yes, NI yes, orders <= (b) no | no | no |
| (c) 0.5-lot buffer | <0.0002 | <0.0002 | <0.0002 | <0.0002 | cex0: within yes, NI yes, orders <= (b) no | no | no |
| (d) partial adjustment 1/3 a day | 0.9772 | 1.0000 | 0.9772 | 0.9772 | cex0: within no, NI no, orders <= (b) no; cex25: within no, NI no, orders <= (b) no | no | no |
| (e) no-trade band 2% of equity | 0.6688 | 1.0000 | 0.0292 | 0.0876 | cex0: within yes, NI yes, orders <= (b) yes; cex25: within no, NI yes, orders <= (b) yes | no | no |
| (e) no-trade band 5% of equity | 0.8922 | 1.0000 | 0.0702 | 0.1404 | cex0: within no, NI yes, orders <= (b) yes; cex25: within no, NI yes, orders <= (b) yes | no | no |

(b) within 0.3 point of U at cex0: yes. **Shadow default at 1000 USD: (b) stays (today's rule)** (no arm is eligible; (b) is within 0.3 point of U at cex0 and is the only candidate). Under the non-inferiority reading (decides nothing) the choice would be: (b) stays.

**Cross-family Holm on proposals (2.8 (i)), complete with D11.4.** The list after L.11 has 18 arms: B7.5-1h and B7.5-4h (their F-DIST family-adjusted p, the largest over S1 and S2, out/B7/B7.json), D1.1's 11 cells (their within-entry Holm p, out/D1/D1.json) and D11.4's 5 arms (the largest of each arm's Holm-adjusted p over the three sizes). Program FDR (D6.4) 0.000, FWER 0.000.

| arm | own p | Holm over 18 | met at 5% | Holm over 18 (NI reading for D11.4; decides nothing) |
|---|---|---|---|---|
| B7.5-1h | 0.1502 | 1.0000 | no | 1.0000 |
| B7.5-4h | 0.0224 | 0.4023 | no | 0.4023 |
| D1.1-b | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c20 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c40 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'5-10 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'5-20 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'10-10 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'10-20 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'15-10 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-c'15-20 | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-d | 1.0000 | 1.0000 | no | 1.0000 |
| D1.1-e | 1.0000 | 1.0000 | no | 1.0000 |
| D11.4-a | 1.0000 | 1.0000 | no | 1.0000 |
| D11.4-c | 1.0000 | 1.0000 | no | 1.0000 |
| D11.4-d | 1.0000 | 1.0000 | no | 1.0000 |
| D11.4-e2 | 1.0000 | 1.0000 | no | 1.0000 |
| D11.4-e5 | 1.0000 | 1.0000 | no | 1.0000 |

Met: none. Every proposal of this PREREG that rests on these arms needs this to hold (2.8 (i)); B7.5-4h's cross-family status, 'pending D1, D11' in RESULTS_B7, is now not met; RESULTS_B7.md's cross-family column and its two 'pending' sentences were updated in fix round 1 (D-D11-14).

## D11.5 books_systematic-H6V: cost speed limit for the intraday sleeves

Design (D-D11-6): cost SR a year = turnover x (half-spread + fee) / sigma, with the time-weighted CEX.IO half-spread of 2024-09-30..2025-12-08 = 0.918 bp (median 0.0054 bp, p90 4.002 bp, 626,115 minutes; B5.5 failed, so no model), turnover and sigma from the pre-cost run (half-spread 0, fee 0), the net SR from the sleeve rerun at that half-spread and fee with a 90% stationary-bootstrap CI. Eligible iff cost <= min(0.08, pre-cost SR / 3) and the CI's lower end > 0. Sleeves as D11.3 without the gate, 2016-01-01..2025-12-08; (R) = r(V7ns) - r(v7z).

| sleeve | USD | fee | entries | turnover/yr | sigma %/yr | pre-cost SR | cost SR/yr | limits 0.08 / SR/3 | limit | cost ok | net SR (90% CI) | CI > 0 | eligible | cost <= 0.13 ceiling | cost SR at 2 bp / p90 (decide nothing) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| range bid (inside V7ns) | 85 | 0% | 156 | 24.2 | 19.03 | 0.282 | 0.0117 | 0.08 / 0.0941 | 0.0800 | yes | 0.278 (-0.09..0.70) | no | no | yes | 0.0254 / 0.0509 | not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow |
|  |  | 0.25% |  |  |  |  | 0.3296 | 0.08 / 0.0941 | 0.0800 | no | -0.004 (-0.36..0.40) | no | no | no | 0.3433 / 0.3688 |  |
|  | 250 | 0% | 156 | 24.2 | 19.02 | 0.282 | 0.0117 | 0.08 / 0.0939 | 0.0800 | yes | 0.277 (-0.12..0.69) | no | no | yes | 0.0254 / 0.0509 | not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow |
|  |  | 0.25% |  |  |  |  | 0.3298 | 0.08 / 0.0939 | 0.0800 | no | -0.006 (-0.38..0.39) | no | no | no | 0.3436 / 0.3690 |  |
|  | 1000 | 0% | 156 | 24.2 | 19.00 | 0.276 | 0.0117 | 0.08 / 0.0921 | 0.0800 | yes | 0.272 (-0.11..0.68) | no | no | yes | 0.0255 / 0.0510 | not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow |
|  |  | 0.25% |  |  |  |  | 0.3302 | 0.08 / 0.0921 | 0.0800 | no | -0.013 (-0.37..0.39) | no | no | no | 0.3439 / 0.3694 |  |
| harvest ladder (live N) | 85 | 0% | 280 | 8.1 | 28.08 | 0.725 | 0.0026 | 0.08 / 0.2417 | 0.0800 | yes | 0.725 (0.25..1.23) | yes | yes | yes | 0.0057 / 0.0115 | eligible |
|  |  | 0.25% |  |  |  |  | 0.0744 | 0.08 / 0.2417 | 0.0800 | yes | 0.630 (0.15..1.13) | yes | yes | yes | 0.0775 / 0.0832 |  |
|  | 250 | 0% | 373 | 5.3 | 16.02 | 0.733 | 0.0030 | 0.08 / 0.2444 | 0.0800 | yes | 0.733 (0.26..1.22) | yes | yes | yes | 0.0066 / 0.0133 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 0.0860 | 0.08 / 0.2444 | 0.0800 | no | 0.645 (0.18..1.13) | yes | no | yes | 0.0896 / 0.0962 |  |
|  | 1000 | 0% | 685 | 7.0 | 30.86 | 0.754 | 0.0021 | 0.08 / 0.2512 | 0.0800 | yes | 0.754 (0.25..1.30) | yes | yes | yes | 0.0045 / 0.0091 | eligible |
|  |  | 0.25% |  |  |  |  | 0.0587 | 0.08 / 0.2512 | 0.0800 | yes | 0.701 (0.20..1.24) | yes | yes | yes | 0.0611 / 0.0656 |  |
| crash-buy (-4%/60 min, +1% or 240 min) | 85 | 0% | 787 | 91.3 | 18.89 | 1.860 | 0.0444 | 0.08 / 0.6201 | 0.0800 | yes | 1.816 (1.11..2.58) | yes | yes | yes | 0.0967 / 0.1935 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 1.2529 | 0.08 / 0.6201 | 0.0800 | no | -0.387 (-0.83..0.16) | no | no | no | 1.3052 / 1.4020 |  |
|  | 250 | 0% | 787 | 91.5 | 18.97 | 1.863 | 0.0443 | 0.08 / 0.6210 | 0.0800 | yes | 1.820 (1.09..2.59) | yes | yes | yes | 0.0965 / 0.1930 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 1.2502 | 0.08 / 0.6210 | 0.0800 | no | -0.342 (-0.80..0.25) | no | no | no | 1.3024 / 1.3990 |  |
|  | 1000 | 0% | 787 | 91.6 | 19.00 | 1.864 | 0.0443 | 0.08 / 0.6214 | 0.0800 | yes | 1.820 (1.10..2.56) | yes | yes | yes | 0.0964 / 0.1929 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 1.2491 | 0.08 / 0.6214 | 0.0800 | no | -0.329 (-0.77..0.23) | no | no | no | 1.3012 / 1.3977 |  |
| no-stop ladder (EMA-1440, g 2%, K 5) | 85 | 0% | 0 | 0.0 | 0.00 | n/a | n/a | 0.08 / n/a | n/a | no | n/a (n/a..n/a) | no | no | no | n/a / n/a | not testable at this size (the 8.5 USD lot is below the minimum on every day; registered 'failed' is mechanical) |
|  |  | 0.25% |  |  |  |  | n/a | 0.08 / n/a | n/a | no | n/a (n/a..n/a) | no | no | no | n/a / n/a |  |
|  | 250 | 0% | 891 | 10.8 | 10.50 | 1.423 | 0.0094 | 0.08 / 0.4744 | 0.0800 | yes | 1.423 (0.91..1.99) | yes | yes | yes | 0.0205 / 0.0410 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 0.2658 | 0.08 / 0.4744 | 0.0800 | no | 1.092 (0.61..1.61) | yes | no | no | 0.2769 / 0.2974 |  |
|  | 1000 | 0% | 896 | 11.3 | 10.92 | 1.417 | 0.0095 | 0.08 / 0.4725 | 0.0800 | yes | 1.417 (0.91..1.98) | yes | yes | yes | 0.0207 / 0.0414 | eligible only while the fee is 0% |
|  |  | 0.25% |  |  |  |  | 0.2684 | 0.08 / 0.4725 | 0.0800 | no | 1.076 (0.59..1.60) | yes | no | no | 0.2796 / 0.3003 |  |

**Decision (as written):** sleeves not eligible at the measured 0% fee are proposed for shadow in the V0.11 configuration (an owner decision, 2.12): R@85, R@250, R@1000; LD@85: not testable at this size (the ladder's lot is below the minimum on every day, so it never trades; its registered 'failed' is mechanical, not a cost result, D-D11-14). A sleeve eligible at 0% but not at 0.25% is flagged "eligible only while the fee is 0%" (the fee watchdog's concern).

**What drives the range bid's verdict (fix round 1, D-D11-11).** The range bid passes the cost limit at 0% (cost 0.0117 SR a year against 0.08) and fails only because its net-SR CI includes 0 (-0.09..0.70 at 85 USD; the same at 250 and 1,000 USD). It is part of V7ns (2.5: share 1, the live default), so "proposed for shadow" means running V7ns without it, which the existing v7z (share 0) and v7q (share 0.25) shadow families already do (2.5, research V0.06 test 4): the proposal adds no new shadow family. It rests on D-D11-6's pre-run reading that the range bid is one of the note's "5-minute sleeves" (books_systematic.md names "range harvest, volatility").

**Harvest net series and the half-spread (fix round 1, D-D11-12).** The harvest kernel has no half-spread input (it fills at its limit prices), so the H "net" rerun applies the fee but not the half-spread: at 0% the net series equals the pre-cost series (pre-cost SR = net SR in every H cell: yes). The cost line does charge the half-spread (0.0026 SR a year at 85 USD, 0.0030 SR a year at 250 USD, 0.0021 SR a year at 1000 USD), so the cost verdict is right. The net-SR CI's lower end minus that analytic spread cost stays > 0 everywhere: 85 USD 0% 0.247, 0.25% 0.146; 250 USD 0% 0.262, 0.25% 0.179; 1000 USD 0% 0.247, 0.25% 0.195 (CI condition unchanged in every cell: yes). No verdict changes.

## D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional)

Not run. PREREG: "Runs only if B4.3 (the blend) passes." B4.3 failed (blend-family PBO 0.643 >= 0.25; out/B4/RESULTS_B4.md), so there is no continuous blend target. The trial was registered and archived with that reason (the convention of B3.2-Mstar). sizing_risk_drawdown-H5 (merged) is not run either.

## Post-run notes (descriptive; decide nothing)

Written after the registered run by b_D11_post.py (registered as infrastructure, key 2d6189f046664199; the same checks were first run once under a throw-away register while verifying the numbers). Nothing below changes a verdict or was used to choose anything.

- **D11.2, why the 85 and 1,000 USD rows coincide.** Batch L's V7ns benchmarks at 85 and 1,000 USD have the same daily returns over 2017-08-17..2025-12-08 (max abs difference 5.6e-16): by August 2017 the 85 USD account is large enough that the minimum order never binds, so both sizes trade the same path. Days with a different target, by year (blend vs Bitstamp): 2017 2/137, 2018 44/365, 2019 42/365, 2020 35/366, 2021 66/365, 2022 15/365, 2023 28/365, 2024 43/366, 2025 11/365, 2026 38/334 (2017 from 08-17; 2025-12-09 on is the kill window). The differences are spread over every year, not one data event; on those days the targets differ by 0.40 on average (a quarter or half step).
- **D11.3 (R), the range bid's sleeve P&L.** The column is the realized round-trip P&L in USD of the range bid's trades (ledger prices, before the 2 bp sell slippage). At 85 USD without the gate: 156 round trips, 57.7% winners, mean trip return 0.54%, compounded factor of the trip returns 1.622, but the USD sum is -499 because the account is largest at the end: by year 2016 1, 2017 119, 2018 -163, 2019 -134, 2020 -35, 2021 662, 2022 2,262, 2023 710, 2024 3,101, 2025 -7,022. So the USD sum and the account CAGR effect (V7ns above the fully gated account, which is v7z) have opposite signs; both are as computed.
- **D11.3 / D11.5 (LD) at 85 USD.** The ladder's lot is 1/5 of the 42.5 USD sleeve = 8.5 USD, below CEX.IO's minimum on every day of the window (minimum 10..32.4 USD; 0 of 3630 days with lot >= minimum), so the ladder never trades at 85 USD. Its D11.5 'not eligible' at 85 USD means 'cannot run at this size', not a cost failure.
- **D11.5 (R), what drives the verdict.** The range bid passes the cost limit at 0% (cost 0.012 SR a year against 0.08) but its net SR CI includes 0 at every size, so it is not eligible. Including the range bid among the "5-minute sleeves" is this batch's pre-run reading (D-D11-6: it trades on 5-minute bars inside the frozen engine); the range bid is also part of the V7ns benchmark (2.5, share 1, the live default), so its "proposed for shadow" is an owner decision that rests on that reading.
- **D11.1, loss reading.** The PREREG loss (the reference move after the fill until the return) has a small mean because most of the cost of a stale fill is the immediate gap between the fill price and the reference, which the markout column includes; under both readings the 20-minute GTD cuts the expected loss by far less than 50% on the pre-S3 outages.

## Consequences (2.12)

- D11.1: no proposal; the 2 h GTD stays. The result is inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution): it does not show that a 20-minute GTD fails to help; a later PREREG needs the bot's measured outage-length distribution (D-D11-10).
- D11.2: decisions differ: the blended feed is proposed as a shadow decision feed (owner approval and the 24-hour wait).
- D11.3: no money rule proposed.
- D11.4: shadow default 85 USD: (b) stays (today's rule), 250 USD: (b) stays (today's rule), 1000 USD: (b) stays (today's rule); an owner proposal only where the arm also meets the cross-family Holm (met: none).
- D11.5: proposed for shadow (owner decision): R@85, R@250, R@1000; for the range bid (R) the proposal comes from its net-SR CI including 0, not from cost (cost 0.0117 SR a year against the 0.08 limit), and it duplicates the existing v7z/v7q shadow families (V7ns without, or with a quarter-size, range bid), so it adds no new shadow family (D-D11-11); LD@85 is not testable at this size (no shadow proposal from it).
- Nothing here changes a live parameter: every consequence is a shadow default plus a written owner proposal, with the owner's approval and the 24-hour wait (2.12). No guard here delays an exposure-reducing order.

## Deviations and interpretations (2.14)

All choices below were fixed in b_D11.py's module docstring before the registered run (the full text is there); none was changed after the run.

```
COMMON (D-D11-1). Windows: decisions on data up to 2025-12-08 (2.3); S3 is read only where the entry names it (D11.1 quotes 2025-12-09..
  2026-12-08 with the post-2026-11-21 slice; D11.2's kill-only window 2025-12-09..2026-11-30), descriptive and kill-only; one vault_open
  trial is counted for the batch. Minimum order: CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) at every account size in D11.3
  and D11.4 (both entries are about the 0.00026 BTC lot at 85, 250 and 1,000 USD; at 1,000 USD 2.6's fixed 10 USD default would make the
  lot irrelevant, so the entries' own wording is followed, as D3's D-D3-6). Engine runs are cut at the window end (no later day computed).
D11.1 (D-D11-2). Quotes: CEX.IO best bid/ask minute OHLC (alt_day). Reference = B5's composite: per minute the median of the Bitstamp
  close, the Binance close USD-adjusted by the rolling median of the Binance/Bitstamp close ratio over the previous 60 minutes (>= 30) and
  the CEX.IO mid close, over the sources present. Outage starts: 1,000 minutes drawn uniformly (seed_of(1101)) among the minutes of
  2024-09-30..2025-12-08 whose next 1,440 minutes all have quotes and end by 2025-12-08 23:59 (2.3 rule 1); 1,000 more the same way in S3
  (2025-12-09..2026-12-08). Outage length D (the PREREG gives none): log-uniform on [10 min, 24 h] (rounded to whole minutes), drawn
  per outage with the same stream; fixed D of 30 min, 2 h and 8 h on the same starts are a sensitivity that decides nothing. At the start
  minute s the bot has just (re)placed a minimum-size buy at the bid open and a sell at the ask open of minute s (B5.2's join), each with
  GTD = s + T, T in {20 min, 2 h}; then the bot is down. An order can fill in minutes s+1 .. s+min(T, D) (it expires at T; the bot
  returns at the end of minute s + D and cancels it): the buy fills at the first minute whose CEX.IO ask low < its price, the sell when
  the bid high > its price (strict quote crossing, B5.2), at its own price. Loss (PREREG): the signed reference move after the fill until
  the bot returns, in bp of the order's price: buy (ref[k] - ref[s+D]) / p, sell (ref[s+D] - ref[k]) / p; 0 if not filled. Expected loss
  per outage = the mean over outages of the mean of the two orders' losses (bp of one order's notional; USD at the minimum size beside).
  Beside it (descriptive): the markout from the fill price (buy (p - ref[s+D]) / p), P(loss > 20 bp) (the source note's metric) and an
  outage bootstrap CI of the reduction. Extra actions an hour: normal running on the same pre-S3 starts (both sides, 240 minutes or until
  filled): the V0.10 chase (join at the touch; reprice when the order is >= I minutes old and no longer at the best, I = 15, 60 after 6
  reprices; a reprice = cancel + place = 2 actions) with GTD T: an order still resting at age T expires and is re-placed at the best (1
  action, age reset, not a reprice). Extra actions an hour = (actions with T = 20 min - actions with T = 2 h) / resting hours with T = 20
  min. The proposal's GTD = I + 5 (20, then 65 min) is reported beside. Decision (as written): met if the expected loss at T = 2 h is > 0,
  T = 20 min cuts it by >= 50%, and the extra actions are <= 3 an hour; S3 is reported (a rule that fails in S3 blocks the proposal until
  reviewed, section 14).
D11.2 (D-D11-3). Blended minutes on Bitstamp's minute grid: OHLC = the mean (the median of two) of Bitstamp and Binance USD-adjusted as in
  D11.1 (each of O, H, L, C divided by the same ratio), where both exist; Bitstamp alone elsewhere (before 2017-08-17, after 2026-11-30,
  Binance gaps, ratio warm-up); volume = Bitstamp's (the venue the backtest trades). The frozen pipeline V.build (as lib_engine
  .build_inputs, M.load patched) on the blend gives E0_blend; the engine runs V7ns with E0 replaced by E0_blend and everything else
  (execution prices, features, volumes) Bitstamp's (lib_engine.reduced_inputs' convention: Prep on the new E0 and trips replayed at the
  cost level). The same pipeline with the Binance weight 0 must reproduce batch L's E0 exactly (neutral check). Window for the rule:
  2017-08-17..2025-12-08; kill-only 2025-12-09..2026-11-30. Target = the engine's recorded daily target (days.target, the 5-day confirmed
  level in force at the decision); share of days with a different target; flip rate = target changes a year per feed and the share of
  change days that are not common to both; Delta CAGR and Delta Sharpe (blend - Bitstamp) of the daily returns in the window, at 85 USD
  cex0 (primary) and 1,000 USD cex0 (reported); paired stationary-bootstrap 90% CI of Delta CAGR beside (decides nothing). Decision as
  written: different-target share < 2% and |Delta CAGR| < 1 point -> the single-venue feed is acceptable; else the blended feed is
  proposed (shadow decision feed, owner approval and the 24-hour wait, 2.12). Kill window: the same two conditions; a violation is
  reported as a kill of "acceptable" (it cannot make the blend pass).
D11.3 (D-D11-4). Sleeves replayed (the V0.10 sleeve set the earlier batches replay; all are no-stop sleeves, so the worst case is the
  -20% gap): (R) the range bid inside V7ns at capital C (engine, share 1); (H) the live harvest ladder (B4.2's kernel: live lot count
  N = min(20, floor(W / (minimum x 1.02))), k, m, widen from the frozen harvest walk at the fee, the frozen meta_gate) and (CB) the L.6
  crash-buy (-4% in 60 minutes, exit +1% or after 240 minutes; all-in per trade, B4.2's crash-buy shadow) and (LD) the L.6 no-stop ladder
  (EMA-1440, g 2%, K 5; lot = 1/5 of the starting budget), each as a sleeve of C/2 USD beside a V7ns core of C/2 (B4.2's account, from
  2016-01-01); C in {85, 250, 1,000} USD, cex0 (fills as the lib kernels: 2 bp half-spread, 1 bp trade-through; maker fee 0). Every
  sleeve order is rounded down to whole lots of 0.00026 BTC at its price and needs the minimum (else skipped), with and without the gate
  (the benchmark is the same replay without the gate). Gate (k in {1%, 2%}): an order is blocked if 0.20 x its notional > k x the
  account equity at that moment ((R): the engine's cash + BTC at the bar; (H, CB, LD): the core's value at the previous engine-day close
  + the sleeve's current value). Only sleeve buys are gated (no exposure-reducing order is ever blocked, 2.12). Metrics over
  2016-01-01..2025-12-08: share of trades blocked = 1 - sleeve entries with the gate / without (blocked decision-days beside), sleeve P&L
  (USD and sleeve CAGR), account CVaR 5% of daily returns, worst calendar month, CAGR. Decision per sleeve x size x k: CVaR 5% of the
  account improves by >= 10% (CVaR_gate - CVaR_none >= 0.10 x |CVaR_none|) at a CAGR cost <= 0.5 point, and (2.8: "the inferential
  test of every risk claim") the one-sided paired stationary-bootstrap p of Delta CVaR, Holm-adjusted over the 24 cells, < 0.05. "A
  candidate money rule ... at the account sizes where it passes": stated per sleeve and size.
D11.4 (D-D11-5). The single-instrument core = the V7ns core track alone (share 0: no range bid, which is a sleeve with its own orders)
  on the frozen engine's own targets and decision bars, 2014-01-01..2025-12-08, C in {85, 250, 1,000}, cex0 (0% + 2 bp) and cex25.
  Lot L = 0.00026 BTC; the minimum order m = max(10 USD, L x price) ("1 lot" = the smallest order the venue takes; equal to L from 2021,
  when the price passed 38,462 USD). Gap g = target x equity - BTC value at the decision. Arms: U (unrounded reference): trade g every
  decision (no band, no minimum); (a) nearest lot: the position goes to L x round(target BTC / L) when that trade is >= m (buys capped by
  cash are floored to whole lots); (b) today's rule: trade g when |g| >= m; (c) 0.5-lot buffer: when |g| > 0.5 m, trade max(|g|, m) in
  g's direction; (d) partial adjustment: x = g / 3; trade x if |x| >= m, m in x's direction if 0.5 m <= |x| < m (minimum-order rounding),
  else nothing; (e) band: trade g when |g| >= max(b x equity, m), b in {2%, 5%} (b = 2% is the engine's own rule). Arms (c) and (d) never
  send a sell below the minimum (dust stays). Metrics: RMS tracking error of daily returns vs U (and annualized), CAGR and Delta CAGR =
  CAGR_X - CAGR_U (points), trades a year = core orders a year (one order per executed trade in this model, so the two are one number),
  turnover, mean |exposure - target|. p of each arm: "CAGR within 0.3 point of unrounded" read literally as the equivalence |Delta CAGR|
  < 0.3 (2.8: a margin needs its CI inside it): the TOST p = max of the two one-sided centred paired stationary-bootstrap p-values
  (Politis-White block of the daily difference, floor 10, 5,000 draws, seed_of(1104)); the one-sided non-inferiority reading (Delta CAGR
  > -0.3) is reported beside and decides nothing. An arm's p at a size = the largest over the cost levels its pass names (a, c: cex0;
  d, e2, e5: cex0 and cex25); Holm over the 5 arms (a, c, d, e2, e5) at each size. Eligible at a size: |Delta CAGR| <= 0.3 and orders a
  year <= (b)'s at every cost level its pass names, and Holm p < 0.05. Shadow default at a size = the lowest cex0 tracking error among
  the eligible arms and (b) (when (b)'s own |Delta CAGR| <= 0.3); (b) stays when it is that arm or when no arm qualifies. Cross-family p
  (2.8 (i)) of each arm = the largest of its Holm-adjusted p over the three sizes (one p per arm, as the list fixes 5 entries); the final
  Holm at 5% over the 18 proposal arms (B7.5-1h, B7.5-4h, D1.1's 11 cells and these 5) is computed here, the list being complete. The
  TE improvement over (b) (one-sided paired bootstrap of the mean squared tracking difference) is printed beside, decides nothing.
D11.5 (D-D11-6). Sleeves: the four of D11.3 (the "5-minute sleeves" of the note are the range bid and the harvest on 5-minute bars;
  the crash-buy and ladder run on minutes and are included as the other intraday sleeves), no gate, lot rounding and minimum as D11.3,
  at each size. Return series: (H, CB, LD) the sleeve's own daily returns; (R) the daily difference r(V7ns) - r(v7z) (the range bid's
  contribution to the account). Pre-cost: half-spread 0 and fee 0 ((R): fm = ft = slip = 0, its trips replayed at that cost). Cost SR a
  year = turnover x (half-spread + fee) / sigma, turnover = traded notional (buys + sells) a year / the mean sleeve value ((R): BID
  notional / mean account value), sigma = the annualized SD of the pre-cost daily returns; half-spread = the time-weighted mean CEX.IO
  half-spread (alt_day minute closes, 2024-09-30..2025-12-08) - B5.5 failed, so no model; fees 0% and 0.25%. Net SR = the annualized
  Sharpe of the sleeve rerun at that half-spread and fee ((R): slip = half-spread, fm = ft = fee, trips replayed), with a 90% stationary
  bootstrap CI (Politis-White block, floor 10, 5,000 draws, seed_of(1105)). Eligible iff cost <= min(0.08, pre-cost SR / 3) and the CI's
  lower end > 0 (one-sided 5%); both thresholds and the 0.13 ceiling are printed; the flat 2 bp and the CEX.IO p90 half-spread are
  printed beside (decide nothing). Primary: the measured fee 0%; 0.25% = the declared-fee stress (a sleeve eligible only at 0% is
  flagged "eligible only while the fee is 0%"). Sleeves that fail are proposed for shadow (owner decision, 2.12).
D11.6 (D-D11-7). Not run: its condition (B4.3 passes) is not met; registered and archived with that reason (B3.2-Mstar's convention).
REGISTER (D-D11-8). Status lines (2.9): D11.1 'passed' = its decision rule met on pre-S3 data (the S3 reading in the note); D11.2
  'passed' = the single-venue feed is acceptable (the robustness rule met in 2017-08-17..2025-12-08; kill window in the note); D11.3-k
  'passed' = the rule met in at least one sleeve x size cell (named); D11.4-x 'passed' = the arm is the shadow default at one size or
  more; D11.5-s 'passed' = eligible at 85 USD (the primary account) at the measured 0% fee (other sizes and 0.25% in the note).
```

Fix round 1 (b_D11_fix1.py, after the run, decided nothing; its docstring was fixed before its single real run and is the record): D-D11-9 is an interpretation that should have been listed before the run (static capital instead of 2.6's deposit paths); D-D11-10 to D-D11-14 are labels, wording and register corrections.

```
D-D11-9 DEPOSITS (finding 5). PREREG 2.6's deposit paths (25 USD a month from 85 and 250, 50 a month from 1,000, "unless an entry says
  otherwise") were not applied: D11.2-D11.5 run static capital at each size, as B4.2 (whose account D11.3 copies) did. Recorded as an
  interpretation; nothing is rerun. Not measured: with deposits the account outgrows the minimum order sooner, so the 85 and 250 USD
  rows describe the static account and may overstate how long the lot and the minimum bind.
D-D11-10 D11.1 LABEL (finding 1). The mechanical verdict stays (the rule is not met; status 'failed'; no GTD proposal), but the result is
  labelled "inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution)": the
  main reduction is 10.0% with a 90% outage-bootstrap CI that contains both 0 and 50%, and on the same starts a fixed outage length of
  2 h or 8 h would give a point reduction >= 50% (fixed 30 min: below 0). PREREG gives no outage-length distribution (D-D11-2 chose
  log-uniform on [10 min, 24 h] before the run). Report only; the numbers are D11.json's.
D-D11-11 D11.5-R PROPOSAL (finding 2). Wording only: the range bid's "proposed for shadow" comes from its net-SR CI including 0, not from
  cost (cost 0.0117 SR a year against the 0.08 limit), and, since the range bid is part of V7ns (2.5: share 1, the live default),
  shadowing it duplicates the existing v7z (share 0) and v7q (share 0.25) shadow families (2.5) and creates no new one. It rests on
  D-D11-6's pre-run reading that the range bid is one of the note's "5-minute sleeves" (the note names "range harvest, volatility").
D-D11-12 D11.5-H NET SERIES (finding 3). The harvest kernel (b_D11.hv_d11, B4.2's) has no half-spread input and fills at its limit
  prices, so the H "net" rerun applies the fee but not the half-spread: at 0% fee the net series equals the pre-cost series. The cost
  line (turnover x (half-spread + fee) / sigma) does charge it, so the cost verdict is right. Check on the stored numbers (no new run):
  pre-cost SR = net SR at 0% in every H cell; the net-SR CI's lower end minus the analytic half-spread cost (the 0% cost line,
  turnover x half-spread / sigma) at 0% and at 0.25% must stay > 0 for the CI condition to be unaffected. No verdict can change.
D-D11-13 REGISTER (finding 4). (a) A 'ran' line for the infrastructure registration 872091a1 (it ran in the registered run,
  2026-12-17 14:49-14:54). (b) The D11.4 arms' status lines carry sr = None. trials.Trials.add() writes no second line with the same key
  and status, so each arm's sr is recorded on a counted variant 'D11.4-x-sr-fix1' (family deterministic, kind variant, 'ran' only;
  decides nothing): sr = the TOST t of |Delta CAGR| < 0.3 point, min((d + 0.3) / se, (0.3 - d) / se), where d = Delta CAGR (points) and
  se = the SD of the paired stationary-bootstrap draws of d, recomputed with the registered function (b_D11.equiv_boot), seed
  (seed_of(1104)), 5,000 draws and block rule from the registered daily returns (out/D11/D11_4_daily_returns.csv.gz, read with
  round-trip float precision); the arm's sr = the smallest t over the three sizes and the cost levels its pass names (the counterpart
  of its p = the largest p over them, and of its cross-family p = the largest Holm p over the sizes). n = 4,360 days, as registered.
  Reproduction: every recomputed d, p_tost, p_lo, p_hi, block and 90% CI must equal D11.json's (max abs difference recorded). (c) The
  post-run checks' first run under a throw-away register (during verification, before the registered run of b_D11_post.py at
  14:58) is recorded as a counted variant of the infrastructure family ('ran'). (d) One infrastructure registration for this round.
D-D11-14 WORDING (finding 6). (i) D11.4 shadow default: where no arm is eligible and (b) is not within 0.3 point of U (85 and 250 USD),
  "(b) stays by default"; where no arm is eligible and (b) is within (1,000 USD), (b) is the only candidate. (ii) D11.5-LD at 85 USD:
  "not testable at this size" (the ladder's 8.5 USD lot is below the minimum on all 3,630 days, D11_postrun.json), not a cost result;
  the registered status 'failed' is mechanical. (iii) RESULTS_B7.md: B7.5-4h's cross-family column and the two sentences that say
  "pending D1, D11" are updated to the complete Holm over 18 (0.4023, not met), by exact string replacement (each must occur once);
  B7.json and b7_report.py are not edited (a regeneration of RESULTS_B7.md would restore the old wording; the result lives in
  out/D11/D11.json, cross_family).
```


## Trial records (2.9)

| kind | family | name | statuses | sr | n | key | note (last line) |
|---|---|---|---|---|---|---|---|
| test | deterministic | D11.1 execution_small-H4: exchange-side expiry (GTD 20 min vs 2 h) as a dead-man's switch | registered, ran, failed |  | 1000 | 8f74527e81707133 | E(loss) 2h 1.481 bp, 20 min 1.332 bp, reduction 0.1; extra actions/h 0.11; S3 same: False |
| test | deterministic | D11.2 patents_formal-H8: V7ns signals on a blended Bitstamp + Binance feed | registered, ran, failed |  | 3036 | 614ca0bad2f6d2be | rule not met (single-venue feed acceptable = passed): different-target share 0.0942, dCAGR -5.440 pts; kill window violation: True |
| test | deterministic | D11.3-k1 tricks_lore-H10: risk-at-stop gate for sleeve orders at 1% of equity | registered, ran, failed |  | 12 | f0f1e14f0ee6858b | rule not met in any sleeve x size cell |
| test | deterministic | D11.3-k2 tricks_lore-H10: risk-at-stop gate for sleeve orders at 2% of equity (Elder) | registered, ran, failed |  | 12 | 32c8469db2177c27 | rule not met in any sleeve x size cell |
| test | deterministic | D11.4-a tricks_lore-H11V: (a) nearest lot of the target | registered, ran, failed |  | 4360 | e422f0aa9e56b682 | shadow default at no size; eligible at no size; cross-family p 1.0000; 85 USD cex0: TE 1.64%/yr, dCAGR -0.890 |
| test | deterministic | D11.4-c tricks_lore-H11V: (c) 0.5-lot buffer | registered, ran, failed |  | 4360 | 3ed1f7c2dabb703d | shadow default at no size; eligible at no size; cross-family p 1.0000; 85 USD cex0: TE 1.36%/yr, dCAGR -0.079 |
| test | deterministic | D11.4-d tricks_lore-H11V: (d) partial adjustment 1/3 a day | registered, ran, failed |  | 4360 | 32b63442a88a17c0 | shadow default at no size; eligible at no size; cross-family p 1.0000; 85 USD cex0: TE 7.25%/yr, dCAGR -7.607 |
| test | deterministic | D11.4-e2 tricks_lore-H11V: (e) no-trade band 2% of equity | registered, ran, failed |  | 4360 | da924a05ea69fb32 | shadow default at no size; eligible at no size; cross-family p 1.0000; 85 USD cex0: TE 1.67%/yr, dCAGR -0.899 |
| test | deterministic | D11.4-e5 tricks_lore-H11V: (e) no-trade band 5% of equity | registered, ran, failed |  | 4360 | e8939eeb729f8ca2 | shadow default at no size; eligible at no size; cross-family p 1.0000; 85 USD cex0: TE 1.92%/yr, dCAGR -0.228 |
| test | deterministic | D11.5-R books_systematic-H6V: cost speed limit: range bid (inside V7ns) | registered, ran, failed |  | 3629 | 79adc63db29e04df | 85 USD: not eligible: proposed for shadow; 250 USD: not eligible: proposed for shadow; 1000 USD: not eligible: proposed for shadow |
| test | deterministic | D11.5-H books_systematic-H6V: cost speed limit: harvest ladder (live N) | registered, ran, passed |  | 3629 | e99f87e71ce0e499 | 85 USD: eligible; 250 USD: eligible only while the fee is 0%; 1000 USD: eligible |
| test | deterministic | D11.5-CB books_systematic-H6V: cost speed limit: crash-buy (-4%/60 min, +1% or 240 min) | registered, ran, passed |  | 3629 | 69721eed2ea8f1ad | 85 USD: eligible only while the fee is 0%; 250 USD: eligible only while the fee is 0%; 1000 USD: eligible only while the fee is 0% |
| test | deterministic | D11.5-LD books_systematic-H6V: cost speed limit: no-stop ladder (EMA-1440, g 2%, K 5) | registered, ran, failed |  | 3629 | f802fd651cf23d7d | 85 USD: not eligible: proposed for shadow; 250 USD: eligible only while the fee is 0%; 1000 USD: eligible only while the fee is 0% |
| test | deterministic | D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional on | registered, archived |  |  | 77aa9279a226ff89 | not run: its condition is not met (B4.3 failed: blend-family PBO 0.643, out/B4/RESULTS_B4.md); PREREG D11.6 runs only if B4.3 passes |
| research | infrastructure | batch D11: reference runs (unrounded core, today's rule, ungated sleeves, Bitstamp-feed V7 | registered, ran |  |  | 872091a1b80537c0 | status line added in fix round 1 (verifier finding 4, D-D11-13): the reference runs and the engine and sleeve equivalence checks ran in the registered D11 run, 2026-12-17 14:49-14:54 (out/D11/run_log.txt; checks ok) |
| vault_open | vault_2025 | vault opened: research_V0.11 D11 | ran |  |  | vault_open|resea |  |
| research | infrastructure | batch D11 post-run descriptive checks (85 vs 1,000 USD identity, range-bid trip P&L by yea | registered, ran |  |  | 2d6189f046664199 | post-run descriptive checks written to out/D11/D11_postrun.json |
| variant | deterministic | D11.4-a-sr-fix1 tricks_lore-H11V: (a) nearest lot of the target: register sr (TOST t) reco | registered, ran | -1.365 | 4360 | ed7e2bd9dad9f016 | fix round 1 correction (D-D11-13): sr of D11.4-a (key e422f0aa9e56b682) = min TOST t -1.3648 at 250 USD cex0; Holm p by size 85/250/1000 1.0000/1.0000/0.0008; cross-family p 1.0000; reproduction max abs diff 0.0e+00; registered 'failed' sta |
| variant | deterministic | D11.4-c-sr-fix1 tricks_lore-H11V: (c) 0.5-lot buffer: register sr (TOST t) recomputed in f | registered, ran | 0.442 | 4360 | eb66644f5b98d8e1 | fix round 1 correction (D-D11-13): sr of D11.4-c (key 3ed1f7c2dabb703d) = min TOST t 0.4418 at 85 USD cex0; Holm p by size 85/250/1000 1.0000/1.0000/0.0000; cross-family p 1.0000; reproduction max abs diff 0.0e+00; registered 'failed' stand |
| variant | deterministic | D11.4-d-sr-fix1 tricks_lore-H11V: (d) partial adjustment 1/3 a day: register sr (TOST t) r | registered, ran | -2.260 | 4360 | edc8cc7f90fb2c1c | fix round 1 correction (D-D11-13): sr of D11.4-d (key 32b63442a88a17c0) = min TOST t -2.2601 at 1000 USD cex0; Holm p by size 85/250/1000 1.0000/1.0000/1.0000; cross-family p 1.0000; reproduction max abs diff 0.0e+00; registered 'failed' st |
| variant | deterministic | D11.4-e2-sr-fix1 tricks_lore-H11V: (e) no-trade band 2% of equity: register sr (TOST t) re | registered, ran | -1.698 | 4360 | 799d98cbe7dbf807 | fix round 1 correction (D-D11-13): sr of D11.4-e2 (key da924a05ea69fb32) = min TOST t -1.6982 at 250 USD cex25; Holm p by size 85/250/1000 1.0000/1.0000/1.0000; cross-family p 1.0000; reproduction max abs diff 0.0e+00; registered 'failed' s |
| variant | deterministic | D11.4-e5-sr-fix1 tricks_lore-H11V: (e) no-trade band 5% of equity: register sr (TOST t) re | registered, ran | -1.423 | 4360 | a003c9fdf794dd0a | fix round 1 correction (D-D11-13): sr of D11.4-e5 (key e8939eeb729f8ca2) = min TOST t -1.4228 at 250 USD cex25; Holm p by size 85/250/1000 1.0000/1.0000/1.0000; cross-family p 1.0000; reproduction max abs diff 0.0e+00; registered 'failed' s |
| variant | infrastructure | batch D11 post-run descriptive checks: first run under a throw-away register during verifi | registered, ran |  |  | 7ac167174484dcf6 | the three checks of key 2d6189f04666 (b_D11_post.py), first run once on real outputs under lib.temp_register during verification on 2026-12-17, before the registered run at 14:58; deterministic, printed only, not kept; decides nothing |
| research | infrastructure | batch D11 fix round 1: register corrections and relabels after verification (findings 1-6) | registered, ran |  |  | 68bec290d9251161 | D-D11-9..14: D11.1 labelled inconclusive (status failed stands); D11.5-R proposal from the net-SR CI, duplicates v7z/v7q; D11.5-LD@85 not testable (status failed mechanical); H net omits spread (CI unaffected); D11.4 sr on variants; RESULTS |

14 deterministic trials (D11.1, D11.2, 2 D11.3, 5 D11.4, 4 D11.5, D11.6 archived), 5 counted deterministic variants (fix round 1: the D11.4 arms' sr, D-D11-13; they decide nothing), 4 infrastructure registrations (the run's references and checks; the post-run descriptive checks; the record of their first, throw-away run; fix round 1), 1 vault_open. Seeds: D11.1 20262317, D11.2 20262318, D11.3 20262319, D11.4 20262320, D11.5 20262321, D11.6 20262322.

sr on the register: D11.4's own status lines carry no sr (written by the registered run); the register does not write a second line with the same key and status, so each arm's sr (the TOST t of |dCAGR| < 0.3 point, the smallest over its sizes and cost levels) is on its variant line D11.4-x-sr-fix1: a -1.365 (250 USD cex0), c 0.442 (85 USD cex0), d -2.260 (1000 USD cex0), e2 -1.698 (250 USD cex25), e5 -1.423 (250 USD cex25) (recomputed from the registered daily returns with the registered seed and draws; every registered d, p and CI reproduced, max abs difference 0.0e+00). D11.1 and D11.2 decide on a threshold of a simulated mean or share (no t). D11.3's and D11.5's status lines each summarise several cells (12 per gate level; 3 sizes x 2 fees per sleeve); their per-cell statistics (the dCVaR bootstrap p; the net SR with its CI) are in the tables above and were not put on the register (left as written; the verifier did not ask for them).

## Files

- out/D11/D11.json: every number of this file (and more), keys and checks.
- out/D11/D11_1_outages_pre.csv.gz, D11_1_outages_S3.csv.gz: each simulated outage and order (T = 20 and 120).
- out/D11/D11_2_daily_85.csv.gz: daily value and target of V7ns on the Bitstamp and the blended feed (85 USD).
- out/D11/D11_3_account_values.csv.gz: account values per sleeve, size and gate.
- out/D11/D11_4_daily_returns.csv.gz: daily returns of every D11.4 arm, size and cost.
- out/D11/D11_postrun.json: the post-run descriptive checks (b_D11_post.py).
- out/D11/run_log.txt: the run log.
- out/D11/D11_fix1.json: fix round 1 (b_D11_fix1.py): key check, D11.4 TOST t per cell and arm with the reproduction, the harvest spread check, the RESULTS_B7 edits and the register rows added.

## Verification log

### Fix round 1

Findings of the adversarial verifier on the first D11 report (6, all rated minor) and what was done in fix round 1 (b_D11_fix1.py, one run, 2026-12-22; first run on synthetic series under a throw-away register, which reads no outcome data). No D11 entry was rerun and no registered number changed: the registered keys were recomputed from the current b_D11.py and lib files and are equal (yes); PREREG's SHA-256 is unchanged before and after. No S3 data were read (the D11.4 returns end on 2025-12-08; other numbers come from D11.json), so no vault_open is owed. 15 register lines were added (listed under Trial records).

1. **D11.1's 'not met' depends on an assumed outage-length distribution and is a noisy point estimate.** Outcome: accepted (D-D11-10). The mechanical verdict and the register status ('failed') stay; RESULTS, the verdict table and the consequences now label D11.1 "inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution)". Numbers (D11.json, unchanged): reduction 10.0% (90% CI -89%..102%); fixed D = 30 min -121.0%, 2 h 65.0%, 8 h 120.3%; S3 (kill-only) -233.8%. The verifier also confirmed that the distribution was fixed before the single run (file time before the run start; one run, no rerun) and re-derived E(loss) 1.4811 / 1.3324 bp and S3 -233.8% with its own reader.
2. **D11.5 counts the range bid among the "5-minute sleeves", so it proposes shadowing part of the live V7ns benchmark; the trigger is the net-SR CI, not cost.** Outcome: accepted, wording fixed (D-D11-11); no rerun. The D11.5 decision, the verdict table and the consequences now say that the range bid passes the cost limit (0.0117 against 0.08 SR a year) and is "not eligible" only because its net-SR CI includes 0 (-0.09..0.70 at 85 USD), and that the proposal duplicates the existing v7z (share 0) and v7q (share 0.25) shadow families (PREREG 2.5) and adds no new one. The reading itself (D-D11-6) was fixed before the run and is kept.
3. **The harvest ladder's net run never applies the half-spread.** Outcome: accepted, noted (D-D11-12); no rerun. Checked on the stored numbers: pre-cost SR = net SR at 0% in every H cell (yes); the analytic spread cost is 0.0026, 0.0030, 0.0021 SR a year (85, 250, 1,000 USD) and is charged in the cost line, so the cost verdicts are right; the net-SR CI's lower end minus that cost stays > 0 at 0% and 0.25% in every H cell (smallest 0.146). No verdict changes.
4. **Register gaps.** Outcome: fixed (D-D11-13). (a) A 'ran' line was added for the infrastructure registration 872091a1 (the reference runs and equivalence checks of the registered run). (b) D11.4's sr: trials.Trials.add() does not write a second line with the same key and status, so each arm's sr is on a counted variant D11.4-x-sr-fix1 ('ran'; decides nothing): the TOST t of |dCAGR| < 0.3 point, the smallest over the arm's sizes and cost levels (a -1.365 at 250 USD cex0, c 0.442 at 85 USD cex0, d -2.260 at 1000 USD cex0, e2 -1.698 at 250 USD cex25, e5 -1.423 at 250 USD cex25), recomputed with the registered bootstrap from the registered daily returns; every registered dCAGR, p and CI reproduced (max abs difference 0.0e+00). PREREG 2.9 asks for "its t or Sharpe", so the t is used rather than the Holm p (the Holm p by size and the cross-family p are in each variant's note). These 5 variants raise the deterministic family's count by 5 (conservative; the family carries no alpha). (c) The post-run checks' first run under a throw-away register is now recorded as a counted infrastructure variant ('ran'; its printed output was not kept; the registered run of the same checks is key 2d6189f0). (d) One infrastructure registration for this fix round.
5. **PREREG 2.6's deposit paths were not applied to D11.3 and D11.4 (nor D11.2 and D11.5), and this was not listed.** Outcome: accepted (D-D11-9): recorded as an interpretation, static capital at each size as in B4.2, whose account D11.3 copies; nothing rerun. Not measured: with deposits the account outgrows the minimum order sooner, so the 85 and 250 USD rows describe the static account.
6. **Wording and labels.** Outcome: fixed (D-D11-14). (i) D11.4 at 85 and 250 USD: "(b) stays" is now stated as the default (no arm eligible and (b) not within 0.3 point of U), not as the lowest TE among eligible arms; at 1,000 USD (b) is within 0.3 point and the only candidate. (ii) D11.5-LD at 85 USD is labelled "not testable at this size" (lot 8.5 USD below the minimum on 3630 of 3630 days) and removed from the shadow-proposal list; its registered 'failed' is mechanical. (iii) RESULTS_B7.md: B7.5-4h's cross-family column now reads "not met (complete Holm over 18: 0.4023)", and the two sentences that said "pending D1, D11" note that the list is complete (exact string replacement, each found once; SHA-256 8c41fb9f109c -> f6340941714c). B7.json and b7_report.py were not edited, so a regeneration of RESULTS_B7.md would restore the old wording; the complete Holm lives in out/D11/D11.json (cross_family) and RESULTS_D1.md.
