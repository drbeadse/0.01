# Results of the batches after L2 (PREREG-2, V0.12)

One section per batch, in the order in which they ran. Every number comes from `out/<BATCH>/`; the readings that decide were fixed in `BATCHES_OWNER_SESSION.md` before the run. Statistics of public market data only.

## TF0: the data gate. Passed (2026-12-24, 11:35 to 11:46 UTC)

| Check | Result |
|---|---|
| TF0.1 full verify of the store | pass: 8,052,007 minutes from 2011 to 2026, none missing, no bad hash, no mismatch, volume and continuity kept in every frame |
| TF0.2 minutes without a trade | no year from 2018 on is above 5% (highest: 2023 with 3.9%), so no year leaves the intraday endpoints; equal to the table of section 2.1 |
| TF0.3 high and low in one minute | no frame above 10% (5m: 6.1% in 2018-2021 and 4.1% in 2022-2025; 1h and up: below 0.1%) |
| TF0.4 Bitstamp against CEX.IO, 2024-09-30..2025-12-08 | all 15 frames pass: kappa 0.853 (5m) to 0.962 (3d), median lag 0 minutes. No haircut and no "proxy not validated" label |
| TF0.5 quotes that stand still for 15 minutes or more | below 0.7% of the minutes in every month except 2025-07 (4.5%) and 2025-09 (1.8%); they leave the execution endpoints |
| TF0.6 phase grids | pass: 28 frames equal the stored candles, 119 other offsets obey the merge rules |

What it means: a test on Bitstamp candles speaks for CEX.IO candles too, in the sense of "did the price reach 0.5% up or down inside the candle". Kept beside it, without a say in the verdict: in the held window alone (from 2025-07-01) the two short frames agree less, 0.755 at 5m and 0.792 at 10m; every frame from 15m up stays above 0.82. This matters for HV, which replays the harvest on Bitstamp's 5-minute bars: its registered readings with a stricter fill rule stand beside its result for that reason. DX-EX measures its 5m row on CEX.IO quotes themselves.

An expectation that was wrong: `BATCHES_OWNER_SESSION.md` expected 1w to have an undefined kappa. It is defined (0.948, 61 candles).

## MV0: does the fixed 0.5% move change a decision? No (2026-12-24, 11:46 UTC)

The harvest's target is twice the 30-day volatility, and the policy only sets a floor below which it cannot fall. On 2,899 days (2018-01-01 to 2025-12-08) that floor never bound: 0 days for 0.5%, 0 days for the 0.3% that stands without the policy, and 0 days for the 0.8% that belongs to a 0.25% fee. So the policy would have changed no harvest target. The two thresholds that move no money (`missed_need`, `cost_gate`) differ by 0.01 and 0.05 points on every day, by arithmetic. The swing target is counted forward only.

By the rule of section 6 (at least 5% of days) MV1 is not run: "the policy does not bind". Its five keys are registered and archived, and they stay counted. The list of entries that can produce a proposal is therefore HV1 alone.

## Deviations and register

- D-V12-TF0-1, D-V12-TF0-2 and the six keys of batch TF that no longer exist: see `BATCHES_OWNER_SESSION.md`. 1m is always a tie, by construction, and is not listed in `out/TF0/gate.json`; a later batch leaves it out itself.
- During the run, for 43 seconds from 11:43:51 UTC, a helper of the owner's session wrote a later version of `v12_run.py` and `b_tf0.py` over the checked ones and put them back. The running process had loaded its code before that; `out/TF0/runtime.json` and the file hashes name the checked version, and nothing was written to the register meanwhile.
- The register's note of TFB-2h and TFB-12h says only that they were not run. What was new in them against B7.5: the frame, and all hourly phases pooled.
