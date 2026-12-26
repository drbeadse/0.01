# research_V0.12 design: outcome-free power sketch (iid normal; see the docstring)
fixed-b one-sided 5% cv 1.866; one-sided 2.5% cv 2.261

## (1) money arms, core-span S1 2014-01-01..2021-12-31 (2922 d); S2 2022-01-01..2025-12-08 (1438 d); S3 365 d (sign only)
| IR of d_t | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|---|---|---|
| V11 | 0.00 | 0.00 | 0.01 | 0.03 | 0.22 | 0.60 | 0.97 |
| POOL | 0.01 | 0.05 | 0.16 | 0.40 | 0.84 | 0.97 | 1.00 |
| DOWN | 0.03 | 0.11 | 0.31 | 0.61 | 0.90 | 0.97 | 1.00 |

## (1) money arms, harvest-span S1 2016-01-01..2021-12-31 (2192 d); S2 2022-01-01..2025-12-08 (1438 d); S3 365 d (sign only)
| IR of d_t | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|---|---|---|
| V11 | 0.00 | 0.00 | 0.00 | 0.01 | 0.15 | 0.54 | 0.97 |
| POOL | 0.01 | 0.03 | 0.12 | 0.31 | 0.77 | 0.96 | 1.00 |
| DOWN | 0.02 | 0.09 | 0.26 | 0.51 | 0.88 | 0.97 | 1.00 |

## (2) hvgate G1 forward: mSPRT r = 0.1, alpha 0.025, daily reads, 730 days (passes on any day)
| IR | 0.5 | 1.0 | 1.5 | 2.0 | 3.0 | 4.0 |
|---|---|---|---|---|---|---|
| power | 0.02 | 0.08 | 0.22 | 0.44 | 0.89 | 0.99 |
| null size (IR 0) | 0.004 | | | | | |

Same rule with the vault alpha split over m forward records (PREREG 2.10: alpha 0.05 / m), 2,000 worlds each:
| alpha | IR 1.0 | IR 2.0 | IR 3.0 | IR 4.0 |
|---|---|---|---|---|
| 0.025 | 0.07 | 0.44 | 0.89 | 1.00 |
| 0.0125 | 0.04 | 0.35 | 0.84 | 0.99 |
| 0.00625 | 0.02 | 0.27 | 0.78 | 0.98 |

## (3a) forecast arms: DM t ~ g sqrt(n) / kappa; pass = Holm over 2 arms (one-sided 2.5%) in S1 and in S2 (same sign)

kappa 0.3: power at relative gain g (S1 2922 d, S2 1438 d; candles per day as listed)
| frame | n S1 / S2 | g 2% | g 3% | g 5% |
|---|---|---|---|---|
| 4h | 17,532 / 8,628 | 1.00 | 1.00 | 1.00 |
| 12h | 5,844 / 2,876 | 0.95 | 1.00 | 1.00 |
| 1d | 2,922 / 1,438 | 0.68 | 0.97 | 1.00 |
| 2d | 1,461 / 719 | 0.31 | 0.74 | 0.99 |
| 1w | 417 / 205 | 0.04 | 0.16 | 0.62 |

kappa 0.5: power at relative gain g (S1 2922 d, S2 1438 d; candles per day as listed)
| frame | n S1 / S2 | g 2% | g 3% | g 5% |
|---|---|---|---|---|
| 4h | 17,532 / 8,628 | 0.96 | 1.00 | 1.00 |
| 12h | 5,844 / 2,876 | 0.50 | 0.89 | 1.00 |
| 1d | 2,922 / 1,438 | 0.19 | 0.56 | 0.97 |
| 2d | 1,461 / 719 | 0.06 | 0.23 | 0.74 |
| 1w | 417 / 205 | 0.01 | 0.03 | 0.16 |

kappa 0.8: power at relative gain g (S1 2922 d, S2 1438 d; candles per day as listed)
| frame | n S1 / S2 | g 2% | g 3% | g 5% |
|---|---|---|---|---|
| 4h | 17,532 / 8,628 | 0.58 | 0.93 | 1.00 |
| 12h | 5,844 / 2,876 | 0.13 | 0.43 | 0.92 |
| 1d | 2,922 / 1,438 | 0.04 | 0.16 | 0.61 |
| 2d | 1,461 / 719 | 0.02 | 0.05 | 0.26 |
| 1w | 417 / 205 | 0.00 | 0.01 | 0.04 |

## (3b) paired execution events (forward): events needed for one-sided 5% at 50% / 80% power, effect 2 bp a trade
| SD of the paired difference (bp) | n (50%) | n (80%) | years at 14 / 30 / 50 events a year (80%) |
|---|---|---|---|
| 3 | 6 | 14 | 1.0 / 0.5 / 0.3 |
| 5 | 17 | 39 | 2.8 / 1.3 / 0.8 |
| 10 | 68 | 155 | 11.0 / 5.2 / 3.1 |
| 14 | 133 | 303 | 21.6 / 10.1 / 6.1 |
