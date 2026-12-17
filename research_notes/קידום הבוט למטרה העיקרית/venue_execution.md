# Venue and execution for a ~$56 automated BTC spot account (CEX.IO vs alternatives)

Research date: 2026-12-12. Method note for the writer: cex.io, www.kraken.com and the Bitstamp fee page could not be fetched from this session (cex.io and kraken.com are blocked by the session's network settings; the Bitstamp page came back empty). So most fee figures below come from search-engine summaries of third-party review and comparison pages, not from the exchanges' own fee pages. Each figure carries a date and a source. Treat every fee number as **unverified against the official schedule** unless it says "official". The CEX.IO API facts were read directly from the official docs at https://trade.cex.io/docs/ (downloaded and searched in full). Facts about the bot's own code come from the local repository (paths given).

## 1. CEX.IO in 2025-2026: fees, minimums, API, liquidity, regulation, safety

### Takeaway
CEX.IO's published base-tier spot fee is 0.15% maker / 0.25% taker (third-party sources, Oct-Nov 2026). The bot's measured 0% maker may be real, but it may also come from a promo "trading fee balance" that the API charges separately, or from a separate weekend fee schedule. Check this before treating 0% as permanent. The official API is adequate for a tiny bot: REST plus WebSocket, seqId on book increments, 200 points/min, minimum $10 / 0.0001 BTC on BTC-USD. But **the official docs never mention a post-only flag** (the only TimeInForce values are GTC, IOC and GTD), so the bot's post-only protection is unproven. On safety: CEX.IO holds US FinCEN/state registrations and a UK FCA MLR registration. Its EEA service is suspended (no MiCA licence; Banco de España registration ended 1 July 2026). Its proof of reserves is disputed, and no major hack was found.

### Cited Findings
**Fees (all third-party, none verified against cex.io/fee-schedule, which was unreachable):**
- Base-tier spot fees are 0.15% maker / 0.25% taker. A review updated November 2026 still lists 0.15%/0.25%. Some older or secondary sources list 0.25%/0.25%. — [TradingFinder, Oct 2026](https://tradingfinder.com/exchanges/cexio/); [Bitget Academy CEX.IO review 2026](https://www.bitget.com/academy/12560603875929); [TradersUnion 2026](https://tradersunion.com/brokers/crypto/view/cex.io/); [BitDegree](https://www.bitdegree.org/crypto/tutorials/cex-io-fees)
- Volume tiers: sources disagree on the top tier. One says 16 levels down to 0.00% maker / 0.01% taker; others say 0.06%/0.10%, or 0% / 0.10%. The top-tier threshold is quoted as anywhere from >$1M to >$10M of 30-day volume. — same sources as above (conflicting)
- A promotional review advertises "up to 1,000 USDC welcome bonus, 0.15% trading fees". — [GitHub gist review](https://gist.github.com/fivqzr/9f45c2b4bdefaeb505ee93925463bf56) (promotional, low reliability)
- The official API has a separate "trading fee balance": order responses carry `tradingFeeBalanceAmount`, described as "an amount of commission, which has been charged from Client's trading fee balance account(s)". The docs example shows `"tradingFeeBalanceCurrency": "USDC"`, `"tradingFeeBalanceAmount": "4.80207414"`. `/get_my_account_status_v3` returns `tradingFeeBalancesPerAccounts`, which holds promo and lifetime-bonus balances. — [CEX.IO Spot Trading API docs](https://trade.cex.io/docs/)
- The official API fee model has default, per-tier and **weekend** fee schedules. `/get_fee_strategy` (cost 1) returns all tiers, including a `perWeekend` object: "fees, which apply only on weekends (Saturday and Sunday according to UTC time)". `/get_my_current_fee` (cost 5) returns current fees per pair "based on 30-day volume and day of week". `/get_my_volume` (cost 5) returns 30-day USD volume. In the whole document the word "maker" appears only once, in the open-order limit, so the docs do not describe a maker/taker fee split. — [CEX.IO API docs](https://trade.cex.io/docs/)

**Minimums and order rules (official API docs):**
- `/get_pairs_info` returns `baseMin`, `baseMax`, `baseLotSize`, `quoteMin`, `quoteMax`, `quoteLotSize`, `basePrecision`, `quotePrecision`, `pricePrecision`, `minPrice` and `maxPrice`. There is no `minNotional` field. The docs' BTC-USD example shows `baseMin` 0.0001, `quoteMin` 10, `pricePrecision` 1. — [CEX.IO API docs](https://trade.cex.io/docs/)
- A third-party figure gives a 20 USD/USDT minimum trade size. This conflicts with the official example's quoteMin of 10. — [TradersUnion](https://tradersunion.com/brokers/crypto/view/cex.io/)
- The bot's code defaults to `baseMin` 0.0001 and `quoteMin` 10 and raises them from learned reject messages. — local `/home/user/0.01/BTC_Bot_Live/app/livebot.py` lines 149, 198; `/home/user/0.01/BTC_Bot_Live/app/engine.py` line 633

**API (official docs, https://trade.cex.io/docs/):**
- REST uses POST with a JSON body. Public base: `https://trade.cex.io/api/spot/rest-public`; private base: `https://trade.cex.io/api/spot/rest`. Auth headers are `X-AGGR-KEY`, `X-AGGR-TIMESTAMP` and `X-AGGR-SIGNATURE` (HMAC-SHA256, base64). The timestamp must be within 30,000 ms of server time. — [CEX.IO API docs](https://trade.cex.io/docs/)
- Rate limits: public calls get 100 points/min per IP. Private calls get 200 points/min per API key, counted across REST and WebSocket together. Exceeding a limit returns HTTP 429, and on WS a `disconnected` event. Most calls cost 1 point; `do_cancel_all_orders` costs 5. — [CEX.IO API docs](https://trade.cex.io/docs/)
- WebSocket: public `wss://trade.cex.io/api/spot/ws-public`, private `wss://trade.cex.io/api/spot/ws`. The client must send something at least every 10 s ("ping"; the server answers `{"e":"pong"}`). Order book increments carry `seqId`, which "increments on each further order_book_increment message". On a missed or lower seqId the client must re-subscribe to get a fresh snapshot. The REST `/get_order_book` snapshot has only a timestamp, with no sequence number. — [CEX.IO API docs](https://trade.cex.io/docs/)
- Order types are Market, Limit and Stop Limit. TimeInForce is GTC, IOC or GTD (GTD uses `expireTime`); market orders accept IOC only. Market orders can be partially executed "to prevent Client's possible loss". `do_my_new_order` parameters: `clientOrderId`, `accountId`, `currency1`, `currency2`, `side`, `orderType`, `timestamp`, `timeInForce`, `comment`, `amountCcy1`, `amountCcy2`, `price`, `expireTime`, `stopPrice`. **The full document contains no mention of post-only, maker-only or execInst** (searched the whole downloaded page: 0 hits for "post only/post-only/postOnly"). There is no amend/replace method, only `do_cancel_my_order` (by orderId or clientOrderId) and `do_cancel_all_orders`. — [CEX.IO API docs](https://trade.cex.io/docs/)
- Open-order limits: by default "a maximum of 20 active taker orders and 50 active maker orders". Beyond that, orders are rejected with "Too many active orders". — [CEX.IO API docs](https://trade.cex.io/docs/)
- External crypto withdrawals are not supported through the Spot Trading API. Transfers between the CEX.IO Wallet and the Spot Trading account are free. — [CEX.IO API docs](https://trade.cex.io/docs/)
- The bot sends an undocumented `postOnly: True` field on resting Limit orders. Its own order-type test labels the result `accepted_unproven`. A client-side check (refuse if buy price ≥ ask, or sell price ≤ bid at send time) is the only proven guard. — local `/home/user/0.01/BTC_Bot_Live/app/livebot.py` lines 348, 1389-1393, 1655-1660

**Liquidity and rankings:**
- In Kaiko's Q4 2026 Exchange Ranking (Kaiko homepage, dated 1 Dec 2026), Coinbase is 1st, Bitstamp by Robinhood 2nd and Kraken 3rd. Top-10 scores range from 68 to 82. — [Kaiko](https://www.kaiko.com/); [Coinfomania](https://coinfomania.com/coinbase-tops-kaiko-exchange-ranking-surpassing-bitstamp/); [JKN on Upbit 9th](https://news.jkn.co.kr/editions/english/post/1139445)
- In Q3 2026, Crypto.com, Coinbase and Kraken led. Q1 2026 covered 44 spot exchanges, with the AA tier held by Crypto.com, Bitstamp, Kraken, Coinbase, OKX and Gemini. — [Kaiko Q3 2026](https://www.kaiko.com/news/q3-2026-kaiko-exchange-ranking-released); [Kaiko Q1 2026](https://www.kaiko.com/resources/kaikos-q1-2026-exchange-ranking)
- Liquidity is 15% of Kaiko's score (trading activity 30%, dispersion 10%, market quality 20%, depth 25%, momentum 15%). — [Kaiko Exchange Ranking Rulebook Q4](https://marketing.kaiko.com/hubfs/Factsheets/Kaiko%20Exchange%20Ranking%20Rulebook%20Q4.pdf)
- CEX.IO's current (Q4 2026) Kaiko grade was **not found**. Older claims: CEX.IO says it had the #1 technology score in Kaiko's first ranking (an old post). A 2026 review says CEX.IO "ranks second for 2% market depth" citing Kaiko (unverified). — [CEX.IO Facebook post](https://m.facebook.com/CEX.IO/photos/a.424561787644697/4251680304932807/); [Coincub review](https://coincub.com/exchanges/cex-io-review/)

**Regulation, incidents, proof of reserves:**
- US: registered with FinCEN, with state money-transmitter licences (30+ or 35 states, depending on the source). UK: CEX.IO Markets UK Ltd obtained FCA registration under the Money Laundering Regulations in March 2026. This is an AML registration, not an investment licence. — [CryptoNewsZ review 2026](https://www.cryptonewsz.com/cryptocurrency-exchange/cex-io-review/); [rfp.wiki](https://www.rfp.wiki/crypto/exchanges-trading/crypto-retail-exchanges/cex-io)
- EEA: CEX.IO shows EEA users a MiCA notice that deposits and trading are unavailable, while balances can still be viewed and withdrawn (checked 29 Oct 2026). CEX.IO Europe S.L. is not onboarding new EU/EEA users. Its CNMV MiCA application is "under review", it was not in ESMA's interim register on 29 Oct 2026, and its Banco de España registration ended 1 July 2026, when the MiCA transition period ended. — [Cryptotips.eu review](https://cryptotips.eu/en/review/cex/); [CEX.IO privacy policy](https://cex.io/legal/privacy); [EarnPark review](https://earnpark.com/en/posts/cex-io-review-2026-rates-fees-safety-and-the-service-notice/)
- Proof of reserves: most 2026 reviews say no publicly verifiable PoR is published. A 2025 review claims monthly PoR, but it reads as promotional. CEX.IO's own post lists "proof of reserves" as a trust marker without a linked report. — [CryptoNewsZ](https://www.cryptonewsz.com/cryptocurrency-exchange/cex-io-review/); [CEX.IO on X](https://x.com/cex_io/status/2059687457486979515); [Cexfinder](https://cexfinder.com/cexio/)
- Incidents: no major exchange breach was found. One source says CEX.IO's card partner had its licence revoked by Poland's KNF. — [CryptoNewsZ](https://www.cryptonewsz.com/cryptocurrency-exchange/cex-io-review/)

**Deposit and withdrawal fees (third-party, 2025-2026, unverified):**
- BTC withdrawal is 0.0005 BTC (most sources). One source, dated about 16 months ago, says 0.00009 BTC. — [Cexfinder](https://cexfinder.com/cexio/); [MiniForex](https://www.miniforex.com/cex-io-review/); [CryptoHead](https://cryptohead.io/cex-io-review/); [CoinMarketFees](https://coinmarketfees.com/exchange/cex-io)
- Card deposits: 2.99% (several sources), 3.5%, or 0.49-4.99% plus a service charge. Bank withdrawal: 0.3% + $25, and SWIFT has a $50 minimum. Visa card withdrawal: 3% + $1.20. — [Bitcourier](https://bitcourier.co.uk/blog/cex-io); [Cexfinder](https://cexfinder.com/cexio/); [MiniForex](https://www.miniforex.com/cex-io-review/)

### Inferences
- The measured "maker 0%" (from BTC/USD balance deltas on 6 fills) may be misleading. CEX.IO can charge commission from a separate promo/bonus "trading fee balance" (often USDC) that would not show in the USD or BTC balances, and it runs a separate weekend fee schedule. Cheap checks: call `/get_fee_strategy` (1 pt) and `/get_my_current_fee` (5 pts), read `tradingFeeBalancesPerAccounts` from `/get_my_account_status_v3`, and log `feeAmount` and `tradingFeeBalanceAmount` on every fill. Until then, the paper benchmark's maker 0.15% is the conservative published figure and should stay.
- The bot's post-only is unproven at the exchange level. Unknown JSON fields may simply be ignored. A cheap definitive test: send one deliberately crossing `postOnly` Limit buy at the minimum size (about $10-13) and see whether it is rejected or fills. A fill would cost about 0.25% of $13, roughly 3 cents. If it fills, the client-side bid/ask check is the only protection, so the bot should quote off a fresh WebSocket book (seqId-checked) rather than a stale REST snapshot.
- With pricePrecision 1 (a $0.1 tick on BTC-USD), one tick is about 0.1 bp. Price improvement inside the spread is essentially free.
- The $13 minimum the bot learned is above the docs example's quoteMin of 10. It is consistent with an effective minimum of max(quoteMin, baseMin × price) plus lot rounding (0.0001 BTC is about $13 when BTC is about $130k). This depends on the BTC price, which was not checked here, so it is unverified.
- On absolute risk: with about $56 on the venue, counterparty risk is small in dollars. The main operational risk is regulatory: an Israel-based user is outside the EEA suspension, but CEX.IO's country service can change with little notice.

### Gaps
- The official CEX.IO fee schedule (cex.io/fee-schedule) and the official "Limits and commissions" page could not be fetched (the host is blocked in this session; cex.io has to be allowed in the session's network settings to verify). No source confirms a current 0% maker promotion.
- I could not determine whether CEX.IO enforces an undocumented `postOnly` flag.
- I found no Kaiko or CCData Q4 2026 grade or BTC depth figures for CEX.IO, and no independent CEX.IO BTC-USD spread or depth data. The bot's own recordings (2.55 bp at $100) are the best available evidence.
- I found no BTC/USDT minimum or depth data for CEX.IO specifically.
- I did not check CEX.IO's list of supported countries for Israel. The user's working account suggests Israel is served, but that is unverified.

## 2. Alternatives for a small retail user, and which serve Israel

### Takeaway
At the lowest tier, offshore venues are cheapest: Binance 0.10%/0.10%, OKX about 0.08%/0.10%, Bybit 0.10%/0.10%. Kaiko's top-rated regulated venues cost more for a tiny account: Bitstamp about 0.30%/0.40%, Coinbase Advanced 0.40%/0.60% (one source says 0.50%/0.90% in the US), and Kraken Pro 0.40%/0.80% since 9 July 2026. Israeli-licensed local exchanges (Bit2C, Bits of Gold) are far more expensive (Bit2C Pro is about 1.25% at low volume). No international exchange holds an Israeli CMISA licence, and whether specific foreign exchanges serve Israeli residents could not be verified from primary sources.

### Cited Findings
**Fees at the lowest tier (all third-party, 2026, unverified against official pages):**
- Kraken Pro: entry tier raised on 9 July 2026 from 0.25%/0.40% to **0.40% maker / 0.80% taker**. Tiers were rebuilt around assets held as well as volume (for example, tier 3 is 0.22%/0.38% at $20k held). — [MEXC Learn: Kraken fees 2026](https://www.mexc.com/en-GB/learn/article/kraken-fees-explained-2026-the-9-july-2026-tier-change-that-doubled-kraken-entry-taker-rate-to-0-80-/1); [Skrumble](https://skrumble.com/learn/kraken-fees/); [CryptoNetworkGuide](https://cryptonetworkguide.com/blog/cheapest-crypto-exchange-fees-2026). Some pages still print the old rates.
- Coinbase Advanced: 0.40% maker / 0.60% taker below $10k of 30-day volume per one comparison. Another source says the US entry tier is 0.50%/0.90%, changed 16 Sept 2026; that change was not corroborated. Older pages show 0.60%/1.20%. — [MEXC Learn: Kraken vs Coinbase](https://www.mexc.com/learn/article/kraken-vs-coinbase-2026-0-80-or-0-60-on-your-first-1-000-and-which-one-do-you-actually/1); [Edifying Crypto](https://edifyingcrypto.com/coinbase-vs-kraken-2026/); [CryptoNetworkGuide](https://cryptonetworkguide.com/blog/cheapest-crypto-exchange-fees-2026) (conflicting)
- Bitstamp: 0.30% maker / 0.40% taker below $10k of 30-day volume, and 0.20%/0.30% from $10k. — [CoinBureau lowest fees 2026](https://coinbureau.com/analysis/best-crypto-exchange-with-lowest-fees); [CoinLaw](https://coinlaw.io/crypto-exchange-fees/)
- Binance: 0.10%/0.10% at VIP 0, about 0.075% with the BNB discount (some sources say 0.075-0.08% maker). — [Copi-tools Binance fees 2026](https://copi-tools.com/blog/binance-fees/); [TradersSecondBrain](https://traderssecondbrain.com/tools/exchange-fees)
- OKX: about 0.08% maker / 0.10% taker. Bybit: about 0.10%/0.10% (one source lists lower, VIP- and pair-dependent figures). — [CoinBureau Bybit vs OKX](https://coinbureau.com/review/bybit-vs-okx); [EdgeLedger](https://edge-ledger.io/blog/binance-vs-bybit-vs-okx-2026); [Rebellion Research](https://www.rebellionresearch.com/lowest-crypto-exchange-fees-in-2026-binance-okx-blofin-bybit-kraken-and-bitget-compared)
- Bit2C (Israel): Pro order book 1.25% maker/taker up to ₪20,000 monthly volume, falling to 0.05%. Instant buy 5% (minimum ₪50). Small withdrawals about ₪80. In 2022 the schedule was 2.5% maker / 3% taker and 0.0005 BTC per BTC withdrawal (outdated). — [crypto-israel.com](https://crypto-israel.com/en/crypto-exchanges); [Newhedge Israel](https://newhedge.io/buy/israel); [Cryptowisser (2022)](https://www.cryptowisser.com/exchange/bit2c/)

**Minimum order sizes:**
- Kraken: 0.0001 BTC order-book minimum (support page cited as Dec 2025). The same support page also has an older table showing 0.00006. Instant Buy avoids the minimum but costs 1% plus spread. — [Kraken support: minimum order size](https://support.kraken.com/hc/en-us/articles/205893708-Minimum-order-size-volume-for-trading)
- Binance spot BTCUSDT minimum notional: not found from a primary source (a futures-related script mentions $5). Coinbase retail BTC-USD minimum: not found (the help centre says minimums vary). — search results, no reliable source

**Liquidity and safety:**
- Kaiko Q4 2026: Coinbase, Bitstamp by Robinhood and Kraken top the ranking, which covers governance, business, technology, data quality, security and liquidity. — [Kaiko](https://www.kaiko.com/)
- Depth within 1% of mid: Binance is about $30M, and Coinbase $16-20M (April 2026 coverage of Kaiko data). — [NationalToday, Apr 2026](https://nationaltoday.com/us/ny/new-york/news/2026/04/11/bitcoin-weekday-volumes-double-weekends-as-etfs-concentrate-institutional-liquidity/)
- One review reports a Bitget withdrawal suspension after a wallet breach (Korean-language source, unverified). — summarized in search results for [Invezz Israel](https://invezz.com/cryptocurrency/best-crypto-exchanges/israel)

**Israel availability and regulation:**
- Operating a crypto exchange in Israel requires a licence from the Capital Market, Insurance and Savings Authority (CMISA); about nine companies hold one. Bits of Gold and Bit2C are named as licensed locals. — [crypto-israel.com](https://crypto-israel.com/en/crypto-exchanges); [Cryptolicenses Israel](https://cryptolicenses.net/crypto-licenses/mena/israel/)
- Bit2C's own site says its operator holds an extended financial-asset licence, no. 67870, from CMISA. A third-party comparison lists licence 72080 under "Bitosi eToro Ltd". Chambers reports a proposed acquisition of Bit2C's activity by an eToro-linked company. — [Bit2C About](https://bit2c.co.il/home/about?language=en-US&screen=M); [crypto-israel.com](https://crypto-israel.com/en/crypto-exchanges); [Chambers 2026 Israel](https://practiceguides.chambers.com/practice-guides/blockchain-crypto-assets-2026/israel/trends-and-developments) (licence numbers conflict)
- No international exchange holds an Israeli CMISA licence. Foreign platforms serve Israelis through full KYC but face "practical and legal uncertainty". A bill for tailored licences for foreign firms supervised abroad was tabled for first reading on 11 May 2026. — [Legal 500 Israel 2026](https://www.legal500.com/guides/chapter/israel-blockchain-crypto-assets/?export-pdf=); [Chambers 2026](https://practiceguides.chambers.com/practice-guides/blockchain-crypto-assets-2026/israel/trends-and-developments); [crypto-israel.com](https://crypto-israel.com/en/crypto-exchanges)
- Coinbase is said to serve Israeli users (marketing-style blog). Listicles say Kraken, Binance (with ILS purchase), Bybit and eToro serve Israelis. These are affiliate sources; one still recommends FTX. — [UEEx blog](https://blog.ueex.com/crypto-exchanges-in-israel/); [Invezz](https://invezz.com/cryptocurrency/best-crypto-exchanges/israel)
- Israel's largest bank is reported to be partnering with Galaxy to offer BTC, ETH and SOL trading. — [The Block](https://www.theblock.co/post/411868/israels-largest-bank-taps-galaxy-to-offer-bitcoin-ether-and-solana-trading) (headline only; not opened)
- The Israel Tax Authority's temporary voluntary-disclosure procedure ran until 31 Aug 2026, and the authority cross-checks exchange data. — [Chambers 2026](https://practiceguides.chambers.com/practice-guides/blockchain-crypto-assets-2026/israel/trends-and-developments)

### Inferences
- For a tiny account, among regulated top-ranked venues Bitstamp has the lowest entry tier (0.30%/0.40%). Kraken became markedly worse for small accounts after 9 July 2026 (0.40%/0.80%, with tiers that reward assets held).
- Binance, OKX and Bybit are cheapest at the retail tier (0.08-0.10%), but they carry the most regulatory uncertainty for an Israeli resident. Bit2C and Bits of Gold carry local legal certainty, but their fees are 5-12 times higher than CEX.IO's taker fee.
- CEX.IO's taker fee of 0.25% is below every regulated alternative's entry taker (0.40-0.90%). Its maker fee (0% measured, 0.15% published) is below Bitstamp, Kraken and Coinbase, and comparable to Binance and OKX.

### Gaps
- Not verified this session: official fee pages for Kraken, Coinbase, Bitstamp, Binance, OKX and Bybit (kraken.com is blocked; the Bitstamp page returned empty), and each exchange's restricted-country list for Israel.
- API quality comparison: from background knowledge only, not verified this session. Binance offers `LIMIT_MAKER` and `NOTIONAL` filters via exchangeInfo, Kraken `oflags=post`, Coinbase Advanced `post_only`, OKX `post_only` ordType, and Bybit `PostOnly` timeInForce. All of these, unlike CEX.IO, appear to document post-only explicitly, but none was checked in this session.
- Bitpanda was not researched (EU-focused; Israel status unknown).
- I found no Israeli regulator register extract (the CMISA licensee list was not fetched).

## 3. Which venue minimizes total cost for a few $13-60 trades per month

### Takeaway
Staying on CEX.IO is almost certainly cheapest. At about $240/month of turnover, CEX.IO costs $0 to $0.60/month in trading fees, versus $0.19-0.24 on Binance/OKX, about $0.72-0.96 on Bitstamp, about $0.96-1.92 on Kraken, and about $3 on Bit2C. Moving BTC out of CEX.IO (reported 0.0005 BTC fee) or withdrawing USD by bank (0.3% + $25) would cost a large share of the $56 balance. That is several years of any possible fee saving. The real lever is execution quality (maker fill rate) on CEX.IO, not changing venue.

### Cited Findings
- CEX.IO: published 0.15%/0.25% (third-party, Oct-Nov 2026); bot-measured 0% maker and 0.25% taker. BTC withdrawal 0.0005 BTC; bank withdrawal 0.3% + $25; card deposit about 2.99%. — [TradingFinder](https://tradingfinder.com/exchanges/cexio/); [Cexfinder](https://cexfinder.com/cexio/); [Bitcourier](https://bitcourier.co.uk/blog/cex-io)
- Binance 0.10%/0.10%; OKX 0.08%/0.10%; Bitstamp 0.30%/0.40%; Kraken 0.40%/0.80% (since 9 July 2026); Coinbase Advanced 0.40%/0.60% (conflicting 0.50%/0.90%); Bit2C Pro 1.25% with about ₪80 small withdrawals. — sources as in section 2
- Kraken Instant Buy costs 1% plus spread. — [Kraken support](https://support.kraken.com/hc/en-us/articles/205893708-Minimum-order-size-volume-for-trading)
- Kraken BTC minimum is 0.0001 BTC, similar to CEX.IO's baseMin of 0.0001. — [Kraken support](https://support.kraken.com/hc/en-us/articles/205893708-Minimum-order-size-volume-for-trading); [CEX.IO API docs](https://trade.cex.io/docs/)

### Inferences
- **Worked cost model** (assumption: about 4 round trips/month × $30 = about $240/month traded; fees taken as quoted above):
  - CEX.IO, all maker at the measured 0%: about $0.00/month. All maker at the published 0.15%: $0.36. All taker at 0.25%: $0.60, plus about 2.55 bp slippage (about $0.06).
  - Binance at 0.10%: $0.24. OKX at 0.08-0.10%: $0.19-0.24.
  - Bitstamp at 0.30-0.40%: $0.72-0.96. Kraken at 0.40-0.80%: $0.96-1.92. Coinbase Advanced at 0.40-0.60%: $0.96-1.44.
  - Bit2C Pro at 1.25%: $3.00.
- The largest possible saving from moving (CEX.IO all-taker vs Binance) is about $0.36/month, or about $4.30/year. A single 0.0005 BTC withdrawal is several tens of dollars at a BTC price around $100k (the price was not checked here). The USD bank route costs at least $25. Either is many years of the fee difference. A move pays only if it uses a near-free on-chain route (for example a cheap stablecoin network, unverified) or comes with a new fiat deposit.
- Paper benchmark: the bot's assumptions (maker 0.15%, taker 0.25%, slippage 0.05%) are reasonable and slightly conservative relative to measurement (2.55 bp slippage). Keep maker at 0.15% until the fee checks in section 1 confirm a durable 0%.
- If the user adds capital in future, the ranking holds unless CEX.IO's 0% maker turns out to be promotional. In that case Binance and OKX tie on maker cost but are worse on taker cost. Regulated alternatives stay more expensive at sub-$10k monthly volume.
- Safety trade-off: CEX.IO is weaker on proof of reserves and EU standing than Coinbase, Bitstamp or Kraken. For about $56, the expected loss from venue failure is small in dollars, so cost dominates. Revisit if the balance grows to a meaningful amount.

### Gaps
- Current BTC price and therefore the dollar value of the 0.0005 BTC withdrawal fee; USDT network withdrawal fees on CEX.IO; whether CEX.IO supports ILS or Israeli bank rails. None of these was verified.
- Deposit fees into alternatives from Israel (ILS rails) were not researched.

## 4. Execution improvements for a tiny account

### Takeaway
The 6/158 maker fill rate mostly reflects resting at or below the best bid on a venue whose quotes follow Binance and Bitstamp. Fills then tend to arrive only when the market moves against the order. The highest-value fixes:
- Verify that post-only and the fees are real (cheap tests).
- Quote one tick inside the spread, which is almost free on CEX.IO's $0.1 tick.
- Peg the limit to a reference mid (Binance or Coinbase) and reprice on reference moves, not on a fixed timer.
- Favor weekday active hours, about 13:00-21:00 UTC.
- Handle the effective minimum and dust explicitly.
- Stay on BTC/USD unless the bot's own recordings show BTC/USDT is tighter.

### Cited Findings
- CEX.IO BTC-USD has `pricePrecision` 1, so the tick is $0.1. There is no amend/replace method, so repricing means cancel plus new order (1 point each). Private limit is 200 points/min, shared between REST and WS. Up to 50 active maker orders are allowed. — [CEX.IO API docs](https://trade.cex.io/docs/)
- Order book WS increments carry `seqId`; on a gap, re-subscribe to get a snapshot. REST snapshots have no sequence number. — [CEX.IO API docs](https://trade.cex.io/docs/)
- GTD with `expireTime` is supported, so the exchange can expire a resting order natively. — [CEX.IO API docs](https://trade.cex.io/docs/)
- Weekday bitcoin volume runs about twice weekend volume, with wider spreads and higher slippage outside core hours. Kaiko's early-2024 data put the busiest hour at about 15:00 UTC and a second peak at 20:00-21:00 UTC (US close). Weekends were 16% of BTC volume in H1 2024, versus 28% in 2019. — [CryptoSlate](https://cryptoslate.com/how-institutions-made-bitcoin-a-weekday-market-so-retail-takes-on-all-the-weekend-risk/); [NationalToday, Apr 2026](https://nationaltoday.com/us/ny/new-york/news/2026/04/11/bitcoin-weekday-volumes-double-weekends-as-etfs-concentrate-institutional-liquidity/); [Kaiko: BTC ETFs' impact on spot market structure](https://www.kaiko.com/resources/btc-etfs-impact-on-spot-market-structure)
- CEX.IO has a separate weekend fee schedule (`perWeekend`, Sat-Sun UTC). — [CEX.IO API docs](https://trade.cex.io/docs/)
- Binance holds about $30M of depth within 1% of mid, and Coinbase $16-20M (April 2026). These are the natural reference venues. — [NationalToday](https://nationaltoday.com/us/ny/new-york/news/2026/04/11/bitcoin-weekday-volumes-double-weekends-as-etfs-concentrate-institutional-liquidity/)
- The bot already reads post-only rejections quietly, counts maker and taker fills, and gates post-only on the order-type test. — local `/home/user/0.01/BTC_Bot_Live/app/livebot.py` lines 1655-1723
- MiCA forced USDT changes for EEA users on CEX.IO (this does not apply to a non-EEA user). — [CEX.IO support: MiCA USDT/DAI](https://support.cex.io/en/articles/10546958-mica-compliance-changes-to-usdt-and-dai-holdings-for-eea-users)

### Inferences
These are design suggestions derived from the findings above, not tested.
1. **Prove the two assumptions first.**
   - (a) Post-only test: send one deliberately crossing `postOnly` order at the minimum size. A fill costs about 3 cents and proves the flag is ignored.
   - (b) Fee test: compare `/get_my_current_fee` on a weekday and on a weekend, read `/get_fee_strategy`, and log `tradingFeeBalanceAmount` on fills. If the flag is ignored, never send a resting order computed from a REST snapshot. Use the seqId-validated WS book and keep a safety margin of at least 1 tick from the opposite side.
2. **Quote inside the spread.** With a $0.1 tick (about 0.1 bp), placing at best bid + $0.1 for a buy (best ask − $0.1 for a sell), when the spread is at least 2 ticks, takes queue priority at negligible cost. This should raise the maker fill rate well above 6/158 (about 4%) without paying the 0.25% taker fee.
3. **Peg to a reference mid.** CEX.IO prices follow Binance and Bitstamp. Compute target = reference mid (Binance BTCUSDT adjusted by the USDT/USD basis, or Coinbase BTC-USD) ± k bp. Reprice only when the reference moves more than about 2-3 bp, or the order is no longer best, or it would cross. Cancel quickly when the reference moves toward the order. This avoids being filled just before CEX.IO's own makers reprice (adverse selection). Budget: one cancel plus one new order is 2 points; even repricing every 10 s is about 12 points/min, far under the 200-point cap.
4. **Make the 4-hour fallback smarter.** The expected cost of waiting is P(fill) × 0 + (1 − P) × (25 bp taker + about 2.5 bp slippage + drift). Instead of a fixed 4 h, use urgency: step the price toward the touch in 1-tick increments as the deadline nears, and cross only if the signal still holds. Use GTD `expireTime` so the exchange expires the order even if the bot goes down.
5. **Time of day.** Prefer placing or crossing in weekday active hours (about 13:00-21:00 UTC; 15:00 UTC is the busiest). Avoid crossing on weekends, when spreads and slippage are worse, unless CEX.IO's weekend fee schedule turns out to be cheaper.
6. **Minimum notional and dust.** Compute the effective minimum as max(quoteMin, baseMin × price), rounded up to `baseLotSize`, plus a buffer (for example +5%) for price moves and fees. On sells, if the remaining position after a partial sale would be under about 1.5× the minimum, sell the whole position. Otherwise the leftover dust becomes unsellable. With $56 and a minimum of $10-13, at most about 4 order slices exist, so laddering or iceberg orders are pointless; one order at a time is right.
7. **BTC/USD vs BTC/USDT.** The account holds USD, and converting to USDT costs a fee or spread. The 0.25%/0.15% fees are per trade on either pair (no pair-specific schedule found). Stay on BTC/USD unless the bot records both books for a few days (public API, 100 points/min) and BTC/USDT shows a consistently tighter spread or deeper top of book. USDT is the global reference-price currency, though, so read the Binance BTCUSDT mid together with a USDT/USD rate.

### Gaps
- No public data on CEX.IO's own intraday spread or depth profile, or its lead-lag versus Binance. The bot's recordings would have to be analyzed for this.
- No source on CEX.IO queue priority rules or self-trade prevention (the docs searched did not mention them).
- No source confirming whether CEX.IO's BTC/USDT book is deeper or tighter than BTC/USD.
