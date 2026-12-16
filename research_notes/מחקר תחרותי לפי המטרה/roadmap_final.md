# Final roadmap: the judge's scores for the three competing roadmaps, and one synthesized plan

Written 2026-12-16 (UTC) by the judging subagent of the workflow "goal-directed competitive research". No repository code was changed.
Judged: `roadmap_edge_first.md`, `roadmap_robustness_first.md`, `roadmap_competitive_product.md` (all in this folder, read in full).
Also read: the six-part audit (`research_notes/ביקורת מלאה של הבוט והמערכת/`, the executor and learning parts in detail), the gap studies
this folder cites (spot checks), the code (`BTC_Bot_Live/app`, V0.10 work in progress, read only) and each roadmap's own test outputs.
One small pre-registered check of my own (section 0, V1). Scripts and outputs:
`/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_final/`.

---

## תקציר בעברית

**הציונים (1-10 לכל קריטריון; 50 = מקסימום):**

| קריטריון | edge_first (קודם רווח) | robustness_first (קודם חוסן) | competitive_product (מוצר תחרותי) |
|---|---|---|---|
| התקדמות למטרה | 7 | 6 | 7 |
| חוזק הראיות | 6 | 8 | 7 |
| בטיחות לכסף אמיתי | 7 | 9 | 8 |
| ישימות (הקוד הזה, אדם אחד, Windows 4GB) | 6 | 7 | 6 |
| מדידות | 8 | 9 | 9 |
| **סה"כ** | **34** | **39** | **37** |

**המנצחת: robustness_first.** היא הכי בטוחה לכסף, הראיות שלה הכי נקיות (כולל בדיקה חיה שאין ל-CEX.IO חוזים עתידיים, ומינימום
100 USDT לחוזה ב-Binance/Bybit שהאחרות פספסו), והסדר שלה נכון: קודם נתיב כסף שלא נשבר בשקט. החולשה שלה: המשתמש לא רואה כלום
חדש חודשים, ושעוני הראיות (שורט על נייר, צללים) מתחילים מאוחר מדי.

**מה הושתל מהאחרות:**
- מ-competitive_product: דף "אמת הכסף" ושליטה מהטלפון כבר ב-V0.11 (קריאה בלבד, בלי סיכון לכסף); לוח מדדים M1-M13 כהגדרה של
  8/10; בוטים חינמיים R3/R5 כחשבונות נייר מיד; תקציב פשטות (מחיקת כ-13,400 שורות בלי מסלול לכסף); פונקציית מטרה עם "חוגה"
  (k×V7ns, בטוחה מבנית) מול "צורות" (מועדפות היסטורית, לא מוכחות) ובדיקת ישימות לפי גודל החשבון; מבחן רגרסיה FW; ה-AI במושב בטוח.
- מ-edge_first: להתחיל מיד את שעוני הראיות בלי הון (שורט על נייר בגודל של V7, ארבעה צללים, carry על נייר); שומר עמלה W9;
  רמפה בלוטים ולא באחוזים; תקציב הפסד לפי סטיית המעקב (3 סטיות תקן × שורש הימים); הקפאת הרחבות ב-1.5 × הירידה של V7ns; רשימת
  "לא בונים".
- חדש אצלי: לסגור **כבר עכשיו** את המסלולים האוטומטיים שמעלים סיכון בכסף אמיתי בלי אישור (authority מקדם לקחים ומדליק AI
  לבד, F28; רצפת ההימור של הקונצנזוס, F8; מעבר אוטומטי של המרג'ין מנייר לכסף, 9.9.19). זה סותר היום את הכלל של המשתמש.

**בדיקה שלי (נרשמה מראש, רק בתוך המדגם):** המחזור של הליבה הוא 6-27 פעמים ההון בשנה. לכן מדיניות הביצוע ב-0% שווה 0.1-0.8
נקודות CAGR בשנה (0.1-0.7$ בשנה על 85$), ולא "+5 נקודות" כפי ש-edge_first כתבה: 5 הנקודות הן ערך העמלה האפסית עצמה
(71.0% ב-0%, 66.5% ב-0.10%, 66.1% ב-0.25%). הערך העיקרי של המדיניות הוא נאמנות למעקב, לא דולרים.

**מפת הדרכים המאוחדת:**

| גרסה | מה |
|---|---|
| V0.10 | לסגור את 22 תקלות הכסף (בעבודה), ולכבות מסלולים אוטומטיים שמעלים סיכון בלי אישור |
| V0.11 | לראות ולעצור: אינווריאנטים שמתריעים, דף אמת הכסף, טלגרם דו-כיווני, שומר עמלה, בוטים חינמיים על נייר, ושעוני ראיות בלי הון |
| V0.12 | לתקן ולזכור: סולם פעולות בטוחות בהדרגה, יומן אירועים עם רישום לפני שליחה, ספרי דולר, הרצה של המצב האמיתי, A/B לביצוע |
| V0.13 | תהליך כסף אחד וקטן: פיצול, חוזה תוכנית, תאום V7 אינקרמנטלי, אכיפת אישור, מעבדה מחוץ לתהליך, ארכוב כ-13,400 שורות |
| V0.14 | שכבת סיכון קשיחה, פונקציית מטרה, רמפה בלוטים, רשימת פעולות API מותרות, ביצוע 0% בכסף (קנרית) |
| V0.15 | מנוע למידה כן: יומן עם מצב שוק, תקציב אלפא, PBO/DSR מחייבים, קנריות, AI במושב בטוח |
| V0.16 | לוח בקרה מלא, תור אישורים, מרשם מנגנונים, סולם גדילה, 6 דפים ו-60 מפתחות לכל היותר |
| V0.17 | מקור רווח חדש ראשון בכסף אמיתי: השורט של V7 ב-1x במרג'ין של CEX.IO (החלטה שלך; יכול לבוא מיד אחרי V0.14) |
| רציף | הפקדות לפי עמידה ביעדי תפעול; תרגיל תקלות חודשי; הערכת צללים כל 28 יום |

**כנות:** "טוב מ-V7" לא אפשרי בחשבון ספוט ב-CEX.IO; "טוב מהחזקה" הוכח על ההיסטוריה (p 0.005); "טוב מבוט מגמה חינמי" ידרוש
11-46 שנות רשומה. 8/10 בביצוע, בהקצאה, באמינות ובלמידה כנה אפשר להשיג תוך כ-5-7 חודשים. הדולרים יבואו מהליבה שרצה בלי תקלות,
מהפקדות, ואולי מהשורט (2.7-3.7$ בשנה בממוצע, כ-21$ בשנת דוב; לא מובהק).

## Summary (English)

1. **Scores (out of 50):** robustness_first 39, competitive_product 37, edge_first 34. Robustness_first wins on safety (9), evidence (8)
   and measurability (9). Its weakness is speed: nothing user-visible for months, and the zero-capital evidence clocks start late.
2. **Errors found while judging** (section 2.3): edge_first attributes the value of the zero fee (about 5 CAGR points) to the execution
   policy, which my pre-registered check puts at 0.1-0.8 points/yr; edge_first and its ledger miss that a ~42 USD perp leg is below the
   100 USDT minimum notional on Binance/Bybit; all three cite "96-171 of 288 bars undecided" as today's state, but KNOWN_LIMITS dates it
   to 9.9.10 with a second copy running, so the current rate is unknown and must be measured first; none of the three closes the live
   risk-raising automatic routes (authority F28, consensus stake floor F8, margin paper-to-live AUTO) before V0.12-V0.13.
3. **The synthesized roadmap** keeps the robustness spine (faults -> invariants -> event log -> process split -> risk/objective ->
   learning -> dashboard -> one new source) and runs two parallel tracks from V0.11 that cannot lose money: a read-only money-truth page
   with phone control, and zero-capital evidence clocks. Eight releases, V0.10-V0.17; about 5 months to a robust base and 8-9 months to
   the full spec.
4. **What the account can expect:** V7ns's return executed within one lot (IS 2014-2025 CAGR 71.0% at 0%, 66.5% at 0.10%, 66.1% at
   0.25% per side, MaxDD -65.5%; the held-out bear year -3.3% vs BTC -47.8%), plus optional, user-decided upgrades that are not
   statistically proven: a lower-drawdown risk shape and V7's short on CEX.IO Margin.

---

## 0. PRE-REGISTRATION of the judge's own check (written 2026-12-16 ~03:25 UTC, before any number below was computed)

The three roadmaps disagree about one number that changes the order of work: what the 0%-fee EXECUTION POLICY (take at the touch
instead of the 4-hour maker-first wait) is worth to this account.
- `roadmap_edge_first.md` (ledger row 3, M2): "+5 CAGR points/yr vs paid fees", "about +4 USD/yr".
- `roadmap_robustness_first.md` (1.2): "+0.5 to +1 USD/yr (turnover ~25x equity x a few bp)".
My reading before computing: the 5 points are the value of the FEE BEING ZERO (V7ns IS CAGR 71.0% at 0% vs 66.0% at 0.25%/side, frontier
A.3 of `roadmap_competitive_product.md`); that value exists whatever the policy is. The policy itself only changes the per-trade cost
between maker-first (~4 bp measured in research_V0.04) and an immediate take at 0% (~2 bp half-spread), so its value is about
2 bp x the core's yearly one-sided turnover.

**Check V1 (descriptive, no hypothesis, no selection, nothing promoted):**
- Data: the core_risk_shape study's stored V7ns series (`goal_research/core_risk_shape/out/eq_all.pkl`: real-85 equity/trades `C0` at
  cex0 and the target series `TGT['C0']`). IN-SAMPLE ONLY: 2014-01-01..2025-12-08. The held-out year (2025-12-09..2026-12-08) is NOT
  read by this check.
- Metric: yearly one-sided turnover of the core = sum over trades of |traded USD| / mean equity, per calendar year and over the IS;
  trades per year; then the implied policy value = turnover x {1, 2, 3} bp, in CAGR points and USD/yr at 85 USD.
- Expectation written now: turnover 10-30x a year, policy value 0.2-0.9 points/yr (0.2-0.8 USD/yr). If turnover is above 100x a year
  the edge_first figure would be closer to right, and the synthesized roadmap moves the execution policy earlier.
- Variants: 1 (this one). It uses no market data beyond the stored series and fits nothing.

**Amendment V1-a (written before computing, after reading only the pickle's layout):** the stored trade record `TRD` holds trade COUNTS
over the whole series (held-out year included), not traded USD, so it is not used. Turnover is estimated two ways on the IS only:
(a) the sum of |change of the V7ns daily target| (`TGT['C0']`, a lower bound: it misses the 2% band re-trades and the range bid);
(b) the cost sensitivity of the IS real-85 equity: (annual log growth at cex0 - at cex10) / 0.10% and (cex0 - cex25) / 0.25%, which
counts every trade the simulator made. Nothing else changes.


**V1 results (computed 2026-12-16 ~03:35 UTC after the pre-registration and amendment above; `scripts/v1_turnover.py`,
`out/v1_turnover.json`; section 0's text above is unchanged since it was written: sha256 prefix e1f4e417ab6234bc of
`out/section0_frozen.md`).**

| quantity (IS 2014-01-01..2025-12-08, V7ns real-85) | value |
|---|---|
| (a) sum of \|change of V7ns target\| per year (lower bound) | 5.7x equity (3.0x in 2020 to 8.0x in 2021/2024); 13.9 target changes a year |
| CAGR at cex0 / cex10 / cex25 | 71.05% / 66.47% / 66.11% |
| (b) implied one-sided turnover from cex0 -> cex10 | 27.2x equity a year |
| (b) implied turnover from cex0 -> cex25 | 11.7x equity a year |
| policy value at 2 bp saved per traded dollar | 0.11 (a) to 0.54 (b, cex10) CAGR points a year; 0.10-0.46 USD/yr on 85 USD |
| policy value at 1-3 bp | 0.06-0.82 points a year; 0.05-0.69 USD/yr |

Reading:
- Turnover is 6-27x equity a year, inside my written expectation (10-30x for (b); (a) is a lower bound and came in below it). The
  execution policy is worth about 0.1-0.8 CAGR points a year, i.e. **well under 1 USD a year** at 85 USD. Robustness_first's
  "+0.5 to +1 USD/yr" is at the top of this range; edge_first's "+5 CAGR points / +4 USD/yr" is the value of the fee being zero,
  which no policy creates.
- The two cost-sensitivity estimates disagree (27x vs 12x) because the stored series is not monotonic in cost (cex25 is almost equal
  to cex10). That is a property of the simulator's cost settings (path effects at the exchange minimum or a different execution mode
  at higher fees), not examined here; it does not change the conclusion.
- Consequence for the plan: the execution policy is a FIDELITY item (no 4-hour lag behind V7, no unfilled core orders), not a profit
  item. It goes through a replay A/B (V0.12) and a live canary (V0.14). The fee WATCHDOG (W9) is a different matter: if the 0% fee ends,
  V7ns loses about 4.6-5.0 CAGR points a year, and every cost-sensitive card changes sign, so W9 ships early (V0.11).
- Trials: 1 descriptive check, no held-out data read, nothing promoted.

---

## 1. How the roadmaps were judged

### 1.1 Criteria (as given) and what each score means
- **Progress toward THE GOAL:** how much of the user's goal (grow the real account at controlled risk; better than holding and than
  frozen V7; self-detecting and self-repairing; honest learning; at least 8/10 in prediction, decisions/learning, profit, execution and
  capital allocation) the roadmap delivers, how soon, and whether its return sources are actually reachable on this account.
- **Strength of evidence:** pre-registered tests that are relevant to the decision, done correctly; numbers that match their sources;
  correct attribution; feasibility facts checked.
- **Safety for real money:** the chance that following the plan loses or strands money through faults, unapproved risk, or too many
  money-path changes at once; whether exits can ever be blocked.
- **Feasibility:** one developer plus Claude Code, a ~40k-line codebase that ships every few days, a 4 GB Windows home PC.
- **Measurability:** every release has numeric goals that can be checked in days or weeks, with a stated test.

### 1.2 What I verified (not taken on trust)
- **The roadmaps' own tests ran as described.** Pre-registration files exist and hash as stated (edge_first `prereg.md` sha256 prefix
  27f93183ab862b56; competitive `PREREG_frozen.md` d73f89d60867f9c5). File times show pre-registration -> in-sample -> held-out in that
  order for all three (edge 02:31 -> 02:33/02:34 -> 02:34:59; robustness FUND 02:32:26 -> 02:32:44, REG 02:34:19 -> 02:34:55; competitive
  02:49 -> 02:54:57 -> 02:56:03). Headline numbers match the JSON outputs (e.g. robustness FA0 V1/R IS 6.62%/yr, NW t 10.56, HO +1.56%;
  edge FC2/R IS 3.09%, HO -3.27%; competitive R067 HO -57.9%). One procedural weakness: robustness_first and edge_first opened the
  held-out year 18-47 seconds after the in-sample run, in the same command, so the in-sample results were written but not reviewed
  before the opening. The decision rules were fixed in advance, so the verdicts stand.
- **The two carry tests agree once read correctly.** One venue at 85 USD: +6.6%/yr IS, +1.6% HO (robustness). Two venues at 85 USD with
  ~1 USD per transfer: about 0 to negative (robustness V2 -3.3% IS; edge FC1 +1.5% / FC2 +3.1% IS, both negative HO). The difference
  between the two-venue numbers comes from the rebalance band (+-20% vs [0.75, 1.333]) and the gating. Edge_first's "[N] at this size" is
  right but for a secondary reason: the binding constraint is that the perp leg cannot be opened (next point).
- **Perp minimum notional.** A web search summary confirms Binance's BTCUSDT perpetual minimum notional of 100 USDT since 2023-11-02,
  adjustable without notice, readable from `GET /fapi/v1/exchangeInfo`
  ([Binance announcement](https://www.binance.com/en/support/announcement/updates-on-minimum-notional-value-for-btcusdt-and-ethusdt-perpetual-contracts-2023-11-02-e4384cba297a4bd2a154be644d5d76f9),
  [Binance contract specifications](https://www.binance.com/en/support/articles/360033161972)). fapi.binance.com, api.bybit.com and
  api.hyperliquid.xyz are blocked here, so the live values were not read. Hyperliquid enforces about a 10 USD minimum order value
  according to third-party guides ([Chainstack](https://docs.chainstack.com/docs/hyperliquid-order-precision),
  [Hyperliquid contract specifications](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications)), so the size
  block is venue-specific, not universal; that venue adds on-chain custody and jurisdiction risk (robustness_first lists Hyperliquid
  with its minimum "unclear"; none of the three uses it).
- **Code facts.** None of `invariants.py`, `objective.py`, `ramp.py`, `phone.py`, `eventlog.py`, `truth.py`, `mechanisms.py`,
  `simcore.py` exists; no `fit_min`, `cash_claims`, `step_ok`, `plan_applied` or `events.jsonl` in `app/`; Telegram is push-only
  (`engine.py:225`, `sendMessage`, no `getUpdates`); `cexapi.py` has no permission check; `margin.py` `DEF` has `short_share=.5`
  (of a pot that holds half the account, i.e. 25% of the portfolio, as edge_first says) and an `AUTO` paper-to-live schedule
  (`margin.py`, "9.9.19: paper first, then real money by itself"), held back only by `FROZEN_LIVE`; 46 HTML pages; `engine.py` 6,730
  lines, `livebot.py` 3,949 lines. The V0.10 work in progress (git diff since V0.09: `engine.py` +234, `livebot.py` +178, control page,
  governance, harvest real-money confirmation) has not yet implemented the audit's E-fixes.
- **"96-171 of 288 bars undecided on 4 GB".** All three roadmaps cite it as today's state. `KNOWN_LIMITS.txt` (9.9.10 entry) dates it
  to a real install where a second copy was running, says a second copy no longer starts since 9.9.10 ("that is the big cause"), and
  that the remaining fix is an engine that recomputes only what is new. The current rate is unknown; V0.11 measures it before the split's
  urgency is decided.
- **The spec's approval rule is violated today.** The audit (`learning_decisions.md` F28) shows `authority.py` auto-promotes every
  `ready` lesson and enables AI authority by itself; F8 shows the consensus stake has a floor that reaches real money; `margin.py` has the
  `AUTO` route above. All three roadmaps remove these only in V0.12-V0.13. The synthesized plan switches them to down-only in V0.10/V0.11.

## 2. Scores

### 2.1 Score table

| criterion | edge_first | robustness_first | competitive_product |
|---|---|---|---|
| Progress toward THE GOAL | **7** | **6** | **7** |
| Strength of evidence | **6** | **8** | **7** |
| Safety for real money | **7** | **9** | **8** |
| Feasibility (this codebase, one person, Windows 4 GB) | **6** | **7** | **6** |
| Measurability | **8** | **9** | **9** |
| **Total (of 50)** | **34** | **39** | **37** |

**Winner: robustness_first (39), the spine of section 4.** Competitive_product (37) supplies the user-facing product and the simplicity
budget; edge_first (34) supplies the evidence clocks and the capital policy.

### 2.2 Why each score

**edge_first**
- *Progress 7.* It puts every evidence-backed lever on its earliest date: faithful V7ns (V0.10-V0.11), the short-sleeve paper clock
  started at once (V0.11), an honest learning engine early (V0.12), the risk-shape choice (V0.13) and an SLO-gated deposit ramp. Its edge
  ledger is the clearest statement of where dollars can come from. Lost points: its second-largest dollar line (execution, "+4 USD/yr")
  is about 10x too high (V1), and its largest upgrade (the perp-venue short, "+7.5 USD/yr") cannot be opened at 85 USD on
  Binance/Bybit.
- *Evidence 6.* Good: a hashed pre-registration, two relevant tests (carry as the base, a regime-gated grid), every row labelled
  [E]/[P]/[S]/[N] with stress at 0.10% and 0.25%, failures reported plainly (8/8 gated grids lowered t). Lost points: the fee-vs-policy
  misattribution; the missed minimum notional (it affects rows 4 and 12 and release V0.15); the carry verdict tested only the two-venue
  85 USD case; "96-171 bars undecided" quoted as current.
- *Safety 7.* Strong policies (down automatic and up only with approval; lot ramp; rollback triggers; W9; staged L2; I14/I15).
  Lost points: V0.11 changes three money behaviours at once (L2 repair actions, a new execution policy, the risk layer); the durable
  event log comes after them (V0.12); the risk-raising automatic routes stay until V0.12-V0.13.
- *Feasibility 6.* V0.11 (four milestones in ~5 weeks) and V0.13 (objective, dashboard, two adapters) are overloaded for one person; the
  process split arrives last (V0.14), so the money path shares a process with ~390 lab rules per bar for five more months.
- *Measurability 8.* Numeric goals everywhere and a measurable 8/10 table; one goal is mis-specified ("value preserved +5 CAGR points").

**robustness_first**
- *Progress 6.* It makes the real account equal V7ns, which is the largest controllable dollar item, and its self-repair work (R1-R2)
  is the most complete answer to "detects and fixes its own faults". Lost points: the objective, the learning engine and the dashboard
  (spec items 3-5) arrive in V0.14-V0.16, 4-6 months out; the free-bot benchmark only in R4; the short's paper clock only "after R3", so
  the earliest real short is late 2027. For a user who asked for ambitious, visible progress this is too slow.
- *Evidence 8.* Two well-designed tests: one-venue vs two-venue carry (the most informative carry result of the three), and a regime
  table (D-R1) that shows directly that the detector carries no direction information in-sample (TREND_DOWN days +17 bp/day vs
  sideways +12). A venue-fact table with V/S/U labels, a live probe (CEX.IO /futures, /perpetual, /derivatives return 404) and the
  100 USDT minimum. Lost points: in-sample and held-out run in one command; "96-171 bars" quoted as current; its execution value
  (+0.5-1 USD/yr) is at the top of the measured range.
- *Safety 9.* Calendar-time gates on every release (7/14/28/28/14/30 days), write-ahead and a fsync'ed event log BEFORE the split,
  1,000 kill-at-a-random-point runs, a real-state replay on every release, L2 enabled one invariant at a time, L3 never blocks exits,
  one new source at a time and never within 14 days of a breach on its path. Only gap: the risk-raising automatic routes stay until R3.
- *Feasibility 7.* One theme per release, sized for one person, R4-R6 overlapping R2-R3's gates. R3 is the one large refactor and is
  isolated. 4-6 months is credible.
- *Measurability 9.* The most precise targets of the three (tolerances 0.25 USD, g = 2, collar 1.003, X = 1 h, N = 3; 1,000 kill runs;
  0 unapproved diffs).

**competitive_product**
- *Progress 7.* The user sees the main product change in about a month (money-truth page, phone control, read-only invariants, free-bot
  benchmarks, honest AI facts), all without touching money. The north-star board M1-M13 is the best operational definition of "8/10 in
  every area". The objective frontier (dial vs shapes, feasibility at the account size) is the most usable answer to spec item 4. Lost
  points: the L2 safe actions (the "fixes its own faults" half of the goal) are never scheduled explicitly; the short's paper clock starts
  at P6 (V0.16); P2's simulator unification has indirect money value.
- *Evidence 7.* FW is rigorous (hashed pre-registration, simulators checked trade-for-trade against references, 301 configurations
  counted, HO opened once) and measures something real: the hyperopt workflow turned "Sharpe 2.62" and "+40.6%/yr" into -57.9% and
  -50.4%. But it answers a side question (is the Freqtrade path bad?) rather than "where does this account's money come from"; item-1
  evidence is borrowed from the siblings. The frontier and code census are solid descriptive work.
- *Safety 8.* P1 is read-only on money; the approval rule is enforced in the planner with a property test (P3); a static test keeps the
  AI away from order actions; a Funds-* allowlist. Lost points: no explicit repair ladder; P3 bundles the split, the event log, the
  deletion of ~13,400 lines, a 751 -> 60 key config migration and 46 -> 6 pages in one money-path release.
- *Feasibility 6.* Deleting a third of the code helps a one-person team in the long run, but P3 is too large for one release, and P2
  refactors `measure.py`/`evaluate.py` (risk to published numbers) for modest money value. 5-7 months.
- *Measurability 9.* M1-M13 each with target, today, source and release; a simplicity budget in numbers.

### 2.3 Errors and overstatements found (each is corrected in the synthesized plan)

| # | roadmap | claim | finding | effect on the plan |
|---|---|---|---|---|
| 1 | edge_first | execution at 0% "+5 CAGR points/yr", "+4 USD/yr" | the 5 points are the fee's value (V1: 71.05% at 0% vs 66.47% / 66.11% at 0.10% / 0.25%); the policy is worth 0.1-0.8 points (0.1-0.7 USD/yr) | execution policy = fidelity item, A/B in V0.12, live in V0.14; W9 early |
| 2 | edge_first | perp short S1 "+7.5 USD/yr", perp adapter in V0.13, M9c on a perp venue | V7's 50% short at 85 USD is ~42 USD, below the 100 USDT Binance/Bybit minimum (search summary); a ~10 USD minimum exists on Hyperliquid (third-party summaries) with on-chain custody risk | no perp adapter at this size; S1 behind the scale ladder (>= ~250 USD and a user venue decision) |
| 3 | edge_first | funding carry "[N]" from a two-venue test | correct verdict, wrong main reason: one venue earns +6.6%/yr IS (robustness), but the perp leg cannot be opened at 85 USD | carry = paper ledger + scale-ladder unlock |
| 4 | all three | "96-171 of 288 bars undecided on 4 GB" as today | dated 9.9.10 with a second copy running (KNOWN_LIMITS); current rate unknown | V0.11 measures `plan_applied` first; a switch moves lab per-bar work off the money host if the rate is above 0.5% |
| 5 | all three | risk-raising automatic routes removed in V0.12-V0.13 | they contradict the user's rule today (F28 authority auto-promotion and AI enable, F8 stake floor, margin `AUTO`) | down-only switches in V0.10 (or first item of V0.11), deletion in V0.13 |
| 6 | robustness, edge | HO opened 18-47 s after IS, same command | procedure weaker than "write IS into notes, then open"; rules were fixed in advance, verdicts stand | the synthesized plan's process rule: IS reviewed in the notes before any HO opening |
| 7 | competitive | self-repair (L2) | not scheduled; only L0/L1 in P1 | L2/L3 ladder in V0.12 (robustness R1 design + the six corrections) |

### 2.4 The best ideas in each (all grafted into section 4)
- **robustness_first:** the release order and the gates; write-ahead + event log before the split; 1,000 kill runs; the real-state replay
  (audit F47) on every release; staged L2; "one new source at a time, never within 14 days of a breach on its path"; the venue fact table;
  the regime table D-R1; "control risk by shape, not by stop-outs".
- **competitive_product:** money truth + phone control first (read-only); the north-star board M1-M13; free-bot benchmarks as paper
  accounts; the simplicity budget (<= 10 modules / 8,000 lines in the money process, <= 6 pages, <= 60 user keys, 0 bare
  `except: pass` in the money path) and the census of ~13,400 removable lines; the objective frontier with the dial "certain by
  construction" vs shapes "history-favoured, not proven", and feasibility at the account size; the FW regression test; the AI in a safe
  seat with a static import test; aisuper facts generated from measured state; the mechanism registry and the scale ladder; the illusion
  gap on every card.
- **edge_first:** the edge ledger in USD with evidence labels; start the zero-capital clocks at once (short paper at V7's size with the
  `short_share` fix; four registered shadows; carry paper); the W9 fee watchdog; the lot-based ramp (0 -> 1 lot -> 2 lots -> 50% ->
  100% of the deviation, because 10% steps are below the minimum); loss budgets scaled to tracking error (3 sd x sqrt(days)); expansion
  freeze at 1.5x V7ns's IS p95 drawdown; the monthly chaos drill; the SLO-gated deposit ramp; the kill list.
- **Not grafted:** competitive P2's full simulator rewrite (`simcore.py` replacing research fills): high refactor risk to published
  numbers for modest money value; replaced by an illusion-gap field and a live-fill vs replay comparison. Edge's perp adapter in V0.13
  (item 2 above). Robustness's dashboard-last order (the read-only money page moves to V0.11).

---

## 3. The user's upgrade spec, item by item (exists today / missing / release / test)

Release numbers are those of the synthesized roadmap (section 4). "Evidence" gives the verdict that decides how far the item goes.
Venue facts: V = verified in this or a sibling session, S = search summary, U = unknown.

### 3.1 Item 1: mechanisms combined by market regime

| sub-item | exists today (file) | missing | evidence and venue | release | its test |
|---|---|---|---|---|---|
| 1a Funding-rate arbitrage (spot long + perp short) as the BASE | `app/carry.py` (34 lines, paper backtest; its docstring: basis, liquidation, exchange risk not modelled); `app/futx.py` (113 lines, Binance futures TEST network only); `multi.py` frozen paper funding track; Binance funding data in `data/research_cache/funding` | a perp venue client; a two-leg manager (legs equal within 1%, margin ratio, basis, venue-exposure cap); a minimum-notional check; a modelled paper sleeve | Real but small: one venue +6.6%/yr IS, +1.6% HO (robustness B.1-B.2); two venues lose (robustness V2 -3.3% IS; edge FC2 -3.2% HO). CEX.IO: no perps (V, 404), Spot has no leverage (V), Margin PAYS rollover (V). Binance/Bybit BTCUSDT min notional 100 USDT (S) > the ~42 USD leg. **Not the base at 85 USD; the core is the base.** | descriptive paper ledger V0.11; modelled paper + test-network two-leg rehearsal V0.16 (mechanism registry); live only through the scale ladder (>= ~250 USD on one venue with spot and perp in one margin account, user venue decision) | 60-90 days forward paper with real funding and basis marks; 30 days testnet with 0 leg mismatches > 1%; card -> approval -> lot ramp |
| 1b Grid bot for sideways markets | `app/harvest.py` (125) + harvest sleeve in `livebot.py` (real/shadow/paused; V0.09 release; V0.10 reserve and real-money confirmation in progress) | nothing worth building | Refuted: 0/72 ungated ladders survive HO (zero_fee_edge); gating to sideways lowers return in 10/10 (edge RG 8/8, robustness REG 2/2); the ladder earns most in up-trends; -22% to -42% in the 2026 bear year | V0.10 money-path fixes; a real budget only as a user-approved card with a loss budget and the I5 release; labelled forward record from V0.15 | fault/clean pairs (V0.10); forward record by regime label |
| 1c Trend rules, LONG | `frozen/reverse_bot_v7.py` (frozen V7), twin `engine.decide_rt`, executor core chase in `livebot.py` (2% band, GTD) | free-bot benchmarks R3 (TSMOM) / R5 (Donchian) as paper accounts; an incremental V7 twin | [E] V7ns beats holding (dSharpe +0.35, p 0.005, 2014-2025); ties the free ensembles (proof of superiority would need 11-46 years) | benchmarks V0.11; incremental twin V0.13 | V7 targets bit-identical over all history and 30 live days |
| 1c' Trend rules, SHORT | V7's short window in the frozen code; `app/margin.py` (669 lines; read/paper/live, live frozen; leverage 1; liquidation distance >= 50%; caps 3%/day, 15% total; `short_share` 0.5 of a pot of half the account = 25% of the portfolio; an `AUTO` paper-to-live route); `cexapi.CexMargin` (only `getPositions`) | `short_share` reproducing V7's size; verified open/close action names; the real rollover rate; a mandatory exchange-side Stop Limit; invariants I13-I16; approval-only route (remove `AUTO`) | [P]: CEX.IO Margin with locks (S3) +3.2-4.3 pts (+2.7-3.7 USD/yr), +21.5 USD in the 2026-like bear year; without the day cap (S2) +7.1 pts at 5%/yr rollover, +1.1 at 43.8%/yr; p 0.12-0.23 (not significant). Margin: BTC-USD shortable, 1x, min 0.00026 BTC, collateral BTC/ETH/USDT, country restrictions (V); rollover rate U | `AUTO` off V0.10/V0.11; paper at V7's size V0.11; real money V0.17 (user decision) | paper within +-0.5 pts per episode of the model; a 1-lot live round trip; harm e-process; 0 liquidations |
| 1d Regime detector that picks the mechanism and its weight | `app/regime.py` (55, unusual-market z, warn only); `app/statemachine.py` (128, operational states); `evaluate.py` per-regime reports; `allocator.py` (170, caps, shadow by default); `magnitude.py` (HAR, passed t 5.59) | one label set on every decision and fill; per-regime P&L | Refuted as an exposure or mechanism switch: vol regime (3 tests), funding/premium, ADX/MA-gated grid, ER30/SMA200 composite (-36 CAGR pts IS; won the bear year +17.6% vs -3.3%, the known PBO pattern). The only regime model with evidence is V7's own 0/25/50/75/100% target | labels V0.15 (V7 state, ER30/SMA200, HAR quintile, statemachine); RS1 as a paper card from V0.11; weights move money only through a forward card | 100% of fills labelled; RS1 card at alpha 0.0125, no route to money until it passes |

### 3.2 Item 2: a hard risk layer inside the app

| sub-item | exists today (file) | missing | evidence | release | its test |
|---|---|---|---|---|---|
| Position size as % of the portfolio | V7 target x `risk_dial`; `risk.py` (251) `max_btc_exposure_pct` (100 = off), `max_buy_usd`; `allocator.py` caps; `livebot` `max_order_usd` | `max_order_usd` under the minimum blocks every exit (E05); one `fit_min()` sizing at the real order price (E04/E06/E09); per-mechanism caps from the objective | spot exposure <= 100% is already a hard cap; vol caps failed | V0.10 (E05, fit_min); V0.14 caps | fault/clean pairs; I9 drill: 0 exits blocked |
| Automatic stop-loss | swing Stop Limit; `margin.py` 3%/15% caps; harvest none by design; core none by design | E35: a manual halt cancels protective orders; mandatory exchange-side Stop Limit on every short/leveraged leg (I13) | price stops on the core failed (research_8.1 R2 4/4); DD brake -14.5 CAGR pts (vol_core); `risk.py` dd_block 497,331 -> 16,739 | V0.10 (E35); I13 detect V0.11; mandatory V0.14 | replay table of every stop; drills |
| Low leverage | `margin.py` leverage 1, `allow_2x` False, liquidation distance lock (configuration) | I14 leverage <= 1 and I15 distance >= 50% as code invariants; 2x only by consent ticket | 2-3x added 2-6 liquidations and no return (gap_instruments) | V0.14 | invariants hold 100% in drills |
| Daily-loss and maximum-drawdown stops | `authority.py` (238) 20% DD / 5% day freeze; `risk.py` dd_warn 25% / dd_block 35% (off); expectation halt (E33) | entry-blocking day-loss and max-DD stops derived from the objective; expansion freeze at 1.5x the chosen shape's IS p95 drawdown (never forced sells); satellite loss budgets 3 sd x sqrt(days) | a flat 2% budget fires on noise in 49-80% of years for core-scale cards (core_risk_shape 7.1) | V0.10 (E33 hysteresis); V0.14 | replay table; 0 forced core sells |
| Manual kill switch | halts, `liquidate()` in `livebot.py`, auto-kill on order bursts; Telegram push-only (`engine.py:225`) | two buttons ("stop new, keep protective orders" / "stop and flatten", E35); phone commands | Freqtrade's /stopentry /forceexit is the field standard (competitive C.1) | V0.10 (two buttons); V0.11 (`phone.py`) | /kill <= 30 s; /stopentry keeps protective orders; flatten <= 2 min on the mock |
| API keys without withdrawal permission | keys local in `secrets/`; V0.08 duplicate-install quarantine; `cexapi.py` (488) has no permission check | an action allowlist in `cexapi.py` (only `get_*`, `do_my_new_order`, `do_cancel_*`; any Funds action refused); a start-up attestation of Read + Trade only and an IP whitelist (CEX.IO documents both; no API call reports a key's permissions) | 3Commas key leak 2022 (competitive, search summary) | V0.14 | a test proves no Funds-* action can be sent; trading refused without the attestation |

### 3.3 Item 3: a learning engine

| sub-item | exists today (file) | missing | evidence | release | its test |
|---|---|---|---|---|---|
| Full trade journal with the regime of every trade | `livebot._journal` -> `journal.csv`; `orders_life.jsonl`; `decisions.py` (hash chain); `markouts.py` (174) | an fsync'ed event log; a transfer journal (E40); schema v2: mechanism, rule id + hash, regime labels, decision price, shortfall bp, plan hash, illusion gap | append-only events with state as a snapshot is the field practice (audit web_reliability) | events V0.12; schema v2 V0.15 | 28 days dual write, 0 diffs; 100% of fills labelled |
| Periodic tuning with walk-forward | `evaluate.py` (274; walk-forward, block bootstrap), `harness.py` (206), `factory.py` (467), `magnitude.walk` | declared grids only; CPCV/PBO < 0.25 and DSR >= 0.95 with effective N as BINDING gates; HAC; no re-test of a failed grid before 180 days of new data | the in-sample winner flips between halves (family PBO 0.66-0.78) | V0.15 | the self-loop E2 meta-backtest on the new code: 0 false promotions |
| ML that searches for new patterns or rules | `learner.py`, `gbm28.py`, `analog2.py`, `lablive.py` (823; ~390 rules per bar), `lab.py`, `aisuper.py` (440), `aibrain.py` (544) | out of the money process, monthly, each search one declared family (<= 2 family cards a month); the LLM drafts <= 4 cards a month and never grades | every direction test failed; naive loops make 2-5 false promotions a year costing 4-5%/yr | offline V0.13; pipeline V0.15 | static import test; FW regression (the hyperopt winners are refused) |
| backtest -> demo/paper -> live for every new rule | `loop.py` (762), `seqtest.py` (43), `trials.py` (182), `SimVenue`, `replayvenue.py` (140), `futx.py`, governance 24 h, `consent.py` (119) | `can_open` enforced; T5 + harm mirror; `ramp.py` with LOT steps; planner rejects unapproved card parts | the ramp's 10%/25% steps are below the minimum at 85 USD | enforcement V0.13; ramp V0.14; pipeline V0.15 | property test: an unapproved card never reaches an order |
| Protection against overfitting | `trials.py` register and vault; `harness.py` look-ahead checks; pre-registration habit | alpha-wealth 0.10/yr; effective N; canaries (2 null + 1 planted a month); the old vault relabelled in-sample; forward vault from 2026-12-13/16 as the only clean data | the held-out year has been opened 10+ times | V0.15 | 0 null canaries past stage C in 24 months; planted pass 20-30% a year |

### 3.4 Item 4: an objective function the user sets

| exists today (file) | missing | evidence | release | its test |
|---|---|---|---|---|
| `risk_dial` (one number); `scorecard.py` (438, rates activity); `authority.py` envelope; `monthly_deposit` in config | `app/objective.py` + page: the user sets target return, maximum drawdown (worst 10% of 3-year paths), risk level 1-5; the bot shows the frontier at 3 costs, picks the highest-CAGR **dial** (k x V7ns, certain by construction) that fits, offers **shapes** (v7z, v7q, C8, R3, R5, vol-sized R5; the short rows when their paper exists) only as "history-favoured, not proven", checks feasibility at the account size, refuses infeasible goals, derives every risk limit, ranks proposals by expected contribution net of alpha cost (never by in-sample return) | Sharpe is flat (1.27-1.40) across the frontier: the user chooses exposure, not skill; shapes fail family PBO 0.66-0.78; dial k needs equity >= min order / (0.25k): k = 0.5 needs ~99-187 USD | V0.14 | reproduces competitive A.3 within 0.5 pts; 100% of limits traced to an objective field; a change reaches money only after 24 h; >= 90 days between changes |

### 3.5 Item 5: a dashboard with approvals

| sub-item | exists today (file) | missing | release | its test |
|---|---|---|---|---|
| Performance per mechanism and per rule | `attrib.py` (87: interest/short/exposure/costs/rest); 46 HTML pages | one money page (equity vs V7ns vs BH vs R3/R5; target vs actual; idle; cost per trade; uptime; invariant status); per-mechanism and per-rule P&L from events that sums to the account | page v1 V0.11; full V0.16 | displayed = recomputed (property test); sums within 0.01 USD a day |
| Change proposals awaiting approval | `consent.py` tickets; `engine.gov_request` (24 h); aisuper proposals into the register | one queue for cards, loop candidates, AI proposals, objective changes and mechanism unlocks, each with an evidence card (3 costs, illusion gap, PBO, forward e-value, worst case in USD, alpha spent); approve = ticket + 24 h; phone approvals | read-only list V0.11; full V0.16 | 30 days beside the old pages |
| No new rule trades real money without approval | partial: consent kinds and governance; **violated today** by `authority.py` auto-promotion and AI enable (F28), the consensus stake floor (F8), `margin.py` `AUTO` | down-only switches; planner-side enforcement; deletion of the routes | switches V0.10/V0.11; enforcement and deletion V0.13 | a route-enumeration test; a property test |

### 3.6 "Everything first on historical data and in a demo/paper account"
- Exists: history (`evaluate.py`, `harness.py`, `measure.py`, the 2011-2026 minute store), shadow on live CEX.IO data (`SimVenue`),
  recorded-book replay (`replayvenue.py`), the Binance futures test network (`futx.py`). CEX.IO has no sandbox (V, docs).
- Missing: paper running in the same money-process code (V0.13); a real-state replay of the user's anonymised snapshot on every release
  (V0.12); an illusion gap on every card (V0.15).
- The rule for every new mechanism or rule: history gate at 0%, 0.10% and 0.25% per side -> >= 28-60 days of forward paper (60-90 for a
  new mechanism) -> test network where one exists -> the user's approval -> the smallest feasible size -> the lot ramp, with automatic
  rollback.

---

## 4. The synthesized roadmap

### 4.1 Principles (from the evidence)
1. **The core is the base.** V7ns executed within one lot is where the dollars come from at 85 USD. Every other source is worth single-
   digit USD a year at this size.
2. **Money-path correctness before new money sources** (robustness spine). One money-path theme per release, each behind a switch with
   the old behaviour one click away for one release, each with a calendar-time gate.
3. **Two parallel tracks that cannot lose money start at V0.11:** (a) the user-facing track, read-only on money (money-truth page, phone
   control, benchmarks); (b) the evidence track, zero capital (short paper, shadows, carry paper, RS1 paper), so that by the time the base
   is robust, the forward records already exist.
4. **Automatic actions only move toward V7ns or toward less risk. Anything that raises risk needs an approval record and the 24 h delay.**
   This is enforced in code from V0.10/V0.11 (switches) and V0.13 (planner), not only on pages.
5. **Risk is controlled by shape and exposure, not by stop-outs on the core.** Hard stops are mandatory where losses are unbounded
   (shorts, leverage).
6. **Every research result carries three cost levels** (0%, 0.10%, 0.25% per side) and its in-sample/held-out split; in-sample results
   are written into the notes and reviewed before a held-out period is opened.
7. **Simplicity is a budget** with numbers (money process <= 10 modules / 8,000 lines; <= 6 pages; <= 60 user keys).

### 4.2 Releases

#### V0.10 "Close the known money faults" (in progress in the main session; build to ~2026-12-23, then 7 days shadow)
- **Content and code** (the union of the three roadmaps' V0.10 lists; robustness R0 is the most complete):
  - `livebot.py`: E01/E34 one `gate(sleeve, side)` with expired entry-only halts pruned; E02/E03 a release that really moves cash and
    covers every lasting no-buy state; E04/E05/E06/E09 one `fit_min()` and `set_risk` refusing `max_order_usd` under the minimum;
    E07/E08/E31/R10 one `cash_claims()` including `hv_reserve`; E12/E13 manual and lab lots reset on a mode switch and an emergency
    sale; E14 minimal write-ahead (order record fsync'ed before `venue.place`, boot lookup by client id, orphan 'bl' fills booked); E17 the
    BTC sell fee and N2 "sell all" after a BTC fee; E18 late-fill re-reads; E19 no re-place while an order is lost; E23-E25 exits pass
    daily caps and feed/plan pauses; E33 expectation-halt hysteresis; E35 two halt buttons; E36 'twin' blocks entries in every mode;
    E45/E46 a typed and ranged safety registry; N1 flows deduplicated by balance-read id.
  - `engine.py`: F1-F4 dq, risk, on-chain hold and lessons fail closed; F9; F14/F15/F20 freeze gating; F34 guard socket and folder lock
    first. `guardian.py`: F7 requires `money_ok`. `atomicio.py` + `livebot._load`: F28 fsync, generations, start halted on an
    unreadable state. `lineage.py`: F32.
  - **Added by the judge (if it does not delay V0.10; otherwise the first item of V0.11):** the approval rule made true in code with three
    switches defaulting to down-only: `authority.py` no auto-promotion of lessons and no self-enabling of AI authority (F28); the
    consensus route's real-money stake floor set to 0 (F8); `margin.py` `AUTO` paper-to-live disabled (live only by an approval record).
    A route-enumeration test lists every path that can raise real-money exposure and asserts each needs an approval record.
  - `tests/`: the invariant study's 49 fault/clean scenario pairs as regression tests.
- **Goal metric:** 22/22 primary money faults no longer reproduce, each with a failing-before/passing-after test and one caught mutant;
  the 13.12 real-state fixture holds 0 USD for more than 1 h in a sleeve that cannot buy; tracking within 1 lot of V7ns on >= 99.5% of
  minutes in the CEX.IO minute replay (V0.09 measured 99.5-99.7%); the route test finds 0 risk-raising routes without an approval record;
  V7 targets bit-identical over the full history.
- **Test before money:** scenario pairs on `tests/mock_cex.py`; the Hypothesis state machine with a kill between `_place` and save
  (0 unexplained book mismatches); the replay; the full suite plus mutations; 7 days shadow on the user's PC.
- **NOT done, and why:** no invariant layer beyond the regression tests, no execution change, no new features: the 22 fixes interact
  (harvest reserve vs release vs core resize) and must settle first.

#### V0.11 "See, stop, and start the clocks" (build 2-3 weeks; gate 14 days; target ~2027-02-01)
- **Content and code:**
  - New `app/invariants.py` at **L0/L1 only** (log and alert): I1-I12; the gap study's additions I1b, two-sided I4, I13 protective orders
    present, the cancel guard, `hv_reserve` in I3/I5; O1-O8 and O1b plan completeness; a "displayed = recomputed" family. Hooks at the
    end of `livebot._guards()` and in `_place()`; `step_ok` and `plan_applied(cycle_id)`; O2 and the stall check in `guardian.py`.
  - New `app/truth.py` + `money.html` (+ `/api/truth`) as the home page: the north-star board (competitive M1-M4, M6, M8, M12, M13 at
    first), equity vs V7ns vs BH vs R3/R5, target vs actual, idle capital, a read-only list of pending proposals.
  - R3 (TSMOM) and R5 (Donchian) free-bot benchmarks as daily paper accounts (`engine.py` `paper_daily`).
  - New `app/phone.py`: Telegram `getUpdates` commands /status /money /stopentry /resume /kill /flatten; chat-id allowlist; /resume and
    /flatten need a consent ticket; no command raises risk.
  - **W9 fee watchdog** in the fee model: a fee above 0 on 2 fills -> alert, mark every cost-sensitive card and shadow "re-judge", and
    (from V0.14) switch execution back to maker-first.
  - `aisuper.py`: the facts block generated from measured state (replacing "$56 ... taker 0.25%", `aisuper.py:35`).
  - **Evidence clocks, zero capital** (edge M6/M9a): `margin.py` paper with `short_share` set to reproduce V7's size (50% of the
    portfolio), two ledgers S2 (no day cap) and S3 (3% day cap) at the rollover rate the user reads; shadow ledgers in `loop.py` for the
    four registered cards (crash-buy MR -4%/60 min, ladder EMA-1440 g2 K5, lead-lag gap10 at the bot's real latency, a zero-capital
    touch quoter); a one-venue carry paper ledger (descriptive); the RS1 regime composite as a paper card. Forward window from the release
    date; evaluation dates every 28 days.
  - **Measure before refactoring:** publish the current share of bars whose plan is applied within 60 s on the user's PC. If it is below
    99.5%, switch the lab's per-bar rules and the arena replay off on the money host (a switch, no refactor) and measure again.
- **Goal metric:** 22/22 primary faults detected on their own mechanism within 1 executor step (18/22 at the spec); false L1 alerts
  <= 0.5 per account-week (0.45 measured); checker <= 1 ms per step; money-page equity reconciles to exchange balances within 0.25 USD;
  displayed = recomputed, 0 mismatches over 14 days; /kill reaches the executor within 30 s and /stopentry keeps protective orders;
  the fee-change drill is detected within 2 fills; every paper ledger and shadow records every day (0 missing days); the plan-applied
  baseline is published.
- **Test before money:** the frozen fault catalogue and clean twins re-run; 14 days on the real account with L0/L1 only; the page beside
  the old pages for 14 days; phone commands on the mock, then once live (/stopentry -> /resume).
- **NOT done, and why:** no L2 repair actions yet (the gap study found 3 kinds of harm in clean twins; they need the 14-day clean record);
  no execution-policy change (worth 0.1-0.8 pts/yr, V1; it needs a replay A/B first); no real-money short; no new pages beyond the money
  page.

#### V0.12 "Repair and remember" (build ~3 weeks; gate 28 days dual write; target ~2027-03-15)
- **Content and code:**
  - New `app/ladder.py`: L2 safe actions and L3 kill with the gap study's six corrections (typed reasons cover approved sleeves and every
    entry block; the rebase never cancels unknown orders in the stale hold; L3 lets exposure-reducing sells through; O5 and the on-chain
    hold run in the engine before the plan is published; cap/split fixes in `set_risk`/`plan_order`; O2 in the guardian); W2 re-sync after
    X = 1 h. **Enabled one invariant at a time, each after 14 days with 0 false alerts.**
  - New `app/eventlog.py`: append-only `state/live/events.jsonl` with sequence numbers, fsync per step batch; an intent event before
    `venue.place`; `state.json` as a snapshot with `last_seq` and generations; recovery = snapshot + replay + reconcile; a transfer journal
    for merges, adoptions and rebase cuts (E40); an exact USD ledger (I2).
  - `attrib.py`: per-sleeve P&L from events. New `tools/snapshot_export.py` and `tests/replay_real.py` (audit F47): the user's anonymised
    state replayed through `ReplayVenue` against a golden output with an approved-diff file, on every release.
  - `execution.py` (behind a switch, replay only): take at the touch when the spread is <= 2 ticks; one inside limit for <= 60 s when
    wide, then IOC; no take while CEX.IO is >= 5 bp rich vs Binance/Bitstamp (wait <= 15 min); a frozen-book pause; `markouts.py` at
    1 s / 10 s / 60 s / 5 min. A/B on recorded CEX.IO books.
- **Goal metric:** >= 20/22 faults repaired by safe actions within 6 h with <= 1 extra trade (12/22 at the spec); 0 harmful safe actions
  in the clean twins; 28 days of dual write with 0 differences; 1,000 kill-at-a-random-point runs with books equal to the exchange (BTC
  and USD within 0.25 USD) in 100%; 0 orders without a persisted intent (I7a); unexplained USD residual <= 0.25 USD; the real-state replay
  with 0 unapproved diffs; replay A/B with >= 115 paired orders per arm: implementation shortfall <= 3 bp and p95 time-to-fill <= 2 min.
- **Test before money:** the state machine with kills between place and save; truncated-file and power-cut simulation; a Windows run on
  the user's PC (rename of a locked file).
- **NOT done, and why:** no process split yet (the event log is its handoff and must prove itself first); no live execution change (the
  canary needs the risk layer's harm e-process in V0.14).

#### V0.13 "One small money process" (build 4-6 weeks; gate 14-day soak + 14 days live with fallback; target ~2027-05-15)
- **Content and code:**
  - A `money/` process: the feed; the daily prep with a timeout; a planner with an **incremental V7 twin** (F13) plus the risk, dq and
    on-chain hold rules; the executor, the invariants, the ladder and the event log. `START_WINDOWS.cmd` starts money, lab/UI and the
    guardian. Switch `split_money`, with the in-process path as a one-release fallback.
  - Plan v1 (cycle_id, as_of, parts{ok, as_of, max_age}) with a per-part fail-closed policy (F3/F5); a lock-free plan handoff (F6); one
    writer per state (F38/F39); a heartbeat thread (F8); one scheduler (F17).
  - The lab/UI process writes signed, dated proposals to `state/proposals/` and sends commands through consent tickets.
  - **Approval enforcement in the planner:** a plan part whose source card has no approval record is rejected.
  - **Delete** the latent money routes (consensus 'one' route and stake, `aibrain` authority, lessons '*' on the core, the authority's
    expansion branches, the dead factory route). Lab (~390 rules), learn28/gbm28/analog2 and the arena replay move to a monthly offline
    job. After 30 days frozen, archive the groups of the competitive census (~13,400 lines: arena/ideas, other coins/futures paper except
    `futx`, scenarios, direction models, 28-frame machinery, forecasts/planners, side labs).
- **Goal metric:** plan applied within 60 s on >= 99.5% of bars over a 14-day soak on a 4 GB PC; money-process RSS <= 300 MB; 0 missed
  money steps under a forced crash or hang of any research job; V7 targets and orders bit-identical to the full recomputation over all
  history and 30 live days; a static test: the money process imports no lab module; money-process import closure <= 10 modules and
  <= 8,000 lines; 0 `except Exception: pass` in the money process; property test: an unapproved card never reaches an order.
- **Test before money:** the soak test (`tests/soak_engine.py` extended); fault injection into research jobs; the bit-identity replay;
  14 days live with the fallback armed.
- **NOT done, and why:** the config migration (751 -> <= 60 keys) and the page merge (46 -> <= 6) wait for V0.16, to keep this release
  about the money process only; V7 itself is not changed.

#### V0.14 "Hard risk layer, the user's objective, zero-fee execution live" (build 2-3 weeks during V0.13's gate; gate 14 days shadow; target ~2027-06-15)
- **Content and code:**
  - New `app/objective.py` + page (section 3.4): the frontier (dial certain, shapes history-favoured), feasibility at the account size,
    refusal of infeasible goals, limits derived from the objective, 24 h governance, >= 90 days between changes; applied as a target
    overlay.
  - `risk.py` inside the money process: per-mechanism caps from the objective; account day-loss and max-DD stops that **block entries
    only**; expansion freeze at 1.5x the chosen shape's IS p95 drawdown; I14 leverage <= 1 and I15 liquidation distance >= 50% as
    invariants (2x only by consent ticket); satellite loss budgets at 3 sd x sqrt(days); a mandatory exchange-side Stop Limit for any short
    or leveraged leg, checked by I13; collateral reconciliation I16.
  - New `app/ramp.py`: lot steps 0 -> 1 lot -> 2 lots -> 50% -> 100% of a route's deviation from V7ns; down automatic; up only on an
    evaluation date with an approval record; rollback to 0 on e_harm >= 20, a hit loss budget, a critical breach, inputs stale > 1 h, a
    fee-regime change for a cost-sensitive route, or a withdrawn approval.
  - `cexapi.py`: an action allowlist (no Funds-* calls). `control.html`: key attestation (Read + Trade only, IP whitelist); trading refused
    without it.
  - `execution.py` live: a canary on 1 in 4 core orders for 60 days with a harm e-process at a +5 bp margin; default if clean. W9 now
    reverts to maker-first on a paid fill.
- **Goal metric:** the frontier reproduces competitive A.3 within 0.5 pts (V7ns -65.5% MaxDD; C8 -49.3%; R5 -51.2%; dial 0.75 -52.9%);
  100% of limits traced to an objective field; every stop fires as specified in a replay table; 0 exposure-reducing orders blocked (I9) in
  drills; "flatten" completes within 2 min on the mock; a test proves no Funds-* action can be sent; implementation shortfall <= 3 bp
  (30-day mean); 0 orders refused for size; an objective change reaches money only after 24 h.
- **Test before money:** history 2014-2025 at 3 costs; the replay table; mock drills; the first monthly chaos drill (stale feed,
  under-minimum refusal, crash between send and save, duplicate instance, fee change, clock skew); 14 days shadow.
- **NOT done, and why:** no price stop-losses or drawdown brakes on the core (research_8.1 R2 4/4 failed; DD brake -14.5 CAGR pts;
  `risk.py` dd_block 497,331 -> 16,739); no leverage above 1x (liquidations, no return); no vol-targeting (dSharpe -0.016).

#### V0.15 "An honest learning engine" (build 2-3 weeks; no money gate; target ~2027-07)
- **Content and code:**
  - Journal schema v2: mechanism, rule id + version hash, regime labels (V7 target state, ER30/SMA200 detector, HAR quintile from
    `magnitude.py`, MA-200 state, `statemachine` state, funding state), decision price, shortfall bp, plan hash, illusion gap.
  - `trials.py`: global registration from every source, effective N, alpha-wealth 0.10 a year, `can_open` enforced, the 2025-12..2026-12
    vault relabelled in-sample. `seqtest.py`: T5 plus a harm mirror, calibrated by simulation before switch-on. `loop.py`: `v7ns` as the
    benchmark everywhere (today `'v7'`, `loop.py:120`), forward-only excess, L1-L3 deleted. `evaluate.py`: CPCV/PBO and a binding DSR.
    `factory.py`: declared grids only, walk-forward, no re-test before 180 days.
  - The monthly offline job for ML and lab searches (<= 2 family cards a month). `aisuper.py` in a safe seat: weekly review, incident
    triage on the read-only trace, <= 4 draft cards a month that it never grades, no held-out or vault access, a novelty check, a static
    test that no import path reaches `livebot`/`cexapi` order actions.
  - Canaries: 2 null and 1 planted card a month. `tests/test_fw_regression.py`: the FW hyperopt winners must be refused.
  - The 28-day shadow evaluations (running since V0.11) shown with e-value, fixed-sample rule and 0.10% stress; a route to a 1-lot live
    test only if e >= 80 AND the fixed-sample rule holds AND the result is > 0 at 0.10%.
- **Goal metric:** 100% of fills labelled; <= 15 tests a month, <= 3 money-relevant; 0 null canaries past stage C over 24 months; planted
  canaries pass at 20-30% a year; the self-loop E2 meta-backtest on the new code makes 0 false promotions; the FW regression passes;
  rollbacks within 90 days of a ramp-up < 20%; mag_1d interval coverage inside its band; LLM cost <= 2 USD a month.
- **Test before money:** E2 re-run (null, planted and real worlds); FW regression.
- **NOT done, and why:** no automatic promotion on return evidence (the naive loop cost 4-5%/yr); no hyperopt (FW: "Sharpe 2.62" ->
  -57.9%); no LLM picking trades (Alpha Arena: 4 of 6 models lost, search summary); no regime weights that move money (refuted 10/10).
  Expected honest promotions from returns: about 0 a year; the engine's value is refusing false ones and catching faults.

#### V0.16 "Dashboard, approval queue, mechanism registry, simplicity" (build 2-3 weeks; gate 30 days side by side; target ~2027-08/09)
- **Content and code:**
  - `money.html` full: per-mechanism and per-rule P&L from events (summing to the account), invariant status, uptime, the honesty ledger
    replacing `scorecard.py`'s activity points.
  - One approval queue (page and phone): cards, loop candidates, AI proposals, objective changes, mechanism unlocks, each with its
    evidence card (3 costs, illusion gap, PBO, forward e-value, worst case in USD, alpha spent); approve = consent ticket + 24 h; /approve
    on the phone also needs the page ticket.
  - New `app/mechanisms.py`: the registry (instruments and venue needed, minimum account size, caps, loss budget, typed kill, stage
    research/paper/testnet/live, regime-weight row = paper). Carry becomes a modelled paper sleeve with basis marks and a minimum-notional
    check; a test-network rehearsal of the two-leg manager via `futx.py`.
  - The scale ladder on the money page, reading `monthly_deposit`: >= ~100-190 USD the 0.5 dial becomes executable; >= ~250 USD with a
    one-venue spot+perp account, funding carry (paper -> ramp) and V7's full short on a perp venue (S1); >= 1,000 USD carry as a USD-yield
    sleeve.
  - `config.json` <= 60 user-facing keys (the rest documented constants); 46 pages -> <= 6 (money, control and approvals, research
    register, safety, data health, help).
- **Goal metric:** 100% of real-money routes have an approval record (route-enumeration test); displayed = recomputed, 0 mismatches over
  30 days; per-mechanism P&L sums to the account within 0.01 USD a day; the money page loads in <= 2 s; <= 6 pages; <= 60 user keys.
- **Test before money:** property tests; 30 days beside the old pages; the two-leg rehearsal shows 0 leg mismatches above 1% over
  30 days.
- **NOT done, and why:** no strategy marketplace, no more coins, no new pages: the page count must go down.

#### V0.17 "The first new return source with real money: V7's short at 1x on CEX.IO Margin" (user decision; earliest right after V0.14)
- **Preconditions (all):** the user has read the real rollover rate, liquidation level and country eligibility on the logged-in fee page;
  the margin open/close action names are verified (`margin_discover`); >= 90 days of clean paper (running since V0.11); an approval record;
  no invariant breach on its path in the last 14 days; the cap policy chosen from the S2/S3 table (S2 only if rollover <= ~10%/yr).
- **Content and code:** `margin.py` live path unfrozen by the user; `ramp.py` from 1 lot to V7's size (at 85 USD V7's 50% short is about
  42 USD, about 3 lots); USD -> USDT collateral conversion (~6 bp round trip); mandatory Stop Limit; I13-I16.
- **Goal metric:** every short episode within +-0.5 pts of the paper model; 0 liquidations; collateral reconciled; the attribution
  "short" component reported per episode. Economic expectation, not a promise: +2.7 to +3.7 USD/yr on average (S3), about +21.5 USD in a
  2026-like bear year; +0.9 to +1.8 USD/yr if fees return to 0.25%.
- **Test before money:** the paper record; a 1-lot live round trip (`margin_test`); the harm e-process.
- **Why it may move ahead of V0.15-V0.16:** its prerequisites are V0.13 (approval enforcement) and V0.14 (ramp, I13-I16, allowlist), not
  the learning engine or the dashboard.
- **NOT done, and why:** a perp-venue short (S1) at 85 USD: Binance/Bybit's 100 USDT minimum exceeds the ~42 USD short; the ~10 USD
  minimum venue found (Hyperliquid, third-party summaries) adds on-chain custody risk; it waits for the scale ladder and a user venue
  decision. Funding carry live: not openable at this size and worth 1.3-5.6 USD/yr even if it were. Grid, market making, lead-lag: [N].

#### Continuous
- **SLO-gated deposits** (the user decides): a green light for the next deposit step after 8 consecutive weeks of tracking within 1 lot
  on >= 99.5% of minutes, stuck capital <= 1 lot-hour a week, 0 L3 kills, books residual <= 0.25 USD and shortfall <= 3 bp. The gate
  measures fidelity, not past return.
- **Monthly chaos drill** (from V0.14) and **28-day evaluation dates** for every paper ledger and shadow (from V0.11).

### 4.3 Timeline (builds overlap the previous release's gate where files do not collide)

| release | build | gate before the real account switches | target |
|---|---|---|---|
| V0.10 | in progress | 7 days shadow | ~2026-12-30 |
| V0.11 | 2-3 weeks | 14 days L0/L1 + page side by side | ~2027-02-01 |
| V0.12 | ~3 weeks | 28 days dual write; L2 one invariant per 14 clean days | ~2027-03-15 |
| V0.13 | 4-6 weeks | 14-day soak + 14 days live with fallback | ~2027-05-15 |
| V0.14 | 2-3 weeks (during V0.13's gate) | 14 days shadow; execution canary 60 days | ~2027-06-15 |
| V0.15 | 2-3 weeks | none for money | ~2027-07 |
| V0.16 | 2-3 weeks | 30 days side by side | ~2027-08/09 |
| V0.17 | days | preconditions + 1-lot round trip | earliest ~2027-06/07 (user decision) |

About 5 months to a robust base (V0.10-V0.13), 8-9 months to the full spec. The user sees the money page and phone control in about
6 weeks, and the forward records of the short and the shadows have 4-5 months of data by the time the base is done.

---

## 5. "At least 8/10 in every area": definition, today, when

"Today" is my reading of the audit, the studies and the code (no live state was read; exports are private).

| area | 8/10 means (measurable) | today (judge's estimate) | reached in |
|---|---|---|---|
| Execution | tracking within 1 lot on >= 99.5% of minutes; shortfall <= 3 bp (30-day mean); p95 fill <= 2 min; 0 orders refused for size; BTC and USD reconciled every step (residual <= 0.25 USD) | ~5/10: tracking 99.5-99.7% in replay, but size refusals (E04-E06), USD never reconciled (E15), 4-hour maker wait | V0.10-V0.12 (books), V0.14 (policy) |
| Capital allocation | stuck or idle capital outside typed reasons <= 1 lot-hour a week; 0 double claims (I3/I4); the exposure chosen by the objective and feasible at the account size | ~4/10: the 13.12 incident (46 of 91 USD outside V7 for days); E01-E03, E07 open | V0.10-V0.12, V0.14 |
| Decisions and learning | 0 routes that raise real-money risk without an approval record; 100% of trials registered; alpha-wealth respected; 0 null canaries promoted; FW winners refused; automatic actions only toward V7ns or less risk | ~4/10: register and pre-registration exist; F28/F8/`AUTO` routes; L3 bar invalid when read daily; DSR display-only | V0.10/V0.11 (switches), V0.13, V0.15 |
| Prediction | the only live forecast (HAR) inside its coverage band; 0 direction sources with weight; regime labels on 100% of fills, graded forward | ~5/10: HAR passed (t 5.59) but display-only; failed sources still vote in the "one" route | V0.13, V0.15 |
| Profit | monthly proxies: attribution "rest" within +-0.5 pts a month; real-vs-V7ns gap explained; drawdown inside the objective band; rolling 3-year return >= max(BH, R5) tracked | ~6/10: beats holding (p 0.005), ties free ensembles, loses on drawdown | proxies from V0.11; **superiority not demonstrable within years** |
| Reliability and self-repair (the goal's "detects and fixes its own faults") | 22/22 faults detected within 1 step; >= 20/22 repaired within 6 h; plan applied within 60 s on >= 99.5% of bars; a monthly chaos drill passes; a lab crash leaves money untouched | ~4/10: 18/22 and 12/22 at the spec, not built; single process | V0.11-V0.13 |

## 6. What is not built (kill list, with the evidence)
- Funding carry as the base, or any two-venue carry at this size: not openable on Binance/Bybit at 85 USD; two venues lose (robustness
  V2, edge FC). Paper and the scale ladder only.
- A grid for sideways markets, or regime weights that move money: gating lowered return in 10/10; 0/72 ungated ladders survive.
- Market making: -1.34 bp per fill on 43 held-out days, t -3.1; venue ceiling 0.53 USD/day.
- Price stop-losses and drawdown brakes on the core; vol-targeting: three failed tests.
- Direction ML/LLM trade picking; hyperopt without trial counting (FW).
- Leverage above 1x.
- A full simulator rewrite (`simcore.py`) now: the illusion-gap field and live-fill comparison give most of the value at a fraction of
  the risk. Revisit after V0.16 if the live-fill gap exceeds 1 bp.
- A perp-venue adapter at 85 USD (minimum notional).

## 7. Decisions only the user can make (cheapest first)
1. **The benchmark:** V7ns for the real account; frozen V7 as an instrument-dependent secondary. No cost.
2. **The CEX.IO Margin facts:** rollover rate, liquidation level, country eligibility (about 2 minutes on the logged-in fee page). This
   starts the correct S2/S3 paper ledger in V0.11 and decides V0.17.
3. **Risk appetite for the objective (V0.14):** V7ns about -62% in the worst 10% of 3-year paths; the 0.75 dial about -49% (IS CAGR 53.7%
   vs 71.0%); the 0.5 dial about -35% (35.6%), executable from about 99-187 USD of equity.
4. **The harvest's real budget:** keep it small and labelled, or shadow; let its forward record decide.
5. **Recreate the CEX.IO API key with Read + Trade only** (no Funds permissions) and an IP whitelist; confirm it on the setup page.
6. **A second venue for perps** (jurisdiction, KYC, custody, minimum notional): only relevant from about 250 USD.
7. **Deposits:** they move this account more than any rule; the SLO gate says when the bot is ready for more.

## 8. Expected outcome (honest, quantitative)
- **After V0.10-V0.12 (~3 months):** the real account equals V7ns within one lot on >= 99.5% of minutes; no capital stuck more than about
  an hour; 22/22 catalogued faults detected in one step and >= 20/22 repaired; books in BTC and USD reconciled to 0.25 USD.
- **What the account then earns is V7ns's return** (real-85 series, IS 2014-01-01..2025-12-08): CAGR 71.05% at 0%, 66.47% at 0.10%,
  66.11% at 0.25% per side (V1); MaxDD -65.5%; worst 10% of 3-year paths about -62%. 2018-2025 at 85 USD: 49.9%. The held-out bear year:
  -3.3% vs BTC -47.8%. These are history, not a forecast; a drawdown of half the account is inside the historical range.
- **If the 0% fee ends:** about -4.6 to -5.0 CAGR points a year on the core; every short-horizon shadow turns negative at 0.10%; the
  short sleeve stays positive (S3 +0.9 to +1.8 USD/yr at 0.25%).
- **Execution policy:** +0.1 to +0.7 USD/yr (V1); its value is fidelity.
- **Optional, user-decided, not statistically proven:** a lower-drawdown shape (C8: MaxDD -49.3% vs -65.5% at -2 CAGR pts in-sample;
  the dial 0.75: worst-10% 3-year MaxDD -49% at -17 CAGR pts, certain by construction); V7's short on CEX.IO Margin (+2.7 to +3.7 USD/yr
  on average, about +21.5 USD in a 2026-like bear year; p 0.12-0.23).
- **Against the user's comparisons:** better than holding BTC: shown on history (dSharpe +0.35, p 0.005). Better than frozen V7: not
  reachable on spot CEX.IO, whose lead is the short and interest; the best feasible short keeps 34-46% of it; "equal to V7" needs a perp
  short, which needs a larger account. Better than a free trend bot: not demonstrable within 11-46 years; the R3/R5 paper benchmarks on
  the money page make the comparison visible every day.
- **What will not happen:** a new price-pattern edge from the learning engine within two years (expected honest promotions about 0 a
  year). Its value is refusing false promotions (the naive loop cost 4-5%/yr) and catching faults.

## 9. Limits of this judgment
- The scores are my judgment against the five given criteria; they weigh the three documents as plans, not their authors' effort.
- I re-ran none of the three roadmaps' tests; I checked their pre-registrations, file times and headline numbers against their outputs.
- Venue facts are from sibling sessions and search summaries: the 100 USDT minimum (Binance announcement/FAQ via search summary, may change
  without notice), Hyperliquid's ~10 USD minimum (third-party guides); the perp venue APIs are blocked here. Every venue number must be
  read from the venue's own API (`exchangeInfo`, `get_pairs_info`) before code depends on it.
- Every held-out comparison in the evidence base uses the same bear year (2025-12-09..2026-12-08), opened 10+ times; it is in-sample for
  any new question. The forward vault from 2026-12-13/16 is the only clean confirmation data.
- No live state was read (exports are private). The current undecided-bar rate, the live harvest state and the live loop verdicts are
  unknown to this note; V0.11 measures the first.
- The release dates are estimates for one developer plus Claude Code; the gates are calendar time and should not be shortened.

## 10. Files and sources
- This note: `research_notes/מחקר תחרותי לפי המטרה/roadmap_final.md`.
- Judge's check: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_final/scripts/v1_turnover.py`; outputs `out/v1_turnover.json`,
  `out/section0_frozen.md` (the pre-registration as written, sha256 prefix e1f4e417ab6234bc).
- Judged roadmaps and their outputs: `roadmap_edge_first.md` (+ `goal_research/roadmap_edge_first/`), `roadmap_robustness_first.md`
  (+ `goal_research/roadmap_rf/`), `roadmap_competitive_product.md` (+ `goal_research/competitive_product/`).
- Evidence notes cited: `gap_invariant_fault_coverage.md`, `gap_instruments_short_yield.md`, `gap_core_risk_shape_gate.md`,
  `self_improving_loop.md`, `zero_fee_edge.md`, `market_making.md`, `cross_venue_data.md`, `competitive_landscape.md`,
  `vol_targeted_core.md`; the audit `executor_money_path.md` (E01-E47, Q7 invariants), `learning_decisions.md` (F3, F6, F8, F28,
  F33-F35), `engine_architecture.md`; `BTC_Bot_Live/KNOWN_LIMITS.txt` (9.9.10 entry); `BTC_Bot_Live/app/margin.py` (`DEF`, `AUTO`).
- Web (search summaries; the pages themselves were not fetched):
  - Binance, "Updates on Minimum Notional Value for BTCUSDT and ETHUSDT Perpetual Contracts (2023-11-02)":
    https://www.binance.com/en/support/announcement/updates-on-minimum-notional-value-for-btcusdt-and-ethusdt-perpetual-contracts-2023-11-02-e4384cba297a4bd2a154be644d5d76f9
  - Binance USD-M perpetual contract specifications: https://www.binance.com/en/support/articles/360033161972
  - Bybit futures trading rules: https://www.bybit.com/en/help-center/article/Futures-Trading-Rules
  - Hyperliquid order minimum (third-party): https://docs.chainstack.com/docs/hyperliquid-order-precision ;
    contract specifications: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications
- Memory: the user's memory index was empty; nothing from memory was used.
