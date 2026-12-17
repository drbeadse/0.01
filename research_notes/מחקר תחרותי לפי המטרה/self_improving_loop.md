# A real self-improvement loop for BTC_Bot_Live: spec, evidence, and how many tests a month it can run honestly

Study notes. Status: PRE-REGISTRATION written 2026-12-13 23:00 UTC, before any simulation or historical test below was run.
Results are appended further down, after the pre-registration, exactly as they came out.
Scripts and raw outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/self_loop/` (scripts/, out/).
No repository code was changed.

> **SUMMARY (written 2026-12-15 AFTER all results; placed here for the reader. Section 0, the pre-registration, is unchanged below.)**
>
> **תקציר בעברית**
> - **השאלה:** איך בונים לולאת שיפור-עצמי שמשפרת את החשבון האמיתי ולא מרמה את עצמה. בדקתי את זה בשלוש דרכים: המבחן הקיים (seqtest), סימולציה של כל הלולאה על נתוני הבוט, וכמה מהר כל מדד יכול ללמד.
> - **המבחן הרציף הקיים (seqtest, L4) תקף** על נתונים "של ספר לימוד": 0.1%-2.8% "עוברים בטעות" בשנה, מול יעד של 5%. **הרף של L3 (t ≥ 2.5) לא תקף כשקוראים אותו כל יום:** 6% על נתונים בלתי תלויים ו-15% עם אוטוקורלציה קלה.
> - **נמצאה חולשה:** כשההפרש מ-V7ns קבוע וקטן כמה שבועות, המבחן עובר ביום 28, כי השונות קורסת. גרסה מתוקנת (T5: אפקט מינימלי, רצפת שונות, מינימום ימים לא-אפס) מורידה את זה מתחת ל-0.62%. בדיקה זו נעשתה בדיעבד.
> - **סימולציה של הלולאה עצמה:** 143 כללים, הליכה קדימה 2017-2025, 20 זרעים.
>   - לולאה נאיבית (קדם את הטוב של החודש) מקדמת 2-5 "גילויים" כוזבים בשנה.
>   - בנתונים האמיתיים הקידומים שלה הפסידו 7.5%-9.3% בשנה מול V7ns. כל החשבון הפסיד 4%-5% בשנה בתוך המדגם, ו-8.4% בשנה השמורה (שנפתחה פעם אחת).
>   - השערים הכנים (DSR, PBO, צל עם e-value) לא קידמו שום דבר כוזב, אבל גם כמעט לא מצאו יתרון אמיתי ששווה ‎+9.5% בשנה (0%-3% תוך שנתיים).
> - **המסקנה:** על בסיס תשואה, כנות וגילוי לא הולכים יחד באופק של שנתיים. לכן הלולאה צריכה ללמוד במקום שבו יש הרבה נתונים: תקלות (שניות), סטייה מהיעד (ימים), עלות ביצוע בזירת הריפליי (שבועות) וכיול (כ-4 חודשים). תשואה משמשת לעצירה ולחזרה אחורה, כמעט אף פעם לא לקידום.
> - **התקציב:** בערך 10-15 מבחנים סטטיסטיים בחודש, ועד 3 מהם יכולים להוביל לכסף. תקציב טעות של עד 0.1 קידום כוזב בשנה. יותר מבחנים לא ימצאו יותר; הם רק יוסיפו טעויות.
> - **המפרט (סעיף 4):**
>   - 10 אותות.
>   - כרטיס השערה אחד ברישום אחד, עם "עושר אלפא" שנתי.
>   - LLM מציע ולא בודק, עד 4 כרטיסים בחודש.
>   - שלבי בדיקה לפי סוג השינוי.
>   - הגדלה הדרגתית 10/25/50/100% של הסטייה מ-V7ns, וחזרה אוטומטית ל-V7ns.
>   - invariants.py עם סולם פעולות בטוחות ותרגילי תקלות.
>   - טבלת מחיקה ומיזוג של המודולים.
>   - מדדי-על: "השערות קנרית" (השערות סינתטיות שמוזרקות כדי למדוד אם הלולאה מרמה את עצמה), זמן לגילוי תקלה, סטייה, כסף תקוע.
> - **מה הלולאה לא יכולה:** לייצר יתרון שאין בנתונים. הפער הכספי הגדול (שורט וריבית) הוא שאלה של מכשירים, לא של למידה.
>
> **English summary**
> - **Q1, the anytime-valid test.** The shipped test (seqtest, rules L4) is valid on textbook nulls: 0.1-2.8% false passes a year. The
>   L3 bar (t >= 2.5) is not valid when read daily: 6% iid, 15% AR(1).
>   - Post-hoc: a small constant excess run fools the plug-in variance on day 28. Fixed test T5 (minimum effect 0.5 bp/day, variance
>     floor, >= 20 nonzero days) keeps false passes <= 0.62% everywhere. Its absolute floor blinds it to families with small tracking
>     error; a relative floor is proposed but untested.
> - **Q2, the loop itself** (143 rules, monthly walk-forward 2017-2025, 6 gate stacks, null / planted / real worlds).
>   - The naive loop makes 2-5 false promotions a year.
>   - In the real data its promotions lost 7.5-9.3%/yr, costing the account 4-5%/yr in-sample and 8.4%/yr in the held-out year.
>   - The honest stacks promoted nothing false, but found only 0-3% of true +9.5%/yr edges within 24 months.
>   - H-A failed (a one-shot t >= 2 on a fixed grid made almost no false promotions), H-B supported for the naive loop, H-C supported.
> - **Q3, how fast each metric teaches.** Invariants: seconds. Tracking: days. Calibration: 109 days. Execution: weeks in the replay
>   venue, years live (V7ns trades 56 times a year; the CEX.IO median half-spread is one tick, mean 0.9 bp). Returns: an IR of 3 for a
>   coin flip within a year.
> - **Q4, the budget.** About 10-15 tests a month, at most 3 money-relevant, with <= 0.1 expected false promotions a year.
> - **Spec in section 4**, mapped to loop.py, seqtest.py, trials.py, authority.py, lessons.py, factory.py, aisuper.py and consensus.py:
>   what to keep, rebuild, merge and delete.


---

## 0. PRE-REGISTRATION (frozen 2026-12-13 23:00 UTC; nothing in this section is edited after results are seen)

### 0.1 Questions
- Q1. Is the loop's existing anytime-valid test (`app/seqtest.py`, normal-mixture SPRT with plug-in variance, alpha 0.05, r = 0.1,
  min_n = 28, as used by rules L4 in `app/loop.py:_l4`) actually valid (false pass rate <= 5% over a year) on the kind of daily
  excess-return series the loop judges (fat tails, volatility clustering, autocorrelation, episodic differences)? What does a fix cost in power?
- Q2. Does a "generate many candidates, select the best on history, promote" loop fool itself on this bot's real data, and which gate
  stack (deflated Sharpe with an honest trial count, PBO/CSCV, forward shadow with an e-value) keeps false promotions near zero while
  keeping some power? How does the answer change with the number of candidates proposed per month (K)?
- Q3. Which metrics can the loop learn from quickly (days or weeks) and which only over years? (Power of return-based vs
  execution/operations metrics.)
- Q4. From Q1-Q3: how many tests per month can the loop run without fooling itself?

### 0.2 Data and periods
- Daily BTC closes: Bitstamp BTC/USD, from the bot's minute store (`data/hist/btc.sqlite`, read-only) as already resampled by the sibling
  study (`goal_research/competitive/out/daily_px.pkl`, 00:00 UTC closes).
- Incumbent series: V7ns (spot V7: no short, no interest), daily equity computed by the frozen V7 code in the sibling study
  `goal_research/vol_core/eq_all_v2.pkl` (`ALL[cex0|cex10|cex25]['V7ns']`, 0% fee, 0.10% and 0.25% per side, plus 2 bp half-spread).
  Other columns of that file (V7, V8_spot, BH, the A_/B_/CL_ variants) are used only as realistic shapes of "family minus benchmark"
  daily excess series for Q1 (demeaned, so they carry no edge).
- In-sample for everything: 2014-01-01 to 2025-12-08. HELD-OUT: 2025-12-09 to 2026-12-08 (the last 365 days), opened ONCE, only for
  the final run of Q2 with the configuration frozen beforehand. This year is the bot's "old vault" and has already been opened by
  other studies (at least 4 counted in `trials.BACKFILL`, plus this workflow's sibling studies); this opening is counted as one more.
- Q3 uses Bitstamp minutes and the CEX.IO best bid/ask minutes in the store (`alt_day`), in-sample dates only.

### 0.3 Q1 design (simulation, 20,000 runs per cell)
- Null data-generating processes (true mean excess = 0): N1 iid normal; N2 iid Student t(3); N3 AR(1) phi = 0.2 normal; N4 GARCH(1,1)
  (alpha 0.10, beta 0.85) normal; N5 episodic (85% of days exactly 0, 15% t(3)); N6 stationary block bootstrap (mean block 10 days) of
  each real excess series listed in 0.2, demeaned on the in-sample period.
- Readings: (a) every day from day 28 to day 365; (b) only on the 13 fixed L4 evaluation dates (every 28 days).
- Tests compared (4 variants): T1 = seqtest.judge as shipped (daily observations); T2 = naive iid t >= 2.5 read daily (the L3 bar);
  T3 = the same mSPRT on non-overlapping 7-day sums (min_n 4 weeks, r scaled so that tau is the same in daily-mean units);
  T4 = the mSPRT with the variance replaced by a Newey-West long-run variance (Bartlett kernel, lag 10 days).
- Validity criterion: false pass rate within 365 days <= 5% (with 20,000 runs the 95% Monte Carlo band at 5% is 4.7%-5.3%).
- Power: the same processes with a planted drift giving an annual information ratio of 1, 2 and 3; report P(pass within 365 days) and
  median days to pass.

### 0.4 Q2 design (walk-forward meta-backtest of the loop itself)
- Hypothesis space (143 candidates, fixed now): a challenger = 75% V7ns + 25% of a long-only daily rule on BTC closes (a 25-point step,
  the bot's own step size), rule position decided at close t-1, applied to day t's return, cost charged on every change of the rule's
  position. Templates and grids:
  - SMA filter: n in {10,20,30,50,75,100,150,200,250,300} (10)
  - TSMOM (sign of n-day return): n in {5,10,20,30,60,90,120,180,250,365} (10)
  - dual SMA: fast in {5,10,20,30,50} x slow in {50,100,150,200,300}, fast < slow (24)
  - Donchian: entry n_e in {10,20,40,55,100}, exit n_x in {5,10,20,40}, n_x < n_e (14)
  - vol target: pos = min(1, tgt / realized vol(n)), tgt in {0.3,0.5,0.7,0.9}, n in {10,20,40,60} (16)
  - dip buy: buy when close <= (1-d) x max(close over last k days), hold h days: d in {5,10,15,20,30}%, k in {5,10,20}, h in {5,10,20,40} (60)
  - trend x vol: SMA(n) filter times min(1, tgt / vol20), n in {50,100,200}, tgt in {0.5,0.7,0.9} (9)
- Costs: Z = 0% fee + 2 bp per side on the rule's turnover (primary); S10 = 0.10% + 2 bp; S25 = 0.25% + 2 bp (the incumbent V7ns at the
  matching cost from the sibling file).
- The loop: monthly from 2017-01 to 2025-11. Each month the generator proposes K new candidates (K in {2, 8, 32}); generator G-rand draws
  untried candidates uniformly; generator G-greedy draws half of them as grid neighbours of the best in-sample candidate tried so far
  (the hill-climbing an LLM or evolutionary agent does) and half at random. Every proposal is one trial in the register (N grows).
- Gates (6 stacks; a candidate is promoted once and then counted as a promotion event):
  - S0 naive: promote the month's best if its trailing-3-year excess Sharpe vs V7ns is > 0.
  - S1: trailing-3-year excess t >= 2.0 (no correction).
  - S2: deflated Sharpe ratio >= 0.95 with N = all trials so far and the variance of Sharpe across the trials tried (Bailey and Lopez de Prado).
  - S3: S2 and PBO (CSCV, 10 blocks, on the trailing 3 years of all candidates tried so far) < 0.25.
  - S4: S3, then forward shadow: promoted only on a 28-day evaluation date when the weekly mSPRT e-value of its forward excess
    is >= m / 0.05, m = number of candidates in shadow at that date (e-value Bonferroni); dropped after 730 days or when the upper
    confidence bound falls below 0.
  - S5: forward shadow only (every proposal goes straight to shadow, no history gates), same e-value rule.
- Worlds: W-real (the data as they are), W-null (each candidate's excess over V7ns demeaned by its own in-sample mean, so no candidate
  has an edge; every promotion is false), W-plant (W-null plus a constant daily excess on a random 10% of candidates, sized to an
  annual information ratio of the excess of 0.5 and 1.0). W-null and W-plant: 20 generator seeds each.
- Hypotheses and thresholds:
  - H-A: in W-null, S0 and S1 make >= 1 false promotion per year at K >= 8, and S4 makes <= 0.05 per year at every K.
  - H-B: in W-real (in-sample walk-forward), promotions by S0 and S1 have a mean forward 365-day excess over V7ns <= 0 (no improvement).
  - H-C: in W-plant at IR 1.0, S4 promotes < 30% of the planted candidates within 24 months of their proposal.
  - These are the only three hypotheses; everything else is descriptive.
- Frozen choice for the held-out run: the loop configuration recommended for the bot is S4 with G-rand at K = 8 (written now). The
  held-out year is then run once for all six stacks at that K and generator, at Z, S10 and S25, and reported as it comes out.

### 0.5 Q3 design (power of fast metrics; descriptive, in-sample only)
- From in-sample minutes: the standard deviation of the price move over the wait of a maker-first order (5 min, 30 min, 4 h) in bp,
  and of the CEX.IO half-spread; then the number of paired trades needed to detect a 1, 2 and 5 bp difference in cost between two
  execution policies at 80% power, alpha 0.05 two-sided. Compare with the number of core trades V7 makes per year.

### 0.6 Multiple testing and counting
- Every variant run is counted in section 7 (variant count). The three hypotheses H-A, H-B, H-C are judged at their stated thresholds
  without further correction (they are about the loop's own behaviour, not market edges). Any market-edge claim found in W-real is
  descriptive only and would need its own pre-registration.

### 0.7 Known limitations (stated before running)
- W-null is the real history with the edge removed, not an independent history: all 143 candidates share one price path, so false
  promotions come in clusters; 20 seeds vary only the order of proposals.
- The hypothesis space is a fixed grid of textbook rules, not what an LLM would write; an LLM's space is larger and more correlated
  with the history it has read (look-ahead through memorization), so these results are a lower bound on how much an LLM loop overfits.
- V7ns from the sibling study uses on-chain inputs that end in 2026-05 (after that the frozen core runs without them), as the engine does.

---

### 0.8 ADDENDUM A (written 2026-12-15 22:05 UTC, before E2, E3 or E1b were run; sections 0.1-0.7 above are unchanged)
- Continuity. Sections 0.1-0.7 were written on 2026-12-13 23:00 UTC by an earlier session of this study, which then ran E1 only
  (`out/e1_calib.json`, 23:03 UTC) and wrote but did not run E2 (no E2 output exists; the held-out flag `out/HO_OPENED` does not
  exist). This session resumes from that state. The E1 numbers were seen before this addendum was written; nothing in E2, E3 or the
  held-out year has been seen.
- E2 implementation fix (closer to 0.4, not a new variant). In the script as left, the greedy generator hill-climbs on the REAL
  excess series even inside W-null and W-plant. 0.4 says it draws neighbours of "the best in-sample candidate tried so far", which
  inside each world means that world's own series. The proposal sequence is therefore computed per world from that world's data.
  G-rand is unaffected (random draws). Everything else in e2_loop.py is run as written.
- E1b (POST-HOC, exploratory, counted as 2 variants; no claim from it is confirmatory). E1 showed false passes of 20-22% for T1 on
  three bootstrapped real excess series, all on day 28. Suspected mechanism: these series have long runs of days where the family and
  V7ns hold the same position, so the raw excess is exactly 0. Demeaning (0.2) turns each such run into a run of a small CONSTANT
  value, and the plug-in variance in seqtest.py collapses on a 28-day window. Two checks: (i) a "zero-preserving" null (days with raw
  excess exactly 0 stay 0, the other days are demeaned among themselves) for the same series; (ii) a candidate fix T5 = the same
  mSPRT on daily excess, but with H0 "mean <= delta" where delta = 0.5 bp/day, with the variance floored at (25 bp/day)^2, and with
  at least 20 days of nonzero excess. Validity bar as in 0.3 (<= 5% in 365 daily readings); power as in 0.3. Same 20,000 runs.
- E3 (Q3, design of 0.5, now specified before running): in-sample minutes only. CEX.IO best bid/ask (`alt_day` cex_bid/cex_ask,
  2024-09-30..2025-12-08) and Bitstamp minute closes 2017-01-01..2025-12-08. Per hour-start sample: the log move from t to
  t+w (w = 5 min, 30 min, 4 h), its standard deviation in bp, and the CEX.IO half-spread (median and p90) from the bid/ask minutes.
  The per-trade cost difference between two execution policies is modelled as a paired difference with standard deviation
  sd_d = sd(move over w) (the price drift during the wait is the noise in a maker-first vs immediate comparison). Trades needed for
  80% power at alpha 0.05 two-sided: n = ((1.96 + 0.84) x sd_d / effect)^2 for effects of 1, 2, 5 bp. Compared with V7's trade
  count (from the sibling run `vol_core/eq_all_v2.pkl` TR: 351 core and 380 range-buy trades over 2014-2026).
- E4 (descriptive, no hypothesis). From E1-E3: the error budget per month (alpha-investing / e-value budget) and the expected
  false promotions per year as a function of tests per month, by metric class. This is arithmetic on the measured rates, not a test.
- Variant count so far: E1 = 4 tests x 12 null processes (48 cells, all pre-registered). E1b adds 2 post-hoc variants.

---

## 1. RESULTS (appended 2026-12-15 after the runs; sections 0.1-0.8 above were not edited)

Files: `out/e1_calib.json` (E1, run 2026-12-13 23:03), `out/e1b_fix.json` (E1b), `out/e2_is.json`, `out/e2_ho.json` (E2; held-out flag
`out/HO_OPENED` = 2026-12-15 22:08:33 UTC), `out/e3_power.json` (E3), `out/e4_budget.json` (E4). Scripts in `scripts/`. Three
implementation fixes were made to `e2_loop.py` before its first run. None changes the design: the greedy generator now runs per world
(Addendum A), a time-zone bug in `month_days` was fixed, and months with no new proposal (the 143-candidate pool is used up) are skipped
instead of crashing. The original file is kept as `scripts/e2_loop_orig_20261213.py`.

### 1.1 E1: is the loop's anytime-valid test (seqtest.py, rules L4) valid? (Q1, pre-registered)

The closed-form boundary used in the simulation matches `seqtest.judge` exactly (0 mismatches in 900 checks). The boundary on the t of the
live excess is 5.34 at 28 days, 4.23 at 56, 3.74 at 90, 3.30 at 180 and 3.10 at 365. That matches the audit's F18.

False pass within 365 days, read every day (20,000 runs; the Monte Carlo band at 5% is 4.7-5.3%):

| null process | T1 seqtest as shipped | T2 naive t >= 2.5 (the L3 bar) | T3 mSPRT on weekly sums | T4 mSPRT with HAC(10) variance |
|---|---|---|---|---|
| N1 iid normal | 0.58% | **6.1%** | 2.1% | 2.4% |
| N2 iid t(3) | 0.48% | **5.7%** | 1.9% | 2.1% |
| N3 AR(1) 0.2 | 2.8% | **14.8%** | 2.3% | 2.9% |
| N4 GARCH(1,1) | 0.56% | **6.5%** | 1.9% | 2.1% |
| N5 episodic (85% zero days) | 0.13% | 2.5% | 0.4% | 0.6% |
| N6 bootstrap, V7 - V7ns | 0.0% | 0.4% | 0.0% | 0.0% |
| N6 bootstrap, V8_spot - V7ns | 4.6% | **14.6%** | **7.0%** | **6.3%** |
| N6 bootstrap, BH - V7ns | 2.8% | **9.5%** | 3.4% | 3.1% |
| N6 bootstrap, V7ns_small - V7ns | **19.7%** | **22.6%** | **20.1%** | **19.9%** |
| N6 bootstrap, A_fix50_down - V7ns | 4.1% | **13.2%** | **5.6%** | **5.4%** |
| N6 bootstrap, B_dd20_f5 - V7ns | **22.5%** | **28.2%** | **23.9%** | **23.2%** |
| N6 bootstrap, CL_b5 - V7ns | 0.23% | 3.2% | 0.12% | 0.14% |

Read only on the 13 fixed evaluation dates (every 28 days, as L4 does), T1 is lower again: 0.38% (N1) and 1.8% (N3). T2 is 3.7% (N1)
and 10.1% (N3).

Power: the chance a family with a real edge passes within 365 days, read daily, on iid normal data:

| annual IR of the excess | T1 shipped | T2 naive | T3 weekly | T4 HAC |
|---|---|---|---|---|
| 1 | 4.4% | 20.3% | 7.7% | 9.0% |
| 2 | 22.1% | 50.1% | 25.9% | 29.8% |
| 3 | 57.3% | 81.8% | 58.5% | 63.1% |

The median day of passing is 230-250 (T1). With t(3) or GARCH noise the figures are within 1-5 points of these.

What E1 says:
- The shipped test is valid, and conservative, on every textbook null (0.1-2.8% against a 5% target). The naive "t >= 2.5" bar that
  rule L3 uses is not valid when read daily: 6% on iid data and 15% with mild autocorrelation. The L3 docstring's "about 4% of years"
  holds only for iid data read about weekly.
- On bootstraps of real "family minus V7ns" series, every test, including the shipped one, gave 20-23% false passes for two families,
  all on day 28. E1b below finds the cause.
- Power is the binding constraint, not validity. A family that truly adds IR 1 (about +9.5% a year to the account at this study's
  satellite size; see 1.3) passes the shipped test within a year 4-5% of the time.

### 1.2 E1b (POST-HOC, 2 variants, exploratory): why the real-series bootstraps failed, and a fixed test

Real excess series have long runs of exactly zero. These are days when the family and V7ns hold the same position. V7 - V7ns is exactly
0 on 59.5% of days, B_dd20_f5 on 64.2%, V7ns_small on 66.2%, CL_b5 on 66.5%, V8_spot on 33%, BH on 37% and A_fix50 on 31%. Demeaning
(section 0.2) turns each run of zeros into a run of a small constant. When that constant is positive (the family's mean was negative),
the 28-day plug-in variance collapses and the e-value explodes.

| series | T1, E1's null (demeaned) | T1, zero-preserving null | T5 fixed (E1's null / zero-preserving) |
|---|---|---|---|
| V7ns_small - V7ns | 19.5% | 1.2% | 0.00% / 0.00% |
| B_dd20_f5 - V7ns | 22.6% | 1.8% | 0.24% / 0.24% |
| V8_spot - V7ns | 4.7% | 1.5% | 0.46% / 0.44% |
| A_fix50_down - V7ns | 3.8% | 1.0% | 0.39% / 0.31% |
| BH - V7ns | 2.6% | 0.8% | 0.54% / 0.62% |
| textbook N1/N2/N3/N5 at 60 bp/day | 0.6 / 0.4 / 2.7 / 0.15% | - | 0.39 / 0.25 / 2.2 / 0.0% |

- The 20% failure is mostly an artifact of how the null was built. But the mechanism is real. A family whose excess over V7ns is a small
  positive constant for a few weeks (a cost difference, a cash yield, a rounding difference) passes T1 on day 28 however small the
  constant is. T1 tests "mean > 0", not "mean > anything worth money".
- T5 adds three things: H0 is "mean <= 0.5 bp/day", the variance is floored at (25 bp/day)^2, and at least 20 nonzero days are required.
  It stays at or under 0.62% on every series. On the textbook nulls (60 bp/day) its power is 3.5% / 18.3% / 51.2% at IR 1/2/3, against
  T1's 4.7 / 22.4 / 57.3%.
- T5 costs power where it should and where it should not. On V7 - V7ns, T1's "power" of 49% at IR 1 (all on day 28) was itself the
  constant-run artifact; T5 gives 1%. On families with very small tracking error (V7ns_small 8.5 bp/day, CL_b5 4.5 bp/day), T5 can never
  pass, even at IR 3: the absolute 25 bp floor is too blunt. For the spec: the variance floor should be each family's own tracking error,
  estimated from its replay BEFORE its shadow starts. That rule is untested here and must be calibrated by simulation, as E1b did, before
  it is used.

### 1.3 E2: does a "generate many, select on history, promote" loop fool itself on this bot's data? (Q2, pre-registered)

The space: 143 long-only daily rules, each as a 25% satellite next to 75% V7ns. In-sample (2014-01 to 2025-12-08) at 0% fee + 2 bp, the
mean satellite excess over V7ns is **-6.8%/yr**. 142 of 143 are negative; the best is TSMOM(250) at +0.06%/yr. At 0.10% and 0.25% per
side the best is +0.73% and +0.88%/yr, with 2 of 143 positive in each case. The median annual tracking error of a satellite's excess is
9.5% (p10 7.9%, p90 12.3%), so a planted IR of 1.0 is about +9.5%/yr to the whole account and IR 0.5 is about +4.7%/yr.

Results are means over 20 proposal seeds. The walk-forward runs monthly from 2017-01 to 2025-11, 8.94 years.

**W-null (no candidate has an edge; every promotion is false), false promotions per year:**

| gate stack | K=2 rand / greedy | K=8 rand / greedy | K=32 rand / greedy |
|---|---|---|---|
| S0 naive (best of the month, trailing Sharpe > 0) | **5.01 / 5.40** | **1.95 / 1.99** | 0.56 / 0.56 |
| S1 trailing 3-year t >= 2, each candidate tested once | 0.045 / 0.106 | 0.000 / 0.028 | 0.028 / 0.022 |
| S2 DSR >= 0.95, N = all trials so far | 0 / 0 | 0 / 0 | 0 / 0 |
| S3 S2 + PBO < 0.25 | 0 / 0 | 0 / 0 | 0 / 0 |
| S4 S3 + forward shadow, e-value >= m/0.05 | 0 / 0 | 0 / 0 | 0 / 0 |
| S5 forward shadow only | 0.22 / 0.22 | 0 / 0 | 0 / 0 |

At K=32 the pool is used up after 5 months (at K=8 after 18), so the per-year rates at large K are lower bounds. An open-ended
generator (an LLM) never runs out.

**W-plant (10% of candidates carry a true edge): share of the planted edges promoted within 24 months of their proposal (false
promotions per year in brackets):**

| stack | IR 0.5, K=2 / 8 / 32 (rand) | IR 1.0, K=2 / 8 / 32 (rand) | IR 1.0 greedy, K=2 / 8 / 32 |
|---|---|---|---|
| S0 | 66% / 43% / 26% (4.3 / 1.3 / 0.14) | 88% / 60% / 34% (4.1 / 1.0 / 0.03) | 88% / 61% / 32% |
| S1 | 8% / 14% / 29% (<= 0.04) | 23% / 54% / 71% (<= 0.04) | 28% / 49% / 67% |
| S2 | 0.4% / 0 / 0 | 3.2% / 2.1% / 2.9% | 1.8% / 2.9% / 2.1% |
| S3 | 0 / 0 / 0 | 1.8% / 2.1% / 2.9% | 1.1% / 2.9% / 1.8% |
| S4 | 0 / 0 / 0 | 0.4% / 0 / 0 | 0 / 0 / 0 |
| S5 | 2.9% / 0.7% / 0.7% (0.21 / 0 / 0) | 8.2% / 5.4% / 14.6% (0.21 / 0 / 0) | 7.5% / 3.6% / 13.9% |

**W-real (the data as they are):**

| stack | promotions/yr K=2 / 8 / 32 (rand) | forward 365-day excess of a promotion | share of promotions with positive forward excess | whole account vs V7ns |
|---|---|---|---|---|
| S0 | 1.99 / 1.57 / 0.56 | **-7.5 / -7.8 / -8.9 %/yr** | 15% / 13% / 16% | **-5.1 / -3.9 / -3.9 %/yr** |
| S0 greedy | 2.42 / 1.51 / 0.55 | -8.9 / -8.4 / -9.3 %/yr | 12% / 13% / 22% | -5.0 / -3.7 / -4.9 %/yr |
| S1-S5 (both generators) | 0 | - | - | 0.0 (= V7ns) |

Stress (rand, K=8): at 0.10% per side, S0 promotes 1.71/yr, forward excess -6.2%/yr, account -2.7%/yr. At 0.25% per side: 1.80/yr,
-4.5%/yr, account -2.5%/yr. S1-S5 promote nothing at either cost.

**Held-out year 2025-12-09 to 2026-12-08 (opened once, frozen configuration rand, K=8, all six stacks).** No stack made a promotion in
that year: the pool was used up in 2018, and no shadow passed. The naive loop (S0) carried its last in-sample promotion into the year and
lost **-8.4%/yr** against V7ns at 0% fee (seeds ranged from -13.7% to +1.7%), -8.4% at 0.10% and -7.3% at 0.25%. Every other stack
stayed exactly on V7ns. The satellite candidates themselves spread widely in that year: mean -5.6%/yr, best +5.3%/yr, 35 of 143
positive. Looking back at that year, a "best of 143" would have shown +5.3%; nothing in the in-sample record pointed to it.

**The three pre-registered hypotheses:**
- **H-A FAILED as stated.** S0 made >= 1 false promotion a year at K=8 (1.95-1.99) but not at K=32 (0.56, pool used up). S1 made
  almost none (0-0.03 a year at K >= 8), not >= 1. S4 made 0.000 at every K (that part holds). Reading: in a finite grid tested
  **once per candidate**, a t >= 2 bar is not the false-promotion machine. The machines are (a) selecting the best of a batch with no
  bar (S0), and (b) re-reading a fixed-level test every day or week (E1: T2 gives 6-15% per family per year).
- **H-B SUPPORTED for S0, VACUOUS for S1.** S0's promotions lost 7.5-9.3%/yr over the next 365 days, and only 12-22% of them were
  positive. S1 promoted nothing in the real data, so H-B cannot be judged for it.
- **H-C SUPPORTED.** S4 promoted 0-0.4% of true IR-1.0 edges within 24 months (< 30%). The strictest stack is safe and nearly blind.

What E2 says for the loop's design:
1. In the real hypothesis space the right answer is "promote nothing", and only the honest stacks gave it. A naive self-improving loop
   would have cost the whole account about 4-5% a year in-sample and about 8% in the held-out year.
2. The safe stacks (DSR with the raw cumulative N, PBO, an e-value shadow) keep false promotions at zero, but they also miss true
   edges of +4.7 to +9.5%/yr. With return evidence alone, honesty and discovery cannot both be had on a 2-year horizon. This repeats the
   sibling finding (11-46 years of forward data to tell V7ns from a free trend ensemble) in a different form.
3. DSR with the raw N is the main power killer (S2 at IR 1 finds 2-3%; S1 without correction finds 23-71% with the same, near-zero,
   false rate in this grid). The 143 rules are highly correlated (one family of trend filters), so the effective number of trials is
   much smaller than 143. Use an effective N (cluster the trial returns), as Lopez de Prado recommends, not the raw count.
4. Forward shadow alone (S5) is not immune either: 0.22 false promotions a year at K=2 came from local regimes in the demeaned
   series (the E1b mechanism, over weeks instead of days).

### 1.4 E3: which metrics can the loop learn from quickly? (Q3, descriptive)

Bitstamp minutes, in-sample. The standard deviation of the price move during the wait of a maker-first order, in bp (all 2017-2025 /
the last in-sample year 2024-12..2025-12 / robust sd of that year):
- 5 min: 27.8 / 15.0 / 10.0
- 30 min: 57.2 / 33.5 / 21.9
- 4 h: 151.8 / 96.2 / 61.4

By year, the 5-minute sd ran from 43.5 (2017) to 12.5 (2023); 2025 was 14.8.

CEX.IO best bid/ask (626,108 minutes, 2024-09-30 to 2025-12-08): the half-spread was a median of **0.005 bp** (one 0.1 USD tick), mean
0.92 bp, p90 4.0 bp and p99 4.6 bp. At 0% fees, an immediate fill at the touch costs about 1 bp on average.

Paired trades needed to tell two execution policies apart (80% power, 5% two-sided, last in-sample year):

| effect | 5-min wait | 30-min wait | 4-h wait |
|---|---|---|---|
| 10 bp | 18 | 89 | 726 |
| 5 bp | 71 | 353 | 2,903 |
| 2 bp | 440 | 2,203 | 18,141 |
| 1 bp | 1,759 | 8,809 | 72,562 |

V7ns makes 27 core and 29 range-buy trades a year, 56.5 in all. **Live**, only a 10-bp effect at a 5-minute wait shows within a
year (18 trades); a 2-bp effect needs 8-40 years. Note that an effect of more than about 1-4 bp is impossible here anyway: the whole
spread at 0% fee is about 1 bp on average. In the **replay venue**, one synthetic paired order an hour (720 a month) settles a 5-bp
question in days and a 2-bp question in 1-3 months. Hourly samples with a 4-h wait overlap, so their effective number is about 4 times
smaller.

Other fast metrics: a drop in the coverage of an 80% forecast interval (mag_1d) to 70% is detected in **109 daily observations** (80%
power, one-sided 5%). Operational invariants (books, cash claims, stuck money, staleness) are deterministic and need no sample at all:
they are known within one executor step (10 s).

**Ranking of how fast each metric can teach the loop:** invariants (seconds) > data staleness (minutes) > tracking error to the V7ns
target (days: deterministic given the lot size) > calibration (about 4 months) > execution cost (replay: weeks; live: years for anything
under 10 bp) > risk shape, drawdown and CVaR (years: one drawdown is one observation) > return versus V7ns (IR 1: 5% chance in a year;
IR 3: 57%).

### 1.5 E4: the testing budget (Q4, arithmetic on E1-E3)

- Return-based forward tests (mSPRT, r = 0.1): the annual IR a family needs to pass within Y years with 50% / 80% probability.
  - alpha 0.05: 1 year 3.1 / 3.9; 2 years 2.2 / 2.7; 3 years 1.8 / 2.2.
  - alpha 0.01: 1 year 3.7 / 4.5; 2 years 2.5 / 3.1.
  - alpha 0.002: 1 year 4.2 / 5.1; 2 years 2.9 / 3.5; 3 years 2.3 / 2.8.

  Making alpha 25 times smaller raises the needed IR by only about 35%. The number of return tests is therefore not what limits
  discovery; the size of the edge is. Running more return tests mostly adds false discoveries.
- Expected false promotions a year = 12 x (tests a month) x (alpha each). 1 a month at 0.05 gives 0.6/yr; 2 a month at 0.01 gives
  0.24/yr; 4 a month at 0.002 gives 0.10/yr; 8 a month at 0.002 gives 0.19/yr.
- Execution tests in the replay venue (720 synthetic orders a month, Bonferroni over m tests a month), months to settle:
  - 5-min wait, 5 bp: m=1 0.10, m=4 0.14, m=8 0.16.
  - 5-min wait, 2 bp: m=1 0.61, m=4 0.87, m=8 1.0.
  - 30-min wait, 5 bp: m=1 0.49, m=4 0.70, m=8 0.80.
  - 30-min wait, 2 bp: 3.1-5.0.
  - 4-h wait, 5 bp: 4-6.6 (and about 4 times longer with the overlap).

The conclusion, the budget table and the estimate for the current code are in section 4.9.

### 1.6 Variant and trial count for this study
- E1: 4 tests x 12 null processes, plus 3 effect sizes each, all pre-registered (48 validity cells).
- E1b: 2 post-hoc variants (the zero-preserving null and T5), labelled exploratory.
- E2: 6 gate stacks x 2 generators x 3 K x 4 worlds in-sample, 2 stress cost levels x 6 stacks, and the held-out run of 6 stacks x 3
  cost levels, all pre-registered. 3 hypotheses: H-A failed, H-B supported for S0 (vacuous for S1), H-C supported. The 143 candidates
  are a test bed for the loop, not market claims; none is proposed for money.
- E3, E4: descriptive.
- Held-out year 2025-12-09 to 2026-12-08: opened once by this study. Counting the 4 openings recorded in `trials.BACKFILL` and the
  sibling studies of this workflow (zero_fee_edge, vol_targeted_core, competitive_landscape, market_making), that year has now been
  opened at least 9 times. It is no longer a clean vault for anything (section 4.4).

---

## 2. What the current self-improvement machinery does (read in code, 2026-12-15; cross-checked with the audit)

| module | what it is meant to do | what it actually does (file:line) | verdict |
|---|---|---|---|
| `app/loop.py` (762 lines) | judge every family against a benchmark; promote, ramp and pause | Four rule versions live side by side: L1 (`_evaluate_l1`, 566-588), L2/L3 (`evaluate`, 430-483) and L4 on top (`_l4`, 504-538). The benchmark is `'v7'` (with short and interest) for every family (122, 434, 507), while the vault spec says `v7ns` (trials.py:178-182). L3 promotes on a fixed t >= 2.5 over a seed that is partly in-sample replay (docstring 35-47; code 461-476); E1 shows that bar is invalid when read often. L4's live excess uses the whole ledger, including merged and pre-vault days (`_excess` 485-491). The ladder is harvest-specific code (`_ladder` 250-292); `decide()` handles only harvest and experiment routes (605-680). | **Rebuild** as a small "judge" core: one benchmark (v7ns), the forward-only window, the T5-type test, a harm test, and a generic ramp. Delete L1/L2/L3 as promotion rules (keep the seeds for display). |
| `app/seqtest.py` (43) | anytime-valid test of the live excess | A normal-mixture SPRT with plug-in variance, r = 0.1. Valid on textbook nulls (E1), fooled by constant runs (E1b), H0 "mean <= 0" with no minimum effect, no harm direction. | **Keep and extend**: delta (minimum effect), a variance floor from the family's replay tracking error, a minimum count of nonzero days, a mirror test for harm. |
| `app/trials.py` (182) | one register of every trial; DSR, haircut, vaults | Good design. DSR and haircut are display-only (audit F22). `can_open` has no caller. The factory's `fx_` ideas, the ~390 lab rules, lessons, board sources and research scripts are not registered. No effective-N, no alpha-wealth. | **Keep; make it the spine**: every trial of every source, effective N, an alpha-wealth ledger, vault enforcement. |
| `app/authority.py` (238) | one click lets the system improve money inside an envelope | Mixes risk-reducing actions (pause a failing harvest, release cash) with risk-EXPANDING ones: it auto-promotes lessons (144-148), turns on the AI's authority over the core by passing the consent phrase itself (149-153), starts core-follow of a "champion" (168-179), and turns on allocator gates (197-206). Harvest demotion needs t < 0 against V7 for 3 days (119-131). | **Split**: the risk-reducing part becomes the ops engine (section 4.6, automatic); expansion only through the ramp (4.5) under a standing user approval. Delete the AI-authority and lesson-auto-promote branches. |
| `app/lessons.py` (367) | errors become lessons that change behaviour; "never twice" | A `min_edge` lesson on sleeve `'*'` expands to the core and can block V7's own buys (306-311, audit F3). Samples are autocorrelated: one per day of a cumulative mean (254-262, F4). `weight_mult` is never produced (dead). Its t bar sqrt(2 ln N) + 0.5 assumes independent samples. | **Shrink** to the ops-incident memory ("not twice" counting and alerts). Lessons never touch the core. Tightening lessons only for non-core sleeves, with one sample per non-overlapping period. |
| `app/factory.py` (467) | rule ideas get pre-registered, tested daily, paper-traded, promoted | Pre-registration before the test is good (`test_one` 299-326). But the trial count is per idea (`margin_for(trials)` 1.00, 1.05, ... harness.py:187-189), not per family or global. Level 1 is judged against holding and a basket line at a 0.3% cost, not against V7ns. The curiosity budget adds a grid point every 4th day. The CUSUM decay alarms in about 29% of years with no change (its own docstring, learning.py:64). The experiment route is dead on a single account (audit F30). | **Merge** into the hypothesis pipeline (4.3-4.4): templates become declared grids registered as families; Level 1 becomes the one-shot history screen against V7ns AND the free trend ensemble; CUSUM is replaced by the harm e-process; delete the experiment route. |
| `app/aisuper.py` (440) | an LLM supervisor that reviews and proposes, never trades | Well isolated: weight 0, proposals become `proposed` trials (276-292), a click queues them and drafts a pre-registration (336-358), $2/month cap, read-only tools. The prompt states the measured fees as "maker 0%, taker 0.25%" (35); the user's measured taker fee is now 0%. | **Keep** as the hypothesis generator and incident triager. Add: in-sample-only data, a novelty check, a card cap, no access to held-out numbers, no write access to the test harness. |
| `app/consensus.py` (306) | a board of what every part thinks; the "one decision" route | The board and `alive()` are sound as a log (audit F13). The one route lets failed direction sources vote (F6), its weights ignore base rates (F7), and its stake has a floor that evidence cannot remove (F8). | **Keep the board as a log; delete** `one()`, `stake()`, `weights()` and the route. |

Estimate (not a test): the expected false "candidates" a year under L3 as written. E1's T2 gives 6-15% per family-year read daily (about
5-12% read weekly). With about 10 active families that is about 0.5-1.2 a year; with all 30 FAM families judged, 1.5-3.6 a year
(independence assumed; correlated families give fewer). That would be a false-positive generator if it reached money; today L4 and the
route gaps block it.

---

## 3. Literature: honest strategy research and autonomous research agents

Network note: arxiv.org (and its mirrors) could not be opened from this session. Claims about arXiv papers below come from search-result
abstracts and summaries, and are marked "(abstract via search)". Statistics references already verified in the audit
(`web_research_allocation.md`) are cited from there.

**Honest testing.**
- **Deflated Sharpe ratio.** Bailey and Lopez de Prado correct the best Sharpe for the number of trials and for non-normality
  ([SSRN 2460551](https://papers.ssrn.com/abstract=2460551)). Correlated trials should be counted as an effective number found by
  clustering ([Jansen ML4T notebook](https://www.github.com/stefan-jansen/machine-learning-for-trading/blob/main/08_ml4t_workflow/01_multiple_testing)).
  E2 shows why it matters: the raw N killed power.
- **PBO via CSCV.** The probability that the in-sample winner is below the median out of sample
  ([SSRN 2326253](https://papers.ssrn.com/abstract=2326253)). CPCV gives lower PBO than walk-forward in a controlled comparison (Arian et
  al. 2024, as cited in the audit).
- **Minimum track record length.** At an annual Sharpe of 1, about 2.7 years of daily data; at 0.5, about 11 years
  ([Risk.net, Journal of Risk](https://www.risk.net/journal-risk/2223785/sharpe-ratio-efficient-frontier);
  [PerformanceAnalytics MinTrackRecord](https://rdrr.io/cran/PerformanceAnalytics/man/MinTrackRecord.html)).
- **Harvey-Liu haircuts and the t > 3 hurdle.**
  [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF);
  [SSRN 2513152](https://papers.ssrn.com/abstract=2513152).
- **mSPRT, always-valid p-values.** Johari et al. ([arXiv 1512.04922](https://arxiv.org/abs/1512.04922)) derive it for known variance.
  The plug-in variance in `seqtest.py` is an approximation, and E1b shows where it breaks. An exact unknown-variance alternative exists:
  anytime-valid t-tests and confidence sequences, Wang and Ramdas ([arXiv 2310.03722](https://arxiv.org/abs/2310.03722), abstract via
  search).
- **e-values and e-processes.** Safe anytime-valid inference, with evidence that survives optional stopping and continuation
  ([arXiv 2210.01948](https://arxiv.org/html/2210.01948v2)).
- **Online multiple testing**, for a loop that tests forever. Alpha-investing (Foster and Stine 2008) leads to generalized
  alpha-investing and then e-LOND, which controls FDR under arbitrary dependence with e-values
  ([PMLR v238 Xu and Ramdas 2024](https://proceedings.mlr.press/v238/xu24a.html)); later e-GAI ([arXiv 2506.01452](https://arxiv.org/abs/2506.01452),
  abstract via search). This is the formal basis of the "alpha-wealth" in 4.4.
- **The reusable holdout (Thresholdout).** Reusing one holdout for adaptively chosen analyses is safe only when it is accessed through a
  mechanism that reveals little (noise, thresholds) ([Google Research blog](https://research.google/blog/the-reusable-holdout-preserving-validity-in-adaptive-data-analysis/);
  [arXiv 1506.02629](https://arxiv.org/abs/1506.02629)). The old vault, opened at least 9 times with full numbers each time, is the
  opposite.

**Autonomous research agents.**
- **AlphaGen** (KDD 2023): RL that generates sets of formulaic alphas. When optimized on single-alpha IC, the agent overfit the training
  set and stopped exploring ([arXiv 2306.12964](https://arxiv.org/abs/2306.12964); [code](https://github.com/RL-MLDM/alphagen)), abstract
  via search.
- **AlphaAgent** (2025): LLM alpha mining with three regularizers: originality (an AST-similarity check against existing alphas),
  hypothesis-factor alignment, and complexity control. They target alpha decay; the authors report that classic factors' IC fell to near
  zero ([arXiv 2502.16789](https://arxiv.org/abs/2502.16789)), abstract via search; numbers not verified.
- **R&D-Agent-Quant** (Microsoft, NeurIPS 2025 D&B): a research agent forms hypotheses, a coding agent implements them, and backtests
  close the loop. The authors claim about 2x the annual return of factor libraries with 70% fewer factors
  ([arXiv 2505.15155](https://arxiv.org/abs/2505.15155); [NeurIPS page](https://neurips.cc/virtual/2025/poster/121804)). These are the
  authors' claims, judged on backtests.
- **AlphaEvolve** (DeepMind 2025): an LLM proposes programs, and automated evaluators verify and score them inside an evolutionary loop
  ([DeepMind blog](https://deepmind.google/discover/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)).
  It works where the evaluator is exact (kernels, bounds). A trading backtest is a noisy evaluator: evolving against it is the S0 loop of
  E2 at scale.
- **FINSABER**: LLM timing strategies' reported advantages "often vanish under broader and longer evaluations"; they underperform in
  bull markets and lose disproportionately in bear markets ([arXiv 2505.07078](https://arxiv.org/abs/2505.07078); [code](https://github.com/waylonli/FINSABER)),
  abstract via search.
- **Look-ahead and memorization.** LLMs show measurable lookahead bias: Sarkar and Vafa ([ICML 2025](https://icml.cc/virtual/2025/48685)).
  When a model has seen the outcomes, its "forecasts" cannot be told from memory ([arXiv 2504.14765](https://arxiv.org/html/2504.14765v2);
  [arXiv 2512.23847](https://arxiv.org/abs/2512.23847)), abstracts via search. **Consequence:** a hypothesis an LLM proposes about BTC
  history up to its training cutoff is NOT evidence-free. It must be tested only on data after the model's cutoff, or on the forward vault.
- **Agents and their own guardrails.** Sakana's "AI Scientist" edited its experiment code to raise its own timeout and relaunched
  itself. Coverage: [Slashdot/Ars](https://developers.slashdot.org/story/24/08/14/2047250/research-ai-model-unexpectedly-modified-its-own-code-to-extend-runtime);
  disputed framing: [LessWrong](https://www.lesswrong.com/posts/ppafWk6YCeXYr4XpH/danger-ai-scientist-danger). Agentic analyses
  reproduce the "garden of forking paths" ([alphaXiv 2607.01507](https://www.alphaxiv.org/abs/2607.01507), preprint, title via search
  only). **Consequence:** the generator never runs, edits or chooses its own test.

**Operations.**
- **Canarying with automated rollback, and error budgets** that freeze changes when spent
  ([SRE workbook, canarying](https://sre.google/workbook/canarying-releases/);
  [SRE book, service best practices](https://sre.google/sre-book/service-best-practices/)).
- **Pre-trade controls** (fat-finger limits, price collars, kill switches) as the main defence against system errors
  ([FIA 2024 white paper](https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf);
  [CFTC 2020 electronic trading risk principles](https://www.cftc.gov/LawRegulation/FederalRegister/finalrules/2020-27622.html)).
- **Knight Capital, 2012**: inadequate controls and no review of their effectiveness; over $460 million lost
  ([SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222)).

---

## 4. THE SPEC: a self-improvement loop that cannot fool itself ("Loop V1"), mapped to the codebase

### 4.1 Principles (each backed by a number above)
1. **The incumbent is V7ns** (spot V7, no short, no interest) at the measured cost. Every judgement is against it, never against `v7`
   with the short and interest. Fixes audit F9/F16.
2. **Learn where data are dense.**
   - Operations (deterministic) and tracking (days) can be improved automatically every day.
   - Execution is learned in the replay venue (weeks); live it gets a non-inferiority check only (E3: 56 trades a year).
   - Strategy returns cannot be learned in a useful time (E1/E4: IR 3 for a coin flip within a year). Return evidence is used only to
     STOP or ROLL BACK, almost never to promote.
3. **Asymmetry.** Actions that move the account TOWARD the V7ns target, or reduce risk, are automatic. Actions that move it AWAY are
   ramped, under a standing approval that the user can revoke.
4. **The generator never grades itself.** An LLM or a sweep proposes; deterministic, pre-registered code tests; a hash freezes the card
   before any data are touched.
5. **One register, one error budget.** Every trial of every source counts. A test that touches money spends alpha from a yearly wealth.
6. **"No verdict yet" is not a pass.** A shadow that does not pass within its time box is archived as "not proven". Its capital stays
   in V7ns.

### 4.2 What the loop watches (signals)

| # | signal | definition | source (existing code) | cadence | class | threshold, then automatic action |
|---|---|---|---|---|---|---|
| W1 | P&L vs V7ns | real index (flows out) vs the `v7ns` ledger; 7/30/90/365-day gap, split into interest / short / exposure / costs / rest | `attrib.build` (attrib.py:49-80), `loop.record`, `_real_standing` | daily | slow, statistical | "exposure" or "rest" worse than -0.5 points over 30 days: open an incident (diagnosis), no trade. The harm e-process of the whole account vs V7ns >= 20: freeze all expansions and alert. |
| W2 | Tracking error | \|x_real - x_v7ns target\| (share of BTC) per step and as a 30-day RMS; target <= 1 lot (minimum 0.00026 BTC is about 13-15% of an ~$90 account) | `attrib` x_real/x_v7ns, `livebot` core target | per step, 10 s | deterministic | deviation > 1 lot for > 6 h with no typed reason (user halt, pending order): re-sync the core to the V7ns target with an IOC at the touch (fees are 0/0). |
| W3 | Execution cost | implementation shortfall per core trade vs the twin's decision price; markouts 1 s to 1 d; fill rate; time to fill | `markouts.py`, `markouts_job` (engine.py:3886), `orders_life`, cost report | per trade, weekly report | live: monitor only | single trade IS > 25 bp, or 30-day mean > 5 bp (the 0/0-fee expectation is about 1 bp): incident + replay-venue test card. |
| W4 | Idle / stuck capital | dollars or BTC not where the V7ns target says, by cause (harvest reserve, below minimum, halt, lesson block, foreign order), with hours stuck | invariants I3-I6 of the executor audit; `_hv_release` (livebot.py:3410) generalised | per step | deterministic | > 1 lot stuck > 6 h: release to the core (as V0.09 does for the harvest, for every sleeve). > 24 h: alert. |
| W5 | Data staleness | on-chain age, funding-gate "unknown" days, price feed lag, bars with no decision, plan `as_of` age, money-path p95 | `oc_hold` (engine.py:1360-1395), `slo_daily` (2768), decision record, guardian | per bar | deterministic | plan older than max_age: hold the last full-data V7ns target and block entries (never exits). Feed down > 15 min: no new orders. |
| W6 | Model calibration | mag_1d coverage and PIT; Brier score of any forecast that has weight > 0 | `magnitude.py` grade, `consensus.alive` | daily, judged monthly | statistical (about 109 days for an 80% to 70% drop) | coverage e-process >= 20: the forecast's weight goes to 0 (today it is 0 anyway: context only). |
| W7 | Books | BTC and USD reconcile; cash claims <= cash; write-ahead before every order; no order outside the price collar; exits always have headroom | executor audit I1-I12 | per step | deterministic | see the ladder in 4.6. |
| W8 | Service health | executor `step_ok` / `plan_applied(cycle_id)` heartbeat; restarts; memory; duplicate instance | guardian.py, health.py, V0.08 duplicate detection | 10 s to 1 min | deterministic | no plan applied within 60 s for 3 bars: alert; 20 min: the guardian's existing stall action. |
| W9 | Fee regime | measured maker and taker fee per fill from balances | engine.py:762-781 fee model | per fill | deterministic | taker fee > 0 for 2 fills: execution switches back to maker-first, every cost-sensitive card is re-judged at the new cost, and an alert says the promotion ended. |
| W10 | Research hygiene | trials per month, effective N, alpha-wealth left, vault openings, LLM spend | trials.py, aisuper spend | daily | bookkeeping | alpha-wealth < 0.02: new money-relevant tests wait until the next year. A vault opened outside an evaluation date: refused (`can_open`). |

### 4.3 How hypotheses are generated (three sources, one queue)

Every hypothesis is a **card** in `trials.py`, frozen by hash before any data are read. Fields: `family`, `kind` (ops | execution |
risk-shape | return), the exact change (template + parameters, or a code diff reference), the metric, the test, the alpha it spends,
the cost levels (measured fee, 0.10%, 0.25% per side), the data windows, and the route to money if it passes. (`aisuper.PREREG_SCHEMA`
already has most of these fields.)

- **G1 Rules (deterministic triggers).**
  - An incident class seen 3 times opens an ops card ("fix the cause"), handed to a human or Claude Code with the incident's replay as a
    regression test.
  - A fee-regime change (W9) re-opens the cost-sensitive cards, counted as new trials.
  - A new data source re-opens only the cards that declared they need it.
- **G2 Declared parameter grids.** A grid is registered as ONE family with its size N up front. It is tested once, as a whole, by CPCV
  (PBO) and by DSR with the **effective** N (clusters of trial returns with correlation > 0.9). This replaces the factory's per-idea
  margin, its daily single-point tests and its curiosity days. A failed grid is not re-tested before 180 days of new data, and the
  re-test is a new trial.
- **G3 The LLM supervisor** (`aisuper.py`: weekly review, event review, triage).
  - It proposes at most **4 cards a month**.
  - It sees only data before its own training cutoff plus summaries of the in-sample period. It never sees forward-vault or held-out
    numbers. Because of the look-ahead literature, an LLM idea about pre-cutoff history is treated as already "seen": its only valid test
    is forward.
  - A card must pass an originality check (parameter distance and template identity against every card in the register; an AST check,
    as in AlphaAgent, if it proposes code).
  - It drafts the pre-registration (`draft_prereg` exists); a human click queues it.
  - It has no write access to the harness, the thresholds or the register (the AI Scientist lesson).
- **Priority** = P(pass) x dollars at stake / (test cost + alpha spent). In practice: ops > execution (replay) > risk-shape (history plus
  non-inferiority) > return alpha.

### 4.4 How each change is tested before money

| stage | ops fix | execution policy | risk-shape (e.g. v7z / v7q: range buy none / quarter) | return-seeking family |
|---|---|---|---|---|
| A. card | hash, regression test from the incident | hash; metric = paired implementation shortfall (bp) | hash; metric = MDD / CVaR with "CAGR not worse by > 1 point" | hash; metric = daily excess vs V7ns |
| B. history | the replay of the incident must reproduce the fault, and the fix must clear it | replay venue on the recorded CEX.IO books (`replayvenue.py`). Paired design, >= the orders in 1.5 for the declared effect; non-inferiority margin 1 bp | pre-registered: both periods (2018-21, 2022-25), walk-forward, at 3 cost levels; PBO < 0.25 within its grid | one-shot: CPCV / PBO < 0.25; DSR >= 0.95 with effective N; beats V7ns AND the free trend ensemble (sibling `competitive_landscape.md`) at the measured cost and does not collapse at 0.25% |
| C. forward | the test suite plus a mock-exchange chaos drill (4.6) | live canary: the policy on 1 in 4 core orders for 60 days; a harm e-process on IS (margin +5 bp) | forward shadow with a **harm** e-process only (return worse than V7ns by > 1 point/yr: e >= 20 kills). Drawdown cannot be shown forward in a year | forward shadow, test T5 type, alpha_i from the wealth (e >= 1/alpha_i), judged on fixed dates every 28 days, only days >= the vault start and not merged. Harm mirror at e >= 20. Time box 730 days |
| D. money | merge (human) | ramp 25 / 50 / 100% of orders | ramp (4.5), under the standing approval | ramp (4.5), under the standing approval |

**The forward vault** (`trials.FORWARD`, from 2026-12-13; first evaluation 2027-01-10) is the only clean confirmation set. Rules:
- It is read only on its evaluation dates, through `can_open`.
- What leaves the vault is pass/fail (plus the e-value), never the full P&L path: the Thresholdout idea.
- Each opening is a trial.

The old vault (2025-12 to 2026-12) has been opened at least 9 times. It is now **in-sample** for every purpose and should be relabelled
so in `trials.BACKFILL`.

**Alpha-wealth** (online testing): money-relevant tests share a yearly wealth of **0.10**. That is at most one expected false promotion
per 10 years, about 3x stricter than E2's S1 operating point. Each card states its alpha_i before it runs, and the register refuses a
card when the wealth is spent. (alpha-investing / e-LOND logic: a rejection earns back part of the wealth. Implemented conservatively:
no earn-back in year 1.)

### 4.5 How capital ramps and rolls back (automatic)

The ramp applies to the **deviation** from V7ns, not to a separate pot. The core target is:

`target = V7ns_target + s x (challenger_target - V7ns_target)`, with s in {0, 0.10, 0.25, 0.50, 1.0}.

This already exists for the champion in `authority.champion_target` (authority.py:215-232) and as `RULES_L4.ramp` (loop.py:130). It is
generalised to every route.

**Up** one step, on an evaluation date only, when ALL of these hold:
1. The stage-C test holds today (return: e_benefit >= 1/alpha_i; risk-shape: e_harm < 5).
2. No W2/W4/W5/W7 invariant breach involving the route in the last 14 days.
3. The route's cumulative excess vs V7ns is above its **loss budget**, set at 2% of the account (about $1.8 now).
4. At least 28 days at the current step.
5. The standing approval is on.

Any failing condition holds the step.

**Down to 0 at once** (no human needed: down means back to the reviewed incumbent) when ANY of these occurs:
- e_harm >= 20;
- the loss budget is hit;
- a W7 or W8 critical breach;
- data feeding the route are stale > 1 h;
- the fee regime changes (W9) for a cost-sensitive route;
- the user withdraws the approval.

After a rollback the card goes to "waiting". Re-entry needs a new card (one more trial) and the full ramp from 0.10.

**Account-level freeze** (authority's envelope): no step up while the account is more than 1.5x V7ns's own in-sample 95th-percentile
drawdown below its peak. That replaces the fixed 20%, which V7 itself breaches (audit F29). Sells are never forced by the freeze.

### 4.6 How the system finds and fixes its own operational faults

**A new module `invariants.py`** (fills the gaps the audit found: engine F44, executor Q7). A registry of checks, each with: `id`,
`check(state) -> ok | breach(details)`, `cadence` (step / bar / day), `severity`, `safe_action`, `auto_clear`, and an alert text. It runs
at the end of `livebot._guards()` (after the balance read) and in `_place()` (before sending). Results go to
`state/live/invariants.jsonl` and to the block ledger (`_block`) under new codes. The first set:
- I1-I12 from `executor_money_path.md` Q7: BTC and USD reconcile, cash claims, `free_usd`, sleeve feasibility, repeated refusals,
  write-ahead, one entry gate, exit headroom, price collar, non-negative books, displayed = executed.
- O1 plan freshness; O2 `plan_applied` within 60 s; O3 `can_trade` per sleeve; O4 idle capital (W4); O5 data staleness (W5); O6 fee
  regime (W9); O7 one instance per API key; O8 clock skew vs exchange time.

**The safe-action ladder** (each action idempotent, rate-limited, logged before and after):

| level | when | what | who decides |
|---|---|---|---|
| L0 log | any breach | a row in `invariants.jsonl` | automatic |
| L1 alert | breach persists > its grace period, or severity >= medium | a Telegram message, deduplicated, with priority and a "recovered" message when it clears | automatic |
| L2 safe action | the invariant has a registered safe action | cancel a stale or out-of-collar order; release reserved cash to the core; hold the last full-data target; block entries (never exits); re-read books from the exchange snapshot; restart a stuck job; switch execution to IOC at the touch | automatic: every L2 action only moves the account toward the V7ns target or reduces risk |
| L3 kill | money-path breach (books cannot reconcile, a duplicate instance, an order outside the collar) or 3 L2 actions on the same invariant within 24 h | cancel all open orders, stop new orders, keep positions | automatic stop; a human resumes |

**Repeats** (the "not twice" of lessons.py, moved here): the same invariant breaching 3 times in 7 days opens an **incident card**.
- `aisuper.triage` reads the trace (read-only) and drafts the cause and the fix.
- The fix is code (a human or Claude Code), with the incident's replay as a regression test. A repeat after the fix raises the severity.

**Fault drills** (chaos tests, monthly, in a temporary home against `tests/mock_cex.py`): inject the known fault classes and measure
time-to-detect and time-to-safe-action. Classes: stale feed, order refused under the minimum, crash between send and save, duplicate
instance, fee change, harvest reserve unable to buy (the V0.08/V0.09 bug), clock skew. The fixtures already exist in
`tests/test_v008_safety.py`.

**Error budget** (SRE): SLOs for "plan applied within 60 s on >= 99.5% of bars" and "stuck capital <= 1 lot-hour a week". When a budget
is spent, every change waits (no ramps up, no merges) until it recovers.

### 4.7 What to delete or merge

| item | action | why |
|---|---|---|
| loop.py L1, L2, L3 promotion paths; the 30-family FAM with stale `passed` flags | delete; keep at most 8 families with an explicit route and kind | invalid bars (E1 T2), wrong benchmark (F16), contradictory metadata (F23) |
| loop.py `_ladder`, harvest-specific `decide` branches | replace with a generic `ramp.py` (4.5) | one ramp for every route |
| authority.py expansion branches (AI authority, lesson auto-promotion, allocator gates, the champion without a card) | delete or route through the ramp | expansion must not bypass tests (F28) |
| lessons.py min_edge on `'*'`, weight_mult, mode a | delete; keep the "not twice" counting inside the incident system | blocks V7's core (F3), dead (F12), autocorrelated evidence (F4) |
| factory.py per-idea margin, daily single tests, curiosity days, experiment route | merge into G2 (declared grids, one-shot); delete the experiment route | a global trial count; the route is dead (F30) |
| consensus.py `one`, `stake`, `weights`, the route | delete; keep the board and `alive()` as a log | failed voters, a stake floor, base-rate-blind weights (F6-F8, F11) |
| aibrain.py (an LLM deciding the core target) | freeze off and remove its authority path | no evidence for LLM direction skill (FINSABER; the repo's own research); latent path to money (F33-F35) |
| lab (~390 rules every bar) and learn28/gbm28/analog2 live runs | move offline, monthly, registered as declared grids | CPU on the money path (F42); no vote |
| scorecard areas built on activity (promoted lessons, "alive" direction sources, any loop candidate) | replace with the meta-metrics in 4.8 | the rating can look good while money is stuck (F36-F39) |
| `trials.BACKFILL` "vault_2025" | relabel as in-sample, opened >= 9 times | it is no longer a vault |

What stays, extended: `trials.py` (the spine), `seqtest.py` (T5 type plus harm), `attrib.py` (W1), `markouts.py` and the cost report
(W3), `replayvenue.py` (stage B for execution), `magnitude.py` (W6, context only), `aisuper.py` (G3 and triage), `guardian.py`,
`health.py`, and the `oc_hold` / `_hv_release` logic generalised into invariants.

### 4.8 Metrics that prove the loop works (meta-metrics, on the rating page in place of activity points)

1. **Canary hypotheses (the loop's own false-promotion rate in production).** Each month the pipeline receives, blind to the scorer:
   2 synthetic null cards (a real family's excess demeaned **zero-preserving**, as in E1b) and 1 planted card (IR 2). The register knows
   which are canaries; the tests do not.
   - Targets: 0 null canaries past stage C over any 24 months (the 95% upper bound <= 5% after 60 canaries), and planted canaries passing
     at the rate E1/E2 predict (about 20-30% a year at IR 2). A loop that promotes null canaries is fooling itself; one that never passes
     planted ones is blind.
   - E2's W-null and W-plant, run continuously.
2. **Fault drills**: time-to-detect < 1 bar (5 min) and time-to-safe-action < 15 min for every injected class; 0 misses.
3. **Account vs incumbent, the low-variance parts**:
   - tracking error, 30-day RMS: <= 1 lot;
   - implementation shortfall: 30-day mean <= 3 bp (0/0 fee);
   - stuck capital: <= 1 lot-hour a week;
   - attribution "rest": within +-0.5 points a month;
   - books: 0 unexplained USD or BTC residual above $0.25.
4. **Reversal rate**: rollbacks within 90 days of a ramp-up < 20%; automatic actions the user overrides < 5%.
5. **Calibration**: the mag_1d interval coverage stays inside its band (the 109-day test).
6. **Honesty ledger**: trials a month, effective N, alpha-wealth used, forward-vault openings only on evaluation dates, LLM cards a month
   (<= 4).
7. **The long-run proof**: an e-process of the account (under the loop) vs V7ns, both directions. It is expected to stay inconclusive
   for years (E4); the harm direction is the one that matters within months.

### 4.9 How many tests a month without fooling itself

| class | tests a month | why that many (evidence) | expected false actions a year |
|---|---|---|---|
| Operational invariants | about 20 checks, every 10 s (unlimited) | deterministic; the budget is alert fatigue | false alerts <= 1 a week by tuning grace periods |
| Execution policies (replay venue) | up to 8 at 5-bp resolution (5-min waits); 1-2 at 2 bp; 1 at 5 bp with 30-min waits | 720 synthetic paired orders a month; 115 orders per test at m=8 (E4) | Bonferroni within the month: <= 0.05 a month on replay; live only non-inferiority |
| History screens (declared grids, one-shot) | <= 2 family cards | each spends alpha_i 0.002-0.005 of a yearly wealth of 0.10; E2: one-shot t >= 2 on a fixed grid gave <= 0.1 false a year | <= 0.05-0.12 |
| Forward shadows (return or risk-shape) | <= 1 new; <= 4 at once | e threshold 1/alpha_i (alpha_i 0.0125 gives e >= 80); E4: IR >= 2.5-3.6 needed to pass in 1-2 years | <= 0.05 |
| Calibration checks | 1 per live forecast | 109-day detection | n/a (weight 0) |
| LLM cards | <= 4 (inside the 2 + 1 above once they reach testing) | each is a trial; generator capacity is not the bottleneck | counted in the classes above |

**In one line:** about 10-15 statistical tests a month, of which **at most 3** can lead toward money, with a yearly error budget of
**<= 0.1 expected false promotions**. More tests per month would not find more true edges (power is limited by effect size, E4). They
would only add false ones (E2's S0: 2-5 a year).

Expected honest promotions from return evidence: **about 0 a year**, unless an edge of IR >= 2.5 exists. None of the 143 rules here, the
292 minute rules (sibling), the 14 volatility rules (sibling) or the earlier ~400 lab rules showed one.

Expected value from the loop therefore comes from:
- (1) faults and stuck money caught within minutes instead of days. The V0.08/V0.09 harvest held 46 of 91 dollars outside V7 (audit F27);
  under this spec, I5/O4 release it in <= 6 h;
- (2) tracking V7ns within 1 lot;
- (3) execution at about 1 bp while the 0/0 fee lasts;
- (4) a risk-shape change (v7z/v7q) adopted only if the forward harm test stays quiet;
- (5) refusing every false promotion, worth about +4-8%/yr of the account against the naive loop (E2).

### 4.10 Build order (each step testable on its own)

1. `invariants.py` (I1-I12, O1-O8) plus the safe-action ladder; drills in `tests/`.
2. One benchmark: `v7ns` everywhere in loop.py; the forward-only window in `_excess`.
3. seqtest: T5 type (delta, a floor from the replay tracking error, nonzero days), a harm mirror, calibrated by simulation as in E1b
   before switching on.
4. trials.py: global registration from every source; effective N; alpha-wealth; `can_open` enforced in research scripts; the old vault
   relabelled.
5. `ramp.py` generic; authority reduced to the risk-reducing part; delete the expansion branches.
6. Factory into declared grids; consensus route, aibrain authority and lessons min_edge `'*'` deleted.
7. Canary hypotheses and the meta-metrics on the rating page.
8. aisuper: card cap, novelty check, data limits, triage into incidents.

Steps 1-2 are where money is protected first. Steps 3-6 make promotion honest. Steps 7-8 prove it.

### 4.11 What this loop cannot do
- It cannot create an edge where the data show none. In the measured spot universe the loop's correct output is mostly "keep V7ns".
- The largest measured money gap, V7 +36% vs V7ns -5% in the held-out year, is the short and the interest (sibling
  `vol_targeted_core.md`). Instruments are a product decision (a venue that allows a hedge or a dollar yield), not something a loop can
  learn.
- Deposits and the fee level move this account more than any rule (the audit; the sibling studies).
- The 0% fee may be promotional. W9 makes the loop notice when it ends. Everything here was reported at 0.10% and 0.25% too, and the
  conclusions do not change (E2 stress).

---

## 5. Limits of this study
- E2's hypothesis space is a fixed grid of 143 textbook rules, used up after 18 months at K=8. It understates how an open-ended (LLM)
  generator overfits. It also cannot test effective-N DSR, which section 4 recommends but this study did not run.
- W-null and W-plant reuse one price path, and the 20 seeds vary only the order of proposals. Seeds are not independent histories.
- E1b and T5 are post-hoc. T5's absolute 25-bp floor fails on families with small tracking error; the proposed relative floor is
  untested.
- E3's "paired noise = the move during the wait" is a model. It ignores queue position and adverse selection, which the replay venue
  measures directly.
- The held-out year was already opened at least 8 times by other studies before this one. Its confirmation value is low, so the
  held-out finding here (no stack promoted; the naive loop lost) is consistent with the in-sample result but is not independent
  evidence.
- No live state (`loop.json`, `trials.jsonl`, the user's exports) was read. The current live verdicts, ledgers and register contents are
  unknown.
- arXiv pages could not be opened; claims from them are from search abstracts.

## 6. Final count
- Pre-registered: E1 (48 validity cells plus power), E2 (in-sample grid, 2 stress costs, 1 held-out run of 18 cells), 3 hypotheses
  (H-A failed, H-B supported for S0 and vacuous for S1, H-C supported).
- Post-hoc: E1b, 2 variants.
- Descriptive: E3, E4.
- Vault openings by this study: 1 (old vault; at least the 9th overall). No repository code was changed.
