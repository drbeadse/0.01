# Roadmap, robustness first: make the money path provably correct and self-healing, then add return sources one at a time with evidence

Status: DRAFT. The pre-registration in Appendix A was written 2026-12-16 02:30 UTC, before any number of its two tests (funding carry and
regime switching) was computed. The rest of this file is written after the runs. Nothing in Appendix A is edited after results.

Scripts and outputs for this note: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_rf/` (scripts/, data/, out/).
No repository code was changed.

---

## Appendix A. PRE-REGISTRATION (written 2026-12-16 02:30 UTC, before any run of the two tests below)

### A.0 Why two new tests
The user's upgrade spec makes funding-rate arbitrage (spot long + perpetual short) the BASE of the bot and asks for a regime detector that
switches between a grid (sideways) and trend rules (trending). The evidence folder has no direct measurement of either at this account's
size: `gap_instruments_short_yield.md` measured V7's directional short, not a delta-neutral carry; `zero_fee_edge.md` measured ungated
ladders; `competitive_landscape.md` measured trend rules; nobody measured a regime-gated grid or a regime-switching composite. These two
tests fill exactly those holes, so the roadmap can say what the evidence supports.

### A.1 Data (all read-only; nothing new downloaded except what is named)
- Binance USD-M BTCUSDT funding events (data.binance.vision monthly `fundingRate` zips, already downloaded by the cross-venue study:
  `goal_research/cross_venue/data/dl_funding/`), 2020-01-01..2026-11-30. Daily funding = the sum of that UTC day's events (3 a day).
- Binance BTCUSDT premium index daily klines (`cross_venue/data/dl_premium/`), daily close = basis proxy of the perpetual against its index.
- Bitstamp BTC/USD 1-minute bars (`data/hist/btc.sqlite` through the cache `zero_fee_edge/m1.npz`), daily closes from
  `competitive/out/daily_px.pkl`.
- V7ns at the real-85 setting: `core_risk_shape/out/eq_all.pkl` (EQ real85 cex0/cex10/cex25 'C0'; target series TGT 'C0').

### A.2 Periods
- FUND: in-sample (IS) 2020-01-01..2025-12-08; held-out (HO) 2025-12-09..2026-11-30 (funding data end). HO opened once (flag file).
- REG: IS 2017-01-01..2025-12-08 (detector warm-up from 2014); HO 2025-12-09..2026-12-08, opened once (flag file).
- Disclosure: the HO year has been opened many times for V7ns, BH, the trend rules R1-R5 and the ungated ladders. It is fresh only for
  the funding-carry rules, the gated ladders and the two composites.

### A.3 Test FUND: delta-neutral funding carry
Mechanics (daily):
- Capital C. Perp leverage L = 1: spot notional N = C/2, perp margin C/2, short notional = spot notional. With L = 1 and a rebalance
  rule there is no liquidation in the data.
- Daily P&L = (short notional) x (that day's summed funding; positive funding is received by the short) - (short notional) x
  (change of the premium-index close that day) (mark-to-market of the basis). Entry and exit each cost N x (c_spot + c_perp).
- Rebalance when the price has moved >= 20% since the last rebalance: both legs are reset to half of the current account value;
  turnover on each leg = |change of notional|, cost (c_spot + c_perp) x turnover, plus a transfer fee F per rebalance.
- Venue setups: V1 = one venue for both legs, internal transfers free (F = 0); V2 = spot on CEX.IO, perp elsewhere, every rebalance needs
  one stablecoin transfer, F = 1 USD.
- Cost levels per side (each plus a 2 bp half-spread per leg): R (realistic) = spot 0.10% + perp 0.05% (regular-tier taker rates of a
  large perp venue, Binance's published schedule; V2: spot 0% at CEX.IO + perp 0.05%); Z = 0% on both legs (optimistic bound: no perp
  venue is known to charge 0%); S10 = 0.10% both legs; S25 = 0.25% both legs. Cost levels are reported, never selected.
- Rules (closed list):
  - FA0 always on (enter on the first day of the period, hold, rebalance as above);
  - FA1 the repository's own `app/carry.py` rule with its defaults: enter when the trailing 21-day mean funding, annualised, is above 10%;
    exit when it is below 2%; the signal uses only funding paid up to yesterday;
  - FA2 sign rule: in when the trailing 7-day mean funding is above 0, out when it is 0 or below (yesterday's information).
- Metrics: CAGR on account capital, USD a year on 85 USD, Sharpe of daily net returns (x sqrt(365)), MaxDD, Newey-West t (lag 7) of the
  daily net return, share of days in position, entries, rebalances, worst basis day.
- **H-F1**: for each of FA0-FA2 at V1/R, IS net CAGR >= 4%/yr (the secondary-source stablecoin Earn rate at CEX.IO, a free alternative)
  AND Newey-West t >= 2.0; Holm across the 3 rules at alpha 0.05 (one-sided t test; the CAGR condition is a point condition).
  "Worth making the BASE of the bot" = passes H-F1 AND HO net return > 0 AND IS MaxDD no worse than -5%.
- Feasibility gate (descriptive, from web sources): can an 85 USD account place the perp leg at all (minimum notional)?
- Expectation written now: median funding was about 8.1%/yr (cross-venue study), so FA0 gross on capital is about 4%/yr at L = 1;
  net about 3-4%; t high (low variance) but CAGR near the 4% bar; about 3 USD/yr on 85 USD; HO lower (2025-26 funding compressed);
  V2 transfer fees large at this size. Prior that any rule passes H-F1: about 35%.

### A.4 Test REG: regime detector, gated grid, regime-switching composite
- Detector (causal; daily closes through day d-1 decide day d):
  ER30 = |C(d-1) - C(d-31)| / sum over k = d-30..d-1 of |C(k) - C(k-1)| (Kaufman efficiency ratio); e* = median of ER30 over the 365
  days before d. TREND_UP: ER30 >= e* and C(d-1) > SMA200(d-1). TREND_DOWN: ER30 >= e* and C(d-1) <= SMA200(d-1). SIDEWAYS: ER30 < e*.
  Nothing in the detector is fitted.
- Mechanisms (each on its own full capital):
  - TR = trend long/flat: 100% BTC when C(d-1) > SMA200(d-1), else cash, traded at the daily close (the competitive study's R1);
  - LAD(g) = the zero-fee study's ladder simulator logic (`sim_ladder`), EMA-1440 anchor, K = 3 lots (a lot of ~28 USD is placeable on
    85 USD), no time stop, g in {1%, 2%}, Bitstamp minutes with a 2 bp half-spread and 1 bp trade-through, ungated;
  - LADg(g) = the same ladder, new lots only on SIDEWAYS days (open lots keep their take-profit, no stop);
  - V7ns = the stored series (benchmark), BH = buy and hold.
- D-R1 (descriptive): mean daily return (bp) and Sharpe of TR, LAD(g), V7ns and BH by regime, IS.
- **H-R1**: daily return of LADg(g) minus LAD(g) > 0, Newey-West t >= 2.0, Holm over the 2 values of g at alpha 0.05, IS at Z. HO sign
  reported.
- Composites (daily composition; switching cost = |change of BTC exposure| x (fee + 2 bp)):
  - RS1 (spot only): TREND_UP -> TR; SIDEWAYS -> LADg(2%); TREND_DOWN -> cash;
  - RS1c (needs a perp venue): as RS1, but TREND_DOWN -> the funding carry FA0 at V1/R costs (days before 2020: cash).
- **H-R2**: RS1 beats V7ns on Sharpe (paired stationary block bootstrap, 5,000 draws, mean block 20 days, one-sided p < 0.05) AND RS1
  MaxDD no worse than V7ns's by more than 2 points, IS at Z. RS1c descriptive only.
- Costs Z (0% + 2 bp), S10, S25 per side for every variant.
- Expectation written now: TR earns in TREND_UP, the ladder loses in TREND_DOWN; gating helps the ladder in bear stretches but cuts its
  activity; H-R1 passes weakly at best (prior 30%); H-R2 fails (prior 15%): V7ns already holds the trend.

### A.5 Counting and honesty rules
- New variants: FUND 3 rules x 2 venue setups = 6; REG LAD x 2, LADg x 2, TR x 1, RS1, RS1c = 7. Total **13**. Cost levels are not
  selections. Any variant added after a result is marked post-hoc and counted.
- Each HO is opened once, after the IS numbers of its test are written into the RESULTS section below this appendix's run log.
- Failures are reported as clearly as passes.

### A.6 Amendment 1 (written 2026-12-16 02:41 UTC, before any run of either test)
Reading `app/carry.py` again before coding: its `window=21` counts funding PERIODS (8 hours each), i.e. a 7-day trailing mean, not 21
days (`ann = r.rolling(window).mean() * per_year`). A.3 says FA1 is "the repository's own rule with its defaults", so FA1 follows the
code: trailing 21 funding periods (7 days), annualised, enter >= 10%, exit <= 2%, decided on funding already paid. Nothing else changes.

---

## Appendix B. RESULTS (appended after the runs; Appendix A above is unchanged except the dated amendment A.6)

### B.1 FUND in-sample (2020-01-01..2025-12-08, 85 USD, written 2026-12-16 02:50 UTC before the FUND held-out year was opened)
Run log: `roadmap_rf/out/fund_is.json` (`scripts/fund.py is`).
Implementation fix after the first IS run (disclosed; no rule, threshold or cost changed): FA0 entered on 2020-01-01, the premium series
starts that day, so the first day's basis change was NaN and FA0's whole path became NaN; the basis change of a day with no premium on the
day before is now 0. FA1/FA2 were unaffected (they enter later). The Holm table of the first run was invalid for the same reason.

Binance BTCUSDT funding over the IS: mean 12.9%/yr, median 9.5%/yr, negative on 10.8% of days; by year 2020 17.2%, 2021 30.6%,
2022 4.2%, 2023 7.9%, 2024 11.9%, 2025 5.1% (annualised means).

| rule | setup | cost | CAGR % | USD/yr on 85 | Sharpe | MaxDD % | NW t | days in | entries | rebalances | 2022 % | 2025 % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FA0 always on | V1 one venue | R (spot 0.10% + perp 0.05%) | **6.62** | 6.63 | 8.91 | -0.86 | 10.56 | 100% | 1 | 45 | 1.98 | 2.37 |
| FA0 | V1 | Z / S10 / S25 | 6.77 / 6.57 / 6.27 | 6.81 / 6.57 / 6.22 | | -0.80 / -0.89 / -1.03 | 10.75 / 10.49 / 10.04 | | | | | |
| FA1 carry.py (10% in / 2% out, 7-day) | V1 | R | 5.47 | 5.33 | 7.46 | -0.37 | 8.44 | 58% | 15 | 25 | -0.08 | 1.17 |
| FA1 | V1 | Z / S10 / S25 | 5.95 / 5.31 / 4.37 | | | | | | | | | |
| FA2 sign of 7-day funding | V1 | R | 5.95 | 5.86 | 7.64 | -0.71 | 9.07 | 92% | 25 | 33 | 0.25 | 2.13 |
| FA2 | V1 | Z / S10 / S25 | 6.70 / 5.70 / 4.20 | | | | | | | | | |
| FA0 | V2 two venues, 1 USD per transfer | R | **-3.34** | -2.61 | -0.93 | -19.4 | -2.35 | | | 45 | | |
| FA1 / FA2 | V2 | R | -7.46 / -17.81 | -5.28 / -9.84 | | -37.7 / -69.2 | | | | | | |

H-F1 (V1/R, Holm over 3, plus CAGR >= 4% and MaxDD >= -5%): **all three pass in-sample** (one-sided p < 1e-6 for each; CAGR 5.5-6.6%;
MaxDD under 1%). Gating (FA1, FA2) does not beat always-on: it skips mostly days with small positive funding and pays entry costs.
Two venues with a 1 USD transfer per rebalance lose money at 85 USD at every cost level: the transfers (about 45-60 of them) cost more
than the funding earned on ~42 USD.
