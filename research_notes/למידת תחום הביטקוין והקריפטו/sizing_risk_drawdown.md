# Position sizing, growth-optimal betting, drawdown control and risk of ruin for a small, deposit-funded spot BTC account

**Method note (read first).** Research date 2026-12-16. The charter (`00_charter.md`) and the earlier notes `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` and `research_notes/מחקר תחרותי לפי המטרה/gap_core_risk_shape_gate.md` were read first. This note does not repeat them.

**Access limits in this session:**
- **WebFetch failed for every host tried**, because these hosts are outside the session's allowed network domains: dspace.mit.edu, www.eecs.harvard.edu, arxiv.org, www.nber.org and matthewdowney.github.io. To read these primary papers directly, the hosts must be allowed in the session's network settings.
- **WebSearch ran out twice.** The search budget is shared by all agents in the run, so only 7 searches went through.
- So the **web findings below are abstract-level or search-summary-level**. They are marked "(abstract/summary)". No full paper was read.
- Several findings come from sibling notes in this folder (`books_systematic.md`, `tricks_lore.md`, `trend_momentum.md`, `microstructure_orderflow.md`) and from the earlier note. They are marked "(via <note>)".

**What I did instead:** the closed-form math and a synthetic Monte Carlo study.
- **The math** is my own derivation. It can be checked line by line and is labelled "Derivation".
- **The Monte Carlo used no market data,** so it does not use up the charter's trial budget or touch the held-out year. Its scripts are in the session scratchpad and are not saved to the repo.
- **The Monte Carlo is illustration, not evidence.**
- **Its synthetic model:** a long/flat "core" as a 2-state Markov regime.
  - It is in the market 55% of days, with a mean in-spell of 40 days.
  - In-state daily returns are Student-t(3), scaled to 71% annual volatility and capped at -60%.
  - 8,000 paths, 6 years, daily decisions.
  - The whole-stream Sharpe ratio (SR) is set to 1.28 (V7ns in-sample), 0.8 (haircut) or 0.5 (pessimistic).
  - Lot = 23 USD. Deposits = 25 USD every 30 days from an 85 USD start.

**Grades follow charter section 6:**
- **[E]** out-of-sample or replicated evidence.
- **[P]** partial, in-sample or a single source.
- **[N]** tested and failed.
- **[?]** a claim with no evidence.
- A mathematical theorem is graded [E] only for its own assumptions (known parameters, i.i.d. returns, continuous trading, no costs). That says nothing about BTC.

**Already known locally (not redone):**
- These failed: the vol target for the core, the drawdown brake, and price stops on the core [N].
- The family PBO of the core-shape gate was 0.66-0.78.
- In sample, trend blends buy drawdown much more cheaply than de-leveraging does. At a drawdown of about -50%, the C8 blend kept 69.0% CAGR, against 50.1% for simply holding 70% of V7ns (`gap_core_risk_shape_gate.md`).
- Sibling notes already propose:
  - a Kelly-curve diagnostic with half-Kelly margin (books_systematic-H1);
  - partial adjustment (books_systematic-H5);
  - timing-luck tranching (books_systematic-H9);
  - greedy integer optimisation for several coins (books_systematic-H8);
  - Carver's minimum-capital rule (books_systematic-R11);
  - a deposit-deployment horse race (tricks_lore-H5);
  - an envelope audit (tricks_lore-H7);
  - a risk-at-stop gate (tricks_lore-H10).
- This note adds what those do not cover:
  - the size of the estimation-error haircut;
  - the exact growth cost of hard drawdown floors, and a cash-lock hazard for deposit-funded accounts;
  - band width at 0% fees under a minimum lot;
  - a human-capital rule for deposits;
  - stop evidence by sleeve type.

---

## Q1. Fractional Kelly under parameter uncertainty for a BTC trend core: what fraction, what evidence?

### Takeaway
The math is settled. Never bet above Kelly. With an estimated edge, shrink further by about k* = SR²T/(SR²T+1), where T is the record length in years. Overbetting by 2x gives zero growth. Plugging in the estimated edge unshrunk can give negative expected growth when SR²T < 1.

For a trend core with about 12 years of history, the statistical shrink is mild: k* ≈ 0.88-0.95. The real uncertainty is the *size of the edge out of sample*. The local evidence is that V7ns's in-sample edge over hold is mostly a drawdown cut, not added return.

Back-calculated from V7ns's published statistics, the stream's full Kelly multiplier is about 2.4x in sample. That drops to about 1.5x at a haircut SR of 0.8, and below 1.0 at SR 0.4. So half-Kelly sits *above* 1.0 (100% BTC when "in") only if the in-sample SR roughly holds. For spot, the 1.0 cap is therefore about right, not too aggressive. For sleeves with short shadow records, k* is tiny (0.1-0.4), so their correct size is close to zero at this account size.

### Cited Findings
- **Baker and McHale, "Optimal Betting Under Parameter Uncertainty: Improving the Kelly Criterion".** Decision Analysis 10(3), 2013, pp. 189-199.
  - The Kelly rule uses an estimated win probability and ignores the uncertainty around it. "To improve out-of-sample performance the size of the bet should be shrunk in the presence of this parameter uncertainty."
  - They compare ways to estimate the shrinkage factor, in simulation and on tennis betting data, and the shrunk bets beat unadjusted Kelly.
  - [E for the principle (simulation and an out-of-sample betting test); P for any specific factor]
  - (abstract/summary) — [IDEAS/RePEc](https://ideas.repec.org/a/inm/ordeca/v10y2013i3p189-199.html); [INFORMS](https://pubsonline.informs.org/doi/fpi/10.1287/deca.2013.0271); [Salford repository](https://salford-repository.worktribe.com/output/1410355/optimal-betting-under-parameter-uncertainty-improving-the-kelly-criterion)
- **Secondary reading of Baker-McHale:** within that model it is "always optimal to shrink" (full Kelly is never optimal), without needing to specify the uncertainty distribution. The paper's specific numbers assume a beta distribution for the uncertainty. [P, secondary blog] — [S. Morse notes](https://stmorse.github.io/journal/odds4.html)
- **Metel (2017)** extends the Baker-McHale shrinkage factor from two-outcome bets to many-outcome events (horse races). [P] (abstract/summary) — [arXiv 1701.02814 (ar5iv)](https://ar5iv.arxiv.org/html/1701.02814)
- **MacLean, Thorp and Ziemba:**
  - It "never pays to bet more than the Kelly strategy because then risk increases (lower security) and growth decreases".
  - Fractional Kelly gives smoother wealth paths with generally less final wealth.
  - Even full Kelly can lose most of one's wealth after many favourable bets.
  - [E as mathematics] (via `books_systematic.md` and the earlier note, search summary) — [Good and bad properties of Kelly (PDF)](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf)
- **Simulations with an uncertain win probability:** the growth-optimal multiple of Kelly falls as uncertainty grows, to about 0.5 at high uncertainty. [P] (via the earlier note) — [Downey simulations](https://matthewdowney.github.io/uncertainty-kelly-criterion-optimal-bet-size)
- **Practitioners:**
  - Chan: "it is never advisable to set L to be more than K/2" because of estimation error.
  - Carver: the Kelly-optimal vol target equals the expected SR. Use half-Kelly of a *haircut* SR, and plan with SR ≤ 1.0. His worked example cuts a backtest SR of 1.0 to 0.75, which gives a half-Kelly vol target of about 37%.
  - [P, practitioner] (via `books_systematic.md`) — [Chan 2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=0); [notes on Systematic Trading](https://threadreaderapp.com/thread/1234306875379683328.html)
- **Vince's optimal f** (the fraction that maximises historical geometric growth) produces large drawdowns. Maier-Paape proposes a fraction constrained by the current drawdown. [P] (via `books_systematic.md`) — [Journal of Risk](https://www.risk.net/journal-of-risk/5603246/risk-averse-fractional-trading-using-the-current-drawdown)
- **The drawdown-constrained growth-optimal portfolio is "a dynamic version of the so-called fractional Kelly strategy".** [E as mathematics] (via the earlier note) — [Kardaras, Obłój, Platen, arXiv 1206.2305](https://arxiv.org/pdf/1206.2305)
- **Local facts:**
  - V7ns 2014-2025: CAGR 71% at 0% fee, MaxDD -65.5%, ΔSharpe vs hold +0.35 (charter §3).
  - V7ns Sharpe 1.28, statistically equal to free trend ensembles (`trend_momentum.md`).
  - Vol sizing "trades return for drawdown about one-for-one; it adds no reliable Sharpe" (`gap_core_risk_shape_gate.md`). [N for vol scaling on the core]

### Inferences
- **Derivation 1 (shrinkage under estimation error).**
  - Setup: continuous-time log growth g(f) = fμ − f²σ²/2. The Kelly fraction is f* = μ/σ² and g* = SR²/2. The mean is estimated from T years of i.i.d. data, so μ̂ ~ N(μ, σ²/T).
  - Betting k·μ̂/σ² gives E[g] = SR²·(k − k²(1 + 1/(SR²T))/2).
  - This is maximised at **k* = SR²T/(SR²T + 1)**, which keeps k*·g* of the growth.
  - The plug-in rule (k = 1) keeps only (1 − 1/(SR²T))·g*, which is negative when SR²T < 1.
  - Also, from g(f): betting 2f* gives zero growth.

  | SR | T = 1 yr | T = 3 | T = 5 | T = 12 |
  |---|---|---|---|---|
  | 0.5 | k* 0.20 (plug-in keeps −300%) | 0.43 (−33%) | 0.56 (+20%) | 0.75 (+67%) |
  | 0.8 | 0.39 (−56%) | 0.66 (+48%) | 0.76 (+69%) | 0.88 (+87%) |
  | 1.0 | 0.50 (0%) | 0.75 (+67%) | 0.83 (+80%) | 0.92 (+92%) |
  | 1.28 | 0.62 (+39%) | 0.83 (+80%) | 0.89 (+88%) | 0.95 (+95%) |

  - This only covers sampling noise in the mean. Regime change, publication decay and selection bias (the PBO of 0.66-0.78 on core shapes) are separate, and usually larger. Handle them with an SR haircut *before* applying k*.
- **Derivation 2 (what Kelly says for V7ns, from published numbers only, no new data look).**
  - Inverting CAGR 71% (log growth 0.536) and SR 1.28 under a lognormal approximation gives stream σ ≈ 0.53 and μ ≈ 0.68. So the stream's full Kelly multiplier is f* ≈ 2.4 and half-Kelly ≈ 1.2.
  - With a haircut SR of 1.0, 0.8, 0.6 or 0.4, f* becomes about 1.9, 1.5, 1.1 or 0.76. Half-Kelly becomes about 0.95, 0.76, 0.57 or 0.38.
  - **Reading:** the spot cap of 1.0 when "in" equals half-Kelly at a planning SR of about 1.0. That is Carver's planning ceiling, so the current core is not over-Kelly unless the true SR is below about 0.6.
  - Below about 0.8 the half-Kelly answer is 0.6-0.75. But the local gate showed that de-leveraging is the most expensive way to buy drawdown in sample (C8 69% vs 70%-V7ns 50% CAGR at an equal drawdown). That points to "blend", not "shrink", if the owner wants less risk.
  - This repeats the books_systematic-H1 question. It is computed here only from published summary statistics, as an aid to planning.
- **Derivation 3 (drawdown odds of fractional Kelly; known parameters, continuous trading).**
  - With fraction c of Kelly, log wealth is a Brownian motion with drift c(2−c)SR²/2 and volatility c·SR.
  - The chance of *ever* falling to a fraction x of the starting (or peak) wealth is **x^(2/c − 1)**, whatever the SR. Growth kept = c(2−c).

  | c | Growth kept | P(ever −30%) | P(ever −50%) | P(ever −65%) |
  |---|---|---|---|---|
  | 1 | 100% | 70% | 50% | 35% |
  | 0.75 | 94% | 55% | 32% | 17% |
  | 0.5 | 75% | 34% | 12.5% | 4.3% |
  | 0.33 | 55% | 16% | 3% | 0.5% |
  | 0.25 | 44% | 8% | 0.8% | 0.06% |

  - A full-Kelly bettor has a 50% chance of a −50% drawdown even with a *known* edge. Half-Kelly keeps 75% of the growth and cuts that chance to 12.5%. This is the cleanest argument for sizing at c ≤ 0.5 *of the true f\**.
  - Because f* is uncertain, "c = 0.5 of an estimate" can really be c = 1 or more. That is why haircut-then-halve matters.
- **Risk of ruin for this bot.**
  - Unlevered spot cannot be driven to zero by sizing. Classic "ruin" needs BTC → 0, venue failure, or leverage.
  - So the ruin risks are the venue (earlier note: about 45-48% of early exchanges closed), key compromise, and any future margin.
  - Sizing risk shows up as drawdown depth and time under water, and the danger of the owner quitting the strategy at the bottom. Derivation 3's table is the right owner-facing tool for that.
- **"Bet big to grow a small account fast" is wrong when the edge is positive.**
  - Kelly maximises long-run growth and (per MacLean-Thorp-Ziemba, via the earlier note) minimises the time to reach large goals.
  - Aggressive "bold play" is only optimal in sub-fair games. That is from my memory of Dubins-Savage, not verified here (see Gaps).
  - For this account the growth lever is deposits (Q4), not bet size.

### Gaps
- Baker-McHale's exact estimator and the size of its out-of-sample gain on the tennis data were not read (full text not reachable).
- **Not reachable, from memory only (to be verified before being cited):**
  - Rising and Wyner (2012), "Partial Kelly portfolios and shrinkage estimators";
  - Kan and Zhou (2007) on estimation risk in portfolio rules;
  - the Thorp-Samuelson debate;
  - Dubins-Savage "bold play".
- No crypto-specific peer-reviewed study of fractional Kelly for a BTC trend strategy was found. The one search attempted for it was not run (budget).
- Derivation 1 assumes i.i.d. normal returns. BTC is fat-tailed and its trend returns are regime-dependent. Both make the true f* smaller than the lognormal estimate.

---

## Q2. Drawdown-control overlays (CPPI, TIPP, Grossman-Zhou): evidence of reducing drawdown without killing CAGR in BTC?

### Takeaway
A hard floor tied to the running peak, W ≥ α·max(W), has an exact price in theory: **long-run growth falls to (1 − α) of the growth-optimal rate**. A 20% maximum drawdown keeps 20% of the growth. A 50% maximum drawdown keeps 50%.

That is the theory's best case: continuous trading, known parameters, no costs. In discrete time the policy loses its optimality, and costs can turn expected returns negative near the floor.

In a synthetic long/flat BTC-like core (fat tails, spot cap 1.0), the Grossman-Zhou (TIPP-like) overlay:
- did **not** beat simple fixed fractions at the same median drawdown;
- capped only the extreme tail;
- produced a **cash-lock**: after a drawdown the account sits near the floor with near-zero exposure and misses the recovery;
- with regular deposits, made ending below total deposits about 2-8 times as likely as fixed fractions did;
- at 85 USD with a 23 USD lot, became mostly unimplementable.

The only crypto portfolio-insurance study found reports better Omega ratios than buy-and-hold, but its method could not be checked. Overall, CPPI/TIPP/Grossman-Zhou is **not a candidate for the core**. It matches the local failure of the drawdown brake [N].

### Cited Findings
- **Grossman and Zhou (Mathematical Finance 3(3), 1993, pp. 241-276).**
  - Setup: wealth must stay at or above a fraction α of its running maximum.
  - For CRRA utility, the optimal risky holding is **proportional to the surplus above the floor**.
  - The floor is stochastic because it moves with the peak. That is unlike the fixed floor of Black-Perold or Grossman-Vila portfolio insurance.
  - At new highs the floor tends to rise faster than wealth, so the risky position is expected to shrink.
  - [E as mathematics] (abstract/summary) — [IDEAS/RePEc](https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html); [EconPapers](https://econpapers.repec.org/RePEc:bla:mathfi:v:3:y:1993:i:3:p:241-276)
- **Klass and Nowicki (Statistics & Probability Letters 74(3), 2005, pp. 245-252), "The Grossman and Zhou investment strategy is not always optimal":** the strategy does not keep its long-run growth optimality in discrete time. [E as mathematics] (abstract/summary) — [Lund University LUP](https://lup.lub.lu.se/record/223851); [EconPapers](https://econpapers.repec.org/RePEc:eee:stapro:v:74:y:2005:i:3:p:245-252)
- **Drawdown control "comes at the cost of a lower rate of wealth accumulation".** With proportional transaction costs in discrete time, the policy can make expected returns negative near the drawdown limit. A "decayed" (forgiven) drawdown raises long-run growth but gives looser control. [P] (via the earlier note and this session's search summary) — [Grossman-Zhou RePEc](https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html); [On Control of Drawdown, arXiv 2609.23272](https://arxiv.org/pdf/2609.23272)
- **CPPI background:** first studied by Perold (1986), then Black-Jones, Black-Rouhani, and Black and Perold's 1992 theory paper. [background] — [Wikipedia: CPPI](https://www.wikipedia.org/wiki/CPPI)
- **Ko, Son and Lee (Research in International Business and Finance 67, 2024), "Portfolio insurance strategy in the cryptocurrency market":**
  - Compares portfolio-insurance strategies in crypto.
  - Reports economic gains and lower downside risk (a higher Omega ratio) than buy-and-hold, and more utility from insurance in crypto than in stock markets.
  - Coins, period, costs and whether the tests are out of sample are unknown, because the full text is restricted.
  - [P] (abstract/summary) — [IDEAS/RePEc](https://ideas.repec.org/a/eee/riibaf/v67y2024ipas0275531923002611.html); [SKKU record](https://pure.skku.edu/en/publications/portfolio-insurance-strategy-in-the-cryptocurrency-market/)
- **A 2025 paper**, "Leveraging traditional financial asset protection methods for digital asset security" (International Review of Economics & Finance 99), appeared in search. Its content was not seen. [?] — [IDEAS/RePEc](https://ideas.repec.org/a/eee/reveco/v99y2025ics105905602500173x.html)
- **Vol targeting:**
  - It reduces extreme returns and drawdowns across assets but raises Sharpe only for equities and credit [E, futures/equities] (via the earlier note) — [Man Institute summary of Harvey et al. 2018](https://www.man.com/maninstitute/the-impact-of-volatility-targeting).
  - Real-time vol-managed portfolios usually lose to the originals [E] (via the earlier note) — [Cederburg et al. (PDF)](https://www.lehigh.edu/~xuy219/research/COWY.pdf).
- **Local:**
  - The drawdown brake and the vol target on the core failed [N] (charter §3).
  - Trend blends cut drawdown more cheaply than de-leveraging (`gap_core_risk_shape_gate.md`) [P, in sample, family PBO fails].

### Inferences
- **Derivation 4 (the growth cost of the Grossman-Zhou floor; log utility, known parameters, continuous trading, no costs).**
  - Let D = W − αM be the cushion over the peak-linked floor. Invest f*·D in the risky asset.
  - Between new peaks, log D grows at g* with volatility SR. At a new peak, dD = dW − α·dM. That pushes log D down by (α/(1−α))·d log M, while log M − log D stays stationary (a reflected process).
  - So the long-run growth G of log W satisfies G = g* − (α/(1−α))·G, which gives **G = (1 − α)·g***.
  - Exposure at the peak is f*·(1 − α).

  | Floor α | Max drawdown | Growth kept | Exposure at peak (f* = 1.5) |
  |---|---|---|---|
  | 0.35 | 65% | 65% | 0.98 |
  | 0.5 | 50% | 50% | 0.75 |
  | 0.65 | 35% | 35% | 0.53 |
  | 0.8 | 20% | 20% | 0.30 |

  - This confirms the formula the earlier note recalled but could not verify.
  - It explains why "drawdown brakes" fail on a high-volatility trend core. To hold BTC-core drawdowns to 20-35% you must give up 65-80% of the log growth, while a blend or fixed fraction gives up less at the same *typical* drawdown.
- **Synthetic Monte Carlo** (model in the method note; illustration only). Columns: median CAGR of unit NAV / median MaxDD / P(MaxDD > 50%) / 5th-percentile terminal wealth from 85 USD.

  | Policy | SR 1.28 | SR 0.8 | SR 0.5 |
  |---|---|---|---|
  | Fixed c = 1.0 (V7ns-like) | 71% / 52% / 57% / 255 | 34% / 61% / 78% / 55 | 14% / 68% / 88% / 23 |
  | Fixed c = 0.75 | 54% / 41% / 24% / 226 | 28% / 49% / 46% / 73 | 13% / 55% / 64% / 37 |
  | Fixed c = 0.5 | 35% / 29% / 2.7% / 180 | 20% / 35% / 11% / 86 | 10% / 40% / 23% / 54 |
  | Grossman-Zhou α = 0.5, m = 2.4 | 54% / 45% / 14% / 75 | 19% / 48% / 14% / 49 | 5% / 49% / 16% / 45 |
  | Grossman-Zhou α = 0.65, m = 2.4 | 35% / 32% / 0.7% / 78 | 13% / 34% / 0.5% / 61 | 4% / 34% / 0.4% / 57 |
  | Grossman-Zhou α = 0.8, m = 2.4 | 19% / 18% / 0% / 84 | 8% / 19% / 0% / 72 | 3% / 20% / 0% / 69 |
  | Grossman-Zhou α = 0.8, 85 USD, 23 USD lot | 7.6% / 17% / 0% / 76 | 2.5% / 17% / 0% / 74 | 0.7% / 17% / 0% / 72 |

  - At an equal median drawdown, fixed fractions match Grossman-Zhou at SR 1.28 and beat it at SR 0.8 and SR 0.5. At SR 0.8, c = 0.5 earns 19.5% vs 13.0% for α = 0.65 at about a 34-35% median drawdown.
  - Grossman-Zhou buys only the far tail (P(MaxDD > 50%) drops from about 3-23% to below 1%). It pays with a worse 5th-percentile terminal wealth, because of the cash-lock.
  - The overlay is also path-dependent. The ratchet (TIPP) never lets the floor fall, so a single crash early on can freeze the account for years.
- **Gap risk.** CPPI-type rules with multiplier m breach the floor when a single-period loss exceeds 1/m (25% for m = 4). BTC has had daily moves of that order (exact dates and sizes not sourced here, see Gaps). With the bot's daily core decisions this is a real breach mode, not a curiosity.
- **For this bot:** do not build CPPI, TIPP or Grossman-Zhou on the core or on account equity.
  - If the owner wants a hard limit on *how deep* losses can go, the cheaper tools are a fixed fraction chosen from Derivation 3's table, or the C8-type blend (owner's risk decision, per `gap_core_risk_shape_gate.md`).
  - A floor overlay could only make sense for a separate, explicitly capital-protected sleeve. Even there, the cash-lock must be monitored.

### Gaps
- Black and Perold (1992), Estep and Kritzman's TIPP (1988), Grossman-Vila and Cvitanić-Karatzas (1995) could not be opened or searched (budget). Their exact results are not cited here.
- Ko-Son-Lee's coins, period, costs and in-sample/out-of-sample status are unknown.
- No study was found of CPPI or drawdown floors on a *trend-following* BTC strategy, as opposed to buy-and-hold.
- The worst BTC daily losses (for CPPI gap risk) were not looked up. They can be read from the local Bitstamp data under a pre-registered descriptive query.

---

## Q3. Rebalancing bands and minimum-lot constraints: optimal band width for small accounts

### Takeaway
Classic band theory (Davis-Norman, Janeček-Shreve, Leland) sets band width by **trading cost**:
- the no-trade band is of order cost^(1/3), centred on the target;
- the welfare loss is of order cost^(2/3), which is much smaller.

At the bot's measured 0% fee, the only proportional cost is the half-spread (CEX.IO spread about 1.5-2.5 bp). The theory band is then only about ±2% around a 50% target. That is **far narrower than one lot**, which is 15-29% of equity at 85 USD, 5-10% at 250 USD and 1.3-2.5% at 1,000 USD.

So below about 1,000 USD the minimum lot, not cost, sets the band. The real design questions are **rounding** (to the nearest lot, floor, hysteresis or error diffusion) and a **dust policy**, not band width.

Carver's ±10% buffer is a cost-driven default for futures and is wider than needed at 0% fees. Above about 1,000 USD, a band of about one lot or about ±2-3% is enough, and the choice barely matters for growth.

### Cited Findings
- **Janeček and Shreve (2004):** for small transaction costs the no-transaction wedge is centred on the Merton line, with width of order the one-third power of the cost. [E as mathematics] (via a citing paper, summary) — [Hobson, Tse, Zhu (PDF)](https://www.ma.ic.ac.uk/~hz/ime2015.pdf)
- **The no-trade region is large, of order λ^(1/3), while the effect of the cost on the value function is smaller, of order λ^(2/3).** [E as mathematics] (summary) — [CMU Bachelier seminar notes (PDF)](https://www.math.cmu.edu/users/math/bachelier/seminar_3s/karel.pdf)
- **Martin and Schöneborn:** in a trading-band setting, the optimal buffer width for low costs is proportional to the cube root of the transaction cost, with an explicit constant. [E as mathematics] (abstract/summary) — [arXiv 1103.4934](https://www.arxiv.org/pdf/1103.4934)
- **Caveat for leveraged targets:** a 2024 paper notes that when the target is leveraged, the Merton line may lie outside the no-trade region (Shreve-Soner), which conflicts with the small-cost picture. This only matters if margin is ever used. [P] (summary) — [arXiv 2412.13669](https://arxiv.org/pdf/2412.13669v2)
- **Carver's pysystemtrade defaults:** `buffer_size: 0.10`, trade to the edge of the band. Forecast buffering is "more theoretically correct" because the band does not shrink to zero near a zero position. [P, design default] (via `books_systematic.md`) — [defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml); [backtesting.md](https://github.com/robcarver17/pysystemtrade/blob/master/docs/backtesting.md)
- **Carver's small-account answer** to integer positions is a greedy search for the integer portfolio with minimum tracking error to the unrounded one, plus a tracking-error buffer. Tested on futures. [P] (via `books_systematic.md`, search summary) — [qoppac, "Mr Greedy" (Oct 2021)](https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html)
- **Rebalance timing luck:** results depend heavily on the schedule, and the fix is tranching. [P] (via `books_systematic.md`) — [Newfound research](https://blog.thinknewfound.com/tag/rebalance-timing-luck/)
- **CEX.IO's BTC spread is about 1.5-2.5 bp,** in a thin one-tick book with volume of about 3 BTC a day. [P, local measurement] (via `microstructure_orderflow.md`)
- **Smallest step = min_order / equity:** about 23% at 56 USD, 10% at 130 USD, 5% at 260 USD (with a 13 USD order). [arithmetic] (via the earlier note)

### Inferences
- **Band arithmetic (my calculation; the constant comes from my recollection of the Janeček-Shreve / Gerhold-Guasoni-Muhle-Karbe-Schachermayer asymptotics and is unverified, see Gaps).**
  - Formula: half-width ≈ (3/(2γ)·π*²(1−π*)²·ε)^(1/3), with log utility γ = 1.
  - At ε = 1 bp: about ±2.1% for a 50% target and ±1.6% for an 80% target.
  - At ε = 5 bp: about ±3.6% and ±2.7%.
  - At the 0.25% stated taker fee: about ±6.2% and ±4.6%.
  - The order of magnitude is set by the cube-root scaling, which *is* sourced. The scaling also implies that the welfare cost of any sensible band at 0-5 bp is tiny.
- **The minimum lot is an indivisibility, not a cost.** With trading nearly free, the theory says to trade to the feasible state nearest the target at every decision. The only reasons for a wider band are:
  1. avoiding dust, meaning a sub-lot remainder that cannot be sold;
  2. avoiding churn from signal noise, which is the forecast-buffer argument;
  3. cutting order count and operational risk.

  None of these needs ±10%.
- **For the current core (0/1 exposure) the band does not matter.** Rounding matters only if the core becomes continuous or partial (trend_momentum-H2, the C8 blend, or a fractional Kelly cap). Then the policy should be "trade when the gap is at least one lot, trade to the edge, and sell everything when the target is 0 and the holding is at least one lot".
- **Error diffusion (from signal processing) is a materially new candidate for a single asset.** Carry the rounding residual forward, so that the *time-average* exposure equals the continuous target even when each day's position is a whole number of lots. At 0% fees its extra trades cost only spread. Whether it beats nearest-lot rounding depends on whether the forecast's information is in the day-to-day level (then nearest wins) or in the average (then error diffusion wins). That is testable (H4).
- **Account-size ladder:**
  - At 85 USD the core is effectively a 0 / about 25 / 50 / 75 / 100% system.
  - At 250 USD the steps are 5-10%, so a continuous forecast becomes worth testing.
  - At 1,000 USD the lot is close to the theory band, so standard band theory applies.

### Gaps
- The exact constant of the Janeček-Shreve band formula was not confirmed by any accessible source. Only the cube-root scaling was.
- **Not reachable:** Leland (1999/2000) on optimal rebalancing with costs; Masters (2003, JPM) "Rebalancing"; Morton-Pliska (1995) on fixed costs (recalled: a quarter-power band under fixed costs, unverified); Donohue-Yip (2003).
- I found no empirical study of rebalancing under *minimum order sizes* for crypto retail accounts.

---

## Q4. Deposit-aware sizing: how regular deposits change optimal risk (human capital, glide paths)

### Takeaway
In Merton-style models with labour income, the right base for risk is **total wealth = account W + present value H of future deposits**. If deposits are bond-like (salary, not tied to BTC), the optimal risky dollars are about c·f*·(W + H). The exposure *on the account* is then c·f*·(1 + H/W).

For this bot's scale, 1 + H/W is about 5-30 at 85 USD and about 1.3-3.7 at 1,000 USD (table below). So even a pessimistic shrunk-Kelly fraction says "**full exposure when the core is in**" until the account is several times H. The **glide path** comes from the account outgrowing its future deposits, not from the calendar.

Corollaries:
- account-level drawdown floors are the wrong tool for a deposit-funded account;
- drawdowns should be measured on deposit-adjusted unit NAV *and* on total wealth;
- deposits should be invested at once at the current target (lump sum beats DCA in most BTC tests; via `tricks_lore.md`).

In the synthetic test, path-dependent floors left deposits idle after drawdowns and raised the chance of ending below total deposits.

### Cited Findings
- **Lump sum vs DCA:**
  - Lump sum beat DCA in about two-thirds of windows for a 60/40 portfolio from 1926 to 2015 (Vanguard).
  - In BTC, lump sum won in 82.5% of 4.7 million simulated portfolios (January 2016 to May 2025), and in 58-72% of about 400,000 scenarios in another tally. Entries during 20-70% drawdowns were the weakest zone for lump sum.
  - [E equities / P BTC] (via `tricks_lore.md`) — [Cointelegraph summary](https://cointelegraph.com/markets/dollar-cost-averaging-or-lump-sum-which-bitcoin-strategy-works-best-regardless-of-price); [NewsBTC](https://www.newsbtc.com/news/lump-sum-bitcoin-investors-makes-more-profits-than-dca); [Live Bitcoin News](https://www.livebitcoinnews.com/bitcoin-data-shows-dca-beats-lump-sum-in-the-worst-drawdown-entry-zone/)
- **Value averaging's reported advantage is largely an IRR measurement artefact.** Compare by terminal wealth or time-weighted return. [E for the bias] (via `tricks_lore.md`) — [Wikipedia: Value averaging](https://en.wikipedia.org/wiki/Value_averaging)
- **Deposits dominate dollar growth at this size.** Even 25 USD a month outweighs years of strategy returns. Returns must be measured time-weighted, and deposits must not reset the high-water mark. [arithmetic, P] (via the earlier note, `risk_sizing_growth.md` Q2)
- **Carver's minimum capital** = minimum exposure × instrument risk / target risk. Start with twice that. [P] (via `books_systematic.md`) — [the7circles review of Leveraged Trading (search summary)](https://the7circles.uk/?p=27861)

### Inferences
- **Derivation 5 (deposit-aware exposure).** Risky dollars = c·f*·(W + H), with H = PV of planned deposits at a 5% discount rate (my arithmetic).

  | Deposit / month | Horizon | H (USD) | 1 + H/W at W = 85 | at 250 | at 1,000 |
  |---|---|---|---|---|---|
  | 10 | 3 yr | 334 | 4.9 | 2.3 | 1.3 |
  | 10 | 5 yr | 530 | 7.2 | 3.1 | 1.5 |
  | 25 | 3 yr | 834 | 10.8 | 4.3 | 1.8 |
  | 25 | 5 yr | 1,325 | 16.6 | 6.3 | 2.3 |
  | 50 | 3 yr | 1,668 | 20.6 | 7.7 | 2.7 |
  | 50 | 5 yr | 2,650 | 32.2 | 11.6 | 3.7 |

  - With c·f* = 0.76 (half-Kelly at a haircut SR of 0.8, from Derivation 2), the account-level answer drops below 1.0 only when 1 + H/W < 1.32, i.e. W > 3.1·H. For 25 USD/month over 5 years, that is above about 4,200 USD.
  - With c·f* = 0.47 (half-Kelly at SR 0.5), it drops below 1.0 when W > 0.9·H, about 1,200 USD.
  - So at 85-1,000 USD with any meaningful deposit plan, the spot cap of 1.0 binds and "full when in" is theory-consistent.
  - **Caveats:**
    - this holds only if deposits are reliable and not correlated with BTC;
    - if the owner would stop depositing after a crash, H must be discounted;
    - log utility is assumed, and a more risk-averse owner uses 1/γ of these fractions.
- **The glide path is a rule, not a date:** exposure_in = min(1, c·f̂·(1 + H/W)), with H recomputed from the owner's actual deposit plan. It starts to bite only once the account is several times H. This gives the bot a principled reason to reduce risk as it grows, with no market-timing claim (H7).
- **Synthetic Monte Carlo with deposits** (85 USD + 25 USD every 30 days for 6 years, 23 USD lot). Columns: median / 5th-percentile terminal wealth, and P(terminal < total deposits of 1,885 USD).

  | Policy | SR 1.28 | SR 0.8 | SR 0.5 |
  |---|---|---|---|
  | Fixed c = 1.0 | 16,769 / 3,493 / 1.1% | 5,708 / 1,439 / 9.6% | 3,137 / 928 / 25% |
  | Fixed c = 0.5 | 5,718 / 2,796 / 0.5% | 3,513 / 1,815 / 6.2% | 2,661 / 1,423 / 19% |
  | Grossman-Zhou α = 0.5 on unit NAV | 9,542 / 1,784 / 8.4% | 3,095 / 1,641 / 25% | 1,943 / 1,588 / 47% |
  | Grossman-Zhou α = 0.8 on unit NAV | 3,322 / 1,858 / 8.1% | 2,224 / 1,814 / 23% | 1,922 / 1,795 / 43% |

  - **The cash-lock with deposits.** Once the NAV floor binds, new deposits also sit in cash, so they miss the recovery. That makes finishing below what was deposited about 2-8 times as likely as with the fixed fractions (8.4% vs 0.5-1.1% at SR 1.28; 25% vs 6-10% at SR 0.8; 47% vs 19-25% at SR 0.5).
  - Fixed c = 0.5 protects the 5th percentile at SR ≤ 0.8 but costs 40-60% of the median. This is the owner's risk-appetite trade-off, and in total-wealth terms it is too conservative while W ≪ H.
- **Measurement rules that follow:**
  1. All risk limits use deposit-adjusted unit NAV (time-weighted), never raw equity.
  2. The money page also shows the total-wealth drawdown, (account + H) relative to its peak, which is far shallower than the account drawdown while W ≪ H.
  3. Deposits never pass through a drawdown gate. They are invested at the core's current target in whole lots (consistent with tricks_lore-R4).
- **Deposits as a natural "buy after falls" (my inference).** A fixed-dollar deposit buys more BTC units after price falls. This is the honest form of the value-averaging intuition, and it needs no rule.

### Gaps
- **Not reachable (search budget), from memory and unverified:**
  - Merton (1971) with labour income;
  - Bodie, Merton and Samuelson (1992), labour flexibility;
  - Cocco, Gomes and Maenhout (2005), life-cycle portfolio choice;
  - Ayres and Nalebuff (2008/2013), "Lifecycle investing", leverage when young. Its specific figures are not cited here.
- No study was found on deposit-aware sizing for *trading strategies*, as opposed to life-cycle equity allocation.
- The owner's actual deposit plan is unknown and should not be written to the public repo. H should be a parameter in the bot's private state, never a value in research notes.

---

## Q5. Stops in trend systems (given that price stops on the core failed), and sizing of satellites/sleeves

### Takeaway
The theory is clear and matches the local failure:
- under a random walk, stop-loss rules always lower expected return;
- they can add value only with momentum or regime switching;
- tight stops lose mainly to trading costs;
- wide stops can help only when bull regimes are low-volatility, bear regimes are high-volatility, and switches are rare;
- delayed execution of a stop beats immediate execution (return reversal).

A trend core's own exit already is a "signal stop", so price stops on top double-count. Carver finds they cut Sharpe while raising skew.

For **sleeves**, the sign depends on the sleeve's edge:
- mean-reverting sleeves (range harvest, crash-buy, ladders) are exactly where stops hurt;
- they should be controlled by **size and inventory caps**, not tight stops.
- A delayed stop is the one stop form with a theoretical case (H6).

Sleeve sizing: with short shadow records, k* is tiny, and one lot is 15-29% of equity at 85 USD. So the honest sleeve size today is **zero real capital or one lot under a hard loss budget**, rising only with deposits and evidence.

### Cited Findings
- **Kaminski and Lo, "When Do Stop-Loss Rules Stop Losses?"** (Journal of Financial Markets 18, 2014, pp. 234-254).
  - Under the random walk hypothesis, simple 0/1 stop-loss rules always decrease expected return. With momentum, they can add value.
  - Stops may exploit conditional momentum after losses.
  - An earlier working-paper version (US equities, monthly 1950-2004, switching to bonds when stopped out) reports 50-100 bp per month added during stop-out periods.
  - The framework measures expected return only and does not account for risk.
  - [E as theory; P empirically, US equities] (abstract/summary) — [MIT DSpace PDF](https://dspace.mit.edu/bitstream/handle/1721.1/114876/Lo_When%20Do%20Stop-Loss.pdf); [EconPapers](https://econpapers.repec.org/RePEc:eee:finmar:v:18:y:2014:i:c:p:234-254); [IDEAS working paper](https://ideas.repec.org/p/hhs/sifrwp/0063.html)
- **Lo and Remorov, "Stop-Loss Strategies with Serial Correlation, Regime Switching, and Transaction Costs"** (Journal of Financial Markets 34, 2017, pp. 1-15).
  - Closed-form stop-loss returns under serial correlation, regime switching and costs.
  - On a large sample of US stocks, tight stops lower returns significantly versus buy-and-hold, mostly because of trading costs.
  - Outperformance is possible when serial correlation is high.
  - Wide stops look attractive when the bull regime has low volatility, the bear regime has high volatility, and switches are infrequent.
  - Stops reduce downside risk, but not by much.
  - A delayed stop-loss does somewhat better than immediate execution, especially for tight stops.
  - [P] (abstract/summary) — [EconBiz record](https://econbiz.de/Record/stop-loss-strategies-with-serial-correlation-regime-switching-and-transactions-costs-andrew/10013011284); [MIT DSpace record](https://dspace.mit.edu/handle/1721.1/107017); [CXO Advisory review](https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth)
- **Carver:** the standard model exits on the signal flip, and dynamic stops "drastically" reduce SR while raising skew. [P, his futures backtests] (via `books_systematic.md`, search summary) — [qoppac June 2022](https://qoppac.blogspot.com/2022/06/)
- **Local:**
  - Price stops in the core failed [N] (charter §3).
  - Ladders with a 1-day time stop lose (median t −4.23).
  - Wide no-stop ladders kept a small positive excess on the held-out year with t < 1 and drawdowns of 21-23%.
  - (via `tricks_lore.md`, citing `zero_fee_edge.md`)
- **The 1%-risk rule collides with the minimum order at 85 USD.** 1% of equity on one lot of 13-25 USD allows only a 3.4-6.5% adverse move, about 1.1-2.7 daily σ, so stops would fire often. [arithmetic] (via `tricks_lore.md`)

### Inferences
- **Why core stops failed, in Kaminski-Lo terms:**
  - The core's exit already acts on the trend (momentum) signal. A price stop adds an exit conditioned on *recent losses*, which pays only if losses predict further losses beyond what the trend signal knows.
  - The bot's own finding that direction is not predictable from price alone (charter §3) means that extra conditioning has nothing to work on.
  - BTC's volatility is not clearly "low in bulls, high in bears" (BTC rallies are often high-volatility), so Lo-Remorov's condition for wide stops is not obviously met. This is my reading, not sourced (Gaps).
- **Mean-reverting sleeves and stops are at odds.** Range harvest, crash-buy and ladders earn from reversal, the negative-serial-correlation case where stops are predicted to hurt. The 1-day time-stop failure fits.
  - The protective tools for these sleeves should therefore be: a **per-sleeve inventory cap in lots**, a **loss budget per month**, and a **trend gate** (no dip lots when the core is "out"; tricks_lore-H4).
  - Lo-Remorov's **delayed stop** (act only if the loss persists after a fixed delay) is the one stop variant with a theoretical rationale under reversal (H6).
- **Sleeve sizing arithmetic (my calculation).**
  - A sleeve whose edge comes from a shadow record of T years with estimated SR S gets k* = S²T/(S²T+1). For example, S = 1, T = 0.5 gives 0.33; S = 0.5, T = 0.5 gives 0.11; S = 2, T = 0.25 gives 0.5.
  - Half of a shrunk Kelly for a modest sleeve is then a few percent of equity, *below one lot* at 85 and 250 USD.
  - One lot with a −20% gap costs about 3-6% of equity at 85 USD, 1-2% at 250 USD and 0.3-0.5% at 1,000 USD.
  - Conclusion:
    - real-money sleeves are mis-sized by construction below about 1,000 USD;
    - keep them in shadow (zero capital) or at one lot under a hard loss budget, as the owner decides;
    - give them capital only as both deposits and evidence accumulate (R6).
- **Core-satellite framing (my inference).** The core takes almost all of the risk budget. Sleeves are "satellites" whose *combined* worst-month loss should be capped (for example, at a fixed share of the core's expected monthly volatility), so that a sleeve can never decide the account's fate.
  - Their capital should come from evidence (an e-value on the shadow record; see `methodology.md` on anytime-valid inference) rather than from a fixed allocation.
- **Time stops vs price stops vs signal stops.** For the core, exit on the signal only (status quo). For sleeves, prefer inventory and time-budget limits to tight price stops. For any future margin position, a hard **liquidation-distance rule** is mandatory. That is a ruin control, not an alpha tool.

### Gaps
- Kaminski-Lo and Lo-Remorov were read only at abstract or summary level. Their regime parameters were not mapped to BTC. Whether BTC's bull/bear volatility pattern meets Lo-Remorov's wide-stop condition is untested (it can be checked from local data under pre-registration).
- **Not reachable:** Clare, Seaton, Smith and Thomas (2013) on trend following and stop-losses in the S&P 500; Vanstone's critique (mentioned in `tricks_lore.md`).
- No crypto-specific peer-reviewed stop-loss study was found within the search budget.

---

## Candidate hypotheses

Benchmarks follow charter §6:
- V7ns and hold for return;
- MaxDD and CVaR, at a CAGR of at least V7ns minus 1 point, for risk.

All tests are historical **screens only**. They are pre-registered in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run, counted in the trial ledger, and confirmed forward in shadow. Each is reported at 85, 250 and 1,000 USD with whole-lot rounding (0.00026 BTC).

| id | Idea | Source(s) | Grade | Requires | Testable now | Proposed test |
|---|---|---|---|---|---|---|
| sizing_risk_drawdown-H1 | **Walk-forward shrunk-Kelly cap for the core's "in" exposure.** Each 1 January, estimate the stream's μ̂ and σ̂ from the past only (expanding window, at least 3 years). Compute f̂ = μ̂/σ̂² and k* = Ŝ²T/(Ŝ²T+1). Set exposure_in = min(1, 0.5·k*·f̂), with a variant without the 0.5. Expected to equal V7ns in most years; the test is whether the years where it bites help. Merge with books_systematic-H1. | Baker-McHale 2013; MacLean-Thorp-Ziemba; Chan; Carver; Derivations 1-2 | E (math) / P (BTC) | none | yes | **Data:** Bitstamp daily plus V7ns signals 2014-2025, walk-forward, held-out year excluded from selection. **Metrics:** log growth, MaxDD, CVaR 5%, time under water. **Benchmarks:** V7ns (1.0), fixed 0.75·V7ns, hold. **Pass:** MaxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 pt, AND better Calmar than fixed 0.75 at equal MaxDD, AND same sign in 2018-21 and 2022-25. |
| sizing_risk_drawdown-H2 | **One test to close the drawdown-floor family (Grossman-Zhou / TIPP on unit NAV), so that it stops being lore.** α ∈ {0.5, 0.65}, m = 2.4 (fixed from Derivation 2, not fitted), daily, whole lots. Prediction (Derivation 4 and the synthetic MC): growth kept ≈ (1−α), dominated by a fixed fraction at equal MaxDD. Low priority. | Grossman-Zhou 1993; Klass-Nowicki 2005; Ko-Son-Lee 2024; local drawdown brake [N] | P / N-predicted | none | yes | **Data:** as H1. **Metrics:** growth kept versus V7ns, MaxDD, P(time under water > 365 d), cash-lock days (exposure < 10% while NAV < 0.9·peak). **Benchmark:** fixed-fraction V7ns with the same MaxDD (interpolated), and V7ns. **Pass:** growth kept ≥ (1−α) + 0.15 AND beats the matched fixed fraction on CAGR. Otherwise record [N] and add to the "do not build" list. |
| sizing_risk_drawdown-H3 | **Deposit-funded envelope audit in total-wealth terms.** Compare V7ns with (a) no account envelope, (b) the current envelope (20% DD freeze, 5% daily loss, 3 strike days), (c) fixed 0.75, (d) Grossman-Zhou α = 0.65. Monthly deposits of 10/25/50 USD from an 85 USD start. Adds the deposit lens to tricks_lore-H7. | Derivation 5; synthetic MC (cash-lock); earlier note (time-weighted measurement) | P | deposits (scenario) | yes | **Data:** Bitstamp daily, rolling monthly start dates 2014-2022, 3- and 5-year windows, whole lots. **Metrics:** median and 10th-percentile terminal wealth, P(terminal < deposits), MaxDD of unit NAV, MaxDD of total wealth (account + PV of remaining deposits). **Benchmarks:** (a) and hold-with-deposits. **Pass (to relax account-level floors):** (a) beats (b) on median terminal wealth by ≥ 5% while total-wealth MaxDD differs by ≤ 3 pts. Report cash-lock incidence for (b) and (d). |
| sizing_risk_drawdown-H4 | **Lot-rounding policy for a continuous or partial core target:** nearest lot vs floor vs hysteresis (trade when gap ≥ 1 lot, to the band edge) vs error diffusion (carry the residual so the time-average exposure equals the target). Applied to a pre-named continuous target (the R3 ensemble forecast or a 50/50 V7ns+R3 blend). | Carver integer optimisation and buffers; error diffusion (signal processing; my proposal); Q3 inferences | P / ? (error diffusion) | none | yes | **Data:** Bitstamp daily 2014-2025, CEX.IO bid/ask (`alt_day`) for the spread. **Metrics:** tracking error of the equity curve vs the unrounded target, CAGR gap, trades per year, dust events. **Benchmark:** the unrounded target. **Pass:** the best policy has CAGR gap ≤ 1 pt at 250 USD, and its ranking is stable in 2018-21 and 2022-25. Adopt it only for continuous-core variants. |
| sizing_risk_drawdown-H5 | **Band width at 0% fees for a partial-exposure core:** band ∈ {1 lot, 2 lots, theory ±3%, Carver ±10% forecast buffer, weekly calendar}. Merge with books_systematic-H5 (partial adjustment) and trend_momentum-R6 (buffer). | Janeček-Shreve (cube-root band); Martin-Schöneborn; Carver defaults; Newfound timing luck | E (theory) / P (empirical) | none | yes | **Data:** as H4, with 0.5·V7ns and the C8 blend as targets, at 250 and 1,000 USD. **Metrics:** CAGR vs frictionless daily rebalance, trades per year, measured spread cost. **Pass:** choose the narrowest band within 0.3 pts CAGR of frictionless that has ≥ 50% fewer trades. Expected result (theory): every band within 0.3 pts, so pick by order count. |
| sizing_risk_drawdown-H6 | **Delayed stop vs immediate stop vs no stop vs inventory cap for mean-reverting sleeves** (crash-buy, wide ladder). Delayed = act only if the loss still exceeds k·σ after 60 minutes (k and the delay fixed in advance, not fitted). | Lo-Remorov 2017 (delayed stops, reversal); Kaminski-Lo 2014; local time-stop failure | P | none | yes | **Data:** Bitstamp/Binance 5-minute bars, the sleeves' frozen rules from `zero_fee_edge.md`. **Metrics:** sleeve mean P&L vs 0, CVaR 5% of the sleeve's daily P&L, worst sleeve drawdown, trade count. **Benchmark:** the same sleeve with no stop and with the inventory cap. **Pass:** the delayed stop cuts CVaR by ≥ 20% with mean P&L not lower (one-sided test), under Holm across the family. |
| sizing_risk_drawdown-H7 | **Deposit-aware glide rule:** exposure_in = min(1, c·f̂·(1 + H/W)), with H = PV of the planned deposits and c·f̂ from H1. Tests whether reducing risk as the account outgrows its deposits helps in paths with large gains. | Derivation 5 (Merton labour income; Bodie-Merton-Samuelson; Ayres-Nalebuff, the last three from memory, unverified) | P (theory) / ? (empirical) | deposits | yes | **Data:** the H3 framework, at 10/25/50 USD per month. **Metrics:** median and 10th-percentile terminal wealth, total-wealth MaxDD, unit-NAV MaxDD after W > H. **Benchmarks:** always 1.0 when in; always c·f̂. **Pass:** better 10th-percentile terminal wealth than always 1.0, with median within 5%, in both halves of the sample. Otherwise keep "full when in". |

## Recommendations

| id | Idea | Area | Source |
|---|---|---|---|
| sizing_risk_drawdown-R1 | **Money-rule bot "Kelly governor" with an explicit shrink.** For the core and each sleeve, compute k* = S²T/(S²T+1) from the haircut SR and the record length T (shadow or live). Block any change that puts exposure above 0.5·k*·f̂ (spot cap 1.0) and route it to the 24-hour wait and owner approval. This makes books_systematic-R3 concrete. | rule enforcement (money) | Baker-McHale 2013; Derivation 1; Chan; Carver |
| sizing_risk_drawdown-R2 | **"Do not build" entry:** no CPPI, TIPP or Grossman-Zhou floor on the core or on account equity. If one is ever used for a separate capital-protected sleeve, add a cash-lock monitor (days at exposure < 10% while NAV < 0.9·peak) and a written rule for resetting the floor. | safety / design | Grossman-Zhou; Klass-Nowicki; Derivation 4; synthetic MC; local drawdown brake [N] |
| sizing_risk_drawdown-R3 | **Two drawdown gauges on the money page:** (1) deposit-adjusted unit-NAV drawdown, the only input to risk rules; (2) total-wealth drawdown = (account + PV of the planned deposits) vs its peak. H is kept in private state, never in the repo. Deposits never reset the high-water mark and never pass through a drawdown gate. | measurement / safety | Derivation 5; earlier note Q2; tricks_lore-R4 |
| sizing_risk_drawdown-R4 | **Owner-facing drawdown expectation card** built from Derivation 3: "at full Kelly, P(ever −50%) = 50%; at half, 12.5%". Show it next to the current implied fraction, so that the owner pre-commits to a risk level before a drawdown rather than during one. The owner's own drawdown tolerance is the binding constraint. | process / behaviour | MacLean-Thorp-Ziemba; Derivation 3 |
| sizing_risk_drawdown-R5 | **Lot-aware order engine rules:** band = max(1 lot / equity, about 2-3% at 0% fee); trade to the edge; sell all when the target is 0 and the holding is at least one lot; an explicit dust policy (merge dust into the next buy); never let rounding move exposure systematically down (log the time-average rounding residual). | execution / rule enforcement | Janeček-Shreve; Martin-Schöneborn; Carver buffers; Q3 inferences |
| sizing_risk_drawdown-R6 | **Evidence-and-capital gate for sleeves.** A sleeve gets real money only when (a) its shadow anytime-valid e-value passes a fixed threshold, (b) account capital is at least 4 lots per sleeve (so one lot is ≤ 25% of the sleeve) and at least twice Carver's minimum capital, and (c) a per-sleeve worst-month loss budget is set. Below that, it runs as a shadow at zero capital. | rule enforcement (trading) / learning | Derivation 1 (k* for short records); Carver minimum capital; `methodology.md` (e-values) |
| sizing_risk_drawdown-R7 | **Mean-reverting sleeves use inventory caps, loss budgets and trend gates, not tight price stops.** Any stop on them must be pre-registered (H6). | design / safety | Kaminski-Lo 2014; Lo-Remorov 2017; local time-stop failure |
| sizing_risk_drawdown-R8 | **"Ruin" is a venue, key and leverage problem, not a sizing problem, for unlevered spot.** If margin is ever enabled (books_systematic-H1, instruments_venues), require a liquidation-distance rule: liquidation price beyond k × the worst historical daily move, with k fixed in advance. Auto-deleverage when it is breached. | safety (money) | Q1 inferences; Kardaras-Obłój-Platen (constrained numéraire); earlier note Q4 (venue failure rates) |
| sizing_risk_drawdown-R9 | **Deposits are the growth lever; strategy finesse is not.** The money page shows 1 + H/W and the account size at which each rule becomes meaningful (continuous core about 250 USD; sleeves about 1,000 USD; Kelly glide about 3·H). Deposits are invested at once at the current target in whole lots. | deposits / planning | Derivation 5; earlier note Q2; tricks_lore (lump sum vs DCA) |
| sizing_risk_drawdown-R10 | **Library entries:** Baker and McHale (Decision Analysis 2013); Metel (2017); Grossman and Zhou (Math. Finance 1993); Klass and Nowicki (SPL 2005); Kardaras, Obłój and Platen (constrained numéraire); Kaminski and Lo (JFM 2014); Lo and Remorov (JFM 2017); Ko, Son and Lee (RIBAF 2024); Janeček and Shreve (Finance & Stochastics 2004); Martin and Schöneborn (arXiv 1103.4934). **To verify and add:** Black and Perold (1992); Estep and Kritzman (1988); Leland (1999); Masters (2003); Bodie, Merton and Samuelson (1992); Ayres and Nalebuff; Rising and Wyner (2012). | knowledge library | this note |
| sizing_risk_drawdown-R11 | **Re-run this domain's web reading** once arxiv.org, www.nber.org, dspace.mit.edu and the Carver blog host are allowed and the search budget is free. Priorities: the full texts of Baker-McHale, Lo-Remorov, Ko-Son-Lee and Janeček-Shreve (band constant), and the life-cycle human-capital papers. | research process | this note's Gaps |

---

## Verification addendum (2026-12-16)

**How this was checked.** Second pass, same day, with the open scholarly APIs (OpenAlex records and abstracts, the arXiv API and arXiv full-text PDFs, IDEAS/RePEc abstract pages), Carver's blog (qoppac.blogspot.com) and pysystemtrade's `defaults.yaml` on raw.githubusercontent.com. dspace.mit.edu, the Berkeley, Downey, Chan and Morse pages, SSRN and Springer full texts were not reachable. "Confirmed" means the primary abstract, full text or code says it. "(C)" means my own re-derivation or simulation: `dd_check.py` (GBM log-wealth, daily steps, 20,000 paths) in `/tmp/claude-0/s/396923183262/scratchpad/verify/vsm/scripts/`. Grades follow the charter.

| claim | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Baker-McHale: shrink the Kelly bet under parameter uncertainty; shrunk bets beat raw Kelly in simulation and tennis data | confirmed | Decision Analysis 10(3):189-199 (2013): "to improve out-of-sample performance the size of the bet should be shrunk in the presence of this parameter uncertainty"; simulation and tennis betting data; one approximate estimator gives a "back of envelope" correction. They "also study bet shrinkage **and swelling** for general risk-averse utility functions". [E: principle; P: any specific factor] | https://doi.org/10.1287/deca.2013.0271 |
| Secondary reading: within that model it is "always optimal to shrink" | not found; nuance | The blog host is not reachable. The abstract's "shrinkage and swelling" for general utilities means "always shrink" should be limited to the log-utility (Kelly) case. | — |
| Metel (2017) extends the Baker-McHale shrinkage from two outcomes to many | confirmed | arXiv 1701.02814 (full text): "Baker and McHale (2013) derived a shrinkage factor for two outcome gambling settings"; this paper treats many outcomes (horse races, multinomial-logit probabilities); in simulation, accounting for estimation error gives better returns. [P] | https://arxiv.org/abs/1701.02814 |
| MacLean-Thorp-Ziemba: never bet above Kelly; fractional Kelly is smoother; even full Kelly can lose most of one's wealth | record confirmed; related claim confirmed | "Good and bad properties of the Kelly criterion": Wilmott 2003(2):6-9 and a 2011 handbook chapter; the abstract is one line, so the quotes are not verifiable here. The companion chapter (MacLean, Thorp, Zhao, Ziemba, "Medium term simulations of the full Kelly and fractional Kelly investment strategies", pp. 543-561) finds a "consistent tradeoff of growth versus security as a function of the bet size" and that "a sequence of bad results can lead to poor final wealth outcomes, with a loss of most of the investor's initial capital". [E/P] | https://doi.org/10.1002/wilm.42820030205 ; https://doi.org/10.1142/9789814293501_0038 |
| Downey simulations (optimal multiple about 0.5 at high uncertainty); Chan ("never more than K/2"); Carver (half-Kelly of a haircut SR) | not found | Hosts not reachable or not re-checked in this pass. They stay as carried from books_systematic.md. | — |
| Maier-Paape: a fraction constrained by the current drawdown | confirmed | Journal of Risk 20:117-141 (2018), arXiv 1612.02985: replaces Vince's optimal-f objective with current-drawdown risk measures for risk-averse investors. [P] | https://doi.org/10.21314/jor.2018.388 |
| Kardaras-Obłój-Platen: the drawdown-constrained growth-optimal portfolio is "a dynamic version of the so-called fractional Kelly strategy" | confirmed | arXiv 1206.2305 (full text, p. 4): "the optimal strategy is a dynamic version of the so-called fractional Kelly strategy. It invests a fraction of wealth, which depends on the current level of drawdown, in the fund represented by X̂". [E: mathematics] | https://arxiv.org/abs/1206.2305 |
| Derivation 1: k* = SR²T/(SR²T+1); the plug-in can have negative expected growth when SR²T < 1 | confirmed (C), with support | The algebra re-derives exactly: E[g] = SR²(k − k²(1 + 1/(SR²T))/2). Rising and Wyner, "Partial Kelly portfolios and shrinkage estimators" (IEEE ISIT 2012, pp. 1618-1622): "the fractional Kelly portfolio succeeds not because of reduced risk, but because of reduced estimation error", with a link to shrinkage that "leads to an optimal choice of a fractional Kelly parameter". Kan and Zhou (JFQA 42:621-656, 2007): the plug-in approach "can lead to very poor out-of-sample performance". [E: mathematics; P: application] | https://doi.org/10.1109/isit.2012.6283549 ; https://doi.org/10.1017/s0022109000004129 |
| Derivation 2: σ ≈ 0.53, μ ≈ 0.68, f* ≈ 2.4 for V7ns; haircut SRs 1.0/0.8/0.6/0.4 give f* ≈ 1.9/1.5/1.1/0.76 | confirmed (C) | Solving 1.28σ − σ²/2 = ln 1.71 = 0.5365 gives σ = 0.528, μ = 0.676, f* = 2.42. With σ fixed, SR 0.8 gives f* = 1.51. | (computation) |
| Derivation 3: the chance of *ever* falling to a fraction x of the starting **(or peak)** wealth is x^(2/c−1); table "P(ever −50%)"; R4 card "at full Kelly, P(ever −50%) = 50%; at half, 12.5%" | corrected | (C) The formula is right for falling below x times **a fixed level such as today's or the starting wealth**. Simulated at SR 1.0: c = 1 gives 0.464 / 0.481 / 0.485 within 6 / 12 / 30 years (formula 0.50); c = 0.5 gives 0.114 / 0.122 / 0.119 (formula 0.125). It is **not** the chance of a peak-to-trough drawdown of that size. P(at least one ≥ 50% peak-to-trough drawdown) is **1.000 within 6 years at full Kelly**, and **0.70 / 0.92 / 0.999 within 6 / 12 / 30 years at half Kelly**. Over an infinite horizon, every drawdown depth happens with probability 1. | (computation, `dd_check.py`) |
| Derivation 4: under a peak-linked floor αM, long-run growth = (1 − α)·g*, and exposure at a peak = f*·(1 − α) | confirmed (mathematics) | Kardaras-Obłój-Platen, eq. (1.2): the constrained numéraire is the Azéma-Yor transform αX = α(X*)^(1−α) + (1−α)X(X*)^(−α). At a running maximum, αX* = (X*)^(1−α), so the constrained maximum's log grows at (1 − α) times the unconstrained (Kelly) rate. The fraction held in the Kelly fund is (1−α)(X/X*)/(α + (1−α)X/X*), which equals 1 − α at a peak. This turns the note's "my derivation, earlier note could not verify" into a sourced result. [E: mathematics] | https://arxiv.org/abs/1206.2305 |
| Grossman-Zhou: risky holding proportional to the surplus over a stochastic, peak-linked floor; holding expected to shrink at new highs | confirmed | Math. Finance 3(3):241-276 (1993): investment "in proportion to the 'surplus' W_t − αM_t"; unlike the nonstochastic floor of Black-Perold and Grossman-Vila; "at W_t = M_t, αM_t is expected to grow at a faster rate than W_t, and therefore the investment in the risky asset can be expected to fall"; it rises near the floor. [E: mathematics] | https://doi.org/10.1111/j.1467-9965.1993.tb00044.x |
| Klass-Nowicki: Grossman-Zhou is not growth-optimal in discrete time | confirmed | Statistics & Probability Letters 74(3):245-252 (2005): the strategy "does not retain its optimal long-run growth property when generalized to the discrete-time setting". [E: mathematics] | https://ideas.repec.org/a/eee/stapro/v74y2005i3p245-252.html |
| With proportional costs in discrete time, drawdown control can make expected returns negative near the limit; a "decayed" drawdown raises growth but loosens control (cited to arXiv 2609.23272) | not found in the cited source | Hsieh, "On Control of Drawdown: Robust Invariance and Optimality" (arXiv 2609.23272, full text): every robustly drawdown-safe control is "the product of the current drawdown cushion and a feasible normalized direction"; optimal drawdown modulation "achieves no lower expected return" than constant (LTI) gains under the same limit. Its text has no transaction-cost or decayed-drawdown result. The sentence needs another source or should be dropped. R2 does not depend on it. | https://arxiv.org/abs/2609.23272 |
| Ko-Son-Lee (RIBAF 2024): portfolio insurance in crypto gives economic gains and a higher Omega than buy-and-hold | confirmed (abstract) | RIBAF 67: "evident economic gains using portfolio insurance in the cryptocurrency market", "reduced downside risks with a higher Omega ratio", and higher utility than in stocks (expected utility and prospect theory). Coins, period, costs and out-of-sample status are still unknown. [P] | https://ideas.repec.org/a/eee/riibaf/v67y2024ipas0275531923002611.html |
| IREF 99 (2025) paper on digital-asset protection: content not seen | filled | It compares OBPI and CPPI by Monte Carlo with fixed transaction costs, "based on the Hong Kong stock market". CPPI is better in a bull market, both are comparable in a flat one, and OBPI protects better in bear markets. Not BTC data. [P] | https://ideas.repec.org/a/eee/reveco/v99y2025ics105905602500173x.html |
| CPPI and TIPP origins (Black-Perold 1992; Estep-Kritzman 1988) | records confirmed | Black-Perold, JEDC 16:403-426 (1992); Estep-Kritzman, "TIPP: Insurance without complexity", JPM 14:38-42 (1988). Content not opened. Cvitanić-Karatzas (1995) record: IMA volumes pp. 35-45. | https://doi.org/10.1016/0165-1889(92)90043-e ; https://doi.org/10.3905/jpm.1988.409172 |
| Janeček-Shreve: no-trade wedge centred on the Merton line, width of order cost^(1/3) | record confirmed; scaling confirmed via the next row | Finance & Stochastics 8(2):181-206 (2004). | https://doi.org/10.1007/s00780-003-0113-4 |
| The band constant (half-width ≈ (3/(2γ)·π*²(1−π*)²·ε)^(1/3)) was unverified | confirmed | Gerhold, Guasoni, Muhle-Karbe and Schachermayer, arXiv 1108.1167 (Finance & Stochastics 2014), eq. (2.9): π± = π* ± (3/(4γ)·π*²(1−π*)²)^(1/3)·ε^(1/3) + O(ε), with ε the relative **bid-ask spread** (bid = (1−ε)·ask). With a one-way cost λ = ε/2 this is exactly the note's formula. (C) It reproduces ±2.1% for a 50% target at 1 bp one-way (2 bp spread) and ±6.2% at a 0.25% one-way fee. Welfare cost is of order ε^(2/3) (eq. 2.7). [E: mathematics] | https://arxiv.org/abs/1108.1167 |
| Martin-Schöneborn: optimal buffer ∝ cube root of the cost, with an explicit constant | confirmed (context differs) | arXiv 1103.4934, "Mean reversion pays, but costs": the buffer is for trading a **mean-reverting instrument**, not for rebalancing to a target. The cube-root scaling and explicit constant are as stated. | https://arxiv.org/abs/1103.4934 |
| With a leveraged target the Merton line may lie outside the no-trade region (Shreve-Soner) | confirmed | Li and Qian, arXiv 2412.13669 (full text): without leverage the Merton line lies in the no-trading region, which "conflicts with the finding of Shreve and Soner that the Merton line is likely to lie beyond the no-trading region when leverage is optimal". | https://arxiv.org/abs/2412.13669 |
| pysystemtrade defaults: `buffer_size: 0.10`, trade to the edge, forecast buffering | confirmed | `sysdata/config/defaults.yaml`, lines 296-298: `buffer_method: forecast`, `buffer_size: 0.10`, `buffer_trade_to_edge: True`. Dynamic optimisation also uses `tracking_error_buffer: 0.0125` (line 329). | https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/sysdata/config/defaults.yaml |
| Carver's small-account answer: greedy search for the integer portfolio with minimum tracking error, plus a buffer | confirmed, with a number | qoppac, October 2021: a greedy algorithm minimizing the tracking-error variance to the unrounded portfolio. The optimised version beats rounded positions with "a T-statistic of 3.7" (futures backtest). [P] | https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html |
| Carver: dynamic stops "drastically" reduce SR while raising skew (qoppac, June 2022) | corrected | The June 2022 post "Vol targeting: A CA(g)R race". In its text tables (slow EWMAC 128/256/512): Sharpe FV 0.78/0.59/0.47, BV 0.78/0.63/0.58, **trailing-stop 1E1S 0.63/0.43/0.30**, **signal-flip 1E1E 0.38/0.28/0.18**; skew 1E1S +2.80/+3.81/+2.13 vs 1E1E −2.35/−2.55/−4.11. Stops had lower Sharpe than the vol-targeted continuous systems but **higher** Sharpe than the binary signal-flip system, with much higher skew. "Drastically" was not found. The post concludes that vol targeting gives a higher maximum CAGR. The faster-rule tables are images and were not read. [P, futures] | https://qoppac.blogspot.com/2022/06/ |
| Kaminski-Lo: under the random walk, 0/1 stops always lower expected return; momentum can add value; working paper 1950-2004, 50-100 bp a month during stop-outs; "the framework measures expected return only and does not account for risk" | corrected (last part) | WP abstract: a framework for "the impact of stop-loss rules on the expected return **and volatility**"; under the RWH simple 0/1 rules "always decrease a strategy's expected return"; with momentum they can add value; US equities with long-term Treasuries as the stop asset, monthly January 1950 to December 2004, "50 to 100 basis points per month ... during stop-out periods". Published version (JFM 18:234-254): daily index futures; "at longer sampling frequencies, certain stop-loss policies can increase expected return while substantially reducing volatility". [E: theory; P: empirical] | https://ideas.repec.org/p/hhs/sifrwp/0063.html ; https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html |
| Lo-Remorov (JFM 2017): tight stops lose mainly to costs; wide stops help only with low-vol bulls, high-vol bears and rare switches; delayed stops do better | record confirmed; specifics not found | JFM 34:1-15, DOI 10.1016/j.finmar.2017.02.003. No abstract was returned and the MIT host is blocked, so these specifics stay at search-summary level. | https://doi.org/10.1016/j.finmar.2017.02.003 |
| Leland (1999/2000) on rebalancing with costs (gap) | filled | Working-paper abstract: the optimal policy has a no-trade region around the target, and when outside it one trades "to move the ratio to the region's boundary"; compared with periodic rebalancing of all assets, it "will reduce turnover by almost 50%". This supports R5's "trade to the edge". [E: theory] | https://doi.org/10.2139/ssrn.206871 |
| Morton-Pliska (1995): a quarter-power band under fixed costs | record confirmed; quarter-power not found | Math. Finance 5:337-356: a fixed cost as a fraction of portfolio value, growth-optimal objective; "even with very low transaction cost levels, the optimal policy entails very infrequent trading". The quarter-power scaling is not in the abstract. | https://doi.org/10.1111/j.1467-9965.1995.tb00071.x |
| Clare, Seaton, Smith and Thomas (2013) on trend following and stops in the S&P 500 (gap) | record only | Journal of Asset Management 14:182-194. No abstract returned. | https://doi.org/10.1057/jam.2013.11 |
| Venue risk: about 45-48% of early exchanges closed | confirmed | Moore, Christin and Szurdi, ACM TOIT 18(4) (2018): of 80 exchanges founded 2010-2015, **38 closed** (47.5%); 25 were breached, 15 of which closed; a breach goes with **13 times** the odds of closing that quarter; each doubling of volume goes with **12% lower** odds. [P] | https://doi.org/10.1145/3155808 |
| Life-cycle human capital (Merton; Bodie-Merton-Samuelson; Cocco-Gomes-Maenhout), from memory (gap) | partly filled | Bodie-Merton-Samuelson, JEDC 16:427-449 (1992): labour flexibility "induces the individual to assume greater risks in his investment portfolio ex ante". Cocco-Gomes-Maenhout, RFS 18:491-533 (2005): "labor income substitutes for riskless asset holdings", so the optimal equity share "is roughly decreasing over life"; ignoring labour income has large utility costs. Both support the direction of Derivation 5 (bond-like deposits justify more risk on a small account). Ayres-Nalebuff: not found. [E: life-cycle direction; P: transfer to a trading account] | https://doi.org/10.1016/0165-1889(92)90044-f ; https://doi.org/10.1093/rfs/hhi017 |
| Derivation 5 present values (e.g., 25 USD/month for 5 years at 5% → 1,325 USD) | confirmed (C) | Monthly annuity factors: 52.99 for 60 months and 33.4 for 36 months, giving 1,325 and 334 (10 USD/month for 3 years) USD. | (computation) |
| The 1% risk rule at 85 USD with a 13-25 USD lot allows only a 3.4-6.5% adverse move | confirmed (C) | 0.85/25 = 3.4%; 0.85/13 = 6.5%. | (computation) |
| Lump sum vs DCA (Vanguard about two-thirds; BTC 82.5% of 4.7 million portfolios) | not found | Hosts not reachable. These stay as carried from tricks_lore.md. | — |
| Bold play (Dubins-Savage) is optimal only in sub-fair games | not found | Not reachable through the scholarly APIs. It stays as memory and should not be cited. | — |

**Corrections that change something.**
- **R4 must change.** The owner-facing card as written ("at full Kelly, P(ever −50%) = 50%; at half, 12.5%") would badly understate drawdown risk if read as peak-to-trough. Those numbers are the chance of ever falling below half of *today's* NAV. The chance of living through some 50% peak-to-trough drawdown is near certain over 6 years at full Kelly and 70% (6 years) to 92% (12 years) at half Kelly (SR 1, GBM).
  - **New R4:** show two numbers side by side: (1) P(NAV ever falls below x of today's value) = x^(2/c−1), and (2) P(at least one peak-to-trough drawdown ≥ d within T years), taken from the bootstrap in H8V, not from GBM.
  - Derivation 3's table header should read "P(ever below 30/50/65% of the starting wealth)", and the words "or peak" should be dropped.
- **Q5.** The note says the Kaminski-Lo framework measures expected return only. It measures expected return and volatility. The note also says Carver finds dynamic stops cut Sharpe "drastically". In his June 2022 post, trailing-stop systems beat signal-flip binary systems on Sharpe but lose to vol-targeted continuous ones.
  - Neither correction reopens stops on the core: those failed locally [N], and V7 is not a binary signal-flip system.
  - R7 (inventory caps and loss budgets for mean-reverting sleeves, no tight stops) stands. Its Carver support should be dropped, and it should rest on Kaminski-Lo's random-walk result and the local time-stop failure.
- **Q2.** The sentence on costs making expected returns negative near the floor, and on "decayed" drawdowns, is not supported by the arXiv paper it cites. R2 still stands: Derivation 4 is now confirmed by Kardaras-Obłój-Platen, Klass-Nowicki shows the discrete-time failure, and the local drawdown brake failed [N].
- **R5 band numbers** are now sourced as mathematics (GGMS eq. 2.9), and Leland supports trading to the edge of the band.
- **R1 (Kelly governor)** gains support from Rising-Wyner: the benefit of fractional Kelly comes from estimation error, which is what k* models. Per Baker-McHale, under general risk-averse utilities the adjustment can be swelling as well as shrinking. Keep R1's log-utility framing explicit.

### Gaps filled

- **Janeček-Shreve band constant:** confirmed through Gerhold-Guasoni-Muhle-Karbe-Schachermayer eq. (2.9) (table).
- **Leland, Morton-Pliska:** abstract-level results found (table). Masters (2003) and Donohue-Yip (2003) were not found.
- **Rising-Wyner (2012) and Kan-Zhou (2007):** found. Both support haircut-then-shrink.
- **Bodie-Merton-Samuelson and Cocco-Gomes-Maenhout:** found. Ayres-Nalebuff and the Thorp-Samuelson debate were not found.
- **Klass-Nowicki and Kardaras-Obłój-Platen:** full support for Derivation 4.
- **Kaminski-Lo:** working-paper and published abstracts read (table). Lo-Remorov specifics, Clare et al. and Vanstone's critique are still not read.
- **Exchange-closure rates:** Moore-Christin-Szurdi (2018) numbers (table).
- **Still open:** Baker-McHale's exact estimator and the size of its gain on the tennis data; Ko-Son-Lee's coins, period and costs; any peer-reviewed fractional-Kelly or drawdown-floor study on a BTC trend strategy; the worst BTC daily losses for CPPI gap risk (a local, pre-registered descriptive query).

### New or changed hypotheses

| id | Idea | Source(s) | Grade | Requires | Testable now | Proposed test |
|---|---|---|---|---|---|---|
| sizing_risk_drawdown-H8V | **Drawdown-expectation card from the real stream (replaces the GBM-only card in R4).** For exposure caps 1.0 / 0.75 / 0.5 of V7ns, estimate P(peak-to-trough drawdown ≥ 30 / 50 / 65% within 1, 3 and 6 years) and P(NAV ever below x of today's value) by stationary block bootstrap of V7ns daily returns, and set them next to the GBM values | This addendum's Derivation 3 correction (C); MacLean-Thorp-Zhao-Ziemba (bad sequences); Kardaras-Obłój-Platen | P (descriptive) | none | yes | **Data:** V7ns daily returns 2014-2025 (in sample, descriptive only; no selection is made, so no trial-budget spend beyond one counted run), Politis-White block length. **Metrics:** the probabilities above, with bootstrap intervals; GBM values at the stream's SR and σ. **Benchmark:** the GBM formulas. **Pass (descriptive):** publish the card. If the bootstrap P(≥ 50% drawdown within 3 years) at cap 1.0 differs from GBM by > 10 points, the card must use the bootstrap numbers |
| sizing_risk_drawdown-H9V | **Fat-tail check of the Kelly governor (merge with H1 / books_systematic-H1).** Compare the lognormal f* = μ/σ² with the empirical growth-optimal fraction f_emp = argmax mean log(1 + f·r_t), computed walk-forward on the V7ns stream (expanding window, at least 3 years), and the same after a SR haircut | Note's Q1 gap (fat tails make the true f* smaller); Kan-Zhou 2007; Rising-Wyner 2012; Baker-McHale 2013 | E (math) / P (BTC) | none | yes | **Data:** V7ns daily stream 2014-2025, walk-forward by calendar year. **Metrics:** f_emp / f_lognormal per year; the implied half-Kelly cap. **Benchmark:** the lognormal f*. **Pass (descriptive):** if f_emp < 0.8·f_lognormal in most years, R1's governor uses f_emp (or 0.8 × the lognormal value) instead of μ/σ² |

Changes to existing items (no new id): **R4**: rewritten as above (two probabilities; the bootstrap from H8V). **Derivation 3**: table relabelled "below x of the starting wealth". **R7**: Carver support dropped, Kaminski-Lo random-walk result kept. **R2, R5, R1**: unchanged in substance, now sourced (Kardaras-Obłój-Platen, GGMS, Leland, Rising-Wyner). **H6**: unchanged; Lo-Remorov's delayed-stop result is still unverified at the primary level.
