# Recovering V7's short leg and cash yield on a small account (85-250 USD): venues, real funding, liquidation/ADL, operations, yield

Added direction (charter section 9, item 1). Written 2026-12-16 (UTC). Builds on `research_notes/מחקר תחרותי לפי המטרה/gap_instruments_short_yield.md` (the "gap study": S0-S3, I(y)) and `research_notes/למידת תחום הביטקוין והקריפטו/instruments_venues.md` (venue scan). It repeats neither; it quotes them only where a new number changes them.

Method and access (read first):
- **New this time:** I fetched the venues' own public APIs and docs directly (no search-engine summaries): Kraken Futures (funding, instruments, analytics, fee schedules), Hyperliquid (`/info` API and the GitBook docs in Markdown), OKX (v5 public API and its monthly funding archives), Deribit (v2 public API). WebSearch was not used (budget exhausted). Pages I could not open are listed under Gaps.
- Downloads: `/tmp/claude-0/s/396923183262/scratchpad/extra/short_leg_small_venue/dl/`. Scripts: `.../extra/short_leg_small_venue/code/` (`dl_funding.py`, `dl_kraken_basis.py`, `dl_okx_lend.py`, `fund_series.py`, `fund_table.py`, `ilib_r.py`, `venue_runs.py`, `show_venue.py`, `crash.py`, `crash2.py`, `single_venue.py`, `yield_runs.py`). Outputs: `.../extra/short_leg_small_venue/out/` (`fund_table.txt`, `venue_table.txt`, `crash.txt`, `crash2.txt`, `single_venue.txt`, `yield_runs.txt`, `venue_runs.pkl`).
- Engine: `ilib_r.py` is a copy of the gap study's `ilib.py` (frozen V7 `engine`/`simulate` via source transformation). I added two switches that are off by default: rounding the short down to a venue's lot step, and a per-venue funding series. With both off, the gap study's S1 is reproduced exactly: IS CAGR 58.74, HO +31.16 pts vs the gap study's 58.74 / +31.1. `frozen/reverse_bot_v7.py` was imported, never edited.
- **All computations are descriptive replications of frozen V7's own short rule and size.** Nothing was tuned. Counted: 72 venue runs + 24 single-venue/split runs + 12 yield runs + 2 crash-analysis runs (110), plus 16 baseline runs. The held-out year (2025-12-09..2026-12-08, "HO") is **non-virgin**: it has been opened more than 10 times. HO numbers are descriptive only.
- Grades follow charter section 6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or single source; **[N]** tested and failed; **[?]** no evidence. "Computed here" means my own calculation on public data.
- BTC price for sizing: Hyperliquid mark 43,685 USD on 2026-12-16 ([Hyperliquid metaAndAssetCtxs](https://api.hyperliquid.xyz/info)). At that price 0.0001 BTC = 4.37 USD. V7's short is 50 % of the portfolio when the core target is at or below 25 %: about 42.5 USD (0.00097 BTC) on 85 USD and 125 USD (0.0029 BTC) on 250 USD.
- The owner's jurisdiction is unknown and is not assumed. Regulatory and tax content is general.

---

## 1. Per-venue facts: minimum and step, fees, funding history 2020-2026, margin/liquidation, ADL, API, access

### Takeaway
All four perp venues now fit an 85 USD account. OKX's BTC-USDT-SWAP minimum is now **0.0001 BTC**, not the 0.001 BTC in the earlier note. Taker fees are 0.035-0.05 % per side at the entry tier (Kraken's app "Perps" product charges 0.25 %). Funding has been **income** for a constant 1x short at every venue in every year except 2022 at Deribit and Kraken. Hyperliquid paid shorts about 6.5 %/yr more than Binance on average. Its funding includes a fixed 0.01 %/8 h interest term (11.6 % APR). On V7's actual short days, though, the venues differ by less than 0.6 pts/yr of equity. **Kraken's funding API keeps only about 365 days of history**, so forward archiving matters.

### Cited Findings

**Contract size, step, margin (read from each venue's public API on 2026-12-16):**

| Venue / instrument | Size and step | Margin, first tier | Collateral | Source |
|---|---|---|---|---|
| Kraken Futures PF_XBTUSD (linear, USD-margined, "flexible_futures", listed 2022-03-22) | min lot 0.0001 BTC; trade precision 4 decimals; tick 1 USD | retail initial 1 %, maintenance 0.5 % up to 1,000,000 units, rising in 8 tiers to 50 % / 25 %; max position 1,600 BTC in the API vs 1,200 BTC on the support page (conflict). Funding coefficient 8, max relative funding 0.5 %/h. `countriesBanned: []` | Multi-collateral wallet: USD, EUR, GBP, CAD, AUD at 0 % haircut; USDC and USDT 0.5 %; BTC and ETH 1 %; conversion fees 0 % for USDC, USDG, USDT | [Kraken instruments API](https://futures.kraken.com/derivatives/api/v3/instruments); [Kraken Multi-M perpetual specs](https://support.kraken.com/articles/4844359082772); [Kraken collateral currencies](https://support.kraken.com/articles/4843323030164); [Kraken derivatives fees](https://support.kraken.com/articles/360048917612) [E: venue data] |
| Kraken PI_XBTUSD (inverse) | — | — | — | Missing from the instruments list. Its funding history in the v4 API stops at 2026-10-30T16:00Z, so it appears to have been delisted. [P] — [Kraken PI funding API](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PI_XBTUSD) |
| Hyperliquid BTC perp (USDC collateral, USDT-denominated oracle, "technically quanto") | size step 0.00001 BTC (`szDecimals` 5); min order 10 USD (prior note) | max leverage 40x, so maintenance = 1.25 % (half the initial margin at max leverage); cross or isolated | USDC only for BTC perps | [Hyperliquid metaAndAssetCtxs](https://api.hyperliquid.xyz/info); [Hyperliquid contract specifications](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications); [Hyperliquid liquidations](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations) [E: venue docs] |
| OKX BTC-USDT-SWAP (linear) | contract value 0.01 BTC; `minSz` 0.01 and `lotSz` 0.01 contract, i.e. **0.0001 BTC**; leverage up to 100 | isolated tier 1: initial 1 %, maintenance 0.4 % up to 1,000 contracts (10 BTC) | USDT | [OKX instruments API](https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId=BTC-USDT-SWAP); [OKX position tiers API](https://www.okx.com/api/v5/public/position-tiers?instType=SWAP&tdMode=isolated&instFamily=BTC-USDT) [E: venue data; corrects the prior note's 0.001 BTC] |
| Deribit BTC_USDC-PERPETUAL (linear, created 2022-03-09) | contract 0.0001 BTC, min 0.0001 BTC | max leverage 50; max liquidation commission 1 % | USDC | [Deribit get_instrument BTC_USDC-PERPETUAL](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC_USDC-PERPETUAL) [E: venue data] |
| Deribit BTC-PERPETUAL (inverse) | 10 USD contracts, min 10 USD | max leverage 50 | BTC (settles in BTC), so it is not a USD-collateral short | [Deribit get_instrument BTC-PERPETUAL](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC-PERPETUAL) |
| CEX.IO Margin (BTC-USD, BTC-USDT) | 0.00026 BTC and 10 USD | rollover rate and liquidation level unverified (login needed) | BTC, ETH, USDT (not USD) | gap study §1 (verified there) |

**Fees (entry tier, per side):**
- Kraken Pro futures, below 5 M USD of 30-day volume: **maker 0.02 %, taker 0.05 %**. The Kraken app's separate "Perps" product charges **0.25 % to open and 0.25 % to close**, "available in certain geos". The deprecated public fee-schedule endpoint lists both a 0.02/0.05 % schedule and a "Consumer Linear Fees" 0.25/0.25 % schedule. [E] — [Kraken Pro fees](https://www.kraken.com/pro/fees); [Kraken fee schedule](https://www.kraken.com/features/fee-schedule); [Kraken support: derivatives fees](https://support.kraken.com/articles/360048917612); [Kraken fee-schedules API](https://futures.kraken.com/derivatives/api/v3/feeschedules)
- Hyperliquid perps, base tier: **taker 0.045 %, maker 0.015 %**; spot taker 0.070 %, maker 0.040 %. Tiers use 14-day volume. HYPE staking cuts fees by 5-40 %. [E] — [Hyperliquid fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees)
- Deribit BTC_USDC-PERPETUAL: `taker_commission` 3.5e-4 and `maker_commission` 1.5e-4 in the public instrument record, read here as fractions of notional (0.035 % / 0.015 %). [P: API field, unit not confirmed in a fee page] — [Deribit get_instrument](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC_USDC-PERPETUAL)
- OKX: the fee page served to this session was the US-region site and carried no perp fee table. OKX perp fees are **not verified**; the runs below assume 0.05 % taker. [?] — [OKX fees page (region-served)](https://www.okx.com/fees)

**Funding mechanics:**
- Kraken PF: funding is computed hourly as the time-weighted average premium "standardised to a per-hour basis" and divided by n = 8. It settles every hour and is capped at ±0.5 % per hour. The API's `relativeFundingRate` is that hourly rate relative to spot. [E] — [Kraken Multi-M perpetual specs](https://support.kraken.com/articles/4844359082772); [Kraken docs: historical funding rates](https://docs.kraken.com/api/docs/futures-api/trading/historical-funding-rates)
- A different Kraken page served to this session (US-oriented, naming Bitnomial, a CFTC-regulated exchange) describes 8-hour funding (00, 08, 16 UTC) and 0.25 % per side. Kraken says "Kraken Futures is provided by a different licensed Kraken entity depending on where you live", so the product, fees and funding interval depend on the owner's location. [P] — [Kraken futures page](https://www.kraken.com/features/futures)
- Hyperliquid: F = average premium + clamp(interest − premium, ±0.05 %) on an 8-hour basis, paid hourly at 1/8. The interest term is fixed at 0.01 %/8 h = "11.6 % APR paid to short". Funding is capped at 0.5 %/h, is peer-to-peer with no fee, and is paid on oracle-price notional. [E] — [Hyperliquid funding](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding)
- OKX and Binance pay every 8 hours; Deribit funding accrues continuously, with hourly records. [E: data spacing]

**Funding history, computed here** (daily sums × 365; + = longs pay shorts, i.e. a short **receives**). Data: [Kraken PF funding API](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD) (8,902 hourly prints, 2025-12-10..2026-12-16 only); [Hyperliquid fundingHistory](https://api.hyperliquid.xyz/info) (30,977 prints, 2023-05-12 on; 8-hourly until 2023-06-08, hourly after); OKX monthly archives (60 files, 2021-09 and 2022-01..2026-11, via `https://www.okx.com/cdn/okex/traderecords/swaprates/monthly/...`, listed by [OKX market-data-history](https://www.okx.com/api/v5/public/market-data-history?module=3&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=monthly&begin=1640995200000&end=1664995200000)) plus [OKX funding-rate-history](https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100); [Deribit get_funding_rate_history](https://www.deribit.com/api/v2/public/get_funding_rate_history?instrument_name=BTC-PERPETUAL&start_timestamp=1577836800000&end_timestamp=1580515200000) (`interest_1h`; 66,872 hourly prints for BTC-PERPETUAL from 2019-05, 41,810 for BTC_USDC-PERPETUAL from 2022-03); Binance from the bot's local cache. [E for the data; table computed here]

| Year | Binance | OKX | Deribit inverse | Deribit USDC | Hyperliquid | Kraken PF* |
|---|---|---|---|---|---|---|
| 2020 | 17.2 | — | 9.2 | — | — | — |
| 2021 | 30.6 | (Sep only) 4.4 | 16.5 | — | — | — |
| 2022 | 4.2 | 1.6 | **−2.3** | **−3.8** (297 d) | — | **−3.1** (285 d) |
| 2023 | 7.9 | 6.0 | 6.9 | 5.3 | 13.5 (234 d) | 14.5 |
| 2024 | 11.9 | 11.5 | 10.3 | 10.5 | 24.1 | 28.0 |
| 2025 | 5.1 | 4.9 | 5.4 | 3.7 | 10.6 | 11.2 |
| 2026 (to Nov 30) | 3.4 | 3.7 | 2.2 | 3.2 | 5.6 | 3.5 |
| Common window 2023-06-08..2026-11-30 | 7.15 | 6.89 | 6.84 | 6.59 | **14.13** | 15.99* |
| Kraken's actual window 2025-12-10..2026-11-30 | 3.54 | 3.74 | 2.36 | 3.36 | 5.70 | **3.70** (actual) |

*Kraken before 2025-12-11 is **reconstructed** from the hourly public "future-basis" analytic ([Kraken analytics future-basis](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/future-basis?interval=3600&since=1700000000&to=1700100000)) as basis/8 per hour, scaled by OLS on the 370-day overlap. The fit gives k = 0.61 and daily correlation 0.77. The scale is biased: the reconstruction averages 1.9 %/yr in the overlap against 3.6 % actual. **Kraken figures before 2025-12 are [?].**
- Share of days on which a short paid net funding: 2–30 % in most venue-years; 45–77 % in 2022 at Deribit and Kraken. The worst single day for a short was −1.45 % of notional (Deribit inverse, 2020) and −1.52 % (Deribit USDC, 2023, while the contract was young and illiquid). Elsewhere it was −0.02 to −0.64 % of notional. [computed here]
- Daily correlation with Binance funding: OKX 0.82, Hyperliquid 0.73, Kraken 0.73 (reconstructed), Deribit inverse 0.65, Deribit USDC 0.40. Mean difference from Binance: Hyperliquid **+6.5 %/yr**, Kraken (reconstructed) +5.0, OKX −1.1, Deribit USDC −2.5, Deribit inverse −4.6. [computed here]

**Liquidation and ADL rules (published):**
- Hyperliquid liquidates when equity falls below maintenance margin, first with market orders to the book (no clearance fee). If equity falls below 2/3 of maintenance, the liquidator vault (part of HLP) takes over, and "the maintenance margin is not returned to the user". Liquidations use a mark price built from external CEX prices plus Hyperliquid's own book. Isolated positions are liquidated on isolated margin only. [E] — [Hyperliquid liquidations](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations); [Hyperliquid margining](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margining)
- Hyperliquid ADL: if an account or isolated position goes negative, users on the opposite side are ranked by `(mark_price / entry_price) * (notional_position / account_value)`. Their positions are "closed at the previous mark price against the now underwater user". There is "a strict invariant that ... a user who has no open positions will not socialize any losses". [E] — [Hyperliquid auto-deleveraging](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging)
- Kraken PF mark price = index + 30-second EMA of (impact mid − index), with the premium capped at 1 %. [E] — [Kraken Multi-M perpetual specs](https://support.kraken.com/articles/4844359082772)
- OKX BTC-USDT swap insurance fund: about 114.3 M USDT in the latest daily record (2026-12-16). A `bankruptcy_loss` query returned no records, and the `adl` type query was rejected ("Parameter type error"). [P] — [OKX insurance-fund API](https://www.okx.com/api/v5/public/insurance-fund?instType=SWAP&instFamily=BTC-USDT)
- Stress-day data: Kraken publishes daily PF liquidation volume ([Kraken analytics liquidation-volume](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/liquidation-volume?interval=86400&since=1647907200&to=1797400000)). Top days: 2023-08-17 (1,121 BTC), **2026-12-03 (1,087)**, 2026-12-04 (718), 2026-01-31 (686), 2026-08-19 (652), 2024-08-05 (640). [E: venue data]

**API and access:**
- Every venue exposes the public data used here without keys: Kraken Futures REST v3/v4 and the charts analytics; Hyperliquid `/info`; OKX v5; Deribit v2. [E: used here]
- Hyperliquid "API wallets" (agent wallets) "are only used to sign". Use one per trading process and never reuse its address, because pruned nonces can let earlier signed actions be replayed. The prior note reported (secondary) that agent wallets cannot withdraw. [E/P] — [Hyperliquid nonces and API wallets](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/nonces-and-api-wallets)
- Hyperliquid USDC: the minimum deposit is 5 USDC (Arbitrum), and smaller deposits "will not be credited and be lost forever". Deposits are credited in under 1 minute; withdrawals arrive in 3-4 minutes. USDC is natively minted on the L1 via CCTP. [E] — [Hyperliquid API: USDC](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/usdc); [Hyperliquid USDC](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/usdc); [Hyperliquid deposit FAQ](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/deposit-or-transfer-issues-missing-lost/deposited-usdc-or-usdt)
- Kraken: USD moves between the main Kraken balance and the Futures wallet "instantly, for free" (US-served page). [P] — [Kraken futures page](https://www.kraken.com/features/futures)
- Access in general terms, from the prior note's sources:
  - EU: ESMA's 2026-02-24 statement treats retail perps as CFDs, with a 2:1 leverage cap, a risk warning and a KID. A 1x short fits under the cap.
  - UK: retail crypto derivatives remain banned.
  - Hyperliquid's interface terms exclude US and Ontario persons.
  - US users have CFTC venues instead.
  - CEX.IO Margin: "Country restrictions apply".

  [P] — `instruments_venues.md` §1, R8

### Inferences
- **Size no longer separates these venues at 85 USD.** Kraken, OKX and Deribit step in 0.0001 BTC (4.4 USD) and Hyperliquid in 0.00001 BTC with a 10 USD minimum. Rounding down cost about 1 % of the short's price P&L in the runs below; the price component fell from 5.37 to 5.31-5.32 pts/yr. Only Binance/Bybit's 100 USDT floor binds at 85 USD.
- **Funding is a rounding error for V7's short.** V7 shorts in bear phases, when funding is low everywhere. A constant short would have earned about 7 %/yr at most venues in 2023-2026 and 14 % at Hyperliquid. V7's short, held about 21 % of days at about 50 % of equity, gets 0.2-0.9 pts/yr of equity from funding (§2).
- Hyperliquid's structurally higher funding comes from its fixed 11.6 % APR interest term applied hourly to the premium-clamped formula. It pays shorts more in quiet and bull markets, which is when V7 is usually not short.
- Fee differences (0.035-0.05 % vs 0.25 %) matter more than funding differences, but only about 0.5 pts/yr (§2).

### Gaps
- OKX perp fees and Deribit's fee units were not verified on a fee page. Kraken's and OKX's ADL policies were not found: OKX's guessed help URL returned 404, and Deribit's knowledge-base pages are script-rendered and returned no text. Deribit's `get_last_settlements_*` methods (which would carry socialized-loss history) answered "method_switched_off_by_admin".
- Real Kraken funding before 2025-12-10 is not available from the public API, which keeps about one year. The reconstruction is [?].
- KYC levels per venue were not checked this session. The Hyperliquid withdrawal fee was not found on the pages read.
- CEX.IO Margin's rollover rate and liquidation level remain unverified (they need a login).

---

## 2. Value of V7's short leg net of each venue's real funding and fees (frozen V7 exposures)

### Takeaway
At 85 USD on IS 2018-2025, with the core unchanged at CEX.IO's measured 0 %, V7's short on any of the four perp venues keeps **83-89 % of V7's lead over V7ns**: +7.9 to +8.5 CAGR pts/yr, about +6.7 to +7.2 USD/yr. On Kraken's 0.25 % app product it keeps 77 %, and on Binance (100 USDT floor) 13 %. The venue spread (≤ 0.6 pts/yr) is far smaller than year-to-year noise. The gain is entirely a bear-market payoff:
- 2018: large gain;
- 2022-03..2025: +5.2 to +6.1 pts/yr;
- 2023-06..2025: **−5 pts/yr**;
- the bear HO year: +27.4 to +31.2 pts (+23 to +26 USD on 85 USD).

As in the gap study, none of this is statistically significant (S1 p = 0.118 there).

### Cited Findings
- Inputs:
  - venue funding series from §1, filled with Binance funding before each venue's data starts (OKX 2021-09, Deribit USDC 2022-03-11, Hyperliquid 2023-05-12, Kraken actual 2025-12-11; Kraken also with the [?] reconstruction from 2022-03);
  - per-side cost = venue taker fee + 2 bp (Kraken 0.05 %, Hyperliquid 0.045 %, OKX 0.05 % [?], Deribit 0.035 %, Kraken app 0.25 %);
  - lot step and minimum per §1;
  - basis from the Binance premium index, as in the prior S1;
  - no interest;
  - core at cex0 (0 % + 2 bp).
  
  "S1r" also reserves the collateral from the core's cash, as when collateral is moved off CEX.IO. [computed here, `venue_runs.py`; frozen V7 inputs]

**85 USD, IS 2018-01-01..2025-12-08** (V7ns CAGR 49.93, Sharpe 1.06, MaxDD −65.6; V7's lead +9.51 pts/yr). Short split in pts/yr of equity: price, funding, fees.

| Variant | CAGR | dCAGR vs V7ns | % of V7 lead | USD/yr on 85 | Sharpe | price / funding / fees | S1r dCAGR |
|---|---|---|---|---|---|---|---|
| Frozen V7 | 59.44 | +9.51 | 100 | +8.08 | 1.19 | 5.37 / 0.35 / −0.27 | |
| Prior S1 (Binance funding, 0 % fee) | 58.74 | +8.81 | 93 | +7.49 | 1.18 | 5.37 / 0.35 / −0.05 | +8.53 |
| Hyperliquid BTC | 58.22 | +8.29 | 87 | +7.05 | 1.17 | 5.37 / 0.34 / −0.17 | +8.32 |
| Kraken PF (Binance-filled before 2025-12-11) | 58.15 | +8.22 | 86 | +6.99 | 1.17 | 5.32 / 0.35 / −0.18 | +8.20 |
| Kraken PF (reconstructed funding [?]) | 58.42 | +8.49 | 89 | +7.21 | 1.17 | 5.32 / 0.52 / −0.19 | +8.44 |
| Deribit BTC_USDC-PERP | 58.05 | +8.12 | 85 | +6.90 | 1.17 | 5.32 / 0.25 / −0.15 | +8.06 |
| OKX BTC-USDT-SWAP | 57.85 | +7.92 | 83 | +6.73 | 1.17 | 5.31 / 0.17 / −0.19 | +7.89 |
| Kraken app "Perps" 0.25 %/side | 57.29 | +7.36 | 77 | +6.25 | 1.16 | 5.30 / 0.35 / −0.71 | +7.46 |
| Binance USDM (100 USDT min, 0.05 %) | 51.13 | +1.20 | 13 | +1.02 | 1.07 | 166 short days skipped below the minimum | −0.07 |

- Sub-windows at 85 USD (dCAGR vs V7ns, S1):
  - 2020-25: V7 lead +3.39; venues +1.32 (OKX) to +2.14 (Kraken reconstructed); S1r −0.17 to +0.62.
  - 2022-03..2025: V7 lead +7.13; venues +5.24 to +6.02.
  - 2023-06..2025: V7 lead −3.44; venues −4.20 to −5.30, because V7's short lost in the 2023-25 bull.

  The IS MaxDD (−65.6 %, trough 2020-03-12) is unchanged by every variant, since no short was open then. [computed here]
- **HO 2025-12-09..2026-12-08, fresh 85 USD, non-virgin** (V7ns −3.43 %; V7 lead +32.64):
  - Hyperliquid +31.15 (S1r +34.90);
  - OKX +27.51;
  - Deribit USDC +27.42;
  - Kraken PF actual funding +27.38;
  - Kraken app 0.25 % +26.58;
  - Binance 0 (all 155 short days below 100 USDT).
  
  Funding received in the HO: Hyperliquid 0.88 pts, OKX 0.50, Binance 0.48, Kraken 0.38, Deribit USDC 0.36. [computed here]
- **250 USD**:
  - IS lead +8.94. Venues +7.73 (OKX) to +8.29 (Kraken reconstructed), i.e. 86-93 %, or +19.3 to +20.7 USD/yr. Binance now fits: +7.86 with 7 days skipped. Kraken app +7.34.
  - HO: venues +30.0 to +30.9 pts (+75 to +77 USD), Kraken app +28.7.
  
  [computed here]
- From the gap study, for comparison: CEX.IO Margin 1x without caps (S2) keeps 75 % at 5 %/yr borrow and 12 % at 0.12 %/day; with margin.py's caps (S3), 34-46 %. [P] — `gap_instruments_short_yield.md` §3.7

### Inferences
- **Which venue matters much less than whether there is a short at all.** Among the perp venues, the 2018-25 range is 7.9-8.5 pts/yr. Funding explains ≤ 0.35 pts/yr of the spread and fees about 0.15 pts/yr. Lot rounding costs ≤ 0.06 pts/yr. A 0.25 % fee product costs about 0.55 pts/yr more.
- **The expected value is bimodal and rare.** The short's price P&L comes from a few bear legs (§3). In 2023-25 it cost 4-5 pts/yr, and in 2026 it gave about 30 pts. A 1-2 year forward test will mostly measure which regime occurred, not skill.
- On 85 USD, the realistic gross gain is about **+7 USD/yr on average**. In a bear year it is about +25 USD; in a bull year, about −4 USD. Everything in §4 (transfer fees, delay, ADL) is subtracted from this small number.

### Gaps
- Each venue's own basis (premium) history was not used. Binance's premium stands in, and its cost was −0.02 pts/yr. Venue-specific spreads and slippage at 40-125 USD order sizes were not measured.
- Hyperliquid has data only from 2023-05 and Kraken from 2025-12 (real funding); earlier years use Binance funding.

---

## 3. Liquidation and ADL risk on crash days at 1x, required collateral buffer, 2020-03-12 / 2022-11-style days

### Takeaway
At 1x isolated (collateral = notional), a linear BTC short liquidates only after a **+97.5 % (Hyperliquid) to +99.2 % (OKX)** price rise. The worst adverse move inside any of V7's 26 short episodes in 2018-2026 was +31.7 %, so liquidation is remote. At 2x the distance is about 48-49 %, still above every V7 episode but inside the 1-week tail of 2014-2026 (65.8 %). The real crash-day risk is **ADL, outages and timing, not liquidation**:
- V7's short makes its money on crash days: 35 short-days with an intraday drop of at least 8 % produced about 104 pts of summed short P&L, against −46 pts on the other 732 short days.
- Those are exactly the days when venues auto-deleverage profitable shorts.
- V7 was **not** short on 2020-03-12, 2021-05-19, 2022-11-08/09 (FTX), 2024-08-05 or 2025-10-10.
- It **was** short (about 45 % of equity) on 2026-01-31, 2026-02-05 and 2026-12-03..05, which include Kraken's 2nd- and 3rd-largest liquidation days.

### Cited Findings
- Liquidation distance of a linear short with collateral = notional / L is (1/L − mm)/(1 + mm). Results by maintenance margin:

| Venue (maintenance margin) | 1x | 1.5x | 2x | 3x |
|---|---|---|---|---|
| OKX (0.4 %) | 99.2 % | 66.0 % | 49.4 % | 32.8 % |
| Kraken (0.5 %) | 99.0 % | 65.8 % | 49.3 % | 32.7 % |
| Hyperliquid (1.25 %) | 97.5 % | 64.6 % | 48.1 % | 31.7 % |
| CEX.IO if 10 % | 81.8 % | 51.5 % | 36.4 % | 21.2 % |
| CEX.IO if 20 % | 66.7 % | 38.9 % | 25.0 % | 11.1 % |

  [computed here from §1 margins]
- Worst rise after any daily close, Bitstamp 5-minute highs, 2014-2026:

| Horizon | Worst | 99.9th pct | 99th pct |
|---|---|---|---|
| 1 day | 36.0 % (entry 2015-01-14) | 23.3 % | 13.9 % |
| 7 days | 65.8 % (entry 2017-11-30) | 53.6 % | 35.8 % |
| 30 days | 194 % (2017 bubble) | 154 % | 99 % |

  Inside V7's 26 short episodes (2018-01..2026-12), the worst was 31.7 % and the median 4.9 %. [computed here, `crash.py`; local Bitstamp data]
- Crash days (UTC open-to-low ≤ −10 %, plus named events), with daily funding in % of notional (+ = short receives):
  - **2020-03-12**: −40.0 % open-to-low, closed −39.6 %. V7 not short. Binance funding +0.01 %.
  - **2020-03-13**: low −21.4 %, then **+44.7 % from low to close**. V7 not short.
  - **2021-05-19**: −30.1 % open-to-low, +23.6 % low-to-close. V7 not short.
  - **2022-11-08/09** (FTX): −16.8 % / −15.8 %. V7 not short. Kraken liquidations 90 / 75 BTC.
  - **2025-10-10**: −9.9 %, Kraken 529 BTC liquidated. V7 not short.
  - **2026-12-04**: −21.2 % open-to-low. V7 short at 45 % of equity. Kraken 718 BTC (2026-12-03: 1,087 BTC).
  - Crash-day funding was small everywhere: −0.29 % to +0.61 % of notional.

  [computed here; Kraken liquidation analytics as in §1]
- **ADL counterfactual on V7's 35 crash short-days** (intraday drop ≥ 8 %, 2018-01..2026-12-09), short closed and re-opened at the next UTC open:
  - closed **at the day's low**: sum of (ADL − hold) = **+61.3 %** of equity (closing at the low and re-shorting after the bounce helps);
  - closed **midway between open and low**: **−25.5 %** of equity, i.e. −2.9 pts/yr arithmetic if every crash day had such an ADL. Worst single day −3.4 % of equity.

  [computed here, `crash2.py`]
- About the October 2025 ADL episode (from the prior note): "many exchanges" auto-deleveraged profitable shorts, and Hyperliquid ran its "first cross-margin ADL in over two years". [P] — `instruments_venues.md` §4
- Hyperliquid's ADL queue ranks by `(mark/entry) × (notional/account_value)`. Backstop liquidation keeps the maintenance margin. [E] — [Hyperliquid auto-deleveraging](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging); [Hyperliquid liquidations](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations)
- Hyperliquid BTC is a quanto: USDT oracle, USDC collateral, no conversion. USDC traded at about 0.88 USD in March 2023 (prior note). [E/P] — [Hyperliquid contract specifications](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications); `instruments_venues.md` §3

### Inferences
- **Collateral buffer: use 1x isolated with collateral at least equal to notional.** That gives about 97-99 % to liquidation, three times V7's worst in-episode move. It also holds through a 2020-03-13-style +44.7 % intraday rebound, and through a 12 % USDC depeg on Hyperliquid (distance about 85 %). margin.py's existing ≥ 50 % liquidation-distance lock allows at most about 1.9x at these maintenance rates. Leverage gains nothing: the gap study found 2x-3x added liquidations and no return.
- **ADL risk is real but bounded, and a 1x short ranks low in the queue.** On Hyperliquid the rank scales with notional/account value, which is about 1 for a 1x isolated short against 10-40 for leveraged shorts (my inference from the formula). The damage depends on how fast the bot re-opens:
  - re-entry within minutes costs about the move in those minutes plus fees;
  - re-entry at the next daily decision could cost up to the −3.4 %-of-equity worst day computed above.

  An ADL at the low actually helps.
- **A 2020-03-12-style day** is favourable to a short; V7 happened to be flat or long that day. The dangers are:
  - the venue going down or degrading during the move;
  - ADL;
  - the next day's violent rebound (+44.7 % from the low), which matters only to a strategy that opens shorts after the crash. V7 opens at its next daily decision, and its buffer at 1x covers this.
- **A 2022-11-style day (FTX)** is a counterparty event, not a price event. The loss is whatever collateral and unrealized profit sit on the failed venue. Under a split design that is about 50 % of equity during episodes and 0 otherwise; under single-venue migration it is 100 % of the account all the time.

### Gaps
- No public per-venue ADL event history was found (OKX's `adl` query was rejected; Deribit's settlements methods were switched off). The ADL frequency for a 1x short on each venue is unknown.
- Venue uptime on crash days was not measured. Kraken's and OKX's ADL ranking rules were not found.

---

## 4. Operations: one account across two venues, transfers, reconciliation, counterparty exposure; the simplest safe design

### Takeaway
Splitting the account (spot core on CEX.IO, short elsewhere) works financially only if each transfer costs about **0.5 USD or less at 85 USD** (about 1.5 USD at 250 USD). V7 averages 2.8 episodes a year (5 in the HO year), and each needs two transfers. Each 1 USD per transfer costs about 6.5 pts/yr at 85 USD (11.8 pts in a 5-episode year), against a gain of about 8 pts/yr. Parking collateral permanently at the perp venue costs the core's return on the parked share, which is worse than the short's gain at any size. So there are three coherent designs:
- **(A)** stay on CEX.IO: V7ns, or CEX.IO Margin if its rollover is verified low;
- **(B)** move the whole bot to one venue with spot, perp and API earn, giving up CEX.IO's measured 0 % spot fee;
- **(C)** split with per-episode transfers done or approved by the owner, only at about 250 USD and above, and only once the real transfer cost is measured.

### Cited Findings
- Per-episode transfer cost, computed post hoc on the split run (core at CEX.IO 0 %, short at Hyperliquid, collateral reserved), as arithmetic pts/yr:

| Fee per transfer, each way | IS 2018-25, 85 USD | IS 2018-25, 250 USD | HO, 85 USD |
|---|---|---|---|
| 0.5 USD | 1.2 | 0.4 | 5.4 |
| 1 USD | 2.4 | 0.8 | 10.8 |
| 2 USD | 4.9 | 1.6 | 21.6 |
| 5 USD | 12.1 | 4.0 | 53.9 |

  The IS figures are diluted because equity grows from 85 USD to about 3,000 USD. For an account that stays at 85 USD, 2.77 episodes/yr × 2 × fee / 85 is 6.5 pts/yr per 1 USD; at 250 USD it is 2.2. The split run without fees: IS CAGR 58.25 (+8.3 vs V7ns), HO +31.5 %. [computed here, `single_venue.py`]
- **Single-venue designs** (core and short on one venue, collateral reserved). The venue's spot cost is approximated by the engine's cost levels, cex10 = 0.10 % or cex25 = 0.25 %, against V7ns at CEX.IO's 0 %:
  - Hyperliquid-like (spot 0.10 %, Hyperliquid perp and funding): IS 53.41 (**+3.5** pts/yr), HO +34.0 % (**+37.4** pts).
  - OKX-like: IS 53.10 (+3.2), HO +29.9 % (+33.3).
  - Kraken-like (spot 0.25 %, Kraken PF): IS 56.95 (+7.0), HO +25.9 % (+29.3).
  - At 250 USD: +3.7 / +3.3 / +7.2 IS.
  - **Caveat:** V7ns alone scored 45.70 at 0.10 % but 49.05 at 0.25 %. This non-monotonic result comes from the range-harvest sleeve's cost-specific settings (the precomputed trips), so the spot-cost effect is uncertain by ±3 pts and these single-venue figures cannot rank venues. Within each cost level, the short adds about +7.4 to +7.9 pts. [computed here; descriptive]
- Kraken moves USD between its main balance and the Futures wallet instantly and free (US-served page), and accepts BTC as perp collateral at a 1 % haircut. [P] — [Kraken futures page](https://www.kraken.com/features/futures); [Kraken collateral currencies](https://support.kraken.com/articles/4843323030164)
- Hyperliquid: deposits credited in under 1 minute (5 USDC minimum, smaller amounts lost); withdrawals in 3-4 minutes. [E] — [Hyperliquid API: USDC](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/usdc)
- CEX.IO: deposit and withdrawal data ("Processing Info", "Funds Withdrawal to Wallet") are private API actions. The public limits page sets new-customer limits (1,000 USD/day, 3,000 USD/month for the first 3 months) but shows no crypto withdrawal fees. The BTC withdrawal fee of about 0.0005 BTC (about 22 USD now) is secondary, from the prior note. The USDC/USDT withdrawal fee and its networks were **not** found. [P] — [CEX.IO limits and commissions](https://cex.io/fee-schedule); gap study `data/cexdocs_now.html`; `venue_execution.md` §3
- Prior controls, still valid: API keys without withdrawal rights; per-venue exposure caps; a venue-health monitor. [P] — `instruments_venues.md` R4, R5

### Inferences
- **Permanent parking is the worst option.** Parking a share p of equity as idle collateral costs about p × the core's excess return. At p = 50 % (1x) or 33 % (1.5x), and with V7ns's historical about 50 % CAGR, that is 15-25 pts/yr lost to gain 8. A fresh deposit made only for the short is also better used in the core.
- **The split design's hidden cost is security.** For the bot to move collateral itself, the CEX.IO key needs withdrawal rights, which breaks the trade-only-keys rule. Without them, the owner must move money about 6-10 times a year after an alert. V7 decides once a day, so a few hours of delay is acceptable; a 1-day delay is untested (H6).
- **Reconciliation for any two-venue design.** Every day, compare the CEX.IO core position and the venue short (size, side, margin mode, leverage, liquidation distance) with V7's target. Alert on any mismatch. When the target says "short" but no collateral has arrived, stay flat and alert; never borrow, upsize leverage or open cross-margin. Log funding received, fees, ADL or forced-close events, and transfer costs per episode, so that "V7-feasible@venue" is measured on real money.
- **Counterparty exposure by design:**
  - (A) CEX.IO only: 100 % of the account on one venue, all the time, as today.
  - (B) single venue: 100 % on the new venue.
  - (C) split: about 50 % on the perp venue during episodes (about 21 % of days), 0 otherwise.
  
  With a 2 %/yr hazard and 50 % loss given default (an unsourced illustrative rate), design (C)'s extra expected loss is about 0.1 pts/yr.
- **Simplest safe design:**
  - At 85 USD: keep the CEX.IO spot core as is. Add the short only via (A) CEX.IO Margin at 1x isolated if a logged-in check shows rollover ≤ about 10 %/yr (gap study break-even), or via (B) full migration if the owner prefers.
  - Shadow the perp short first. Forward logging is free, since the public funding APIs give everything except fills.
  - At 250 USD or more, (C) becomes viable if the measured round-trip transfer cost is at most about 3 USD.

### Gaps
- Real CEX.IO withdrawal fees for USDC/USDT and their supported networks were not found; nor were Kraken's deposit fees for the same.
- The 1-day-delay cost of per-episode transfers was not computed (H6). Single-venue spot-fee effects need trips rebuilt at each venue's exact fee (H4).

---

## 5. Yield on idle USD/USDT: venues with API access, rate history, risk

### Takeaway
Of the venues studied, OKX publishes a full public history of its Simple Earn (savings lending) rates. USDT averaged 1.5 % in 2022, 4.2 % in 2023, 9.2 % in 2024, 4.2 % in 2025 and 2.0 % in 2026. Applied to V7ns's idle cash (×0.9 haircut), it adds **+1.6 CAGR pts/yr in 2022-2025** (about +1.4 USD/yr on 85 USD) and +0.95 pts in 2026. That is about what V7's own "rf − 1 %" assumption gives (+1.5). It only applies where the cash sits on that venue (design B). In a split design the idle cash stays on CEX.IO, which pays nothing. Hyperliquid has no native yield on margin USDC. Its HLP vault is a market-making and liquidation strategy with a 4-day lock-up, not a yield product.

### Cited Findings
- OKX public lending-rate history, hourly: USDT from 2021-12-14 (43,865 points), USDC from 2022-07-27 (38,466). Yearly mean actual `lendingRate`:

| Year | USDT | USDC |
|---|---|---|
| 2022 | 1.48 % | 1.00 % |
| 2023 | 4.21 % | 2.86 % |
| 2024 | 9.18 % | 9.49 % |
| 2025 | 4.20 % | 3.94 % |
| 2026 | 2.03 % | 2.15 % |

  Hourly maxima reached 36-104 % in squeezes. The last 30 days averaged 2.35 % for USDT and 1.75 % for USDC. The market rate field (`rate`) reads 3.2 % now. [E: venue data; summary computed here] — [OKX lending-rate-history](https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy=USDT&limit=100); [OKX lending-rate-summary](https://www.okx.com/api/v5/finance/savings/lending-rate-summary?ccy=USDT)
- V7ns plus OKX USDT lending ×0.9 on all idle cash, 85 USD:
  - 2022-01..2025-12-08: CAGR 42.89 → 44.49 (+1.60 pts). V7's rf − 1 % gives +1.54. Mean cash share 37.9 %; mean haircut rate 4.34 %.
  - HO: +0.95 pts (+0.81 USD).
  - At 250 USD: +1.48 / +0.92 pts.

  [computed here, `yield_runs.py`]
- Hyperliquid's HLP "provides liquidity ... through multiple market making strategies, performs liquidations, supplies USDC in Earn, and accrues a portion of trading fees". It has a 4-day deposit lock-up. [E] — [Hyperliquid protocol vaults](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults)
- Kraken's staking page lists PoS-asset APYs. It shows no USD/USDC reward rate, and charges a 30 % commission on flexible staking and Auto Earn rewards. [P] — [Kraken staking](https://www.kraken.com/features/staking-coins); [Kraken staking support](https://support.kraken.com/articles/360037682011)
- From the earlier notes:
  - CEX.IO pays no yield inside Spot Trading (verified), and its Earn product has no API.
  - Binance Simple Earn has a subscribe/redeem API.
  - Failure lessons: Celsius, FTX, Mt. Gox, and USDC's 0.88 depeg in 2023.

  [V/P] — gap study A1, A11; `instruments_venues.md` §3

### Inferences
- **Yield is a small, design-dependent add-on:** about +1-1.6 pts/yr (about 1 USD/yr on 85 USD), and only where the core's cash sits on a venue with an API earn product (OKX, Binance; Kraken's USD rewards unverified). Recent rates (2 %) are below the 2022-25 average.
- An idle balance is an unsecured claim on the venue, and the expected loss is of the same order as the yield (prior note). Use flexible products only, never locked ones or the HLP vault, and keep promotional rates out of any model.
- In the split design, the useful yield would be on the collateral during episodes. No perp venue here was verified to pay interest on margin USD or USDC.

### Gaps
- Kraken's USD/USDC reward rates and API, Deribit's collateral yield, and OKX's redemption latency (needed for per-trade auto-redeem) were not verified. CEX.IO's Earn page was not reachable (cex.io/earn returned 404).

---

## General regulatory and tax notes (no jurisdiction assumed)
- Common rule types the owner should check before any perp venue [P, prior note sources]:
  - whether the owner's residence is allowed by the venue (terms, geofencing, KYC);
  - whether retail perps count as CFDs or derivatives with leverage caps (the EU 2:1 cap fits 1x);
  - whether retail crypto derivatives are banned outright (UK);
  - whether offshore venues are closed to residents (US).
- Questions for an accountant (general, not advice):
  1. How are perp P&L and funding payments classified (capital gain vs income vs business income), and are derivatives marked to market at year end?
  2. Are USD→USDC/USDT conversions and venue-to-venue transfers taxable disposals or neutral moves?
  3. How is stablecoin "earn" taxed (on accrual or on receipt)?
  4. Which records are needed per trade, funding payment and transfer?
  5. Do losses on one venue offset gains on another?

  Full tax treatment belongs to `deposits_custody_tax`.

---

## Candidate hypotheses

Benchmarks per charter: V7ns (CAGR, Sharpe) and hold; MaxDD/CVaR at a CAGR of at least V7ns − 1 pt. Historical tests are screens only. The HO year is in-sample for any new question. Every run is counted (this note: 110 descriptive runs plus 16 baselines).

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| short_leg_small_venue-H1 | A forward shadow of V7's short at one fine-lot perp venue (Kraken PF or Hyperliquid), using real public funding, fees and lot rounding, tracks the S1-venue model. Its forward contribution is what "V7-feasible" means. | §1-2; gap study S1 | P (IS replication 83-89 % of V7's lead, not significant) | forward data (public funding APIs; no account needed for the shadow) | no (forward) | From the 2026-12-13 vault date: log hourly funding at Kraken/HL/OKX/Deribit, and shadow-fill V7 short signals at the next 5-minute mid ± 2 bp + taker fee. Metric: per-episode tracking error of shadow vs model short P&L, and cumulative short contribution in pts. Benchmark: V7ns. Pass (model valid): median abs. tracking error ≤ 0.3 % of notional per episode over ≥ 5 episodes. The contribution itself is reported, not gated, being regime-dependent. |
| short_leg_small_venue-H2 | Per-episode transfer friction is small enough for a split design: measured round-trip cost CEX.IO ↔ perp venue (fees, spreads, delay). | §4 computation | P (break-even computed; real fees unknown) | owner action (one small test transfer each way, user-approved); other venue account | no | Owner performs one USDC/USDT round trip at the smallest allowed size. Record fee, network, minutes to credit. Metric: USD cost per transfer and delay. Pass: ≤ 0.5 USD each way at 85 USD, ≤ 1.5 USD at 250 USD, credit ≤ 2 h. Otherwise the split design is rejected for that size. |
| short_leg_small_venue-H3 | ADL / forced-close robustness: V7's short keeps most of its value if a forced close on crash days is followed by fast re-entry. | §3 ADL counterfactual; Hyperliquid ADL rules | P (−2.9 pts/yr worst case with next-open re-entry) | none (robustness of S1) | yes | Bitstamp 5-minute bars 2018-2026, V7 short crash days (open→low ≤ −8 %). Force-close at a random time between open and low (seeded, 200 draws per day) and re-enter after k ∈ {5 min, 1 h, next UTC open}. Metric: share of S1-venue's IS gain lost. Benchmark: S1-venue. Pass: ≤ 10 % lost at k = 5 min and ≤ 25 % at the next open. |
| short_leg_small_venue-H4 | Single-venue migration (spot + perp + earn on one venue) beats V7ns at CEX.IO 0 %, once the harvest sleeve's trips are rebuilt at the venue's exact spot fees. | §4 single-venue runs (+3.2 to +7.0 IS, unstable) | P | other venue; owner approval | yes | Rebuild trips (vol_core `build_inputs.py`) at HL spot 0.04/0.07 %, OKX 0.08/0.10 % [fee to be verified], Kraken Pro spot tier. Run the core at each, plus the short with venue funding, plus OKX lending where applicable; walk-forward 2018-2025. Metric: ΔCAGR and ΔSharpe (paired block bootstrap) vs V7ns@cex0; MaxDD. Pass (screen): ΔCAGR ≥ +3 pts/yr, MaxDD no worse than +2 pts, and positive in ≥ 2 of 3 sub-periods (2018-21, 2022-25, HO descriptive). A pass licenses only a forward shadow. |
| short_leg_small_venue-H5 | Yield on idle quote cash at OKX's actual historical lending rate is worth ≥ +0.5 pts/yr net of expected counterparty loss. | §5 (+1.6 gross ×0.9 in 2022-25) | P | other venue (single-venue design) | yes | V7ns 2022-01..2025-12 with OKX USDT lendingRate × 0.9 on cash, minus hazard {1, 2, 5} %/yr × LGD 50 % × mean cash share, plus a −12 % one-day mark on cash on 2023-03-11. Metric: net ΔCAGR. Benchmark: V7ns. Pass: ≥ +0.5 pts/yr at hazard 2 %. |
| short_leg_small_venue-H6 | A 1-day delay in opening and closing V7's short (waiting for a transfer) keeps ≥ 80 % of S1-venue's gain. | §4 inference | ? | none | yes | Engine with V7's short signal SH shifted by one UTC day (entry and exit), HL funding, 85/250 USD, IS 2018-2025. Metric: share of S1-venue gain kept, worst episode. Benchmark: S1-venue. Pass: ≥ 80 % kept and worst episode no worse by > 2 % of equity. |
| short_leg_small_venue-H7 | CEX.IO Margin at its real rollover keeps ≥ 60 % of V7's lead with no inter-venue transfer (design A). | gap study S2/S3 grid; §2 | P (break-even 10-20 %/yr) | owner reads the logged-in fee page (rollover, liquidation level) | no | Read the rollover rate b and maintenance m once. Re-run the gap study's S2 (no caps, 1x) at that b and m on IS. Metric: % of V7's lead kept; liquidations. Benchmark: V7ns and S1-venue. Pass: ≥ 60 % kept with 0 liquidations. Then a forward paper stage in margin.py. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| short_leg_small_venue-R1 | Keep V7ns as the real account's benchmark. Report "V7-feasible@venue" = V7ns + V7's short at one fine-lot perp venue with its real funding and fees, about 83-89 % of frozen V7's lead (IS). Venue choice moves it by ≤ 0.6 pts/yr, so one representative venue is enough. | evaluation | nothing |
| short_leg_small_venue-R2 | Start archiving public funding at Kraken PF, Hyperliquid, OKX and Deribit, plus Kraken liquidation volume and OKX lending rates, now. Kraken's funding API keeps only about 1 year; the others are cheap to poll. | data | permission to run a public-data collector on the PC (no keys) |
| short_leg_small_venue-R3 | Do not split the 85 USD account across CEX.IO and a perp venue unless a measured transfer costs ≤ about 0.5 USD each way (H2). Never park collateral permanently at a perp venue. | architecture | one test transfer, if the split is considered |
| short_leg_small_venue-R4 | If a perp short is adopted, the bot enforces: isolated margin, 1x (collateral ≥ notional), liquidation-distance lock ≥ 50 % (margin.py), reduce-only exits, immediate re-entry after any ADL or forced close (logged as an incident), and trade-only keys (Hyperliquid: an agent wallet, a fresh one per process). | safety / rules as bots | approval of the venue and of the rule set |
| short_leg_small_venue-R5 | Daily reconciliation bot for any two-venue setup: core position, short size, margin mode, leverage, liquidation distance, collateral balance and funding received vs V7's target. Mismatch → stay flat and alert. Never auto-upsize leverage. | operations | nothing |
| short_leg_small_venue-R6 | Cheapest decisive check (minutes, no code): read CEX.IO Margin's rollover rate and liquidation level, and the USDC/USDT withdrawal fee and networks, on the logged-in pages. These two numbers choose between designs A and C. | owner decision support | 10 minutes logged in |
| short_leg_small_venue-R7 | Jurisdiction gate before any venue: the owner confirms eligibility and KYC. The bot stores the venue's legal entity and product (e.g. Kraken's product, fee and funding interval depend on location) and refuses to trade a product flagged ineligible. | compliance | residency eligibility check per venue |
| short_leg_small_venue-R8 | Yield only where the core's cash already sits on a venue with an API flexible earn product (design B). Flexible only, capped, no vaults (HLP), promotional rates excluded; log the rate actually paid. In design A or C, skip yield (CEX.IO has none via API). | money rules | choice of design |
| short_leg_small_venue-R9 | Present the owner a 3-option decision with these numbers: (A) CEX.IO only (V7ns; Margin if rollover ≤ ~10 %/yr), (B) migrate everything to one venue (+3 to +7 pts/yr IS, uncertain ±3 pts from spot fees; 100 % on the new venue), (C) split at ≥ 250 USD (+8 pts/yr gross minus transfer costs). All are bear-market payoffs: about +25-30 pts in a 2026-like year, about −4 pts/yr in a 2023-25-like bull. | owner decision support | a decision; deposits if C |
| short_leg_small_venue-R10 | Questions for an accountant (general): classification of perp P&L and funding; whether conversions and transfers are disposals; taxation of stablecoin yield; record-keeping per trade, funding and transfer; cross-venue loss offset. | compliance | an accountant's answers (kept out of the public repo) |
