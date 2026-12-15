# Gap study: can the ~85 USD CEX.IO account hold V7's short sleeve and earn yield on idle USD, and what is each worth after real costs?

Study notes. Scripts, raw data and outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/instruments/` (`scripts/`, `data/`, `out/`).
Written 2026-12-15 (UTC). Part A and the pre-registration (section 2) were written before any Part B number was computed; results (section 3 on) were appended afterwards.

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
