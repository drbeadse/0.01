# Risk management, position sizing and capital growth for a very small automated BTC spot account (~$56, CEX.IO)

Method note for the report writer: research date 2026-12-12. In this session, page fetching (WebFetch) was blocked for every host tried (cmu.edu, duke.edu, cex.io, coindesk.com). So every finding below comes from **web-search result excerpts and summaries**, not from reading the full papers or pages. Primary-source wording was not checked. Treat exact numbers as "as reported" and re-check them where they matter. Numerical examples labeled "Inference" are my own arithmetic (script in the session scratchpad, not saved to the repo). They use the bot's stated parameters: equity $56, minimum order about $13, maker 0%, taker 0.25%, spot only. This is general information, not personalized financial or tax advice.

## Q1. Sizing theory and practice: Kelly / fractional Kelly, volatility targeting, drawdown-based de-risking. Do they raise long-run growth or only cut risk?

### Takeaway
Kelly maximizes long-run growth only if the edge is known. With an uncertain edge, the theory and simulations agree: bet a fraction (about 1/4 to 1/2 Kelly), because overbetting hurts more than underbetting. Volatility targeting and drawdown control **reliably reduce tail risk and drawdowns**. Their effect on **growth/Sharpe is small, asset-dependent, and often negative out of sample and after costs**. That matches the bot's own result (vol-scaled V7 had slightly lower drawdown and earned less). For a spot-only trend strategy whose "in" state is 100% BTC, the most important sizing fact is this: **100% BTC can be above full Kelly when the edge is modest**, so lower exposure in high volatility can raise growth, not just cut risk. But at $56 the bot cannot place the fine-grained exposures this needs (see Q2).

### Cited Findings
**Kelly / fractional Kelly**
- MacLean, Thorp and Ziemba ("Long-term capital growth: the good and bad properties of the Kelly and fractional Kelly capital growth criteria", Quantitative Finance 2010). Good properties: Kelly maximizes the limiting exponential growth rate of wealth, minimizes the time to reach large goals, and maximizes median wealth. Bad properties: the suggested bets can be large, so the strategy is risky in the short term, and "it is possible to lose most of one's wealth even after many favorable bets". Fractional Kelly (mixing with cash) gives "smoother wealth paths but with generally less final wealth". — [MacLean-Thorp-Ziemba, Good and Bad Properties (PDF)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf); [eScholarship version](https://escholarship.org/uc/item/5mr5k8qj)
- Thorp's analysis as summarized secondarily: overbetting is worse than underbetting. Half-Kelly protects against negative growth from overbetting and costs about 25% or less of the growth rate. — [Kelly criterion, Wikipedia](https://www.wikipedia.org/wiki/Kelly_criterion); [Thorp, The capital growth theory of investment, part I (PDF)](https://c.mql5.com/forextsd/forum/108/the_capital_growth_theory_of_investment_-_part_i.pdf)
- Simulation with an uncertain win probability: the growth-optimal multiplier k on the Kelly fraction **falls as uncertainty about the edge grows**. It is close to full Kelly at low uncertainty and about k=0.5 at higher uncertainty. Practitioners mostly use 1/2 or 1/4 Kelly. — [Downey, Why fractional Kelly? (simulations)](https://matthewdowney.github.io/uncertainty-kelly-criterion-optimal-bet-size); [Kelly criterion, Wikipedia](https://www.wikipedia.org/wiki/Kelly_criterion)

**Volatility targeting**
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert, "The Impact of Volatility Targeting" (JPM 2018), 60+ assets. Vol targeting raises Sharpe ratios for **equities and credit** and for balanced or risk-parity portfolios that hold them. The effect on bonds, currencies and commodities is **negligible**. It **reduces the likelihood of extreme returns across assets** and reduces max drawdowns of balanced and risk-parity portfolios. For equities the mechanism works like a momentum overlay tied to the leverage effect. — [Man Institute summary](https://www.man.com/maninstitute/the-impact-of-volatility-targeting); [paper PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf); [CFA Digest](https://rpc.cfainstitute.org/research/cfa-digest/2019/07/dig-v49-7-2); [Quantpedia](https://quantpedia.com/Blog/Details/the-impact-of-volatility-targeting-on-equities-bonds-commodities-and-currencies?a=6080)
- Critique of Moreira-Muir (2017) volatility-managed portfolios: Cederburg, O'Doherty, Wang and Yan (JFE 2020). The in-sample spanning-regression alphas replicate. But across 103 equity portfolios the vol-managed versions beat the originals in only **53 vs 50** cases. Real-time (out-of-sample) versions "generally earn lower certainty equivalent returns and Sharpe ratios than do simple investments in the original portfolios". The authors blame structural instability and estimation error in the scaling. — [Cederburg et al. (PDF)](https://www.lehigh.edu/~xuy219/research/COWY.pdf); [RePEc record](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117); [Alpha Architect summary](https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/)
- A counterpoint: DeMiguel, Martín-Utrera and Uppal (J. Finance 2024) report that a conditional multifactor vol-managed portfolio beats its unconditional version out of sample and net of costs. This is a multi-factor design, not single-asset scaling. — [DeMiguel et al. 2024 (PDF)](https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf)
- Crypto-specific evidence. Weekly crypto momentum 2016-2023: volatility management is "a useful tool for mitigating cryptocurrency momentum crashes". The same paper notes that earlier equity work found vol management often reduced real-time performance. — [Springer, Financial Markets and Portfolio Management 2025](https://link.springer.com/article/10.1007/s11408-025-00474-9)
- Bitcoin trend rules (for example, exit below the 50-day MA) captured much of BTC's gain with lower volatility and drawdowns. This is from an asset manager (Grayscale), so it is not independent. — [Grayscale Research](https://research.grayscale.com/reports/the-trend-is-your-friend-managing-bitcoins-volatility-with-momentum-signals)
- Man AHL researchers reportedly found that a proxy long-short trend strategy in BTC and ETH, scaled to 10% volatility, beat buy-and-hold since 2017. — [Yahoo Finance / Bloomberg](https://uk.finance.yahoo.com/news/quant-momentum-trade-hot-again-141756696.html)
- Caveat on crypto trend backtests: one bitcoin trend-following paper reports very high walk-forward returns. But its optima were "non-robust and unstable", and it assumed negligible fees, spread and slippage. — [arXiv 2009.12155](https://ar5iv.labs.arxiv.org/html/2009.12155)

**Drawdown control / CPPI**
- Grossman and Zhou (1993) set up the problem of maximizing long-run growth subject to wealth never falling below a fraction of its running maximum. The optimal risky holding is proportional to the cushion above a floor tied to the running peak, which is CPPI-like. This protection "comes at the cost of a lower rate of wealth accumulation". With proportional transaction costs in discrete time, drawdown control can make expected returns negative near the limit. — [Grossman & Zhou 1993, RePEc](https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html); [drawdown-control explainer (blog)](https://skybluerw.github.io/posts/drawdown-control/)
- The drawdown-constrained growth-optimal portfolio is "a dynamic version of the so-called fractional Kelly strategy": it trades long-term growth for a pathwise capital guarantee. — [Kardaras, Obłój, Platen, numéraire property under drawdown constraints (arXiv 1206.2305)](https://arxiv.org/pdf/1206.2305)
- Klass and Nowicki (2005), as cited in a 2026 paper: the Grossman-Zhou policy loses its optimality in discrete time. — [On Control of Drawdown (arXiv 2609.23272)](https://arxiv.org/pdf/2609.23272)

### Inferences
- **Continuous-time Kelly arithmetic.** Use excess growth g(f) = f·μ − f²σ²/2, with Kelly fraction f* = μ/σ². Here μ is the arithmetic excess return while "in", and σ is annual volatility. My computations:
  - μ=20%, σ=45%: f*≈0.99, so 100% BTC is fine (g≈9.9%/yr).
  - μ=20%, σ=60%: f*≈0.56. 100% BTC gives g≈2.0%/yr vs ≈5.5% at 50% exposure. **Halving exposure nearly triples growth.**
  - μ=10%, σ=60%: f*≈0.28. 100% BTC gives g≈**−8%/yr** (negative growth) vs ≈+0.5% at 50%.
  - In every case, half Kelly keeps about 75% of the maximum growth with half the volatility (a standard result).
  - Implication: for a spot-only strategy, vol scaling **adds growth** only when σ is high relative to the conditional edge. Otherwise it mostly cuts risk. This fits the bot's observed result (slightly lower drawdown, less profit) if V7's in-trend edge is large compared with BTC volatility in most periods.
- The bot's HAR next-day vol forecast passed out-of-sample tests. Its natural use is as a **cap** ("do not be 100% in BTC when the forecast vol is extreme"), not continuous scaling. Continuous scaling adds turnover and estimation error, which is the Cederburg et al. failure mode.
- **Drawdown control at $56 is mostly infeasible.** A CPPI-like rule with a floor at 80% of peak (matching the 20% envelope) and multiplier 4 gives exposure = 4 × (W − 0.8·Peak)/W:
  - at the peak: 80%;
  - at −10%: 44%;
  - at −15%: about 24%, which is right at the 23% minimum-order size;
  - beyond that, the rule becomes all-or-nothing.
  - So drawdown-proportional de-risking cannot be implemented smoothly until equity is in the hundreds of dollars.
- **The envelope will bind often if the bot is fully in BTC.** Normal-approximation estimate at 100% BTC exposure:
  - Daily σ is about 2.4% (at 45% annual vol) to 3.1% (at 60%).
  - A −5% day then happens about 6 times a year at 45% vol and about 20 times a year at 60% vol.
  - BTC has fat tails, so the real frequency is likely higher.
  - At 50% exposure, a −5% day becomes rare (well under 1 a year).
  - A 20% drawdown from peak at 100% exposure is less than half of one year's standard deviation. Over a few years it is close to certain.
- **"Growth" vs "risk" summary.** The evidence supports these levers as tools that raise growth only by avoiding over-Kelly exposure and large compounding losses. They are not edge generators. For this account, the growth lever is the deposit rate (Q2), not sizing finesse.

### Gaps
- I could not open Grossman-Zhou or Cvitanić-Karatzas to confirm the often-quoted closed-form growth penalty of a drawdown constraint. I recall it as the constrained growth rate equal to (1 − floor fraction) × the unconstrained rate, but this is **unverified**, so don't rely on it.
- I found no peer-reviewed study of vol targeting specifically on a **long/flat (cash-or-BTC) trend strategy** with realistic retail fees. The bot's own OOS test is the most relevant evidence.
- Barroso & Detzel (vol-managed portfolios do not survive transaction costs) appeared only in a search summary, so I could not cite it properly.
- I have no sourced estimate of V7's conditional μ and σ. The Kelly numbers above are illustrative, not estimates.

## Q2. Granularity: how minimum order size distorts sizing for tiny accounts, the account size at which 10-25% exposure steps become trackable, and the role of regular deposits (DCA)

### Takeaway
The minimum order size sets the **smallest exposure change** and the **smallest non-zero position**, both equal to min_order/equity. At $56 that is 23%. Steps of a given size become trackable only when equity ≥ min_order / step size: about **$52 for 25% steps, $130 for 10% steps, $260 for 5% steps**. Strategy returns barely move a $56 account. **Deposits are the dominant driver of reaching a trackable size and of long-run dollar growth.** Even a modest monthly deposit beats years of strategy returns.

### Cited Findings
- I found no academic or exchange source that quantifies minimum-order distortion for tiny crypto accounts. The analysis below is arithmetic from the bot's stated parameters.
- CEX.IO runs a separate "Wallet" (cex.io) and "Spot Trading" (trade.cex.io) portal, with separate API keys. A key created on one portal does not work on the other. This matters for where the bot's balance actually sits. — [Koinly CEX.IO integration guide](https://koinly.io/integrations/cex-io/); [Koinly feedback thread](https://feedback.koinly.io/apicsv-issues-public/p/cexio-api-error-access-denied-invalid-api-key)
- I could not confirm the minimum order size from public sources; reviews mention only a $20 minimum deposit. The bot's measured ~$13 minimum is the operative figure. — [CEX.IO fee/review aggregation (Tradersunion)](https://tradersunion.com/brokers/crypto/view/cex.io/fees/)

### Inferences
- **Smallest step (and smallest holdable non-zero position) as % of equity, with a $13 minimum:**

| Equity | Smallest step |
|---|---|
| $56 | 23.2% |
| $75 | 17.3% |
| $100 | 13.0% |
| $130 | 10.0% |
| $200 | 6.5% |
| $260 | 5.0% |
| $520 | 2.5% |
| $1,300 | 1.0% |

- **Feasible exposure set at $56:**
  - From all-cash, the bot can buy into anywhere from about 23% to 100%.
  - From 100% BTC, a sell must be at least $13. The remainder must be either ≥$13 or all sold (otherwise unsellable dust is left). So reachable exposures are 0 or roughly 23% to 77%.
  - A rule that steps exposure by 10% therefore runs as "stay put until the target differs by ≥23%". The bot effectively behaves as a 4-to-5-state system (0, about 25, 50, 75, 100%).
  - Practical rule: no-trade band = max(strategy band, min_order/equity), plus an explicit dust policy.
- **Months for deposits alone (0% return) to take $56 to each threshold:**

| Monthly deposit | to $130 | to $260 | to $520 |
|---|---|---|---|
| $10 | 7.4 | 20.4 | 46.4 |
| $25 | 3.0 | 8.2 | 18.6 |
| $50 | 1.5 | 4.1 | 9.3 |
| $100 | 0.7 | 2.0 | 4.6 |

- **Years for returns alone (no deposits) to take $56 to each threshold:**

| Annual return | to $130 | to $260 | to $520 |
|---|---|---|---|
| 10% | 8.8 | 16.1 | 23.4 |
| 20% | 4.6 | 8.4 | 12.2 |
| 30% | 3.2 | 5.9 | 8.5 |
| 50% | 2.1 | 3.8 | 5.5 |

- **Five-year illustration** (monthly compounding, $56 start):

| Monthly deposit | Annual return | Final value | Total deposited | Gain from returns |
|---|---|---|---|---|
| $0 | 15% | ≈$113 | $56 | +$57 |
| $0 | 30% | ≈$208 | $56 | +$152 |
| $25 | 0% | ≈$1,556 | $1,556 | $0 |
| $25 | 15% | ≈$2,271 | $1,556 | +$715 |
| $25 | 30% | ≈$3,276 | $1,556 | +$1,720 |
| $50 | 15% | ≈$4,429 | $3,056 | +$1,373 |

  - Takeaway: **the deposit rate matters more than the strategy for at least the first several years.** Strategy skill matters only once the base is large.
- **Deposits interact with the strategy.** A deposit lands as cash. If V7 is "in BTC", deploying it is a buy that must clear $13 and may pay taker fees. Two sensible rules:
  - let deposits wait in cash until the strategy's next signal, accepting tracking error;
  - deploy them with maker orders.
  - Classic DCA (buying BTC on a calendar regardless of signal) conflicts with V7's cash/BTC logic. Treat deposits as **capital additions to the strategy**, not as separate DCA buys, unless the user deliberately wants a passive core.
- **Measuring returns with deposits.** Return measurement must be time-weighted (or adjusted for deposits). Otherwise deposits look like strategy profit, and the 20% drawdown-from-peak envelope gets distorted (a deposit raises the peak). Also define how deposits reset the high-water mark.
- **Paper-vs-real gap.** V7's paper version earns interest on idle cash and the real account does not. If V7 spends about half its time in cash and the paper rate is about 4%, paper overstates real returns by about 2%/yr. On $56 that is about $1/yr. Remove the credit when comparing paper with real results, or use a 0% cash rate.

### Gaps
- I did not confirm CEX.IO's exact minimum order and BTC quantity precision (lot step) for BTC/USD or BTC/USDT from official docs, because cex.io was unreachable. The bot's own measurement should be the reference.
- I found no evidence-based answer on DCA vs lump sum for a signal-driven long/flat strategy.

## Q3. Fees and venue tiers: how fees affect a low-turnover trend strategy (break-even turnover), and the value of maker-only execution

### Takeaway
With taker 0.25%, a full round trip (cash→BTC→cash) costs 0.5% of the traded amount. Annual drag ≈ 0.5% × number of full round trips (scaled by the share of equity traded). Maker-only execution at 0% removes that drag but brings fill risk and missed-trade risk. For a strategy making a handful of round trips a year, fees are a small but real drag of 1-3%/yr. They only become decisive if turnover climbs, for example through vol-scaling or step rebalancing.

### Cited Findings
- CEX.IO uses a maker-taker model tiered by 30-day volume. Published tier tables **conflict across third-party reviews**:
  - one lists 0.15% maker / 0.25% taker below $10k volume;
  - another lists eight bands from 0.25% to 0.10%;
  - another lists equal maker and taker rates from 0.25% to 0.10%;
  - some list 0% maker at top tiers.
  - The bot's own measurement (maker 0%, taker 0.25%) is the authoritative current figure. — [Daytrading.com CEX.IO review](https://www.daytrading.com/cex-io?geo=US); [BitDegree CEX.IO fees](https://www.bitdegree.org/crypto/tutorials/cex-io-fees); [Tradersunion CEX.IO fees](https://tradersunion.com/brokers/crypto/view/cex.io/fees/); [Cryptowisser CEX.IO](https://www.cryptowisser.com/exchange/cex-io/)
- Crypto trend backtests that ignore fees, spread and slippage overstate results. — [arXiv 2009.12155](https://ar5iv.labs.arxiv.org/html/2009.12155)
- Vol-managed strategies are sensitive to trading costs and estimation error out of sample. — [Cederburg et al. (PDF)](https://www.lehigh.edu/~xuy219/research/COWY.pdf)

### Inferences
- **Fee drag per year at full position size:**

| Round trips per year | Taker on both legs | Maker in, taker out | Maker on both legs |
|---|---|---|---|
| 2 | 1.0% | 0.5% | 0% |
| 4 | 2.0% | 1.0% | 0% |
| 6 | 3.0% | 1.5% | 0% |
| 12 | 6.0% | 3.0% | 0% |
| 24 | 12.0% | 6.0% | 0% |

  - A full taker round trip on $56 costs $0.28. A single 25% step costs 0.0625% of equity at taker.
- **Break-even rule.** A trade is worth taking only if its expected gross edge exceeds the round-trip cost: 0.5% at taker, 0% at maker, plus spread and slippage. At 12+ round trips a year, taker fees can eat a large share of a typical trend edge.
- **Value of maker-only.**
  - At 0% maker, entries can be maker orders. That suits trend entries, which are rarely urgent at a daily horizon.
  - Exits under a risk limit (daily loss or drawdown envelope) should be allowed to take liquidity. Paying 0.25% is a cheap insurance premium compared with a missed exit during a fast drop.
  - Recommended policy: maker-first with a time-out, then taker fallback, which the bot already has ("V0.04-3: Maker-first core execution"). Log the maker fill rate and the cost of missed fills (price moved away). Only that log shows whether maker-only actually adds value.
- **Venue tiers don't matter here.** At $56, volume tiers are unreachable (tiers start at $10k+ monthly volume). Fee tier shopping is irrelevant. The maker/taker split is the only fee lever.

### Gaps
- I could not access CEX.IO's official fee page to confirm the current schedule or whether 0% maker applies at the lowest tier. The bot's balance-verified fee measurement remains the source of truth.
- I found no CEX.IO-specific spread or slippage data for small BTC orders.

## Q4. Counterparty / exchange risk: failure history and rates, CEX.IO status as of 2026, best practices, proof of reserves

### Takeaway
Exchange failure is a large, documented risk. In the classic study, about 45% of early bitcoin exchanges closed, often taking customer funds with them. Even in 2022-2025, large platforms froze withdrawals or were hacked, and customers waited years for partial recovery. CEX.IO is a long-running exchange (since about 2013) with several registrations (Cyprus CIF, Spain VASP, UK FCA MLR registration, US state licences, Gibraltar). I found no reported exchange hack, but also **no verifiable proof of reserves and no confirmed MiCA authorization** as of late 2026. It also received an FDIC "false/misleading insurance claims" letter in 2023. For $56 the absolute loss at stake is small. Still, the right rule is to keep only working trading capital on the exchange, and to withdraw to self-custody above a threshold once the account grows.

### Cited Findings
**Failure rates and history**
- Moore & Christin, "Beware the Middleman" (Financial Cryptography 2013), studied 40 bitcoin exchanges:
  - **18 closed (45%)**;
  - 9 suffered breaches, and 5 of those later closed;
  - 13 closed without any announced breach;
  - higher-volume exchanges were **less likely to close but more likely to be breached**.
  - Reimbursement figures conflict between sources. One summary says 5 closed exchanges did not reimburse and 6 claim to have. The authors' slides say 45% of closed exchanges did not reimburse. — [Moore & Christin paper (PDF)](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13.pdf); [slides](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13-slides.pdf); [CoinDesk summary](https://hotfix.coindesk.com/de/markets/2013/04/26/bitcoin-exchanges-customers-face-high-risk); [ScienceDaily](https://www.sciencedaily.com/releases/2013/04/130424161112.htm)
- Moore, Christin and Szurdi (ACM TOIT 2018 / follow-up): of 80 exchanges operating through March 2015, 38 later closed (about 48%). In the revised data, 25 exchanges were breached and 15 of those closed. — [Moore, Christin, Szurdi (PDF)](https://jszurdi.github.io/content/academicpapers/toit18.pdf); [Fortune 2016](https://fortune.com/2016/08/29/risk-of-bitcoin-hacking-is-real/)
- Later survival models (Fantazzini & Calabrese 2021; Magomedov & Fantazzini 2025): the probability that an exchange stays operational depends significantly on its age, daily trading volume and cybersecurity scores. — [Fantazzini & Calabrese, JRFM 2021](https://mdpi.com/1911-8074/14/11/516); [MPRA paper 123416 (2025 working paper, attribution per search summary)](https://mpra.ub.uni-muenchen.de/123416/1/MPRA_paper_123416.pdf)
- Chainalysis on 2025:
  - more than **$3.4B** stolen from January to early December (another tally with TRM data says about $2.7B);
  - the **Bybit hack (about $1.4-1.5B, Feb 21, 2025, attributed to North Korea) was about 44%** of the total;
  - three hacks made up 69% of losses;
  - centralized services remain exposed mainly through **private-key compromise** (88% of Q1 2025 stolen value);
  - attacks on individual wallets are rising;
  - Phemex lost about $73-85M from hot wallets in Jan 2025. — [The Block, Chainalysis 2025](https://www.theblock.co/post/382477/crypto-hack-2025-chainalysis); [TechCrunch](https://techcrunch.com/2025/12/23/hackers-stole-over-2-7-billion-in-crypto-in-2025-data-shows/); [The Block, biggest hacks of 2025](https://www.theblock.co/post/380992/biggest-crypto-hacks-2025)
- 2022 withdrawal freezes and recoveries:
  - Voyager's initial recovery was **35.72%** of claims, up to 63.74% if it fully prevailed in its litigation against FTX;
  - Celsius customers were expected to recover **67-85%** (July 2024);
  - one source cites **119% cash recovery** for FTX customers (claims valued at petition-date prices, so in-kind BTC holders lost the later rally). I found no corroboration of this figure. — [Blockworks, Voyager](https://blockworks.co/news/voyager-liquidation-procedures); [Bloomberg Law, Celsius/FTX](https://news.bloomberglaw.com/crypto/celsius-pursuit-of-mashinsky-highlights-crypto-customer-fortunes)

**CEX.IO-specific (status uncertain; mostly secondary sources)**
- CEX Markets Ltd holds a CySEC CIF licence (granted 2020). — [Finance Magnates](https://www.financemagnates.com/cryptocurrency/regulation/exclusive-crypto-exchange-cex-io-secures-cysec-cif-license/)
- UK: CEX.IO paused UK services after the FCA's October 2023 financial-promotion regime. It resumed after its UK entity obtained FCA registration under the Money Laundering Regulations (reported September 2024). One aggregator dates an FCA AML registration to March 12, 2026. **The dates conflict.** — [The Block, 2024-09-12](https://www.theblock.co/news/regulation/2024-09-12-cex-io-uk-fca-316057); [Cryptonews](https://cryptonews.com/news/cex-io-resumes-uk-operations-after-meeting-fca-compliance-requirements/); [wherelegalcrypto aggregator (low reliability)](https://wherelegalcrypto.pages.dev/exchanges/cexio/)
- Spain: VASP registration with the Bank of Spain and a Spanish hub. — [Cryptonews](https://cryptonews.com/news/cex-io-expands-within-europe-with-new-hub-and-license-from-the-bank-of-spain/)
- Gibraltar: DLT provider licence reported (2019). — [Gibraltar Law](https://www.gibraltarlaw.com/?p=16538)
- US: FinCEN MSB registration since 2015. State coverage is reported as 28 or 31 states plus DC (figures conflict). Its Alaska money-transmitter licence explicitly does **not** permit transmitting virtual currency. — [FF News](https://ffnews.com/newsarticle/cex-io-has-expanded-operations-to-31-states-and-the-district-of-columbia); [Alaska licence (PDF)](https://www.commerce.alaska.gov/web/portals/3/pub/AK-MT-011590.pdf)
- **MiCA:** the EU transitional (grandfathering) period ended July 1, 2026, and ESMA's register listed about 294-321 authorised CASPs by mid/late 2026. **I found no search result showing CEX.IO in the ESMA MiCA register.** One aggregator states CEX.IO is not in it and that its card business was suspended in February 2026 after Poland's KNF revoked a partner's licence. Both claims are unverified. — [KPMG Cyprus, CASP grandfathering](https://assets.kpmg.com/content/dam/kpmgsites/cy/pdf/2026/CASPs-Grandfathering-Period-June-2026.pdf.coredownload.inline.pdf); [Cointelegraph, ESMA register update](https://cointelegraph.com/news/esma-mica-register-new-casps-stanchart-update); [ESMA MiCA page](https://esma.europa.eu/esmas-activities/digital-finance-and-innovation/markets-crypto-assets-regulation-mica); [crypto-economy aggregator](https://crypto-economy.com/exchanges/cex-io/)
- FDIC letter (Feb 15, 2023) to CEX.IO Corp. CEX.IO's website said USD in fiat wallets was FDIC-insured up to $250k. The FDIC said such statements "appeared to be false and misleading" and demanded corrective action. I found no record of a later penalty. — [FDIC letter (PDF)](https://www.fdic.gov/resources/regulations/laws/section-18a4-of-fdi-act/letters/2023-02-15-lutskeyvch-et-al.pdf)
- Security record: one aggregator lists **0 recorded hack incidents** for CEX.IO and found **no proof of reserves** on its site. The same source warns that "no record is not a guarantee". CEX.IO runs a public bug bounty on HackenProof. — [crypto-economy aggregator](https://crypto-economy.com/exchanges/cex-io/); [HackenProof CEX.IO program](https://hackenproof.com/programs/cex-dot-io-web-and-mobile)

**Proof of reserves (PoR) limits**
- PoR without liabilities does not show solvency. A Merkle tree cannot reveal accounts left out before it was built. Audits are point-in-time and selective. Wallet signatures prove control of addresses, not ownership or the absence of debts (Kraken CEO Powell; Bank of America 2022). Proposed fixes are proof of liabilities and zero-knowledge proofs of solvency. As of late 2026, "exchanges still prove assets without proving solvency". — [CryptoSlate, four years after FTX](https://cryptoslate.com/four-years-after-ftx-crypto-exchanges-still-prove-assets-without-proving-solvency/); [CryptoSlate, Powell](https://cryptoslate.com/krakens-powell-says-binance-proof-of-reserve-is-pointless-without-liabilities/); [CoinDesk, Bank of America](https://www.coindesk.com/tech/2022/11/18/bank-of-america-says-crypto-exchanges-proof-of-reserves-have-too-many-shortcomings/); [Cobo, flaws of Merkle-tree PoR](https://www.cobo.com/post/flaws-of-merkle-tree-proof-of-reserves-and-thoughts-on-improvement)
- PoR did not prevent hacks: CoinEx was hacked in 2023 despite publishing PoR. — [Onramp](https://onrampbitcoin.com/knowledge-center/why-proof-of-reserves-didnt-prevent-bitcoin-hacks)

### Inferences
- The historical base rate is about 45-48% closures among early exchanges, many without full reimbursement. Recent failures (FTX, Celsius, Voyager) took 1-3+ years to pay out partially. A sensible planning assumption for any single CEX is a **non-trivial yearly probability of a freeze or loss**. Exact current rates are unknown, perhaps low single-digit percent for an established venue; that is an inference, not a sourced figure.
- **Practical rules, scaled to this account:**
  - At $56, splitting across venues is counter-productive. Each venue's ~$10-20 minimum order would make the bot untradeable.
  - Better: keep everything on one venue while small, and set a **withdrawal threshold**. Example: once the bot's capital exceeds the amount the user is willing to lose to a venue failure, sweep any excess beyond what the strategy needs to a self-custody wallet. Or, as the account grows past a few thousand dollars, open a second venue.
  - Fiat or stablecoin cash also carries counterparty risk (FDIC letter: USD on CEX.IO is not FDIC-insured).
- Watch for warning signs: withdrawal delays, sudden fee or limit changes, licence revocations, banking-partner losses (such as the reported 2026 card-partner suspension), and absence from the MiCA register for EU users.
- A long-term BTC holding the user wants to keep should not sit on the trading venue. Only the strategy's working capital needs to be there.

### Gaps
- I could not reach cex.io's official licence page or the ESMA register, so CEX.IO's MiCA status as of 2026-12 is **unconfirmed**. Check the register directly.
- From background knowledge, not verified in this session: CEX.IO operated the GHash.io mining pool, which briefly neared or exceeded 50% of Bitcoin hashrate in 2014. This should be verified before inclusion.
- I found no current, sourced annual failure probability for top-50 exchanges in 2023-2026.
- I could not confirm whether CEX.IO offers withdrawal address whitelisting or withdrawal locks.

## Q5. Operational risk for a bot on a home Windows PC: outages, API key security, backups, safeguards and kill switches

### Takeaway
The dominant operational risks are: a leaked API key, a crashed or offline PC while the bot holds a position, clock or nonce errors, and silent state corruption. Industry guidance is consistent:
- trade-only keys (no withdraw permission);
- IP allowlisting;
- keys stored outside the code;
- separate keys per process;
- regular key rotation.

On top of that, the bot should fail safe: on a lost connection it holds its state rather than trading blindly. It also needs an independent, exchange-side or manual kill switch.

### Cited Findings
- Kraken guidance (representative of major exchanges):
  - set the minimum permissions; "a key used only for placing orders does not need Withdraw Funds";
  - lock keys to the IP addresses of the trading system, which "prevents almost all key misuse even if the key is leaked";
  - optional key expiry;
  - never embed keys in source code (use environment variables or a secrets manager);
  - rotate keys periodically;
  - optional 2FA on API keys. — [Kraken API keys guide](https://docs.kraken.com/exchange/guides/rest/api-keys); [Kraken support, API key permissions](https://support.kraken.com/articles/360000919966-api-key-permissions)
- Nonce and clock: the nonce must strictly increase, and an incorrect system clock is "the most common cause" of invalid-nonce errors. One key shared across several processes causes nonce races, so split keys rather than widening the nonce window. — [Kraken blog](https://blog.kraken.com/?p=33857); [Kraken API keys guide](https://docs.kraken.com/exchange/guides/rest/api-keys)
- General bot-key guidance: withdrawal permission "should always stay off". With IP allowlisting, requests from other addresses are rejected even with a correct key and secret. — [Bitsgap Academy](https://bitsgap.com/academy/tools/api-key-permissions); [WhiteBIT security best practices](https://docs.whitebit.com/best-practices/security)
- CEX.IO-specific: keys are created per portal (Wallet vs Spot Trading) with permission checkboxes. Tax tools need only "Account Balance" or "Read". I found no public confirmation of CEX.IO IP-allowlist support. — [Koinly CEX.IO guide](https://koinly.io/integrations/cex-io/)
- Key compromise is the main attack vector in exchange hacks, and attacks on individuals' wallets rose in 2025. — [The Block, Chainalysis 2025](https://www.theblock.co/post/382477/crypto-hack-2025-chainalysis)

### Inferences
**Recommended safeguards for this setup:**
1. **API keys.** Three separate keys:
   - the trading bot: trade and read only, **no withdraw**;
   - a read-only key for monitoring and tax;
   - no withdraw-capable key at all.
   - Allowlist the home IP if CEX.IO supports it. A home IP that changes will break this; then rely on no-withdraw plus 2FA on the account.
   - Store keys in Windows Credential Manager or DPAPI-encrypted files, never in the repository or in backups in plain text.
2. **Account security.**
   - Hardware or TOTP 2FA, a unique password, and an anti-phishing code if offered.
   - Withdrawal address whitelist with a time lock, if offered.
   - Email alerts for logins and withdrawals.
3. **PC reliability.**
   - Disable sleep and automatic reboots for Windows Update during trading hours (or schedule them).
   - UPS optional.
   - Run the bot as a service or scheduled task with auto-restart.
   - Time sync (w32time) to avoid nonce and signature errors.
   - A watchdog or heartbeat that alerts (phone push) if no heartbeat arrives within N minutes.
4. **Fail-safe logic.**
   - On startup, reconcile the exchange balance and open orders against internal state before any trade.
   - Make orders idempotent (client order IDs).
   - Cancel stale open orders.
   - If data is stale or the API errors exceed a limit, trade nothing new.
   - Daily-loss and drawdown halts (already in the envelope) should block new risk-increasing orders, but should **not block risk-reducing exits**.
5. **Kill switches.**
   - (a) A local "freeze" button (exists per the task list).
   - (b) A file or flag the bot checks every cycle.
   - (c) Manual exchange-side action, such as revoking the API key, which works even if the PC is compromised or offline.
   - Document a one-page runbook.
6. **Backups.**
   - Automated copies of state, trade logs and config to a second location (cloud or USB), excluding secrets, with tested restore (the bot already has a 14-day backup).
   - Keep trade history exports from the exchange as an independent record.
7. **Position while offline.** For a daily-horizon spot long/flat bot, an outage is mostly a **missed signal** risk, not a liquidation risk, because there is no leverage. The worst case is holding BTC through a crash while offline. A resting exchange-side stop order could cover this if CEX.IO supports stop orders via API. That is unverified, and a stop also adds taker cost and whipsaw risk.

### Gaps
- I could not verify from CEX.IO documentation whether its API supports IP allowlisting, withdraw-permission separation, key expiry, or server-side stop orders.
- I found no statistical data on downtime of home-hosted retail trading bots.

## Q6. Behavioral and governance rules: keeping a human operator from overriding the system at the worst times; how professionals run risk budgets

### Takeaway
The evidence that rules beat judgment is broad (clinical-vs-statistical prediction). But evidence that **overrides specifically** hurt is thin, and systematic vs discretionary fund comparisons are mixed by asset class. Professionals do not rely on willpower. They pre-commit to **drawdown-based capital limits**: a soft stop that halves risk, a hard stop that cuts it, and pre-agreed reviews. For a one-person bot, the practical equivalents are a written policy, cooling-off delays on manual overrides, and logging and scoring every override.

### Cited Findings
- "Models beat experts": advocates cite Meehl's review of decades of studies and attribute the edge to models avoiding behavioral bias. These are opinion and white-paper sources. — [Alpha Architect, "Are you trying too hard?"](https://alphaarchitect.com/2014/05/13/white-paper-trying-hard/); [AAII, The Case for Systematic Decision-Making](https://www.aaii.com/journal/article/the-case-for-systematic-decision-making)
- Harvey et al., "Man vs. Machine" (2017): systematic macro funds beat discretionary macro funds, while the reverse holds for equity funds on unadjusted returns. AQR concludes neither style is inherently better. Two Sigma finds similar average Sharpe ratios for systematic and discretionary macro over about 15 years. — [Harvey et al., Man vs Machine (PDF)](https://people.duke.edu/~charvey/Research/Published_Papers/P130_Man_vs_machine.pdf); [AQR, Systematic vs Discretionary](https://www.aqr.com/insights/research/alternative-thinking/systematic-vs-discretionary); [Two Sigma](https://www.twosigma.com/?p=5267)
- Multi-manager practice (anecdotal, forum sources): a **soft stop at about 5% drawdown from the high-water mark**, where capital is typically halved, and a **hard stop at about 7.5%**, where the manager is cut entirely. Practice varies by firm (some measure from 0, some from a rolling high-water mark). — [Wall Street Oasis, drawdown limits at MMs](https://www.wallstreetoasis.com/forum/hedge-fund/drawdown-limits-at-mms); [WSO, multi-manager risk limits](https://www.wallstreetoasis.com/forum/hedge-fund/multi-manager-risk-limits)
- Academic framing: firms typically set **less strict stop-out rules for managers with higher Sharpe ratios**. Investors often pull money when a maximum-drawdown threshold is crossed. — [Stop-out working paper (eScholarship)](https://escholarship.org/content/qt758637dr/qt758637dr.pdf); [Man Institute, "You're fired"](https://www.man.com/maninstitute/youre-fired); [Man Institute, drawdowns](https://www.man.com/insights/drawdowns)
- Intermediate drawdown thresholds can create a "magnet effect" (pull to the limit). — [Hedge fund risk management deck (Slideshare)](https://www.slideshare.net/slideshow/schachterhedgefundriskmanagement20150917/54501396)

### Inferences
- **Scale the professional template to this bot.** The existing envelope (20% max DD, 5% daily loss) is loose relative to pod-shop norms (5%/7.5%), but BTC's volatility is roughly 3-4× a typical equity book's. A tiered rule would mirror pro practice:
  - at −10% from peak: halve the bot's "authority" (max exposure, or only V7 core allowed);
  - at −20%: freeze to cash or core-only plus a human review;
  - restore authority only after a pre-defined recovery or time period.
  - Because a higher Sharpe justifies looser stops, tie the limits to the strategy's **measured** forward Sharpe, not its backtest Sharpe.
- **Override hygiene for the operator:**
  - write the policy down;
  - require a cooling-off delay (for example 24 hours) before any manual override that *increases* risk;
  - allow immediate risk-*reducing* overrides;
  - log each override with a reason and later score it against the system ("override P&L");
  - never change parameters during a drawdown; review only on a schedule (monthly or quarterly);
  - pre-register any strategy change and test it in paper or shadow mode first (the bot already has shadow and PREREG mechanisms).
- **Deposits during drawdowns.** Pre-commit the monthly deposit as automatic, so the human does not stop depositing after losses. Stopping deposits at lows is the deposit-side equivalent of a bad override.

### Gaps
- I found no rigorous study that directly measures the P&L of human overrides on systematic retail strategies.
- The pod-shop drawdown numbers are anecdotal forum posts, not audited disclosures.

## Q7. Tax and record-keeping for a retail crypto trader (general; Israel as a possible jurisdiction)

### Takeaway
Most tax systems require a record of every disposal (date, quantity, proceeds, cost basis, fees). Israel's Tax Authority (ITA) treats crypto as an **asset, not currency**:
- individual gains are generally subject to **capital gains tax at 25%**;
- activity that amounts to a **business** (frequency, volume, organization, expertise) can be taxed as ordinary income at marginal rates up to about 50%;
- surtaxes apply above a high income threshold.

The guidance rests on circulars and position papers rather than statute, and the State Comptroller (2024) flagged significant uncertainty. Every BTC sale by the bot is a taxable event, so the bot's trade log is a tax record. General information only; consult a qualified Israeli tax adviser.

### Cited Findings
- The ITA's position (2017-2018 circulars): cryptocurrencies are taxable assets (not "currency"). Individual investors pay **25% capital gains tax** "as long as their activity does not amount to a business". Business activity is taxed at marginal rates (up to about 50%) based on case-law factors such as frequency, organization and expertise. — [Globes, ITA targets crypto profits](https://en.globes.co.il/en/article-israel-tax-authority-targets-cryptocurrency-profits-1001354056); [CoinDesk, Israel taxes bitcoin as property](https://www.coindesk.com/israel-confirms-will-tax-bitcoin-property); [Crowe Israel](https://www.crowe.com/il/insights/taxation-of-cryptocurrencies); [EY 2018 alert](https://globaltaxnews.ey.com/news/2018-6085-israeli-tax-authorities-address-issues-regarding-issuance-of-utility-tokens-blockchain-technologies-and-cryptocurrencies-including-related-tax-benefits)
- KPMG lists 25% capital gains tax for individuals (23% for entities). In February 2025, Israel published **draft regulations on withholding tax for digital-asset transactions**. Final status is unknown. — [KPMG Tax News Flash, Feb 2025](https://kpmg.com/us/en/taxnewsflash/news/2025/02/tnf-israel-draft-regulations-on-withholding-tax-for-digital-asset-transactions.html)
- Surtax (PwC): 3% on total taxable income above ILS 721,560 (2025 threshold), plus an additional 2% on capital income (including capital gains) above the same threshold. Sources differ on how the components stack. Irrelevant at this account size, but relevant in principle. — [PwC Israel, taxes on personal income](https://taxsummaries.pwc.com/israel/individual/taxes-on-personal-income); [PwC significant developments](https://taxsummaries.pwc.com/Israel/individual/significant-developments)
- The State Comptroller (November 2024) found the ITA's crypto rules "do not comprehensively address the subject and have not been codified into law", with only three crypto publications since 2018. A draft bill would codify crypto as an asset. — [State Comptroller 2024 report (PDF)](https://library.mevaker.gov.il/sites/DigitalLibrary/Documents/2024/2024.11-75A-PartB/EN/2024-Digital-currency-Brochure-EN.pdf); [Globes, ITA closing loopholes](https://en.globes.co.il/en/article-Israel-Tax-Authority-to-close-cryptocurrency-loopholes-1001493671)
- A 2024 Jerusalem Post tax column: the newer ITA procedure covers capital gains payment and does not discuss business profits. — [vLex/JPost, Paying tax on bitcoin](https://il.vlex.com/vid/your-taxes-paying-tax-1032191970)
- Tax software can import CEX.IO history through a read-only key (Wallet "Account Balance" permission, or Spot "Read"). — [Koinly CEX.IO guide](https://koinly.io/integrations/cex-io/)
- Unreliable source to avoid: a page claiming 25-33% rates and a $50k registration requirement for foreigners is not supported by the other sources. — [Beaumont Capital Markets (flagged as unreliable)](https://beaumont-capitalmarkets.co.uk/israel-2026-crypto-tax-foreign-investors-complete-guide/)

### Inferences
- **Record-keeping the bot should automate**, per fill:
  - UTC timestamp, pair, side, quantity, price, fee and fee currency;
  - order ID, maker/taker flag;
  - USD value, and the ILS value at the transaction date (Israeli reporting is in ILS);
  - deposits and withdrawals with their own values.
  - Keep a running cost-basis lot ledger (FIFO is common; confirm the method accepted locally).
  - Keep the raw exchange CSV exports as an independent copy.
  - Retain records for the statutory period (typically 7 years in Israel per general practice; unverified here).
- **Trading frequency and the "business" test.** A bot trading frequently and systematically could in principle push the activity toward "business" treatment, which carries a higher marginal rate and possibly National Insurance. For a $56 account the amounts are trivial, but the classification question grows with the account. This is general information only.
- **Small gains still need records.** Many small trades each realize a gain or loss. A low-turnover strategy simplifies tax reporting as well as cutting fees.

### Gaps
- I could not access the ITA's own circular texts (Hebrew) or confirm whether the 2025 withholding regulations or the crypto bill have been finalized as of 2026-12.
- I could not confirm the exact record-retention period or the accepted cost-basis method from an official Israeli source.
- I found no ITA guidance specific to automated or bot trading.
