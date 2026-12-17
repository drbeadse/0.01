# The data sources the BTC_Bot_Live bot already uses or records, and what its own pre-registered tests found (code audit, V0.05, 2026-12-12)

Scope and method: a read-only audit of `/home/user/0.01/BTC_Bot_Live` (code in `app/`, `frozen/`, research folders, `README.txt`, `KNOWN_LIMITS.txt`, `CHECKLIST.txt`, `config.example.json`). No web search was used. Every "Source" link below is a file in that repository; line numbers are given where useful ("~" = approximate). Nothing under `state/`, `secrets/` or `config.json` was read. The only data folder touched was the public market-data store `data/hist/btc.sqlite`, opened read-only to get its date spans. Context: the account trades BTC spot on CEX.IO. The measured fees are maker 0% (checked against the balance) and taker 0.25% (declared, not yet measured) ([research_V0.03/PREREG.md](/home/user/0.01/BTC_Bot_Live/research_V0.03/PREREG.md)). The benchmark is V7, the frozen trend core plus range buy.

## 1. Which data sources does the bot fetch or record? (host, history, freshness)

### Takeaway
The bot uses far more data than "price only". It records about 30 distinct feeds from roughly 20 public hosts: Bitstamp and CEX.IO prices; Binance, Bybit, OKX and Deribit derivatives; Deribit implied volatility (DVOL) and option snapshots; Coin Metrics on-chain data; mempool.space; Fear & Greed; FRED macro; ETF flows; the FOMC/CPI calendar; RSS news; 15 coin perpetuals; ETH; and its own second-by-second trade and order-book recordings. Only a few of them reach decisions: Bitstamp minutes, Coin Metrics on-chain data inside V7's frozen core, Binance funding as a gate, and the CEX.IO book and fills through the cost model.

### Cited Findings
**Price and execution venues**
- **Bitstamp BTC/USD minutes (the main price series).**
  - Hosts: the GitHub dataset `ff137/bitstamp-btcusd-minute-data` (a one-time ~150 MB download: `btcusd_bitstamp_1min_2012-2025.csv.gz` plus `..._latest.csv`); `www.bitstamp.net/api/v2/ohlc/btcusd/` (REST, for backfill and repair); `wss://ws.bitstamp.net` (live trades and the top-100 book) — [app/engine.py L44-45, L205-214](/home/user/0.01/BTC_Bot_Live/app/engine.py), [app/recorder.py L8](/home/user/0.01/BTC_Bot_Live/app/recorder.py).
  - Store: `data/hist/btc.sqlite` holds every minute, flagged as traded / volume-0 / repaired / live-recorded, with a SHA-256 per day, and 27 derived time frames — [app/histstore.py L1-25](/home/user/0.01/BTC_Bot_Live/app/histstore.py).
  - In this build copy it spans 2011-08-18 to 2026-12-09 (5,593 days). This is the "8,052,007 Bitstamp minutes" every study uses — read-only sqlite query of `m1day`; [research_9.9.24/RESULTS.md L4](/home/user/0.01/BTC_Bot_Live/research_9.9.24/RESULTS.md).
- **Daily closes before the minutes begin.** Coin Metrics closes from `frozen/cm_btc.csv`, held in `ext_d1`: 2010-07-18 to 2011-08-17 (396 days) — sqlite query; [app/histstore.py L341-342](/home/user/0.01/BTC_Bot_Live/app/histstore.py).
- **Binance spot BTCUSDT 1-minute candles**, from `data.binance.vision` monthly zips checked against their SHA-256.
  - Kept beside the main series as `alt_day/binance`, never mixed in: 2017-08-17 to 2026-11-30 here — [app/histfetch.py L9-11, L26-27](/home/user/0.01/BTC_Bot_Live/app/histfetch.py); sqlite query.
  - The collector also keeps a rolling ~13 months (395-400 days) with the taker-buy volume (`vision_klines_1m.csv.gz`), refreshed every 12 h — [app/collector.py L179-206](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **CEX.IO, the venue the money is on.**
  - Public REST `trade.cex.io/api/spot/rest-public` serves 1-minute best-bid and best-ask candles (`get_candles`). The collector pulls them every 30 min, forward and then backward until the exchange returns nothing, and logs the depth found and the 7-day median spread — [app/collector.py L235-270](/home/user/0.01/BTC_Bot_Live/app/collector.py), [app/histfetch.py L12-13, L28](/home/user/0.01/BTC_Bot_Live/app/histfetch.py).
  - The store here holds `cex_bid`/`cex_ask` from 2024-09-30 to 2026-12-09 (801 days). The user's backup held "6.4 million minutes" of CEX.IO minutes, tested from 2018 to 2025-12-04 — sqlite query; [KNOWN_LIMITS.txt L202](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Private, margin and legacy endpoints: `trade.cex.io/api/spot/rest`, `.../margin/rest`, `cex.io/api` (orders, balances, fees) — [app/cexapi.py L16-20](/home/user/0.01/BTC_Bot_Live/app/cexapi.py).
- **ETH/USD 5-minute candles** from `www.bitstamp.net/api/v2/ohlc/ethusd/`, from 2017-08-18, fetched weekly to replay V7's rules on ETH — [app/eth.py L1-13](/home/user/0.01/BTC_Bot_Live/app/eth.py).

**Derivatives positioning** (collector jobs and their periods: [app/collector.py L34-38](/home/user/0.01/BTC_Bot_Live/app/collector.py))
- **Binance USD-M (`fapi.binance.com`).**
  - premiumIndex (mark price, current funding) and open interest every 60 s, giving `oi_1min.csv` and a 1-hour OI % change.
  - Funding history from 2019-09-01 (`funding_binance.csv`), hourly.
  - `openInterestHist` 5-minute rows, hourly, last 500 per call, so it accumulates forward — [app/collector.py L65-83, L132-136](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Binance daily metrics (`data.binance.vision .../futures/um/daily/metrics`).** Open interest (BTC and USD), the top traders' long/short position ratio (`top`), the taker buy/sell volume ratio (`taker`) and, from V0.05, the all-accounts long/short ratio (`crowd`). Kept as `metrics_daily.csv`, backfilled from 2021-12-01, with a 2-day lag; 150 days per run, every 6 h — [app/collector.py L162-177](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Bybit (`api.bybit.com`)**: funding from 2020-04-01 (hourly) and OI every 5 min. **OKX (`www.okx.com`)**: funding history and OI every 5 min. **Deribit (`www.deribit.com`)**: perpetual funding (360 days at first run) every 15 min — [app/collector.py L85-130](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Binance forced liquidations**, BTCUSDT, over `wss://fstream.binance.com/ws/btcusdt@forceOrder`. Recorded to `data/record/liq/` (t_ms, side, price, qty, usd); forward only — [app/recorder.py L1-20](/home/user/0.01/BTC_Bot_Live/app/recorder.py).
- **Paper carry**: a spot long against a short perpetual, computed from the Binance funding history every 10 min — [app/collector.py L217-226](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **15 coin perpetuals** (BTC, ETH, SOL, BNB, XRP, DOGE, ADA, AVAX, LINK, LTC, DOT, BCH, TRX, ATOM, UNI): hourly candles and funding from `data.binance.vision`, from 2020-01, for the multi-coin paper tracks — [app/coins.py L1-9](/home/user/0.01/BTC_Bot_Live/app/coins.py).

**Options and volatility**
- **Deribit DVOL**, the BTC implied-volatility index: daily from 2021-03-24, refreshed hourly (`dvol.csv`) — [app/collector.py L151-160](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Deribit option chain**: one `get_book_summary_by_currency?kind=option` snapshot per day (`data/collect/options/YYYY-MM-DD.json.gz`). Forward only, because "there is no free history" — [app/collector.py L208-215](/home/user/0.01/BTC_Bot_Live/app/collector.py), [README.txt L1451](/home/user/0.01/BTC_Bot_Live/README.txt).

**On-chain**
- **Coin Metrics.**
  - The frozen file `frozen/cm_btc.csv` has 32 columns, 2009-01-03 to 2026-05-24 (the last full row is 2026-05-23). Columns include MVRV, active addresses, hash rate, TxTfrCnt, exchange in/out flows and exchange supply.
  - The live community API (`community-api.coinmetrics.io/v4/timeseries/asset-metrics`, no key) fetches 13 metrics into `cm_live.csv` every 12 h: PriceUSD, CapMVRVCur, HashRate, AdrActCnt, TxCnt, CapMrktCurUSD, SplyCur, FeeTotNtv, IssTotNtv, BlkCnt, TxTfrCnt, FlowInExNtv, FlowOutExNtv. Metrics the free tier refuses are dropped and listed — [app/collector.py L314-348](/home/user/0.01/BTC_Bot_Live/app/collector.py); `head`/`tail` of [frozen/cm_btc.csv](/home/user/0.01/BTC_Bot_Live/frozen/cm_btc.csv).
- **mempool.space and blockchain.info**: recommended fees, mempool count and size, difficulty-adjustment progress and hash rate, with blockchain.info as a second source. One row every 10 min in `onchain_now.csv`, forward only — [app/collector.py L295-312](/home/user/0.01/BTC_Bot_Live/app/collector.py).

**Sentiment, macro and news**
- **Fear & Greed index** (`api.alternative.me/fng/?limit=0`): daily since 2018-02, re-saved whole every 6 h — [app/collector.py L272-278](/home/user/0.01/BTC_Bot_Live/app/collector.py), [app/r13.py L5](/home/user/0.01/BTC_Bot_Live/app/r13.py).
- **FRED** (`fred.stlouisfed.org/graph/fredgraph.csv`), every 12 h, five series: DTWEXBGS (the broad dollar index, labelled "dxy" in the arena), VIXCLS, DGS10, SP500 and DTB3 (the 3-month bill) — [app/collector.py L13, L143-149](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Risk-free rate**: `frozen/rf_daily.csv` (3,534 daily rows, 2011-12-01 to 2025-12-19), extended by the collected `fred_DTB3.csv` — [frozen/reverse_bot_v6.py L17-24](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v6.py), [app/engine.py L724](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **US spot-ETF net flows**: TFTC "Commoner Bitcoin ETF Tracker" (`www.tftc.io/bitcoin-etf-flows/latest.json` and `data.json`, CC BY 4.0), every 6 h — [app/collector.py L138-141](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **Macro calendar**:
  - FOMC decision dates 2016-2027 (2027 tentative) and CPI release dates 2016-2026 are typed into `macro.py`. Their sources are Federal Reserve pages, borisjoffe/FOMC-dates.js, fedratecalc.com and the BLS file names.
  - Later dates come from `fedratecalc.com` (CC BY 4.0) once a day — [app/macro.py L1-6](/home/user/0.01/BTC_Bot_Live/app/macro.py), [app/collector.py L280-293](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **News**: RSS from CoinDesk, Cointelegraph and Decrypt, read hourly. Headlines are sorted by keywords into kinds (hack, exchange halt, ban, regulation, etf, macro, market) with a severity from 1 to 3 — [app/news.py L1-9, L11-19](/home/user/0.01/BTC_Bot_Live/app/news.py).

**The bot's own recordings** (forward only; nothing like them can be bought or downloaded later)
- Second-by-second trades (o, h, l, c, v, buy and sell volume, count, receive lag) and a 10-second book snapshot (bid, ask, spread, depth within 0.1/0.5/1%, imbalance, top 5 levels) from three venues:
  - Bitstamp, over the engine's existing WebSocket;
  - Binance, over `wss://stream.binance.com:9443` aggTrade and depth20, with `data-stream.binance.vision` as fallback;
  - CEX.IO, by REST polling of the book every 15 s and trades every 30 s.
  Plus the liquidations above — [app/recorder.py L1-31](/home/user/0.01/BTC_Bot_Live/app/recorder.py).
- Config defaults: `record: true`, `record_budget_gb: 20` (the oldest whole days are deleted), `record_binance`, `record_cex` and `record_liq: true`. The backup keeps 14 days of recordings — [config.example.json L118-122, L719-721](/home/user/0.01/BTC_Bot_Live/config.example.json).

**Other hosts (not market data)**
- `api.anthropic.com` (the AI brain, the analyst and the idea generator), `api.telegram.org` (alerts), `testnet.binancefuture.com` and `demo-fapi.binance.com` (the futures test network only; real-money hosts are refused in code) — host grep; [app/futx.py L1-10](/home/user/0.01/BTC_Bot_Live/app/futx.py).

**Freshness monitoring**
- Each collector job reports ok, stale (age above 3 times its period) or failed, with its age and last error, on the "data" page. Each source fails on its own and the bot goes on without it — [app/collector.py L351-375](/home/user/0.01/BTC_Bot_Live/app/collector.py), [README.txt L1465](/home/user/0.01/BTC_Bot_Live/README.txt).
- Coin Metrics older than 3 days puts V7's core into "reduced mode" (no MVRV) — [KNOWN_LIMITS.txt L331](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).

### Inferences
- The longest deep histories are price-only: Bitstamp from 2011 and Binance spot from 2017. Most non-price series are short: positioning from 2021-12, DVOL from 2021-03, F&G from 2018, funding from 2019-09 or 2020. Others exist only forward from install: options, liquidations, books, mempool, OI at 1-5 minute steps. That limits any pre-registered test to roughly one market cycle or less, which the research itself keeps flagging (for example "three years only" for R52c).
- The real execution venue (CEX.IO) has the thinnest history in the build store (801 days of quotes). Its book exists only as days of recordings.

### Gaps
- How deep CEX.IO's public candle history really goes on the user's machine. The collector measures it (`cex_quotes_state.json` 'floor'), but that file is under `data/collect` on the user's PC and was not available here.
- How many days of recordings, option snapshots and F4 signal days the user's PC holds today. It is in `state/` and `data/record` on the user's machine, which were not read.

## 2. What each source feeds, and whether it can move real money (the `unified.py` INFLUENCE map)

### Takeaway
Only four data paths can move real money today:
1. Bitstamp minutes, through V7's core and range buy.
2. Coin Metrics on-chain features inside V7's frozen core model.
3. Binance funding, as the gate on the real-money twin's range buy.
4. CEX.IO's own book and fills, through the cost and execution model.

Everything else is shown, recorded, or sits on the board or in paper tracks with no vote. It can reach money only by first passing a forward test, being promoted as a lesson or candidate, and then going under the user's "authority" switch.

### Cited Findings
- **The INFLUENCE channels.**
  - `alloc` is the closed loop feeding the ladder and authority. `follow` is core_follow. `route` is a family's own route (harvest, V8, AI, factory). `entries` are error-loop lessons that block or cut entries. `levels` are measured percents feeding harvest and swing targets. `board` is the forecast board feeding "the one decision" and the AI context. `gate` is research verdicts. `cost` is the trade-cost model. `record` is kept and shown but moves no money — [app/unified.py L288-300](/home/user/0.01/BTC_Bot_Live/app/unified.py).
  - Selected part mappings: `f4` → gate; `magnitude` → record ("forecasts size, not direction, so it moves no money"); `models28` (gbm28, analog2) → board, voting only after a promoted lesson; `learn28` → board; `costs` → cost ("the fee measured from the balance and slippage from the order book, for every simulation, paper account and the harvest"); `multi` (coin perpetuals) → record ("the account trades only BTC spot"); `arena` → follow, through `ar_meta` once it is a loop candidate; `one` → board ("the core target moves by the board, in a share set by evidence; 0 without evidence") — [app/unified.py L301-337](/home/user/0.01/BTC_Bot_Live/app/unified.py).
- **Bitstamp minutes → V7 (real money).** V7 is the frozen V3 core plus a self-tuning range bid, interest on idle cash, exchange fees and a paper short sleeve. It runs on Bitstamp 5-minute bars, and its target drives the real core — [frozen/reverse_bot_v7.py L1-7](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v7.py), [app/board.py L8-10](/home/user/0.01/BTC_Bot_Live/app/board.py).
- **Coin Metrics → V7's core (real money).**
  - The frozen V2 "GAL" brain under V3/V7 reads on-chain features of the previous day: log MVRV and its 30-day change, active addresses against their 365-day mean, the 60-day hash-rate change, the 30-day TxTfrCnt change, and the 7-day exchange net flow over supply. Next to them sit price trend, acceleration, volatility, Mayer multiple, distance from the all-time high, range and halving features — [frozen/reverse_bot_v2.py L54-73](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v2.py).
  - Since 9.9.5 the live engine merges `cm_live.csv` after the frozen file, but only while a consistency check passes. It passed on the user's PC on 100% of 5,257 days. Otherwise the core runs in "reduced mode" — [app/engine.py L119-127, L1025-1046](/home/user/0.01/BTC_Bot_Live/app/engine.py), [KNOWN_LIMITS.txt L130-131](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Binance funding → the real-money twin's range buy (real money, as a gate).**
  - "round 7: the range buy is skipped on day D when day D-1's funding was at or above its trailing 365-day median" — [app/engine.py L429-433](/home/user/0.01/BTC_Bot_Live/app/engine.py).
  - With `funding_unknown_closes_gate: true` (the default), the range buy stays closed whenever yesterday's funding is unknown — [app/engine.py L483-492](/home/user/0.01/BTC_Bot_Live/app/engine.py), [config.example.json L155-157](/home/user/0.01/BTC_Bot_Live/config.example.json), [KNOWN_LIMITS.txt L127](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Board text: "funding filter a strong candidate (affected by the LUNA event)" — [app/board.py L10](/home/user/0.01/BTC_Bot_Live/app/board.py).
  - V7's paper short sleeve also books the previous day's funding — [frozen/reverse_bot_v7.py L2-5, L78-86](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v7.py).
- **Risk-free rate (DTB3) → V7's paper interest only.** It does not change V7's decisions: "V7 without interest (v7n) borrows the same decisions". Since V0.05 the real account is measured against v7n, because CEX.IO pays no interest — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md), [KNOWN_LIMITS.txt L2-4](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Order-book recordings → cost (real money indirectly).** `costs.py` takes slippage from the recorded books at $10, $100, $1,000 and $10,000 (`execmodel.py`). Without a recording it falls back to an "assumed" 5 bp per side (15 bp at $10,000), which lowers the trust stamp — [app/costs.py L1-22](/home/user/0.01/BTC_Bot_Live/app/costs.py), [app/execmodel.py L1-5](/home/user/0.01/BTC_Bot_Live/app/execmodel.py). Execution research on minutes (`execlearn`) sets the core's maker wait. The bot changes that wait by itself only when the saving is significant — [research_V0.04/RESULTS.md part B](/home/user/0.01/BTC_Bot_Live/research_V0.04/RESULTS.md).
- **CEX.IO account data → execution and the measured fee (real money).** The fee is measured from the balance: maker 0% on 6 of 6 real fills; taker still the declared 0.25% — [CHECKLIST.txt V0.03.17](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt), [KNOWN_LIMITS.txt L36](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Board roles (the decision board's own table).**
  - Decides: core and range bid. Advice only: the short window.
  - Gates: the hourly cost gate, and macro events ("prevents buys around the event if enabled; a caution rule, not tested as an edge"). The `event_guard` default is `on: false` — [config.example.json L30-34](/home/user/0.01/BTC_Bot_Live/config.example.json).
  - Display only: direction, market state, "flow and order book".
  - Unused: Fear & Greed and the Binance lead — [app/board.py L7-21](/home/user/0.01/BTC_Bot_Live/app/board.py).
- **Info only, used by no decision.** "mempool.space, blockchain.info and ETF are 'for information' because no decision uses them" — [README.txt L1126](/home/user/0.01/BTC_Bot_Live/README.txt). DGS10 appears only in `collector.py` (code grep).
- **Arena (paper).** It reads 11 non-price daily series: mvrv, exflow, fng, fund, oi (7-day change), taker, top, dvol, spx (30-day change), dxy (30-day change) and vix. Each is lagged 1 day (2 days for spx, dxy and vix), needs at least 200 days, and is turned into an hourly z against its last 365 days — [app/arenadata.py L1-17, L39-70](/home/user/0.01/BTC_Bot_Live/app/arenadata.py). The arena's route to money is `follow`, only if its meta-engine becomes a loop candidate — [app/unified.py L324](/home/user/0.01/BTC_Bot_Live/app/unified.py).
- **Context-only feeds.** News feeds the events page, the AI brain's digest and alerts for severe items: "nothing here trades or changes a rule" — [app/news.py L1-5](/home/user/0.01/BTC_Bot_Live/app/news.py). Magnitude (`mag_1d`) feeds the AI context, the stamp, the risk card and the forecasts page, and "does not change any order" — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md). The DVOL bands are "for display and the brain only" — [README.txt L436-440](/home/user/0.01/BTC_Bot_Live/README.txt).
- **Event-volatility clock (R23), from price around known dates.** Fed decision hours move ×2.79 (t 5.5), the US cash open ×1.77 (t 20.6), weekends ×0.60 (t -40). Funding hours, monthly expiry and month edges show no effect. It feeds the plan page and day-type levels (R25b, partly passed) and never says which way — [app/events.py L1-23](/home/user/0.01/BTC_Bot_Live/app/events.py), [app/registry.py L100-121](/home/user/0.01/BTC_Bot_Live/app/registry.py).
- **Liquidation map**: "an ESTIMATE from a model... shown, never traded: no pre-registered test has used it" — [app/liqmap.py L1-14](/home/user/0.01/BTC_Bot_Live/app/liqmap.py).
- **Coins and ETH**: the 15-coin paper tracks are record-only (contracts). `futx` sends orders only to a test network — [app/unified.py L323, L341](/home/user/0.01/BTC_Bot_Live/app/unified.py), [app/futx.py L1-10](/home/user/0.01/BTC_Bot_Live/app/futx.py).

### Inferences
- Of the purchasable or alternative data the bot already holds, Coin Metrics on-chain data is the one "non-price" source that moves money today, and it does so only through a frozen 2016-era model whose on-chain features were never isolated in a vault test. Funding moves money only as a defensive gate that blocks buys.
- Every newer source (positioning, DVOL, F&G, macro, ETF, news, options, books) is wired to the board, the arena or the AI with weight 0 until it earns weight forward. So "adding data" by itself changes nothing in money without the forward-evidence pipeline.

### Gaps
- No single file maps every collector job to its consumers. The mapping above is reconstructed from grep and could miss a lab rule that reads a collector file indirectly. `lab.py` reads `dvol.csv` and `funding_binance.csv` for its own tests: [app/lab.py L27-32](/home/user/0.01/BTC_Bot_Live/app/lab.py).
- It was not verified how much weight the "one decision" gives the board on the user's PC today. The code says 0 without evidence.

## 3. What the bot's own research concluded, source by source

### Takeaway
Almost every non-price source has been tested and found **not alive** for direction: funding, Fear & Greed, open interest, top-trader, crowd and taker ratios, VIX, S&P, dollar, DVOL for direction, on-chain lab rules and ETH. Price-only searches (28 frames, the superaudit grid, gbm28/analog2) found **0 alive cells**. The only clear passes are about *size or volatility*, not direction: `mag_1d` (vault t=5.59) and DVOL 7-day bands (C11). Lead-lag is real but tiny. Several tests are **waiting for days** of the bot's own recordings or forward records: R14, F3, F4, the options skew test and the arena's CEX.IO book filter.

### Cited Findings
**Funding**
- R45: funding extremes (z above 2 or below -2) as a cap or lift on V7: "none of 9 passed". The cap at z > +2 lost 20-25% from 2022 — [research_9.9/PREREG_b.md L311-314](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md), [app/registry.py L179-180](/home/user/0.01/BTC_Bot_Live/app/registry.py).
- R44: carry on idle dollars earned 2.2%/yr from 2022 against 2.6%/yr cost to move the hedge: not passed — [research_9.9/PREREG_b.md L311-313](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- V0.05 measurement: Binance funding carry averaged 11.6%/yr. By year: 2020 17.2, 2021 30.6, 2022 4.2, 2023 7.9, 2024 12.0, 2025 5.1, 2026 to November 3.1. It needs a contracts account, which was not built — [research_V0.05/RESULTS.md part 5](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md).
- C12: the 9.9.3 rules re-run with the user's real funding: A1, A2, D1, B2 and NF all failed again. The twin with real funding ends at $603,955 instead of $497,331, "because the range buy closes on high-funding days" — [README.txt L447-448](/home/user/0.01/BTC_Bot_Live/README.txt).
- In the R52c derivatives-near-bottoms test, funding showed "no signature" — [research_9.9/PREREG_b.md L409-412](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- In the C11 E2 direction model, funding failed with the other inputs (see VIX/S&P below).
- Verdict: **not alive as a signal**. It is still used as V7's range-buy gate, which comes from round 7 and is marked "strong candidate" but "affected by LUNA".

**Open interest (F4)**
- R52c: the lowest fifth of the 7-day OI change came in 10% low zones 2.31, 2.62 and 1.87 times as often in 2023, 2024 and 2025. The 10 days after earned 1.52% against 0.74%. It covers three years only, so it went forward as F4 and not to money — [research_9.9/PREREG_b.md L409-412](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- F4's exact live rule replayed on Jan 2024 - Oct 2026: 209 signal days, -0.08% against +0.20% for all days (t -0.54). "F4 still runs forward as written; expect little" — [research_9.9/PREREG_b.md L430-433](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- F4 rule: z over 90 days of the 7-day change; signal in the lowest 20% of the last 365 days; 10-day horizon; 0.3% a side. Pass after 30 signal days: mean above all days with t ≥ 2.4. Pass leads to a paper candidate, not money — [app/f4.py L1-13](/home/user/0.01/BTC_Bot_Live/app/f4.py). A 9.9.8 bug meant "F4 never recorded a row" before it was fixed — [app/f4.py L19](/home/user/0.01/BTC_Bot_Live/app/f4.py).
- R45 report (2023+, no gate): after OI fell sharply (z < -2, 52 days) the next 7 days rose 3.2% against 0.8% — [research_9.9/PREREG_b.md L315](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- V0.05 search: the 7-day OI change gave t=-1.64 at 1 day; bar 3.14 — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md).
- Verdict: **waiting for days (F4: 30 signal days); expected not alive.**

**Top-trader, crowd and taker ratios (Binance metrics)**
- V0.05 pre-vault search: 10 measures × 3 horizons = 30 tests, 9.2020 to 11.12.2025, z over 180 days, rank correlation on non-overlapping samples, Bonferroni bar |t| 3.14: **none pass**.
- The strongest: crowd at 30 days, ρ -0.234, t -1.83; top-trader position ratio at 30 days, ρ -0.264, t -1.81; crowd at 7 days, t -1.72 — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md).
- Vault V3 (crowd_contra, 7 days): ρ -0.139, t -0.99 against a bar of -3.14: **failed**. It stays on the board with no vote. top_vs_crowd had t 0.8 to 1.25 before the vault — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md), [app/crowd.py L1-10](/home/user/0.01/BTC_Bot_Live/app/crowd.py).
- Taker: failed in C11 E2 (below).

**Fear & Greed**
- Round 13 (A1 event study at ≤20 and ≥80; A2 three lab rules) ran on the user's PC. Board verdict: "Round 13 on your computer: no rule passed" → "unused" — [app/board.py L19](/home/user/0.01/BTC_Bot_Live/app/board.py), [app/r13.py L4-8](/home/user/0.01/BTC_Bot_Live/app/r13.py).
- Also failed in C11 E2. It is an arena filter, and no arena account passed (below).
- Verdict: **not alive**.

**VIX, S&P 500, dollar, DVOL for direction (C11 E2) and macro filters**
- C11 E2: daily and weekly direction from funding, F&G, VIX, S&P 500, DVOL, OI and taker failed 4 of 4 (hit rate 48-51%). "The model with more data is significantly worse than the base" — [KNOWN_LIMITS.txt L45-46](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [README.txt L445-446](/home/user/0.01/BTC_Bot_Live/README.txt).
- Arena with all 11 non-price series (9.9.19, real history to 2026-11-15): no account passed the judge (bar t 4.01). The best, "stocks and dollar", reached t 1.43. The meta-engine lost 21.3% in the judging period — [KNOWN_LIMITS.txt L251-253](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- Arena time machine 2018-01-01 to 2025-11-15 (2,876 days, 8,536 accounts tried, price only): no champion. Meta-engine -60.3% against hold +608.7% — [KNOWN_LIMITS.txt L228-230](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- Lab (7.7, 386 rules incl. macro and on-chain): "none passes"; macro rules sit below the twin from 2022 — [README.txt ~L1204-1208](/home/user/0.01/BTC_Bot_Live/README.txt).
- The macro event guard is untested as an edge and off by default — [app/board.py L18](/home/user/0.01/BTC_Bot_Live/app/board.py).

**DVOL (implied volatility)**
- C11: an 80% band from DVOL passed for 7 days: 9% narrower (15.6% against 17.2%) at about the same coverage, a score about 5% better, better in every year from 2022. For 30 days it passed only on weak evidence (about 58 independent periods; 2023 and 2024 negative; 2026 coverage 67-70%). For 1 day it failed. Display and brain only — [README.txt L436-440](/home/user/0.01/BTC_Bot_Live/README.txt), [KNOWN_LIMITS.txt L42-44](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- Verdict: **alive for volatility bands (7-day); not alive for direction.**

**On-chain (Coin Metrics, mempool)**
- V7's core uses MVRV, active addresses, hash rate, transfer count and exchange flows (Section 2). This passed V7's original rounds 1-7, "after correction for the number of trials the evidence is weak" — [app/board.py L8](/home/user/0.01/BTC_Bot_Live/app/board.py).
- Lab MVRV rule (buy below 0.8, sell above 3): ×4.30 from 2022, about the same as the twin (t 0.3), with a 53% drawdown against 28%. Not passed; other on-chain lab rules (hash rate, model O1b) sit below the twin — [README.txt ~L1204-1207](/home/user/0.01/BTC_Bot_Live/README.txt).
- R12e (a rich model with 15 more features, 4 of them on-chain): 4-hour direction +0.49% skill (t 3.38) but under the 1% gate. Other targets showed no skill. It runs in shadow — [app/registry.py L103-104](/home/user/0.01/BTC_Bot_Live/app/registry.py).
- mempool and blockchain.info: info only, never tested as a signal — [README.txt L1126](/home/user/0.01/BTC_Bot_Live/README.txt).

**Lead-lag: Binance vs Bitstamp vs CEX.IO**
- R13 B1 (1-minute, 13 months): Binance leads Bitstamp by 1 minute, "real but tiny (R² 0.091%), +0.0033% per trade against a cost of 0.6%" → unused — [app/board.py L20](/home/user/0.01/BTC_Bot_Live/app/board.py).
- R13 B2 (1-second, from recordings) needs at least 7 days of both feeds — [app/r13.py L9-13](/home/user/0.01/BTC_Bot_Live/app/r13.py).
- CEX.IO against Bitstamp: "the median difference between the two exchanges since 2024 is below 0.005%" — [KNOWN_LIMITS.txt L189-191](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- R60 (second data source): weekly momentum is source-sensitive (16.7% against 14.7%, Bitstamp vs Coin Metrics closes); the 100-day trend differs by 17.8% in 2018-2021 and 2.8% from 2022 — [app/registry.py L226-227](/home/user/0.01/BTC_Bot_Live/app/registry.py).

**Order-book recordings (R14, slippage, flow)**
- From 2 days of the user's CEX.IO book: slippage of 2.55 bp at $100. Trade flow had "no prediction". Execution gap: 985 rises, 946 without a signal. Exchange clock median +1 s. Fill rate 6 of 158 — [CHECKLIST.txt V0.03.20 (L460-462)](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
- R14 (book imbalance predicting moves of 1-60 min beyond the fee) "runs daily on your recordings; waiting for recordings"; a result counts only with at least 7 days — [app/registry.py L82-83](/home/user/0.01/BTC_Bot_Live/app/registry.py), [app/obmodel.py L1-5](/home/user/0.01/BTC_Bot_Live/app/obmodel.py).
- Board "flow and order book": display only; "tested in test 14e; there are not yet 30 days of recordings" — [app/board.py L16](/home/user/0.01/BTC_Bot_Live/app/board.py).
- Execution study (V0.04): with maker 0%, the 4-hour limit-then-market policy costs about 3.98 bp per core trade against 27.2 bp for immediate sending (half spread 2.2 bp, 27 held-out events) — [research_V0.04/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.04/RESULTS.md).

**Liquidations**
- R52c: long liquidations showed "no signature" near bottoms. The liquidation map has never been tested as a signal — [research_9.9/PREREG_b.md L411](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md), [KNOWN_LIMITS.txt L68](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).

**ETH and other coins**
- R46: 80% V7 plus 20% ETH trend helped in 2018-2021 (11,097 against 10,338) and hurt from 2022 (2,911 against 3,524). Not passed — [research_9.9/PREREG_b.md L316](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- The coin tracks were not judged on real history before delivery, because the download was blocked in the dev environment — [KNOWN_LIMITS.txt L242](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).

**News, ETF flows, options skew**
- News: context only, never tested. ETF flows: never tested ("for information"). Options skew: a pre-registered crash-warning test that needs 90 days of snapshots. To pass it needs at least 120 days, at least 8 top-decile skew days, and a rate of 30-day falls of 10% or more at least twice the rate on other days — [app/ops.py L102-113](/home/user/0.01/BTC_Bot_Live/app/ops.py).

**Price-only searches**
- 28 time frames (9.9.24, cost 0.55% at $100, bar 3.85 over 276 cells): "no realizable percent in any frame" — [research_9.9.24/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_9.9.24/RESULTS.md).
- Repeated at the measured cost (V0.03 A, maker 0%): still none, in both variants and at maker 0.10% and 0.15%. Some long frames are "interesting" but carry bitcoin's own rise — [research_V0.03/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.03/RESULTS.md).
- Superaudit grid on real minutes (V0.03 C): 324 cells, bar t 3.90. At CEX.IO cost: 267 dead, 57 undecided, **0 alive**. At futures cost: 211 dead, 113 undecided, **0 alive**. Under 15 minutes the median move is at most 18% of a CEX.IO round trip — [research_V0.03/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.03/RESULTS.md).
- Earlier grids found no live or interesting cell either: 108 cells on 1h/4h/1d (9.9.22) and 300 cells on the user's CEX.IO minutes (9.9.23) — [KNOWN_LIMITS.txt L202-215](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- gbm28: hold-year skill -0.44%, t -0.29, hit 52.6%. analog2: -1.53%, t -1.06. Both **not alive** — [research_V0.03/RESULTS.md D,E](/home/user/0.01/BTC_Bot_Live/research_V0.03/RESULTS.md).
- V0.05: direction from volatility and returns 51.5% against a 51.0% base, t 0.59: none — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md).

**Magnitude (HAR on realized volatility)**
- `mag_1d`: vault 67.1% against a 53.3% base (13.8 points), t=5.59 over 362 days, bar 2.17: **passed**. Pre-vault it was t=15.82. It becomes "alive" after 14 non-contradicting live forecasts, then counts up to 2 points in the rating, separate from direction.
- `mag_7d`: 12.9 points, t=1.95 over 50.9 independent weeks: **failed**. It is displayed and logged forward — [research_V0.05/RESULTS.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md), [app/magnitude.py L1-27](/home/user/0.01/BTC_Bot_Live/app/magnitude.py).

**Older direction tests**
- R10 (37 features, daily and weekly ML direction): 51.5% against 49.3% daily with a Brier worse than base: not passed. R12 (path to ±1%): no skill — [app/registry.py L69-76](/home/user/0.01/BTC_Bot_Live/app/registry.py).

### Inferences
- The bot's evidence says that public non-price data adds no *direction* edge at its cost level (about 0.5-0.6% per round trip for market orders). Where data helps, it forecasts *how much* the price will move (realized-volatility HAR, DVOL bands, event-volatility multipliers). Those feed sizing, ranges and context, not entries.
- The one positioning lead (an OI drop near bottoms) already looked weak on the live definition (t -0.54), so F4 is unlikely to pass.
- Funding is the only non-price input actively changing real orders, and only as a defensive gate. Its evidence (round 7, "affected by LUNA") is weaker than its operational weight.

### Gaps
- The full numbers of Round 13 (F&G event-study intervals, the CEX.IO premium half-life, B3 tradeability) live in `state/r13.json` on the user's PC. Only the summary lines in `app/board.py` are in the repo.
- `audit_v991/RESULTS_c11.md` and `RESULTS_c12.md` (the C11 and C12 details) are referenced in README but are not in the repository, so the exact per-feature numbers of C11 E2 could not be checked.
- The result of the lab's pre-registered DVOL early-warning test (`lab.dvol_test`, [app/lab.py L151-156](/home/user/0.01/BTC_Bot_Live/app/lab.py)) was not found in the docs.
- The isolated contribution of the on-chain features to V7's core (V7 with and without on-chain) was not found as a vault test. Only the reduced-mode fallback exists.

## 4. What data the bot is waiting for, and which hosts were blocked in the build sandbox

### Takeaway
Most open verdicts wait for the bot's own forward data on the user's PC:
- 7 days of second-level recordings on two exchanges (R13 B2, R14, F3, the order inside a minute);
- 30 days of recordings for the "flow" board row;
- 60 days of CEX.IO book recordings for the arena filter;
- 90 to 120 days of option snapshots for the skew test;
- 30 F4 signal days;
- 14 live days for `mag_1d` and for seeded families, 56 loop days otherwise, 30 live days for profit, 90 lab days, and 56 shadow days for the AI brain.

Several hosts were unreachable from where the bot was built: Coin Metrics live, alternative.me, Binance minutes and the coin-history downloads (data.binance.vision, at the time) and the Binance Futures test network. This is why many tests were written to run only on the user's PC.

### Cited Findings
- **Readiness page**: "second recordings ≥ 7 days... then the order inside the minute (R33/R38) and the protective cancel (F3) are tested" — [app/ready.py L44](/home/user/0.01/BTC_Bot_Live/app/ready.py).
- **Waiting list in KNOWN_LIMITS**:
  - 7 days of recordings on two exchanges (F3 and the order within the minute);
  - F1 (weekly momentum) after 90 days against V7; F2 after 100 cases; F4 after 30 signal days, "expectation low";
  - a candidate for a small-money trial needs level 2 on history and then 56 paper days;
  - the AI brain with authority needs 56 shadow days and a "candidate" verdict — [KNOWN_LIMITS.txt L80-90](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **F3 (protective cancel)**: once 7 days of second recordings exist, harvest paper buys are replayed with the guard: cancel when the leading exchange falls 0.3% in 10 s before CEX.IO moves. It passes after 200 guarded orders with t ≥ 2.4 — [research_9.9/PREREG_b.md L301-306](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- **Arena CEX.IO book filter**: "waits until the recordings reach need_days" (60). It was at day 2 at V0.03 — [app/engine.py L1975-1981](/home/user/0.01/BTC_Bot_Live/app/engine.py), [CHECKLIST.txt L451](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
- **Board "flow"**: needs 30 days of recordings — [app/board.py L16](/home/user/0.01/BTC_Bot_Live/app/board.py).
- **Time-based waits**: "56 loop days, 14 live days after a seed, 30 live days for profit, 90 lab days" — [CHECKLIST.txt V0.03.23](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
- **Board sources**: a board source needs 30 independent cases (about 30 days for a daily source, about 210 for weekly, about 900 for monthly) — [KNOWN_LIMITS.txt L15-16](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Magnitude**: `mag_1d` needs 14 live forecasts with live t ≥ -1 — [app/magnitude.py L15-17](/home/user/0.01/BTC_Bot_Live/app/magnitude.py).
- **Options skew**: the test needs 90 days, and at least 120 to pass — [app/ops.py L103-108](/home/user/0.01/BTC_Bot_Live/app/ops.py).
- **Past-only flag (9.9.21.7)**: recording "what was known then" for non-price series was not done. There is no point-in-time vintage of revisable series — [CHECKLIST.txt L568](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
- **Blocked or unreachable in the build environment**:
  - Round 13's data "cannot be fetched from where the bot was built: Fear & Greed, Binance minutes and the recordings, CEX.IO's own quotes" — [app/r13.py L1-3](/home/user/0.01/BTC_Bot_Live/app/r13.py).
  - "Coin Metrics live (blocked here)" — [CHECKLIST.txt V0.03.22](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt). The on-chain consistency check "failed here without network" in 9.9.3 — [KNOWN_LIMITS.txt L130-131](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [README.txt L508](/home/user/0.01/BTC_Bot_Live/README.txt).
  - The coin-history download "was blocked in the dev environment" (9.9.20) — [KNOWN_LIMITS.txt L242](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [CHECKLIST.txt L577](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
  - The Binance Futures test network was written "from memory of the docs" and never run ("no test key and the address is blocked") — [KNOWN_LIMITS.txt L222](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Later reachability**: by V0.05 the build environment did reach `data.binance.vision`. The V0.05 study used its daily metrics and funding history, and `data/research_cache/funding/` holds monthly Binance funding files from 2020-01 downloaded on 2026-12-12 — [research_V0.05/PREREG.md](/home/user/0.01/BTC_Bot_Live/research_V0.05/PREREG.md); directory listing.
- **Live connections not verified**: "The bot was built and tested against simulated servers and history; a real connection to CEX.IO, Binance and Telegram..." — [KNOWN_LIMITS.txt L160](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). "Some sources may be blocked by country or network; a failing source is marked and the bot continues" — [README.txt L1475](/home/user/0.01/BTC_Bot_Live/README.txt).

### Inferences
- The bottleneck is time and the user's PC, not new hosts. The recorded book, liquidations, option snapshots and second-level trades are the data most likely to say something new about *execution* (slippage, protective cancel, maker fill rate), because they are specific to CEX.IO and cannot be bought later.
- Because research runs in a sandbox that cannot reach several hosts, any new study of these sources has to be written as a pre-registered job that runs on the user's machine (the r13/obmodel pattern) or use data already exported in a backup.

### Gaps
- Today's counts on the user's PC (recording days, option snapshot days, F4 signal days, live forecasts) are unknown here (`state/` was not read).
- Whether alternative.me and tftc.io were blocked in the build sandbox is not stated explicitly, except F&G in the r13 docstring. A proxy refusal for an unrelated host during this audit shows the sandbox uses an allowlist, but that does not show which specific hosts were refused at build time.

## 5. Obvious gaps: data types the bot never uses, or collects but never tests

### Takeaway
Several "gaps" the study brief assumed are in fact already collected: options IV (DVOL), option chains and skew, ETF flows, exchange net flows (Coin Metrics), the dollar index (broad), VIX, S&P, the 10-year yield and the 3-month bill. But ETF flows, DGS10, the option-chain skew, mempool and blockchain.info, Bybit/OKX/Deribit funding and liquidations are **collected but never tested or used in a decision**. Truly absent are: stablecoin supply and mint/burn, Google Trends or social sentiment, the Coinbase premium, CME futures basis, open interest and COT, the options term structure and 25-delta skew history, richer on-chain metrics (SOPR, realized-cap cohorts, miner flows), global liquidity (M2, Fed balance sheet, real yields), and paid order-book or liquidation histories (Kaiko, Coinglass).

### Cited Findings
- **Collected but "for information", no decision**: ETF flows, mempool.space and blockchain.info — [README.txt L1126](/home/user/0.01/BTC_Bot_Live/README.txt). DGS10 is collected; no consumer outside `collector.py` was found (code grep).
- **Option chain**: collected daily since its job was added. Skew "remains live only, because it has no free history". The skew test is waiting (90-120 days) — [README.txt L1451](/home/user/0.01/BTC_Bot_Live/README.txt), [app/ops.py L102-113](/home/user/0.01/BTC_Bot_Live/app/ops.py).
- **Bybit, OKX and Deribit funding**: only Binance funding feeds V7, the arena and the lab — [app/arenadata.py L52](/home/user/0.01/BTC_Bot_Live/app/arenadata.py), [app/engine.py L401](/home/user/0.01/BTC_Bot_Live/app/engine.py). The others feed the live `funding_now` display — [app/collector.py L98, L113, L126](/home/user/0.01/BTC_Bot_Live/app/collector.py).
- **The arena reads only daily non-price series**. The CEX.IO book, coin data and intraday derivatives are not in it — [KNOWN_LIMITS.txt L257, L263](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Code grep found no reference** to stablecoin supply, Google Trends, SOPR, M2 or WALCL, Glassnode, CryptoQuant, Santiment, Coinglass or Kaiko in `app/*.py`. "stablecoin", "tether" and "coinbase" appear only as headline keywords in `news.py` — grep over `app/*.py` ([app/news.py L21](/home/user/0.01/BTC_Bot_Live/app/news.py)).
- **No CME data feed.** The only "CME" reference is a "CME gap over 1% (Monday-Tuesday)" market-state condition computed in `brain.py` — [app/brain.py L193](/home/user/0.01/BTC_Bot_Live/app/brain.py).
- **The dollar series is FRED DTWEXBGS** (the nominal broad dollar index), not ICE DXY, although the arena names it "dxy" — [app/collector.py L13](/home/user/0.01/BTC_Bot_Live/app/collector.py), [app/arenadata.py L16, L66](/home/user/0.01/BTC_Bot_Live/app/arenadata.py).
- **On-chain metrics in use** are only the 13 community-tier Coin Metrics series. Columns in the frozen file such as SplyExNtv (exchange supply) and `volume_reported_spot_usd_1d` are not in the live list — [app/collector.py L317](/home/user/0.01/BTC_Bot_Live/app/collector.py); header of [frozen/cm_btc.csv](/home/user/0.01/BTC_Bot_Live/frozen/cm_btc.csv).
- **No historical order book for CEX.IO or any venue** before the bot's own recordings: "there is no historical order book" — [KNOWN_LIMITS.txt L235](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Order-book history "does not exist before the recordings, so the book is not tested here" — [research_9.9/PREREG_b.md L403](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).
- **Liquidation history** used in research came from "crypto-market-data" from 2022-12-03. It is not a collector source; the bot records liquidations only forward — [research_9.9/PREREG_b.md L247-249](/home/user/0.01/BTC_Bot_Live/research_9.9/PREREG_b.md).

### Inferences
- The cheapest untested items are already on disk: ETF flows (history back to the January 2024 launch in TFTC's `data.json`), option snapshots (skew and term structure, forward only), multi-venue funding dispersion, and liquidations. Each can be pre-registered with no new host.
- The biggest structural gap for this bot is not a missing signal family but history at the execution venue: CEX.IO book depth, queue position and fill rates. Its costs and maker-first execution depend on these, and only forward recording can supply them.
- Given the bot's repeated null results for direction from public sentiment and positioning data, new external series (Trends, stablecoins, M2) are more plausibly useful as volatility or regime context (like `mag_1d` and DVOL) than as entry signals. This is an inference, not something the bot tested.

### Gaps
- No evidence in the repo about whether stablecoin supply, Google Trends, the Coinbase premium, CME basis or COT, SOPR or global liquidity add value for this bot. None was ever collected or tested.
- The free-tier limits of Coin Metrics on the user's PC (which metrics were "refused") are recorded in the collector's live status, not in the repo.
