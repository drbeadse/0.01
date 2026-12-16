# Roadmap (edge-first) - DRAFT: the body is written after Appendix A's tests; Appendix A.0 below is the pre-registration, frozen 2026-12-16 02:31 UTC, sha256 27f93183ab862b56

# Appendix A.0 PRE-REGISTRATION (written 2026-12-16 02:31 UTC, before any number below was computed)

Two mechanisms of the user's upgrade spec (item 1) have no direct test in the evidence base: (FC) funding-rate carry
(spot long + perpetual short, direction-neutral) and (RG) a grid that trades only when a regime detector says "sideways".
Both are tested here once, under this pre-registration. Scripts and outputs:
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_edge_first/` (scripts/, out/). No repository code is changed.

## What was already seen (disclosure)
- cross_venue_data.md (2026-12-15): Binance BTCUSDT median funding 8.1%/yr over 2020-01..2026-11, negative on 12% of days; funding
  does not predict next-day/next-week BTC returns; its HO year was opened for prediction (not for carry).
- zero_fee_edge.md: ungated ladders (72 variants) at Z/S10/S25, including the two used below (EMA-1440, g 1% and 2%, K 5, no time
  stop): in-sample excess t 4.09-4.23 at Z, H excess t 0.33-0.62; none passed. No regime split of any ladder was computed.
- gap_instruments_short_yield.md: CEX.IO Spot has no perps/funding; CEX.IO Margin borrows (pays rollover), it does not receive funding.
- Not seen: any carry P&L, any ADX / MA-regime split of BTC days, any gated ladder.

## FC: funding carry
- Data: Binance BTCUSDT USD-M perp funding (8 h settlements) 2020-01-01..2026-11-30 (`data/research_cache/funding`), Binance BTCUSDT
  premium-index daily klines (close = perp/index - 1) to 2026-12-14, Bitstamp daily closes (UTC) and daily highs from the bot's store.
- Sleeve (unit capital): spot leg = half the sleeve in BTC at the spot venue (CEX.IO; Bitstamp close as the price), perp leg = the
  other half as USDT collateral at a second venue, short the same BTC quantity (1x). Daily P&L = Q*S_d*f_d - Q*(S_d*b_d - S_{d-1}*b_{d-1}),
  f_d = sum of the day's 8 h funding rates (positive = the short receives), b_d = premium index daily close.
- Rebalance: when S_d / S_at_last_rebalance leaves [0.75, 1.333], re-split to 50/50: trade cost on |dQ| both legs + one transfer.
  Liquidation check (descriptive): daily high / S_at_last_rebalance >= 1.9 counts as a liquidation event.
- Cost settings (per side): R (realistic): spot 0% (measured) + 2 bp half-spread; perp 0.05% (Binance regular taker) + 1 bp; one
  cross-venue transfer = 1 USD fixed + 3.1 bp USD->USDT conversion (+ spot fee). R-T3: as R with 3 USD per transfer. S10: spot and
  perp 0.10% per side (+ same spreads, 1 USD transfer). S25: 0.25% per side. Fixed fees are charged against an 85 USD account
  (the sleeve's USD size = 85 x sleeve weight); USD/yr also shown for 1,000 and 10,000 USD accounts.
- Variants: FC1 always on (setup 2020-01-02: one transfer + entry trades); FC2 gated: on at day d when the mean daily funding of
  d-7..d-1, annualised (x 365), > 5%/yr; off when < 0; otherwise keep the state. Turning off closes both legs (trade costs; the USDT
  collateral stays at the second venue, no transfer); turning on re-opens both legs.
- Blends (account level, two sleeves, re-weighted to target each 1 January with one transfer): B50 = 50% V7ns + 50% FC2;
  B25 = 75% V7ns + 25% FC2. Comparators (not trials): V7ns 100%; the de-risk frontier D50 = 50% V7ns + 50% USD at 0% (the verified
  CEX.IO rate), D25. V7ns = frozen V7 with no short and no interest, the core_risk_shape study's real-85 series at the same cost level
  (cex0 for R, cex10 for S10, cex25 for S25). Known simplification: halving the core's capital makes the minimum order bind more than
  in the 85 USD series (reported as a limit, not modelled).
- Periods: IS 2020-01-01..2025-12-08; HO 2025-12-09..2026-11-30 (funding ends 2026-11-30), opened ONCE in one script after the IS
  results are written to the notes (flag file out/HO_OPENED). The HO year is non-virgin for V7ns and for funding as a predictor;
  first opening for carry.
- H-FC1: FC1 and FC2, cost R: mean daily return > 0 with Newey-West (lag 10) t >= 2.5 on IS, Holm over the 2 (one-sided p < 0.025,
  then 0.05), AND HO return > 0. Reported also at R-T3, S10, S25 (not gates).
- H-FC2: B50 vs D50, cost R, IS: paired stationary block bootstrap (mean block 20 days, 5,000 draws, seed 7) one-sided p < 0.05 for
  dSharpe > 0 AND dCAGR >= +1.0 point/yr (point estimate). B25 vs D25 reported. B50 and B25 vs V7ns reported (CAGR, Sharpe, MaxDD).
- Expectations written now: FC1 about +3-5%/yr on sleeve capital in 2020-2025 with negative stretches in 2022, FC2 a little better;
  B50 vs D50 +1.5-2.5 points/yr; B50 vs V7ns about -20 points/yr CAGR. Prior P(H-FC1 passes) 0.6, P(H-FC2 passes) 0.5.

## RG: regime-gated grid (ladder)
- Data and engine: the zero_fee_edge study's minute data (Bitstamp 1-minute, `m1.npz`), its execution arrays (open + 2 bp entry,
  limit fills need a 1 bp trade-through), its ladder simulator copied with one change: new lot buys are allowed only on minutes whose
  UTC day is flagged "sideways" by the detector (computed from daily bars up to the previous day's close).
- Ladders (fixed from zero_fee_edge, not refitted): L2 = EMA-1440 anchor, g = 2%, K = 5, no time stop (its id 267); L1 = EMA-1440,
  g = 1%, K = 5, no time stop.
- Detectors (textbook thresholds, nothing fitted): D-ADX: Wilder ADX(14) on daily OHLC < 20 = sideways. D-MA: up-trend = close >
  SMA200 and SMA200 above its value 20 days earlier; down-trend = close < SMA200 and SMA200 below its value 20 days earlier;
  otherwise sideways.
- Exit policies: P-keep (open lots wait for their take-profit after the regime ends; only new buys are gated); P-flat (all open lots
  are sold at the first minute of the first non-sideways day, at the close minus 2 bp).
- Variants: 2 ladders x 2 detectors x 2 policies = 8, at Z (0% + 2 bp), S10 (0.10%), S25 (0.25%) = 24 cells. Ungated L1/L2 re-run as
  controls (not counted as new trials).
- Metric (as zero_fee_edge): daily P&L of a unit capital; excess = P&L - mean exposure x BTC daily return; excess t.
- Periods: IS 2017-01-01 .. the minute before the held-out year (zero_fee_edge's H0, 2025-12-09 04:44 UTC); HO = the last 365 days of
  minutes (to 2026-12-09 04:43), opened once in the same HO script as FC.
- Gate at Z: IS excess t >= 3.93 (= sqrt(2 ln N) + 0.5, N = 348 earlier minute-rule trials + these 8) AND excess > 0 in both IS halves
  (2017-01-01..2021-06-30 and 2021-07-01..H0). Finalists (all that pass, at most 4) go to HO: Holm one-sided at 0.05 on HO excess t.
  Secondary (descriptive): does gating raise the IS excess t over the same ungated ladder?
- Expectation: gating cuts exposure in trends and the bear-year inventory losses, but the IS t stays below 3.93 for most variants.
  Prior P(any variant passes IS and HO) 0.1.

## Count
New cells: RG 24 + FC 2 x 4 cost settings + 2 blends x 3 costs = 38. Every run is logged in out/trials.jsonl.

# Appendix A.1 In-sample results (written 2026-12-16 ~02:45 UTC, BEFORE the held-out period was opened)

One bug was found and fixed before any HO number: the premium series starts 2020-01-01, so FC1's first day had no previous premium
and every FC1 number was NaN; fixed by back-filling the first premium value (`fc.py inputs()`), the run was repeated (logged in
`out/trials.jsonl`). FC2 numbers did not change (it first switches on later). The ungated ladder control reproduces zero_fee_edge's
id 267 within rounding (IS excess t 4.25 here vs 4.23 there).

## FC (funding carry), IS 2020-01-01..2025-12-08
| sleeve, cost | net CAGR on sleeve capital | Sharpe | MaxDD | NW t (lag 10) | days on | rebalances / transfers | USD/yr on 85 USD | by year 2020..2025 (%) |
|---|---|---|---|---|---|---|---|---|
| FC1 always on, R | +1.45% | 0.56 | -4.6% | 1.35 | 2,169 | 26 / 27 | +1.2 | -0.4, +7.3, -1.6, +0.6, +0.4, +2.6 |
| FC2 gated, R | **+3.09%** | 1.41 | -5.0% | **3.15** | 1,818 | 17 / 18 | **+2.6** | +3.9, +12.1, -3.7, +1.5, +2.8, +2.3 |
| FC1, R with 3 USD transfers | -8.9% | -1.20 | -43.4% | -3.17 | | | -7.6 | |
| FC2, R with 3 USD transfers | -4.1% | -0.64 | -24.9% | -1.65 | | | -3.4 | |
| FC1 / FC2 at S10 | +1.27% / +2.57% | 0.48 / 1.14 | | 1.16 / 2.53 | | | +1.1 / +2.2 | |
| FC1 / FC2 at S25 | +0.94% / +1.55% | 0.34 / 0.64 | | 0.83 / 1.42 | | | +0.8 / +1.3 | |
| FC1 / FC2, R, 1,000 USD sleeve | +6.5% / +6.5% | 7.9 / 8.2 | -1.1% / -0.4% | | | | (+65 USD/yr) | |
| FC1 / FC2, R, 10,000 USD sleeve | +6.9% / +6.8% | 8.8 / 8.8 | -0.9% / -0.3% | | | | | |

- Funding earned (sum over the 6 years, share of sleeve equity): about 0.41 (~6.8%/yr gross); costs 0.23 (FC2) to 0.32 (FC1),
  almost all of it the fixed 1 USD per cross-venue transfer on a 42.5 USD perp leg. Basis P&L ~0. No liquidation event (max daily high
  never reached 1.9x the last rebalance price).
- **H-FC1, IS part:** FC2 passes (t 3.15, one-sided p 0.0008 < 0.025); FC1 fails (t 1.35, p 0.09 > 0.05). FC2 still needs HO > 0.
- **Scale is the whole story:** the same carry earns ~6.5-6.9%/yr with Sharpe ~8 on a 1,000-10,000 USD sleeve, and 1.5-3.1%/yr on
  85 USD, because each cross-venue transfer costs ~1.2-2.4% of the sleeve. At 3 USD per transfer it loses money.

## FC blends vs the incumbent, IS 2020-01-01..2025-12-08 (V7ns real-85 series)
| cost | account | CAGR | Sharpe | MaxDD | dSharpe vs de-risk [90%], p | dCAGR vs de-risk | dCAGR vs V7ns |
|---|---|---|---|---|---|---|---|
| R | V7ns 100% | 71.5% | 1.38 | -46.9% | | | |
| R | D50 (50% V7ns + 50% USD 0%) | 34.9% | 1.38 | -24.9% | | | |
| R | **B50 (50% V7ns + 50% FC2)** | 36.8% | 1.30 | -26.1% | -0.074 [-0.164, +0.004], p 0.91 | +1.9 | -34.6 |
| R | B25 (75% V7ns + 25% FC2) | 52.2% | 1.30 | -37.7% | -0.080 [-0.129, -0.038], p 0.997 | -1.1 | -19.3 |
| S10 | B50 / B25 | 33.6% / 47.9% | 1.25 / 1.25 | -26.2% / -37.7% | p 0.94 / 0.998 | +1.0 / -1.7 | -32.6 / -18.3 |
| S25 | B50 / B25 | 37.9% / 53.8% | 1.39 / 1.40 | -23.9% / -31.9% | p 0.94 / 0.997 | +2.9 / -0.2 | -35.9 / -20.0 |

- **H-FC2 FAILS** at every cost: the blend's Sharpe is BELOW the costless de-risk reference (annual vs daily re-weighting, and fixed
  transfer fees on a 21-42 USD sleeve), and it gives up 19-36 points of CAGR a year against V7ns. Using carry as the account's BASE
  would replace a core that compounded ~71%/yr (2020-2025) with a sleeve that earns ~3%/yr on this account size.

## RG (regime-gated ladder), IS 2017-01-01..H0, cost Z unless stated (bar t >= 3.93)
Share of IS days flagged sideways: ADX(14) < 20: 24.1%; MA-200 rule: 20.0%.
| variant | excess t | excess %/yr | raw %/yr | mean exposure | MaxDD | trades | excess by half (2017-21H1 / 21H2-25) | IS gate | t at S10 / S25 |
|---|---|---|---|---|---|---|---|---|---|
| ungated L g2% (control) | 4.25 | +28.6 | +36.4 | 0.104 | -36.6% | 838 | +39.5 / +4.9 | (control) | 3.68 / 2.77 |
| ungated L g1% (control) | 2.27 | +20.7 | +34.3 | 0.179 | -72.7% | 1,629 | +21.5 / +1.3 | (control) | 1.31 / -0.68 |
| L g2% ADX keep | -1.83 | -8.5 | +5.6 | 0.186 | -47.9% | 135 | -24.6 / -1.9 | fail | -2.02 / -2.32 |
| L g2% ADX flat | -3.33 | -6.7 | -3.8 | 0.038 | -45.7% | 211 | -9.7 / -2.8 | fail | -3.89 / -4.69 |
| L g2% MA keep | 1.84 | +7.1 | +11.4 | 0.056 | -26.3% | 263 | +4.0 / +7.6 | fail | 1.51 / 1.00 |
| L g2% MA flat | 2.10 | +5.3 | +7.6 | 0.031 | -11.0% | 285 | +3.9 / +6.0 | fail | 1.58 / 0.74 |
| L g1% ADX keep | -2.55 | -17.3 | +7.6 | 0.327 | -70.2% | 375 | -41.2 / -8.9 | fail | -2.99 / -3.65 |
| L g1% ADX flat | -4.14 | -13.0 | -6.3 | 0.088 | -71.1% | 551 | -17.8 / -6.3 | fail | -5.01 / -5.85 |
| L g1% MA keep | 1.10 | +7.5 | +15.4 | 0.105 | -43.8% | 724 | -1.8 / +10.9 | fail | 0.54 / -0.37 |
| L g1% MA flat | 1.32 | +6.0 | +10.0 | 0.052 | -20.8% | 833 | +2.5 / +8.2 | fail | 0.39 / -1.20 |

- **RG FAILS: no gated variant reaches the bar; no finalist goes to the HO** (the HO numbers below are descriptive only).
- Gating LOWERS the excess t in all 8 variants (best 2.10 vs 4.25 ungated). The ADX "sideways" flag is actively harmful: low-ADX
  days precede breakouts, and a ladder that only buys then accumulates into the next trend leg (L g1% ADX keep: exposure 0.33,
  MaxDD -70%). The MA rule cuts drawdowns a lot (L g2% MA flat: -11% vs -37%) by cutting exposure, and with it the return.

# Appendix A.2 Held-out results (opened ONCE 2026-12-16 ~02:36 UTC, `scripts/holdout.py`, flag `out/HO_OPENED`)

Window: FC 2025-12-09..2026-11-30 (357 days; funding data end). BTC -34.3% over that window (-47.8% to 2026-12-08). V7ns +14.3% to
2026-11-30 (it then lost 15.4% in the last 8 days of the year, ending -3.3%, as in the earlier studies). RG: the last 365 days of minutes.

## FC
| sleeve / account, cost | HO return | Sharpe | MaxDD | NW t | funding earned (share of equity) | costs | USD on 85 |
|---|---|---|---|---|---|---|---|
| FC1, R | -3.0% | -1.28 | -2.3% | -1.31 | 1.8% | 4.8% | -2.6 |
| **FC2, R** | **-3.2%** | -1.36 | -3.3% | -1.42 | 1.7% (on 220 of 357 days) | 5.0% | -2.7 |
| FC1 / FC2, R-T3 | -11.9% / -12.1% | | | | | | -10.1 / -10.3 |
| FC1 / FC2, S10 | -3.3% / -3.8% | | | | | | -2.8 / -3.2 |
| FC1 / FC2, S25 | -3.7% / -4.8% | | | | | | -3.2 / -4.1 |
| B50 / D50 / V7ns, R | +1.9% / +8.2% / +14.3% | 0.20 / 0.59 / 0.59 | -12.0% / -10.3% / -20.1% | | | | |
| B25 / D25, R | +5.1% / +11.5% | 0.33 / 0.59 | -16.4% / -15.2% | | | | |
| B50 / D50 / V7ns, S10 | +4.4% / +10.7% / +20.3% | | | | | | |
| B50 / D50 / V7ns, S25 | +1.2% / +8.1% / +14.7% | | | | | | |

- **H-FC1 FAILS** (FC2's HO return is negative: in the bear year funding was low, ~3.6%/yr on the short notional, and 4 transfers at
  ~1.2% of the sleeve each ate it). **H-FC2 had already failed in IS**; the HO repeats it (B50 +1.9% vs D50 +8.2%).
- Reading: on THIS account a cross-venue carry is a fee-transfer machine. The same funding stream on a 1,000+ USD sleeve held at ONE
  venue that offers both spot and perp in one margin account (no transfers) earned ~6.5-6.9%/yr in 2020-2025 (IS, descriptive), and
  on the HO year's funding (~1.7-1.8% of sleeve equity) would have been about +1.5%/yr before trading costs. That is a USD-yield
  product for a larger account with venue/custody risk, not an edge that grows an 85 USD account.

## RG (descriptive only: no variant passed the IS gate)
| variant | HO excess t | HO excess %/yr | HO raw %/yr | exposure | MaxDD | trades |
|---|---|---|---|---|---|---|
| ungated L g2% / g1% | 0.61 / 0.45 | +4.2 / +3.6 | -11.0 / -32.8 | 0.29 / 0.69 | -22.6% / -40.5% | 23 / 27 |
| L g2% ADX keep / flat | -0.49 / 2.24 | -1.7 / +3.8 | -3.2 / +3.0 | 0.03 / 0.01 | -8.7% / -0.8% | 10 / 11 |
| L g2% MA keep / flat | -1.67 / -0.72 | -10.9 / -2.0 | -12.5 / -2.3 | 0.03 / 0.01 | -15.4% / -3.4% | 1 / 3 |
| L g1% ADX keep / flat | 0.18 / 1.41 | +0.8 / +4.9 | -3.8 / +2.8 | 0.09 / 0.04 | -8.4% / -2.3% | 24 / 31 |
| L g1% MA keep / flat | -1.50 / -0.29 | -14.4 / -1.1 | -16.7 / -1.6 | 0.04 / 0.01 | -22.3% / -4.8% | 15 / 18 |
- The only positive HO cells (ADX + flat) had the WORST in-sample t (-3.33, -4.14): sign flips between periods, i.e. noise. Picking
  them now would be selection on the held-out year. The MA rule flagged only 5% of HO days as sideways (a trending bear year).
- **RG verdict: a regime switch does not rescue the grid.** Together with zero_fee_edge (72 ungated ladders, none survived) this
  closes the "grid for sideways markets" lead on BTC spot at this account size for now.

## Count and honesty notes for Appendix A
- Cells run: RG 24 (+6 control re-runs), FC 8 sleeve cells + 6 blend cells + 4 scale sensitivities = 38 registered + 10 descriptive.
  One bug fixed before the HO (premium back-fill). The HO year was opened once by this study; it is non-virgin (opened 6+ times before
  for other questions; first time for carry and gated ladders).
- My expectations that were wrong: FC1 (+1.5%, not +3-5%) and the size of the fixed-fee drag; FC2's HO sign; I expected gating to
  raise the ladder's t, it lowered it in 8/8.
- Limits: the carry uses Binance funding as the perp venue's funding and Bitstamp as the spot price; transfer fees (1 USD / 3 USD) are
  assumptions, not quotes (CEX.IO withdrawal fees were not readable here); the 00:00 UTC funding settlement on an entry day is
  credited although a real entry would miss it (tiny); blends ignore that halving the core's capital makes the exchange minimum bind
  more (it would need an account of ~110 USD for V7's 25-point steps on a 50% sleeve); RG reuses zero_fee_edge's fill model
  (Bitstamp minutes, 1 bp trade-through, no queue).
- Web: Binance USD-M regular tier 0.02% maker / 0.05% taker per Binance's FAQ (search summary; the FAQ defers to a live fee table):
  https://www.binance.com/en/support/faq/360033544231 . No CEX.IO perpetual/funding product was found by search
  (results listed other venues only); CEX.IO Spot docs say "does not provide leverage trading, loans" (fetched in
  gap_instruments_short_yield.md).
