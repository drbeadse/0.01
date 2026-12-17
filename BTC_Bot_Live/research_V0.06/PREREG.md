# research_V0.06: pre-registration

Written 2026-12-12 and committed before any of the runs below. What runs here, how it is judged, and what happens with the result.

## Rules for all the tests

- **Data.** Public market data only:
  - the minute store `data/hist/btc.sqlite` (Bitstamp, read-only);
  - Binance funding and daily metrics from data.binance.vision (cached under `data/research_cache`, not in git);
  - Binance premium-index klines from data.binance.vision;
  - `frozen/cm_btc.csv`.
  - No account data, no key.
- **Two periods.**
  - **Before the vault:** everything up to 2025-12-11.
  - **The old vault:** 2025-12-12 to the last minute in the store. It is opened once by this run. The opening is a trial in `state/trials.jsonl` (`vault_2025`), in addition to the three earlier uncounted openings.
  - The new forward vault (from 2026-12-13) stays closed.
- **Counting trials.** Every test below is one trial in its family. The bar for "passed" is set here, before any number is seen.
- **What a pass changes.**
  - Nothing in real money.
  - A pass in test 4 or 5 means the family keeps running in shadow in the loop, judged by drawdown (v7q is already registered).
  - A pass in test 6 adds the candidate to the HAR as a context source with weight 0, judged forward.
  - A failure is written down as it came out.

## The tests

| # | Test | Measure and bar | Runs here? |
|---|---|---|---|
| 1 | Hold the last full on-chain target through a feed failure | Round trips saved and the return difference. Bar: fewer round trips, and the return within the bootstrap 90% band of the reduced path | **No.** The two failure days (25.11, 1.12.2026) are in the user's account data, which is not used here. The rule itself is deterministic (`engine.oc_hold`, tested in `tests/test_v006_money.py`). Forward: the decision record shows each held day. |
| 2 | Full V7 against reduced mode (what the on-chain data adds) | Daily return difference, block bootstrap. Bar: the full mode's mean daily difference above zero at 90% | **No.** Reduced mode means the frozen file only, without MVRV. Building that mode over the whole history goes through the frozen feature code with missing columns, and the result would not be the reduced mode the engine runs. Forward: the loop has both (v7 full and the reduced days as they happen). |
| 3 | Funding fallback (the Bybit/OKX/Deribit median) against Binance's gate | Agreement of open/closed with Binance's gate, 2020-2025. Bar: at least 90% | **No.** Those venues' history hosts are not reachable from this machine. Forward: `state/funding_gate.json` records each day on the user's computer. |
| 4 | The range buy at a quarter size, or none, in spot V7 (no interest, no short) | The three variants (share 1, 0.25, 0) by the frozen V7 code on the real minutes, from 2016. Measures: CAGR, max drawdown and daily CVaR(5%) before the vault, then the vault once. Bar: the quarter (or none) has a lower max drawdown **and** a lower CVaR than the full range buy, with CAGR no more than 1 point a year below it, in **both** periods | **Yes** |
| 5 | A volatility cap from the forecast range (`mag_1d`) on spot V7 | A post-hoc approximation, not the frozen code: the daily exposure of spot V7 times min(1, cap / forecast), cap = the median forecast of the year before. Costs at 0.25% on the change. Bar: lower drawdown and lower ES(5%), and an information ratio against spot V7 of at least -0.2, in both periods | **Yes, approximate** (flagged) |
| 6 | Additions to the HAR (magnitude) | Seven candidates, each added alone to the HAR log-variance regression, refit every 90 days walking forward: weekend, Monday, a jump the day before (abs(return) > 3 sigma), abs(funding) the day before, the open-interest change the day before, the crowd long/short z, the on-chain transaction count change. Measure: out-of-sample QLIKE against the HAR alone, Diebold-Mariano with HAC (lag 5). Bar: p < 0.05/7 (Bonferroni over 7), the same sign before the vault and in the vault | **Yes** (OI and crowd from 2020-09, the rest from 2018) |
| 7 | Funding and premium as a tail signal | P(a drawdown of 10% or more within 30 days) when the 7-day mean funding (and, separately, the premium index) is in its top decile (ranked on the past only), against the other days. Bar: the difference at least 10 points, with t >= 2.5 on non-overlapping 30-day blocks, in both periods | **Yes** (funding from 2019-09, premium from 2020) |
| 8 | The one-decision on paper | Drift up, and the tracking error against v7ns | Forward, 30-60 days (the loop) |
| 9 | Inside quote pegged to the reference | Fill rate, markout, shortfall | Forward: the replay venue on the user's recordings, then order against order (orders_life `alt_px`) |

## What will not be done

- **No new direction rule.** Five rounds failed.
- **No re-choosing of a variant inside the vault.**
- **No second opening of the old vault in this version.**
