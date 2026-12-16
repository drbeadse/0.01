# Gap study: can the ~85 USD CEX.IO account hold V7's short sleeve and earn yield on idle USD, and what is each worth after real costs?

Study notes. Scripts, raw data and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/instruments/` (`scripts/`, `data/`, `out/`).
Written 2026-12-15 (UTC). Part A and the pre-registration (section 2) were written before any Part B number was computed; results (section 3 on) were appended afterwards.

**Bottom line (details in section 0, the Hebrew summary, and sections 4-5):** CEX.IO Margin can short BTC at 1x, but the rollover rate is unverified. On 85 USD, the bot's locked margin short (S3) recovers 34-46 % of V7's lead over V7ns (+2.7 to +3.7 USD/yr; +21.5 USD in the 2026 bear year). It is not significant (H1 fails), and yield on idle USD is worth 0.1-1.1 USD/yr by hand (H2 fails at the verified 0 %). "Better than V7" is not reachable on this account. Restate the benchmark as V7ns; frozen V7 stays a secondary that needs a perp venue (user decision).

---

## 1. Part A: venue facts (no API keys, no orders)

### 1.1 What the bot's own code knows (repo read, nothing changed)

- `app/cexapi.py`: `MARGIN = https://trade.cex.io/api/margin/rest`, `MARGIN_PUBLIC = https://trade.cex.io/api/margin/rest-public`. `CexMargin` (7.6) implements one read action, `getPositions`; the docstring says every action that would open or change a position "is refused until the action names are verified on the user's account". `LegacyMargin` (`cex.io/api` `open_position`/`close_position`/`open_positions`) is marked EXPERIMENTAL, "never tested against the live exchange".
- `app/margin.py` (7.8, 9.9.3): three stages read / paper / live. Defaults `DEF`: `leverage=1`, `short_share=.5` (of the margin account's own equity, `amt = w*eq/px`), `rollover_day_pct=.12` (0.12 %/day = 43.8 %/yr), `fee=.0025`, `maintenance_pct=10`, `min_liq_distance_pct=50`, `max_loss_day_pct=3`, `max_loss_total_pct=15`. The open/close action names are empty and must be filled in by hand; live is frozen by `FROZEN_LIVE` (V0.06 `freeze.margin_live`). The loss caps are measured on the margin account (deposit + realized + open P&L): day start equity reset each UTC day, total measured from the equity when live first started (`start_equity` is never reset; `resume()` only clears `halted`). A cap hit closes the short and halts margin until a manual resume.
- `liq_distance()` at 1x with 10 % maintenance = 90 % (rough: 1/lev - mm).
- `app/carry.py`: paper cash-and-carry backtest (spot long + perp short), 0.15 %/side, "basis moves, liquidation and exchange risk are NOT modeled".
- `tests/test_v993_margin.py`, `test_v993_margin_c7.py`: test the live path against a fake margin API (`FakeM`); nothing about real rates or real action names.
- `research_8.2/PREREG.md` (2026-11-14) used "CEX.IO public figures, not checked against the user's tier: 0.1 % to open, 0.1 % to close, rollover 0.005 % per hour (0.12 % per day)"; its R6 (V7's short window as a 1x margin short, 0.25 % spot fees) had a higher final value than spot V7 from 2022 but FAILED the drawdown gate (-34.6 % vs -30.6 %). `livebot.py`/`engine.py` also carry `broker_rollover_day_pct=.06`.

### 1.2 Probes of CEX.IO (2026-12-15, unauthenticated, read-only)

| Probe | Result |
|---|---|
| `https://trade.cex.io/docs/` (Spot Trading API reference, "Last updated: 2026-10-26") | 24 actions, all spot (`get_*`, `do_*`). No margin, borrow, rollover, liquidation, Earn or staking endpoint. Section "Leverage and debts": **"Currently, CEX.IO Spot Trading does not provide leverage trading, loans, etc."** (saved as `data/cexdocs_now.html`) |
| POST `{}` to 30 candidate public actions on `https://trade.cex.io/api/margin/rest-public/<action>` (spot-style `get_pairs_info`, `get_server_time`, `get_ticker`, `get_order_book`, `get_candles`, ..., camelCase `getPairsInfo`, `getRollover`, `getLeverage`, `getMarginRates`, ...) | every one `{"status":"error","data":{"reason":"Action Not Found","code":404}}` (a live service answers, but exposes no public action under any guessed name). Same 30 names on `spot/rest-public`: the documented ones answer (control). `data/probe_margin.txt` |
| `https://trade.cex.io/terminal/margin/mw/rest[-public]`, `terminal/mw/rest-public` (endpoints found in the margin web app's JS) with 8 candidate actions | all "Action Not Found". `data/probe_terminal_mw.txt` |
| `https://trade.cex.io/margin` (margin web terminal, server-rendered state, logged out) | **live product**. Pairs `BTC-USD` and `BTC-USDT`: `tradingModes {}` (not long-only, i.e. shorts allowed; 104 other pairs are `longOnly`), `maxLeverage 20`, UI leverages 1/3/5/10/20 (default 20), `minOrderAmountCcy1 0.00026` BTC, `minOrderAmountCcy2 10` USD, price type `INDEX_PRICE`, margin modes isolated (default) and cross, collateral ("base") currencies **BTC, ETH, USDT only (not USD)**. Fee items: Open Fee, Close Fee, **Rollover Fee "charged due to passing through a rollover period"** (cron-scheduled), Liquidation Fee, Settlement Fee; a fee discount and a Trading Fee Balance. Texts: "Country restrictions apply. This product may not be available in your region", "Short positions are currently unavailable", "Opening new {pair} positions is disabled". Banner: "$10,000 Christmas Margin Trading Tournament is LIVE" (Dec 2026). The rollover RATE, the liquidation margin level and the fee schedule are not in the logged-out page (the fee page `/margin/settings/fees` needs a login). `data/trade_margin_page.html`, `data/margin_trading_conditions.json` |
| Spot and margin terminals' currency profile (477 currencies) | `stakingSupported: false` for every currency, USD, USDT and USDC included: idle cash inside CEX.IO Spot Trading earns nothing. The site menu links "Earn" to `earn.cex.io`: "Get monthly rewards for simply holding stake-able coins". |
| Spot order books now | BTC-USD half-spread 2.1 bp, BTC-USDT 2.3 bp, **USDT-USD 3.1 bp (USDT at 0.9986/0.9992)**, USDC-USD 1.0 bp. `data/spreads_now.txt` |
| `cex.io`, `support.cex.io`, `earn.cex.io` review sites | blocked in this session (proxy 403): everything below from them is a search-engine summary only |

### 1.3 Fact table

V = verified here by a probe or page read; S = secondary (third-party, or a search-engine summary of a page this session cannot open); U = unknown.

| # | Fact | Status | Source |
|---|---|---|---|
| A1 | CEX.IO Spot Trading (where the bot's API keys live) gives no leverage, loans or interest | V | trade.cex.io/docs/ "Leverage and debts"; `stakingSupported:false` on all 477 currencies |
| A2 | A separate CEX.IO Margin product exists and is live in Dec 2026 | V | https://trade.cex.io/margin (server-rendered state; tournament banner) |
| A3 | BTC-USD and BTC-USDT can be SHORTED on it (not long-only), max leverage 20, leverage 1 selectable | V | same page, `pairConfigs` |
| A4 | Minimum position 0.00026 BTC and 10 USD (same as spot) | V | same page |
| A5 | Collateral currencies are BTC, ETH, USDT; USD is not a margin collateral, so USD must be converted (USDT-USD 3.1 bp half-spread now, USDT at a ~10 bp discount to USD) and moved to a margin sub-account | V (list) / V (spread, one snapshot) | same page; spot order book |
| A6 | The margin API has no documented public actions; 38 guessed names answer "Action Not Found"; the only action name the bot knows is `getPositions` (private) | V | probes above; `app/cexapi.py` |
| A7 | Rollover (borrow) rate on a BTC short | U (no rate visible logged out). S candidates: "0.005 %/hour (0.12 %/day)" (repo's research_8.2 "public figures"); "hourly rollover fees (HPR)", 0.1 % open, 0.1 % close, 1 % liquidation (Revain listing, text dated Oct 2026, via search summary); 0.06 %/day charged every 4 h (CEX.IO Broker CFD product, older reviews); 0.01 %/day and 0.1 % per 4 h (older reviews) | https://revain.org/exchanges/cexio/ , https://www.cryptowisser.com/index.php/exchange/cex-io-broker/ , https://support.cexbro.com/en/articles/3696030-rollover-rate , https://coincodecap.com/cex-io-review , https://cryptounit.com/websites/cex-io/ (all search-summary only) |
| A8 | Open/close trading fee on margin | S: 0.1 % per side (Revain, search summary). The measured 0 % spot fee is NOT known to apply to margin | as above |
| A9 | Liquidation rule | Formula V (margin level = equity / used margin, used margin = borrowed x rate / leverage + est. close fee, from the page's tooltips); the liquidation LEVEL is U. S: margin calls 75 %/50 %, liquidation at 25 % margin level (50 % for 50-100x) per a third-party review | https://revieweek.com/review/cex-io/margin-trading-cex/ , https://university.cex.io/what-are-margin-level-and-margin-call-level/ (search summaries) |
| A10 | Jurisdictions | V: "Country restrictions apply" and per-pair "not available in your region" logic exist. S: margin not for US residents; not for UK and Spain (Revain); EU MiCA transition ended 1 July 2026, a reviewer reports a MiCA service notice on CEX.IO's homepage. U: whether the user's country is eligible | https://www.cssf.lu/en/2026/07/mica-transition-period-for-virtual-asset-service-providers-ended-on-1-july-2026/ , https://earnpark.com/en/posts/cex-io-review-2026-rates-fees-safety-and-the-service-notice/ (search summaries) |
| A11 | Yield on idle USD | V: none inside Spot Trading (A1); the documented API has no Earn/savings endpoint, so any yield would be manual. S: earn.cex.io flexible USDT/USDC 4 % APY with daily rewards (several 2026 reviews; an older copy of the page said 3 %), locked up to 12 % (contested), BTC 0.25 %; not available in the US; USD itself is not listed (stablecoins only) | https://earn.cex.io/savings , https://earnpark.com/en/posts/cex-io-review-2026-rates-fees-safety-and-the-service-notice/ , https://www.coininterestrate.com/platforms/cex-io/ (search summaries) |
| A12 | V7's model assumptions (perp, receives Binance funding, 0.10 %/side, no basis, no margin call, no liquidation) | V | `frozen/reverse_bot_v7.py` docstring and engine |

Consequence for Part B: no borrow rate and no yield rate is verified, so both are run on the pre-registered grids below, and the decision rests on break-even numbers rather than on one rate.

---

## 2. PRE-REGISTRATION (written before any Part B result)

### 2.1 Engine and neutrality
- Base: the frozen V7 (`frozen/reverse_bot_v7.py`) through `vol_core/lib.py` inputs (`I.pkl`, `F.pkl`, `trips.pkl`, `funding_binance.csv`, frozen `rf_daily.csv`). `check_neutral.py` re-run first (done 2026-12-15: max |diff| 0.0 and identical ledgers for V7 and V7ns at `cex0` and `cex`).
- A new source transformation of the frozen `engine`/`simulate` (`scripts/ilib.py`) adds, behind parameters that default to "off": a per-day borrow charge on the short, a funding on/off switch, a basis term from the Binance BTCUSDT premium index (1d klines, `cross_venue/data/dl_premium`), the short's per-side cost, a collateral reservation (the short's collateral is not available to the core or the range bid), a per-episode USD->USDT conversion cost, intraday stops on 5-minute highs (margin.py daily and total loss caps), a liquidation rule, a minimum short size, and P&L accumulators. **Gate:** with neutral settings it must reproduce frozen V7, V7n (no interest) and V7ns exactly (max |diff| of daily value 0, identical ledgers); otherwise the study stops.

### 2.2 Account, periods, costs
- Capital: **85 USD** at the start of each run (the real account). IS run starts 2018-01-01; the HO run starts fresh with 85 USD on 2025-12-09.
- IS: 2018-01-01..2025-12-08; sub-periods 2018-01-01..2021-12-31 and 2022-01-01..2025-12-08; sensitivity windows 2018-01-01..2019-12-31 (no funding or premium data: perp funding and basis are 0 there, as in V7) and 2020-01-01..2025-12-08.
- HO: 2025-12-09..2026-12-08, opened once, labelled **non-virgin** (V7/V7ns there were already opened at least 9 times). Also reported: how many short days of that year ran after 2026-05-24 (on-chain data end, reduced-mode core target). Funding data end 2026-11-30 (the last 8 HO days book 0 funding, as V7 does).
- Cost levels c (per side, applied to the core AND the short): 0 % (measured), 0.10 %, 0.25 %, each + 2 bp half-spread (`cex0`, `cex10`, `cex25`). The short's per-side cost is c + 2 bp. S0 (frozen V7) keeps its own frozen 0.10 % perp cost at every core cost level.
- Benchmark: V7ns (frozen V7 with `no_rf=True, short=0`) at the same cost level and capital.

### 2.3 Variants (fixed now; every one counted)
- **S0**: frozen V7 (perp short worth 50 % of the portfolio when the core target <= 25 %, 0.10 %/side, Binance funding received, interest on idle cash at the frozen rf minus 1 %). Decomposition control **V7n** = S0 without interest.
- **S1** (perp at another venue): V7's rule and size; per-side cost c + 2 bp; Binance funding received or paid; basis: entry at spot x (1 + premium at the day's open), exit likewise, marked daily at the day's closing premium; no collateral reservation (as V7 models it); no interest. 3 cost levels = 3 variants.
- **S2(b)** (CEX.IO margin short, borrowed BTC): no funding; borrow b per year on the short's current notional, charged daily (each UTC day the short is held at a day start); b in {5, 10, 20, 43.8} %/yr, where 43.8 %/yr = 0.12 %/day is the repo's CEX.IO "public figure" and margin.py's default (A7). Collateral at 1x = the short's notional, reserved from the account's USD (not usable by the core or the range bid while the short is open). Conversion USD->USDT and back per episode: 3.1 bp + c on each leg, on the collateral. Short per side c + 2 bp. No basis (margin trades on CEX.IO's own index price; Bitstamp is the price proxy). 4 rates x 3 costs = 12 variants.
- **S3(b, m)**: S2 plus
  - liquidation of the isolated 1x position when price >= entry x (1 + 1/L)/(1 + m), L = 1, maintenance m in {10 %, 20 %} (A9 unknown), forced close at that UTC day's high plus a 1 % liquidation fee on notional (A7, secondary);
  - margin.py's locks mapped to V7's size: the margin pot = the collateral (= 50 % of the portfolio at 1x, i.e. margin.py `short_share` 1.0 of a pot worth half the account); daily cap: close when the pot's equity falls 3 % below its value at the UTC day start; total cap: close when it falls 15 % below its value at the episode start (the per-episode reset assumes the user resumes and re-funds the pot before each new V7 episode; the code itself never resets `start_equity`, a stricter case reported descriptively); after a cap or liquidation the short stays off until V7's next episode; stop fills at max(trigger, previous 5-minute close) x (1 + 2 bp) plus c; leverage 1; liquidation distance >= 50 % (at 1x: 81.8 % for m = 10 %, 66.7 % for m = 20 %, so the lock holds);
  - minimum: no short if the size is below 0.00026 BTC or 10 USD.
  4 rates x 2 m x 3 costs = 24 variants.
- **I(y)** (yield on idle USD): V7ns plus interest at y x 0.9 per year (a 10 % counterparty haircut on the yield) on the cash V7ns actually holds, accrued daily like V7's interest; y in {0 % = the verified state of the trading account (A1/A11), 2 %, 4 % = the secondary earn.cex.io flexible stablecoin rate}. USD->USDC conversion (1.0 bp half-spread, + c) on cash moved in and out is charged as a descriptive deduction (turnover x 2 x (1 bp + c)). 3 rates x 3 costs = 9 variants.
- Registered total: 3 + 12 + 24 + 9 = **48 variants**. Descriptive runs (counted, never selected): decomposition steps S1r (S1 with collateral reservation) and S3a (S2 + liquidation + minimum, no caps), S3 with the literal never-reset total cap, margin.py's literal default sizing (short 50 % of a pot worth half the account), S3 at leverage 2 and 3 (liquidation only), the break-even search over b, and S3 + I combinations.

### 2.4 Hypotheses and tests
- **H1**: S3 at the primary rate (b = 43.8 %/yr, the only CEX.IO-specific figure family; both m) beats V7ns on Sharpe on IS 2018-01-01..2025-12-08 at the 0 % cost level. Test: paired stationary block bootstrap of daily returns (mean block 20 days, 5,000 draws, fixed seed), one-sided centred p for dSharpe > 0; **Holm over the 13 S tests at the 0 % cost level** (S1, S2 x 4 rates, S3 x 4 rates x 2 m) at alpha 0.05; AND MaxDD(S3) not worse than MaxDD(V7ns) by more than 2 points. The same tests are reported at 0.10 % and 0.25 % (not gates). HO: same comparison reported, descriptive only (one year, non-virgin).
- **H2**: the interest variant at the verified rate adds >= +0.5 pt/yr CAGR over V7ns on IS (point estimate). Because the verified rate is 0 % (A1), H2 fails by construction unless a rate is verified; pre-registered conditional H2c: I(4 %) adds >= +0.5 pt/yr (valid only if earn.cex.io is open to this user).
- Descriptive: break-even borrow rate b* (S3, m = 10 %, 0 % cost) at which S3's CAGR equals V7ns's on IS, on 2020-2025 and on HO, and the rate at which dSharpe = 0.
- Expectations written now: S1 close to V7n (basis and funding roughly offset; the V7 short gains in 2018, 2022 and 2026). S2 loses about 0.4 pt/yr per 0.01 %/day of borrow on IS (short on ~21 % of days); at 43.8 %/yr that is ~4.8 pt/yr of the +8.2, before the lost funding. S3's 3 % daily cap at 1x is a stop about 3 % above the day's start, so it should cut most episodes early; prior that S3 at 43.8 % passes H1: low (~10 %).

### 2.5 Reported for every variant and period
CAGR, Sharpe, MaxDD, Calmar; the short sleeve's P&L split (price, funding or borrow, fees, conversion, basis, liquidation, caps) in points per year of equity; number of episodes, cap stops and liquidations; worst adverse move inside each episode vs the liquidation distance; dollars per year on 85 USD; how much of the V7-vs-V7ns gap survives each step S0 -> V7n -> S1 -> S2 -> S3 (and interest: V7's rf-1 % -> I(y)).

---

## 0. סיכום בעברית (נכתב אחרי התוצאות)

- **האם החשבון הזה יכול להחזיק את השורט של V7?** טכנית כן, אבל רק במוצר נפרד: CEX.IO Margin (חי בדצמבר 2026, BTC-USD ו-BTC-USDT מאפשרים שורט, מינוף 1 עד 20, מינימום 0.00026 BTC). חשבון ה-Spot שבו יושבים מפתחות הבוט לא נותן מינוף, הלוואות או ריבית (כתוב בתיעוד). ריבית הגלגול (rollover) על שורט לא מתפרסמת בלי התחברות: **לא אומתה**. בטחונות רק ב-BTC, ETH או USDT (לא USD). ה-API של המרג'ין לא מתועד; הבוט מכיר רק `getPositions`.
- **כמה זה שווה אחרי עלויות אמת (85$, 2018-2025, עמלה 0%):** V7 מקדים את V7ns ב-9.5 נקודות CAGR בשנה. שורט פרפ' במקום אחר (S1) שומר 93% מזה (+8.8). שורט מרג'ין ב-CEX.IO בלי תקרות (S2): +7.1 בריבית 5%/שנה, +1.1 בריבית 0.12%/יום (43.8%/שנה). עם המנעולים של margin.py (S3: תקרת הפסד יומית 3% שעוצרת את השורט מוקדם): +3.2 עד +4.3 נקודות (34%-46% מהפער), כ-2.7 עד 3.7 דולר בשנה על 85 דולר. **אף וריאנט לא מובהק** (H1 נכשל: p הכי קטן 0.12, הולם 0.05). בשנה השמורה (ירידה של 48% בביטקוין, לא בתולית) S3 הוסיף 25 נקודות (+21.5$) ו-S2 הוסיף 24 עד 33.
- **ריבית על דולר פנוי:** בחשבון המסחר 0% (מאומת). Earn של CEX.IO: כ-4% על מטבעות יציבים (מקור משני בלבד), ידני בלבד (אין API), ורק על כסף שהליבה לא צריכה. מה שאפשר להחנות ידנית שווה 0.1 עד 0.9 נקודות בשנה, כלומר 0.1 עד 1.1 דולר בשנה. H2 נכשל בריבית המאומתת (0).
- **הכרעה:** "לנצח את V7" לא ניתן להשגה בחשבון הזה עם הליבה של V7: המקסימום הסביר מחזיר שליש עד שלושה רבעים מהפער, ורק בשווקים יורדים. רק בורסה עם חוזה פרפ' (החלטה שלך על סיכון, רגולציה ומדינה) משחזרת את השורט של V7, וגם אז זה "שווה ל-V7", לא "טוב מ-V7". המלצה: **הבנצ'מרק של החשבון האמיתי צריך להיות V7ns**, ו-V7 נשאר יעד משני שדורש מכשיר נוסף. צעד ראשון זול: לקרוא את ריבית הגלגול ורמת החיסול האמיתיות בדף העמלות של המרג'ין כשאתה מחובר (שתי דקות). ההחלטה תלויה בעיקר במספר הזה.

---

## 3. Results (appended after the runs)

### 3.0 Integrity
- Neutral gate (`scripts/check_neutral_i.py`): 15 comparisons (cex0 and cex from 2014 at 1,000 USD; cex0 and cex25 from 2018 at 85 USD; cex0 from 2025-12-09 at 85 USD; each for V7, V7n, V7ns): max |diff| 0.0 and identical ledgers in all 15. **PASS.** (This gate printed the HO finals of the three benchmarks V7/V7n/V7ns, already opened many times before; no S or I variant touched the HO before the single opening.)
- Mechanics checks (`scripts/sanity.py`, IS only): the funding switch off equals frozen V7n with an empty funding series (max |diff| 0.0); the borrow charge matches; stop fills land at the trigger (for example 2018-03-13: entry 9,075.00, day-cap fill 9,349.12).
- HO opened once: `out/HO_OPENED` = 2026-12-15T23:51:52Z, after every IS number below was computed.
- One crash before any number: the first `run_is.py` run stopped at the first baseline (frozen runs carry no accumulators). Fix: the baselines use the neutral transformed engine, identical by the gate. No result was seen or changed.

### 3.1 Variant count
- Registered: 48 (S1 3, S2 12, S3 24, I 9), each run once on IS and once on HO.
- Descriptive (never selected): 24 (S1r, S3a, S3perm, S3lit x 3 costs; S3aL2, S3aL3 x 2 m x 3 costs), on IS and HO. 12 break-even bisections (113 IS runs + 36 HO runs). 6 slice-mode runs. 1 manual-parking calculation. Baselines (V7, V7n, V7ns x 3 costs) are not trials.

### 3.2 Main table: IS 2018-01-01..2025-12-08, 85 USD, 0 % + 2 bp (`scripts/show_is.py 0.0`)

| Variant | IS CAGR | IS Sharpe | IS MaxDD | IS Calmar | 2018-21 CAGR | 2022-25 CAGR | 2018-19 CAGR | 2020-25 CAGR |
|---|---|---|---|---|---|---|---|---|
| V7 (S0) | 59.44 | 1.19 | -65.5 | 0.91 | 67.09 | 51.45 | 19.41 | 75.72 |
| V7n (no interest) | 58.14 | 1.17 | -65.6 | 0.89 | 66.16 | 49.81 | 18.99 | 74.02 |
| **V7ns (benchmark)** | **49.93** | **1.06** | **-65.6** | **0.76** | 56.38 | 43.10 | -0.91 | 72.34 |
| S1 perp | 58.74 | 1.18 | -65.6 | 0.90 | 67.04 | 50.15 | 19.25 | 74.77 |
| S2 b=5 % | 57.05 | 1.16 | -65.6 | 0.87 | 67.71 | 46.36 | 21.74 | 71.10 |
| S2 b=10 % | 56.32 | 1.16 | -65.6 | 0.86 | 67.10 | 45.51 | 21.14 | 70.31 |
| S2 b=20 % | 54.84 | 1.14 | -65.6 | 0.84 | 65.89 | 43.82 | 19.95 | 68.73 |
| S2 b=43.8 % | 51.06 | 1.09 | -65.6 | 0.78 | 62.42 | 39.79 | 17.12 | 64.56 |
| S3 b=5 % (m 10 or 20 %, identical) | 54.28 | 1.12 | -65.6 | 0.83 | 63.05 | 45.28 | 6.64 | 74.68 |
| S3 b=10 % | 54.13 | 1.12 | -65.6 | 0.83 | 62.99 | 45.06 | 6.60 | 74.48 |
| S3 b=20 % | 53.83 | 1.11 | -65.6 | 0.82 | 62.87 | 44.60 | 6.50 | 74.08 |
| S3 b=43.8 % (primary) | 53.12 | 1.11 | -65.6 | 0.81 | 62.58 | 43.53 | 6.28 | 73.13 |
| I 0 % (verified) | 49.93 | 1.06 | -65.6 | 0.76 | 56.38 | 43.10 | -0.91 | 72.34 |
| I 2 % | 50.94 | 1.07 | -65.5 | 0.78 | 57.32 | 44.15 | -0.23 | 73.48 |
| I 4 % | 51.95 | 1.08 | -65.3 | 0.80 | 58.28 | 45.21 | 0.47 | 74.63 |
| *S1r (S1 + collateral reserved)* | 58.46 | 1.18 | -65.6 | 0.89 | 68.74 | 48.10 | 22.46 | 72.81 |
| *S3a (S2 + liquidation + minimum, no caps), 43.8 %* | 51.06 | 1.09 | -65.6 | 0.78 | 62.42 | 39.79 | 17.12 | 64.56 |
| *S3 literal margin.py sizing (short 25 % of portfolio), 43.8 %* | 49.84 | 1.07 | -65.6 | 0.76 | 59.23 | 40.31 | 2.58 | 70.20 |
| *S3a at 2x, m 10 % / 20 %* | 51.46 / 50.62 | 1.09 / 1.08 | -65.6 | | | | | |
| *S3a at 3x, m 10 % / 20 %* | 52.18 / 52.38 | 1.10 / 1.10 | -65.6 | | | | | |

The IS MaxDD of every variant (-65.6 %, peak 2019-06, trough 2020-03-12) falls in a stretch with no short open, so no short variant changes it. The 2018-19 window has no funding or premium data, so S1 there is V7's own model at a lower cost.

### 3.3 H1 (registered test): FAILS
Paired stationary block bootstrap, 5,000 draws, mean block 20 days, one-sided centred p, Holm over 13 tests at 0 % cost:

| Variant | dSharpe vs V7ns | 90 % interval | p | Holm level | dCAGR pts/yr | dMaxDD |
|---|---|---|---|---|---|---|
| S1 | +0.120 | [-0.040, +0.290] | 0.118 | 0.0038 | +8.81 | 0.0 |
| S3 b=5 % (m 10 and 20) | +0.063 | [-0.039, +0.190] | 0.176 | 0.0042 / 0.0045 | +4.35 | 0.0 |
| S3 b=10 % | +0.061 | [-0.041, +0.188] | 0.183 | | +4.20 | 0.0 |
| S2 b=5 % | +0.107 | [-0.080, +0.315] | 0.184 | | +7.12 | 0.0 |
| S3 b=20 % | +0.058 | [-0.044, +0.183] | 0.195 | | +3.90 | 0.0 |
| S2 b=10 % | +0.098 | [-0.089, +0.304] | 0.203 | | +6.38 | 0.0 |
| **S3 b=43.8 % (H1)** | **+0.048** | **[-0.053, +0.173]** | **0.232** | 0.0125 / 0.0167 | **+3.19** | 0.0 |
| S2 b=20 % | +0.078 | [-0.108, +0.284] | 0.251 | | +4.91 | 0.0 |
| S2 b=43.8 % | +0.028 | [-0.159, +0.229] | 0.390 | 0.05 | +1.13 | 0.0 |

No test is rejected (the smallest p, 0.118, is 30 times the first Holm level). The MaxDD condition holds for all (0.0). At 0.10 % and 0.25 % no test is rejected either (smallest p 0.141 and 0.167). Even V7's own short (S1) is not significant on 8 years: the short pays in 3 bear stretches (2018, 2022, 2026), which is too few independent events for a Sharpe test. HO (descriptive, non-virgin): S3 at 43.8 % had Sharpe 0.82 vs V7ns 0.08 and MaxDD -31.0 % vs -30.0 % (within 2 points), so it "confirms" in a bear year, but the IS gate already failed.

### 3.4 H2 (registered): FAILS at the verified rate; conditional H2c passes only at 0 % costs with automation that does not exist

| Yield (x 0.9 haircut) | IS dCAGR gross | Conversion deduction (USD<->USDC each core/bid trade, 1 bp + c) | Net | >= +0.5? |
|---|---|---|---|---|
| 0 % verified, cost 0 % | 0.00 | 0 (nothing to convert) | 0.00 | **No (H2)** |
| 2 %, 0 % | +1.00 | -0.25 | +0.75 | yes |
| 4 %, 0 % (H2c) | +2.02 | -0.25 | +1.77 | yes |
| 4 %, 0.10 % | +1.93 | -2.37 | -0.44 | no |
| 4 %, 0.25 % | +1.44 | -4.74 | -3.31 | no |

The core and the range bid turn over about 25x equity a year, so routing every trade through Earn is costly once fees return. More important, the API has no Earn endpoint (A11), so per-trade routing is impossible anyway. The realistic version is manual parking of the cash V7ns never touches. V7ns holds 34.7 % cash on average, but under 5 % cash on 40 % of days. The floor it never uses is 25 % of equity when re-parked weekly, 10 % monthly and 2.9 % quarterly. At 4 % x 0.9 that is **+0.90 / +0.36 / +0.10 pts/yr** arithmetic (about x1.5 in CAGR points at V7ns's growth), i.e. **+0.1 to +1.1 USD a year on 85 USD**, against principal at risk on a venue whose Earn terms this session could not read. HO: I(4 %) +2.1 pts (+1.8 USD) with full-cash Earn.

### 3.5 Break-even borrow rate (descriptive, S3 m = 10 % and S2, 0 % cost)

| | S3 (with caps) CAGR | S3 Sharpe | S2 (no caps) CAGR | S2 Sharpe |
|---|---|---|---|---|
| IS 2018-2025 | 151 %/yr (0.41 %/day) | 167 %/yr | 51.6 %/yr (0.14 %/day) | 58.4 %/yr |
| 2020-2025 | 63.7 %/yr (0.17 %/day) | 79.5 %/yr | **0 %/yr** (below V7ns even with free borrow) | 1.7 %/yr |
| HO 2025-12..2026-12 | > 300 %/yr | > 300 %/yr | 167 %/yr | 152 %/yr |

Per 0.01 %/day of rollover, S2 loses about 0.56 pt/yr of CAGR on IS (5 %/yr -> 43.8 %/yr, i.e. +0.106 %/day, costs 5.99 pts). That is more than the ~0.4 pt/yr expected in 2.4, because the lost CAGR compounds. The caps make S3 robust to the rate, because S3 holds the short on 118 days in 8 years against 611 for S2.

### 3.6 Short-sleeve P&L split, IS, 0 % cost (points per year of equity, arithmetic sum of daily contributions; CAGR effects are ~1.5x larger because of compounding)

| Variant | price | funding (+) / borrow (-) | fees | conversion | basis | liquidation | total | episodes | short days | ended by day cap / liquidation | worst adverse move in an episode |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V7 / V7n (V7's model, 0.10 %) | +5.37 | +0.35 | -0.27 | 0 | 0 | 0 | +5.46 | 22 | 611 | 0 / 0 | 31.7 % |
| S1 | +5.37 | +0.35 | -0.05 | 0 | -0.02 | 0 | +5.65 | 22 | 611 | 0 / 0 | 31.7 % |
| S2 5 % | +5.37 | -0.47 | -0.05 | -0.08 | 0 | 0 | +4.76 | 22 | 611 | 0 / 0 | 31.7 % |
| S2 43.8 % | +5.41 | -4.17 | -0.05 | -0.09 | 0 | 0 | +1.10 | 22 | 611 | 0 / 0 | 31.7 % |
| S3 5 % | +1.18 | -0.10 | -0.03 | -0.09 | 0 | 0 | +0.97 | 22 | 118 | 22 / 0 | 5.4 % |
| S3 43.8 % | +1.18 | -0.84 | -0.03 | -0.09 | 0 | 0 | +0.23 | 22 | 118 | 22 / 0 | 5.4 % |
| S3a 2x m 20 % (desc.) | +4.98 | -4.12 | -0.05 | -0.04 | 0 | -0.17 | +0.59 | 22 | 606 | 0 / 2 | 30.1 % |
| S3a 3x m 20 % (desc.) | +5.96 | -3.64 | -0.04 | -0.03 | 0 | -0.43 | +1.80 | 22 | 549 | 0 / 6 | 12.1 % |

- Basis (Binance premium index) costs only 0.02 pt/yr: entry and exit basis nearly cancel. Funding gives V7 only +0.35 pt/yr, because funding is low in the bear stretches when the short is on. The receive-funding versus pay-borrow swap is therefore mostly the borrow cost itself.
- **margin.py's 3 % daily cap dominates.** Every one of the 22 S3 episodes ended on the daily cap, none on V7's rule, and the total cap never fired. The caps cut the short's price gain by 78 % (5.37 -> 1.18 pt/yr), and they also cut 80 % of the borrow. Crossover: at b below ~30 %/yr S2 beats S3, above it S3 beats S2. In 2022-25 the caps removed almost all of V7's gain (S3 +0.4 pts vs V7n +6.7), because 2022's down-legs had +3 % intraday bounces.
- Liquidation: at 1x the liquidation distance is +81.8 % (m 10 %) or +66.7 % (m 20 %). The worst adverse move inside any IS episode was +31.7 % (2021-09-25 to 10-09), then +27.4 % (2024-01-23), so there was no liquidation at 1x. At 2x (buffer +36.4 % / +25.0 %): 0 / 2 IS episodes breach. At 3x (+21.2 % / +11.1 %): 2 / 6. Leverage adds liquidations and no return, and it breaks margin.py's own >= 50 % distance lock.
- The minimum (0.00026 BTC, 10 USD) never bound: the short on 85 USD is ~42 USD.

V7's 22 IS episodes (uncapped), short return per episode: 2018: +25.2, +22.2, -9.6, -9.0, +1.0, +39.1; 2021: -4.6, -0.5, -26.1, +5.8; 2022: +9.3, +50.6, +9.3, -6.5; 2023: +1.3, -0.8, -1.3; 2024: -25.6, -13.3, +3.5; 2025: -1.1, +18.2. 11 wins. The worst episode cost 13.1 % of the portfolio (the 50 % short times -26.1 %), about **-11 USD on 85 USD**. S3's worst episode cost 2.5 % of the portfolio (-2.1 USD), and its best gained 9.1 %.

### 3.7 How much of the V7-vs-V7ns gap survives each step (85 USD; IS = CAGR points per year; HO = points of the year's return; USD on 85)

Cost 0 % + 2 bp. IS gap 9.51 pts/yr (V7 59.44 vs V7ns 49.93). HO gap 32.5 pts (V7 +29.1 % vs V7ns -3.4 %).

| Step | IS d vs V7ns | % of gap | USD/yr on 85 | HO d | % of HO gap | HO USD | HO Sharpe | HO MaxDD |
|---|---|---|---|---|---|---|---|---|
| S0 = V7 | +9.51 | 100 % | +8.08 | +32.5 | 100 % | +27.7 | 1.08 | -18.8 |
| V7n (drop interest) | +8.21 | 86 % | +6.98 | +30.7 | 94 % | +26.1 | 1.02 | -19.1 |
| S1 perp, real cost + basis | +8.81 | 93 % | +7.49 | +31.1 | 95 % | +26.4 | 1.03 | -19.1 |
| S1r + collateral reserved | +8.53 | 90 % | +7.25 | +34.9 | 107 % | +29.6 | 1.37 | -19.0 |
| S2 margin 5 %/yr | +7.12 | 75 % | +6.06 | +32.9 | 101 % | +28.0 | 1.30 | -19.0 |
| S2 10 % | +6.38 | 67 % | +5.43 | +31.8 | 98 % | +27.0 | 1.26 | -19.0 |
| S2 20 % | +4.91 | 52 % | +4.17 | +29.6 | 91 % | +25.1 | 1.18 | -19.0 |
| S2 43.8 % | +1.13 | 12 % | +0.96 | +24.4 | 75 % | +20.7 | 0.98 | -19.1 |
| S3 caps 5 % | +4.35 | 46 % | +3.69 | +27.1 | 83 % | +23.0 | 0.87 | -31.0 |
| S3 10 % | +4.20 | 44 % | +3.57 | +26.8 | 82 % | +22.8 | 0.87 | -31.0 |
| S3 20 % | +3.90 | 41 % | +3.31 | +26.4 | 81 % | +22.4 | 0.85 | -31.0 |
| S3 43.8 % | +3.19 | 34 % | +2.71 | +25.3 | 78 % | +21.5 | 0.82 | -31.0 |
| Interest: V7's own (rf - 1 %) | +1.30 | 14 % | +1.11 | +1.9 | 6 % | +1.6 | | |
| I 4 % all cash (not automatable) | +2.02 | 21 % | +1.71 | +2.1 | 6 % | +1.8 | 0.14 | -29.7 |
| I 4 %, manual weekly parking | ~+1.3 | ~14 % | ~+1.1 | | | | | |

Stress (same steps, IS d vs V7ns / HO d):
- 0.10 %: gap 8.97 / 33.7. S1 +7.90 / +31.5; S2 5 % +5.74 / +29.5; S2 43.8 % +0.28 / +20.9; S3 5 % +3.21 / +26.4; S3 43.8 % +2.15 / +24.6; I 4 % +1.93 gross (-0.44 net of per-trade conversion).
- 0.25 %: gap 8.70 / 32.3. S1 +6.94 / +29.5; S2 5 % +4.77 / +29.2; **S2 43.8 % -0.80** / +20.9; S3 5 % +2.14 / +24.2; S3 43.8 % +1.00 / +22.5; I 4 % +1.44 gross (-3.31 net).

Cross-check with the vol_core convention (2014 start, 1,000 USD, sliced): V7 / V7n / V7ns WF CAGR 61.65 / 60.64 / 52.39 (short +8.25, interest +1.0 pts/yr) and HO +36.2 / +33.6 / -4.8 % (short +38.4, interest +2.6), which reproduces the numbers the gap note quoted. Same convention: S1 WF 60.94, HO +34.2 %; S2 43.8 % WF 53.80, HO +18.2 %; S3 43.8 % WF 55.68, HO +25.3 %.

### 3.8 Held-out year detail (fresh 85 USD on 2025-12-09; opened once; non-virgin)
- BTC -47.8 % over the year. V7's 5 short episodes (155 short days) all ended on V7's rule, and 4 of 5 won: +2.3, +20.5, -2.4, +16.7, +19.4 % short returns. The worst adverse move was 9.7 %.
- **Reduced mode:** 62 of V7's 155 HO short days (40 %) fell after 2026-05-24, when the on-chain inputs end, and 2 of the 5 episodes (2026-05-27 and 2026-11-21) were triggered in reduced mode. Those 2 carried 36.1 of the 56.5 points of summed episode returns (64 %). For S3: 11 of 32 short days.
- S3 (all costs): every one of the 5 episodes ended on the 3 % daily cap after 0.6 to 11.9 days, keeping 23.3 of V7's 26.7 price points (the HO's down-legs were steadier than 2022's). S3's MaxDD (-31.0 %) is slightly worse than V7ns's (-30.0 %), because once the short is stopped the account carries the core alone through the rest of the leg.
- The S1r/S2 edge over V7n in HO (+34.9 vs +30.7) comes from the collateral reservation: the range bid buys less during short episodes, which happened to help in this bear year (and 2018-21) and hurt in 2022-25. It is a side effect, not a reason to adopt.

---

## 4. Decision table for the user

Upside and downside on the 85 USD account. "IS" = average per year 2018-2025 at 0 % fees (in brackets: at 0.10 % / 0.25 %). "Bear year" = the 2026 HO year (non-virgin). Worst case = the worst single short episode in IS+HO, as a loss of the whole account. None of these numbers is statistically significant (section 3.3).

| Option | Venue / instrument | Leverage | Liquidation buffer | Expected value vs V7ns | Worst case | What it needs | Verdict |
|---|---|---|---|---|---|---|---|
| A. Status quo | CEX.IO Spot, no short, no yield | - | - | 0 (this is V7ns) | 0 added | nothing | the fair benchmark |
| B. Margin short with the bot's own locks (S3) | CEX.IO Margin, BTC-USD isolated, USDT collateral = 50 % of account | 1x | +82 % (m 10 %) / +67 % (m 20 %); worst move seen inside a capped episode 5.4 % | +2.7 USD/yr at 0.12 %/day rollover (+1.8 / +0.9); +3.7 USD/yr at 5 %/yr; bear year +21.5 USD | worst episode -2.5 % of account (about -2.1 USD) per stop, plus gap risk on a stop; venue risk on ~42 USD of collateral | eligible country (U); real rollover rate and liquidation level read from the logged-in fee page (U); margin sub-account and USD->USDT (6 bp round trip); margin action names (only `getPositions` known); unfreezing `margin_live` | the only CEX.IO route that is positive even at a high rollover. Small and unproven: paper first, never above 1x |
| C. Margin short without the daily cap (S2) | same | 1x | same; worst adverse move 31.7 % | +6.1 USD/yr at 5 %/yr, +4.2 at 20 %/yr, +1.0 at 43.8 %/yr (-0.7 at 0.25 % fees); bear year +20.7 to +28 USD; 2020-25 below V7ns even with free borrow | worst episode -13.1 % of account (-11 USD), as in V7 | as B, plus dropping margin.py's 3 % daily cap (a safety decision) | worth it only if rollover <= ~10 %/yr is verified |
| D. Leverage 2x-3x | same | 2-3x | +36 / +25 % (2x), +21 / +11 % (3x) | no better than 1x (2x m 20 %: +0.7 pts/yr) | 2-6 IS liquidations; a liquidation loses ~25-36 % of the short leg | breaks margin.py's >= 50 % lock | reject |
| E. Perp short on another venue (S1) | for example a USDT-margined perp (Binance-style) | 1x | venue-dependent (U) | +7.5 USD/yr (+6.7 / +5.9); bear year +26.4 USD; keeps 93 % of V7's short | -11 USD worst episode (as V7); venue, custody, transfer and jurisdiction risk | a new account, KYC, an eligible country; the minimum notional may exceed the ~42 USD short (Binance BTCUSDT: 100 USDT per one FAQ snippet, 5 USDT general rule; S, unverified); the bot has no client for it | the only way to hold V7's short as modelled. User decision |
| F. Yield on idle USD | CEX.IO Earn (stablecoins, manual) | - | - | verified 0 in the trading account; manual parking +0.1 to +1.1 USD/yr at 4 % | principal at risk on ~20-30 USD parked; terms and availability unverified (MiCA notice reported) | manual USD->USDC conversion and transfers; no API | not worth building. Optional by hand |

## 5. Verdict

1. **"Better than V7" cannot be reached on this account with V7's core.** V7's lead over V7ns (+9.5 pts/yr IS, +32.5 pts in the 2026 bear year) is the short (+8.2 / +30.7) plus interest (+1.3 / +1.9). Venue-feasible on CEX.IO with the bot's locks (S3 at 0.12 %/day), the short keeps 34 % of the IS lead and 78 % of the bear-year lead. Uncapped (S2), it keeps 75 % at 5 %/yr rollover but 12 % at 0.12 %/day, and nothing in 2020-25. Yield adds 0.1 to 1.1 USD a year by hand. The best venue-feasible total (S3 + manual Earn, about +4.5 pts/yr) stays about 5 pts/yr below frozen V7. None of the short variants is significant on 8 years (H1 fails, smallest p 0.12).
2. **Only another venue reproduces V7's short (S1, 93 % of the gap)**, and with V7's own core that gives "equal to V7", not "better". It needs a user decision on venue, jurisdiction and custody risk, a minimum-order check, and a new client in the bot.
3. **Recommendation: the goal's benchmark for the real CEX.IO account should be V7ns.** Frozen V7 should be reported as an instrument-adjusted secondary: "V7-feasible" = V7ns + the short at the account's real rollover. Beating frozen V7 itself is a target only if the user approves a perp venue.
4. **The cheapest next step** is to read the real rollover rate, the liquidation margin level and the margin fees on the logged-in page `trade.cex.io/margin/settings/fees`, and confirm the country is eligible (minutes, no code). If rollover is <= ~0.03 %/day (~10 %/yr), option C becomes the strongest CEX.IO route and the 3 % daily cap should be revisited. If it is ~0.12 %/day, only option B makes sense, and it is worth about 3 USD a year in normal years.
5. **Process notes.** The HO is now spent for this question: any redesign (for example re-entering after a cap stop, or a wider daily cap) is post-hoc and must be judged on forward paper data. margin.py's paper stage already records exactly this (fee + rollover). margin.py's literal default (short 50 % of a pot holding half the account, i.e. 25 % of the portfolio) gained nothing on IS (49.84 vs 49.93) and +16.6 pts in HO, so if B is pursued, `short_share` must be set to reproduce V7's size.

## 6. Files
- Scripts: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/instruments/scripts/` (`ilib.py` engine transformation and accumulators; `specs.py` variant grid; `check_neutral_i.py`; `sanity.py`; `run_is.py`; `holdout.py`; `show_is.py`; `show_ho.py`; `park.py`; `probe_margin.sh`).
- Data: `.../instruments/data/` (`cexdocs_now.html`, `trade_margin_page.html`, `margin_trading_conditions.json`, `margin_markets.json`, `probe_margin.txt`, `probe_terminal_mw.txt`, `spreads_now.txt`, `js/` margin terminal bundles).
- Outputs: `.../instruments/out/` (`is_results.pkl`, `ho_results.pkl`, `run_is.log`, `holdout.log`, `HO_OPENED`).
- The task text named two note paths; these notes are at `research_notes/מחקר תחרותי לפי המטרה/gap_instruments_short_yield.md` (no separate `instruments_short_yield.md` was written).
