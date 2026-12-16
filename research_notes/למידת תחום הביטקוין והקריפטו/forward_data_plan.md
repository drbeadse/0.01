# Forward data-collection plan: what to record now so that future research can test what cannot be tested today

Direction 6 of the charter addendum (`00_charter.md` §9). Written 2026-12-16.

**Method.** WebSearch was not used (the shared budget is exhausted). The note rests on four kinds of evidence:
- Direct probes of every allowed public endpoint on 2026-12-16 between about 11:40 and 11:55 UTC: Deribit, OKX, Kraken Futures, Hyperliquid, Bitstamp, CEX.IO, FRED, data.binance.vision and docs.deribit.com.
- A read of the bot's collector and recorder code (`BTC_Bot_Live/app/collector.py`, `BTC_Bot_Live/app/recorder.py`).
- Descriptive computations on local public data (`BTC_Bot_Live/data/research_cache/rv.csv`, Bitstamp daily close and daily realized variance).
- The earlier domain notes, cited by file name.

Scripts are in `/tmp/claude-0/s/396923183262/scratchpad/extra/forward_data_plan/code/`:
- `a_options_sizes.py`: option-snapshot analytics and response sizes.
- `b_power.py`: power and time-to-verdict.
- `c_storage.py`: storage budget.

Raw probe responses are in `.../forward_data_plan/dl/`. They are untrusted data, parsed only.

**Grades:** [E] out-of-sample or repeated; [P] partial, in-sample or single source/measurement; [N] tested and failed; [?] no evidence.
- "Measured" means one probe from this session on 2026-12-16. That is [P] for anything that can change, such as retention windows and limits.
- No trading-rule test was run. Every testable idea below is written as a pre-registrable hypothesis.

---

## Q1. Options: Deribit DVOL (backfillable), skew, term structure, put/call; Binance BVOL

### Takeaway
More option history is free than the earlier notes assumed:
- **DVOL** can be backfilled at **hourly** resolution from its first value on **2021-03-24**. Only the **1-minute** series is forward-only (the API keeps roughly the last 4.5-6 months).
- **Binance BVOL** continues to 2026-12-15. It was not discontinued in 2024.
- **Deribit serves trade-based daily and hourly candles for expired options back to at least 2021.** A noisy historical skew and term-structure reconstruction is therefore possible.

Still forward-only: the mark-IV chain itself (25-delta skew and term structure from marks), put/call open interest, OKX's put/call ratio (72 days kept) and the Deribit option trade tape (a few weeks kept).

The bot already stores one raw Deribit chain snapshot a day and daily DVOL. The cheap upgrades are:
- DVOL hourly backfill plus 1-minute forward pulls;
- a compact chain snapshot every 4 h, plus a 15-minute derived summary row;
- OKX's chain (it includes deltas) and put/call ratio as a second venue.

### Cited Findings
- **What the bot already collects** (code read):
  - `j_dvol` pulls DVOL at `resolution=86400` from 1616544000000 (2021-03-24).
  - `j_chain` writes one `get_book_summary_by_currency?currency=BTC&kind=option` snapshot per UTC day as gzip JSON, every 21,600 s, only if the day's file does not exist yet.
  - Grade [E] (code). — `BTC_Bot_Live/app/collector.py` (`j_dvol`, `j_chain`, job list)
- **DVOL resolutions and retention (measured)** — [Deribit get_volatility_index_data](https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1616544000000&end_timestamp=1616630400000&resolution=3600); [docs](https://docs.deribit.com/api-reference/market-data/public-get_volatility_index_data):
  - Daily candles start 2021-03-24 (first row [1616544000000, 84.8, 95.94, 80.52, 95.04]).
  - **Hourly** candles exist for 2021-03-24 and 2022-01-01 (25 rows per day).
  - **1-minute** candles: present for 2026-08-01, 2026-10-01, 2026-11-01, 2026-11-19, 2026-12-03, 2026-12-10 and 2026-12-15; absent for 2026-06-01 and 2024-01-01. Retention is therefore between about 4.5 and 6.5 months.
  - A 1-minute call returns at most 1,000 rows plus a `continuation` cursor.
  - The docs say to use "the REST method for backfilling DVOL history".
  - Grade [P] (one probe; retention can change).
- **Deribit documentation on options collection** [Deribit options data-collection best practices](https://docs.deribit.com/articles/options-data-collection-best-practices):
  - `public/get_book_summary_by_currency` with `kind=option` "returns mark price, IV, volume, and open interest for every option in one REST call. Use it for point-in-time reconciliation".
  - Greeks come only from `ticker` or the WebSocket channels.
  - Historical trade backfill is `public/get_last_trades_by_instrument_and_time` or `get_last_trades_by_instrument` (`start_seq`/`end_seq`), with "count ... capped at 1000 per call".
  - OHLC backfill is `public/get_tradingview_chart_data`.
  - Settlement history is `public/get_delivery_prices`.
  - Grade [E] (vendor docs).
- **Deribit rate limits** [Deribit rate limits](https://docs.deribit.com/articles/rate-limits):
  - Credit-based. The default non-matching-engine limit is 20 requests/s with a burst of 100.
  - `public/get_instruments` is limited to 1 request/s.
  - `public/ticker` and `get_order_book` share 1 request/s (burst 5).
  - Unauthorized requests are counted per IP.
  - So a full chain via `ticker` (1,018 instruments) would take about 17 minutes per sweep. The one-call book summary is the right tool.
- **One chain snapshot, 2026-12-16 about 11:41 UTC (measured, descriptive)** — [book summary](https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option); code `a_options_sizes.py`:
  - 1,018 BTC option instruments.
  - **Put/call OI ratio 0.815** (puts 218,657, calls 268,132 BTC); 24 h volume put/call 1.151.
  - **ATM mark IV by tenor:** 86.5 (0.8 d), 83.2 (1.8 d), 77.2 (8.8 d), 73.4 (15.8 d), 71.0 (43.8 d), 67.8 (71.8 d), 66.3 (99.8 d), 62.5 (190.8 d), 61.5 (281.8 d). The term structure is inverted.
  - **25-delta risk reversal (call − put IV):** −20.5 vol pts at 0.8 d, −20.3 at 8.8 d, −15.9 at 43.8 d, −16.5 at 99.8 d, −12.7 at 281.8 d.
  - Deltas were computed by me with Black-76 from mark IV, r = 0, nearest listed strike to ±0.25. This is an approximation.
  - **OKX cross-check:** OKX's own BS deltas give RR25 −15.77 for 29 Jan 2027, against Deribit −15.86.
  - Grade [P] (one snapshot).
- **OKX option endpoints (measured)** — [OKX opt-summary](https://www.okx.com/api/v5/public/opt-summary?instFamily=BTC-USD); [OKX put/call ratio](https://www.okx.com/api/v5/rubik/stat/option/open-interest-volume-ratio?ccy=BTC&period=1D); [OKX option OI/volume](https://www.okx.com/api/v5/rubik/stat/option/open-interest-volume?ccy=BTC&period=1D):
  - `opt-summary` returns 810 BTC options with `delta`, `deltaBS`, `gamma`, `vega`, `theta`, `markVol`, `bidVol`, `askVol` and `fwdPx`. Greeks come in one call.
  - The rubik put/call ratio returns **only 72 daily rows** (2026-10-06 to 2026-12-16), as [ts, OI ratio, volume ratio]; the latest row is 1.0468 / 0.7756.
  - Grade [P].
- **Deribit option trade tape (measured)** — [get_last_trades_by_currency_and_time](https://www.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency=BTC&kind=option&start_timestamp=1797292800000&end_timestamp=1797379200000&count=1000&include_old=true):
  - With `include_old=true`, 2026-12-15 returns trades with a per-trade `iv`, `index_price`, `direction` and `amount`. That day had 5,217 trades in 6 calls (1.86 MB raw JSON); traded put/call was 8,197/6,272 BTC = 1.307.
  - 2026-11-01, 2026-10-01, 2026-08-01, 2026-06-01 and 2024-01-01 return nothing, so the main host keeps only a few weeks. Without `include_old`, even 2026-12-15 returned nothing.
  - The per-instrument time endpoint also returned nothing for expired instruments (2022-2026).
  - Grade [P].
- **Expired-option candles ARE served (measured)**. This is new relative to `derivatives_positioning.md`, which called skew history forward-only. — [tradingview chart, BTC-25JUN21-40000-C](https://www.deribit.com/api/v2/public/get_tradingview_chart_data?instrument_name=BTC-25JUN21-40000-C&start_timestamp=1619827200000&end_timestamp=1624579200000&resolution=1D):
  - `get_tradingview_chart_data` returns status ok with daily OHLC and volume for expired instruments: BTC-29MAR24-70000-C (11 days in March 2024), BTC-30DEC22-20000-P (31 days) and BTC-25JUN21-40000-C (56 days, from May 2021).
  - Hourly works too (25 rows for 2024-03-01).
  - Days with zero volume repeat the previous close (stale prices).
  - `get_instruments?expired=true` lists only the 44 instruments that expired today, so historical names must be enumerated from strike grids.
  - `get_delivery_prices` holds 2,701 daily settlement records.
  - Grade [P] (four instruments).
- **Binance BVOL (measured)** — [data.binance.vision BVOLIndex](https://data.binance.vision/?prefix=data/option/daily/BVOLIndex/BTCBVOLUSDT/):
  - Daily files return HTTP 200 for 2024-11-05, 2024-11-06, 2025-06-01 and 2026-12-15. The 2026-12-15 zip is 490,214 bytes (1-second rows).
  - This contradicts `providers_availability.md` row 2a ("BVOLIndex: 2023-06-20 to 2024-11-05 ... no longer published") and agrees with `derivatives_positioning.md` (2023-06-20 to 2026-12-15).
  - Grade [P].
- **Binance option chain history is unusable.** EOHSummary covers 2023-05-18 to 2023-10-23 only. — `derivatives_positioning.md` §5 (verified there with HEAD requests)
- **Put/call OI cannot be reconstructed after the fact.** CryptoQuant's Deribit put/call history starts 2026-09-08 "because past open interest cannot be collected after the fact". The host is not reachable here; quoted from the earlier note. — `derivatives_positioning.md` §3, citing [CryptoQuant](https://cryptoquant.com/asset/btc/chart/derivatives/options-put-call-ratio-deribit)
- **Evidence for what option data could predict** (from the earlier note, verified there):
  - IV adds a little to HAR for realized vol.
  - Skew (25d RR) predicted next-day returns in-sample 2021-2025 (Neo 2026, SMU; t 3.73; Chow break p = 0.040 around January 2024).
  - No peer-reviewed test of put/call or term-structure inversion was found.
  - Grade [P]/[?]. — `derivatives_positioning.md` §3 and verification addendum; [SMU INK](https://ink.library.smu.edu.sg/etd_coll/887)
- **DVOL already passed a pre-registered test in the bot.** C11/E1: 7-day bands scaled by DVOL had about 5% better interval score in both halves, and the 1-day gain was about 2%, below the 3% gate. — `BTC_Bot_Live/app/dvolband.py` (docstring)

### Inferences
- **DVOL.** Switch the backfill to hourly (about 50,000 rows from 2021-03-24, about 1 MB gzip). Then pull 1-minute candles at least monthly. Retention is 4.5-6.5 months, so a monthly pull loses nothing. Weekly is safer.
  - Unlocks: the 1-day DVOL band, retested with an intraday DVOL value (H2 below); `derivatives_positioning-H4/H5/H11`; `crash_tail_model-H2`.
  - Testable now (backfill).
- **Mark-IV skew, term structure and put/call OI.** Change the daily raw snapshot to:
  - a **compact CSV every 4 h**: instrument, mark IV, bid, ask, OI, volume, underlying (about 17 KB gzip each);
  - a **derived row every 15 minutes**: ATM IV at fixed tenors 7/30/90 d interpolated, RR25 and BF25 at 7/30/90 d, put/call OI and 24 h volume ratios;
  - the current daily raw JSON, kept as the audit copy.
  
  Earliest tests are given in Q6.
- **The expired-candle backfill is the one route to a historical skew screen.** It is stale-price-biased: zero-volume days repeat closes, and wings trade rarely. It must first be validated against mark-IV snapshots over an overlap (H3).
  - If it validates, `derivatives_positioning-H13V` (RR → next-day return) and H9 can be **screened on 2021-2026 now** instead of waiting 2-9 years (Q6).
- **OKX opt-summary** is a cheap second venue with vendor greeks. It removes the Black-76 approximation and gives venue independence (H6 checks redundancy).
- **The OKX put/call ratio keeps 72 days.** A daily append costs nothing. If the collector stops for more than about 2 months, the gap is permanent.
- **Full option trade tape** (5,217 trades a day; about 150 MB a year as gzip JSON, less as compact CSV): useful only for informed-flow ideas (Alexander et al.). Low priority. Retention is a few weeks, so it can be started later without losing a long history.

### Gaps
- The exact 1-minute DVOL retention boundary (between 2026-06-01 and 2026-08-01) and the trade-tape boundary (between 2026-11-01 and 2026-12-15) were not narrowed further.
- Whether `history.deribit.com` (not an allowed host here) serves full option trade history was not checked.
- The strike-grid convention needed to enumerate expired instrument names was not verified. The share of strikes with a non-stale daily close is unknown.
- Deribit's terms for storing or redistributing market data (relevant if derived files are committed to the public repository) were not read.

---

## Q2. Flows and macro: spot ETF flows, stablecoin supply, FRED series; on-chain fallback for the empty Coin Metrics feed

### Takeaway
Three findings change the plan.
1. **ETF flows are not point-in-time today.** The collector overwrites `etf_flows.json`, and the first-seen scanner reads only `.csv` files.
2. **FRED's keyless `fredgraph.csv` ignores `vintage_date`.** Each pull is "today's vintage", so point-in-time macro needs ALFRED with a free API key on the PC.
3. **Some FRED series are now rolling windows.** ICE high-yield spreads keep 3 years and S&P 500 keeps 10 years. Forward recording is the only way to keep a longer history.

On-chain: the free Coin Metrics GitHub mirror is frozen at 2026-05-24, and the live community API's status cannot be checked from here. The fallback ladder is:
1. the bot's existing mempool.space and blockchain.info rows (hashrate, transactions, fees);
2. the Mayer multiple already used by V7 as the MVRV fallback;
3. optionally, a self-computed realized cap from a pruned Bitcoin Core node or a cloud batch job.

No free exchange-flow source was found.

### Cited Findings
- **ETF flows in the bot** (code read):
  - `j_etf` downloads `https://www.tftc.io/bitcoin-etf-flows/data.json` (credited "The Commoner Bitcoin ETF Tracker by TFTC (CC BY 4.0)") every 21,600 s and overwrites `data/collect/etf_flows.json`.
  - `seen_scan` iterates only over files ending in `.csv` in `data/collect`. **No first-print record of ETF flows exists.**
  - Grade [E] (code). — `BTC_Bot_Live/app/collector.py` (`j_etf`, `seen_scan`)
- **Why first print matters for flows.** Fabus et al. (FRL 2026) find no positive post-publication association between ETF flows and next-day returns once flows are aligned to the time they are first visible. The earlier note therefore rewrote the flow hypothesis as H12V with first-print timestamps. — `flows_macro_liquidity.md` verification addendum (H12V)
- **The first-seen scanner keeps a hash, not the value** (code read):
  - `seen_scan` writes `t_seen`, `key` and `sha` (a 16-hex hash of the row) to `_seen/<file>.jsonl`, plus `revised=True` when a row's hash changes.
  - It skips files over 8 MB and marks `metrics_daily.csv` as non-PIT.
  - So a revision can be **detected** but the **first-seen value cannot be recovered**.
  - Grade [E]. — `BTC_Bot_Live/app/collector.py` L28-63
- **FRED keyless CSV works, but not point-in-time (measured)** — [fredgraph M2SL](https://fred.stlouisfed.org/graph/fredgraph.csv?id=M2SL&cosd=2023-06-01&vintage_date=2024-03-01):
  - `fredgraph.csv?id=<series>&cosd=2015-01-01` returned HTTP 200 for 13 series.
  - A request without `cosd` timed out (HTTP/2 stream reset). The bot's collector requests without `cosd`; whether that also fails on the PC is unknown.
  - With `vintage_date=2024-03-01`, M2SL returned observations for 2024-02-01, 2024-03-01 and 2024-04-01. Those cannot exist in a 2024-03-01 vintage, and the values were identical to the current file. The parameter is ignored.
  - Grade [P].
- **ALFRED keeps vintages** via `realtime_start`/`realtime_end` and `vintagedates`, through the keyed API (`api.stlouisfed.org`; free key; not an allowed host here). — `providers_availability.md` row 35, citing [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)
- **Rolling-window licensing on FRED (measured)** — [FRED BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2); [FRED SP500](https://fred.stlouisfed.org/series/SP500):
  - The BAMLH0A0HYM2 page says: "Starting in April 2026, this series will only include 3 years of observations". The first row served from a 2015 request was 2023-12-18.
  - The SP500 page says FRED "will include 10 years of daily history for Standard & Poors and Dow Jones Averages series". The first row served was 2016-12-16.
  - Grade [E] (vendor statement plus measurement).
- **Latest FRED observation as of 2026-12-16 about 11:45 UTC (measured).** This sets the PIT availability lags:

  | Series | Latest observation |
  |---|---|
  | WALCL (weekly) | 2026-12-09 |
  | WTREGEN | 2026-12-09 |
  | M2SL (monthly) | 2026-10-01 |
  | RRPONTSYD | 2026-12-15 |
  | DFII10 | 2026-12-14 |
  | T10YIE | 2026-12-15 |
  | BAMLH0A0HYM2 | 2026-12-14 |
  | VIXCLS | 2026-12-14 |
  | SP500 | 2026-12-15 |
  | NASDAQCOM | 2026-12-15 |
  | DTWEXBGS | 2026-12-11 |
  | SOFR | 2026-12-14 |
  | CBBTCUSD (Coinbase BTC daily, from 2015-01-08 in the pull) | 2026-12-15 |

  Grade [P]. — [fredgraph.csv](https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2015-01-01)
- **The bot's FRED job** collects five series (DTWEXBGS, VIXCLS, DGS10, SP500, DTB3). It overwrites each file every 43,200 s. — `BTC_Bot_Live/app/collector.py` (`FRED`, `j_fred`)
- **Real-time data sets matter for forecasting evaluation.** This is the canonical source for vintage-aware evaluation in macro: Croushore and Stark, "A real-time data set for macroeconomists", Journal of Econometrics 2001 (title and DOI verified through OpenAlex; content not re-read here). — [doi:10.1016/s0304-4076(01)00072-0](https://doi.org/10.1016/s0304-4076(01)00072-0)
- **Stooq** returned no data from this session (HTTP 000, no proxy message). `providers_availability.md` reports that an API key has been required since about March 2026. FRED's SP500 and NASDAQCOM are the keyless substitutes for equities. — `providers_availability.md` row 37
- **Stablecoin supply.** DefiLlama (`stablecoins.llama.fi`) was proxy-blocked in the earlier session and is not on this session's list, so its endpoint and history are unverified. The flows note's H2 assumes it. — `providers_availability.md` row 33; `flows_macro_liquidity.md` H2
- **Coin Metrics:**
  - The GitHub mirror `coinmetrics/data` ends 2026-05-24 for every asset checked; `frozen/cm_btc.csv` is byte-identical to it. — `onchain_valuation.md` verification addendum; [coinmetrics/data README](https://raw.githubusercontent.com/coinmetrics/data/master/README.md)
  - `docs.coinmetrics.io/packages/coin-metrics-community-data` now redirects to `kb.talostrading.com`, which this session blocks (HTTP 403). The current community metric list could not be read.
  - The bot's `j_cm` asks the live community API for 13 metrics and records any it refuses. Its status page (`coinmetrics.refused`, `age_days`) on the PC is where the answer is.
  - Grade [E] (code); availability [?].
- **The bot's existing on-chain fallback** (code read):
  - `j_onchain_now` writes one row every 10 minutes from mempool.space (fees, mempool size, difficulty progress, 1-week hashrate) and blockchain.info `/stats` (hashrate, minutes between blocks, transactions in 24 h) to `onchain_now.csv`.
  - This covers HashRate and approximately TxCnt. It does not cover MVRV, active addresses or exchange flows.
  - Source: `BTC_Bot_Live/app/collector.py` (`j_onchain_now`)
- **V7 falls back to the Mayer ratio when MVRV is missing.** — `onchain_valuation.md` Q4 inferences ("MVRV, or the Mayer ratio as fallback")
- **Pruned Bitcoin Core node on a 4 GB PC** [bitcoin/bitcoin doc/reduce-memory.md](https://raw.githubusercontent.com/bitcoin/bitcoin/master/doc/reduce-memory.md):
  - `-dbcache` defaults to 1024 MiB, "or 450 if less than 4096 MiB system RAM is detected"; the minimum is 4. "A lower `-dbcache` makes initial sync time much longer."
  - `-maxmempool` defaults to 300 MB, minimum 5.
  - `-blocksonly` cuts mempool memory to 5 MB.
  - Grade [E] (project docs).
  - Disk and download size for initial sync were not verified in this session.
- **AWS public blockchain data** (block and transaction Parquet by day from 2009-01-03, no account needed) was measured reachable in the earlier session. A realized-cap batch job could run there instead of on the PC. — `providers_availability.md` row 27

### Inferences
- **ETF flows.** The fix is cheap and urgent. Every pull should append one row per (date, issuer) with `first_seen_at`, the value and the raw-response hash. Each later change is appended as a revision row.
  - Until this exists, flows H12V cannot be tested on first prints. Its clock has not started, even though the file has been collected "for information" for months.
- **Macro.** Two separate actions:
  1. Extend the keyless FRED list. Add WALCL, WTREGEN and RRPONTSYD for net liquidity, M2SL, DFII10, T10YIE, BAMLH0A0HYM2, NASDAQCOM, SOFR and CBBTCUSD (an independent daily BTC reference). Store every pull's changed rows with their first-seen times. This is the only way to keep more than 3 years of the HY spread or 10 years of SP500, and it gives a first-print record from now on.
  2. On the PC, with a free FRED API key, download ALFRED vintages once for WALCL, WTREGEN, RRPONTSYD and M2SL (2014+). Flows H4, H5 and H13V then become historical point-in-time tests, available now rather than in years.
- **Add `cosd=` (a start date) to the bot's FRED requests.** The no-`cosd` request failed from here. Whether that also happens on the PC is unknown; the collector status page will say.
- **Stablecoin supply.** Record DefiLlama daily totals if the PC can reach the host. Back-fill the history once and tag it non-PIT. The first-seen log starts the PIT clock.
- **On-chain fallback ladder** (cheapest first):
  1. Keep `onchain_now.csv` (hashrate and transaction proxy already recorded).
  2. Let the core keep its Mayer fallback and add a stale-data alarm on `cm_live.csv`.
  3. Check on the PC which CM metrics `j_cm` still gets. If MVRV is still served, keep it with first-seen values; if not, record blockchain.com chart values if they exist (unverified).
  4. Only if the owner wants it: a self-computed realized cap. Either a pruned node with `-dbcache=450`, `-blocksonly` and `-maxmempool=5`, which is slow to sync, or a cloud batch on the AWS Parquet data.
  5. Exchange flows have no free substitute. Drop the feature or keep reduced mode (`onchain_valuation-R4`).

### Gaps
- The live CM community API's current metric availability and DefiLlama's endpoint and history depth could not be checked from here (hosts blocked).
- Whether blockchain.com's chart API offers MVRV or realized cap was not verified.
- Pruned-node disk and bandwidth needs were not verified.
- TFTC's revision behaviour (do past daily flows change?) is unknown until a first-seen log exists.
- CFTC COT (weekly, free full history) is on `publicreporting.cftc.gov`, which is not allowed here. It is listed in the plan from `providers_availability.md` row 10, not re-verified.

---

## Q3. Sentiment and attention: Fear and Greed (point-in-time, not overwritten), Google Trends, Wikipedia views

### Takeaway
The bot already collects F&G, but it overwrites the file whole every 6 h. The first-seen scanner keeps only a hash per day, so if alternative.me revises a value the original is lost. The fix is a value-preserving append.

Wikipedia pageviews are the best attention series: free daily history since 2015-07, stable once published, so they can be back-tested on the PC now.

Google Trends is sampled and renormalized per request, and pytrends is archived. Only multi-draw forward snapshots are evaluable, and only after about 2 years.

All three are tiny (under 1 MB a year). None of them is direction evidence. Their only open uses are volatility and risk.

### Cited Findings
- **The bot's F&G job** pulls `api.alternative.me/fng/?limit=0&format=json` every 21,600 s and rewrites `fear_greed.csv` from the full history ("Saved whole each time"). — `BTC_Bot_Live/app/collector.py` (`j_fng`)
- **Coverage by `seen_scan`.** It covers `fear_greed.csv` (it is a CSV under 8 MB), but it stores only the hash of each day's row. So revisions are flagged (`revised=True`) but the first value is gone. Grade [E] (code). — `BTC_Bot_Live/app/collector.py` L31-63
- **alternative.me facts** (from the earlier notes; the host is not reachable here, not re-verified):
  - free, no key, attribution required, daily from about February 2018;
  - whether past values were ever revised could not be checked;
  - half of the index is price-derived.
  - Sources: `sentiment_attention_news.md` Q4 and gaps; `providers_availability.md` row 39
- **Wikimedia pageviews** (from the earlier note, not re-verified here because the host is not allowed):
  - per-article daily counts from 2015-07-01 with an `agent=user` filter;
  - an `automated` class was added in 2020, so counts before and after 2020 are not quite comparable;
  - published counts are not routinely revised.
  - Source: `sentiment_attention_news.md` Q4, citing [Wikitech AQS Pageviews](https://wikitech.wikimedia.org/wiki/Analytics/AQS/Pageviews)
- **Google Trends** returns samples, so repeated identical queries differ. Consistent series need averaging over several draws and chaining overlapping windows (Eichenauer et al., Economic Inquiry 2022, verified in the earlier addendum). pytrends was archived on 2025-04-17; the official API (alpha, July 2025) is application-based. — `sentiment_attention_news.md` Q4 and addendum; [doi:10.1111/ecin.13049](https://doi.org/10.1111/ecin.13049); [Google Search Central](https://developers.google.com/search/blog/2025/07/trends-api)
- **Evidence status of the uses:**
  - F&G for direction and sizing already failed (round 13). F&G two-sided for volatility is untested ([?]).
  - Wikipedia views as residual attention for RV is [P] (Kristoufek 2013 confirmed in-sample).
  - Attention in a linear HAR add-on did not help in Brauneis and Sahiner 2024 ([N] for linear HAR).
  - Source: `sentiment_attention_news.md` H3, H7, H8 and the addendum correction on Brauneis and Sahiner

### Inferences
- **F&G.** Append one row per vendor day: vendor timestamp, value, class, `first_seen_at`, raw hash, and a `revision_of` pointer if a later pull differs. Keep the whole-history file only as a convenience copy (`sentiment_attention_news-R1`).
  - Measuring revisions (H1 below) needs about 200 snapshot days for a ±3-point estimate (Q6).
  - The history before the log starts (2018 onward) can be used for screening only, tagged non-PIT.
- **Wikipedia.** Download once on the PC: en, de, ja, es, ru, fr and zh "Bitcoin" plus "Cryptocurrency", `agent=user`, 2015-07 onward. Then append daily. A weekly RV test needs no forward waiting (`sentiment_attention_news-H7`).
- **Google Trends.** Only if the official API grants access: a weekly 5-draw snapshot of "bitcoin", stored with draw IDs. Evaluation needs at least 2 years of snapshots (`sentiment_attention_news-H8`). Low priority.
- The other cheap feeds from the earlier note (GDELT timeline, CryptoPanic, Polymarket/Kalshi BTC markets, Apple chart rank) fit in the same append-only pattern at a few kilobytes a day. They are listed as P2 in Q5's table.

### Gaps
- Whether alternative.me revises past values is unknown and can only be measured forward (H1).
- The access status of the official Google Trends API, and the Wikimedia API's current limits, were not re-verified (hosts blocked).

---

## Q4. Venue data: CEX.IO book and trades (already recorded), Bitstamp and Binance references, funding on the small-minimum perp venues

### Takeaway
The recorder already covers the sub-minute venue data that cannot be fetched later:
- Bitstamp trades and top-100 book (WebSocket);
- Binance aggTrades and depth20 every second;
- CEX.IO book every 15 s and trades every 30 s;
- Binance forced liquidations.

Its one structural risk is its **retention policy**: when `data/record` passes 20 GB, it deletes whole oldest days. That throws away exactly the history that gives research its power.

Funding is the main gap. The collector archives Binance, Bybit, OKX and Deribit funding, but **not Kraken Futures or Hyperliquid**, the two fine-lot perp venues the short-leg note selected. Kraken keeps only about one year of history and OKX about three months. Deribit and Hyperliquid can be fully backfilled.

### Cited Findings
- **Recorder design** (code read):
  - Streams: Bitstamp (trades and top-100 book, fed by the engine's WebSocket); Binance (`btcusdt@aggTrade` and `btcusdt@depth20` every second); CEX.IO (book every 15 s, trades every 30 s, inside a 100-points-per-minute budget); liquidations (`wss://fstream.binance.com/ws/btcusdt@forceOrder`).
  - Files: one gzip per day and kind; every row carries the exchange time and the receive lag.
  - "Retention: when data/record is above the budget (config record_budget_gb, default 20), whole oldest days are deleted."
  - Source: `BTC_Bot_Live/app/recorder.py` docstring; `BTC_Bot_Live/config.example.json` (`record_budget_gb: 20`)
- **CEX.IO public endpoints (measured)** — [trade.cex.io get_order_book](https://trade.cex.io/api/spot/rest-public/get_order_book); [get_trade_history](https://trade.cex.io/api/spot/rest-public/get_trade_history):
  - `get_order_book` for BTC-USD returned 20 bid and 20 ask levels (1.1 KB).
  - `get_trade_history` with `pageSize` 1000 returned 1,000 trades spanning 2026-12-12 20:20 to 2026-12-16 11:41 UTC, about 275 trades a day. Some trade amounts are as small as 0.00000183 BTC.
  - Grade [P].
- **Bitstamp public endpoints (measured)** — [Bitstamp order_book](https://www.bitstamp.net/api/v2/order_book/btcusd/); [transactions](https://www.bitstamp.net/api/v2/transactions/btcusd/?time=hour):
  - The REST full book had 1,268 bids and 5,047 asks (165 KB raw, 41 KB gzip).
  - The last hour held 2,849 trades (290 KB raw); built into 1-second bars, that hour gives 1,295 rows and 19 KB gzip.
  - Grade [P].
- **Binance archives (measured HEAD content-length)** — [data.binance.vision](https://data.binance.vision/?prefix=data/). Daily sizes for 2026-12-14:
  - spot BTCUSDT aggTrades zip 19,976,385 B;
  - spot 1m klines 72,943 B;
  - USD-M bookDepth 561,268 B;
  - USD-M metrics 11,607 B;
  - BTCUSDC 1m klines 70,216 B.
  
  These are re-downloadable at any time, so they need no forward recording. Not archived (from the earlier notes): USD-M liquidations (only coin-margined `liquidationSnapshot`, 2023-06-25 to 2024-10-14) and USD-M `bookTicker` (ended 2024-03/04). — `derivatives_positioning.md` §5; `providers_availability.md` rows 2 and 2a
- **Funding history depth (measured):**
  - **Kraken Futures:** `historicalfundingrates?symbol=PF_XBTUSD` returned 8,903 hourly rows from 2025-12-10 09:00 to 2026-12-16 11:00 (about 1 year; 181 KB gzip per call). `tickers` gives the current fundingRate, fundingRatePrediction, openInterest (3,094.74 BTC), markPrice and vol24h. — [Kraken Futures funding](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD); [tickers](https://futures.kraken.com/derivatives/api/v3/tickers)
  - **Hyperliquid:** `fundingHistory` for BTC paginates 500 rows per call. It holds 30,978 hourly rows from 2023-05-12 00:00 to 2026-12-16 11:00 (62 calls). `metaAndAssetCtxs` gives funding, openInterest (45,658 BTC), premium, oraclePx, markPx and dayNtlVlm; BTC maxLeverage is 40, szDecimals 5. — [Hyperliquid info](https://api.hyperliquid.xyz/info) (POST)
  - **OKX:** `funding-rate-history` for BTC-USDT-SWAP paginates 100 rows per call. The oldest row reached was **2026-09-15 16:00**, about 3 months; `after=2024-01-01` returns 0 rows. — [OKX funding history](https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100)
  - **Deribit:** `get_funding_rate_history?instrument_name=BTC-PERPETUAL` returns 72 hourly rows for each 3-day window tested in 2020-01, 2021-01, 2022-01, 2023-01 and 2024-01 (fields interest_1h, interest_8h, index_price). Hourly history goes back to at least 2020-01-01; a 2019-01 window returned nothing. The bot's `j_deribit` starts only 360 days back on a fresh install. — [Deribit funding history](https://www.deribit.com/api/v2/public/get_funding_rate_history?instrument_name=BTC-PERPETUAL&start_timestamp=1577836800000&end_timestamp=1578096000000); `BTC_Bot_Live/app/collector.py` (`j_deribit`)
  - All grade [P].
- **The short-leg note already recommends archiving these** (Kraken PF, Hyperliquid, OKX and Deribit funding, plus Kraken liquidation volume and OKX lending rates). It notes that "Kraken's funding API keeps only about 1 year". — `short_leg_small_venue.md` R2
- **The venue-risk note recommends** a keyless CEX.IO venue monitor: hourly `get_processing_info`, daily `get_pairs_info`, ticker volume and the book. — `venue_counterparty_risk.md` R2

### Inferences
- **Funding.** Add a `j_kraken_funding` job (daily pull, append new hourly rows; must run at least every 11 months) and a `j_hl_funding` job (one-time backfill from 2023-05-12, then hourly). Extend `j_deribit`'s first backfill to 2020-01-01.
  - This turns `short_leg_small_venue-H1` from a model into a measured forward shadow, using the venue's own funding rather than Binance's.
  - With Hyperliquid's 3.5 years it allows a **historical** check that Binance funding is a fair proxy for the fine-lot venues (H7).
- **CEX.IO.** Already recorded. Add only the venue-health fields from `venue_counterparty_risk-R2` (withdrawal status, minimums, 24 h volume), hourly and tiny.
- **Bitstamp full-book REST snapshots** cost about 360 MB a year at hourly frequency and duplicate what the recorder's top-100 WebSocket book gives. Skip.
- **Recorder retention.** Instead of deleting whole oldest days at 20 GB:
  1. First write permanent **1-minute and daily aggregates** (OHLCV, buy/sell volume, depth percentiles, spread, imbalance, Roll, VPIN inputs, liquidation sums) to a small "forever" store.
  2. Only then delete raw 1-second days.
  
  The 1-second bars of the three streams are estimated at a few MB a day. The 0.46 MB a day measured for one hour of Bitstamp is a rough extrapolation, so 20 GB lasts years. The deletion policy matters for the long tail of research rather than near-term space.

### Gaps
- Actual daily file sizes in `data/record` on the PC are unknown here, and so is the PC's free disk.
- Binance's forceOrder stream semantics were not re-verified from Binance docs here (not an allowed host). If it pushes only the latest liquidation per interval, the recorded liquidations are a lower bound.
- Kraken's liquidation-volume endpoint and OKX lending-rate history depth were not probed.

---

## Q5. Storage budget, failure handling, and the simplest implementation inside the bot's existing collector

### Takeaway
Storage is not a constraint. Every new P0 and P1 stream below adds about **0.25-0.6 GB a year**. Even the expensive optional ones (full option tape, hourly Bitstamp books, all-ticker dumps) total about 1.2 GB a year, against the recorder's existing 20 GB budget.

The real work is **correctness**:
- a value-preserving first-seen log;
- coverage of JSON outputs;
- per-source staleness and schema alarms;
- not deleting raw data before it is aggregated;
- an off-machine backup of the unrecoverable files.

All of it fits the collector's existing `(name, function, period)` job loop and its per-source failure isolation.

### Cited Findings
- **The collector's architecture** (code read):
  - a daemon thread with a `jobs` list of (name, function, period) tuples;
  - each job runs in its own try/except; after a failure the job retries after `min(period, 300)` s;
  - per-source status with "ok/stale/failed" by age against 3 × period;
  - `seen_scan` runs after every successful job;
  - writes are atomic (`.tmp` then `os.replace`);
  - no keys, no order path.
  - Source: `BTC_Bot_Live/app/collector.py` (`__init__`, `run`, `snapshot`)
- **Measured response sizes**, compact formats built from the real responses — code `c_storage.py`:
  - Deribit chain as compact CSV: 60 KB raw, **16.9 KB gzip** (1,018 rows).
  - OKX chain with greeks: 95 KB raw, **26.3 KB gzip** (810 rows).
  - DVOL 1-minute: about 10.7 KB gzip a day.
  - Funding rows: under 4 KB a day for four venues.
  - OKX put/call: under 1 KB a day.
- **Look-ahead-freedom as a checkable property.** A 2026 paper formalizes look-ahead-freedom as temporal non-interference. It separates "a datum's availability from its reference time". On the value-independent fragment (windowing, resampling, joins, point-in-time and vintage reads) it gives a checker that is "sound and decidable in linear time". Grade [P] (preprint; abstract read). — [arXiv 2607.04958](https://arxiv.org/abs/2607.04958)
- **Rule bots already proposed** for availability-time enforcement and first-seen-only evaluation. — `flows_macro_liquidity.md` R2 (data-timing guard); `sentiment_attention_news.md` R2 (hygiene bot)

### Inferences
**Master table: streams, endpoints, cadence, storage and what each unlocks.** Priority: P0 = start now, history is being lost; P1 = start now, cheap; P2 = optional.
- "Bot today" = what `collector.py` and `recorder.py` do now.
- Storage is gzip per year at the proposed cadence (from the measured sizes).
- "Earliest test" refers to Q6.

| # | Stream | Exact free endpoint | Bot today | History available (measured) | Proposed cadence | Storage/yr | Unlocks | Earliest test | Priority |
|---|---|---|---|---|---|---|---|---|---|
| 1 | DVOL hourly + 1-minute | `www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&resolution=3600` (and `=60`) | daily only | hourly from 2021-03-24; 1-min about 4.5-6.5 months | backfill hourly once; pull 1-min weekly | about 5 MB | H2; derivatives H4/H5/H11; crash_tail H2 | now (backfill) | P0 (1-min is being lost) |
| 2 | Deribit chain compact + derived summary | `.../public/get_book_summary_by_currency?currency=BTC&kind=option` | raw JSON once a day | none (marks forward-only) | compact every 4 h; derived row every 15 min; raw daily | about 45-65 MB | derivatives H9/H13V; H3, H5, H6 | vol use: 4-11 months for a 5% gain; return IC: 2+ years | P0 |
| 3 | Deribit expired-option candles (backfill) | `.../public/get_tradingview_chart_data?instrument_name=<expired>&resolution=1D` | no | at least 2021 (four instruments checked) | one-off backfill | under 50 MB (estimate) | H3, then historical screens of derivatives H9/H13V | now, if names can be enumerated | P1 |
| 4 | OKX chain (greeks) + put/call ratio | `www.okx.com/api/v5/public/opt-summary?instFamily=BTC-USD`; `.../rubik/stat/option/open-interest-volume-ratio?ccy=BTC&period=1D` | no | put/call ratio 72 days | chain daily (or 4 h); put/call daily | 10-60 MB | H6 (venue redundancy); second RR source | 30 days for H6 | P1 (put/call ratio is being lost) |
| 5 | Binance BVOL | `data.binance.vision/data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-<date>.zip` | no | 2023-06-20 → 2026-12-15 | backfill, then daily; resample to 1 min | about 50 MB as 1-min CSV | derivatives H3/H4 | now | P1 |
| 6 | Deribit option trade tape | `.../public/get_last_trades_by_currency_and_time?currency=BTC&kind=option&include_old=true` | no | a few weeks | daily | about 50-150 MB | informed-flow ideas; traded put/call | 1+ year | P2 |
| 7 | Perp funding + OI: Kraken PF, Hyperliquid | `futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD`; POST `api.hyperliquid.xyz/info` `{"type":"fundingHistory",...}` and `metaAndAssetCtxs` | no | Kraken about 1 year; Hyperliquid from 2023-05-12 | Kraken daily; Hyperliquid hourly | about 1 MB | short_leg H1/H6; H4, H7 | now (Hyperliquid, Kraken 1 year) | P0 (Kraken rolls off) |
| 8 | Perp funding: Deribit full backfill; OKX | `.../get_funding_rate_history?instrument_name=BTC-PERPETUAL`; `www.okx.com/api/v5/public/funding-rate-history` | yes (Deribit from 360 days; OKX) | Deribit hourly at least 2020-01; OKX about 3 months | extend backfill; OKX at least monthly | under 1 MB | H4, H7 | now | P1 |
| 9 | ETF flows, first print | TFTC `www.tftc.io/bitcoin-etf-flows/data.json` (bot); Farside HTML as second source | overwrite, no PIT | issuer history since 2024-01 (non-PIT) | 6 h, append (date, issuer) rows on change | under 1 MB | flows H12V | from the fix date: 0.4-1.3 years (5% gain) | P0 (clock not started) |
| 10 | FRED, extended list | `fred.stlouisfed.org/graph/fredgraph.csv?id=<id>&cosd=<start>` | 5 series, overwrite | decades, except HY OAS (3 years) and SP500 (10 years) | 12 h; append changed rows with first_seen | about 8 MB | flows H6/H7/H8; HY and SP500 kept long | now (non-PIT screen) | P0 (rolling windows) |
| 11 | ALFRED vintages | `api.stlouisfed.org/fred/series/observations?...&realtime_start=...` (free key) | no | full vintages | once, then weekly | under 5 MB | flows H4/H5/H13V as PIT tests | now on the PC | P1 (needs key) |
| 12 | Stablecoin supply | DefiLlama `stablecoins.llama.fi` (unverified) | no | unverified | daily | under 1 MB | flows H2 | non-PIT screen now; PIT from the start | P1 |
| 13 | On-chain | mempool.space, blockchain.info `/stats` (bot); CM community API (bot); optional pruned node or AWS Parquet | yes (10 min, CM 12 h) | CM mirror frozen 2026-05-24 | keep; add first-seen values and stale alarm | under 10 MB | onchain H10/H3; core feed health | revision share: about 200 days | P1 |
| 14 | F&G append-only | `api.alternative.me/fng/?limit=0` | overwrite; hash-only first-seen | 2018 (non-PIT) | 6 h; append changed rows with value | under 1 MB | sentiment H3; H1 | revision share: about 200 days | P0 (values being lost) |
| 15 | Wikipedia pageviews | `wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Bitcoin/daily/<start>/<end>` (from the earlier note) | no | 2015-07 | backfill once, then daily | under 1 MB | sentiment H7 | now (on the PC) | P1 |
| 16 | Google Trends | official API (application) | no | non-PIT | weekly, 5 draws | under 1 MB | sentiment H8 | 2+ years | P2 |
| 17 | CFTC COT | `publicreporting.cftc.gov` (Socrata) | no | full | weekly | under 1 MB | derivatives H10 | now (on the PC) | P2 |
| 18 | Venue health (CEX.IO) | `trade.cex.io/api/spot/rest-public/` processing, pairs and ticker methods | partly | none | hourly | under 5 MB | venue_counterparty H1/H4/H5 | 90+ days | P1 |
| 19 | Recorder aggregates "forever store" | derived from `data/record` | no (deletes at 20 GB) | — | daily | about 50 MB | microstructure H1-H3 long samples | — | P0 (before the first deletion) |

**Failure handling** (fits the existing loop):
- **Staleness.** Already shown as 3 × period. Add an alert when a P0 stream is stale for more than 2 periods. Add a rolling "missing-day" count per stream.
- **Schema drift.** Hash the sorted key set of each parsed record. If it changes, keep the raw file, mark the parser "needs review", and continue writing raw.
- **Retention deadlines.** For each source, write the vendor's history window into the job (Kraken 1 year, OKX funding about 3 months, OKX put/call 72 days, DVOL 1-min about 5 months, trade tape a few weeks). Alarm when the time since the last successful pull exceeds 50% of the window. That is the latest point at which an outage still costs no data.
- **Clock.** Store `first_seen_at` from the bot's clock, and the server time when the response gives one. Deribit's `usOut` and OKX's `ts` give this for free. The recorder already does a clock check.
- **Disk and RAM.** Before each write, check free disk against a floor (for example 5 GB). Avoid re-reading growing files whole. Append-only CSVs plus a small index (last key) cost almost no RAM on the 4 GB PC.
- **Backup.** `data/collect` and the recorder's aggregates are the only irreplaceable data in the system (vendor history rolls off). Copy them off the machine weekly. The bot has a backup feature for result folders and 14 days of recordings; whether it includes `data/collect` was not checked.

**Simplest implementation** (about 100-150 lines in `collector.py`; no money path touched):
1. A helper `pit_append(name, key_fields, rows, raw_bytes, src_url)`:
   - writes `raw/<name>/<YYYY-MM-DD>/<HHMMSS>_<sha8>.gz` only when the raw sha differs from the last one;
   - appends to `pit/<name>.csv` every row whose key is new or whose value changed, with `first_seen_at`, `server_time`, `src`, `raw_sha`, `schema_v` and `revision_of`.
   - This replaces `seen_scan`'s hash-only log for new streams and fixes F&G, FRED, ETF and CM by routing their existing jobs through it.
2. New jobs in the same list:
   - `dvol_1m` (weekly) and `dvol_1h` (backfill, then daily);
   - `chain4h` (compact CSV) and `chain_sum` (15 min, derived);
   - `okx_opt` (daily) and `okx_pcr` (daily);
   - `kraken_fund` (daily) and `hl_fund` (hourly);
   - `fred_x` (extended list with `cosd`);
   - `stable` (daily);
   - `wiki` (daily);
   - `venue_health` (hourly).
3. A `retention_deadline` field per job, used by the alarm.
4. Recorder: before `retention()` deletes a day, call `aggregate_day()`. It writes 1-minute and daily rows to `record/_forever/`.
5. A "data clock" page row per stream: days collected, the first PIT day, and the days still needed for each hypothesis that uses the stream (from Q6). This extends the days-to-verdict table from V0.04.

### Gaps
- Actual sizes and contents of `data/collect` and `data/record` on the PC were not inspected here: the number of daily option snapshots, which CM metrics were refused, and how large `_seen` has grown. So the start date of each existing clock is unknown (R13).
- Whether the bot's backup covers `data/collect` was not checked.

---

## Q6. Power: how many months until a test is possible (from the objective)

### Takeaway
Rules of thumb from the bot's own data:
- **Volatility add-ons are fast to verdict.** A forward-only feature that improves the 1-day RV forecast (QLIKE) by 5% can be detected in about 4-11 months. 3% takes about 10-30 months; 2% takes about 2-6 years.
- **Tail flags are slow.** With roughly 5.5-7 independent "7-day −10%" episodes a year, a flag that doubles crash risk needs about 85 episodes, which is 12-15 years. Only a tripling (33 episodes, about 5-6 years) is within reach.
- **Direction is hopeless** for forward-only data: an IC of 0.05 needs about 8.6 years of daily data.

So forward collection should be ranked by **volatility, risk and data-quality uses**, and by whether **backfill** shortens the clock. Direction uses are not a reason to collect.

### Cited Findings
- **Noise scale of a QLIKE loss differential** — code `b_power.py`, `BTC_Bot_Live/data/research_cache/rv.csv`. Grade [P] (descriptive; template-specific).
  - Setup: daily HAR on Bitstamp daily RV, refit monthly on an expanding window, out of sample 2017-01-01 to 2026-12-08 (3,629 days). Mean QLIKE of HAR = 0.0545.
  - Three generic add-on templates, used only to measure noise (no hypothesis tested): leverage term, squared return, absolute return.
  - The Newey-West sd of the daily loss differential divided by mean QLIKE (κ) was **0.260, 0.269 and 0.455**.
  - Days for a Diebold-Mariano t = 2 are N = (2κ/g)², where g is the relative QLIKE gain:

    | Relative QLIKE gain g | Days needed |
    |---|---|
    | 1% | 2,695-8,265 |
    | 2% | 674-2,066 |
    | 3% | 299-918 |
    | 5% | 108-331 |
    | 10% | 27-83 |

  - For series that exist only on US business days, multiply calendar time by about 1.45.
  - For the 7-day horizon with overlapping targets κ came out at 0.07-0.17, which looks too optimistic. HAC errors on overlapping windows understate uncertainty; the flows note cites a test size of 0.33 at nominal 0.05 on BTC cycle data. Use non-overlapping weekly windows instead (52 a year).
- **Independent tail episodes per year** (Bitstamp closes; an episode starts on an event day with no event day in the previous horizon window) — code `b_power.py`. Grade [P]:

  | Event | 2014 → | 2022 → | after 2024-01-11 |
  |---|---|---|---|
  | 7-day min < −10% | 91 in 12.9 y (7.0/y) | 31 (6.3/y) | 16 in 2.9 y (5.5/y) |
  | 14-day min < −15% | 4.3/y | 3.4/y | 2.8/y |
  | 30-day min < −20% | 2.6/y | 2.2/y | 2.4/y |
  | 1-day < −7% | 8.0/y | 3.6/y | 2.4/y |

- **Episodes needed** for a conditional binomial rate-ratio test (80% power, two-sided 5%):

  | Flag on share of time | Rate ratio 1.5 | Rate ratio 2 | Rate ratio 3 |
  |---|---|---|---|
  | 10% | not reached by 400 | 140 | 49 |
  | 20% | 267 | 85 | 33 |
  | 30% | 219 | 72 | 28 |

  This is consistent with `crash_tail_model-R5` (power 0.35-0.44 for ΔAUC 0.05 at 33-43 events). — code `b_power.py`; `crash_tail_model.md` R5
- **Return IC** (normal approximation): IC 0.03 needs 8,711 independent observations; 0.05 needs 3,136; 0.10 needs 784. That is 23.9, 8.6 and 2.1 years daily, or 60 years weekly at IC 0.05. — code `b_power.py`
- **Revision-share estimation:** about 203 snapshot days give ±3 points (95%) on a 5% share; about 456 days give ±2 points. — code `b_power.py`
- **Small-sample corrections for DM tests** (Harvey, Leybourne and Newbold 1997) and **QLIKE's robustness to noisy volatility proxies** (Patton 2011) are the standard references for this protocol. Titles and DOIs were verified through OpenAlex; their content was not re-read in this session. — [doi:10.1016/s0169-2070(96)00719-4](https://doi.org/10.1016/s0169-2070(96)00719-4); [doi:10.1016/j.jeconom.2010.03.034](https://doi.org/10.1016/j.jeconom.2010.03.034)

### Inferences
**Time to a first possible test, by stream and use.** Counted from the day correct PIT recording starts; "now" means backfill exists.

| Stream | Volatility add-on (5% / 3% gain) | Tail flag (rate ratio 3, 20% on) | Return IC 0.10 | Data-quality check |
|---|---|---|---|---|
| DVOL hourly/daily, BVOL | now | now (history 2021+ or 2023+, but too few episodes: BVOL era about 17) | now | — |
| DVOL 1-minute | 4-11 / 10-30 months | 5-6 years | 2.1 years | — |
| Deribit/OKX chain (skew, term, put/call) | 4-11 / 10-30 months; now if H3 passes | 5-6 years, or now (2021+) if H3 passes | 2.1 years, or now if H3 passes | H6 at 30 days |
| Funding (Hyperliquid, Deribit, Kraken) | now (2023-05+) | partial | — | H7 now |
| ETF first print | 0.4-1.3 / 1.2-3.6 years (business days) | 5-6 years (episodes are calendar events) | 3 years | revision share at about 200 days |
| FRED + ALFRED | now (vintages on the PC) | now | now | — |
| F&G, CM, TFTC revisions | — | — | — | about 7 months |
| Wikipedia (weekly) | now on the PC | — | — | — |
| Google Trends snapshots | 2+ years | — | — | draw stability at 8 weeks |

- **Collection priorities follow.** Rank streams by (history at risk) × (fast-verdict use), not by how interesting the signal sounds. P0:
  - DVOL 1-minute, Kraken funding, OKX put/call ratio (all rolling off);
  - ETF/F&G/FRED first prints (clocks not started);
  - the chain snapshot upgrade;
  - recorder aggregates before deletion.
- **Every forward-data PREREG should state a decision date** computed from these formulas, using κ estimated on the first 90 days of the forward record or on the closest historical proxy. A test should not be "looked at" before that date, except in a pre-declared sequential design. The bot's L4 e-value and futility rules are the existing tool for that.

### Gaps
- κ is template-specific. A feature whose forecasts differ more from HAR's will have a larger loss-differential variance. The ranges above are a guide, not a guarantee.
- The rate-ratio calculation treats episodes as independent Poisson events. Clustering across regimes would lengthen the required time further.

---

## Candidate hypotheses

All are pre-registrable; none was run here. Families:
- **data-quality:** H1, H3, H6, H8;
- **volatility:** H2, H4, H9;
- **tail:** H5;
- **model-validation:** H7.

Each counts toward the experiment counter. The volatility tests share the HAR benchmark and the QLIKE metric. The direction family is not reopened.

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| forward_data_plan-H1 | **Revisions are material in the feeds the bot overwrites.** FRED daily/weekly/monthly, TFTC ETF flows, alternative.me F&G and Coin Metrics flows change after first publication often enough that evaluations must use first-seen values. | Croushore and Stark 2001 (real-time data); `onchain_valuation-H10`; `seen_scan` code (hash-only); Farside revision note in `providers_availability.md` | P (macro) / ? (crypto feeds) | forward data: the value-preserving first-seen log (R1); ALFRED key for the macro part | no (macro part: yes on the PC via ALFRED) | **Data:** pit logs from the fix date; ALFRED vintages 2014+. **Metric:** share of (series, date) keys whose value changes by > 1% relative after first seen (F&G: > 1 index point), with a 95% CI. **Benchmark:** 2% share. **Pass ("revised"):** share > 5% with CI lower bound > 2% after ≥ 203 snapshot days (macro: on vintages). **Consequence:** that feed is evaluable only on first-seen values; no trading change. |
| forward_data_plan-H2 | **Intraday DVOL timing.** DVOL from the last full hour before the core's daily decision, instead of the previous day's close as in `dvolband`, improves the 1-day RV forecast and the 1-day DVOL band. That band failed C11's 3% gate at about 2%. | `dvolband.py` C11 result; FRL 2026 hourly-options paper (numbers unverified); measured hourly DVOL from 2021-03-24 | P | none (Deribit public API, reachable here and on the PC) | yes | **Data:** hourly DVOL 2021-03-24 → 2026-12; Bitstamp 5-min RV. **Metric:** QLIKE of 1-day RV; interval score of the 1-day band. **Benchmark:** HAR + daily DVOL (the C11 V1 spec). **Pass:** QLIKE gain ≥ 3% with HLN-corrected DM t ≥ 2 in both 2021-03 → 2023-12 and 2024-01 → 2026-12, and interval-score gain ≥ 3% (C11's gate). One trial in the volatility family. |
| forward_data_plan-H3 | **Historical skew backfill is valid.** RR25 and the ATM term slope reconstructed from Deribit expired-option daily candles (Black-76 IV from close × index at the candle date) track the mark-IV values from chain snapshots. If so, skew hypotheses can be screened on 2021-2026 now. | Measured: `get_tradingview_chart_data` serves expired options to at least 2021; Deribit options best-practices article; stale-price caveat (zero-volume days repeat closes) | ? | one-off backfill with instrument-name enumeration; overlap with the bot's daily chain snapshots on the PC (or 60+ days of new 4-hourly snapshots) | partly (reconstruction yes; validation needs the overlap) | **Data:** reconstructed series vs snapshot-derived RR25 (30-day tenor) and ATM 7d-90d slope on overlap days. **Metric:** Spearman ρ and mean abs error (vol points). **Benchmark:** a naive "yesterday's snapshot value" for scale. **Pass:** ρ ≥ 0.8 and MAE ≤ 3 vol pts for RR25 and ≤ 2 for the slope. Fail → `derivatives_positioning-H9/H13V` stay forward-only (2+ years). Data-quality family; no outcome data used. |
| forward_data_plan-H4 | **Cross-venue funding dispersion as a stress input.** The cross-venue range of annualized funding (Binance, Bybit, Deribit, Hyperliquid; plus Kraken and OKX where available) adds to HAR for next-day RV. This is a volatility use only; funding as a core direction filter is already [N]. | He, Manela, Ross and von Wachter (perp-spot deviations, 80% compression after 2022, in `derivatives_positioning.md`); charter §3 (funding filter failed) | ? | none for the 4-venue version (Binance cached; Bybit on the PC; Deribit and Hyperliquid reachable here) | yes | **Data:** daily max-min of 8h-equivalent funding across venues, lagged one day, 2023-06 → 2026-12; Bitstamp 5-min RV. **Metric:** QLIKE 1-day. **Benchmark:** HAR. **Pass:** gain ≥ 3% with DM t ≥ 2 in both halves (2023-06 → 2025-02, 2025-03 → 2026-12). One trial; reported in the derivatives and volatility families. |
| forward_data_plan-H5 | **Option-implied tail probability.** The risk-neutral P(7-day return < −10%) from the chain (nearest about 7-day expiry; Breeden-Litzenberger on mark IV), scaled once by a constant fitted on the first year, is better calibrated for the F7 event than HAR-lognormal. | Almeida et al. (risk premia vary by vol regime, verified in `derivatives_positioning.md`); `crash_tail_model-R1/R4/R5` | ? | forward data (chain snapshots), or the 2021+ backfill if H3 passes | no | **Data:** daily P from the 4-hourly chain at the decision time; F7 events on Bitstamp closes. **Metric:** log score (primary), Brier and reliability slope. **Benchmark:** HAR-lognormal and the base rate. **Pass:** log-score gain with HAC DM t ≥ 2 and reliability slope in [0.7, 1.3]. **Power gate:** run only with ≥ 30 independent F7 episodes (about 4.5-5.5 years forward; now if H3 passes). |
| forward_data_plan-H6 | **One option venue is enough.** RR25 (30-day) and ATM IV from OKX opt-summary (vendor BS deltas) agree with Deribit chain values (own Black-76 deltas). If so, OKX can be dropped or kept only as failover. | Measured single snapshot: 29 Jan 2027 RR25 −15.77 (OKX) vs −15.86 (Deribit) | P (one snapshot) | forward data (both chains, same timestamps) | no | **Data:** 4-hourly paired snapshots for 30 days. **Metric:** correlation and mean abs difference of RR25 and ATM IV. **Pass ("redundant"):** ρ ≥ 0.9 and mean abs difference ≤ 1.5 vol pts (RR25) and ≤ 1 (ATM IV). Data-quality family. |
| forward_data_plan-H7 | **Binance funding is a fair proxy for the fine-lot venues.** The annualized funding difference between Hyperliquid (and Kraken PF on its 1-year window) and Binance BTCUSDT is small and stable, so short-leg results built on Binance funding transfer. | `short_leg_small_venue-R1/H1`; measured: Hyperliquid hourly from 2023-05-12, Kraken 1 year | ? | none (Hyperliquid and Kraken reachable here; Binance cached) | yes | **Data:** hourly funding aggregated to 8 h and daily, overlap windows. **Metric:** mean and 95th-percentile difference in annualized carry; correlation of daily funding; the short leg's modelled funding P&L under each series. **Pass ("transfers"):** mean difference ≤ 1 pt/yr, daily ρ ≥ 0.7, and short-leg funding P&L within ±10% of the Binance-based figure. Otherwise rerun the short-leg models on the venue's own funding. Model-validation family. |
| forward_data_plan-H8 | **Collector reliability target.** With the new staleness, schema and retention-deadline alarms, every P0 stream reaches ≥ 99% day coverage and loses no vendor-window data over 90 days. | SLO and error-budget practice in `rule_enforcement_reliability.md` Q6; collector code (status by 3 × period) | ? | forward (the PC) | no | **Data:** per-stream status logs for 90 days. **Metric:** share of expected days present; number of irrecoverable gaps (a gap older than the vendor window). **Pass:** ≥ 99% coverage and 0 irrecoverable gaps per P0 stream. Otherwise fix before any research relies on the stream. Ops family (not a research trial). |
| forward_data_plan-H9 | **Aggregates are enough.** Daily microstructure features computed from the permanent 1-minute aggregates keep the predictive content of those from 1-second data for next-day RV. If so, raw 1-second days can be deleted after aggregation without research loss. | `microstructure_orderflow-H1`; recorder retention policy | ? | recorder data on the PC (≥ 180 days with both raw and aggregates) | no | **Data:** HAR + features(1 s) vs HAR + features(1 min), same days. **Metric:** QLIKE 1-day. **Pass ("aggregates suffice"):** absolute QLIKE difference ≤ 0.5% with DM \|t\| < 1 (equivalence margin fixed in advance). Fail → keep raw longer (raise the budget) for the streams that matter. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| forward_data_plan-R1 | **Fix the point-in-time core of the collector.** Add a `pit_append` helper that keeps the **value** (not only a hash) on first sight and on every revision, with `first_seen_at`, server time, source URL, raw sha and schema version. Archive raw responses, deduplicated by sha. Route the F&G, FRED, ETF (`etf_flows.json` is not covered today) and CM jobs through it. Re-downloaded histories are tagged non-PIT. | data / PIT / rule enforcement | Nothing beyond approving the V0.11 release (no money path) |
| forward_data_plan-R2 | **Start the streams whose vendor history is rolling off (P0):** DVOL 1-minute (weekly pull; keeps about 4.5-6.5 months), Kraken PF funding (keeps about 1 year), OKX funding (about 3 months; the bot already pulls it, so keep the job alive) and the OKX option put/call ratio (72 days). | data | Keep the PC collector running; nothing else |
| forward_data_plan-R3 | **Backfill what is free now:** DVOL hourly from 2021-03-24; Hyperliquid funding from 2023-05-12; Deribit hourly funding from 2020-01-01 (the bot starts at −360 days); Binance BVOL 2023-06-20 → (still published; correct `providers_availability.md` row 2a). These are runnable from this cloud session too. | data | Decide whether derived public-market files may be committed to the public repository; vendor terms not yet read |
| forward_data_plan-R4 | **Upgrade the option collection:** compact Deribit chain CSV every 4 h (about 37 MB/yr), a derived 15-minute row (ATM IV 7/30/90 d, RR25 and BF25, put/call OI and volume), the daily raw JSON kept as audit, plus OKX opt-summary daily (vendor greeks) as a second venue until H6 decides. | data | Nothing |
| forward_data_plan-R5 | **Try the historical skew backfill (H3)** from Deribit expired-option candles before waiting years for forward skew data. If it validates, screen `derivatives_positioning-H9/H13V` on 2021-2026 under the existing Holm family. | research / data | Nothing |
| forward_data_plan-R6 | **Macro:** extend the keyless FRED list (WALCL, WTREGEN, RRPONTSYD, M2SL, DFII10, T10YIE, BAMLH0A0HYM2, NASDAQCOM, SOFR, CBBTCUSD) with `cosd=` and first-seen append. HY spreads (3-year window) and SP500 (10-year window) are kept only by recording forward. For PIT macro tests (flows H4/H5/H13V), pull ALFRED vintages on the PC. | data | Obtain a free FRED API key and store it in the bot's secrets (never in the repository) |
| forward_data_plan-R7 | **On-chain fallback ladder:** keep `onchain_now.csv`; add a stale alarm on `cm_live.csv` with the core's Mayer fallback; check which CM metrics `j_cm` still receives; record MVRV with first-seen values if still served. A self-computed realized cap (pruned node with `-dbcache=450 -blocksonly -maxmempool=5`, or an AWS Parquet cloud batch) only on request. Exchange flows: no free substitute, so keep reduced mode. | data / self-repair | Only if a node is wanted: approve disk, bandwidth and a long first sync on the PC |
| forward_data_plan-R8 | **Recorder retention:** write permanent 1-minute and daily aggregates (OHLCV, buy/sell, spread, depth bands, imbalance, Roll/VPIN inputs, liquidation sums) **before** the 20 GB rule deletes any raw day. Add a free-disk floor. | data / reliability | Tell the bot the disk size (or accept the default floor) |
| forward_data_plan-R9 | **Failure handling as code:** staleness alarm at 2 periods for P0 streams; schema-hash drift detection (keep raw, flag the parser); a `retention_deadline` per source with an alarm at 50% of the vendor window; server-time capture; per-stream missing-day counter. Verify with H8 over 90 days. | reliability / rule enforcement | Nothing |
| forward_data_plan-R10 | **Weekly off-machine backup** of `data/collect`, `pit/`, `raw/` and the recorder's aggregates. This is the only irreplaceable data in the system. | reliability / safety | Choose a backup destination (external drive or cloud folder) |
| forward_data_plan-R11 | **Power gate and data clocks:** every forward-data PREREG states its expected effect, its κ and the decision date from Q6's formulas. The control page shows days collected, the first PIT day and days still needed per hypothesis (extends the V0.04 days-to-verdict table). Tail-flag ideas on forward-only data are parked unless a rate ratio ≥ 3 is plausible. Forward data is never collected for direction use. | research hygiene / continuous learning | Nothing |
| forward_data_plan-R12 | **Do not record what is archived or low-value.** data.binance.vision already archives klines, aggTrades, bookDepth and metrics. Skip hourly Bitstamp full books (about 360 MB/yr, duplicates the recorder), full exchange ticker dumps and the full option trade tape until a pre-registered hypothesis needs them. | data / cost | Nothing |
| forward_data_plan-R13 | **PC inventory check** (counts only, no account data): number of daily option snapshot files and the first date; CM `refused` list and `age_days`; F&G, ETF and FRED file dates; `_seen` sizes; `data/record` size per day. This fixes the true start date of each clock and whether any history already exists. | data / process | Run a read-only script on the PC and share the counts |
| forward_data_plan-R14 | **Wikipedia pageviews and stablecoin supply on the PC:** one-time backfill (Wikipedia 2015-07+, multi-language, `agent=user`; DefiLlama stablecoin totals if reachable, tagged non-PIT), then a daily first-seen append. Google Trends only as weekly 5-draw snapshots if the official API grants access. | data | Nothing (Google Trends: apply for API access, optional) |
