# Gap study: independent check of the six added-direction notes (goal_feasibility, short_leg_small_venue, venue_counterparty_risk, crash_tail_model, forward_data_plan, deposits_custody_tax)

Written 2026-12-16 (UTC), as the missing "verification addendum" for the six notes added under charter §9. These six notes had no verification pass, and they carry the numbers behind the biggest decisions: the planning row, deposits as the top lever, venue designs A/B/C, the CEX.IO hazard, and the "record now" list. This note re-derives their figures. It does not repeat them. **Where this note and one of the six disagree, this note is the later check.** Its own limits are listed under each Gaps heading.

Method and access (read first):
- **Independent code.** I wrote a thin loader of my own for the frozen engine: `BTC_Bot_Live/frozen/reverse_bot_v7.py` is imported and `simulate` is called directly, never edited. It reads the cached inputs `I/F/trips` that the earlier vol_core study built from the bot's read-only store. On top of that loader I wrote my own stationary bootstrap, crash-episode code, alarm code, lot-tax code and deposit injection. Code: `/tmp/claude-0/s/396923183262/scratchpad/synth/verify_added_direction_notes/code/` (`eng.py`, `gf_verify.py`, `gf_engine_checks.py`, `dep_full.py`, `taxlib.py`, `tax_validate.py`, `tax_full.py`, `crash_verify.py`, `alarms_verify.py`, `short_verify.py`, `short_rerun.py`, `parse_venues.py`, `oa_abs.py`, `pdftxt.py`, `h2t.py`). Outputs: `.../verify_added_direction_notes/out/` (`gf_verify.json`, `gf_engine_checks.json`, `small_account_friction.csv`, `dep_full.json`, `dep_S1_full_engine.csv`, `dep_S2_full_engine.csv`, `tax_full.json`, `crash_verify.json`, `crash_capture_20_30.csv`, `alarms_verify.json`, `short_verify.json`). Downloads went to a new, empty `.../verify_added_direction_notes/dl/` and were parsed only with `python3 -I`.
  - Two re-runs deliberately use the authors' own code, to check reproducibility rather than method: `short_rerun.py` imports the short-leg note's `ilib_r.py`/`fund_series.py`; `tax_validate.py` runs the deposits note's simplified engine.
- **Live sources (2026-12-16, 12:15-12:35 UTC).**
  - Venue public APIs: Kraken Futures v3/v4, Hyperliquid `/info`, OKX v5, Deribit v2, CEX.IO Spot public API.
  - Docs: the Hyperliquid GitBook (Markdown), CEX.IO's legal pages, ESMA's interim MiCA CSVs, the BIS WP 1087 PDF (54 pages, pypdf), OpenAlex records and two MDPI full texts.
  - WebSearch was not used (exhausted). No git commands were run.
- **Grades** (charter §6): **[E]** replicated or read from a primary record; **[P]** partial, in-sample or a single probe; **[N]** tested and failed; **[?]** no evidence.
  - A "reproduced" engine number is a replication on the **same data and the same frozen engine**. That shows the computation is right, not that the edge is real. Every simulation here stays in-sample screening (the holdout year has been opened more than 10 times).
- **Counted runs** (all descriptive; none is a trading-rule test):
  - 3 frozen V7ns runs and 3 cost-sensitivity runs;
  - 64 small-account runs (32 start dates × 2 capitals);
  - 433 deposit-injection runs: 1 reference, 216 (S1), 216 (S2);
  - 2 ledger runs;
  - 8 frozen short-leg runs and 5 re-runs with the authors' wrapper;
  - 8 bootstrap scenarios of 10,000 paths each.
- **Privacy and jurisdiction.** No account data, no `state/` or `secrets/`. The owner's jurisdiction is unknown and is not assumed.

---

## Q1. goal_feasibility: do the timing contribution, the central H1 rows, the cliff and the "8 of 12 months" figures reproduce, and is the method unbiased?

### Takeaway
**Everything reproduces within Monte Carlo noise (≤ 1 point).** That covers the timing contribution (26.3 vs 26.5 pts/yr for V7ns, 37.1 vs 37.2 with the short), the central row (V7ns median CAGR **20.3 / 25.2 / 25.4%** at 1/3/5 y against 20.1 / 24.2 / 25.4), P(beat hold) (**56.4 / 66.4 / 73.3%** against 57.6 / 66.8 / 72.8), the no-deposit cliff (22.5 / 37.8 / 42.4% against 22.0 / 37.7 / 42.3), the 25 USD/month cliff (0.9%) and P(≥ 8 of 12 months positive) (36.2 / 19.1 / 10.2% against 35.9 / 19.2 / 10.6).

The method is unbiased on the four points asked about, with four caveats that change no headline:
- The drift target is a mean-log calibration, not a median. The resampled BTC median CAGR is 12.9 / 14.0 / 14.2%, not 15%.
- About 31% of the "timing contribution" is not exposure timing. Of the 26.3 pts/yr, **18.2** is the covariance of exposure with BTC returns, **5.6** is earned on range-harvest (BID) trade days and **2.5** on core-trade days.
- At 1 year the central row is sensitive to block length (20.3% at L = 60, 25.1% at L = 20).
- Small-account friction above the cliff (about −0.5 pts/yr) is not modelled.

### Cited Findings
- **Series.** My own frozen-engine V7ns run (85 USD, cex0, short 0, no interest, 2014-01-01..2026-12-08) is identical to the note's `series.pkl` (maximum absolute daily-return difference 0.0), and BTC returns are identical too. End value 49,231 USD. [E, replication] — `out/gf_verify.json`; [goal_feasibility series](/tmp/claude-0/s/396923183262/scratchpad/extra/goal_feasibility/out/series.pkl)
- **Timing contribution** = mean(r) − mean(previous-day net exposure) × mean(r_BTC), × 365:

| Series | Full sample (here / note) | Excluding HO (here / note) |
|---|---|---|
| V7ns | 26.31 / 26.5 | 24.33 / 24.5 |
| V7+short HL | 37.10 / 37.2 | 33.57 / 33.7 |

  The 0.1-0.2 pt differences come from the note dropping the rows where its fourth (Kraken-app) series is missing. [E] — `out/gf_verify.json`
- **Decomposition of the V7ns timing contribution** (computed here):
  - exposure-return covariance: **18.19** pts/yr;
  - residual r − E_prev × r_BTC: **8.12** pts/yr. Of that residual, 5.59 falls on days with BID (range-harvest) trades, 2.53 on days with core trades only, and **0.00** on days with no trade.
  - For V7+short HL: covariance 27.03, residual 10.07.
  
  So the "timing haircut" also removes the BID sleeve's P&L and any intraday execution effect. That is a defensible choice, but it should be labelled. [P, in-sample] — `out/gf_verify.json`
- **Exposure alignment.** Regressing V7ns daily returns on E × r_BTC gives slope 0.95 (R² 0.93) with the previous day's end-of-day exposure, and slope 0.98 (R² 0.98) with the same day's.
  - The engine moves exposure early in the day, so the previous-day exposure lags on change days.
  - The mean of the two exposure series is the same, so the drift shift −E_prev × d is unbiased on average. It only misplaces the shift on 515 change days.
  
  [P] — computed here (`gf_verify` session)
- **Own bootstrap** (separate implementation: geometric block lengths, circular wrap, seed 2026, L = 60, 10,000 paths) versus the note (`mc2_brief.txt`, `mc_all.json`):

| Scenario | Metric | 1 y here / note | 3 y here / note | 5 y here / note |
|---|---|---|---|---|
| H1 central | V7ns median CAGR | 20.3 / 20.1 | 25.2 / 24.2 | 25.4 / 25.4 |
| H1 central | V7+short HL median CAGR | 21.7 / 22.5 | 27.8 / 27.5 | 28.7 / 28.5 |
| H1 central | P(V7ns beats hold) | 56.4 / 57.6 | 66.4 / 66.8 | 73.3 / 72.8 |
| H1 central | P(cliff), V7ns, no deposits | 22.5 / 22.0 | 37.8 / 37.7 | 42.4 / 42.3 |
| H1 central, 25 USD/month | P(cliff), V7ns | 0.9 / 1.2 | 0.9 / 1.2 | 0.9 / 1.2 |
| H1 central, 25 USD/month | P(beat hold) | 52.7 / 55.0 | 61.6 / 62.0 | 67.4 / 66.8 |
| H0 history | V7ns median CAGR | 54.6 / 55.2 | 61.0 / 60.1 | 61.3 / 61.8 |
| H0 history | P(V7ns beats hold) | 65.8 / 66.7 | 80.8 / 81.2 | 87.8 / 87.9 |
| H0 history | P(cliff), V7ns | 12.7 / 13.0 | 18.8 / 18.7 | 19.7 / 19.7 |
| H3 pessimistic | V7ns median CAGR | −3.8 / — | 0.0 / — | 0.2 / 0.1 |
| H3 pessimistic | P(V7ns beats hold) | 46.0 / 47.0 | 48.5 / 48.9 | 48.8 / 49.4 |

  [E, replication of a descriptive simulation] — `out/gf_verify.json`; [note's dumps](/tmp/claude-0/s/396923183262/scratchpad/extra/goal_feasibility/out/mc2_brief.txt)
- **Year-1 months** (12 × 30.44-day months, TWR), here / note:

| Scenario | V7ns P(month > 0) | V7ns P(≥ 8 of 12) | V7+short P(≥ 8 of 12) |
|---|---|---|---|
| History | 56.8 / 56.7 | 36.2 / 35.9 | 44.0 / 43.4 |
| Central | 48.9 / 48.9 | 19.1 / 19.2 | 22.6 / 22.2 |
| Pessimistic | 42.6 / 42.7 | 10.2 / 10.6 | 10.0 / 11 |

  [E, replication] — `out/gf_verify.json`
- **Bias checks** (each a single variant against my H1 run):
  - **Constant daily haircut vs exposure-proportional haircut** (timing removed only in proportion to E/mean E, so a flat day stays at 0):
    - V7ns medians are unchanged (20.5 / 25.2 / 25.4);
    - P(beat hold) −0.3 to −0.9 pt;
    - P(cliff) −0.8 to −1.1 pt;
    - P(month > 0) 49.8 vs 48.9;
    - P(≥ 8 of 12) 20.3 vs 19.1 for V7ns and **25.5 vs 22.6** for V7+short.
    
    The constant form is slightly pessimistic for monthly counts, most of all with the short. [P] — `out/gf_verify.json`
  - **Deposit earning day.** The note adds each deposit before applying that day's return, so the deposit earns from its arrival day. Delaying every deposit by 2 days changes the 3-year median account by about −1.7% (1,456 vs 1,481 USD) and the cliff by +0.1 pt (1.0 vs 0.9%). [P] — `out/gf_verify.json`
  - **Drift target.** `drift_shift` solves mean(log(1 + r − d)) = log(1.15)/365. The resampled BTC median CAGR is then 12.9 / 14.0 / 14.2% at L = 60 (15.6 / 15.0 / 15.0% at L = 20). The note's own H1 table already shows 12.4 / 13.2 / 14.4% for BTC. "BTC forward median CAGR 15%" is a label for the mean log growth. [E] — `out/gf_verify.json`
  - **Block length in the central row.** At L = 20 the H1 V7ns median is 25.1 / 26.3 / 26.3% and P(beat hold) 59.2 / 68.6 / 74.6%. The 1-year central figure moves by about 5 points with L. [P] — `out/gf_verify.json`
  - **The 2 bp cost.** Turnover of the frozen V7ns (85 USD, 2014-2026) is about 24.7× equity a year (304 core and 380 BID trades). Its CAGR is 63.52% at 2 bp, 62.77% at 5 bp and 61.53% at 10 bp, i.e. about **−0.25 pts/yr per extra bp**. For scale, the 2026-12-16 CEX.IO ticker spread was 7.4 bp (sibling note), a 3.7 bp half-spread for a taker. [P] — `out/gf_engine_checks.json`
  - **Small-account friction not in the simulator.** The frozen V7ns over one year from 32 quarterly start dates (2018-2025) made on average **−0.55 pts** less at 85 USD than at 10,000 USD (median −0.42, p10 −1.57, p90 +0.37; worse in 72% of starts).
    - The engine uses a 10 USD minimum order. CEX.IO's live BTC-USD minimum is 0.00026 BTC and 10 USD (11.4 USD at 43,960 USD), so the real friction at today's prices is at least this.
    - The note models a drag only below 52 USD.
    
    [P] — `out/small_account_friction.csv`; [CEX.IO get_pairs_info](https://trade.cex.io/api/spot/rest-public/get_pairs_info)

### Inferences
- **The planning row stands** (V7ns about 20-25%/yr central; P(beat hold) about 56-58 / 66-67 / 73% at 1/3/5 y). The honest annotations are:
  - BTC is at about 13-14%/yr in that row, not 15%;
  - roughly a third of the "timing" being haircut is BID-sleeve and execution P&L;
  - the 1-year cell is ±5 points on block length alone;
  - the no-deposit rows are about 0.5 pts/yr optimistic (friction) and about 0.25 pts/yr optimistic per bp of cost above 2 bp.
  
  None of these is as large as the 60-point spread between scenarios.
- The proposed forward test of the haircut (goal_feasibility-H2) should measure the **three components separately**. Otherwise a BID-sleeve change or an execution change will be read as a change in trend skill.
- The cliff results are robust: deposits reduce the cliff to about 1%, from the first month on, whatever the variant.

### Gaps
- I did not re-run the venue-failure overlay (`mc3`), the regime masks (S7) or the larger-start table (`w0`). They use the same machinery, so the replication above covers their mechanics, not their inputs.
- The short-variant series (HL funding, basis, lot step) were taken from `series.pkl`, not rebuilt. The short-leg wrapper itself is re-checked in Q2.
- The small-account test used the engine's 10 USD minimum. A run with max(10 USD, 0.00026 BTC × price) needs an engine hook (lib's `minabs` is in USD only); not done.

---

## Q2. short_leg_small_venue: live minimums, steps, fees and funding; the 83-89% share; ADL; the split-design break-even at live CEX.IO costs

### Takeaway
- **Every venue fact checked in the live APIs and docs is confirmed**:
  - Kraken PF_XBTUSD steps in 0.0001 BTC, with entry fees of 0.02/0.05% and 0.25/0.25% for the consumer schedule;
  - Hyperliquid steps in 0.00001 BTC with a 40x maximum; its fixed 0.01%/8 h interest term ("11.6% APR paid to short") is in the docs, and 47.6% of last year's hours printed exactly that floor;
  - OKX BTC-USDT-SWAP's minimum and lot are both 0.0001 BTC;
  - Deribit BTC_USDC-PERPETUAL steps in 0.0001 BTC at 0.035/0.015%.
  
  Last-year funding reproduces (Kraken 3.69% vs 3.70%; Hyperliquid 5.70% vs 5.70%).
- **The share of V7's lead reproduces.** The authors' wrapper gives HL 87.2% and OKX 83.3% (note 87/83). A simpler frozen-engine approximation of my own (venue fee, Binance funding, no basis or lot rounding) gives 87.6-91.4% for the four perp fee levels and 78.9% for the Kraken app. "83-89%" is therefore confirmed, if anything slightly low.
- **The ADL counterfactual reproduces for the decisive case:** an ADL at the midpoint costs −25.3% of equity summed (note −25.5%), −2.83 pts/yr. The at-low case is smaller here, +54.6% against +61.3%, on 34 vs 35 days.
- **Split design at live costs.** The short-leg note never used the 0.0005 BTC example in its arithmetic; it only mentioned it. Its break-even was written in USD per transfer. With CEX.IO's live 1 USD stablecoin withdrawal (Solana, Polygon, Base, Arbitrum, Avalanche) plus an unverified 0-1 USD on the venue side, a transfer averages 0.5-1.0 USD:
  - at 85 USD that is 3.3-6.5 pts/yr against about 8.3 pts/yr gross: marginal (net about +1.8 to +5.0), and above the note's own 0.5 USD threshold at the upper end;
  - at 250 USD it is 1.1-2.2 pts/yr: clearly viable.
  
  The A/B/C conclusion ("C only from about 250 USD") stands.

### Cited Findings
- **Kraken PF_XBTUSD** (instruments API):
  - `type` flexible_futures, `contractValueTradePrecision` 4 (0.0001 BTC), `tickSize` 1, `openingDate` 2022-03-22;
  - `maxPositionSize` 1,600, `fundingRateCoefficient` 8, `maxRelativeFundingRate` 0.005;
  - retail margin tier 1: initial 1%, maintenance 0.5% up to 1,000,000; `countriesBanned` [].
  
  [E] — [Kraken instruments API](https://futures.kraken.com/derivatives/api/v3/instruments)
- **Kraken fees** (fee-schedules API): "Incentive Rebate MTF Linear Fees" and "MTF Linear Rebate Fees" have a first tier of maker 0.02% and taker 0.05%; "Consumer MTF Linear Fees" is 0.25% / 0.25%. [E] — [Kraken fee-schedules API](https://futures.kraken.com/derivatives/api/v3/feeschedules)
- **Kraken funding history:**
  - 8,904 hourly prints, oldest **2025-12-10 09:00 UTC** (371 days at probe time). The note's morning probe saw 8,902 from the same start, so the start did not move within hours.
  - The annualized sum of `relativeFundingRate` over 2025-12-10..2026-11-30 is **3.69%** (note 3.70%).
  
  [E] — [Kraken PF funding API](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD)
- **Hyperliquid:**
  - API: BTC `szDecimals` 5, `maxLeverage` 40; funding history from **2023-05-12 00:00 UTC**.
  - Over 2025-12-10..2026-11-30: 8,544 hourly prints, annualized **5.70%** (note 5.70%); **47.6%** of hours printed exactly 0.00125%, the interest floor.
  - Docs: "interest rate component is predetermined at 0.01% every 8 hours, which is 0.00125% every hour, or 11.6% APR paid to short"; F = P + clamp(interest − P, ±0.05%); capped at 0.5%/hour.
  - Base-tier perp fees: taker 0.045%, maker 0.015%.
  - USDC deposit minimum 5 USDC; withdrawals arrive in 3-4 minutes.
  - The pages read did not state a withdrawal fee.
  
  [E] — [Hyperliquid info API](https://api.hyperliquid.xyz/info); [funding docs](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding); [fees docs](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees); [USDC API docs](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/usdc)
- **OKX BTC-USDT-SWAP:** `ctVal` 0.01 BTC, `minSz` 0.01, `lotSz` 0.01, so the minimum and the step are both **0.0001 BTC**; `lever` 100; linear; live. OKX perp fees remain unverified: no fee page was read this session. [E] — [OKX instruments API](https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId=BTC-USDT-SWAP)
- **Deribit:**
  - BTC_USDC-PERPETUAL: `contract_size` 0.0001, `min_trade_amount` 0.0001, `taker_commission` 0.00035, `maker_commission` 0.00015, `max_leverage` 50, `max_liquidation_commission` 0.01, created 2022-03-09.
  - BTC-PERPETUAL: 10 USD contracts, settles in BTC.
  
  [E] — [Deribit get_instrument (USDC perp)](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC_USDC-PERPETUAL); [Deribit get_instrument (inverse)](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC-PERPETUAL)
- **Share of V7's lead, IS 2018-01-01..2025-12-08, 85 USD:**
  - V7ns 49.97% and frozen V7 59.49%, so the lead is +9.52 pts (note 49.93 / 59.44 / +9.51).
  - The authors' wrapper re-run gives Hyperliquid 58.27% (**87.2%**, note 58.22 / 87%) and OKX 57.90% (**83.3%**, note 57.85 / 83%). Without the Binance-premium basis, HL is 87.5%.
  - My frozen-engine-only approximation (short with no interest, Binance funding, per-side cost = taker + 2 bp, no basis, no lot step) gives:

| Venue fee level | Share of the lead |
|---|---|
| 0.02% (prior S1-like) | 93.0% |
| Deribit 0.035% | 91.4% |
| Hyperliquid 0.045% | 91.0% |
| OKX/Kraken 0.05% | 87.6% |
| Kraken app 0.25% | 78.9% |

  [E, replication; P for the approximation] — `out/short_verify.json`; `short_rerun.py` output
- **ADL counterfactual** (my own code: frozen V7 with interest, a short held at the UTC open, open-to-low ≤ −8%, re-entry at the next UTC open):
  - **34** crash short-days (note 35);
  - closed at the low: +54.6% of equity summed (note +61.3%), worst day +0.07%;
  - closed at the midpoint: **−25.3%** (note −25.5%), i.e. **−2.83 pts/yr** (note −2.86); worst day −2.43% (note −3.41%).
  
  The days include 2026-01-31, 2026-02-05 and 2026-12-03..05, as in the note. [P, partial replication] — `out/short_verify.json`
- **Episodes:** 22 short openings in IS 2018-01-01..2025-12-08 = **2.77 a year** (note 2.77). The HO year has 4 openings; the note says 5 episodes. [E / P] — `out/short_verify.json`
- **Live CEX.IO withdrawal and conversion costs** (public `get_processing_info` and `get_pairs_info`, 12:18 UTC):

| Asset | Network or pair | Live terms |
|---|---|---|
| BTC | bitcoin | fee **0.000075 BTC**, minimum withdrawal 0.00015 BTC |
| USDC | Solana, Polygon, Base, **Arbitrum**, Avalanche | fee **1 USD**, minimum 10 |
| USDC | Ethereum | 3 USD |
| USDC | Stellar | 2 USD |
| USDC | Tron, BSC | disabled |
| USDT | Solana, BSC, Avalanche, Polygon, TON | 1 USD |
| USDT | Ethereum, Tron | 3 USD |
| USDC-USD and USDT-USD | conversion pairs | minimum 15 |

  [E] — [CEX.IO get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info); [CEX.IO get_pairs_info](https://trade.cex.io/api/spot/rest-public/get_pairs_info)
- **Split-design arithmetic, recomputed** (formula from the note: episodes/yr × 2 transfers × fee / equity):
  - At 85 USD: 2.77 × 2 / 85 = **6.52 pts/yr per 1 USD per transfer**. Against HL's +8.29 pts/yr gross, the zero-net break-even is **1.27 USD per transfer**.
  - At 250 USD: 2.22 pts/yr per 1 USD. Against a gross of +7.7 to +8.3, the break-even is 3.5-3.7 USD.
  - Live CEX.IO leg: 1 USD (verified). Venue leg: 0-1 USD (unverified).
  - Bitcoin as the transfer asset costs 0.000075 BTC ≈ 3.30 USD each way, which is worse than USDC.
  
  [P, arithmetic on in-sample gains] — computed here

### Inferences
- The short-leg note's venue table and its 83-89% range survive. The independent approximation suggests the venue-specific inputs (funding fill-ins, basis, lot steps) cost 1-4 points of share more than fees alone explain. That is worth knowing but does not change the ranking.
- The 0.0005 BTC example never entered the short-leg break-even. The real update is that the CEX.IO side is now known: 1 USD per stablecoin withdrawal, including Arbitrum, which Hyperliquid's bridge uses directly. The open item is the venue-side withdrawal fee and the USD↔USDC spread.
- At 85 USD the split design is roughly cost-neutral to mildly positive on average. It is clearly negative in a bull year (about −4 USD gross plus transfers) and clearly positive in a bear year. At 250 USD it keeps most of the gain. Design C should stay gated on account size and on one measured round trip (short_leg_small_venue-H2).

### Gaps
- Hyperliquid's, Kraken's and OKX's USDC withdrawal fees, and CEX.IO's USDC-USD spread or fee, were not read from a primary page.
- OKX perp fees remain unverified. Deribit's commission units come from the API field only.
- The at-low ADL difference (+54.6 vs +61.3) probably comes from the definition of a "short-day" (held at the open vs opened that day). Not resolved.

---

## Q3. venue_counterparty_risk: entity map and terms dates, ESMA register, hazard inputs, and the L1/L2 false-alarm rates

### Takeaway
- **The entity map is confirmed on CEX.IO's live legal pages**:
  - US: CEX.IO Corp;
  - other regions: CEX OVRS LLC, Nevis, company no. L 22275;
  - EU/EEA: CEX.IO Europe S.L., NIF B72550395, "does not currently onboard";
  - UK: CEX.IO Markets UK LTD, FCA firm reference 1007192;
  - Canada: Axira Solutions Inc.
  
  The OVRS section is still dated **29 June 2026**, and the revocable zero-fee clause 14.1.6 is unchanged. Two dates are newer than the note: the **US Terms (17 September 2026)** and **Axira's Terms and Privacy Policy (18 November 2026)**.
- **CEX.IO is still absent from ESMA's interim MiCA register**: 430 CASPs, latest update 2026-12-10, and no match in the non-compliant list.
- **All hazard inputs check out**: Moore-Christin-Szurdi 38 of 80; Fantazzini-Calabrese 5 of 73 and 51 of 144; Magomedov-Fantazzini "exactly one-third" of 228. The last two counts are in the MDPI full texts, not in the OpenAlex abstracts.
- **The L1/L2 false-alarm counts reproduce exactly**: L1a 12 runs (5.5/yr) on the same dates, L1b 5, L1c 2, L2a 0, and the 25 bp/6 h variant once (2026-10-30).
- **One internal inconsistency:** the note's summary sweep break-even "about 140-710 USD" does not match its own table, which spans **71-712 USD** for hazard 1-5% and LGD 50-100%.

### Cited Findings
- **CEX.IO legal pages** (text-extracted 2026-12-16):

| Section | Date | Key text |
|---|---|---|
| CEX.IO CORP (US) Terms | September 17, 2026 | "maintains users' funds in segregated accounts, separate from corporate funds"; "not covered by FDIC" |
| CEX OVRS LLC (ST. KITTS AND NEVIS) | 29 June 2026 | "No insurance or loss protection"; cl. 14.1.6 "zero-fee or other special pricing ... temporary, conditional and revocable" |
| CEX.IO EUROPE, S.L. (ES) Terms | 01 July 2026 | "withdrawal-only and account management purposes" |
| CEX.IO Markets UK LTD | 30 June 2026 | FCA cryptoasset registration, firm reference 1007192 |
| Axira Solutions Inc. Terms | 18 November 2026 | FINTRAC and Bank of Canada mentions |

  - Privacy pages: OVRS 24 September 2026 ("no longer onboards new Users resident in the EU/EEA"; the St. Kitts Data Protection Act "not been brought into force"); Europe S.L. 24 September 2026 ("does not currently onboard new Users resident in the EU/EEA"); UK 29 June 2026; US 23 April 2025; Axira 18 November 2026.
  - Clause 14.1.6 appears twice in the Terms text. Only one occurrence is the zero-fee clause; the other is a refund clause in another entity's section.
  
  [E] — [CEX.IO Terms](https://cex.io/legal/terms); [CEX.IO Privacy](https://cex.io/legal/privacy)
- **ESMA interim MiCA register:**
  - `CASPS.csv`: 430 rows, maximum `ac_lastupdate` **2026-12-10** (HTTP Last-Modified 10 Dec 2026 16:57 GMT), 19 Spanish CASPs. No row matches "CEX.IO", "CEXIO", "CEX OVRS" or "Lutskevych". The only substring hit for "cex" is "GC Exchange A/S" ("gC EXchange"), an unrelated firm.
  - `NCASP.csv`: 221 rows, no match.
  
  [E as of the file date] — [ESMA CASPS.csv](https://www.esma.europa.eu/sites/default/files/2024-12/CASPS.csv); [ESMA NCASP.csv](https://www.esma.europa.eu/sites/default/files/2024-12/NCASP.csv)
- **Hazard inputs:**
  - **Moore, Christin, Szurdi.** OpenAlex abstract: "80 Bitcoin exchanges established between 2010 and 2015 ... nearly half (38) have since closed"; 25 breached, 15 of them closed; "13 times greater odds"; "12% decrease" in the odds per doubling of volume. [E] — [OpenAlex, doi 10.1145/3155808](https://api.openalex.org/works/https://doi.org/10.1145/3155808)
  - **Fantazzini and Calabrese.** The OpenAlex abstract confirms only "144 exchanges, active from the first quarter of 2018 to the first quarter of 2021" and the covariates. The MDPI full text has "51 exchanges closed, while 93 were still active" and "51% of exchanges (=73 exchanges) had a public team and an age bigger than 2.5 years (68 remained alive and 5 closed ...)". [E] — [OpenAlex, doi 10.3390/jrfm14110516](https://api.openalex.org/works/https://doi.org/10.3390/jrfm14110516); [MDPI full text](https://www.mdpi.com/1911-8074/14/11/516/htm)
  - **Magomedov and Fantazzini.** The abstract confirms 228 exchanges, April 2011 to May 2024, and the predictors. The full text: "The final dataset consists of 228 exchanges, exactly one-third of which are closed." [E] — [OpenAlex, doi 10.3390/jrfm18020048](https://api.openalex.org/works/https://doi.org/10.3390/jrfm18020048); [MDPI full text](https://www.mdpi.com/1911-8074/18/2/48/htm)
  - **eCrime 2022** abstract: 822 exchanges, 40% shut down, "approximately 60% greater odds" for crypto-only exchanges, and US-permitting exchanges shut down faster. [E] — [OpenAlex, doi 10.1109/ecrime57793.2022.10142141](https://api.openalex.org/works/https://doi.org/10.1109/ecrime57793.2022.10142141)
  - **Arithmetic.** 1 − (1 − 5/73)^(1/3.25) = 2.2%/yr and 1 − (1 − 51/144)^(1/3.25) = 12.6%/yr, as in the note. [E, arithmetic]
- **L1/L2 recomputation** (my own code on `alt_day` `cex_bid`/`cex_ask`, Bitstamp and Binance minutes, 2024-09-30..2026-12-09, 2.193 years, 1,152,000 CEX.IO minutes):

| Alarm | Here | Note |
|---|---|---|
| L1a: stale ≥ 15 min and abs(gap) ≥ 40 bp | **12 runs** (5.5/yr) | 12 |
| L1b: hourly abs(gap) > 50 bp vs both references | **5** | 5 |
| L1c: hourly spread > 25 bp for ≥ 3 h | **2** | 2 |
| L2a: daily median abs(gap) > 20 bp | **0** (max 5.4 bp) | 0 |
| L2a: > 50 bp vs both for ≥ 6 h | **0** | 0 |
| Variant: > 25 bp vs both for ≥ 6 h | **1** (2026-10-30 03:00) | 1 |
| 7-day median of daily medians, max | 3.07 bp | 3.07 |
| 24-h rolling median, max abs | **6.45** bp | 6.9 |
| Stale share | 13.02% | 13.0% |
| Stale runs ≥ 5 / 15 / 30 / 60 / 180 min | 7,085 / 774 / 148 / 14 / 1 | identical |

  - The L1a dates are identical: 2025-11-10, 2026-02-06, 02-11, 05-04, 05-16, 10-19, plus 6 runs on 10-29/30.
  - The 24-hour rolling-median maximum differs only through the minimum-observations rule.
  
  [E, replication with the same data loader and definitions] — `out/alarms_verify.json`
- **Sweep break-even at the live fee.** The fee is 0.000075 BTC = 3.30 USD at about 43,960 USD (3.56 USD at the 47,438 USD close used in the note). The break-even excess is fee / (p × LGD):

| Hazard p | LGD 100% | LGD 50% |
|---|---|---|
| 1% | 330 USD | 660 USD |
| 3% | 110 USD | 220 USD |
| 5% | 66 USD | 132 USD |
| 10% | 33 USD | 66 USD |

  The note's own table (at 3.56 USD) spans 71-712 USD for p 1-5% and LGD 50-100%; its "140-710 USD" summary covers LGD 50% only. [E, arithmetic] — computed here; [venue_counterparty_risk.md Q4](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/venue_counterparty_risk.md>)

### Inferences
- The counterparty conclusions stand. The newer dates (US Terms 17 September, Axira 18 November) are exactly the kind of change L2c is meant to log. A forward "Last update" watcher would have caught both, which supports R1/H4 in the venue note.
- The hazard range (1-5%/yr, central 2%) rests on correctly quoted primary counts. Its weakness is still the single 5-event cell (Poisson 95% CI about 0.7-5%/yr), not the quoting.
- The alarm thresholds are reproducible, which makes them suitable for a rule-bot. The zero L2 false alarms are in-sample, and detection power remains unknown.

### Gaps
- Whether CEX OVRS LLC holds any St. Kitts and Nevis licence was not checked (host not allowed).
- The alarm recomputation used the bot's own store loader (`histstore`), so it checks the code and definitions, not the raw data feed.

---

## Q4. crash_tail_model: BIS WP 1087 Table 8, episode counts and declustering, V7ns crash capture, and the Hanley-McNeil table

### Takeaway
- **Table 8 matches the bis.org PDF exactly**: OKEx −4.44 (0.61), −0.21 (0.06), −0.14 (0.04), −0.05 (0.01), −0.14 (0.02), all ***; CME −5.48 (0.65)***, −0.09 (0.08), −0.12 (0.05)**, −0.05 (0.03), −0.12 (0.05)**. The N, the adjusted R² and the "five dollar ... six dollar" quote also match.
- **The episode counts reproduce to within 1-2 events per definition** (−20%/30d: 32 vs 33 in 2014-2026). The differences are borderline events that flip with the daily-close definition: 2025-02-20 is −19.98% on the engine's bar close and −20.08% on the note's close series.
- **The capture ratios reproduce**: medians **0.68 / 0.68 / 0.68 / 0.75** (note 0.68 / 0.67 / 0.68 / 0.75). The share of crash log-loss avoided is 39-44% for the multi-day definitions (note 39-46%).
- **The Hanley-McNeil "events needed" table reproduces exactly** with the note's Wald form. The classic two-SE form differs by 0-2 events.

### Cited Findings
- **BIS WP 1087 ("Crypto carry"), Table 8** (PDF page 43).
  - Panel A, OKEx, basis 1m_t: −4.44*** (0.61), −0.21*** (0.06), −0.14*** (0.04), −0.05*** (0.01), −0.14*** (0.02). Observations 940 / 952 / 912 / 952 / 912; adjusted R² 0.30 / 0.07 / 0.05 / 0.07 / 0.10.
  - Panel B, CME: −5.48*** (0.65), −0.09 (0.08), −0.12** (0.05), −0.05 (0.03), −0.12** (0.05). Observations 340 / 325 / 286 / 325 / 286.
  - Sample: daily, March 2019 to January 2022. Text: "predicts a five dollar decline in spot prices which is overcompensated by a six dollar decline in futures prices".
  - I did not re-check the note's ETH figure (OKEx 1-month skew −0.14***).
  
  [E] — [BIS WP 1087 PDF](https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf)
- **Episode counts** (my own code: event day t if min(close over t+1..t+H)/close_t − 1 ≤ threshold; a new episode only after at least H non-event days), here vs note:

| Definition | 2011-2026 | 2014-2026 | Post-ETF | Derivatives era |
|---|---|---|---|---|
| −10%/7d | 111 vs 109 | 95 vs 94 | 15 vs 16 | 43 vs 43 |
| −15%/14d | 66 vs 65 | 57 vs 56 | 8 vs 8 | 25 vs 24 |
| −20%/30d | 38 vs 39 | 32 vs 33 | 6 vs 7 | 14 vs 15 |
| −30%/90d | 13 vs 13 | 10 vs 10 | 2 vs 2 | 4 vs 4 |
| Next day ≤ −7% | 157 vs 158 | 110 vs 112 | 7 vs 7 | 34 vs 35 |

  - Event-day rates agree to 0.1-0.3 pt.
  - The −20%/30d onset list is identical except that **2025-02-20 is missing here**: close 98,426 → minimum 78,763 = −19.98% on the engine's last 5-minute bar close, against 98,337 in the note's close series.
  
  [E / P] — `out/crash_verify.json`
- **V7ns capture** (frozen engine, cex0, 1,000 USD; 85 USD gives the same to ±0.01):

| Definition | Episodes | Median BH loss | Median V7ns loss | Median capture | Sum-of-log ratio |
|---|---|---|---|---|---|
| −10%/7d | 95 | −15.5% | −11.5% | **0.679** | 0.614 |
| −15%/14d | 57 | −21.4% | −14.0% | 0.653 | 0.587 |
| −20%/30d | 32 | −25.6% | −19.6% | **0.677** | 0.596 (note 0.54) |
| −30%/90d | 10 | −47.7% | −27.9% | **0.684** | 0.559 |
| Next day ≤ −7% | 110 | −9.6% | −7.1% | **0.750** | 0.698 |

  The −20%/30d sum-of-log ratio differs (0.60 vs 0.54), consistent with the one-episode difference and the trough window. [E for the medians; P for the sums] — `out/crash_verify.json`
- **Events needed for 80% power to show AUC > 0.5** (one-sided). With the note's form, (A − 0.5)/SE(A) ≥ z_α + z_0.8, I get exactly the note's numbers:
  - π 0.14: [63, 28, 15, 9, 6] at α 0.05 and [119, 52, 28, 17, 10] at α 0.005;
  - π 0.21: [68, 30, 16, 10, 6] and [127, 55, 30, 18, 11].
  
  With the classic form, z_α × SE₀ + z_β × SE₁ ≤ A − 0.5:
  - π 0.14: [61, 27, 15, 10, 7] and [115, 51, 29, 18, 12];
  - π 0.21: [67, 30, 17, 11, 7] and [125, 55, 31, 20, 13].
  
  [E] — `out/crash_verify.json`; method: [Hanley & McNeil 1982](https://doi.org/10.1148/radiology.143.1.7063747)

### Inferences
- The crash note's numbers are sound. The fragility is in the **event registry**: with 33 episodes, one borderline close moves a count by 3% and a sum-of-logs ratio by 0.06. The PREREG registry must pin the close definition (source, bar, time) and list borderline events (within ±0.25% of a threshold) as a sensitivity set.
- The power conclusion (BTC alone cannot power ΔAUC tests) is unaffected by the choice of form: 0-2 events either way.

### Gaps
- I did not re-run the binormal power simulation (DeLong/DM table), the vol-scaled definitions or the cross-asset counts.
  - In `crashlib.py` the vol-scaled σ is the expanding median of a 365-day rolling std.
  - The note's text calls it the "trailing 365-day daily std".
  - The two descriptions differ, and I did not check which the published table used.

---

## Q5. forward_data_plan: what is the oldest record each endpoint serves today?

### Takeaway
Every "start collecting now" claim holds; two are now pinned more precisely:
- **DVOL 1-minute:** the oldest record is **2026-06-13 11:41 UTC** (about 186 days, 6.1 months).
- **Kraken funding:** 2025-12-10 09:00 UTC (about 371 days).
- **OKX funding:** 2026-09-15 08:00 UTC (277 rows, about 92 days).
- **OKX put/call:** exactly **72 daily rows**.
- **Deribit expired-option candles** go back much further than claimed: to at least **2018-11-30**, not just 2021.
- **BVOL** is still published (file for 2026-12-15 present, first file 2023-06-20).
- **Deribit funding** starts 2019-04-30 (inverse) and 2022-03-10 (USDC perp).
- **Hyperliquid funding** starts 2023-05-12.

### Cited Findings
- **DVOL 1-minute retention** (resolution 60):
  - 0 rows on 2026-05-01, 06-01, 06-04, 06-07, 06-10 and 06-12;
  - on 2026-06-13 the first row is 11:41 UTC, and rows are present on every later day probed (06-14, 06-15, 07-01, 07-15, 08-01, 12-15).
  - Hourly DVOL starts 2021-03-24 00:00 (25 rows for the first day), and daily DVOL also starts 2021-03-24.
  - A response holds at most 1,000 rows, so the probes used windows of 1,000 minutes or less.
  
  [E, probe at 12:25 UTC] — [Deribit get_volatility_index_data](https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1781308800000&end_timestamp=1781366400000&resolution=60)
- **Kraken PF funding:** 8,904 hourly rows, from 2025-12-10 09:00 UTC. [E] — [Kraken funding API](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD)
- **OKX funding:** three pages of `funding-rate-history` (100 + 100 + 77 rows), oldest `fundingTime` 1789459200000 = **2026-09-15 08:00 UTC**. The note's "16:00" is probably the same row in UTC+8. [E] — [OKX funding-rate-history](https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100)
- **OKX put/call ratio:** 72 rows, oldest ts 2026-10-05 16:00 UTC (00:00 UTC+8 on 10-06), newest 2026-12-15 16:00 UTC (OI ratio 1.0468, volume ratio 0.7756). [E] — [OKX rubik put/call](https://www.okx.com/api/v5/rubik/stat/option/open-interest-volume-ratio?ccy=BTC&period=1D)
- **Deribit expired-option daily candles** (`get_tradingview_chart_data`, status ok):

| Instrument | Daily candles | Days with volume | First candle |
|---|---|---|---|
| BTC-28DEC18-4000-P | 29 | 24 | 2018-11-30 |
| BTC-27DEC19-8000-C | 28 | 27 | — |
| BTC-25DEC20-20000-C | 26 | 25 | — |
| BTC-25JUN21-40000-C | 57 | 49 | — |

  [E, four probes] — [Deribit chart data, Dec-2018 put](https://www.deribit.com/api/v2/public/get_tradingview_chart_data?instrument_name=BTC-28DEC18-4000-P&start_timestamp=1543622400000&end_timestamp=1546041600000&resolution=1D)
- **Deribit funding history:**
  - BTC-PERPETUAL: first row 2019-04-30 10:00 UTC; a window at the perpetual's 2018-08-14 creation returned none.
  - BTC_USDC-PERPETUAL: first row 2022-03-10 09:00 UTC.
  
  [E] — [Deribit get_funding_rate_history](https://www.deribit.com/api/v2/public/get_funding_rate_history?instrument_name=BTC-PERPETUAL&start_timestamp=1556409600000&end_timestamp=1556841600000)
- **Binance BVOL:** BTCBVOLUSDT-BVOLIndex-2026-12-15.zip returns HTTP 200 (490,214 bytes); 2026-12-16 returns 404 (the day is not over); 2023-06-20 returns 200 and 2023-06-19 returns 404. [E] — [data.binance.vision BVOL file](https://data.binance.vision/data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-2026-12-15.zip)

### Inferences
- **Retention deadlines to write into the jobs** (the plan's "alarm at 50% of the window"):

| Source | Window | Alarm after |
|---|---|---|
| DVOL 1-minute | about 186 days | about 90 days |
| OKX funding | about 92 days | about 45 days |
| OKX put/call | 72 days | 36 days |
| Kraken funding | about 1 year | about 180 days |

  Measure the window weekly with a cheap "oldest record" probe, because vendors change retention without notice.
- The expired-option backfill is a bigger opportunity than the plan stated: at least 2018-11 onward means 7-8 years of (stale-biased) skew history. Its priority (P1) still depends on enumerating instrument names.
- Hyperliquid funding is fully backfillable from 2023-05-12, so it does not need urgent forward collection. Deribit funding is backfillable from 2019-04-30.

### Gaps
- The Deribit option trade-tape window and the FRED rolling windows were not re-probed.
- The DVOL 1-minute boundary may be a row cap rather than a time window (about 186 × 1,440 ≈ 268,000 rows). A second probe on another day would tell which.

---

## Q6. deposits_custody_tax: do lump-vs-DCA (95.4% of 108 windows) and the HIFO uplift (7.9-18.9%) hold on the full frozen engine with the BID track?

### Takeaway
- **Lump vs DCA holds exactly on the full engine.** Investing each 25 USD deposit at once beats a 4-week DCA in **95.4% of 108 four-year windows** (103/108; median DCA/immediate 0.983, p10 0.966, p90 0.997), the same as the simplified core.
- **The 1,000 USD lump vs 12-month DCA also holds:** lump wins 72.2%, median 1.192, p10 0.830 (simplified: 72.2%, 1.187, 0.858).
- **The HIFO uplift is somewhat smaller on the full engine:** **+7.3% / +13.8%** (20% / 40% flat rate, 1,000 USD), and about +7-8% / +14-16% for 85 USD + 25 USD/month. That replaces "7.9-18.9%". FIFO still realizes 0% of gains from lots held a year or more (HIFO 8-9%).
- **The 0.0005 BTC sweep table in Q3 is superseded** by the live 0.000075 BTC fee (break-even 66-660 USD of excess; see Q3 above).

### Cited Findings
- **Deposit injection** (my own source transformation of `simulate` with a per-bar deposit array, in this script's namespace). Check: 85 USD + 25 USD/month through the custom path gives **788,435.25 USD** with 350 core and 542 BID trades, identical to the frozen `monthly=` path and to the note's `ref_runs.json`. [E] — `out/dep_full.json`
- **S1, full engine:** 108 windows (2014-01 and every month start to 2022-12), 85 USD start, 25 USD/month for 4 years; DCA4 releases each deposit in 4 parts 7 days apart. Immediate wins **95.37%**; the DCA4/immediate ratio has median **0.9829**, p10 0.9658, p90 0.9968, minimum 0.894, maximum 1.051. [E, replication on the full engine; in-sample] — `out/dep_S1_full_engine.csv`
- **S2, full engine:** lump (1,000 USD) vs 12 monthly parts, 12-month horizon, 108 starts. Lump wins **72.2%**, median lump/DCA **1.192**, p10 **0.830**. By the start's drawdown from the all-time high:

| Start drawdown | n | Full engine | Simplified core |
|---|---|---|---|
| < 20% | 22 | 77.3% | 72.7% |
| 20-50% | 32 | 65.6% | 59.4% |
| 50-70% | 36 | **61.1%** | 69.4% |
| ≥ 70% | 18 | 100% | 100% |

  [E / P] — `out/dep_S2_full_engine.csv`
- **Tax method** (`taxlib.py`): FIFO or HIFO lots across core and BID trades; yearly net realized gains with loss carry-forward; tax paid on the first day of the next year; liquidation at the end.
  - The feedback of tax payments is modelled by scaling the whole account by k = 1 − tax/W.
  - **Validation on the note's own simplified engine** (`tax_validate.py`), 1,000 USD with no deposits: after-tax wealth within 0.4% of its native cash-payment feedback. FIFO/HIFO 260,963/282,682 vs 261,836/282,420 at 20%; uplift 8.3% vs 7.9% at 20% and 16.9% vs 16.5% at 40%.
  - With fixed deposits (85 + 25) the scaling overstates the uplift by about 1-2 points: 10.2% vs 9.1% and 21.1% vs 18.9%.
  
  [E for the 1,000 USD case, P with deposits] — `tax_validate.py` output
- **Full-engine ledgers** (2014-01-01..2026-12-09; the ledger's cumulative BTC matches the engine's final holding to 1e-14):

| Case | Final pre-tax | 20%: FIFO / HIFO / uplift | 40%: FIFO / HIFO / uplift |
|---|---|---|---|
| 1,000 USD, no deposits (351 core, 380 BID trades) | 595,208 USD | 312,754 / 335,552 / **+7.3%** | 144,603 / 164,489 / **+13.8%** |
| 85 USD + 25 USD/month (350 core, 542 BID trades) | 788,435 USD | 408,810 / 443,089 / +8.4% | 186,243 / 216,705 / +16.4% |

  - The 85 + 25 uplifts are upper estimates: after the validated 1-2 pt overstatement they are about +7-7.5% and +14-15%.
  - Share of realized gains from lots held ≥ 365 days: FIFO 0.0% in both cases; HIFO 9.3% and 8.2%.
  
  [P, deterministic on an in-sample trade list] — `out/tax_full.json`
- **Live withdrawal terms that replace the documentation example:** BTC fee 0.000075 BTC, minimum 0.00015 BTC, instead of 0.0005 BTC and 0.002 BTC. [E] — [CEX.IO get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info)

### Inferences
- Rule 1 of the deposits note ("invest each deposit at once at the core's target; no DCA") is now confirmed on the full engine, including the BID track. The cost of DCA is the same 1.7% of terminal wealth at the median.
- The lump-sum bad tail inside V7ns (p10 0.83 vs 0.58 for plain BTC) is slightly worse than the simplified core showed, but still far better than BTC. The drawdown buckets are too small and overlapping to support any timing rule, as the note already said.
- **HIFO is still a deterministic lever of several percent**, if an accountant confirms it is permitted. The honest range is about **+7% to +16%** across these two cases and flat rates of 20-40%, not up to +18.9%. deposits_custody_tax-H4's pass bar (≥ +2% at 20%) is met on the full engine.

### Gaps
- With deposits, the tax feedback is approximate (validated bias +1-2 pts). An exact version would inject the tax payments into the engine as negative deposits, which needs a guard against negative cash; not done.
- The 250 USD + 25 USD/month and 1,000 USD + 50 USD/month cases and S3 (drift-trim share) were not re-run on the full engine.

---

## Candidate hypotheses

All are descriptive or forward checks. They must be pre-registered in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run, and each run counts as a trial in its family.

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| gap_verify_added_direction_notes-H1 | **Three-part timing attribution (re-specifies goal_feasibility-H2):** forward V7ns excess over a constant-exposure twin, split into (a) exposure-return covariance, (b) BID/range-harvest-day P&L, (c) core-trade-day residual; only (a) is "trend skill" | Q1 here: in-sample 18.2 / 5.6 / 2.5 of 26.3 pts/yr; McLean-Pontiff via goal_feasibility | P (in-sample decomposition) | forward twin daily returns, exposure and trade days (from 2026-12-13); nothing from the owner | no (forward); the in-sample split is done | **Data:** forward twin from the vault. **Metric:** each component annualized, stationary-bootstrap 90% CI (L = 60). **Benchmark:** the in-sample split, with 50% haircut targets 9.1 / 2.8 / 1.3. **Pass:** after 36 months the lower CI of (a) > 0. The scenario row is picked from (a) alone by a pre-set rule. A large forward change in (b) is reported as a sleeve change, never as a trend-skill change. |
| gap_verify_added_direction_notes-H2 | **Small-account friction in the planning row:** V7ns at 85 USD trails the same engine at 10,000 USD by 0.2-1.0 pts/yr; with CEX.IO's real minimum (max(10 USD, 0.00026 BTC × price)) by more | Q1: −0.55 pts mean (32 starts, 10 USD minimum); live 0.00026 BTC minimum | P | an engine hook for a price-dependent minimum (research copy only; the frozen file is never edited) | yes | **Data:** frozen engine via source transformation, 32 quarterly starts 2018-2025, 1-year windows, minimum = max(10 USD, 0.00026 BTC × price). **Metric:** mean and p10 of the TWR gap, 85 vs 10,000 USD. **Benchmark:** 0. **Pass (informational):** report the gap. If the mean gap is below −1 pt, subtract it from the no-deposit planning rows (goal_feasibility-R1). |
| gap_verify_added_direction_notes-H3 | **Vendor retention monitor:** the "oldest record" of each forward-only source stays within ±20% of today's window (DVOL 1-minute 186 d, OKX funding 92 d, OKX put/call 72 rows, Kraken funding 371 d) | Q5 probes (2026-12-16) | E (single probe) | a weekly probe job in the collector; owner's PC | yes (forward) | **Data:** weekly probes of the oldest record per endpoint. **Metric:** window length in days or rows. **Benchmark:** today's windows. **Pass:** no shrink beyond 20% in 26 weeks. A shrink immediately halves that job's pull interval and raises an alarm. |
| gap_verify_added_direction_notes-H4 | **Crash-registry robustness:** episode counts and capture ratios change by ≤ 1 episode and ≤ 0.03 median capture across three pinned daily-close definitions (engine last 5-minute bar, Bitstamp 00:00 UTC close, the note's close file) | Q4: −20%/30d 32 vs 33, with 2025-02-20 at −19.98% vs −20.08% | P | local data only | yes | **Data:** Bitstamp minutes 2014-2026. **Metric:** episode counts per definition, median capture, sum-of-log ratio. **Benchmark:** the note's registry. **Pass:** ≤ 1 episode and ≤ 0.03 capture difference. Otherwise the registry lists borderline events (±0.25% of a threshold) as a declared sensitivity set before any crash-model test (crash_tail_model-H1/H4). |
| gap_verify_added_direction_notes-H5 | **Split-design live round trip:** a 15-20 USD USDC round trip CEX.IO → perp venue → CEX.IO costs ≤ 2 USD all-in and arrives within 2 hours | Q2: CEX.IO 1 USD per USDC withdrawal (Arbitrum/Solana/Polygon/Base) verified; venue side unverified; break-even 1.27 USD/transfer at 85 USD, 3.5-3.7 at 250 USD | P | owner action (one round trip, user-approved), a venue account where eligible | no | **Data:** the owner's private log of fees, spread and times. **Metric:** all-in USD per round trip; minutes to arrive. **Benchmark:** 2.54 USD (zero-net at 85 USD) and 7 USD (at 250 USD). **Pass:** ≤ 2 USD and ≤ 2 h, which permits design C from 250 USD, or from 85 USD only if ≤ 1 USD. Refines short_leg_small_venue-H2. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| gap_verify_added_direction_notes-R1 | **Mark the six added-direction notes as verified, with these corrections:** (1) goal_feasibility: label BTC at about 13-14%/yr realized in the central row, add the three-part timing composition, the 1-year block-length band (20-25%) and about −0.5 pts/yr friction; the headline rows stand. (2) short_leg: 83-89% confirmed (87.6-91.4% without venue specifics). (3) venue risk: change "about 140-710 USD" to "about 70-710 USD"; log the US Terms (2026-09-17) and Axira (2026-11-18) dates. (4) crash: pin the close definition. (5) forward plan: the windows in Q5. (6) deposits: HIFO "about +7% to +16%"; the 0.0005 BTC table is superseded. | research hygiene / library | None. |
| gap_verify_added_direction_notes-R2 | **Use live fees everywhere:** BTC 0.000075 BTC (minimum 0.00015); USDC/USDT 1 USD on Solana, Polygon, Base, Arbitrum and Avalanche (minimum 10; 15 to convert from USD); never the 0.0005 BTC documentation example. Poll `get_processing_info` daily, both as a fee source and as the L2b withdrawal-status alarm. | money rules / custody / monitoring | None (public endpoint). |
| gap_verify_added_direction_notes-R3 | **Write measured retention deadlines into the collector:** DVOL 1-minute (pull at least monthly; alarm after about 90 days), OKX funding (weekly; alarm after 45 days), OKX put/call (daily; alarm after 36 days), Kraken funding (monthly; alarm after 180 days). Move Hyperliquid and Deribit funding and the expired-option candles (from 2018-11) to one-off backfills. | data / forward collection | Keep the collector PC running. |
| gap_verify_added_direction_notes-R4 | **Keep design C gated at about 250 USD**, now with one known leg (the CEX.IO 1 USD stablecoin withdrawal, Arbitrum included). At 85 USD the split design is near break-even on average and negative in bull years, so the short stays a shadow until one measured round trip (H5). | instruments / operations | One test round trip when the owner chooses; venue eligibility. |
| gap_verify_added_direction_notes-R5 | **Deposits:** keep "invest at once at the target" (confirmed on the full engine, 95.4%). For tax planning with an accountant, quote HIFO's effect as about +7% to +16% of after-tax terminal wealth in-sample, and FIFO's long-held share as 0%. | capital / tax records | Accountant's answer on permitted lot methods (private). |
| gap_verify_added_direction_notes-R6 | **Freeze the crash event registry** with a pinned daily-close definition and a declared borderline set before any crash-model scoring. Report Hanley-McNeil sample sizes with the formula named (Wald or classic; they differ by 0-2 events). | research hygiene | None. |
