# Execution and order placement for small crypto orders (10-1,000 USD): limit vs market, post-only, fill probability, slippage, markouts, API safety

Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`). Notes in English. No account data, no order ids, no amounts from the account.

**Scope.** How a small, slow, spot-only BTC bot on CEX.IO (0% measured maker and taker fee, 0.00026 BTC minimum, daily core decisions on 5-minute bars, about 85 USD, also 250 and 1,000 USD) should place, reprice, measure and safeguard its orders. Five questions: placement and repricing (fill probability vs adverse selection); measurement (implementation shortfall, markouts); cross vs rest at 0% fees; exchange-API safety; what open-source execution modules do that this bot does not.

**Already known; not redone here** (charter §3 and earlier notes):
- Market making at the touch failed (−1.34 bp per fill held-out; 93-100% pick-offs live). V7 "smart entry" (limit below the decision price) failed: 6-66 bp worse on 137 target changes. — `BTC_Bot_Live/research_V0.05/RESULTS.md` item 4; `microstructure_orderflow.md`.
- The whole execution policy is worth about 0.1-0.8 CAGR points a year: a **fidelity item, not a profit item**. — `microstructure_orderflow.md` §4, citing `roadmap_final.md`.
- CEX.IO API basics (REST/WS, seqId, 200 points/min, GTD, no documented post-only, no amend): `research_notes/קידום הבוט למטרה העיקרית/venue_execution.md`.
- Sibling hypotheses this note does **not** duplicate, only refers to: `microstructure_orderflow-H4` (delay-cost curve), `-H5` (toxicity-state maker/taker switch), `-H9` (inside +1 tick vs join), `-R1` (IOC with collar as default), `-R2` (TCA row per fill), `-R9` (order-type safety); `patents_formal-H1` (reference-price collar), `patents_formal-H5` (fill-probability model); `seasonality_calendar-H1` (clock-aware execution).

**What the bot already does (read from code this session, so the gaps below are real gaps):**
- Core executor ("chase"): a limit at best bid/ask, or 1 tick inside when the spread is more than 2 ticks; repriced only when the order is ≥ 15 min old **and** no longer at best (interval ×4 after 6 reprices); after `chase_max_hours` = 4 h the rest goes as IOC at ask × 1.003 / bid × 0.997, up to 5 tries; resting orders are GTD with `chase_gtd_h` = 2 h; an undocumented `postOnly` flag is sent only if the order-type test accepted it; a replacement is placed only after the previous order is final, and the remaining quantity is recomputed from fills. — `BTC_Bot_Live/app/livebot.py` (DEF at line 37-41, safe settings at 470, `_chases` at 3372-3433).
- Client order ids are generated per order (`bl` + sleeve prefix + id); an unanswered send is marked `unknown` and resolved later by `clientOrderId`, including the archive of finished orders. — `livebot.py` lines 292-303, 1833, 1895.
- Measurement: `markouts.py` (markouts at 1 s, 10 s, 1 m, 5 m, 1 h, 1 d against the CEX.IO mid, signed; weekly cost report), arrival mid per chase for implementation shortfall (`livebot.py` 1862, 1905), `execmodel.py` (walk-the-book cost by size from recorded books), `fills.py` (trade-by-trade audit of shadow limit levels), `execlearn.py` (wait-policy study on minute bars, chosen on 60% / reported on 40% of events).
- **Important stale parameter:** `execlearn.simulate` defaults to maker 0.15% / taker 0.25% / half-spread 1.5 bp (`execlearn.py`), and the published V0.04 study used maker 0% / **taker 0.25%** (`research_V0.04/RESULTS.md` part B). The charter (§4) now records **taker 0% measured**. Question 3 shows this flips the conclusion.

**Method and limits (read before trusting any number).**
- The shared WebSearch budget was exhausted after 3 searches in this session. WebFetch and curl could reach only GitHub-hosted files and `trade.cex.io`. arxiv.org, web.mit.edu, the Columbia GSB site, developers.binance.com, docs.cdp.coinbase.com, docs.kraken.com, freqtrade.io and nautilustrader.io were all blocked by the session's network settings. So:
  - Exchange and open-source facts come from **primary documents hosted on GitHub or trade.cex.io, read in full this session** (Binance's official spot-API repository, Hummingbot, Freqtrade, NautilusTrader, hftbacktest, ccxt, the Coinbase SDK, the CEX.IO docs).
  - Academic fill-probability claims come from **search-engine summaries of the papers' abstracts** made this session (marked "search summary"). Full texts were not read.
  - Canon items not re-opened this session are marked **[bg]** (pointers to check; no quotes or page numbers invented).
- **Grades** (charter §6): [E] out-of-sample or replicated; [P] partial, in-sample or single source; [N] tested and failed; [?] no evidence. Exchange-documentation facts are graded **[P-doc]**: one primary source, read this session, not yet confirmed by the bot's own live behaviour (docs and behaviour can differ, as the post-only case shows).

**Summary for the writer (six lines):**
1. **At 0% taker, the core should cross, not rest.** The bot's own V0.04 numbers give immediate 27.2 bp vs 3.98 bp for a 1-4 h limit when taker cost 25 bp. Remove the 25 bp and immediate costs about 2.2 bp (half-spread), below the limit's 3.98 bp. That limit figure also assumed 100% maker fills, against about 4% live (6/158). The waiting policy is now a cost, not a saving. Re-run with measured fees (H1) and make the policy depend on the live fee gap.
2. **Fill-probability modelling is a survival problem.** Censoring comes from cancels and deadlines. Hypothetical fills from bars or first-passage times are poor proxies for real fills (Lo-MacKinlay-Zhang). Fit a small survival model and calibrate it on real fills; skip deep models (H2, H3).
3. **CEX.IO's clientOrderId is documented as idempotent:** a repeat with the same id and parameters returns the first order's status, and a repeat with different parameters is rejected. So a timed-out send can be retried safely with the same id. CEX.IO documents **no cancel-on-disconnect**, so a short GTD expiry is the only exchange-side dead-man's switch. The bot's 2 h GTD is 8 times its 15-minute reprice interval (H4, R3).
4. A rate-limit breach at CEX.IO blocks the key until the next calendar minute and drops the WebSocket. WS "do" replies can be lost, and WS account events must not be used for accounting. A budgeted limiter with a reserve for cancels, and REST-based reconciliation, are required (R4, R6, R7).
5. **Open-source modules add:** move-triggered repricing (Hummingbot LIMIT_CHASER), in-flight timeouts with explicit unresolved states (Nautilus), probabilistic and queue-aware fill models in backtests (Nautilus, hftbacktest), timeout → re-place → emergency exit ladders (Freqtrade), and native post-only, peg, amend and dead-man features on bigger venues (Binance, Kraken).
6. All of this is fidelity and safety. Even the fee flip is worth roughly 2 bp per core trade, i.e. cents a year at 85 USD and well under a dollar at 1,000 USD. Its real value is a lower tracking error between the real account and V7ns, which shortens every shadow verdict.

---

## 1. Optimal limit placement and repricing for small orders: fill probability vs adverse selection

### Takeaway
The literature treats limit-order execution as a time-to-event problem. Fill time depends strongly on the limit's distance from the market and little on its size. Fills are adversely selected: the order fills mostly when the price moves through it. For a 13-1,000 USD order on a one-tick book, placement choices are few: join the touch, step 1 tick inside, or cross. The decisive quantities are the probability of a fill within the window, the markout given a fill, and the drift given no fill. Simple survival models fitted to the venue's own data are the right size of tool; deep fill models are not, at 27 core trades a year.

### Cited Findings
- **Lo, MacKinlay and Zhang (JFE 2002)**, "Econometric models of limit-order executions":
  - They model limit-order execution times with survival analysis: time to first fill and time to completion, for buys and sells.
  - Covariates: limit price, limit size, bid/offer spread and market volatility.
  - "Execution times are very sensitive to the limit price, but are not sensitive to limit size."
  - Hypothetical executions built from first-passage times or from transaction data are "very poor proxies" for actual limit-order executions.

  [P] (one study, equities, in-sample estimation; I do not know the sample period, since the full text was not read). — search summary of [MIT page](https://web.mit.edu/Alo/www/Papers/limit10.html) / [IDEAS](https://ideas.repec.org/p/nbr/nberwo/6257.html). Note: the EconPapers entry for the NBER number shows a different paper's abstract and is unreliable.
- **Le et al. (Annals of Operations Research 2021)** extend survival analysis to multiple-spell duration models for limit-order events on the ASX. [P] — search summary, [Springer](https://link.springer.com/doi/10.1007/s10479-019-03384-y)
- **Maglaras, Moallemi and Wang (Quantitative Finance 2022)**, "A deep learning approach to estimating fill probabilities in a limit order book":
  - A recurrent network estimates the distribution of time to fill given current market conditions.
  - It is motivated by an optimal-execution problem (limit vs market under a deadline).
  - Better fill predictions reduced implementation shortfall in their trading experiment.
  - They address **selection bias**: real limit orders come from heterogeneous traders, so naive fill statistics are biased (as described by a later paper).

  [P] (single study; equity LOB; numbers not retrieved). — search summary, [IDEAS](https://ideas.repec.org/a/taf/quantf/v22y2022i11p1989-2003.html); [arXiv 2307.04863](https://arxiv.org/abs/2307.04863) on the selection-bias point
- **Arroyo et al. (2023)**, "Deep attentive survival analysis in limit order books": a convolutional-transformer survival model for fill probabilities, presented as an extension of the RNN approach. [P] — search summary, [arXiv 2306.05479](https://arxiv.org/abs/2306.05479)
- **Cont and de Larrard ("Price dynamics in a Markovian limit order market", arXiv 2011)**:
  - A reduced-form model tracks only the queue sizes at the best bid and ask (Level I), with Markovian arrivals of market orders, limit orders and cancellations.
  - The next price move is up if the ask queue empties before the bid queue, so the probability of an up-move and the time to the next move follow from queue sizes and order-flow rates.
  - A follow-up gives heavy-traffic and diffusion limits.

  [P] (theory; tractable but stylized). — search summary, [arXiv 1104.4596](https://arxiv.org/abs/1104.4596); [arXiv 1202.6412](https://arxiv.org/abs/1202.6412)
- **Queue-position modelling in practice (hftbacktest):**
  - A resting order fills in full only if the trade price goes strictly through it, or if it is at the front of the queue when a trade prints at its price.
  - Without market-by-order data the queue position must be modelled. The **RiskAverseQueueModel** assumes all cancellations happen at the tail, so the order advances only on trades at its price; it is "the most conservative".
  - **ProbQueueModel** splits cancellations before and after the order with a probability function f of queue position (f(0) = 0 at the head, f(1) = 1 at the tail; power and log variants). It follows Rigtorp's 2013 estimation method.
  - The docs warn that replay backtests assume no impact, and that "you must test it in a live market … and adjust your backtesting based on the discrepancies".

  [P-doc] — [hftbacktest order_fill.rst](https://github.com/nkaz001/hftbacktest/blob/master/docs/order_fill.rst); [Rigtorp 2013](https://rigtorp.se/2013/06/08/estimating-order-queue-position.html) (linked from those docs, not opened)
- **Canon [bg] (not re-opened):**
  - Avellaneda-Stoikov (2008): fill intensity decaying exponentially with distance, λ(δ) = A·e^(−kδ).
  - Cartea, Jaimungal and Penalva, *Algorithmic and High-Frequency Trading* (2015): optimal posting with limit orders plus market orders when behind schedule.
  - Guéant, Lehalle and Fernandez-Tapia (2012): optimal liquidation with limit orders.
  - Moallemi and Yuan: the value of queue position.
  - Harris (1998): optimal dynamic order submission under a deadline.
  - Handa and Schwartz (JF 1996): limit-order profitability depends on the cost of non-execution.
  - Linnainmaa (JF 2010): individual investors' limit orders are adversely selected, which biases inferences about their skill.
- **Crypto maker markouts (earlier note).** Maker fill markouts on Bybit, Binance USD-M and Hyperliquid average about −0.48 bp before rebates: −0.72 bp at the touch, −0.33 bp at the 5th level, where fills are far rarer. On CEX.IO, while arbitrageurs were present, 60 s markouts were −0.8 to −6.9 bp. [P] — `microstructure_orderflow.md` §3 (sources there)
- **The bot's own fill evidence:**
  - 6 maker fills out of 158 resting orders (about 4%). — `venue_execution.md` §4
  - A buy 5 bp under the open filled within 60 min 80.2% of the time on Bitstamp minutes vs 75.1% on CEX.IO minutes. Bitstamp overstates CEX.IO fills. — `microstructure_orderflow.md` §5
  - V0.04 part B *simulated* 100% maker fills for 1-24 h windows on 27 held-out core events. — `research_V0.04/RESULTS.md`

  [E] (measured, small n)
- **CEX.IO placement facts:**
  - Tick 0.1 USD (pricePrecision 1).
  - No amend: a reprice is a cancel plus a new order, losing time priority.
  - Up to 50 active maker orders.
  - No documented post-only. ccxt's CEX.IO connector declares `createPostOnlyOrder: False`, `timeInForce PO: False` and `selfTradePrevention: False`, and generates `clientOrderId` as a UUID.

  [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/); [ccxt cex.py](https://github.com/ccxt/ccxt/blob/master/python/ccxt/cex.py). Note: ccxt lists `FOK: True` for CEX.IO, which conflicts with the official docs (GTC, IOC, GTD only).

### Inferences
- **Placement menu for this bot.** With a $0.1 tick (about 0.1 bp), "1 tick inside" costs nothing and buys front-of-queue. The bot already does this when the spread exceeds 2 ticks. Deeper placement (−2 to −10 bp) is "smart entry", which already failed for the core. Remaining choices: (a) cross now; (b) a short inside-limit window, then cross; (c) for passive sleeves, the repricing rule.
- **Reprice on events, not a clock.** A timer that reprices only when the order is ≥ 15 min old and off-best leaves the order stale for up to 15 minutes after the market moves away. The industry default is to reprice when the market moves away by more than a threshold (Hummingbot LIMIT_CHASER, Q5). On CEX.IO every reprice also loses queue priority, so repricing **toward** the market (the price comes back) should not trigger, which is what Hummingbot does. Testable (H5).
- **Fill models must be calibrated, not assumed.** LMZ's "very poor proxies" warning applies directly. The bot's execlearn uses a minute-bar trade-through rule; V0.04 B therefore gave 100% maker fills against 4% live. Until a model is calibrated on real fills (FillAudit levels and real orders), every maker-policy simulation overstates the value of waiting (H3).
- **Right-sized estimator.** Kaplan-Meier curves per distance bucket, then a Cox or log-logistic model with spread, short-horizon volatility, hour and regime covariates. Score with the integrated Brier score / calibration on held-out months. Deep survival models (MMW, Arroyo) need millions of orders; the bot has hundreds of synthetic and tens of real ones (H2).
- **Cont-de Larrard / queue imbalance** gives the right intuition: a thin own-side queue against a thick opposite queue means the next move is likely through you, so a fill is likely and toxic. But CEX.IO OBI predicts only 0.1-0.3 bp in 5 s, below the tick (already [N] as tradable). Not worth a separate rule at a 10 s poll.

### Gaps
- Full texts of LMZ, MMW, Arroyo and Cont-de Larrard were not read (hosts blocked): no sample periods or effect sizes are given here.
- No published fill-probability study on a small crypto spot venue was found. The bot's recordings are the only evidence.
- CEX.IO queue priority rules (price-time?) are not documented in the parts searched.

---

## 2. Implementation shortfall and markout measurement: how professionals measure execution quality

### Takeaway
The standard decomposition is Perold's implementation shortfall: the gap between a paper portfolio traded at the decision price and the real one. It splits into delay, trading cost (spread, impact), fees and the opportunity cost of what was not filled. Markouts (the signed move of a reference price at fixed horizons after each fill) measure adverse selection. For this bot the benchmark price should be the **V7ns decision price**, not only the arrival mid. The non-fill leg must be priced, and results need confidence intervals and a minimum detectable effect, because 14-27 core trades a year cannot resolve 1-2 bp.

### Cited Findings
- **Implementation shortfall used as the evaluation metric for fill models.** Maglaras-Moallemi-Wang judge better fill-probability estimates by the reduction in implementation shortfall of an execution strategy. [P] — search summary, [IDEAS](https://ideas.repec.org/a/taf/quantf/v22y2022i11p1989-2003.html)
- **Canon [bg]:**
  - Perold (1988, Journal of Portfolio Management), "The implementation shortfall: paper versus reality": the paper-portfolio benchmark, with delay, trading and opportunity-cost components.
  - Almgren and Chriss (2001): the cost-risk frontier.
  - Kissell, *The Science of Algorithmic Trading and Portfolio Management* (2013): pre-trade estimates vs post-trade TCA.
- **Markouts as the adverse-selection measure** (earlier note): limit orders are adversely selected when informed counterparties fill them just before prices move against the order, and markouts measure this. — `microstructure_orderflow.md` §3 ([arXiv 2612.12087](https://arxiv.org/html/2612.12087), earlier note)
- **Backtest-vs-live discrepancy is the calibration target.** hftbacktest says that after replay backtests "you must test it in a live market with real market participants and adjust your backtesting based on the discrepancies". Nautilus exposes `prob_fill_on_limit` (default 1.0) and `prob_slippage` (default 0.0) for L1 data, and a `liquidity_consumption` switch so that the same displayed size cannot fill several simulated orders. [P-doc] — [hftbacktest](https://github.com/nkaz001/hftbacktest/blob/master/docs/order_fill.rst); [Nautilus fill models](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md)
- **Freqtrade's backtest assumptions** are explicit: limit orders fill once the price reaches the level (or time out under `unfilledtimeout`), and market orders fill on order-book volume "with a maximum slippage of 5%". [P-doc] — [Freqtrade configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md)
- **What the bot measures today:**
  - Markouts at 1 s to 1 d against the **CEX.IO mid**, sampled from a 15 s book (so "1 s" and "10 s" are really the next sample).
  - A weekly report: fill rate, maker share, fee per filled dollar, markouts by horizon, the missed move of cancelled orders, and the paper assumption (maker 0.15% + slippage 0.05%) vs the measured cost.
  - Shortfall against the arrival mid.

  [E] (code read). — `BTC_Bot_Live/app/markouts.py`; `livebot.py` 1862, 1905
- **Power (internal):** live, only about a 10 bp effect at a 5-minute wait shows within a year. With one synthetic paired order an hour in the replay venue, a 5 bp question settles in days and a 2 bp question in 1-3 months. [E] (internal) — `microstructure_orderflow.md` §4, citing `self_improving_loop.md`

### Inferences
- **Standard for this bot (design, not tested).** For each core target change, record:
  1. **Decision price P_d:** the reference mid at the V7ns decision (00:05 UTC bar close). This is what the paper V7ns is credited with.
  2. **Arrival price P_a:** the reference mid when the first child order is sent. Delay cost = P_a − P_d (signed by side).
  3. **Execution cost:** the volume-weighted fill price minus P_a. Split into half-spread paid or earned, and the move during the resting window.
  4. **Opportunity cost** of the unfilled part: the reference move from P_d to the price at which it was finally filled, or to the next decision if it never filled.
  5. **Fees:** from the fill report (`feeAmount` plus `tradingFeeBalanceAmount`).
  6. **Markouts** of each fill against the **composite reference** (not the CEX.IO mid, which goes stale) at 1 m, 5 m, 1 h, 24 h. The 24 h horizon matches the decision horizon.

  Sum per month with day-block bootstrap CIs, and print the **minimum detectable effect** for the month's n. The bot has pieces 2, 3 (partly), 5 and 6 (against the CEX.IO mid). Missing: the P_d anchor, the delay component, the opportunity-cost leg for partially filled chases, and the composite reference. This extends `microstructure_orderflow-R2`.
- **Paired counterfactual logging** gives a variance-reduced comparison with no extra orders. For every resting order, log at the same instant what an immediate IOC at the touch would have paid (P_a ± half-spread). The per-trade difference "rest − take" is a paired statistic, so the policy question (Q3) can be answered from live trades far faster than from unpaired averages. Combined with the replay venue's hourly synthetic pairs, this is the practical TCA loop.
- **Pre-trade vs post-trade.** `execmodel.py` already estimates crossing cost by size and hour from recorded books. Comparing that estimate with realized cost each month gives a pre-/post-trade calibration (Kissell [bg]). A persistent gap means the cost model used in research is wrong.
- **Why the composite reference matters:** CEX.IO's mid can freeze for minutes (the November 2026 episode, `microstructure_orderflow.md` §5), which makes markouts against it meaningless at exactly the times that matter.

### Gaps
- No industry markout or TCA standard document (FMSB, FX Global Code, FIX TCA) could be fetched; the search budget ran out. The standard above rests on canon [bg] and practice.
- No published crypto TCA benchmark for orders under 1,000 USD was found.

---

## 3. When should a daily core cross the spread vs rest, given 0% fees on both sides?

### Takeaway
At a zero fee gap, resting can save at most the half-spread (about 1-2 bp on CEX.IO) on the fraction of orders that fill. It pays adverse selection on those fills and drift on those that do not, and for a trend follower that drift is positive by construction: non-fills happen when the price runs away. The bot's own published numbers already imply that, once the 25 bp taker fee is gone, **immediate execution (limit IOC at the touch with a reference collar) beats the current 4-hour maker-first policy**, by roughly 2 bp per core trade even under the study's optimistic 100% maker fill rate. Make the choice depend on the live fee gap g = f_taker − f_maker: rest only when g exceeds a break-even g* that H1 measures.

### Cited Findings
- **V0.04 part B** (66 V7 target changes Jan 2022-Nov 2026; 39 for choosing, 27 for reporting; half-spread 2.2 bp). Mean cost per core trade on the 27 held-out events at maker 0% / taker 0.25%:

  | Policy | Cost (bp) |
  |---|---|
  | Immediate | 27.2 |
  | 15-min limit then immediate | 12.72 (70% maker) |
  | 1 h, 4 h (current) or 24 h limit | 3.98 (100% maker) |

  [E] (internal, held-out 40%, small n, no CI reported). — `BTC_Bot_Live/research_V0.04/RESULTS.md` part B
- **The charter now records measured taker = 0%** (declared 0.25%). [E] (internal measurement) — `00_charter.md` §4
- **The simulator still defaults to maker 0.15% / taker 0.25% / half-spread 1.5 bp**, and its fill rule is a minute-bar trade-through at the best price, repriced every 15 min. [E] (code) — `BTC_Bot_Live/app/execlearn.py`
- **Smart entry:** a limit below the decision price cost 6-66 bp more than a limit at the decision price; "V7 buys into strength and the dip does not come". [E] (internal) — `research_V0.05/RESULTS.md` item 4
- **Almgren-Chriss with alpha decay [bg]:** with negligible impact and drift in the trade's direction, the optimal schedule front-loads. Cartea-Jaimungal [bg]: post limit orders but use market orders when behind schedule. Harris (1998) and Handa-Schwartz (1996) [bg]: the cost of non-execution decides whether limit orders pay.
- **Freqtrade's "other side" pricing:** pricing at the opposite side of the book "often guarantees quicker filled orders, but the bot can also end up paying more", and it "behaves similar to a market order (however with a maximum price)". This is the marketable-limit idea. [P-doc] — [Freqtrade pricing.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/pricing.md)
- **CEX.IO market orders** are IOC only, and the platform "may partially execute market orders based on system constraints". [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/)
- **Live maker fill rate about 4% (6/158)** vs 100% simulated in V0.04 for 1-24 h windows. — `venue_execution.md` §4; `research_V0.04/RESULTS.md`

### Inferences
- **The flip, worked from the bot's own numbers:**
  - At taker 0.25%, immediate = 25 bp fee + 2.2 bp half-spread = 27.2 bp. At taker 0%, immediate ≈ 2.2 bp.
  - The 1-4 h limit cost 3.98 bp with zero maker fee. That is drift and repricing cost, with 100% fills assumed.
  - So at 0%/0% immediate is cheaper by about 1.8 bp per core trade, **before** correcting the limit's fill rate from 100% down toward the live 4%, which can only make the limit worse (more fallback crossings after the price has run).
  - This is an inference from in-sample numbers on 27 events. It is not significant on its own, and it must be re-run (H1).
- **Decision rule (pre-set form).** Choose W (minutes resting before crossing) to minimize
  `E[cost(W)] = P_fill(W)·(f_m + AS) + (1 − P_fill(W))·(D_nf(W) + s/2 + f_t)`,
  against `cost(0) = s/2 + f_t`, where:
  - AS = mean adverse markout given a fill (≥ 0);
  - D_nf(W) = mean drift in the trade's direction given no fill by W (≥ 0 for a trend follower);
  - s/2 = half-spread.

  With f_t = f_m, resting wins only if P_fill·s/2 > P_fill·AS + (1 − P_fill)·D_nf. This requires a high fill probability, low toxicity and almost no drift. On CEX.IO's evidence (4% fills; −0.8 to −6.9 bp markouts while arbitrageurs were active; 6-66 bp drift against waiting buyers), that combination is rare. The break-even fee gap is `g* = [P_fill·(AS − s/2) + (1 − P_fill)·D_nf] / P_fill`, the extra taker fee that would make waiting worthwhile. H1 estimates it.
- **Default for the core at 0%/0%:** an immediate limit IOC at the touch, collared against the composite reference (`patents_formal-H1`), sized to the visible touch. Use a short inside-limit window (≤ 5 minutes) only under a low-toxicity state (`microstructure_orderflow-H5`), and only if H1 shows D_nf is flat at that horizon (`microstructure_orderflow-H4`).
- **Fee-gap switch.** The 0% taker may be promotional or held in a "trading fee balance" (`venue_execution.md` §1). The rule should read `get_my_current_fee` daily (per TIF, see Q4) and automatically fall back to maker-first when g > g*. This is a rule-bot candidate for V0.11 (R1).
- **Second benefit, larger than the bp:** crossing at the decision removes a 0-4 h gap between the real account and the paper V7ns. This lowers tracking error, which directly shortens the shadow and attribution verdicts the system relies on. That matters more than the about 0.03-0.05% a year (about 2 bp × 14-27 core trades), which is cents at 85 USD and under 50 cents at 1,000 USD.
- **Scaling to 1,000 USD:** the touch on CEX.IO has held about 500 USD at the best ask (`microstructure_orderflow.md` §5, citing `market_making.md`). A 1,000 USD IOC would walk past the first level. Either cap the IOC at the visible touch and send the rest in the next poll(s), or slice 2-4 times over minutes (H7). At 85 USD there is one slice and no question.
- **Outside the box (venue open).** On a venue with native post-only and a maker rebate (not available at retail tiers on big venues), the calculus would shift. At this size, fees on Binance or Kraken (0.10-0.80%, `venue_execution.md` §2) dwarf any execution refinement. Zero-fee CEX.IO plus immediate crossing is the cheapest combination found.

### Gaps
- No CI was reported for V0.04 part B; the significance of the 1.8 bp difference is unknown.
- D_nf (drift given no fill) has never been measured directly. `microstructure_orderflow-H4` measures unconditional drift, which understates the non-fill selection effect.
- Whether CEX.IO's 0% taker applies to IOC Limit orders as well as Market orders, and to weekends (`perWeekend` schedule), is unverified.

---

## 4. Exchange-API safety: client order ids, idempotent retries, GTD/expire times, cancel-on-disconnect, rate limits; CEX.IO specifics

### Takeaway
CEX.IO documents the two properties a small bot needs most:
- **idempotent `clientOrderId`** within "a reasonable period";
- **exchange-side expiry** through GTD `expireTime`.

It documents no cancel-on-disconnect or dead-man's switch, no post-only and no amend. A rate-limit breach locks the key until the next calendar minute. WebSocket replies can be lost, and WS account events are not for accounting. Bigger venues document stronger primitives (Binance: post-only `LIMIT_MAKER`, pegged BBO orders, amend-keep-priority, self-trade prevention, an explicit "status unknown" rule for 5xx; Kraken: a dead-man's switch). The safest CEX.IO pattern:
- write-ahead the client id;
- on timeout, query by id, then resend the identical request;
- keep GTD expiry just above the reprice interval;
- run a points budget with a cancel reserve;
- reconcile through REST.

### Cited Findings
**CEX.IO (official docs, read in full this session):**
- **Idempotent client ids.** CEX.IO "protects multiple placing of orders with the same clientOrderId for a reasonable period of time":
  - If a new order repeats the clientOrderId **and** the other parameters, CEX.IO "places only the first order and returns the status of such an order" to the second and later requests.
  - If the clientOrderId repeats with **different** parameters, it "processes only the first order and rejects" the others.
  - After "a significant period of time" the same id can be accepted again; "It's the Client's responsibility to control unique indication of clientOrderIds."
  - If no response arrives to a new-order request, "the Client can query the current status of the order by using Get My Orders Request with the clientOrderId parameter".
  - Querying a duplicated id returns all orders with that id.

  [P-doc] — [CEX.IO docs, "New Order" and "Duplicated clientOrderIds"](https://trade.cex.io/docs/)
- **Order statuses:** PENDING_NEW, NEW, PARTIALLY_FILLED, FILLED, EXPIRED, REJECTED, PENDING_CANCEL, CANCELLED. GTD orders "remain open till … the time reaches the moment specified in ExpireTime" and can be partially executed. [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/)
- **No cancel-on-disconnect.** A full-text search of the docs for "disconnect" finds only WebSocket `disconnected` events (rate limit, bad method), and no session-bound cancel or dead-man timer. Earlier note: no post-only, no amend/replace. [P-doc] (absence of evidence) — [CEX.IO docs](https://trade.cex.io/docs/); `venue_execution.md`
- **Rate limits:**
  - Private calls are capped at 200 points/min per key, shared by REST and WebSocket. A breach returns 429.
  - On WS, a breach brings an error, then a `disconnected` event and a closed connection. CEX.IO "will continue to serve Client starting from the next calendar minute".
  - Public calls: 100 points/min per IP.

  [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/)
- **WebSocket caveats:**
  - "WebSocket API does not support message resending functionality … Connection might be terminated right after the 'do' request … Client should take necessary actions to find out the result" (for example, request account status or transaction history).
  - "Accounts events in WS API should not be used by Client for building own accounting", because missed messages are not resent.
  - Calling an unsupported method closes the connection.
  - Timestamp error text: "Timestamp is not in 20sec range" (WS). The REST timestamp must be within 30,000 ms (earlier note).

  [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/); `venue_execution.md`
- **Open-order caps:** 20 active taker and 50 active maker orders; reject reason "Too many active orders" (code 437 in the example). [P-doc] — [CEX.IO docs](https://trade.cex.io/docs/)
- **Hidden legacy text in the same page.** Inside an HTML comment, which is not displayed and is therefore **not authoritative**, older text says:
  - "There may be different commission rates for different TimeInForce types";
  - "Some TimeInForce types may be restricted to some Clients/Symbols";
  - a default limit of "300 requests per minute";
  - a "Floating commission" in which a higher maximum commission gives "more options to route Client's order, and thus the more liquidity".

  This, together with the `X-AGGR-*` auth headers, suggests the platform aggregates or routes liquidity. [?] (commented-out text; checked this session by locating the text inside `<!-- … -->` in the page source) — [CEX.IO docs page source](https://trade.cex.io/docs/)
- **ccxt's CEX.IO connector:** `rateLimit` 300 ms (about 200 calls/min), a per-endpoint cost table (`do_my_new_order` 1, cancel-all 5), UUID `clientOrderId`, no post-only, no STP. [P-doc] — [ccxt cex.py](https://github.com/ccxt/ccxt/blob/master/python/ccxt/cex.py)

**Other venues (primary docs on GitHub):**
- **Binance spot:**
  - "HTTP 5XX … It is important to NOT treat this as a failure operation; the execution status is UNKNOWN and could have been a success."
  - On a backend timeout (−1007): "Send status unknown; execution status unknown"; if the order is absent from the user data stream, query it.
  - `newClientOrderId` is "a unique id among open orders"; the same id is accepted again only after the previous order is filled. This is uniqueness, not CEX.IO-style dedupe of retries.
  - HTTP 409 when a cancelReplace partially succeeds. `recvWindow` defaults to 5,000 ms (max 60,000), with the advice to use 5,000 or less.
  - `LIMIT_MAKER` is "rejected if the order immediately matches and trades as a taker … also known as a POST-ONLY order".

  [P-doc] — [Binance spot rest-api.md](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md)
- **Binance pegged orders:** `pegPriceType` PRIMARY (best price on the same side, joining the queue) or MARKET (best opposite price), with offsets by price level. They are "limit orders with the price derived from the order book", also called BBO orders. [P-doc] — [pegged_orders.md](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/pegged_orders.md)
- **Binance Order Amend Keep Priority:** reducing quantity in place keeps time priority. Cancel-replace loses it ("The new order executes after existing orders at the same price"). [P-doc] — [order_amend_keep_priority.md](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/order_amend_keep_priority.md)
- **Binance self-trade prevention modes:** EXPIRE_TAKER, EXPIRE_MAKER, EXPIRE_BOTH, DECREMENT, NONE. [P-doc] — [stp_faq.md](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/stp_faq.md)
- **Kraken dead-man's switch** `CancelAllOrdersAfter`: cancels all orders after a timeout in ms (0 disables; ccxt rejects timeouts > 86,400,000 ms). [P-doc] (via ccxt code, which links Kraken's doc page; Kraken's own page was blocked) — [ccxt kraken.py](https://github.com/ccxt/ccxt/blob/master/python/ccxt/kraken.py); [Kraken doc link](https://docs.kraken.com/api-reference/trading/cancel-all-orders-after-x) (not opened)
- **ccxt unified behaviour:**
  - `cancelAllOrdersAfter(timeout)` where supported.
  - A cancel "might hit an already-closed order" (OrderNotFound), and `OperationFailed` means the order "might or might not have been canceled".
  - The built-in limiter is a leaky bucket by default, with an optional rolling window.

  [P-doc] — [ccxt Manual](https://github.com/ccxt/ccxt/blob/master/wiki/Manual.md)
- **Coinbase Advanced (official Python SDK):** orders carry `client_order_id`; an empty string "will auto generate a unique client_order_id per call". Whether Coinbase dedupes retries was not verified. [P-doc] — [coinbase-advanced-py README](https://github.com/coinbase/coinbase-advanced-py/blob/master/README.md)

### Inferences
- **CEX.IO's documented dedupe allows a safe retry protocol** (better than Binance's open-order uniqueness):
  1. Create the client id and persist it with the full parameters **before** sending (write-ahead).
  2. On timeout or 5xx, treat the outcome as UNKNOWN (Binance's principle) and query by client id.
  3. If not found after a few seconds, resend the **identical** request with the **same** id. The docs say a duplicate returns the first order's status rather than placing a second order.
  4. Never issue a new id for the same intent until a terminal status (or "not found" across open and archive after the dedupe window) is confirmed.

  The bot already does steps 1-2 (it resolves `unknown` by client id). Step 3 is not documented as used. The "reasonable period" is unspecified, so the resend should happen within seconds, not minutes.
- **GTD as the dead-man's switch.** With no cancel-on-disconnect, the only protection for resting orders when the Windows PC sleeps, loses power or loses the network is `expireTime`. The bot reprices every 15 min (60 min after 6 reprices) but sets GTD at 2 h, so an outage can leave a stale order resting for up to 2 h, a free option for faster traders (toxic-arbitrage logic, `microstructure_orderflow.md`). Setting expireTime = next reprice + about 5 min costs nothing, since the order is re-sent anyway. Quantify the exposure (H4); adopt as a rule (R3).
- **Rate-limit design.** A breach blocks everything, cancels included, until the next calendar minute. So: a budget well under 200 (for example 150 points/min), a reserved slice for cancels and cancel-all (5 points), no bursts late in the minute, and a circuit breaker that stops new orders when the budget is low. Nautilus lets cancels bypass its risk throttles (Q5); the CEX.IO equivalent is a reserve.
- **Accounting from REST, data from WS.** Since CEX.IO says WS account events are not for accounting, all balances and fills used for P&L and state must come from REST queries (orders by client id, transactions history), with WS only for book data and hints.
- **Clock discipline.** REST allows 30 s of skew and WS 20 s. A Windows PC's clock can drift, so compare with server time (from responses) and alert above about 5 s (R5).
- **Fee per TIF.** The hidden text hints that commission can differ by TimeInForce. The bot's resting orders are GTD and its crossings are IOC, so the fee test should cover GTD and IOC Limit orders, not only GTC (H6).
- **If the venue is opened:** Binance's LIMIT_MAKER (true post-only), PRIMARY peg (native join-best), amend-keep-priority and STP, plus Kraken's dead-man's switch, would each replace bot code and remove failure modes. At this size, the fee difference outweighs these features (`venue_execution.md` §3).

### Gaps
- The length of CEX.IO's clientOrderId dedupe window ("reasonable period") is not stated.
- No CEX.IO statement on queue priority, self-trade prevention, or whether an order resting at GTD expiry can still fill in the final second.
- Coinbase's and Kraken's official doc pages were blocked; their facts come from an official SDK README and ccxt code.

---

## 5. Execution modules in Hummingbot, Freqtrade and NautilusTrader (plus hftbacktest and ccxt): what they do that this bot does not

### Takeaway
The mature frameworks converge on a few execution primitives:
- an explicit **execution-strategy enum per order** (limit, post-only limit, market, chaser, TWAP);
- **event-driven repricing** with a threshold;
- **timeout ladders** (cancel → re-place at the new price → emergency exit);
- **in-flight state tracking** with timeouts and explicit unresolved states;
- **runtime reconciliation** against the venue;
- **fill models with probabilities and queue positions** for backtests.

This bot already has the core safety habits: replacement only after the cancel resolves, remaining quantity recomputed, unknown sends resolved by client id. It lacks move-triggered repricing, a calibrated fill model, an expiry tied to the reprice interval, and a per-order policy tag for attribution.

### Cited Findings
- **Hummingbot OrderExecutor** (strategy v2):
  - `ExecutionStrategy` ∈ {LIMIT, LIMIT_MAKER, MARKET, LIMIT_CHASER}.
  - LIMIT_CHASER takes `distance` (the order price = market × (1 ∓ distance)) and `refresh_threshold`. The order is renewed only when the market moves **away** from it by more than threshold × price (for a buy: current − order price > current × threshold).
  - A renewal "request[s] cancellation of the current order and let[s] control_order place the replacement once the cancel RESOLVES". The code notes that placing the replacement immediately had made "fills-during-cancel" vanish, so the replacement was sized without them and re-ordered quantity already bought.
  - Renewals order only the remaining quantity. Failures are retried up to `max_retries` = 10.

  [P-doc] (code) — [order_executor.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/order_executor/order_executor.py); [data_types.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/order_executor/data_types.py)
- **Hummingbot PositionExecutor `TripleBarrierConfig`:** stop loss, take profit, `time_limit` and trailing stop. Each barrier has its own order type: the open defaults to LIMIT, take profit to MARKET, and time-limit exits must be MARKET. Barriers can be scaled by a volatility factor. [P-doc] — [position_executor/data_types.py](https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/position_executor/data_types.py)
- **Freqtrade:**
  - `unfilledtimeout.entry` cancels an unfilled entry. `unfilledtimeout.exit` cancels and "repeat[s] at current (new) price, as long as there is a signal". `exit_timeout_count` triggers an emergency exit (market by default) after N exit timeouts.
  - `entry_pricing.price_side` (same/other), `order_book_top` (use the N-th level), `price_last_balance` (interpolate between the side price and the last trade), `check_depth_of_market` (`bids_to_ask_delta` veto).
  - `order_time_in_force` includes PO (post-only).
  - `adjust_order_price()` is called per new candle to cancel and replace. If the cancel fails, the order is not replaced, and partially filled orders are not replaced.

  [P-doc] — [configuration.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/configuration.md); [pricing.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/includes/pricing.md); [strategy-callbacks.md](https://github.com/freqtrade/freqtrade/blob/develop/docs/strategy-callbacks.md)
- **NautilusTrader:**
  - **In-flight checks.** The live node monitors in-flight orders for delays beyond a threshold. After the retries run out: SUBMITTED → rejected with `INFLIGHT_TIMEOUT`; PENDING_CANCEL / PENDING_UPDATE resolve locally or stay unresolved, depending on policy.
  - The default `submission_recovery_policy` is `RetainUnresolved`: "no order closes on a timeout alone".
  - Periodic open-order checks use a 60-minute default lookback. The node also audits its own order books against the venue's public books.

  [P-doc] — [reconciliation_runtime.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md)
- **Nautilus orders and risk:**
  - Order states include EMULATED and RELEASED; the emulator runs order types the venue lacks locally, using only MARKET and LIMIT at the venue.
  - `OrderRejected.due_post_only` is true only when venue evidence proves a post-only rejection.
  - Denial reasons include `MISSING_EXPIRE_TIME` and `EXPIRE_TIME_IN_PAST` for GTD orders.

  [P-doc] — [orders/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/orders/index.md); [execution/index.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md)
- **Nautilus TWAP:**
  - Parameters `horizon_secs` and `interval_secs`. The first slice goes immediately; the quantity is divided over floor(horizon/interval) slices, rounded down to the size increment.
  - A remainder below the instrument minimum joins the last slice. If a slice would be below the minimum, the whole order goes at once.

  [P-doc] — [algorithms.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/algorithms.md)
- **Nautilus fill models:**
  - `prob_fill_on_limit` (touched limit fills with this probability; default 1.0) and `prob_slippage` (L1 one-tick slippage; default 0).
  - `liquidity_consumption` stops the same displayed size from filling several simulated orders.
  - Built-in models include `CompetitionAwareFillModel` (only a fraction, default 0.3, of the displayed best size is available), `SizeAwareFillModel` and `MarketHoursFillModel`.

  [P-doc] — [fill-models.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md)
- **hftbacktest** queue models (RiskAverse; ProbQueue with power/log functions) and its strict fill conditions: see Q1. [P-doc] — [order_fill.rst](https://github.com/nkaz001/hftbacktest/blob/master/docs/order_fill.rst)
- **Earlier repository note:** the Nautilus RiskEngine as a synchronous pre-trade gate (cancels and queries bypass it); Freqtrade protections; Hummingbot kill switch. — `oss_bots_architecture.md` Q1 (not repeated)

### Inferences
**What this bot does not have (from the comparison):**
1. **Move-triggered repricing with a one-sided threshold.** Hummingbot reprices when the market moves away; the bot reprices on a 15-min clock if off-best. Relevant only to the passive sleeves (harvest, bid, swing) if the core moves to immediate execution (H5).
2. **A timeout ladder ending in a decision, not a fixed clock.** Freqtrade re-places exits at the new price while the signal still holds and escalates to an emergency exit after N timeouts. The bot's 4 h then IOC is a fixed ladder; at 0%/0% the ladder should be short or absent for the core (H1).
3. **Exchange-side expiry validated against the policy.** Nautilus denies a GTD order without an expiry or with one in the past; the bot's GTD is 8 times its reprice interval (H4, R3).
4. **Explicit in-flight timeouts and an "unresolved" state** that never closes on a timeout alone, plus a periodic own-order audit against the venue. The bot resolves `unknown` sends by client id. Whether it runs a periodic runtime audit of open orders (not only at startup, V0.08-3) should be confirmed, and kept as a regression test (R6).
5. **Probabilistic and queue-aware fill models** in research: Nautilus `prob_fill_on_limit` < 1, CompetitionAware, hftbacktest RiskAverse. The bot's research uses a deterministic trade-through rule. Report every maker-policy result under at least three fill models (R9).
6. **A per-order execution-policy tag** (Hummingbot's enum), so that fills, markouts and shortfall can be attributed per policy and per sleeve. The bot logs `alt_px` for the shadow `inside_peg` policy; a general tag would make every live order a labelled policy sample (R10).
7. **TWAP remainder rules** (remainder joins the last slice; whole order if a slice is below the minimum). The bot's `exec_split` (off by default) cuts only the first slice. Nautilus's rule is a clean template for avoiding sub-minimum dust at 250-1,000 USD (H7, R12).

**Things the bot already does as well as or better than the frameworks:**
- replacement only after the cancel is final, with the remaining quantity recomputed (the Hummingbot bug fix);
- client-id resolution of unknown sends;
- a live test of the post-only flag before trusting it;
- markouts and a weekly cost report.

These should be locked in as tests in the V0.11 rule-bots.

### Gaps
- Hummingbot's and Freqtrade's documentation sites were blocked; only code and repository docs were read. Hummingbot's TWAP and DCA executors were not read.
- No framework publishes evidence that its execution defaults improve P&L; these are engineering conventions ([?] as alpha, [P-doc] as behaviour).

---

## Candidate hypotheses

Benchmarks:
- profit: V7ns and hold (here mostly through tracking error to paper V7ns);
- prediction: base rate (for fill models);
- execution: the current policy and immediate execution.

Every historical pass is a **screen only**, because the held-out year is in-sample for new questions (charter §6). Promotion needs a forward shadow (replay venue and paired logging) with pre-set evaluation dates, then owner approval and the 24-hour wait.

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| execution_small-H1 | **Fee-gap flip.** At the measured 0%/0% fees, immediate execution of core target changes (limit IOC at the touch, collared to the composite reference) costs less than the current maker-first chase (join or inside, 15-min reprice, 4 h fallback). The break-even fee gap g* = f_taker − f_maker above which waiting pays is a few bp. Distinct from `microstructure_orderflow-H4`: it prices the non-fill leg and the fee gap, and re-runs the bot's own V0.04 study at the new measured fee. | `research_V0.04/RESULTS.md` B (27.2 vs 3.98 bp at 25 bp taker); `execlearn.py` (stale 0.15%/0.25% defaults); Almgren-Chriss, Harris 1998, Handa-Schwartz 1996 [bg]; V0.05 smart entry | P (internal, in-sample, n = 27 held-out) | none | yes | **Data:** frozen-engine V7ns target changes 2016-2025 plus the 66 events of 2022-01 to 2026-11 (V0.04); Bitstamp minutes; half-spread per event from CEX.IO bid/ask minutes (`alt_day`, 2024-09-30 onward), else 2.2 bp. Re-run `execlearn.simulate` with maker = taker = 0, under three fill rules: strict trade-through; through by ≥ 5 bp; trade-through × P = 0.25. **Metric:** mean implementation shortfall vs the decision price (bp), split into fill and non-fill legs, with day-block bootstrap CI; tracking error of real vs paper V7ns. **Benchmark:** current policy (h4), 1 h, and paper V7ns (zero-cost fill at the decision). **Pass (pre-set):** immediate ≤ h4 on the 40% held-out events under ≥ 2 of 3 fill rules; report g*. One descriptive trial, counted. **Action if pass:** default core = immediate while the live g < g* (shadow first). |
| execution_small-H2 | **Survival fill-probability model** for minimum-size limits on CEX.IO: P(fill ≤ W given distance δ, spread, short-horizon volatility, hour, weekend, arbitrageur regime), from Kaplan-Meier and Cox / log-logistic AFT, with cancels and deadlines as censoring. Feeds H1, H5 and the sleeves. Concrete estimator for `patents_formal-H5`. | Lo-MacKinlay-Zhang 2002; Maglaras-Moallemi-Wang 2022; Arroyo et al. 2023; Avellaneda-Stoikov [bg] | P | none for the screen; forward-data for validation (FillAudit levels, real fills) | yes | **Data:** CEX.IO bid/ask minutes 2024-09-30 to 2026-12-09. Hourly synthetic buy and sell limits at δ ∈ {join, +1 tick inside, −2, −5, −10 bp}. Filled when the opposite quote crosses strictly; censored at W = 4 h. Covariates: spread in ticks, 1 h realized volatility (Bitstamp), hour, weekend, a before/after 2026-11-21 dummy. **Metric:** integrated Brier score and calibration slope of P(fill ≤ 5 m, 15 m, 1 h, 4 h), walk-forward by month. **Benchmark:** base rate (unconditional KM per δ) and the current minute trade-through rule. **Pass:** IBS ≥ 10% better than base rate and calibration slope 0.8-1.2 in both halves. Then a forward check against ≥ 30 real fills and FillAudit levels. |
| execution_small-H3 | **Proxy-bias haircut.** Hypothetical fills from minute bars overstate real fills (LMZ). Measure the simulated/real fill-rate ratio and the conditional markout per proxy, and apply it as a calibrated haircut to every maker-policy study (execlearn, V0.04 B, sleeves). | Lo-MacKinlay-Zhang 2002; Bitstamp 80.2% vs CEX.IO 75.1%; live 6/158 vs 100% simulated | P | none for the proxy arms; forward-data for the live arm | yes (proxy arms) / no (live arm) | **Data:** the same synthetic orders scored under (a) Bitstamp minute low/high trade-through, (b) CEX.IO quote crossing, (c) live FillAudit trade-by-trade levels and real orders (user's PC). **Metric:** fill-rate ratio and 1 h markout given a fill, per arm. **Benchmark:** arm (c) as truth (base rate). **Decision rule (pre-set):** if (a)/(c) or (b)/(c) > 2, every maker-policy result is re-run with the haircut before any policy decision. |
| execution_small-H4 | **Exchange-side expiry as the dead-man's switch.** GTD = reprice interval + 5 min (about 20 min), instead of 2 h, cuts the expected loss from orders left resting during a bot outage, at a cost of a few extra points an hour. | CEX.IO docs (GTD; no cancel-on-disconnect); Kraken CancelAllOrdersAfter (ccxt); Foucault-Kozhan-Tham (RFS 2017) | ? | none | yes | **Data:** CEX.IO bid/ask minutes 2024-09-30 onward; Bitstamp minutes as reference. **Simulation:** 1,000 random outage starts; a minimum-size buy and a sell resting at the touch stay T ∈ {20 min, 2 h}; filled if the opposite quote crosses; loss = signed reference move from the fill to the fill + 1 h. **Metric:** expected loss per outage (bp of notional) and P(loss > 20 bp). **Benchmark:** T = 2 h (current). **Pass (safety, no profit claim):** T = 20 min cuts P(loss > 20 bp) by ≥ 50% with ≤ 1 extra point/min. Adopt as an enforced rule if it passes. |
| execution_small-H5 | **Move-triggered repricing** (Hummingbot LIMIT_CHASER: reprice when the touch or reference moves away by > θ; never on moves toward the order) beats the 15-min timer for the passive sleeves (harvest, bid, swing). | Hummingbot order_executor; Cartea-Jaimungal [bg] | ? (practitioner default) | none | yes | **Data:** CEX.IO bid/ask minutes; Bitstamp/Binance reference. Synthetic sleeve orders (minimum size) at each policy's price; θ ∈ {2, 5} bp; filled by strict quote crossing. **Metric:** shortfall including the non-fill cost at W, fill rate, actions per hour (points). **Benchmark:** current timer rule, and immediate. **Pass:** shortfall ≥ 0.5 bp better than the timer rule on the held-out half with ≤ 2× actions. If neither beats immediate, drop the passive window. |
| execution_small-H6 | **Fee by TimeInForce.** CEX.IO may charge a different commission for GTD and IOC Limit orders than for GTC or Market orders (hidden legacy doc text). The measured 0% may not hold for the TIFs the bot actually uses. | CEX.IO docs page source (HTML-commented section); `venue_execution.md` (trading-fee balance, weekend schedule) | ? | spot-cexio (tiny real orders, owner approval) / forward-data | no | **Data:** per-fill `feeAmount` and `tradingFeeBalanceAmount` by TIF, plus a daily `get_my_current_fee`. **Test:** one minimum-size GTD maker fill, one GTC maker fill and one IOC Limit taker fill (about 13-25 USD each, with owner approval), plus fills that occur anyway. **Metric:** fee rate by TIF, weekday vs weekend. **Decision:** any non-zero difference → the policy uses the cheaper TIF and the paper cost model is updated. Feeds g in H1. |
| execution_small-H7 | **Slicing at 250-1,000 USD.** A single IOC that walks past a touch of about 500 USD costs more than 2-4 IOC slices 1-5 min apart (TWAP), net of drift. Irrelevant at 85 USD (one slice). | Nautilus TWAP; Almgren-Chriss [bg]; `execution.py` depth rule; `execmodel.py`; `microstructure_orderflow.md` §5 (about 500 USD at best ask) | P | forward-data (recorded CEX.IO depth on the user's PC); deposits for it to matter | no | **Data:** recorded book10s levels at V7ns decision times (`execmodel.py`), and minutes for drift. **Metric:** walk-the-book cost for 250 and 1,000 USD, single vs k ∈ {2, 3, 4} slices, plus mid drift over the slicing horizon. **Benchmark:** single IOC. **Pass:** slicing ≥ 1 bp cheaper at 1,000 USD in ≥ 60% of decision times. Otherwise keep a single IOC capped at the visible touch. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| execution_small-R1 | **Fee-gap-conditional execution as a rule-bot.** Read `get_my_current_fee` daily, per TIF and weekend schedule. If g = f_taker − f_maker < g* (from H1), the core executes immediately (collared IOC); otherwise it uses maker-first with a short window. Log every switch with its reason. Update `execlearn` defaults and the paper cost model to the measured fees: the current 0.15%/0.25% defaults bias every study toward waiting. Shadow first; risk-raising changes wait 24 h. | execution policy / V0.11 rules | V0.04 RESULTS B; `execlearn.py`; charter §4 |
| execution_small-R2 | **Idempotent submission protocol (CEX.IO).** One unique client id per intent (UUID or time + counter + sleeve), persisted with the full parameters **before** sending. On timeout or 5xx the status is UNKNOWN: query by id; if not found within seconds, resend the identical request with the same id (documented dedupe); never a new id for the same intent until a terminal status is confirmed. Cancels: treat "not found" as possibly already filled, then query. | execution safety | CEX.IO docs (New Order, Duplicated clientOrderIds); Binance rest-api (5xx UNKNOWN, −1007); ccxt Manual (cancel exceptions) |
| execution_small-R3 | **Expiry tied to the reprice interval.** Every resting order carries expireTime = next scheduled reprice + about 5 min. Enforce: no resting order without an expiry, no expiry in the past (Nautilus-style denials). If the venue is ever changed, prefer one with a dead-man's switch (Kraken CancelAllOrdersAfter; ccxt `cancelAllOrdersAfter`) and arm it on every heartbeat. | execution safety / V0.11 rules | CEX.IO docs (GTD, no cancel-on-disconnect); Nautilus orders/execution docs; ccxt kraken.py |
| execution_small-R4 | **Points budget with a cancel reserve.** Count CEX.IO points per call (new order 1, cancel-all 5, …), cap at about 150 of 200 per minute, reserve budget for cancels, avoid end-of-minute bursts, and stop new orders when the reserve is threatened. A breach blocks the key, cancels included, until the next calendar minute and drops the WebSocket. | execution safety | CEX.IO docs (rate limits); ccxt cex.py (cost table); ccxt Manual (leaky bucket) |
| execution_small-R5 | **Clock-skew guard.** Compare the PC clock with exchange server time every cycle; alert above about 5 s and block order sending before the 20 s (WS) / 30 s (REST) limits. Windows clocks drift. | operations / safety | CEX.IO docs (timestamp windows) |
| execution_small-R6 | **In-flight and reconciliation state machine.** Treat PENDING_NEW and PENDING_CANCEL as in-flight with timeouts. An unacknowledged submission stays "unresolved" (never closed on a timeout alone) until venue evidence arrives. Run a runtime audit of open orders against the venue every few minutes, not only at startup. Keep "replacement only after the cancel resolves" and "re-size from fills during the cancel" as regression tests (the Hummingbot bug). | architecture / testing | Nautilus reconciliation_runtime.md; Hummingbot order_executor.py; CEX.IO order statuses |
| execution_small-R7 | **REST for accounting, WS for data.** Balances, fills and P&L come only from REST (orders by client id, transaction history). WS account events and "do" replies are hints, since CEX.IO does not resend lost WS messages. | architecture | CEX.IO docs (WS caveats) |
| execution_small-R8 | **TCA standard per core trade.** Perold decomposition: decision price (00:05 UTC reference mid) → delay → execution (half-spread, resting drift) → opportunity cost of the unfilled part → fees. Markouts against the **composite reference** at 1 m, 5 m, 1 h and 24 h. Paired counterfactual logging (the immediate-IOC price at the same instant) for every resting order. Monthly report with bootstrap CIs and the minimum detectable effect. Pre-trade (`execmodel`) vs post-trade comparison. Extends `microstructure_orderflow-R2`. | measurement / learning | Perold 1988 [bg]; Kissell [bg]; MMW 2022 (IS as the metric); `markouts.py` |
| execution_small-R9 | **Fill-model hygiene in research.** Never treat touch as fill. Report every maker or limit result under ≥ 3 fill models: strict trade-through; trade-through × P(fill \| through) ∈ {0.25, 0.5}; risk-averse queue. Recalibrate them on live fills quarterly (H3). | research method | LMZ 2002; Nautilus fill-models.md; hftbacktest order_fill.rst |
| execution_small-R10 | **Execution-policy enum and per-order tag.** For example {IOC_COLLAR, LIMIT_INSIDE_W, LIMIT_CHASER(distance, threshold), TWAP(k, interval)}, with per-sleeve defaults. Every order and fill carries its policy tag, so shortfall and markouts are attributable per policy, and the policy itself is enforceable (V0.11 rule-bots: no order without a persisted client id; no raw Market orders, only IOC Limit with a collar; no resting order without an expiry; no order when clock skew or the rate budget is out of bounds). | architecture / V0.11 rules | Hummingbot ExecutionStrategy; Freqtrade order_types / order_time_in_force |
| execution_small-R11 | **Fee watchdog covering TIF and fee balance.** Log `feeAmount`, `tradingFeeBalanceAmount` and TIF on every fill; alarm when the effective rate changes or the fee balance runs low. The 0% may be promotional or TIF-specific. | cost / safety | CEX.IO docs (trading fee balance; commented TIF-commission text); `venue_execution.md` |
| execution_small-R12 | **Sizing and dust rules for 250-1,000 USD.** Cap each IOC at the visible touch, send the remainder on the next poll, and follow Nautilus's TWAP remainder rules (a remainder below the minimum joins the last slice; the whole order goes at once if a slice would be below the minimum). On sells, if the remainder would be under about 1.5× the minimum, sell it all. At 85 USD: one order, no slicing. | execution | Nautilus algorithms.md; `venue_execution.md` §4 |
| execution_small-R13 | **Do not build deep fill models** (RNN or transformer survival) or OBI / micro-price placement logic for this bot. The data (about 27 core trades a year, hundreds of synthetic orders) cannot support them, and CEX.IO's book signals are below one tick. Use survival analysis (H2) and spend effort on safety. | research scope | MMW 2022; Arroyo 2023; `microstructure_orderflow.md` (OBI 0.1-0.3 bp) |
| execution_small-R14 | **If the venue is opened, score execution primitives explicitly:** true post-only (Binance LIMIT_MAKER), native BBO peg (Binance PRIMARY / MARKET peg), amend-keep-priority, self-trade prevention, a dead-man's switch (Kraken), an explicit unknown-status rule. Weigh them against fees: at this size the fees (0.10-0.80%) dominate. | venue choice | Binance spot docs and FAQs; ccxt kraken.py; `venue_execution.md` §2-3 |

---

## Verification addendum (2026-12-16)

Method: the CEX.IO docs page (trade.cex.io/docs, "Last updated: 2026-10-26") was downloaded and searched in full, including the HTML comments, which were located by their `<!-- ... -->` markers; live public CEX.IO endpoints were called on 2026-12-16. GitHub primary files were re-read (Binance spot docs, ccxt, Coinbase SDK, Hummingbot, Freqtrade, NautilusTrader, hftbacktest). Papers were checked through arXiv, IDEAS/RePEc, OpenAlex and Semantic Scholar. Local claims were re-read in `BTC_Bot_Live/research_V0.04/RESULTS.md`, `app/execlearn.py`, `app/livebot.py`. Hosts outside the allowlist were not opened.

| claim | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Lo, MacKinlay, Zhang (JFE 2002): execution times "very sensitive to the limit price, but not sensitive to limit size"; hypothetical executions "very poor proxies" | not found (quotes) / confirmed (citation) | JFE 65(1) 31-71 confirmed. The abstract could not be read: IDEAS and OpenAlex attach an unrelated abstract (about money and business cycles) to both the JFE and NBER w6257 records, and Semantic Scholar has the abstract elided. The quotes remain search-summary level. | https://api.openalex.org/works/doi:10.1016/s0304-405x(02)00134-4 |
| Le et al. (Annals of OR 2021): multiple-spell duration models for limit orders on the ASX | confirmed | "Dynamic limit order placement strategies: survival analysis with a multiple-spell duration model", Annals of Operations Research 297(1-2) 241-275 (online 2019). | https://api.openalex.org (title search) |
| Maglaras, Moallemi, Wang (QF 2022): RNN estimates time-to-fill distribution; lower shortfall | confirmed | Quantitative Finance 22(11) 1989-2003: RNN for "the distribution of time-to-fill for a limit order conditional on the current market conditions"; "superiority ... to several benchmark techniques"; "significant cost reductions" in a prototypical trading problem. [P] | https://ideas.repec.org/a/taf/quantf/v22y2022i11p1989-2003.html |
| arXiv 2307.04863 cited for the selection-bias point of MMW | corrected | The paper is Fabre & Ragel, "Interpretable ML for High-Frequency Execution": fill-probability network trained with censoring weights, on **crypto CEX** small-tick pairs and Euronext equities; stresses that the **clean-up cost of non-execution** matters and "can be well approximated by a smooth function of market features". The selection-bias statement is not in its abstract. | https://arxiv.org/abs/2307.04863 |
| Arroyo et al. (2023): convolutional-transformer survival model for fill probabilities | confirmed | Arroyo, Cartea, Moreno-Pino, Zohren; monotonic decoder; proper scoring rules; "significantly outperforms" survival baselines. | https://arxiv.org/abs/2306.05479 |
| Cont & de Larrard (2011, 2012): queue-size Markov model; diffusion limits | confirmed | 1104.4596: Markovian queueing model; probability of an upward move conditional on the book. 1202.6412: functional CLT, jump-diffusion approximation. | https://arxiv.org/abs/1104.4596 ; https://arxiv.org/abs/1202.6412 |
| hftbacktest fill conditions, RiskAverse/ProbQueue models, "test it in a live market" | confirmed | As quoted; Rigtorp 2013 linked. | https://github.com/nkaz001/hftbacktest/blob/master/docs/order_fill.rst |
| CEX.IO idempotent clientOrderId (same id + same params → first order's status; different params → rejected; reuse after "a significant period"; Client's responsibility) | confirmed | Verbatim in "New Order": "Spot Trading protects multiple placing of orders with the same clientOrderId for a reasonable period of time ..." The window length is still not stated. | https://trade.cex.io/docs/ |
| CEX.IO order statuses PENDING_NEW ... CANCELLED; GTD partial execution | confirmed | Exactly these 8 statuses; GTD "remains open till ... ExpireTime"; can be partially executed. | https://trade.cex.io/docs/ |
| No cancel-on-disconnect, no amend, no post-only | confirmed | No dead-man, heartbeat-cancel, amend/replace or post-only feature anywhere in the visible docs. | https://trade.cex.io/docs/ |
| Rate limits: 200 points/min private per key shared by REST and WS; 429; WS disconnect; next calendar minute; public 100/min per IP | confirmed | All as stated. Extra: "By default Client can have up to 5 API Keys"; the limit is per key ("Client can still proceed ... by other API Keys"). Costs found: `get_my_current_fee` 5 points, `get_fee_strategy` 1, `get_processing_info` 10. | https://trade.cex.io/docs/ |
| WS caveats ("does not support message resending"; account events not for accounting; unsupported method closes the connection) | confirmed | Verbatim. | https://trade.cex.io/docs/ |
| Open-order caps: 20 active taker and 50 active maker orders | corrected | The **visible** New Order text says only: "By default, a Client can have a maximum of 20 active taker orders", reject reason "Too many active orders" (code 437). The "20 taker and 50 maker" sentence sits **inside the HTML comment block** (legacy text), so the 50-maker figure is not authoritative. | https://trade.cex.io/docs/ |
| Hidden legacy text (different commission per TIF; TIF restricted per client; "300 requests per minute"; floating commission) | confirmed | All four found inside one `<!-- ... -->` block, which also holds the 20/50 order caps. | https://trade.cex.io/docs/ (page source) |
| Timestamps: REST 30,000 ms; WS "Timestamp is not in 20sec range" | confirmed (clarified) | The 30,000 ms window applies to the order's client `timestamp` field ("can be changed for the Client by request"); REST auth uses `X-AGGR-TIMESTAMP` in seconds; WS auth error "Timestamp is not in 20sec range". | https://trade.cex.io/docs/ |
| CEX.IO tick 0.1, min 0.00026 BTC | confirmed | Live `get_pairs_info` BTC-USD: pricePrecision 1, baseMin 0.00026, quoteMin 10 USD, baseLotSize 1e-8. | https://trade.cex.io/api/spot/rest-public/get_pairs_info |
| ccxt cex.py: rateLimit 300; createPostOnlyOrder False; PO False; FOK True (conflicts with docs); STP False; UUID clientOrderId | confirmed | Lines found as stated. The official docs list GTC, IOC, GTD only, so ccxt's FOK flag is unsupported by the docs. | https://github.com/ccxt/ccxt/blob/master/python/ccxt/cex.py |
| Binance: 5XX "NOT treat this as a failure"; −1007 "Send status unknown"; newClientOrderId uniqueness among open orders; 409 on partial cancelReplace; recvWindow default 5,000, max 60,000; LIMIT_MAKER = post-only | confirmed | All verbatim in rest-api.md. | https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md |
| Binance pegged orders PRIMARY / MARKET, "BBO" orders | confirmed | Plus: with `pegPriceType=PRIMARY_PEG` only `timeInForce=GTC` is allowed. | https://github.com/binance/binance-spot-api-docs/blob/master/faqs/pegged_orders.md |
| Binance amend keeps priority when reducing quantity | confirmed | "The following order modifications are allowed: reduce the quantity of the order". | https://github.com/binance/binance-spot-api-docs/blob/master/faqs/order_amend_keep_priority.md |
| Binance STP modes: EXPIRE_TAKER, EXPIRE_MAKER, EXPIRE_BOTH, DECREMENT, NONE | corrected | The FAQ now also lists **TRANSFER** (behaves like DECREMENT within one account; transfers the prevented quantity between accounts in a trade group). | https://github.com/binance/binance-spot-api-docs/blob/master/faqs/stp_faq.md |
| Kraken CancelAllOrdersAfter via ccxt; timeouts > 86,400,000 ms rejected | confirmed | `cancelAllOrdersAfter timeout should be less than 86400000 milliseconds`. | https://github.com/ccxt/ccxt/blob/master/python/ccxt/kraken.py |
| ccxt Manual: OperationFailed "might or might not have been canceled"; leaky bucket default, optional rolling window | confirmed | Verbatim; rolling window default size 60 s. | https://github.com/ccxt/ccxt/blob/master/wiki/Manual.md |
| Coinbase SDK: empty client_order_id auto-generates a unique id per call | confirmed | README TIP verbatim. Whether Coinbase dedupes retries remains unverified. | https://github.com/coinbase/coinbase-advanced-py/blob/master/README.md |
| Hummingbot LIMIT_CHASER (distance, refresh_threshold; renew only when the market moves away; replacement after the cancel RESOLVES; max_retries 10) | confirmed | Code as stated; buy renews when `current_price - order_price > current_price * threshold`; the docstring records that fills-during-cancel had vanished before the fix. | https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/order_executor/order_executor.py |
| Hummingbot TripleBarrierConfig: open LIMIT, TP MARKET, time-limit MARKET | confirmed | Also `stop_loss_order_type` defaults to MARKET and is **required** to be market ("Time limit and stop loss have to close the position at any price"). | https://github.com/hummingbot/hummingbot/blob/master/hummingbot/strategy_v2/executors/position_executor/data_types.py |
| Freqtrade: market fills "with a maximum slippage of 5%"; unfilledtimeout entry/exit; exit_timeout_count; PO; other-side pricing quotes; adjust_order_price not replacing after a failed cancel or a partial fill | confirmed | All verbatim (configuration.md, pricing.md, strategy-callbacks.md). | https://github.com/freqtrade/freqtrade/tree/develop/docs |
| Nautilus: in-flight INFLIGHT_TIMEOUT; default `RetainUnresolved`; "no order closes on a timeout alone"; 60-min lookback; own-book audit | confirmed | reconciliation_runtime.md as stated. | https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation_runtime.md |
| Nautilus fill models: prob_fill_on_limit 1.0, prob_slippage 0.0, liquidity_consumption, CompetitionAware default 0.3 | confirmed | fill-models.md as stated (`liquidity_factor` default 0.3). | https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md |
| Nautilus TWAP remainder rules; GTD denials MISSING_EXPIRE_TIME / EXPIRE_TIME_IN_PAST; due_post_only | confirmed | algorithms.md; execution/index.md "Order denied reasons". | https://github.com/nautechsystems/nautilus_trader/tree/develop/docs/concepts |
| V0.04 part B: 27.2 / 12.72 (70% maker) / 3.98 (100% maker) bp; 66 events, 39/27 split; half-spread 2.2 bp | confirmed | Exactly as stated; the declared-fee column gives 27.2 / 30.32 / 28.98. | `BTC_Bot_Live/research_V0.04/RESULTS.md` |
| `execlearn.simulate` defaults maker 0.15%, taker 0.25%, half-spread 1.5 bp | confirmed | `def simulate(side, o, h, l, c, wait_h, maker=.0015, taker=.0025, half_spread=.00015)`. | `BTC_Bot_Live/app/execlearn.py` line 28 |
| Bot chase: 15-min reprice, 4 h fallback, GTD 2 h | confirmed | `DEF ... chase_minutes=15, chase_max_hours=4`; `chase_gtd_h=(2., ...)`; expire = now + chase_gtd_h × 3600 s. Extra: an `exec_auto` mechanism can change the wait hours automatically from the daily study (livebot.py ~2149-2163). | `BTC_Bot_Live/app/livebot.py` |
| "Read `get_my_current_fee` daily per TIF" (R1, R11) | contradicted | `get_my_current_fee` returns **one `percent` per pair** (by 30-day volume and day of week), costs 5 points, and has **no maker/taker or TIF dimension**. Fee Strategy likewise has default / perTier / perPair / perWeekend schedules, all single rates. The 2026-10-23 changelog adds "trading fee balances" shown per order in `orderDetails`. | https://trade.cex.io/docs/ |

### Gaps filled
- **Fee per TIF and weekend (gap in §3):** the API cannot give a per-TIF or per-side fee; the only documented split is weekday vs weekend (Saturday and Sunday, UTC) and per-pair/tier. The measured "maker 0% / taker 0%" must therefore come from realized fills (`feeAmount`, `tradingFeeBalanceAmount`, `orderDetails`), and the hidden TIF-commission text stays the only hint that TIFs differ.
- **Small-venue crypto fill-probability study (gap in §1):** Fabre & Ragel (arXiv 2307.04863) model fill probability on crypto CEXs with censoring and show the non-execution clean-up cost is a smooth function of market features. Not a small venue, but the closest crypto evidence found.
- **Open-order caps:** clarified (only 20 is visible; 50 is legacy comment text).
- Still open: clientOrderId dedupe window; CEX.IO queue priority and STP; whether a GTD order can fill in its final second; Coinbase retry dedupe. LMZ's exact wording remains unverified.

### What the corrections change
- **R1 and R11 must change mechanism, not goal.** The fee-gap switch cannot read g from the API. It must estimate g from the last N realized fills per order type (GTD maker fills vs IOC Limit taker fills), plus the weekday/weekend split from `get_my_current_fee`, called at most hourly (5 points of the 200-point budget per call). H6 already proposed measuring by TIF; H8V makes the measurement the only source.
- **H1 is unchanged in direction** (V0.04 numbers confirmed), but its g* comparison must use realized-fill fees (H8V). Note that `exec_auto` already changes wait hours from a daily study; if that study calls `execlearn.simulate` with its defaults, it still assumes 0.15%/0.25%. That is a code check for the V0.11 work, not a research question.
- **R10's "no raw Market orders" rule is reinforced:** the docs say Market orders are IOC-only and may be partially executed "based on system constraints".
- **Cap on resting orders:** with only 20 documented active orders, a sleeve design that keeps many resting orders (ladders) should assume 20, not 50.

### New or changed hypotheses

| id | idea | source(s) | evidence | requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| execution_small-H8V | **Replaces the measurement in H6.** Realized fee by order type, from fills only. The effective fee rate differs between GTD resting fills and IOC Limit taker fills, or between weekdays and weekends. The API cannot tell (`get_my_current_fee` is one rate per pair). | CEX.IO docs (Current Fee: one percent per pair, 5 points; perWeekend; trading fee balances in `orderDetails`; hidden TIF-commission text) | ? | forward-data (the bot's own fills); spot-cexio (tiny owner-approved test orders only if natural fills are too few) | no | **Data:** every real fill's `feeAmount`, `tradingFeeBalanceAmount`, `orderDetails`, TIF, side, maker/taker flag and UTC weekday, plus an hourly `get_my_current_fee` snapshot. **Metric:** effective fee rate (fee / executed notional, including fee-balance use) per {GTD maker, IOC taker} × {weekday, weekend}. **Decision rule (pre-set):** any cell differing by ≥ 2 bp over ≥ 5 fills → H1's g uses that cell and the paper cost model is updated; the fee watchdog (R11) alarms on any change of the cell means. No profit claim. |
| execution_small-H9V | **Non-fill clean-up cost as a function, not a constant.** D_nf(W) (drift in the trade's direction given no fill by W) is predictable from spread, short-horizon volatility and the V7ns trend state. Using it lowers the error of the g* estimate in H1. | Fabre & Ragel (arXiv 2307.04863: clean-up cost is a smooth function of market features); V0.05 smart entry (6-66 bp); H1 decision rule (this note §3) | P | none | yes | **Data:** frozen-engine V7ns target changes 2016-2025 and the 66 V0.04 events; Bitstamp minutes; CEX.IO bid/ask minutes from 2024-09-30. For W ∈ {5, 15, 60, 240} min, simulate a join-the-touch limit with strict trade-through; on non-fill record D_nf. **Model:** linear regression of D_nf on log spread, 1 h RV and a trend-strength dummy, fit on the first 60% of events. **Metric:** out-of-sample MAE of D_nf vs a constant (in-sample mean). **Pass:** MAE ≥ 10% lower on the 40% held-out events for W = 60 and 240 min. If it fails, H1 uses the constant. One trial per W, Holm over 4. |
