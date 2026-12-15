# Can the core beat V7 risk-adjusted by using what is predictable (volatility)?

Study notes. Scripts and raw outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/vol_core/`.
No repository code was changed. V7 is computed by the frozen code itself (`frozen/reverse_bot_v7.py`, loaded with importlib exactly as the engine does), fed by the bot's own minute store.


## תקציר (עברית)
- **השאלה:** האם אפשר לנצח את V7 בתשואה מותאמת סיכון בעזרת מה שכן ניתן לחזות, התנודתיות (תחזית HAR של magnitude.py)?
- **התשובה: לא.** 14 כללי כיוון חשיפה לפי יעד תנודתיות, נבחנו בקוד הקפוא של V7 עצמו, ב-walk-forward 2018-2025 ועם עמלה 0%. אף אחד לא ניצח את V7 הספוטי (V7ns): הפרש Sharpe -0.016 (טווח 90%: -0.094 עד +0.063, p=0.63). תחזית ה-HAR מנבאת תנודתיות טוב בהרבה מממוצע נע (מתאם 0.86 מול 0.79), אבל ברמת האסטרטגיה היא שווה אפס (הפרש Sharpe 0.000).
- **למה:** בביטקוין הימים הסוערים הם דווקא הימים הטובים ביותר בתשואה מותאמת סיכון (Sharpe של V7 הספוטי 1.90 בחמישון הסוער, 0.92 בחמישון הרגוע), ואין "אפקט מינוף" (מתאם +0.02). לכן הקטנת חשיפה כשהתנודתיות גבוהה חותכת את הרווחים הטובים. הירידה הגדולה של V7 (-65.5%, מרץ 2020) הגיעה משוק רגוע, ושום תחזית תנודתיות לא התריעה עליה מראש.
- **בלם ירידה:** מזיק (-14.5 נקודות CAGR בשנה, נכשל גם בשנה השמורה). **פסי איזון:** לא משנים כלום בעמלה 0%. **המינימום של 13$:** עולה ל-V7 רק 0.1-0.2 נקודות בשנה, כי היעדים של V7 זזים בצעדים של 25%.
- **השנה השמורה (12.2025-12.2026, נפתחה פעם אחת):** ביטקוין -47.8%, V7 +36.2%, V7 הספוטי -4.8%. ההפרש כולו הוא השורט (+38.5 נקודות) והריבית (+2.6). חשבון ספוט ב-CEX.IO לא מחזיק אף אחד מהם, ולכן "לנצח את V7" לא אפשרי בשינויי ליבה בספוט. זו שאלה של מכשירים (גידור/שורט ותשואה על דולר פנוי), לא של חיזוי.
- **השינוי היחיד בספוט עם תמיכה עקבית:** להקטין או לבטל את קניית הטווח (כמו מבחן 4 של V0.06). ב-2018-2025 הירידה המרבית יורדת מ-65.5% ל-49.0%, ה-Sharpe עולה ב-0.14 וה-CAGR עולה ב-2.5 נקודות. זה לא מובהק ונבדק כאן בדיעבד, ולכן ההחלטה צריכה לבוא מהרשומה החיה של v7z/v7q בצל, לא מהעברת כסף עכשיו.
- 35 ניסויים נספרו. הכול מדווח גם בעמלה 0.10% ו-0.25% לצד.

---

## 0. PRE-REGISTRATION (written 2026-12-13 22:30 UTC, before any variant was simulated)

Nothing below was changed after results were seen. Anything added later is marked "post-hoc".

### 0.1 Data and the V7 series
- Minutes: `data/hist/btc.sqlite` (Bitstamp BTC/USD, 2011-08-18 to 2026-12-09 04:43 UTC), read with `histstore.Store(ro=True)`, volume = satoshis / 1e8.
- Inputs to V7: `V.build()` of the frozen V3 module with its loader pointed at those minutes, `tfs=()` (as V7's own command line), on-chain from the frozen `frozen/cm_btc.csv` (ends 2026-05-24; after that the core runs without on-chain features, which is the engine's default "frozen" source).
- V7: `W7.simulate(...)` of the frozen V7 module. Funding for V7's short: Binance BTCUSDT funding (data/research_cache/funding, 2020-01..2026-11; 0 before, as V7 books 0 when it has none). Interest: frozen `rf_daily.csv` (forward-filled after 2025-12-19).
- V7ns = the bot's own control `CTRL['v7ns']`: the same call with `no_rf=True, short=0` (spot, no short, no interest).
- V8 candidate (`v7v`) = the bot's own `v8cand.make_vt` + `scale_bars` (20-day close-to-close vol, target 40%, down only), reported as a reference.
- Variants are produced by the same transformation the bot uses for V8 (`v8cand.make_vt`): the frozen `simulate` and `engine` source with a hook that replaces the core target after the short rule is computed, plus three new engine parameters (rebalance band, absolute minimum order, minimum order as a share of equity). With neutral settings the transformed code must reproduce V7 and V7ns exactly (checked before any variant is run; if not, the study stops).

### 0.2 Costs
- Base: 0% maker, 0% taker (measured on the account), plus 2 bp half-spread on every taker trade (core trades and range-bid exits). Range-bid limit fills keep V7's 5 bp trade-through rule.
- Stress: 0.10% per side and 0.25% per side (maker and taker), plus the same 2 bp.
- Every exchange setting enters V7 itself too (its range bid re-tunes on net trips), so V7, V7ns, B&H and the variants always share one cost scenario.
- V7's short sleeve keeps its frozen 0.10% per side perp cost.

### 0.3 Periods
- Simulation start 2014-01-01 (first full year with a HAR forecast, see 0.4), capital 1,000 USD (V7's default) unless stated.
- In-sample (IS): 2014-01-01 .. 2025-12-08.
- Held-out (HO): 2025-12-09 .. 2026-12-08 (the last 365 complete days), opened ONCE, after every IS decision below is fixed, in a single run that evaluates every family's IS-selected variant plus the baselines.
- Walk-forward inside IS: anchored, re-selection every 1 January from 2018 on, using 2014-01-01 .. 31 Dec of the previous year; the stitched out-of-sample track (WF-OOS) covers 2018-01-01 .. 2025-12-08 (about 8 years).
- Disclosure: the HO is not virgin. research_8.1 R1 (2026-11-14) evaluated a 20-day-vol-targeted V7 core on 2022-01-01..2026-11-08, and magnitude.py's vault used 2025-12-12..2026-12-08 for the volatility classifier. The HO is a fresh test only of the specific rules below.

### 0.4 The volatility forecast
- `magnitude.daily_rv` (root of summed squared 1-minute log returns per UTC day) and `magnitude.walk(D, h=1)['pred']` (the HAR level forecast: least squares on log rv, log 5-day mean, log 22-day mean; refit every 90 rows from 730 rows on). Only change: rows start 2012-01-01 instead of 2016-01-01 so forecasts exist from 2014 (same model, earlier start).
- Annualised: pred × sqrt(365). The forecast made with data to the close of day j-1 sets the scale for the decision at day j 00:05 (the same one-day shift as V7's own target).
- Control estimator (to tell whether forecasting adds anything): trailing 20-day realised vol from the same minutes, sqrt(mean(rv^2, 20 days)) × sqrt(365).

### 0.5 Variants (all spot: no short, no interest; long 0-100%)
E = V7's confirmed core target (the series V7 itself trades); the range bid on idle cash stays as in V7.

Family A, volatility target (14 variants):
- A-fixed: x = clip(E × s, 0, 1), s = sigma* / forecast; sigma* in {0.35, 0.50, 0.65, 0.80}; mode "down" (s capped at 1, like V8) or "two-sided" (s may exceed 1, so a partial V7 target can rise toward 100% when volatility is low). 8 variants.
- A-rel: sigma* = k × the trailing 365-day median of the forecast, k in {0.8, 1.0, 1.25}, both modes. 6 variants.
- Plus 1 control (A-ctrl): the IS-selected A rule with the trailing 20-day RV instead of the HAR forecast. Plus V8 (`v7v` spot version: same 20-day close-to-close rule as the bot, applied to V7ns) as a reference. Both counted as trials, neither can be selected.

Family B, drawdown brake (6 variants): x = E × m, m = f if the drawdown of the unbraked spot V7 paper account (V7ns, same costs) from its trailing 365-day peak, at the previous close, is >= d, else 1. d in {10%, 20%, 30%}, f in {0.5, 0}. (The brake reads the paper V7ns equity, not the braked account's own equity, so it cannot lock itself out after a loss; the bot already keeps that paper account.)

Family C, rebalancing bands (10 variants): V7 trades when |change| >= band × equity and >= the minimum order. band in {0, 0.02 (V7's), 0.05, 0.10, 0.20}, for two account settings:
- C-large: V7's own 10 USD minimum, 1,000 USD start (an account large against the minimum).
- C-small: minimum order = 13% of current equity at every trade (core and range bid): an account that stays near 100 USD with a ~13 USD minimum (worst case for tracking). Bands below 0.13 are expected to be identical here; they are still counted.

Family D, combinations (at most 4): the IS-selected members of the families that PASSED their IS gate, combined (A+B, A+C, B+C, A+B+C as applicable). Not run if fewer than two families pass.

Total trials registered: 14 + 1 + 1 + 6 + 10 + up to 4 = up to 36.

### 0.6 Metrics
Daily account values (the frozen engine's end-of-day marks). CAGR; Sharpe = mean/sd of daily simple returns × sqrt(365); Sortino = mean / sqrt(mean(min(r,0)^2)) × sqrt(365); MaxDD; Calmar = CAGR / |MaxDD|; time under water = share of days below the running peak and the longest spell (days); turnover (trades per year).
Confidence intervals: stationary (Politis-Romano) block bootstrap, mean block 20 days, 5,000 resamples, paired across strategies (same resampled days), 90% and 95% intervals.

### 0.7 Selection and gates
- Selection metric inside each family: Sharpe on the IS window available at the selection date (walk-forward), base costs.
- IS gate per family (A, B, C-large, C-small): the WF-OOS track (2018-01-01..2025-12-08) beats V7ns at the same account setting on Sharpe, one-sided paired bootstrap p below the Holm-Bonferroni level for 4 families (smallest p < 0.0125, then 0.0167, 0.025, 0.05), AND its Calmar is not lower than V7ns's (point estimate). D, if run, is a 5th test at 0.01.
- HO confirmation (sanity check, low power: one year): the IS-selected variant's Sharpe on the HO >= V7ns's AND its MaxDD no worse than V7ns's by more than 2 points.
- A family is recommended for paper/live adoption only if it passes the IS gate AND the HO confirmation AND stays at least as good as V7ns on Sharpe at the 0.10% stress cost.
- Secondary (reported, not a gate): the same comparisons against full V7 (with short and interest, which a spot account cannot hold) and against buy-and-hold.

### 0.8 Expectations written down before running
- A: Sharpe roughly equal to V7ns, lower MaxDD and lower CAGR (V8's R1 result and Cederburg et al. 2020 on real-time vol management). Two-sided mode may recover some CAGR. Prior that A passes the corrected gate: low (about 20%).
- B: likely to fail; V7's trend basket already de-risks in falls, a brake on top exits after the loss.
- C: differences tiny for C-large; C-small mostly measures what the minimum order costs.

---

## 1. Checks before any variant (2026-12-13 22:35 UTC)
- The transformed simulate/engine reproduces the frozen V7 and V7ns exactly with neutral settings: max |difference| of daily value 0.0 and identical ledgers, at 0% fees and at the original `cex` fees (`check_neutral.py`). One full V7 run over 2014-2026 takes ~1.2 s.
- V7 from 2014-01-01 with 1,000 USD: 1.50 M at 0% (+2 bp), 0.78 M at the bot's original CEX.IO setting (0.15% maker / 0.25% taker + 5 bp). V7ns: 0.60 M and 0.33 M. (Whole-period finals include the HO year and are given only as a sanity check of the build; no metric below uses the HO year until section 3.)
- HAR forecast quality (2014-2026, out-of-sample rows): corr(log forecast, log next-day RV) 0.862 vs 0.788 for the trailing 20-day RV; MSE on logs 0.096 vs 0.153. The HAR forecast is clearly the better forecaster of tomorrow's volatility.
- Found while computing the forecast (post-hoc note, the registered rules were NOT changed): in 2014-2017 the 1-minute Bitstamp RV is inflated by microstructure noise (median annualised 1-min RV 1.35 in 2014 and 0.72 in 2016, against 0.64 and 0.33 close-to-close). From 2018 on the two agree (0.77 vs 0.75 in 2018; 0.37 vs 0.39 in 2025). So the fixed targets in A de-risked 2014-2017 for noise, not risk. This affects only the early selection windows; the WF-OOS track is 2018+ where the forecast is clean.

## 2. In-sample results (2014-01-01 .. 2025-12-08), written before the HO was opened

### 2.1 Gates (WF-OOS 2018-01-01 .. 2025-12-08, paired stationary bootstrap, 5,000 resamples, mean block 20 days)
Difference = walk-forward track minus V7ns (C-small: minus V7ns with the 13% minimum). Brackets: 90% interval. p: one-sided, H0 "no improvement".

| Cost | Family | dSharpe [90%] | p | dCAGR pts [90%] | dMaxDD pts [90%] | Gate |
|---|---|---|---|---|---|---|
| 0% + 2bp | A vol target | -0.016 [-0.094, +0.063] | 0.63 | -1.8 [-7.5, +4.4] | -0.2 [-5.7, +4.9] | FAIL |
| 0% + 2bp | B DD brake | -0.149 [-0.309, +0.016] | 0.94 | -14.5 [-31.2, -2.1] | +2.5 [-7.9, +9.8] | FAIL |
| 0% + 2bp | C-large bands | -0.004 [-0.014, +0.007] | 0.70 | -0.3 [-1.2, +0.5] | -0.1 [-0.6, +1.0] | FAIL |
| 0% + 2bp | C-small bands | 0.000 (identical) | 1.00 | 0.0 | 0.0 | FAIL |
| 0.10% | A | -0.003 [-0.102, +0.101] | 0.52 | -3.0 [-11.6, +4.1] | +1.4 [-3.9, +8.5] | FAIL |
| 0.10% | B | -0.073 [-0.221, +0.081] | 0.79 | -9.7 [-25.9, +1.8] | +3.3 [-3.5, +12.6] | FAIL |
| 0.25% | A | -0.031 [-0.123, +0.061] | 0.71 | -4.5 [-13.3, +2.1] | +1.9 [-4.8, +8.3] | FAIL |
| 0.25% | B | -0.137 [-0.334, +0.057] | 0.88 | -14.1 [-32.0, -0.5] | -7.2 [-8.7, +12.9] | FAIL |
| 0.25% | C-large | +0.004 [-0.010, +0.018] | 0.30 | +0.2 [-0.8, +1.2] | +0.4 [-0.6, +1.4] | FAIL |

No family passes (the smallest p is 0.30 against a required 0.0125). By the registered rule, family D (combinations) is NOT run.

### 2.2 What each strategy did on the WF-OOS window (2018-01-01 .. 2025-12-08), base cost 0% + 2 bp

| Strategy | CAGR % | Sharpe | Sortino | MaxDD % | Calmar | Longest under water (days) | Ann. vol % |
|---|---|---|---|---|---|---|---|
| Buy and hold | 26.7 | 0.69 | 1.00 | -81.4 | 0.33 | 1045 | 66.3 |
| V7 (frozen: short + interest) | 61.4 | 1.21 | 1.81 | -65.5 | 0.94 | 497 | 50.4 |
| V7ns (spot benchmark) | 52.2 | 1.08 | 1.61 | -65.5 | 0.80 | 497 | 51.0 |
| V7ns, 13% minimum order | 52.1 | 1.08 | 1.61 | -65.6 | 0.79 | 497 | 51.0 |
| V8 as the bot runs it (v7v, with short) | 54.8 | 1.22 | 1.80 | -65.5 | 0.84 | 509 | 44.0 |
| V8 rule, spot | 47.0 | 1.09 | 1.60 | -65.5 | 0.72 | 509 | 44.5 |
| WF track A (HAR vol target) | 50.4 | 1.07 | 1.58 | -65.7 | 0.77 | 504 | 50.4 |
| WF track B (DD brake) | 37.7 | 0.93 | 1.36 | -63.0 | 0.60 | 535 | 45.7 |
| WF track C-large (bands) | 51.9 | 1.08 | 1.60 | -65.6 | 0.79 | 497 | 51.0 |

Individual Sharpe intervals are wide (V7ns 1.08, 95% [0.40, 1.82]; V7 1.21 [0.54, 1.94]; B&H 0.69 [-0.03, 1.45]); the paired differences above are the informative numbers.
"Share of days under water" is 93-97% for every strategy (a day at an exact new high is rare on daily marks); the longest spell is reported instead.

### 2.3 Full IS 2014-01-01 .. 2025-12-08 (all registered variants, base cost)
V7: CAGR 79.7%, Sharpe 1.37, MaxDD -65.5%. V7ns: 71.4%, 1.28, -65.5%. B&H: 49.3%, 0.93, -83.4%.
A (Sharpe order): fix80_down 1.33, fix65_down 1.33, fix80_two 1.31, fix50_down 1.31, fix65_two 1.31, fix50_two 1.30, rel125_down 1.30, rel100_down 1.29, fix35_two 1.26, fix35_down 1.26, rel80_down 1.25, rel80_two 1.22, rel100_two 1.21, rel125_two 1.19. The best A variants are the ones that scale least (target 80%); every "two-sided" relative variant is worse than V7ns (raising exposure when volatility is low hurts). CAGR falls monotonically with stronger scaling (fix35: 56.8% vs V7ns 71.4%).
B: dd10_f5 1.28, dd20_f5 1.28, dd30_f5 1.27, dd30_f0 1.23, dd20_f0 1.20, dd10_f0 1.16; every B variant has a lower CAGR (52.9-68.1%) than V7ns.
C-large: b10 1.284, b0/b2/b5 1.279, b20 1.271. C-small: b0..b10 identical 1.279 (the 13% minimum dominates), b20 1.271.
IS-selected members carried to the HO: A_fix80_down, B_dd10_f5, CL_b10, CS_b0 (identical to V7ns_small). Same selections at 0.10% and 0.25%.
Walk-forward picks (0%): A = fix80_two (2018, 2021), fix80_down (other years); B = dd30_f0 (2018) then dd10_f5; C-large = b10 every year; C-small = b0 every year.

### 2.4 Registered control: is the HAR forecast worth more than a trailing average? (A_fix80_down vs the same rule on the trailing 20-day RV)
2018+: Sharpe 1.126 vs 1.127, dSharpe -0.000 [-0.035, +0.034], p = 0.50 at 0%; -0.002 at 0.10%; +0.010 (p 0.36) at 0.25%. The better forecast (MSE 0.096 vs 0.153) is worth nothing at the strategy level.

### 2.5 Why (post-hoc diagnostic, no trial): next-day returns by quintile of the HAR forecast, IS
Relative quintiles (forecast / its trailing 365-day median), 2018-01-01 .. 2025-12-08, 1 = calmest:

| | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| BTC ann. mean % | 13.4 | -1.0 | 39.4 | 35.1 | 142.9 |
| BTC Sharpe | 0.25 | -0.02 | 0.70 | 0.47 | 1.67 |
| V7ns ann. mean % | 32.2 | 11.0 | 38.6 | 51.5 | 142.9 |
| V7ns ann. vol % | 34.8 | 34.9 | 40.4 | 57.1 | 75.2 |
| V7ns Sharpe | 0.92 | 0.31 | 0.96 | 0.90 | 1.90 |

Volatility targeting can raise Sharpe only if risk-adjusted returns are lower in volatile states. For BTC and for V7's spot core it is the opposite: the most volatile fifth of days has the BEST Sharpe (1.67 for BTC, 1.90 for V7ns), because bitcoin's volatile days are mostly its strong rallies (2017, 2020-21, 2024). There is no leverage effect: corr(today's return, tomorrow's change in log RV) = +0.02 (2014-2025) and +0.016 (2018+); in equities it is strongly negative, and Harvey et al. (2018) attribute the Sharpe gain of vol targeting in equities and credit to exactly that effect. With raw (not relative) quintiles the mean/variance ratio of V7ns does fall with volatility (4.39 -> 1.52, 2018+), but Sharpe is U-shaped (1.45, 1.07, 0.91, 1.09, 1.22), so scaling by 1/vol takes risk off in both the worst and the best states and nets to zero.
The largest drawdown of V7 and V7ns in the window (-65.5%, peak 2019-06-26, trough 2020-03-12, recovered 2020-11-05) came from a calm market into the March 2020 crash: the volatility forecast rose only after the crash had started, so A could not avoid it (A_fix80_down: -65.7%).

### 2.6 Other IS facts that bear on the goal
- The 13 USD minimum costs V7 almost nothing: V7ns with a minimum of 13% of equity at every trade has CAGR 71.3% vs 71.4% and the same Sharpe (1.28), with half the core trades (15 vs 29 a year). V7's targets move in 25-point steps, which a 100 USD account can execute. A continuous vol-scaled target, in contrast, could not be followed at 100 USD: most of its 100-200 daily adjustments a year are below 13% of equity.
- Zero fees are worth about 5 points of CAGR a year to V7 (IS 79.7% at 0% vs 74.5% at 0.25% per side), but not Sharpe (1.37 vs 1.34) over 2014-2025. Over the WF window the zero-fee V7 even has the deeper drawdown (-65.5% vs -55.8%): at 0% its range bid passes its own net-trip test more often and buys more dips with idle cash, which in March 2020 added exposure into the crash.
- V7's short sleeve and interest (V7 minus V7ns) added +9.2 points of CAGR and +0.13 Sharpe on the WF window (2018: -11.0% vs -38.2%; 2022: +48.3% vs +13.1%). That is the part of "V7" a CEX.IO spot account cannot hold; no spot overlay tested here recovers it.

---

## 3. Held-out year 2025-12-09 .. 2026-12-08 (opened once, 2026-12-13 ~22:55 UTC, `holdout.py`, guarded by a flag file)

BTC fell 47.8% in this year. Base cost 0% + 2 bp:

| Strategy | Return % | Sharpe | Sortino | MaxDD % | Longest under water (days) | dSharpe vs V7ns [90%] |
|---|---|---|---|---|---|---|
| Buy and hold | -47.8 | -1.13 | -1.49 | -55.6 | 328 | -1.17 [-2.19, -0.15] |
| V7 (frozen) | +36.2 | 1.32 | 2.17 | -19.9 | 78 | +1.28 [+0.17, +2.29], p 0.02 |
| V7ns | -4.8 | 0.04 | 0.06 | -30.8 | 110 | - |
| V7ns, 13% minimum | -3.4 | 0.08 | 0.11 | -30.0 | 110 | +0.04 [-0.00, +0.10] |
| V8 as the bot runs it (with short) | +25.9 | 1.00 | 1.56 | -18.7 | 78 | +0.96 [+0.15, +1.64] |
| V8 rule, spot | -3.4 | 0.08 | 0.11 | -29.7 | 110 | +0.04 [-0.01, +0.12] |
| A_fix80_down (IS-selected A) | -4.8 | 0.04 | 0.06 | -30.8 | 110 | 0.000 (never bound: forecast < 80% all year) |
| A-ctrl (rv20) | -4.8 | 0.04 | 0.06 | -30.8 | 110 | 0.000 |
| B_dd10_f5 (IS-selected B) | -11.2 | -0.20 | -0.27 | -28.3 | 167 | -0.24 [-0.69, +0.12] |
| CL_b10 / CS_b0 | -3.4 | 0.08 | 0.11 | -30.0 | 110 | +0.04 [-0.00, +0.10] |

HO confirmation (registered rule): A PASS only trivially (identical to V7ns: its volatility cap never bound in 2026, when the HAR forecast stayed near 38%), B FAIL, C-large PASS (+0.04, inside noise), C-small PASS (identical). Same verdicts at 0.10% and 0.25%: V7 +37.3% / +28.9%, V7ns -0.3% / -5.6%, B -0.3% / -9.7%.
Because no family passed the IS gate, none is recommended, whatever the HO said (registered rule 0.7).

Descriptive split of V7 minus V7ns with the bot's own control `v7n` (V7 without interest): in the HO year the short added +38.5 points and interest +2.6 points (0% fees); on the WF window the short added +8.2 points a year and interest +1.0.

---

## 4. Post-hoc checks (NOT pre-registered in this study; counted as trials 33-35)

The bot's own research_V0.06 test 4 had pre-registered "the range buy at a quarter size, or none, in spot V7" and found the range buy adds risk and no return (0.25% costs, from 2016). Re-checked here with the frozen engine at 0% fees, 2014 start, against V7ns, paired bootstrap (3,000 resamples):

| Window, cost | V7ns Sharpe / CAGR / MaxDD | no range buy (v7z) | dSharpe [90%], p | dMaxDD pts |
|---|---|---|---|---|
| IS 2014-2025, 0% | 1.28 / 71.4% / -65.5% | 1.36 / 68.6% / -60.4% | +0.08 [-0.06, +0.21], 0.16 | +5.1 |
| WF 2018-2025, 0% | 1.09 / 52.4% / -65.5% | 1.23 / 54.8% / -49.0% | +0.14 [-0.05, +0.31], 0.08 | +16.5 [-2.2, +20.7] |
| HO 2026, 0% | 0.04 / -4.8% / -30.8% | 0.17 / +1.4% / -18.4% | +0.13 [-1.10, +1.01], 0.34 | +12.4 |
| WF, 0.10% | 1.04 / 48.0% / -65.9% | 1.21 / 53.9% / -49.2% | +0.17 [-0.01, +0.35], 0.05 | +16.7 |
| WF, 0.25% | 1.09 / 50.4% / -58.8% | 1.19 / 52.4% / -49.5% | +0.10 [-0.08, +0.29], 0.16 | +9.4 |

A quarter-size range buy (v7q) sits between the two (WF 0%: Sharpe 1.20, MaxDD -53.5%). With the 13% minimum, v7z is the same or slightly better (WF Sharpe 1.23, MaxDD -48.2%).
Against full V7, v7z ties on Sharpe on the WF window (1.23 vs 1.21, dSharpe +0.015 [-0.21, +0.21]) with a much smaller drawdown (-49.0% vs -65.5%) but 6.8 points less CAGR; including the HO bear year V7 is ahead (Sharpe 1.20 vs 1.15, CAGR 58.6% vs 47.7%), because of the short.
Reading: the same sign in every window and cost (8 of 9 Sharpe differences positive), but no single window is significant after counting trials, and it was looked at after the HO was open. It is a corroboration of V0.06 test 4, not a new proof. Zero fees make the range buy trade more (380 vs 262 bids IS at 0% vs 0.25%) and it is the range buy, not the core, that bought into the March 2020 crash.

---

## 5. Trial count and history of this family
- This study: 32 registered variants run (A 14, A-ctrl 1, V8-spot reference 1, B 6, C 10; D not run because no family passed) + 3 post-hoc (v7z, v7q, v7z with the 13% minimum) = 35. Baselines (V7, V7n, V7ns, V7ns 13%-minimum, V8 as the bot runs it, B&H) are not counted as trials.
- Volatility scaling of V7's core has now failed three separate tests: research_8.1 R1 (V8 candidate, 20-day vol, 2026-11-14: lower final value, same Sharpe), research_V0.06 test 5 (forecast-range cap, approximate: IR -0.84 before the vault) and this study (HAR forecast, frozen engine, 14 rules, walk-forward, 0% fees: dSharpe -0.016, p 0.63).

## 6. Conclusions for the goal
1. **No.** Using the predictable part (volatility) does not make V7's core better risk-adjusted. The HAR forecast predicts tomorrow's volatility well (corr 0.86, clearly better than a trailing average), but no vol-target rule beat the spot V7 out of sample (best: dSharpe -0.016 [-0.094, +0.063]), and the better forecast was worth exactly nothing over the trailing average (dSharpe 0.000). Stronger scaling only cuts CAGR (target 35%: 56.8% vs 71.4% IS). "Two-sided" scaling (more exposure when calm) is worse still.
2. **Why:** bitcoin has no leverage effect (corr +0.02), and its most volatile fifth of days has its best Sharpe (BTC 1.67, spot V7 1.90, 2018-2025). Vol targeting takes risk off in V7's best states. V7's worst loss (-65.5%, March 2020) started from a calm market, which no volatility forecast flags in advance.
3. **The drawdown brake hurts** (WF: -14.5 points of CAGR [-31.2, -2.1], Sharpe -0.15) and failed the HO. Do not add it.
4. **Bands do not matter at 0% fees**, and the 13 USD minimum costs V7 about 0.1-0.2 points a year: V7's targets move in 25-point steps that a 100 USD account can execute (15 core trades a year instead of 29). No band change is needed. A continuous vol-scaled target could not be followed at 100 USD anyway.
5. **Where V7's lead really comes from:** the short sleeve (+8.2 points a year on 2018-2025, +38.5 points in the 2026 bear year) and interest on idle cash (+1.0 / +2.6). A CEX.IO spot account holds neither, so "beat V7" is not reachable with spot overlays of the core; the fair benchmark for the real account is V7ns, and closing the gap to V7 is a question of instruments (a short or hedge, and yield on idle USD), not of prediction. Any such route needs its own pre-registered test with basis, margin and liquidation modelled (V7's short model ignores them).
6. **The one spot change with consistent support** is to shrink or drop the range buy (V0.06 test 4, corroborated here at 0% fees: WF MaxDD -49.0% vs -65.5%, Sharpe +0.14, CAGR +2.5). It is not proven (p 0.05-0.16 per window, post-hoc here). The bot already runs `v7q`/`v7z` in shadow; the right step is to let that forward record decide under the loop's rules, not to switch money now.
7. Keep the HAR forecast as context (risk card, limit-order distances, the range buy's level), not as an exposure dial. Retire the idea of promoting V8 (`v7v`) on the spot account: its spot version adds nothing (WF Sharpe 1.09 vs 1.08, CAGR 47.0% vs 52.2%).

## 7. Limits
- The HO year was partly seen before (research_8.1 R1, the magnitude vault), and it is one bear year: an HO Sharpe difference needs to exceed about 1.0 to be distinguishable from zero.
- 2014-2017 1-minute RV is noise-inflated (section 1), which biased the early selection windows of the fixed-target rules toward more scaling.
- The engine's daily decision is at 00:05 UTC at the 5-minute close plus 2 bp; real fills on CEX.IO (spread, partial fills, the minimum's rounding) are not modelled beyond the minimum-order rule; walk-forward tracks stitch daily returns of full-period runs (no switching trade at year boundaries).
- On-chain inputs end 2026-05-24 (frozen file), so the core ran in the engine's reduced mode for the last half of the HO, as the live bot does by default.
- Web: Harvey et al. (2018) find vol targeting raises Sharpe for equities and credit through the leverage effect and is negligible for other assets ([Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf), [Man Institute summary](https://www.man.com/insights/the-impact-of-volatility-targeting)); Cederburg et al. (2020, JFE) find real-time volatility-managed portfolios generally lose to unscaled ones out of sample ([authors' PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf)). No peer-reviewed out-of-sample, after-cost study of BTC volatility targeting was found (also noted in the audit's web report); crypto evidence found is backtests, mostly on momentum portfolios ([Springer 2025](https://link.springer.com/article/10.1007/s11408-025-00474-9), [practitioner backtest](https://www.advisorperspectives.com/commentaries/2025/11/02/client-portfolios-cant-stomach-ride-considered-crypto)). Read from search summaries; the full texts were not opened.

## 8. Files
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/vol_core/`: `common.py`, `build_inputs.py` (inputs from the store), `lib.py` (frozen V7 + hook), `check_neutral.py`, `har.py`, `run_is.py`, `analyze_is.py` (+ `analyze_is.log`), `diag.py`, `run_ctrl.py`, `holdout.py` (+ `HO_OPENED`), `decomp.py`, `rangebid.py`, `rangebid_boot.py`, `v7z_vs_v7.py`; data `I.pkl`, `F.pkl`, `trips.pkl`, `vol.pkl`, `eq_all_v2.pkl`, `is_results.pkl`, `ho_results.pkl`.
