# Gap study: one venue decision on one set of assumptions (stay on CEX.IO, add CEX.IO Margin, move to one venue, or split)

Written 2026-12-16 (UTC). This gap study pulls together five notes that were written on different bases: `short_leg_small_venue.md` (the short leg and design B), `venue_counterparty_risk.md` (venue hazard), `goal_feasibility.md` (central haircut), `execution_small.md` / `microstructure_orderflow.md` (the thinning CEX.IO book) and `instruments_venues.md` (venue facts). It puts their inputs on one table. It does not repeat those notes, and quotes them only where a number is needed.

Method and access (read first):
- **Sources this session.** WebSearch was not used (the budget is exhausted). Read directly:
  - venue pages and public APIs: kraken.com (Pro fees, app fees, proof of reserves, why-kraken), docs.kraken.com, futures.kraken.com, okx.com (fee pages for seven regions, proof of reserves, docs-v5, v5 public API), hyperliquid.gitbook.io (Markdown pages), api.hyperliquid.xyz, bitstamp.net (API docs and v2 public endpoints), cex.io (limits and commissions page, Terms), trade.cex.io (public Spot API);
  - ESMA's interim MiCA register (`CASPS.csv`, latest entry 2026-12-10);
  - arXiv (export API) and OpenAlex.

  Blocked or unreadable: api.kraken.com (so no Kraken **spot** order book or AssetPairs), web.archive.org (so no old fee-schedule or Terms versions), Bitstamp's fee-schedule and proof-of-reserves pages (Incapsula script wall), the Unit Protocol site and docs (hyperunit.xyz), and app.hyperliquid.xyz.
- **Downloads:** `/tmp/claude-0/s/396923183262/scratchpad/synth/venue_decision_integrated/dl/`. These are untrusted data and were only parsed with `python3 -I`. 10 order-book snapshots per book were taken 2026-12-16 12:20-12:28 UTC, in `dl/books/`.
- **Scripts:** `.../venue_decision_integrated/code/`:
  - `venue_core_runs.py` (engine runs), `mc_central.py` (central haircut), `altday_cost.py` (CEX.IO decision-minute cost);
  - `parse_books.py`, `snap_books.sh`, `decision_table.py`, `show_runs.py`, `h2t.py`, `grep_ctx.py`.
- **Outputs:** `.../venue_decision_integrated/out/` (`venue_table.txt`, `mc_central.txt`, `decision_table.txt`, `books_summary.json`, `altday_cost.pkl`, `venue_core_runs.pkl`).
- **Engine.** I imported `short_leg_small_venue`'s `ilib_r.py` read-only. It is the frozen V7 engine via source transformation, and it reproduces the gap study's S1 exactly. `frozen/reverse_bot_v7.py` was imported, never edited. `BTC_Bot_Live/app` was not touched.
  - **Core only:** `share = 0` turns off the range-harvest sleeve. Its bid notional is `share × cash`, so no harvest bid is ever placed, and results now move monotonically with the fee.
  - Core cost per side = the venue's spot taker fee + `slip` against the Bitstamp close of the 00:05 UTC bar. Slip is 2.5 bp measured for CEX.IO (Q5) and 1 bp for every candidate. 1 bp is at or above every candidate book's median cost up to 1,000 USD (Q5).
  - The short is frozen V7's own rule and size: 50% short when the core target is 25% or less. Costs: perp fee + 1 bp per side, the venue's real funding (Binance-filled before each venue's history), the Binance premium as basis, and collateral reserved from the same account.
  - Yield = rate × 0.9 on all cash.
- **Runs counted:**
  - 131 descriptive engine runs: 19 variants × 3 capitals (85, 250, 1,000 USD) × 2 windows, plus 17 full-period series. Also 1 run for the decision-minute study and 2 probe runs.
  - 3 Monte Carlo scenarios (5,000 paired paths, 5-year horizon).
  - Nothing was tuned or selected.
  - IS = 2018-01-01..2025-12-08. HO = 2025-12-09..2026-12-08, which has been opened more than 10 times (non-virgin, descriptive only).
- **Grades** (charter §6): **[E]** venue's own published data or a primary document read directly, or replicated evidence; **[P]** partial, in-sample, a single snapshot or a single source; **[N]** tested and failed; **[?]** no evidence, or my judgement. "Computed here" means my calculation on public data.
- **Jurisdiction.** The owner's jurisdiction is unknown and is not assumed. Fee pages are reported per region **as each venue serves them**. Several venues serve different products and fees by residence; which one applies to the owner is a private check (R6).

---

## Q1. What each candidate's own API and docs say: entry-tier spot fees, BTC minimum and lot step, native or wrapped BTC (and the bridge risk), a fine-lot 1x perp, API-accessible flexible yield, proof of reserves

### Takeaway
Every candidate has a fine-lot spot BTC market and, except Bitstamp's region-limited product, a fine-lot USD- or USDC-margined perp. They differ mainly in four things: the spot fee (0.07% at Hyperliquid to 0.80% at Kraken's entry tier), which products a given region gets, whether the BTC is native, and the proof of reserves.

**Three corrections to the earlier notes:**
- Kraken Pro's entry spot tier is now **0.40% maker / 0.80% taker**.
- OKX's regular spot fee is **0.08/0.10% only on the global and EU sites**. It is 0.20/0.35% on the US site, and OKX US and OKX Brazil show **no futures tab** at all.
- Hyperliquid's spot BTC is **UBTC ("Unit Bitcoin")**, a non-canonical token bridged by a third party, Unit Protocol. It is not native BTC.

CEX.IO's own limits page publishes a flat **0.25%** spot fee at the entry tier, and CEX.IO Margin rollover at **10%/yr, charged hourly**. That rate is public, so it does not need a login after all.

### Cited Findings

| | CEX.IO (stay) | Kraken | OKX | Hyperliquid | Bitstamp |
|---|---|---|---|---|---|
| **Entry-tier spot fee (maker / taker)** | Published: one rate, **0.25%** for 30-day volume ≤ 10,000 USD (0.23% to 100k ... 0.10% at 20M); no maker/taker split published. Measured on the account: 0% / 0% (charter) [E as published] | Kraken Pro Tier 1: **0.40% / 0.80%** ($0+); Tier 2 (from $2.5K spot 30-day volume): 0.30/0.60 [E, as served 2026-12-16] | Regular user: **0.08 / 0.10%** global (en-gb) and OKX Europe; **0.20 / 0.35%** OKX US; 0.10 / 0.20% Singapore; 0.40 / 0.60% UAE; 0.10 / 0.40% Brazil; 0.70 / 0.70% Australia [E, per regional page] | Spot base tier: **0.040% / 0.070%** (14-day volume; spot volume counts double) [E] | 0.30 / 0.40% below 10k USD [P, secondary only: the fee page and `fees/trading` are blocked or need a login] |
| **BTC spot minimum / lot** | 0.00026 BTC and 10 USD (`get_pairs_info`) [E, sibling note] | 0.00006 BTC (support page, updated 2026-12-15, sibling note); fixture: ordermin 0.00005, costmin 0.5 USD, lot 1e-8 (ccxt, capture date unknown) [E/P] | BTC-USDT and BTC-USDC: **minSz 0.00001 BTC, lotSz 0.00000001** [E, live API] | UBTC: szDecimals 5 (0.00001 BTC step); order value ≥ 10 USD (prior fixture) [E/P] | BTC/USD minimum order **10.00 USD**, 8 base decimals [E, live API] |
| **Native or wrapped BTC** | Native, custodial; withdrawals on the `bitcoin` chain, fee 0.000075 BTC [E] | Native; BTC withdrawal on Bitcoin 0.000015 BTC, minimum 0.000218 [E] | Native, custodial; proof of reserves lists on-chain BTC wallets [E] | **Wrapped/bridged:** UBTC, `fullName` "Unit Bitcoin", `isCanonical: false`, `deployerTradingFeeShare 1.0`. Bitcoin-network deposits are "managed by Unit Protocol"; minimum 0.0003 BTC; "Deposits below 0.0003 BTC will result in a loss of funds"; about 30 minutes to arrive; failed deposits go to the Unit team [E] | Native; BTC on the `bitcoin` network, withdrawal minimum 0.00006 [E] |
| **Fine-lot 1x perp** | None. CEX.IO Margin instead: shorts allowed on BTC-USD and BTC-USDT, 0.00026 BTC / 10 USD minimum, collateral BTC/ETH/USDT (gap study). Published margin fees: **open 0.1%, close 0.1%, liquidate 1%, settle 0.1%; rollover fixed 10%/yr on BTC, USD, USDT and USDC, charged every calendar hour (HPR)**. The page was served with `geoData.countryCode "US"` [E as served] | PF_XBTUSD 0.0001 BTC lot; Pro futures Tier 1 **0.02% / 0.05%** [E]; the app "Perps" product charges 0.25% per side, "in certain geos" [E] | BTC-USDT-SWAP 0.0001 BTC minimum and step (sibling note) [E]; **swap fee not readable** (the futures tab loads by script) [?]; no futures tab on the US or Brazil pages [E] | BTC perp: 0.00001 BTC step, 10 USD minimum; base taker 0.045%, maker 0.015% [E] | **BTC/USD-PERP**: linear, min 10 USD and 0.00001 BTC, max leverage 10, ISIN EZHKD4DNKHY3 [E]; perp fee not verified [?]; funding history API keeps only 30 days [E] |
| **API-accessible flexible yield** | None in Spot Trading; Earn has no API (sibling notes) [E] | Earn API exists (List / Allocate / Deallocate strategies); strategies are "available to the user based on geographic region"; USD/USDC strategies not verified; 30% commission on flexible staking and Auto Earn [E/?] | **Simple Earn API:** `POST /api/v5/finance/savings/purchase-redempt`, plus a public `lending-rate-history` [E] | USDC supply exists (`allBorrowLendReserveStates`: USDC supply **2.54%/yr** at 56.5% utilisation, 2026-12-16). But the exchange-endpoint doc lists **no supply action**, and portfolio margin's automatic yield needs account value > 10k USD or > 5M USD volume [E/?]. HLP vault: 4-day lock-up, a market-making vault rather than a yield product [E] | Earn API: `POST /api/v2/earn/subscribe/` with `earn_type` STAKING or LENDING and `earn_term` FLEXIBLE or FIXED; rates not public here [E/?] |
| **Proof of reserves** | None found (sibling notes) [P] | Independent third-party accountant; snapshot **2026-09-30**, BTC reserve ratio **103.2%** [E] | Self-published zk-STARK Merkle proof, **49th report (Nov 2026)**, BTC **108%** (156,609 BTC in accounts vs 169,755 in wallets, of which 7,163 with third-party custody); no auditor named [E] | Not applicable. HyperCore state is on-chain. USDC "is natively minted on the Hyperliquid L1" (Circle CCTP); the legacy Arbitrum bridge holds under 10% of HyperCore USDC and was audited by Zellic. There is no reserve proof for UBTC on the pages read [E/?] | Page behind a script wall; not found [?] |

Sources:
- CEX.IO: [limits and commissions page](https://cex.io/fee-schedule) (server data: `spotFee.strategyConfig`, `marginFee`); [get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info); [CEX.IO Terms](https://cex.io/legal/terms).
- Kraken: [Kraken Pro fees](https://www.kraken.com/pro/fees); [Kraken app fees](https://www.kraken.com/features/fee-schedule); [Kraken proof of reserves](https://www.kraken.com/proof-of-reserves); [Kraken Earn API](https://docs.kraken.com/api-reference/earn/list-earn-strategies); [ccxt Kraken fixture](https://raw.githubusercontent.com/ccxt/ccxt/master/ts/src/test/static/markets/kraken.json).
- OKX: fee pages for [global](https://www.okx.com/en-gb/fees), [EU](https://www.okx.com/en-eu/fees), [US](https://www.okx.com/en-us/fees), [Singapore](https://www.okx.com/en-sg/fees), [UAE](https://www.okx.com/en-ae/fees), [Brazil](https://www.okx.com/en-br/fees) and [Australia](https://www.okx.com/en-au/fees); [OKX spot instrument](https://www.okx.com/api/v5/public/instruments?instType=SPOT&instId=BTC-USDT); [OKX proof of reserves](https://www.okx.com/en-gb/proof-of-reserves); [OKX API docs](https://www.okx.com/docs-v5/en/).
- Hyperliquid: [fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees); [`spotMeta` and `allBorrowLendReserveStates`](https://api.hyperliquid.xyz/info); [Bitcoin deposits FAQ](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/deposit-or-transfer-issues-missing-lost/deposited-via-bitcoin-network); [USDC](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/usdc); [audits](https://hyperliquid.gitbook.io/hyperliquid-docs/audits); [manual borrows](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/manual-borrows); [portfolio margin](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin); [exchange endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint); [protocol vaults](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults).
- Bitstamp: [trading pairs](https://www.bitstamp.net/api/v2/trading-pairs-info/); [markets](https://www.bitstamp.net/api/v2/markets/); [currencies](https://www.bitstamp.net/api/v2/currencies/); [API docs](https://www.bitstamp.net/api/); secondary fee from `research_notes/קידום הבוט למטרה העיקרית/venue_execution.md` (CoinBureau).

Further findings:
- **Hyperliquid portfolio margin** sets the stablecoin borrow rate at `0.05 + 4.75 × max(0, utilization − 0.8)` APY and keeps 10% of borrow interest as a buffer. Manual borrows accept HYPE (65% LTV) and BTC (50% LTV) as collateral. [E] — [Hyperliquid portfolio margin](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin); [manual borrows](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/manual-borrows)
- **Bridge-risk base data.** Of the 48 evidence-supported cross-chain bridge incidents found from January 2022 to August 2026, there were **2.676 billion USD** of gross bridge-specific losses. The ten largest were 92.4% of the total; proof forgery and credential seizure made up 86.2%. [P, a preprint; no denominator, so no per-bridge annual hazard] — [arXiv 2611.01587](https://arxiv.org/abs/2611.01587). The Ronin bridge hack lost almost 600 million USD. [P] — [arXiv 2501.03423](https://arxiv.org/abs/2501.03423)
- **Kraken withdrawals:** USDC (Ethereum) 0.4919 USDC; crypto deposits free. **CEX.IO withdrawals:** USDC 1 USD on Arbitrum, Base, Solana, Polygon and Avalanche, 3 USD on Ethereum, minimum 10; USDC-USD book half-spread 1.0 bp, USDT-USD 3.1 bp (2026-12-16). [E] — [Kraken Pro fees (deposit and withdrawal tab)](https://www.kraken.com/pro/fees); [get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info); [get_order_book](https://trade.cex.io/api/spot/rest-public/get_order_book)

### Inferences
- **"OKX fee to be verified" is now resolved per region.** Design B at OKX costs 0.10% taker only for a resident the global or EU entity serves. Through OKX US the spot taker is 0.35%, and there is no perp at all, so the short and design B are impossible there.
- **Hyperliquid's spot core would hold a bridged claim, not BTC.** The account's BTC would be UBTC, redeemable through Unit Protocol, a third party whose documents were not reachable. That adds a bridge and custodian layer on top of the protocol. The USDC leg is cleaner: it is natively minted via CCTP. One unverified option is to hold USDC and take core exposure through the perp, but longs then pay funding, which averaged about 14%/yr on Hyperliquid in 2023-26 (`short_leg_small_venue.md` §1). That makes it a poor substitute.
- **Kraken's entry tier is now the most expensive of the candidates.** At 0.80% taker, a maker-first core at 0.40% would only work if fills improved far beyond the 4% live fill rate measured on CEX.IO (`execution_small.md`).
- **CEX.IO Margin's rate sits exactly at the A+ threshold.** The published rollover is 10%/yr. That is the gap study's break-even edge ("A+ if rollover about 10%/yr or less"), but the page was served to a US-geolocated client, and the entity that serves the owner may differ.

### Gaps
- OKX swap fee and Bitstamp perp fee: not readable (script-rendered or login-only). The runs assume 0.05% taker for both. [?]
- Bitstamp's entry spot fee: secondary source only.
- Kraken spot book: api.kraken.com is blocked here.
- Unit Protocol (UBTC) custody model, reserves and audits: host not allowed.
- Whether Hyperliquid's USDC supply can be called from an API key (agent wallet): not documented on the pages read.
- Which Kraken Earn strategies exist for USD or USDC in a given region: needs an API key.

---

## Q2. The single-venue comparison rebuilt on the core only (no harvest sleeve), at verified fees plus measured slippage, with the short at the venue's real funding and yield where it exists: ΔCAGR against V7ns at CEX.IO 0%, in raw history and under goal_feasibility's central haircut

### Takeaway
With the harvest sleeve off, every result moves monotonically with the fee. Against V7ns core-only at CEX.IO 0% + 2 bp (IS 2018-2025 at 85 USD: CAGR 56.36%, Sharpe 1.25, MaxDD −47.5%):
- **Core-only fee cost:** −0.97 CAGR pts per 0.10% of spot fee in raw history (−0.74 in the central case).
- **The short at a venue perp** adds about +7.1 to +7.6 pts raw and about +2.0 central. **CEX.IO Margin** at its published 10%/yr adds +5.1 raw and +1.3 central.
- **Design B in raw IS:** HL **+7.0**, OKX global/EU **+6.3** (+7.2 with Simple Earn), Bitstamp +3.6 (fee unverified), Kraken **−0.3** (+3.5 if maker-filled at 0.40%).
- **Design B under the central haircut** (BTC 15%/yr, half of V7's timing edge gone; fees and yield not haircut): HL **+1.7**, OKX **+1.4** (+1.9 with Earn), Bitstamp −0.8, Kraken **−3.8**. The 10th-90th percentile ranges span −7 to +11 pts, and P(beat) is 0.58-0.61 for the best rows.
- **A+** (stay + CEX.IO Margin): +5.1 raw, +1.3 central.
- **The bear HO year** (non-virgin): every design with a short gains +23 to +34 pts.

### Cited Findings
- **Fee stand-ins are verified in Q1.** CEX.IO 0% / 0.25%; Kraken 0.80% (0.40% maker, optimistic); OKX 0.10% (global/EU) / 0.35% (US, with no perp there); HL 0.07% (UBTC); Bitstamp 0.40% (secondary). Perp fees: Kraken 0.05%, HL 0.045%, OKX 0.05% [?], Bitstamp 0.05% [?]; CEX.IO Margin 0.1% + 10%/yr + 3.1 bp for USD↔USDT per leg. Funding:
  - Kraken: actual from 2025-12-11;
  - HL: from 2023-05-12;
  - OKX: from 2021-09;
  - Bitstamp: Binance as a proxy (its API keeps only 30 days);
  - all Binance-filled before those dates.
  
  Yield: OKX's historical USDT Simple Earn rate × 0.9 (zero before 2021-12-14). An HL "USDC supply at today's 2.54% × 0.9" scenario is shown, but Q1 found no API route for it. [computed here, `venue_core_runs.py`]
- **Main table (ΔCAGR pts/yr vs V7ns core-only at CEX.IO 0% + 2 bp, same capital and window).** Central = the paired 5-year Monte Carlo median of ΔCAGR. [P, computed here; `out/decision_table.txt`]

| Variant | IS 85 | IS 250 | IS 1,000 | HO 85 (non-virgin) | MC history | Central A (as written) | **Central B** (p10..p90) | P(beat base), central B |
|---|---|---|---|---|---|---|---|---|
| A: CEX.IO 0% + measured 2.5 bp | −0.05 | −0.05 | −0.05 | −0.03 | −0.05 | −0.02 | **−0.04** | — |
| A-rev: CEX.IO 0.25% (zero fee revoked) | −2.47 | −2.35 | −2.53 | −1.40 | −2.36 | −0.94 | **−1.88** (−2.71..−1.34) | 0.00 |
| A+: CEX.IO 0% + Margin short (10%/yr, 0.1%/side) | +5.07 | +5.14 | +5.09 | +28.77 | +6.86 | +1.30 | **+1.27** (−7.39..+10.25) | 0.58 |
| A+rev: CEX.IO 0.25% + Margin short | +2.59 | +2.63 | +2.56 | +27.05 | +4.48 | +0.40 | **−0.54** (−9.47..+8.23) | 0.46 |
| B-Kraken core only, 0.80% | −7.51 | −7.42 | −7.66 | −4.28 | −7.34 | −2.96 | −5.85 | 0.00 |
| B-Kraken 0.80% + PF short | −0.34 | −0.39 | −0.41 | +22.65 | +1.24 | −0.87 | **−3.76** (−13.24..+5.07) | 0.29 |
| B-Kraken 0.40% (maker, optimistic) + PF | +3.54 | +3.65 | +3.58 | +26.52 | +5.02 | +0.60 | −0.85 | 0.45 |
| B-OKX core only, 0.10% | −0.88 | −0.86 | −0.90 | −0.50 | −0.79 | −0.32 | −0.63 | 0.00 |
| B-OKX 0.10% + swap short | +6.28 | +6.37 | +6.37 | +28.47 | +7.80 | +1.66 | **+1.38** (−7.42..+10.46) | 0.58 |
| B-OKX 0.10% + short + Simple Earn | +7.18 | +7.29 | +7.28 | +29.68 | +8.53 | +1.93 | **+1.89** (−6.86..+11.09) | 0.61 |
| (B-OKX 0.35% + short + Earn: US fee, but no perp in the US) | +4.66 | +4.74 | +4.70 | +28.16 | +6.05 | +1.01 | +0.01 | 0.50 |
| B-HL core only, 0.07% (UBTC) | −0.59 | −0.59 | −0.60 | −0.33 | −0.51 | −0.21 | −0.40 | 0.00 |
| B-HL 0.07% + perp short | +6.98 | +7.01 | +6.97 | +32.06 | +8.33 | +1.86 | **+1.67** (−7.08..+10.86) | 0.60 |
| (B-HL + USDC supply 2.54%, no API route found) | +8.49 | +8.50 | +8.47 | +34.02 | +9.82 | +2.40 | +2.78 | 0.66 |
| B-Bitstamp core only, 0.40% (secondary fee) | −3.76 | −3.67 | −3.83 | −2.13 | −3.64 | −1.45 | −2.90 | 0.00 |
| B-Bitstamp 0.40% + perp short (fee ?, Binance funding) | +3.64 | +3.67 | +3.59 | +29.28 | +5.05 | +0.61 | −0.83 | 0.45 |
| C: CEX.IO 0% core + HL perp short, gross of transfers | +7.55 | +7.58 | +7.55 | +32.54 | — | — | ≈ +2.0 (short increment) | — |
| C: CEX.IO 0% core + Kraken PF short, gross of transfers | +7.51 | +7.57 | +7.55 | +28.83 | — | — | ≈ +2.0 | — |

- **Short-sleeve split** (IS, 85 USD, pts/yr of equity):
  - venue perps: price +5.15 to +5.24, funding +0.17 (OKX) to +0.35, fees −0.15 to −0.16;
  - CEX.IO Margin: price +5.24, **borrow −0.94**, fees −0.33, conversion −0.08.
  - 22 episodes in IS and 5 in HO. No short was skipped for being below a minimum at any venue or capital.

  [computed here, `out/venue_table.txt`]
- **Core turnover** is 6.2-6.4× equity a year (IS) and 5.4-5.7× (HO), with about 23 core trades a year. [computed here]
- **Baselines** (core-only V7ns at CEX.IO 0% + 2 bp): IS CAGR 56.36 / 55.10 / 54.81% at 85 / 250 / 1,000 USD; HO +2.89 / +1.99 / +1.42%. [computed here]
- **Side finding (outside the venue question):** with the harvest sleeve on, V7ns at cex0 scored **49.93%** IS CAGR (MaxDD −65.6%) and −3.43% HO at 85 USD (`short_leg_small_venue` outputs). With it off: 56.36% (MaxDD −47.5%) and +2.89% HO. At 250 USD: 50.75 vs 55.10 IS and −4.67 vs +1.99 HO. [P, descriptive, same engine]
- **Central method.** The goal_feasibility design (stationary bootstrap of joint daily returns, L = 60, BTC drift shifted to a 15% median CAGR, 50% timing haircut), paired across variants, 5-year TWR, 5,000 paths, 2014-01-02..2026-12-08.
  - Method A (as written) haircuts each series' own timing term, which also halves its fee drag and yield.
  - Method B haircuts the core's common timing (24.8 pts/yr) and each short leg's own increment, but not fees or yield.
  
  The central short increment is +2.0 (HL and OKX pairs) and +1.3 for CEX.IO Margin. goal_feasibility's "+2.4 to +3.3" included the harvest sleeve. [computed here, `mc_central.py`]

### Inferences
- **Design B is now rankable:**
  1. HL and OKX (global/EU): about +6-7 raw, +1.4-1.9 central;
  2. A+ (CEX.IO Margin): +5.1 raw, +1.3 central;
  3. Bitstamp: about +3.6 raw, −0.8 central, on an unverified fee;
  4. Kraken at the entry tier: about 0 raw, −3.8 central.
- **The rankings are close in the central case.** HL, OKX and A+ are within 0.6 pts of each other, while the 10th-90th percentile ranges are about 18 pts wide. Eligibility and venue risk (Q3) should decide among them, not the point estimate.
- **The charter's "0% fee is worth about 5 pts" was a harvest-sleeve number.** For the core alone, 0% versus 0.25% is worth **2.4-2.5 pts raw and 1.9 central**. Versus 0.10% it is worth **0.9 raw and 0.6 central** (measured, replacing "perhaps 2, not measured").
- **Account size barely changes the single-venue rows** between 85 and 1,000 USD: every minimum fits and the turnover is the same. It matters only for the split (C, Q6).

### Gaps
- One window, in-sample. No walk-forward and no significance test. The gap study's S1 was not significant (p = 0.118), and none of these deltas would be either (H1).
- The short's funding before each venue's history is Binance's. The Bitstamp perp has no history (30-day API).
- The perp fees for OKX and Bitstamp are assumed.
- A 1-day transfer delay for C was not modelled (`short_leg_small_venue-H6`).

---

## Q3. Regulatory and counterparty profile checkable without assuming the owner's jurisdiction (MiCA register, entity and licence per region as published, age, proof of reserves), and the hazard and loss-given-default grid that follows, against CEX.IO's 1-5%/yr

### Takeaway
On the published facts, all three large CEXs (Kraken, OKX, Bitstamp) have an EU entity on ESMA's MiCA register, a decade or more of operation and a published proof of reserves (Kraken and OKX). CEX.IO has none of these. Hyperliquid has no legal entity on the pages read and adds bridge risk through UBTC.

My planning grid is a judgement [?] anchored on the closure studies:
- **CEX.IO:** 1-5%/yr, central 2%.
- **Kraken, OKX, Bitstamp:** 0.5-2%/yr, central 1%.
- **Hyperliquid:** 1-5%/yr, central 2%.

Loss given default depends more on **which entity serves the owner** than on the brand: 10-50% with a segregation duty (MiCA or a US segregation statement), 50-100% offshore without one. As a share of the account per year, the central expected loss is **1.5 pts for CEX.IO via its offshore entity**, 0.3 for a regulated Kraken, OKX or Bitstamp entity, 0.75 for OKX global and 1.2 for Hyperliquid [?].

### Cited Findings

| Venue | MiCA register (ESMA, latest entry 2026-12-10) | Entities and licences as the venue publishes them | Age (published) | Proof of reserves |
|---|---|---|---|---|
| CEX.IO | **Absent**; "CEX.IO Europe S.L." is withdrawal-only for EU/EEA users | CEX.IO Corp (US, money transmitter, segregation statement); CEX.IO Markets UK (FCA AML registration); Axira (Canada, FINTRAC); **CEX OVRS LLC, St. Kitts and Nevis**, for everyone else, with no licence named and no segregation clause found | "Founded 2013" | None found |
| Kraken | **Payward Global Solutions Ltd** (CBI, operation of a trading platform, 25/06/2025) and **Payward Europe Solutions Ltd** (CBI, custody, 25/06/2025) | "Kraken Futures is provided by a different licensed Kraken entity depending on where you live" (sibling note); app perps 0.25%/side "in certain geos" | "© 2011–2026 Payward, Inc." | Third-party accountant; snapshot 2026-09-30; BTC 103.2% |
| OKX | **OKX Europe Limited** (MFSA, 27/01/2025) | OKX US (San Jose, NMLS #1767779; spot only on its fee page); OKX Europe (MFSA, MiCA CASP); OKX Australia Pty Ltd, with derivatives issued by OKX Australia Financial Pty Ltd under an AFSL; OKX Middle East Fintech FZE (VARA, VL/23/12/003); OKX Singapore; OKX Brazil (spot only); global site with no entity in the footer | Copyright "2017 - 2026 OKX.COM" | Self-published zk-STARK, monthly (49th, Nov 2026); BTC 108% |
| Hyperliquid | Absent (a protocol, not a CASP) | No entity or licence on the docs read. Interface terms exclude US and Ontario persons (sibling note, secondary). BTC deposits are run by **Unit Protocol**, a third party | — | Not applicable; on-chain state. UBTC reserves not checked |
| Bitstamp | **Bitstamp Europe S.A.** (CSSF, 15/05/2025) | "Bitstamp by Robinhood", NMLS #1905429; the BTC/USD-PERP carries an ISIN | Not verified this session | Not found (blocked page) |

Sources:
- [ESMA interim MiCA register, CASPS.csv](https://www.esma.europa.eu/sites/default/files/2024-12/CASPS.csv) (430 rows; the 2025 dates above are the authorisation dates; "GC Exchange" and "Cexrqw.com" matched only on the "CEX" string and are unrelated);
- CEX.IO rows: `venue_counterparty_risk.md` Q1 ([CEX.IO Terms](https://cex.io/legal/terms), [Privacy](https://cex.io/legal/privacy), [About](https://cex.io/about));
- Kraken: [Kraken why-kraken page](https://www.kraken.com/why-kraken); [Kraken proof of reserves](https://www.kraken.com/proof-of-reserves);
- OKX: the regional fee pages listed in Q1 (footers and product tabs); [OKX proof of reserves](https://www.okx.com/en-gb/proof-of-reserves);
- Hyperliquid: [Bitcoin deposits FAQ](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/deposit-or-transfer-issues-missing-lost/deposited-via-bitcoin-network);
- Bitstamp: [Bitstamp API docs page](https://www.bitstamp.net/api/) (footer); [Bitstamp markets](https://www.bitstamp.net/api/v2/markets/).

All [E] for what the documents say.

- **Base rates** (from `venue_counterparty_risk.md` Q2):
  - Fantazzini-Calabrese: the "public team, age > 2.5 years" cell is about 2.2%/yr (95% CI about 0.7-5.1%/yr, 5 events), against 12.6%/yr across all exchanges.
  - Each doubling of volume cuts the odds of closing by 12% (Moore et al.).
  - Customer outcomes for 38 closures: 5 fully refunded, 5 partly refunded, 6 nothing, 22 unknown.
  
  [E for the periods studied] — [MDPI full text](https://www.mdpi.com/1911-8074/14/11/516); [doi 10.1145/3155808](https://doi.org/10.1145/3155808)
- **Bridge incidents:** 48 incidents and 2.676 billion USD in 2022-2026 (Q1). [P] — [arXiv 2611.01587](https://arxiv.org/abs/2611.01587)

**Hazard × LGD grid** (expected loss in pts/yr of the share held on the venue: p × LGD; inputs are my judgement [?]). [computed here, `decision_table.py`]

| Profile (a venue serves the owner through one of these; which one is a private check) | Hazard p (central) | LGD (central) | Expected loss, pts/yr: range (central) |
|---|---|---|---|
| CEX.IO via an offshore entity (OVRS type: no segregation clause found) | 1-5% (2%) | 50-100% (75%) | 0.50-5.00 (**1.50**) |
| CEX.IO via an entity with a segregation statement (Corp-US type) | 1-5% (2%) | 10-50% (30%) | 0.10-2.50 (0.60) |
| Kraken / Bitstamp / OKX via a MiCA- or US-regulated entity | 0.5-2% (1%) | 10-50% (30%) | 0.05-1.00 (**0.30**) |
| OKX via its global (offshore) entity | 0.5-2% (1%) | 50-100% (75%) | 0.25-2.00 (0.75) |
| Hyperliquid (protocol, Arbitrum bridge, UBTC via Unit) | 1-5% (2%) | 30-100% (60%) | 0.30-5.00 (**1.20**) |

### Inferences
- **Why the large CEXs get a lower hazard.** Each is old with a named team (the 2.2% cell). Each trades far more volume than CEX.IO's roughly 4 BTC a day (the volume effect alone shrinks the odds by several times). Each has a MiCA-authorised EU entity and a reserve proof (third-party for Kraken, self-run for OKX). None of this rules out an FTX-type fraud, which the closure models explicitly miss (BCRA 2023, in the sibling note). That is why the upper edge stays at 2%.
- **Why Hyperliquid's hazard is not lower than CEX.IO's.** It has no corporate counterparty. Its failure modes are protocol, oracle and bridge failures, plus the UBTC custodian, whose documents were not reachable. Bridge losses are concentrated in proof forgery and key seizure. I found no annual hazard for a single bridge, so this row is the least grounded [?].
- **Which entity holds the account matters more than the brand.** The same brand can be a MiCA CASP with custody duties (OKX Europe, Payward Europe, Bitstamp Europe) or an offshore entity (OKX global, CEX OVRS).
- **Compared with CEX.IO's 1-5%/yr,** a regulated large-CEX entity cuts the central expected loss by about **1.2 pts/yr** (1.5 → 0.3). That is about as large as the whole central ΔCAGR of the best B rows (Q2). The venue-loss term is therefore not a footnote: on these judgement inputs it can decide the ranking.

### Gaps
- No hazard estimate exists for top-tier exchanges after 2020, or for a single bridge or protocol. The whole grid is judgement.
- Kraken's and Bitstamp's founding years, OKX's enforcement history and Hyperliquid's terms were not read from primary pages this session.
- Whether OKX's global entity or Kraken's non-EU entities segregate client assets was not checked.

---

## Q4. At what CEX.IO fee does moving dominate staying, and is there any public record of CEX.IO changing or ending zero-fee pricing?

### Takeaway
Against **staying without a short (A)**, moving to HL or OKX global/EU dominates at **any** CEX.IO fee, including today's 0%: +6.3 to +7.2 raw and +1.4 to +1.9 central, before venue loss.

Against **staying with CEX.IO Margin (A+)**:
- At 0%: HL and OKX lead by +1.2 to +2.1 raw. In the central case the gap is only +0.1 to +0.6, which is a tie.
- Moving dominates clearly once CEX.IO's effective fee reaches about **0.10%** (A+ falls about 0.7 pts per 0.10%, central).
- At the published **0.25%**, A+ is +2.6 raw and −0.5 central, against +1.4 to +1.9 for B.
- **"0% for makers only"** behaves like 0.25% for this core: only 4% of live maker orders filled.
- Kraken at the entry tier beats A only above a CEX.IO fee of about 0.5% (central) and never beats A+ below 0.69%.

No public record of CEX.IO changing or ending zero-fee pricing was found; old page versions were not reachable. But CEX.IO's own documents describe zero fees as **revocable promotions and expiring "trading fee balances"**.

### Cited Findings
- **Fee slopes and break-evens** (computed from Q2):
  - Raw IS at 85 USD: A loses 0.967 pts and A+ 0.992 pts per 0.10% of CEX.IO fee.
  - Central B: 0.737 and 0.725 pts per 0.10%.
  - Break-even CEX.IO fee above which each candidate beats A+ (central B): HL −0.05% and OKX + Earn −0.08%, i.e. they already lead at 0%; OKX without Earn −0.01% (a tie at 0%); Bitstamp +0.29%; Kraken 0.40% +0.29%; Kraken 0.80% +0.69%.
  - Raw: HL −0.19%, OKX + Earn −0.21%, Kraken 0.80% +0.55%.
  
  [computed here, `decision_table.py`]
- **The measured maker fill rate on CEX.IO is about 4% (6/158),** so a maker-only zero fee leaves the core paying the taker fee on most trades. [P] — `execution_small.md` §1/§3
- **CEX.IO's published spot schedule today** is one rate per volume tier, 0.25% at ≤ 10,000 USD of 30-day volume. Neither 0% nor a maker/taker split appears. [E] — [CEX.IO limits and commissions](https://cex.io/fee-schedule)
- **Terms (CEX OVRS LLC, last updated 29 June 2026):**
  - cl. 14.1.5: CEX.IO "may amend, introduce, withdraw, waive, discount or vary any Charges, fee schedule, pricing tier ...";
  - cl. 14.1.6: "promotional, preferential, discounted, rebated, reduced-fee, zero-fee or other special pricing ... shall be temporary, conditional and revocable ... and may be withdrawn ... at any time".
  
  The US-entity terms in the same document add:
  - cl. 5.6: "For specific types of Orders, the Transaction fee may differ from those published";
  - cl. 5.7: fee changes "shall become effective the moment they are posted on the Site".
  
  [E] — [CEX.IO Terms](https://cex.io/legal/terms)
- **Spot API docs.** "Trading Fee Balance information" is returned "if Client has obtained it in the framework of certain promo campaign". It includes "promo name, currency name, total balance and expiration date". Examples are `welcome_bonus` with an `expirationDate` and `lifetimeBonus`. Fills carry `commissionDetails.tradingFeeBalanceAmount`. [E] — [CEX.IO Spot API docs](https://trade.cex.io/docs/) (saved copy in `short_leg_small_venue/out/cexdocs.txt`)
- **Archive check:** web.archive.org is blocked from this session, so earlier fee-schedule and Terms versions could not be compared. The Terms change dates known from the sibling note are 2026-06-29 (Terms) and 2026-09-24 (Privacy). [gap]

### Inferences
- **The measured 0% may not be a rate at all.** It may be a promo fee balance being drawn down, which would end without any change to the published schedule. That is the most concrete risk to design A, and only the owner's private fill records can settle it (H4).
- **The decision is not fee-driven at today's 0%.** It turns on whether the owner wants the short at all and can legally get it at an eligible venue, on venue risk (Q3), and on operations. The fee becomes decisive only if CEX.IO's effective rate rises to about 0.10% or more.

### Gaps
- No archived versions of CEX.IO's fee pages or Terms.
- Whether CEX.IO's limits page differs by geolocation or entity: one fetch, served as "US".

---

## Q5. Has the post-2026-11-21 CEX.IO regime pushed the realistic cost of a core trade above the 2 bp assumption? Measured on alt_day bid/ask at the core's decision minutes, and compared with the candidates' books

### Takeaway
Slightly, and only on average:
- **At the core's decision minute** (the 00:05 UTC bar), the mean cost averaged over buy and sell is **2.3-2.5 bp after 2026-11-21**, against **about 1.0 bp before**. It is asymmetric: **buys about 4.7-4.9 bp, sells about 0 bp**, because CEX.IO's mid sits about +2.7 bp above Bitstamp.
- **In CAGR it is negligible:** −0.05 pts/yr against the 2 bp model.
- **Today's midday snapshots** showed a 3.6 bp half-spread on CEX.IO, against 0.01-0.11 bp at every candidate book (≤ 1.2 bp at 1,000 USD).
- **The real CEX.IO cost risk is the tail:** one actual core buy on 2026-10-30 paid **91 bp** during the peg-offset episode.

### Cited Findings
- **Decision-minute cost from `alt_day`** (CEX.IO best bid/ask minute closes vs the Bitstamp close of the same minute, minute ending 00:05 UTC). Before = 2024-10-01..2026-11-20, 781 days; after = 2026-11-21..2026-12-09, 19 days. [P, computed here, `altday_cost.py`; 19 days is a small sample]

| | Before: mean (median) | After: mean (median) |
|---|---|---|
| Half-spread, bp | 0.97 (0.01, one tick) | **2.33 (3.21)** |
| Buy cost vs Bitstamp, bp | 1.26 (1.15) | **4.94 (5.87)** |
| Sell cost vs Bitstamp, bp | 0.68 (0.93) | −0.27 (0.58) |
| Average of buy and sell, bp | 0.97 | **2.33**; 2.49 at 00:05; 2.13-2.46 for 00:00-00:15 |
| Half-spread over all minutes, bp | 0.97 (p99 4.6) | 2.61 (median 2.5, p99 13.7) |

- **On the core's actual trades since 2024-10-01** (37 trades from the core-only run): mean cost 3.57 bp (median 1.55) before the cut, raised by the 2026-10-30 buy at **91.5 bp**. Two trades fell after the cut, at 1.4 and 4.4 bp. [P, computed here]
- **Order-book snapshots, 2026-12-16 12:20-12:28 UTC, 10 per book.** Median half-spread and median cost averaged over buy and sell from 20 to 1,000 USD:
  - **CEX.IO BTC-USD: 3.61 bp**, flat across sizes (20 levels; median touch 3.8k / 2.9k USD; max 3.9 bp);
  - OKX BTC-USDT 0.01 bp (max 0.01);
  - OKX BTC-USDC 0.01 bp (max 1.17 at 1,000 USD);
  - HL UBTC/USDC 0.11 bp (max 0.97);
  - Bitstamp BTC/USD 0.00 bp (max 0.14);
  - perps: Kraken PF 0.11 (max 0.23), HL 0.11 (max 0.62), OKX swap 0.01, Bitstamp perp 0.11.
  
  Mids against Bitstamp: CEX.IO +2.6 bp, OKX BTC-USDT +12.5 bp (the USDT basis), HL UBTC −0.8 bp. [P, single session] — [CEX.IO get_order_book](https://trade.cex.io/api/spot/rest-public/get_order_book); [OKX books](https://www.okx.com/api/v5/market/books?instId=BTC-USDT&sz=400); [Hyperliquid l2Book](https://api.hyperliquid.xyz/info); [Bitstamp order_book](https://www.bitstamp.net/api/v2/order_book/btcusd/); [Kraken Futures orderbook](https://futures.kraken.com/derivatives/api/v3/orderbook?symbol=PF_XBTUSD)
- **The 2 bp vs 2.5 bp model difference** costs 0.03-0.05 CAGR pts/yr on the core (Q2, row A). [computed here]

### Inferences
- **The 2 bp assumption is roughly right on average after 2026-11-21** (2.3-2.5 bp), and was conservative before (about 1 bp). The thinner book raised the average cost by about 1.4 bp per trade, worth about 0.03% a year at 6× turnover. That does not change any decision.
- **The buy/sell asymmetry is a sign of the follower peg.** CEX.IO's mid now sits above Bitstamp at the decision minute. Buys pay more and sells pay nothing. That does not compound across a round trip, but it matters for attribution against Bitstamp.
- **What does matter is offsets and freezes** (2026-10-30, 91 bp). `venue_counterparty_risk.md`'s L1 guard covers them. No candidate's book showed anything comparable in the snapshots, though one session of snapshots says nothing about their tails.
- **Spread is not a reason to move.** Fees are: at 1 bp of slippage every candidate is cheaper to execute than CEX.IO, but by less than 0.03 CAGR pts/yr.

### Gaps
- Only 19 days of the new regime.
- No depth history for CEX.IO.
- Candidate books: one 8-minute session, and no Kraken spot book.
- Decision-minute cost uses minute closes, not fills.

---

## Q6. One decision table: each row's ΔCAGR range, venue-loss term and exactly what it needs from the owner

### Takeaway
**On these assumptions, no design dominates once the venue-loss term and eligibility are included.**
- **A (stay as is):** 0 ΔCAGR, the highest venue loss (central 1.5 pts/yr via the offshore entity), and needs nothing.
- **A+:** about +1.3 central (+5.1 raw), the same venue loss as A. It needs two owner checks and a margin API the bot does not have.
- **B at HL or OKX global/EU:** about +1.4-1.9 central (+6.3-7.2 raw), with a lower venue loss at a regulated OKX entity (0.3) or similar at Hyperliquid (1.2, plus UBTC bridge risk). It needs eligibility, migration and a new adapter.
- **B at Kraken's entry tier:** loses −3.8 central.
- **C (split):** breaks even only at about **1,000 USD**, not 250, at a measured 1.5-2 USD round trip per episode. At 250 USD the central net is −0.2 to +0.4.

### Cited Findings
**The decision table.** ΔCAGR in pts/yr against V7ns core-only at CEX.IO 0% + 2 bp:
- "raw" = IS 2018-2025 at 85-1,000 USD; "HO" = the non-virgin bear year at 85 USD; "central" = goal_feasibility's haircut, method B (Q2).
- Venue loss = expected loss in pts/yr from the Q3 grid [?] at central (range). Lower is better; the gap to A is shown.
- Transfer costs for C come from the published fees in Q1:
  - CEX.IO → Hyperliquid: CEX.IO USDC withdrawal on Arbitrum, 1 USD [E]; Hyperliquid deposit free, 5 USDC minimum [E]; Hyperliquid withdrawal fee about 1 USD [?].
  - CEX.IO → Kraken: CEX.IO USDC 1 USD [E]; Kraken USDC withdrawal 0.49 USDC on Ethereum [E].
  - This gives a 1.5-2 USD round trip per episode, at 2.77 episodes a year.

| Row | ΔCAGR raw (HO) | ΔCAGR central (p10..p90) | Venue-loss term, central (range); vs A | Exactly what it needs from the owner |
|---|---|---|---|---|
| **A** CEX.IO only, 0% (measured cost 2.5 bp) | −0.05 (−0.03) | −0.04 | 1.50 (0.50-5.00) via the offshore entity, or 0.60 (0.10-2.50) via Corp-US; reference | Nothing. Privately: confirm which CEX.IO entity serves the account (`venue_counterparty_risk-R6`) and check the fee-balance fields (H4) |
| **A, fee revoked to 0.25%** (or "0% for makers only") | −2.4 to −2.5 (−1.4) | −1.88 (−2.71..−1.34) | as A | Nothing to choose; this is the risk inside A |
| **A+** CEX.IO + Margin short at the published 10%/yr | +5.1 (+28.8) | +1.27 (−7.4..+10.3); with a 0.25% fee: +2.6 raw / −0.54 central | as A (all on CEX.IO, plus a margin layer: 1% liquidation fee, USDT collateral) | 1. Confirm CEX.IO Margin is offered to their entity ("Country restrictions apply"). 2. Confirm the logged-in rollover; the public page shows 10%/yr hourly with 0.1% open/close, served as "US". 3. Approve the margin rules (1x isolated, the margin.py locks). 4. **Provide a documented margin API**: the Spot API says it "does not provide leverage trading, loans"; margin.py's actions are blank. Without it, the owner trades about 6 margin orders a year by hand. 5. Convert USD→USDT for collateral (3.1 bp) |
| **B-HL** (UBTC spot 0.07% + perp) | +7.0 (+32.1) | +1.67 (−7.1..+10.9) | 1.20 (0.30-5.00); −0.3 vs A-offshore | 1. Eligibility (interface terms exclude US and Ontario persons, secondary). 2. A self-custody wallet, plus an agent wallet per bot process (cannot withdraw). 3. Accept UBTC (Unit Protocol bridge) as the BTC holding. 4. Move funds as USDC over Arbitrum (5 USDC minimum), or BTC via Unit (0.0003 BTC minimum; smaller amounts are lost). 5. Approve a new exchange adapter, a shadow period and the 24 h rule. 6. No API yield assumed |
| **B-OKX** global or EU (0.10% + swap + Simple Earn) | +6.3 to +7.2 (+28.5 to +29.7) | +1.38 to +1.89 (−7.4..+11.1) | 0.30 (0.05-1.00) via OKX Europe, or 0.75 (0.25-2.00) via global; −0.75 to −1.2 vs A-offshore | 1. **Eligibility for an OKX entity that offers perps and Earn**: the US and Brazil pages show spot only, and EU retail perps fall under ESMA's CFD measures (2:1 cap; 1x fits). 2. KYC. 3. Migration (CEX.IO BTC withdrawal 0.000075 BTC, or USDC 1 USD). 4. Trade-only keys. 5. Verify the swap fee. 6. New adapter, shadow period, 24 h rule |
| **B-Kraken** (Pro Tier 1, 0.80% taker + PF) | −0.3 (+22.7); maker 0.40%: +3.5 (+26.5) | −3.76 (−13.2..+5.1); maker: −0.85 | 0.30 (0.05-1.00); −1.2 vs A-offshore | Eligibility and the entity for spot and futures (region-dependent; the app perps cost 0.25%/side). Not recommended at the entry tier |
| **B-Bitstamp** (0.40%, secondary + perp, fee ?) | +3.6 (+29.3) | −0.83 (−9.8..+8.3) | 0.30 (0.05-1.00) via Bitstamp Europe [?] | Eligibility for the perp, an EU instrument with an ISIN and max leverage 10; verify the spot and perp fees (login); Earn rates via the API |
| **C** split: CEX.IO core + perp short elsewhere (HL or Kraken), collateral moved per episode | Gross +7.5 (+28.8 to +32.5). After 1.5-2 USD per episode: **85 USD +1.0 to +2.7; 250 USD +5.4 to +5.9; 1,000 USD +7.0 to +7.1** (constant-equity drag) | **85 USD: −4.5 to −2.9; 250 USD: −0.2 to +0.4; 1,000 USD: +1.5 to +1.6** | about A's (the second venue holds about 50% of the account on about 21% of days, roughly 10% of account-time) | 1. A second account plus KYC. 2. **About 5-6 manual transfers a year**: the CEX.IO API cannot withdraw, and giving it withdrawal rights would break the trade-only-keys rule. 3. Act within hours of an alert (a 1-day delay is untested, H6). 4. Account ≥ 1,000 USD. 5. One test transfer each way (`short_leg_small_venue-H2`) |

- **Every short-bearing row is a bear-market payoff.** HO is +23 to +34 pts, while 2023-06..2025 cost 4-5 pts/yr (`short_leg_small_venue.md` §2). The central p10..p90 bands cross zero for every row with a short. [P, computed]
- **Episodes:** 22 in IS (2.77 a year) and 5 in HO; at 2 transfers per episode that is about 5.5 transfers a year (11 in a 5-episode year). [computed here]

### Inferences
- **On central numbers alone, with the venue loss added** (ΔCAGR minus the venue-loss difference against A via the offshore entity), the rows order as follows. These are illustrative and dominated by judgement inputs:
  1. B-OKX via OKX Europe: about +2.6 to +3.1.
  2. B-OKX global: about +2.1 to +2.6.
  3. B-HL: about +2.0.
  4. A+: about +1.3.
  5. A: 0.
  6. B-Kraken entry tier: about −2.6.

  **If the CEX.IO account is held by the Corp-US entity, the venue-loss gap shrinks by about 0.9.**
- **The cheapest decisive facts all sit with the owner:**
  1. which entity would serve them at OKX, Kraken, Bitstamp and CEX.IO;
  2. whether CEX.IO Margin is offered to them and has an API;
  3. whether the measured 0% is a promo balance;
  4. whether they want a short leg at all (a bear-market payoff that loses in bull years).

  None of these can be researched publicly without assuming the jurisdiction.
- **C belongs at 1,000 USD and above.** At 250 USD the constant-equity transfer drag (1.7-2.2 pts) eats the whole central short gain (+2.0). The earlier "C at 250 USD or more" used diluted backtest drag, from equity that grew to about 3,000 USD.

### Gaps
- The venue-loss terms are judgement. Hyperliquid's withdrawal fee, Kraken's acceptance of cheap-chain USDC and the transfer delays are unverified. A+'s margin API is undocumented.
- The table assumes the owner can legally use each product; that is not assumed true for any venue.

---

## Candidate hypotheses

Benchmarks per charter: V7ns (here core-only, harvest off) and hold; MaxDD/CVaR at a CAGR of at least V7ns − 1 pt. Historical tests are screens only, and the HO year is in-sample. This note counted 131 descriptive engine runs, 1 decision-minute run, 2 probes and 3 Monte Carlo scenarios. Nothing was selected.

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| venue_decision_integrated-H1 | **Single-venue screen, pre-registered** (replaces `short_leg_small_venue-H4`): core-only V7ns plus V7's short at HL (0.07% spot, 0.045% perp) and at OKX global/EU (0.10% spot, swap; Earn as a separate arm) beats core-only V7ns at CEX.IO 0% on Sharpe | Q2 table (+6.3 to +7.0 raw, +1.4 to +1.7 central); gap study S1 p = 0.118 | P | other venue (to act); nothing to test | yes | IS 2018-2025, frozen engine with `share = 0`, venue fees as in Q1 and 1 bp slip, real funding. **Metric:** ΔSharpe by paired stationary bootstrap (mean block 20 days, 5,000 draws), ΔCAGR, MaxDD. **Benchmark:** core-only V7ns at cex0. **Pass (screen):** ΔCAGR ≥ +3 pts/yr in both 2018-21 and 2022-25, MaxDD no worse by > 2 pts, and Holm-adjusted p < 0.05 across the 4 venue arms (HL, OKX, OKX + Earn, A+). Expected: the CAGR criterion passes and significance fails. A pass licenses a forward shadow only |
| venue_decision_integrated-H2 | **CEX.IO decision-minute cost stays ≤ 3 bp** in the post-2026-11-21 regime; otherwise the core's cost model must rise | Q5 (2.3-2.5 bp mean in 19 days; 3.6 bp midday snapshot) | P | forward data (public CEX.IO book and ticker; keyless) | no | Log the CEX.IO bid/ask, Bitstamp and Binance at 00:00-00:15 UTC daily for 90 days, plus the bot's own fills. **Metric:** mean cost averaged over buy and sell, and buy-side cost, vs Bitstamp, excluding L1-guard minutes. **Benchmark:** the engine's 2 bp. **Pass:** mean ≤ 3 bp and buy-side ≤ 6 bp. Otherwise re-run Q2 row A at the measured value (decision unchanged unless the cost exceeds about 25 bp) |
| venue_decision_integrated-H3 | **A+ is real:** CEX.IO Margin at its actual rollover and fees keeps ≥ 60% of the venue-perp short's gain (computed: 5.07 / 7.55 = 67% IS raw) with no liquidation | Q1 (public 10%/yr hourly, 0.1% open/close, 1% liquidation); gap study S2/S3 | P | owner reads the logged-in Margin terms; a margin API or manual trades | no | Owner records the rollover b, maintenance level and availability once (private). Re-run the A+ row at b with the gap study's S3 locks. **Metric:** % of C-HL's gain kept, liquidations, cap stops. **Benchmark:** C-HL gross and A. **Pass:** ≥ 60% kept with 0 liquidations. Then paper-trade margin.py for ≥ 3 episodes |
| venue_decision_integrated-H4 | **The measured 0% is a promo "trading fee balance"** that will run out or expire, not a 0% rate | CEX.IO docs (`tradingFeeBalancesPerAccounts`, `expirationDate`, `lifetimeBonus`); Terms cl. 14.1.6 | ? | the owner's private fill and account data (kept out of the repo) | no (privately, yes) | From `get_my_account_status_v3` and fills: is there any fee-balance object, with what expiry, and is `commissionDetails.tradingFeeBalanceAmount` > 0 on fills? **Pass ("0% is a rate"):** no fee-balance object and `feeAmount` = 0 on ≥ 20 consecutive fills of each order type used. Otherwise plan on 0.25% from the expiry date (Q4 table) |
| venue_decision_integrated-H5 | **Harvest sleeve value** (flagged outside scope): in the frozen engine, the range-harvest sleeve lowers V7ns's CAGR and deepens its drawdown | Q2 side finding (85 USD cex0: 49.93 vs 56.36 IS CAGR, MaxDD −65.6 vs −47.5; HO −3.43 vs +2.89) | P | none | yes | Walk-forward 2016-2025 with yearly folds, V7ns with and without the sleeve at 0%, 0.10% and 0.25%, plus the live sleeve's settings. **Metric:** ΔCAGR, ΔMaxDD, ΔSharpe (paired bootstrap). **Benchmark:** core-only. **Pass (keep the sleeve):** ΔSharpe ≥ 0 and MaxDD no worse by > 2 pts in ≥ 60% of folds. Otherwise propose retiring it (owner decision) |
| venue_decision_integrated-H6 | **UBTC peg stability:** Hyperliquid's UBTC/USDC mid stays within ±20 bp of Bitstamp BTC/USD (USDC basis removed) on ≥ 99% of hours, with no gap > 100 bp lasting 6 h | Q1 (UBTC = Unit Bitcoin, non-canonical); Q5 snapshot −0.8 bp; bridge incidents (arXiv 2611.01587) | ? | forward data (Hyperliquid `l2Book` and `candleSnapshot`, keyless) | no | Hourly mids for 90 days (plus any backfill `candleSnapshot` allows). **Metric:** distribution of the UBTC basis, and episodes beyond 50 and 100 bp. **Pass:** the thresholds above. A failure removes B-HL or caps its UBTC holding. Also used as an L2-type alarm if B-HL is ever chosen |
| venue_decision_integrated-H7 | **The split's true round trip** (CEX.IO ↔ Hyperliquid or Kraken) is ≤ 2 USD with credit within 1 h each way | Q1 published fees (CEX.IO 1 USD; Kraken 0.49 USDC; Hyperliquid withdrawal fee ?) | P | owner action: one small transfer each way | no | Owner sends the minimum USDC (10) each way once and logs the fees, network, minutes to credit and any travel-rule step (privately). **Pass:** ≤ 2 USD round trip and ≤ 60 min per leg; then C is viable from 1,000 USD (Q6) |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| venue_decision_integrated-R1 | **Show the owner the Q6 table as the venue decision.** Default **A now**. Prepare **B at OKX (global/EU) or Hyperliquid** as a shadow, by eligibility. Take **A+** only if CEX.IO Margin is offered with an API. Take **C** only at ≥ 1,000 USD. State that every short is a bear-market payoff (+23-34 pts in a 2026-like year, about −4 pts/yr in a 2023-25-like bull) and that the central gains (+1.3 to +1.9) are inside a −7 to +11 band | owner decision support | a decision; private eligibility answers (R6) |
| venue_decision_integrated-R2 | **Replace the charter's fee value.** For the core alone, 0% vs 0.25% is worth 2.4-2.5 pts raw and 1.9 central; vs 0.10%, 0.9 raw and 0.6 central. The old "about 5 pts" included the harvest sleeve's turnover | evaluation / research hygiene | nothing |
| venue_decision_integrated-R3 | **Fee-balance check and fee watchdog.** On every fill, log `feeAmount`, `tradingFeeBalanceAmount` and order type; read `tradingFeeBalancesPerAccounts` daily. Alert if a balance object exists (with its expiry) or the effective rate rises above 0. On an alert, switch the cost model to 0.25% and re-show the Q6 table (H4; extends `execution_small-R11` and `venue_counterparty_risk-R7`) | money rules / rule-bot | none (private data stays local) |
| venue_decision_integrated-R4 | Keep CEX.IO's core cost model at 2 bp, with a 3 bp sensitivity. Log the decision-minute cost daily (H2). The real cost risk is peg offsets and freezes (91 bp on 2026-10-30), so keep the L1 execution guard (`venue_counterparty_risk-R1`) | execution / monitoring | nothing |
| venue_decision_integrated-R5 | **Keyless forward shadow of the best B candidates**, needing no account: log Hyperliquid and OKX books at the decision minute, funding (as `short_leg_small_venue-R2`), Hyperliquid's USDC supply rate and OKX's lending rate. Compute "V7ns + short at venue" daily, so the move is judged on forward data (H1, H6) | data / evaluation | permission to run a public-data collector |
| venue_decision_integrated-R6 | **Private eligibility sheet (never in the repo).** For each of OKX, Kraken, Bitstamp and Hyperliquid, record which entity would serve the owner, whether it offers spot, a fine-lot 1x perp and API Earn, and the fee tier shown when logged in. Do the same for CEX.IO (serving entity; Margin availability, rollover and API). Several facts differ by region: OKX US and Brazil are spot only; Kraken's futures entity varies; Bitstamp's perp carries an ISIN; Hyperliquid's interface excludes some regions | compliance / decision support | about 30 minutes of logged-in reading; answers kept private |
| venue_decision_integrated-R7 | **If Hyperliquid is chosen:** treat UBTC as a bridged claim, not BTC. Run a peg monitor (H6) as a venue-health alarm. Fund with USDC over Arbitrum and buy UBTC on the venue rather than depositing BTC through Unit (0.0003 BTC minimum; smaller deposits are lost). Use a fresh agent wallet per process, never a withdrawal-capable key, and no HLP vault | safety / custody | approval; a self-custody wallet |
| venue_decision_integrated-R8 | **Split (C) only from about 1,000 USD**, after one measured test transfer (H7). At 250 USD the constant-equity transfer drag (1.7-2.2 pts) cancels the central short gain. Transfers stay owner-executed: the CEX.IO API cannot withdraw, and withdrawal rights would break the trade-only-key rule | architecture / money rules | about 5-6 manual transfers a year; a second account |
| venue_decision_integrated-R9 | **Add the venue-loss term to every venue comparison** (Q3 grid: CEX.IO offshore 1.5 central, a regulated large-CEX entity 0.3, OKX global 0.75, Hyperliquid 1.2 pts/yr) and report rankings with and without it. Put each venue's proof-of-reserves date and ratio in the venue-health scorecard: Kraken quarterly (2026-09-30, BTC 103.2%), OKX monthly (Nov 2026, BTC 108%), CEX.IO none | evaluation / monitoring | nothing |
| venue_decision_integrated-R10 | **Flag for the hypothesis architect:** test the harvest sleeve's net value (H5). In this engine the core alone had a 6.4 pts higher IS CAGR and an 18 pts shallower MaxDD at 85 USD. It is outside the venue question, but it is larger than any venue effect found here | research priority | nothing (any change to the live sleeves needs the owner's approval and the 24 h rule) |
