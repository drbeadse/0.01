# Realistic targets for the profit goal: Monte Carlo of V7ns, the short leg and deposits, and a measurable "8/10 in profit"

Added direction (charter section 9, item 5, `goal_feasibility`). Written 2026-12-16 (UTC). It builds on `research_notes/מחקר תחרותי לפי המטרה/roadmap_competitive_product.md` (Appendix A.3, the objective frontier), `competitive_landscape.md`, `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` (the 52 USD cliff and deposits), and on three sibling notes from this wave: `short_leg_small_venue.md` (venue costs and engine), `deposits_custody_tax.md` (deposit rules) and `venue_counterparty_risk.md` (venue hazard). It repeats none of them. Where it quotes them, it says so.

Method and access (read first):
- **Sources.** WebSearch was not used (budget exhausted). Papers were found through the OpenAlex API, and abstracts were read from OpenAlex metadata (no full texts). Everything else is my own descriptive computation on the bot's read-only data.
- **Code:** `/tmp/claude-0/s/396923183262/scratchpad/extra/goal_feasibility/code/`:
  - `build_series.py`: daily series 2014-2026 from the frozen engine;
  - `mc.py`: 18 scenarios;
  - `mc2.py`: 8 headline scenarios with a timing haircut and monthly fans;
  - `mc3.py`: venue-failure overlay;
  - `w0.py`: larger starting balances;
  - `hist.py`: calendar years, monthly bands and rolling windows;
  - `bandcheck.py`: split-sample coverage of the monthly bands;
  - `show.py`, `show2.py`, `fan.py`: printing.
- **Outputs:** `.../extra/goal_feasibility/out/` (`series.pkl`, `mc_all.json`, `mc2_all.json`, `mc3_venue.json`, `w0.json`, `hist.json`, and the text dumps `S0_full.txt`, `brief_dep0.txt`, `mc2_brief.txt`, `fan.txt`, `hist.txt`, `mc3.txt`, `w0.txt`, `bandcheck.txt`).
- **Engine.** I imported the short-leg sibling's copy of the frozen engine (`extra/short_leg_small_venue/code/ilib_r.py`, which reproduces the gap study's S1 exactly) read-only. `BTC_Bot_Live/frozen/reverse_bot_v7.py` was imported through it and never edited. Three engine runs from 2014-01-01 to 2026-12-08, all at 85 USD and cex0 (0% fee plus 2 bp):
  - **V7ns**: short = 0, no interest.
  - **V7+short (HL)**: frozen V7's own short rule and size at Hyperliquid-like costs (0.045% taker plus 2 bp per side, 0.00001 BTC step, 10 USD minimum). Real funding is used where available and Binance-filled before 2023-05. Binance itself has no funding before 2019-09, so the engine uses 0 there. Basis comes from the Binance premium index (zero before it exists). Collateral is reserved from the core's cash ("S1r").
  - **V7+short (Kraken app)**: the same, at 0.25% plus 2 bp per side and a 0.0001 BTC step, with Kraken's actual funding after 2025-12-11.
- **Nothing was tuned or selected.** Counted:
  - 3 engine runs;
  - 18 + 8 + 4 + 6 Monte Carlo scenarios (10,000 paths each);
  - 1 split-sample band check.
  
  All are descriptive. None is a trading-rule test.
- **Contamination.** The last year (2025-12-09..2026-12-08, "HO") has been opened more than 10 times. Every scenario is run with and without it.
- **Grades** (charter section 6):
  - **[E]**: out-of-sample or replicated;
  - **[P]**: partial, in-sample or a single source;
  - **[N]**: tested and failed;
  - **[?]**: no evidence.
  
  All simulation results here are **[P]**: in-sample history resampled, not a forecast.
- **Jurisdiction.** The owner's jurisdiction is unknown and is not assumed. Tax is mentioned only as an unmodelled drag.

**Monte Carlo design (fixed before running):**
- **Resampling.** A stationary bootstrap (Politis-Romano) of **joint** daily returns of BTC, V7ns and the two short variants. Each resampled day carries the frozen strategies' realised return for that day. The timing between V7's exposure and BTC's move within a day is therefore kept, and the block length only governs volatility clustering and trend persistence.
  - Mean block length: 60 days in the base. Sensitivity runs use 20, 180 and 365 days.
  - Paths: 10,000.
  - Horizons: 1, 3 and 5 years (365, 1,096 and 1,826 days).
- **Account.** It starts at 85 USD (76, 130 and 250 USD as sensitivities).
  - Monthly deposits of 0, 25, 50 or 100 USD arrive on day ⌊m × 30.44⌋ and are invested at once at the strategy's exposure (`deposits_custody_tax.md` rule 1).
  - **Cliff drag:** while the account is under 52 USD, the V7 variants lose 3.5 points a year of tracking. That is the midpoint of the 2.5-4.6 points a year measured at 40 USD in `v7_quant_audit.md`. Hold is never dragged.
  - "Cliff touched" means the account value falls under 52 USD on any day of the horizon.
- **Drift scenarios.** BTC's daily returns are shifted by a constant d, so the resampled BTC median CAGR equals a target: 30%, 15%, 0% or −20%. Each strategy is shifted by its own previous-day **net** exposure × d, so a short gains when the drift falls.
- **Timing haircut.** V7's "timing contribution" is defined as mean(r_strategy) − mean(net exposure) × mean(r_BTC): its arithmetic excess over a constant-exposure twin. In the full sample it is:
  - V7ns: **+26.5 points a year**;
  - V7+short (HL): **+37.2**;
  - Kraken app: +36.8;
  - excluding the HO year: 24.5 and 33.7.
  
  A haircut h subtracts h × that constant every day. This keeps V7's drawdown shape and removes h of its in-sample excess. The grid is 26%, 50% and 100%, by analogy with McLean-Pontiff (below).
- **No-timing null.** The strategy's exposure path and BTC's returns are drawn from independent block streams. The null keeps V7's exposure level (mean BTC share 0.663 for V7ns) and its persistence, but has zero timing skill.
- **Headline scenarios:**
  - **"History"**: S0 or H0, no shift, no haircut.
  - **"Central"**: H1, BTC forward median CAGR 15% and a 50% timing haircut.
  - **"Pessimistic"**: H3, BTC 0% and a 100% haircut.
  
  These are a grid, **not a forecast**. I found no credible forward BTC return estimate (Gaps).

---

## Q1. Outcome distributions of V7ns, V7ns plus a short leg, and hold (1/3/5 years; end value, CAGR, max drawdown), and the assumptions behind them

### Takeaway
Resampled history (S0) gives V7ns a median CAGR of 55-62% across horizons, with a median 3-year max drawdown of −48%. That embeds BTC's 37.7%/yr history and all of V7's in-sample timing. Under the **central** assumptions (BTC 15%/yr, half of V7's timing edge gone), the picture changes a lot.

| Central (H1), no deposits | 1 year | 3 years | 5 years |
|---|---|---|---|
| V7ns median CAGR (5th pct) | **20.1% (−45.8%)** | **24.2% (−24.7%)** | **25.4% (−16.4%)** |
| V7ns end value from 85 USD (5th / 50th / 95th pct) | 46 / 102 / 318 USD | 34 / 162 / 1,044 USD | 32 / 262 / 2,773 USD |
| V7ns median MaxDD | −37% | −55% | −63% |

The short leg adds about **+2.4 to +3.3 points** of median CAGR in the central case and **+9 to +10 points** in raw history. In the pessimistic case (BTC flat, no timing edge) V7ns has a median of about 0%/yr, the same as hold, but keeps drawdowns roughly 10-12 points shallower.

### Cited Findings
- **Method sources.**
  - The stationary bootstrap resamples blocks of geometrically distributed random length. The resampled pseudo-series is then stationary (conditional on the data), which fixed-block schemes are not. [E, method] — [Politis and Romano, JASA 1994 (abstract)](https://doi.org/10.1080/01621459.1994.10476870)
  - Automatic, data-driven block-length estimators exist (flat-top lag-window spectral estimation). I did not implement them; I report a 20-365-day sensitivity instead. [E, method] — [Politis and White, Econometric Reviews 2004 (abstract)](https://doi.org/10.1081/etc-120028836); the stationary-bootstrap formula was later corrected — [Patton, Politis and White 2009 (abstract)](https://doi.org/10.1080/07474930802459016)
- **Drawdown theory.** The expected maximum drawdown of a Brownian motion grows **logarithmically** in T with positive drift, as **√T** with zero drift, and **linearly** with negative drift. This is why drawdown quantiles below deepen sharply as the assumed BTC drift falls. [E, theory] — [Magdon-Ismail et al., J. Applied Probability 2004 (abstract)](https://doi.org/10.1017/s0021900200014108)
- **Decay of published or backtested edges.** For 97 equity predictors, portfolio returns were **26% lower out-of-sample and 58% lower post-publication**. These are the anchors for my 26%, 50% and 100% timing-haircut grid. Equity anomalies are not BTC trend, so the analogy is [P]. — [McLean and Pontiff, JF 2016 (abstract)](https://doi.org/10.1111/jofi.12365)
- **Engine series 2014-01-01..2026-12-08** (4,726 days, one continuous account from 85 USD) [computed here, `build_series.py`; `out/series.pkl`]:

| Series | CAGR | MaxDD |
|---|---|---|
| V7ns | 63.5% | −65.5% |
| V7+short HL | 74.0% | −65.5% |
| V7+short Kraken app | 73.1% | −65.5% |
| BTC | 37.7% | −83.4% |

  - The IS MaxDD trough (2020-03-12) had no short open, as the sibling note also found.
  - V7ns's mean BTC share is 0.663. V7+short's is 0.647 long and 0.079 short.
- **Replication check.** With L = 20, my 3-year V7ns MaxDD median and worst-10% are −46.2% and −61.7%. The prior frontier (IS 2014-2025, L = 20, real-85) had −46.1% and −61.6%. [E, replication] — [roadmap A.3](</home/user/0.01/research_notes/מחקר תחרותי לפי המטרה/roadmap_competitive_product.md>); [S4a in `mc_all.json`](/tmp/claude-0/s/396923183262/scratchpad/extra/goal_feasibility/out/mc_all.json)
- **History scenario S0** (resampled 2014-2026, L = 60, 85 USD, no deposits) [P, computed here, `S0_full.txt`]:

| Horizon | Series | CAGR p50 (p5 / p95) | End USD p5 / p50 / p95 | MaxDD p50 / worst 10% | P(end < 85) |
|---|---|---|---|---|---|
| 1 y | BTC | 36.6% (−59.1 / 431.6) | 35 / 116 / 452 | −49.4 / −69.0 | 34.6% |
| 1 y | V7ns | 55.2% (−29.9 / 394.6) | 60 / 132 / 420 | −32.0 / −49.4 | 20.4% |
| 1 y | V7+short HL | 64.2% (−23.2 / 403.1) | 65 / 140 / 428 | −29.9 / −47.9 | 15.1% |
| 3 y | BTC | 37.3% (−33.5 / 195.4) | 25 / 220 / 2,198 | −67.4 / −85.0 | 23.4% |
| 3 y | V7ns | 60.1% (−4.1 / 199.2) | 74 / 349 / 2,284 | −47.8 / −63.1 | 6.6% |
| 3 y | V7+short HL | 70.1% (4.7 / 213.4) | 97 / 419 / 2,624 | −46.4 / −59.5 | 3.6% |
| 5 y | BTC | 37.2% (−21.7 / 149.8) | 25 / 414 / 8,280 | −75.1 / −89.9 | 18.1% |
| 5 y | V7ns | 61.8% (7.9 / 162.1) | 123 / 945 / 10,542 | −52.5 / −67.9 | 2.4% |
| 5 y | V7+short HL | 71.7% (17.2 / 173.3) | 188 / 1,272 / 12,998 | −49.0 / −63.7 | 0.8% |

  The Kraken app variant (0.25%/side) is 0.6-0.9 points of median CAGR below HL at every horizon.
- **Headline scenarios, 85 USD, no deposits** (V7ns / V7+short HL / BTC) [P, computed here, `mc2_brief.txt`]:

| Scenario | Horizon | Median CAGR | 5th pct CAGR | MaxDD p50 | Worst-10% MaxDD | P(end < 85) |
|---|---|---|---|---|---|---|
| H1 central (BTC 15%, haircut 50%) | 1 y | 20.1 / 22.5 / 12.4 | −45.8 / −41.6 / −67.3 | −37.4 / −35.0 / −52.6 | −55.6 / −53.8 / −72.9 | 36.8 / 34.5 / 44.0 |
| H1 central | 3 y | 24.2 / 27.5 / 13.2 | −24.7 / −20.5 / −45.2 | −55.1 / −52.3 / −72.6 | −73.4 / −70.4 / −89.6 | 25.4 / 21.3 / 39.0 |
| H1 central | 5 y | 25.4 / 28.5 / 14.4 | −16.4 / −12.6 / −35.8 | −63.0 / −59.5 / −81.0 | −80.3 / −77.1 / −94.3 | 19.4 / 15.2 / 35.5 |
| H2 moderate (BTC 30%, haircut 50%) | 5 y | 36.0 / 37.6 / 29.3 | −9.9 / −6.6 / −27.4 | −59.4 / −56.7 / −77.0 | −76.5 / −73.7 / −91.9 | 11.4 / 9.5 / 23.9 |
| H5 (BTC 15%, haircut 26%) | 5 y | 33.6 / 40.5 / 14.4 | −10.9 / −4.4 / −35.8 | −59.9 / −55.5 / −81.0 | −77.0 / −72.4 / −94.3 | 12.9 / 7.7 / 35.5 |
| H4 (BTC 15%, haircut 100%) | 5 y | 9.9 / 6.7 / 14.4 | −26.8 / −27.4 / −35.8 | −69.9 / −69.8 / −81.0 | −86.5 / −86.5 / −94.3 | 36.8 / 40.8 / 35.5 |
| H3 pessimistic (BTC 0%, haircut 100%) | 5 y | 0.1 / −1.4 / −0.5 | −32.9 / −32.5 / −44.2 | −74.8 / −74.1 / −85.4 | −89.9 / −89.6 / −96.4 | 50.6 / 53.1 / 50.7 |

- **Assumptions (all [P] or [?]):**
  - fees are CEX.IO's measured 0% plus 2 bp slippage on the core, and the venue taker fee plus 2 bp on the short;
  - execution is frozen V7's (decision and fill on the engine's bars);
  - the minimum order and lot rounding are in the engine at the growing account's size (not "real-85" throughout), while the 52 USD cliff enters through the drag;
  - there is no interest, no tax, and no transfer cost between venues; the short-leg sibling estimates transfers and operations as the main extra cost on top of about 7 USD/yr of gross gain at 85 USD;
  - funding before 2019-09 is zero, and the basis is zero before Binance's premium series begins.

### Inferences
- **The honest single number is a range, not a target.** Over 3-5 years, V7ns's median CAGR is about **0% (pessimistic), about 25% (central), about 35% (moderate) and about 60% (raw history)**. Its 5th-percentile CAGR is negative at 3 and 5 years in every headline scenario, except raw history at 5 years (+7.9%). The spread between scenarios (60 points) dwarfs the gain from the short leg (3-10 points) and from venue choice (under 1 point).
- **V7's drawdown advantage is more robust than its return advantage.**
  - V7ns's median 3-year MaxDD is 17-24 points shallower than hold's whenever V7 keeps at least half its timing (S0, S5a-d, H1, H2).
  - With no timing at all it is still about 12 points shallower (H3, H4, and the null: −55% vs −67%), because the average exposure is only 0.66.
  - The return advantage, by contrast, flips sign between the central and null cases.
- **The short leg's value depends on the same haircut as the core's.** In history it adds about 10 points a year. With half the edge gone it adds about 3. With all of it gone it subtracts 1-3, because the short then carries costs and gains nothing from timing.

### Gaps
- No credible, citable forward estimate of BTC's expected return was found. The drift grid (−20% to +30%) is a judgement. My own computation shows BTC's cycle CAGRs falling: **107.0% (2014-17) → 36.1% (2018-21) → 16.3% (2022-25)**, with volatility falling from 74-78% to 51% [computed, `hist.txt`]. That supports a lower drift than the full-sample 37.7%, but it is not a forecast.
- I did not implement the Politis-White automatic block length (the `arch` package is not installed). The 20/60/180/365-day sensitivity is reported instead (Q5).
- The short-leg runs inherit the sibling note's gaps: no venue-specific basis or slippage at 40-125 USD order sizes, and zero funding before 2019-09. The CEX.IO Margin route (34-46% of the gap with `margin.py`'s caps, per the gap study) was not resampled.
- Tax drag is not modelled. In jurisdictions that tax realised gains each year, a rebalancing bot defers less than buy-and-hold. Ask an accountant how realised gains on each sell are taxed, whether losses offset gains across years, and whether frequent trading changes the category of income (general rule types only; see `deposits_custody_tax.md` Q4).

---

## Q2. Probability of beating holding, and the 52 USD cliff risk, at each horizon

### Takeaway
**P(V7ns beats hold)** over 1/3/5 years:

| Scenario | 1 y | 3 y | 5 y |
|---|---|---|---|
| History | 67% | 81% | 88% |
| Central | 58% | 67% | 73% |
| Pessimistic | 47% | 49% | 49% |
| No-timing null | 40% | 33% | 29% |

The short leg changes these by only −3 to +1.5 points.

**The cliff.** From 85 USD with no deposits, V7ns touches 52 USD within 1/3/5 years with probability **12-13% / 19% / 20% (history)** and **22% / 38% / 42% (central)**. Hold touches it at 36-42% / 49-60% / 53-66%. The short leg lowers V7ns's figure by 3-6 points. From the actual range's low end (76 USD), the central 1-year probability is **33%**. **Any monthly deposit of 25 USD or more removes almost all of it**: what remains is about 1% (1.7% from 76 USD), the chance of a crash in the first month, before the first deposit.

### Cited Findings
- **P(strategy beats hold, same deposits, same path)** [P, computed here, `mc_all.json`, `mc2_all.json`]:

| Scenario | V7ns 1 / 3 / 5 y | V7+short HL 1 / 3 / 5 y |
|---|---|---|
| S0 history | 66.7 / 81.2 / 87.9 | 66.7 / 82.0 / 89.4 |
| S1 history excluding HO | 62.0 / 74.8 / 82.0 | 61.6 / 75.0 / 82.2 |
| H1 central | 57.6 / 66.8 / 72.8 | 56.4 / 66.2 / 72.4 |
| H5 (haircut 26%) | 65.2 / 78.6 / 86.5 | 64.6 / 78.8 / 86.3 |
| H4 (haircut 100%, BTC 15%) | 41.8 / 39.8 / 38.4 | 40.1 / 37.4 / 35.5 |
| H3 pessimistic | 47.0 / 48.9 / 49.4 | 45.0 / 46.0 / 46.4 |
| S6 no-timing null | 40.4 / 33.1 / 28.8 | 38.6 / 30.6 / 25.7 |

  With 25 USD/month deposits, P(beat) is 3-6 points lower than with none (e.g. central 3 y: 62.0% vs 66.8%), because deposits weight later years.
- **Historical rolling windows** (overlapping, daily step, in-sample) [P, computed, `hist.txt`]:

| Window | V7ns > BTC | V7ns > 0 | BTC > 0 | V7+short > V7ns |
|---|---|---|---|---|
| 12 months | **51.2%** | 80.7% | 66.7% | 51.0% |
| 36 months | 81.3% | 100% | — | 70.0% |
| 60 months | 100% | — | — | 75.6% |

  V7ns beat BTC in only **43.2%** of calendar months.
- **Probability of touching the 52 USD cliff, 85 USD start, no deposits** (BTC / V7ns / V7+short HL) [P, computed]:

| Scenario | 1 y | 3 y | 5 y |
|---|---|---|---|
| S0 history | 36.4 / 13.0 / 9.8 | 49.0 / 18.7 / 13.3 | 52.8 / 19.7 / 13.7 |
| H1 central | 42.3 / 22.0 / 18.6 | 60.2 / 37.7 / 32.3 | 66.1 / 42.3 / 36.4 |
| H3 pessimistic | 48.2 / 34.9 / 32.9 | 69.3 / 60.0 / 60.0 | 75.9 / 68.5 / 69.3 |
| S7b bear years only | 84.1 / 27.9 / 9.3 | 99.3 / 72.4 / 25.3 | 100 / 87.1 / 32.2 |
| H1 central from 76 USD | 51.4 / 32.6 / 27.9 | 67.0 / 47.2 / 41.6 | 71.8 / 51.3 / 45.3 |

- **The end value under the cliff** (not just touching it): V7ns at 1 y in S0 is under 52 USD in 2.5% of paths (BTC 14.6%). At 5 y it is 0.8% (BTC 11.4%). [P, computed]
- **With deposits** of 25, 50 or 100 USD/month, P(cliff) is **0.8-1.2%** for V7ns and the short variant, and 2.5-3.5% for hold, in every scenario. It is **1.7%** from 76 USD. All of it happens before the first deposit on day 30. [P, computed]
- **From a larger start, no deposits** (V7ns; BTC in brackets) [P, computed, `w0.txt`]. With 25 USD/month the probability is 0.0% in all of these.

| Start | Scenario | 1 y | 3 y | 5 y |
|---|---|---|---|---|
| 130 USD | history | 0.6% | 3.2% | 3.8% |
| 130 USD | central | 2.6% (16.7%) | 12.9% (37.5%) | 17.8% (46.2%) |
| 130 USD | pessimistic | 6.6% | 32.9% | 45.5% |
| 250 USD | history | 0.0% | 0.2% | 0.3% |
| 250 USD | central | 0.0% | 1.8% | 4.0% |
| 250 USD | pessimistic | 0.1% | 8.3% | 19.3% |

- **Why the cliff matters:** below about 52 USD a 25-point V7 step is under the 13 USD minimum, and at 40 USD tracking costs 2.5-4.6 points a year. [P, prior] — [v7_quant_audit.md](</home/user/0.01/research_notes/קידום הבוט למטרה העיקרית/v7_quant_audit.md>); [risk_sizing_growth.md](</home/user/0.01/research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md>)

### Inferences
- **"Beating hold" is a 3-5-year proposition, and it is only probable if V7 keeps a real share of its in-sample timing.** Over 12 months it is close to a coin flip, even in history (51% of rolling windows, 58-67% in the simulations). Judging the bot on 1-year relative performance would mostly measure the regime.
- **The cliff is a capital problem, not a strategy problem.**
  - Without deposits, the central case gives about a 2-in-5 chance that the account dips under 52 USD at some point in 3-5 years.
  - A 25 USD monthly deposit, or a one-off top-up to about 250 USD, reduces this to roughly 0-4%.
  - The short leg removes only about 3-6 points of it.
- **Hold is much more cliff-exposed than V7ns** (about 2× in the central case, about 3× in history). That is one place where V7's shape helps a small account, whatever its edge.

### Gaps
- The cliff drag (3.5 pts/yr) is a single midpoint from one prior measurement at 40 USD. The model does not include the extra failure modes below the cliff (rounded-up minimum orders that overshoot targets; skipped steps under 26 USD).
- P(beat hold) treats hold as held on the same venue at 0% cost. Self-custodied hold carries no venue risk. That comparison is in Q3's venue overlay.

---

## Q3. How deposits change the picture (the biggest lever)

### Takeaway
At this account size, deposits decide the dollar outcome; the strategy mostly decides the shape. Central case, 5 years, median account value:
- 85 USD with no deposits: **262 USD**.
- 85 USD + 25 USD/month: **3,195 USD**, of which 1,560 USD is deposited.

V7ns instead of hold adds about 617 USD at the median (3,195 vs 2,578), and the short leg about 232 more. In raw history the same plan gives a median of 7,430 USD, and the pessimistic case 1,669 USD (against 1,560 deposited).

Deposits do not raise the probability of ending below the money put in. That stays about 19% (central, 5 y) whatever the deposit size. What they do is make the cliff almost impossible and bring the account to the sizes where other mechanisms become feasible:
- with 25 USD/month: about 250 USD in a median of 6-7 months and 1,000 USD in 20-28 months (history to central);
- with no deposits: 250 USD in about 23 months (history) to about 5 years (central), and 1,000 USD in about 56 months (history) or not within 5 years at the median (central).

### Cited Findings
- **Central H1, median end value (p5-p95), V7ns.** Hold and V7+short medians are in brackets. [P, computed, `mc2_brief.txt`]

| Monthly deposit | 1 y (deposited) | 3 y (deposited) | 5 y (deposited) |
|---|---|---|---|
| 0 | 102 (46-318) [hold 96, short 104] (85) | 162 (34-1,044) [123, 176] (85) | 262 (32-2,773) [167, 297] (85) |
| 25 | 406 (244-956) [395, 411] (360) | 1,466 (612-5,646) [1,323, 1,508] (985) | 3,195 (930-19,372) [2,578, 3,427] (1,560) |
| 50 | 709 (438-1,602) [690, 716] (635) | 2,752 (1,181-10,385) [2,498, 2,834] (1,885) | 6,085 (1,815-35,782) [4,967, 6,539] (3,035) |
| 100 | 1,312 (827-2,907) [1,281, 1,326] (1,185) | 5,324 (2,309-19,906) [4,842, 5,488] (3,685) | 11,901 (3,571-68,705) [9,744, 12,764] (5,985) |

- **The same for history (H0) and pessimistic (H3), 25 USD/month, 5 y** (V7ns p5 / p50 / p95):
  - **History:** 1,766 / 7,430 / 52,663 USD. Hold median 4,496, short median 9,162.
  - **Pessimistic:** 587 / 1,669 / 8,318 USD. Hold median 1,759, short median 1,601.
  
  [P, computed]
- **P(end < total deposited), V7ns, 5 y, by deposit 0/25/50/100:** history 2.8 / 3.4 / 3.5 / 3.7%, central 19.4 / 19.0 / 19.4 / 19.4%, pessimistic 50.6 / 46.8 / 46.8 / 46.9%. [P, computed]
- **Median days to reach 130 / 250 / 1,000 USD, history S0, V7ns:**
  - no deposits: 254 / 684 / 1,704 days;
  - 25 USD/month: 61 / 173 / 597;
  - 50 USD/month: 31 / 96 / 396;
  - 100 USD/month: 31 / 61 / 244.
  
  Hold with no deposits never reaches 1,000 USD within 5 years at the median.
  
  In the central fan with 25 USD/month, the median account is 222 USD at month 6, 406 at month 12, 858 at month 24 and 1,440 at month 36. [P, computed, `S0_full.txt`, `fan.txt`]
- **Monthly fan (planning band, p10 / p50 / p90 of account value, USD), V7ns, central H1** [P, computed, `fan.txt`]:

| Deposit | Month 1 | Month 3 | Month 6 | Month 12 | Month 24 | Month 36 | Month 60 |
|---|---|---|---|---|---|---|---|
| 0 (deposited 85) | 74/85/106 | 66/87/132 | 60/91/168 | 54/102/239 | 49/129/423 | 48/162/670 | 51/262/1,594 |
| 25 (deposited 85→1,560) | 74/85/106 | 110/138/196 | 165/222/353 | 269/406/757 | 479/858/2,015 | 696/1,440/3,982 | 1,170/3,195/12,302 |
| 50 (deposited 85→3,035) | 74/85/106 | 154/188/261 | 268/351/540 | 482/709/1,279 | 899/1,576/3,629 | 1,333/2,698/7,299 | 2,261/6,085/22,835 |
| 100 (deposited 85→5,985) | 74/85/106 | 242/288/390 | 474/610/914 | 906/1,312/2,324 | 1,738/3,017/6,869 | 2,599/5,211/13,912 | 4,435/11,901/43,926 |

  With 25 USD/month, P(account < deposited) at months 1/3/6/12/24/36/60 is:
  - central: 51 / 46 / 42 / 37 / 30 / 26 / 19%;
  - history: 43 / 35 / 28 / 21 / 12 / 8 / 3%;
  - pessimistic: 57 / 55 / 54 / 52 / 50 / 49 / 47%.
- **Prior facts this builds on:**
  - steps of 25/10/5% become trackable at about 52 / 130 / 260 USD [P, prior] — [risk_sizing_growth.md Q2](</home/user/0.01/research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md>);
  - funding carry needs 1,000 USD or more at one venue, and 50/50 sleeves need 110 USD or more [P, prior] — [roadmap_edge_first.md](</home/user/0.01/research_notes/מחקר תחרותי לפי המטרה/roadmap_edge_first.md>);
  - invest each deposit at once at the target, with no DCA and no gate on deposits [P] — [deposits_custody_tax.md Q1](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/deposits_custody_tax.md>).
- **Venue-failure overlay** (central H1; hazard and LGD from the sibling's planning range of 1-5%/yr and 50-100% [?]) [P, computed, `mc3.txt`]:

| Hazard / LGD | P(failure within 5 y) | P(end < deposited), 0 / 25 USD/month | P(end < half of deposited), 0 / 25 | 5-y median with 25 USD/month |
|---|---|---|---|---|
| none | 0 | 19.4 / 19.0 | 7.8 / 2.4 | 3,195 |
| 1% / 50% | 4.7% | 20.2 / 19.6 | 8.4 / 2.6 | 3,131 |
| 2% / 75% | 9.1% | 22.9 / 21.5 | 10.4 / 3.6 | 3,009 |
| 5% / 100% | 21.8% | 37.0 / 29.9 | 27.7 / 11.8 | 2,602 |

  Source of the hazard range: [venue_counterparty_risk.md Q2](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/venue_counterparty_risk.md>).

### Inferences
- **Deposits are the dominant lever for the account's dollars, the cliff and feasibility.**
  - A 25 USD monthly plan multiplies the 5-year median about 12× against no deposits (central). The strategy choice multiplies it about 1.24× (V7ns vs hold), and the short leg about 1.07×.
  - Deposits do not change the *percentage* risk. With them, a bad 5-year path still ends below the money put in about 1 time in 5 (central).
- **What deposits buy that returns cannot:**
  1. the cliff disappears after the first month;
  2. 250 USD (5% steps become trackable) arrives in about 6-7 months instead of about 2-5 years;
  3. 1,000 USD (a second venue, funding carry, 10%-grained dials) arrives in about 2 years instead of about 5 or never.
- **Venue risk grows with the balance and the horizon.** At the planning centre (2%/yr, 75% LGD) it adds about 2.5-3.5 points to the 5-year probability of a loss. At the pessimistic edge (5%/yr, total loss) the loss probability nearly doubles. This supports the sibling's rule: a second venue from about 1,000 USD, which deposits bring within about 2 years.

### Gaps
- Deposits are assumed perfectly regular and independent of returns. If the owner would stop depositing after a crash, the deposit-on-plan figures are optimistic (`deposits_custody_tax.md` Q2 notes that this also makes H "stock-like").
- Deposit costs and timing for each CEX.IO channel are unknown (sibling note). A per-deposit fee would scale the 25 USD plan down proportionally.

---

## Q4. A measurable definition of "good" for the profit area (monthly/quarterly targets with tolerance bands) that does not depend on proving an edge

### Takeaway
"Profit in 8 of 10 months" is not a reachable target for any BTC-exposed strategy here:

| Scenario | P(month > 0), V7ns | P(at least 8 of 12 months positive), V7ns | Same, V7+short |
|---|---|---|---|
| History | 57% | 36% | 43% |
| Central | 49% | 19% | 22% |
| Pessimistic | 43% | 11% | 11% |

V7ns's median month is +1.6% (history), −0.3% (central) and −2.0% (pessimistic). Its profits come from a few large months.

So "8/10 in profit" has to be defined on what the bot controls, plus consistency checks against the distribution it should produce. I propose a **monthly 10-point profit-area score** with tolerance bands:

| Component | Points | Measure |
|---|---|---|
| Fidelity to the V7ns twin | 4 | the twin's own return vs the account's return |
| Execution cost | 1 | implementation shortfall, refused orders |
| Consistency with the conditional band | 2 | V7ns's month given BTC's month |
| Risk envelope | 2 | drawdown against the pre-set scenario quantiles |
| Capital health | 1 | distance from the cliff, deposits on plan |

Outcome targets (account fan, 36-month relative check) are shown as planning bands, not graded monthly. A well-run bot scores 8-10 in almost every month whatever the market. A score below 8 then means something is wrong in execution or data, not that BTC fell.

### Cited Findings
- **Monthly hit rates, calendar months 2014-01..2026-11** (155 months; in-sample) [P, computed, `hist.txt`]:

| Measure | BTC | V7ns | V7+short |
|---|---|---|---|
| Months positive | 52.9% | 53.5% | 57.4% |
| Quarters positive | 52.9% | 60.8% | 58.8% |
| Calendar years positive (12 years) | 66.7% | 75.0% | 91.7% |

  V7ns's monthly p10 / p50 / p90 is −9.0 / +0.9 / +26.2%. Its worst month is −24.2% and its best +70.0%.
- **Year-1 months in the simulations** (30-day months, TWR) [P, computed, `fan.txt`]:

| Scenario | Series | P(month > 0) | P(≥ 8 of 12 positive) | P(≥ 10 of 12 positive) | P(first quarter > 0) |
|---|---|---|---|---|---|
| History | V7ns | 56.7% | 35.9% | 6.7% | 64.5% |
| History | V7+short | 59.9% | 43.4% | 9.0% | 68.0% |
| History | BTC | 54.9% | 31.5% | 4.9% | 58.3% |
| Central | V7ns | 48.9% | 19.2% | 2.4% | 54.0% |
| Central | V7+short | 51.2% | 22.2% | 3.0% | 56.0% |
| Pessimistic | V7ns | 42.7% | 10.6% | 1.1% | 44.9% |

- **V7ns's month given BTC's month** (p10 / p50 / p90, %, 2014-2026) [P, computed, `hist.txt`]:

| BTC's month | n | BTC | V7ns | V7+short HL |
|---|---|---|---|---|
| ≤ −20% | 11 | −37.0 / −31.1 / −20.4 | −22.7 / −10.3 / +0.9 | −22.7 / −3.4 / +10.4 |
| −20% to −5% | 46 | −17.8 / −10.2 / −6.1 | −11.6 / −5.8 / −0.9 | −11.3 / −5.5 / +5.5 |
| −5% to +5% | 27 | −3.8 / −2.0 / +2.6 | −4.6 / −1.4 / +1.8 | −6.1 / −0.9 / +1.6 |
| +5% to +20% | 39 | +6.4 / +11.2 / +16.6 | +2.4 / +6.9 / +14.4 | +1.8 / +6.6 / +14.4 |
| > +20% | 32 | +23.7 / +32.1 / +54.3 | +15.1 / +26.1 / +46.7 | +14.3 / +24.8 / +46.7 |

  - The bin medians are stable across halves (2014-19 vs 2020-26): −10.3 / −10.4, −7.2 / −4.4, −1.6 / −0.3, +8.2 / +6.5, +25.7 / +27.4.
  - **Split-sample coverage** of the nominal 80% band [P, computed, `bandcheck.txt`]:
    - V7ns: **71.4%** (bands from 2014-19, tested on 2020-26) and **76.1%** (reverse).
    - V7+short: 63.1% and 69.0%.
    
    The bands are too narrow out of sample, so the wider p5-p95 band and a two-consecutive-months rule are proposed below.
- **Why the score cannot rest on proving an edge:**
  - The probabilistic Sharpe ratio and the minimum track-record length show how many observations are needed before a measured Sharpe is credibly above a threshold. They grow with negative skew and fat tails. [E, method] — [Bailey and López de Prado, J. Risk 2012 (abstract)](https://doi.org/10.21314/jor.2012.255)
  - The earlier computation for this bot: proving superiority needs **11-46 years** of live record. [P, prior] — [charter §3](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/00_charter.md>)
- **Existing measurable targets this reuses:**
  - **M1:** the "rest" (real minus twin) within ±0.5 points a month;
  - **M4:** implementation shortfall ≤ 3 bp at 0% fee;
  - **M11:** drawdown inside the objective band;
  - limits traced to the objective;
  - risk stops block entries and never force core sells.
  
  [P, prior] — [roadmap_competitive_product.md §2-3](</home/user/0.01/research_notes/מחקר תחרותי לפי המטרה/roadmap_competitive_product.md>)
- **Measuring with deposits:** returns must be time-weighted (TWR), deposits recorded as flows, and the peak not raised by a deposit. [P, prior] — [risk_sizing_growth.md Q2](</home/user/0.01/research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md>); [deposits_custody_tax.md Q1](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/deposits_custody_tax.md>)

### Inferences
**Proposed profit-area score (monthly, 10 points; computed from the bot's own records; the thresholds are proposals for the owner to accept):**

| # | Component | Points | Green (full) | Amber (partial) | Red (0) | Source of threshold |
|---|---|---|---|---|---|---|
| 1 | **Fidelity:** \|TWR_account − TWR_twin\| for the calendar month (twin = paper V7ns at the account's own start value and deposits) | 4 | ≤ 0.5 pt → 4 | ≤ 1.0 → 3; ≤ 1.5 → 2; ≤ 3.0 → 1 | > 3.0 | M1 (roadmap) |
| 1b | Cumulative 12-month fidelity gap | (cap) | ≥ −2 pts | — | < −2 pts caps item 1 at 2 | proposal |
| 2 | **Execution cost:** mean implementation shortfall vs the twin's decision price; refused-for-size orders | 1 | ≤ 3 bp and 0 refused | ≤ 6 bp → 0.5 | > 6 bp or any refusal | M4 (roadmap) |
| 3 | **Band consistency:** the account's month TWR inside V7ns's conditional p5-p95 band for BTC's month bin (recomputed each release) | 2 | inside → 2 | twin also outside (an extreme market; a data and regime check) → 1 | account outside while twin inside, or 2 consecutive months outside | this note (Q4 table; p10-p90 under-covers out of sample) |
| 4 | **Risk envelope:** current TWR drawdown from peak vs the central scenario's 1-year quantiles (V7ns: median −37%, worst-10% −56%; with the short −35% / −54%) | 2 | shallower than the median → 2 | between the median and worst-10% → 1 | deeper than worst-10% → 0 plus an owner review (never a forced sell) | this note (H1) |
| 5 | **Capital health:** account ≥ 78 USD (1.5 × cliff) and deposits on plan | 1 | yes → 1 | 52-78 USD or one missed deposit → 0.5 | < 52 USD | Q2 |

- **Reading the score.** 8/10 means: fidelity within 1 point (3-4), cost and band green (3), and at most a normal drawdown and capital amber (1-2).
  - In a deep bear market a well-run bot can show 8-9, because only item 4 drops.
  - A score of 7 or less almost always points to execution, data or capital, which is the bot's job.
  - This is achievable without an edge and is falsifiable from records within weeks.
- **Planning bands (shown, not graded):** the monthly fan for the owner's chosen deposit (Q3 table). At month 12 with 25 USD/month, the central range is 269-757 USD (median 406) against 360 USD deposited. Being under the p10 line is not a fault if items 1-3 are green: it means a bad BTC path.
- **Slow relative check (quarterly; not part of the monthly score).** Rolling 36-month TWR vs hold, and vs a free trend ensemble (R3).
  - Under the central scenario V7ns beats hold over 36 months about 67% of the time. Under the null, about 33%.
  - After 36 months of forward record, beating hold moves the odds between "central" and "null" by about 2:1 for each independent 3-year window. That is useful evidence, but not proof.
  - Losing to hold over 12 months says almost nothing (51% of historical windows).
- **Honest annual "targets" for the profit area** (to replace "8/10 profitable months"):
  - **3-5-year TWR:** about 20-25%/yr central, about 0% pessimistic, about 60% history. The owner should plan on the central case.
  - **Drawdown:** expect −37% (median) and −56% (worst 10%) within any 12 months, and −55% / −73% within 3 years (central).
  - **Relative:** V7ns about 12-24 points shallower in 3-year drawdown than hold (12 with no timing edge, 17-24 with at least half of it); that is the robust part.
  - **Monthly:** about half the months are losing months, in every scenario.

### Gaps
- The bands use 11-46 months per bin. The extreme bins (≤ −20%: n = 11) are thin, and their p5-p95 is barely estimable. Coverage must be re-measured forward (H1).
- The fidelity and cost thresholds (0.5 pt, 3 bp) come from earlier roadmap targets. They have not been measured on the live account here, which is private and was not opened.
- No literature was found on scorecards for retail trading bots that separate execution quality from outcome. The design is mine [?] and rests on the benchmark-relative logic above.

---

## Q5. Sensitivity to regime (bull/bear years) and to the contaminated last year

### Takeaway
- **Regime dominates everything.**
  - Resampling only bear years (2014, 2018, 2022, 2025, HO; BTC −54%/yr): V7ns has a 1-year median of **−15%** (it beats hold in 96% of paths), and V7+short **+8%**. With no deposits, V7ns touches the cliff in 28% of 1-year paths, against 9% with the short.
  - Resampling only bull years: V7ns trails hold (+130% vs +160% median), beating it in 28% of 1-year paths, and the short leg costs a further 12 points.
- **The contaminated HO year was V7's and especially the short's best relative year.** Hold −47.8%, V7ns −4.8%, V7+short +28.4%. Excluding it:
  - lowers the timing contribution from 26.5 to 24.5 points a year (V7ns) and from 37.2 to 33.7 (short);
  - cuts P(beat hold) by 5-6 points in history (3 y: 81.2 → 74.8%) and by at most 1.5 points in the central case;
  - raises BTC's sampled CAGR from 37.7% to 49.3%, so absolute returns *rise*.
  
  The conclusions do not depend on the HO year, but the short leg's case is weaker without it.
- **Block length matters moderately.** From 20 to 365 days, the 3-year V7ns 5th-percentile CAGR goes from −0.6% to −8.9%, the worst-10% drawdown from −62% to −66%, and the no-deposit cliff probability from 16% to 25%.

### Cited Findings
- **Calendar years** (return / max drawdown within the year, %; continuous account) [P, computed, `hist.txt`]:

| Year | BTC | V7ns | V7+short HL |
|---|---|---|---|
| 2014 | −57.5 / −66.0 | −29.8 / −40.9 | −21.5 / −33.9 |
| 2015 | +34.2 / −45.7 | +66.0 / −38.9 | +55.4 / −38.9 |
| 2016 | +124.3 / −29.8 | +73.2 / −26.9 | +73.2 / −26.9 |
| 2017 | +1,332 / −35.1 | +973.8 / −29.9 | +1,004 / −29.9 |
| 2018 | −73.3 / −81.4 | −38.2 / −56.3 | −4.7 / −47.8 |
| 2019 | +93.6 / −48.7 | +78.8 / −48.7 | +78.8 / −48.7 |
| 2020 | +305.1 / −52.8 | +255.5 / −46.9 | +255.5 / −46.9 |
| 2021 | +59.4 / −53.2 | +71.5 / −36.5 | +49.9 / −39.3 |
| 2022 | −64.2 / −67.0 | +13.1 / −22.4 | +34.4 / −22.0 |
| 2023 | +155.7 / −20.1 | +99.0 / −15.2 | +96.8 / −17.3 |
| 2024 | +121.0 / −26.2 | +97.1 / −24.3 | +60.7 / −31.1 |
| 2025 | −6.3 / −32.2 | −5.9 / −25.7 | +13.4 / −20.5 |
| HO 2025-12-09..2026-12-08 | −47.8 / −55.6 | −4.8 / −30.8 | +28.4 / −20.0 |

  - V7ns trailed BTC in 6 of 8 up years (beat it in 2015 and 2021) and beat it in all 4 down calendar years and in the HO year.
  - V7ns had within-year drawdowns of −25% to −56% in 10 of the 13 periods.
- **Regime-restricted bootstraps, 85 USD, no deposits** (V7ns / V7+short / BTC) [P, computed]:

| Sample | Horizon | Median CAGR | P(beat hold) V7ns / short | P(cliff) |
|---|---|---|---|---|
| Bull years only | 1 y | 129.9 / 117.4 / 159.5 | 27.9 / 22.7 | 7.5 / 8.2 / 12.1 |
| Bull years only | 3 y | 141.0 / 129.0 / 169.4 | 16.8 / 10.2 | — |
| Bear years only | 1 y | −15.1 / +8.0 / −54.2 | 95.9 / 96.7 | 27.9 / 9.3 / 84.1 |
| Bear years only | 3 y | −15.3 / +8.1 / −54.5 | 99.9 / 100 | 72.4 / 25.3 / 99.3 |

  Caveat: the masked samples are concatenated, so blocks can run across non-adjacent years.
- **Sample-window sensitivity**, 3 y, V7ns median (5th pct) CAGR, P(beat hold) [P, computed]:

| Window | Median (5th pct) CAGR | P(beat hold) | Sampled BTC CAGR |
|---|---|---|---|
| 2014-2026 | 60.1% (−4.1%) | 81.2% | — |
| Excluding HO | 67.8% (−1.1%) | 74.8% | — |
| 2018-2026 | 41.9% (−10.6%) | 87.2% | 14.7% |
| 2020-2026 | 53.4% (+2.5%) | 83.6% | 31.3% |

- **Block length**, 3 y, V7ns [P, computed]:

| Mean block (days) | Median (5th pct) CAGR | MaxDD p50 / worst 10% | P(cliff), no deposits | P(beat hold) |
|---|---|---|---|---|
| 20 | 62.7% (−0.6%) | −46.2 / −61.7 | 15.7% | 82.2% |
| 60 | 60.1% (−4.1%) | −47.8 / −63.1 | 18.7% | 81.2% |
| 180 | 58.0% (−7.3%) | −48.0 / −65.5 | 22.9% | 79.0% |
| 365 | 58.6% (−8.9%) | −48.3 / −66.2 | 25.4% | 78.2% |

- **Drift sensitivity**, V7ns 5 y median CAGR (and its lead over BTC). This keeps 100% of V7's timing, so it is an upper bound on the lead [P, computed]:

| BTC forward median CAGR | V7ns median | Lead over BTC | P(beat hold) | P(cliff), no deposits |
|---|---|---|---|---|
| 30% | 55.8% | +26 | 90% | 22% |
| 15% | 43.6% | +29 | 94% | 29% |
| 0% | 31.0% | +31 | 97% | 37% |
| −20% | 13.1% | +33 | 99% | 54% |

- **Excluding HO in the central case (H1x):** 5 y V7ns median 25.2% vs 25.4%; P(beat hold) 72.3% vs 72.8%; short 27.5% vs 28.5%; cliff 43.7% vs 42.3%. [P, computed]
- **The prior note on the HO year:** V7's lead in the HO year was +32.6 points, and the short at the four perp venues gave +27.4 to +31.2 points (fresh 85 USD; non-virgin). [P, prior] — [short_leg_small_venue.md §2](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/short_leg_small_venue.md>)

### Inferences
- **V7ns is a regime-shaped bet, not a steady earner.** It loses less in bear years and gives up part of bull years. Its long-run lead comes from compounding that asymmetry (the 36- and 60-month win rates). A 1-2-year forward record mostly reveals which regime happened.
- **The short leg is a bear-year hedge.** It turns V7ns's bear-year median from −15% to +8% and cuts the no-deposit cliff risk in a bear sample from 28% to 9%. It costs about 12 points a year in bull samples.
- **The HO year's contamination matters for the short leg's evidence, not for the targets.** Without it, the central targets barely move. The case for the short rests on 2014, 2018 and 2022 as much as on 2026.
- **The drift-shift scenarios alone are too kind to V7.** Its lead grows as BTC's drift falls, because full timing skill is assumed. That is why the central row combines a drift shift with a timing haircut, and why the no-timing null is shown beside it.

### Gaps
- The bear and bull masks use calendar years by BTC's sign. 2025 (BTC −6.3%) counts as bear. Other labellings (from peak to trough, or by halving cycle) were not tried, and should be fixed in advance if this is extended.
- The bootstrap cannot produce regimes worse than history (for example a −90% multi-year bear or a venue-wide liquidity freeze); `crash_tail_model.md` covers tails beyond the sample.

---

## Candidate hypotheses

All are pre-registrable in `BTC_Bot_Live/research_V0.11/PREREG.md` before any run. None is a trading rule; they test the simulator, the bands and the scorecard. Every run counts as a trial in its family.

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| goal_feasibility-H1 | **Band calibration (forward):** the account's and the twin's monthly TWR fall inside V7ns's conditional p5-p95 band (by BTC-month bin, frozen now from 2014-2026) at the nominal rate | Q4 table; split-sample coverage 71-76% for p10-p90 here; Bailey and López de Prado 2012 (track-record length) | [P] (in-sample bands; split-sample under-coverage) | the twin's monthly TWR from the forward vault (from 2026-12-13); nothing from the owner | no (needs forward months); the split-sample part is done | **Data:** forward months 2026-12 onward, twin and account TWR, BTC month. **Metric:** coverage of the p5-p95 band; misses by side. **Benchmark:** nominal 90%. **Pass:** coverage ≥ 80% over the first 24 forward months (binomial lower bound), with no side holding more than two-thirds of the misses. A fail means the bands are widened by a pre-set rule (bootstrap p2.5-p97.5) and the scorecard's item 3 weight is halved. |
| goal_feasibility-H2 | **Timing-haircut estimate (forward):** V7ns's realised timing contribution (mean r − mean net exposure × mean r_BTC) is ≥ 50% of the in-sample 26.5 pts/yr, i.e. the central scenario is not too optimistic | Q1; McLean and Pontiff 2016 (−26% OOS, −58% post-publication) | [P] (in-sample 26.5 pts/yr; 24.5 without HO) | forward twin data; 36 months or more | no | **Data:** forward twin daily returns and net exposure from 2026-12-13. **Metric:** annualised timing contribution with a stationary-bootstrap 90% CI (L = 60). **Benchmark:** 13.2 pts/yr (h = 50%) and 0 (null). **Pass:** the lower CI bound > 0 after 36 months. Scenario weights are updated by a pre-set rule (the CI's midpoint picks the haircut row 0/26/50/100%). Expected power is low; the result is reported whatever it is. |
| goal_feasibility-H3 | **Simulator calibration (walk-forward PIT):** a stationary bootstrap built only on data up to year Y gives next-year V7ns max drawdown and TWR percentile ranks that are uniform | Politis and Romano 1994; Magdon-Ismail et al. 2004; Q1 | [?] | local data only | yes (historical walk-forward, descriptive) | **Data:** V7ns and BTC daily 2014-2026, expanding windows, Y = 2017..2025 plus HO (10 ranks). **Metric:** PIT ranks of the realised 1-year TWR and MaxDD in each year's simulated distribution; KS test against uniform. **Benchmark:** a uniform distribution. **Pass:** KS p > 0.10 for both and no more than 1 of 10 ranks outside p5-p95. Power is very low with 10 points, so a fail is informative and a pass is not. |
| goal_feasibility-H4 | **Scorecard achievability:** a well-run account scores ≥ 8 on the proposed 10-point profit score in ≥ 10 of 12 months, and the score is not correlated with BTC's monthly return (so it measures execution, not regime) | Q4; roadmap M1/M4/M11 | [?] | the owner's private records (twin, fills, deposits); computed privately, never in the public repo | yes (privately, on past months of the live account) | **Data:** the live account's past months (private) plus the twin. **Metric:** monthly score; Spearman correlation of the score with BTC's month return. **Benchmark:** a target of 8. **Pass:** ≥ 10 of 12 months at ≥ 8, \|ρ\| < 0.3. If the correlation is high, item 4's weight is lowered by the pre-set rule. |
| goal_feasibility-H5 | **The short leg's risk value (not return):** at 85 USD with no deposits, adding the short leg lowers the central-scenario 3-year cliff probability by ≥ 3 points and the worst-10% 3-year MaxDD by ≥ 2 points, on fixed seeds, after transfer and operations costs from `short_leg_small_venue.md` §4 are added | Q2, Q5; short_leg_small_venue §2-4 | [P] (−5.4 pts cliff, −3.0 pts MaxDD before ops costs) | venue ops-cost estimates (sibling); nothing from the owner | yes (simulation) | **Data:** `series.pkl` plus a per-episode fixed cost (transfer fees per open/close episode) frozen from the sibling's table. **Metric:** Δ P(cliff, 3 y) and Δ worst-10% MaxDD vs V7ns. **Benchmark:** V7ns. **Pass:** both thresholds met in H1 and H1x (excluding HO). A pass supports R4 as a risk tool only. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| goal_feasibility-R1 | **Replace return targets with an honest range.** On the objective page, show the four rows (history, moderate, central, pessimistic) for 1/3/5 years: median and 5th-percentile TWR, the worst-10% drawdown, P(beat hold) and P(cliff). Plan on the central row: about 20-25%/yr for V7ns, −37% median 1-year drawdown, about 67% chance of beating hold over 3 years, about half the months losing. Recompute on each release. | objective / reporting | Accept the central row as the planning basis, and state a drawdown tolerance (for example "worst 10% over 3 years"). |
| goal_feasibility-R2 | **Define "8/10 in profit" as the 10-point monthly profit score** (fidelity 4, cost 1, band consistency 2, risk envelope 2, capital 1), with the green/amber/red thresholds of Q4. Compute it from records, privately. Show outcome fans and the 36-month relative check beside it, ungraded. Retire any "profitable months" target. | scorecard / goal rating | Approve the definition and thresholds (0.5 pt fidelity, 3 bp cost, central-scenario drawdown quantiles, 78 USD capital line). |
| goal_feasibility-R3 | **Deposits first.** A standing monthly deposit of 25 USD or more, or a one-off top-up to about 250 USD, is the most effective action available. It cuts the no-deposit 3-5-year cliff risk (central 38-42%) to about 1% (deposits) or 2-4% (a 250 USD top-up), reaches 250 USD in about 6-7 months and 1,000 USD in about 20-28 months, and multiplies the 5-year median about 12× (central). Record deposits as flows; invest them at once at the target (sibling rule). | capital | A decision on amount and regularity, and money. Keep the plan private (not in the repo). Pre-commit it so it is not stopped after losses. |
| goal_feasibility-R4 | **Treat the short leg as a modest hedge, not a growth engine.** It adds about +3 pts/yr median (central; +10 in history), lowers the cliff and drawdown tails by 3-5 points, and pays mainly in bear years. Add it only after the sibling's venue and operations plan, and only as a pre-registered shadow first (H5 for the risk case). | instruments / risk | Eligibility for, and onboarding at, a perp venue; consent for a second venue; acceptance of two-venue operations. |
| goal_feasibility-R5 | **Put venue risk on the objective page.** The 5-year P(venue failure) is 4.7-21.8% across the planning range. It adds about 2.5-3.5 points (planning centre) to about 18 points (pessimistic edge) to the 5-year loss probability. Plan the second venue for when deposits bring the account near 1,000 USD, which happens in about 2 years with 25 USD/month. | risk / custody | Choose a backup venue in time; run the yearly withdrawal drill (sibling R4). |
| goal_feasibility-R6 | **Calibrate forward, not backward.** Freeze the bands and scenario rows now. Every 12 forward months, run H1 (coverage) and update the haircut row with H2, by pre-set rules only. Never re-pick the scenario from the last year's result. | research hygiene / monitoring | None (automatic); review the yearly calibration note. |
