# Deposits, custody and general tax-aware operation for a small, growing BTC account

Scope and method (2026-12-16). This is the added direction `deposits_custody_tax` (charter section 9). It turns deposits, custody and tax-awareness into concrete rules a small spot bot (CEX.IO, BTC/USD, V7ns core, about 85 USD modelled, 0% measured fee, 0.00026 BTC minimum order) can enforce and prove. It builds on `out_of_box.md` §1 and §6, `sizing_risk_drawdown.md` Q4, `tricks_lore.md` §1.8 and `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` Q2, Q4, Q5 and Q7, and does not repeat them.

- **Sources.** WebSearch was not used (budget exhausted). Papers were found through the OpenAlex API, and abstracts were read from OpenAlex metadata. Primary pages were read from allowed hosts: Kraken, CEX.IO, the BIS, MDPI and GitHub. Where only a title or abstract was available, I say so. Vanguard, SSRN full texts, city.ac.uk (Hayley's papers), sec.gov and the MDPI PDF host were not opened. sec.gov asks automated clients to declare a contact, and I did not invent one.
- **Simulations.** All simulations are descriptive and in-sample. They count as screening only: the holdout year has been opened more than ten times (charter §6). Code: `/tmp/claude-0/s/396923183262/scratchpad/extra/deposits_custody_tax/code/` (`s1_extract.py`, `s2_deposits.py`). Results: `.../out/s2_results.json`.
- **Jurisdiction.** The owner's jurisdiction is not known. Tax content here is deliberately general: common rule types and questions for an accountant, never a country's rules. Nothing here is tax, legal or investment advice.

**Simulation setup (fixed before running, nothing tuned).**
- **Data.** Bitstamp daily closes from 2014-01-01 to 2026-12-09 (4,726 days), from the bot's read-only store.
- **Core target.** The V7ns daily target exposure comes from the frozen `reverse_bot_v7.simulate` with short=0, no interest, and the cex0 fee set.
- **Engine.** A simplified daily engine trades on day d at the previous close, toward that day's target.
  - It trades only when |target − current| is at least 2% of strategy wealth and at least max(10 USD, 0.00026 BTC).
  - Each trade costs 2 bp.
  - The engine has no BID (range-harvest) track and pays no interest on cash.
- **Deposits.** Deposits arrive on the first trading day of each month.
- **Rolling windows.** 108 rolling monthly start dates (2014-01 to 2022-12).
- **Reference.** The frozen engine itself, with its BID track, turns 85 USD + 25 USD/month into 788,435 USD (350 core trades, 542 BID trades). My simplified core turns the same deposits into 653,578 USD. The simplified engine is therefore conservative and has fewer trades.

## Q1. Deposit deployment: lump sum vs DCA vs deposit-funded rebalancing toward the V7ns target

### Takeaway
Theory and every serious test agree:
- With a positive expected premium, putting new money to work at once beats spreading it over time in most periods.
- DCA is roughly a lower-risk allocation in disguise, and an inefficient one.

On BTC history, investing each monthly deposit at once at the V7ns target beat a 4-week DCA of the same deposit in **95.4% of 108 four-year windows**. The median DCA cost was **1.8% of terminal wealth** (hold-BTC: 88.0% and 1.5%).

For a one-off lump into V7ns, investing at once beat 12-month DCA in **72.2%** of start months. V7ns also limited the bad tail of lump-sum entry: the 10th-percentile ratio was 0.86, against 0.58 for plain BTC.

"Deposit-funded rebalancing" can remove only the drift-trim sells. Those are about **55% of the core's sell events** but only **3.8% of sell notional and 6.4% of realized gains**. The core's target cuts (about 7 a year) dominate realized gains, and no deposit stream can fund them.

### Cited Findings
- **Theory, equities.** If the market has a positive expected risk premium, lump-sum investing is mean-variance superior to dollar-averaging, once risk is held constant. Over 12 months, lump sum returned 1-4% more, and it won in 40 of 65 S&P 500 years. Risk-averse investors can cut risk more effectively by lowering the risky fraction and investing it all at once. [E for equities] — [Rozeff, "Lump-Sum Investing versus Dollar-Averaging", JPM 1994 (abstract)](https://doi.org/10.3905/jpm.1994.409474)
- **DCA as a hidden allocation.** DCA is approximately equivalent to holding 50-65% of wealth in the risky asset. It lies below the capital allocation line, so a constant 50-65% allocation is superior to DCA. [P, theory plus empirics in one paper] — [JWM 2016, "Dollar-Cost Averaging, Asset Allocation, and Lump Sum Investing" (abstract)](https://doi.org/10.3905/jwm.2016.18.4.075)
- **Contrary simulation evidence.** In simulated uptrending markets, DCA beat lump sum in "nearly all cases" of less-uptrending markets and in many uptrending cases, especially with high volatility and long horizons, when judged by an "economic performance measure" that credits DCA's positive skew. [P, simulation, single paper; contradicts Rozeff on its own metric] — [Studies in Economics and Finance 2020 (abstract)](https://doi.org/10.1108/sef-04-2018-0107)
- **What DCA does buy: shallower interim losses.** On first-passage statistics, for stocks over 5 years, DCA cut the probability of enduring a loss from over 90% to under 50%, cut the conditional expected shortfall by 65%, and cut the expected time under water from 1.5 years to 4 months. [P] — [Financial Services Review 2005 (abstract)](https://doi.org/10.61190/fsr.v14i4.4835)
- **Conditioning matters, through returns relative to cash.** On US data from 1941 to 2025, lump sum significantly beat DCA in low-inflation windows (both assets) and in medium-inflation windows (equities). In high-inflation windows DCA had higher average real terminal wealth, but this was significant only for Treasuries. The authors say the mechanism is "asset returns relative to cash", not variance. [P] — [JRFM 2026 (abstract)](https://doi.org/10.3390/jrfm19090671)
- **A BTC-specific accumulation paper, with a view.** It covers a fund converting cash into a crypto asset by a deadline, under a drawdown limit, while expecting a bottom.
  - The plan uses option-implied distributions plus a view on when the decline ends.
  - It earns 173 bp over holding cash and 93% of an adaptive benchmark. Under the same drawdown limit the gap disappears.
  - "Dollar-cost averaging survives as insurance against a mistimed bottom, with a measurable price."
  - Grade: [P], and it needs a bottom-timing view. The charter says direction is not predictable, so this does not transfer. — [Journal of Alternative Investments 2026 (abstract)](https://doi.org/10.3905/jai.2026.017)
- **How to measure.** Dollar-weighted returns carry a hindsight effect: prior returns drive new investment. For mainstream US equities, low dollar-weighted returns come from this effect, not from bad investor timing. [E-level venue, JFQA] — [Hayley, "Hindsight Effects in Dollar-Weighted Returns", JFQA 2014 (abstract)](https://doi.org/10.1017/s0022109014000155)
  - Hayley's DCA paper ("The Role of Cognitive Error") and the follow-up on further biases were found by title only. Their full texts are on a host that is not allowed. — [SSRN 1473046](https://doi.org/10.2139/ssrn.1473046); [SSRN 3129701](https://doi.org/10.2139/ssrn.3129701)
- **Retail deposit behaviour in crypto chases price.** "A rising Bitcoin price is followed by the entry of new users." Back-of-envelope estimates suggest about three-quarters of users lost money on bitcoin, 2015-22, 95 countries. [P, observational, causal claim via two shocks] — [BIS Working Paper 1049](https://www.bis.org/publ/work1049.htm). After Terra/Luna and FTX, "large and sophisticated investors" sold while smaller retail investors bought, and a majority of crypto-app users in nearly all economies lost money on bitcoin (August 2015 to December 2022). — [BIS Bulletin 69](https://www.bis.org/publ/bisbull69.htm)
- **Secondary BTC lump-sum tallies, from earlier notes (not re-verified):** lump sum won in 82.5% of 4.7 million simulated portfolios (2016-2025) and in 58-72% of about 400,000 scenarios. Entries during 20-70% drawdowns were the weakest zone for lump sum. — via `tricks_lore.md` §1.8 ([NewsBTC](https://www.newsbtc.com/news/lump-sum-bitcoin-investors-makes-more-profits-than-dca); [Live Bitcoin News](https://www.livebitcoinnews.com/bitcoin-data-shows-dca-beats-lump-sum-in-the-worst-drawdown-entry-zone/)). Vanguard's 2012 "two-thirds" result also comes via earlier notes; vanguard.com was not reachable.

### Inferences
**My descriptive simulation (in-sample, screening only):**

- **S1. Monthly deposits: immediate at target vs 4-week DCA.** Setup: 85 USD start plus 25 USD/month, 4-year windows, 108 monthly starts. Each deposit is either invested at once or released in 4 weekly parts.

| Account | Immediate wins | Median DCA4 / immediate terminal | 10th pct | 90th pct |
|---|---|---|---|---|
| V7ns core | 95.4% | 0.982 | 0.970 | 0.997 |
| Hold BTC | 88.0% | 0.985 | 0.960 | 1.0015 |

- **S2. One-off lump of 1,000 USD: at once vs 12 monthly parts (cash at 0%).** 108 start months.
  - The ratio locks in once the DCA period ends, because both versions then hold the same exposure. So 12- and 36-month horizons give identical numbers.
  - Start-drawdown buckets come from the running all-time high of the close.
  - The windows overlap heavily and the buckets are small. Descriptive only.

| Account | Lump wins | Median lump/DCA | 10th pct | DD <20% (n=22) | 20-50% (n=32) | 50-70% (n=36) | ≥70% (n=18) |
|---|---|---|---|---|---|---|---|
| Hold BTC | 59.3% | 1.198 | 0.579 | 68.2% | 40.6% | 50.0% | 100% |
| V7ns core | 72.2% | 1.187 | 0.858 | 72.7% | 59.4% | 69.4% | 100% |

  - The BTC buckets match the secondary claim (lump sum weakest after 20-70% drawdowns, strongest after >70%). With 18-36 overlapping windows per bucket this is [P] at best, and any rule built on it must be pre-registered (H2).
  - V7ns already does much of what DCA promises. It holds little BTC in downtrends, so a lump invested "at the V7ns target" is not a lump invested in BTC. This is why lump sum's bad tail is much smaller inside V7ns (10th percentile 0.86 vs 0.58).

- **S3. What deposit-funded rebalancing can remove.** Full period, 85 USD + 25 USD/month.
  - The simplified V7ns core made **197 sells in 12.9 years** (mean 15.2 a year, maximum 31 in one year).
  - **90 were target cuts** (the core lowered its target) and **107 were drift trims** (the target was unchanged, the price rose and exposure drifted above the band).
  - Drift trims were 54-58% of sell events across the three account cases, but **3.8% of sell notional** and **6.4% of FIFO realized gains**.
  - Deposits can absorb drift trims (new cash dilutes exposure). They cannot absorb target cuts: going from 1.0 to 0.25 exposure would take a deposit three times the position.
  - Value of deposit-funded rebalancing: fewer sell events and records, a little less tracking churn, almost no tax deferral. Its cost is tracking error while the bot waits for deposits. It stays a pre-registered idea (H3; same family as out_of_box-H1), not a rule.

- **Rules that follow (consistent with tricks_lore-R4 and sizing_risk_drawdown Q4):**
  1. Each deposit is invested at once at the core's current target, in whole lots, maker-first. A sub-lot remainder waits as cash for the next rebalance.
  2. No DCA, no buy-the-dip and no value averaging of deposits.
  3. A large one-off deposit is also invested at once at the target. V7ns's own exposure dial is the risk control, not a calendar.
  4. Deposits never pass through a drawdown gate or a "wait for better prices" rule. The BIS evidence on price-chasing retail entry argues for automatic, pre-committed deposits that do not depend on recent performance.
  5. Policy comparisons use terminal wealth for the same deposit stream. Skill is measured by time-weighted return (Hayley). Never compare by IRR or "average cost".

### Gaps
- Vanguard (2012) and the full texts of Hayley's DCA and value-averaging papers were not reachable. The equity evidence rests on Rozeff (1994) plus secondary summaries from earlier notes.
- OpenAlex found no peer-reviewed study of DCA vs lump sum on BTC itself, apart from the view-based JAI 2026 paper and minor conference papers. My simulation is the only BTC-specific evidence here, and it is in-sample.
- The actual cost and timing of each CEX.IO deposit channel was not verified. The fee page renders by JavaScript. The visible text says limits "vary by provider and country" and that new customers (under 3 months from identity verification) have a maximum daily limit of 1,000 USD — [CEX.IO limits and commissions](https://cex.io/fee-schedule). Measure costs from the owner's own deposits, kept private.

## Q2. Deposit-aware glide path (exposure ∝ (W+H)/W): what it implies for a small account and when it stops mattering

### Takeaway
Life-cycle theory treats future contributions as a bond-like asset H. Total wealth W + H, not the account W, is the base for risk. While W is small relative to H, the theory says "full exposure when the core is in". Spot caps exposure at 1.0, so the glide path is inactive until the account outgrows its future deposits.

With 25 USD/month planned for 5 years (rolling), H ≈ 1,328 USD. The glide starts to bind at **W* ≈ 1,178 USD** (half-Kelly fraction 0.47) or **≈ 4,206 USD** (0.76).

From 85 USD, historical paths reached those levels in a median of **20 and 35 months**, in-sample with BTC's history and so optimistic. Deposits alone would take 44 and 165 months. So the glide path matters within a few years only if returns are strong. The cost of ignoring it at today's size is zero, because the spot cap already binds.

### Cited Findings
- In a calibrated life-cycle model with non-tradable labour income, "labor income substitutes for riskless asset holdings", so the optimal equity share roughly decreases over life. Ignoring labour income has large utility costs. Ignoring only its *risk* costs an order of magnitude less, except under a disastrous income shock. [E, highly cited model] — [Cocco, Gomes and Maenhout, RFS 2005 (abstract)](https://doi.org/10.1093/rfs/hhi017)
- Flexible labour supply (work more or retire later) "induces the individual to assume greater risks in his investment portfolio ex ante". [E, theory] — [Bodie, Merton and Samuelson, JEDC 1992 (abstract)](https://doi.org/10.1016/0165-1889(92)90044-f)
- If labour income is cointegrated with the stock market, the young investor's human capital is more stock-like. Title found; the finding is from prior knowledge and was not re-verified here. [P] — [Benzoni, Collin-Dufresne and Goldstein, JF 2007](https://doi.org/10.1111/j.1540-6261.2007.01271.x)
- Ayres and Nalebuff argue that most investors have "too little diversification across time and too little exposure to the stock market when they're young". They propose a "leveraged lifecycle" savings strategy. [P, equities, practitioner summary] — [Practical Applications 2014, summarising JPM 2013 "Diversification Across Time"](https://doi.org/10.3905/pa.2014.1.4.035)
- Time diversification remains "one of the most enduring puzzles of modern finance". Much of the debate assumes terminal wealth depends only on returns and that time-weighted measures are adequate, which ignores contributions. [P, survey] — [Financial Planning Research Journal 2016 (abstract)](https://doi.org/10.2478/fprj-2016-0009)
- Earlier derivation (my arithmetic in `sizing_risk_drawdown.md` Q4): risky dollars = c·f*·(W + H), so account exposure = c·f*·(1 + H/W). With c·f* = 0.76 the cap stops binding at W > 3.1·H; with 0.47 at W > 0.9·H.

### Inferences
- **Threshold formula (deterministic).** c·f·(1 + H/W) < 1 exactly when W > W* = H·c·f/(1 − c·f). For a rolling 5-year horizon at 5% a year, H = D × 53.1, where D is the monthly deposit.
- **When it stops mattering (S4, in-sample paths from 85 USD, 108 start months):**

| Monthly deposit | H (USD) | W* at cf 0.47 | Median months (V7ns; 10th-90th) | W* at cf 0.76 | Median months (V7ns; 10th-90th; never reached) | Deposits-only months (0.47 / 0.76) |
|---|---|---|---|---|---|---|
| 25 | 1,328 | 1,178 | 20.2 (10.4-27.9) | 4,206 | 34.5 (23.9-52.1; 14 of 108) | 43.7 / 164.9 |
| 50 | 2,657 | 2,356 | 22.0 (12.1-28.9) | 8,413 | 35.1 (25.1-51.7; 16) | 45.4 / 166.6 |
| 100 | 5,313 | 4,712 | 22.9 (13.1-29.4) | 16,826 | 35.2 (26.1-52.7; 17) | 46.3 / 167.4 |

  - Hold-BTC paths reach W* in similar median times: 19-21 months at cf 0.47 and 34-36 months at cf 0.76.
  - At W = 85 and D = 25, 1 + H/W = 16.6.
  - W*/H depends only on c·f, so the crossing time barely depends on the deposit size. Starting capital is negligible next to W*, and growth does the work.
- **What it implies now.**
  1. At 85 to about 1,000 USD with any meaningful deposit plan, the spot cap binds, and a deposit-aware rule says "full V7ns target when in". No new sizing code is needed today.
  2. Account drawdown overstates the owner's real risk while W ≪ H. The money page should also show the total-wealth drawdown, (W + H) against its peak. That view is much shallower and reduces the pressure to override.
  3. H must be discounted if deposits are unreliable or correlated with BTC. If the owner's income depends on crypto, or they would stop depositing after a crash, H is "stock-like" or smaller, and W* comes sooner (Cocco et al.; Benzoni et al.).
  4. When W approaches W*, the rule should *propose* a lower dial to the owner, not change it silently. Lowering risk is allowed at once under the governance rules, but the dial is a money rule.
- The owner's deposit plan (amount and horizon) is private. H belongs in the bot's private state, never in the public repo (consistent with `sizing_risk_drawdown.md` Q4 gaps).

### Gaps
- No study was found on deposit-aware sizing for a *trading strategy* (as opposed to life-cycle equity allocation), or for BTC.
- The crossing times use BTC's in-sample history, including V7ns's in-sample edge, and are optimistic. A forward Monte Carlo with a haircut Sharpe would give longer times. That is the domain of `goal_feasibility`.
- Ayres and Nalebuff's own figures were not read (practitioner summary only).

## Q3. Custody: how much to keep on the exchange, withdrawal policy, API key scopes, cold storage of excess, proof of reserves, failure base rates

### Takeaway
- **Venue failure is common historically.** About 40-48% of crypto exchanges in academic samples later closed. Of 38 closures in one sample, only 5 are known to have fully refunded customers.
- **The strategy capital has to sit on the venue anyway.** The bot's V7ns capital must be on the venue to trade. So the custody lever is (a) a cap on how much the owner allocates to the bot, (b) keeping non-strategy BTC off the venue, and (c) key scopes that make a leaked key unable to move funds.
- **CEX.IO's API cannot withdraw externally,** which is good for safety. The bot's key should be Read + Trade only.
- **Sweeping is costly at this size.** The documented example withdrawal fee is 0.0005 BTC (about 24 USD at 47,394 USD) with a 0.002 BTC minimum (about 95 USD). Sweeping pays only for excess above roughly 500-4,700 USD a year, depending on the assumed hazard and recovery.
- **Proof of reserves is a weak, assets-only signal.** No CEX.IO proof of reserves was found.

### Cited Findings
- **Base rates.**
  - Of 80 bitcoin exchanges set up in 2010-2015, 38 later closed, "with customer account balances sometimes wiped out". 25 suffered breaches, and 15 of those later closed.
  - A breach was associated with **13 times greater odds** of closing in the same quarter.
  - Each doubling of trade volume was associated with **12% lower odds** of closure. [E-level venue, one dataset] — [Moore, Christin and Szurdi, ACM TOIT 2018 (abstract)](https://doi.org/10.1145/3155808)
  - Of those 38 closures: 5 fully refunded customers, 5 refunded partially, 6 reimbursed nothing, and there was no information for 22. Fantazzini and Calabrese compare the implied loss-given-default to subordinated bonds or equity. This also settles the conflicting refund figures in `risk_sizing_growth.md` Q4. — [Fantazzini and Calabrese, JRFM 2021 (full text, literature review)](https://www.mdpi.com/1911-8074/14/11/516)
- Of 822 exchanges operating in 2010-2022, **40% later shut down**. Crypto-only venues (no fiat) had about 60% greater odds of shutting down. Trading more coins went with lower failure. Exchanges that permitted US customers shut down more quickly. [P, conference paper, abstract only] — [eCrime 2022, "Cryptocurrency Exchange Closure Revisited (Again)"](https://doi.org/10.1109/ecrime57793.2022.10142141)
- In 144 exchanges (2018 to 2021-Q1), cybersecurity grades, a public developer team, exchange age and the number of traded coins were the main predictors of closure, in-sample and out-of-sample. [P] — [Fantazzini and Calabrese, JRFM 2021 (abstract)](https://doi.org/10.3390/jrfm14110516)
- **Proof of reserves.**
  - Kraken describes its PoR as a third-party accountant's point-in-time, anonymised snapshot aggregated into a Merkle tree. The accountant then verifies Kraken's on-chain signatures and checks that on-chain balances match or exceed client balances, and each client can verify inclusion.
  - Its page shows a **BTC reserve ratio of 103.2%** at the **2026-09-30 snapshot**. [E as a description of one exchange's practice] — [Kraken Proof of Reserves](https://www.kraken.com/proof-of-reserves)
  - Limits (from earlier notes): PoR shows assets, not liabilities or solvency, and is point-in-time. — via `risk_sizing_growth.md` Q4 ([CryptoSlate](https://cryptoslate.com/four-years-after-ftx-crypto-exchanges-still-prove-assets-without-proving-solvency/))
  - Academic work on flawed and private solvency proofs exists. I found it by title only. — ["Broken Proofs of Solvency in Blockchain Custodial Wallets and Exchanges" (LNCS 2023)](https://doi.org/10.1007/978-3-031-32415-4_9); ["Private Proof of Solvency" (arXiv 2023)](https://arxiv.org/abs/2310.13900)
  - Using proof-of-assets disclosures and AR-GARCH/MVaR on the 2022 events, one paper concludes exchanges should hold **6-14% extra reserves** to withstand stress. [P] — [JIFMIM 2025 (abstract)](https://doi.org/10.1016/j.intfin.2025.102183)
  - `https://cex.io/proof-of-reserves` and `https://cex.io/security` returned 404 on 2026-12-16. A missing page at a guessed URL does not prove CEX.IO has no proof of reserves. Earlier notes also found none. [?]
- **CEX.IO API scopes (primary docs).**
  - The Spot Trading API's key permission levels are: **Read**; **Trade** (place and cancel orders); **Funds Internal** (transfers between sub-accounts); **Funds Wallet** (transfers between Spot Trading and CEX.IO Wallet); and, in the REST list, **Funds External** (transfers to external addresses).
  - The same page states: "Currently, external withdrawals are not supported via CEX.IO Spot Trading API."
  - For FIX/WebSocket connections, the onboarding asks for "the IP address or network range ... for whitelisting in CEX.IO Spot Trading's firewall".
  - Docs last updated 2026-10-26. — [CEX.IO Spot Trading API docs](https://trade.cex.io/docs/)
- **CEX.IO withdrawal economics.** The docs' example response for BTC processing info shows `minWithdrawal 0.002`, `withdrawalFee 0.0005`, `withdrawalFeePercent 0` and `minDeposit 0.0001`. That is a documentation example, not necessarily the live fee. The live value comes from the authenticated `get_processing_info` call or the UI. — [CEX.IO Spot Trading API docs](https://trade.cex.io/docs/). The public currency profile independently lists BTC `minimalWithdrawalAmount` 0.002 — [CEX.IO currency_profile](https://cex.io/api/currency_profile)
- **Reference practice (Kraken).**
  - Kraken's API key permissions are fine-grained: Query Funds, Deposit Funds, **Withdraw Funds**, order and trade queries, Create and Modify Orders, Cancel/Close Orders, Query Ledger Entries, Export Data.
  - It also offers **IP Address Restriction**, **Key Expiration** (for example a key valid for one week) and query date restrictions. [E as a description] — [Kraken Support, "How to create an API key on Kraken Pro" (updated 2026-12-11)](https://support.kraken.com/articles/360000919966-api-key-permissions)
- A 2022 leak of about 100,000 API keys at a bot platform led to unauthorised trades. The lesson: trade-only keys with no withdrawal right, kept local. — via `tricks_lore.md` ([CoinDesk](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database))

### Inferences
- **The strategy cannot be partly off-venue.** V7ns moves between about 0 and 1.0 exposure (target below 0.05 on 13.3% of days, above 0.95 on 28.9% of days, 2014-2026). Both its BTC and its cash must be on the venue to trade at the next decision. Shuttling the "cash half" off-venue would add fees, delays and missed signals.
  - So the custody rule is about **allocation**: the owner decides how much capital the bot may hold on the venue (the "venue cap"). BTC the owner holds for the long term, outside the strategy, does not belong on the trading venue.
- **Venue hazard is a real cost against the right benchmark.** The fair comparison for "V7ns on a custodial venue" is "hold in self-custody".
  - Expected annual venue loss ≈ p × (1 − R) × balance on the venue (p = annual failure probability, R = recovery rate). At p = 3% and R = 50% that is 1.5% of the balance a year; at p = 5% and R = 0 it is 5%.
  - In-sample V7ns beats hold by many CAGR points, but its forward edge is unproven (charter §3). A 1.5-5% a year custody drag is the same order as a plausible forward edge, so it belongs in the money page's "better than hold" line. [inference]
- **Rough annual hazard from the early cohort.** If 47.5% (38/80) closed over an average observed life of 4-6 years, the implied annual hazard is 1 − 0.525^(1/T), about **10-15% a year**.
  - That cohort was small and young. The survival models say age and volume lower the odds, so an established venue's hazard is lower. No sourced current figure exists (gap).
  - Use p as a parameter (1-10%) from `venue_counterparty_risk`, not as a fact. [inference, ?]
- **Sweep economics (S5, deterministic).** With the docs-example fee of 0.0005 BTC at the 2026-12-09 close of 47,393.83 USD, the fee is 23.70 USD and the minimum withdrawal 94.79 USD. Sweeping an excess E for one year pays when p·(1 − R)·E > fee:

| Annual failure p | Break-even excess, R = 0 | Break-even excess, R = 50% |
|---|---|---|
| 1% | 2,370 USD | 4,739 USD |
| 3% | 790 USD | 1,580 USD |
| 5% | 474 USD | 948 USD |
| 10% | 237 USD | 474 USD |

  - At 85-250 USD of strategy capital nothing should be swept: it is all working capital, and the fee would exceed a year of expected loss.
  - At about 1,000 USD and above, the question becomes "how much of the owner's crypto should the bot be allowed to hold". The owner answers it, and the cap is enforced in code.
- **Policy shape (enforceable).**
  1. **Venue cap** = the amount the owner accepts losing to a venue failure. When equity exceeds cap × 1.2 (a buffer to avoid churn), alert the owner in Hebrew to sweep the excess (manually: the API cannot withdraw externally), but only if excess > fee/(p·(1 − R)).
  2. **Profits above the cap.** If the owner wants a growing account without growing venue exposure, the cap forces a second venue or self-custody of the excess. That decision belongs to the owner and to `venue_counterparty_risk`.
  3. **Freeze new deposits** on venue-distress alarms. The alarm design is in out_of_box-H12 and R5.
- **Key scopes.**
  1. Bot key: **Read + Trade only**. No Funds Internal, Funds Wallet or Funds External.
  2. A separate **Read-only** key for the monitor and for tax export.
  3. No key with any Funds permission lives on the trading PC.
  4. Ask CEX.IO whether IP whitelisting is available for REST keys. The docs mention it only for FIX/WebSocket onboarding.
  5. Rotate keys on a schedule, and immediately after any suspected leak.
  - The bot cannot verify its own scopes from public docs (no "key info" endpoint was found). The owner should confirm them in the UI and record the confirmation date in the private checklist.
- **Account level (owner).** 2FA, a unique password, withdrawal-address allowlist and time lock if offered, and login/withdrawal email alerts. These CEX.IO features were **not** confirmed from public pages in this session.
- **Proof of reserves.** A published PoR is a small positive signal: assets only, at a point in time. Its absence is a small negative signal. Neither replaces the venue cap.

### Gaps
- The live CEX.IO BTC withdrawal fee, address allowlisting, withdrawal locks and REST-key IP restrictions were not confirmed. The fee figure is a documentation example.
- No sourced annual failure probability exists for established exchanges in 2023-2026.
- Whether CEX.IO supports cheaper withdrawal routes (for example Lightning), which would change the sweep table, was not researched.
- An SEC investor bulletin on retail crypto custody was not retrieved (sec.gov declined the automated client).

## Q4. General tax considerations for an automated, frequently rebalancing bot; records to keep; questions for an accountant

### Takeaway
- **Every sale is a recorded disposal in most systems.** Tax systems differ, but the common rule types are the same: a capital-gains vs trading/business-income classification test (frequency, volume, holding period, organisation), holding-period distinctions, a lot-matching method, loss rules (carry-forward, wash-sale-style matching), and record-keeping duties.
- **V7ns realizes almost everything; hold realizes nothing.** On 2014-2026 history the simplified V7ns core realized **99.8% of its gains before the end**, while hold realized none. Under FIFO, **none** of V7ns's realized gains came from lots held a year or more (about 10% under HIFO).
  - At a generic flat 20% (40%) annual tax on net realized gains, the in-sample V7ns CAGR fell from 61.9% to 53.8% (44.6%).
  - Hold fell from 37.8% to 35.5% (32.5%) only on final sale, or stayed at 37.8% if never sold.
- **The lot method alone is worth several percent.** Where allowed, HIFO raised V7ns's after-tax terminal wealth by **7.9-18.9%** against FIFO. That is a deterministic, provable lever, but whether it is permitted is a question for an accountant.

### Cited Findings
- **Classification.** Direct taxation of crypto "may be levied as capital gains, income, or profit tax". Some systems use a uniform rate; others adjust tax "based on profit, transaction volume, frequency, or holding period". [P, bibliometric review of 182 papers] — [IJFS 2025, "Cryptocurrency Taxation: A Bibliometric Analysis" (abstract and full text)](https://www.mdpi.com/2227-7072/13/1/37). The same review notes that some systems let traders elect mark-to-market treatment, turning unrealized losses into ordinary deductions. [P] — same source.
- One legal analysis, using a single country as an example, lays out "a series of tests" for whether crypto disposal gains are trade or business income, "all other income" or capital gains. It also considers whether frequent individual trading might be presumed to be gambling. [P] — [Bulletin for International Taxation 2021, "The Taxation of Cryptocurrency Gains" (abstract)](https://doi.org/10.59403/4nh2z9)
- **Tax drag of active management.** Jeffrey and Arnott (1993) reported that over 95% of active managers underperformed an index fund after tax. A 25-year retrospective revisits this with newer vehicles. [P, equities; finding stated in the retrospective's abstract] — [JPM 2018 retrospective](https://doi.org/10.3905/jpm.2018.44.5.078); [JPM 1993 original (title)](https://doi.org/10.3905/jpm.1993.710867)
- **Loss harvesting and wash-sale-style rules.** On large-cap US equities from 1926 to 2018, a loss-harvesting strategy produced a pre-cost "tax alpha" of **1.08% a year** at assumed 15%/35% rates. It fell to **0.82%** when constrained by a wash-sale rule. [P, equities, one paper] — [FAJ 2020, "An Empirical Evaluation of Tax-Loss-Harvesting Alpha" (abstract)](https://doi.org/10.1080/0015198x.2020.1760064)
- Crypto investors facing more tax scrutiny turned to loss harvesting rather than non-compliance, and exchanges in the scrutinised market showed more wash trading. Loss harvesting by crypto traders is real and is watched by tax authorities. [P, one jurisdiction's data] — [Journal of Accounting and Economics 2023, "Tax-loss harvesting with cryptocurrencies" (abstract)](https://doi.org/10.1016/j.jacceco.2023.101607)
- **Lot matching and "bed-and-breakfast" matching, as one regime implements them.**
  - An open-source crypto tax tool pools same-day acquisitions and disposals.
  - It matches a disposal against re-acquisitions within a following window ("same day" and "bed and breakfast" rules) before falling back to a pooled average cost. Such rules neutralise sell-and-rebuy loss harvesting.
  - Its record format is: type, buy quantity/asset/value, sell quantity/asset/value, fee quantity/asset/value, wallet, timestamp (UTC), note. Deposits and withdrawals between one's own wallets are recorded but treated as non-taxable in that tool's model. [E as documentation of one tool and regime; the rule *type* appears in several systems] — [BittyTax README](https://github.com/BittyTax/BittyTax)
- Optimal tax timing (realize losses, defer gains) is a long-standing result. When loss rebates are limited, the optimal policy and asset allocation change. Title found; abstract not retrieved. [P] — [JBF 2012, "Optimal tax-timing and asset allocation when tax rebates on capital losses are limited"](https://doi.org/10.1016/j.jbankfin.2012.03.011)

### Inferences
**S6. Realization profile of V7ns vs hold (deterministic given the trade list; in-sample prices):**
- Full period, 1,000 USD start with no deposits: V7ns core realized 508,681 USD of gains, with 1,160 USD unrealized at the end (**99.8% realized**). Hold-BTC realized 0, with 62,197 USD unrealized. The same 99.8% holds with deposits.
- **Disposals:** the core made 197-213 sells, a mean of 15-16 a year and a maximum of 31 in one year. The frozen V7's BID track adds about 542 trades in 13 years (about 21 more sells a year). The sleeves add more. A real V7ns account therefore makes roughly **35-40+ disposals a year**. Many systems weigh frequency in the investor vs trader test.
- **Holding period:** under FIFO, 0% of realized gains came from lots held 365 days or more; under HIFO or LIFO, 10.2-10.3%. Where long-held gains get a lower rate, V7ns gets almost none of it, and hold gets all of it after a year.

**S7. Illustrative after-tax comparison.**
- **Generic rule type:** a flat rate on each year's net realized gains, with unlimited loss carry-forward. Tax is paid from strategy cash on the first trading day of the next year, selling BTC if cash is short. At the end, both portfolios are liquidated and taxed. These are *rule types*, not any country's rules.

| Case (1,000 USD start, 2014-2026) | V7ns CAGR | Hold CAGR (sold at end) | Hold CAGR (never sold) | V7ns / hold terminal (sold at end) |
|---|---|---|---|---|
| 0% | 61.9% | 37.8% | 37.8% | 8.08 |
| 20% flat, FIFO | 53.8% | 35.5% | 37.8% | 5.16 |
| 20% flat, HIFO | 54.7% | 35.5% | 37.8% | 5.56 |
| 40% flat, FIFO | 44.6% | 32.5% | 37.8% | 3.07 |
| 40% flat, HIFO | 46.3% | 32.5% | 37.8% | 3.58 |

  - In-sample V7ns stays ahead even at 40%, because its in-sample edge is large (simplified core: 61.9% vs 37.8% pre-tax).
  - The **tax drag on V7ns is 8-17 CAGR points against 2-5 for hold**. The forward edge is unproven and is statistically equal to a free trend ensemble (charter §3). A tax regime at the high end, or a business-income classification, could therefore erase the after-tax edge. This is why the after-tax check (out_of_box-H6; H5 here) must run on the full frozen engine before any claim of "better than hold" reaches the owner.
  - **Lot method:** HIFO raised V7ns's after-tax terminal wealth by 7.9% (20%) and 16.5% (40%) from 1,000 USD, and by 9.1% and 18.9% for 85 USD + 25 USD/month. The trades are identical; only the order of realization changes.
- **Records the bot should keep (private storage, never in the public repo):**
  1. Every fill: UTC timestamp, venue, pair, side, BTC quantity, price, quote amount gross and net, fee amount and asset, maker/taker, and the order and fill IDs (private).
  2. The lot(s) each sell consumed, and the lot method used at that time.
  3. Every deposit and withdrawal: date, asset, amount, channel fee, and source or destination (own wallet vs third party). Transfers between own wallets must be documented so cost basis carries over.
  4. Interest, rewards or rebates, if any. Many systems treat them as income.
  5. A daily USD valuation, plus a reporting-currency column filled from a documented FX source (for example a central-bank or FRED series chosen with the accountant). The bot should not guess the reporting currency.
  6. A yearly report:
     - realized gains by lot method, split by holding-period bucket (<365 and ≥365 days);
     - number of disposals, turnover and days with trades;
     - deposits and withdrawals, fees paid, and unrealized gains at year end;
     - an export in a generic CSV format (for example the BittyTax-style columns above).
  7. A replay check: the ledger must reconstruct the exchange balance exactly (H7).
- **Questions for an accountant (generic):**
  1. Is the bot's activity, given its trade frequency (about 35-40+ disposals a year), automation, holding periods and size, likely to be treated as investment (capital gains) or as trading or business income? Which facts matter most, and does the share of decisions made by software matter?
  2. Which lot-matching methods are allowed (FIFO, specific identification, HIFO, average cost or pooling)? Must the choice be made at the time of sale, and recorded how? Can it change between years?
  3. Is there a holding-period distinction, and is it worth designing for (for example, letting a core lot age past a threshold)?
  4. How are losses treated: netting within a year, carry-forward and carry-back limits? Is there a wash-sale or same-day/30-day matching rule, or an anti-avoidance rule that would catch sell-and-rebuy at 0% fees?
  5. Are crypto-to-stablecoin trades taxable disposals? Is fiat cash held at the exchange treated differently?
  6. Which FX rate and time convention converts USD values into the reporting currency?
  7. What records and retention period are required? Is the bot's CSV acceptable as the primary record, alongside the exchange's own exports?
  8. Are there reporting obligations for holding assets at a foreign or custodial exchange, or for self-custody wallets?
  9. If a venue fails, how is the loss treated, and what evidence must be kept now?
  10. Is any withholding or periodic (rather than annual) payment required for frequent traders?

### Gaps
- By design, no jurisdiction-specific rules are stated. No tax authority's primary guidance was consulted.
- The tax simulation uses one generic rule type. It omits holding-period discounts (which would favour hold further), business-income rates and social charges, tax on crypto-to-crypto trades, and the BID track and sleeves (which add realizations). The full-engine version is H5.
- Loss harvesting is not modelled. V7ns realizes few losses (−5,178 USD of losing years against 513,859 USD of winning years, FIFO, 1,000 USD case), so the opportunity looks small, and its legality depends on the jurisdiction.

## Q5. Which of these can be proven deterministically within days (unlike alpha)

### Takeaway
Proving alpha takes 11-46 years of live record (charter §3). Most of this note's levers are arithmetic or accounting, and they can be proven within days:
- the deposit rule's implementation;
- the time-weighted measurement;
- lot accounting and the value of the lot method;
- realization and disposal counts;
- the venue cap and sweep arithmetic;
- key-scope hygiene;
- a ledger that replays to the exchange balance.

What cannot be proven in days: that immediate deployment will beat DCA *in the future* (it is an expectation argument), venue hazard rates, and V7ns's after-tax edge over hold.

### Cited Findings
- Charter §3: V7ns's superiority needs 11-46 years of live record. Charter §6: historical tests are screening, and forward shadow is the proof. — `00_charter.md`
- Earlier note: "deterministic edges (costs, taxes, custody) are the only improvements that can be proven in days". — `out_of_box.md` §6

### Inferences
| Item | Provable in days? | How |
|---|---|---|
| Deposits invested at once at target, whole lots, no drawdown gate | Yes (implementation) | Unit tests plus a replay of recorded deposits. Invariant: no deposit stays idle more than one decision cycle unless it is under one lot. |
| TWR (unit NAV) and "deposits do not reset the high-water mark" | Yes | Synthetic deposit streams with known answers; property tests. |
| Lot method effect (FIFO vs HIFO vs specific ID) | Yes (deterministic on any trade list) | Run on the frozen-engine trade list now and on the bot's private ledger. The legal permissibility needs an accountant. |
| Realized share, holding-period buckets, disposals a year | Yes | Accounting on the trade list (S6). |
| Deposit-channel cost per deposit | Yes (per event) | Compare the amount sent with the amount credited (private). |
| Venue cap, sweep threshold, alert firing | Yes (arithmetic) | Formula plus replay of balance history. p and R remain assumptions. |
| API key scopes | Yes (by the owner, in the UI) | Private checklist with a confirmation date. CEX.IO's REST docs say the Spot API has no external withdrawals. |
| Ledger replays to the exchange balance | Yes | H7, daily, on private data. |
| Immediate deployment beats DCA in the future | No (statistical) | In-sample screening 95.4%; the reason is positive expected drift. |
| Glide-path benefit | No (years away; statistical) | Inactive until W ≈ 0.9-3.2 H. |
| After-tax V7ns edge over hold | No (needs the alpha) | Only the *tax drag* is deterministic. |
| Venue hazard | No | Parameter from `venue_counterparty_risk`. |

### Gaps
- None beyond those listed in Q1-Q4.

## Candidate hypotheses

All historical runs are screening (the holdout year is in-sample). Every cell counts as a trial in the family (deflated Sharpe, Holm), and pre-registration goes in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run. "Full engine" means the frozen `reverse_bot_v7.simulate` (short=0, no interest, cex0, with BID track), with the `monthly` deposit argument or an equivalent hook.

| id | idea | sources | evidence | requires | testable now | proposed test (data; metric; benchmark; pass criterion) |
|---|---|---|---|---|---|---|
| deposits_custody_tax-H1 | Invest each monthly deposit at once at the V7ns target (today's rule) rather than DCA over 4 weeks. Retires deposit DCA. Same family as tricks_lore-H5 (merge). | Rozeff 1994; JWM 2016; Hayley 2014; S1 here | [E] equities / [P] BTC (S1: immediate wins 95.4% of 108 windows, median DCA cost 1.8%) | none | yes | Full engine, Bitstamp 2014-2026, 85 USD + 25 USD/month, 4-year windows on 108 monthly starts. Metric: terminal wealth for the same deposits; also unit-NAV max drawdown. Benchmark: immediate. Pass *for DCA4*: beats immediate in ≥60% of windows in both halves (starts 2014-2018 and 2019-2022). Expected: fail, so immediate stays. |
| deposits_custody_tax-H2 | A large one-off deposit goes into the V7ns target at once rather than over 12 months. Optional single pre-registered split: DCA only when BTC is 20-70% below its all-time high at deposit time. | Rozeff 1994; JAI 2026; Live Bitcoin News (via tricks_lore); S2 here | [P] (S2: lump wins 72.2%, median ratio 1.187, 10th pct 0.858; BTC buckets 20-50%: 40.6% lump wins, n=32 overlapping) | none | yes | Full engine, 1,000 USD lump, 108 monthly starts, horizon 12 months after the DCA ends; block bootstrap over start months. Metric: terminal ratio lump/DCA12 and its 10th percentile. Pass (keep lump): lump wins ≥65% in both halves AND 10th pct ≥0.80. Conditional-DCA variant passes only if, within the 20-70% bucket, DCA wins ≥60% in both halves with bootstrap p<0.05 after Holm (expected: underpowered). |
| deposits_custody_tax-H3 | Deposit-funded drift absorption: while the target is unchanged, do not sell drift overweights below 2× band; let deposits dilute; sell only on a target cut or overweight >2× band. Refines out_of_box-H1 with a measured upper bound. | S3 here; out_of_box §1; Bouchey et al. (via out_of_box) | [?] effect; upper bound measured: drift trims = 54-58% of sell events, 3.8% of sell notional, 6.4% of FIFO realized gains | none | yes | Full engine with deposits (85+25, 250+25, 1,000+50). Metrics: sell count, realized gains, mean abs(exposure − target), terminal wealth. Benchmark: current band rule. Pass: sells −30% AND terminal wealth ≥ −0.5% AND mean tracking error ≤ +2 percentage points, at all three sizes. |
| deposits_custody_tax-H4 | Lot-selection method: HIFO (or specific identification) instead of FIFO raises after-tax terminal wealth with identical trades. | S7 here; FAJ 2020 (tax-alpha framing); JBF 2012 (tax timing) | [P] deterministic in-sample: +7.9% (20%) / +16.5% (40%) at 1,000 USD; +9.1% / +18.9% at 85+25 | accountant confirmation that the method is permitted and how it must be recorded | yes (deterministic) | Full-engine trade list 2014-2026 and later the bot's private ledger; generic flat rates 20% and 40%, annual netting, carry-forward. Metric: after-tax terminal wealth after liquidation. Benchmark: FIFO. Pass: ≥ +2% at 20%. Then, and only with the accountant's OK, set the bot's lot-tagging default. |
| deposits_custody_tax-H5 | After-tax V7ns vs hold: find the break-even flat rate t* at which V7ns after-tax CAGR equals hold's (hold sold at end, and hold never sold), plus a holding-period-discount variant (long-held gains at half rate). Same family as out_of_box-H6. | IJFS 2025; Jeffrey and Arnott (via JPM 2018); S6-S7 here | [P] (simplified core: V7ns ahead even at 40%: 44.6% vs 32.5% CAGR; 1.87× vs never-sold hold) | none | yes | Full engine including BID track and sleeves, Bitstamp 2014-2026, FIFO and HIFO. Metric: after-tax CAGR gap and t*. Informational pass: report t* for both hold variants. Flag for the owner if t* < 50% under the never-sold variant with a forward-haircut edge (V7ns pre-tax CAGR minus 10 points). |
| deposits_custody_tax-H6 | Venue cap and sweep rule: sweeping excess E above the cap lowers expected loss net of fees only when E > fee/(p·(1 − R)). | Moore et al. 2018; eCrime 2022; CEX.IO docs (fee example 0.0005 BTC, min 0.002 BTC); S5 here | [P] (break-even 237-4,739 USD across p = 1-10%, R = 0-50%) | owner's cap and current fee; p and R from venue_counterparty_risk | yes (arithmetic) | Replay of a simulated balance path (85+25 with V7ns) and later the private balance history. Metric: expected loss avoided minus fees paid; alert count a year. Benchmark: no sweeping. Pass: rule never alerts below break-even, alerts ≤4 times a year, and expected net saving ≥ 0 in every (p, R) cell the owner accepts. |
| deposits_custody_tax-H7 | Ledger replay invariant: fills + deposits + withdrawals + fees reconstruct the exchange balance to within 1 satoshi and 0.01 USD every day. A precondition for tax records and TWR. | BittyTax record model; charter §6 (honest measurement) | [?] (no data yet) | the bot's private logs, run locally by the owner | yes (locally; never in the public repo) | Daily replay for 30 consecutive days. Metric: max abs(BTC diff) and abs(USD diff). Benchmark: exchange-reported balances. Pass: all days within tolerance; any breach opens an incident. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| deposits_custody_tax-R1 | Deposit rule, written as a money rule: invest each deposit at once at V7ns's current target, in whole lots, maker-first. Sub-lot remainders wait as cash. Large one-off deposits too. No DCA, buy-the-dip or value averaging unless H1 or H2 says otherwise. Deposits never pass a drawdown gate. | money rules / deposits | Nothing beyond depositing. |
| deposits_custody_tax-R2 | Pre-commit deposits: a standing monthly transfer, not discretionary timing. The bot shows "deposit on schedule: yes/no" and never suggests pausing after losses (BIS: retail entry follows price rises). | behaviour / process | Set up a standing transfer with the bank or card provider (private). |
| deposits_custody_tax-R3 | Measurement: unit-NAV TWR for skill and terminal wealth for policy. Deposits never reset the high-water mark. Also show the total-wealth drawdown (W + H against its peak) next to the account drawdown. | methodology / money page | The private deposit plan, so H can be computed. |
| deposits_custody_tax-R4 | Glide-path parameter: keep H in private state and show W* = H·c·f/(1 − c·f) on the money page. When W > 0.8·W*, propose a lower dial to the owner (no silent change). | sizing / governance | Deposit plan (amount, horizon); risk preference (the c·f choice). |
| deposits_custody_tax-R5 | Key scopes: CEX.IO bot key = Read + Trade only. Separate Read-only key for monitor and tax. No Funds permissions on the trading PC. Rotate on a schedule. Ask CEX.IO about IP whitelisting for REST keys. | safety / custody | Create and confirm keys in the CEX.IO UI; record the confirmation date privately. |
| deposits_custody_tax-R6 | Venue cap: the bot may hold at most the amount the owner accepts losing to a venue failure. Above cap × 1.2, alert in Hebrew to sweep the excess manually (the Spot API cannot withdraw externally), only if excess > fee/(p·(1 − R)). Non-strategy BTC lives off-venue. Freeze new deposits on venue-distress alarms. | safety / custody | Cap amount; a self-custody wallet; the live fee read from the UI; p and R from venue_counterparty_risk. |
| deposits_custody_tax-R7 | Treat proof of reserves as a weak, assets-only signal: record whether the venue publishes one and how recent it is. None found for CEX.IO; Kraken's shows BTC 103.2% at 2026-09-30. Feed it to venue-health telemetry, never to sizing. | safety / monitoring | None. |
| deposits_custody_tax-R8 | Tax ledger inside the bot (private): the fields in Q4 (fills, lots consumed, deposits and withdrawals, fees, income), daily USD valuation plus a reporting-currency column from a documented FX source, a yearly report and a generic CSV export. Default lot method FIFO; others only after the accountant confirms (H4). | compliance / records | Reporting currency and FX source (agreed with the accountant; private). |
| deposits_custody_tax-R9 | Take the 10-question accountant list (Q4) to a qualified adviser before the account grows or the sleeves go live, because classification may hinge on trade frequency. | compliance | Accountant meeting; answers kept private. |
| deposits_custody_tax-R10 | Disposal and turnover counter: real-money disposals a year by source (core about 15, BID about 21, sleeves). Alert at a threshold set after the accountant's answer. Weigh each new sleeve's expected profit against its added disposals. | governance / compliance | Threshold after the accountant's answer. |
| deposits_custody_tax-R11 | Run the deterministic items first (Q5 table: deposit rule, TWR, lot method, realization counts, venue cap, key scopes, ledger replay). They can be proven in days, unlike alpha. | strategy / process | Approval to schedule them before further alpha work. |
| deposits_custody_tax-R12 | Charter §9 consistency: earlier notes in the public repo (`risk_sizing_growth.md` Q7 and `out_of_box.md` §6) contain country-specific tax content. Charter §9 says country-specific analysis must not enter the public repo. Do not carry it into the report; consider moving it to private storage. | privacy / repo hygiene | Decide whether to move or remove that content. |
