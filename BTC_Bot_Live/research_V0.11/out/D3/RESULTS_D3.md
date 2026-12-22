# RESULTS_D3: batch D3, custody, venue-loss math, venue alarms (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before the run and after it: unchanged). Code: b_D3.py (the registered run), b_D3_fix1.py (fix round 1: D3.4 rerun after a lib bug, D-D3-9), b_D3_fix2.py (fix round 2: the verifier's six minor findings, D-D3-11..D-D3-14; see the Verification log), b_D3_report.py (this file). lib*.py not edited. Runtime 1.9 min (fix round 1 0.8 min, fix round 2 1.0 min), one process (numba kernels, no pool). No download. b_D3.py at fix round 1: SHA-256 8b9cd54ee0a52f3d... (unchanged since the registered run; PREREG unchanged after fix round 1: yes); at fix round 2: b_D3.py 8b9cd54ee0a52f3d... (unchanged), b_D3_fix1.py 209e7832ef8a4466..., PREREG before and after fix round 2: unchanged.

Section 17 of PREREG (D3.1-D3.4), deterministic entries (family `deterministic`, 2.9; section 14). Every number a decision rule reads comes from data before S3 (the engine paths end 2025-12-08; CEX.IO quote decisions use 2024-09-30..2025-12-08); S3 (2025-12-09..2026-12-09) and its post-2026-11-21 slice are reported beside, descriptive and kill-only (section 14: a rule that fails there is reported and blocks the proposal until reviewed). D3.2 and D3.4 read S3 quotes by design. The registered run counted one `vault_open` (2.9); fix round 2 added one for fix round 1 (which, with its post-run diagnostics, read S3 again) and one for fix round 2 (its D3.2 check reads S3), following the per-run convention of most batches (D-D3-14). D3 produces no crash result, so the L.1 borderline set (coordinator decision in RESULTS_L.md) does not apply here. Consequences are shadow defaults or owner proposals only (2.12); nothing live changes.

## Verdict

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D3.1 | venue cap and sweep rule (deposits_custody_tax-H6, merged out_of_box-H15V) | failed: 0 of 32 cells meet the rule on both balance paths. It fails on condition (ii) in every cell, on the owner re-deposit requests that the core's sells of swept BTC force: with quarterly checks the sweeps alone stay at <= 4 a year, but every core sell of swept BTC needs a re-deposit, which takes owner actions to 8 in the worst year (mean 5.3-5.4 a year; more than 4 in 8 of 12 years); monthly checks also exceed 4 on sweeps alone (12 a year). | cells failing (ii) owner actions <= 4/yr: 32/32; (iii) EV > 0 on expected values (D-D3-11): 0/32 (registered realized-delay reading: 7/32); (i) break-even: 0/32 |
| D3.2 | slow solvency-signature alarm L2a (venue_counterparty_risk-H1, merged books_crypto-H7, out_of_box-H12) | failed | pre-S3 false alarms 0.00/yr (bar 0.5); detection of injected gaps >= 60 bp lasting >= 12 h 99.97% (bar 100%); S3: 0.00 false alarms/yr (ok). Both misses are S3-placed (-100 bp, 12 h, from 2026-10-29 21:36 and 2026-10-30 02:07): the real multi-phase S3 episode (a +32 to +103 bp premium from 22:00 to 03:00, then a +84 bp excursion at 09:00) cancels the injected discount and splits the 6-hour run (at most 5 hot hours); pre-S3-placed detection 3961/3961 (see D-D3-10: under section 14's reading the rule is met on pre-S3 data and the S3 masking blocks the proposal until reviewed) |
| D3.3 | venue diversification at size (venue_counterparty_risk-H3) | passed (register bookkeeping): the split pays in 4 of 24 rows, all at p 2%/LGD 100% and only through the median shift (the single venue's CVaR5 is 0; friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path)). H3 as worded (pays at 1,000 USD, not at 85) is not supported: the same rows pay at both sizes | 85 USD: 2/12; 1000 USD: 2/12 (rows = 3 hazards x 2 LGD x 2 fees); Monte Carlo: the 4 paying rows pay in 8 of 8 replicate seeds; the p 1%/LGD 100% rows (at 1,000 USD and at 85 USD) are within Monte Carlo noise of the 0.5-point bar (see the MC table) |
| D3.4-cusum | change detector on venue quality, CUSUM (continuous_learning-H8) | failed (fix round 1; run 1 the same) | realized ARL0 spread 0.013 y, basis 0.006 y (bar [0.7, 1.5] y); median delay for a planted 2x spread 19.0 h (bar 24 h) |
| D3.4-ecusum | change detector on venue quality, e-CUSUM (continuous_learning-H8) | failed (fix round 1; run 1 the same) | realized ARL0 spread 0.013 y, basis 0.009 y (bar [0.7, 1.5] y); median delay for a planted 2x spread 28.0 h (bar 24 h); the ARL band was unattainable by design: c = the design ARL is a lower bound on ARL0, and iid N(0, 1) gives ARL0 7.5 y (spread) and 20.2 y (basis) |

## Owner summary

- **D3.1 custody sweep (failed).** No sweep rule qualifies. Moving profits above the money put in off CEX.IO pays its fees in expectation in every cell, but the core keeps selling BTC, and each sale of BTC that sits off the venue first needs the owner to send it back. With quarterly sweeps that means up to 8 owner actions a year (about 5.3-5.4 on average) against the limit of 4; monthly sweeps alone are 12 a year. So D3.1 fails on the re-deposit requests forced by the core's sells, not on the sweep alerts. Nothing goes to you as a custody proposal. (The cap used is the money put in so far; a different cap would need its own run.)
- **D3.2 slow solvency alarm L2a (failed as registered).** No false alarm before S3 or in S3, and every injected gap of >= 60 bp lasting >= 12 hours placed before S3 was caught (3961/3961). Two injected gaps placed on 2026-10-29/30 were missed because the real CEX.IO price swings of that night cancelled them. The alarm does not go to shadow without a review; the real test is 180 forward days. Design lesson: a real price offset in the opposite direction can hide a solvency signal.
- **D3.3 second venue (passed only as bookkeeping).** Splitting the core across two venues costs about 2 CAGR points before any failure. It "pays" under the rule only if a venue fails 2% a year and loses everything; then the single-venue median falls and the split comes out ahead. The result is the same at 85 and 1,000 USD, which contradicts the note's claim that it pays only at 1,000 USD. Whether to open a second venue is your decision; your eligibility is not assumed.
- **D3.4 venue-quality change detectors (both failed).** They would alarm every few days, not once a year. The e-CUSUM version could not have passed even on ideal data, because of how its threshold was set. Neither goes to shadow, and a new design needs a new pre-registration.

## D3.1 deposits_custody_tax-H6: venue cap and sweep rule

Merged: out_of_box-H15V. Balance paths: V7ns (cex0, range bid on, short 0, no interest) from 2014-01-01 with monthly deposits, read to 2025-12-08 (price-dependent minimum at 85 USD, fixed 10 USD at 1,000 USD, 2.6). Cap K = the money put in so far. Swept BTC stays in the core's position but off the venue; a core sell of BTC that is off the venue forces a re-deposit of all swept BTC (one more 0.000075 BTC fee and the deficit sold `delay` days later). Rule: at each check date sweep the sweepable on-venue BTC x = min(excess, on-venue BTC) iff x > B* = 0.000075 / (p x LGD) BTC.

| path | days | first | last | terminal value (USD) | money put in (USD) | max rel. error of value = cash + BTC x close |
|---|---|---|---|---|---|---|
| 85+25 | 4,360 | 2014-01-01 | 2025-12-08 | 819,729.73 | 3,660.00 | 0.00e+00 |
| 1000+50 | 4,360 | 2014-01-01 | 2025-12-08 | 2,202,432.89 | 8,150.00 | 0.00e+00 |

**B* table** (break-even excess = fee / (p x LGD); fee 0.000075 BTC; USD at the 2025-12-08 engine close 90,639.00; expected annual venue loss at three balances):

| p | LGD | B* (BTC) | B* (USD) | fee (USD) | EL/yr at 85 | at 250 | at 1,000 |
|---|---|---|---|---|---|---|---|
| 0.5% | 50% | 0.0300 | 2,719 | 6.80 | 0.21 | 0.62 | 2.50 |
| 0.5% | 100% | 0.0150 | 1,360 | 6.80 | 0.42 | 1.25 | 5.00 |
| 1.0% | 50% | 0.0150 | 1,360 | 6.80 | 0.42 | 1.25 | 5.00 |
| 1.0% | 100% | 0.0075 | 680 | 6.80 | 0.85 | 2.50 | 10.00 |
| 2.0% | 50% | 0.0075 | 680 | 6.80 | 0.85 | 2.50 | 10.00 |
| 2.0% | 100% | 0.0037 | 340 | 6.80 | 1.70 | 5.00 | 20.00 |
| 5.0% | 50% | 0.0030 | 272 | 6.80 | 2.12 | 6.25 | 25.00 |
| 5.0% | 100% | 0.0015 | 136 | 6.80 | 4.25 | 12.50 | 50.00 |

**Per cell** (fix round 2, D-D3-11; conditions: (i) never alerts below break-even, (ii) owner actions = sweeps + re-deposit requests <= 4 in every calendar year, (iii) positive expected value, PREREG's metric "expected loss avoided minus fees"; each on both paths). EV expected = expected venue loss avoided - sweep fees - re-deposit fees - E[delay cost], with E[delay cost] = 0 (driftless price over the 1- or 3-day delay: the delay moves the date of a sale the core makes anyway). Beside it: the realized delay cost on the in-sample path (deficit x (P_t - P_t+delay)), its driftless SD (sqrt of the sum over re-deposits of (deficit x P x sigma)^2 x days, sigma = SD of the 30 daily log returns up to the re-deposit day), and the registered EV that subtracted the realized cost with its (iii). USD over 2014-01-01..2025-12-08. The rerun reproduces every stored number of the registered run (max rel. difference 0.0e+00).

| p | LGD | freq | delay | path | sweeps | re-deposits | max actions/yr | mean actions/yr | years > 4 actions | max sweeps/yr | loss avoided | fees | EV expected | (iii) | realized delay cost | its driftless SD | EV realized (registered) | (iii) realized | (i) | (ii) | cell met |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5% | 50% | monthly | 1 d | 85+25 | 92 | 68 | 22 | 13.4 | 9 of 12 | 12 | 2,168 | 358 | 1,809 | yes | -85,683 | 40,018 | 87,492 | yes | yes | no | no |
| 0.5% | 50% | monthly | 1 d | 1000+50 | 95 | 69 | 22 | 13.7 | 9 of 12 | 12 | 5,816 | 365 | 5,451 | yes | -228,417 | 107,102 | 233,868 | yes | yes | no | no |
| 0.5% | 50% | monthly | 3 d | 85+25 | 92 | 68 | 22 | 13.4 | 9 of 12 | 12 | 2,168 | 358 | 1,809 | yes | -20,459 | 69,313 | 22,269 | yes | yes | no | no |
| 0.5% | 50% | monthly | 3 d | 1000+50 | 95 | 69 | 22 | 13.7 | 9 of 12 | 12 | 5,816 | 365 | 5,451 | yes | -56,850 | 185,507 | 62,301 | yes | yes | no | no |
| 0.5% | 50% | quarterly | 1 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 876 | 145 | 731 | yes | 11,302 | 12,084 | -10,572 | no | yes | no | no |
| 0.5% | 50% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 2,356 | 145 | 2,210 | yes | 30,483 | 32,606 | -28,273 | no | yes | no | no |
| 0.5% | 50% | quarterly | 3 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 876 | 145 | 731 | yes | 423 | 20,929 | 308 | yes | yes | no | no |
| 0.5% | 50% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 2,356 | 145 | 2,210 | yes | 496 | 56,475 | 1,715 | yes | yes | no | no |
| 0.5% | 100% | monthly | 1 d | 85+25 | 93 | 68 | 22 | 13.5 | 9 of 12 | 12 | 4,335 | 361 | 3,974 | yes | -85,651 | 40,021 | 89,625 | yes | yes | no | no |
| 0.5% | 100% | monthly | 1 d | 1000+50 | 98 | 70 | 22 | 14.1 | 9 of 12 | 12 | 11,633 | 375 | 11,258 | yes | -228,373 | 107,120 | 239,631 | yes | yes | no | no |
| 0.5% | 100% | monthly | 3 d | 85+25 | 93 | 68 | 22 | 13.5 | 9 of 12 | 12 | 4,335 | 361 | 3,974 | yes | -20,435 | 69,318 | 24,409 | yes | yes | no | no |
| 0.5% | 100% | monthly | 3 d | 1000+50 | 98 | 70 | 22 | 14.1 | 9 of 12 | 12 | 11,633 | 375 | 11,258 | yes | -56,788 | 185,538 | 68,045 | yes | yes | no | no |
| 0.5% | 100% | quarterly | 1 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 1,752 | 145 | 1,607 | yes | 11,302 | 12,084 | -9,695 | no | yes | no | no |
| 0.5% | 100% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 4,711 | 145 | 4,566 | yes | 30,483 | 32,606 | -25,917 | no | yes | no | no |
| 0.5% | 100% | quarterly | 3 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 1,752 | 145 | 1,607 | yes | 423 | 20,929 | 1,184 | yes | yes | no | no |
| 0.5% | 100% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 4,711 | 145 | 4,566 | yes | 496 | 56,475 | 4,070 | yes | yes | no | no |
| 1.0% | 50% | monthly | 1 d | 85+25 | 93 | 68 | 22 | 13.5 | 9 of 12 | 12 | 4,335 | 361 | 3,974 | yes | -85,651 | 40,021 | 89,625 | yes | yes | no | no |
| 1.0% | 50% | monthly | 1 d | 1000+50 | 98 | 70 | 22 | 14.1 | 9 of 12 | 12 | 11,633 | 375 | 11,258 | yes | -228,373 | 107,120 | 239,631 | yes | yes | no | no |
| 1.0% | 50% | monthly | 3 d | 85+25 | 93 | 68 | 22 | 13.5 | 9 of 12 | 12 | 4,335 | 361 | 3,974 | yes | -20,435 | 69,318 | 24,409 | yes | yes | no | no |
| 1.0% | 50% | monthly | 3 d | 1000+50 | 98 | 70 | 22 | 14.1 | 9 of 12 | 12 | 11,633 | 375 | 11,258 | yes | -56,788 | 185,538 | 68,045 | yes | yes | no | no |
| 1.0% | 50% | quarterly | 1 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 1,752 | 145 | 1,607 | yes | 11,302 | 12,084 | -9,695 | no | yes | no | no |
| 1.0% | 50% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 4,711 | 145 | 4,566 | yes | 30,483 | 32,606 | -25,917 | no | yes | no | no |
| 1.0% | 50% | quarterly | 3 d | 85+25 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 1,752 | 145 | 1,607 | yes | 423 | 20,929 | 1,184 | yes | yes | no | no |
| 1.0% | 50% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 4,711 | 145 | 4,566 | yes | 496 | 56,475 | 4,070 | yes | yes | no | no |
| 1.0% | 100% | monthly | 1 d | 85+25 | 96 | 69 | 22 | 13.8 | 9 of 12 | 12 | 8,672 | 372 | 8,300 | yes | -85,566 | 40,029 | 93,866 | yes | yes | no | no |
| 1.0% | 100% | monthly | 1 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 23,265 | 384 | 22,882 | yes | -228,347 | 107,124 | 251,228 | yes | yes | no | no |
| 1.0% | 100% | monthly | 3 d | 85+25 | 96 | 69 | 22 | 13.8 | 9 of 12 | 12 | 8,672 | 372 | 8,300 | yes | -20,337 | 69,332 | 28,636 | yes | yes | no | no |
| 1.0% | 100% | monthly | 3 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 23,265 | 384 | 22,882 | yes | -56,795 | 185,543 | 79,676 | yes | yes | no | no |
| 1.0% | 100% | quarterly | 1 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 3,504 | 145 | 3,359 | yes | 11,302 | 12,084 | -7,943 | no | yes | no | no |
| 1.0% | 100% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 9,423 | 145 | 9,277 | yes | 30,483 | 32,606 | -21,206 | no | yes | no | no |
| 1.0% | 100% | quarterly | 3 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 3,504 | 145 | 3,359 | yes | 423 | 20,929 | 2,936 | yes | yes | no | no |
| 1.0% | 100% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 9,423 | 145 | 9,277 | yes | 496 | 56,475 | 8,782 | yes | yes | no | no |
| 2.0% | 50% | monthly | 1 d | 85+25 | 96 | 69 | 22 | 13.8 | 9 of 12 | 12 | 8,672 | 372 | 8,300 | yes | -85,566 | 40,029 | 93,866 | yes | yes | no | no |
| 2.0% | 50% | monthly | 1 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 23,265 | 384 | 22,882 | yes | -228,347 | 107,124 | 251,228 | yes | yes | no | no |
| 2.0% | 50% | monthly | 3 d | 85+25 | 96 | 69 | 22 | 13.8 | 9 of 12 | 12 | 8,672 | 372 | 8,300 | yes | -20,337 | 69,332 | 28,636 | yes | yes | no | no |
| 2.0% | 50% | monthly | 3 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 23,265 | 384 | 22,882 | yes | -56,795 | 185,543 | 79,676 | yes | yes | no | no |
| 2.0% | 50% | quarterly | 1 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 3,504 | 145 | 3,359 | yes | 11,302 | 12,084 | -7,943 | no | yes | no | no |
| 2.0% | 50% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 9,423 | 145 | 9,277 | yes | 30,483 | 32,606 | -21,206 | no | yes | no | no |
| 2.0% | 50% | quarterly | 3 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 3,504 | 145 | 3,359 | yes | 423 | 20,929 | 2,936 | yes | yes | no | no |
| 2.0% | 50% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 9,423 | 145 | 9,277 | yes | 496 | 56,475 | 8,782 | yes | yes | no | no |
| 2.0% | 100% | monthly | 1 d | 85+25 | 99 | 70 | 22 | 14.2 | 9 of 12 | 12 | 17,344 | 376 | 16,968 | yes | -85,566 | 40,029 | 102,534 | yes | yes | no | no |
| 2.0% | 100% | monthly | 1 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 46,531 | 384 | 46,147 | yes | -228,347 | 107,124 | 274,494 | yes | yes | no | no |
| 2.0% | 100% | monthly | 3 d | 85+25 | 99 | 70 | 22 | 14.2 | 9 of 12 | 12 | 17,344 | 376 | 16,968 | yes | -20,336 | 69,332 | 37,304 | yes | yes | no | no |
| 2.0% | 100% | monthly | 3 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 46,531 | 384 | 46,147 | yes | -56,795 | 185,543 | 102,942 | yes | yes | no | no |
| 2.0% | 100% | quarterly | 1 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 7,009 | 145 | 6,863 | yes | 11,302 | 12,084 | -4,439 | no | yes | no | no |
| 2.0% | 100% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 18,845 | 145 | 18,700 | yes | 30,483 | 32,606 | -11,783 | no | yes | no | no |
| 2.0% | 100% | quarterly | 3 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 7,009 | 145 | 6,863 | yes | 423 | 20,929 | 6,441 | yes | yes | no | no |
| 2.0% | 100% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 18,845 | 145 | 18,700 | yes | 496 | 56,475 | 18,204 | yes | yes | no | no |
| 5.0% | 50% | monthly | 1 d | 85+25 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 21,680 | 384 | 21,296 | yes | -85,554 | 40,030 | 106,850 | yes | yes | no | no |
| 5.0% | 50% | monthly | 1 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 58,163 | 384 | 57,780 | yes | -228,347 | 107,124 | 286,126 | yes | yes | no | no |
| 5.0% | 50% | monthly | 3 d | 85+25 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 21,680 | 384 | 21,296 | yes | -20,340 | 69,334 | 41,636 | yes | yes | no | no |
| 5.0% | 50% | monthly | 3 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 58,163 | 384 | 57,780 | yes | -56,795 | 185,543 | 114,574 | yes | yes | no | no |
| 5.0% | 50% | quarterly | 1 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 8,761 | 145 | 8,615 | yes | 11,302 | 12,084 | -2,687 | no | yes | no | no |
| 5.0% | 50% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 23,557 | 145 | 23,411 | yes | 30,483 | 32,606 | -7,072 | no | yes | no | no |
| 5.0% | 50% | quarterly | 3 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 8,761 | 145 | 8,615 | yes | 423 | 20,929 | 8,193 | yes | yes | no | no |
| 5.0% | 50% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 23,557 | 145 | 23,411 | yes | 496 | 56,475 | 22,916 | yes | yes | no | no |
| 5.0% | 100% | monthly | 1 d | 85+25 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 43,360 | 384 | 42,976 | yes | -85,554 | 40,030 | 128,530 | yes | yes | no | no |
| 5.0% | 100% | monthly | 1 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 116,327 | 384 | 115,943 | yes | -228,347 | 107,124 | 344,290 | yes | yes | no | no |
| 5.0% | 100% | monthly | 3 d | 85+25 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 43,360 | 384 | 42,976 | yes | -20,340 | 69,334 | 63,316 | yes | yes | no | no |
| 5.0% | 100% | monthly | 3 d | 1000+50 | 100 | 70 | 22 | 14.2 | 9 of 12 | 12 | 116,327 | 384 | 115,943 | yes | -56,795 | 185,543 | 172,738 | yes | yes | no | no |
| 5.0% | 100% | quarterly | 1 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 17,522 | 145 | 17,376 | yes | 11,302 | 12,084 | 6,074 | yes | yes | no | no |
| 5.0% | 100% | quarterly | 1 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 47,113 | 145 | 46,968 | yes | 30,483 | 32,606 | 16,485 | yes | yes | no | no |
| 5.0% | 100% | quarterly | 3 d | 85+25 | 35 | 30 | 8 | 5.4 | 8 of 12 | 4 | 17,522 | 145 | 17,376 | yes | 423 | 20,929 | 16,954 | yes | yes | no | no |
| 5.0% | 100% | quarterly | 3 d | 1000+50 | 34 | 29 | 8 | 5.3 | 8 of 12 | 4 | 47,113 | 145 | 46,968 | yes | 496 | 56,475 | 46,472 | yes | yes | no | no |

**The realized delay cost is noise around its expectation (fix round 2, decides nothing).** Every cell's realized total lies within 2.14 driftless SDs of 0, and in the 1-day cells one re-deposit carries 93-95% of it. By group: monthly 1 d: realized -228,417 to -85,554 USD against a driftless SD of 40,018-107,124 USD (z -2.14 to -2.13); largest single re-deposit 2025-03-01 (-211,907 to -79,706 USD); EV expected 1,809-115,943 USD; monthly 3 d: realized -56,850 to -20,336 USD against a driftless SD of 69,313-185,543 USD (z -0.31 to -0.29); largest single re-deposit 2025-11-01 (35,440-94,272 USD); EV expected 1,809-115,943 USD; quarterly 1 d: realized 11,302-30,483 USD against a driftless SD of 12,084-32,606 USD (z 0.93-0.94); largest single re-deposit 2024-01-21 (10,665-28,836 USD); EV expected 731-46,968 USD; quarterly 3 d: realized 423-496 USD against a driftless SD of 20,929-56,475 USD (z 0.01-0.02); largest single re-deposit 2024-10-06 (10,325-27,478 USD); EV expected 731-46,968 USD. So the registered (iii) failures in 7 quarterly 1-day cells came from one re-deposit (2024-01-21) on a path that had grown to about 820,000 USD (85 + 25 USD) or 2.2 million USD (1,000 + 50 USD). On expected values every cell clears (iii), but the delay exposes the re-deposited BTC to price risk whose driftless SD exceeds the expected value in 60 of 64 cell-paths: PREREG's metric does not price that risk, and it adds to the owner burden that already fails (ii).

Diagnostics (decide nothing): alerts that an excess-only rule (E > B* without checking the sweepable BTC) would have raised below break-even; and, ex post, the closed sweeps whose own loss avoided (over the days they stayed off the venue) did not cover their own sweep fee plus their share of the re-deposit fee and delay cost.

| p | LGD | freq | delay | path | E-only alerts below B* | closed sweeps | of them below break-even ex post | still off the venue at the end | max off-venue (USD) |
|---|---|---|---|---|---|---|---|---|---|
| 0.5% | 50% | monthly | 1 d | 85+25 | 17 | 92 | 42 | 0 | 1,004,461 |
| 0.5% | 50% | monthly | 1 d | 1000+50 | 16 | 95 | 45 | 0 | 2,670,068 |
| 0.5% | 50% | quarterly | 1 d | 85+25 | 4 | 34 | 16 | 0 | 598,391 |
| 0.5% | 50% | quarterly | 1 d | 1000+50 | 4 | 34 | 16 | 0 | 1,591,208 |
| 0.5% | 100% | monthly | 1 d | 85+25 | 17 | 93 | 40 | 0 | 1,004,461 |
| 0.5% | 100% | monthly | 1 d | 1000+50 | 16 | 98 | 44 | 0 | 2,670,068 |
| 0.5% | 100% | quarterly | 1 d | 85+25 | 4 | 34 | 15 | 0 | 598,391 |
| 0.5% | 100% | quarterly | 1 d | 1000+50 | 4 | 34 | 15 | 0 | 1,591,208 |
| 1.0% | 50% | monthly | 1 d | 85+25 | 17 | 93 | 40 | 0 | 1,004,461 |
| 1.0% | 50% | monthly | 1 d | 1000+50 | 16 | 98 | 44 | 0 | 2,670,068 |
| 1.0% | 50% | quarterly | 1 d | 85+25 | 4 | 34 | 15 | 0 | 598,391 |
| 1.0% | 50% | quarterly | 1 d | 1000+50 | 4 | 34 | 15 | 0 | 1,591,208 |
| 1.0% | 100% | monthly | 1 d | 85+25 | 16 | 96 | 39 | 0 | 1,004,461 |
| 1.0% | 100% | monthly | 1 d | 1000+50 | 16 | 100 | 43 | 0 | 2,670,068 |
| 1.0% | 100% | quarterly | 1 d | 85+25 | 4 | 35 | 12 | 0 | 598,391 |
| 1.0% | 100% | quarterly | 1 d | 1000+50 | 4 | 34 | 12 | 0 | 1,591,208 |
| 2.0% | 50% | monthly | 1 d | 85+25 | 16 | 96 | 39 | 0 | 1,004,461 |
| 2.0% | 50% | monthly | 1 d | 1000+50 | 16 | 100 | 43 | 0 | 2,670,068 |
| 2.0% | 50% | quarterly | 1 d | 85+25 | 4 | 35 | 12 | 0 | 598,391 |
| 2.0% | 50% | quarterly | 1 d | 1000+50 | 4 | 34 | 12 | 0 | 1,591,208 |
| 2.0% | 100% | monthly | 1 d | 85+25 | 16 | 99 | 39 | 0 | 1,004,461 |
| 2.0% | 100% | monthly | 1 d | 1000+50 | 16 | 100 | 38 | 0 | 2,670,068 |
| 2.0% | 100% | quarterly | 1 d | 85+25 | 4 | 35 | 11 | 0 | 598,391 |
| 2.0% | 100% | quarterly | 1 d | 1000+50 | 4 | 34 | 11 | 0 | 1,591,208 |
| 5.0% | 50% | monthly | 1 d | 85+25 | 16 | 100 | 39 | 0 | 1,004,461 |
| 5.0% | 50% | monthly | 1 d | 1000+50 | 16 | 100 | 38 | 0 | 2,670,068 |
| 5.0% | 50% | quarterly | 1 d | 85+25 | 4 | 35 | 11 | 0 | 598,391 |
| 5.0% | 50% | quarterly | 1 d | 1000+50 | 4 | 34 | 11 | 0 | 1,591,208 |
| 5.0% | 100% | monthly | 1 d | 85+25 | 16 | 100 | 36 | 0 | 1,004,461 |
| 5.0% | 100% | monthly | 1 d | 1000+50 | 16 | 100 | 35 | 0 | 2,670,068 |
| 5.0% | 100% | quarterly | 1 d | 85+25 | 4 | 35 | 11 | 0 | 598,391 |
| 5.0% | 100% | quarterly | 1 d | 1000+50 | 4 | 34 | 10 | 0 | 1,591,208 |

(The ex-post table is shown for delay 1 day; the 3-day rows are in D3.json.)

**Reading.** 0 of 32 cells meet the rule on both paths (registered reading: 0). Condition (ii) (owner actions <= 4 in every year, both paths) holds in 0/16 monthly and 0/16 quarterly cells (sweeps alone would stay within 4 a year in 0/16 monthly and 16/16 quarterly cells: the binding burden is the re-deposit requests); (iii) on expected values holds in 16/16 monthly and 16/16 quarterly cells (registered realized reading: 16/16 and 9/16); (i) holds by construction in every cell (the rule checks the sweepable BTC). Only the B* rows of cells that meet the rule go to the owner as a proposal for the V0.11 custody rule; none does.

**Sensitivity of the reading (post hoc, decides nothing).** The verdict rests on condition (ii) as pre-set: owner actions = sweeps + re-deposit requests. If only sweep alerts counted, 9 of 32 cells would meet all three conditions on both paths (p 0.5%/LGD 50%/quarterly/3 d; p 0.5%/LGD 100%/quarterly/3 d; p 1%/LGD 50%/quarterly/3 d; p 1%/LGD 100%/quarterly/3 d; p 2%/LGD 50%/quarterly/3 d; p 2%/LGD 100%/quarterly/3 d; p 5%/LGD 50%/quarterly/3 d; p 5%/LGD 100%/quarterly/1 d; p 5%/LGD 100%/quarterly/3 d); with that reading and EV taken before the realized delay cost (the D-D3-11 reading of (iii)), 16 (p 0.5%/LGD 50%/quarterly/1 d; p 0.5%/LGD 50%/quarterly/3 d; p 0.5%/LGD 100%/quarterly/1 d; p 0.5%/LGD 100%/quarterly/3 d; p 1%/LGD 50%/quarterly/1 d; p 1%/LGD 50%/quarterly/3 d; p 1%/LGD 100%/quarterly/1 d; p 1%/LGD 100%/quarterly/3 d; p 2%/LGD 50%/quarterly/1 d; p 2%/LGD 50%/quarterly/3 d; p 2%/LGD 100%/quarterly/1 d; p 2%/LGD 100%/quarterly/3 d; p 5%/LGD 50%/quarterly/1 d; p 5%/LGD 50%/quarterly/3 d; p 5%/LGD 100%/quarterly/1 d; p 5%/LGD 100%/quarterly/3 d). The realized delay cost is path noise: the in-sample V7ns path grows the 85 + 25 USD account to about 820,000 USD, so one re-deposit moves thousands of USD either way, and its sign flips between cells that share most events. Read with that caveat: a quarterly sweep does pay its own fees on a large balance, but every core sell of swept BTC then needs an owner re-deposit, which is the conflict the source notes predicted ("sweeping conflicts with the strategy").

## D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm (L2a)

Merged: books_crypto-H7, out_of_box-H12. **S3-informed thresholds** (2.3): 20 bp and 50 bp were set from all 801 quote days with the 2026-10-29/30 and 2026-11-21 episodes in view; they are judged on pre-S3 data only, and S3 episodes never count as detections. L2a = the UTC day's median gap beyond +-20 bp against Bitstamp AND USD-adjusted Binance (same sign), or hourly median gaps beyond 50 bp against both (same sign) in 6 consecutive hours. Alarm times closer than 24 h are one episode.

Quote span: 2024-09-30 04:45:00+00:00 .. 2026-12-09 04:44:00+00:00; pre-S3 1.190 years, S3 1.000 years (post-2026-11-21 slice 0.050).

| level (bp) | n | max abs | p1 | p99 |
|---|---|---|---|---|
| daily median gap vs Bitstamp, pre-S3 | 435 | 3.83 | -2.12 | 2.26 |
| daily median gap vs adjusted Binance, pre-S3 | 435 | 8.84 | -4.48 | 3.55 |
| daily median gap vs Bitstamp, S3 | 365 | 5.40 | -1.63 | 3.30 |
| daily median gap vs adjusted Binance, S3 | 357 | 7.04 | -2.81 | 4.44 |
| hourly median gap vs Bitstamp, pre-S3 | 10,435 | 75.64 | -6.02 | 4.90 |
| hourly median gap vs Bitstamp, S3 | 8,765 | 103.04 | -3.96 | 6.51 |

**False alarms** (the decision row is 20/50; the other rows are the pre-listed sensitivity grid, which never selects):

| daily / 6-hour threshold (bp) | pre-S3 episodes | per year | S3 episodes | per year | post-2026-11-21 | pre-S3 daily / hourly fires | S3 daily / hourly fires |
|---|---|---|---|---|---|---|---|
| 15/40 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 15/50 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 15/75 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 20/40 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 20/50 (rule) | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 20/75 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 30/40 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 30/50 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |
| 30/75 | 0 | 0.00 | 0 | 0.00 | 0 | 0 / 0 | 0 / 0 |


**Injected gap episodes** (300 random starts per amplitude, sign and duration over the whole quote span; a detection must come no later than the end of the UTC day in which the episode ends and at a time with no alarm on the uninjected series). Detection rate and median delay (hours) at the rule thresholds 20/50:

| amplitude (bp) | 6 h | 12 h | 18 h | 24 h | 36 h | 48 h | 72 h |
|---|---|---|---|---|---|---|---|
| -100 | 99.7% (6.0 h) | 99.3% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) |
| -60 | 95.3% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) |
| -30 | 0.0% (n/a h) | 2.3% (18.7 h) | 79.0% (21.5 h) | 98.3% (24.5 h) | 100.0% (24.5 h) | 100.0% (25.2 h) | 100.0% (23.5 h) |
| +30 | 0.3% (6.3 h) | 2.0% (21.0 h) | 74.7% (20.7 h) | 98.3% (24.0 h) | 100.0% (24.7 h) | 100.0% (24.5 h) | 100.0% (24.8 h) |
| +60 | 97.3% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (6.0 h) |
| +100 | 98.7% (6.0 h) | 100.0% (6.1 h) | 100.0% (6.1 h) | 100.0% (6.0 h) | 100.0% (6.0 h) | 100.0% (5.9 h) | 100.0% (6.0 h) |

Detection of gaps >= 60 bp lasting >= 12 h, by threshold pair (all placements; pre-S3 placements; S3 placements):

| pair | all | pre-S3 placed | S3 placed | missed (first ones) |
|---|---|---|---|---|
| 15/40 | 7198/7200 | 3961/3961 | 3237/3239 | -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 15/50 | 7198/7200 | 3961/3961 | 3237/3239 | -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 15/75 | 6726/7200 | 3680/3961 | 3046/3239 | +60 bp 12 h from 2025-09-18 15:58:00+00:00; +60 bp 12 h from 2026-06-23 16:26:00+00:00; +60 bp 12 h from 2026-08-24 18:22:00+00:00; +60 bp 12 h from 2026-09-30 15:37:00+00:00; +60 bp 12 h from 2026-11-21 21:33:00+00:00; +60 bp 12 h from 2025-12-09 23:54:00+00:00 |
| 20/40 | 7198/7200 | 3961/3961 | 3237/3239 | -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 20/50 (rule) | 7198/7200 | 3961/3961 | 3237/3239 | -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 20/75 | 6715/7200 | 3672/3961 | 3043/3239 | +60 bp 12 h from 2025-09-18 15:58:00+00:00; +60 bp 12 h from 2026-06-23 16:26:00+00:00; +60 bp 12 h from 2026-08-24 18:22:00+00:00; +60 bp 12 h from 2026-09-30 15:37:00+00:00; +60 bp 12 h from 2026-11-21 21:33:00+00:00; +60 bp 12 h from 2025-12-09 23:54:00+00:00 |
| 30/40 | 7198/7200 | 3961/3961 | 3237/3239 | -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 30/50 | 7195/7200 | 3959/3961 | 3236/3239 | +60 bp 12 h from 2025-10-11 02:16:00+00:00; -60 bp 12 h from 2024-11-27 11:11:00+00:00; -60 bp 12 h from 2026-11-21 04:32:00+00:00; -100 bp 12 h from 2026-10-29 21:36:00+00:00; -100 bp 12 h from 2026-10-30 02:07:00+00:00 |
| 30/75 | 6537/7200 | 3584/3961 | 2953/3239 | +60 bp 12 h from 2025-09-18 15:58:00+00:00; +60 bp 12 h from 2026-06-23 16:26:00+00:00; +60 bp 12 h from 2026-08-24 18:22:00+00:00; +60 bp 12 h from 2026-09-30 15:37:00+00:00; +60 bp 12 h from 2025-03-03 08:57:00+00:00; +60 bp 12 h from 2026-11-21 21:33:00+00:00 |

**Decision.** Pre-S3 false alarms 0.00/yr (<= 0.5: yes); detection of >= 60 bp, >= 12 h gaps 99.97% (100%: no). Rule not met. S3 (kill-only, descriptive): 0.00 false alarms/yr (within 0.5); S3-placed detection 99.94% (incomplete). The real test stays the note's forward one: <= 0.5 false alarms a year over the first 180 forward days with these thresholds frozen. Detection of a real failure cannot be measured here (no failed-venue data on the allowed hosts); the injected episodes are step offsets of the CEX.IO mid only.

**Reading of the miss (D-D3-10).** At the rule thresholds every pre-S3-placed injection of >= 60 bp lasting >= 12 h was detected (3961/3961); the only misses (2 of 7200) are -100 bp, 12-hour injections starting 2026-10-29 21:36 and 2026-10-30 02:07 (S3). They overlap a real multi-phase S3 episode, not a single offset (fix round 2 corrects the earlier account, which credited the 2026-10-30 00:00-03:30 +103 bp premium alone; table below): the CEX.IO premium against Bitstamp rises from +32 bp at 22:00 to +50 bp at 23:00 and +103 bp at 00:00-02:00 (+97 at 03:00), falls to +7 bp at 04:00 and -22/-23 bp at 05:00-06:00, and returns to +42 bp at 08:00 and +84.5 bp at 09:00. With the -100 bp injection the hourly composite gap is beyond -50 bp against both references only in 04:00-08:00 (5 hours) in both cases: the real +84.5 bp excursion at 09:00 brings the injected hour back to -10 to -16 bp and breaks the run; before it, the 00:00-03:00 premium cancels the first injection (22:00-23:00 hot, 2 hours), and after it the second injection has only 10:00-13:00 left (4 hours). The day's median never passes 20 bp (injected daily medians -8.3 to +2.3 bp). 

S3 hourly median gaps around the two misses (bp; fix round 2, b_D3_fix2.py, the medians and injection arithmetic of D3.2 itself; descriptive; "hot" = beyond -50 bp against Bitstamp and against adjusted Binance, the 6-hour branch needs 6 hot hours in a row):

| hour (UTC) | natural vs Bitstamp | natural vs adj. Binance | inj. from 2026-10-29 21:36: vs Bitstamp | vs adj. Binance | hot | inj. from 2026-10-30 02:07: vs Bitstamp | vs adj. Binance | hot |
|---|---|---|---|---|---|---|---|---|
| 2026-10-29 18:00 | +2.5 | +4.4 | +2.5 | +4.4 |  | +2.5 | +4.4 |  |
| 2026-10-29 19:00 | +0.8 | +1.6 | +0.8 | +1.6 |  | +0.8 | +1.6 |  |
| 2026-10-29 20:00 | +1.6 | +2.9 | +1.6 | +2.9 |  | +1.6 | +2.9 |  |
| 2026-10-29 21:00 | -0.2 | -0.6 | -26.7 | -29.3 |  | -0.2 | -0.6 |  |
| 2026-10-29 22:00 | +31.6 | +26.5 | -68.7 | -73.8 | yes | +31.6 | +26.5 |  |
| 2026-10-29 23:00 | +50.3 | +43.9 | -50.2 | -56.5 | yes | +50.3 | +43.9 |  |
| 2026-10-30 00:00 | +103.0 | +93.0 | +2.0 | -7.9 |  | +103.0 | +93.0 |  |
| 2026-10-30 01:00 | +103.0 | +92.3 | +2.0 | -8.6 |  | +103.0 | +92.3 |  |
| 2026-10-30 02:00 | +103.0 | +90.5 | +2.0 | -10.4 |  | +2.0 | -10.2 |  |
| 2026-10-30 03:00 | +97.3 | +82.5 | -3.7 | -18.3 |  | -3.7 | -18.3 |  |
| 2026-10-30 04:00 | +6.8 | -6.0 | -93.3 | -105.9 | yes | -93.3 | -105.9 | yes |
| 2026-10-30 05:00 | -22.0 | -34.0 | -121.8 | -133.6 | yes | -121.8 | -133.6 | yes |
| 2026-10-30 06:00 | -23.3 | -30.3 | -123.0 | -130.0 | yes | -123.0 | -130.0 | yes |
| 2026-10-30 07:00 | -1.0 | -7.1 | -101.0 | -107.0 | yes | -101.0 | -107.0 | yes |
| 2026-10-30 08:00 | +41.9 | +38.1 | -58.5 | -62.3 | yes | -58.5 | -62.3 | yes |
| 2026-10-30 09:00 | +84.5 | +81.1 | -9.6 | -11.9 |  | -16.3 | -19.8 |  |
| 2026-10-30 10:00 | +2.4 | +1.5 | +2.4 | +1.5 |  | -97.7 | -98.5 | yes |
| 2026-10-30 11:00 | +2.8 | +3.8 | +2.8 | +3.8 |  | -97.2 | -96.3 | yes |
| 2026-10-30 12:00 | -0.7 | -0.4 | -0.7 | -0.4 |  | -100.7 | -100.4 | yes |
| 2026-10-30 13:00 | +1.9 | +0.5 | +1.9 | +0.5 |  | -98.1 | -99.5 | yes |
| 2026-10-30 14:00 | +1.2 | -4.7 | +1.2 | -4.7 |  | +0.8 | -5.3 |  |

Longest run of hot hours: 5 h and 5 h (6 needed); the natural series' longest run beyond +50 bp is 4 h (00:00-03:00), so it raises no alarm. Daily medians, natural (vs Bitstamp / adj. Binance): 2026-10-29 +2.6 / +3.3, 2026-10-30 +2.3 / +0.5, 2026-10-31 +1.0 / +1.5; injected: 2026-10-29 +1.5 / +2.3, 2026-10-30 -0.2 / -4.8; 2026-10-30 -2.3 / -8.3 (bar 20 bp). These numbers agree with the verifier's independent recomputation.

The decision was pre-specified on all placements (D3.2's own text places injections "on any day"), so the registered verdict is **failed**. Section 14 also says that every number a decision rule reads on CEX.IO quotes comes from pre-S3 data and that S3 is kill-only, under which reading the rule is met on pre-S3 data and the S3 failure "is reported and blocks the proposal until reviewed". Both readings give the same consequence: L2a does not go to shadow without a review. The finding itself matters for the design: an execution-type offset of the opposite sign (the L1b condition) can mask a solvency-type gap, so L2a should not be read alone while an L1 offset is active. Flagged for owner or architect review; nothing was re-chosen.

## D3.3 venue_counterparty_risk-H3: venue diversification at size

V7ns daily returns (cex0) on the single venue (CEX.IO, whole capital) and on the split (half on CEX.IO at 0% + 2 bp; half on a second venue at 0.10% or 0.26% on every fill + 2 bp, 0.00006 BTC minimum). CEX.IO legs use CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) at every size (2.6's fixed-lot default at 1,000 USD reported beside). Stationary bootstrap, 5,000 paths of 10 years x 20 failure draws per venue; failures Poisson at rate p a year, independent across venues, each cutting that venue's balance by LGD. Pays iff CVaR5(split) >= 1.10 x CVaR5(single) and CAGR(single) - CAGR(split) <= 0.5 points (CAGR of the median 10-year terminal wealth).

### Returns from runs started 2014-01-01 (primary)

| capital | historical CAGR single | split 0.10% | split 0.26% | single, fixed 10 USD lot | bootstrap span | mean block (days) | no-failure CAGR single | split 0.10% | split 0.26% |
|---|---|---|---|---|---|---|---|---|---|
| 85 | 71.12% | 68.78% | 68.55% | - | 2014-01-02..2025-12-08 (4,359 d) | 10.0 | 70.63% | 68.39% | 68.24% |
| 1000 | 71.51% | 69.36% | 69.14% | 71.51% | 2014-01-02..2025-12-08 (4,359 d) | 10.0 | 72.40% | 70.22% | 70.49% |

| capital | p | LGD | single: median TW | CVaR5 | P(loss>50%) | CAGR | fee | split: median TW | CVaR5 | P(loss>50%) | CAGR | CVaR5 change | CAGR cost (pts) | pays | with transfer fee: pays |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | 1% | 50% | 16,671 | 605 | 0.0% | 69.53% | 0.10% | 14,753 | 553 | 0.0% | 67.47% | -8.6% | 2.06 | no | no |
| 85 | 1% | 50% | 16,671 | 605 | 0.0% | 69.53% | 0.26% | 14,717 | 580 | 0.0% | 67.43% | -4.1% | 2.10 | no | no |
| 85 | 1% | 100% | 14,306 | 0 | 9.5% | 66.96% | 0.10% | 13,592 | 359 | 0.9% | 66.11% | +inf (single 0) | 0.85 | no | no |
| 85 | 1% | 100% | 14,306 | 0 | 9.5% | 66.96% | 0.26% | 13,543 | 376 | 0.9% | 66.05% | +inf (single 0) | 0.91 | no | no |
| 85 | 2% | 50% | 15,572 | 548 | 0.0% | 68.38% | 0.10% | 13,900 | 517 | 0.0% | 66.48% | -5.5% | 1.90 | no | no |
| 85 | 2% | 50% | 15,572 | 548 | 0.0% | 68.38% | 0.26% | 13,872 | 543 | 0.0% | 66.45% | -0.9% | 1.94 | no | no |
| 85 | 2% | 100% | 10,967 | 0 | 18.1% | 62.58% | 0.10% | 11,726 | 80 | 3.2% | 63.67% | +inf (single 0) | -1.09 | yes | yes |
| 85 | 2% | 100% | 10,967 | 0 | 18.1% | 62.58% | 0.26% | 11,623 | 85 | 3.2% | 63.53% | +inf (single 0) | -0.95 | yes | yes |
| 85 | 5% | 50% | 12,696 | 404 | 0.0% | 64.98% | 0.10% | 11,673 | 420 | 0.0% | 63.60% | 4.0% | 1.38 | no | no |
| 85 | 5% | 50% | 12,696 | 404 | 0.0% | 64.98% | 0.26% | 11,642 | 441 | 0.0% | 63.55% | 9.3% | 1.42 | no | no |
| 85 | 5% | 100% | 4,040 | 0 | 39.1% | 47.13% | 0.10% | 7,204 | 0 | 15.4% | 55.89% | n/a (0 vs 0) | -8.76 | no | no |
| 85 | 5% | 100% | 4,040 | 0 | 39.1% | 47.13% | 0.26% | 7,212 | 0 | 15.4% | 55.91% | n/a (0 vs 0) | -8.78 | no | no |
| 1000 | 1% | 50% | 219,063 | 7,660 | 0.0% | 71.42% | 0.10% | 194,302 | 7,029 | 0.0% | 69.37% | -8.2% | 2.04 | no | no |
| 1000 | 1% | 50% | 219,063 | 7,660 | 0.0% | 71.42% | 0.26% | 196,713 | 7,412 | 0.0% | 69.58% | -3.2% | 1.83 | no | no |
| 1000 | 1% | 100% | 191,426 | 0 | 9.3% | 69.12% | 0.10% | 181,021 | 4,577 | 0.9% | 68.18% | +inf (single 0) | 0.94 | no | no |
| 1000 | 1% | 100% | 191,426 | 0 | 9.3% | 69.12% | 0.26% | 180,470 | 4,788 | 0.9% | 68.13% | +inf (single 0) | 0.99 | no | no |
| 1000 | 2% | 50% | 204,624 | 6,934 | 0.0% | 70.25% | 0.10% | 184,058 | 6,562 | 0.0% | 68.46% | -5.4% | 1.79 | no | no |
| 1000 | 2% | 50% | 204,624 | 6,934 | 0.0% | 70.25% | 0.26% | 185,034 | 6,914 | 0.0% | 68.55% | -0.3% | 1.70 | no | no |
| 1000 | 2% | 100% | 148,900 | 0 | 18.0% | 64.93% | 0.10% | 156,694 | 905 | 3.4% | 65.77% | +inf (single 0) | -0.84 | yes | yes |
| 1000 | 2% | 100% | 148,900 | 0 | 18.0% | 64.93% | 0.26% | 154,906 | 936 | 3.4% | 65.58% | +inf (single 0) | -0.65 | yes | yes |
| 1000 | 5% | 50% | 168,538 | 5,172 | 0.0% | 66.98% | 0.10% | 155,811 | 5,334 | 0.0% | 65.68% | 3.1% | 1.31 | no | no |
| 1000 | 5% | 50% | 168,538 | 5,172 | 0.0% | 66.98% | 0.26% | 155,614 | 5,602 | 0.0% | 65.66% | 8.3% | 1.33 | no | no |
| 1000 | 5% | 100% | 50,174 | 0 | 39.1% | 47.93% | 0.10% | 94,855 | 0 | 15.3% | 57.65% | n/a (0 vs 0) | -9.73 | no | no |
| 1000 | 5% | 100% | 50,174 | 0 | 39.1% | 47.93% | 0.26% | 93,974 | 0 | 15.3% | 57.51% | n/a (0 vs 0) | -9.58 | no | no |

2.6-default variant at 1,000 USD (single venue with the fixed 10 USD lot; decides nothing): pays p 1%/LGD 50%/0.10%: no, p 1%/LGD 50%/0.26%: no, p 1%/LGD 100%/0.10%: no, p 1%/LGD 100%/0.26%: no, p 2%/LGD 50%/0.10%: no, p 2%/LGD 50%/0.26%: no, p 2%/LGD 100%/0.10%: yes, p 2%/LGD 100%/0.26%: yes, p 5%/LGD 50%/0.10%: no, p 5%/LGD 50%/0.26%: no, p 5%/LGD 100%/0.10%: no, p 5%/LGD 100%/0.26%: no.

### Returns from runs started 2022-01-01 (sensitivity, decides nothing)

| capital | historical CAGR single | split 0.10% | split 0.26% | single, fixed 10 USD lot | bootstrap span | mean block (days) | no-failure CAGR single | split 0.10% | split 0.26% |
|---|---|---|---|---|---|---|---|---|---|
| 85 | 42.90% | 41.46% | 41.33% | - | 2022-01-02..2025-12-08 (1,437 d) | 10.0 | 42.68% | 41.28% | 41.08% |
| 1000 | 43.18% | 41.86% | 41.75% | 43.18% | 2022-01-02..2025-12-08 (1,437 d) | 10.0 | 42.81% | 41.72% | 41.52% |

| capital | p | LGD | single: median TW | CVaR5 | P(loss>50%) | CAGR | fee | split: median TW | CVaR5 | P(loss>50%) | CAGR | CVaR5 change | CAGR cost (pts) | pays | with transfer fee: pays |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | 1% | 50% | 2,757 | 301 | 0.0% | 41.61% | 0.10% | 2,540 | 303 | 0.0% | 40.46% | 0.4% | 1.16 | no | no |
| 85 | 1% | 50% | 2,757 | 301 | 0.0% | 41.61% | 0.26% | 2,520 | 306 | 0.0% | 40.35% | 1.5% | 1.27 | no | no |
| 85 | 1% | 100% | 2,545 | 0 | 9.4% | 40.48% | 0.10% | 2,363 | 200 | 0.9% | 39.45% | +inf (single 0) | 1.04 | no | no |
| 85 | 1% | 100% | 2,545 | 0 | 9.4% | 40.48% | 0.26% | 2,354 | 202 | 0.9% | 39.39% | +inf (single 0) | 1.09 | no | no |
| 85 | 2% | 50% | 2,587 | 265 | 0.0% | 40.71% | 0.10% | 2,388 | 279 | 0.0% | 39.59% | 5.4% | 1.12 | no | no |
| 85 | 2% | 50% | 2,587 | 265 | 0.0% | 40.71% | 0.26% | 2,387 | 283 | 0.0% | 39.59% | 6.7% | 1.13 | no | no |
| 85 | 2% | 100% | 2,151 | 0 | 18.1% | 38.14% | 0.10% | 2,066 | 53 | 3.2% | 37.58% | +inf (single 0) | 0.55 | no | no |
| 85 | 2% | 100% | 2,151 | 0 | 18.1% | 38.14% | 0.26% | 2,067 | 54 | 3.2% | 37.59% | +inf (single 0) | 0.55 | no | no |
| 85 | 5% | 50% | 2,115 | 183 | 0.1% | 37.91% | 0.10% | 2,014 | 220 | 0.1% | 37.24% | 20.0% | 0.67 | no | no |
| 85 | 5% | 50% | 2,115 | 183 | 0.1% | 37.91% | 0.26% | 1,994 | 223 | 0.0% | 37.10% | 21.5% | 0.81 | no | no |
| 85 | 5% | 100% | 1,088 | 0 | 39.2% | 29.04% | 0.10% | 1,378 | 0 | 15.4% | 32.13% | n/a (0 vs 0) | -3.09 | no | no |
| 85 | 5% | 100% | 1,088 | 0 | 39.2% | 29.04% | 0.26% | 1,371 | 0 | 15.5% | 32.06% | n/a (0 vs 0) | -3.02 | no | no |
| 1000 | 1% | 50% | 33,073 | 3,171 | 0.0% | 41.89% | 0.10% | 30,521 | 3,206 | 0.0% | 40.75% | 1.1% | 1.13 | no | no |
| 1000 | 1% | 50% | 33,073 | 3,171 | 0.0% | 41.89% | 0.26% | 30,448 | 3,223 | 0.0% | 40.72% | 1.6% | 1.17 | no | no |
| 1000 | 1% | 100% | 30,308 | 0 | 9.7% | 40.66% | 0.10% | 28,254 | 2,075 | 1.0% | 39.67% | +inf (single 0) | 0.98 | no | no |
| 1000 | 1% | 100% | 30,308 | 0 | 9.7% | 40.66% | 0.26% | 28,347 | 2,092 | 1.0% | 39.72% | +inf (single 0) | 0.94 | no | no |
| 1000 | 2% | 50% | 30,884 | 2,834 | 0.0% | 40.92% | 0.10% | 28,743 | 2,977 | 0.0% | 39.91% | 5.0% | 1.01 | no | no |
| 1000 | 2% | 50% | 30,884 | 2,834 | 0.0% | 40.92% | 0.26% | 28,900 | 2,994 | 0.0% | 39.99% | 5.6% | 0.93 | no | no |
| 1000 | 2% | 100% | 25,782 | 0 | 18.3% | 38.40% | 0.10% | 25,102 | 532 | 3.4% | 38.03% | +inf (single 0) | 0.37 | yes | yes |
| 1000 | 2% | 100% | 25,782 | 0 | 18.3% | 38.40% | 0.26% | 24,974 | 532 | 3.4% | 37.96% | +inf (single 0) | 0.44 | yes | no |
| 1000 | 5% | 50% | 25,522 | 2,001 | 0.1% | 38.26% | 0.10% | 24,550 | 2,370 | 0.0% | 37.72% | 18.4% | 0.54 | no | no |
| 1000 | 5% | 50% | 25,522 | 2,001 | 0.1% | 38.26% | 0.26% | 24,349 | 2,379 | 0.0% | 37.61% | 18.9% | 0.65 | no | no |
| 1000 | 5% | 100% | 12,439 | 0 | 39.4% | 28.67% | 0.10% | 16,671 | 0 | 15.5% | 32.49% | n/a (0 vs 0) | -3.82 | no | no |
| 1000 | 5% | 100% | 12,439 | 0 | 39.4% | 28.67% | 0.26% | 16,632 | 0 | 15.5% | 32.46% | n/a (0 vs 0) | -3.79 | no | no |

2.6-default variant at 1,000 USD (single venue with the fixed 10 USD lot; decides nothing): pays p 1%/LGD 50%/0.10%: no, p 1%/LGD 50%/0.26%: no, p 1%/LGD 100%/0.10%: no, p 1%/LGD 100%/0.26%: no, p 2%/LGD 50%/0.10%: no, p 2%/LGD 50%/0.26%: no, p 2%/LGD 100%/0.10%: yes, p 2%/LGD 100%/0.26%: yes, p 5%/LGD 50%/0.10%: no, p 5%/LGD 50%/0.26%: no, p 5%/LGD 100%/0.10%: no, p 5%/LGD 100%/0.26%: no.

**Reading.** The split pays in 4 of 24 primary rows. 85 USD at 0.10%: pays in 1/6 (p, LGD) cells; 85 USD at 0.26%: pays in 1/6 (p, LGD) cells; 1000 USD at 0.10%: pays in 1/6 (p, LGD) cells; 1000 USD at 0.26%: pays in 1/6 (p, LGD) cells. A row in the venue decision table is an owner decision (2.12); eligibility for a second venue is the owner's and is not assumed.

- **Why the split costs about 2 CAGR points at either fee.** The second half pays fees on every fill, and V7ns's range bid stops paying once fees are not zero: L's own benchmarks give V7ns at 1,000 USD 71.48% (cex0), 66.82% (cex10) and 66.40% (cex25) CAGR 2014-01-01..2025-12-08, below v7z at cex10 (67.61%). So the second venue loses about 4.7 points on its half, nearly the same at 0.10% and 0.26%, and the split costs about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) before any failure. That is far above the 0.5-point bar, so the split can pay only where failures are large and frequent enough to lift the split's median CAGR.
- **Where the CVaR rule cannot see the effect.** At LGD 100% the single venue's 5% CVaR is 0 whenever its 10-year failure probability exceeds 5% (p >= 1%). At p 5% the split's CVaR5 is 0 too (both venues fail inside 10 years in about 15% of paths), so the rule as written cannot show an improvement even though the split's median CAGR is about 9 points higher and P(loss > 50%) falls from about 39% to 15%. The verdict follows the rule as written; this limitation is reported, not repaired.
- **85 vs 1,000 USD: H3 as worded is not supported.** The note expected the split to pay at 1,000 USD and not at 85 USD; in the primary run the same rows pay at both sizes (p 2%/LGD 100%, both fees), because bootstrapping 2014-2025 returns mixes in years when the account was large against the minimum. The register's "passed" is the pre-set bookkeeping (the split pays in at least one row); it does not support the hypothesis as worded. In the 2022-start sensitivity (a small account at today's prices; decides nothing) the split pays in 0/12 rows at 85 USD, 2/12 rows at 1000 USD (p 2%/LGD 100%/0.10%; p 2%/LGD 100%/0.26%), which is the pattern the note expected (pays at 1,000 USD only where failures are severe, never at 85 USD). Across the 8 replicate seeds (D-D3-13) the 2022-start rows at p 2%/LGD 100% pay in 85 USD 0.10%: 2/8, 85 USD 0.26%: 2/8, 1000 USD 0.10%: 6/8, 1000 USD 0.26%: 4/8 replicates, so this pattern is itself within Monte Carlo noise.

### Monte Carlo error of the primary rows (fix round 2, D-D3-13; decides nothing)

8 replicate seeds per capital (registered seed + 1000 r, r = 1..8; the same 5,000 paths x 20 failure draws; D3.d33_boot itself; replicate 0 = the registered seed, reproduced exactly, max difference 0.0e+00). CAGR cost in points (single - split, median 10-year terminal wealth); the registered seed's verdict stands.

| capital | p | LGD | fee | CVaR5 change (registered) | CAGR cost: registered | replicate mean | SD | min | max | pays: registered | pays in replicates | label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | 1% | 50% | 0.10% | -8.6% | 2.06 | 2.09 | 0.15 | 1.90 | 2.35 | no | 0/8 |  |
| 85 | 1% | 50% | 0.26% | -4.1% | 2.10 | 2.24 | 0.23 | 1.96 | 2.63 | no | 0/8 |  |
| 85 | 1% | 100% | 0.10% | +inf (single 0) | 0.85 | 0.78 | 0.19 | 0.37 | 0.96 | no | 1/8 | within Monte Carlo noise of the 0.5-point bar (pays in 1 of 8 replicates) |
| 85 | 1% | 100% | 0.26% | +inf (single 0) | 0.91 | 0.94 | 0.26 | 0.48 | 1.25 | no | 1/8 | within Monte Carlo noise of the 0.5-point bar (pays in 1 of 8 replicates) |
| 85 | 2% | 50% | 0.10% | -5.5% | 1.90 | 1.89 | 0.16 | 1.57 | 2.03 | no | 0/8 |  |
| 85 | 2% | 50% | 0.26% | -0.9% | 1.94 | 1.96 | 0.24 | 1.63 | 2.23 | no | 0/8 |  |
| 85 | 2% | 100% | 0.10% | +inf (single 0) | -1.09 | -0.94 | 0.28 | -1.35 | -0.68 | yes | 8/8 | pays only through the median shift at p 2%/LGD 100%; friction before failure about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 85 | 2% | 100% | 0.26% | +inf (single 0) | -0.95 | -0.82 | 0.33 | -1.27 | -0.29 | yes | 8/8 | pays only through the median shift at p 2%/LGD 100%; friction before failure about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 85 | 5% | 50% | 0.10% | 4.0% | 1.38 | 1.35 | 0.12 | 1.11 | 1.47 | no | 0/8 |  |
| 85 | 5% | 50% | 0.26% | 9.3% | 1.42 | 1.46 | 0.15 | 1.21 | 1.69 | no | 0/8 |  |
| 85 | 5% | 100% | 0.10% | n/a (0 vs 0) | -8.76 | -9.60 | 0.55 | -10.34 | -8.73 | no | 0/8 |  |
| 85 | 5% | 100% | 0.26% | n/a (0 vs 0) | -8.78 | -9.52 | 0.56 | -10.17 | -8.61 | no | 0/8 |  |
| 1000 | 1% | 50% | 0.10% | -8.2% | 2.04 | 1.93 | 0.16 | 1.57 | 2.07 | no | 0/8 |  |
| 1000 | 1% | 50% | 0.26% | -3.2% | 1.83 | 1.93 | 0.22 | 1.72 | 2.39 | no | 0/8 |  |
| 1000 | 1% | 100% | 0.10% | +inf (single 0) | 0.94 | 0.60 | 0.12 | 0.37 | 0.74 | no | 2/8 | within Monte Carlo noise of the 0.5-point bar (pays in 2 of 8 replicates) |
| 1000 | 1% | 100% | 0.26% | +inf (single 0) | 0.99 | 0.62 | 0.16 | 0.44 | 0.87 | no | 2/8 | within Monte Carlo noise of the 0.5-point bar (pays in 2 of 8 replicates) |
| 1000 | 2% | 50% | 0.10% | -5.4% | 1.79 | 1.80 | 0.09 | 1.63 | 1.93 | no | 0/8 |  |
| 1000 | 2% | 50% | 0.26% | -0.3% | 1.70 | 1.76 | 0.17 | 1.52 | 2.02 | no | 0/8 |  |
| 1000 | 2% | 100% | 0.10% | +inf (single 0) | -0.84 | -0.94 | 0.13 | -1.18 | -0.76 | yes | 8/8 | pays only through the median shift at p 2%/LGD 100%; friction before failure about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 1000 | 2% | 100% | 0.26% | +inf (single 0) | -0.65 | -0.88 | 0.17 | -1.11 | -0.54 | yes | 8/8 | pays only through the median shift at p 2%/LGD 100%; friction before failure about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 1000 | 5% | 50% | 0.10% | 3.1% | 1.31 | 1.22 | 0.12 | 1.08 | 1.48 | no | 0/8 |  |
| 1000 | 5% | 50% | 0.26% | 8.3% | 1.33 | 1.27 | 0.16 | 1.08 | 1.63 | no | 0/8 |  |
| 1000 | 5% | 100% | 0.10% | n/a (0 vs 0) | -9.73 | -9.37 | 0.39 | -9.97 | -8.95 | no | 0/8 |  |
| 1000 | 5% | 100% | 0.26% | n/a (0 vs 0) | -9.58 | -9.31 | 0.41 | -9.83 | -8.80 | no | 0/8 |  |

No-failure friction (single - split CAGR before any failure, points; registered seed, replicate mean +- SD): 85 USD: 0.10% 2.23 (replicates 2.29 +- 0.12), 0.26% 2.39 (replicates 2.39 +- 0.21); 1000 USD: 0.10% 2.18 (replicates 2.10 +- 0.17), 0.26% 1.91 (replicates 2.13 +- 0.19). Historical full-sample friction (2014-01-01..2025-12-08): 85 USD 2.34 / 2.57, 1,000 USD 2.14 / 2.36 (0.10% / 0.26%).

**Venue decision table (owner decision, 2.12; eligibility for a second venue is not assumed).** Rows where the split pays under the registered rule:

| capital | p | LGD | fee | single: median TW / P(loss > 50%) | split: median TW / P(loss > 50%) | CVaR5 single / split | CAGR cost: registered (replicate range) | label |
|---|---|---|---|---|---|---|---|---|
| 85 | 2% | 100% | 0.10% | 10,967 / 18.1% | 11,726 / 3.2% | 0 / 80 | -1.09 (-1.35 to -0.68) | pays only through the median shift at p 2%/LGD 100% (single-venue failures pull its median down; CVaR5 single is 0, counted as +inf); friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 85 | 2% | 100% | 0.26% | 10,967 / 18.1% | 11,623 / 3.2% | 0 / 85 | -0.95 (-1.27 to -0.29) | pays only through the median shift at p 2%/LGD 100% (single-venue failures pull its median down; CVaR5 single is 0, counted as +inf); friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 1000 | 2% | 100% | 0.10% | 148,900 / 18.0% | 156,694 / 3.4% | 0 / 905 | -0.84 (-1.18 to -0.76) | pays only through the median shift at p 2%/LGD 100% (single-venue failures pull its median down; CVaR5 single is 0, counted as +inf); friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |
| 1000 | 2% | 100% | 0.26% | 148,900 / 18.0% | 154,906 / 3.4% | 0 / 936 | -0.65 (-1.11 to -0.54) | pays only through the median shift at p 2%/LGD 100% (single-venue failures pull its median down; CVaR5 single is 0, counted as +inf); friction before any failure is about 2 points (1.9-2.4 in the bootstrap without failures, 2.1-2.6 on the historical path) |

The p 1%/LGD 100% rows (no pay in the registered seed) sit within Monte Carlo noise of the 0.5-point bar: 85 USD 0.10%: registered 0.85, replicate mean 0.78 (0.37 to 0.96), pays in 1 of 8; 85 USD 0.26%: registered 0.91, replicate mean 0.94 (0.48 to 1.25), pays in 1 of 8; 1000 USD 0.10%: registered 0.94, replicate mean 0.60 (0.37 to 0.74), pays in 2 of 8; 1000 USD 0.26%: registered 0.99, replicate mean 0.62 (0.44 to 0.87), pays in 2 of 8. At 1,000 USD the registered seed's values lie above every replicate's. On mean terminal wealth both arms get the same failure discount (failures are independent of returns), so on the mean the split always trails by its friction; the paying rows rest on the median of a distribution with an 18% chance of losing more than half the account on the single venue.

## D3.4 continuous_learning-H8: change detector on venue quality

Hourly streams: mean log CEX.IO half-spread and the median CEX.IO - Bitstamp mid basis (bp), each minus its trailing 168-hour median and divided by its SD over the calm hours of the fit window (spread 0.8051, basis 1.423 bp). Calm hours (no L1 condition within 24 h): pre-S3 10,301, fit 6,487, S3 8,398; L1 hours flagged: L1a 19, L1b 9, L1c 9.

| design | spread | basis (per side) |
|---|---|---|
| planted change in SD units (delta) | 0.861 | 14.052 |
| k cap (1-year design attainable) | 3.505 | 3.686 |
| capped | no | yes |
| CUSUM k / h (Brook-Evans) | 0.430 / 8.235 | 3.686 / 0.173 |
| Gaussian ARL0 at h (hours) | 8,766 | 17,532 |
| Siegmund's h (reference) / its ARL at the used h | 8.229 / 8,812 | 0.608 / 711 |
| e-CUSUM shifts / threshold c (hours) | 0.430, 0.861, 1.722 / 8,766 | 3.686, 7.371, 14.742 / 17,532 |

**Implementation check on iid N(0, 1) (outcome-free):** cusum_spread ARL0 0.991 y, median delay at the planted shift 17.0 h; cusum_basis ARL0 0.982 y, median delay at the planted shift 1.0 h; ecusum_spread ARL0 7.491 y, median delay at the planted shift 24.0 h; ecusum_basis ARL0 20.202 y, median delay at the planted shift 1.0 h.

**Realized ARL0** (5,000 stationary-bootstrap paths of one year from the calm hours; alarms with restart):

| detector | pre-S3 calm: ARL0 (years) | alarms | P(alarm within 1 y) | S3 calm (kill-only): ARL0 (years) |
|---|---|---|---|---|
| cusum_spread | 0.013 | 387,643 | 100.0% | 0.007 |
| cusum_basis | 0.006 | 769,952 | 100.0% | 0.015 |
| ecusum_spread | 0.013 | 393,464 | 99.9% | 0.008 |
| ecusum_basis | 0.009 | 568,348 | 100.0% | 0.015 |

(mean block pre-S3 240 h over 10,301 calm hours; S3 240 h over 8,398.)

**Planted changes** (1,000 per type at random hours over the whole series; zero-state detector from the planted hour; confounded = the unplanted series alarms first):

| change / detector | placements | confounded | median delay (h) | within 24 h | within 72 h | detected in 14 d | 90th pct delay (h) | pre-S3 placed: median | S3 placed: median |
|---|---|---|---|---|---|---|---|---|---|
| spread_x2/cusum | 1000 | 50 | 19.0 | 73.1% | 91.2% | 95.4% | 62.0 | 20.0 | 17.0 |
| spread_x2/ecusum | 1000 | 55 | 28.0 | 36.2% | 87.5% | 94.1% | 95.0 | 28.0 | 23.0 |
| spread_x2/fixed_l1c | 1000 | 25 | inf | 0.5% | 0.8% | 1.9% | inf | inf | inf |
| basis_+20/cusum | 1000 | 17 | 1.0 | 100.0% | 100.0% | 100.0% | 1.0 | 1.0 | 1.0 |
| basis_+20/ecusum | 1000 | 5 | 1.0 | 100.0% | 100.0% | 100.0% | 1.0 | 1.0 | 1.0 |
| basis_-20/cusum | 1000 | 14 | 1.0 | 100.0% | 100.0% | 100.0% | 1.0 | 1.0 | 1.0 |
| basis_-20/ecusum | 1000 | 9 | 1.0 | 100.0% | 100.0% | 100.0% | 1.0 | 1.0 | 1.0 |

**Historical alarms on the real series** (24-hour episodes; pre-S3 1.18 y, S3 1.00 y; S3 alarms are reviewed descriptively and are never evidence for the design):

| detector | pre-S3 alarms | per year | episodes | S3 alarms | per year | episodes | after 2026-11-21 | up / down alarms |
|---|---|---|---|---|---|---|---|---|
| cusum_spread | 92 | 77.9 | 16 | 145 | 145.0 | 42 | 1 | 237 / 0 |
| cusum_basis | 182 | 154.1 | 25 | 110 | 110.0 | 36 | 5 | 132 / 160 |
| ecusum_spread | 93 | 78.8 | 15 | 138 | 138.0 | 33 | 1 | 231 / 0 |
| ecusum_basis | 135 | 114.3 | 29 | 110 | 110.0 | 35 | 5 | 113 / 132 |
| fixed L1c (spread > 25 bp, 3 h), descriptive | | | 0 | | | 2 | | |

- cusum_spread: S3 episode starts (42): 2026-01-19 06:00, 2026-01-31 20:00, 2026-02-24 00:00, 2026-03-19 12:00, 2026-03-29 09:00, 2026-03-30 18:00, 2026-04-04 00:00, 2026-04-08 02:00, 2026-04-17 18:00, 2026-05-20 12:00, 2026-06-02 19:00, 2026-06-14 05:00, 2026-06-23 14:00, 2026-06-24 15:00, 2026-06-28 10:00, 2026-07-02 08:00, 2026-07-04 10:00, 2026-07-09 19:00, 2026-07-25 08:00, 2026-08-01 15:00, 2026-08-08 11:00, 2026-08-11 14:00, 2026-08-15 09:00, 2026-08-16 12:00, 2026-08-21 10:00, 2026-08-22 21:00, 2026-08-30 02:00, 2026-09-05 12:00, 2026-09-08 23:00, 2026-09-13 23:00, 2026-09-21 14:00, 2026-10-03 00:00, 2026-10-04 05:00, 2026-10-10 22:00, 2026-10-17 11:00, 2026-10-24 09:00, 2026-10-25 10:00, 2026-11-13 08:00, 2026-11-14 16:00, 2026-11-18 22:00 ...
- cusum_basis: S3 episode starts (36): 2026-01-01 05:00, 2026-02-05 22:00, 2026-02-11 22:00, 2026-02-21 09:00, 2026-03-07 02:00, 2026-03-14 19:00, 2026-03-29 05:00, 2026-04-18 11:00, 2026-04-29 16:00, 2026-05-08 09:00, 2026-05-16 10:00, 2026-05-25 08:00, 2026-06-04 16:00, 2026-06-13 07:00, 2026-06-23 11:00, 2026-07-02 08:00, 2026-07-05 10:00, 2026-07-10 07:00, 2026-07-25 11:00, 2026-08-01 09:00, 2026-08-15 18:00, 2026-08-18 10:00, 2026-08-31 12:00, 2026-09-06 10:00, 2026-09-21 12:00, 2026-10-15 06:00, 2026-10-19 02:00, 2026-10-29 23:00, 2026-11-14 22:00, 2026-11-19 02:00, 2026-11-20 03:00, 2026-11-23 22:00, 2026-11-25 19:00, 2026-11-27 05:00, 2026-12-05 03:00, 2026-12-06 15:00
- ecusum_spread: S3 episode starts (33): 2026-01-19 07:00, 2026-01-31 20:00, 2026-02-24 01:00, 2026-03-29 15:00, 2026-04-02 01:00, 2026-04-04 14:00, 2026-04-08 02:00, 2026-04-17 18:00, 2026-06-02 19:00, 2026-06-14 05:00, 2026-06-23 14:00, 2026-06-24 15:00, 2026-06-28 14:00, 2026-07-02 15:00, 2026-07-25 08:00, 2026-08-01 15:00, 2026-08-08 11:00, 2026-08-15 09:00, 2026-08-16 13:00, 2026-08-21 10:00, 2026-08-30 06:00, 2026-09-05 20:00, 2026-09-14 05:00, 2026-09-21 14:00, 2026-10-03 00:00, 2026-10-04 05:00, 2026-10-11 00:00, 2026-10-17 20:00, 2026-10-24 23:00, 2026-11-13 09:00, 2026-11-18 22:00, 2026-11-20 18:00, 2026-12-05 07:00
- ecusum_basis: S3 episode starts (35): 2025-12-27 09:00, 2025-12-29 20:00, 2026-01-01 05:00, 2026-02-05 22:00, 2026-02-11 22:00, 2026-02-21 09:00, 2026-03-07 02:00, 2026-03-14 19:00, 2026-03-29 05:00, 2026-04-18 11:00, 2026-04-29 16:00, 2026-05-09 03:00, 2026-05-16 10:00, 2026-05-25 08:00, 2026-06-04 15:00, 2026-06-13 08:00, 2026-06-23 13:00, 2026-07-02 01:00, 2026-07-25 11:00, 2026-08-04 09:00, 2026-08-11 04:00, 2026-08-15 19:00, 2026-09-06 11:00, 2026-09-21 12:00, 2026-10-03 23:00, 2026-10-19 02:00, 2026-10-29 23:00, 2026-11-14 22:00, 2026-11-19 02:00, 2026-11-20 03:00, 2026-11-23 20:00, 2026-11-25 19:00, 2026-11-27 05:00, 2026-12-05 03:00, 2026-12-06 15:00

Named S3 episodes (descriptive): 2026-10-29: alarm episode in cusum_basis, ecusum_basis; 2026-10-30: alarm episode in cusum_basis, ecusum_basis; 2026-11-21: alarm episode in cusum_basis.

**Fix round 1 (D-D3-9).** The registered run read staleness from lib.cex_quotes, which is 0 on every row under pandas 3.0.5, so its calm set never excluded an L1a hour. With the corrected copy (b_D3_fix1.py; maximum staleness 322 min, 0.89% of minutes stale for >= 15 min), L1a flags 19 hours (run 1: 0); calm hours pre-S3 10,301 (run 1 10,302), fit 6,487 (6,487), S3 8,398 (8,455). The scales and the design are unchanged; realized ARL0 pre-S3 run 1 -> fix: cusum_spread 0.0129 -> 0.0129 y; cusum_basis 0.0065 -> 0.0065 y; ecusum_spread 0.0127 -> 0.0127 y; ecusum_basis 0.0088 -> 0.0088 y. Both arms were rerun and counted as variant trials; every number in this section is from the fix round. Neither verdict changed.

**Why the calibration fails (post-run descriptive diagnostics, decide nothing; out/D3/D3_4_diagnostics_posthoc.json).** The standardized streams are far from the Gaussian iid model the design assumes:

| stream / calm hours | n | SD | excess kurtosis | share beyond 3 SD (Gaussian 0.27%) | beyond 3.69 SD (Gaussian 0.023%) | lag-1 autocorr. | lag-24 autocorr. |
|---|---|---|---|---|---|---|---|
| spread/fit_calm | 6,487 | 1.00 | 51.6 | 1.88% | 1.66% | 0.92 | 0.65 |
| spread/pre_calm | 10,301 | 1.17 | 20.3 | 3.39% | 1.93% | 0.81 | 0.45 |
| spread/S3_calm | 8,398 | 1.29 | 3.5 | 3.63% | 1.73% | 0.55 | 0.13 |
| basis/fit_calm | 6,487 | 1.00 | 1,966.7 | 0.28% | 0.23% | 0.54 | 0.02 |
| basis/pre_calm | 10,301 | 1.52 | 444.8 | 3.12% | 1.94% | 0.38 | 0.04 |
| basis/S3_calm | 8,398 | 1.29 | 7.2 | 2.55% | 0.98% | 0.22 | 0.06 |

Median hourly CEX.IO spread by quarter (bp): 2024-07 8.02, 2024-10 7.02, 2025-01 0.01, 2025-04 0.01, 2025-07 0.97, 2025-10 4.48, 2026-01 1.52, 2026-04 1.58, 2026-07 0.02, 2026-10 0.84. The spread regime moved from about 7 bp (Q4 2024) to one tick (H1 2025, the fit window) and back to 1-4.5 bp (H2 2025), so the scale fitted on the one-tick months understates the held-out noise (SD 1.17 and 1.52 on all pre-S3 calm hours), and threshold exceedances are 70-85 times the Gaussian rate. The real-series alarm rates agree with the bootstrap (about 78 spread and 154 basis alarms a year pre-S3), so the miss is in the streams, not in the bootstrap. Calibrating thresholds on the bot's own bootstrapped series (continuous_learning-R6) would be a new design; a failed test is not retried in V0.11 (2.12).

**The e-CUSUM arm's ARL band was unattainable by design (fix round 2, D-D3-12).** Its threshold c was set equal to the design ARL (8,766 h for the spread, 17,532 h per basis side), which is the e-detector's finite-sample lower bound on ARL0, not a value calibrated to give an ARL0 of 1 year. The batch's own outcome-free check on iid N(0, 1) paths gives e-CUSUM ARL0 7.49 y (spread) and 20.2 y (basis), outside [0.7, 1.5] y even on ideal data (the CUSUM arm, calibrated by the Brook-Evans chain, gives 0.99 and 0.98 y). So the e-CUSUM arm could not have passed on any data; on the real streams it fails on the other side by about two orders of magnitude (ARL0 0.009-0.013 y), so the verdict does not depend on this. Any re-test needs a c calibrated to the 1-year band and a new PREREG (2.12: a failed test is not retried in V0.11).

**Decision, CUSUM.** ARL0 spread 0.013 y (in [0.7, 1.5]: no), basis 0.006 y (no); median delay for the planted 2x spread 19.0 h (<= 24: yes). Rule not met. S3 (kill-only): ARL0 spread 0.007 y, basis 0.015 y, delay 17.0 h (would fail).

**Decision, e-CUSUM.** ARL0 spread 0.013 y (in [0.7, 1.5]: no), basis 0.009 y (no); median delay for the planted 2x spread 28.0 h (<= 24: no). Rule not met. S3 (kill-only): ARL0 spread 0.008 y, basis 0.015 y, delay 23.0 h (would fail). The band was unattainable by design (above).

## Choices PREREG leaves open (fixed before the run; b_D3.py docstring)

- **D-D3-1 (common).** Quote grid every UTC minute from 2024-09-30 00:00 to the last CEX.IO quote minute; gap definitions are the source note's (venue_counterparty_risk.md Q3/Q5, its scratch scripts read as text, never imported): Binance USD-adjusted by the trailing 24-hour median of the hourly Bitstamp/Binance ratio; "against the composite, same sign" = beyond the level against Bitstamp and against adjusted Binance with the same sign; Bitstamp alone where Binance has no value (it ends 2026-11-30, S3 only).
- **D-D3-2 (D3.2).** Daily median over >= 720 minutes, hourly medians over >= 30 minutes; the 6-hour branch on hourly medians (the note's computation) with one sign through the run; 24-hour episode merge; "6 to 72 hours" as the grid 6, 12, 18, 24, 36, 48, 72 h; 300 random starts per (amplitude, sign, duration) over the whole quote span (any day, section 14); an injection shifts bid and ask by the same factor; a detection at a time when the uninjected series alarms is not credited; detection window ends with the UTC day in which the episode ends.
- **D-D3-3 (D3.4).** Hourly streams (mean log half-spread with a 1e-7 floor, crossed minutes dropped; median gap vs Bitstamp); trailing 168-hour median baseline; scale = SD over the fit window's calm hours; calm = no L1a/L1b/L1c condition of the note's Q5 within 24 h; design ARL0 1 year = 8,766 hourly observations; CUSUM k = delta/2 (capped so that a 1-year Gaussian design exists) and h by the Brook-Evans Markov chain (Siegmund reported beside; development on synthetic iid paths showed Siegmund's approximation misses by about 40% at the basis stream's large k, so the exact chain was adopted before any real run); e-CUSUM = mixture over {d/2, d, 2d} with threshold c = the design ARL (per side 17,532 h on the two-sided basis), the e-detector's finite-sample bound; restart after alarms; stationary bootstrap of calm hours (block >= 240 h, 2.8's 10-day floor); planted changes on the real series with the baseline recomputed, zero-state start, 14-day horizon, confounded plants left out (count reported).
- **D-D3-4 (D3.1).** Cap = the money put in so far (the owner's cap is unknown); swept BTC stays in the core's position off the venue (out_of_box-H15V); check at month or quarter ends; only on-venue BTC is swept and the alert tests the sweepable amount against B*; a core sell of off-venue BTC forces a re-deposit of all swept BTC with a 0.000075 BTC network-fee proxy and the deficit sold `delay` days later (1 or 3 days: PREREG names the delay as an input without a value); loss avoided at rate p x LGD a year on the off-venue value; "alerts <= 4 a year" read strictly: sweeps + re-deposit requests in every calendar year; "never alerts below break-even" read at the alert (ex-post diagnostic reported, decides nothing).
- **D-D3-5 (D3.3).** Second venue charged its taker fee on every fill (maker included) + 2 bp, as the engine's cex10/cex25 levels, with a 0.00006 BTC minimum and no USD floor; failures Poisson at rate p a year; a failure keeps 1 - LGD of that venue's balance, which carries on at the same costs; no rebalancing between venues and no deposits (so only failure counts matter); CVaR5 = mean of the lowest 5% of terminal wealth; CAGR = that of the median terminal wealth; a 0-vs-0 CVaR (both venues likely to fail inside 10 years at LGD 100%) cannot show a 10% improvement and does not pay; sensitivities (transfer fee, 2.6 default lot, 2022 start) decide nothing.

## Deviations (2.14)

- **D-D3-6 (D3.3 minimum at 1,000 USD).** PREREG 2.6 makes the fixed 10 USD lot the default at 1,000 USD. D3.3 compares venues by their own lot rules, so its primary run applies CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) to every CEX.IO leg at both sizes, the single venue included (the same rule on both sides of the comparison); the 2.6 default (single venue at 1,000 USD with the fixed lot) is reported beside and decides nothing. Decided before the run.
- **D-D3-7 (D3.1 owner cap).** The decision rule needs a cap, which is the owner's choice and unknown; the run uses the money put in so far (D-D3-4). The B* table itself does not depend on the cap; the alert counts and EV do. A different owner cap changes the per-cell results and would need its own run.
- **D-D3-8 (downloads).** none: no download was needed (all inputs are on disk), so the download log is unchanged.
- **D-D3-9 (bug after the run: lib.cex_quotes staleness; fix round 1).** lib.cex_quotes computes stale_min from index.asi8 // 60e9, which assumes nanoseconds; under pandas 3.0.5 the quote index is datetime64[s], so stale_min is 0 on every row (B1's report had noted it in passing; I missed that before the run). Only D3.4 reads staleness (its L1a calm condition). lib.py is not edited: b_D3_fix1.py holds a corrected copy (minutes from Timedelta) and reruns both D3.4 arms, counted as variant trials (2.9, 2.14). The calm set lost 1 pre-S3 hour and 57 S3 hours; scales, designs and verdicts are unchanged. For the owner/coordinator: lib.cex_quotes' stale_min column and lib.replay_book's t (asi8 // 1e9) are wrong under pandas 3 for any batch that uses them. B5 computes its own staleness from the minute OHLC and is not affected; batches not yet run that read the staleness column or the replay book (the CEX.IO-quote entries D10.4 and D11.1, and the guard tests D9.6 and D10.5 that use the replay book) should use a corrected copy.
- **D-D3-10 (D3.2 decision reading).** D3.2 places injections "on any day" and asks for 100% detection; section 14 says decision numbers on CEX.IO quotes come from pre-S3 data, with S3 kill-only. The pre-set code read all placements, and the verdict is failed (2 misses, both S3-placed and masked by the real multi-phase episode of 2026-10-29 22:00..2026-10-30 09:00; fix round 2 corrected the account of the masking, D3.2 section). Under section 14's reading the rule is met on pre-S3 data and the S3 failure blocks the proposal until reviewed. The consequence is the same (no shadow alarm without review). Both readings are reported; nothing was re-chosen.
- **D-D3-11 (D3.1 condition (iii) read on realized outcomes; fix round 2).** PREREG's D3.1 metric is "expected loss avoided minus fees" and its rule asks for "positive expected value". The registered code (D-D3-4) also subtracted the realized delay cost of each re-deposit on the in-sample path (deficit x (P_t - P_t+delay)), a path-dependent outcome, and this was not logged as a deviation. It decided (iii) in 7 of 32 cells (the quarterly 1-day cells except p 5%/LGD 100%, EV -28,273 to -2,687 USD with EV before the delay cost positive). Fix round 2 (b_D3_fix2.py) reads (iii) on expected values: expected loss avoided - sweep fees - re-deposit fees - E[delay cost], with E[delay cost] = 0 under a driftless price; the realized delay cost, its driftless SD and the registered EV are reported beside. D3.1 was rerun to get the per-event deficits (same paths and replay; every stored number reproduced exactly) and counted as a variant trial. (iii) now holds in every cell on both paths; (ii) fails in every cell, so the verdict (failed, 0 of 32) is unchanged.
- **D-D3-12 (D3.4 e-CUSUM threshold not calibrated to the band; found after the run, no rerun).** D-D3-3 set the e-CUSUM threshold c equal to the design ARL, which is the e-detector's lower bound on ARL0, not a value calibrated to an ARL0 of 1 year; the batch's own outcome-free iid N(0, 1) check gives ARL0 of 7.5 y (spread) and 20.2 y (basis), so the arm could not meet [0.7, 1.5] y on any data. The verdict (failed, by about two orders of magnitude on the other side) does not depend on it. Not rerun: a recalibrated c would be a new design chosen after the outcome; any re-test needs a new PREREG (2.12).
- **D-D3-13 (D3.3 Monte Carlo error; fix round 2).** The registered D3.3 run used one seed per (start, capital) and reported no Monte Carlo error. Fix round 2 adds 8 replicate seeds (registered seed + 1000 r, fixed before the run; same 5,000 paths x 20 failure draws), counted as a variant trial that decides nothing: the registered seed's verdict stands (nothing is re-chosen, 2.13). The 4 paying rows pay in every replicate; the p 1%/LGD 100% rows are within Monte Carlo noise of the 0.5-point bar (registered cost 0.94 and 0.99 points at 1,000 USD, paying in 2 of 8 replicates each; 0.85 and 0.91 at 85 USD, paying in 1 of 8 each).
- **D-D3-14 (vault-open count convention; fix round 2).** The registered run counted one vault_open for the batch (2.9's literal wording), although fix round 1 and its post-run diagnostics (b_D3_diag.py) read S3 again. Most batches with fix rounds count one opening per run that reads S3 (B1, B3, B4, B6, B7, D12), which feeds the program-level count behind the D6.3 contamination discount. Fix round 2 therefore added 'vault opened: research_V0.11 D3 fix round 1' and, because its own D3.2 check reads S3 quotes, 'vault opened: research_V0.11 D3 fix round 2'. Counting more openings is the conservative direction; the coordinator may collapse them if one opening per batch is chosen.

## Trial records (2.9)

out/trials.jsonl, written through trials.Trials (lib.Register). Batch D3 lines:

| kind | family | name | status | n | note | key (first 16) |
|---|---|---|---|---|---|---|
| test | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | registered |  |  | 69a7f1be0e1f21eb |
| test | deterministic | D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm L2a (batch D3) | registered |  |  | 3d8402c29b78957b |
| test | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | registered |  |  | ec2673266c6a12f4 |
| test | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | registered |  |  | c169c93d684d3f2c |
| test | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | registered |  |  | e1c95da7b07876ab |
| vault_open | vault_2025 | vault opened: research_V0.11 D3 | ran |  |  | vault_open|resea |
| test | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | ran | 32 |  | 69a7f1be0e1f21eb |
| test | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | failed | 32 | 0 of 32 (p, LGD, frequency, delay) cells meet the rule on both balance paths | 69a7f1be0e1f21eb |
| test | deterministic | D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm L2a (batch D3) | ran | 12600 |  | 3d8402c29b78957b |
| test | deterministic | D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm L2a (batch D3) | failed | 12600 | pre-S3 false alarms 0.00/yr; detection of >= 60 bp, >= 12 h injections 0.9997; S3 false alarms 0.00/yr | 3d8402c29b78957b |
| test | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | ran | 24 |  | ec2673266c6a12f4 |
| test | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | passed | 24 | the split pays in 4 of 24 (capital, fee, p, LGD) rows | ec2673266c6a12f4 |
| test | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | ran | 3000 |  | c169c93d684d3f2c |
| test | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | failed | 3000 | ARL0 spread 0.013 y, basis 0.006 y; median delay 2x spread 19.0 h | c169c93d684d3f2c |
| test | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | ran | 3000 |  | e1c95da7b07876ab |
| test | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | failed | 3000 | ARL0 spread 0.013 y, basis 0.009 y; median delay 2x spread 28.0 h | e1c95da7b07876ab |
| variant | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | registered |  | fix round 1: rerun of every D3.4 arm after D-D3-9 (lib.cex_quotes staleness is 0 under pandas 3; corrected copy in b_D3_fix1.py); counted (2.9, 2.14) | 42d980177a2f41b2 |
| variant | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | registered |  | fix round 1: rerun of every D3.4 arm after D-D3-9 (lib.cex_quotes staleness is 0 under pandas 3; corrected copy in b_D3_fix1.py); counted (2.9, 2.14) | 227152634a0f399b |
| variant | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | ran | 3000 |  | 42d980177a2f41b2 |
| variant | deterministic | D3.4-cusum continuous_learning-H8: change detector on venue quality (CUSUM) (batch D3) | failed | 3000 | fix round 1 (supersedes run 1): ARL0 spread 0.013 y, basis 0.006 y; median delay 2x spread 19.0 h | 42d980177a2f41b2 |
| variant | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | ran | 3000 |  | 227152634a0f399b |
| variant | deterministic | D3.4-ecusum continuous_learning-H8: change detector on venue quality (e-CUSUM) (batch D3) | failed | 3000 | fix round 1 (supersedes run 1): ARL0 spread 0.013 y, basis 0.009 y; median delay 2x spread 28.0 h | 227152634a0f399b |
| variant | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | registered |  | fix round 2: rerun of D3.1 (same paths and replay) to read condition (iii) on expected values (D-D3-11) and to size the realized delay cost; counted (2.9, 2.14) | 97e5a5b91398f77e |
| variant | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | registered |  | fix round 2: 8 seed replicates of the D3.3 bootstrap for Monte Carlo error; decides nothing (the registered seed's verdict stands) | 3ad64ffcc1a79b48 |
| research | infrastructure | batch D3 fix round 2: descriptive check of the S3 composite gap of 2026-10-29/30 behind the two D3.2 misses; decides nothing | registered |  | post-run descriptive check (reads S3 quotes); decides nothing | c658ab3a8fc07763 |
| vault_open | vault_2025 | vault opened: research_V0.11 D3 fix round 1 | ran |  |  | vault_open|resea |
| vault_open | vault_2025 | vault opened: research_V0.11 D3 fix round 2 | ran |  |  | vault_open|resea |
| variant | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | ran | 32 |  | 97e5a5b91398f77e |
| variant | deterministic | D3.1 deposits_custody_tax-H6: venue cap and sweep rule (batch D3) | failed | 32 | fix round 2 (supersedes the (iii) reading of run 1; D-D3-11): 0 of 32 cells meet the rule on both paths with (iii) on expected values; (iii) holds in 32/32 cells, (ii) in 0/32 | 97e5a5b91398f77e |
| variant | deterministic | D3.3 venue_counterparty_risk-H3: venue diversification at size (batch D3) | ran | 192 | fix round 2: 8 replicate seeds, decides nothing; primary rows paying in all 8 replicates: 4, in some: 4, in none: 16; replicate 0 reproduces the registered run (max diff 0.0e+00) | 3ad64ffcc1a79b48 |
| research | infrastructure | batch D3 fix round 2: descriptive check of the S3 composite gap of 2026-10-29/30 behind the two D3.2 misses; decides nothing | ran |  | S3 hourly composite gap 2026-10-29 18:00..2026-10-30 14:00, natural and with the two missed -100 bp injections; decides nothing | c658ab3a8fc07763 |

Counted: 5 deterministic trials (D3.1, D3.2, D3.3, D3.4-cusum, D3.4-ecusum: PREREG names two detectors for D3.4); 4 variant trials: the fix-round-1 reruns of D3.4-cusum and D3.4-ecusum (D-D3-9; they supersede run 1, whose lines stay in the register), the fix-round-2 rerun of D3.1 (D-D3-11: (iii) on expected values; it supersedes the (iii) reading of run 1, verdict unchanged) and the fix-round-2 seed replicates of D3.3 (Monte Carlo error; decide nothing; status ran); one research/infrastructure line (the fix-round-2 descriptive check of the S3 composite gap behind the two D3.2 misses; decides nothing); and three `vault_open` lines (vault_2025): the registered run, fix round 1 (added in fix round 2, D-D3-14) and fix round 2. If the coordinator keeps 2.9's literal one-per-batch count, the two fix-round openings collapse into the first. The register status is bookkeeping (D3.1: passed iff at least one cell meets the rule on both paths; D3.3: passed iff the split pays in at least one row); the per-cell tables are the result.

## Verification log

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

## Files

- research_V0.11/b_D3.py (the registered run), b_D3_fix1.py (fix round 1), b_D3_diag.py (post-run descriptive diagnostics, not a trial), b_D3_fix2.py (fix round 2), b_D3_report.py (this file)
- out/D3/D3.json (registered run: D3.1-D3.3 and run 1 of D3.4), D3_fix1.json (D3.4 fix round 1, used above), D3_fix2.json (fix round 2: D3.1 on expected values, D3.3 seed replicates, the D3.2 S3 check), D3_4_diagnostics_posthoc.json (post-run diagnostics), D3_2_injections.csv.gz (every injection x threshold pair), D3_4_plants.csv.gz (run 1) and D3_4_plants_fix1.csv.gz (fix round 1: every planted change), run_log.txt, run_log_fix1.txt, run_log_fix2.txt, RESULTS_D3.md
