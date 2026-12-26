# Roadmap through the competitive-product lens: what makes this bot better than Freqtrade/Hummingbot-class bots for THIS user

Written 2026-12-16 (UTC) by a research subagent of the workflow "goal-directed competitive research". No repository code was changed.

**Evidence base:**
- every study and gap study in `research_notes/מחקר תחרותי לפי המטרה/`:
  - competitive_landscape, zero_fee_edge, vol_targeted_core, market_making, cross_venue_data, self_improving_loop;
  - the gap studies on core shape, instruments and invariants;
  - the two sibling roadmaps;
- the six-part audit in `research_notes/ביקורת מלאה של הבוט והמערכת/`;
- the current code (V0.10 work in progress, 2026-12-16).

**One new pre-registered test was run for this note: FW, "what the Freqtrade workflow promises on this account and what it delivers".**
- Its pre-registration (Appendix A.0) was written and hashed before any run.
- The results are in A.1-A.2. A descriptive objective frontier is in A.3 and a code census in A.4.
- Scripts and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/competitive_product/`.

---

## תקציר (עברית)

**השאלה:** מה יהפוך את הבוט הזה למוצר טוב יותר מ-Freqtrade או Hummingbot, בשביל המשתמש הזה. המשתמש מחזיק חשבון ספוט ביטקוין אחד
ב-CEX.IO, של 76-91$, עם עמלה 0%, ורוצה בוט שמגדיל את החשבון לבד ובבטחה.

**מבחן חדש (נרשם מראש, השנה השמורה נפתחה פעם אחת): "מה Freqtrade מבטיח ומה הוא נותן".**
- הרצתי את אסטרטגיית הדוגמה של Freqtrade ואת תהליך ה-hyperopt שלו (300 תצורות) על נתוני הבוט. כל תצורה נבדקה פעמיים: בסמנטיקה של
  ה-backtest של Freqtrade (נקראה מהקוד שלו, גרסה 2026.11), ובסמנטיקה שאפשר באמת לממש בחשבון הזה.
- **ה-hyperopt על השנה האחרונה הראה Sharpe של 2.62 ו-9.8%+. בשנה השמורה אותה תצורה הפסידה 57.9%.**
- **ה-hyperopt על 9 שנים הראה 40.6%+ בשנה. בשנה השמורה הוא הפסיד 50.4%.**
- באותה שנה V7ns ירד ב-3.3% בלבד, והביטקוין ירד ב-47.8%.
- **אף אחת מ-301 התצורות לא הרוויחה מעל החזקה מותאמת חשיפה בתשע השנים 2017-2025.** הצינור הכן של הבוט דוחה את כולן.
- הפער שנובע מכך שה-backtest של Freqtrade לא מחשב מרווח קטן יחסית: 2.7 נקודות בשנה לאסטרטגיית הדוגמה, וזה לא מובהק ב-0% עמלה
  (מובהק ב-0.10% וב-0.25%). אצל זוכה עם הרבה עסקאות הוא מגיע ל-16 נקודות בשנה.
- **האשליה הגדולה היא תהליך העבודה, לא המרווח:** מחפשים הרבה, מציגים את הטוב ביותר, וקוראים לזה אסטרטגיה. גם מדד ה-Sharpe של
  ה-hyperopt מנפח: 2.62 מול Sharpe של 0.47 בעקומת ההון.

**מה זה אומר על המוצר:**
- היתרון האמיתי של הבוט הוא לא אסטרטגיה סודית: כללי מגמה חינמיים משיגים כמו V7ns.
- היתרון הוא ארבעה דברים:
  1. כנות שאפשר למדוד;
  2. ליבה שעוקבת אחרי V7ns בדיוק;
  3. בטיחות ושליטה;
  4. פשטות.
- שני האחרונים הם היום החולשה: 145 מודולים, 46 דפים, 751 מפתחות הגדרה, ו-22 תקלות כסף פתוחות.

**מפת הדרכים (שמונה גרסאות):**

| גרסה | מה |
|---|---|
| P0 = V0.10 | סגירת 22 התקלות (בעבודה) |
| P1 = V0.11 | דף "אמת הכסף" ושליטה מהטלפון |
| P2 = V0.12 | סימולטור אחד ל-backtest, לנייר ולריפליי |
| P3 = V0.13 | ליבה רזה: תהליך כסף קטן, יומן אירועים ומחיקה של כ-13,400 שורות |
| P4 = V0.14 | שכבת סיכון ופונקציית מטרה |
| P5 = V0.15 | לולאת מחקר שלא מרמה את עצמה, וה-AI בתפקיד בטוח |
| P6 = V0.16 | מנגנונים לפי מצב שוק, קודם על נייר |
| P7 = V0.17 | תור אישורים וסולם גדילה לפי גודל החשבון |

**פונקציית המטרה (חלק A.3):**
- Sharpe כמעט קבוע (1.27-1.40) על כל החזית, כלומר המשתמש בוחר חשיפה, לא מיומנות.
- ירידה של 50% במקרה הגרוע (10%) מתאימה ל-"0.75 מ-V7ns", כ-54% בשנה בהיסטוריה. 35% מתאימה ל-"0.5", כ-36% בשנה.
- ב-85$ החוגה גסה: המינימום של הבורסה (0.00026 BTC) דורש בערך 99-187$ כדי לבצע 0.5.

**כנות:**
- "טוב מ-V7" לא אפשרי בחשבון ספוט ב-CEX.IO: היתרון של V7 הוא השורט והריבית.
- "טוב מהחזקה" הוכח על ההיסטוריה.
- "טוב מבוט מגמה חינמי" לא הוכח, והוכחה תדרוש 11-46 שנה.
- "טוב מ-Freqtrade בשביל המשתמש הזה" נמדד כאן, ובזכות הכנות, לא בזכות החיזוי.

## Summary (English)

1. **The product question.** This user runs one small BTC-USD spot account on CEX.IO (76-91 USD, 0%/0% measured fee, 2 bp
   half-spread, 0.00026 BTC minimum) from a 4 GB Windows PC, and wants a bot that grows it autonomously, safely and honestly. Against
   Freqtrade- and Hummingbot-class bots, what wins for this user is not a cleverer predictor. Every direction test failed, and V7ns is
   statistically tied with free trend ensembles. What wins:
   - (a) numbers that are true at the real cost;
   - (b) a core that tracks its target within one lot;
   - (c) refusing what the evidence says loses;
   - (d) running itself safely, with the user approving anything new;
   - (e) being simple enough to trust.

2. **New measured evidence (test FW, Appendix A).** The Freqtrade 2026.11 SampleStrategy and its documented hyperopt workflow were run
   (300 configurations from Freqtrade's own spaces) on the bot's data under Freqtrade's backtest semantics, read from its source, and
   under realizable semantics.
   - **The hyperopt winner on the last in-sample year showed a loss-Sharpe of 2.62 and +9.8%; in the held-out year it lost 57.9%.**
   - **The winner on 9 years showed +40.6%/yr; it lost 50.4%.** V7ns: -3.3%. BTC: -47.8%.
   - 0 of 301 configurations had a positive excess over an exposure-matched hold in 2017-2025 under either semantics, and 0 pass the
     bot's own gate.
   - The missing spread in Freqtrade's backtester is a small part of the illusion at 0% fee: +2.7 points a year for the stock
     strategy, t 1.86, so H-FW1 fails as registered. It is significant at 0.10% and 0.25%, and 16 points a year for a high-turnover
     winner. The big illusion is the selection workflow.
   - Freqtrade's SharpeHyperOptLossDaily reported 2.62 where the account's daily Sharpe was 0.47.
   - Hummingbot-class quoting on CEX.IO was already measured: -1.34 bp per fill on 43 never-opened days (`market_making.md`).

3. **Where the bot stands as a product (census, A.4).**
   - It is ahead of the field on honesty: the trial register, pre-registration, measured fees and the replay venue.
   - It is level on strategy: V7ns is tied with R3/R5.
   - It is behind on reliability (no event log, USD not reconciled, one process) and on simplicity:
     - 145 modules and 40,216 lines, of which the executor needs 6 modules and 5,054 lines;
     - 46 pages;
     - 751 configuration keys;
     - 185 `except Exception: pass` in `engine.py`;
     - about 13,400 lines with no path to money.

4. **Eight releases, P0-P7.** Each names the code it changes, a measurable goal, the test before money and the risk:
   - P0: close the 22 money faults;
   - P1: money-truth page and phone control;
   - P2: one honest simulator for backtest, paper and replay;
   - P3: a lean money process plus an event log, deleting a third of the code;
   - P4: the risk layer and the objective;
   - P5: an honest research loop with the AI in a safe seat;
   - P6: mechanisms by regime as paper sleeves;
   - P7: the approval queue and a scale ladder.

5. **The user's spec, item by item (section 3).**
   - Funding carry cannot be the base at this size: it is not openable under about 200-250 USD on the major perp venues, and the
     two-venue version loses money.
   - A grid for sideways markets is refuted: gating lowers its return.
   - Trend long/short already is the core. The short leg needs margin or a perp and is small at this size.
   - A regime detector carries no direction information. It becomes labels and paper weights only.
   - The risk layer, learning engine, objective and dashboard are buildable, with measurable goals.

6. **Honest ceiling.**
   - 8/10 in execution, allocation, reliability, decisions/learning and simplicity is reachable in about 4-6 months of releases
     and gates.
   - "Profit better than V7" is not reachable on spot CEX.IO.
   - "Better than a free trend bot" cannot be shown in years.
   - "Better than the Freqtrade path for this user" is now measured, and it comes from refusing what loses.

---

## 1. The competitive bar for this user, measured

### 1.1 The user and the job

| fact | value | source |
|---|---|---|
| instrument / venue | BTC-USD spot, CEX.IO Spot Trading API (orders only from a Spot sub-account) | `app/cexapi.py` docstring |
| account | about 76-91 USD; the bot's own rating code uses a "cliff" at 52 USD and "good" at 130 USD | task facts; `engine.py:4066` |
| fees | 0% maker and 0% taker, measured from balances (may be promotional) | task facts; `engine.py` fee model |
| spread / minimum | about 2 bp half-spread (mean 0.6-1.1 bp in 2025-26, 4 bp median on 2026-12-10..14); 0.00026 BTC = 12-23 USD = 14-27% of the account | `zero_fee_edge.md`, `cross_venue_data.md` |
| machine | Windows home PC, 4 GB target; KNOWN_LIMITS reports 96-171 of 288 bars a day undecided on 4 GB | `engine_architecture.md` F13 |
| what real money follows | the frozen V7 spot twin (V7ns) + on-chain hold + the harvest sleeve if chosen | `learning_decisions.md` F1 |
| user's demand | autonomy, self-repair, ambition, and "no new rule trades real money without my approval" | the upgrade spec |

### 1.2 Head to head: what each class of bot gives this user (measured where possible)

| capability | Freqtrade-class (2026.11) | Hummingbot-class | this bot today (V0.10 WIP) | this bot after the roadmap |
|---|---|---|---|---|
| money engine on BTC spot | stock SampleStrategy: -3.5%/yr in its own backtest 2017-25 (BTC +66%/yr), MaxDD -82%; held-out year -40% (A.1-A.2) | pure / A-S market making on CEX.IO: -1.34 bp per fill, -5.47 USD/day per lot on 43 held-out days, t -3.1 (`market_making.md`) | V7ns real-85: IS 71.0%/yr, MaxDD -65.5%, beats holding (dSharpe +0.35, p 0.005); held-out -3.3% vs BTC -47.8% (A.3, `competitive_landscape.md`) | same core; the user picks its risk shape from an honest frontier (P4) |
| backtest realism | no spread or slippage model; ROI/stop exits at exact prices (`optimize/backtesting.py`); measured illusion +2.7 pts/yr (stock), up to +16 pts/yr (high turnover) | backtests V2 configs (docs blocked, search summary in `competitive_landscape.md` C.1) | `costs.py`, `measure.py` (gross->net->realizable), `replayvenue.py`; research and executor use different fill code | one fill model for research, paper, replay and the illusion gap shown on every card (P2) |
| research workflow | hyperopt (Optuna, 12 losses) with no trial count: winners shown at Sharpe 2.62 / +40.6%/yr delivered -58% / -50% (A.2) | none comparable | trial register, pre-registration, vault; DSR display-only, `can_open` uncalled, invalid L3 bar (`self_improving_loop.md` E1) | alpha-wealth, CPCV/PBO, canaries, FW as a regression test (P5) |
| reliability | SQLite persistence, startup reconciliation; Nautilus: fail-closed reconciliation, one kernel (`web_reliability_architecture.md`) | connectors + gateway | JSON state every 10 s without fsync, unreadable state resets to empty (F28); USD not reconciled (E15); 22 primary money faults (`gap_invariant_fault_coverage.md`) | write-ahead event log, USD+BTC books every step, invariants with safe actions (P0, P1, P3) |
| control | Telegram commands (/stopentry, /forceexit, /status ...), FreqUI | Dashboard/Condor | 46 pages; Telegram push only (`engine.py:225`, no `getUpdates`) | one money page, phone commands (P1) |
| risk layer | protections (StoplossGuard, MaxDrawdown, Cooldown), stop on exchange | per-strategy settings | broad but inconsistent (`risk.py`, `authority.py`, halts; E05, E23, E35) | entry-blocking stops, hard 1x, mandatory exchange stops on short legs, key allowlist (P4) |
| simplicity | one strategy file + config | config-driven strategies | 145 modules, 40,216 lines; 751 config keys; 185 bare `except: pass` in engine (A.4) | money process <= 10 modules / 8,000 lines; <= 6 pages; <= 60 user keys (P3) |
| instruments | spot + futures via CCXT | perps, cross-exchange | spot only in real money; margin/carry on paper (`margin.py`, `carry.py`) | a mechanism registry with paper records and a scale ladder (P6, P7) |
| AI | FreqAI ML models; OctoBot "ChatGPT trading mode" | none in core | `aisuper.py` weight 0, $2/month cap; stale facts in its prompt (`aisuper.py:35` says "$56", "taker 0.25%"); `aibrain.py` latent path to money | AI as a reviewer and triager with no authority, facts generated from measured state (P1, P5) |

**Reading.** For this user the strategy is not the moat. Free trend ensembles tie V7ns, and a skilled Freqtrade user could write one. The
moat is the combination no listed bot offers:
- numbers true at the real cost;
- a refusal machine that is measured to refuse what loses (A.1-A.2);
- one frozen, well-understood core;
- automatic safety;
- an approval gate the user controls.

Today the refusal machine is good, but reliability and simplicity are behind Freqtrade. The roadmap closes that, and turns honesty from
a hidden research habit into a visible product feature.

### 1.3 What the evidence supports, refutes, and what is speculative

| claim | status | number (source) |
|---|---|---|
| V7ns beats holding | supported | dSharpe +0.35, p 0.005, 2014-25 (`competitive_landscape.md` A.9) |
| V7ns beats a free trend ensemble | not shown | H2 fails vs all 6 rules; proof would need 11-46 years (A.11) |
| Any direction source | refuted | V0.03-V0.06, 28 frames, ~400 lab rules, 348 zero-fee rules, funding/premium filters (`zero_fee_edge.md`, `cross_venue_data.md`) |
| HAR volatility forecast | supported as a forecast, no value as an exposure dial | vault t 5.59; vol targeting dSharpe -0.016 (`vol_targeted_core.md`) |
| 0% fee creates a price-only edge | refuted | 0 of 348 survive at any cost (`zero_fee_edge.md`) |
| Market making at 0% | refuted | -1.34 bp/fill, t -3.1; ceiling 0.53 USD/day for the whole venue (`market_making.md`) |
| Cross-venue lead-lag | real, worth cents | +0.027 USD/day/lot; 0 under a 2 bp spread model (`cross_venue_data.md`) |
| Freqtrade stock strategy + hyperopt on this account | refuted (NEW) | 0/301 positive excess 2017-25; winners -58% / -50% in HO (A.1-A.2) |
| Freqtrade backtester overstates at 0% fee | small, not significant for the stock strategy (NEW) | +2.7 pts/yr, t 1.86; significant at 0.10-0.25%; +16 pts/yr for a high-turnover winner (A.1) |
| Funding carry as the base | real, small, infeasible at 85 USD on major perp venues | one venue: +6.6%/yr IS, +1.6% HO; two venues lose; min notional 100 USDT (`roadmap_robustness_first.md` B.1-B.2; `roadmap_edge_first.md` A.1-A.2) |
| Grid for sideways markets / regime switching | refuted in-sample | gating lowers return in 8/8 (RG) and 2/2 (REG); composite -36 CAGR pts IS (sibling roadmaps) |
| Short on this account | small, not significant | CEX.IO Margin 1x with locks: +2.7 to +3.7 USD/yr, p 0.23 (`gap_instruments_short_yield.md`) |
| Lower-drawdown core shape | near-miss, user choice | C8 MaxDD -49.3% vs -65.5% (p 0.001), CAGR -2 pts, family PBO 0.66-0.78 (`gap_core_risk_shape_gate.md`) |
| Invariant layer catches money faults | partly | 18/22 detected on mechanism, 12/22 repaired, 0.45 false alerts/week (`gap_invariant_fault_coverage.md`) |
| An honest loop promotes return rules | refuted in practice | 0-3% power on +9.5%/yr edges in 24 months; a naive loop costs 4-5%/yr (`self_improving_loop.md` E2) |
| Speculative (no evidence either way) | | the CEX.IO rollover rate; whether 0% fees last; a second venue's terms for this user; live parity of `simcore` (P2) |

### 1.4 Product principles (each is a measurable rule, not a slogan)

1. **Every number is realizable at the measured cost, or labelled as not.**
   - Each research result carries three cost levels (0%, 0.10%, 0.25% per side) and its illusion gap (optimistic minus realizable).
   - Each live metric reconciles to the exchange.
2. **Refuse by default.** A rule reaches money only after a pre-registered card, the history gate, a forward paper record, and the
   user's approval. The FW test (A.1-A.2) becomes a permanent regression test: the pipeline must refuse the hyperopt winners.
3. **One core, tracked tightly.** V7ns within one lot. Idle money is a fault, not a style.
4. **Safety is automatic and asymmetric.** Automatic actions only move toward V7ns or less risk. Anything that adds risk waits for the
   user and the 24 h delay.
5. **Simplicity is a budget with numbers:** modules in the money process, pages, user-facing keys. Code that cannot reach money leaves
   the running process.
6. **Grow with the account.** Instruments unlock at measured account-size thresholds (P7), not by hope.

### 1.5 What not to build (evidence)
- **Hyperopt or any optimiser without trial counting.** In FW, promises of Sharpe 2.62 and +40.6%/yr were followed by -58% and -50%.
  The self-loop study's naive loop cost 4-5%/yr.
- **Market making or spread capture.** -1.34 bp/fill; the venue ceiling is 0.53 USD/day.
- **A grid for sideways markets, or regime weights that move money.** 0/72 ladders survive; gating lowers the return 10/10.
- **An LLM that picks trades.** Alpha Arena season 1: 4 of 6 models lost
  ([Forklog](https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/), search summary via
  `competitive_landscape.md`). `aibrain.py` keeps a latent path to the core (audit F33-F35).
- **Drawdown brakes on the core.** -14.5 CAGR points (`vol_targeted_core.md`); `risk.py` dd_block turned 497,331 into 16,739 (its
  own docstring).
- **Two-venue funding carry at this size.** Transfers cost more than the funding (`roadmap_edge_first.md` A.1).
- **A strategy marketplace, more coins, more per-bar prediction in the money process.**

---

## 2. Goal metrics on the pages (the north-star board that replaces `scorecard.py`'s activity points)

Each metric is computed by code from the bot's own records, shown with its target and its trend, and is the definition of "8/10" for
its area. "Today" uses the evidence folder (no live state was read: exports are private).

| # | area | metric (definition) | target (8/10) | today | computed from | release |
|---|---|---|---|---|---|---|
| M1 | profit | account index (flows out) vs V7ns ledger vs BH vs free ensemble R5/R3, rolling 30/90/365 days; attribution "rest" | rest within +-0.5 pts a month; 3-yr return >= max(BH, R5) (tracked, not decidable fast) | V7ns vs BH p 0.005; tie with R5 (`competitive_landscape.md` A.9); HO at real-85: V7ns -3.3%, R3 -1.9%, R5 -15.0%, BH -47.8% (A.3) | `attrib.py`, paper benchmarks | P1 |
| M2 | execution | tracking error: share of minutes with \|BTC held - V7ns target\| <= 1 lot | >= 99.5% | 99.5-99.7% in the CEX.IO minute replay (`gap_invariant_fault_coverage.md` 2.5) | executor + twin | P0-P1 |
| M3 | allocation | stuck or idle capital outside the target by rule, in lot-hours a week, by cause | <= 1 lot-hour a week | the 13.12 incident held 46 of 91 USD for days; E01-E03, E07 open | invariants I3-I6, O4 | P0-P1 |
| M4 | execution | implementation shortfall vs the twin's decision price, 30-day mean | <= 3 bp at 0% fee | about 1 bp at the touch is possible (`self_improving_loop.md` E3); live not measured here | `markouts.py` | P1, P4 |
| M5 | execution | parity: \|simulated - live\| fill price on the last 30 fills; paper-vs-real daily P&L of the core | <= 1 bp; <= 0.05% of equity a day | not measured (no shared simulator) | `simcore.py` (new) + `fills.py` | P2 |
| M6 | books | unexplained USD and BTC residual vs the exchange | <= 0.25 USD | BTC only, ~1 USD/1% tolerance; USD never reconciled (E15) | event log, I1-I2 | P1 (alert), P3 (ledger) |
| M7 | reliability | plan applied within 60 s, share of bars; executor step health | >= 99.5% of bars | 96-171 of 288 bars undecided on 4 GB (KNOWN_LIMITS) | `step_ok`, `plan_applied(cycle_id)` | P3 |
| M8 | self-repair | frozen fault catalogue: detected on mechanism within 1 step / repaired by safe action within 6 h | 22/22 and >= 20/22 | 18/22 and 12/22 | `tests/` harness of the invariant study | P1-P3 |
| M9 | decisions and learning | honesty ledger: tests a month (money-relevant), alpha-wealth left, null canaries promoted, LLM cards | <= 15 (<= 3); >= 0; 0 in 24 months; <= 4 | register exists; no canaries; `can_open` uncalled | `trials.py` | P5 |
| M10 | prediction | calibration of the only live forecast (mag_1d 80% interval coverage), regime labels graded forward | coverage inside its band (109-day test) | HAR passed (t 5.59), display only | `magnitude.py` | P5 |
| M11 | risk / objective | realized drawdown vs the user's objective band; limits traced to the objective | inside the band; 100% of limits traced | no objective exists | `objective.py` (new) | P4 |
| M12 | simplicity | money-process modules and lines; pages; user-facing keys; bare `except: pass` in the money path | <= 10 modules, <= 8,000 lines; <= 6 pages; <= 60 keys; 0 | 6 executor modules but 138 in the process; 46 pages; 751 keys; 185 + 30 | census script (A.4) in CI | P3 |
| M13 | control | phone command latency; approvals on record for real-money rules | <= 30 s; 100% | push-only Telegram; approvals partial (`consent.py`, 24 h delay) | `phone.py` (new), approval queue | P1, P3, P7 |

The page shows, for each metric, the value, the target, a sparkline and a "why" link to the evidence. The scorecard's activity areas
(promoted lessons, alive sources, loop candidates) leave the rating (audit F36-F39).

---

## 3. The user's upgrade spec, item by item (exists / missing / release)

### 3.1 Item 1: mechanisms combined by market regime

**What the venues offer.** Facts verified in sibling sessions (V) or from search summaries (S); hosts were mostly blocked here, so
nothing below was re-fetched:

| venue fact | status | source |
|---|---|---|
| CEX.IO Spot: spot only, "does not provide leverage trading, loans"; idle USD earns nothing (`stakingSupported: false` on 477 currencies) | V | https://trade.cex.io/docs/ (`gap_instruments_short_yield.md` A1) |
| CEX.IO perpetuals/futures | none: `/futures`, `/perpetual`, `/derivatives` return 404 (2026-12-16) | V (`roadmap_robustness_first.md` 3.1) |
| CEX.IO Margin: BTC-USD shortable, leverage 1-20, min 0.00026 BTC, collateral BTC/ETH/USDT (not USD), rollover fee (rate not visible logged out), "country restrictions apply" | V (page) / U (rate) | https://trade.cex.io/margin |
| CEX.IO Earn: stablecoin flexible ~4% APY, manual, not in the Spot API | S | https://earn.cex.io/savings (search summary) |
| CEX.IO API keys: permissions Read / Trade / Funds Internal / Funds Wallet / Funds External; IP whitelist; Stop Limit orders exist; no sandbox | V | https://trade.cex.io/docs/ |
| Binance USD-M BTCUSDT: maker 0.02%, taker 0.05% (regular); min notional 100 USDT since 2023-11 | S | https://www.binance.com/en/support/faq/360033544231 ; https://www.binance.com/en/support/announcement/updates-on-minimum-notional-value-for-btcusdt-and-ethusdt-perpetual-contracts-2023-11-02-e4384cba297a4bd2a154be644d5d76f9 |
| Bybit BTCUSDT perp: 100 USDT minimum notional | S | https://www.bybit.com/en/help-center/article/Futures-Trading-Rules |
| The user's other possible venues | U | a user decision (section 7) |

**The design for all of item 1: a mechanism registry (new `app/mechanisms.py`, P6).**
- Each mechanism declares:
  - the instruments and venue it needs, and the minimum account size;
  - caps and a loss budget, and its typed kill;
  - its stage: research, paper, test network, or live (via the ramp);
  - its regime-weight row, which stays PAPER until a card passes.
- Mechanisms the venue cannot host stay in paper, with a "nearest feasible alternative" line on the page.
- Every fill carries the mechanism id and the regime labels (P5), so per-mechanism, per-regime P&L sums to the account (P6).

| sub-item | exists (code) | evidence | missing | nearest feasible alternative | release |
|---|---|---|---|---|---|
| 1a funding-rate arbitrage (spot long + perp short) as the BASE | `carry.py` (paper backtest, basis/liquidation not modelled), `futx.py` (Binance test network only, frozen), `multi.py` (frozen paper funding track), funding data `funding_binance.csv` | one venue: +6.6%/yr IS, +1.6% HO on capital, MaxDD < 1%; two venues lose (-3.3%/yr IS; FC2 -3.2% HO); a B50 blend's Sharpe is below costless de-risking | a perp client; a two-leg manager (legs equal within 1%, margin ratio, basis, venue cap); minimum-notional check | **not the base at this size**: CEX.IO has no perps and its margin short pays rollover; on Binance/Bybit the 42 USD perp leg is under the 100 USDT minimum. Paper card now (carry.py upgraded with basis marks); test-network rehearsal of the two-leg manager; live only with a one-venue spot+perp account >= ~250 USD and a user venue decision. At >= 1,000 USD it is a USD-yield sleeve (+6.5%/yr IS, about +1.5% in 2026) | paper P6; live P7 ladder |
| 1b grid bot for sideways markets | `harvest.py` + harvest sleeve in `livebot.py` (real/shadow/paused, V0.09 release, V0.10 reserve) | 0/72 ladders survive HO; gating to sideways lowers return in 10/10 tests (RG 8, REG 2); ladders earn most in up-trends; -22% to -42% in 2026 | nothing worth building | the harvest stays a user choice (shadow or small real) under P0 fixes; its journal labels answer the sideways question forward | P0 (fixes), P5 (labels) |
| 1c trend rules long/short | frozen V7 (`frozen/reverse_bot_v7.py`) = the trend/on-chain core; V7ns twin (`engine.decide_rt`); `margin.py` short (read/paper/live, live frozen) | V7ns ties R3/R5; short via CEX.IO Margin S3 +2.7-3.7 USD/yr (p 0.23); perp short S1 +7.5 USD/yr but min notional | R3/R5 as paper benchmarks; margin short paper at the real rollover with verified action names | long = the core (exists); short = paper first, then CEX.IO Margin 1x with a mandatory Stop Limit once the user reads the rollover rate | P1 (benchmarks), P6 (short paper), P7 (live by approval) |
| 1d regime detector choosing mechanism and weight | `regime.py` (unusual-market z, warn), `statemachine.py` (operational states), `evaluate.py` (per-regime reports), `allocator.py` (caps, shadow) | the ER30/SMA200 detector has no direction info IS (TREND_DOWN days +17 bp/day vs sideways +12); RS1 composite -36 CAGR pts IS, +17.6% vs -3.3% in the 2026 bear year: the PBO pattern | one label set on every decision and fill; weights as paper rows | labels now; weights only through a forward card (RS1 forward paper, no route to money) | P5 (labels), P6 (paper weights) |

### 3.2 Item 2: a hard risk layer inside the app

| requirement | exists (file) | missing | release |
|---|---|---|---|
| position size as % of portfolio | `allocator.py` caps (enforce off by default); `risk.py` `max_btc_exposure_pct` (100 = off), `max_buy_usd`; `livebot` `max_order_usd` (can sit under the minimum and block exits, E05) | caps per mechanism from the objective, enforced in the money process; `set_risk` refusing a cap under the exchange minimum | P0 (E05), P4 |
| automatic stop-loss | Stop Limit for swing exits (`livebot.py:84, 938-969`); `margin.py` daily 3% / total 15% caps; the core has no stop by design | mandatory exchange-side Stop Limit on every short or leveraged leg, checked by invariant I13 "protective order present"; optional core stops shown with their historical cost (brakes cost -14.5 pts) | P1 (I13 alert), P4 |
| low leverage | `margin.py` leverage 1 default, 50% minimum liquidation distance | a hard 1x cap in money-process code (2x only by consent ticket); one liquidation-distance function for every leg | P4 |
| daily-loss and max-drawdown stops | `authority.py` envelope (20% DD / 5% day freeze); `risk.py` dd_warn 25%, dd_block 35% (off); cliff alert | account day-loss and max-DD stops that BLOCK ENTRIES, never force core sells; levels from the objective (P4) | P4 |
| manual kill switch | halts, `liquidate()` (`livebot.py:1325`), automatic kill on order bursts (`livebot.py:2337-2342`) | two buttons: "stop new, keep protective orders" / "stop and flatten" (E35: a manual halt cancels protective sells today); the same from the phone | P0 (E35), P1 (phone) |
| API keys without withdrawal permission | keys local in `secrets/`; duplicate-install quarantine (V0.08) | an action allowlist in `cexapi.py` (only `get_*`, `do_my_new_order`, `do_cancel_*`; any Funds action refused in code, with a test); a start-up attestation that the key is Read + Trade with an IP whitelist (CEX.IO supports both; no API call reports a key's permissions in the docs read by siblings) | P4 |

The principle the evidence sets: **control risk by shape and exposure, not by stop-outs on the core.**
- Stops on a BTC trend core destroyed return in every test.
- Hard stops are mandatory only where losses are unbounded: shorts and leverage.
- The user's drawdown preference is met by the objective's exposure choice (3.4).

### 3.3 Item 3: a learning engine

| requirement | exists | missing | release |
|---|---|---|---|
| a full trade journal with the regime of every trade | `livebot._journal` (`livebot.py:629-641`: t, mode, kind, sleeve, side, qty, price, usd, fee, cid, note, cycle); `markouts.py`; `orders_life` | schema v2: mechanism id, rule id + version hash, regime labels (ER30/SMA200 detector, `statemachine` state, vol tercile from `magnitude.py`), decision price, shortfall bp, plan hash, illusion gap of the rule; a transfer journal for merges/adoptions (E40) | P3 (events), P5 (schema v2) |
| periodic parameter tuning with walk-forward | `evaluate.py` (walk-forward, block bootstrap), `harness.py`, `factory.py` (per-idea margin) | tuning only as DECLARED grids: one family, size N up front, CPCV/PBO < 0.25, DSR >= 0.95 with effective N, three cost levels; a failed grid is not retested before 180 days of new data | P5 |
| ML that searches for new patterns or rules | `learner.py`, `gbm28.py`, `analog2.py`, `lablive.py` (~390 rules every bar), `aisuper.py` proposals | move all of it offline (a monthly job reading the store, writing cards); each search registered as one family; expected honest promotions about 0 a year unless an edge with IR >= 2.5 exists | P3 (offline), P5 |
| backtest -> paper/demo -> live | `SimVenue` shadow, `ReplayVenue`, paper accounts, `futx` test network, `loop.py` L4, `seqtest.py`, `trials.py` forward vault | ONE simulator for all stages (P2); the pipeline card -> history gate (3 costs + illusion gap) -> forward paper in the money process -> ramp with automatic rollback (`ramp.py`) -> live; `can_open` enforced | P2, P5 |
| protection against overfitting | trial register, pre-registration, Holm/DSR displays | alpha-wealth 0.10 a year for money-relevant tests; canaries (2 null + 1 planted a month); T5 sequential test with a harm mirror; FW as a permanent regression test | P5 |

### 3.4 Item 4: an objective function the user sets

- *Exists:*
  - `scorecard.py` (activity-based rating);
  - `authority.py` (fixed 20% envelope);
  - `risk.py` configuration;
  - `monthly_deposit` in config (`engine.py:768`).
- *Missing:* new `app/objective.py` and an objective page (P4). The user sets three things:
  - a target return;
  - a maximum drawdown, read as "in the worst 10% of 3-year paths";
  - a risk level 1-5.
- The bot then does five things:
  1. Shows the frontier (Appendix A.3, recomputed on every release) for every candidate, at the three cost levels:
     - IS CAGR, MaxDD and daily CVaR;
     - the bootstrap 3-year MaxDD band;
     - the HO and forward record.
  2. Chooses the exposure: the dial k x V7ns is "certain by construction" (Sharpe constant 1.27). Shapes (v7z, v7q, C8, R3, R5,
     vol-sized R5) are "history-favoured, not proven" (PBO 0.66-0.78). Default: the highest-CAGR **dial** that fits the limit; a shape
     only by the user's explicit choice.
  3. Checks feasibility at the account size and says so:
     - a dial k needs equity >= min order / (0.25 k);
     - for k = 0.5 that is about 99-187 USD at 47,500-90,000 USD/BTC;
     - at 85 USD the achievable dials are coarse, and the page lists them.
  4. Answers infeasible objectives plainly, e.g. "50%/yr at a 20% drawdown is not supported by any row; the closest is R5 vol-sized
     25%: 26.5%/yr, worst-10% 3-yr MaxDD -26.8%".
  5. Derives every limit of the risk layer (3.2) from the objective and ranks proposals by expected contribution to it, net of their
     alpha cost, never by in-sample return.

Example from A.3 (IS 2014-2025, real-85, 0% fee):

| user's drawdown limit (worst 10%, 3 years) | certain choice | its IS CAGR | history-favoured alternative |
|---|---|---|---|
| 35% | dial 0.50 | 35.6% | R5 vol-sized 40%: 38.4% (HO -14.8% vs dial -0.1%) |
| 50% | dial 0.75 | 53.7% | R5: 51.7%; C8 just outside (-52.6%) at 69.0% |
| 55% | dial about 0.85-0.9 (interpolated: only 0.5 and 0.75 were computed) | between 53.7% and 71.0% | C8 69.0%, v7z 68.1%, R3 65.7% |
| 62% | V7ns (dial 1.0) | 71.0% | none needed |

### 3.5 Item 5: a dashboard with per-mechanism and per-rule performance and an approval queue

- *Exists:*
  - 46 pages (`live`, `perf`, `risk`, `safety`, `control`, `loop`, `registry`, `scorecard`, ...);
  - `attrib.py` (real vs V7: interest, short, exposure, costs, rest);
  - the 24 h governance delay (`engine.gov_request`, `engine.py:3941`) and consent tickets (`consent.py`);
  - aisuper proposals filed into the trials register.
- *Missing:*
  - (a) one **money page** (section 2's board) (P1);
  - (b) **per-mechanism and per-rule P&L** that sums to the account within 0.01 USD a day; this needs the event log and transfer
    journal (P3, P6);
  - (c) **one approval queue** for every change that can reach money: cards, loop candidates, AI proposals, objective changes, venue
    or mechanism unlocks. Each item shows its evidence card (three costs, illusion gap, PBO, forward record). Approval = consent
    ticket + 24 h delay. Display in P1, full in P7;
  - (d) **enforcement in the money process**: a plan part from an unapproved card is rejected; a property test proves it (P3);
  - (e) the same summary and approvals on the phone (P1, P7).

### 3.6 "Everything first on historical data and in a demo/paper account"

- *Exists:*
  - history: `evaluate.py`, `harness.py`, `measure.py`, the minute store 2011-2026;
  - paper and shadow on live CEX.IO data (`SimVenue`);
  - recorded-book replay (`replayvenue.py`);
  - the Binance futures test network (`futx.py`).
- *Not available:* a CEX.IO sandbox (none in the docs).
- *Missing:* one simulator shared by every stage (P2), so the paper account is the backtest. A real-state replay of the user's own
  anonymised snapshot runs on every release (P3).
- The rule for every new mechanism or rule:
  1. history gate at three costs, with the illusion gap;
  2. >= 28-60 days of forward paper in the money process (60-90 for a new mechanism);
  3. the test network where one exists;
  4. user approval;
  5. live at the smallest feasible size, then the ramp with automatic rollback.

---

## 4. Releases (milestone cards)

Each card gives:
- **Code**: the files and modules it changes;
- **Goal**: the measurable target that closes it;
- **Test before money**: how it is checked before the real account depends on it;
- **Risk**: what could go wrong;
- **Gate**: the calendar time in shadow or paper before the real account switches;
- **Evidence**: what supports it.

P1 and P2 do not touch the money path, so they can be built while P0 is in its gate.

### P0 = V0.10 "Close the known money faults" (in progress in the main session)

**Code.** As already planned in the main session and in `roadmap_robustness_first.md` R0:
- `livebot.py`: E01-E07, E09, E12-E14 (minimal write-ahead), E17-E19, E23-E25, E33, E35, E36, E45-E46, N1;
- `engine.py`: F1-F4, F9, F14, F15, F20, F34;
- `guardian.py`: F7;
- `atomicio.py` and `livebot._load`: F28;
- `lineage.py`: F32;
- `tests/`: the invariant study's 49 fault/clean scenario pairs.

**Goal.**
- 22 of 22 primary faults no longer reproduce their money harm; each has a failing-before/passing-after test.
- The 13.12 real-state fixture holds 0 USD for more than 1 h in a sleeve that cannot buy.
- Tracking within 1 lot in >= 99.5% of minutes (CEX.IO replay, core).

**Test before money.** Scenario pairs on `tests/mock_cex.py`; the Hypothesis state machine; the CEX.IO minute replay; 7 days shadow.

**Risk.** Fixes interact (harvest reserve vs release vs core resize). Each fix sits behind a switch for one release.

**Gate.** 7 days shadow.

**Evidence.** Audit E01-E47 and F1-F48; `gap_invariant_fault_coverage.md`.

### P1 = V0.11 "Money truth on one page, control from the phone" (read-only on money; spec item 5, part of item 2)

**Code.**
- New `app/truth.py`: computes M1-M4, M6, M8, M12 and M13 (section 2). Inputs: `journal.csv`, `equity.csv`, `attrib.build`,
  `markouts.py`, the V7ns ledger and the benchmarks below.
- New `money.html` + `/api/truth`, which become the home page:
  - each metric with its target and a "why" link;
  - a read-only list of pending proposals (aisuper, loop, cards).
- Free-bot benchmarks R3 (TSMOM ensemble) and R5 (Donchian ensemble), with textbook parameters from `competitive_landscape.md` A.3, run
  as daily paper accounts in `engine.py` `paper_daily`.
- New `app/invariants.py` at L0/L1 only (log and alert, no safe actions):
  - I1-I12;
  - the gap study's additions: I1b, two-sided I4, I13 "protective order present", O1b plan completeness, `hv_reserve` in I3/I5;
  - O1-O8.
- New `app/phone.py`: Telegram `getUpdates` commands `/status`, `/money`, `/stopentry`, `/resume`, `/kill`, `/flatten`.
  - A chat-id allowlist; `/flatten` and `/resume` need a consent ticket (`consent.py`).
  - Commands only reduce risk, except `/resume`.
- `aisuper.py`: the facts block of `SYSTEM` is generated from measured state (equity, fee model, minimum order, V7ns gap) instead of
  the hard-coded "$56 ... taker 0.25%" (`aisuper.py:35`).
- `scorecard.py`: the activity areas leave the rating; the rating reads `truth.py`.

**Goal.**
- 100% of section 2's P1 metrics show a value, a target and a source.
- Displayed = recomputed: 0 mismatches over 14 days (property test).
- The daily equity on the page reconciles to exchange balances within 0.25 USD.
- False L1 alerts <= 0.5 per account-week at g = 2 (the invariant study measured 0.45 pooled).
- A phone `/kill` reaches the executor within 30 s; `/stopentry` keeps protective orders.
- The aisuper facts have 0 stale fields (a test compares them with the fee model).

**Test before money.** No money effect. The page runs for 14 days beside the old pages. Phone commands are tested on the mock exchange,
then once live with `/stopentry` -> `/resume`.

**Risk.**
- Alert fatigue: the L1 grace is g = 2 and alerts are deduplicated.
- The Telegram command channel is a new attack surface: a chat-id allowlist and consent tickets, and no command can raise risk without
  the 24 h delay.

**Gate.** 14 days side by side.

**Evidence.**
- The free-bot bar (`competitive_landscape.md`).
- False-alarm and CPU numbers: 0.08 ms per step (`gap_invariant_fault_coverage.md`).
- Phone control is the field's standard (Freqtrade's Telegram command set, read from its source in `competitive_landscape.md` C.1).

### P2 = V0.12 "One honest simulator: backtest = paper = replay" (the parity property, made visible)

**Code.**
- New `app/simcore.py`: the realizable fill model of test FW's semantics B:
  - taker at the touch plus the measured half-spread (`costs.py`);
  - resting limits fill on a 1 bp trade-through;
  - exit checks on minutes;
  - exchange minimum and tick from `get_pairs_info`;
  - the fee from the account's fee model.
- One code path used by:
  - `evaluate.py` and `harness.py` (research);
  - `measure.py` (gross -> net -> realizable);
  - the paper accounts and `livebot.SimVenue` (shadow);
  - `replayvenue.py` (recorded CEX.IO books).
- `trials.py`: every card stores three cost levels and an `illusion_gap` (an optimistic "Freqtrade-style" run vs `simcore`).
- `fills.py`: each live fill is compared with what `simcore` predicted for the same order at the same decision time.
- `tests/test_parity.py` golden numbers, each reproduced within 0.5 points:
  - V7ns real-85: IS CAGR 71.0%, MaxDD -65.5% (A.3);
  - the zero-fee ladder id 267 (excess t 4.23);
  - FW's stock strategy: A -3.5%/yr, B -6.2%/yr.

**Goal.**
- M5: mean |simulated - live| fill price <= 1 bp over the last 30 live fills; the core's paper-vs-real daily P&L difference <= 0.05%
  of equity.
- 100% of register entries carry three cost levels and an illusion gap.
- The golden tests pass.

**Test before money.** Golden reproductions; 30 days of recorded books replayed through `simcore` vs `replayvenue`. The live venue is
not touched.

**Risk.** Refactoring `measure.py`/`evaluate.py` can move published numbers. The golden tests and a frozen copy of the old functions
guard against it for one release.

**Gate.** Golden tests green, plus 30 days of live-fill comparison.

**Evidence.**
- A.1: the gap is small for the stock strategy at 0% (+2.7 pts/yr) but 16 pts/yr for a high-turnover configuration. Significant at
  0.10-0.25%.
- Bitstamp minutes overstate CEX.IO limit fills by about a tenth (`zero_fee_edge.md`).
- Nautilus' "identical strategy code in backtest and live" (`web_reliability_architecture.md`).

### P3 = V0.13 "Lean core: one small money process, write-ahead events, delete the rest" (simplicity + reliability)

**Code.**
- New money process (`money/` or `app/moneyproc.py`):
  - feed;
  - daily prep with a timeout;
  - planner with an incremental V7 twin (F13);
  - executor; invariants; risk.
- `Plan v1`: cycle_id, as_of, parts{ok, as_of, max_age}, fail-closed per part (F3, F5). The lab/UI process writes signed proposals.
  The design is the audit's section 8 and `roadmap_robustness_first.md` R2-R3.
- New `app/eventlog.py`:
  - an append-only `state/live/events.jsonl` with an intent written before `venue.place` (E14) and fsync per step batch;
  - `state.json` becomes a snapshot with generations (F28);
  - an exact USD ledger (E15);
  - a transfer journal (E40).
- **Approval enforcement:** the planner rejects any plan part whose source card has no approval record (spec item 5).
- **Delete:** after 30 days frozen, move the groups of A.4 (about 13,400 lines) to `archive/` and remove their imports, liveness
  entries and configuration:
  - arena + ideas;
  - other coins / futures paper;
  - scenarios;
  - direction models including `aibrain.py`'s authority path;
  - the lab's per-bar runs;
  - 28-frame machinery;
  - forecasts and planners;
  - side labs.
  Smaller roles that stay: `lessons.py` as incident memory, the consensus board as a log (`one()`, `stake()` and the route deleted),
  `factory.py` as declared grids.
- **Configuration:** a `config.json` with <= 60 user-facing keys. Everything else becomes documented code constants; the `_doc_*`
  blocks move to docs.
- **Pages:** 46 -> <= 6: money, control and approvals, research register, safety, data health, help.

**Goal (M7, M12, M6).**
- Money-process import closure <= 10 modules and <= 8,000 lines.
- >= 10,000 lines out of the running process.
- 0 `except Exception: pass` in the money process.
- Plan applied within 60 s on >= 99.5% of bars over a 14-day soak on a 4 GB PC; money-process RSS <= 300 MB.
- V7 targets and orders bit-identical to the full recomputation over all history and 30 live days.
- 28 days of dual write with 0 differences between replayed events and `state.json`; unexplained USD residual <= 0.25 USD.
- A property test: an unapproved card never reaches an order.

**Test before money.**
- The soak test (`tests/soak_engine.py` extended);
- fault injection (kill between place and save; truncated files);
- the bit-identity replay;
- a Windows file-lock run;
- a real-state replay of an anonymised snapshot (F47).

**Risk.** The largest refactor of a system that ships every few days. A `split_money` switch keeps the in-process path as a fallback for
one release, and steps ship one by one (event log -> plan contract -> split -> delete).

**Gate.** 14-day soak and 28 days of dual write.

**Evidence.** Audit `engine_architecture.md` 2, 4, 8; census A.4: the executor already needs only 6 modules.

### P4 = V0.14 "Hard risk layer and the user's objective" (spec items 2 and 4)

**Code.**
- New `app/objective.py` and an objective page (3.4).
- `risk.py` moved into the money process:
  - per-mechanism caps from the objective;
  - day-loss and max-DD stops that block entries only;
  - a hard 1x cap;
  - loss budgets for non-core sleeves.
- `livebot.py` / `margin.py`: a mandatory exchange-side Stop Limit for any short or leveraged leg, verified by I13.
- `cexapi.py`: the action allowlist; Funds actions refused in code.
- `control.html`: key attestation (Read + Trade, IP whitelist).
- `execution.py`, the 0%-fee execution policy (`market_making.md`, `cross_venue_data.md`):
  - take at 1-2 ticks;
  - a short inside-limit window when the spread is wide;
  - no core taker while CEX.IO is >= 5 bp rich against Binance;
  - a frozen-book pause;
  - W9: switch back to maker-first the moment a fill shows a fee.

**Goal.**
- The objective page reproduces A.3 within 0.5 points.
- 100% of limits are traced to an objective field.
- Stops fire as specified in a replay table; 0 exposure-reducing orders blocked (I9).
- An objective change reaches money only through the 24 h delay.
- M4: shortfall <= 3 bp (30-day mean); 0 orders refused for size.
- A test proves no `Funds*` action can be sent.

**Test before money.**
- History 2014-2025 plus HO at three costs.
- A replay-venue A/B of the execution policy (>= 115 paired orders per arm for a 5 bp question, `self_improving_loop.md` E4).
- 14 days shadow.

**Risk.**
- A tight drawdown objective lowers growth; the page shows how much (A.3).
- Stops never force core sells.
- Policy whipsaw at 0% fees if the fee returns: W9 guards it.

**Gate.** 14 days shadow.

**Evidence.**
- A.3.
- `vol_targeted_core.md` (brakes harm).
- `gap_instruments_short_yield.md` (1x, locks).
- The 3Commas key leak (15-22 M USD, 2022; [CoinDesk](https://www.coindesk.com/de/tech/2022/12/28/anonymous-twitter-user-leaks-alleged-3commas-api-database),
  search summary via `competitive_landscape.md` C.2).

### P5 = V0.15 "A research loop that cannot fool itself, and the AI in a safe seat" (spec item 3)

**Code.**
- `livebot._journal` schema v2 (3.3).
- `trials.py`:
  - global registration from every source;
  - effective N;
  - alpha-wealth 0.10 a year;
  - `can_open` enforced;
  - the 2025-12..2026-12 vault relabelled in-sample (opened 10+ times).
- `seqtest.py`: T5 (minimum effect, variance floor, nonzero days) plus a harm mirror, calibrated by simulation first.
- New `app/ramp.py`: deviation from V7ns at s in {0, 0.25, 0.5, 1}, with automatic rollback (10% steps are not executable at 85 USD).
- `loop.py`: the `v7ns` benchmark everywhere (today `'v7'`, `loop.py:120`); a forward-only excess; L1-L3 deleted.
- `evaluate.py`: CPCV/PBO and a binding DSR.
- `factory.py`: declared grids only.
- The offline monthly job for ML and lab searches.
- Canaries: 2 null + 1 planted card a month.
- `tests/test_fw_regression.py`: test FW's two hyperopt winners and the stock strategy must be refused by the pipeline.
- **`aisuper.py` in a safe seat:**
  - What it MAY do:
    - the weekly review;
    - incident triage, reading the trace read-only;
    - drafting up to 4 cards a month, which it never grades;
    - explaining the money page.
  - What it MAY NOT do:
    - see held-out or forward-vault numbers;
    - write to the harness, thresholds or register beyond status `proposed`;
    - reach any money path: a static test asserts no import path from `aisuper` to `livebot`/`cexapi` order actions;
    - trade.
  - A novelty check rejects cards near any registered card.
  - `aibrain.py` loses its authority branch (deleted in P3).

**Goal (M9, M10).**
- 100% of fills labelled.
- <= 15 tests a month, <= 3 money-relevant.
- 0 null canaries past stage C over 24 months; planted canaries pass at the predicted 20-30% a year.
- Rollbacks within 90 days of a ramp-up < 20%.
- LLM: <= 4 cards a month; 100% registered before any data are touched; cost <= 2 USD a month; >= 50% of its incident triages
  confirmed by the eventual fix.
- mag_1d coverage inside its band.
- The FW regression test passes.

**Test before money.** Re-run the self-loop study's E2 meta-backtest (null, planted and real worlds) on the new code, and test FW as a
regression.

**Risk.** The loop finds nothing on returns (expected: about 0 honest promotions a year). The page says "no verdict yet is not a pass",
so the risk of false hope is managed in the UI.

**Gate.** None for money. Nothing here moves money without a card, a ramp and approval.

**Evidence.** `self_improving_loop.md` (E1, E1b, E2, E4); A.1-A.2.

### P6 = V0.16 "Mechanisms by regime as measured sleeves, paper first" (spec item 1)

**Code.**
- New `app/mechanisms.py`, the registry of 3.1.
- One label set:
  - `regime.py` and `statemachine.py`;
  - the ER30/SMA200 detector from the robustness roadmap A.4.
- `attrib.py`: per mechanism and per rule, from the event log.
- `margin.py`: paper with the real rollover rate (the user reads it) and verified action names.
- `carry.py`: a forward paper with basis marks and minimum-notional checks.
- `futx.py`, restored from `archive/`: a test-network rehearsal of a two-leg manager (legs equal within 1%, margin ratio, venue
  exposure cap).
- RS1 regime composite: a forward paper card with no route to money.
- Dashboard tabs per mechanism.

**Goal.**
- Per-mechanism P&L sums to the account within 0.01 USD a day.
- Every mechanism has >= 60-90 days of labelled paper before any live card.
- The margin-short paper tracks the S3 model within +-1 point a year.
- The two-leg rehearsal shows 0 leg mismatches above 1% over 30 days.

**Test before money.** History at three costs (already run: FUND, REG, FC, RG in the sibling roadmaps); then paper; then the test
network; then P5's ramp with the user's approval.

**Risk.**
- Venue, custody and jurisdiction risk of a second venue (a user decision).
- Regime weights invite selection on history (PBO 0.66-0.78): they stay paper until a forward card passes at alpha <= 0.0125.

**Gate.** Per mechanism, as above.

**Evidence.** Section 3.1; `gap_instruments_short_yield.md`; the sibling roadmaps' FUND, REG, FC and RG tests.

### P7 = V0.17 "Approval queue and the scale ladder" (spec item 5, and growth with the account)

**Code.**
- The approval queue on the money page and the phone:
  - each item with its evidence card (three costs, illusion gap, PBO, forward record, worst case in USD);
  - approve = consent ticket + 24 h delay;
  - reject and roll back in one click.
- A **scale ladder** on the money page: account-size thresholds at which a mechanism becomes feasible, each with its evidence and
  its USD value at that size:

| account | unlock | why (evidence) |
|---|---|---|
| >= ~100-190 USD | the 0.5 exposure dial | 25-point steps clear the 0.00026 BTC minimum (A.3) |
| >= ~250 USD with a one-venue spot+perp account | funding carry (paper -> ramp) | 100 USDT perp minimum notional (Binance, Bybit) |
| >= ~250 USD on a perp venue | V7's full short (S1), "equal to V7" | +8.8 CAGR points a year IS (+7.5 USD/yr per 85 USD); keeps 93% of V7's short |
| >= 1,000 USD | carry as a USD-yield sleeve | +6.5%/yr IS, Sharpe ~8 at that size; ~+1.5% in 2026 (`roadmap_edge_first.md` A.1) |

  The ladder reads `monthly_deposit` (exists) to show when each unlock is expected.

**Goal (M13).**
- 100% of real-money rules have an approval record; the P3 property test still holds.
- The median time from a proposal to the user's decision is shown, with no target.
- The ladder shows the next unlock and its expected USD value.

**Test before money.** Property tests; 30 days of the queue in shadow (proposals listed, none enforced beyond P3).

**Risk.** Approval fatigue. The queue is capped by P5's budget: at most 3 money-relevant items a month.

**Gate.** 30 days side by side.

**Evidence.** Sections 3.1 and 3.4; `gap_instruments_short_yield.md` section 4.

### Timeline

| release | build | gate | can overlap with |
|---|---|---|---|
| P0 V0.10 | in progress | 7 days shadow | - |
| P1 V0.11 | 1-2 weeks | 14 days side by side | P0 gate (read-only) |
| P2 V0.12 | 2-3 weeks | golden + 30 days fill comparison | P1 |
| P3 V0.13 | 4-6 weeks | 14-day soak + 28 days dual write | P4 design |
| P4 V0.14 | 2 weeks | 14 days shadow | P3 gate |
| P5 V0.15 | 2-3 weeks | none for money | P4 gate |
| P6 V0.16 | 3 weeks | 60-90 days paper per mechanism | P5 |
| P7 V0.17 | 2 weeks | 30 days | P6 paper |

That is about 5-7 months of calendar time to the full product. The user sees the main product change (P1's money page and phone
control) in about a month.

---

## 5. Simplicity budget: what leaves the running process

| item | lines (A.4) | action | why (evidence) |
|---|---|---|---|
| arena, arenax, arenadata, replay (arena), ideas | 933 | archive | frozen; still replayed hourly (F15); no champion passed the vault |
| multi, coins, eth, futx | 565 | archive (futx restorable for P6) | not BTC spot; frozen |
| scen, scenlive, scenrun, scensim | 1,474 | archive | frozen; constructed at import (F20) |
| analog, analog2, learner, gbm28, brain, localbrain, aibrain, pathmodel, candlex | 2,339 | archive; `aibrain` authority deleted | every direction test failed; latent paths to money (F6-F8, F33-F35) |
| lablive (390 rules per bar), lab, factory, consensus, lessons | 2,134 | lab offline monthly; factory -> declared grids; consensus board as log; lessons -> incident memory | CPU on the money path (F42); invalid promotion statistics (`self_improving_loop.md` 2) |
| learn28, tf28, allhz | 746 | archive | "no realizable percent" in 28 frames, also at 0% (`zero_fee_edge.md` F1) |
| forecasts and planners (16 modules) | 2,480 | archive | "never traded", "never fed back" (F18) |
| side labs (20 modules) | 2,718 | archive, except `swing` paper if the user wants it | no route to money by default |
| config `_doc_*` blocks and rarely-set keys | 751 keys -> <= 60 | docs + constants | 64 `engine_safety` keys alone; dead or contradictory switches (`executor_money_path.md` Q6) |
| pages | 46 -> <= 6 | merge | the scorecard rated activity, not money (F36-F39) |

Freqtrade, with a strategy file and a config, is what this user is choosing against. A bot whose running process is a few thousand
lines of money code, with research offline, is easier to trust and repair. Every deleted path is one fewer latent route to money.

---

## 6. "At least 8/10 in every area": definitions, where the bot stands, when reachable

| area | 8/10 means (section 2 metrics) | today (reading of the evidence) | reachable |
|---|---|---|---|
| Execution | M2 >= 99.5%, M4 <= 3 bp, M5 <= 1 bp, 0 refused-for-size orders | tracking 99.5-99.7% (replay); size refusals open (E04-E06); no parity measure | P0-P2, P4 |
| Capital allocation | M3 <= 1 lot-hour a week; no double claim (I4); objective-feasible exposure | 13.12-class incidents possible (E01-E03, E07) | P0-P1, P4 |
| Reliability / self-repair | M7 >= 99.5%; M8 22/22 and >= 20/22; monthly drills | 18/22, 12/22; bars undecided on 4 GB | P1-P3 |
| Decisions and learning | M9 targets; FW regression refused; automatic actions only toward V7ns or less risk | register and pre-registration exist; L3 bar invalid; latent paths to money | P3, P5 |
| Prediction | M10 in band; no direction source with weight; regime labels graded | HAR passed but display only; failed sources still vote in "one" (F6) | P3, P5 |
| Simplicity (this lens) | M12 targets | 145 modules, 46 pages, 751 keys | P3 |
| Profit | M1: rest within +-0.5 pts a month; rolling 3-yr return >= max(BH, R5); drawdown inside the objective | beats BH (p 0.005); ties R5; HO -3.3% vs BTC -47.8% | the proxies monthly; **superiority not demonstrable within years** |

Honest statements the user should hear:
- **"Better than V7" is not reachable on spot CEX.IO with V7's core.**
  - V7's lead over V7ns is the short and the interest: +9.5 pts/yr IS, +32.5 pts in 2026.
  - The best CEX.IO route keeps 34-46% of it and is not significant.
  - A perp venue gives "equal to V7" (`gap_instruments_short_yield.md`).
- **"Better than holding"** is shown on history. **"Better than a free trend bot"** is not; it would take 11-46 years of forward data.
- **"Better than the Freqtrade path for this user"** is now measured. Freqtrade's stock strategy with its hyperopt lost 40-58% in the
  held-out year, against -3.3%. In nine in-sample years no configuration of it beat an exposure-matched hold.
  - That is a comparison with Freqtrade's default path, not with a skilled Freqtrade user. Such a user running a trend ensemble would
    roughly tie V7ns.
  - The durable advantage is the refusal machine plus the operations, not the strategy.
- **Dollars at 85 USD come from the core running correctly, from deposits, and from not losing money to faults.** Every new return
  source is worth single-digit USD a year at this size (`roadmap_robustness_first.md` 1.2).

---

## 7. Decisions only the user can make (cheapest first)

1. **Benchmark:** V7ns for the real account; V7 as an instrument-dependent secondary. No cost.
2. **Risk appetite:** the drawdown limit for the objective (A.3). V7ns is about -62% in the worst 10% of 3-year paths, the 0.75 dial
   about -49%, the 0.5 dial about -35% (feasible from about 99-187 USD).
3. **CEX.IO Margin facts:** the rollover rate, the liquidation level and country eligibility, from the logged-in fee page (about 2
   minutes). This decides the short's paper card (P6).
4. **A second venue for perps:** jurisdiction, KYC, custody, minimum notional. Without one, the carry and V7's full short stay paper.
5. **Deposits:** they move this account more than any rule, and drive the scale ladder (P7).
6. **The harvest in real money:** keep it small and labelled, and let its forward record decide.

---

## 8. Risks and limits of this roadmap

- **Scope.** P3 is a large refactor of a ~40k-line system that ships every few days. The gates (soak, dual write, side-by-side) are
  the point; V0.07-V0.09's bugs came from real accumulated state that the synthetic suite never exercised.
- **Opportunity cost.** No new return source trades during P0-P5. On the evidence this costs a few USD a year at most.
- **Test FW limits** (A.5):
  - a re-implementation, not Freqtrade itself;
  - random search instead of NSGA-III;
  - one bear year as HO;
  - a default strategy, not a skilled user's.
  Its main claim (the workflow's selection bias) does not depend on the default strategy: 0 of 301 configurations had a positive
  excess, and the held-out losses come from the winners.
- **Web facts** (fees, minimum notionals, yields) come from sibling notes and search summaries. Most hosts were blocked here, and the
  GitHub API was not enabled for the competitor repositories in this session. Every venue number must be re-read from the venue's own
  API (`exchangeInfo`, `get_pairs_info`) before code depends on it.
- **No live state was read** (exports are private). The "today" column uses the audit, the studies and the code.

## 9. Files

- This note: `research_notes/מחקר תחרותי לפי המטרה/roadmap_competitive_product.md`.
- Scripts: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/competitive_product/scripts/`:
  - `fwlib.py`: data, indicators, simulators A and B, statistics;
  - `check_sims.py`: implementation checks;
  - `fw_is.py`: the in-sample run;
  - `fw_ho.py`: the held-out run, opened once;
  - `frontier.py`: the objective frontier;
  - `census.py`: the code census.
- Outputs: `.../competitive_product/out/`:
  - `fw_is.json`, `fw_is.log`, `fw_ho.json`, `fw_ho.log`, `FW_HO_OPENED`;
  - `fw_cex.npz`, `fw_data.npz`;
  - `frontier.json`, `frontier.log`, `census.json`;
  - `trials.jsonl`;
  - `PREREG_frozen.md`, a copy of the pre-registration as frozen at 02:49 UTC (sha256 prefix d73f89d60867f9c5).
- Freqtrade source read (not run): `.../competitive_product/ft_ref/freqtrade/`, extracted from the Freqtrade 2026.11 wheel already
  downloaded by `competitive_landscape.md`.

---

# Appendices: the pre-registered test FW, the objective frontier, the code census

Appendix A.0 was written 2026-12-16 02:49 UTC, before any number in Appendix A was computed, and is unchanged below (a frozen copy with sha256 prefix d73f89d60867f9c5 is `out/PREREG_frozen.md`). A.1 was written before the held-out year was opened; A.2-A.5 after.

# Appendix A.0 PRE-REGISTRATION: test FW, "what the Freqtrade workflow promises on this account, and what it delivers"

## Why this test
The competitive-product lens claims that this bot's moat over Freqtrade/Hummingbot-class bots is honest testing at the real cost.
The evidence folder supports that only in words: `competitive_landscape.md` read Freqtrade's backtester and found no spread or
slippage model; `market_making.md` measured Hummingbot-class quoting on CEX.IO (it loses). Nobody has measured what a Freqtrade user
following the documented workflow would be told, and what the same account would actually get. This test measures it once, on
the bot's own data, at the measured cost, under the rules of this workflow.

## What was already seen (disclosure)
- Code read (not run): Freqtrade 2026.11 wheel (`goal_research/competitive/dl_freqtrade/ft.whl`):
  `templates/sample_strategy.py`, `optimize/backtesting.py` (`_get_close_rate*`, signal shift),
  `strategy/interface.py` (`should_exit`: exit signal, then stoploss, then ROI),
  `optimize/hyperopt/hyperopt_interface.py` (ROI and stoploss spaces),
  `optimize/hyperopt_loss/hyperopt_loss_sharpe_daily.py` (5 bp per trade inside the loss only).
- Results already known: `zero_fee_edge.md` (0 of 348 minute rules survive; 5-15 minute dips continue; most short breakouts fail).
- No result of the Freqtrade SampleStrategy on BTC (from any source) has been seen.

## Data
- Bitstamp BTC/USD 1-minute bars: the cache `goal_research/zero_fee_edge/m1.npz` of `data/hist/btc.sqlite`, 8,052,007 minutes to
  2026-12-09 04:43 UTC.
  - Resampled to UTC 5-minute candles: open = first minute open, high/low = max/min, close = last close, volume = sum.
  - A missing candle is filled as Freqtrade fills gaps: OHLC = the previous close, volume 0.
- CEX.IO best bid/ask minutes from the store (`alt cex_bid`, `cex_ask`, 2024-09-30..2026-12-09), for a descriptive venue replay only.

## Periods
- Warm-up from 2016-11-01.
- In-sample (IS): 2017-01-01 00:00 .. 2025-12-08 23:55 UTC. IS halves: 2017-01-01..2021-06-30 and 2021-07-01..2025-12-08.
- H1Y, the hyperopt window of workflow WF-1y: 2024-12-09 00:00 .. 2025-12-08 23:55 (the last IS year; inside IS).
- Held-out (HO): 2025-12-09 00:00 .. 2026-12-08 23:55 (the last 365 full days).
  - Opened once, by a separate script, after the IS results are written into A.1 of this file (flag file `out/FW_HO_OPENED`).
  - Non-virgin disclosure: that year has been opened 10+ times for other questions. It is fresh for this strategy and its hyperopt.

## The strategy (Freqtrade SampleStrategy, INTERFACE_VERSION 3, long only, re-implemented in numpy/numba)
- Indicators:
  - RSI(14), Wilder smoothing seeded with the simple mean of the first 14 changes (TA-Lib's definition);
  - TEMA(9) = 3 EMA1 - 3 EMA2 + EMA3, EMAs seeded with a simple mean (TA-Lib);
  - Bollinger middle band = SMA(20) of the typical price (H+L+C)/3.
- Entry: `crossed_above(rsi, buy_rsi)` AND `tema <= bb_mid` AND `tema > tema[-1]` AND `volume > 0`.
  Here `crossed_above(a, v)` = a > v and a[-1] <= v.
- Exit signal: `crossed_above(rsi, sell_rsi)` AND `tema > bb_mid` AND `tema < tema[-1]` AND `volume > 0`.
- Defaults (configuration D): buy_rsi 30, sell_rsi 70, minimal_roi {0: 4%, 30 min: 2%, 60 min: 1%}, stoploss -10%.
  Also: use_exit_signal True, exit_profit_only False, ignore_roi_if_entry_signal False, trailing off.
- Account: one trade at a time, the whole account per trade, compounding.
  - The 0.00026 BTC exchange minimum never binds for a whole-account position on 85 USD below about 327,000 USD/BTC. Checked, not modelled.

## Semantics A: Freqtrade's backtester, as read in backtesting.py / interface.py 2026.11
- Signals of candle i act on candle i+1. Entry at the open of candle i+1. No spread, no slippage. Fee f per side.
- On every candle while a trade is open (the entry candle included), the first exit that applies wins, in this order:
  1. *Exit signal* (the shifted row, ignored when the same row also has an entry signal): exit at the candle open.
  2. *Stoploss* (stop = entry x (1 + stoploss)): when low <= stop, exit at the stop; when the stop is above the high, at the open.
  3. *ROI.* R(d) is the close rate of the ROI step in force at trade duration d (minutes, at the candle's open time):
     R = entry x (1+f)(1+roi)/(1-f). When high >= R, exit at min(max(R, low), high). When a new ROI step starts at this candle
     and the open is above R, exit at the open.

## Semantics B: realizable on this account (the repository's own conventions from zero_fee_edge.md)
- The same signals and parameters. Exits are checked on the 1-minute bars inside each 5-minute candle, from the entry minute on.
- *Entry:* taker at the open x (1 + h), with h = 2 bp half-spread.
- *Exit signal:* taker at the candle open x (1 - h).
- *Stoploss:* triggered on the first minute whose low <= stop. Fill at min(stop, that minute's open) x (1 - h).
- *ROI:* a resting sell limit at R of the step in force.
  - It fills at R on a minute whose high > R x (1 + 1 bp) (1 bp trade-through for queue and basis).
  - When a step falls at a candle open and the open >= the new R, the trade sells as a taker at the open x (1 - h).
- Within a minute the stop is checked before the ROI. The same fee f applies per side.
- *Descriptive venue replay* (only for D and the two winners, on H1Y and HO):
  - B with CEX.IO's own quotes: buy at the ask open, sell at the bid open or the bid;
  - a limit fills when the bid high > R x (1 + 1 bp); the stop triggers when the bid low <= stop;
  - signals still come from Bitstamp candles.

## Costs (per side)
- Z = 0% fee (measured on the account).
- S10 = 0.10%. S25 = 0.25%.
- B adds the 2 bp half-spread on taker legs at every level. A never has a spread.

## Configurations (trials) and workflows
- D: the stock defaults (1 configuration).
- 300 random configurations from Freqtrade's default hyperopt spaces for 5m, uniform, numpy seed 20261216:
  - buy_rsi int 1..50; sell_rsi int 50..100;
  - roi_t1 int 10..120, roi_t2 int 10..60, roi_t3 int 10..40;
  - roi_p1 0.010..0.040, roi_p2 0.010..0.070, roi_p3 0.010..0.200 (3 decimals);
  - stoploss -0.350..-0.020 (3 decimals);
  - ROI table per `generate_roi_table`: {0: p1+p2+p3, t3: p1+p2, t3+t2: p1, t3+t2+t1: 0}.
- Random search stands in for Freqtrade's samplers. Optuna's NSGA-III or TPE search more greedily, so this understates selection bias.
- Workflow WF-1y: pick the configuration with the lowest SharpeHyperOptLossDaily under A at fee 0 on H1Y.
  - The loss is computed as in the Freqtrade file: per-trade profit ratio minus 0.0005, summed by close day over every calendar day,
    mean / std x sqrt(365), negated.
  - min-trades = 1 (Freqtrade's default).
- Workflow WF-full: the same selection on all of IS.
- Count: 301 configurations. A is evaluated for all of them on IS and H1Y at Z, S10 and S25. B is evaluated for all of them on IS
  at Z (for H-FW3 and the gap distribution). HO is evaluated for D and the two Z-selected winners only.

## Metrics
- Daily account return, marked at each UTC day's last close (the Bitstamp close in both semantics).
- Reported for each: CAGR, Sharpe (daily x sqrt(365)), MaxDD, trades a year, mean net bp per trade, exposure (share of minutes
  in a position).
- Excess: daily return - e x BTC's daily close-to-close return, where e is the mean exposure in that period. Reported as excess
  %/yr and excess t (Newey-West, lag 10).

## Hypotheses (judged as registered; nothing else is confirmatory)
- **H-FW1 (backtester illusion, stock strategy D).** On IS at Z, the gap between the two semantics' daily returns (A - B) has a mean
  > 0 with NW t >= 2, AND the annualised gap (A CAGR - B CAGR) is >= 2 points a year. Also reported:
  - the gap in bp per trade;
  - the same at S10 and S25;
  - whether A shows a positive net return while B shows <= 0 (a "promise flip").
- **H-FW2 (the hyperopt workflow delivers).** For WF-1y and WF-full, the Z-selected winner's HO excess under B at Z has a one-sided
  p (from the NW t) that passes Holm over 2 at alpha 0.05. If either passes, the Freqtrade workflow found a real edge on this account.
- **H-FW3 (the bot's own gate refuses).** Count of the 301 configurations under B at Z on IS that clear the repository's minute-rule
  bar:
  - excess t >= sqrt(2 ln N) + 0.5 with N = 348 + 301 = 649, i.e. 4.10;
  - AND excess > 0 in both IS halves.
  The claim "the honest pipeline refuses what the workflow promotes" holds if the WF-1y and WF-full winners are not among the passes.
- Descriptive: "promise vs delivery". This is the A-semantics annualised return and Sharpe each winner shows on its own selection
  window (what a Freqtrade user is shown), next to its B-semantics HO return.

## Expectations written now
- D trades about 1-3 times a day; A at Z near zero in raw terms with a negative excess; B lower by about 3-5 bp a trade, i.e. several
  points a year; at S10 and S25 both are strongly negative.
- The winners' selection-window Sharpe under A is high (> 2). Their HO excess under B is about 0 or negative.
- Priors: P(H-FW1 passes) 0.7; P(H-FW2 passes for either) 0.05; P(0 configurations pass H-FW3) 0.9.

## Also run (descriptive, no hypothesis; all inputs already published)
- An "objective frontier" table from the core-risk-shape study's real-85 equity series (`goal_research/core_risk_shape/out/eq_all.pkl`):
  - candidates C0 V7ns, C1 v7z, C2 v7q, C3 R3, C4 R5, C5a/C5b vol-sized R5, C8;
  - costless de-risk dials k x V7ns + (1-k) USD at k = 0.75 and 0.5;
  - IS and HO CAGR, MaxDD, the 5% daily CVaR, and a stationary block-bootstrap 90% band of the 3-year MaxDD (mean block 20 days,
    2,000 draws, seed 7).
  It shows what an objective page could honestly answer. It is not a test and selects nothing.
- A code census of `BTC_Bot_Live/app` (modules, lines, the import closure of the executor, pages, configuration keys), for the
  simplicity milestone.

## Counting and honesty rules
- Every run is logged in `goal_research/competitive_product/out/trials.jsonl`.
- A bug fix before the HO is opened is disclosed in A.1 with its effect. Any variant added after a result is marked post-hoc and
  counted.
- Scripts: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/competitive_product/scripts/`. No repository file is changed.

# Appendix A.1 In-sample results (written 2026-12-16 ~02:56 UTC, BEFORE the held-out year was opened)

Run: `scripts/fw_is.py` (111 s), log `out/fw_is.log`, results `out/fw_is.json`. Before the run, `scripts/check_sims.py` checked the
code on 2017-02 (in-sample):
- both simulators match plain-Python references trade for trade (8 of 8 cells);
- the 5-minute candles equal a pandas resample (max difference 0.0);
- RSI equals a pandas Wilder RSI after warm-up (difference 6e-14).
No bug was found. Nothing in A.0 was changed. Trials logged: 301 configurations (A: IS and H1Y x 3 fees; B: IS, both halves, at Z),
plus a CEX.IO replay of 3 configurations on H1Y.

## The stock SampleStrategy (D), IS 2017-01-01..2025-12-08 (BTC about +65%/yr over this window)
| cost | semantics | CAGR | Sharpe | MaxDD | trades/yr | mean net bp/trade | win rate | exposure | excess %/yr (t) |
|---|---|---|---|---|---|---|---|---|---|
| Z (0%) | A Freqtrade | -3.5% | 0.15 | -82.3% | 193 | +3.7 | 89% | 0.58 | -37.5 (-3.28) |
| Z (0%) | B realizable | -6.2% | 0.08 | -84.2% | 192 | +2.3 | 89% | 0.59 | -40.5 (-3.51) |
| S10 | A / B | -32.1% / -35.2% | -0.62 / -0.72 | -97.1% / -98.1% | 180 / 178 | -15.1 / -17.9 | | | -74.6 / -79.5 |
| S25 | A / B | -57.7% / -59.1% | -1.52 / -1.58 | -99.96% / -99.97% | 159 / 156 | -46.1 / -48.9 | | | -123 / -127 |

- **H-FW1 FAILS as registered at Z.** The gap A - B is +2.73 CAGR points a year (above the 2-point bar) and +1.46 bp per trade, but
  its NW t is 1.86 (< 2). At the stress fees the gap is significant: S10 +3.09 points (t 2.83); S25 +1.38 points (t 2.59). No
  "promise flip" for D: both semantics already show a loss.
- Why the gap is small for D: 89% of its exits are ROI limit exits, which pay no spread in B. Only the entry pays the 2 bp
  half-spread, and the 1 bp trade-through rarely binds on 1-4% targets.
- What matters more than the gap: **the stock strategy loses even in Freqtrade's own backtest.** -3.5%/yr while BTC compounded at
  about 65%/yr, with an 82% drawdown and an excess of -37%/yr over an exposure-matched hold. A 89% win rate hides it.

## Across all 301 configurations (IS, Z)
- The A - B gap: median -0.2 points/yr, 10th-90th percentile -7.0 to +3.6. The gap is not always positive: B checks exits on
  minutes, so it sometimes exits better than A's 5-minute rules.
- 21 configurations show CAGR > 0 under A and 22 under B. 6 "flip" (A > 0, B <= 0).
- **0 of 301 have a positive excess over an exposure-matched hold, under either semantics.** The best excess t is -0.01 (A) and -0.07
  (B). The whole SampleStrategy family is BTC beta minus costs.
- **H-FW3: 0 of 301 pass the bot's minute-rule bar** (t >= 4.10 and positive in both halves). The honest pipeline refuses all of them,
  the two hyperopt winners included.

## The two hyperopt workflows (selected among the 300 random configurations at Z)
| workflow | winner | parameters | what Freqtrade shows on the selection window (A, Z) | the same configuration over all of IS |
|---|---|---|---|---|
| WF-1y (hyperopt on 2024-12-09..2025-12-08) | R067 | buy_rsi 18, sell_rsi 85, ROI {0: 10.4%, 23 min: 8.2%, 38 min: 1.4%, 101 min: 0}, stop -30.4% | loss-Sharpe **2.62**, +9.8%, MaxDD -25.9%, 31 trades | A -16.0%/yr, B -11.9%/yr, MaxDD -88%, excess -24%/yr (t -2.8) |
| WF-full (hyperopt on 2017-01..2025-12) | R159 | buy_rsi 50, sell_rsi 95, ROI {0: 22.0%, 11 min: 7.8%, 55 min: 3.4%, 135 min: 0}, stop -32% | loss-Sharpe 0.70, **+40.6%/yr (+1,999% total)**, MaxDD -82.8%, 301 trades/yr | B +24.2%/yr; exposure 0.90; excess -14%/yr (A) / -27%/yr (B) |

- The 1-year hyperopt shows a loss-Sharpe of 2.62. That is the best of 300 draws; 6 of 300 show > 2 and 24 show > 1, median -1.0.
  The same parameters lost 16% a year over the eight previous years.
- The full-window hyperopt "finds" a 90%-exposure configuration: +40.6%/yr in Freqtrade's backtest, which is BTC beta (excess -14%/yr).
  Its illusion gap is large: A +40.6% vs B +24.2%, i.e. **16 points a year**. It exits 2,669 times by ROI limits. B's 1 bp trade-through
  and minute order cut 7% of those exits and change the path.
- At S10/S25 the same workflows would pick other winners: R067 / R006 (1-year window) and R110 / R029 (full window, both already
  negative in Freqtrade's own backtest).
- CEX.IO venue replay, H1Y, Z (Bitstamp-B / CEX-B): D -13.4% / -18.9%; R067 +11.0% / +11.4%; R159 -5.7% / -3.7%. On CEX.IO's own
  quotes, D loses 5.5 more points (139 trades at the real touch, -9.9 bp a trade).

# Appendix A.2 Held-out results (opened ONCE, 2026-12-16 02:56 UTC, `scripts/fw_ho.py`, flag `out/FW_HO_OPENED`)

Window 2025-12-09 00:00 .. 2026-12-08 23:55 UTC. BTC -47.8%. For reference (not part of FW), V7ns over the same year at real-85 and 0%:
-3.3%, MaxDD -29.9% (`core_risk_shape` series).

| configuration | cost | A Freqtrade | B realizable (Bitstamp) | B on CEX.IO quotes | trades (B) | net bp/trade (B) | B excess %/yr (t) |
|---|---|---|---|---|---|---|---|
| D stock defaults | Z | -38.4% | -40.0% | -39.7% | 117 | -36.7 | -2.0 (-0.09) |
| D | S10 / S25 | -48.2% / -60.0% | -49.0% / -60.6% | -49.8% / -59.9% | 106 / 92 | | |
| R067 (WF-1y winner) | Z | -57.9% | -57.9% | -57.6% | 36 | -202.9 | **-72.6 (-2.32)** |
| R067 | S10 / S25 | -59.4% / -60.3% | -59.3% / -60.2% | -59.1% / -60.1% | 36 | | |
| R159 (WF-full winner) | Z | -50.1% | -50.4% | -51.0% | 187 | -26.8 | -8.9 (-0.76) |
| R159 | S10 / S25 | -60.5% / -65.1% | -61.6% / -65.5% | -59.9% / -64.3% | 110 / 80 | | |

**H-FW2 FAILS.** WF-full one-sided p 0.78 (Holm threshold 0.025); WF-1y p 0.99 (threshold 0.05). Neither hyperopt winner shows an edge
on the held-out year; the WF-1y winner is significantly NEGATIVE against an exposure-matched hold (t -2.3).

## Promise vs delivery (the number the Freqtrade workflow shows the user, and what the same parameters did next)
| workflow | shown by the backtest on the selection window (A, 0%) | held-out year, realizable (B, 0%) | on CEX.IO's quotes | V7ns, same year | BTC |
|---|---|---|---|---|---|
| WF-1y: hyperopt on the last year | hyperopt Sharpe 2.62; +9.8% in the year; MaxDD -25.9% | **-57.9%**, MaxDD -61.9% | -57.6% | -3.3% | -47.8% |
| WF-full: hyperopt on 9 years | +40.6%/yr for 9 years (+1,999% total) | **-50.4%**, MaxDD -54.4% | -51.0% | -3.3% | -47.8% |
| No hyperopt (stock D) | -3.5%/yr over 9 years | -40.0% | -39.7% | -3.3% | -47.8% |

Readings:
1. **The backtester's missing spread is a small illusion at 0% fee; the workflow is the big one.**
   - The missing spread is worth +2.7 points a year for the stock strategy (not significant at Z, t 1.86). It is significant at
     0.10-0.25% fees (+1.4 to +3.1 points). It reaches 16 points a year for a high-turnover winner (R159, IS).
   - The workflow (search 300 configurations, show the best) turned "+9.8%, Sharpe 2.62" into -57.9%. It turned "+40.6%/yr" into
     -50.4%, worse than holding BTC.
2. **Freqtrade's SharpeHyperOptLossDaily overstates the account's Sharpe.** It sums closed-trade profits by close day and ignores open
   positions marked to market. R067 shows a loss-Sharpe of 2.62 while its own daily equity Sharpe on that window is 0.47. A strategy
   that holds losers through a drawdown looks smooth to this loss.
3. **The bot's own pipeline refuses every one of these** (H-FW3: 0 of 301 pass in-sample; no configuration has a positive excess over
   an exposure-matched hold). That refusal, measured, is the product's moat: on this year it is the difference between -3.3% (V7ns)
   and -40% to -58% (the Freqtrade path).

# Appendix A.3 Objective frontier (descriptive; all inputs already published; no selection)

Script `scripts/frontier.py`, output `out/frontier.json` / `out/frontier.log`. Real-85 daily equity of the core-risk-shape study (an
account that stays near 85 USD; every order >= 0.00026 BTC). IS 2014-01-01..2025-12-08, HO 2025-12-09..2026-12-08. "3-year MaxDD" =
stationary block bootstrap of IS daily returns (mean block 20 days, 2,000 paths of 3 years, seed 7); "worst 10%" = its 10th percentile.

| candidate | IS CAGR (Z) | IS MaxDD | IS Sharpe | daily CVaR 5% | 3-yr MaxDD median | 3-yr MaxDD worst 10% | HO return / MaxDD | IS CAGR at S10 / S25 |
|---|---|---|---|---|---|---|---|---|
| V7ns (incumbent) | 71.0% | -65.5% | 1.27 | -6.59% | -46.1% | -61.6% | -3.3% / -29.9% | 66.4% / 66.0% |
| v7z (no range buy) | 68.1% | -60.4% | 1.35 | -5.57% | -39.8% | -54.7% | +3.0% / -17.3% | 67.1% / 65.5% |
| v7q (quarter range buy) | 69.8% | -61.1% | 1.35 | -5.75% | -40.7% | -55.9% | +2.5% / -20.2% | 68.2% / 66.5% |
| C8 = 50% v7z + 50% R3 | 69.0% | -49.3% | 1.40 | -5.33% | -37.3% | -52.6% | -7.0% / -18.0% | 67.1% / 64.2% |
| R3 TSMOM ensemble | 65.7% | -59.9% | 1.36 | -5.37% | -39.2% | -53.7% | -1.9% / -13.5% | 62.0% / 56.6% |
| R5 Donchian ensemble | 51.7% | -51.2% | 1.27 | -4.77% | -34.9% | -49.4% | -15.0% / -17.6% | 50.4% / 48.6% |
| R5 vol-sized 40% | 38.4% | -32.5% | 1.39 | -3.07% | -24.6% | -35.2% | -14.8% / -17.3% | 37.5% / 36.5% |
| R5 vol-sized 25% | 26.5% | -26.8% | 1.37 | -2.11% | -17.7% | -26.8% | -1.9% / -7.6% | 26.1% / 25.7% |
| dial 0.75 x V7ns (costless) | 53.7% | -52.9% | 1.27 | -4.94% | -36.3% | -49.4% | -1.3% / -23.1% | 50.5% / 50.0% |
| dial 0.50 x V7ns (costless) | 35.6% | -37.8% | 1.27 | -3.29% | -25.3% | -35.4% | -0.1% / -15.9% | 33.7% / 33.2% |

Readings for the objective page (spec item 4):
- **Sharpe is flat (1.27-1.40) across the frontier.** A user objective chooses exposure, not skill.
- Best in-sample CAGR among the rows whose worst-10% 3-year MaxDD fits the user's limit:
  - limit 35%: the 0.5 dial (35.6%) or R5 vol-sized 40% (38.4%, but -14.8% in HO);
  - limit 50%: the 0.75 dial (53.7%) or R5 (51.7%);
  - limit 55%: C8 (69.0%), R3 (65.7%) or v7z (68.1%);
  - limit 62%: V7ns (71.0%).
- The shapes beat the dial in-sample by about 15 CAGR points at equal drawdown (C8 vs dial 0.75). But this family's ranking has PBO
  0.66-0.78 (`gap_core_risk_shape_gate.md`). So the page must show the dial as "certain by construction" and the shapes as
  "history-favoured, not proven".
- **Feasibility at 85 USD.** A dial k follows V7's 25-point steps only if 0.25 x k x equity >= the exchange minimum (0.00026 BTC):
  - k = 0.5 needs equity >= 8 x minimum = about 99 USD at 47,500 USD/BTC, or 187 USD at 90,000;
  - k = 0.75 needs 5.3 x minimum = 66-125 USD.
  - Below that the dial is coarse. The page must say so and show the achievable steps.

# Appendix A.4 Code census (descriptive; `scripts/census.py`, `out/census.json`; working tree 2026-12-16, V0.10 WIP)

- `app/`: 145 modules, 40,216 lines.
- Executor import closure: `livebot` + `cexapi`, `consent`, `execution`, `harvest`, `macro` = 6 modules, 5,054 lines (12.6%).
- The engine reaches 138 modules (39,178 lines).
- `engine.py`: 6,730 lines (6,582 at the audit), 582 `except` clauses, 185 of them `except Exception: pass`.
- `livebot.py`: 3,949 lines (3,811 at the audit), 135 `except`, 30 bare-pass.
- 46 HTML pages. `config.example.json`: 751 leaf keys (including `_doc_*` blocks); the largest block is `engine_safety`, 64 keys.
- Groups with no path to money by default (the audit's lists), in lines:

| group | modules | lines |
|---|---|---|
| arena and LLM ideas | arena, arenax, arenadata, replay, ideas | 933 |
| other coins and futures paper | multi, coins, eth, futx | 565 |
| scenarios | scen, scenlive, scenrun, scensim | 1,474 |
| direction models | analog, analog2, learner, gbm28, brain, localbrain, aibrain, pathmodel, candlex | 2,339 |
| lab and promotion machinery | lablive, lab, factory, consensus, lessons | 2,134 |
| 28-frame machinery | learn28, tf28, allhz | 746 |
| forecasts and planners | brainshadow, scenpaths, mtf, rangemodel, horizons, tfengine, tfsim, f4, r13, pathwin, predlog, forecasts, planner, tradeplan, fwdplan, futuremap | 2,480 |
| side labs | crowd, news, aware, liqmap, obmodel, scanner, opps, swing, swings_live, diversity, selfcorr, dvolband, declines, causechain, autoresearch, analyst, execlearn, ruletest, labk, v7lab | 2,718 |

  That is about 13,400 lines (33%). Some keep a smaller role: lessons as incident memory, the consensus board as a log, factory as
  declared grids, and futx for a test-network rehearsal.

# Appendix A.5 Count and honesty notes

- Trials:
  - FW: 301 configurations, logged in `out/trials.jsonl`. A: IS and H1Y x 3 fees. B: IS, halves, at Z.
  - CEX.IO replays: 3 configurations x 3 fees on H1Y.
  - HO: 3 configurations x 3 semantics x 3 fees, opened once.
  - No variant was added after a result. No bug was fixed after any result.
  - The frontier and the census are descriptive (no hypothesis).
- Expectations that were wrong:
  - I expected a per-trade gap of 3-5 bp; it was 1.5 bp, because ROI limit exits pay no spread.
  - I expected H-FW1 to pass at Z (prior 0.7); it failed on t (1.86).
  - I expected the stock strategy to be near zero in raw terms; it lost 3.5%/yr while BTC gained ~65%/yr.
- Limits:
  - The strategy and backtester semantics are re-implemented from Freqtrade 2026.11's source, not run in Freqtrade itself.
  - TA-Lib was not used; the indicators follow its definitions but were not compared with the TA-Lib binary.
  - Random search stands in for NSGA-III/TPE, which overfit more.
  - One pair, whole-account stake.
  - Bitstamp minutes are the history; CEX.IO quotes only for H1Y and HO.
  - The HO is one bear year (BTC -47.8%), so long-only strategies lose in raw terms; the excess statistic removes beta, not the regime.
  - The HO year had been opened 10+ times for other questions; it was fresh for these configurations.

## A.5 addendum (2026-12-16 ~03:10 UTC, after the HO; a clarification, nothing re-run)
- In A.1, the median loss-Sharpe of -1.0 over the 300 configurations on H1Y is a property of the loss: a configuration that closes
  exactly one losing trade in a 365-day window scores exactly -1 under SharpeHyperOptLossDaily. Many configurations trade once in
  that year.
- BTC's compound rate over the IS window, quoted as "about +65%/yr" in A.1, is 66.2%/yr (966 -> 90,649 USD over 8.94 years, Bitstamp).

