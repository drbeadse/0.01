# research_V0.12 design: power. Why V0.11 could not detect money effects, and how PREREG-2 should test so that it can

Design input for PREREG-2 (research V0.12). Written 2026-12-22.

- **Written after the V0.11 results were seen.** It was written after `research_V0.11/RESULTS.md` (assembled 2026-12-22) and the batch files under `research_V0.11/out/` had been read. PREREG-2 must say the same in its header: it was designed after V0.11's results, so its choices of endpoints, arms and bars are informed by them. This note is not a pre-registration and fixes no bar by itself.
- **No market outcome was read for this note.** Every new number comes from one of two sources. (a) Synthetic worlds built from round numbers fixed before the script ran and fitted to nothing: `design/power_md_sims.py`, output in `design/power_md_sims.json`, sections A-H. (b) Arithmetic on numbers already printed in V0.11 files, each cited by file and section. No return series, price or vault day was opened.
- **Trial accounting.** These are outcome-free design computations. They choose a design, not an arm, and they register nothing. PREREG-2 must count every arm that re-tests a V0.11 hypothesis as a new trial in the same register, with the semantics of `research_V0.11/out/trials.jsonl` and `app/trials.py` (section 8).
- **Citation shorthand.**
  - "RESULTS §x" means `research_V0.11/RESULTS.md` section x.
  - "PREREG §x" means `research_V0.11/PREREG.md` section x.
  - Batch files are named in full, for example `out/L/RESULTS_L.md`, "Power table (L.11)".
  - "sim X" means section X of `power_md_sims.json`.
- **Units.** "pts/yr" means percentage points a year. IR is the annualized information ratio of a daily difference: its mean divided by its SD, times √365.

---

## 0. Summary

1. **V0.11's money tests asked for effects 7 to 40 times larger than the effects that matter.** A rule that changes BTC exposure has a daily tracking difference against V7ns with SD 0.49% to 0.94%, which is 9.4 to 18.0 pts/yr. That is the measured range from a one-day-delay placebo up to v7z.
   - The effects that matter for the goal are +1 to +3 pts/yr, or a 15% CVaR cut at a cost under the fixed-fraction line. That is an IR of 0.05 to 0.3.
   - Under V0.11's rule (t ≥ 3.8 in S1 **and** in S2), the 80%-power MDE is an IR of 2.34: 22 to 42 pts/yr.
   - A single pooled one-sided test has an MDE of IR 0.72: 6.8 to 12.9 pts/yr.
   - Neither design reaches +2 pts/yr. That needs 137 to 499 years of data even with the best single test (sim A).
2. **The risk rule had a structural power ceiling of about 0.53 to 0.64.** Every risk arm also needed a point estimate of "CAGR ≥ benchmark − 1 point". That estimate has an SE of 5 to 13 pts/yr. So the rule could pass at most about as often as a coin lands heads (sim A).
   - This is why L.11's money power curves flatten near 0.6 even at 5× the effect of interest (`out/power.csv`, mde_grid).
   - It is also why D5b's risk rule tops out at 0.593 (RESULTS §1.5).
3. **The risk endpoint measured the wrong thing.**
   - A ΔCVaR test against V7ns rewards plain deleveraging. B4.1-A cut S2 CVaR with t 8.75, and B3.4-dd_stop cut it with t up to 9.83.
   - Those arms then pass or fail on the window's drift: B4.1-A lost 5.3 CAGR points in S2 (RESULTS §2.4, §2.5).
   - In a synthetic world, a V0.11-type rule passes a vol overlay with **no** timing skill 31% to 56% of the time. Its pass rate moves only from 0.40 to 0.57 when +3 pts/yr of real skill is added (sim C).
4. **Fix the estimand first.**
   - Compare each money arm, on one endpoint, with a **matched twin**: the twin scaled to the arm's mean exposure or pre-registered risk.
   - Test one-sided on the mean daily difference.
   - This cuts the noise SD by about 25% (about 44% fewer days), removes the ceiling and the dependence on drift, and has about nominal size (sim C).
   - Its MDE is still about 10 to 11 pts/yr over S1+S2. That is honest, and it is still far above +1 pt.
5. **Most of the other levers give less than hoped. Each is quantified in section 4.**

   | lever | measured gain |
   |---|---|
   | pooling S1+S2 with a sign kill | 3× fewer years with the 3.8 bar kept; 10.6× fewer with a one-sided 5% test |
   | one-sided tests | 21% fewer days |
   | 3 arms instead of 16 | 17% lower MDE |
   | vol-scaled statistic (D6.1 a) | 21% to 25% fewer days, for exposure-scaling families only |
   | beta adjustment | at most 11% fewer days, and worse in the V7 world |
   | **minute data for daily risk endpoints** | **about 0**: 0.98× to 1.05× the information |
   | cross-asset replication, 6 crypto assets | about 2 independent replicates |
   | cross-asset replication, 6 low-correlation assets | about 5.7 independent replicates |
   | pooling 9 time frames | about 3 independent frames for counter-move statistics |

6. **Minute data does not help daily risk tests, because volatility regimes are what limit them.**
   - Realized semivariance removes about 80% of the day-to-day variance of a risk difference but almost none of its long-run variance.
   - S2's 1,438 days carry about 340 to 450 independent days of information, and only 70 to 120 for the persistent part (sim D).
   - Minute data does help intraday mechanisms, fills and forecasting.
7. **Money families cannot be confirmed in the forward vault on realistic effects.**

   | | 6 months | 12 months | 24 months |
   |---|---|---|---|
   | promotion | impossible: the calendar floor is day 196 | MDE80 IR 3.5, i.e. 33 to 64 pts/yr | MDE80 IR 1.84 to 2.35 by α share, i.e. 17 to 42 pts/yr |

   The vault's real job for money families is **harm**. The return harm bound stops a family losing at IR −2 within 12 months with probability 0.68 (sim F).
8. **Forecast and event-level families can reach L3.**
   - A volatility add-on with a 3% QLIKE gain has an IR of about 1.85, giving about 0.80 forward power in 24 months.
   - Counter-move events at frames of 4 hours or less have an S1+S2 MDE80 of 0.1 to 5.7 bp per event, at or below the 4 bp round-trip spread (sim H).
   - This is where PREREG-2 can get real evidence. Money effects then follow by arithmetic (edge × events × size − cost).
9. **Realistic top rungs by family.**

   | family | top rung |
   |---|---|
   | F-VOL add-ons, F-EXEC fills, event mechanisms | L3 |
   | F-DIST bands | L3 only for large gains |
   | F-RISK, F-SLEEVE (account level), F-SHORT, F-MULTI, F-FALLBACK | L2 (mechanism plus replication), then L3 as a harm-monitored shadow, then L4 as a ramp sized by a harm budget; never "confirmed" |

10. **Recommendations: section 9, R1-R14.** The core ones:
    - an explicit screen/confirm split (R1);
    - one matched endpoint per money family (R2);
    - effects of interest set from the goal, with a power gate before any run (R3);
    - mechanism-level estimands (R4);
    - at most 3 arms per family and at most 4 promotable vault records (R9, R10);
    - an L4 ramp sized by a harm budget, which at 85 USD is blocked by the minimum order until the account is about 220-400 USD (R11).

---

## 1. Inputs taken from V0.11 (all printed numbers)

| quantity | value | source |
|---|---|---|
| Statistical arms; labelled descriptive-shadow | 124; 91 (82 by power < 50% at δ\*, 9 a priori), **every money arm** | RESULTS §5 intro; `out/L/RESULTS_L.md` Verdict and "Power table (L.11)" |
| Money-arm power at δ\* | B4.1-A 0.380 (the highest); B3.1 0.305; B6.2 0.280; B4.2-e/off 0.220/0.230; B10.2 0.185; B4.1-B/C 0.155; B3.2-M0 0.095; B10.3 0.040; B4.3 0.035; B3.3, B3.4, B4.4 0.000 | `out/L/RESULTS_L.md`, Power table (L.11) |
| Money-arm power at 1.5-5 × δ\* | flattens at about 0.5-0.73 (B4.1-A 0.733 at 1.5×, 0.583 at 5×; B3.1 0.65 at 2×); **MDE80 not reached for any money arm** | `out/power.csv`, columns mde_grid and mde80 |
| What binds in L.11's money worlds | t ≥ 3.8 on ΔCVaR in S2 met "about 40% of the time" at a 15% CVaR cut; the other conditions cut further; with the tracking noise at half, 3 arms reach 50%; with none, 4 | `out/L/RESULTS_L.md`, Verdict, "What the power table says" |
| Daily SD of candidate − V7ns (85 USD, cex0, S1+S2) | v7z 0.00940; v7q 0.00717; V7 0.00633 (PW block 42.3 / 41.9 / 10.0; zero-day share 0.697 / 0.685 / 0.569) | `out/D5/RESULTS_D5.md`, "Inputs" |
| Placebo pair (V7ns vs itself, exposure changes delayed one day with p = 1/2) | SD 0.00493 a day; VR(28) of the A/A placebo 1.235 | `out/D6/RESULTS_D6.md` D6.1 "World placebo"; `out/D5/RESULTS_D5.md` "Inputs" |
| Annualized tracking SD (×√365) | v7z 18.0, v7q 13.7, V7 12.1, placebo 9.4, (V7 − V7ns)/2 (the F-SHORT template) 6.0 pts/yr | arithmetic on the two rows above (sim A) |
| V7ns 85 USD cex0 | S1+S2: CAGR 71.05%, MaxDD −65.51%, CVaR 5% −6.57% a day, vol 53.35%; S2: 43.10%, −25.73%, −4.31% | `out/L/benchmarks.json`; `out/L/RESULTS_L.md` L.5 |
| Hold | CAGR 49.32%, MaxDD −83.39%, Sharpe 0.93 (implied annual vol ≈ 68%, daily 3.55%: arithmetic, sim H) | `out/L/RESULTS_L.md` L.5 |
| Fixed-fraction line (D7.3) | cap 1 / 0.75 / 0.5 of V7ns: log drift 53.9 / 43.1 / 30.5% a year; P(drawdown ≥ 50% within 3 y) 34.2 / 9.4 / 0.5% | `out/D7/RESULTS_D7.md` D7.3 |
| Small-account friction | TWR gap 85 vs 10,000 USD: mean −0.88, p10 −2.23 pts/yr | `out/D7/RESULTS_D7.md` D7.4 |
| Minimum order | CEX.IO max(10 USD, 0.00026 BTC × price): about 27% of an 85 USD account at today's price | PREREG §2.6 |
| Gate stack (D6.4) | FDR 0.000, FWER 0.000 (Holm); power 0.000 at IR 0.5 and 0.089 at IR 1.0 | RESULTS §1.1 |
| DSR N of the money families | F-RISK 77, F-SLEEVE 37, F-FALLBACK 68, F-MULTI 3 | RESULTS §1.6 |
| Forward machinery (D5, D5b) | LD-OBF, 26 looks, known variance: power at IR 1/2/3 0.389/0.863/0.993. Risk rule (2.10 a) max power 0.593 up to IR 4, MDE80 not reached, so a family "would need an in-sample IR on d_t above about 8". Return rule MDE80 IR 2.04-2.56 (synthetic), not reached in bs_v7z and bs_v7q | `out/D5/RESULTS_D5.md` "Inputs" and "Operating characteristics"; RESULTS §1.5 |
| D6.1 variance reduction | (a) vol-scaled: equal-false-pass median days 420 vs 532-560 for raw in the v7z and v7q worlds (ratio 0.75-0.79), 448 vs 448 and 476 vs 476 in V7 (ratio 1.00). (b) beta-adjusted: ratios 0.89-0.95 in v7z and v7q, 1.12 in V7. Slopes of x on R: −0.109, −0.084, −0.067 | `out/D6/RESULTS_D6.md` D6.1 |
| Core claim | V7ns vs hold dSharpe 0.344, Ledoit-Wolf t 2.75; SPA over 41 cores p 0.207 | RESULTS §2.5 (B4 verdict); RESULTS §4 |
| Proving V7ns better than a free trend ensemble | "11 to 46 years of live record" | charter `00_charter.md` §3 |
| Planning row of the goal | V7ns central median CAGR 20.1 / 24.2 / 25.4% at 1/3/5 y; median MaxDD −37 / −55 / −63%; short leg +2.4 to +3.3 pts central, +9 to +10 in history; P(beat hold, 3 y) central 67% | `goal_feasibility.md` Q1, Q2, R4 |

---

## 2. Why V0.11 could not detect money effects (diagnosis, with numbers)

### 2.1 The scale problem: realistic effects have an IR of 0.05 to 0.3

A rule that changes the core's exposure produces a daily difference x_t = Δe_t × r_t + (cost differences). Its noise is the BTC return on the days the exposures differ. The placebo shows the floor: merely delaying half the exposure changes by one day gives 9.4 pts/yr of tracking SD (section 1). Years of data needed for 80% power, iid normal approximation (an optimistic one; see 2.2), from sim A:

| tracking SD (pts/yr) | +1 pt/yr | +2 | +3 | +5 | +10 | the same at +2 with t ≥ 3.8 |
|---|---|---|---|---|---|---|
| 6.0 (short variant vs the unscaled short) | 226 | 57 | 25 | 9.0 | 2.3 | 197 |
| 9.4 (placebo floor) | 549 | 137 | 61 | 22 | 5.5 | 478 |
| 12.1 (V7 − V7ns) | 904 | 226 | 101 | 36 | 9.0 | 788 |
| 13.7 (v7q − V7ns) | 1,160 | 290 | 129 | 46 | 11.6 | 1,011 |
| 18.0 (v7z − V7ns) | 1,994 | 499 | 222 | 80 | 20 | 1,737 |

S1+S2 holds 11.9 years. No exposure-changing rule can show +1 to +3 pts/yr on the history this program has. Even the core's own claim against hold, the largest effect in the program, reaches only LW t 2.75 over S1+S2 (RESULTS §2.5). The charter already records that proving V7ns better than a free trend ensemble needs 11 to 46 years of live record (`00_charter.md` §3).

### 2.2 The stacked bars multiplied the requirement

80%-power MDE of a mean daily difference (sim A, iid normal; fixed-b and dependence make every row worse, by a factor of about √1.235 = 1.11 for the placebo's VR(28)):

| design | MDE80 (IR) | pts/yr at SD 9.4 / 12.1 / 18.0 |
|---|---|---|
| V0.11: t ≥ 3.8 in S1 **and** in S2 | 2.34 | 22.1 / 28.3 / 42.1 |
| the same with DSR ≥ 0.95 in S2 (t-equivalent ≈ 4.1 at N 77, section 2.6) | 2.49 | 23.5 / 30.1 / 44.7 |
| pooled S1+S2, t ≥ 3.8 | 1.34 | 12.6 / 16.2 / 24.1 |
| S2 only, one-sided 5% (the span common to the money families, PREREG §2.8) | 1.25 | 11.8 / 15.1 / 22.5 |
| pooled S1+S2, two-sided 5% | 0.81 | 7.6 / 9.8 / 14.6 |
| **pooled S1+S2, one-sided 5%, one arm** | **0.72** | **6.8 / 8.7 / 12.9** |
| the same, Holm over 3 / 6 arms | 0.86 / 0.94 | 8.1 / 10.4 / 15.4 and 8.8 / 11.3 / 16.8 |

The V0.11 bars needed (2.34 / 0.72)² = 10.6 times more data than a single pooled one-sided test. SPA, PBO, the S3 sign, both fee levels and the MaxDD bars all cut power further (`out/power.csv`). V0.11's own published-series bootstrap worlds are worse than these iid rows: the return rule's MDE80 is "not reached" up to IR 4 in bs_v7z and bs_v7q (RESULTS §1.5).

### 2.3 The intersection ceiling of the risk rule

Every F-RISK, F-SLEEVE, F-SHORT and F-MULTI pass, and the vault's risk rule (2.10 (a) (ii)), also needed the **point estimate** of the annualized return difference to be ≥ −1 point (PREREG §2.5, §2.10). PREREG §2.10 had already rejected the confidence-bound form of this margin as unpassable. The point-estimate form instead has a ceiling: P(estimate ≥ −1 pt) = Φ((μ + 1) / SE), whatever the risk effect. From sim A:

| tracking SD, window | true return difference 0 | −1 | −1.4 | −2.8 | −5.3 |
|---|---|---|---|---|---|
| 18.0, S2 (3.94 y) | 0.544 | 0.500 | 0.482 | 0.421 | 0.317 |
| 18.0, S1+S2 | 0.576 | 0.500 | 0.469 | 0.365 | 0.204 |
| 18.0, vault box 730 d | 0.531 | 0.500 | 0.487 | 0.444 | 0.367 |
| 9.4, S1+S2 | 0.643 | 0.500 | 0.442 | 0.254 | 0.057 |

This is the plateau near 0.6 in L.11's money power curves (`out/power.csv`) and the 0.593 maximum of the vault's risk rule (RESULTS §1.5). At the margin itself, a point-estimate non-inferiority condition passes 50% of the time: it controls neither size nor power.

### 2.4 The estimand rewarded deleveraging and then judged the window's drift

ΔCVaR against V7ns is easy to show for any arm that holds less BTC:
- B4.1-A: S2 ΔCVaR 0.583 pts, t 8.75 (RESULTS §2.5);
- B3.4-dd_stop on the ladder: CVaR cut 97.5%, t 9.56 (RESULTS §2.4);
- B3.1-G1-M0 in S1: t 3.25 (RESULTS §2.4).

The verdict then rests on the return condition, and that is mostly the drift of the window times the exposure removed. B4.1-A gave up 5.3 CAGR points in S2 (38.4 vs 43.7), close to what deleveraging alone costs when V7ns earns 43.7%.

Sim C makes the point in a synthetic world. A vol-target overlay sits on a trend core: λ_t = min(1, 0.9 σ̄ / σ̂_t). It has **no timing skill** beyond its volatility arithmetic. It cuts CVaR by 19.9% (median t 4.4, S2 length). Against that world:
- the V0.11-type rule (ΔCVaR one-sided plus a return point estimate ≥ −1 pt) passes it **40% of the time over S2 and 31% over S1+S2 in a high-drift world, 48-56% in a low-drift world**;
- planting +3 pts/yr of genuine timing skill moves the pass rate only to 0.57 (S2) and 0.54 (S1+S2).

So the rule mostly reports where the window's drift fell, not whether the overlay adds anything.

### 2.5 The effective sample of a risk endpoint is the number of volatility regimes

In sim D (S2 length, 288 five-minute returns a day, stochastic volatility with persistence 0.97), the long-run variance of a daily downside-risk differential is 3.2 to 4.2 times its marginal variance. 1,438 days therefore carry the information of only **340 to 450 independent days**. The persistent part alone (realized semivariance, from which minute data has removed the sampling noise) is worth 70 to 120. MaxDD is worse still: PREREG §2.8 calls it descriptive everywhere because there are only a handful of drawdown cycles. Risk claims are about rare regimes, and 12 years contain few.

### 2.6 DSR and the 3.8 hurdle at L1

The t-equivalent of DSR ≥ 0.95 at n = 1,438 days, with var_sr at its floor 1/n (sim B, `lib_stats.dsr` through the trials snapshot):

| N | 3 | 37 | 68 | 77 | 100 | 150 | 300 |
|---|---|---|---|---|---|---|---|
| t (skew 0, kurtosis 3) | 2.50 | 3.81 | 4.04 | 4.09 | 4.18 | 4.32 | 4.55 |
| t (skew 2, kurtosis 20) | 2.41 | 3.68 | 3.90 | 3.95 | 4.04 | 4.18 | 4.40 |

At F-RISK's N of 77, DSR is a t ≥ 4.1 hurdle, stacked on the 3.8 hurdle and applied in each window.

These bars bought no measured protection. D6.4 measured the gate stack's FDR at 0.000 and its power at IR 1.0 at 0.089 (RESULTS §1.1). The stack was conservative, not leaky, so the bars removed power without a measured false-discovery benefit at this program's scale.

### 2.7 What else lowered the money labels

The money power worlds added a published tracking-noise template independently of the tail-scaled arm (`research_V0.11/lib_power.py` docstring; D-L14). For deleveraging overlays this overstates the noise of ΔCVaR: the real arms had t 4 to 9 on it (2.4). It understates the noise of the return side. L.11 itself shows the dependence: 3 or 4 money arms reach 50% with the noise halved or removed (`out/L/RESULTS_L.md`). PREREG-2's power worlds should generate the difference from the arm's own exposure difference (R13).

Per family, under the V0.11 design (from L.11 and the sections above):

| family | V0.11 δ\* | power at δ\* (L.11) | V0.11 MDE80 | what binds |
|---|---|---|---|---|
| F-RISK | CVaR 15% lower at equal mean | 0.035-0.380 | not reached up to 5 × δ\* | return point condition (2.3); in reality drift × exposure removed (2.4); DSR N 77 |
| F-SLEEVE | 15% (B3.4: 30%) | 0.000-0.305 | not reached | sleeve P&L zero on about 89% of days (crash-buy); P&L margin narrower than its SE; all cells at both fees in both windows (`out/L/RESULTS_L.md`, B3.4 in its own world) |
| F-SHORT | 15% | 0.280 | not reached | F-SHORT tracking SD 6-12 pts/yr; S1 (2020-21) short lost (RESULTS §2.7) |
| F-MULTI | 15% | 0.040-0.185 | not reached | tracking SD ≥ 12 pts/yr; SPA gate |
| F-FALLBACK | +2.0 pts/yr (75% of the 2.7-pt C9b gap) | 0.000 (1.000 with zero noise) | IR 2.34-2.49, i.e. 42-45 pts/yr at the gate's tracking SD | t ≥ 3.8 in both windows plus DSR N 68 |

---

## 3. Effects that matter for the goal, in CAGR, MaxDD and CVaR terms on a small account

### 3.1 The fixed-fraction line is the reference every risk rule must beat

Holding a constant share c of V7ns (cash at 0%) moves risk and return along a line. Log growth is g(c) = cμ − c²s²/2, with s = 53.4% and μ from D7.3 (history) or from the central planning row (V7ns CAGR 22%, `goal_feasibility.md` Q1). Arithmetic in sim H:

| cap c | history: CAGR (cost vs cap 1) | central: CAGR (cost vs cap 1) | P(DD ≥ 50% within 3 y), D7.3 bootstrap |
|---|---|---|---|
| 1.0 | 71.4% | 22.0% | 34.2% |
| 0.85 | 61.0% (−10.4) | 20.6% (−1.4) | (not printed) |
| 0.75 | 53.9% (−17.6) | 19.2% (−2.8) | 9.4% |
| 0.5 | 35.7% (−35.7) | 14.5% (−7.5) | 0.5% |

A 15% exposure cut gives roughly a 15% CVaR cut and drawdowns about 6 points shallower in the central row (median 3-year MaxDD about −55% → about −49%, by scaling log drawdowns). It costs 1.4 CAGR points in the central row and 10.4 in history. An overlay is worth having only if it beats this line. Example: the same risk cut for at most 0.4 to 0.5 points instead of 1.4, i.e. **+1 pt/yr at matched risk** (central).

### 3.2 Goal-derived effects of interest (δ\*) and their honest power

| family and δ\* (source of δ\*) | IR | power, best single test on S1+S2 (pooled, one-sided 5%) | power, V0.11 two-window 3.8 rule | years for 80% |
|---|---|---|---|---|
| F-RISK overlay, +1 pt/yr at matched risk (3.1; noise SD 12.6 from sim C) | 0.079 | 0.085 | 0.000 | 982 |
| F-RISK overlay, +1.5 pt/yr at matched risk | 0.119 | 0.109 | 0.000 | 436 |
| F-FALLBACK, +2.0 pts/yr (V0.11's δ\*) | 0.111 | 0.104 | 0.000 | 498 |
| F-SHORT short vs none, +2.4 pts/yr (central lower end) | 0.198 | 0.169 | 0.000 | 157 |
| F-SHORT short vs none, +9 pts/yr (history row) | 0.744 | 0.823 | 0.0005 | 11 |
| F-SHORT variant vs unscaled short, +1 pt/yr | 0.165 | 0.142 | 0.000 | 226 |
| F-MULTI, +2 pts/yr at matched risk | 0.165 | 0.142 | 0.000 | 226 |
| any timing variant at the placebo floor, +2 pts/yr | 0.212 | 0.181 | 0.000 | 137 |

From sim H. In-sample, no money family is testable at an effect that matters, under any design. The short leg's history-sized effect is the one exception, and it is not available on CEX.IO spot (charter §3).

### 3.3 What these numbers are worth on the account

- **At 85 USD, +1 pt/yr is 0.85 USD a year.** The minimum order is about 27% of the account (PREREG §2.6). An overlay that moves exposure by 15% cannot be executed faithfully: it rounds to 0 or one minimum order.
  - D7.4 measured the small-account friction at −0.88 pts/yr on average, p10 −2.23 (`out/D7/RESULTS_D7.md`). That is comparable to the effects being sought.
- **Deposits move the account far more than any money arm.**
  - At 25 USD a month the account reaches about 250 USD in 6-7 months and about 1,000 USD in 20-28 months.
  - Deposits multiply the 5-year median by about 12× (`goal_feasibility.md` R3).
  - At 250 USD the minimum order is about 9% of the account; at 1,000 USD about 2.3%.
- **CVaR terms.** 15% of V7ns's daily CVaR is 0.99 points over S1+S2 and 0.65 in S2 (section 1). B4.1-A's 0.583 points in S2 was 13.5%: a cut of that size is easy to show (t 8.75). What cannot be shown is that it was cheaper than the fixed-fraction line.

---

## 4. Designs that raise power honestly

| lever | what it changes | measured gain | evidence | verdict for PREREG-2 |
|---|---|---|---|---|
| pool S1+S2, keep the per-window sign as a kill (and S3 kill-only) | one test instead of the product of two | MDE 2.34 → 1.34 IR with the 3.8 bar kept (3.0× fewer years); → 0.72 with one-sided 5% (10.6×) | sim A | adopt (R1) |
| drop the 3.8 hurdle and DSR as L1 pass bars; keep Holm within the family | z 3.8 (4.1 with DSR) → 1.645-2.13 | MDE factor 1.87 (3.5× fewer days) at one arm | sim A, B; D6.4 FDR 0.000 (RESULTS §1.1) | adopt **for a screen only** (R1); print DSR descriptively |
| one endpoint against a matched twin | removes the intersection ceiling and the drift dependence; correct estimand | noise SD −25% (days × 0.54-0.60); size about nominal | sim C | adopt for every money family (R2) |
| paired on a common decision path | noise comes only from days on which the arm and twin differ | already used by V0.11 (d_t is paired); sparse designs gain by construction (F-FALLBACK differs from C9b on 119 of 1,438 S2 days, RESULTS §2.5 item 3; the hvgate ladders differ only while the gate is closed, `app/hvgate.py`) | 4.3 | keep; state the differing-day count in each power statement |
| common random numbers | same draws for arm and twin in every simulated part, and across the δ grid of a power curve | none against market noise (the market path is already shared); removes simulation noise from fills, rounding and bootstraps, and from power comparisons between designs | 4.4 | adopt everywhere (R14) |
| vol-scaled statistic, D6.1 (a) | GLS weighting by 1/σ̂ | 21-25% fewer days in the v7z and v7q worlds; 0% in V7 | `out/D6/RESULTS_D6.md` D6.1 | adopt for exposure-scaling families only, as a counted re-test with its estimand stated (R5) |
| beta adjustment, D6.1 (b) | linear control variate in the BTC return | 5-11% in v7z and v7q; −12% in V7 | same | drop |
| minute data for daily risk quantities | realized semivariance instead of the squared daily return | **0.98-1.05×** sample size | sim D | do not rely on it for daily risk endpoints (R6) |
| cross-asset replication | more independent paths | n_eff of 6 assets: 2.0 (crypto-like correlation), 3.5 (mid), 5.7 (low) | sim G | L2 with a price-only core (R7) |
| cross-venue replication of BTC | another BTC price series | n_eff ≈ 1 for market effects (the venues share the BTC path) | arithmetic | only for venue-specific execution effects (R7) |
| hierarchical pooling across frames | one pooled test instead of K | ≈ 3 independent frames out of 9 (counter-moves), 7 (lag-1); max-t critical value 2.33 vs Bonferroni 2.54 | sim E | adopt, mainly as multiplicity control (R8) |
| fewer arms per family | smaller Holm penalty | MDE factor (vs 1 arm): 3 arms 1.19; 6: 1.30; 16: 1.44; 33: 1.53 | sim A | ≤ 3 arms per money family (R9) |
| one-sided where the direction is fixed in advance | z 1.96 → 1.645 | MDE × 0.888, days × 0.79 | sim A | adopt (R9) |
| δ\* from the goal, with a power gate before the run | stops spending trials on tests that cannot pass | counted trials saved; honest labels | 3.2 | adopt (R3) |
| blinded variance re-estimation in the vault | re-labels a family early if its σ_d was planned wrong | no α cost if only the mean of d² is read | 5.4 | adopt (R10) |

### 4.1 Screen and confirmation as two stages

V0.11 put confirmation-grade bars (3.8, DSR, PBO, two windows, both fees, S3) on stale in-sample data. Those data cannot confirm anything anyway: S1 and S2 are not fresh (PREREG §2.3), and only L3 and L4 confirm (PREREG §2.4).

PREREG-2 should make L1 a **screen**. A screen pass only creates a shadow or a vault record, which costs no money. Its error rate is allowed to be higher, and PREREG-2's batch L prints it with a D6.4-type calibration. The confirmatory error control moves to L3, on fresh data, where α is split across the few records that enter.

This is honest only if three things hold:
- the screen's pass creates nothing that touches money or a live value (PREREG §2.12 already says so);
- every screen arm is counted (section 8);
- the number of records that enter the vault is capped, so α/m stays usable (R10).

### 4.2 The matched-twin endpoint

**Definition.** For an arm a with exposure path λ_t e_t (e_t the twin's exposure), the matched twin is f\* × twin. f\* is fixed by a pre-registered rule:
- **exposure-matched**: f\* = Σ λ_t e_t / Σ e_t over the window, from exposures only; or
- **risk-matched**: f\* scales the twin to the arm's pre-registered risk measure, for example its ex-ante σ̂.

The primary statistic is the one-sided fixed-b t of the mean of x_t = r_a,t − f\* r_twin,t. Risk metrics (CVaR, MaxDD) are printed beside it as descriptive. The estimand is "does the arm earn more than a constant-exposure twin carrying the same average exposure or risk". That is "above the fixed-fraction line", which B4.1 tried to read through its Calmar condition.

Results in sim C: synthetic SV world, trend core with mean exposure 0.50-0.58, vol-target overlay with mean λ 0.87-0.88 on long days. 1,000 worlds (400 at S1+S2 length). The same worlds are reused across the planted δ, which is common random numbers.

| window, world | tracking SD: arm − twin / arm − matched twin (pts/yr) | power at planted +0 / +2 / +3 / +5 / +10 / +15 / +20 pts/yr: V0.11-type rule | the same: matched, one-sided |
|---|---|---|---|
| S2 (1,438 d), high drift | 15.1 / 11.3 | 0.40 / 0.51 / 0.57 / 0.66 / 0.81 / 0.90 / 0.95 | 0.10 / 0.19 / 0.24 / 0.34 / 0.58 / 0.76 / 0.85 |
| S1+S2 (4,360 d), high drift | 16.2 / 12.6 | 0.31 / 0.48 / 0.54 / 0.71 / 0.92 / 0.99 / 1.00 | 0.09 / 0.19 / 0.26 / 0.43 / 0.77 / 0.92 / 0.99 |
| S1+S2, low drift | 15.5 / 11.6 | 0.48 / 0.63 / 0.70 / 0.83 / 0.94 / 0.99 / 1.00 | 0.06 / 0.20 / 0.27 / 0.46 / 0.80 / 0.93 / 0.97 |
| 730 d (one forward box, one final look), high drift | 13.5 / 9.9 | 0.47 / 0.55 / 0.58 / 0.65 / 0.78 / 0.86 / 0.89 | 0.08 / 0.16 / 0.23 / 0.34 / 0.55 / 0.68 / 0.77 |

**Reading.**
- The V0.11-type rule's "power" is mostly the chance that a noisy return estimate lands above −1 point. It passes the zero-skill overlay 31-56% of the time. Over S2 it discriminates +3 from 0 by only 0.17.
- The matched test has the right size: 0.06-0.10 at +0. The excess over 0.05 comes from a small drift-covariance term that this world leaves in the matched estimand (+0.3 to +1.3 pts/yr). PREREG-2's batch L must check the size on its own null worlds.
- The matched test needs about 44% fewer days than the plain difference.
- Its MDE80 is about **10-11 pts/yr over S1+S2, 15-17 over S2 and about 21 over one 730-day box**. That is still 10 times the +1 pt/yr that matters.

The ex-post exposure match (exposures only) gives the same SD and power within Monte Carlo error (sim C, matched_expost). Monte Carlo SE of a power is at most 0.016 at 1,000 worlds and 0.025 at 400.

### 4.3 Paired comparisons on common decision paths

V0.11's d_t is already paired, and pairing is a large gain: an unpaired comparison of V7ns-sized series (daily SD about 2.8%) would carry about √2 × 2.8 ≈ 3.95% of noise a day against 0.49-0.94% paired. The remaining lever is **sparseness**. When the arm and twin share every decision except on a small set of days (a gate, a fallback, a ladder that pauses), the information is the number of differing days times the squared per-day signal-to-noise on those days. Examples:
- B4.4's price-only inputs changed C9b's target on only 119 of 1,438 S2 days (RESULTS §2.5 verification item 3);
- the harvest gate ladders 'gated', 'buy' and 'soft' share their history and differ only while R3 fails (`app/hvgate.py` H61-2 and H61-3).

Each PREREG-2 power statement should give the expected count of differing days and plan on that count, not on calendar days. The twin layer (real vs paper twin) is the extreme case: the two differ only by execution, so execution effects of a few basis points per order are measurable with hundreds of orders. This is a calibration target the twins can reach.

### 4.4 Common random numbers

Arm and twin already share the market path, which is the only CRN available for market noise. CRN still matters in three places:
- every simulated component (fill haircuts, the minimum-order hook, the bootstrap worlds of power and D5-type tables) must use the same draws for arm and twin;
- power curves must reuse worlds across the δ grid (sim C does), so that differences between designs are not Monte Carlo noise;
- the shadow and paper twins (`app/hvgate.py`'s fill model, the planned two-way layer) must price arm and twin on the same quote path.

None of this raises power against the market. It only stops simulation noise from adding to it.

### 4.5 Why D6.1's variance reduction failed, and what to keep

- **(a) Vol-scaled excess x_t / σ̂_t is generalized least squares.** It gains a factor of about 1 + CV(σ)² in information when both the noise and the edge scale with σ_t. That holds for exposure-scaling differences like v7z − V7ns and v7q − V7ns: 21-25% fewer days at equal false pass.
  - It does not hold in the V7 world, where the difference is driven by the short leg and interest, not by exposure × volatility: ratio 1.00.
  - D6.1's rule asked for ≥ 10% fewer days in all six cells, so one world without heteroskedastic structure failed it (`out/D6/RESULTS_D6.md`).
  - It also changes the estimand to a vol-weighted mean, so a pass is not a statement about CAGR.
- **(b) Beta adjustment** regresses x_t on the same-day BTC return. But x_t = Δe_t r_t is a product with a switching Δe_t. A linear control in r_t removes only the mean(Δe) × r_t part (slopes −0.07 to −0.11, a small R²). It also removes the exposure-drift part of the estimand and costs a degree of freedom: ≤ 11% gain, and 12% worse in V7.
- **(c)** The σ̂-standardized placebo kept its size (0.0232) but has no days gain of its own.

**Keep (a)** as the primary forward statistic only for families whose mechanism is exposure scaling of the core. State its estimand, print the raw mean beside it, and count it as a re-test of methodology-H4 (section 8). **Drop (b).**

### 4.6 Minute data: where it helps and where it does not

The idea was to estimate risk quantities with more observations, using realized downside semivariance from minutes instead of the squared daily return. Sim D measured it on the matched downside-risk endpoint and on V0.11's plain d_t. The setup: S2 length, 288 five-minute returns a day, an intraday U-shape, t(4) shocks, CV(σ) 0.3-0.8, jumps on 0-5% of days, 150 worlds each.

| scenario | t (daily), matched | t (realized), matched | sample-size gain, matched / plain | LRV / variance: daily / realized | effective independent days: daily / realized |
|---|---|---|---|---|---|
| CV 0.3, no jumps | 0.90 | 0.92 | 1.04 / 1.02 | 4.0 / 20.4 | 360 / 70 |
| CV 0.5, no jumps | 1.45 | 1.45 | 1.00 / 0.98 | 4.2 / 19.4 | 342 / 74 |
| CV 0.5, jumps 5% | 1.34 | 1.37 | 1.05 / 1.03 | 3.9 / 17.1 | 369 / 84 |
| CV 0.8, jumps 5% | 1.52 | 1.55 | 1.04 / 1.03 | 3.2 / 12.3 | 449 / 117 |

The realized measure removes about 80% of the day-to-day variance. But that part is iid and contributes little to the **long-run** variance that governs a mean over many days. The persistent volatility regimes dominate, and minute data cannot multiply them.

**Conclusion for PREREG-2.** Do not plan any daily risk endpoint on a minute-data efficiency gain. Minute data earns its place in three uses:
- intraday mechanisms: counter-moves inside candles, fills, the order of high and low (`app/candlex.py`), the 4-hour bands of B7.5;
- forecast targets (RV5 is already the F-VOL target, PREREG §2.2);
- path-dependent execution checks.

### 4.7 Cross-asset and cross-venue replication as extra samples

Sim G: 6 synthetic assets with common return and volatility shocks, each running its own trend core and vol-target overlay. It reports the correlation across assets of the matched-endpoint t statistic:

| asset set | mean correlation of the estimates | n_eff of 6 (matched / plain) |
|---|---|---|
| crypto-like (return correlation 0.75, volatility 0.8) | 0.39 | 2.0 / 1.8 |
| mid (0.5 / 0.5) | 0.14 | 3.5 / 2.9 |
| low-correlation traditional (0.15 / 0.3) | 0.01 | 5.7 / 5.1 |

Six crypto assets add about one independent BTC-sized sample, which is modest. Low-correlation assets add almost one sample each. But they test whether the mechanism works in general, not whether it works on BTC.

- **Precondition:** the core must run on the asset. The live core has run in reduced mode (C9b-Mayer) since 2026-05-24 (PREREG §2.10, "The V7ns twin"). PREREG-2 must first check that every input of that mode is price-derived before it plans any cross-asset arm.
- **Cross-venue for BTC** (Bitstamp, Binance, CEX.IO) shares one BTC path, so n_eff ≈ 1 for any market-timing effect. It is useful only for venue-specific effects: execution, spread, staleness.
- **Status in the ladder:** L2 (kill-only or prior-shaping), as V0.11's PREREG §2.11 (c) had it, never a pass by itself.

### 4.8 The 28 time frames and hierarchical pooling

Sim E puts a counter-move statistic on 9 frames at once (child frames 5m to 1d, each against its own parent frame), on null synthetic minutes. The statistic: the next child candle's return after a rise within a fall, and after a fall within a rise.

| statistic | mean off-diagonal correlation | n_eff (equicorrelated) | GLS pooling gain | max-t 95% one-sided critical value (9 frames) | Bonferroni |
|---|---|---|---|---|---|
| rise within a fall | 0.23 | 3.2 | 3.24 | 2.33 | 2.54 |
| fall within a rise | 0.27 | 2.9 | 2.93 | 2.35 | 2.54 |
| lag-1 continuation (reference) | 0.03 | 7.1 | 7.67 | 2.50 | 2.54 |

Correlations between adjacent frames are 0.13-0.69. Pooling 9 frames gives the information of about 3 independent frames for counter-move statistics. Its main value is that it replaces 9 trials (or 28: BACKFILL already counts 28 for the frames study, PREREG §2.9) by one pooled test, with a frame-indexed slope if the effect is expected to vary with frame length.

At the time of writing, a sibling design input (`design/tf28_power.json`, section A) finds correlations of 0.63-0.99 for its own per-frame statistic, i.e. n_eff closer to 1-2. The gain depends on the statistic and must be measured in PREREG-2's batch L for each registered statistic.

**Long frames are context, not test units.** A frame of length L has span / L non-overlapping candles (`app/tf28.py` n_eff). Over S1+S2 that is about 143 for 1M, 24 for 6M, 12 for 1Y and 1.5 for 8Y; tf28's own sample rule calls fewer than 30 "reported only" or "undecided". Frames from 1M up should enter only as conditioning states (the parent trend) for events on short frames.

**Event-level MDE.** One-sided 5%, 80% power, iid events, a quarter of the child candles being events, per-candle σ from a 3.55% daily σ (sim H):

| child frame | events in S1+S2 | MDE80 per event (bp), one frame | the same, max-t over 9 frames | events in 24 forward months | MDE80 (bp), 24 forward months |
|---|---|---|---|---|---|
| 5m | 313,920 | 0.09 | 0.12 | 52,560 | 0.23 |
| 15m | 104,640 | 0.28 | 0.36 | 17,520 | 0.68 |
| 1h | 26,160 | 1.12 | 1.42 | 4,380 | 2.73 |
| 4h | 6,540 | 4.46 | 5.69 | 1,095 | 10.9 |
| 12h | 2,180 | 13.4 | 17.1 | 365 | 32.7 |
| 1d | 1,090 | 26.8 | 34.1 | 182 | 65.4 |
| 1w | 155 | 187 | 239 | 26 | 458 |
| 1M | 35 | 815 | 1,039 | 5 | 1,991 |

Clustering inside a parent candle multiplies each MDE by the square root of its design effect.

The costs set the benchmark for these MDEs:
- the round-trip spread at today's 0% fees is about 4 bp (2 bp a side, PREREG §2.6);
- the declared taker fee costs 50 bp a round trip;
- the owner's move policy decides with a fixed 0.5% minimum move (`config.example.json` move_policy; `app/minmove.py`).

So event-level tests at frames of 4 hours or less are powered for economically relevant per-event edges. At 1d and above they are not.

**This is how to answer "rises within falls and falls within rises".** V0.11's B3.3 tested uptrend dip-buys at the **account** level and had power 0.000 at δ\*, even with zero tracking noise (`out/power.csv`). Its failure says nothing about the event-level effect. PREREG-2 should define the counter-move event from point-in-time candle structure (`app/candlex.py`: the order of the high and low inside the parent, `ih` and `il`, with ties excluded). It should pool across child frames 5m-4h, stratify by the parent state on 1d-1M, and bridge to money by arithmetic: edge × events a year × position share − costs, at 0% + 2 bp and at the declared 0.25% (PREREG §2.6). The frame design itself (phases, anchors, counts) is the subject of the sibling `design/tf28*` inputs.

### 4.9 Fewer arms; one-sided tests

- Holm's one-sided critical values give MDE factors relative to one arm of 1.13 (2 arms), 1.19 (3), 1.24 (4), 1.30 (6), 1.37 (10), 1.44 (16) and 1.53 (33). Cutting F-SLEEVE from 16 arms to 3 lowers its MDE by 17% (1.19 / 1.44).
- One-sided instead of two-sided gives an MDE factor of 0.888 and 21% fewer days.
- V0.11 already ran one-sided tests for risk claims. PREREG-2 should run one-sided tests for every claim whose direction its consequence fixes, and two-sided only where both directions would change something.

### 4.10 Effects of interest from the goal, and a power gate before any run

Every money arm's δ\* should come from section 3.2: the fixed-fraction line, the central planning row, the short leg's +2.4 to +3.3, and D7.3's drawdown probabilities.

**Power gate:** if the arm's registered design gives power below 0.5 at δ\*, the arm is not run as a test. Instead it is either:
- (a) estimated and reported with its confidence interval as a counted descriptive trial;
- (b) decided by deterministic arithmetic: risk cards (D7.3), costs, the minimum order;
- (c) left to the owner's risk preference, with the fixed-fraction line shown.

Under this gate, as 3.2 shows, no account-level money arm is a test at L1. That is the honest statement V0.11's power table already implied.

---

## 5. Forward plan: the vault and the power each family can reach in 6, 12 and 24 months

### 5.1 The schedule

| item | value | source |
|---|---|---|
| vault | `vault_2026`, start 2026-12-13 | PREREG §2.10 |
| looks | 28-day grid from 2027-01-10 | PREREG §2.10 |
| a family's window | starts the UTC day after its own record is hashed; box 730 days; final look the last grid date inside it | PREREG §2.10 |
| calendar floor | no pass before day 196 of the family's window, not before 2027-06-27, and not before a top-decile realized-volatility day | PREREG §2.10 |
| boundaries and variance | LD-OBF in information time (tLD), fixed-b HAC (b = 0.1), futility from look 13 | D5's choices, RESULTS §1.5 |
| harm | the betting e-process (under review) or the Wang-Ramdas fallback, kill at e ≥ 20, plus the return harm bound | D5's choices, RESULTS §1.5 |
| α | split α / m with Maurer-Bretz recycling | PREREG §2.10 |

Sim F reproduces the boundaries: the last three z-boundaries are 1.934 / 1.890 / 1.852 against D5's 1.931 / 1.890 / 1.853, and the power at IR 1/2/3 without floor or futility is 0.386 / 0.867 / 0.993 against D5's 0.389 / 0.863 / 0.993.

### 5.2 Promotion power by horizon

Known variance, iid. D5's bootstrap worlds are worse (section 1). The mSPRT is `app/seqtest.py`'s form (r = 0.1, e ≥ 20, read daily from day 28). Sim F:

| annual IR | GST α 0.05: by 6 / 12 / 24 months | GST α 0.025: 12 / 24 | GST α 0.0125: 24 | mSPRT e ≥ 20: 12 / 24 |
|---|---|---|---|---|
| 0 (false pass) | 0 / 0.005 / 0.050 | 0.002 / 0.025 | 0.012 | 0.004 / 0.008 |
| 0.5 | 0 / 0.020 / 0.166 | 0.007 / 0.101 | 0.061 | 0.015 / 0.035 |
| 1.0 | 0 / 0.060 / 0.386 | 0.023 / 0.277 | 0.191 | 0.041 / 0.114 |
| 1.5 | 0 / 0.144 / 0.654 | 0.070 / 0.539 | 0.430 | 0.102 / 0.286 |
| 2.0 | 0 / 0.285 / 0.867 | 0.167 / 0.792 | 0.705 | 0.217 / 0.545 |
| 3.0 | 0 / 0.656 / 0.993 | 0.502 / 0.986 | 0.974 | 0.561 / 0.926 |

**At 6 months, promotion power is zero by design** (the calendar floor is day 196). MDE80 (sim H), as an IR and in pts/yr at tracking SD 9.4 / 12.1 / 18.0:

| rule and horizon | MDE80 (IR) | pts/yr at 9.4 / 12.1 / 18.0 |
|---|---|---|
| GST α 0.05, 12 months | 3.54 | 33 / 43 / 64 |
| GST α 0.05, 24 months | 1.84 | 17 / 22 / 33 |
| GST α 0.025, 24 months | 2.04 | 19 / 25 / 37 |
| GST α 0.0125, 24 months | 2.35 | 22 / 28 / 42 |
| mSPRT e ≥ 20, 24 months | 2.67 | 25 / 32 / 48 |

### 5.3 What each family can reach forward

| family | realistic effect | IR | promotion power by 24 months (α 0.05 / α 0.025) | verdict |
|---|---|---|---|---|
| F-RISK overlay (matched) | +1 to +1.5 pts/yr | 0.08-0.12 | about 0.07 / 0.04 | forward-descriptive; harm monitor only |
| F-FALLBACK | +2 pts/yr | 0.11 | about 0.07 / 0.04 | the same; information comes only from differing days |
| F-SHORT (the shadow short) | +2.4 to +3.3 central (+9 history) | 0.20-0.27 (0.74) | about 0.09 (0.27) | forward-descriptive; decide by deterministic risk arithmetic (D4, B6) |
| F-MULTI | +2 pts/yr | 0.17 | about 0.08 | forward-descriptive |
| F-SLEEVE: hvgate G1 ladders (`app/hvgate.py`, mSPRT α 0.025 each) | depends on gate-closed days | sleeve-level | the sibling sketch gives 0.44 at IR 2 and 0.89 at IR 3 over 730 days (`design/power_sketch_out.md` (2)) | testable at sleeve level if the sleeve-level IR is ≥ 2-3 |
| F-VOL: an add-on to the HAR, 3% QLIKE gain (σ_rel 0.31, `research_V0.11/lib_power.py` docstring) | IR = 0.03 / 0.31 × √365 = 1.85 | 1.85 | about 0.80 / 0.72 | **can reach L3 in 24 months**; MDE80 at 12 months ≈ 5.7% QLIKE |
| F-VOL or F-DIST: a distinct forecaster, 3% gain (σ_rel 0.62) | 0.92 | 0.92 | about 0.35 / 0.25 | L3 only for gains ≥ 6% |
| F-DIST: B7.5-4h band source | in-sample IR 1.02, planned at half | 0.51 | 0.036-0.146 (D5b, RESULTS §1.5) | forward-descriptive, as labelled |
| event mechanisms at 1h-4h | per event ≥ 4 bp | per event | 24-month MDE80 2.7-10.9 bp (4.8) | L3 reachable for the event estimand |

### 5.4 Harm detection: the vault's real job for money families

Probability of a stop by 6 / 12 / 24 months (sim F, known variance). The return harm bound stops when the 95% upper bound of the annual mean is below −1 point. The e-process is the mSPRT read in the harm direction, kill at e ≥ 20.

| annual IR of the loss | loss at tracking SD 9.4 / 18.0 (pts/yr) | harm bound: 6 / 12 / 24 months | e-process kill: 6 / 12 / 24 months |
|---|---|---|---|
| 0 (no harm: false stop) | 0 | 0.083 / 0.117 / 0.144 | 0.001 / 0.004 / 0.008 |
| −1 | 9 / 18 | 0.21 / 0.34 / 0.50 | 0.010 / 0.041 / 0.114 |
| −2 | 19 / 36 | 0.42 / 0.68 / 0.90 | 0.052 / 0.216 / 0.549 |
| −3 | 28 / 54 | 0.66 / 0.91 / 0.996 | 0.170 / 0.569 / 0.929 |
| −5 | 47 / 90 | 0.95 / 1.00 / 1.00 | 0.66 / 0.98 / 1.00 |

D5 reported harm-bound stops at IR 0 of 0.049-0.106 in its own worlds with fixed-b and futility (`out/D5/RESULTS_D5.md`, "Operating characteristics").

**Reading.**
- A family that quietly costs 5 pts/yr (IR −0.3 to −0.5) is indistinguishable from a harmless one within 24 months.
- Only losses of about 20 to 36 pts/yr are caught within a year with probability ≥ 2/3.
- The false harm stop (8-14%) is the price of the harm bound being read at every look without spending.

**Consequence for real money (L4).** Exposure-changing rules can be ramped only at a size where an undetected harm of IR −1 is acceptable (R11).

### 5.5 Variance re-estimation and labels

Each money family's σ_d is unknown before it runs. At the third look (day 84), PREREG-2 can re-estimate it from the mean of d_t² alone, without opening the mean of d_t. Under any plausible effect the squared mean is below 1% of the variance at daily IR ≤ 0.1, so this reads essentially no information about the effect.

PREREG-2 can then re-label the family (forward-descriptive or not) by a pre-set rule. Size is untouched because the boundaries are not changed. This needs a dated rule in each record's spec. The output discipline (pass / fail / futile and a coarse bin only, PREREG §2.10) permits it if only σ̂_d is shown to the designer.

---

## 6. The evidence ladder: what each family can realistically reach

PREREG §2.4 defines the rungs:
- L0: mechanism;
- L1: in-sample screen;
- L2: replication (backcast, cross-asset, placebo; kill-only);
- L3: forward vault;
- L4: an approved real ramp.

Only L3 and L4 confirm.

| family | L1 screen (S1+S2) | L2 replication | L3 forward (24 months) | L4 | realistic top rung |
|---|---|---|---|---|---|
| F-RISK (core overlays) | matched endpoint MDE80 about 10-11 pts/yr; power at δ\* (+1 pt) about 0.09: screen only, to shadow | cross-asset on a price-only core: n_eff +1 (crypto) to +5 (low-correlation); placebo and S0 kill-only | forward-descriptive (MDE80 17-42 pts/yr); harm bound catches IR ≤ −2 | ramp sized by the harm budget; blocked at 85 USD by the minimum order | **L2, then L3 as a harm-monitored shadow, then L4 by owner approval under a harm budget**; never "confirmed" |
| F-SLEEVE, account level | not testable (sleeve share small; crash-buy fired 3.5 a year in S1 and 0.25 a year in S2, RESULTS §2.5) | — | — | — | not a test unit; use sleeve level |
| F-SLEEVE, sleeve level (fills, cycles, gate-closed days) | per-cycle and per-fill estimands, powered if events are many | cross-asset ladder replays; cross-frame events | hvgate-type common-path ladders: power 0.44-0.89 at IR 2-3 | small sizes by nature | **L3 for sleeve-level effects**; account effect by arithmetic |
| F-SHORT | short vs none +2.4 central: power 0.17; variants: 0.14 | stress years (PREREG §2.3 short_leg windows); venue rules (B6.3-B6.5) | forward-descriptive (IR 0.2-0.27) | requires a second venue; owner decision | **L2 plus deterministic risk arithmetic** (cliff, ADL, costs); L3 as monitor |
| F-MULTI | power about 0.14 at +2 | cross-asset is native here | forward-descriptive | owner decision | L2 |
| F-FALLBACK | information only from differing days (119 of 1,438 in S2) | placebo | forward-descriptive; accrues only on differing days | — | L2 |
| F-VOL (HAR add-ons) | powered: V0.11's B8 arms had 0.75-0.98 (RESULTS §5 intro) | other assets' RV; S0 | **power about 0.8 in 24 months at 3% QLIKE** | raise a weight-0 source (not money directly) | **L3** |
| F-DIST (bands, distributions) | B7.5-1h/4h powered; others not | phases (B7.5's own lesson) | B7.5-4h 0.04-0.15 (forward-descriptive) | weight only | L3 for large gains only |
| F-EXEC (fills, costs) | paired per-order: 39-303 events for 2 bp at per-order SD 5-14 bp (sibling `design/power_sketch_out.md` (3b)) | twin calibration | twin layer accrues orders | owner proposal | **L3 once enough orders accrue** |
| F-CRASH | flags at β 0.4 were unpowered (power 0.000, L.11) | traditional indices (B1.1 design) | calibration on every third date | weight only | L2 |
| event mechanisms (counter-moves; new in PREREG-2) | MDE80 0.1-5.7 bp per event at 5m-4h | cross-frame pooling (about 3 frames), cross-asset | MDE80 0.2-10.9 bp in 24 months | through a sleeve, with costs at both fee levels | **L3 for the event estimand**; money by arithmetic |

---

## 7. The owner's questions, answered from the power side

- **"How can everything be improved?"**
  - Change what is tested before changing how strictly it is tested.
  - Account-level money effects of the size that matter are below the resolution of any history or forward window this program will have (sections 2 and 3). Mechanism-level estimands are not (4.8, 5.3).
  - Put the research effort where the data are dense: forecasts, fills, events. Let money effects follow by arithmetic. Keep the vault for harm.
- **"How can we test differently and better?"** Use the screen and confirmation split, one matched endpoint, effects of interest from the goal, a power gate before the run, fewer arms, one-sided tests, and pooled windows with sign kills (R1-R10).
- **"Across the bot's 28 time frames?"**
  - Test once across frames (pooled, frame-indexed), not 28 times.
  - Treat frames from 1M up as context.
  - Test counter-moves as events on 5m-4h children (4.8).
  - The frames add multiplicity control and about 3 frames' worth of information, not 28.

---

## 8. Trial accounting for PREREG-2

- **One register.** Every PREREG-2 arm, including each re-test of a V0.11 hypothesis (new endpoint, new window, new statistic), is registered as a new trial in the same register, with the semantics of `research_V0.11/out/trials.jsonl` and `app/trials.py`. V0.11's register holds 678 distinct keys (RESULTS §1.6).
  - It is registered before the run, with `kind='test'`, its V0.11 family and a note naming the V0.11 arm it re-tests.
  - Reruns are counted again, as in PREREG §2.9.
- **DSR N grows, but slowly.** At n = 1,438 the t-equivalent of DSR ≥ 0.95 rises from 4.09 at N = 77 to 4.18 at N = 100 and 4.32 at N = 150 (sim B). Honest counting is cheap in DSR terms. The heavy costs were the stacked bars (section 2).
  - PREREG-2 should still print DSR with the full N for every money arm.
  - It should use DSR as a descriptive figure at L1 and not as a pass bar (R1).
- **Seen.** Every re-test on S1 and S2 is "seen" under PREREG §2.8. Its L1 result can only route it to shadow or the vault. It can never support a proposal.
- **Outcome-free design computations** (this note's sims, PREREG-2's batch L power table, D5-type worlds) read no outcome. PREREG-2 may register them as `deterministic` infrastructure, as V0.11 did for D5 and D6. They select designs, not arms.

---

## 9. Recommendations for PREREG-2

- **R1. Split screen and confirmation.**
  - L1 is a pooled S1+S2 one-sided test. It is followed by:
    - Holm within the family;
    - a per-window sign kill;
    - the S3 kill-only rule of PREREG §2.3;
    - the cost rule of PREREG §2.6 for turnover-raising arms.
  - A pass creates only a shadow, vault or weight-0 record.
  - The 3.8 hurdle, DSR and PBO are printed as descriptive at L1, not used as bars.
  - Batch L reports the screen's expected false-pass rate with a D6.4-type calibration on null worlds.
  - Confirmation happens at L3 with α split over at most 4 records.
- **R2. One primary endpoint per money family, against a matched twin.**
  - The twin is exposure-matched or risk-matched by a pre-registered rule.
  - The statistic is the one-sided fixed-b t of the mean daily difference.
  - CVaR, MaxDD and CAGR are descriptive.
  - This removes the 0.53-0.64 ceiling and the drift dependence, and needs about 44% fewer days (sim C).
  - Check the size of the matched statistic on batch L's null worlds.
- **R3. δ\* from the goal, plus a power gate.**
  - Every money arm takes its δ\* from section 3.2.
  - An arm with power below 0.5 at δ\* is not run as a test. It is estimated with its CI as a counted descriptive trial, decided by deterministic arithmetic, or left to the owner with the fixed-fraction line shown.
- **R4. Mechanism-level estimands with an arithmetic bridge to money.**
  - Measure per event, per fill and per forecast.
  - Money effect = edge × events a year × size share − costs, at 0% + 2 bp and at 0.25%, under the 0.5% move policy.
  - Counter-move events at 5m-4h are the main new candidates (4.8).
- **R5. Variance reduction only where measured to work.**
  - Use the vol-scaled statistic (D6.1 a) for exposure-scaling families only, with its estimand stated and the raw mean beside it. This counts as a re-test of methodology-H4.
  - No beta adjustment.
- **R6. No minute-data efficiency claims for daily risk endpoints** (sim D, gain about 1.0). Use minute data for intraday mechanisms, forecasting and execution.
- **R7. Replication as L2, kill-only.**
  - Cross-asset replication runs on a core whose every input is price-derived; check C9b-Mayer first. Plan on an n_eff of about 2 for 6 crypto assets and about 5.7 for 6 low-correlation assets.
  - Cross-venue replication applies only to venue-specific effects.
  - The S0 backcast follows PREREG §2.11 (b).
- **R8. Frames: one pooled, frame-indexed test per mechanism.**
  - Use a max-t joint critical value measured in batch L (about 2.33 for 9 frames in sim E).
  - Frames ≥ 1M are context only.
  - Coordinate with the `design/tf28*` inputs.
- **R9. Fewer arms and one-sided tests.**
  - At most 3 arms per money family.
  - One-sided wherever the consequence fixes the direction.
  - No arm that repeats a closed failure without a new mechanism (PREREG §2.12, "Fail").
- **R10. The vault.**
  - At most 4 promotable records, so α/m ≥ 0.0125.
  - A money family is forward-descriptive unless its planned IR, on the long-run scale at half its in-sample effect, is at least 1.84 (α 0.05), 2.04 (α 0.025) or 2.35 (α 0.0125).
  - Blinded σ_d re-estimation at look 3 is written into each record's spec.
  - The harm bound and the e-process are kept and never split.
  - Forecast add-ons (≥ 3% QLIKE) are the families the vault can confirm in 24 months.
- **R11. L4 ramp sized by a harm budget.** An IR −1 harm is missed with probability ≥ 0.66 within 12 months.
  - The real slice w must satisfy w × (undetected harm, 9-18 pts/yr) ≤ the owner's tolerable account-level cost. For 1 pt/yr that is w ≤ about 6-11%.
  - At 85 USD one minimum order (about 23 USD) is about 27% of the account, so a faithful ramp of an exposure rule needs an account of about 220-400 USD or more.
  - Until then L4 means "owner decision on the whole rule", and PREREG-2 should say so.
- **R12. Trial accounting** as in section 8: one register, all re-tests counted, DSR with the full N printed, the "seen" label on every S1/S2 re-test.
- **R13. Redo the power worlds.**
  - PREREG-2's batch L builds money worlds in which the arm's difference is generated by its own exposure difference (Δe_t × r_t), not by an independent template (`lib_power.py`, D-L14).
  - It plants effects on the long-run scale (D-D5b-10).
  - It prints MDE80 in pts/yr beside the IR.
  - It fixes the lib defects listed in RESULTS §6.3 first.
- **R14. Common random numbers** in every simulated component and across every power grid. State in each power statement that CRN does not reduce market noise.

---

## 10. Limits of this note

- **Synthetic, round-number worlds.** The worlds of sims C, D, E and G are not calibrated to V7ns, its exposure path or BTC's real volatility process. They measure relative gains (days factors, ceilings, n_eff), not V7ns's own MDE. PREREG-2's batch L must redo the money worlds with each arm's own exposure path (R13).
- **iid normal approximations.** The MDE and years tables of sims A, F and H are optimistic. V0.11's published-series bootstrap worlds flatten the power curves further (RESULTS §1.5), and the placebo's VR(28) of 1.235 implies about 11% larger MDEs.
- **Stand-in e-process.** The harm e-process here is the mSPRT, standing in for D5's betting e-process (under review, RESULTS §6.1 item 1). The harm bound is computed with known variance.
- **Partial matching in sim C.** The matched estimand in sim C keeps a small drift-covariance term (+0.3 to +1.3 pts/yr), so its null pass rate is 0.06-0.10 instead of 0.05.
- **Sim E covers 9 frames, not 28.** The frame correlations depend on the statistic, and a sibling input reports higher ones (4.8).
- **Monte Carlo SE.**
  - Power: at most 0.016 with 1,000 worlds and 0.025 with 400 (sim C); at most 0.0035 with 20,000 paths (sim F).
  - Correlations: about 0.08 with 150 paths (sim E) and about 0.05 with 400 worlds (sim G).
  - Sim D's means of t carry about 0.07.

## Files

- `/home/user/0.01/BTC_Bot_Live/research_V0.12/design/power.md`: this note.
- `/home/user/0.01/BTC_Bot_Live/research_V0.12/design/power_md_sims.py`: the outcome-free simulations and arithmetic, sections A-H, about 30 seconds on one core. Run as `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 power_md_sims.py`. It imports `research_V0.11/lib.py` and `lib_stats.py` read-only, with bytecode writing off, and registers nothing.
- `/home/user/0.01/BTC_Bot_Live/research_V0.12/design/power_md_sims.json`: every number of sims A-H. Its `check` key compares the vectorized fixed-b t with `lib_stats._fixedb_t`: the largest difference is 3.6e-4, from integer vs fractional M.
