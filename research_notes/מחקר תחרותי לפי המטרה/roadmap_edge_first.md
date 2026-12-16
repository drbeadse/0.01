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
