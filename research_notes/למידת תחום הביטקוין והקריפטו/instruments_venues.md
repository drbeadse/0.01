# Instruments and venues beyond CEX.IO spot for a small BTC account (85 / 250 / 1,000 USD)

Scope: every realistic way an 85-1,000 USD account could get what frozen V7 has and CEX.IO spot lacks: a short leg, yield on idle cash, and cheaper or better execution. This note builds on `research_notes/מחקר תחרותי לפי המטרה/gap_instruments_short_yield.md` (the CEX.IO Margin study, S0-S3 and I(y) variants) and `research_notes/קידום הבוט למטרה העיקרית/venue_execution.md` (spot fees by venue). It repeats neither. Their results are quoted only where a new fact changes them.

Method and access caveat (read first):
- Written 2026-12-16. WebFetch could not reach any exchange, arXiv or research host from this session (DNS blocked: okx.com, api.bybit.com, arxiv.org, anchorage.com, hyperliquid.gitbook.io). **Every web fact below comes from search-engine summaries of the cited page, not from a full read of it.** That caps most venue facts at [P], even when the page is the exchange's own.
- Sizing uses BTC = 47,437.64 USD, the last Bitstamp close in the bot's local database (`BTC_Bot_Live/data/hist/btc.sqlite`, 2026-12-09 04:45 UTC, read-only). At that price 0.0001 BTC = 4.74 USD, 0.00026 BTC = 12.33 USD, 0.001 BTC = 47.44 USD, 0.01 BTC = 474.38 USD and 0.1 BTC = 4,743.76 USD.
- V7's short leg is 50 % of the portfolio when the core target is at or below 25 % (from the frozen V7 docstring, as quoted in the gap study). That is 42.5 USD (0.000896 BTC) on 85 USD, 125 USD (0.00264 BTC) on 250 USD and 500 USD (0.0105 BTC) on 1,000 USD.
- Grades follow charter section 6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence. "Computed here" means I calculated it from the local data or from cited inputs. Those figures are mine, not the source's.
- Jurisdiction is not given, so restrictions are listed generally (US, EU/EEA, UK, others).

---

## 1. Which venues allow perps, margin or shorts with a minimum small enough for 85-250 USD, and at what fees and funding?

### Takeaway
The earlier "perp venue and about 250 USD" estimate holds only for Binance and Bybit. Their 100 USDT minimum notional means V7's 50 % short needs an account of at least about 200 USD. Several venues list BTC perps with minimums of 0.0001 BTC to 10 USD: Kraken Futures, Hyperliquid, Deribit's USDC perp, and, roughly, OKX at 0.001 BTC. On these, the short fits even the 85 USD account. The real blockers are jurisdiction, KYC, custody, and splitting the account across two venues. Neither size nor fees is the binding constraint.

### Cited Findings

**Perpetuals (minimums, fees, leverage):**
- Binance USDⓈ-M BTCUSDT perpetual: minimum notional **100 USDT**, raised from 5 USDT effective 2023-11-02. The general USDⓈ-M floor is 5 USDT. Reduce-only orders are exempt. Binance "may adjust the minimum order threshold from time to time without prior notice", and the live value is in `GET /fapi/v1/exchangeInfo`. [P] — [Binance announcement 2023-11-02](https://www.binance.com/en/support/announcement/updates-on-minimum-notional-value-for-btcusdt-and-ethusdt-perpetual-contracts-2023-11-02-e4384cba297a4bd2a154be644d5d76f9); [Binance USDⓈ-M contract specifications](https://www.binance.com/en/support/articles/360033161972); [Binance minimum notional rule](https://www.binance.com/en/support/announcement/76719bbaeeb847bbac4daa2906fcdcc0)
- Bybit BTCUSDT perpetual: minimum order 0.001 BTC **and** minimum notional 100 USDT. The effective minimum is the larger of the two. Bybit's worked example gives max(0.001, 100/60,000) = 0.002 BTC, rounded up. Live values are in `GET /v5/market/instruments-info` (`lotSizeFilter.minOrderQty`, `qtyStep`). [P] — [Bybit futures trading rules](https://www.bybit.com/en/help-center/article/Futures-Trading-Rules); [Bybit v5 API instruments-info](https://bybit-exchange.github.io/docs/v5/market/instrument)
- OKX BTC-USDT perpetual: contract value **0.01 BTC**. In April 2024 the minimum order and step were cut from 1 to **0.1 contract (0.001 BTC)**. A November 2025 notice lowered minimums for other pairs, not BTC. A January 2025 table shows "0.1 and 0.01" for BTC/USDT, but the column headers were unclear. Live values are in `/api/v5/public/instruments` (`minSz`, `lotSz`). [P] — [OKX perpetual guide](https://www.okx.com/help/i-perpetual-swaps); [OKX April 2024 minimum-order change (PR Newswire)](https://prnewswire.com/news-releases/flash-news-okx-announces-adjustment-of-minimum-order-quantities-for-several-futures-302123030.html); [OKX 2025-11-14 notice](https://www.okx.com/en-us/help/okx-to-adjust-the-minimum-order-quantities-of-perpetuals-20251114)
- Kraken Futures (Kraken MTF / Crypto Facilities Ltd): **PF_XBTUSD**, a linear, USD-margined, cash-settled perp, has a minimum lot of **0.0001** BTC. The inverse PI_BTCUSD has a 1 USD minimum lot. Kraken says its Futures fee-schedule endpoints were deprecated on 2026-06-22 and "no longer reflect the fees actually charged", because fees moved to a central Kraken fee service. Futures fees could not be verified this session. [P] — [Kraken MTF contract specifications](https://support.mtf.kraken.com/hc/en-us/articles/360008643453); [Kraken inverse perpetual specs](https://support.kraken.com/hc/en-us/articles/360022835911-Perpetual-Futures-Contract-Specifications); [Kraken Futures API fee schedules (deprecated)](https://docs.kraken.com/api/docs/futures-api/trading/fee-schedules)
- Hyperliquid (on-chain order-book DEX): perp orders must be worth at least **10 USD** (`MinTradeNtl` error), except a reduce-only order that exactly closes a position. Base perp fees are **0.045 % taker and 0.015 % maker**, falling across 7 tiers by 14-day volume. Staking can cut fees by up to 40 % (secondary source). [P] — [Hyperliquid error responses](https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/error-responses); [Hyperliquid fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees); [Dwellir: Hyperliquid fees explained](https://www.dwellir.com/blog/hyperliquid-fees-explained); [Chainstack: order precision](https://docs.chainstack.com/docs/hyperliquid-order-precision)
- Deribit: **BTC-PERPETUAL** (inverse, BTC collateral) has 10 USD contracts and a 10 USD minimum. **BTC_USDC-PERPETUAL** (linear) is 0.0001 BTC per contract, with a 0.0001 BTC minimum. Coinbase completed its purchase of Deribit on **2025-08-14** for about 2.9 billion USD. [P] — [Deribit inverse futures](https://support.deribit.com/hc/en-us/articles/31424938981533); [Deribit linear futures](https://support.deribit.com/hc/en-us/articles/31424954805405); [Deribit API get_contract_size](https://docs.deribit.com/api-reference/market-data/public-get_contract_size); [The Block: Coinbase completes Deribit acquisition](https://www.theblock.co/news/deals/2025-08-14-coinbase-completes-2-9-billion-cash-and-stock-acquisition-of-deribit-366957)
- US, CFTC-regulated: Coinbase Financial Markets launched "perpetual-style" **nano Bitcoin** futures on 2025-07-21. Lot size is **0.01 BTC**, leverage up to 10x, fees "from 0.02 %", and each contract runs 5 years. Kraken launched a US regulated futures platform a week earlier. Bitnomial listed the first US-regulated perpetuals in April 2025. [P] — [The Block](https://www.theblock.co/news/business/2025-07-22-coinbase-launches-perpetual-futures-363796); [CryptoSlate](https://cryptoslate.com/coinbase-starts-cftc-regulated-perpetuals-for-us-traders-offering-10x-leverage-and-0-02-fees/); [FOW](https://www.fow.com/insights/coinbase-hails-arrival-of-perpetual-style-futures-in-us); [Decrypt](https://decrypt.co/331180/coinbase-opens-perpetuals-trading-us-customers)
- EU, MiFID II: Bitstamp (owned by Robinhood) holds a MiFID MTF licence from Slovenia's securities regulator that covers perpetual swaps. DefiLlama (June 2026) lists only perps for its EU entity. One Trading was first to offer MiFID-regulated crypto perps to EU retail (Germany, Netherlands and Austria, May 2025). The minimum sizes of both were not found. [P] — [The Paypers](https://thepaypers.com/crypto-web3-and-cbdc/news/bitstamp-gains-eu-licence-to-offer-regulated-crypto-derivatives); [DefiLlama Bitstamp EU](https://defillama.com/exchange/bitstamp-eu); [The TRADE: One Trading](https://www.thetradenews.com/one-trading-expands-retail-access-for-crypto-perpetual-futures-venue/)
- CEX.IO Margin (from the gap study, verified there): BTC-USD and BTC-USDT can be shorted at 1x-20x. The minimum is 0.00026 BTC and 10 USD. Collateral can be BTC, ETH or USDT, not USD. The rollover rate is **unverified** (candidate 0.12 %/day). The margin API is undocumented. [V in prior note] — `research_notes/מחקר תחרותי לפי המטרה/gap_instruments_short_yield.md` §1

**Spot-margin shorts (borrow BTC and sell it):**
- Kraken margin: for a BTC/USD short, the margin fee is charged on the BTC sold, at **0.010 %**; the USD side of a long is 0.025 %. The search summary did not show the charging period. Rates float and are locked at execution; the live rate is shown in the Positions tab (article updated 2026-07-28). [P] — [Kraken support: margin fees](https://support.kraken.com/articles/206161568)
  - Computed here: if 0.010 % is charged per 4 hours (Kraken's historical rollover period, not confirmed by the snippet), that is 0.06 %/day, about **21.9 %/yr**. In the gap study's S2 grid, 20 %/yr kept 52 % of V7's lead (+4.9 pts/yr IS).
- Binance margin: borrow rates change hourly, with simple interest accrued hourly. Rate history is available via the API for up to 6 months (`Query Margin Interest Rate History`). Third-party BTC borrow figures conflict: CoinGlass shows 0.001174 %/day at VIP0 (about 0.43 %/yr), while Traders Union says "near 0.012 %/day" in Nov 2025 (about 4.4 %/yr). [P/conflicting] — [Binance margin interest-rate API](https://developers.binance.com/docs/margin_trading/borrow-and-repay/Query-Margin-Interest-Rate-History); [Binance dynamic rate FAQ](https://www.binance.com/support/faq/360030157812); [CoinGlass borrow rate](https://docs.coinglass.com/reference/borrow-interest-rate); [Traders Union](https://tradersunion.com/brokers/crypto/view/binance/margin-fees/)

**Funding (the short's carry on perps):**
- Computed here from the bot's local Binance BTCUSDT funding cache (`data/research_cache/funding`, 8-hour prints, 2020-01 to 2026-11). Annualized mean funding, which longs pay to shorts when positive, and the share of 8-hour prints below zero:

| Year | Mean funding, %/yr | Negative prints |
|---|---|---|
| 2020 | 17.2 | 14 % |
| 2021 | 30.6 | 7 % |
| 2022 | 4.2 | 22 % |
| 2023 | 7.9 | 10 % |
| 2024 | 11.9 | 8 % |
| 2025 | 5.1 | 13 % |
| 2026 (to Nov) | 3.4 | 23 % |

  Funding is low in exactly the bear years when V7 is short (2022, 2026). This matches the gap study's split, where funding added only +0.35 pt/yr to V7's short. [P, computed here]
- Crypto carry (the futures basis) can reach 40-60 % a year. High carry predicts future crashes and rising crash-insurance prices. Margin spikes and liquidations during drawdowns make holding the arbitrage hazardous. Schmeling, Schrimpf and Todorov, BIS WP 1087, revised Oct 2025, published in Management Science. [E for the in-sample pattern; peer-reviewed] — [BIS WP 1087](https://www.bis.org/publ/work1087.htm); [Management Science](https://pubsonline.informs.org/doi/references/10.1287/mnsc.2024.05069)

**Regulatory restrictions (general):**
- EU: ESMA's statement of **2026-02-24** says products sold as "perpetual futures" fall under the MiFID II CFD product-intervention measures, whatever the label and even with funding-rate mechanics. For retail clients that means leverage of at most **2:1** on crypto CFDs, a mandatory risk warning, margin close-out and a PRIIPs KID. The statement does not cover firms outside the EU that serve EU retail clients. [P] — [ESMA](https://www.esma.europa.eu/node/228326); [Finance Magnates](https://www.financemagnates.com/forex/regulation/esma-tells-firms-perpetual-futures-fall-under-eu-cfd-rules/); [MFSA circular](https://www.mfsa.mt/wp-content/uploads/2026/03/Circular-on-ESMA-Public-Statement-Identifying-Derivatives-within-the-Scope-of-CFDs-National-Product-Intervention-Measures.pdf)
- UK: the FCA lifted its retail ban on crypto ETNs on 2025-10-08, but "the FCA's ban on retail access to cryptoasset derivatives will remain in place". [P] — [FCA press release](https://fca.org.uk/news/press-releases/fca-opens-retail-access-crypto-etns)
- US: Hyperliquid's interface terms exclude persons located in, citizens of, or incorporated in the US and Ontario. Enforcement is reportedly by geofencing, not identity checks, and whether the API is geofenced was not established. US users have CFTC venues instead: Coinbase CFM nano perps, Kraken's US futures, Bitnomial. [P] — [ht.xyz terms](https://ht.xyz/terms-of-use); [Datawallet: restricted countries](https://www.datawallet.com/crypto/hyperliquid-supported-and-restricted-countries); [The Block](https://www.theblock.co/news/business/2025-07-22-coinbase-launches-perpetual-futures-363796)
- CEX.IO: "Country restrictions apply" to Margin. EEA users saw a MiCA notice after the transition period ended on 2026-07-01 (prior notes). [V/S in prior notes] — `venue_execution.md` §1; `gap_instruments_short_yield.md` A10

### Inferences
- **Minimum account for V7's 50 % short, by venue (computed here at 47,437.64 USD/BTC):**

| Venue / instrument | Minimum order | Account needed for a 50 % short | Granularity at small size | Notes |
|---|---|---|---|---|
| Binance USDⓈ-M BTCUSDT | 100 USDT | ≥ ~200 USD | coarse at 250 USD (one or two minimum-notional lots) | most liquid; not for US; spot 0.10 % (prior note) |
| Bybit BTCUSDT | max(0.001 BTC, 100 USDT) = 0.00211 BTC ≈ 100 USD | ≥ ~200 USD | 0.001 BTC steps (≈ 47 USD) if qtyStep = 0.001 (not verified) | |
| OKX BTC-USDT-SWAP | 0.001 BTC ≈ 47.4 USD | ~85-95 USD (85 USD rounds to a 56 % short) | 0.001 BTC steps (≈ 47 USD) | |
| Kraken Futures PF_XBTUSD | 0.0001 BTC ≈ 4.7 USD | any | fine | fees not verifiable; EU retail 2:1 cap is no obstacle at 1x |
| Hyperliquid BTC perp | 10 USD | ≥ ~20 USD | fine | DEX: wallet custody, bridge and validator risk |
| Deribit BTC_USDC-PERPETUAL | 0.0001 BTC | any | fine | Coinbase-owned; inverse perp needs BTC collateral |
| CEX.IO Margin | 0.00026 BTC / 10 USD | any ≥ ~25 USD | fine | rollover unverified; 1x short only worth it if rollover ≤ ~10 %/yr (gap study) |
| Coinbase CFM nano BTC (US) | 0.01 BTC ≈ 474 USD | ≈ 950-1,000 USD (one contract = 47 % of 1,000 USD) | all or nothing | the only fit for a US resident below several thousand USD |

- So size is not what blocks the short at 85 USD. What blocks it is (a) whether the venue accepts the owner's jurisdiction, (b) running two venues (see §4 on split-venue friction), and (c) whether the expected gain is worth a new counterparty. On 85 USD the gain is +7.5 USD/yr (gap study S1, IS at 0 % fees).
- Funding is a minor part of the short's value; the price move is the main part. So perp-venue fee and funding differences matter less than access and collateral logistics.
- Spot-margin borrow cost decides whether a margin short is worth it. Per the gap study's S2 grid, Binance-like BTC borrow at 0.4-4.4 %/yr would keep about 75 % of V7's lead, a Kraken-like rate of about 22 %/yr about 50 %, and CEX.IO at 43.8 %/yr about 12 %.

### Gaps
- Live minSz/lotSz/qtyStep values for OKX, Bybit and Binance were not read; the instrument endpoints were unreachable. Binance's BTCUSDT quantity step was not verified.
- Perp fees for Binance, OKX, Bybit, Kraken and Deribit at the entry tier were not verified this session. Kraken's own docs say its fee-schedule endpoint is no longer authoritative.
- Kraken's margin-fee charging period was not confirmed. The two Binance BTC borrow figures differ about tenfold.
- The minimum sizes of Bitstamp EU and One Trading perps, and Coinbase International's eligibility for non-US retail, were not found.
- CME micro bitcoin futures and Bitcoin Friday futures were not researched this session.

---

## 2. Options on BTC for small accounts: feasible structures and their evidence

### Takeaway
Small option contracts now exist: Deribit's linear USDC options (since 2025-08-19) and Bybit's options both have a 0.01 BTC minimum, about 474 USD of notional. Even so, options do not fit 85 USD and fit 250 USD only crudely. One ATM 30-day put costs about 4.8 % of 474 USD, roughly 23 USD at the 2026 average implied volatility. The evidence base is also weak and points the wrong way for V7ns. Bitcoin's variance risk premium is positive and large, so put buyers overpay on average. Live covered-call ETFs gave up half or more of bitcoin's 2024 bull-year return and saved only about 2 points in the 2025-26 decline. Dual-investment products are packaged short options with lock-ups.

### Cited Findings

**Contract sizes and venues:**
- Deribit inverse (coin-settled) BTC options: minimum order 0.1 BTC (older official FAQ). [P] — [Deribit FAQ (Medium)](https://medium.com/deribitofficial/1-general-faq-555047afee7e); [Deribit inverse options](https://support.deribit.com/hc/en-us/articles/31424939096093-Inverse-Options)
- Deribit **linear USDC-settled BTC and ETH options** went live on **2025-08-19**, with minimum orders of **0.01 BTC** and 0.1 ETH, alongside USDC dated futures. One Korean outlet reported 0.1, which conflicts with the other sources. [P] — [Deribit press release (Nasdaq)](https://nasdaq.com/press-release/deribit-introduces-linear-options-btc-and-eth-2025-08-15); [The Block](https://www.theblock.co/post/367106/deribit-linear-bitcoin-ether-options); [Deribit Insights](https://insights.deribit.com/education/usdc-settled-btc-eth-options-launch/)
- Bybit BTC options: minimum order 0.01 BTC. Binance and OKX publish options specifications too; their minimums were not confirmed. [P] — [Bybit options parameters](https://www.bybit.com/en/learn/options/bybit-options-lesson-options-parameters-introduction); [Binance options specifications](https://www.binance.com/en-ZA/support/faq/cdee5d43b70d4d2386980d41786a8533); [OKX options](https://www.okx.com/sv/help/get-started-with-okx-options)
- IBIT (iShares Bitcoin Trust) options: 100 shares per contract. The initial position limit was 25,000 contracts. In 2025 exchanges moved to set limits by the standard rules, and a 2026 Cboe filing proposes 1,000,000. [P] — [Federal Register / Nasdaq filing](https://www.federalregister.gov/documents/2025/08/08/2025-15071/self-regulatory-organizations-the-nasdaq-stock-market-llc-notice-of-filing-and-immediate); [Cboe SR-CBOE-2026-048](https://cdn.cboe.com/resources/regulation/rule_filings/approved/2026/SR-CBOE-2026-048.pdf)
- IBIT options open interest passed Deribit in Sept 2025 (about 38 vs 32 billion USD) and again briefly in April 2026 (27.6 vs 26.9 billion USD). [P] — [Bloomberg](https://www.bloomberg.com/news/articles/2025-09-29/blackrock-s-ibit-surpasses-deribit-as-top-bitcoin-options-venue); [Glassnode](https://research.glassnode.com/ibit-options-metrics-live-on-glassnode/)
- Broker API for US-listed options: Alpaca supports US equity options at Levels 1-3; covered calls and cash-secured puts are Level 1. Fractional options are **not** supported. Fractional shares start at 1 USD for 2,000+ US equities, market orders only. Live-account eligibility for non-US users was not established. [P] — [Alpaca options overview](https://docs.alpaca.markets/docs/options-trading-overview); [Alpaca trading API](https://docs.alpaca.markets/docs/trading-api)

**Pricing level:**
- Deribit's DVOL averaged **42.4 in 2026** through early November, the lowest annual average since the index launched in March 2021 (45.8 in 2025, 51 in 2023), with lows near 35-37. One report says DVOL hit 116.4 on 2026-12-05. That spike is unverified and conflicts with the rest. [P] — [Crypto Briefing](https://cryptobriefing.com/bitcoin-options-calmest-year-deribit-dvol/); [CryptoQuant quicktake](https://cryptoquant.com/quicktake/6ad6b528a30b2764be044dfe-Bitcoin-Options-Price-Less-Volatility-Than-on-92-of-Days-Since-2021)
- Computed here with the Black-Scholes ATM approximation (premium ≈ 0.4·σ·√T). A 30-day ATM put costs about 4.0 % of notional at σ = 35 %, 4.8 % at 42 %, 6.9 % at 60 % and 9.2 % at 80 %. Rolled monthly for a year, that is 48-110 % of the protected notional. On a 0.01 BTC linear contract the 42 % case is about 23 USD a month.

**Variance risk premium (who earns the premium):**
- Almeida, Grith, Miftachov and Wang ("Risk Premia in the Bitcoin Market", Deribit data, through 2022): bitcoin's variance risk premium is **higher than the S&P 500's**, and it is larger in low-volatility regimes than in high-volatility ones. [P, in-sample, single study] — [arXiv 2410.15195](https://arxiv.org/html/2410.15195v2); [Harbourfront Quant summary](https://harbourfrontquant.substack.com/p/return-and-variance-risk-premia-in)
- Alexander and Imeraj built a bitcoin VIX from more than 7 million option prices (Mar 2019-Mar 2020) and measure its variance risk premium. [P] — [SSRN author page](https://papers.ssrn.com/author=3583718); [Sussex repository](https://sro.sussex.ac.uk/id/eprint/91094/)
- "Net Buying Pressure and the Information in Bitcoin Option Trades": the realized-minus-implied volatility spread is consistently negative and much larger than for S&P 500 options. The authors attribute this to jump risk and illiquidity, and say the gap has narrowed as the market matured. [P] — [arXiv 2109.02776](https://arxiv.org/pdf/2109.02776)

**Covered calls:**
- Anchorage Digital, "Synthetic Yield on Bitcoin" (2026): over 37,000 hourly scenarios on the Deribit volatility surface, Oct 2021-Apr 2026. Covered calls were "path-dependent". With regime and implied-volatility filters they contributed 23.7 % over the period, or **5.2 %/yr**. The productive range was **10-25 delta with at least 21 days to expiry**; deltas above 25 suffered in strong bull markets. From Apr 2025 to Apr 2026, a 20-delta, 30-day overlay yielded 5.5 % while spot fell 19.4 %. [P: industry, in-sample, filters chosen on the same data; read via secondary summaries only] — [Anchorage research](https://www.anchorage.com/research/synthetic-yield-on-bitcoin-implementation-discipline-and-performance-boundaries-of-systematic-covered-call-writing); [KuCoin news summary](https://www.kucoin.com/news/flash/anchorage-rules-based-covered-calls-can-generate-5-synthetic-yield-on-bitcoin)
- **Live, after-fee covered-call ETFs** (real money, out of sample) against IBIT:
  - Roundhill YBTC: 2024 **+58.6 % vs +127.3 %**; 2025 −4.2 % vs −6.4 %; 2026 YTD −23.4 % vs −25.5 %.
  - Amplify BAGY: 2025 −8.3 % vs −7.9 %; 2026 YTD −22.5 % vs −26.5 %.
  - PortfoliosLab snapshots carry no as-of date, and an ETF Central page shows different 2026 YTD figures (IBIT −19.2 %, BAGY −14.0 %).
  - BlackRock launched a bitcoin income ETF (BITA) in June 2026; it is too new to judge.

  [P, but real out-of-sample after costs] — [PortfoliosLab YBTC vs IBIT](https://portfolioslab.com/tools/stock-comparison/YBTC/IBIT); [PortfoliosLab BAGY vs IBIT](https://portfolioslab.com/tools/stock-comparison/BAGY/IBIT); [ETF Central](https://www.etfcentral.com/compare-etfs/IBIT-vs-BAGY); [ETFdb: iShares bitcoin income ETF](https://etfdb.com/crypto-content-hub/ishares-debuts-bitcoin-income-etf/)

**Protective puts and collars:**
- Binance Research (2026) ran a simulated Black-Scholes backtest over 2020-2026. Blending protective puts with "safe-haven" calls gave a 51.2 % annualized return, a 73.3 % MaxDD and a Sharpe of 0.83. It used 90-day ATM options at about 3 % quarterly cost. Its charts are labelled "simulated and illustrative". [P: exchange research, simulated, in-sample] — [Binance Research](https://www.binance.com/research/projects/small-allocation-big-impact)
- An informal ETH backtest with DeFi puts found results depend on hedge frequency and option cost; at 4 % weekly cost hedging was "significantly worse than hodling". [P: individual analysis] — [Alfablok Substack](https://alfablok.substack.com/p/eth-hedging-back-test-better-than)
- An IBIT collar walkthrough: the call premium can more than pay for the put, but upside is capped. It is a hypothetical example, not a backtest. [?] — [24/7 Wall St.](https://247wallst.com/investing/2026/06/12/how-to-hedge-ibit-and-earn-income-with-options-through-a-bitcoin-bear-market/)

**Dual investment (structured "earn"):**
- Binance Dual Investment works as follows:
  - "Sell High" deposits crypto that may be sold at a target price on the settlement date. "Buy Low" deposits stablecoins that may buy at a target.
  - The APR is locked at subscription. There is no early redemption.
  - The Sell High example auto-rolls into a new position if the target is not reached, and an auto-compound "Advanced Plan" exists.
  - A third-party guide calls it a non-principal-protected structured product.

  Economically, Sell High is a covered call and Buy Low a cash-secured put (my characterisation). [P] — [Binance FAQ](https://www.binance.com/en-ZA/support/faq/09911be9f5754c34806bd3ab4a427e0e); [Coinmonks](https://medium.com/coinmonks/what-is-binance-dual-investment-762e63bede0d)

### Inferences
- **What each structure needs and whether it fits:**
  - *Protective put on the core.* At 0.01 BTC, one put covers 474 USD of notional. That is 5.6x the whole 85 USD account and 1.9x the 250 USD account. It only becomes sizeable at about 1,000 USD and above. Cost is the bigger issue: rolling ATM puts costs 48-110 % of protected notional a year, while the VRP literature says buyers overpay on average. V7ns already cuts exposure in downtrends, so a put largely pays twice for the same protection. Prior: negative.
  - *Put as a substitute for V7's short leg.* Buying puts only when V7 would short gives a convex short with no liquidation and a known maximum loss. It still pays the VRP and theta. It needs Deribit, Bybit or OKX linear options and an account of at least about 500-1,000 USD. It is testable here only with synthetic prices (H5).
  - *Covered call on the core's BTC.* This directly conflicts with V7ns's source of return, which is staying long through strong up-trends. YBTC kept 58.6 % of IBIT's 127.3 % in 2024, and Anchorage says deltas above 25 suffer in bull markets. At best it is a low-delta overlay in non-trending regimes. Testable only with synthetic prices (H6).
  - *Collar.* Combines the covered-call upside cap with the put's cost. No evidence was found that it beats a trend rule.
  - *IBIT options.* One contract is 100 shares, too coarse below several thousand USD (the IBIT share price was not verified this session). They are also unavailable to many non-US retail investors, who are blocked by PRIIPs/KID rules in the EU or by UK limits on offshore products. US market hours only.
  - *Dual investment.* A short option with a lock-up and auto-roll. It cannot be unwound when the daily core signal flips, so it conflicts with the bot's daily exposure control.
- **Out-of-the-box use with some support:** sell volatility only when predicted realized volatility is well below implied (VRP timing). This builds on the charter's finding that volatility is predictable (HAR 53.8 % vs 51.2 %, t = 2.79). It needs implied-volatility history, which can only be collected going forward (Deribit is not downloadable here), and an options venue (H7).

### Gaps
- No peer-reviewed paper on systematic BTC covered calls or protective puts after costs was found. The Anchorage paper could not be read in full (host blocked).
- The current IBIT share price and option premiums were not verified.
- The 2026-12-05 DVOL spike to 116.4 is unverified.
- Binance and OKX option minimums were not confirmed, and option bid/ask spreads at 0.01 BTC size were not measured.

---

## 3. Yield on idle USD/USDT/BTC: products, rate history, counterparty failures, automation

### Takeaway
Flexible yield on stablecoins was about 1.5-4 % a year in 2025-26: Binance USDT flexible about 1.5 % plus promotions, Aave V3 USDC about 3.3-3.7 % trailing. It can be automated by API at Binance (Simple Earn subscribe/redeem), unlike CEX.IO. The earlier failure ("automatic interest on idle USD") was CEX.IO-specific: no Earn API, plus the cost of converting USD to USDC. On a USDT-quoted venue with a flexible-earn API, both barriers disappear. That is materially new. The yield is still an unsecured claim on the venue, though. History shows custodial failures repay late and partially (Celsius about 60-93 %, Mt. Gox about 41.5 % of BTC after 11 years) or in depreciated USD (FTX at November-2022 prices).

### Cited Findings
- Binance Simple Earn flexible is automatable:
  - Subscribe: `POST /sapi/v1/simple-earn/flexible/subscribe`, weight 1, at most 1 request per 3 seconds per account.
  - A Jul-Aug 2026 promotion offered USDT flexible at about 1.5 % "real-time APR" plus a 3 % bonus tier on the first 200 USDT, with a 0.01 USDT minimum.
  - Binance reserves the right to change APRs without notice.

  [P] — [Binance Simple Earn API](https://developers.binance.com/docs/simple_earn/earn); [Binance Earn USDT](https://www.binance.com/en-AE/earn/USDT)
- OKX also runs a "Simple Earn" flexible product (FAQ only; API and rates not checked). [P] — [OKX Simple Earn FAQ](https://www.okx.com/en-br/help/simple-earn-faq)
- Aave V3 Ethereum USDC supply APR (excluding incentives): trailing averages of about 3.5 % (1 day), 5.2 % (30 days), 3.3 % (6 months) and 3.7 % (1 year). Monthly snapshots ran 3.4-4.2 % from mid-2025 to early 2026, with 2.10 % on 2026-03-01. Aave V2's 30-day APR was 4.91 % on 2025-02-01 and 1.31 % on 2025-07-01. [P: aggregator; some snapshot dates inconsistent] — [Aavescan USDC V3](https://aavescan.com/ethereum-v3/usdc); [Aavescan USDC V2](https://aavescan.com/ethereum-v2/usdc)
- CEX.IO: no yield inside Spot Trading (verified); earn.cex.io is about 4 % on stablecoins, manual only, and USD is not listed (secondary). The gap study's I(4 %) on all cash added +2.02 CAGR pts gross on IS. The per-trade USD↔USDC conversion cut that to −0.44 pts at 0.10 % fees and −3.31 pts at 0.25 %. Manual parking was worth only +0.1 to +1.1 USD/yr on 85 USD. [V/S in prior note] — `gap_instruments_short_yield.md` §3.4
- US law: the GENIUS Act bars stablecoin **issuers** from paying interest or yield, but does not explicitly bar exchanges from paying rewards. Coinbase's USDC rewards are funded from reserve income that Circle shares with it. Coinbase said a deal on the CLARITY Act's stablecoin-yield provision was reached on 2026-05-02; whether the act passed, and its final text, were not found. [P] — [CRS IF13174](https://www.everycrsreport.com/reports/IF13174.html); [The Block 2026-05-02](https://www.theblock.co/news/regulation/2026-05-02-coinbase-says-deal-reached-on-clarity-act-stablecoin-yield-clearing-path-to-long-stalled-senate-markup-399780); [Decrypt](https://decrypt.co/333472/coinbase-paypal-stablecoin-rewards-genius-prohibitions-how)

**Counterparty failures (lessons):**
- **Celsius**: about 2.53 billion USD distributed to about 251,000 of 372,000 eligible creditors by Aug 2024, roughly "93 % of eligible value". A court filing put cumulative distributions at about **60.4 % of petition-date claim value** after the second payout. Bloomberg Law reported an expected 67-85 % recovery, with litigation possibly adding more. Payouts were valued at January 2024 prices. [P, figures conflict by basis] — [The Block](https://www.theblock.co/post/313194/celsius-bankruptcy-distributions); [Bloomberg Law](https://news.bloomberglaw.com/crypto/celsius-pursuit-of-mashinsky-highlights-crypto-customer-fortunes); [Stretto distribution FAQ](https://celsiusdistribution.stretto.com/support/solutions/articles/153000147044-distribution-calculation-partners-reporting-and-other-questions)
- **FTX**: creditors were offered "100 % or more", described as a **119 %** cash recovery on petition-date USD claims (Bloomberg Law). Claims were fixed at November-2022 USD prices, so BTC holders recovered far less in BTC terms. That last point is my inference: BTC was much higher at payout than in November 2022, and I did not source the exact prices. [P] — [Bloomberg Law](https://news.bloomberglaw.com/crypto/celsius-pursuit-of-mashinsky-highlights-crypto-customer-fortunes)
- **Mt. Gox** (failed 2014): repayments through exchanges began in July 2024. More than **41.5 % (59,000 BTC)** had been redistributed by mid-2025. The deadline has moved again, to **2027-10-31**, the fourth annual extension. [P] — [Decrypt](https://decrypt.co/381392/mt-gox-pushes-repayment-deadline-to-2027-with-2-8b-in-bitcoin-still-to-distribute?rand=52368); [The Block](https://www.theblock.co/news/business/2025-10-27-mt-gox-postpones-repayment-deadline-376205)
- **Stablecoin peg risk**: USDC fell to about 0.877-0.88 USD in March 2023, when 3.3 billion USD of its reserves were stuck at Silicon Valley Bank. It recovered after federal action. A Federal Reserve note (Dec 2025) describes the SVB run as the trigger for a wider stablecoin sell-off. [E: documented event] — [Federal Reserve FEDS Notes](https://www.federalreserve.gov/econres/notes/feds-notes/in-the-shadow-of-bank-run-lessons-from-the-silicon-valley-bank-failure-and-its-impact-on-stablecoins-20251217.html); [The Block](https://www.theblock.co/post/218993/usdc-and-dai-remain-at-about-0-90-following-circles-disclosure-of-funds-at-svb)
- **Exchange closure base rates**, peer-reviewed and historical:
  - Moore and Christin (FC 2013): 18 of 40 bitcoin exchanges (45 %) closed, with a median lifetime of 381 days. Of the 11 closures with known outcomes, 5 did not reimburse customers.
  - Moore, Christin and Szurdi (2018, ACM TOIT): 38 of 80 exchanges (48 %) closed. A breach meant **13 times** higher odds of closing in the same quarter, and each doubling of volume cut the odds of closure by 12 %.
  - Mukherjee and Moore (2022): how an exchange operates matters most.

  [E for the period studied; small and old exchanges dominate the samples] — [Moore and Christin 2013](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13.pdf); [Moore, Christin, Szurdi 2018](https://jszurdi.github.io/content/academicpapers/toit18.pdf); [Mukherjee and Moore 2022](https://tylermoore.utulsa.edu/ecrime22exchange.pdf)

### Inferences
- **The economics are small at 85 USD and moderate at 1,000 USD.** The gap study's I(4 %) on all cash was worth +2.02 pts/yr gross on IS. On a USDT-quoted venue where the core trades BTC/USDT directly, the conversion deduction (−0.25 to −4.74 pts) disappears, so net is close to gross at about 1.5-4 % rates. That is about +1-1.7 USD/yr on 85 USD and +10-20 USD/yr on 1,000 USD, before counterparty losses.
- **Counterparty losses are the same order of magnitude as the yield.** Computed here as hazard × loss given default: a 2 %/yr failure hazard × 50 % loss is about 1 %/yr expected loss, versus about 1.5-4 % yield. The hazard for a top-tier venue is not sourced; the 45-48 % closure rates come from 2010-2015 samples of small exchanges and overstate it. So yield is worth taking only (a) on a venue already holding the bot's trading balance, (b) in flexible form with instant redemption, and (c) without promotional APRs in the model.
- **BTC yield** (about 0.25 % at CEX.IO Earn, secondary, per the gap study) is negligible and adds rehypothecation risk on the asset the bot must deliver. Not worth it.
- **DeFi (Aave)** adds smart-contract, bridge and key-management risk on a 4 GB Windows PC, and moving cash on-chain for each core trade is impractical. It suits only surplus cash, which is tiny at these sizes.

### Gaps
- No time series of Binance, OKX or Bybit flexible USDT rates (2020-2026) was found, and no source for BlockFi's recovery.
- Whether the CLARITY Act passed after May 2026, and its effect on exchange rewards, was not found.
- No sourced base rate of failure for top-tier exchanges after 2020 was found.
- Ethena USDe and tokenized T-bill products were not researched (search did not return them).

---

## 4. What it takes to replicate V7's short leg: venue, minimum account, liquidation risk, cost (vs the prior "perp venue, about 250 USD" estimate)

### Takeaway
A 1x short on a perp venue with fine contract sizes reproduces about 93 % of V7's lead (gap study S1), even at 85 USD, on Kraken Futures, Hyperliquid, Deribit's USDC perp, or roughly OKX. Binance and Bybit need about 200 USD or more. Liquidation at 1x is a distant risk: the gap study's worst adverse move inside an episode was +31.7 %, against about +100 % needed to liquidate. Three new risks were not modelled before:
- auto-deleveraging (ADL), which closes profitable shorts on crash days, exactly when V7's short earns most;
- split-venue friction: collateral must sit at the perp venue, or be moved for each episode;
- regulation by jurisdiction.

A regulated route with no liquidation is a −1x daily inverse ETF (BITI, 1.01 %/yr), with fractional shares at some US brokers. It earns T-bill interest on its collateral, but suffers daily-reset path effects and trades only in US market hours.

### Cited Findings
- From the gap study, at 85 USD, IS 2018-2025 (V7 vs V7ns +9.51 pts/yr):
  - S1 (perp at another venue, real costs and basis) +8.81 pts/yr, 93 %;
  - S2 (spot-margin short, borrow 5 %/yr) +7.12, 75 %;
  - S3 (CEX.IO margin with margin.py's caps, 43.8 %/yr) +3.19, 34 %;
  - none significant (smallest p 0.118);
  - worst single episode −13.1 % of the portfolio (−11 USD on 85).

  [N on significance, P on size] — `gap_instruments_short_yield.md` §3.3, §3.7
- Auto-deleveraging (2025-10-10/11): about 19.1-19.5 billion USD was liquidated in 24 hours, $16.7B of it longs, with Hyperliquid recording 10.3 billion USD. "Many exchanges" used auto-deleveraging that closed **profitable short accounts** to prevent bad debt; some well-hedged shorts were reduced or closed outright. Hyperliquid ran its "first cross-margin ADL in over two years", with zero bad debt by its founder's account. Binance used about 188 million USD to cover bad debt and paid 283 million USD in compensation. One estimate puts real losses at 5-15 % of the headline figure. [P] — [CoinGecko](https://www.coingecko.com/learn/october-10-crypto-crash-explained); [FTI Consulting](https://www.fticonsulting.com/en/canada/insights/articles/crypto-crash-october-2025-leverage-met-liquidity); [Yahoo Finance (Bloomberg)](https://finance.yahoo.com/news/record-19bn-crypto-crash-exposes-194741410.html); [FinanceFeeds](https://financefeeds.com/liquidation-cascades-what-the-numbers-measure/)
- Inverse ETF: ProShares BITI seeks **−1x the daily** performance of its benchmark before fees, using futures and swaps; it does not short bitcoin directly. The expense ratio is **1.01 %**, net assets about 113.6 million USD, and returns can differ "significantly" from −1x over periods longer than a day. [P] — [ProShares BITI](https://www.proshares.com/our-etfs/leveraged-and-inverse/biti); [Seeking Alpha](https://seekingalpha.com/symbol/BITI/expenses); [TradingView](https://www.tradingview.com/symbols/AMEX-BITI/analysis)
- In Europe, the 21Shares Short Bitcoin ETP (SBTC, ISIN CH0514065058) is a −1x daily-reset ETN with a swap. TER is **2.5 %**, fund size about 4 million EUR, listed on SIX, Xetra and Stuttgart; it may not be eligible in some countries. [P] — [justETF](https://www.justetf.com/en/etf-profile.html?isin=CH0514065058); [The Block 2020](https://www.theblock.co/post/53821/amun-rolls-out-new-inverse-bitcoin-etp-that-allows-traders-to-capitalize-on-negative-price-movements)
- UK retail investors remain restricted from US spot crypto ETFs and similar offshore products (FCA coverage). US ETFs sold to EU retail need a PRIIPs KID, which in practice blocks them; that is background knowledge, not verified this session. [P / ?] — [FCA press release](https://fca.org.uk/news/press-releases/fca-opens-retail-access-crypto-etns)
- Hyperliquid "agent" (API) wallets can place and cancel orders and change leverage, but **cannot withdraw** or approve other agents. [P] — [Chainstack: user-signed actions](https://docs.chainstack.com/docs/hyperliquid-user-signed-actions); [SDK guide: agent wallets](https://devmike.gitbook.io/hyperliquid-sdk/guides/agent-wallets-and-vaults)
- CEX.IO BTC withdrawal fee: about 0.0005 BTC, reported in the earlier venue note (about 24 USD at current price, computed here). [S in prior note] — `venue_execution.md` §3

### Inferences
- **The prior "about 250 USD" estimate needs revising.** It is right for Binance and Bybit (100 USDT floor; about 200 USD is the hard minimum, and 250 USD gives a coarse 1-2 lot short). It is wrong as a general minimum: Kraken Futures (0.0001 BTC), Hyperliquid (10 USD), Deribit USDC perp (0.0001 BTC) and CEX.IO Margin all fit 85 USD. OKX fits 85 USD with rounding to a 56 % short. For a US resident, the smallest regulated perp, Coinbase nano at 0.01 BTC, needs about 1,000 USD, with all-or-nothing sizing (H1).
- **The split-venue problem is the real constraint.** Computed here, it leaves three ways to run CEX.IO spot alongside a perp elsewhere:
  - (a) Park the collateral at the perp venue permanently. Then 50 % of capital is unavailable to the CEX.IO core on the roughly 79 % of days when V7 is not short, which costs far more than the short earns.
  - (b) Move collateral at each episode. About 22 episodes in 8 years at about 24 USD per BTC withdrawal (or a bank-wire fee) is about 66 USD/yr. That exceeds the whole gain at 85 USD (+7.5 USD/yr) and is about 6.6 %/yr of a 1,000 USD account. It also adds a transfer delay.
  - (c) Move the whole bot to one venue with spot, perps and earn. That gives up CEX.IO's measured 0 % fee, worth about 5 CAGR pts versus 0.25 % per the charter, and perhaps 2 pts versus 0.10 % (not measured).

  So the only coherent ways to replicate the short are a single venue (c, tested as H2) or a fresh deposit made directly to the perp venue (a user decision). This was not modelled before (H10).
- **Liquidation:** at 1x isolated margin, a linear short liquidates only after roughly a +100 % move, less maintenance margin. The gap study's worst in-episode adverse move was +31.7 %. Liquidation risk is therefore low at 1x and real at 2x-3x; the gap study found 2-6 IS liquidations at 2-3x.
- **ADL is a new model risk for S1.** The short's best days (crash days) are exactly when ADL happens. If a large share of the short's P&L came on such days, S1 overstates what a perp venue delivers (H9).
- **The inverse ETF is a distinct, regulated route with no liquidation**, conditional on jurisdiction. Its economics resemble V7's modelled short: the fund earns T-bill interest on its collateral and the short-futures roll (my reasoning from its futures-and-swaps design). Against that it has a 1.01 % fee, a daily-reset path effect, and entry and exit only in US market hours on weekdays, while V7 decides daily including weekends. It is testable on local data (H3). It fits 85 USD only where the broker offers fractional ETF shares; whether BITI is fractionable at Alpaca was not verified.
- **A spot-margin short** (borrowing BTC on Binance or Kraken) also works at small size if borrow is cheap; the gap study's S2 grid already prices it. The only new inputs are the observed rate ranges: about 0.4-4.4 %/yr at Binance (conflicting) and about 22 %/yr at Kraken if charged per 4 hours. No new test is needed beyond logging real rates forward.

### Gaps
- Whether BITI is fractionable at a broker open to the owner was not established. Neither was the CME futures basis that BITI earns or pays; no CME data is available here.
- The ADL rankings and frequency at each venue are not public as a time series.
- The CEX.IO withdrawal fee and other venues' deposit and withdrawal fees were not re-verified.

---

## 5. Counterparty and custody risk management for a small bot

### Takeaway
Proof of reserves shows assets, not solvency. Implementations have been found broken, and even a solvent venue can fail on a single day: a hack (Bybit 2025, about 1.4-1.5 billion USD, survived through emergency loans) or an ADL cascade (October 2025). For a small bot the useful controls are operational, and the bot can enforce them:
- per-venue exposure caps;
- API keys without withdrawal rights and with IP whitelists;
- isolated 1x margin;
- small test withdrawals and venue-health monitors;
- treating every yield or earn balance as an unsecured loan.

### Cited Findings
- Proof of reserves (PoR) shows assets held at associated addresses without the liabilities, and cannot show that reserves are not also pledged as collateral elsewhere. A liabilities proof depends on users checking their own balances, and an exchange can leave liabilities out. [P] — [BitMEX: proof of liability privacy gap](https://www.bitmex.com/blog/addressing-the-privacy-gap-in-proof-of-liability-protocols); [Chainlink: proof of solvency](https://chain.link/blog/proof-of-solvency); [River: proof of reserves](https://river.com/learn/what-is-proof-of-reserves/)
- Chalkias, Chatzigiannis and Ji ("Broken Proofs of Solvency in Blockchain Custodial Wallets and Exchanges", FC Workshops 2022) found that several high-profile exchanges implemented solvency proofs incorrectly. IACR 2024/2001 notes that most work proves only liabilities or only assets, not both end to end. A 2026 article says that "four years after FTX, crypto exchanges still prove assets without proving solvency". [P/E: peer-reviewed for the 2022 finding] — [IACR ePrint 2022/043](https://eprint.iacr.org/2022/043); [IACR ePrint 2024/2001](https://eprint.iacr.org/2024/2001); [CryptoSlate](https://cryptoslate.com/?p=551825); [Jump Crypto: statistical attacks on proof of solvency](https://jumpcrypto.com/writing/statistical-attacks-on-proof-of-solvency/)
- CEX.IO publishes no verifiable PoR, per most 2026 reviews (prior note). [S] — `venue_execution.md` §1
- Bybit hack (2025-02-21): about 1.4-1.5 billion USD was taken from a multisig cold wallet, attributed to Lazarus. More than 5 billion USD was withdrawn on 2025-02-22. Reserves were replenished in about 72 hours through loans, whale deposits and purchases (about 446,870 ETH). Hacken's audit (2025-02-23) attested 1:1 reserves across 40 assets. The stolen funds were not recovered. [P] — [The Block](https://www.theblock.co/news/markets/2025-02-24-bybit-ceo-says-exchange-has-closed-shortfall-in-eth-reserves-plans-to-release-audited-por-report-342896); [CNBC via NBC](https://www.nbcsandiego.com/news/business/money-report/crypto-exchange-bybit-says-it-fully-replenished-reserves-after-record-1-5-billion-hack/3762071/); [Cointelegraph](https://cointelegraph.com/news/bybit-hack-withdrawals-5-3b-reserves-secure-hacken)
- Enforcement history (Binance): a 4.32 billion USD criminal penalty (Nov 2023); a CFTC settlement reported at 2.85 billion USD (the 2.7 billion figure in the task was not confirmed); the SEC case was dismissed **with prejudice** on 2025-05-29 "as a policy matter". [P] — [SEC litigation release 26316](https://www.sec.gov/enforcement-litigation/litigation-releases/lr-26316); [Fortune](https://fortune.com/crypto/2025/05/29/binance-sec-lawsuit-paul-atkins-donald-trump/)
- Exchange closure base rates and the breach-closure link: see §3 (Moore and Christin 2013; Moore, Christin and Szurdi 2018). [E historical]
- ADL closing profitable positions on crash days: see §4. [P]
- Hyperliquid agent wallets cannot withdraw (§4). Binance and Bybit say limits change without notice and must be read from the API at runtime (§1). [P]

### Inferences
- **For an 85 USD account, the expected loss from venue failure is a few dollars or less, so the controls should cost almost nothing to run.** At 1,000 USD spread across two or three venues, per-venue caps and regular sweeps start to matter.
- **Controls the bot can enforce itself** (fits charter goal 3, rules as bots):
  1. Per-venue exposure cap as a share of total capital; block new deposits or positions beyond it.
  2. API keys created without withdrawal rights and IP-whitelisted; refuse to run if a key with withdrawal rights is detected (where the venue's API reports permissions).
  3. Isolated margin, leverage at most 1x for the short, and a liquidation-distance lock (margin.py already has ≥ 50 %).
  4. Venue health monitor: withdrawal status, API error rate, spread blow-outs, stablecoin peg deviation (USDC hit about 0.88 in 2023), funding or borrow spikes, and ADL indicators. Freeze new exposure when a signal fires.
  5. A small periodic test withdrawal (user-approved), since PoR does not prove solvency.
  6. Never put core-needed cash in locked earn or dual investment; flexible only, and capped.
- **Diversification versus friction:** spreading 85 USD across venues multiplies transfer fees and minimum-order frictions. Below about 1,000 USD, one well-chosen venue plus strict API hygiene beats diversification. This is my judgment, not sourced.

### Gaps
- Which venues expose API-key permission flags (so the bot can verify "no withdraw") was not checked.
- No empirical study of recovery rates by venue tier after 2020 was found. ADL history is not available as data.

---

## Candidate hypotheses

Benchmarks per charter: V7ns (CAGR, Sharpe), hold, and MaxDD/CVaR at a CAGR of at least V7ns − 1 pt. All historical tests are screens only (walk-forward/CPCV, every trial counted, Holm across the family). The 12.2025-12.2026 year is in-sample for any new question, and the real proof is forward shadow.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| instruments_venues-H1 | Model each venue's real minimum and lot step when replicating V7's 50 % short: Binance/Bybit 100 USDT floor; OKX 0.001 BTC step; Kraken/Deribit 0.0001 BTC; Hyperliquid 10 USD; Coinbase US 0.01 BTC lot. The prior S1 assumed a perfectly divisible short. | Binance, Bybit, OKX, Kraken MTF, Deribit, Hyperliquid, Coinbase CFM pages (§1); gap study S1 | P | other-venue; deposits for Binance/Bybit (≥ ~200 USD) and Coinbase US (≥ ~1,000 USD) | yes | Prior S1 engine on Bitstamp daily data 2018-2025 plus funding cache; short size rounded down to each venue's lot (no short if below the minimum) at 85, 250 and 1,000 USD. Metric: share of the S1-vs-V7ns CAGR gain kept, MaxDD, worst episode. Benchmark V7ns at 0 %. Pass (screen): a venue/size keeps ≥ 80 % of S1's gain with MaxDD no worse than V7ns + 2 pts. |
| instruments_venues-H2 | Single-venue migration: frozen V7 (short + interest) on a venue with 0.10 % spot and about 0.05 % perp fees beats V7ns at CEX.IO's measured 0 %. | gap study (S1 at 0.10 %); venue_execution.md fees; charter (0 % fee worth ~5 pts) | P | other-venue; owner approval | yes | Frozen V7 at cost level cex10 (perp 0.05 % + 2 bp) vs V7ns at cex0, 85/250/1,000 USD, with H1's lot rounding; IS 2018-2025 walk-forward. Metric: ΔCAGR, ΔSharpe (paired block bootstrap), MaxDD. Pass (screen): ΔCAGR ≥ +3 pts/yr and ΔSharpe > 0 with MaxDD no worse than +2 pts. Significance is expected to fail, like the prior H1, so a pass only licenses a forward shadow on the target venue. |
| instruments_venues-H3 | A −1x daily-reset inverse ETF (BITI-like, 1.01 %/yr) as the short leg: no liquidation, regulated; collateral earns T-bill yield; entries and exits only at US weekday closes. | ProShares BITI; Alpaca fractional shares (§4, §2) | P | instrument (US broker, ETF access); not EU/UK retail | yes | Synthetic −1x daily-reset series from Bitstamp prices at 20:00 UTC on US trading days, minus 1.01 %/yr, plus rf_daily on collateral (basis 0, with the Binance premium as a sensitivity). V7's short signal is acted on at the next US close. Compare with S1 and V7ns, IS 2018-2025. Metric: share of S1's gain kept, worst episode, tracking gap vs a constant −1x. Pass: ≥ 70 % of S1's gain, MaxDD no worse than V7ns + 2 pts. |
| instruments_venues-H4 | A spot-margin BTC short at a cheap-borrow venue (Binance ~0.4-4.4 %/yr; Kraken ~22 %/yr if per 4 h) keeps 50-75 % of V7's lead (prior S2 grid). The open question is the real borrow rate during short episodes. | Binance margin API and FAQ; CoinGlass; Traders Union; Kraken margin fees (§1); gap study S2 | P | other-venue; forward-data (borrow-rate history) | no | Log hourly BTC borrow rates forward (Binance margin interest-history API, ≤ 6 months back; Kraken position rollover) on the owner's PC. Metric: mean annualized borrow on V7 short days. Pass: ≤ 10 %/yr on short days (the gap study's S2 break-even zone), with no day above 0.1 %/day. |
| instruments_venues-H5 | Long puts (30-day ATM or 10 % OTM, 0.01 BTC linear) bought on V7 short days instead of a perp short: a convex short with no liquidation and a known maximum loss. | Deribit linear options; Bybit options; VRP papers (§2) | P (VRP evidence implies negative carry) | instrument (options venue); forward-data (IV); deposits (≥ ~500-1,000 USD) | yes (synthetic screen only) | Black-Scholes prices with IV = HAR-predicted RV (rv.csv) × (1 + VRP), VRP ∈ {10 %, 25 %, 40 %}, on V7 short days, 2018-2025. Metric: share of S1's gain kept, premium spent per year, worst episode. Pass (screen): ≥ 50 % of S1's gain at VRP = 25 %. Real test: forward Deribit chain snapshots. |
| instruments_venues-H6 | Low-delta (10-25 delta, ≥ 21 DTE) covered calls on the core's BTC, written only when V7ns is fully long and in a low-trend regime. | Anchorage 2026; YBTC/BAGY live returns (§2) | P (live ETFs show a large bull-year cost) | instrument (options); deposits (≥ ~500 USD per 0.01 BTC); forward-data (IV) | yes (synthetic screen only) | As H5 for pricing; overlay on V7ns days with target ≥ 75 %, with and without a trend-strength filter. Metric: ΔCAGR vs V7ns, upside capture in 2020-21 and 2024, MaxDD. Pass: ΔCAGR ≥ +1 pt/yr and bull-year upside capture ≥ 90 %. Low prior. |
| instruments_venues-H7 | VRP timing: sell short-dated options or variance only when DVOL exceeds the HAR-predicted RV by a margin. Builds on the charter's finding that volatility is predictable. | Almeida et al.; Alexander and Imeraj; net-buying-pressure paper; charter §3 (HAR) | P | forward-data (DVOL, chains); instrument; deposits | no | Forward shadow: log DVOL and Deribit ATM IV daily with the bot's HAR forecast. Metric: realized (IV − RV) on signal days vs all days, after an assumed 2-5 % of premium as spread cost. Pass: mean edge > 0 with t > 2 after a pre-set number of independent 30-day windows. |
| instruments_venues-H8 | Yield on the core's quote cash at a USDT-quoted venue with a flexible-earn API: no USD↔USDC conversion, so the prior I(y) deduction disappears. Net of an expected counterparty loss and a depeg stress. | Binance Simple Earn API; Aavescan; Celsius/FTX/Mt. Gox; Moore and Christin; USDC 2023 (§3); gap study I(y) | P | other-venue | yes | V7ns plus interest on actual cash at y ∈ {1.5, 3, 4} %/yr × 0.9, minus expected loss (hazard {1, 2, 5} %/yr × LGD 50 %), plus a one-day −12 % mark on cash on a USDC-2023-like date. IS 2018-2025. Metric: net ΔCAGR. Pass: ≥ +0.5 pt/yr at y = 3 % and hazard 2 %. |
| instruments_venues-H9 | ADL and forced-close haircut: if much of the short's P&L comes on crash days, when venues ADL profitable shorts, S1 overstates a perp venue. | Oct 2025 ADL reports (§4) | P | none (robustness of S1) | yes | Bitstamp 5-minute bars: tag days with an intraday drop ≥ 8 % or with record liquidations as proxied by OI collapse (metrics cache, 2020-09+). Recompute S1 with the short force-closed at the crash-day low on those days, with no re-entry for 24 h. Metric: share of S1's gain lost. Pass (S1 robust): ≤ 25 % of S1's gain lost. |
| instruments_venues-H10 | Split-venue friction: CEX.IO spot core plus a perp short elsewhere, with collateral moved per episode (fee and 1-day delay) or parked permanently. | §4 inference; venue_execution.md withdrawal fee | P | other-venue | yes | Prior engine: per-episode transfers with a fee grid {1, 5, 24} USD and a 1-day delay, vs permanent parking of 50 % at the perp venue (core sized on the remaining 50 %), at 85/250/1,000 USD. Metric: ΔCAGR vs V7ns and vs single-venue H2. Pass (split viable): either mode keeps ≥ 60 % of S1's gain at 1,000 USD. Expected to fail at 85 USD. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| instruments_venues-R1 | Read every venue limit (minimum notional, lot step, leverage tiers, fee tier, borrow rate) from the venue's API at runtime and store it with each decision; never hardcode. Binance and Bybit say these change without notice. | system / execution | Binance exchangeInfo FAQ; Bybit v5 docs; Kraken fee-service deprecation (§1) |
| instruments_venues-R2 | Any short leg should live on the same venue and account as the core (spot + perp + flexible earn), or be funded by a fresh deposit made directly to the perp venue. Do not shuttle collateral from CEX.IO per episode. | architecture / venue | §4 inference; H10 |
| instruments_venues-R3 | Bot-enforced short-leg rules: isolated margin only, leverage ≤ 1x, liquidation-distance lock ≥ 50 % (margin.py has it), reduce-only exits, and automatic re-entry logic after an ADL or forced close, recorded as an incident. | safety / rules as bots | gap study §3.6; Oct 2025 ADL (§4) |
| instruments_venues-R4 | Per-venue exposure cap; API keys without withdrawal rights and with IP whitelists (refuse to start if a key can withdraw, where detectable); on a DEX, use an agent wallet that cannot withdraw; keep the master key off the trading PC. | safety / custody | Hyperliquid agent wallets; PoR limits (§5) |
| instruments_venues-R5 | A venue-health monitor bot: withdrawal status, API error and latency, spread blow-outs, stablecoin peg deviation > 1 %, funding or borrow spikes, ADL indicators, regulatory notices. It freezes new exposure and alerts the owner. | operations / safety | Bybit hack; USDC 2023; Oct 2025 (§3-5) |
| instruments_venues-R6 | Treat all earn or yield balances as unsecured loans: flexible only, never locked or dual investment, capped, and promotional APRs excluded from any model. Log the rates actually paid. | money rules / safety | Binance Earn terms; Dual Investment FAQ; Celsius/FTX/Mt. Gox (§2-3) |
| instruments_venues-R7 | Do not buy protective puts or write covered calls on the core at these account sizes. Revisit options only at ≥ ~1,000 USD, with 0.01 BTC linear contracts, after H5-H7 pass in forward shadow. | strategy governance | VRP papers; YBTC/BAGY live returns; Anchorage (§2) |
| instruments_venues-R8 | A jurisdiction gate before any new venue: the owner confirms residency eligibility, and the bot records the venue's legal status. General map: EU perps are CFDs (2:1 retail cap, KID); UK has no retail crypto derivatives; US is blocked from offshore perps and Hyperliquid's interface, so use CFTC venues or inverse ETFs; CEX.IO Margin has country restrictions. | process / compliance | ESMA 2026-02-24; FCA 2025; Hyperliquid terms; Coinbase CFM (§1) |
| instruments_venues-R9 | Start forward data collection on the owner's PC now (cheap, no trading): Deribit DVOL and linear-option chain snapshots, Binance and Kraken BTC borrow rates, CEX.IO margin rollover (when logged in), funding at Kraken, OKX and Hyperliquid, and venue minimums. This unlocks H4, H5 and H7. | data / learning | §1-2 gaps |
| instruments_venues-R10 | Keep V7ns as the real account's benchmark until the owner approves a venue. Add "V7-feasible@venue" benchmarks computed with real lot sizes (H1) and real borrow (H4), so "better than V7" is judged against what is actually reachable. | evaluation | gap study §5; H1 |
| instruments_venues-R11 | The shadow ledger for any short leg should simulate venue outages and ADL events (Oct 2025-like) and transfer delays, not only fees and funding. | reliability / research hygiene | Oct 2025 ADL; Bybit withdrawals surge (§4-5) |
| instruments_venues-R12 | Treat deposits as the main lever: about 200 USD unlocks Binance/Bybit perps; about 500-1,000 USD makes 0.01 BTC options and US nano perps possible. Present each option to the owner with the deposit it needs and the expected USD/yr from the gap study's S1/S2 figures. | owner decision support | §1, §2, §4 |
