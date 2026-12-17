# What "competitive" means for a BTC bot, and what the best systems do that this one does not

Study notes, 2026-12-13. Author: research subagent (workflow "goal-directed competitive research").
Scripts and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/competitive/` (scripts/, out/, docs/).
No repository code was changed.

Status: COMPLETE. Part A's pre-registration (A.1-A.8) was written before any benchmark rule was run; A.9 was written before the held-out year was opened; A.10 after the single opening.

## תקציר (עברית)
- **מה זה "תחרותי" במספרים:** בדקתי על אותם נתונים ואותן עלויות של הבוט 6 כללים "חינמיים" שכל בוט קוד פתוח מריץ (ממוצע 200, חציית 50/200, מומנטום רב-טווחי, דונצ'יאן 20/10, אנסמבל דונצ'יאן, יעד תנודתיות), בלי שום התאמת פרמטרים, עם רישום מראש ושנה שמורה שנפתחה פעם אחת. הרף של בוט חינמי טוב על ביטקוין ספוט ב-2014-2025: **Sharpe בערך 1.2-1.35 וירידה מרבית של 49%-60%**, מול החזקה 0.93 ו-83%.
- **התוצאה המרכזית (שלילית):** האסטרטגיה הספוטית של הבוט (V7ns) מנצחת החזקה (p=0.005), אבל **לא ניתן להבדיל בינה לבין אנסמבל מגמה חינמי**: Sharpe 1.28 מול 1.35 (מומנטום) ו-1.28 (דונצ'יאן), עם ירידה מרבית עמוקה יותר (-65.5% מול -48.8%). בשנה השמורה (ביטקוין -47.8%) ארבעה מכללי המגמה סיימו בין +2.6% ל-5.4%- עם ירידה של 9%-18% (חציית 50/200 הפסידה 43%, ויעד התנודתיות 49%); V7ns סיים ב-4.8%- עם ירידה של 30.8%-.
- **כמה זמן לוקח להוכיח שהבוט טוב יותר:** גם אם היתרון אמיתי, צריך 11 עד 46 שנים של רשומה חיה כדי להגיע ל-t=2. לכן "תחרותי" לא יכול להימדד ברווח בטווח שחשוב למשתמש; הוא נמדד בעלות לעסקה, סטייה מהיעד, כסף תקוע, זמינות, שליטה בירידה וספרים נכונים.
- **מה הטובים עושים שהבוט לא:** (1) **מכשירים**: גידור/שורט ותשואה על דולר פנוי. בשנה השמורה V7 (עם שורט וריבית) +36.2% מול V7ns -4.8%: זה הפער הכספי הגדול ביותר שנמדד, והוא לא בא מחיזוי. (2) **אמינות נתיב הכסף**: יומן אירועים עם fsync, התאמה של דולר וביטקוין בכל צעד, תהליך כסף נפרד (Nautilus, Freqtrade). (3) **שליטה מהטלפון** (פקודות טלגרם דו-כיווניות; כאן טלגרם רק שולח). (4) **מדד מול בוט חינמי** (אין כאן אנסמבל מגמה כמדד).
- **במה הבוט מקדים את כל הקוד הפתוח:** מודל עלויות כן (Freqtrade לוקח עמלה גרועה ולא מדמה מרווח או החלקה בכלל), רישום ניסיונות וכספת, רישום מראש, עמלה נמדדת, זירת ריפליי, מפקח AI מופרד מהכסף.
- **מה בנוי יותר מדי:** שכבת החיזוי והלמידה (ML, ~390 כללי מעבדה בכל נר, קונצנזוס, מפעל, זירה, מוח AI, תרחישים, מטבעות ומרג'ין על נייר) ו-46 דפים, מול חשבון שההחלטות האמיתיות שלו באות מאסטרטגיה קפואה אחת.
- **לא כדאי להוסיף:** hyperopt, שוק אסטרטגיות, עוד גריד/DCA, LLM שבוחר עסקאות (ב-Alpha Arena 4 מתוך 6 מודלים הפסידו, GPT-5 הפסיד 63% ב-17 יום).
- **הצעה ל-8/10 בכל תחום:** טבלה בחלק E, עם יעד שאפשר לבדוק תוך שבועות לכל תחום, ויעד רווח ארוך טווח שנמדד מול החזקה ומול האנסמבל החינמי.

## Summary (English)
1. **The competitive bar, measured**: six canonical free-bot rules, textbook parameters, same data and costs as the bot, pre-registered, held-out year opened once. Over 2014-2025 a good free bot gets Sharpe 1.2-1.35 and MaxDD -49% to -60% on BTC spot (holding: 0.93, -83%). Single filters (SMA200, golden cross) and vol targeting do not beat holding; multi-lookback ensembles do (only TSMOM passes Holm).
2. **Main negative result**: the bot's spot strategy V7ns beats holding (dSharpe +0.35, p = 0.005) but is **not distinguishable from a free trend ensemble** (vs TSMOM -0.07, vs Donchian ensemble 0.00; H2 failed for all six rules, at all three cost levels). It has higher CAGR (71% vs 52-65%) and deeper drawdowns (-65.5% vs -48.8%). In the held-out bear year (BTC -47.8%) four of the trend rules ended between +2.6% and -5.4% with 9-18% drawdowns (the golden cross lost 43%, vol targeting 49%); V7ns ended -4.8% with a -30.8% drawdown.
3. **Proof horizon**: even if real, V7ns's in-sample edge over the free rules (IR 0.30-0.59) needs 11-46 years of forward data for t = 2. "Competitive" must therefore be judged on low-variance operational metrics, with return tracked against holding and the free ensemble over the long run.
4. **Gaps vs the best systems**: instruments (hedge/short, USD yield: the largest measured dollar gap, V7 +36.2% vs V7ns -4.8% in the held-out year), money-path reliability (event log, USD reconciliation, process separation), two-way phone control, a free-bot benchmark.
5. **Where the bot leads the open-source field**: honest per-size costs (Freqtrade's backtester has no spread or slippage model at all), trial register and vault, pre-registration, measured fees, replay venue, an LLM kept away from money.
6. **Over-built**: the prediction/learning stack and the UI page count. **Do not add**: hyperopt, a marketplace, more grids, LLM trade picking.

---

## Part A. PRE-REGISTRATION: the quantitative "competitive bar" for a single-asset BTC spot bot

Written 2026-12-13 ~22:50 UTC, before any of the rules below was simulated. Nothing in this part is edited after results; later additions are marked "post-hoc".

### A.1 Question
What do the canonical, published, free-to-run rules that every open-source or exchange bot can run (trend filters, breakouts, volatility targeting) achieve on BTC spot, on the same data and cost model as this bot, and is the bot's own spot strategy (V7ns: frozen V7 without short and without interest, the series the bot already uses as its fair benchmark) distinguishable from them? "Competitive" is defined as: beats buy-and-hold AND beats what a free bot with a published rule gets, risk-adjusted, after costs.

### A.2 Data and timing
- Bitstamp BTC/USD 1-minute bars from `data/hist/btc.sqlite` (read-only, `histstore.Store(ro=True)`).
- Daily close = last 1-minute close of each UTC day. Signals use closes up to and including day d. The trade for day d+1 executes at the close of the 1-minute bar 00:05 UTC of day d+1 (the same decision time as V7). Equity is marked at each day's close, so the series align day by day with the sibling study's end-of-day V7ns marks (`goal_research/vol_core/eq_all_v2.pkl`, columns `V7ns`, `BH`, cost keys `cex0`/`cex10`/`cex25`), which are reused, not recomputed.
- Long-only, 0-100% BTC, the rest USD earning 0.

### A.3 Rules (published or textbook parameters, fixed now, nothing fitted)
- BH: buy at the 2013-12-31 close, hold.
- R1 SMA200: in (100%) if C_d > SMA200_d, else out.
- R2 Golden cross: in if SMA50_d > SMA200_d.
- R3 TSMOM ensemble: position = mean over L in {7, 14, 28, 56, 112, 224} days of 1[C_d > C_{d-L}] (steps of 1/6).
- R4 Donchian 20/10 (Turtle system 1, on closes): enter when C_d > max(C_{d-20..d-1}); exit when C_d < min(C_{d-10..d-1}); else keep the state.
- R5 Donchian ensemble: mean of six Donchian(N, N/2) state machines, N in {10, 20, 40, 80, 160, 320} (inspired by the ensemble in Zarattini, Pagani, Barbon 2025; their exact parameters could not be read because the host is blocked, so this is my own fixed version).
- R6 Volatility-targeted hold: position = min(1, 0.50 / sigma30_d), sigma30 = standard deviation of the last 30 daily log returns x sqrt(365).
- Account realism (primary versions): the fractional rules R3, R5, R6 trade only when |target - current| >= 0.13 of equity (a ~13 USD minimum on a ~100 USD account) or when the target is exactly 0 or 1 and the position differs. Secondary versions R3u, R5u, R6u trade every change.

### A.4 Costs (per side, every trade is a taker trade)
- Z (measured): fee 0% + 2 bp half-spread.
- S10: 0.10% + 2 bp. S25: 0.25% + 2 bp.
- Cost on a rebalance = |change in position| x equity x (fee + 0.0002).
- The V7ns series from the sibling study uses the same three settings (its `cex0`, `cex10`, `cex25`).

### A.5 Periods
- IS-full: 2014-01-01 .. 2025-12-08 (the sibling's in-sample window). Since no parameter is fitted here, this is out-of-sample with respect to fitting, but not with respect to publication (the rules are known because they worked historically).
- IS-WF: 2018-01-01 .. 2025-12-08 (the sibling's walk-forward window), reported for comparison.
- HO: 2025-12-09 .. 2026-12-08, the last 365 complete days, opened ONCE for these rules after the IS results are written. Disclosure: the same year was already opened by the sibling studies (V7ns, BH and V7 HO results are public there), so it is fresh only for R1-R6.

### A.6 Hypotheses, metrics, thresholds
- Metrics: CAGR, Sharpe (mean/sd of daily simple returns x sqrt(365)), Sortino, MaxDD, Calmar, share of days in the market, trades per year, longest time under water.
- H1 (do free rules beat holding?): for each of R1-R6, Sharpe(rule) - Sharpe(BH) > 0 on IS-full at Z. One-sided stationary block bootstrap of daily returns (mean block 20 days, 5,000 draws), paired. Holm-Bonferroni across the 6 rules at alpha 0.05.
- H2 (is V7ns better than a free rule?): for each of R1-R6, Sharpe(V7ns) - Sharpe(rule) > 0 on IS-full at Z, same bootstrap, Holm across 6 at 0.05. V7ns counts as "clearly better than free baselines" only if H2 passes against all six.
- H3 (held-out, descriptive, low power): each rule's HO return, Sharpe and MaxDD next to BH and V7ns. Sign check only: MaxDD shallower than BH and return not below BH.
- Robustness: all of the above repeated at S10 and S25 (reported, not separately corrected).
- Trial count: 6 primary rules + 3 unbanded secondary versions = 9 variants. Cost levels are not selections. Anything added later is counted in section A.9.

### A.7 Expectations written before the run
Trend rules should cut MaxDD from about -83% (BH) to roughly -50% to -60%; Sharpe should be similar to or a little above BH (about 1.0-1.3). V7ns (IS Sharpe 1.28, MaxDD -65.5% in the sibling study) is expected to be in the same range as the best trend rule, so H2 is expected NOT to pass. If that happens, the honest reading is that the bot's money strategy is not yet distinguishable from a free 200-day-average bot, and "competitive" has to come from somewhere else (instruments, execution, cost, uptime), not from more prediction work.

### A.8 Known biases
- Publication bias: these rules are famous because they worked on past data, including BTC.
- Bitstamp 2014-2016 daily closes come from thin minutes; daily closes are less affected than minute rules.
- No interest on cash (spot account on CEX.IO); with interest the trend rules would look better in bear years.

### A.9 In-sample results (written before the held-out year was opened)

Run: `scripts/bench.py is`, log `out/bench_is.log`. One simulator bug was found and fixed after the first IS run and before the held-out year was opened: a buy subtracted the cost after spending the full amount, so cash went slightly negative (a 0.02%-0.27% leverage) and the S10/S25 binary rules logged tiny spurious "re-balance" trades. After the fix every IS number moved by at most 0.01 Sharpe and 0.3 points of CAGR; the first log is kept as `out/bench_is_v1_cashbug.log`. No rule, parameter or threshold was changed. Variant count stays 9.

IS-full, 2014-01-01 .. 2025-12-08, cost Z (0% fee + 2 bp half-spread). V7ns and the sibling's BH are the sibling study's series; my own BH matches it (Sharpe 0.93 both, CAGR 49.7 vs 49.3).

| Strategy | CAGR % | Sharpe | Sortino | MaxDD % | Calmar | Longest under water (days) | Time in market | Trades/yr |
|---|---|---|---|---|---|---|---|---|
| BH | 49.7 | 0.93 | 1.37 | -83.4 | 0.60 | 1,085 | 100% | 0 |
| **V7ns (bot's spot strategy)** | **71.4** | **1.28** | 1.91 | -65.5 | **1.09** | **698** | n/a | ~29 core |
| R1 SMA200 | 50.5 | 1.04 | 1.56 | -67.1 | 0.75 | 1,095 | 60.5% | 7.4 |
| R2 golden cross 50/200 | 41.4 | 0.90 | 1.33 | -72.9 | 0.57 | 1,096 | 61.4% | 2.0 |
| R3 TSMOM ensemble (13% band) | 65.0 | **1.35** | 2.14 | -59.9 | 1.08 | 771 | 58.7% | 128 |
| R4 Donchian 20/10 | 51.9 | 1.21 | 1.93 | -55.5 | 0.93 | 1,099 | 41.1% | 14.2 |
| R5 Donchian ensemble (13% band) | 52.6 | 1.28 | 2.02 | **-48.8** | 1.08 | 1,081 | 46.2% | 47 |
| R6 vol target 50% (13% band) | 42.2 | 0.94 | 1.38 | -71.4 | 0.59 | 891 | 81.2% | 14.8 |
| R3u / R5u / R6u (no band) | 65.0 / 51.8 / 38.7 | 1.35 / 1.27 / 0.90 | | -59.3 / -49.8 / -71.7 | | | | 284 / 270 / 237 |

H1 (rule beats BH on Sharpe, Holm over 6): **only R3 passes** (dSharpe +0.418 [90% +0.170, +0.664], p = 0.0042 < 0.0083). R5 +0.350, p = 0.022 (fails the second Holm step, 0.010); R4 +0.283, p = 0.098; R1 +0.102, p = 0.30; R2 -0.033; R6 +0.015.
H2 (V7ns beats the rule, Holm over 6): **fails against all six.** V7ns minus R3 = -0.068 [-0.305, +0.169], p = 0.71; minus R5 = -0.000 [-0.252, +0.258]; minus R4 = +0.067, p = 0.39; minus R1 = +0.248, p = 0.096; minus R6 = +0.335, p = 0.013; minus R2 = +0.383, p = 0.019 (smallest p 0.013 > 0.0083). Reference: V7ns minus BH = +0.350, p = 0.005.

Same at stress costs (IS-full): S10 V7ns 1.23 / R3 1.29 / R5 1.26 / BH 0.93; S25 V7ns 1.24 / R3 1.21 / R5 1.22 / BH 0.93. H1 passes for nothing at S10 or S25 (R3 p = 0.010 and 0.033); H2 fails for all six at both.

IS-WF 2018-01-01 .. 2025-12-08 (the window where the sibling's walk-forward results live), Z: BH 0.69 / -81.5%; V7ns 1.08 / CAGR 52.2 / -65.5%; R3 0.96 / 36.2 / -53.6%; R5 0.91 / 28.9 / -48.8%; R4 0.86; R6 0.75; R1 0.65; R2 0.58. No H1 pass, no H2 pass (smallest H2 p: R2 0.014). At S25: V7ns 1.08, R3 0.80, R5 0.84 (V7ns trades less, so it keeps more under a fee).

Reading of the in-sample part:
1. The bar a free bot sets on BTC spot is about **Sharpe 1.2-1.35 and MaxDD -50% to -60% over 2014-2025** (TSMOM or Donchian ensembles, textbook parameters, no fitting), against BH's 0.93 / -83%. Simple single-filter rules (SMA200, golden cross) and vol targeting do NOT beat holding on BTC. Only the multi-lookback ensembles do.
2. The bot's money strategy (V7ns) is in the same group: higher CAGR (71% vs 52-65%), similar Sharpe, deeper MaxDD than the Donchian ensemble (-65.5% vs -48.8%), shorter time under water. It is not statistically distinguishable from a free TSMOM/Donchian ensemble. It does beat holding.
3. Zero fees matter mostly for the high-turnover ensembles (R3 loses 0.14 Sharpe and 10 points CAGR from Z to S25); V7ns loses 0.04.

### A.10 Held-out year (2025-12-09 .. 2026-12-08), opened once (`scripts/bench.py ho`, log `out/bench_ho.log`, flag `out/HO_OPENED`)

BTC fell 47.8% in this year. Cost Z:

| Strategy | Return % | Sharpe | MaxDD % | Longest under water (days) | Time in market | H3 sign check (MaxDD shallower AND return >= BH) |
|---|---|---|---|---|---|---|
| BH | -47.8 | -1.12 | -55.6 | 328 | 100% | - |
| V7ns (sibling, already public) | -4.8 | 0.04 | -30.8 | 110 | n/a | yes |
| R1 SMA200 | **+2.6** | 0.23 | -17.6 | 78 | 23.3% | yes |
| R2 golden cross | -43.0 | -2.05 | -48.2 | 78 | 23.8% | yes (barely) |
| R3 TSMOM ensemble | -5.2 | -0.22 | -15.0 | 110 | 36.3% | yes |
| R4 Donchian 20/10 | -0.9 | 0.06 | -17.2 | 218 | 33.4% | yes |
| R5 Donchian ensemble | -5.4 | -0.43 | **-9.1** | 224 | 24.1% | yes |
| R6 vol target | -49.3 | -1.28 | -55.6 | 328 | 96.5% | **no** |

At S10 / S25: V7ns -0.3% / -5.6%; R1 +2.4% / +2.1%; R3 -7.7% / -11.4%; R4 -2.2% / -4.3%; R5 -6.4% / -7.9%. (V7ns does better at S10 than at Z because its range bid re-tunes on the fee and buys fewer dips; this is in the sibling study.)

The held-out bootstrap differences are reported in the log but carry no weight (one bear year; several resamples of rules that sat in cash have zero variance, which makes some intervals undefined). The descriptive reading:
- In the bear year all four trend rules (R1, R3, R4, R5) ended between +2.6% and -5.4% with drawdowns of 9-18%. V7ns ended at -4.8%, the same return, with a drawdown of -30.8%, about two to three times deeper.
- Volatility targeting (R6) did not protect at all (-49.3%), the same failure the sibling study found for V7's core.
- So the in-sample picture holds out of sample: V7ns is in the group of free trend rules on return, and worse than them on drawdown. Neither the in-sample nor the held-out data show it as better than a free ensemble.

Calendar years, for the comparison with professional funds in Part B (cost Z, Bitstamp; 2025 includes the first 23 days of the held-out year):

| Year | BTC | V7ns | V7 (with short + interest) | R3 | R5 | R1 |
|---|---|---|---|---|---|---|
| 2022 | -64.2% | +13.1% | +48.3% | -28.0% | -27.7% | 0.0% |
| 2024 | +121.0% | +97.1% | +67.7% | +72.2% | +62.0% | +81.8% |
| 2025 | -6.3% | -5.9% | +6.3% | -11.0% | -1.1% | -15.6% |

### A.11 How long would it take to PROVE the bot is better than a free rule? (descriptive power calculation, `scripts/power.py`)

Daily active return of V7ns over each rule, IS-full, cost Z: information ratio and the years of daily forward record needed for t = 2:

| V7ns vs | active return (arithmetic) | tracking error | IR | correlation | years of forward data for t = 2 |
|---|---|---|---|---|---|
| BH | +4.0%/yr | 30.4% | 0.13 | 0.91 | 228 |
| R1 SMA200 | +13.5%/yr | 36.8% | 0.37 | 0.76 | 30 |
| R3 TSMOM ensemble | +8.6%/yr | 29.1% | 0.30 | 0.84 | 46 |
| R5 Donchian ensemble | +18.7%/yr | 31.4% | 0.59 | 0.81 | 11 |

Even if the in-sample advantage were real, a forward record would need 11 to 46 years to show it. This is the central practical fact behind "competitive": **for a single-asset BTC bot, a better return cannot be demonstrated in any time frame that matters to the user.** What can be demonstrated within weeks are low-variance quantities: cost per trade, tracking error to the intended target, idle or stuck capital, uptime, drawdown control, and correct books. That is where competitive systems separate from hobby systems, and it is where this report puts its weight.

Total variants for Part A: 9 (6 primary rules, 3 unbanded). Plus 1 descriptive power table (no test). The held-out year was opened once.

---

## Part B. What the best systematic crypto strategies publish (web research)

Network note: most primary pages were blocked in this session (concretumgroup.com, cxoadvisory.com, man.com, ar5iv/arxiv, freqtrade.io and hummingbot.org docs could not be fetched; GitHub API access to the bot repositories was not enabled). Where a page was blocked, the figure below comes from search-engine summaries of that page and is marked "(summary)". Primary sources actually read: the PyPI package metadata and READMEs of Freqtrade 2026.11, Jesse 3.7.4, OctoBot 2.1.1 and NautilusTrader 1.231.0, and the file listing and code of the Freqtrade 2026.11 wheel.

### B.1 The table

| Class | What is published | Source and quality | Can this account use it? |
|---|---|---|---|
| Crypto trend following, BTC long-only (Donchian ensemble of 9 lookbacks 5-360 d, with volatility sizing and a rebalance threshold) | Sharpe 1.58 gross, 1.56 at 10 bp; CAGR 30%; vol 17%; MaxDD 19% vs >80% for holding; alpha 14%/yr, beta 0.17. A 20-coin version: Sharpe 1.57, MaxDD 11%, alpha 10.8% | Zarattini, Pagani, Barbon, "Catching Crypto Trends", Swiss Finance Institute RP 25-80 ([IDEAS](https://ideas.repec.org/p/chf/rpseri/rp2580.html), [author page](https://abarbon.com/papers/catching-crypto-trends)); numbers (summary) via [QuantifiedStrategies](https://www.quantifiedstrategies.com/?p=1192563) and the [Concretum summary](https://concretumgroup.com/catching-crypto-trends-a-tactical-approach-for-bitcoin-and-altcoins/). Working paper, secondary numbers | Yes in principle (spot, long-only, daily). My own simpler version without volatility sizing (R5, Part A) gives Sharpe 1.28 / MaxDD -48.8% (2014-2025) and 0.91 (2018-2025): the published figure is not reproduced by the plain ensemble; the gap is probably the volatility sizing, which I did not test |
| Volatility-targeted long-only BTC | Sharpe "just below 0.8" (the same paper's benchmark, summary) | as above | Part A R6: 0.75 (2018-2025), 0.94 (2014-2025), no better than holding; sibling `vol_targeted_core.md`: vol scaling of V7 adds nothing (dSharpe -0.016). Consistent: on BTC, vol targeting alone is not an edge |
| Moving-average trend on BTCUSD | v1: "no predictable and attractive Sharpe ratios" out of sample with 1-year training; Sharpe-maximising parameters unstable. A later version claims 255% walk-forward annualised returns | "A Decade of Evidence of Trend Following Investing in Cryptocurrencies" ([arXiv 2009.12155](https://arxiv.org/abs/2009.12155v1), [paperswithcode](https://paperswithcode.com/paper/a-decade-of-evidence-of-trend-following)) (summary). Conflicting versions, low quality | Part A: SMA200 and 50/200 do NOT beat holding on Sharpe (1.04 and 0.90 vs 0.93); [CoinPaprika's 200-day test](https://coinpaprika.com/education/bitcoin-200-day-moving-average-backtest) (summary) also finds it ahead only in bear years (2015, 2018, 2022, 2026) |
| Time-series momentum in crypto | Strong time-series momentum; investor attention predicts returns | Liu, Tsyvinski (and Goldstein), "Risks and Returns of Cryptocurrency", Review of Financial Studies 34(6) 2021 ([IDEAS](https://ideas.repec.org/a/oup/rfinst/v34y2021i6p2689-2727..html), [NBER w24877](https://nber.org/papers/w24877)). Peer-reviewed | Part A R3 (multi-lookback TSMOM): the only rule that beats holding after Holm (dSharpe +0.42, p = 0.004), but not significantly better or worse than V7ns |
| Carry / cash-and-carry basis | Crypto carry averages above 10% a year, can exceed 40% (up to 60%); high carry predicts crashes | Schmeling, Schrimpf, Todorov, "Crypto carry", BIS WP 1087 ([BIS](https://bis.org/publ/work1087.htm)). Peer-reviewed-level working paper. 2025: CME basis fell to about 4% in Feb 2025 ([CoinDesk](https://dev.coindesk.com/nl/markets/2025/02/25/u-s-bitcoin-etfs-post-year-s-2nd-biggest-outflows-as-basis-trade-drops-below-5)), below 10% in April ([CF Benchmarks](https://www.cfbenchmarks.com/blog/revisiting-the-bitcoin-basis-how-momentum-sentiment-impact-the-structural-drivers-of-basis-activity)), near or below Treasury yields in later snapshots ([CryptoSlate](https://cryptoslate.com/bitcoin-futures-carry-treasury-yield-etf-flows/)); Jan 2026: the trade "collapsing" ([Advisor Perspectives/Bloomberg](https://www.advisorperspectives.com/articles/2026/01/22/wall-street-pulls-back-bitcoin-trade?firm=bloomberg-news)) (summaries) | Not on a spot-only account (needs a short future or perp). The repo has `app/carry.py` (paper). The yield has compressed to about the risk-free rate |
| Market making (firms) | Wintermute 2021: about 1.5 trillion USD volume, 1.05 billion revenue, 582 million profit, 53 staff, i.e. about 7 bp gross and 3.9 bp net per unit of volume (my arithmetic); industry margins down 20-30% by Sept 2023 | [Daily Maverick / Bloomberg](https://www.dailymaverick.co.za/article/2023-09-06-crypto-market-making-profit-margins-sink-30-in-wake-up-call), [crypto.news](https://crypto.news/crypto-market-makers-profits-rapidly-shrinking-amid-liquidation-legal-woes) (summaries) | The edge is scale, fee rebates and latency. On a 100 USD account, 3.9 bp on, say, 1,000 USD a day of volume is 0.39 USD/day before adverse selection. The sibling study `market_making.md` measures the CEX.IO touch economics directly |
| Grid bots | A plain grid has zero expected value without insight into the trend (even before fees); a "dynamic grid" beats holding in 2021-2024 minute backtests (preprint) | [arXiv 2506.11921](https://arxiv.org/abs/2506.11921) via [IDEAS](https://ideas.repec.org/p/arx/papers/2506.11921.html) (summary). No independent statistics of Pionex or Binance grid users' outcomes exist; Pionex's own claims only ([Pionex FAQ](https://intercom.help/pionex/en/articles/15500905-grid-trading-bot-faq)) | The repo's harvest (`app/harvest.py`) is a ladder of this family. The sibling `zero_fee_edge.md`: 72 ladder variants at 0% fee; 3 passed the in-sample screen and none survived the held-out year |
| Crypto hedge funds (the professional bar) | Galaxy VisionTrack: Quantitative index about +60.8% in 2024 and -7.5% in 2025; Composite +52.7% / -12.8%. Directional crypto funds -23% in 2025, worst since 2022. PwC/AIMA (2022 report): 2021 medians quant long-only +109%, quant long/short +66%, market neutral +26%. HFR crypto index +51.4%/yr over five years to Feb 2025 | [VisionTrack indices](https://visiontrack.galaxy.com/indices), [Bloomberg Dec 2025](https://www.bloomberg.com/news/articles/2025-12-19/crypto-chaos-jolts-hedge-funds-in-worst-year-since-2022-crash), [PwC 2022](https://pwc.com/gx/en/news-room/press-releases/2022/pwc-global-crypto-hedge-fund-report-2022.html), [HFR](https://www.hfr.com/?p=38140) (summaries; snapshots conflict) | Comparison with Part A calendar years: BTC +121% / -6.3% (2024 / 2025); V7ns +97.1% / -5.9%; V7 +67.7% / +6.3%. Gross of fund fees, survivorship and index-composition caveats: on these two years the bot's spot strategy sits at or above the professional quant index |
| LLM trading agents | Alpha Arena season 1 (Oct 18 - Nov 3 2025, 10,000 USD each, crypto perps on Hyperliquid, no human): Qwen 3 Max +22%, DeepSeek v3.1 profitable; GPT-5 -63%, Gemini 2.5 Pro about -48%; four of six models lost money | [gncrypto](https://www.gncrypto.news/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/), [Decrypt](https://decrypt.co/345006/ai-crypto-trading-showdown-deepseek-grok-winning-gemini-implodes), [Forklog](https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/) (summaries). One 17-day run, as the organiser itself says | Supports the repo's choice to keep the LLM supervisor (`app/aisuper.py`) away from money. An LLM picking trades is not a competitive edge |
| Retail outcomes | Of Brazilian day traders who persisted more than 300 days, 97% lost money | Chague, De-Losso, Giovannetti, "Day Trading for a Living?" ([IDEAS](https://ideas.repec.org/p/fgv/eesptd/525.html)). No credible study of retail crypto bot outcomes was found | The base rate for "a retail trading system beats holding" is low. Beating holding (V7ns does, p = 0.005) is already above the base rate |

### B.2 What "realistic" means for a single-asset, long-only BTC spot bot

From Part A (same data, same costs) and the literature above:
- **Sharpe**: holding 0.93 (2014-2025) and 0.69 (2018-2025). Free trend ensembles 1.2-1.35 and 0.9-1.0. V7ns 1.28 and 1.08. The best published BTC long-only figure is about 1.56 net, with volatility sizing (secondary source). A claim of Sharpe above 2 for a BTC spot long-only bot over a full cycle is almost certainly fitted or gross.
- **Max drawdown**: holding -83%. Plain trend rules -49% to -67%. V7ns -65.5%. The published volatility-sized ensemble -19%.
- **Bear years**: in 2025-12..2026-12 (BTC -47.8%) the best spot outcome was about 0% (SMA200 +2.6%); SMA200, TSMOM, Donchian and the Donchian ensemble ended between +2.6% and -5.4%; the golden cross (-43.0%) and vol targeting (-49.3%) did not protect. Only a short and interest made money (V7 +36.2%). In 2022 (BTC -64%) V7ns made +13.1% while the free trend rules lost 28%.
- **Dollars**: on 85 USD, a +30% year is about +25 USD. The account size makes the user's goal a process goal (build something that compounds and scales), not a dollar goal for now.

---

## Part C. What the best-documented bots do (feature inventory)

### C.1 Open-source bots

| Bot | Core design | Research tools | Live/ops | Notes |
|---|---|---|---|---|
| **Freqtrade** 2026.11 (Python, GPL; JOSS paper [10.21105/joss.04864](https://doi.org/10.21105/joss.04864)) | Strategy = one Python class on candles; SQLite persistence; CCXT to 12 spot and 7 futures exchanges | backtesting, hyperopt (Optuna spaces; 12 loss functions incl. Sharpe, Sortino, Calmar, max-drawdown, profit-drawdown, multi-metric), `lookahead-analysis`, `recursive-analysis`, `backtesting-analysis`, plotting; FreqAI: LightGBM, XGBoost, PyTorch MLP/Transformer, reinforcement learning, sliding-window retraining (`train_period_days`, `backtest_period_days`, `live_retrain_hours`), outlier removal (SVM, DBSCAN, dissimilarity index) | dry-run, built-in web UI (FreqUI), Telegram control (/start, /stop, /stopentry, /status, /profit, /forceexit, /balance, /daily, /performance), webhooks, Discord, producer/consumer, protections (StoplossGuard, MaxDrawdown, CooldownPeriod, LowProfitPairs) | Read from the PyPI README and the wheel. Its backtester takes "the worst case fee from the exchange (lowest tier)" or a configured fee and has **no slippage or spread model** (`freqtrade/optimize/backtesting.py`, `set_fee`; no "slippage" anywhere in the file). Protections from the docs mirror ([codeclimate](https://codeclimate.com/github/freqtrade/freqtrade/docs/includes/protections.md/source)) |
| **Hummingbot** (Python/Cython, Apache) | Market-making framework; connectors to many CEX/DEX | V1 strategies: pure market making, Avellaneda-Stoikov market making, cross-exchange market making (hedged on another venue); V2: composable Controllers and Executors, backtestable configs; Dashboard (being deprecated for "Condor"), Quants Lab | gateway for DEX, multi-bot | [hummingbot.org/strategies](https://hummingbot.org/strategies), [V1 list](https://hummingbot.org/strategies/v1-strategies/), [V2 intro](https://docs.hummingbot.org/blog/introducing-v2-strategies) (summaries; docs blocked) |
| **NautilusTrader** 1.231 / 2.0 rc (Rust core, Python control plane) | Event-driven, deterministic time model; **identical strategy code in backtest and live** ("research-to-live parity"); message bus + cache; optional Redis state | Backtests on quote ticks, trade ticks, bars and order books at nanosecond resolution, multi-venue | TIF IOC/FOK/GTC/GTD/DAY, post-only, reduce-only, iceberg, OCO/OUO/OTO; Docker; reconciliation | Read from the PyPI README |
| **Jesse** 3.7.4 | Strategy class; spot/futures; multiple symbols and timeframes "without look-ahead bias" | Optuna + Ray optimisation; **rule significance testing** (an entry rule against a bootstrap of random entries); **Monte Carlo** (trade-order shuffling and candle-based); ML pipeline (record features/labels in backtests, scikit-learn models); research API and Jupyter; benchmark mode (batch backtests); **Jesse MCP** (Claude/Codex/Cursor connected to run backtests, significance tests and Monte Carlo) | paper and live, multiple accounts, Telegram/Slack/Discord alerts, interactive charts, built-in editor | Read from the PyPI README |
| **OctoBot** 2.1.1 | Grid, DCA, crypto baskets/index, TradingView-signal trading, social indicators (Google Trends, Reddit), **ChatGPT/Ollama trading mode** | backtesting with a simulated portfolio, optimiser | paper trading, web UI, Telegram, **mobile app**, 15+ exchanges via CCXT, cloud hosting, market-making add-on | Read from the PyPI README |
| **Superalgos** | Visual node-graph strategy designer and debugger, data mining | backtesting, paper trading, **forward testing with real small orders to validate slippage**, many sessions in parallel | multi-strategy live | [Superalgos blog](https://medium.com/superalgos/advanced-backtesting-multi-strategy-live-trading-and-usability-improvements-42247a4c2555) (summary) |

### C.2 Commercial platforms and the security lesson
- Cryptohopper: backtesting, paper trading, a **strategy marketplace** (templates, signals, copy bots; paid strategies about 30-50 USD), trailing stop-loss and trailing stop-buy, DCA ([marketplace](https://www.cryptohopper.com/marketplace/strategies), [Benzinga review](https://www.benzinga.com/money/cryptohopper-review/)) (summaries).
- Pionex: free built-in grid, infinity-grid and DCA bots; publishes only formulas for displayed annualised returns, not user outcomes ([help center](https://intercom.help/pionexus/en/articles/14319694-grid-trading-bot)) (summary).
- 3Commas: in Dec 2022 a leak of about 100,000 users' exchange API keys (10% published) led to an estimated 15-22 million USD of unauthorised trades; Binance refused to reimburse ([CoinDesk](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database), [Decrypt](https://decrypt.co/118094?amp=1&p=118094), [Cointelegraph](https://cointelegraph.com/news/3commas-ceo-confirms-api-key-leak-following-warning-from-cz)) (summaries). Lesson: keys local, trade-only, no withdrawal right, IP-restricted where the exchange allows it. A self-hosted bot is safer than a cloud platform on this axis.

### C.3 What users expect from a "competitive" bot (the checklist that recurs across all of the above)
1. A backtester with honest costs and no look-ahead, plus tools that check for look-ahead.
2. Walk-forward / out-of-sample validation and some defence against overfitting (significance test, Monte Carlo).
3. Paper (dry-run) trading on the same code as live.
4. Remote monitoring AND control from the phone (Telegram, app): status, profit, stop new entries, force exit.
5. A dashboard with P&L, positions, open orders, drawdown.
6. Risk protections (max drawdown pause, cooldown, stop-loss on exchange).
7. Many exchanges (via CCXT) and, for the bigger ones, futures/shorting.
8. Strategy libraries or marketplaces, and optimisation (hyperopt).
9. Reliability: persistence, restart recovery, reconciliation, Docker/VPS hosting.
10. Newer: ML pipelines (FreqAI, Jesse ML) and LLM assistants (Jesse MCP, OctoBot ChatGPT mode).

Items 7-8 and the ML part of 10 are what is marketed most; Part A and the sibling studies say they add the least to the goal of this account.

---

## Part D. Mapping to this codebase: exists, missing, over-built

Repository facts from grep and docstrings (`/home/user/0.01/BTC_Bot_Live/app`, about 40,000 lines, 145 modules, 46 HTML pages; tests: 107 test files and 3,504 checks per the audit) plus the six-part audit in `research_notes/ביקורת מלאה של הבוט והמערכת/`.

| # | Feature | Best-in-class reference | This repo | Verdict | Value for the goal |
|---|---|---|---|---|---|
| 1 | Backtest with honest costs | Freqtrade: worst-case fee, no spread/slippage; Nautilus: tick/book simulation | `costs.py` (fee from the account's own fills, else declared; spread plus book depth for THIS order size), `measure.py` (gross -> net -> realizable per timeframe), `fills.py` (paper fill assumptions checked against the live tape), `evaluate.py` (one harness using the engine's own code) | **Exists, ahead of Freqtrade/Jesse/OctoBot** | Keep |
| 2 | Walk-forward, held-out vault, trial counting | Freqtrade FreqAI sliding windows; nobody keeps a trial register | `evaluate.py` walk-forward and block bootstrap, `magnitude.walk`, `trials.py` (register of every trial + forward vault), `seqtest.py` | **Exists, ahead of all open-source bots** | Keep; per the audit, make DSR/haircut and trial counts binding, not display-only |
| 3 | Overfitting checks | Freqtrade lookahead/recursive analysis; Jesse rule significance + Monte Carlo | `harness.py` (look-ahead test by perturbing the future at cuts), `expect.py` (stationary block bootstrap "Monte Carlo"), `trials.py` DSR | Exists; **missing PBO/CSCV** and a Jesse-style "random-entry" significance test as a first gate | Low cost to add PBO to `evaluate.py` |
| 4 | Hyperparameter optimisation | Freqtrade hyperopt, Jesse Optuna+Ray | none | **Missing by design (correct)** | Do not add: optimisation without trial counting is how retail bots overfit; the repo's pre-registration discipline is the competitive advantage |
| 5 | Adaptive ML | FreqAI (GBMs, NNs, RL, auto-retrain, outlier filters) | `learner.py`, `gbm28.py`, `analog*.py`, `brain*.py`, `localbrain.py`, `consensus.py`, `factory.py`, `lab.py` (~390 rules every bar) | **Over-built**: every direction test failed; only the HAR volatility forecast passed | Freeze or move out of the money process (audit Q7) |
| 6 | Paper/live parity | Nautilus identical code; Freqtrade dry-run | `livebot.py` `SimVenue` (shadow) / `RealVenue`, `replayvenue.py` (recorded CEX.IO book) | **Exists** for the executor; the research simulator (frozen V7 `simulate`) is a different code path (twin divergence is measured) | Keep; use `replayvenue` for a real-state replay suite (audit 7) |
| 7 | Persistence and crash safety | Freqtrade SQLite; Nautilus event cache, optional Redis | JSON files; `state/live/state.json` every 10 s without fsync; an unreadable file resets to an empty account (audit 4) | **Weak / missing event log** | High: append-only fsync'ed event log, state as a derived snapshot |
| 8 | Order lifecycle and reconciliation | Nautilus reconciliation, client ids | client id per attempt, unknown-state resolution; BTC-only reconciliation with ~1 USD/1% tolerance, USD not reconciled, not write-ahead (audit executor Q2/Q3) | Partial | High: reconcile USD and BTC every step; write-ahead before send |
| 9 | Money path in its own process | Nautilus (Rust core), Hummingbot (separate gateway) | one process, ~95 shared mutable containers, 578 `except` in `engine.py` (185 bare `pass`); `guardian.py` watchdog exists | **Missing** (audit 8's main recommendation) | High |
| 10 | Risk protections | Freqtrade protections, stop-loss on exchange | kill switch (`livebot.py` ~2293), entry halts, risk authority (shrinks buys only), drawdown budget, cliff alert, guardian cancels buys if the engine dies | **Exists, broader than Freqtrade**; inconsistent halts (audit executor Q4) | Fix the inconsistencies, do not add more |
| 11 | Phone control | Freqtrade Telegram commands; OctoBot app | Telegram **push only** (`sendMessage` in `engine.py`, `guardian.py`; no command handling), weekly report | **Missing two-way control** | Medium: /status, /stopentry, /resume, /pause from the phone, with the same consent rules |
| 12 | Dashboard | FreqUI, Jesse charts, OctoBot web/mobile | 46 pages | **Over-built in count**; the scorecard rewards activity, not money (audit learning Q6) | One "money truth" page: equity vs V7ns vs BH vs free ensemble, target vs actual exposure, idle cash, cost per trade, uptime |
| 13 | Multi-exchange | CCXT (Freqtrade 12+, OctoBot 15+), Hummingbot, Nautilus adapters | CEX.IO only for orders (own client, `cexapi.py`); data from Bitstamp, Binance, Bybit/OKX/Deribit funding | Missing | Low for more pairs; **relevant only as (a) a failover venue and (b) access to instruments (row 14)** |
| 14 | Instruments: short/hedge, futures, funding, yield on idle USD | Freqtrade futures, Hummingbot perps, all CTAs and basis funds | real money spot only; `margin.py` read + paper short with seven locks; `carry.py` paper | **Missing in real money** | **The largest measured dollar gap**: V7 vs V7ns held-out +41 points (short +38.5, interest +2.6); WF 2018-2025 +9.2 CAGR points, +0.13 Sharpe (sibling study). Needs the user's decision on risk and venue |
| 15 | Strategy marketplace / library | Cryptohopper, OctoBot, Freqtrade community | none | Irrelevant | Do not build: shopping for strategies is the overfitting problem in product form |
| 16 | Grid / DCA | Pionex, OctoBot, Hummingbot | `harvest.py` ladder; no DCA | Exists | Do not expand: grids have zero EV without trend insight; 3 of 72 ladders passed the in-sample screen at 0% and none survived the held-out year |
| 17 | Market making | Hummingbot PMM / Avellaneda-Stoikov / XEMM | none live | Missing | Pending the sibling study `market_making.md` |
| 18 | LLM / AI | OctoBot ChatGPT trading mode; Jesse MCP research assistant | `aisuper.py` (read-only tools, weight 0, 2 USD/month cap), `aibrain.py` (off, latent path to the core) | Supervisor matches best practice (Jesse-MCP-like); **aibrain over-built and risky** (audit learning Q5) | Keep the supervisor as a research/ops assistant; remove aibrain's path to money |
| 19 | Hosting | Docker/VPS (Freqtrade, Nautilus, OctoBot cloud) | Windows `.cmd`, autostart, guardian, 4 GB home PC | Partial | Uptime depends on a home PC; a VPS option or a dead-man that leaves the account in a safe state matters more than features |
| 20 | Tests | CI + coverage (Freqtrade, Nautilus) | 3,504 checks, mutation testing, but synthetic (one real-data fixture, no property or crash tests) | Exists | Add real-state replay and invariant tests (audit 7) |
| 21 | Benchmarks | open-source bots compare only with "market change" | V7, V7ns, BH, v7z/v7q, V8 paper accounts | Exists; **missing the free-bot bar** (R3/R5 ensembles) | Cheap and directly answers "are we competitive": add R3 and R5 as paper benchmarks |
| 22 | Key security | 3Commas leak lesson | keys local in `secrets/`, duplicate-install quarantine, margin keys separate | OK | Confirm trade-only keys with no withdrawal right and IP restriction if CEX.IO offers it |

Summary of the mapping:
- **Ahead of the open-source field**: honest cost modelling, trial register and vault, pre-registration, measured fees, replay venue, broad protections, an LLM kept away from money.
- **Behind the field on the things that keep money safe**: persistence (event log, fsync), USD reconciliation, process separation, two-way phone control, hosting/uptime.
- **Over-built**: the prediction/learning stack (ML, lab rules, consensus, factory, arena, AI brain, scenario engine, multi-coin and margin paper accounts) and the page count, relative to an account whose real decisions come from one frozen strategy.
- **Missing and material**: instruments (hedge/short, yield) and a free-bot benchmark.

---

## Part E. What "competitive" should mean for THIS bot, measurably

The goal asks for at least 8/10 in prediction, decisions and learning, profit, execution and capital allocation. The evidence in Parts A-B says return superiority cannot be shown in years (A.11), so each area needs a target that can be checked within weeks, plus a long-run return target that is tracked but not used to make fast decisions.

| Area | 8/10 means (proposal) | Measurable now? | Where the bot stands (from this report, the audit and the sibling studies) |
|---|---|---|---|
| Profit (long run) | Rolling 12-month net return >= max(BH, free ensemble R5) and MaxDD no worse than R5 + 10 points; Sharpe over a cycle >= 1.2 | Tracked, not decidable fast | V7ns IS Sharpe 1.28 (= R5), MaxDD -65.5% (R5 -48.8%); held-out return -4.8% (R5 -5.4%) with MaxDD -30.8% (R5 -9.1%). **About 6/10: beats holding, ties the free bar on return, loses on drawdown** |
| Prediction | Calibrated volatility forecast used for risk and order distances; no direction source with weight unless it passes the vault | Yes | HAR passed (t = 5.59); every direction test failed; failed sources still vote in "one decision" (audit) |
| Decisions and learning | Every change via a pre-registered, counted test; the automatic loop acts only on low-variance operational signals; demotion within hours | Yes | Pre-registration and trial register exist; L4 makes promotion practically impossible and DSR is display-only (audit) |
| Execution | Daily tracking error to the target under 2% of equity; cost per trade at or below the half-spread (median 0.67 bp in the last year); zero orders refused for size; USD and BTC reconciled every step | Yes, within weeks | Measured fee 0%; sizing paths can send orders that the exchange minimum refuses; BTC-only reconciliation (audit) |
| Capital allocation | Idle cash outside the core target only by rule; no sleeve can double-claim; stuck money released within 1 hour | Yes | V0.09 release in 1-24 h; double-claim possible within a step (audit) |
| Reliability / self-repair (implied by the goal) | >= 99.5% of decision bars decided on time; an executor step-health heartbeat; money process separate; fsync'ed event log | Yes | Guardian and decision log exist; no executor step-health, no event log, single process (audit) |

### E.1 Prioritised gaps against the competitive bar (expected effect on "grow the real account")
1. **Instruments, if the user accepts the risk** (largest measured effect): the difference between "competitive" and "not" in bear years is a hedge/short and yield on idle USD, not prediction. Held-out year: V7 +36.2% vs V7ns -4.8% vs free spot trend rules about 0%. CEX.IO margin is unverified in the repo (`margin.py`: only `getPositions` is known; open/close action names are not built in), and search results conflict on what CEX.IO margin offers today ([TradersUnion](https://tradersunion.com/brokers/crypto/view/cex.io/max-leverage/), [cryptoradar](https://cryptoradar.com/guide/margin-trading-cexio)) (summaries). This needs the user's decision on venue, leverage 1, liquidation distance and jurisdiction; a short on a 85 USD account also meets the same 0.00026 BTC minimum.
2. **Drawdown control at equal return**: the free trend ensembles had about half (IS) to one third (held-out) of V7ns's drawdown at a similar return. The sibling study found that dropping V7's range buy (v7z) cuts MaxDD from -65.5% to -49.0% (not significant, post-hoc). Next step: pre-register R3 and R5 (and a volatility-sized R5 as in Zarattini et al.) as forward shadow candidates next to v7z, judged by the loop's rules. Not a money change now.
3. **Money-path reliability** (the field's real differentiator): event log with fsync, write-ahead orders, USD reconciliation, ten invariants (audit executor Q7), a separate money process.
4. **Phone control and one "money truth" page**: two-way Telegram commands with the existing consent rules; a single page that shows equity against V7ns, BH and the free ensemble, exposure target vs actual, idle cash, cost per trade, uptime.
5. **Remove what does not move money** from the money process: the lab's ~390 rules per bar, the arena replay, consensus/one-decision, aibrain, factory, multi-coin and 28-timeframe machinery (audit learning Q7, engine 2).
6. **Keep and strengthen the honest research infrastructure** (rows 1-3): it is the one area where the bot is genuinely ahead of Freqtrade, Jesse and OctoBot. Add PBO and make DSR binding.

---

## Part F. Failures, limits and gaps
- **H2 failed**: the bot's spot strategy is NOT shown to be better than a free trend ensemble (in-sample, all three cost levels, both windows). This is the main negative result.
- **H1 mostly failed**: only the TSMOM ensemble beat holding after correction; SMA200, golden cross, vol targeting and single Donchian did not.
- The published crypto trend result (Sharpe ~1.56 net, MaxDD 19%) was not reproduced by my plain ensemble (1.28, -48.8%); I did not test volatility sizing, so I cannot say whether the gap is that or something else.
- The held-out year was already opened by sibling studies for V7ns/BH; it is fresh only for R1-R6, and it is one bear year.
- Most web sources were read through search summaries (blocked hosts: concretumgroup.com, cxoadvisory.com, man.com, ar5iv/arxiv, freqtrade.io, hummingbot.org docs; GitHub API access to the bot repositories was not enabled). Fund-index numbers conflict between snapshots. No independent data on retail grid/bot user outcomes exists in what I could reach.
- Not verified: CEX.IO's current margin/short and USD-yield products.
- Variants counted in this note: 9 (Part A) + 1 descriptive power table. No variant was added after the held-out year was opened.

Scripts: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/competitive/scripts/bench.py` (stages `is` and `ho`), `.../scripts/power.py`. Outputs: `.../out/bench_is.log`, `.../out/bench_is_v1_cashbug.log`, `.../out/bench_ho.log`, `.../out/power.log`, `.../out/bench_eq.pkl`, `.../out/daily_px.pkl`. Downloaded documentation: `.../docs/` (PyPI JSON and READMEs), `.../dl_freqtrade/` (Freqtrade 2026.11 wheel, read only, not executed).
