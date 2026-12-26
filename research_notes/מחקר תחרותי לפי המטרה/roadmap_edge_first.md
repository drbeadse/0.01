# Development roadmap, edge-first: grow the real account from the sources of return the evidence supports

Written 2026-12-16 (UTC) by a research subagent. Lens: **edge-first**. Every source of return gets money in proportion to the
evidence behind it. Each one passes an honest test and then a capital ramp. Nothing gets money because it sounds good.
Inputs (all read):
- the nine studies in `research_notes/מחקר תחרותי לפי המטרה/` (zero_fee_edge, vol_targeted_core, market_making, cross_venue_data,
  competitive_landscape, self_improving_loop, gap_instruments_short_yield, gap_core_risk_shape_gate, gap_invariant_fault_coverage);
- the six-part audit in `research_notes/ביקורת מלאה של הבוט והמערכת/`;
- the code in `BTC_Bot_Live/app/` (V0.09 plus the V0.10 work in progress, read only);
- **two new pre-registered tests run for this roadmap** (Appendix A): funding-rate carry and a regime-gated grid. These are the two
  mechanisms in the user's spec item 1 that no earlier study had tested. **Both failed.**

No repository code was changed. Scripts and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_edge_first/`.

Evidence labels used below:
- **[E]** supported by a pre-registered test that passed;
- **[P]** positive but not significant, or post hoc;
- **[S]** speculative, untested;
- **[N]** tested and failed.

Cost notation:
- **Z**: the measured 0% maker / 0% taker fee plus a 2 bp half-spread.
- **S10 / S25**: stress cases at 0.10% and 0.25% per side.

---

## תקציר בעברית

**השורה התחתונה: מאיפה באמת יכול לבוא כסף לחשבון של כ-85 דולר**

לפי כל הראיות, יש ארבעה מקורות. בסדר יורד של ודאות:

1. **הליבה (V7 ספוטי, V7ns) כשהיא מבוצעת נאמנה** [E].
   - היא מנצחת החזקה של ביטקוין: ΔSharpe +0.35, p=0.005, בשנים 2014-2025.
   - CAGR בתוך המדגם: 50%-71% בשנה, עם ירידה מרבית של 47%-65%.
   - הבעיה היום היא לא החיזוי אלא נתיב הכסף. כסף נתקע, למשל 46 מתוך 91 דולר ישבו מחוץ לליבה. פקודות נדחות. יש באגים בספרים.
   - לכן המהדורות הראשונות הן "לבצע את V7ns בלי לאבד כסף בדרך".
2. **העמלה של 0%, בביצוע בלבד** [E].
   - היא שווה כ-5 נקודות CAGR בשנה לליבה, לעומת 0.25% לצד.
   - היא **לא** יוצרת יתרון מחיר. נבדקו 348 כללים, 28 טווחי זמן, market making ופיגור בין בורסות, וכולם נכשלו.
   - צריך: לקחת מיד כשהמרווח הוא 1-2 טיקים, להתריע כשהעמלה חוזרת, ולא לשרוף אותה על תחלופה.
3. **שורט כגידור בשוק יורד: השורט של V7** [P]. זה המנוף הכלכלי הגדול ביותר שנמדד.
   - בשנים 2018-2025 הוא הוסיף 8.2 נקודות בשנה.
   - בשנה השמורה (ביטקוין -48%) הוא הוסיף 31 נקודות.
   - בבורסה עם חוזה פרפ' (perp) נשמר 93% מהתרומה. ב-CEX.IO Margin עם המנעולים נשמרים 34%-46%: בערך +2.7 עד +3.7 דולר בשנה, ו-+21.5 דולר בשנת דוב.
   - זה לא מובהק (p=0.12). זה דורש החלטה שלך: על בורסה, על מדינה, ועל ריבית הגלגול האמיתית, שעדיין לא אומתה.
4. **בחירת צורת סיכון לפי פונקציית המטרה שלך** [P].
   - v7z/v7q (בלי קניית הטווח) או C8 (חצי v7z וחצי אנסמבל מגמה) מורידים את הירידה המרבית מ-65.5% לכ-49%.
   - המחיר הוא שינוי של -2 עד +2.5 נקודות CAGR.
   - ההיסטוריה לא יכולה "להוכיח" אותם (PBO של 0.66-0.78). לכן זו החלטת העדפה, ולא קידום סטטיסטי.

**מה נבדק עכשיו ונכשל**

1. **ארביטראז' מימון (ספוט לונג ופרפ' שורט) כבסיס: נכשל.**
   - בחשבון של 85 דולר מפוצל בין CEX.IO לבורסה אחרת: +3.1% בשנה בתוך המדגם (2020-2025, t=3.15), אבל **-3.2% בשנה השמורה**.
   - כל העברה בין בורסות עולה כ-1.2% מהסליב.
   - בבסיס של 50% מהחשבון, הוא מוריד כ-35 נקודות CAGR בשנה לעומת הליבה. מול "חצי ליבה וחצי מזומן" ה-Sharpe שלו נמוך יותר.
   - באותה בורסה, בלי העברות, ובחשבון של 1,000 דולר ומעלה, הוא היה מניב כ-6.5%-6.9% בשנה בשנים 2020-2025. זו תשואה דולרית לחשבון גדול, לא מנוע צמיחה.
   - ל-CEX.IO אין פרפ' ואין מימון. ה-Margin שלה **משלם** ריבית גלגול, ולא מקבל מימון.
2. **גריד בשוק צדדי לפי מזהה מצב שוק (ADX<20 או ממוצע 200): נכשל.**
   - הסינון הוריד את ה-t של הסולם מ-4.25 לכל היותר ל-2.10, וב-ADX הוא אפילו מזיק.
   - התאים החיוביים בשנה השמורה הם אלה שהיו הכי שליליים בתוך המדגם. זה רעש.
3. **כבר נכשלו קודם:**
   - יעד תנודתיות לליבה (3 מבחנים);
   - מסנן מימון/פרמיה;
   - market making;
   - מסחר לפי פיגור בין בורסות ולפי חוסר איזון בספר;
   - כל מקורות הכיוון (ML ו-LLM).

**תוכנית המהדורות (פירוט בסעיף 4)**

| מהדורה | שם | מה כוללת |
|---|---|---|
| V0.10 | לסיים "עצירת הדימום" | תיקוני נתיב הכסף מהביקורות |
| V0.11 | נאמנות לליבה, ביצוע 0%, שכבת סיכון קשיחה | invariants, עמלה, סטופים, מתג עצירה, מפתחות בלי משיכה; ובמקביל שורט על נייר בגודל של V7 |
| V0.12 | מנוע למידה כן | יומן אירועים עם מצב שוק לכל עסקה; walk-forward עם PBO/DSR; כרטיס, אחר כך נייר, אחר כך אישור, אחר כך רמפה בלוטים; צללים בלי הון |
| V0.13 | פונקציית מטרה ודשבורד | פונקציית מטרה שאתה קובע; תפריט צורות סיכון; דשבורד עם תיבת הצעות לאישור |
| V0.14 | פיצול התהליך | תהליך כסף נפרד; טלגרם דו-כיווני |
| V0.15 | שורט בכסף אמיתי | לוט אחד, ואחר כך בגודל של V7. רק אחרי 90 ימי נייר ואישורך |
| רציף | רמפת הון | הפקדות לפי עמידה ביעדי תפעול |

**כלל-על:** אף כלל חדש לא נוגע בכסף אמיתי בלי האישור שלך. ירידה בסיכון אוטומטית. הגדלת סיכון רק בכרטיס מאושר וברמפה.

**ציפייה כנה**

- החשבון יעקוב אחרי V7ns עד כדי לוט אחד: בשנה ממוצעת בערך +25 עד +40 דולר, ובשנת דוב בערך -3 עד -5 דולר.
- אם תאשר שורט, יתווספו +1 עד +9 נקודות בשנה בממוצע (תלוי בבורסה ובריבית הגלגול), ו-+24 עד +33 בשנת דוב.
- להוכיח עליונות על בוט מגמה חינמי דורש 11-46 שנים של רשומה. לכן הציון 8/10 נמדד על מדדי תפעול שאפשר לבדוק בשבועות, והרווח נמדד לטווח ארוך.

---

## 1. Summary (English)

### 1.1 The answer in one paragraph
The account can grow from four evidence-backed sources:
1. the V7ns core executed faithfully [E];
2. the 0% fee captured in execution [E];
3. a hedge/short sleeve in bear markets [P], which is the largest economic lever but needs a venue decision;
4. a risk-shape choice made with the user's objective function [P].

Everything else that was tested at the measured cost is [N]:
- ~400 lab rules, 143 loop rules, 292 minute rules, 28 timeframes, 14 vol-target rules;
- market making (pooled HO t -4.0), lead-lag, book imbalance, funding/premium filters;
- **funding carry as a base and a regime-gated grid (this roadmap's Appendix A).**

The roadmap therefore spends its first two releases making the real account equal V7ns (no stuck money, ~1 bp execution, faults
caught in one step). It starts the evidence clock on the short sleeve in paper immediately. It builds the user's learning engine,
objective function and dashboard so that they cannot fool themselves. Speculative leads run as zero-capital shadows with
pre-registered pass rules.

### 1.2 The user's spec in one paragraph
Items 2-5 are built as specified: the risk layer, the learning engine, the objective function, and the dashboard with approvals.
They are adjusted where the evidence says a literal reading would lose money:
- price stop-losses and drawdown brakes on the core failed three tests;
- return-based auto-promotion makes 2-5 false promotions a year.

Item 1 is rebuilt around the evidence:
- **Trend long** = V7ns. It already is a regime model: its 0/25/50/75/100% target is the regime decision.
- **Trend short** = V7's short window, on CEX.IO Margin or a perp venue. This is the only new mechanism with economic support.
- **Funding carry** and **grid** are **paper-only**, with explicit re-entry conditions: carry needs a single venue with spot and perp
  in one margin account and a sleeve of at least about 1,000 USD; a grid needs a new pre-registered result.
- **The regime detector** becomes a logged label on every decision and trade (journal and dashboard). It is not an allocator that
  switches mechanisms, because every detector tested so far failed as an exposure switch.

---

## 2. The edge ledger: every candidate source of return, ranked by evidence

On 85 USD, "USD/yr" = CAGR points x 0.85. IS = in-sample, HO = the held-out year 2025-12-09..2026-12-08 (BTC -47.8%, non-virgin).

| # | Source | Evidence (study) | Size at Z | USD/yr on 85 | Stress S10 / S25 | Label | Gate to more money |
|---|---|---|---|---|---|---|---|
| 1 | **V7ns core, fully deployed** (frozen V7 trend + on-chain, spot, no short/interest) | beats B&H dSharpe +0.35, p 0.005 (2014-2025); ≈ free TSMOM/Donchian ensembles (H2 failed vs all 6); competitive A.9-A.10 | IS CAGR 49.9% (2018-25, 85 USD), 71% (2014-25); MaxDD -65.5%; HO -3.4% | +25 to +40 in an average year; about -3 in the bear year; worst drawdown ~ -55 | IS Sharpe 1.23 / 1.24 (vs 1.28) | [E] vs B&H, not vs free bots | Already the incumbent; the gate is tracking error <= 1 lot |
| 2 | **Not losing the core's return in the money path** (stuck capital, refusals, book errors) | audit: the V0.08/09 harvest held 46 of 91 USD outside V7 (F27); 22 money faults catalogued; the invariant layer catches 18-19/22 as specified (gap_invariant) | Protects up to ~half the core's return in incident periods | the incident cost ~half the account's exposure for weeks | n/a | [E] (faults reproduced) | Fault catalogue 22/22 + clean-run harm checks |
| 3 | **Zero fee in execution** | V7 IS 79.7% at 0% vs 74.5% at 0.25%/side (vol_core 2.6); maker-first 3.98 bp vs taker at 0%: ~2 bp (V0.04, market_making 6.1); CEX.IO half-spread mean 0.6-1.1 bp over 2024-26, ~2 bp (median spread 4 bp) in December 2026 | +5 CAGR points/yr vs paid fees; a few bp per trade vs maker-first | about +4 | n/a: it disappears if the fee returns | [E] | Fee watchdog; fall back to maker-first when the fee is above 0 |
| 4 | **Short sleeve (V7's short window)** | gap_instruments: S1 perp keeps 93% of V7's lead (+8.8 pts/yr IS, +31 HO); CEX.IO margin S3 (3% day cap) +3.2-4.3 pts; S2 (no cap) +7.1 at 5%/yr rollover, +1.1 at 43.8%/yr; H1 failed (p >= 0.12) | +1 to +9 pts/yr average (IS 2018-25, 85 USD); +24 to +33 pts in the bear year | +1.0 to +7.5; bear year +21 to +28 | S3 at 43.8%: +2.15 / +1.00 pts | [P] | User decisions (venue, eligibility, the real rollover rate), then 90 days of paper, then a 1-lot ramp |
| 5 | **Risk shape** (v7z/v7q no range buy, C8 = 50% v7z + 50% TSMOM) | vol_core 4: v7z WF MaxDD -49.0 vs -65.5, Sharpe +0.14, CAGR +2.5 (post hoc); core_risk_shape: C8 MaxDD -49.3 vs -65.5 (p 0.001), CAGR -2.0, Calmar 1.40 vs 1.08; family PBO 0.66-0.78 fails | Drawdown -16 points at about 0 CAGR | about 0 expected; a much smaller worst case (~-42 instead of ~-56 USD at 85) | same sign at all 3 costs | [P] | User risk preference via the objective function (M7), not statistics |
| 6 | **Capital (deposits)** | competitive B.2, self_loop 4.11: deposits move this account more than any rule; several mechanisms need scale (carry >= ~1,000 USD at one venue; 50/50 sleeves >= ~110 USD; the V7 25-point step falls below the minimum under ~52 USD) | n/a | dominant | n/a | n/a | SLO-gated capital ramp (M11) |
| 7 | Yield on idle USD | gap_instruments H2: 0% verified in CEX.IO Spot; Earn ~4% on stablecoins (secondary source), manual, no API | +0.1 to +0.9 pts/yr | +0.1 to +1.1 | negative if routed per trade | [N] automated / [P] by hand | Optional, by hand, outside the bot |
| 8 | Crash-buy on idle USD (-4% in 60 min, sell +1% or 4 h) | zero_fee_edge: IS t 5.63; HO excess +7.9%/yr, t 1.59, p 0.056 (fails Holm); 18 trades | +4.5 to +6.2 USD in the HO year on 80 USD | +4.5 to +6 (if real) | +4.3 / -1.1%/yr | [P] | Zero-capital shadow, alpha 0.0125, e >= 80 |
| 9 | Lead-lag taker (CEX.IO gap >= 10 bp vs Binance) | cross_venue: IS t 6.4, HO t 3.1 at T1; +0.027 USD/day/lot; ~0 under the 2 bp model; -11 to -21 bp/trade at 0.10% | ~+10 USD/yr per lot at best | 0 to +10 | negative | [S]/[P] | Shadow at the bot's real latency, >= 600 trades |
| 10 | Wide ladder on idle USD (EMA-1440, g 2%, K 5) | zero_fee_edge: HO excess t 0.61; -22.6% DD in the bear year; needs 62-117 USD idle | small | about 0 | t 0.48 / 0.29 | [N]/[P] | Shadow only |
| 11 | Market making at the touch | market_making: pooled HO t -4.0; post-Nov-2026 regime +1.8 bp post hoc; ceiling 0.53-1.16 USD/day for ALL venue flow | negative to ~0 | about 0 | negative | [N] | Zero-capital shadow quoter only |
| 12 | **Funding carry** (spot long + perp short) | **this roadmap A.1-A.2**: 85 USD cross-venue FC2 IS +3.1%/yr (t 3.15), HO -3.2%; blends lower Sharpe vs de-risk | +2.6 USD/yr IS, -2.7 HO | about 0 or negative | +2.2 / +1.3 USD IS | [N] at this size | Re-test only at >= 1,000 USD in a single-venue unified account |
| 13 | **Regime-gated grid** | **this roadmap A.1-A.2**: 0/8 pass IS (best t 2.10 vs 4.25 ungated); HO flips sign | negative | about 0 | worse | [N] | None (closed) |
| 14 | Vol-targeted core / DD brake | vol_core: dSharpe -0.016 (p 0.63); DD brake -14.5 pts CAGR; research_8.1 R1; V0.06 test 5 | 0 or negative | 0 | | [N] | None: the HAR forecast stays context only |
| 15 | Direction prediction (ML, LLM, lab, consensus) | every direction test failed; HAR passed for size only (t 5.59); the naive loop makes 2-5 false promotions a year, costing 4-5%/yr | negative if promoted | negative | | [N] | None: weight 0 |

**Reading.** At Z, the expected growth of this account in the next 12 months comes almost entirely from rows 1-3 (the core,
executed faithfully and cheaply). Rows 4-5 are the only upgrades with economic support, and both need a user decision. Rows 7-11
are worth at most a few dollars a year and are kept as zero-capital shadows. Rows 12-15 are closed until a new pre-registered result
reopens them.

---

## 3. The user's upgrade spec, item by item

Columns: **exists** (file/module), **missing**, **verdict from the evidence**, **built in release**. Release numbers are those of
section 4.

### 3.1 Item 1: mechanisms combined by market regime

| Mechanism | Exists in the code | Missing | What the venue offers | Verdict from the evidence | Built in |
|---|---|---|---|---|---|
| **Funding-rate arbitrage as the base** (spot long + perp short) | `app/carry.py` (34 lines, paper only; "basis moves, liquidation and exchange risk are NOT modeled"); funding collected in `data/research_cache/funding` (Binance BTCUSDT 2020-01..2026-11) and the crowd sources at weight 0 (V0.05-4) | a perp venue client; transfer, basis and liquidation modelling; a sleeve in the executor | **CEX.IO Spot: no leverage, loans or interest** (docs "Leverage and debts", verified). **CEX.IO Margin: borrow-based**; the short PAYS rollover (rate unverified) and receives no funding. **No CEX.IO perpetual/funding product found.** Nearest feasible: a second venue that offers spot and USD-M perp in ONE margin account (Binance/Bybit/OKX class; eligibility by country unverified; Binance regular USD-M fees 0.02%/0.05%) | **[N] as the base at 85 USD** (A.1-A.2: IS +3.1%/yr, HO -3.2%; the 50% base costs ~35 CAGR points a year vs V7ns and has a lower Sharpe than 50% V7ns + 50% cash). Descriptive: a single-venue sleeve of >= 1,000 USD earned ~6.5-6.9%/yr (2020-25) and +1.1% to +1.7% in the 2026 bear year (post hoc): a USD-yield product with venue risk | **Paper only**: `carry.py` upgraded into a modelled paper sleeve in V0.13 (M9b). Real money only if the account reaches >= ~1,000 USD AND the user opens a single-venue unified account AND a new pre-registered paper test passes |
| **Grid bot for sideways markets** | `app/harvest.py` + executor sleeve `livebot._harvest` (real-money capable; frozen D-engine ladder; `registry.py` R3 recheck at today's price; V0.09 cash release); research ladders (zero_fee_edge F4) | a sideways gate (built here as a test); evidence | CEX.IO spot supports it (limit orders; 0.00026 BTC minimum = 3-6 lots on 85 USD) | **[N]**: 72 ungated ladders, none survived the HO (zero_fee_edge); **8 regime-gated variants, none passed IS** (A.1: gating lowers t from 4.25 to <= 2.10; ADX gating is harmful). research_8.1 R3 passed on a per-closed-lot metric, which is structurally favourable to a no-stop ladder ("100% hit" counts only sold lots). The harvest caused the largest stuck-money incident (audit F27) | V0.10 keeps the money-path fixes. **From V0.11 the harvest defaults to shadow.** A real budget only as a user-approved card under the lot ramp (M5) with a loss budget and I5 release. No new grid features |
| **Trend rules, long** | Frozen V7 core: `frozen/reverse_bot_v7.py`, twin `engine.decide_rt`, executor core chase `livebot` (2% band, GTD); free benchmarks R3/R5 exist only in research scripts | R3/R5 as paper benchmark accounts in the bot | CEX.IO spot | **[E]** V7ns is the trend-long mechanism; it already beats holding and ties free ensembles | Already live; R3/R5 paper benchmarks in V0.13 (M7) |
| **Trend rules, short** | V7's short rule (core target <= 25% gives a 50% short) in the frozen code; `app/margin.py` read / paper / live with locks (leverage 1, liquidation distance >= 50%, day cap 3%, total 15%, `FROZEN_LIVE`); `cexapi.CexMargin` knows only `getPositions`; `futx.py` (futures TEST network only) | margin open/close action names (unverified); a perp venue client; `short_share` that reproduces V7's size (margin.py's default is 25% of the portfolio, which gained nothing: IS 49.84 vs 49.93) | CEX.IO Margin: BTC-USD shortable, 1x selectable, minimum 0.00026 BTC, collateral BTC/ETH/USDT only (USD must be converted, ~6 bp round trip), "country restrictions apply". A perp venue reproduces V7's model (S1) | **[P], the largest lever**: +8.2 pts/yr IS (2018-25) and +30.7 in the bear year from V7's short; 34-46% of it is reachable on CEX.IO with the caps (S3), 93% on a perp venue (S1); not significant (p >= 0.12) | Paper at V7's size from V0.11 (config change plus the `short_share` fix, M9a). Venue adapter (testnet first) in V0.13 (M9b). Real money in V0.15 (M9c) after 90 days of paper and the user's approval |
| **Regime detector that decides the active mechanism and its weight** | `app/regime.py` (4 measures vs 2-year history; warn only); `magnitude.py` HAR (vol forecast, passed, t 5.59); engine market state; the funding gate; V7's own target states | a typed regime LABEL on every decision and fill; a dashboard split by regime | n/a | **[N] as an exposure/mechanism switch**: vol regime (3 failed tests; BTC's most volatile fifth of days has the best Sharpe, 1.67), funding/premium regime (abs(t) <= 0.77), ADX/MA sideways for grids (A.1). **The only regime model with evidence is V7's target itself** (0/25/50/75/100% plus its short window) | V0.12 (M4): regime vector logged per decision and fill (V7 state, HAR quintile, MA-200 state, ADX, funding state), used for attribution and shadow evaluation at weight 0. Mechanism weights come from the objective function (M7), not from a fitted detector |

**Venue decision table** (the user's possible other venues; nothing here is verified for the user's country):

| Need | CEX.IO | Nearest feasible alternative |
|---|---|---|
| Short / hedge in bear markets | Margin product: shortable, 1x, rollover unknown, API action names unknown | (a) CEX.IO Margin at 1x with margin.py's locks (S3), or without the day cap if rollover is <= ~10%/yr (S2); (b) a USD-M perp at another venue (S1); (c) paper only (default until decided) |
| Funding income | none (no perps) | a single venue with spot and perp in one margin account, only at >= ~1,000 USD; otherwise none |
| Yield on idle USD | none in Spot; earn.cex.io ~4% on stablecoins (secondary), manual, no API | by hand only; not built into the bot |
| Grid | spot limit orders | not recommended (evidence [N]) |

### 3.2 Item 2: a hard risk layer inside the app

| Requirement | Exists | Missing / wrong (audit IDs) | Evidence on design | Built in |
|---|---|---|---|---|
| Position size as % of the portfolio | V7 target (0-100%) x `risk_dial` (`livebot.py:1643`, 0.05-1); `risk.py` `max_btc_exposure_pct` / `max_btc_usd` (default 100% / off); `allocator.py` sleeve caps; `max_order_usd` | `max_order_usd` below the exchange minimum blocks every exit (E05); size checks after the minimum check at a different price (E04, E06, E09) | Spot exposure <= 100% is already a hard cap; the core needs no lower cap (vol caps failed) | V0.10 (E05, E04) + V0.11 `fit_min()` helper (M3) |
| Automatic stop-loss | swing Stop Limit; margin.py day cap 3% / total 15%; harvest has no stop by design | manual halt cancels protective stops (E35) | **Price stops on the core FAILED** (research_8.1 R2: 4/4 variants); the DD brake costs -14.5 CAGR points (vol_core B); risk.py `dd_block` from 2016 ends at 16,739 vs 497,331. Stops belong on satellites and on short/leveraged legs, not on the core | V0.11 (M3): per-sleeve loss budgets for satellites (stop the sleeve, never the core); short-leg stop policy chosen by the user from the S2/S3 table |
| Low leverage | margin.py `leverage=1` default, liquidation distance lock >= 50%; spot is unlevered | the lock is configuration, not an invariant | 2x-3x adds liquidations and no return (gap_instruments D: 2-6 IS liquidations) | V0.11: leverage <= 1 and distance >= 50% as invariants (I14/I15), not settings |
| Daily-loss stop | margin.py day cap; livebot expectation floor (`halt('expect')`, never expires in 'stop' mode, E33); kill switch on order and refusal rates (`livebot.py:2334`) | none for spot satellites; E33 | A daily cap on a 1x short cut 78% of its gains (S3), so it is a user choice with numbers | V0.11 (M3) |
| Maximum-drawdown stop | risk.py drawdown warn at 25%, block at 35% (off by default); authority freeze at 20% | the fixed 20% freeze fires on V7's normal drawdowns (audit F29) | The loop spec 4.5: freeze EXPANSIONS (never force sells) when the account is > 1.5x V7ns's IS p95 drawdown below its peak | V0.11 (M3) |
| Manual kill switch | emergency sale `liquidate()` (consent 'liquidate'), halts, "turn off all real money", guardian cancels buys on a stall | one button mixes "stop new" and "flatten" (E35); L3 holds exposure against a 0% target (F24, 355 min); no phone control (Telegram is push only) | Freqtrade-style /stopentry /forceexit is the field standard (competitive C.1) | V0.11: two buttons + exposure-reducing sells pass every halt; Telegram /status /stop /flatten /resume in V0.14 |
| API keys without withdrawal permission | keys local in `secrets/`; V0.08 duplicate-install quarantine; margin keys separate; margin.py lock 1 asks for "Read + Trade, no withdrawal" | **no check that the spot key lacks funds permissions** (`cexapi.py` has no permission probe) | CEX.IO key permission levels: Read, Trade, Funds Internal, Funds Wallet, Funds External (trade.cex.io/docs). No documented read-only method lists a key's permissions; IP whitelisting is documented for FIX/WebSocket only | V0.11 (M3): the setup page requires Read+Trade only; the attestation is stored; trading is refused without it. An automatic probe (a funds call with a payload that cannot execute) is allowed only after it has been verified on a test key with no balance |

### 3.3 Item 3: a learning engine

| Requirement | Exists | Missing / wrong | Evidence on design | Built in |
|---|---|---|---|---|
| Full trade journal with the regime of every trade | `livebot._journal` -> `journal.csv` (t, mode, kind, sleeve, side, qty, price, usd, fee, cid, note, cycle); `orders_life.jsonl`; hash-chained decision record `decisions.py`; `markouts.py`; `attrib.py` (daily: interest / short / exposure / costs / rest) | no regime field; transfers between sleeves not journalled (E40: per-sleeve stats wrong); `state.json` written without fsync, and an unreadable file resets to empty (F28); no event log | Nautilus/Freqtrade practice: an append-only event log with state as a derived snapshot (audit 8 step 3) | V0.12 (M4) |
| Periodic parameter tuning with walk-forward | `evaluate.py` (one harness, walk-forward, block bootstrap), `magnitude.walk`, `learner.py` challenger, V7's own quarterly refits inside the frozen code | PBO/CSCV absent; DSR and Harvey-Liu display-only; trial count incomplete (F22); HAC absent (F21) | Tuning V7 has no evidence of value; the in-sample winner flips between bull and bear halves (family PBO 0.66-0.78) | V0.12 (M5): walk-forward + CPCV/PBO + DSR (effective N) as binding gates for declared grids |
| ML model that searches for new rules | `learner.py`, `gbm28.py`, `analog*.py`, `swing.py`, `lab.py` (~390 rules every bar), `factory.py`, `arena*`, `aisuper.py` (LLM supervisor, weight 0, 2 USD/month) | runs in the money process (F42); no global alpha budget | Every direction test failed; naive search loops promote 2-5 false rules a year and cost the account 4-5%/yr (self_loop E2); honest loops find 0-3% of true +9.5%/yr edges in 24 months | V0.12 (M5): ML search moved offline, monthly, as declared grids (<= 2 family cards a month); LLM <= 4 cards a month, proposing but never grading |
| backtest -> demo/paper -> live for every new rule | `loop.py` (L1-L4 rules, families, ramp `RULES_L4.ramp`), `seqtest.py` (mSPRT), `trials.py` (register + forward vault from 2026-12-13), `authority.py` (envelope), V0.10 governance (24 h wait), `consent.py` | L3's t bar is invalid when read daily (6-15% false passes); T5 fix untested in code; the ramp's 10%/25% steps cannot be executed at 85 USD; authority can auto-promote lessons and switch on the AI brain (F28) | self_loop spec 4.4: stages A (card) -> B (history) -> C (forward shadow) -> D (money under a ramp); for core changes the harm e-process is blind (core_risk_shape 7.1) | V0.12 (M5) |
| Protection against overfitting | `trials.py` register and vault; `harness.py` look-ahead perturbation; `expect.py` bootstrap; pre-registration habit | vault opened 9+ times; not enforced in scripts (`can_open`); no canaries | alpha-wealth 0.10/yr; canary null/planted hypotheses; effective-N clustering | V0.12 (M5) |

### 3.4 Item 4: an objective function the user sets

| Exists | Missing | Evidence on design | Built in |
|---|---|---|---|
| `risk_dial` (one number); `scorecard.py` (rates activity, audit Q6); `requirements.py` (registry); the rating's 5 areas | **No objective function**: nothing ranks configurations by the user's target return, maximum drawdown and risk level | Return differences between candidate core shapes cannot be proven in years (11-46 years for t = 2), but their DRAWDOWN and CVaR distributions are well estimated on history. So the objective function should choose **among a closed menu of history-tested configurations by the user's risk preference**, and refuse goals the menu cannot meet. It must not rank rules by live return (that is the naive loop) | V0.13 (M7): `objective.py` |

### 3.5 Item 5: a dashboard with approvals

| Exists | Missing | Built in |
|---|---|---|
| 46 HTML pages (`index`, `live`, `control`, `safety`, `risk`, `loop`, `perf`, `scorecard`, ...); `attrib.py`; cost report; consent tickets (`consent.py` KINDS incl. `route_accept`, `autonomy`, `ai_authority`, `margin_pre`); V0.10 governance requests | One "money truth" page; per-mechanism and per-rule P&L that is right (E40, E38); a proposal inbox with the evidence card; **a code-level rule that no route reaches real money without an approval record**. Today `autonomy`, `ai_authority`, `margin_pre` and the authority's auto-promotion can expand risk without a per-rule approval (audit F28; learning Q4). Too many pages | V0.13 (M8 part 1), V0.14 (M8 part 2: Telegram two-way, pages archived) |

---

## 4. Releases and milestones

Release dates are targets for a single developer plus Claude Code. Paper and forward clocks run in parallel and do not wait for
code releases. Every milestone lists the code it changes, a measurable goal, the test before real money, its risk and its evidence
label.

### V0.10 (in progress; target 2026-12-23): stop the bleeding

**M0. Stage-0 money-path fixes** [E]
- **Code:**
  - `livebot.py`:
    - E01: one entry-gate function, with expired entry-only halts pruned;
    - E02/E03: harvest release moves cash, and re-releases only when cash really decreased;
    - E05: `max_order_usd` never cuts below the minimum, and `set_risk` refuses such a value;
    - E07/E08: a per-step `reserved_usd`;
    - E12/E13: `manual` and `lab.lots` reset on a mode switch and on the emergency sale;
    - E14: write-ahead record before `venue.place`, and boot lookup by client id;
    - E23: the daily cap leaves headroom for de-risking sells;
    - E33: hysteresis on the 'expect' halt;
    - E35: halts keep protective orders;
    - E36: 'twin' blocks entries in every mode;
    - N1: deduplicate flows on the balance-read id;
    - N2: a fee charged in BTC does not strand "sell all".
  - `engine.py`:
    - F1-F3: dq, risk, on-chain hold and lessons fail closed;
    - F24/F42: `step_ok`;
    - F28: `state.json` written with fsync and generations, and never silently reset to `{}`;
    - F34: the folder lock is taken first.
  - `guardian.py`: requires `money_ok`.
  - The V0.10 governance work already in the tree.
- **Goal metric:**
  - every audit finding tagged MONEY-LOSING or MONEY-STUCK in the top list is closed with a regression test;
  - the gap_invariant fault catalogue (22 money faults) reproduces as 22 fault/clean pairs in `tests/`, and all pass;
  - V7 targets stay bit-identical over the full history.
- **Test before money:**
  - the scenario pairs, the Hypothesis state machine with a kill between `_place` and save (it found N1 and N2 in an hour) and the
    replay harness from the gap_invariant study, moved into `tests/`;
  - `tests/mock_cex.py`;
  - the full suite (3,504 checks) plus mutations.
- **Risk:** regressions on the money path. Mitigation: each fix behind a switch, plus a one-release fallback.

### V0.11 (target 2027-01-20): core fidelity, zero-fee execution, hard risk layer

**M1. Invariant layer and safe-action ladder (the self-repair loop)** [E]
- **Code:**
  - new `app/invariants.py`:
    - I1-I12 and O1-O8 from the audit and the loop spec;
    - the 7 additions that close the misses: O1b plan completeness failing closed, I13 protective orders present, a cancel guard for
      'bl' orders this process did not send, I1b "sell refused while the books hold the BTC", I4 two-sided, `hv_reserve` in I3/I5,
      and "displayed = recomputed";
    - I14 leverage <= 1 and I15 liquidation distance >= 50% for any short.
  - Hooks at the end of `livebot._guards()` and in `_place()`.
  - L0-L3 ladder with the six fixes (a)-(f) of gap_invariant section 2.3:
    - typed reasons cover every approved sleeve and every entry block;
    - the rebase never cancels unknown orders inside the stale-hold window;
    - L3 lets exposure-reducing sells through;
    - O5 and the hold run in the engine before the plan is published;
    - caps below the minimum are fixed in `set_risk` / `plan_order`;
    - O2 runs in `guardian.py`.
  - W2 re-sync after X = 1 h.
  - Plan contract v1 (`parts`/`as_of`/`cycle_id`).
- **Goal metric:**
  - detection: 22/22 catalogue faults within one executor step;
  - repair: >= 20/22 within 6 h with at most one extra trade;
  - false alerts <= 1 per account-week (measured 0.019 on the replay and 0.45 pooled at the frozen tolerances);
  - tracking within 1 lot of the V7ns target on >= 99.5% of minutes;
  - stuck capital <= 1 lot-hour a week;
  - books residual <= 0.25 USD;
  - plan applied within 60 s on >= 99.5% of bars.
- **Test before money:**
  - the fault catalogue and clean twins on mock + replay;
  - one month of live L0/L1 only (log and alert, no action);
  - then each L2 action switched on only after its clean-run twin shows no harm (the study found 3 harmful actions as specified).
- **Risk:** safe actions doing harm, such as dissolving a working sleeve or buying against a block. Mitigation: staged enablement,
  plus typed reasons.

**M2. Zero-fee execution policy and fee watchdog** [E]
- **Code:**
  - `livebot.py` core chase:
    - take at the touch when the spread is <= 2 ticks;
    - when wide, one inside limit for <= 60 s, then IOC at the touch;
    - replaces the 4-hour maker wait.
  - Richness check: do not take the CEX.IO ask while CEX.IO is >= 5 bp rich vs Binance/Bitstamp; wait at most 15 min.
  - Frozen-book pause: top unchanged >= 2 min while the reference moves >= 10 bp.
  - W9 fee watchdog in `engine.py` fee model: a taker fee above 0 on 2 fills means maker-first, re-judge the cost-sensitive cards,
    switch off the shadows, and alert.
  - `markouts.py` at 1 s / 10 s / 60 s / 5 min on every fill.
- **Goal metric:**
  - implementation shortfall vs the twin's decision mid: 30-day mean <= 3 bp (maker-first measured ~4 bp; immediate at 0% ~2 bp);
  - p95 time to fill <= 2 min;
  - 0 orders refused for size;
  - the fee-change drill is detected within 2 fills.
- **Test before money:**
  - `replayvenue.py` on the recorded CEX.IO books, paired, >= 115 orders per arm for a 5 bp resolution;
  - then a live canary on 1 in 4 core orders for 60 days with a harm e-process (margin +5 bp).
- **Risk:**
  - the fee ends (handled by W9);
  - inside limits get picked off (-1.3 bp per touch fill measured); bounded by the 60 s limit.

**M3. Hard risk layer (spec item 2)** [E for the mechanics; the policies follow the evidence]
- **Code:**
  - a `risk.py` policy registry:
    - per-sleeve loss budgets for satellites (sleeve stops, the core never);
    - freeze expansions at 1.5x V7ns's IS p95 drawdown (replaces the fixed 20%; never forces sells);
    - satellite daily-loss stop.
  - `livebot.py`: two kill buttons ("stop new, keep protective orders" vs "stop and flatten"), and exits never blocked (I9).
  - A `safety` registry (key, type, range, default, page text) used by `safe()`, `set_safety` and the page (E45/E46).
  - `fit_min(sleeve, side, usd, price)` helper (E04/E06/E09/E10).
  - Key-permission attestation on the setup page; `cexapi.py` probe gated as in 3.2.
- **Goal metric:**
  - 0 exit blocked by any halt, cap or pause in the drills;
  - leverage and liquidation-distance invariants hold 100%;
  - "flatten" completes within 2 min on the mock;
  - 100% of `safe()` keys declared with type and range;
  - trading refused with no Read+Trade-only attestation.
- **Test before money:** unit tests, mock exchange drills, and a monthly chaos drill (stale feed, under-minimum refusal, crash
  between send and save, duplicate instance, fee change, clock skew).
- **Risk:** a permission probe touching a funds endpoint. Allowed only after verification on an empty test key; otherwise
  attestation only.

**M9a. Start the short-sleeve evidence clock (paper)** [P]
- **Code:**
  - `margin.py`: `short_share` set so the paper short equals V7's size, 50% of the portfolio (its default 25% gained nothing);
  - run S3 (3% day cap) and S2 (no cap) as two paper ledgers at the account's real rollover once the user has read it.
- **Goal metric:** paper P&L per episode within +-0.5 points of the gap_instruments model; liquidation distance >= 50% throughout.
- **Test:** paper only. No user step is needed beyond reading the fee page.
- **Risk:** none to money. The clock may need 90+ days to see an episode (22 episodes in 8 years).

### V0.12 (target 2027-02-24): the learning engine, done honestly (spec item 3)

**M4. Event log, regime-labelled journal, per-mechanism attribution** [E for the mechanics]
- **Code:**
  - `livebot.py`: append-only fsync'ed `state/live/events.jsonl` (dual-write next to `state.json` for 2-4 weeks, then recovery from
    snapshot + events); `journal.csv` derived from events, including transfers between sleeves (E40).
  - `regime.py`: a regime vector per decision and fill: V7 target state, HAR quintile (`magnitude.py`), MA-200 up/down/side, ADX
    band, funding state.
  - `attrib.py` split per mechanism and per rule; E38 twin divergence compared core-only.
- **Goal metric:**
  - snapshot + replay reproduces `state.json` exactly on 30 consecutive days;
  - 100% of fills carry cycle_id, sleeve, mechanism, regime vector, decision price, shortfall and markouts;
  - the attribution "rest" stays within +-0.5 points a month.
- **Test before money:** dual write, a daily equality check and property tests. No change to orders.
- **Risk:** fsync latency on Windows. Mitigation: batch fsync per step.

**M5. Honest promotion pipeline: card -> history -> paper -> approval -> lot ramp** [E for the design]
- **Code:**
  - `trials.py`:
    - global registration from every source;
    - effective N (clusters of trial returns with correlation > 0.9);
    - alpha-wealth 0.10 a year;
    - `can_open` enforced;
    - the old vault relabelled as in-sample.
  - `evaluate.py`: CPCV/PBO < 0.25 and DSR >= 0.95 (effective N) as binding.
  - `seqtest.py`: T5 (minimum effect, variance floor, >= 20 nonzero days) plus the harm mirror, calibrated by simulation before
    switch-on.
  - New `ramp.py`: **lot-based steps** 0 -> 1 lot -> 2 lots -> 50% -> 100% of the deviation from V7ns, because 10%/25% steps cannot
    be executed at 85 USD. Automatic down; up only on evaluation dates AND with an approval record.
  - Delete or route through the ramp:
    - the authority's expansion branches;
    - `aibrain` authority;
    - the consensus route;
    - lessons `min_edge '*'`;
    - the factory's per-idea tests.
  - `lab.py` and the learn28/gbm28/analog2 runs move offline, monthly, as declared grids.
  - `aisuper.py`: <= 4 cards a month, a novelty check, no vault access.
  - Canaries: 2 null cards and 1 planted card a month.
- **Goal metric:**
  - 0 null canaries past stage C over 24 months;
  - planted canaries pass at about 20-30% a year;
  - 100% of research runs registered;
  - <= 3 money-relevant tests a month;
  - expected false promotions <= 0.1 a year;
  - money-process CPU down by the lab's share.
- **Test before money:** re-run the self_loop study's W-null / W-plant simulation (E2) against the new code; the honest stack must
  promote 0 false rules.
- **Risk:** by design almost nothing will pass on return evidence (expected honest promotions about 0 a year unless an IR >= 2.5
  edge exists). The user must accept that the loop's value is in faults, tracking and execution, not in finding alpha.

**M6. Zero-capital shadows (the speculative leads)** [S]/[P]
- **Code:**
  - shadow ledgers in `loop.py` for the frozen forward cards of core_risk_shape section 7: SH-crashbuy-MR4-60, SH-ladder-EMA1440-g2-K5,
    SH-leadlag-gap10 (Binance mid at the bot's real poll latency; needs `recorder.py` Binance streams on the user's machine) and
    SH-mm-quoter-touch (conservative queue);
  - plus a single-venue carry paper ledger (descriptive, no alpha);
  - forward window from 2026-12-16; evaluation dates 2027-01-10 and every 28 days.
- **Goal metric:** each card reports its e-value, its fixed-sample rule and its 0.10% stress result on every evaluation date. A
  route to a 1-lot live test only if e >= 80 AND the fixed-sample rule holds AND it stays > 0 at 0.10%.
- **Test:** forward only; the fee watchdog switches all shadows off at the first paid fill.
- **Risk:** none to money. Expected outcome: mostly "not proven" within the time boxes (90-730 days).

### V0.13 (target 2027-03-31): objective function, dashboard and approvals, instrument adapters

**M7. Objective function and the risk-shape menu (spec item 4)** [P]
- **Code:** new `app/objective.py`.
  - The user enters a target CAGR, a maximum drawdown, a risk level (the dial) and a minimum Calmar.
  - The module ranks a **closed menu** of history-tested configurations, at 3 costs and at the 85 USD setting: V7ns, v7q, v7z, C8,
    k x V7ns, and (when available) each short-sleeve option S1/S2/S3.
  - It uses stage-B results stored with each card: IS 2014-2025, the bear/bull halves, the HO, and the block-bootstrap distributions
    of MaxDD and CVaR.
  - It shows P(MaxDD > the user's limit), the expected CAGR band and the cost of the drawdown cut in CAGR. It refuses goals no menu
    item meets.
  - The user's choice goes through governance (24 h) and is applied as a target overlay via `authority.champion_target`.
  - The R3/R5 free-bot benchmarks run as paper accounts.
- **Goal metric:**
  - the chosen configuration tracks its own target within 1 lot;
  - forward exposure and drawdown stay inside the configuration's IS distribution (mechanism invariants, not return e-values);
  - >= 90 days between changes;
  - the R3/R5 benchmarks are live on the money page.
- **Test before money:** history stage B (done for C1-C8: no shape passes the family PBO, so this is preference, not promotion);
  the overlay's mechanics on the replay.
- **Risk:** the user picks by recent performance. Mitigation: show the full history and both halves; enforce the 90-day minimum.

**M8 (part 1). Money-truth page and proposal inbox (spec item 5)** [E for the mechanics]
- **Code:**
  - new `money.html` and its API: equity vs V7ns, B&H and R5; target vs actual exposure; idle cash; cost per trade; uptime;
    per-mechanism and per-rule P&L from M4.
  - An inbox of cards at stage D with their evidence: the stage B numbers, the shadow e-value, the S10/S25 stress, the alpha spent.
    Approve or decline through a `consent.py` ticket, then governance.
  - **Code rule:** `ramp.py` and `set_plan` refuse any route without an approval record. `autonomy`, `ai_authority` and
    `margin_pre` become down-only or are removed.
- **Goal metric:**
  - 100% of real-money routes have an approval record (a test enumerates the routes);
  - displayed figures equal recomputed figures (property test, I12 family);
  - the money page loads in <= 2 s.
- **Test:** UI tests (`test_v009_ui.py` pattern) and property tests.
- **Risk:** UI regressions; mitigated by keeping the old pages one more release.

**M9b. Instrument adapters, paper first** [P]
- **Code:**
  - `cexapi.CexMargin`: the open/close action names verified through `margin_discover` on the user's account;
  - a perp venue adapter only if the user picks a venue, tested on its test network via the `futx.py` TEST_HOSTS pattern;
  - `carry.py` rebuilt as a modelled paper sleeve: basis, transfers, liquidation and the gating of A.0.
- **Goal metric:** paper fills on the testnet or margin paper match the model within 1 bp. Collateral reconciles (a new I16).
- **Test:** testnet / paper only.
- **Risk:** venue, jurisdiction (MiCA notice reported), custody.

### V0.14 (target 2027-05-05): process split and phone control

**M10. Money process separate from lab/UI; incremental twin** [E for the design]
- **Code:**
  - a `money/` process: feed, prep, planner, executor and invariants;
  - the lab/UI reads events and plans and sends signed, dated proposals (`state/proposals/`);
  - an incremental V7 twin (audit 8, steps 4-5);
  - archive the frozen modules (arena*, multi, coins, futx paper, ideas, scen*, analog*);
  - `guardian.py` stays tiny.
- **Goal metric:**
  - a lab crash leaves the money process unaffected (drill);
  - money-process RSS < 300 MB on the 4 GB PC;
  - V7 targets bit-identical over the full history and 30 live days;
  - plan applied within 60 s on >= 99.5% of bars.
- **Test:** dual path for one release; switch `engine_safety.split_money`.
- **Risk:** migration bugs. Mitigation: the old in-process path stays as a fallback.

**M8 (part 2).**
- Telegram two-way: /status, /stop, /flatten, /resume, /approve <card>, with the consent rules.
- Archive about 30 of the 46 pages.
- **Goal metric:** round trip < 30 s; every command logged; /approve needs the page ticket as well.

### V0.15 (earliest after 90 days of paper, about 2027-04/05; user decision): the short sleeve with real money

**M9c. Short sleeve, real money, lot ramp** [P]
- **Code:** `margin.py` live path (unfrozen by the user), or the perp adapter; `ramp.py` steps 1 lot (about 13 USD short) -> V7's
  size.
- **Preconditions:**
  1. the user has read the real rollover rate, the liquidation level and the country eligibility;
  2. the cap policy was chosen from the S2/S3 table: S2 only if rollover <= ~10%/yr;
  3. 90 days of paper with mechanics invariants clean;
  4. an approval record exists.
- **Goal metric:**
  - every short episode within +-0.5 points of the paper model;
  - 0 liquidations;
  - collateral reconciled;
  - the attribution "short" component reported per episode.
  - Economic expectation, not a promise: +1.0 to +7.5 USD/yr on 85 USD (+2.7 to +3.7 for S3), about +21 to +28 USD in a 2026-like
    bear year.
- **Test before money:** M9a paper plus a 1-lot live round trip (`margin_test`).
- **Risk:**
  - venue and custody (about 42 USD of collateral at 85 USD);
  - gap risk on stops;
  - rollover above the break-even (S2 breaks even at about 51.6%/yr IS and 0 on 2020-25);
  - not statistically proven (p >= 0.12): the user accepts it as an economic, not a statistical, decision.

### Continuous: M11, capital and scale ramp [n/a: user decision, gated by measurable SLOs]
- **Code:** `objective.py` / `money.html` show a "scale readiness" panel. Mechanisms unlock at account sizes:
  - >= 110 USD: 50/50 shapes executable;
  - >= ~1,000 USD: single-venue carry paper test worth pre-registering;
  - a perp minimum notional check for S1.
- **Goal metric (green light for the next deposit step, the user decides):** 8 consecutive weeks with:
  - tracking <= 1 lot;
  - stuck capital <= 1 lot-hour a week;
  - 0 L3 kills;
  - books residual <= 0.25 USD;
  - shortfall <= 3 bp.
- **Risk:** adding capital to an unproven edge. The gate is operational fidelity, not past return.

### Release summary
| Release | Milestones | Spec items answered | Money impact |
|---|---|---|---|
| V0.10 | M0 | 2 (partly) | stops losses and stuck money from known bugs |
| V0.11 | M1, M2, M3, M9a | 2, 1 (short paper) | the account equals V7ns within 1 lot; ~1-2 bp execution |
| V0.12 | M4, M5, M6 | 3, 1 (regime label) | prevents false promotions (worth about 4-8%/yr vs a naive loop) |
| V0.13 | M7, M8.1, M9b | 4, 5, 1 (adapters) | a user-chosen risk shape (drawdown -16 points possible) |
| V0.14 | M10, M8.2 | 5, 2 (phone kill) | uptime; shared-fate failures removed |
| V0.15 | M9c | 1 (trend short) | +1 to +9 pts/yr average, +24 to +33 in a bear year (if approved) |
| continuous | M11 | | deposits by SLO gate |

---

## 5. Policies that cut across releases

### 5.1 Capital ramp (every route to money)
1. **Down is automatic, and up needs a person.** Moving toward the V7ns target or reducing risk happens at once. Moving away
   from V7ns needs an approved card and an evaluation date.
2. **Steps in lots, not percent.** The steps are 1 lot (0.00026 BTC, about 12-15 USD), then 2 lots, then 50%, then 100% of the
   route's deviation from V7ns. A 10% step of a core deviation is 5 points of exposure, which is below the minimum order (14-31% of
   equity).
3. **Loss budget scaled to the route's tracking error.** The budget is 3 sd x sqrt(days), not a flat 2%. A flat 2% fires on pure noise
   in 49-80% of years for core-scale cards (core_risk_shape 7.1).
4. **Rollback to 0 at once** when any of these happens:
   - e_harm >= 20;
   - the loss budget is hit;
   - a W7/W8 critical breach;
   - stale inputs for more than 1 h;
   - a fee-regime change for a cost-sensitive route;
   - the user withdraws approval.

### 5.2 If the 0% fee ends (W9)
- Core execution goes back to maker-first: at 0.10-0.25% a maker fill saves 10-25 bp, which outweighs a 1-3 bp markout.
- Every shadow and every cost-sensitive card is switched off and re-judged:
  - all short-horizon leads are negative at 0.10%;
  - the crash-buy rule is +4.3%/yr at S10 and -1.1%/yr at S25 on the HO.
- The core itself stays close to its zero-fee Sharpe: V7ns IS Sharpe 1.28 at Z vs 1.23-1.24 at S10/S25.
- The short sleeve stays positive: S3 at 43.8% gives +2.15 / +1.00 pts at S10 / S25.
- The cost of the fee to the core is about 5 CAGR points a year.

### 5.3 What not to build (kill list, with the evidence)
- **Market making with real money**: pooled HO t -4.0; nothing survives 0.10%.
- **Funding carry as the base, or any cross-venue carry at this size**: A.1-A.2.
- **More grid or ladder features, or a regime-gated grid**: zero_fee_edge plus A.1.
- **Vol-target or drawdown-brake dials on the core**: three failed tests.
- **Price stop-losses on the core**: research_8.1 R2.
- **Direction ML / LLM trade picking**: every test failed; in Alpha Arena 4 of 6 LLMs lost money.
- **Hyperopt, a strategy marketplace, more pages.**
- **Leverage above 1x.**

---

## 6. The 8/10 bar per area, measurably

Profit superiority over a free trend bot needs 11-46 years of forward data (competitive A.11). So each area gets a target that can
be checked within weeks, plus a long-run return target that is tracked but never used for fast decisions.

| Area | 8/10 means (checkable) | Milestone | Where it stands now (from the studies and the audit) |
|---|---|---|---|
| Execution | shortfall 30-day mean <= 3 bp; p95 fill <= 2 min; 0 refusals for size; USD and BTC reconciled every step (residual <= 0.25 USD) | M1, M2 | BTC-only reconciliation; size refusals possible; 4-hour maker wait |
| Capital allocation | idle capital outside typed reasons = 0; stuck <= 1 lot-hour a week; no double claim (I3/I4); the shape chosen by the objective function | M1, M3, M7 | the V0.09 release takes 1-24 h; double claims are possible within a step |
| Decisions and learning | 100% of trials registered; alpha-wealth <= 0.10 a year; 0 null canaries promoted; >= 1 incident card a quarter turned into a fixed fault with a regression test; time-to-detect < 1 step for 22/22 faults | M1, M5 | L3 invalid; DSR display-only; the authority can expand risk |
| Prediction | HAR coverage inside its band (109-day test); every direction source at weight 0 unless a card passes the forward vault; regime labels on 100% of fills | M4, M5 | HAR passed (t 5.59); failed sources still vote in "one decision" |
| Profit (long run, tracked) | rolling 12-month net return >= max(B&H, R5) over a cycle; MaxDD within the chosen configuration's IS p95; real-vs-V7ns gap within +-0.5 pts a month after attribution | M7, M9c | about 6/10: beats holding, ties free bots on return, loses on drawdown (-65.5% vs R5's -48.8%) |
| Reliability and self-repair | plan applied within 60 s on >= 99.5% of bars; a monthly chaos drill passes; a lab crash does not touch money | M1, M10 | no executor step-health; single process |

---

## 7. Expected outcome (honest, quantitative)

- **After V0.11 (about 5 weeks):**
  - the real account equals V7ns within one lot on >= 99.5% of minutes;
  - no capital stuck for more than about 1 hour;
  - execution at about 1-2 bp a trade while the fee is 0;
  - 22/22 catalogued money faults detected in one step.
- **What the account then earns is V7ns's return:**
  - IS 2018-2025 at 85 USD: CAGR 49.9%, Sharpe 1.06, MaxDD -65.6%;
  - 2020-2025: about 72%/yr;
  - the 2026 bear year: about -3% to -5%.
  - In dollars on 85 USD: roughly +25 to +40 USD in an average year, about -3 USD in a bear year, with a possible drawdown of about
    -55 USD on the way.
  - This beats holding BTC over a cycle (p 0.005).
  - It is **not** provably better than a free trend bot.
- **With a risk-shape choice (M7, user preference):** MaxDD about -49% instead of -65.5% at -2.0 to +2.5 CAGR points.
- **With the short sleeve (M9c, user decision):** +1 to +9 CAGR points a year on average (S2 at a 43.8%/yr rollover +1.1; S3
  +3.2-4.3; a perp venue +8.8), and +24 to +33 points in a 2026-like bear year (+21 to +28 USD on 85 USD). Not statistically proven.
- **Against frozen V7 (with short and interest):**
  - on CEX.IO alone it is not reachable: the best feasible is about 5 points a year behind;
  - with a perp-venue short it is "equal to V7", not better.
  - The fair benchmark for this account is V7ns, with "V7-feasible" (V7ns plus the short at the account's real rollover) as the
    secondary.
- **What will not happen:** a new price-pattern edge found by the learning engine within two years (expected honest promotions about
  0 a year). The engine's value is refusing false ones (about 4-8%/yr vs a naive loop) and catching faults.

---

## 8. Decisions only the user can make (in order of value)
1. Read the real CEX.IO Margin rollover rate, liquidation level and country eligibility on the logged-in fee page (minutes, no code).
   This decides S2 vs S3 vs no short.
2. Whether to open an account at a perp venue (S1), with venue, custody and jurisdiction risk.
3. The objective function: target return, maximum drawdown and risk level. This picks V7ns, v7q, v7z or C8.
4. Whether the harvest keeps any real budget (default: shadow).
5. The deposit plan under the M11 SLO gate.
6. Recreate the CEX.IO API key with Read + Trade only (no Funds permissions), and confirm it on the setup page.

## 9. Limits of this roadmap
- **Every held-out comparison above uses the same bear year** (2025-12..2026-12). That year has now been opened 7+ times and is
  in-sample for any new question. The forward vault (from 2026-12-13/16) is the only clean confirmation data.
- **Venue facts are unverified where marked:** the CEX.IO rollover rate, the margin API action names, country eligibility, perp
  minimum notionals and transfer fees. The funding-carry costs (1 USD / 3 USD per transfer) are assumptions.
- **The live state of the account was not read** (exports are private). The current stuck-money, tracking and fee figures come from
  the studies' replays and the audit, not from the live ledgers.
- **The release dates are estimates.** The forward clocks (shadows, the short paper) are bounded by market events: 22 short episodes
  in 8 years.
- **Web pages were mostly blocked.** Web claims come from search summaries where marked (Appendix B).

---

# Appendix A: two new pre-registered tests run for this roadmap

## A.0 PRE-REGISTRATION (written 2026-12-16 02:31 UTC, before any number below was computed; sha256 27f93183ab862b56, `prereg.md`; not edited afterwards except heading levels)

Two mechanisms of the user's upgrade spec (item 1) have no direct test in the evidence base: (FC) funding-rate carry
(spot long + perpetual short, direction-neutral) and (RG) a grid that trades only when a regime detector says "sideways".
Both are tested here once, under this pre-registration. Scripts and outputs:
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_edge_first/` (scripts/, out/). No repository code is changed.

### What was already seen (disclosure)
- cross_venue_data.md (2026-12-15): Binance BTCUSDT median funding 8.1%/yr over 2020-01..2026-11, negative on 12% of days; funding
  does not predict next-day/next-week BTC returns; its HO year was opened for prediction (not for carry).
- zero_fee_edge.md: ungated ladders (72 variants) at Z/S10/S25, including the two used below (EMA-1440, g 1% and 2%, K 5, no time
  stop): in-sample excess t 4.09-4.23 at Z, H excess t 0.33-0.62; none passed. No regime split of any ladder was computed.
- gap_instruments_short_yield.md: CEX.IO Spot has no perps/funding; CEX.IO Margin borrows (pays rollover), it does not receive funding.
- Not seen: any carry P&L, any ADX / MA-regime split of BTC days, any gated ladder.

### FC: funding carry
- Data: Binance BTCUSDT USD-M perp funding (8 h settlements) 2020-01-01..2026-11-30 (`data/research_cache/funding`), Binance BTCUSDT
  premium-index daily klines (close = perp/index - 1) to 2026-12-14, Bitstamp daily closes (UTC) and daily highs from the bot's store.
- Sleeve (unit capital): spot leg = half the sleeve in BTC at the spot venue (CEX.IO; Bitstamp close as the price), perp leg = the
  other half as USDT collateral at a second venue, short the same BTC quantity (1x). Daily P&L = Q*S_d*f_d - Q*(S_d*b_d - S_{d-1}*b_{d-1}),
  f_d = sum of the day's 8 h funding rates (positive = the short receives), b_d = premium index daily close.
- Rebalance: when S_d / S_at_last_rebalance leaves [0.75, 1.333], re-split to 50/50: trade cost on |dQ| both legs + one transfer.
  Liquidation check (descriptive): daily high / S_at_last_rebalance >= 1.9 counts as a liquidation event.
- Cost settings (per side): R (realistic): spot 0% (measured) + 2 bp half-spread; perp 0.05% (Binance regular taker) + 1 bp; one
  cross-venue transfer = 1 USD fixed + 3.1 bp USD->USDT conversion (+ spot fee). R-T3: as R with 3 USD per transfer. S10: spot and
  perp 0.10% per side (+ same spreads, 1 USD transfer). S25: 0.25% per side. Fixed fees are charged against an 85 USD account
  (the sleeve's USD size = 85 x sleeve weight); USD/yr also shown for 1,000 and 10,000 USD accounts.
- Variants: FC1 always on (setup 2020-01-02: one transfer + entry trades); FC2 gated: on at day d when the mean daily funding of
  d-7..d-1, annualised (x 365), > 5%/yr; off when < 0; otherwise keep the state. Turning off closes both legs (trade costs; the USDT
  collateral stays at the second venue, no transfer); turning on re-opens both legs.
- Blends (account level, two sleeves, re-weighted to target each 1 January with one transfer): B50 = 50% V7ns + 50% FC2;
  B25 = 75% V7ns + 25% FC2. Comparators (not trials): V7ns 100%; the de-risk frontier D50 = 50% V7ns + 50% USD at 0% (the verified
  CEX.IO rate), D25. V7ns = frozen V7 with no short and no interest, the core_risk_shape study's real-85 series at the same cost level
  (cex0 for R, cex10 for S10, cex25 for S25). Known simplification: halving the core's capital makes the minimum order bind more than
  in the 85 USD series (reported as a limit, not modelled).
- Periods: IS 2020-01-01..2025-12-08; HO 2025-12-09..2026-11-30 (funding ends 2026-11-30), opened ONCE in one script after the IS
  results are written to the notes (flag file out/HO_OPENED). The HO year is non-virgin for V7ns and for funding as a predictor;
  first opening for carry.
- H-FC1: FC1 and FC2, cost R: mean daily return > 0 with Newey-West (lag 10) t >= 2.5 on IS, Holm over the 2 (one-sided p < 0.025,
  then 0.05), AND HO return > 0. Reported also at R-T3, S10, S25 (not gates).
- H-FC2: B50 vs D50, cost R, IS: paired stationary block bootstrap (mean block 20 days, 5,000 draws, seed 7) one-sided p < 0.05 for
  dSharpe > 0 AND dCAGR >= +1.0 point/yr (point estimate). B25 vs D25 reported. B50 and B25 vs V7ns reported (CAGR, Sharpe, MaxDD).
- Expectations written now: FC1 about +3-5%/yr on sleeve capital in 2020-2025 with negative stretches in 2022, FC2 a little better;
  B50 vs D50 +1.5-2.5 points/yr; B50 vs V7ns about -20 points/yr CAGR. Prior P(H-FC1 passes) 0.6, P(H-FC2 passes) 0.5.

### RG: regime-gated grid (ladder)
- Data and engine: the zero_fee_edge study's minute data (Bitstamp 1-minute, `m1.npz`), its execution arrays (open + 2 bp entry,
  limit fills need a 1 bp trade-through), its ladder simulator copied with one change: new lot buys are allowed only on minutes whose
  UTC day is flagged "sideways" by the detector (computed from daily bars up to the previous day's close).
- Ladders (fixed from zero_fee_edge, not refitted): L2 = EMA-1440 anchor, g = 2%, K = 5, no time stop (its id 267); L1 = EMA-1440,
  g = 1%, K = 5, no time stop.
- Detectors (textbook thresholds, nothing fitted): D-ADX: Wilder ADX(14) on daily OHLC < 20 = sideways. D-MA: up-trend = close >
  SMA200 and SMA200 above its value 20 days earlier; down-trend = close < SMA200 and SMA200 below its value 20 days earlier;
  otherwise sideways.
- Exit policies: P-keep (open lots wait for their take-profit after the regime ends; only new buys are gated); P-flat (all open lots
  are sold at the first minute of the first non-sideways day, at the close minus 2 bp).
- Variants: 2 ladders x 2 detectors x 2 policies = 8, at Z (0% + 2 bp), S10 (0.10%), S25 (0.25%) = 24 cells. Ungated L1/L2 re-run as
  controls (not counted as new trials).
- Metric (as zero_fee_edge): daily P&L of a unit capital; excess = P&L - mean exposure x BTC daily return; excess t.
- Periods: IS 2017-01-01 .. the minute before the held-out year (zero_fee_edge's H0, 2025-12-09 04:44 UTC); HO = the last 365 days of
  minutes (to 2026-12-09 04:43), opened once in the same HO script as FC.
- Gate at Z: IS excess t >= 3.93 (= sqrt(2 ln N) + 0.5, N = 348 earlier minute-rule trials + these 8) AND excess > 0 in both IS halves
  (2017-01-01..2021-06-30 and 2021-07-01..H0). Finalists (all that pass, at most 4) go to HO: Holm one-sided at 0.05 on HO excess t.
  Secondary (descriptive): does gating raise the IS excess t over the same ungated ladder?
- Expectation: gating cuts exposure in trends and the bear-year inventory losses, but the IS t stays below 3.93 for most variants.
  Prior P(any variant passes IS and HO) 0.1.

### Count
New cells: RG 24 + FC 2 x 4 cost settings + 2 blends x 3 costs = 38. Every run is logged in out/trials.jsonl.

## A.1 In-sample results (written 2026-12-16 ~02:34 UTC, BEFORE the held-out period was opened)

One bug was found and fixed before any HO number: the premium series starts 2020-01-01, so FC1's first day had no previous premium
and every FC1 number was NaN; fixed by back-filling the first premium value (`fc.py inputs()`), the run was repeated (logged in
`out/trials.jsonl`). FC2 numbers did not change (it first switches on later). The ungated ladder control reproduces zero_fee_edge's
id 267 within rounding (IS excess t 4.25 here vs 4.23 there).

### FC (funding carry), IS 2020-01-01..2025-12-08
| sleeve, cost | net CAGR on sleeve capital | Sharpe | MaxDD | NW t (lag 10) | days on | rebalances / transfers | USD/yr on 85 USD | by year 2020..2025 (%) |
|---|---|---|---|---|---|---|---|---|
| FC1 always on, R | +1.45% | 0.56 | -4.6% | 1.35 | 2,169 | 26 / 27 | +1.2 | -0.4, +7.3, -1.6, +0.6, +0.4, +2.6 |
| FC2 gated, R | **+3.09%** | 1.41 | -5.0% | **3.15** | 1,818 | 17 / 18 | **+2.6** | +3.9, +12.1, -3.7, +1.5, +2.8, +2.3 |
| FC1, R with 3 USD transfers | -8.9% | -1.20 | -43.4% | -3.17 | | | -7.6 | |
| FC2, R with 3 USD transfers | -4.1% | -0.64 | -24.9% | -1.65 | | | -3.4 | |
| FC1 / FC2 at S10 | +1.27% / +2.57% | 0.48 / 1.14 | | 1.16 / 2.53 | | | +1.1 / +2.2 | |
| FC1 / FC2 at S25 | +0.94% / +1.55% | 0.34 / 0.64 | | 0.83 / 1.42 | | | +0.8 / +1.3 | |
| FC1 / FC2, R, 1,000 USD sleeve | +6.5% / +6.5% | 7.9 / 8.2 | -1.1% / -0.4% | | | | (+65 USD/yr) | |
| FC1 / FC2, R, 10,000 USD sleeve | +6.9% / +6.8% | 8.8 / 8.8 | -0.9% / -0.3% | | | | | |

- Funding earned (sum over the 6 years, share of sleeve equity): about 0.41 (~6.8%/yr gross); costs 0.23 (FC2) to 0.32 (FC1),
  almost all of it the fixed 1 USD per cross-venue transfer on a 42.5 USD perp leg. Basis P&L ~0. No liquidation event (max daily high
  never reached 1.9x the last rebalance price).
- **H-FC1, IS part:** FC2 passes (t 3.15, one-sided p 0.0008 < 0.025); FC1 fails (t 1.35, p 0.09 > 0.05). FC2 still needs HO > 0.
- **Scale is the whole story:** the same carry earns ~6.5-6.9%/yr with Sharpe ~8 on a 1,000-10,000 USD sleeve, and 1.5-3.1%/yr on
  85 USD, because each cross-venue transfer costs ~1.2-2.4% of the sleeve. At 3 USD per transfer it loses money.

### FC blends vs the incumbent, IS 2020-01-01..2025-12-08 (V7ns real-85 series)
| cost | account | CAGR | Sharpe | MaxDD | dSharpe vs de-risk [90%], p | dCAGR vs de-risk | dCAGR vs V7ns |
|---|---|---|---|---|---|---|---|
| R | V7ns 100% | 71.5% | 1.38 | -46.9% | | | |
| R | D50 (50% V7ns + 50% USD 0%) | 34.9% | 1.38 | -24.9% | | | |
| R | **B50 (50% V7ns + 50% FC2)** | 36.8% | 1.30 | -26.1% | -0.074 [-0.164, +0.004], p 0.91 | +1.9 | -34.6 |
| R | B25 (75% V7ns + 25% FC2) | 52.2% | 1.30 | -37.7% | -0.080 [-0.129, -0.038], p 0.997 | -1.1 | -19.3 |
| S10 | B50 / B25 | 33.6% / 47.9% | 1.25 / 1.25 | -26.2% / -37.7% | p 0.94 / 0.998 | +1.0 / -1.7 | -32.6 / -18.3 |
| S25 | B50 / B25 | 37.9% / 53.8% | 1.39 / 1.40 | -23.9% / -31.9% | p 0.94 / 0.997 | +2.9 / -0.2 | -35.9 / -20.0 |

- **H-FC2 FAILS** at every cost: the blend's Sharpe is BELOW the costless de-risk reference (annual vs daily re-weighting, and fixed
  transfer fees on a 21-42 USD sleeve), and it gives up 19-36 points of CAGR a year against V7ns. Using carry as the account's BASE
  would replace a core that compounded ~71%/yr (2020-2025) with a sleeve that earns ~3%/yr on this account size.

### RG (regime-gated ladder), IS 2017-01-01..H0, cost Z unless stated (bar t >= 3.93)
Share of IS days flagged sideways: ADX(14) < 20: 24.1%; MA-200 rule: 20.0%.
| variant | excess t | excess %/yr | raw %/yr | mean exposure | MaxDD | trades | excess by half (2017-21H1 / 21H2-25) | IS gate | t at S10 / S25 |
|---|---|---|---|---|---|---|---|---|---|
| ungated L g2% (control) | 4.25 | +28.6 | +36.4 | 0.104 | -36.6% | 838 | +39.5 / +4.9 | (control) | 3.68 / 2.77 |
| ungated L g1% (control) | 2.27 | +20.7 | +34.3 | 0.179 | -72.7% | 1,629 | +21.5 / +1.3 | (control) | 1.31 / -0.68 |
| L g2% ADX keep | -1.83 | -8.5 | +5.6 | 0.186 | -47.9% | 135 | -24.6 / -1.9 | fail | -2.02 / -2.32 |
| L g2% ADX flat | -3.33 | -6.7 | -3.8 | 0.038 | -45.7% | 211 | -9.7 / -2.8 | fail | -3.89 / -4.69 |
| L g2% MA keep | 1.84 | +7.1 | +11.4 | 0.056 | -26.3% | 263 | +4.0 / +7.6 | fail | 1.51 / 1.00 |
| L g2% MA flat | 2.10 | +5.3 | +7.6 | 0.031 | -11.0% | 285 | +3.9 / +6.0 | fail | 1.58 / 0.74 |
| L g1% ADX keep | -2.55 | -17.3 | +7.6 | 0.327 | -70.2% | 375 | -41.2 / -8.9 | fail | -2.99 / -3.65 |
| L g1% ADX flat | -4.14 | -13.0 | -6.3 | 0.088 | -71.1% | 551 | -17.8 / -6.3 | fail | -5.01 / -5.85 |
| L g1% MA keep | 1.10 | +7.5 | +15.4 | 0.105 | -43.8% | 724 | -1.8 / +10.9 | fail | 0.54 / -0.37 |
| L g1% MA flat | 1.32 | +6.0 | +10.0 | 0.052 | -20.8% | 833 | +2.5 / +8.2 | fail | 0.39 / -1.20 |

- **RG FAILS: no gated variant reaches the bar; no finalist goes to the HO** (the HO numbers below are descriptive only).
- Gating LOWERS the excess t in all 8 variants (best 2.10 vs 4.25 ungated). The ADX "sideways" flag is actively harmful: low-ADX
  days precede breakouts, and a ladder that only buys then accumulates into the next trend leg (L g1% ADX keep: exposure 0.33,
  MaxDD -70%). The MA rule cuts drawdowns a lot (L g2% MA flat: -11% vs -37%) by cutting exposure, and with it the return.

## A.2 Held-out results (opened ONCE 2026-12-16 02:34:59 UTC, `scripts/holdout.py`, flag `out/HO_OPENED`)

Window: FC 2025-12-09..2026-11-30 (357 days; funding data end). BTC -34.3% over that window (-47.8% to 2026-12-08). V7ns +14.3% to
2026-11-30 (it then lost 15.4% in the last 8 days of the year, ending -3.3%, as in the earlier studies). RG: the last 365 days of minutes.

### FC
| sleeve / account, cost | HO return | Sharpe | MaxDD | NW t | funding earned (share of equity) | costs | USD on 85 |
|---|---|---|---|---|---|---|---|
| FC1, R | -3.0% | -1.28 | -2.3% | -1.31 | 1.8% | 4.8% | -2.6 |
| **FC2, R** | **-3.2%** | -1.36 | -3.3% | -1.42 | 1.7% (on 220 of 357 days) | 5.0% | -2.7 |
| FC1 / FC2, R-T3 | -11.9% / -12.1% | | | | | | -10.1 / -10.3 |
| FC1 / FC2, S10 | -3.3% / -3.8% | | | | | | -2.8 / -3.2 |
| FC1 / FC2, S25 | -3.7% / -4.8% | | | | | | -3.2 / -4.1 |
| B50 / D50 / V7ns, R | +1.9% / +8.2% / +14.3% | 0.20 / 0.59 / 0.59 | -12.0% / -10.3% / -20.1% | | | | |
| B25 / D25, R | +5.1% / +11.5% | 0.33 / 0.59 | -16.4% / -15.2% | | | | |
| B50 / D50 / V7ns, S10 | +4.4% / +10.7% / +20.3% | | | | | | |
| B50 / D50 / V7ns, S25 | +1.2% / +8.1% / +14.7% | | | | | | |

- **H-FC1 FAILS** (FC2's HO return is negative: in the bear year funding was low, ~3.6%/yr on the short notional, and 4 transfers at
  ~1.2% of the sleeve each ate it). **H-FC2 had already failed in IS**; the HO repeats it (B50 +1.9% vs D50 +8.2%).
- Reading: on THIS account a cross-venue carry is a fee-transfer machine. The same funding stream on a 1,000+ USD sleeve held at ONE
  venue that offers both spot and perp in one margin account (no transfers) earned ~6.5-6.9%/yr in 2020-2025 (IS, descriptive), and
  on the HO year (post hoc, descriptive, logged as a trial) earned +1.1% to +1.7% (1,000-10,000 USD sleeve; funding 1.7-1.8% of
  sleeve equity). That is a USD-yield product for a larger account with venue/custody risk, not an edge that grows an 85 USD account.

### RG (descriptive only: no variant passed the IS gate)
| variant | HO excess t | HO excess %/yr | HO raw %/yr | exposure | MaxDD | trades |
|---|---|---|---|---|---|---|
| ungated L g2% / g1% | 0.61 / 0.45 | +4.2 / +3.6 | -11.0 / -32.8 | 0.29 / 0.69 | -22.6% / -40.5% | 23 / 27 |
| L g2% ADX keep / flat | -0.49 / 2.24 | -1.7 / +3.8 | -3.2 / +3.0 | 0.03 / 0.01 | -8.7% / -0.8% | 10 / 11 |
| L g2% MA keep / flat | -1.67 / -0.72 | -10.9 / -2.0 | -12.5 / -2.3 | 0.03 / 0.01 | -15.4% / -3.4% | 1 / 3 |
| L g1% ADX keep / flat | 0.18 / 1.41 | +0.8 / +4.9 | -3.8 / +2.8 | 0.09 / 0.04 | -8.4% / -2.3% | 24 / 31 |
| L g1% MA keep / flat | -1.50 / -0.29 | -14.4 / -1.1 | -16.7 / -1.6 | 0.04 / 0.01 | -22.3% / -4.8% | 15 / 18 |
- The only positive HO cells (ADX + flat) had the WORST in-sample t (-3.33, -4.14): sign flips between periods, i.e. noise. Picking
  them now would be selection on the held-out year. The MA rule flagged only 5% of HO days as sideways (a trending bear year).
- **RG verdict: a regime switch does not rescue the grid.** Together with zero_fee_edge (72 ungated ladders, none survived) this
  closes the "grid for sideways markets" lead on BTC spot at this account size for now.

### Count and honesty notes for Appendix A
- Cells run: RG 24 (+6 control re-runs), FC 8 sleeve cells + 6 blend cells + 4 scale sensitivities = 38 registered + 10 descriptive.
  One bug fixed before the HO (premium back-fill). The HO year was opened once by this study; it is non-virgin (opened 6+ times before
  for other questions; first time for carry and gated ladders).
- My expectations that were wrong: FC1 (+1.5%, not +3-5%) and the size of the fixed-fee drag; FC2's HO sign; I expected gating to
  raise the ladder's t, it lowered it in 8/8.
- Limits: the carry uses Binance funding as the perp venue's funding and Bitstamp as the spot price; transfer fees (1 USD / 3 USD) are
  assumptions, not quotes (CEX.IO withdrawal fees were not readable here); the 00:00 UTC funding settlement on an entry day is
  credited although a real entry would miss it (tiny); blends ignore that halving the core's capital makes the exchange minimum bind
  more (it would need an account of ~110 USD for V7's 25-point steps on a 50% sleeve); RG reuses zero_fee_edge's fill model
  (Bitstamp minutes, 1 bp trade-through, no queue).
- Web: Binance USD-M regular tier 0.02% maker / 0.05% taker per Binance's FAQ (search summary; the FAQ defers to a live fee table):
  https://www.binance.com/en/support/faq/360033544231 . No CEX.IO perpetual/funding product was found by search
  (results listed other venues only); CEX.IO Spot docs say "does not provide leverage trading, loans" (fetched in
  gap_instruments_short_yield.md).

# Appendix B: sources

Research notes read (all under `/home/user/0.01/research_notes/`):
- `מחקר תחרותי לפי המטרה/`: zero_fee_edge.md, vol_targeted_core.md, market_making.md, cross_venue_data.md, competitive_landscape.md,
  self_improving_loop.md, gap_instruments_short_yield.md, gap_core_risk_shape_gate.md (+ core_risk_shape_gate.md pointer),
  gap_invariant_fault_coverage.md.
- `ביקורת מלאה של הבוט והמערכת/`: engine_architecture.md, executor_money_path.md, learning_decisions.md, web_forecasting_ai_execution.md,
  web_reliability_architecture.md, web_research_allocation.md.
- Repository: `BTC_Bot_Live/app/` module docstrings and code (risk.py, margin.py, carry.py, regime.py, harvest.py, livebot.py, engine.py,
  consent.py, authority.py, loop.py, trials.py, seqtest.py, evaluate.py, cexapi.py, allocator.py, attrib.py, markouts.py,
  replayvenue.py, guardian.py, futx.py), `research_8.1/` (R2 stops failed, R3 harvest passed per lot), CHANGELOG.txt.

Web (this roadmap; earlier studies list their own):
- CEX.IO Spot Trading API documentation (fetched by gap_instruments, saved copy re-read here): key permission levels Read / Trade /
  Funds Internal / Funds Wallet / Funds External; withdrawals to wallet need "Funds Wallet"; IP whitelisting described for FIX/WS;
  "Currently, CEX.IO Spot Trading does not provide leverage trading, loans, etc." https://trade.cex.io/docs/
- Binance USD-M futures regular tier 0.02% maker / 0.05% taker (search summary; the FAQ defers to a live table):
  https://www.binance.com/en/support/faq/360033544231 , https://www.finder.com/binance-futures-fees
- Search for a CEX.IO perpetual / funding product returned only other venues' pages (no CEX.IO result), e.g.
  https://docs.coinmetrics.io/market-data/market-data-overview/funding-rates/funding-rates (funding mechanics, search summary).

Files of this roadmap's tests: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_edge_first/` - `prereg.md` (+ sha256),
`scripts/data.py`, `scripts/fc.py`, `scripts/fc_is.py`, `scripts/rg.py`, `scripts/rg_is.py`, `scripts/holdout.py`; `out/fc_is.json`,
`out/rg_is.json`, `out/ho_results.json`, `out/trials.jsonl`, `out/HO_OPENED`, `out/daily_ohlc.pkl`.

Memory: the user's memory index was empty; nothing from memory was used.
