# Registered patents on automated crypto trading, risk controls, execution, prediction and self-healing trading systems

> **Access status (read first).** This domain could NOT be researched from primary sources in this session:
> (1) the shared WebSearch budget for this workflow turn was used up before this researcher's first query
> (all four opening searches returned "budget used up"); (2) `patents.google.com` and `patents.justia.com`
> do not resolve in this cloud session (DNS failure = host not in the session's allowed network domains),
> and the harness rule is to stop trying further hosts after two such failures.
> **Consequence:** no patent page, claim set or legal-status record was fetched or verified. Everything
> below comes from the model's training knowledge (cut-off mid-2026) plus a read-only look at the bot's own
> public code and data schema. Every URL below is given so it can be checked; **none was fetched in this session**.
> Patent numbers are included ONLY where the model is confident; numbers marked "(verify)" are likely but
> unconfirmed; where the model was not confident, no number is given and the item is listed under Gaps.
> To complete this domain: allow `patents.google.com` (and ideally `ppubs.uspto.gov`, `worldwide.espacenet.com`)
> in the environment's network settings and re-run with the worklist in Question 6 / Gaps.
>
> Grading follows the charter: [E] out-of-sample / replicated; [P] partial / in-sample / single source;
> [N] tested and failed; [?] claim without evidence. **A patent is never evidence that an idea works**
> (patents are examined for novelty, non-obviousness and a minimal "utility", not for profitability), so
> every patent-derived trading idea starts at [?] unless other evidence exists.

## 1. Automated cryptocurrency trading systems and bots (portfolio rebalancing, DCA, grid, arbitrage)

### Takeaway
Patent filings on crypto trading bots, grids, DCA and arbitrage exist in large numbers (especially Chinese CN filings and US published applications), but none could be retrieved this session, and none carries performance evidence. For THIS bot, the useful transferable ideas are not new signals. They are (a) cross-venue "blended reference price" logic of the kind found in digital-asset ETP and index patents, and (b) threshold (no-trade band) rebalancing, whose theory is public and unpatented. Grid, arbitrage and DCA-as-signal are either already [N] in the charter or irrelevant at 85 USD.

### Cited Findings
- Patent examination tests novelty, non-obviousness and a low "credible utility" threshold. It does not require proof that a trading method makes money, so a granted claim is no evidence of edge [P, legal fact] — [USPTO MPEP 2107, Utility guidelines](https://www.uspto.gov/web/offices/pac/mpep/s2107.html) (not fetched).
- Winklevoss IP, LLC (the Gemini founders' IP vehicle) holds a family of US patents on operating exchange-traded products that hold "digital math-based assets". Model recollection: US 9,892,460 B1 (verify), granted 2018, covers ETP operations including valuing the holdings from exchange price data. The practical idea this family is known for is computing a reference ("blended") bitcoin price from several exchanges, weighting them and excluding anomalous venues [?] — [Google Patents US9892460B1](https://patents.google.com/patent/US9892460B1/en) (not fetched; number and claim scope must be verified).
- With only proportional transaction costs, the optimal policy is a "no-trade region": no trade inside a band around the target weight, and a trade back to the band edge outside it. This is classic, public theory (Magill-Constantinides 1976; Davis-Norman 1990), so threshold rebalancing is not proprietary [E for the theory; the size of any benefit depends on costs] — [Davis & Norman 1990, Math. of Operations Research 15(4)](https://doi.org/10.1287/moor.15.4.676) (not fetched).
- Already established in this project (charter §3, not redone here): grid for sideways markets [N], two-venue funding arbitrage at this size [N, blocked], cross-exchange lead-lag as a strategy [N], market making [N]. Single-venue funding arbitrage gave +6.6%/yr over 2020-2025 but is blocked at 85 USD (100 USDT minimum; CEX.IO has no perpetuals) — charter `00_charter.md` §3.
- Read-only inspection of the bot's public data: `btc.sqlite` table `alt_day` holds CEX.IO best bid and ask at about 1,438 rows per day (minute resolution) for 801 days (2024-09-30 to 2026-12-09), and Binance minute data from 2017-08-17. So a cross-venue reference-price study is feasible now — local schema check (no account data opened).

### Inferences
- Rebalancing, DCA and grid patents describe mechanics (schedule, trigger, band, ladder). With measured 0% fees, the only costs the core pays are spread and the 0.00026 BTC minimum order. A no-trade band therefore has little profit value. Its value is operational: fewer orders mean fewer chances for an execution fault. Worth a cheap test (H4), not a priority.
- DCA is a deposit policy, not an edge. Since deposits are "the biggest lever", the relevant design question is only how new deposits enter the core's target exposure. No patent changes that.
- The "blended reference price" idea matters more as a safety control (price collar, stale-quote detection) than as a signal. See Question 2 and H1.

### Gaps
- No crypto-bot patent (grid, DCA, rebalancing or arbitrage bot) could be retrieved or verified. The model is not confident of any specific number for Pionex-style grid bots, 3Commas-style DCA bots, Coinbase or Binance trading-automation filings, or the many CN filings on "quantitative trading robots". These need a Google Patents run (worklist in Question 6).
- Whether the Winklevoss index/ETP claims are still in force (maintenance fees paid) was not checked.

## 2. Pre-trade risk controls, kill switches, circuit breakers, rule/policy enforcement engines

### Takeaway
Patents on pre-trade risk gateways and kill switches could not be retrieved. The same controls are codified in free public regulation (SEC Rule 15c3-5; EU MiFID II RTS 6) and in open-source bots (NautilusTrader, Hummingbot, Freqtrade). That makes regulation and open source the better, unencumbered design source for the V0.11 rule-enforcement bots. The Knight Capital order (SEC 2013) is the canonical evidence of what happens without these controls.

### Cited Findings
- SEC Rule 15c3-5 (Market Access Rule, adopted Nov 2010, Release 34-63241) requires automated pre-trade controls that (i) prevent orders exceeding pre-set credit or capital thresholds and (ii) prevent erroneous orders. That means rejecting orders that break price or size parameters, order by order or over a short period, or that look duplicative. Supervisory review of these controls is also required — [SEC Release 34-63241](https://www.sec.gov/rules/final/2010/34-63241.pdf) (not fetched).
- MiFID II RTS 6 (Commission Delegated Regulation (EU) 2017/589) on algorithmic trading firms. From memory; verify the article numbers:
  - a "kill functionality" to cancel any or all unexecuted orders immediately (Art. 12);
  - pre-trade controls on order entry: price collars, maximum order value, maximum order volume, maximum message limits, plus repeated-automated-execution throttles (Art. 15);
  - real-time monitoring with alerts (Art. 16) and post-trade controls (Art. 17);
  - controlled deployment and testing (Arts. 5-8), annual self-assessment (Art. 9) and stress testing (Art. 10).
  — [EUR-Lex, Delegated Regulation 2017/589](https://eur-lex.europa.eu/eli/reg_del/2017/589/oj) (not fetched).
- Knight Capital, 1 Aug 2012:
  - new code was deployed to 7 of 8 servers, and a repurposed flag reactivated dead "Power Peg" code on the eighth;
  - in about 45 minutes Knight executed over 4 million trades and lost over USD 460 million;
  - automated emails flagging "Power Peg disabled" were sent before the open (97 of them) and were not acted on;
  - Knight lacked adequate capital-threshold controls and written deployment procedures, and was fined USD 12 million under 15c3-5.
  This is single-case evidence [P] that missing pre-trade limits, a missing kill switch and weak change management can destroy a firm in minutes — [SEC Order, Release 34-70694](https://www.sec.gov/litigation/admin/2013/34-70694.pdf) (not fetched).
- NautilusTrader (open source) has a RiskEngine that checks every order before it reaches the venue: price and quantity precision, max notional per order, max order submit and modify rates. It also has a global trading state of ACTIVE / REDUCING (only position-reducing orders allowed) / HALTED (all new orders denied) [P, design pattern] — [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) (not fetched).
- Hummingbot has a global "kill switch" that stops the bot when profitability crosses a configured percentage (kill_switch_rate) — [Hummingbot docs, kill switch](https://hummingbot.org/global-configs/kill-switch/) (not fetched; URL path may have moved).
- Freqtrade has "Protections" plugins (StoplossGuard, MaxDrawdown, CooldownPeriod, LowProfitPairs) that temporarily lock trading after defined loss patterns — [Freqtrade plugins docs](https://www.freqtrade.io/en/stable/plugins/) (not fetched).
- Charter §3: a drawdown brake on the core and price stops on the core have already failed as trading rules [N]. They cut CAGR without improving risk-adjusted return — `00_charter.md` §3.
- The bot already tags its orders with clientOrderId, keeps an execution journal with decision-time mid prices (implementation shortfall), and runs a guardian process that distinguishes the bot's risk-adding buys from other orders — public code: `BTC_Bot_Live/app/cexapi.py`, `app/execution.py`, `app/guardian.py` (read-only grep).

### Inferences
- Separate two families of "brakes". **Economic brakes** (drawdown stops on the core) are [N] in this project and should not be retried. **Integrity brakes** fire on evidence that the system is wrong, not that the market moved: price collar against a cross-venue reference, unexplained P&L, order-rate or turnover beyond what the target can explain, stale data, code/config hash mismatch. Integrity brakes are not trading rules, so the [N] does not apply to them. They are exactly the "rule-enforcement bots" V0.11 asks for.
- The RTS 6 list maps almost one-to-one onto rule bots for a tiny spot bot:
  - price collar → reference-price check (H1);
  - max order value/volume → exposure ≤ target cap and per-order cap;
  - message limits / execution throttle → orders-per-day and turnover cap (H7);
  - kill functionality → HALTED state that cancels the bot's own open orders by clientOrderId prefix;
  - post-trade controls → fill-vs-reference and ledger reconciliation (H6).
- Calibration is the testable part. Thresholds must keep false halts rare (a halted bot misses the core's trend days) while catching realistic faults. The charter's minute data allows this calibration with fault injection.

### Gaps
- No pre-trade-risk or kill-switch patent was retrieved. Exchanges and vendors (e.g., Nasdaq, CME, ICE, Trading Technologies, FlexTrade, Fidessa/ION) are believed to hold patents on risk gateways, credit controls and "stop logic", but the model is not confident of any specific number. Run the worklist.
- RTS 6 article numbers and the exact NautilusTrader and Hummingbot parameter names are from memory and must be checked.

## 3. Order placement and execution optimization (ML-based limit placement, smart order routing)

### Takeaway
Execution-optimization patents (ML/RL limit placement, smart order routing, VWAP/IS schedulers) are written for institutional orders that move prices. At 13-25 USD per order with 0% measured fees, market impact is effectively zero. The only execution question left for this bot is spread capture versus adverse selection and missed fills on post-only orders. That question is already largely covered by the V0.04 maker-first execution and the [N] "smart entry" result. Expected value: cents per year at 85 USD.

### Cited Findings
- Optimal-execution theory (Almgren-Chriss) trades off market-impact cost against timing risk for large orders. With negligible impact the optimal schedule collapses to immediate execution [E for the theory] — [Almgren & Chriss 2001, Journal of Risk 3(2)](https://doi.org/10.21314/JOR.2001.041) (not fetched).
- Reinforcement learning for optimized limit-order execution was shown on NASDAQ order-book data to beat simple submit-and-leave policies, in-sample on 2000s equity data [P] — [Nevmyvaka, Feng & Kearns, ICML 2006](https://doi.org/10.1145/1143844.1143929) (not fetched). This is the academic counterpart of later bank and vendor ML-execution patents (none retrieved).
- Charter §3: "smart entry of V7" failed [N]; 0% fee is worth about 5 CAGR points as cheap execution but creates no edge; cross-venue lead-lag as a strategy failed [N] — `00_charter.md` §3.
- The bot already measures implementation shortfall against the decision-time mid and plans costs (maker vs taker, alternatives) from its own journal — public code `app/execution.py` (read-only grep; the journal itself, which is account data, was not opened).

### Inferences
- An ML limit-placement model would need fill-probability estimates on CEX.IO. The local data has only best bid/ask (no CEX.IO trades), so fills can only be bounded (filled when the opposite quote crosses the posted price). Any test is a cost measurement with a hard ceiling of about half the CEX.IO spread per trade. Keep it low priority (H5).
- Smart order routing becomes relevant only if the owner opens a second venue. Even then, at this size, routing value is below the noise of everything else.
- Cross-venue basis (CEX.IO mid minus the Binance/Bitstamp reference) is the one execution-adjacent quantity this bot can measure cheaply. It serves the price collar (H1) and could give a small timing rule for already-decided core trades (H2). Check first that the failed "smart entry" and "lead-lag" tests did not already use it.

### Gaps
- No execution patent retrieved. Banks are widely reported to patent ML execution, but the model cannot give verified numbers.
- CEX.IO trade prints (rather than quotes) for the 2024-2026 window are not in the local data. A fill model would need them from `trade.cex.io`, if that API exposes historical trades.

## 4. Price prediction using blockchain / on-chain data or sentiment

### Takeaway
Patents (many CN filings and some US published applications) claim LSTM/attention/ensemble price prediction from on-chain, social-media and news sentiment features. They provide no out-of-sample evidence, and the charter already records every direction source tried here as [N]. The one materially different use is to point on-chain flow features at the quantity this project has found predictable: volatility and move magnitude (HAR), not direction.

### Cited Findings
- Charter §3: direction is not predictable by any source tried. That covers ML, LLM, the lab, consensus, analogs, scenarios and 10 Binance positioning indices [N]. Volatility and move size are predictable: HAR 53.8% vs a 51.2% base rate, t=2.79 [E within this project] — `00_charter.md` §3.
- HAR-RV (heterogeneous autoregressive realized volatility: daily, weekly and monthly RV components) is the standard parsimonious volatility benchmark [E, widely replicated] — [Corsi 2009, Journal of Financial Econometrics 7(2)](https://doi.org/10.1093/jjfinec/nbp001) (not fetched).
- The local frozen Coin Metrics file has daily exchange inflows and outflows, active addresses, transaction count, hashrate and supply up to 2026-05. Live use would need forward collection on the owner's PC — `00_charter.md` §4.

### Inferences
- Patents in this space describe pipelines, not results. Treat their feature lists (exchange inflow spikes, whale transfers, sentiment polarity, social volume) only as candidate regressors.
- Re-targeting on-chain shocks from direction to next-day realized volatility (H3) differs materially from the failed items. If it adds to HAR out of sample, the use would be in sleeves, alert thresholds and collar widths, NOT core volatility targeting (core vol-targeting is [N]).
- Sentiment patents need forward data (social and news feeds), and LLM direction is already [N]. No hypothesis is proposed for sentiment here.

### Gaps
- No prediction patent retrieved or verified. The model cannot cite numbers for "Bitcoin price prediction based on LSTM" CN filings or US sentiment-prediction applications with confidence.
- No out-of-sample evidence linking exchange-flow spikes to future BTC volatility was retrieved this session. Another researcher (onchain_valuation.md) may hold relevant sources.

## 5. Fault-tolerant / self-healing trading infrastructure, order-state reconciliation, write-ahead logging

### Takeaway
The durable, public design canon here (ARIES write-ahead logging, FIX session and order-state semantics, LMAX-style event-sourced replay, circuit breakers, supervisor trees, the MAPE-K autonomic loop) covers everything a patent search would likely add, and it is free to use. The bot already has the building blocks: clientOrderId, journal and guardian. The gap is strict semantics: intent logged before send, a formal order-state machine, deterministic replay, and a bounded self-repair playbook.

### Cited Findings
- ARIES: a write-ahead logging protocol in which a log record must reach stable storage before the change it describes. Recovery runs in three passes (analysis, redo, undo), giving atomicity and durability across crashes [E, foundational and widely implemented] — [Mohan et al. 1992, ACM TODS 17(1)](https://doi.org/10.1145/128765.128770) (not fetched).
- SQLite offers a WAL journal mode, an embedded and dependency-free way to get crash-safe appends on a small Windows PC — [SQLite: Write-Ahead Logging](https://www.sqlite.org/wal.html) (not fetched).
- FIX protocol order-state and recovery semantics:
  - ClOrdID (tag 11) is a client-assigned unique order identifier;
  - OrdStatus (tag 39) defines order states such as New, Partially filled, Filled, Canceled, Rejected, Pending New, Pending Cancel;
  - session sequence numbers (tag 34) with resend and PossDupFlag (tag 43) handle gaps and duplicates after reconnects.
  — [OnixS FIX 4.4 dictionary, tag 39](https://www.onixs.biz/fix-dictionary/4.4/tagNum_39.html); [tag 11](https://www.onixs.biz/fix-dictionary/4.4/tagNum_11.html); [tag 43](https://www.onixs.biz/fix-dictionary/4.4/tagNum_43.html) (not fetched).
- LMAX architecture: a single-threaded in-memory business-logic processor whose input events are journaled, so state is rebuilt after failure by replaying the journal [P, one firm's architecture, widely cited] — [Fowler, "The LMAX Architecture" 2011](https://martinfowler.com/articles/lmax.html); [Fowler, "Event Sourcing"](https://martinfowler.com/eaaDev/EventSourcing.html) (not fetched).
- Circuit-breaker pattern (closed → open → half-open) stops repeated calls to a failing dependency and probes for recovery — [Fowler, "CircuitBreaker" 2014](https://martinfowler.com/bliki/CircuitBreaker.html) (not fetched).
- Erlang/OTP supervisors restart failed workers according to a declared strategy and restart-intensity limit; "let it crash" isolates faults — [Erlang/OTP Design Principles: Supervisor Behaviour](https://www.erlang.org/doc/design_principles/sup_princ.html) (not fetched; path may have changed).
- Autonomic computing defines self-healing as a Monitor-Analyze-Plan-Execute loop over shared Knowledge (MAPE-K) [P, conceptual framework] — [Kephart & Chess 2003, IEEE Computer 36(1)](https://doi.org/10.1109/MC.2003.1160055) (not fetched).
- The bot sends clientOrderId with orders and re-sends the same clientOrderId after refusals that happen before an order exists (HTTP 429, 400/422 format errors). That is the idempotency pattern FIX ClOrdID provides — public code `app/cexapi.py` lines around 184, 201, 410-435 (read-only grep).

### Inferences
- The highest-value self-healing upgrade is a strict intent-before-send journal plus startup reconciliation by clientOrderId (R3). Without it, a crash between "send" and "record" can create an unknown order or a double order, which is the bot-scale version of Knight's mismatch.
- A deterministic, event-sourced decision engine (R5) turns "self-repair" into something checkable: replaying yesterday's inputs must reproduce yesterday's decision hash. A mismatch is a code or data fault and should halt risk-adding orders.
- Self-repair must be bounded. A MAPE-K playbook of a few pre-approved safe actions (resync, cancel stale bot orders, restart feed, go HALTED) fits the owner's governance. Self-modification of trading logic does not (R6).

### Gaps
- No patents on order reconciliation or self-healing trading infrastructure were retrieved (e.g., exchange hot-standby matching engines, reconciliation services, IBM autonomic-computing patents). The worklist covers this.
- Whether CEX.IO's current API supports lookup of an order by clientOrderId, which strict reconciliation requires, was not checked here. The code suggests clientOrderId is sent; lookup support should be confirmed in `cexapi.py` or the CEX.IO API docs.

## 6. Which ideas are worth adopting; patent status; legal note

### Takeaway
Adopt ideas, not patents. For this bot the value of the patent domain sits almost entirely in system safety and integrity (V0.11 rule bots), not in profit or prediction. Every such idea also exists in public regulation, expired art, academic papers or permissively licensed open source. Patent status could not be checked this session, and any freedom-to-operate question for personal use is a legal matter for a lawyer, not this note.

### Cited Findings
- A US utility patent's term ends 20 years from its earliest non-provisional US filing date (with possible term adjustments) — [35 U.S.C. §154](https://www.law.cornell.edu/uscode/text/35/154) (not fetched).
- US patents lapse early if maintenance fees are not paid at 3.5, 7.5 and 11.5 years — [35 U.S.C. §41(b)](https://www.law.cornell.edu/uscode/text/35/41) (not fetched).
- Published applications (normally 18 months after priority) are not enforceable patents. They can at most give provisional rights to reasonable royalties if claims later issue in substantially identical form — [35 U.S.C. §154(d)](https://www.law.cornell.edu/uscode/text/35/154) (not fetched).
- Alice Corp. v. CLS Bank International (2014) held that claims implementing an abstract financial idea (intermediated settlement) on a generic computer are not patent-eligible. Many computer-implemented trading-method patents became vulnerable afterwards — [U.S. Supreme Court opinion, No. 13-298](https://www.supremecourt.gov/opinions/13pdf/13-298_7lh8.pdf) (not fetched). The Alice patent family includes US 5,970,479 — [Google Patents US5970479A](https://patents.google.com/patent/US5970479A/en) (not fetched).
- Patents are territorial. The UK, for example, excludes acts "done privately and for purposes which are not commercial" from infringement, while US law has no general private-use exemption — [UK Patents Act 1977 s.60(5)(a)](https://www.legislation.gov.uk/ukpga/1977/37/section/60) (not fetched).
- Example of an old, granted, almost certainly expired trading patent: Trading Technologies' "click based trading with intuitive grid display of market depth" (MD Trader), US 6,772,132 B1, priority 2000, granted 2004. It is irrelevant to this bot (GUI) but shows that much foundational e-trading art is now public domain — [Google Patents US6772132B1](https://patents.google.com/patent/US6772132B1/en) (not fetched; expiry should be confirmed on the record).
- CPC class G06Q 40/04 ("Trading; Exchange, e.g. stocks, commodities, derivatives or currency exchange") is the main class for trading-system patents. Blockchain-specific filings often also carry H04L 9/50 (hash chains / blockchains) or the G06Q 20/06-20/36 e-cash classes. ML pipelines carry G06N 20/00 or G06N 3/xx, and logging-for-recovery carries G06F 11/14xx — [USPTO CPC scheme G06Q](https://www.uspto.gov/web/patents/classification/cpc/html/cpc-G06Q.html) (not fetched; subclass numbers from memory).

### Inferences
- Adoption ranking for this bot (by value per effort, all shadow-first):
  1. Integrity brakes and a pre-trade control layer (R1, R2; calibrated by H1, H6, H7).
  2. Intent-before-send WAL with reconciliation (R3, R4).
  3. Deterministic replay (R5).
  4. Bounded self-repair playbook (R6, R7).
  5. Change-management guard (R8).
  Profit and prediction ideas from patents rank low: H3 is the only one materially different from the failed list; H2, H4, H5 and H8 are hygiene or cost measurements.
- The user should not spend money or effort on patent searches for profit ideas. The expected yield is low, because patents carry no evidence and crypto-trading patents mostly claim pipelines. Search again only if V0.11 needs a specific mechanism and its legal status matters.

### Gaps
- **Main gap: the patent search itself.** Worklist for a re-run once `patents.google.com` is allowed (Google Patents supports `CPC=`, `assignee:`, `after:priority:` operators, per [Google Patents help](https://support.google.com/faq/answer/7049585), not fetched). Run these queries:
  1. `(cryptocurrency OR "digital asset") ("trading bot" OR "automated trading") CPC=G06Q40/04 after:priority:20140101`
  2. `("grid trading" OR "dollar cost averaging" OR rebalancing) (cryptocurrency OR "digital currency") after:priority:20160101`
  3. `("pre-trade" risk) ("kill switch" OR "circuit breaker" OR "price collar") CPC=G06Q40/04`
  4. `assignee:(Coinbase OR Binance OR Gemini OR "Winklevoss IP" OR Kraken OR Robinhood) trading`
  5. `assignee:(Nasdaq OR "Chicago Mercantile Exchange" OR "Intercontinental Exchange" OR "Trading Technologies") (risk OR "kill switch" OR throttle)`
  6. `assignee:(JPMorgan OR "Goldman Sachs" OR "Bank of America") ("machine learning" OR "reinforcement learning") (execution OR "order placement" OR routing)`
  7. `(blockchain OR "on-chain") (sentiment OR "exchange inflow") (predict OR forecast) price cryptocurrency`
  8. `(order OR trade) reconciliation ("write-ahead" OR journal OR "event log") (recovery OR failover) CPC=G06Q40/04`
  9. Espacenet with CN filings: `比特币 价格 预测` and `量化交易 机器人 网格`.
  For each hit, record number, assignee, priority year, status (granted / pending / expired / lapsed), claim 1 in plain words, and the transferable mechanism.
- Israeli patent law's treatment of private non-commercial use was not checked. The owner's jurisdiction is not stated in the charter and was not assumed.

## Candidate hypotheses

All tests are filters on history (the reserved year is in-sample per charter §6). Forward proof means shadow only, with pre-registration in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run. Safety-calibration hypotheses (H1, H6, H7) are judged on false-alarm and detection rates, not on profit. They need no real-money approval to measure, but approval is still required before they can halt or alter live trading.

| id | idea | source(s) | evidence grade | what it requires | testable now on charter data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| patents_formal-H1 | Cross-venue reference-price collar: block or hold any bot order whose limit price, or CEX.IO's mid at send time, deviates from a reference (median of Bitstamp, Binance BTCUSDT and CEX.IO mid) by more than k × rolling 1-h realized vol. This also detects stale CEX.IO quotes. | RTS 6 Art. 15 price collars; SEC 15c3-5 erroneous-order controls; Winklevoss-style blended price (US 9,892,460 verify); Knight SEC order | P | none | yes | **Data:** `alt_day` cex_bid/cex_ask minute (2024-09-30 to 2026-12-09), Binance minute, Bitstamp minute. **Metric:** (a) false-alarm rate across all 5-min decision points and daily decision times; (b) detection rate and latency for injected faults: limit price off by ±0.5/1/2/5/10%, ×10 and ÷10 unit errors, CEX.IO quote frozen for 10/30/60 min, one reference feed frozen. **Benchmark:** base rate (no collar). **Pass:** for a pre-registered k, false alarms ≤ 0.1% of decision points (≤ 1 false block per year of daily decisions) and ≥ 99% detection of injected price errors ≥ 1% and of stale quotes ≥ 30 min. Also report the CEX.IO-vs-reference basis distribution (a hidden-cost measurement). |
| patents_formal-H2 | Basis-aware timing for already-decided core trades: within W minutes after the daily decision, execute when CEX.IO's mid is cheap (for buys) or rich (for sells) against the cross-venue reference, else at the W deadline. | Execution / smart-routing patent theme (unverified); depends on the H1 basis measurement | ? | none | yes | **Run only if** the failed "smart entry" and "lead-lag" tests did not already use the CEX.IO-vs-reference basis. **Data:** same as H1, with the V7ns daily target changes replayed 2024-10 to 2026-12. **Metric:** implementation shortfall vs the decision-time CEX.IO touch (ask for buys, bid for sells), in bps. **Benchmark:** immediate execution at decision time. **Pass:** mean saving > 0 with a 95% block-bootstrap CI excluding 0, 95th-percentile shortfall not worse, and the result holding in both halves of the window. Report USD/yr at 85/250/1,000 USD (expected: cents). |
| patents_formal-H3 | Exchange-flow and on-chain activity shocks (z-scores of exchange inflow, net flow, active addresses, tx count) improve next-day realized volatility / move-size forecasts beyond HAR. Use them for sleeves, alert thresholds and collar widths, NOT core vol targeting ([N]). | On-chain / sentiment prediction patent theme (unverified, [?]); HAR (Corsi 2009); charter §3 (vol predictable, direction not) | ? | forward-data (for live use only; Coin Metrics live on owner's PC) | yes | **Data:** `frozen/cm_btc.csv` (to 2026-05) + Bitstamp minute → daily RV and abs return, 2016-2026. **Metric:** walk-forward (expanding, refit monthly) QLIKE and MSE of log RV, plus the magnitude hit rate vs the 53.8% HAR result. **Benchmark:** HAR-RV. **Pass:** Diebold-Mariano (HAC) p < 0.05 after Holm across the ≤ 5 pre-listed features, QLIKE improvement in ≥ 2 of 3 pre-set sub-periods, and no feature selected on the reserved year. |
| patents_formal-H4 | No-trade band for the V7ns daily target: trade only when abs(target − current exposure) > b% of equity (b also ≥ min order). The aim is fewer orders, and so fewer fault opportunities, at negligible cost. | Threshold / no-trade-region rebalancing (Magill-Constantinides 1976; Davis-Norman 1990); rebalancing patent theme | P | none | yes | **Data:** Bitstamp daily 2014-2025 (+2026 as in-sample check), CEX.IO half-spread from `alt_day` applied per trade, 0% fee, 0.00026 BTC minimum. **Metric:** CAGR, Sharpe, MaxDD, CVaR, orders/yr, tracking error to unconstrained V7ns, at 85/250/1,000 USD. **Benchmark:** V7ns as implemented (current threshold). **Pass:** a pre-registered b ∈ {2, 5, 10%} cuts orders by ≥ 40% with ΔCAGR ≥ −0.5 pt, ΔSharpe ≥ −0.02 and MaxDD no worse by > 1 pt; counted as one family of 3 trials. |
| patents_formal-H5 | Fill-probability / adverse-selection model for post-only core orders: choose the offset and wait time that minimize expected shortfall including missed fills. | ML limit-placement patent theme (unverified); Nevmyvaka-Feng-Kearns 2006 | ? | none (better with CEX.IO trade prints from trade.cex.io) | yes | Close to the [N] "smart entry" and to the existing V0.04 maker-first logic, so run only as a cost measurement. **Data:** `alt_day` CEX.IO bid/ask minute; a fill counts only when the opposite quote crosses the posted price (conservative bound). **Metric:** shortfall (bps) including the cost of chasing unfilled remainders at deadline. **Benchmark:** immediate taker at 0% fee. **Pass:** mean saving > 0 with 95% CI excluding 0, and tail (95th pct) not worse; otherwise recommend taker-at-0% as the default. |
| patents_formal-H6 | "Unexplained P&L" integrity brake (P&L-explain reconciliation): each cycle, compare the actual equity change with position × price change plus recorded fills and flows. If the residual exceeds a threshold, switch to REDUCING/HALTED. | Desk P&L-explain practice; RTS 6 Art. 17 post-trade controls; Knight SEC order | P | none | yes (simulation on historical market data via the replay venue) | **Data:** Bitstamp/CEX.IO minute history driving a simulated V7ns ledger over 2017-2026, with injected faults: duplicate fill, missed fill, wrong side, wrong size (×10), fee charged unexpectedly, partial fill not recorded, balance API returning stale values. **Metric:** detection rate and cycles-to-detection; false halts on clean runs. **Benchmark:** base rate (no brake). **Pass:** 100% detection of faults causing > 1% equity error within one cycle; ≤ 1 false halt per simulated year at a pre-registered threshold. |
| patents_formal-H7 | Order-rate and turnover throttle: cap bot orders per day and daily traded notional at a multiple of what the V7ns target change can explain. Breach → HALTED plus alert (a Knight-type runaway-loop guard). | RTS 6 Art. 15 message limits / execution throttles; SEC 15c3-5; NautilusTrader max submit rate | P | none | yes | **Data:** simulated V7ns + sleeves order streams 2014-2026 (daily core, 5-min bars), plus injected runaway loops (resend storm, flip-flop). **Metric:** fraction of clean days that would breach caps (false halts); time to stop injected loops; max notional traded before stop. **Benchmark:** base rate. **Pass:** false halts ≤ 1/yr and every injected loop stopped before traded notional reaches 2× the day's explainable turnover. |
| patents_formal-H8 | Robustness of the core to the venue feed: compute V7ns signals on a blended multi-venue price (median of Bitstamp and Binance; later CEX.IO) instead of a single venue. Measure how often daily decisions differ. | Blended-index idea (Winklevoss family, unverified) | ? | none | yes | **Data:** Bitstamp + Binance minute → daily closes 2017-08 to 2026-11. **Metric:** % of days with a different target exposure, signal-flip rate, ΔCAGR/ΔSharpe. **Benchmark:** V7ns on its current feed. **Pass (as a robustness finding, not an edge):** decisions differ on < 2% of days and abs(ΔSharpe) < 0.05. If not, flag the core as feed-fragile and prefer the blended feed for decisions (shadow first). |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| patents_formal-R1 | Build the V0.11 money-rule bot as an explicit pre-trade control layer, one pure, unit-tested and mutation-tested function per control, run in-process before every send AND independently in the guardian (two layers, no shared code path). Controls: price collar (H1), max order value and qty, exposure ≤ approved target cap, duplicate-order check (same side/size within N minutes), orders/turnover throttle (H7), stale-data block, "risk-adding only with an approved rule" check. | safety / architecture | SEC 15c3-5; RTS 6 Art. 15; NautilusTrader RiskEngine |
| patents_formal-R2 | Three-state kill functionality: ACTIVE / REDUCING (only risk-reducing orders) / HALTED (cancel all open bot orders by clientOrderId prefix, block new ones). Integrity breaches (H1, H6, H7, R8) go to HALTED. Resume needs the owner's explicit approval; never auto-resume after a money-rule breach. Show the state and its cause on the control page. | safety | RTS 6 Art. 12; NautilusTrader TradingState; Hummingbot kill switch |
| patents_formal-R3 | Strict write-ahead intent journal: append and fsync {clientOrderId, side, qty, limit, reason, decision hash} BEFORE the API call; append ack/reject/fill after. On startup or reconnect, every intent without a terminal state is looked up at the exchange by clientOrderId before anything is re-sent. Use SQLite WAL mode for the journal. | architecture / self-repair | ARIES (Mohan et al. 1992); SQLite WAL; FIX ClOrdID |
| patents_formal-R4 | Formal order-state machine mirroring FIX OrdStatus (PendingNew, New, PartiallyFilled, Filled, PendingCancel, Canceled, Rejected, Expired, Unknown), with an alarm on any illegal transition and an "Unknown > N minutes" escalation to REDUCING. | architecture | FIX tag 39 / 11 / 43 |
| patents_formal-R5 | Event-sourced deterministic decision engine: journal all inputs (bars, balances, fills, config/version hash); decisions are pure functions. A daily self-check replays yesterday's inputs and must reproduce yesterday's decision hash; a mismatch blocks risk-adding orders and raises an alert. This also gives free audit and state rebuild after corruption. | architecture / self-repair / learning | LMAX architecture (Fowler 2011); Event Sourcing |
| patents_formal-R6 | Bounded self-repair (MAPE-K): a fixed, owner-approved playbook of safe actions (resync balances, cancel stale bot orders, restart a data feed, rotate to a backup feed, go REDUCING/HALTED), selected by rules from monitored health metrics, with every action and outcome logged as "knowledge". No self-modification of trading logic or limits. | self-repair / governance | Kephart & Chess 2003 |
| patents_formal-R7 | Per-dependency circuit breakers (CEX.IO REST, each price feed, Coin Metrics forward feed): closed / open / half-open with backoff. When a price-feed breaker is open, no risk-adding orders. Supervisor-style restarts with an intensity limit; too many restarts → HALTED plus alert. | reliability | Fowler CircuitBreaker; Nygard "Release It!"; Erlang/OTP supervisors |
| patents_formal-R8 | Change-management guard (the Knight lesson): the running code and config hash must equal the owner-approved manifest; feature flags are unique and never repurposed; dead code is deleted, not flagged off; a mismatch → HALTED. Ties into the existing 24-h wait for risk-raising changes. | process / safety | SEC Order 34-70694 (Knight); RTS 6 Arts. 5-8 |
| patents_formal-R9 | Scheduled "fire drills": periodic automated fault-injection runs on the replay venue (the H1/H6/H7 fault sets), with results and detection latency shown on the control page; a failed drill blocks the next version from going live. | process / testing | RTS 6 Art. 9 self-assessment, Art. 10 stress tests |
| patents_formal-R10 | Post-trade controls: after each fill, compare fill price with the limit and with the cross-venue reference; daily three-way reconciliation of exchange balances, exchange fill history and internal journal. Any break → REDUCING plus alert. | safety | RTS 6 Art. 17; P&L-explain practice |
| patents_formal-R11 | Patent hygiene for the knowledge library: treat patents as idea sources only. Prefer public-domain or regulatory canon, expired art and permissively licensed code; record source, license and status for each borrowed mechanism in `library.md`. Note that patents are territorial and that freedom-to-operate questions go to a lawyer (not advice). | legal / process | 35 U.S.C. §154, §41; Alice v. CLS Bank; UK PA 1977 s.60(5)(a) |
| patents_formal-R12 | Complete this domain later: allow `patents.google.com` (and `ppubs.uspto.gov`, `worldwide.espacenet.com`) in the session network, then run the 9-query worklist in Question 6 Gaps. Verify US 9,892,460 (Winklevoss) and the RTS 6 article numbers; add rows for verified patents with number, assignee, year, status, claim summary and applicability. | research process | this note (access failure) |
