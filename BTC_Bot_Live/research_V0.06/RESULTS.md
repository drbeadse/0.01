# research_V0.06: results, exactly as they came out

**Context:**
- The pre-registration (`PREREG.md`) was committed before the run, in commit `7b43a63`.
- The run: `python research_V0.06/r_v006.py`, 2026-12-12.
- The data: the minute store (Bitstamp) up to 2026-12-08, Binance funding from 2019-09, daily metrics from 2020-09, the premium index from 2020, and `frozen/cm_btc.csv`.
- The outputs are in `out/`.
- The old vault was opened by this run once for tests 4 to 7. It is counted in `out/trials.jsonl` and in the bot's register (`trials.BACKFILL`: the fourth counted opening).

## Summary

| # | Test | Result | What changes |
|---|---|---|---|
| 1 | Holding the target in an on-chain failure | Not run here: the account data is not used | The rule (`engine.oc_hold`) runs and is tested; forward in the decision record |
| 2 | Full V7 against reduced | Not run here (see PREREG) | Forward |
| 3 | The funding fallback | Not run here: the venues' history is unreachable from this machine | Forward: `state/funding_gate.json` |
| 4 | Range buy at a quarter, or none, in spot V7 | **Passed, both**, before the vault and in it | `v7q` (quarter) and `v7z` (none) are shadow families in the loop, judged by drawdown. No money |
| 5 | Volatility cap from `mag_1d` (approximation) | **Failed** (IR -0.84 before the vault) | Nothing |
| 6 | Additions to the HAR (7 candidates) | **Weekend and Monday passed**; jump, funding, OI, crowd and TxCnt failed | `mag_1d_cal` (HAR with the calendar) is a context source with weight 0, logged and judged forward |
| 7 | Funding or premium as a tail signal | **Failed**: the vault has no day in the top decile | Nothing |

## Test 4: the range buy in a spot account

The frozen V7 code (`decide_v7`) on the real minutes, from 2016, with no interest and no short (what a spot account at CEX.IO can do). The bar was set in advance: max drawdown **and** CVaR lower than full, CAGR at most 1 point below it, in **both** periods.

| | CAGR | Max drawdown | CVaR 5% daily | Annual volatility |
|---|---|---|---|---|
| Before the vault: full range buy | 80.97% | -59.03% | -6.36% | 51.9% |
| Before the vault: a quarter | 82.22% | -50.91% | -5.63% | 47.1% |
| Before the vault: none | 82.13% | -49.54% | -5.47% | 46.2% |
| Vault: full range buy | -6.79% | -32.84% | -3.90% | 32.5% |
| Vault: a quarter | -1.23% | -21.99% | -2.41% | 20.1% |
| Vault: none | -0.26% | -18.70% | -2.22% | 19.0% |

**Reading:**
- In spot V7 the range buy adds risk and adds no return.
- Without the interest (which V7 earns on paper and a CEX.IO account does not), the idle cash the range buy uses to "catch a dip" costs more than it brings.
- The finding fits what the research of V0.05 said: V7's lead in the vault came mostly from the short, and a spot account has neither the short nor the interest.

**What it does not say:**
- It is one comparison on history, chosen in advance, but V7 itself was built on this history.
- The vault is one year.
- So it is a hypothesis for the forward loop, not a change in money.
- It enters through the rules: shadow, L4, a ramp.

## Test 5: a volatility cap from the forecast

**This is an approximation, not the frozen code:** the daily exposure of spot V7 multiplied by min(1, the median forecast of the previous year / today's forecast), with a cost of 0.25% on each change.

| | Base CAGR | Cap CAGR | Base max drawdown | Cap max drawdown | IR against base |
|---|---|---|---|---|---|
| Before the vault | 47.76% | 38.55% | -67.92% | -66.33% | -0.84 |
| Vault | -16.63% | -14.38% | -35.95% | -26.00% | -0.04 |

**Result:**
- In the vault the cap lowers the drawdown.
- Before the vault the cost in return is large (IR -0.84, against a bar of -0.2), and the drawdown hardly drops.
- **Failed.**
- Nothing changes.

## Test 6: additions to the HAR

Each candidate was added on its own to the HAR regression on log variance, refit every 90 days walking forward. The loss is QLIKE. The test is Diebold-Mariano with HAC (lag 5). The bar is p < 0.05/7 (0.00714) with the same sign in both periods.

| Candidate | t before the vault (n) | t in the vault (n) | Passed |
|---|---|---|---|
| Tomorrow is a weekend day | 10.36 (2,882) | 4.37 (362) | **Yes** |
| Tomorrow is Monday | 5.74 (2,882) | 3.62 (362) | **Yes** |
| A jump yesterday | 1.67 | 1.73 | No |
| abs(funding) yesterday | 3.07 | 1.70 | No |
| Change in open interest yesterday | 3.12 | 1.15 | No |
| Crowd long/short z | 1.42 | 2.20 | No |
| Change in on-chain transaction count | 0.18 | -0.62 | No |

**Reading:**
- Volatility at the weekend is lower, and the HAR alone does not know that.
- This is a known calendar effect. It forecasts **size**, not direction.
- The positioning and on-chain measures did not pass, the same as in V0.05.

**What changed:**
- `magnitude.CTX_SOURCES['mag_1d_cal']` is written and judged every day, with weight 0.
- It is outside the count of sources that sets the bar, so the vault verdict of `mag_1d` (V0.05) does not move.

**A correction during the run:** the first run stopped on `oi_change`. On days without a value in Binance's file, log(0) gave infinity, and the least-squares regression did not converge. Infinite rows are now dropped. The test definition did not change, and the first four candidates came out exactly the same in both runs.

## Test 7: funding and premium as a tail warning

| Signal | P(drop of 10% or more in 30 days), top decile | Other days | Gap | t | Days in the top decile in the vault |
|---|---|---|---|---|---|
| Funding, 7-day mean | 44.7% | 32.8% | 11.9 points | 1.10 | 0 |
| Premium, 7-day mean | 64.7% | 33.2% | 31.5 points | 2.81 | 0 |

**Result:**
- Before the vault the premium looks strong.
- The vault has no day in the top decile, because funding and premium were low all year. So the test cannot pass by the rule that was registered.
- **Failed** as registered.
- It is not re-registered on a new bar in this version.
- If the premium reaches its top decile again, the forward record will show it.

## Tests 8 and 9: forward

- **8:** the one-decision on paper, against v7ns, in the loop.
- **9:** the inside quote pegged to the reference. It is recorded beside each core order (`orders_life`, `alt_px`), and checked on the replay venue against the user's recordings.

## Number of trials

| Item | Count |
|---|---|
| Families | +2 (`v7q`, `v7z`) |
| Tests | +7 here, plus 7 candidates within test 6 |
| Openings of the old vault | the fourth that is counted (the three before it are in `BACKFILL`) |

Each pass here is a hypothesis that enters the loop under the L4 rules. None of them is money.
