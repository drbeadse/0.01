# Roadmap, robustness first: make the money path provably correct and self-healing, then add return sources one at a time with evidence

Written 2026-12-16 (UTC) by a research subagent of the workflow "goal-directed competitive research". No repository code was changed.
Evidence base: every note in `research_notes/מחקר תחרותי לפי המטרה/` (8 studies and gap studies) and the six-part audit in
`research_notes/ביקורת מלאה של הבוט והמערכת/`. Two new pre-registered tests were run for this note, because the user's upgrade spec
asks for two things nobody had measured: a funding-rate carry as the BASE, and a regime detector that switches between a grid and trend
rules. Their pre-registration (Appendix A, written before any run) and results (Appendix B) are at the end of this file.
Scripts and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_rf/`.

---

## תקציר (עברית)

**העיקרון:** קודם נתיב כסף שאי אפשר לשבור בשקט, ורק אחר כך מקורות רווח, אחד אחרי השני, כל אחד עם ראיה. הסיבה מספרית: הבוט
כבר עוקב אחרי V7 הספוטי (V7ns) כמעט בדיוק כשהוא תקין (סטייה של עד לוט אחד ב-99.5%-99.7% מהדקות בהרצה חוזרת על נתוני CEX.IO), אבל
הביקורת מצאה 22 תקלות שמפסידות או תוקעות כסף. שכבת הבדיקות המתוכננת תופסת כרגע 18-19 מהן תוך צעד אחד, ומתקנת לבד רק 12. כל מקור רווח
שמצאנו שווה בחשבון של 85$ רק כמה דולרים בשנה. תקלה אחת שמשאירה חצי חשבון מחוץ ליעד, או מוכרת הכול בטעות, עולה יותר.

**שני מבחנים חדשים (נרשמו מראש, שנה שמורה נפתחה פעם אחת):**
- **ארביטראז' מימון (ספוט לונג + פרפ' שורט) כבסיס:** אמיתי ובסיכון נמוך, אבל קטן. בתוך המדגם (2020-2025): 6.6% בשנה על החשבון,
  ירידה מרבית 0.9%-. בשנה השמורה: 1.6% בלבד, כי המימון התכווץ ל-3.5% בשנה. כלומר 1.3 עד 5.6 דולר בשנה על 85$. בשתי בורסות (העברה של
  1$ בכל איזון) הוא מפסיד. חשוב מכול: **ב-Binance וב-Bybit המינימום לחוזה BTCUSDT הוא 100 USDT**, ובחשבון של 85$ הרגל של השורט היא
  כ-42$. כלומר אי אפשר לפתוח את הבסיס הזה בכלל עד שהחשבון מגיע לבערך 200-250$. ב-CEX.IO אין פרפטואלים (הדף מחזיר 404, והתיעוד אומר
  שאין מינוף בספוט). יש מוצר מרג'ין נפרד, אבל בו השורט **משלם** ריבית גלגול ולא מקבל מימון. לכן כאן זה נייר בלבד.
- **גלאי מצב שוק + רשת לצדדי + מגמה למגמתי:** נכשל. הגבלת הרשת לימים צדדיים **הורידה** את התשואה שלה (2.5%- עד 4%- בשנה). הרשת
  מרוויחה הכי הרבה דווקא במגמת עלייה. ההרכב (מגמה בעלייה, רשת בצדדי, מזומן בירידה) הפסיד ל-V7ns ב-36 נקודות CAGR בשנה, ו-Sharpe
  שלו נמוך ב-0.21. בשנה השמורה (דובית) הוא דווקא ניצח: 17.6%+ מול 3.3%-, עם חצי מהירידה. זה אותו דפוס שכבר הכשיל את משפחת צורות
  הליבה (PBO 0.66-0.78), ולכן מתאים לכרטיס נייר בלבד.

**מפת הדרכים (שבע גרסאות):**

| גרסה | מה |
|---|---|
| V0.10 | לסגור את 22 התקלות, כל אחת עם מבחן רגרסיה |
| V0.11 | שכבת אינווריאנטים, סולם פעולות בטוחות ומתג עצירה מהטלפון |
| V0.12 | יומן אירועים עם fsync, רישום לפני שליחה, ספרי דולר, והרצה חוזרת של מצב אמיתי |
| V0.13 | תהליך כסף נפרד, חוזה תוכנית, מנוע רזה |
| V0.14 | שכבת סיכון קשיחה ופונקציית מטרה של המשתמש |
| V0.15 | מנוע למידה: יומן עם מצב שוק, לולאה כנה |
| V0.16 | לוח בקרה עם רווח לכל מנגנון ותור אישורים |

מקורות הרווח נכנסים בסדר הזה: ביצוע (0% עמלה), צורת ליבה לפי בחירת המשתמש, שורט ב-1x (מרג'ין CEX.IO או פרפ'), ארביטראז' מימון (כשהחשבון
והבורסה מאפשרים), ובסוף צללים.

**כנות:** "8/10 ברווח" ו"טוב מ-V7" אי אפשר להוכיח בטווח שחשוב למשתמש. הוכחה מול כלל חינמי דורשת 11-46 שנות רשומה. V7 עצמו מקדים
בגלל שורט וריבית, שהחשבון הספוטי לא מחזיק. מה שכן אפשר להגיע אליו תוך חודשים הוא 8/10 בביצוע, בהקצאה, באמינות ובלמידה כנה.
הרווח בדולרים יבוא בעיקר מהליבה, מהפקדות ומהיעדר תקלות.

## Summary (English)

1. **Why robustness first, in numbers.** When it works, the executor tracks the spot V7 (V7ns) within one lot in 99.5-99.7% of minutes
   (CEX.IO minute replay, `gap_invariant_fault_coverage.md` 1.5). But the audit catalogues 22 money-losing or money-stuck faults. The
   planned invariant layer detects 18-19 of them within one step and repairs 12 of 22. Three of its own safe actions do harm. Every
   return source the studies found is worth a few USD a year on 85 USD (table in section 1.2). The 13.12 incident alone held 46 of 91 USD
   outside V7 for days. A restart into a stale on-chain file twice flipped the core from 50% to 0%. These are the larger and avoidable
   losses.
2. **The user's spec, tested where it had no evidence.**
   - *Funding carry as the base:* real but small.
     - In-sample (2020-2025): +6.6%/yr on the account, MaxDD -0.9%, t 10.6. Held-out year: +1.6% (funding fell to 3.5%/yr).
     - That is +1.3 to +5.6 USD/yr on 85 USD. With two venues it loses money.
     - It cannot be opened on Binance or Bybit below a ~200-250 USD account: their BTCUSDT perpetual minimum notional is 100 USDT.
     - CEX.IO has no perpetuals. Its separate Margin product charges rollover and pays no funding.
   - *Regime detector + grid for sideways + trend for trends:* fails in-sample.
     - Gating the grid to sideways days cuts its return (-2.5 to -4.0%/yr); the grid earns most in up-trends.
     - The composite loses 36 CAGR points/yr and 0.21 Sharpe to V7ns.
     - It won the 2026 bear year (+17.6% vs -3.3%, half the drawdown). The core-shape study failed the same way (PBO 0.66-0.78).
3. **Seven releases, R0 to R6 (V0.10 to V0.16).** Money-path correctness first (R0-R3), then the risk layer and objective (R4), the
   learning engine (R5) and the dashboard (R6). Each release has a measurable gate and a test before real money.
4. **Return sources one at a time, after R3 (S1 to S7).** Each has a USD estimate at 85 USD and a gate. Some need a user decision first
   (venue, rollover rate, risk appetite).
5. **Honest ceiling.** 8/10 in execution, allocation, reliability and learning is reachable in months. 8/10 in "profit, better than V7 and
   holding" is not demonstrable within years. The real-account benchmark should be V7ns, with V7 as an instrument-dependent secondary.

---

## 1. What the evidence says, in one page

### 1.1 Supported, refuted, speculative

| claim | status | evidence (number, source note) |
|---|---|---|
| The spot core (V7ns) beats holding | supported | dSharpe +0.35, p 0.005, 2014-2025 (`competitive_landscape.md` A.9) |
| V7ns beats a free trend ensemble | NOT shown | H2 fails vs all six free rules; to prove an IR of 0.30-0.59 would take 11-46 years of forward data (A.11) |
| V7's lead over V7ns is the short + interest, not prediction | supported | IS +9.5 pts/yr: short +8.2, interest +1.3; 2026 HO: +32.5 pts (`gap_instruments_short_yield.md` 3.7) |
| Short on this account (CEX.IO Margin 1x with margin.py's locks) | small, not significant | S3: +2.7 USD/yr at 0.12%/day rollover, +3.7 at 5%/yr; H1 p 0.23; the rollover rate itself is unverified |
| Direction prediction (any source, any frame) | refuted | every direction test failed (V0.03-V0.06, 28 frames, ~400 lab rules, 292 zero-fee rules, funding/premium filter) |
| Volatility forecast (HAR) | supported as a forecast, worthless as an exposure dial | vault t 5.59; vol-targeting dSharpe -0.016 (`vol_targeted_core.md`) |
| Zero fee creates a price-only edge | refuted | 0 of 348 variants survive the HO at any cost (`zero_fee_edge.md`) |
| Market making at 0% fee | refuted | touch quotes -1.34 bp/fill on 43 new HO days, t -3.1; ceiling 0.53 USD/day for the whole venue (`market_making.md`) |
| Cross-venue lead-lag | real, worth cents | +0.027 USD/day/lot at the touch; 0 under a 2 bp spread model (`cross_venue_data.md`) |
| Lower-drawdown core shape (C8 = 50% v7z + 50% TSMOM) | near-miss | MaxDD -49.3% vs -65.5% (p 0.001), CAGR -2.0 pts; fails family PBO; harm test is blind forward (`gap_core_risk_shape_gate.md`) |
| Funding carry as a base (NEW, B.1-B.2) | real, small, infeasible at 85 USD on major perp venues | +6.6%/yr IS, +1.6% HO on capital; min notional 100 USDT |
| Regime-gated grid / regime-switching composite (NEW, B.3-B.4) | refuted in-sample | H-R1, H-R2 fail; HO bear-year win is the known shape-selection pattern |
| Invariant layer catches money faults | partly | 18-19/22 within one step, 12/22 repaired, 0.45 false alerts/week (`gap_invariant_fault_coverage.md`) |
| An honest self-improvement loop promotes return rules | refuted in practice | 0-3% power on true +9.5%/yr edges within 24 months; naive loop: 2-5 false promotions/yr costing 4-5%/yr (`self_improving_loop.md`) |

### 1.2 What each return source is worth on this account (85 USD, per year, best evidence)

| source | USD/yr on 85 USD | at 0.25%/side | feasible now? | note |
|---|---|---|---|---|
| V7ns core itself (IS 2018-25 CAGR 49.9% at 85 USD) | +42 (one-year arithmetic) | about the same (low turnover) | yes (running) | 2026: -3.3%. This is the engine of growth, with a -65% historical drawdown |
| Execution at 0% fee (vs the old 25 bp model) | roughly +0.5 to +1 (turnover ~25x equity x a few bp) | gone | yes | 4 bp/trade measured vs 27 bp immediate (research_V0.04) |
| CEX.IO Margin short, 1x, margin.py locks (S3) | +2.7 (0.12%/day rollover) to +3.7 (5%/yr); 2026: +21.5 | +0.9 to +1.8 | needs the rollover rate, country check and margin API names | H1 not significant |
| Perp short at another venue (S1) | +7.5; 2026: +26.4 | +5.9 | min notional 100 USDT > the ~42 USD short; new client | 93% of V7's short |
| Funding carry FA0, one venue (NEW) | +5.6 (6.6%/yr of 85 USD, 2020-25); +1.3 (2026) | +5.3 / +1.0 | **no**: min notional; CEX.IO has no perps | loses with two venues |
| Yield on idle USD (CEX.IO Earn, manual) | +0.1 to +1.1 | same | manual only, no API | not worth building |
| Lower-drawdown shape (C8 / v7z) | -1.7 (CAGR -2 pts) for ~16 pts less MaxDD | similar | user decision | risk preference, not alpha |
| Grid / regime switch (NEW) | negative vs V7ns | worse | do not build | |
| Deposits | whatever the user adds | n/a | yes | moves this account more than any rule |

Reading: the largest controllable dollar item is the **core running correctly all the time**. Every new source is worth single-digit
dollars a year until the account is larger. That is why the first four releases are about the money path, and why the funding base
waits for a larger account and a venue decision.

---

## 2. Where the money path stands today (V0.09 live, V0.10 in progress)

- The audit (`executor_money_path.md` E01-E47, `engine_architecture.md` F1-F48, `learning_decisions.md` F1-F44) catalogues 22 primary
  faults (MONEY-LOSING or MONEY-STUCK). The invariant gap study reproduced all of them on the project's mock exchange.
- On the working tree of 2026-12-16 02:17 UTC, none of the E-findings is fixed yet (`gap_invariant_fault_coverage.md` 4). Since the
  audit, V0.10's work-in-progress commits add the harvest reserve (`hv_reserve`, `hv_set_reserve`, `HV_CODES`), governance retries and
  page fixes in `livebot.py` and `engine.py`. The study shows a reserve left set after its request ends (R10) is invisible to I3/I5.
- The architecture is one process: `engine.py`, 6,582 lines at the audit, imports 131 of 145 modules; 578 `except` clauses, 185 of them bare
  `pass`. The executor `livebot.py` (3,811 lines) depends on only 5 app modules, so splitting the money process out is cheap on the
  executor side.
- `state.json` is written every 10 s without fsync and silently resets to an empty account when unreadable (F28). Persistence is not
  write-ahead (E14). Dollars are never reconciled (E15).
- Strengths to keep: client order ids per attempt with unknown-state resolution, measured fees, the replay venue, the trial register and
  vault, pre-registration, the guardian process, consent tickets and the 24 h governance delay, and an LLM supervisor kept away from money.

---

## 3. The user's upgrade spec, item by item (exists / missing / release)

### 3.1 Item 1: mechanisms combined by market regime

**What the venues actually offer** (V = verified in this or a sibling session; S = secondary or search summary; U = unknown):

| venue fact | status | source |
|---|---|---|
| CEX.IO Spot (where the bot's keys live): spot only; docs: "does not provide leverage trading, loans"; no staking on any of 477 currencies | V | https://trade.cex.io/docs/ (`gap_instruments_short_yield.md` A1) |
| CEX.IO perpetuals/futures | **none**: `trade.cex.io/futures`, `/perpetual`, `/derivatives` return 404 (probed 2026-12-16); no web result of a CEX.IO perp launch | V (probe), S (search) |
| CEX.IO Margin: BTC-USD and BTC-USDT shortable, leverage 1-20 (2 on 106 other pairs), min 0.00026 BTC, collateral BTC/ETH/USDT (not USD), isolated/cross; fees: open, close, rollover, liquidation | V | https://trade.cex.io/margin (page state re-read 2026-12-16) |
| CEX.IO Margin rollover rate, liquidation level, country eligibility, API action names (only `getPositions` known) | U | needs the user's logged-in fee page |
| CEX.IO Earn: stablecoin flexible ~4% APY, manual, not via the Spot API | S | earn.cex.io via search summaries (`gap_instruments_short_yield.md` A11) |
| CEX.IO API key permission levels: Read, Trade, Funds Internal, Funds Wallet, Funds External; per-key IP whitelist; Stop Limit orders exist (balances not locked when placed) | V | https://trade.cex.io/docs/ (saved copy, sections "API Key Permissions", "New Order") |
| CEX.IO test/sandbox environment | none found in the docs | V (docs text) |
| Binance USD-M futures fees, regular tier: maker 0.02%, taker 0.05%; spot 0.10% | S | https://www.binance.com/en/support/faq/360033544231 (search summary) |
| Binance BTCUSDT perpetual minimum notional 100 USDT since 2023-11-02 (reduce-only exempt) | S | https://www.binance.com/en/support/announcement/updates-on-minimum-notional-value-for-btcusdt-and-ethusdt-perpetual-contracts-2023-11-02-e4384cba297a4bd2a154be644d5d76f9 (search summary) |
| Bybit BTCUSDT perpetual: 0.001 BTC minimum and a 100 USDT minimum notional (help-center example) | S | https://www.bybit.com/en/help-center/article/Futures-Trading-Rules (search summary) |
| Hyperliquid: hourly funding; fees 0.015%/0.045% or 0.01%/0.035% (sources conflict); minimum per asset unclear | S/U | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications (search summary) |
| Funding/basis yields compressed in 2026 (3-5%/yr in one CoinMetrics-based analysis; ~8% by end of October 2026 per The Block) | S | https://www.cobo.com/agentic-wallet/news/crypto-basis-returns-fall-below-treasuries-as-arbitrage-capital-eyes-u-s ; https://theblock.co/news/markets/2026-11-19-sygnum-bitcoin-carry-trades-beating-treasury-bills-2027-443547 |
| A futures TEST network the bot can already talk to | V (code) | `app/futx.py` TEST_HOSTS: testnet.binancefuture.com, demo-fapi.binance.com |

**Item 1a, funding-rate arbitrage (spot long + perp short) as the base.**
- *Exists:*
  - `app/carry.py`: a paper backtest; its own docstring says basis, liquidation and exchange risk are not modelled.
  - Binance funding as an input: V7's funding gate and `funding_binance.csv`.
  - `app/futx.py`: orders on the Binance futures test network only.
  - `app/margin.py`: CEX.IO Margin read, paper and live stages; live is frozen; only `getPositions` is known.
  - `app/multi.py`: a frozen paper "funding" track.
- *Missing:*
  - a perp venue client;
  - a two-leg position manager: both legs reconciled every step, basis and margin-ratio monitors, rebalance with transfers;
  - a venue-risk limit (how much may sit on a second exchange);
  - a check of the minimum notional.
- *Evidence (this note, B.1-B.2):* FA0 earns +6.6%/yr IS and +1.6% HO on the capital, with MaxDD under 1%. FA1/FA2 gating does not
  help. It loses with two venues. It cannot be opened under ~200-250 USD on Binance or Bybit.
- *Nearest feasible alternative now:*
  - Paper on real funding data: R5 upgrades `carry.py` into a forward paper with basis marks, as card S4.
  - A test-network rehearsal of the two-leg manager through `futx.py`.
  - On CEX.IO there is no carry alternative: spot long + margin short pays rollover and earns nothing.
- *Release:* paper in R5. Live only after R3, a user venue decision, and an account of at least ~250 USD (section 5, S4).
- *Not the base at this size:* at 85 USD the carry is worth at most a few USD a year. The core is the base.

**Item 1b, grid bot for sideways markets.**
- *Exists:* the harvest ladder, `app/harvest.py` + the harvest sleeve in `livebot.py` (real/shadow/paused, R3 test, V0.09 release,
  V0.10 reserve); 72 ladder variants in `zero_fee_edge.md`.
- *Evidence:* 0 of 72 ladders survive the HO. This note:
  - gating a ladder to sideways regimes lowers its return in-sample (H-R1 fails);
  - the ladder earns most per day in up-trends (7 bp vs 4-5 bp sideways);
  - it loses 22-42% in the 2026 bear year.
- *Missing:* nothing worth building. Regime labels in the journal (R5) let the harvest's forward record answer the sideways question
  on live data.
- *Release:* no new grid. The harvest stays a user choice (shadow or small real) under the R0/R1 money-path fixes.

**Item 1c, trend rules long/short (price vs a long moving average).**
- *Exists:*
  - the frozen V7 (`frozen/reverse_bot_v7.py`): a trend/on-chain core with a range buy and a 50% short when the core target is 25% or
    less; the bot runs it as a twin (`engine.decide_rt`), and spot real money follows it as V7ns;
  - the free trend benchmarks R1-R5 in `competitive_landscape.md` (not in code);
  - `swing.py` (paper);
  - `margin.py` (short, paper).
- *Missing:*
  - the short leg in real money (needs CEX.IO Margin or a perp);
  - the free-ensemble benchmark as a paper account (the cheap competitiveness check).
- *Release:* R4 adds R5/R3 paper benchmarks to the frontier. The short is S3 after R3.

**Item 1d, regime detector choosing mechanism and weight.**
- *Exists:*
  - `app/regime.py`: "unusual market" z-scores, warn only;
  - `app/statemachine.py`: operational states data_degraded / dislocated / crash / turbulent / calm / normal;
  - `app/evaluate.py`: per-regime reporting (vol tercile x trend);
  - `app/allocator.py`: sleeve caps, shadow by default.
- *Evidence:*
  - the detector of A.4 carries no direction information in-sample: BTC +17 bp/day on TREND_DOWN days vs +12 sideways;
  - the regime-switching composite fails H-R2;
  - the core-shape family's PBO is 0.66-0.78, so selecting shapes by history does not hold.
- *Missing and worth building:* the regime LABEL on every decision and fill, so per-regime P&L is measured forward (R5).
- *Not worth building:* regime WEIGHTS that move money. These come only through a registered card with a forward test (R5 rules).
- *Release:* labels in R5. A weight that moves money only after a card passes.

### 3.2 Item 2: a hard risk layer inside the app

| requirement | exists (file) | missing | release |
|---|---|---|---|
| position size as % of portfolio | `allocator.py` caps (enforce off by default); `risk.py` `max_btc_exposure_pct` (100 = off), `max_buy_usd`; `livebot` `max_order_usd` (can sit under the minimum and block exits, E05) | caps per mechanism set from the user's objective and enforced in the money process; `set_risk` refusing a cap under the exchange minimum | R0 (E05), R4 |
| automatic stop-loss | swing sleeve Stop Limit (urgent exits); `margin.py` daily 3% / total 15% caps that close the short; harvest has no stop by design; the core has none by design | (a) mandatory exchange-side Stop Limit for any short or leveraged leg; (b) I13 "every position marked for an exit has a live protective order"; (c) optional core stops with their historical cost shown | R1 (I13), R4 |
| low leverage | `margin.py` leverage 1 and a 50% minimum liquidation distance lock | a hard 1x cap in money-process code (2x only by consent ticket); one place that computes liquidation distance for every leg | R4 |
| daily-loss and max-drawdown stops | `authority.py` envelope: 20% DD / 5% day-loss freeze (raises only); `risk.py` dd_warn 25%, dd_block 35% (off; its docstring: the block turned 497,331 into 16,739 on the 2016+ replay); cliff alert 60 USD | account day-loss stop (entries blocked until the next UTC day, alert, never forced sells); max-DD stop at the user's level that blocks entries; per-mechanism loss budgets for new sleeves (not for the core, where the harm test is blind and a 2% budget fires on noise in 49-80% of years) | R4 |
| manual kill switch | halts, emergency sale (`liquidate`), automatic kill on order bursts | two buttons ("stop new, keep protective orders" / "stop and flatten") because a manual halt today cancels protective sells (E35); the same commands from the phone (Telegram is push-only today) | R0 (E35), R1 |
| API keys without withdrawal permission | keys local in `secrets/`; duplicate-install quarantine; margin keys "Read + Trade, no withdrawal" (`margin.py` doc) | (a) an allowlist of API actions in `cexapi.py`: only get_* and `do_my_new_order` / `do_cancel_*` / `do_cancel_all_orders`; any Funds-* action is refused in code; (b) a start-up attestation on the control page that the key has Read + Trade only, with an IP whitelist (CEX.IO supports both; no API call reports a key's permissions in the docs read here) | R4 |

**The principle the evidence sets for this layer: control risk by shape, not by stop-outs.**
- Stops and drawdown brakes on a BTC trend core destroyed return in every test:
  - the drawdown brake: -14.5 CAGR points, and it failed the HO;
  - `risk.py` dd_block: final 16,739 instead of 497,331;
  - margin.py's 3% daily cap cut 78% of the short's gain.
- The bear stretches are V7's best risk-adjusted days.
- So:
  - the layer's stops block ENTRIES and never force sells of the core;
  - the user's drawdown preference is met by choosing a core SHAPE with a lower ex-ante drawdown (R4 objective);
  - hard stops are mandatory only where losses are unbounded: short and leveraged legs.

### 3.3 Item 3: a learning engine

| requirement | exists | missing | release |
|---|---|---|---|
| full trade journal with the market regime of every trade | `journal.csv` (t, mode, kind, sleeve, side, qty, price, usd, fee, cid, note, cycle); `orders_life`, `markouts.py`, `costs` | mechanism, rule id + version hash, regime labels (A.4 detector, `statemachine` state, vol tercile), decision price, shortfall in bp, plan hash; a transfer journal for merges and adoptions (E40) | R2 (transfers), R5 (schema v2) |
| periodic walk-forward tuning | `evaluate.py` (walk-forward, block bootstrap), `harness.py` (look-ahead, red team, luck guard), `factory.py` | tuning only through declared grids with walk-forward; CPCV/PBO < 0.25 and DSR >= 0.95 with effective N (absent today: no PBO/CSCV anywhere, DSR display-only); a failed grid is not re-tested before 180 days of new data | R5 |
| ML that searches for new patterns or rules | `learner.py`, `gbm28.py`, `analog2.py`, `lab.py` (~390 rules every bar), `aisuper.py` proposals | move offline (monthly), register each search as ONE declared family, LLM <= 4 cards/month; expected honest promotions from return evidence: about 0/yr unless an edge of IR >= 2.5 exists | R3 (offline), R5 |
| backtest -> paper/demo -> live | `SimVenue` shadow, `ReplayVenue`, paper accounts, `futx` test network, `loop.py` L4, `seqtest.py`, `trials.py` forward vault | one pipeline: card hash -> history gate -> forward paper (same money-process code) -> ramp with automatic rollback; `ramp.py`; `can_open` enforced; the old vault relabelled in-sample | R3 (parity), R5 |
| protection against overfitting | trial register, pre-registration, Holm/DSR displays | alpha-wealth 0.10/yr for money-relevant tests; canary hypotheses (2 null + 1 planted a month); "no verdict yet is not a pass" | R5 |

### 3.4 Item 4: an objective function the user sets

- *Exists:*
  - `scorecard.py`: a rating that rewards activity and can score high while money is stuck (audit F36-F39);
  - `authority.py`: a fixed 20% envelope;
  - `risk.py` configuration.
- *Missing:* `app/objective.py` (new). The user sets a target return, a maximum drawdown and a risk level (1-5). Then:
  1. *The evidence frontier.* For every candidate shape, the bot shows CAGR, MaxDD and CVaR at the three cost levels, with bootstrap
     bands and the forward record. Candidates: V7ns, v7z, v7q, C8, R3, R5, vol-sized R5, the RS1 paper card.
  2. *Shape choice.* The bot picks the shape whose 90% MaxDD band fits the user's limit with the highest CAGR. If no shape fits, it says
     so: e.g. "50%/yr at 10% MaxDD is not supported; the closest is vol-sized R5, CAGR -33 to -44 pts vs V7ns".
  3. *Limits from the objective.* It sets the risk layer's caps and stops (3.2).
  4. *Ranking.* It ranks proposals by expected contribution to the objective net of their alpha cost, never by in-sample return.
- *Release:* R4.

### 3.5 Item 5: a dashboard with performance per mechanism and rule, and an approval queue

- *Exists:*
  - 46 HTML pages (`live`, `perf`, `risk`, `safety`, `control`, `loop`, `registry`, `scorecard`, ...);
  - `attrib.py`: real vs V7 split into interest, short, exposure, costs and rest;
  - the 24 h governance delay for risk-raising changes (`engine.gov_request`) and consent tickets (`consent.py`);
  - aisuper proposals into the trials register.
- *Missing:*
  - **one "money truth" page**: equity vs V7ns vs BH vs the free ensemble; target vs actual exposure; idle capital; cost per trade;
    uptime; invariant status;
  - **per-mechanism and per-rule P&L** that sums to the account (needs the transfer journal);
  - **one approval queue** for every change that can reach money: cards, loop candidates, AI proposals, objective changes. Each item shows
    its evidence card, and approval is a ticket plus the 24 h delay;
  - **enforcement in the money process**: a plan part from an unapproved card is rejected, so no new rule trades real money without the
    user's approval;
  - the same summary and approvals from the phone.
- *Release:* R6 (the page); R3 (enforcement point).

### 3.6 "Everything first on historical data and in a demo/paper account"

- *Exists:*
  - history: `evaluate.py`, `harness.py`, the minute store;
  - shadow mode on live CEX.IO data: `SimVenue`;
  - recorded-book replay: `replayvenue.py`;
  - the Binance futures test network: `futx.py`.
- *Not available:* CEX.IO offers no sandbox.
- *Missing:* paper and live running the same money-process code (R3); a real-state replay of the user's own snapshot in CI (R2).
- *The rule for every new mechanism (R5 ramp):*
  1. history gate at three cost levels;
  2. at least 28-60 days of forward paper in the money process;
  3. a test network where one exists;
  4. live at the smallest feasible size, then the ramp.

---

## 4. Releases (milestones)

Each card gives:
- **Code**: the files and modules it changes;
- **Goal**: the measurable target that closes the release;
- **Test before money**: how it is checked before the real account depends on it;
- **Risk**: what could go wrong;
- **Gate**: the calendar time in shadow or paper before the real account switches.

Durations are rough. The gates are calendar time, and they are not shortened.

### R0 = V0.10 "Close the known money faults" (in progress in the main session)

**Code.**
- `livebot.py`:
  - *E01/E34:* one `gate(sleeve, side)` helper for every sleeve, and expired entry-only halts pruned.
  - *E02/E03:* release moves cash out of the ladder and covers every lasting "cannot deploy" state; `core.pending` only when the core's
    equity changed.
  - *E04/E05/E06/E09:* one `fit_min()` that sizes at the actual order price or returns a typed dormant verdict; `set_risk` refuses
    `max_order_usd` under the minimum.
  - *E07/E08/E31/R10:* one `cash_claims()` including `hv_reserve`.
  - *E12/E13:* reset `manual` and `lab.lots` on a mode switch and an emergency sale.
  - *E14 (minimal):* persist the order record atomically with fsync before `venue.place`; at start, look up every non-final record; book
    orphan 'bl' fills.
  - *E17:* a BTC sell fee. *E18:* re-read final orders at 60 s and 10 min. *E19:* no re-place while a lost order is unresolved.
  - *E23/E24/E25:* exposure-reducing sells pass the daily caps and the feed/plan pauses.
  - *E33:* the expectation halt lifts after a hysteresis.
  - *E35:* two halt buttons. *E36:* 'twin' blocks entries in every mode.
  - *E45/E46:* a typed and ranged safety registry.
  - *N1:* deduplicate flows by balance-read id.
- `engine.py`:
  - *F1/F2/F3:* dq, risk, on-chain hold and lessons fail closed with `stage_fail(money=True)`; the hold read is split from its write.
  - *F4:* no plan means paused. *F9:* the NameError.
  - *F14:* the short twins leave the money path. *F15:* `replay_job` is gated on the arena freeze. *F20:* liveness knows the freezes.
- `guardian.py`: *F7*, require `money_ok`.
- `atomicio.py` + `livebot._load`: *F28*, fsync, `.1`/`.2` generations, and start halted on an unreadable state.
- `engine.py` head: *F34*, the guard socket and folder lock first.
- `lineage.py`: *F32*, merge live files only from the continued source.
- `tests/`: the invariant study's 49 fault/clean scenario pairs (`goal_research/invariants/work/scen.py`, `frame.py`) as regression tests.

**Goal.**
- 22 of 22 primary faults no longer reproduce their money harm, and each has a failing-before/passing-after regression test.
- The 13.12 real-state fixture: 0 USD held more than 1 h by a sleeve that cannot buy.
- Full suite green; one new mutant per fix, all caught.

**Test before money.**
- The scenario pairs on `tests/mock_cex.py`.
- The Hypothesis state machine (2 x 260 x 4 examples) with 0 unexplained book mismatches.
- The CEX.IO minute replay (core only): tracking within 1 lot in >= 99.5% of minutes, as measured for V0.09.
- 7 days in shadow on the user's PC before the real account moves to V0.10.

**Risk.**
- Fixes interact: harvest reserve vs release vs core resize.
- Mitigation: each fix sits behind a switch (default on), with the old behaviour one click away for one release; the E14 minimal
  write-ahead ships first.

**Gate.** 7 days shadow.

### R1 = V0.11 "Invariants, safe-action ladder, health signals, kill switch from the phone"

**Code.**
- New `app/invariants.py`: the registry of id, check, cadence, severity, safe action and auto-clear. Its checks:
  - I1-I12 from the audit;
  - the gap study's additions: I1b (a sell refused for funds the books say are there), I4 two-sided, I13 (protective orders present),
    a cancel guard for 'bl' orders this process did not send, `hv_reserve` in I3/I5;
  - O1-O8, plus O1b (plan completeness);
  - a "displayed = recomputed" family I12b-h.
- New `app/ladder.py`: L0 log, L1 alert, L2 safe action, L3 kill, with the six corrections the study requires:
  - typed reasons include approved sleeve budgets and every entry block;
  - the rebase never cancels unknown orders inside the stale hold;
  - L3 lets exposure-reducing sells through;
  - O5 and the on-chain hold run in the engine before the plan is published;
  - the cap and split fixes live in `set_risk` / `plan_order`;
  - O2 runs in the guardian.
- `livebot.py`: hooks at the end of `_guards()` and in `_place()`; per-sleeve `can_trade`; `step_ok` and `plan_applied(cycle_id)`.
- `guardian.py`: O2 and the stall check from `step_ok`.
- `engine.py`: a priority outbox `state/outbox.jsonl`, retried until delivered, with "recovered" messages (F27, F45).
- New `app/phone.py`: Telegram commands /status, /stopentry, /resume, /kill, /flatten, behind consent tickets.

**Goal.**
- Re-run of the frozen fault catalogue:
  - >= 22/22 primary faults detected on their own mechanism within 1 step (now 18/22);
  - >= 20/22 repaired by registered safe actions within 6 h with <= 1 extra trade (now 12/22);
  - 0 harmful safe actions in the clean twins (now 3 kinds).
- False L1 alerts <= 0.5 per account-week, pooled held-out replay + state machine, at the frozen tolerances: tol 0.25 USD, g = 2,
  collar 1.003, X = 1 h, N = 3.
- Checker <= 1 ms per step.
- Monthly fault drills: detect within 1 bar, safe action within 15 min.
- Stuck capital <= 1 lot-hour a week.
- A phone /kill reaches the executor within 30 s.

**Test before money.**
- Promote the study's harness (`work/inv.py`, `l2.py`, `machine.py`, `replay.py`) into `tests/`.
- 14 days on the real account with L0/L1 only.
- Then enable L2 one invariant at a time, each after 14 days with 0 false alerts.

**Risk.**
- Alert fatigue; safe actions that fight the strategy (seen in the study).
- Mitigation: the staged L2 enablement above; L3 never blocks exits.

**Gate.** 14 days L1-only.

### R2 = V0.12 "Event log, write-ahead, dollar books, real-state replay"

**Code.**
- New `app/eventlog.py`: an append-only `state/live/events.jsonl`, sequence numbers, fsync per step batch.
- `livebot.py`:
  - every order and sleeve transition is an event;
  - an intent event is written before `venue.place`;
  - `state.json` becomes a snapshot with `last_seq` and generations;
  - recovery = snapshot + replay + reconcile;
  - a transfer journal (`kind='transfer'`) for merges, adoptions and rebase cuts (E40);
  - an exact USD ledger: start + flows + fill cash - fees (I2).
- `attrib.py`: per-sleeve P&L from the events.
- New `tools/snapshot_export.py` and `tests/replay_real.py` (audit F47):
  - an anonymised snapshot of the user's state;
  - `ReplayVenue` with the recorded plans;
  - a golden comparison with an approved-diff file;
  - run locally on every release.

**Goal.**
- 28 days of dual write with 0 differences between the replayed state and `state.json` at each daily check.
- 1,000 kill-at-a-random-point runs: after restart, books equal the exchange (BTC and USD within 0.25 USD) in 100%.
- I7a (an order without a persisted intent) = 0.
- Unexplained USD residual <= 0.25 USD.
- The real-state replay passes with 0 unapproved diffs.

**Test before money.**
- The state machine with kills between place and save.
- Truncated-file and power-cut simulation.
- A Windows run on the user's PC (renaming a locked file).

**Risk.**
- fsync latency on a slow disk: one per 10-s step is fine.
- State migration. Mitigation: the dual-write period.

**Gate.** 28 days dual write.

### R3 = V0.13 "Money process split, plan contract, lean engine"

**Code.**
- A new `money/` process (or `app/moneyproc.py`) holding:
  - the feed;
  - the daily prep with a timeout;
  - the planner: an incremental V7 twin (F13) plus the risk, dq and on-chain hold rules;
  - the executor, the invariants and the event log.
- `Plan v1`: a schema of cycle_id, as_of and parts{ok, as_of, max_age}, with a per-part fail-closed policy (F3, F5).
- The lab/UI process (`engine.py` minus the money path):
  - writes signed, dated proposals to `state/proposals/`;
  - sends commands through `state/commands/` with consent tickets.
- `START_WINDOWS.cmd` starts the money process, the lab and the guardian.
- Concurrency:
  - *F6:* a lock-free plan handoff;
  - *F38/F39:* a single writer for the executor's and the loop's state;
  - *F8:* a heartbeat thread of its own;
  - *F17:* one scheduler for all background work.
- Remove the latent money paths:
  - the consensus "one" route;
  - the `aibrain` authority path;
  - lessons '*' blocks on the core;
  - the authority's expansion branches;
  - the dead factory experiment route.
- Move per-bar work offline: the lab (~390 rules), learn28/gbm28/analog2, the arena replay.

**Goal.**
- On a 4 GB Windows PC over a 14-day soak: the plan applied within 60 s on >= 99.5% of bars. KNOWN_LIMITS reports 96-171 of 288 bars
  undecided on 4 GB today.
- Money-process RSS <= 300 MB.
- A forced crash or hang of any research job: 0 missed money steps.
- V7 targets and orders bit-identical to the full recomputation over all history and 30 live days.
- A static test: the money process imports no lab module.

**Test before money.** The soak test (`tests/soak_engine.py` extended), fault injection, the bit-identity replay.

**Risk.**
- The largest refactor; continuity and upgrade code is fragile (F29, F35).
- Mitigation: switch `split_money`, with the in-process path as a fallback for one release; steps shipped one by one.

**Gate.** 14-day soak, then 14 days live with the fallback armed.

### R4 = V0.14 "Hard risk layer and the user's objective" (spec items 2 and 4)

**Code.**
- New `app/objective.py`: user target, max DD and risk level -> the frontier, the shape choice and the limits.
- `risk.py`, moved into the money process:
  - per-mechanism caps (allocator enforced);
  - an account day-loss stop and a max-DD stop that block entries only;
  - a hard 1x leverage cap;
  - per-mechanism loss budgets for non-core sleeves.
- `livebot.py` / `margin.py`: a mandatory exchange-side Stop Limit for short or leveraged legs, checked by I13.
- `cexapi.py`: the action allowlist (no Funds-* calls).
- `control.html`: key attestation (Read + Trade only, IP whitelist).
- Execution at 0% fee (source S1): spread-aware take/maker, a Binance-gap timing check and frozen-book health in `execution.py`.
- The free-ensemble paper benchmarks R3 and R5 (`competitive_landscape.md`) as paper accounts.

**Goal.**
- The frontier reproduces the studies' numbers within 0.5 points: V7ns -65.5% MaxDD, C8 -49.3%, R5 -48.8%, vol-sized R5 -27/-33%.
- The stops fire exactly as specified in a replay table; 0 exposure-reducing orders blocked (I9).
- An objective change reaches money only through the 24 h governance delay.
- Execution: implementation shortfall <= 3 bp 30-day mean at the 0% fee; 0 orders refused for size.

**Test before money.** History 2014-2025 + HO at 3 costs; replay-venue A/B for the execution policy (>= 115 paired orders per arm); 14
days shadow.

**Risk.**
- A tight user drawdown limit lowers growth: the frontier shows how much.
- Stop whipsaw: stops never force core sells.

**Gate.** 14 days shadow.

### R5 = V0.15 "Learning engine: regime-labelled journal and an honest loop" (spec item 3)

**Code.**
- `livebot._journal` schema v2 (3.3).
- `trials.py`:
  - global registration, effective N, alpha-wealth;
  - `can_open` enforced;
  - the 2025-12..2026-12 vault relabelled in-sample (opened at least 9 times).
- `seqtest.py`: T5 plus a harm mirror, calibrated by simulation first.
- New `app/ramp.py`, a generic ramp: deviation from V7ns at s in {0, 0.25, 0.5, 1}, with automatic rollback. 10% steps cannot be
  executed at 85 USD.
- `loop.py`: v7ns as the benchmark everywhere, forward-only excess; L1-L3 deleted.
- `evaluate.py`: CPCV/PBO and binding DSR.
- `factory.py`: declared grids only.
- `aisuper.py`: <= 4 cards a month and a novelty check.
- Canaries: 2 null + 1 planted card a month.
- Forward paper cards:
  - S4, funding carry with basis marks;
  - S6, RS1 regime composite, no route to money;
  - the four registered shadows: crash-buy, wide ladder, Binance-gap log, zero-capital quoter.

**Goal.**
- 100% of fills carry mechanism, rule version and regime labels.
- <= 15 tests a month, <= 3 money-relevant.
- 0 null canaries past stage C over 24 months; planted canaries pass at the predicted 20-30% a year.
- Rollbacks within 90 days of a ramp-up < 20%.
- mag_1d coverage stays in its band.

**Test before money.** Re-run the self-loop study's E2 meta-backtest on the new code (null, planted and real worlds).

**Risk.**
- The loop finds nothing on returns (expected). The risk is false hope.
- Mitigation: the page says "no verdict yet is not a pass".

**Gate.** None for money: nothing here moves money without a card and approval.

### R6 = V0.16 "Dashboard: money truth, per-mechanism P&L, approval queue" (spec item 5)

**Code.**
- New `money.html` and its API.
- `attrib.py`: per mechanism and per rule.
- `scorecard.py` replaced by the meta-metrics: tracking, shortfall, stuck lot-hours, breaches, uptime, the honesty ledger.
- One approval queue, with enforcement in the money process (R3).
- The phone summary.
- Merge the 46 pages down to a handful.

**Goal.**
- 100% of real-money rules have an approval record. A property test checks that an unapproved card never reaches an order.
- Displayed = recomputed: 0 mismatches over 30 days.
- Per-mechanism P&L sums to the account's within 0.01 USD a day.

**Test before money.** The property tests; 30 days of the page beside the old pages.

**Risk.** UI scope creep. The page count must go down.

**Gate.** 30 days side by side.

Timeline:

| release | build | gate |
|---|---|---|
| R0 | days | 7 days |
| R1 | 1-2 weeks | 14 days |
| R2 | ~2 weeks | 28 days |
| R3 | 3-4 weeks | 28 days |
| R4 | ~2 weeks | 14 days |
| R5 | 2-3 weeks | |
| R6 | ~2 weeks | 30 days |

That is about 4-6 months of calendar time for the robust base. R4-R6 can overlap with R2-R3's gates, because they touch different files.

---

## 5. Return sources, one at a time, after the base (each needs its own card, cost stress and approval)

| # | source | when | gate before money | value on 85 USD | evidence status |
|---|---|---|---|---|---|
| S1 | Execution at 0% fee: take at 1-2 ticks, short maker window when the spread is wide, no core taker while CEX.IO is >= 5 bp rich vs Binance, frozen-book pause; switch back to maker-first the moment a fill shows a fee (W9) | R1/R4 | replay A/B, then a 1-in-4 live canary for 60 days | +0.5 to +1 USD/yr; gone at 0.25% | supported (research_V0.04: 4 bp vs 27 bp; cross-venue timing) |
| S2 | Core shape by the user's objective (V7ns / v7z / v7q / C8) | R4 | user decision; forward shadow of v7z/v7q already exists | C8: about -1.7 USD/yr for ~16 points less historical MaxDD | near-miss; not provable forward (harm test blind) |
| S3 | V7's short sleeve via CEX.IO Margin, 1x, isolated, margin.py locks | after R3 | the user reads the rollover rate, liquidation level and country eligibility; the margin action names are verified; 60 days of margin.py paper with the real rates; then 1x live with a Stop Limit and I13 | +2.7 to +3.7 USD/yr (2026-like bear year +21.5); +0.9 to +1.8 at 0.25% | not significant (p 0.23); the only CEX.IO route positive at a high rollover |
| S3' | The same short on a perp venue | user venue decision | minimum notional must fit (Binance/Bybit 100 USDT do not fit a ~42 USD short); a new client; `futx` test-network rehearsal first | +7.5 USD/yr (2026: +26.4) | 93% of V7's short; jurisdiction and custody risk |
| S4 | Funding carry, one venue, always on (FA0) | paper in R5; live only with a one-venue spot+perp account >= ~250 USD | 60-90 days of forward paper with real funding and basis; a two-leg invariant set (legs equal within 1%, margin ratio, venue exposure cap); the test network | +1.3 to +5.6 USD/yr at 85 USD (if it could open); ~16-66 USD/yr per 1,000 USD | supported as small and low-risk (this note); compressed in 2026 |
| S5 | Yield on idle USD (manual Earn) | optional, by hand | none in code | +0.1 to +1.1 USD/yr | H2 fails at the verified 0% |
| S6 | Regime composite RS1 | forward paper card only | its own card; no route to money until it passes a forward test at alpha <= 0.0125 | negative vs V7ns in-sample | refuted in-sample, won the bear year |
| S7 | Registered shadows: crash-buy, wide ladder, Binance-gap log, zero-capital MM quoter | running/registered | as registered (alpha 0.0125 each) | cents to a few USD | near-misses |

Order rule: one new source in real money at a time. Each source gets:
- its own loss budget, a typed kill and a W9 fee check;
- a ramp of 25% / 50% / 100% of its own size;
- automatic rollback to V7ns on harm, a breach or stale data.

A source never enters while an R1 invariant on its path breached in the last 14 days.

---

## 6. "At least 8/10 in every area": what 8/10 means, where the bot stands, when it is reachable

| area | 8/10 means (measurable) | today (my reading of the evidence) | reachable |
|---|---|---|---|
| Execution | shortfall <= 3 bp (30-day mean); tracking within 1 lot in >= 99.5% of minutes; 0 refused-for-size orders; BTC and USD reconciled every step | tracking already 99.5-99.7% in replay; size refusals and USD books are open faults (E04-E06, E15) | R0-R2 |
| Capital allocation | stuck capital <= 1 lot-hour a week; no double claim (I4); dormant sleeves flagged and released within 1 h | the 13.12 class can recur through E01-E03; double claim possible (E07) | R0-R1 |
| Reliability / self-repair | plan applied <= 60 s on >= 99.5% of bars; 22/22 faults detected; >= 20/22 repaired; drills monthly | 18/22 detected, 12/22 repaired, bars undecided on 4 GB | R1-R3 |
| Decisions and learning | every change through a registered card; 0 false promotions (canaries); automatic actions only toward V7ns or less risk; demotion within hours | register and pre-registration exist; promotion statistics inconsistent; latent paths to money (F3, F8, F28) | R3-R5 |
| Prediction | calibrated volatility forecast used for risk and order distances; no direction source with weight; regime labels logged and graded | HAR passed (t 5.59) but is display only; failed sources still vote in the "one" route | R4-R5 |
| Profit | rolling 3-year return >= max(BH, the free ensemble R5); MaxDD within the user's objective; attribution "rest" within +-0.5 pts a month | V7ns beats BH (p 0.005), ties R5 on return, loses on drawdown | **not demonstrable within years**; the proxies are measurable monthly |

Honest statements the user should hear:
- **"Better than V7" is not reachable on this account with V7's core.** V7's lead is the short and interest. The best CEX.IO-feasible
  short keeps 34-46% of it. A perp venue gives "equal to V7".
- **"Better than holding" is shown on history**, and **"better than a free trend bot" is not.** Proof would take 11-46 years.
- **Profit at this size is driven by the core, deposits and the absence of faults.** A self-improvement loop has nothing to find in the
  return data. It does have much to find in execution and operations.

---

## 7. What not to build (and why)

- **A grid bot for sideways markets, or regime weights that move money.** H-R1 and H-R2 fail; 0 of 72 ladders survive.
- **Market making.** Adverse selection; the ceiling is 0.53 USD/day for the entire venue.
- **Hyperparameter optimisation without trial counting.** The self-loop study's naive loop cost 4-5%/yr.
- **An LLM that picks trades.** No evidence; Alpha Arena: 4 of 6 models lost.
- **Leverage above 1x.** In the instrument study, 2-3x added liquidations and no return.
- **Drawdown brakes on the core.** -14.5 CAGR points; the `risk.py` block 497k -> 16.7k.
- **More per-bar research inside the money process.**
- **Two-venue funding carry at this account size.** Transfers cost more than the funding: -3.3 to -17.8%/yr in-sample.

---

## 8. Decisions only the user can make (cheapest next step first)

1. **The benchmark:** V7ns for the real account, with V7 as an instrument-dependent secondary. No cost.
2. **The CEX.IO Margin facts:** rollover rate, liquidation level and country eligibility, read on the logged-in fee page. About 2 minutes.
   This decides S3: at <= ~10%/yr rollover the uncapped short becomes the strongest CEX.IO route.
3. **A second venue for perps** (jurisdiction, KYC, custody, minimum notional). Without one, the funding base and V7's full short stay
   paper.
4. **Risk appetite:** the drawdown the user accepts. This picks the core shape in R4: V7ns about -65% historically, C8 about -49%,
   vol-sized R5 about -27 to -33% at 33-44 fewer CAGR points.
5. **Deposits.** About 250 USD makes the carry openable on a one-venue account. The minimum order becomes a smaller share of the
   account, and the ~52 USD "cliff" (where a 25% V7 step falls under the minimum) moves further away.
6. **The harvest in real money** (V0.10 work): keep it small and labelled. Its forward record, not history, should decide.

---

## 9. Risks of this roadmap and its limits

- **Scope.** R3 is a large refactor of a 40k-line system that has shipped a release every few days. The gates (shadow, dual write,
  soak) will feel slow. They are the point: V0.07-V0.09's bugs came from real accumulated state that the synthetic suite never exercised.
- **Opportunity cost.** While the base is built, no new return source trades. On the evidence (section 1.2) this costs a few USD a
  year at most.
- **The two new tests.** The carry model uses Binance funding and premium for "any one venue". It ignores exchange default and
  auto-deleveraging. The regime composite is a daily composition, approximated. Both HOs were non-virgin for the benchmarks.
- **Web facts** (fees, minimum notionals, yields) come from search summaries; most hosts were blocked here. Every venue number must be
  re-read from the venue's own API (`exchangeInfo`, `get_pairs_info`) before code depends on it.
- **No live state was read** (exports were private). Real undecided-bar counts, the loop verdicts and the live harvest state are unknown
  to this note.

## 10. Files

- This note: `research_notes/מחקר תחרותי לפי המטרה/roadmap_robustness_first.md`.
- Scripts: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/roadmap_rf/scripts/`:
  - `fund.py`: the FUND test;
  - `fundlib.py`: a library copy of `fund.py` used by the REG test;
  - `reg.py`: the REG test, with a gated copy of the zero-fee ladder simulator.
- Outputs: `.../roadmap_rf/out/`:
  - FUND: `fund_is.json`, `fund_ho.json`, `FUND_HO_OPENED`;
  - REG: `reg_is.json`, `reg_ho.json`, `reg_ho.log`, `REG_HO_OPENED`.
- Probes: `.../roadmap_rf/data/`: CEX.IO pages `page_futures.html` (404), `page_margin.html`.

---

## Appendix A. PRE-REGISTRATION (written 2026-12-16 02:30 UTC, before any run of the two tests below)

### A.0 Why two new tests
The user's upgrade spec makes funding-rate arbitrage (spot long + perpetual short) the BASE of the bot and asks for a regime detector that
switches between a grid (sideways) and trend rules (trending). The evidence folder has no direct measurement of either at this account's
size: `gap_instruments_short_yield.md` measured V7's directional short, not a delta-neutral carry; `zero_fee_edge.md` measured ungated
ladders; `competitive_landscape.md` measured trend rules; nobody measured a regime-gated grid or a regime-switching composite. These two
tests fill exactly those holes, so the roadmap can say what the evidence supports.

### A.1 Data (all read-only; nothing new downloaded except what is named)
- Binance USD-M BTCUSDT funding events (data.binance.vision monthly `fundingRate` zips, already downloaded by the cross-venue study:
  `goal_research/cross_venue/data/dl_funding/`), 2020-01-01..2026-11-30. Daily funding = the sum of that UTC day's events (3 a day).
- Binance BTCUSDT premium index daily klines (`cross_venue/data/dl_premium/`), daily close = basis proxy of the perpetual against its index.
- Bitstamp BTC/USD 1-minute bars (`data/hist/btc.sqlite` through the cache `zero_fee_edge/m1.npz`), daily closes from
  `competitive/out/daily_px.pkl`.
- V7ns at the real-85 setting: `core_risk_shape/out/eq_all.pkl` (EQ real85 cex0/cex10/cex25 'C0'; target series TGT 'C0').

### A.2 Periods
- FUND: in-sample (IS) 2020-01-01..2025-12-08; held-out (HO) 2025-12-09..2026-11-30 (funding data end). HO opened once (flag file).
- REG: IS 2017-01-01..2025-12-08 (detector warm-up from 2014); HO 2025-12-09..2026-12-08, opened once (flag file).
- Disclosure: the HO year has been opened many times for V7ns, BH, the trend rules R1-R5 and the ungated ladders. It is fresh only for
  the funding-carry rules, the gated ladders and the two composites.

### A.3 Test FUND: delta-neutral funding carry
Mechanics (daily):
- Capital C. Perp leverage L = 1: spot notional N = C/2, perp margin C/2, short notional = spot notional. With L = 1 and a rebalance
  rule there is no liquidation in the data.
- Daily P&L = (short notional) x (that day's summed funding; positive funding is received by the short) - (short notional) x
  (change of the premium-index close that day) (mark-to-market of the basis). Entry and exit each cost N x (c_spot + c_perp).
- Rebalance when the price has moved >= 20% since the last rebalance: both legs are reset to half of the current account value;
  turnover on each leg = |change of notional|, cost (c_spot + c_perp) x turnover, plus a transfer fee F per rebalance.
- Venue setups: V1 = one venue for both legs, internal transfers free (F = 0); V2 = spot on CEX.IO, perp elsewhere, every rebalance needs
  one stablecoin transfer, F = 1 USD.
- Cost levels per side (each plus a 2 bp half-spread per leg): R (realistic) = spot 0.10% + perp 0.05% (regular-tier taker rates of a
  large perp venue, Binance's published schedule; V2: spot 0% at CEX.IO + perp 0.05%); Z = 0% on both legs (optimistic bound: no perp
  venue is known to charge 0%); S10 = 0.10% both legs; S25 = 0.25% both legs. Cost levels are reported, never selected.
- Rules (closed list):
  - FA0 always on (enter on the first day of the period, hold, rebalance as above);
  - FA1 the repository's own `app/carry.py` rule with its defaults: enter when the trailing 21-day mean funding, annualised, is above 10%;
    exit when it is below 2%; the signal uses only funding paid up to yesterday;
  - FA2 sign rule: in when the trailing 7-day mean funding is above 0, out when it is 0 or below (yesterday's information).
- Metrics: CAGR on account capital, USD a year on 85 USD, Sharpe of daily net returns (x sqrt(365)), MaxDD, Newey-West t (lag 7) of the
  daily net return, share of days in position, entries, rebalances, worst basis day.
- **H-F1**: for each of FA0-FA2 at V1/R, IS net CAGR >= 4%/yr (the secondary-source stablecoin Earn rate at CEX.IO, a free alternative)
  AND Newey-West t >= 2.0; Holm across the 3 rules at alpha 0.05 (one-sided t test; the CAGR condition is a point condition).
  "Worth making the BASE of the bot" = passes H-F1 AND HO net return > 0 AND IS MaxDD no worse than -5%.
- Feasibility gate (descriptive, from web sources): can an 85 USD account place the perp leg at all (minimum notional)?
- Expectation written now: median funding was about 8.1%/yr (cross-venue study), so FA0 gross on capital is about 4%/yr at L = 1;
  net about 3-4%; t high (low variance) but CAGR near the 4% bar; about 3 USD/yr on 85 USD; HO lower (2025-26 funding compressed);
  V2 transfer fees large at this size. Prior that any rule passes H-F1: about 35%.

### A.4 Test REG: regime detector, gated grid, regime-switching composite
- Detector (causal; daily closes through day d-1 decide day d):
  ER30 = |C(d-1) - C(d-31)| / sum over k = d-30..d-1 of |C(k) - C(k-1)| (Kaufman efficiency ratio); e* = median of ER30 over the 365
  days before d. TREND_UP: ER30 >= e* and C(d-1) > SMA200(d-1). TREND_DOWN: ER30 >= e* and C(d-1) <= SMA200(d-1). SIDEWAYS: ER30 < e*.
  Nothing in the detector is fitted.
- Mechanisms (each on its own full capital):
  - TR = trend long/flat: 100% BTC when C(d-1) > SMA200(d-1), else cash, traded at the daily close (the competitive study's R1);
  - LAD(g) = the zero-fee study's ladder simulator logic (`sim_ladder`), EMA-1440 anchor, K = 3 lots (a lot of ~28 USD is placeable on
    85 USD), no time stop, g in {1%, 2%}, Bitstamp minutes with a 2 bp half-spread and 1 bp trade-through, ungated;
  - LADg(g) = the same ladder, new lots only on SIDEWAYS days (open lots keep their take-profit, no stop);
  - V7ns = the stored series (benchmark), BH = buy and hold.
- D-R1 (descriptive): mean daily return (bp) and Sharpe of TR, LAD(g), V7ns and BH by regime, IS.
- **H-R1**: daily return of LADg(g) minus LAD(g) > 0, Newey-West t >= 2.0, Holm over the 2 values of g at alpha 0.05, IS at Z. HO sign
  reported.
- Composites (daily composition; switching cost = |change of BTC exposure| x (fee + 2 bp)):
  - RS1 (spot only): TREND_UP -> TR; SIDEWAYS -> LADg(2%); TREND_DOWN -> cash;
  - RS1c (needs a perp venue): as RS1, but TREND_DOWN -> the funding carry FA0 at V1/R costs (days before 2020: cash).
- **H-R2**: RS1 beats V7ns on Sharpe (paired stationary block bootstrap, 5,000 draws, mean block 20 days, one-sided p < 0.05) AND RS1
  MaxDD no worse than V7ns's by more than 2 points, IS at Z. RS1c descriptive only.
- Costs Z (0% + 2 bp), S10, S25 per side for every variant.
- Expectation written now: TR earns in TREND_UP, the ladder loses in TREND_DOWN; gating helps the ladder in bear stretches but cuts its
  activity; H-R1 passes weakly at best (prior 30%); H-R2 fails (prior 15%): V7ns already holds the trend.

### A.5 Counting and honesty rules
- New variants: FUND 3 rules x 2 venue setups = 6; REG LAD x 2, LADg x 2, TR x 1, RS1, RS1c = 7. Total **13**. Cost levels are not
  selections. Any variant added after a result is marked post-hoc and counted.
- Each HO is opened once, after the IS numbers of its test are written into the RESULTS section below this appendix's run log.
- Failures are reported as clearly as passes.

### A.6 Amendment 1 (written 2026-12-16 about 02:31 UTC, before any run of either test; clock time corrected, see B.5)
Reading `app/carry.py` again before coding: its `window=21` counts funding PERIODS (8 hours each), i.e. a 7-day trailing mean, not 21
days (`ann = r.rolling(window).mean() * per_year`). A.3 says FA1 is "the repository's own rule with its defaults", so FA1 follows the
code: trailing 21 funding periods (7 days), annualised, enter >= 10%, exit <= 2%, decided on funding already paid. Nothing else changes.

---

## Appendix B. RESULTS (appended after the runs; Appendix A above is unchanged except the dated amendment A.6)

### B.1 FUND in-sample (2020-01-01..2025-12-08, 85 USD, written before the FUND held-out year was opened; `fund_is.json` 02:32:26 UTC)
Run log: `roadmap_rf/out/fund_is.json` (`scripts/fund.py is`).
Implementation fix after the first IS run (disclosed; no rule, threshold or cost changed): FA0 entered on 2020-01-01, the premium series
starts that day, so the first day's basis change was NaN and FA0's whole path became NaN; the basis change of a day with no premium on the
day before is now 0. FA1/FA2 were unaffected (they enter later). The Holm table of the first run was invalid for the same reason.

Binance BTCUSDT funding over the IS: mean 12.9%/yr, median 9.5%/yr, negative on 10.8% of days; by year 2020 17.2%, 2021 30.6%,
2022 4.2%, 2023 7.9%, 2024 11.9%, 2025 5.1% (annualised means).

| rule | setup | cost | CAGR % | USD/yr on 85 | Sharpe | MaxDD % | NW t | days in | entries | rebalances | 2022 % | 2025 % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FA0 always on | V1 one venue | R (spot 0.10% + perp 0.05%) | **6.62** | 6.63 | 8.91 | -0.86 | 10.56 | 100% | 1 | 45 | 1.98 | 2.37 |
| FA0 | V1 | Z / S10 / S25 | 6.77 / 6.57 / 6.27 | 6.81 / 6.57 / 6.22 | | -0.80 / -0.89 / -1.03 | 10.75 / 10.49 / 10.04 | | | | | |
| FA1 carry.py (10% in / 2% out, 7-day) | V1 | R | 5.47 | 5.33 | 7.46 | -0.37 | 8.44 | 58% | 15 | 25 | -0.08 | 1.17 |
| FA1 | V1 | Z / S10 / S25 | 5.95 / 5.31 / 4.37 | | | | | | | | | |
| FA2 sign of 7-day funding | V1 | R | 5.95 | 5.86 | 7.64 | -0.71 | 9.07 | 92% | 25 | 33 | 0.25 | 2.13 |
| FA2 | V1 | Z / S10 / S25 | 6.70 / 5.70 / 4.20 | | | | | | | | | |
| FA0 | V2 two venues, 1 USD per transfer | R | **-3.34** | -2.61 | -0.93 | -19.4 | -2.35 | | | 45 | | |
| FA1 / FA2 | V2 | R | -7.46 / -17.81 | -5.28 / -9.84 | | -37.7 / -69.2 | | | | | | |

H-F1 (V1/R, Holm over 3, plus CAGR >= 4% and MaxDD >= -5%): **all three pass in-sample** (one-sided p < 1e-6 for each; CAGR 5.5-6.6%;
MaxDD under 1%). Gating (FA1, FA2) does not beat always-on: it skips mostly days with small positive funding and pays entry costs.
Two venues with a 1 USD transfer per rebalance lose money at 85 USD at every cost level: the transfers (about 45-60 of them) cost more
than the funding earned on ~42 USD.

### B.2 FUND held-out year (2025-12-09..2026-11-30, fresh 85 USD; opened once 2026-12-16 02:32:44 UTC, flag `out/FUND_HO_OPENED`)
Funding over the HO: mean 3.5%/yr, median 4.3%/yr, negative on 19.9% of days (the 2026 compression the web sources describe).

| rule | setup | cost | return % | USD on 85 | Sharpe | MaxDD % | NW t | days in |
|---|---|---|---|---|---|---|---|---|
| FA0 always on | V1 | R | **+1.56** | **+1.33** | 6.94 | -0.27 | 4.96 | 100% |
| FA0 | V1 | Z / S10 / S25 | +1.74 / +1.50 / +1.15 | +1.48 / +1.28 / +0.98 | | -0.23 / -0.28 / -0.36 | | |
| FA1 carry.py | V1 | R | +0.04 | +0.03 | 0.36 | -0.11 | 0.42 | 7% |
| FA2 sign | V1 | R | +0.58 | +0.49 | 1.48 | -1.02 | 1.10 | 78% |
| FA2 | V1 | S25 | -1.93 | -1.64 | | -3.20 | | |
| FA0 / FA1 / FA2 | V2 two venues | R | -5.61 / -2.30 / -19.32 | -4.78 / -1.96 / -16.46 | | -5.6 / -2.3 / -19.0 | | |

**Verdict on FUND, as registered:** FA0, FA1 and FA2 pass H-F1 in-sample, and FA0 (always on, one venue) also meets the "base" conditions
(HO return > 0, MaxDD > -5%). FA1 and FA2 are barely positive on the HO and FA2 turns negative at 0.25%. So the carry is *real and
low-risk* as modelled, but *small*: 6.6%/yr on the account in 2020-2025 (a funding-rich period: 2021 alone was +16.5%) and 1.6%/yr in
the 2026 year, i.e. **+1.3 to +6.6 USD a year on 85 USD**. With two venues and a 1 USD transfer per rebalance it loses money at this
size. And a feasibility gate the model cannot see: the perp leg on 85 USD is ~42 USD of notional, under the 100 USDT minimum notional
that Binance has set for BTCUSDT perpetuals since 2023-11 (and Bybit's help-center example), so on those venues the base cannot be
opened at all until the account is about 200 USD (100 spot + 100 margin at 1x). See section 3, item 1.

### B.3 REG in-sample (2017-01-01..2025-12-08; written before the REG held-out year was opened; `reg_is.json` 02:34:19 UTC)
Run log `roadmap_rf/out/reg_is.json` (`scripts/reg.py is`). One fix before any REG number was seen: RS1c asked the carry for days
before 2020 (no funding data); it now starts the carry series on 2020-01-01, as A.4 says ("days before 2020: cash").

Regime shares (detector of A.4): SIDEWAYS 51.7% of days, TREND_UP 30.8%, TREND_DOWN 17.6%.

D-R1, mean daily return in bp (Sharpe) by the regime known at the start of the day, cost Z:

| mechanism | TREND_UP (1,004 d) | SIDEWAYS (1,686 d) | TREND_DOWN (574 d) |
|---|---|---|---|
| BH | 37.5 (1.97) | 11.9 (0.65) | **17.4 (0.79)** |
| V7ns | 37.6 (2.17) | 11.8 (0.90) | 22.3 (1.39) |
| TR trend long/flat | 37.5 (1.97) | 10.7 (0.71) | -0.1 (flat by construction) |
| LAD 1% ungated | 7.1 (1.34) | 4.3 (0.70) | 2.2 (0.57) |
| LAD 2% ungated | 6.8 (1.58) | 4.9 (0.93) | 2.1 (0.51) |
| LADg 1% (new lots only sideways) | 4.9 (1.04) | 3.8 (0.52) | 3.7 (0.58) |
| LADg 2% | 2.9 (0.76) | 4.8 (0.85) | 3.0 (0.47) |

Whole IS (Z / S10 / S25):

| | CAGR % | Sharpe | MaxDD % | exposure |
|---|---|---|---|---|
| V7ns | 88.7 / 82.6 / 83.1 | 1.43 / 1.38 / 1.41 | -65.5 / -65.9 / -58.8 | |
| BH | 66.2 | 1.08 | -83.4 | 1.00 |
| TR | 59.9 / 58.7 / 56.9 | 1.12 / 1.11 / 1.09 | -67.3 | 0.62 |
| LAD 1% | 16.7 / 14.4 / 10.0 | 0.86 / 0.71 / 0.48 | -31.7 / -36.3 / -46.1 | 0.20 |
| LADg 1% | 13.0 / 11.2 / 7.8 | 0.64 / 0.54 / 0.40 | -42.5 / -47.0 / -55.8 | 0.25 |
| LAD 2% | 18.1 / 17.0 / 15.1 | 1.04 / 0.95 / 0.80 | -24.7 / -25.8 / -29.6 | 0.16 |
| LADg 2% | 13.1 / 12.2 / 10.7 | 0.74 / 0.67 / 0.57 | -33.6 / -35.9 / -39.9 | 0.20 |
| RS1 (UP trend, SIDEWAYS gated ladder, DOWN cash) | 52.2 / 46.5 / 37.9 | 1.22 / 1.13 / 0.97 | -59.1 / -62.2 / -66.8 | 0.42 |
| RS1c (DOWN -> carry) | 50.7 / 44.9 / 36.5 | 1.20 / 1.10 / 0.95 | -61.1 / -64.1 / -68.4 | 0.42 |

- **H-R1 FAILS.** Gating the grid to sideways days LOWERS its return: -2.5%/yr (g 1%, NW t -0.54) and -4.0%/yr (g 2%, t -0.98) at Z;
  the same sign at S10 and S25. The ladder earns most per day in TREND_UP, not in SIDEWAYS (it is a long-biased dip buyer: its lots
  are sold on the way up). Gating also made the drawdowns DEEPER (-42.5% vs -31.7%): the gated ladder's lots bought late in a sideways
  stretch are the ones carried into the next fall.
- **H-R2 FAILS.** RS1 vs V7ns: dSharpe -0.21 [90% -0.59, +0.14], p 0.82; CAGR -36 points a year; MaxDD 6.4 points shallower at Z but
  8 points deeper at S25. The carry version (RS1c) is slightly worse than RS1 (switching costs; funding is lowest in down-trends).
- **The detector itself carries no direction information:** BTC's mean return on TREND_DOWN days (17 bp/day) is above its SIDEWAYS
  mean (12 bp/day). This repeats every earlier direction test of the repository. A "regime detector that decides which mechanism is
  active" has, in this test, nothing to decide on.

### B.4 REG held-out year (2025-12-09..2026-12-08, opened once 2026-12-16 02:34:55 UTC, flag `out/REG_HO_OPENED`; non-virgin for V7ns, BH, TR)
Regime shares: SIDEWAYS 44.4%, TREND_DOWN 38.9%, TREND_UP 16.7%. BTC -47.8%.

| | return % Z / S10 / S25 | Sharpe Z | MaxDD % Z |
|---|---|---|---|
| BH | -47.8 | -1.12 | -55.6 |
| V7ns | -3.3 / +1.3 / -4.2 | 0.08 | -29.9 |
| TR | +3.0 / +2.8 / +2.5 | 0.25 | -17.6 |
| LAD 1% / LADg 1% | -41.6 / -35.2 (Z) | -1.02 / -0.84 | -48.2 / -44.6 |
| LAD 2% / LADg 2% | -25.9 / -21.9 (Z) | -0.83 / -0.82 | -34.7 / -29.6 |
| **RS1** | **+17.6 / +13.8 / +8.2** | 0.88 | **-15.0** |
| RS1c | +14.7 / +11.0 / +5.6 | 0.76 | -15.0 |

- In this bear year the detector's TREND_DOWN days WERE down days (BTC -54 bp/day on them), unlike the IS (+17 bp/day). The composite
  RS1 stayed in cash on them and beat V7ns by +20.9 points with half the drawdown (dSharpe +0.80, bootstrap p 0.11, not significant).
- Gating the grid helped in the HO (+9.4%/yr for g 1%, t 1.34; +3.9%/yr for g 2%, t 0.50): the opposite sign to the IS. Unstable.
- As registered, **H-R1 and H-R2 fail** (both are in-sample gates). A good bear year after a failed in-sample gate is not evidence; the
  same pattern (a defensive shape wins the bear half and loses the bull half) is what made the core-shape family's PBO 0.66-0.78 in
  `gap_core_risk_shape_gate.md`. RS1 is worth a forward paper card with no route to money (section 5, S6), nothing more.

### B.5 Variant count and honesty notes
- Clock times: the times first typed into A.6 and the B headings were estimates and were wrong (later than the real ones); they were
  replaced by the file times of the outputs. The order was always: pre-registration -> amendment -> IS run -> IS results written here ->
  HO run (each IS section was appended in the same shell command that then opened its HO).
- Registered variants: 13 (FUND 6, REG 7), each run once on IS and once on HO, at 3-4 cost levels (not selections). No variant was
  added after a result. Two implementation fixes, both disclosed above (FUND first-day NaN; RS1c pre-2020 start), neither changed a rule,
  threshold or cost. One pre-run amendment (A.6: carry.py's window is 21 funding periods = 7 days).
- My written expectations that were wrong: (a) FUND passed H-F1 more clearly than my 35% prior (the variance of a hedged carry is tiny,
  so t is large even when the return is small: significance is not the issue, size is); (b) the ladder earns most in TREND_UP, not in
  SIDEWAYS, so "grid for sideways markets" is backwards for a long-only dip-buying grid on BTC.
- Limits: the carry model uses Binance funding and its premium index for any "one venue" (another venue's funding differs); it ignores
  exchange default (FTX-type), auto-deleveraging and funding-rate caps; rebalancing at a +-20% move is assumed instant at the close. The
  REG composite is a daily composition of separately simulated mechanisms (switching charged on the change of exposure); the ladder is
  simulated on Bitstamp minutes (CEX.IO fills about a tenth fewer, `zero_fee_edge.md`). The HO year was opened at least seven times
  before in the repository's history for other questions.
