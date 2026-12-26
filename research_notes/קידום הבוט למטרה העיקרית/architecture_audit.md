# Architecture, decision pipeline and engineering health of BTC_Bot_Live (code audit, V0.05, 2026-12-12)

Scope and method: a read-only code audit of `/home/user/0.01/BTC_Bot_Live`. I used `wc -l`, an AST pass over every module to measure functions, grep, and close reading of the money path (`app/engine.py` mainloop, `live_plan_one`, `decide_rt`; `app/livebot.py` `step`/`_core`/`_guards`/`_entry_usd`; `app/consensus.py`; `app/authority.py`; `app/unified.py`). I also read `CHANGELOG.txt`, `KNOWN_LIMITS.txt`, `CHECKLIST.txt`, `config.example.json`, `tests/` and the shipped `app/test_results.json` and `app/mutation_report.json`. No web search was used. Nothing under `state/`, `secrets/`, `data/` or `config.json` was read, so live account numbers (equity, harvest budget, the 5.7 score) come from the brief, not from files. Every link points to a file in the repository; line numbers are those at commit `0cb9557`.

Bottom line, up front: the real money is about 7.9k lines (the frozen V7 chain, a re-simulated "twin" of V7 each 5 minutes, and one executor thread). Around it sit roughly 20k lines of paper, research and display code that never reaches an order under the default config. All of it runs in one Python process on a 4 GB Windows PC. What limits the goal most is not missing intelligence. It is (1) a strategy layer with no validated edge over V7, so the rating's profit, prediction and learning areas cannot move; (2) a $56 account sitting at the exchange minimum, so even V7's own steps barely execute; (3) a heavy, fragile hot loop that historically dropped 96 to 171 of 288 bars a day; and (4) two money channels that are not validated: the consensus "one decision" route, which is real by default, and the harvest sleeve, which runs on real money while its test (R3) fails.

## Q1. What determines the live orders each 5-minute cycle, which subsystems never reach money, and what share of the code is in each category?

### Takeaway
A live order comes from one chain: minute candles → daily `prep` (on-chain core target E, harvest parameters) → each bar, a full-history re-run of the frozen V7 `simulate` as a "real-money twin" (`decide_rt` → `SIMRT`) → `live_plan_one`. That function lets four things override V7's core target, in priority order: an AI brain with authority, the loop champion under authority, and the consensus "one decision". Default config enables only the third, in `mode='real'`. The executor thread (`livebot.step`, every 10 s) then trades the core, harvest, bid and lab sleeves through risk, data-quality, sync and lesson gates. About 21% of app code is on the real-money path (27% counting the frozen chain), about 12% is gated money logic that is off by default, 16% is ops and safety, and about 54% is paper, research and display.

### Cited Findings
- **Order of work in each bar.** The engine computes a 5-minute bar 20 s after it closes. It pulls REST minute candles, persists them, builds the merged frame `m=merged(m0,until)` and runs the daily `prep` once per UTC day. Then come `light_I`, the frozen forecast, a data-quality record, the surprise monitor, the market state and the Risk Authority. Only after those does `live_plan(...)` run, "the real-money path first, in its own block, before the paper accounts" (9.9.2) — [engine.py:2862-2933](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The paper accounts run after the money plan, every bar.** In order: D, V3, V4, V5, V6, V7, then the control accounts v7n/v7s/v6c and the V8 candidate, the latter two paced on slow PCs. Each re-simulates the whole history and rewrites its ledger CSV. If paper V7 fails, the bar raises after the money plan was delivered — [engine.py:2939-3080](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The real-money twin is the frozen V7 with one change.** `make_rt` rewrites the source of the frozen `simulate` at startup, adding `& _ALLOW` (the funding gate on the range buy) to one line. If the frozen line is not found, the twin is disabled — [engine.py:415-427](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **`decide_rt` inputs.** The twin uses the account's measured fees, cached candidate trips per fee pair, and pinned Binance funding through a gate: "range buy skipped on day D when D-1's funding ≥ trailing-365-day median". It runs with zero interest on cash. If yesterday's funding is unknown, today's range buy is closed — [engine.py:429-498](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The core target E is built in `prep`.** `core_E` sets E = quarter-rounded mean of (trend basket + ML target), with a floor and ceiling from the MVRV value percentile. Coin Metrics data older than 3 days sets the mode to "reduced" — [engine.py:1027-1075](/home/user/0.01/BTC_Bot_Live/app/engine.py). `prep` also runs the yearly harvest walk (cached) and the meta gate — [engine.py:1107-1135](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Override chain in `live_plan_one`, main account only.** First, the AI brain's `real_target` if its authority is on. Otherwise the loop champion (`AUTH.champion_target`) if the authority is on. Otherwise the consensus `one_route(tg_)`. The plan also carries the swing (`x28_swing`), short window, decline plan, lab targets, harvest inputs (`auth_harvest(x28_harvest(harvest_inputs(pr)))`), experiment, allocator caps and the `extra` dict (cycle_id, dq, surprise, state, lessons, stamp) — [engine.py:1276-1347](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The consensus route is real money by default.** `ROUTE = dict(written='2026-12-03', mode='real', max_stake=1., cap_pts=3., ...)` — [consensus.py:155](/home/user/0.01/BTC_Bot_Live/app/consensus.py), and `"one": {"mode": "real"}` — [config.example.json:662](/home/user/0.01/BTC_Bot_Live/config.example.json).
- **How the route moves the core.** The core target becomes V7 ± 25 points × stake. Stake = evidence (0.5 with no live record, +0.25 per unit of t, clipped to 0.25..1) × conviction (0.5..1). It drops to 0 once the route is about 3 points behind V7, scaled by volatility — [consensus.py:138-193](/home/user/0.01/BTC_Bot_Live/app/consensus.py). KNOWN_LIMITS says it "works without any proof: no test on the past and no live day yet" and starts at 6-12 points — [KNOWN_LIMITS.txt:278-280](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Who votes in the one decision.** Every board row in the "short" (≤24 h) and "week" (≤168 h) groups that is not marked `novote`. That includes `analog_1d`/`analog_7d`, labelled on the board itself "context only: did not pass a test", and `scen4`/`scen24` from the scenario engine. Every source keeps a floor weight of 0.1 even with a bad record — [engine.py:1891-1938](/home/user/0.01/BTC_Bot_Live/app/engine.py), [consensus.py:122-153](/home/user/0.01/BTC_Bot_Live/app/consensus.py). The analog engine "failed all its tests (H1 to H5)" — [KNOWN_LIMITS.txt:299-300](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **"Plan"-type sources can only lean up.** `lean('plan', v)` returns 1 or 0, and exposure sources lean up at ≥0.5 — [consensus.py:81-91](/home/user/0.01/BTC_Bot_Live/app/consensus.py).
- **The executor runs in its own thread.** `LiveBot.run` calls `step()` every `poll_sec=10` s — [livebot.py:37](/home/user/0.01/BTC_Bot_Live/app/livebot.py), [livebot.py:2009-2014](/home/user/0.01/BTC_Bot_Live/app/livebot.py). The step does: quote → `_sync` of open orders (on failure, `sync_gate` blocks new buys) → enforce cancels → balances every 30 s → deposits/withdrawals → `_guards` → harvest → sleeves core, bid, swing and lab (unless a blocking halt) → chases → flows and holds check → save — [livebot.py:2016-2074](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **The core sleeve.** `want = target × core_scale × dial × equity_used / mid`. The target is fixed per decision day. A gap below the exchange minimum waits, rechecked hourly. From half the minimum it rounds up to one minimum-size order, unless that would reverse the last core trade of the past 3 days. New buys pass through `_entry_usd`, which applies the risk size factor and max buy, lesson size, allocator cap if enforced, and market-state cash share if enforced. Then `_new_chase` places the order — [livebot.py:2957-3027](/home/user/0.01/BTC_Bot_Live/app/livebot.py), [livebot.py:1574-1614](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **The min-size flip rule came from the real account.** "real account, 14.11-2.12: 10 of 19 core fills were minimum-size, 11 of 18 reversed the one before within 36 hours" — [livebot.py:3004](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **Entry gates.** `blocked()` checks blocking halts, pauses not overridden by the user, the expectation floor, the Risk Authority block, the clock data-quality block, an unconfirmed order sync and a lesson block — [livebot.py:1497-1502](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **Gated money logic is off by default.** Allocator `enforce: false`, market state `enforce: false`, lessons `mode: "c"` (only mode a enforces), Risk Authority `on: true` but `dd_block: false`. Swing on real money is off (`live.safety.swing_real` is the only false safety switch). The authority stays off until the user clicks — [config.example.json:290](/home/user/0.01/BTC_Bot_Live/config.example.json), [config.example.json:311](/home/user/0.01/BTC_Bot_Live/config.example.json), [config.example.json:725](/home/user/0.01/BTC_Bot_Live/config.example.json), [authority.py:1-24](/home/user/0.01/BTC_Bot_Live/app/authority.py).
- **The bot's own map.** INFLUENCE lists each part's channel to money: alloc, follow, route, entries, levels, board, gate, cost, record. A family moves money now only if it is a loop candidate, the authority is on and not frozen — [unified.py:301-375](/home/user/0.01/BTC_Bot_Live/app/unified.py).
- **What never reaches money.** Margin: the real `openPosition` answers HTTP 404 and only read actions exist — [KNOWN_LIMITS.txt:54-57](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Multi-coin tracks and the futures testnet: "paper only. No connection to a futures exchange" — [KNOWN_LIMITS.txt:245](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The arena: 8 years in the time machine, "not a single day with a champion" — [KNOWN_LIMITS.txt:228-231](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The scenario planner "does not send a real order" — [KNOWN_LIMITS.txt:337-338](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Forecasts (R53, R62, all-horizons, magnitude, DVOL band) are display and context only — [KNOWN_LIMITS.txt:5-8](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [KNOWN_LIMITS.txt:42-51](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The plan's `decline` field is published but no executor logic reads it — [livebot.py:3338](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **The harvest is the only route the loop can promote, and its test fails.** "The only route the loop can promote to real money is the range harvest, and its test (R3) does not pass at today's price … of 74 tests 9 passed, and only two of them on profit" — [KNOWN_LIMITS.txt:322-324](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Its seed is "-64 points against V7 in the last year" — [KNOWN_LIMITS.txt:301-303](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Code size.** app/ holds 138 Python modules and 37,084 lines; frozen/ 1,023 lines (V2→V7, each importing the previous file); tests/ 105 files and 12,556 lines; 46 HTML pages (4,370 lines) and 6 JS files (634 lines); research folders hold another 3,197 lines (measured with `wc -l`).
- **My category split, by line count:**
  - Money path ≈ 6.9k lines in app (21%), or 7.9k with frozen. Modules: livebot 3,411, cexapi 488, harvest 125, execution 242, risk 251, consensus 296, accounts 55, consent 115, collector 375 (funding and on-chain feed), mergebuf, barcache, atomicio, tlsfix, decisions. Plus about 1,150 money-related engine lines (data feed, merge, on-chain, prep, twin, live_plan, cycle and dq records, halt and exit).
  - Gated or off by default ≈ 4.4k (12%): authority, aibrain, lessons, allocator, statemachine, surprise, macro, loop, loopseed, factory, lablive, labk, swing, v8cand.
  - Ops, safety and infra ≈ 6.0k (16%): health, liveness, verify, selfcheck, upgrade, lineage, basepoint, tools, snapshots, ops, requirements, ready, checkrun, recorder, histstore, histfetch, scorecard, unified, stamp, board, audit, constants, plus the 470-line HTTP handler.
  - Paper, research, forecast and display ≈ 19.9k (54%): 87 modules plus about 4.2k engine lines (60 `*_view` functions totalling 702 lines, 54 job, daily and loop functions totalling 920 lines, the paper accounts).

### Inferences
- In practice the real account runs V7 (through the twin), the harvest ladder and small overrides. The consensus route is the only default channel where unvalidated sources move real exposure. That breaks the project's own rule that money moves only on pre-registered passed tests: the board contains sources documented as failed, and a floor weight means even a wrong source keeps voting.
- Because the board's "plan" sources can only lean up, the one-decision step may drift upward on average. This should be measured on the one-decision paper record (`state/one.json`) before the route is kept in `real`.
- On a ~$56 account a 6-12-point step is $3-7, below the ~$12 minimum. The route probably rarely trades by itself, but it adds tracking noise against V7, and the profit area is scored on t against V7.
- About half the codebase (and much of the CPU, memory and attention) serves components that cannot move money at default settings. The money path itself is compact and well guarded.

### Gaps
- I could not see which overrides were actually active on the user's PC (authority on or off, harvest budget, one-route stake history), because `state/` was out of scope.
- The category split is my own judgement per module. livebot itself contains non-money code (shadow harvest, swing paper, stats, publish, connection tests), so the money share is an upper bound.

## Q2. How complex is the system (files, functions, switches, families, sources, jobs), and where is complexity out of proportion to its effect on money?

### Takeaway
The complexity sits in a monolithic engine. engine.py has 5,802 lines (478 KB, 769 lines over 150 chars, 34 lines over 300 chars) and imports essentially all 130+ modules at startup. Its `mainloop` is 392 lines and its HTTP handler 470. The config has 365 settings, 216 of them booleans, including 44 engine-safety and 68 executor-safety switches. On top sit 29 static loop families plus factory families, about 390 lab rules, 48 arena accounts, about 18 board sources, 22 heavy job names, 8 supervised threads, 30 liveness-watched parts, 87 API routes and 46 pages. Most of that serves paper and research. Every 5-minute bar still re-simulates 5 to 10 frozen strategy variants over the full 7.8M-minute history, although only V7 (bench) and the twin matter for money.

### Cited Findings
- **Largest files:** engine.py 5,802 lines, livebot.py 3,411, lablive 823, tools 802, loop 681, margin 666, histstore 585, aibrain 536, arena 518, measure 517 (`wc -l`). app/*.py total 2.93 MB of source text.
- **Longest functions (AST):** engine `mainloop` 392 lines (L2793), engine `H.do_POST` 298 (L5390), requirements `status` 180, engine `do_GET` 158, livebot `_guards` 134 (L2642), engine `loop_job` 126 (L3656), livebot `_harvest` 116 (L2421), livebot `_place` 111 (L1619). 2,616 functions in total; 8 exceed 100 lines.
- **engine.py dependencies.** It imports about 130 project modules at top level (`import loop as LP, brainshadow as BSH, analyst as AN, ...`, through `arena`, `diversity`, `consensus` ...). An import error in any paper module therefore stops the process that trades — [engine.py:17-119](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Config size.** config.example.json has 51 top-level sections and 365 leaf settings (216 booleans). `live` holds 98, of which `live.safety` is 70 (62 booleans). `engine_safety` has 44 (40 booleans), `research_safety` 35, `margin_safety` 16, `data` 12, `state` 28 (parsed with Python).
- **Switches actually read in code.** 44 unique `ES('...')` keys in engine (59 call sites), 12 `DQF`, 2 `RUL`. livebot reads 68 unique `safe('...')` keys at 109 branch sites. Every switch defaults to the safe behaviour and exists "so it can be turned off": "Every fix can be turned off in live.safety" — [CHANGELOG.txt:122-125](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt).
- **Families, rules and accounts.** Static loop families: 29 (v7, v7n, v7v, v7s, v6c, v6, v5, v4, v3, d, s1, hv_shadow, brain, v7m, v7m_half, alloc, hv_h_dir4e, planner, planner_raw, ai_local, hv_h, hv_h_dir4, ai, mom_w, mt_alloc, ar_meta, one, real, hold), plus dynamic `fx_` factory families — [loop.py:88](/home/user/0.01/BTC_Bot_Live/app/loop.py). The lab runs "about 390 trading rules side by side on paper" — [lablive.py docstring](/home/user/0.01/BTC_Bot_Live/app/lablive.py). The arena has 48 paper accounts of eight kinds — [CHANGELOG.txt:47](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt).
- **Board sources.** 15 `add()` providers in `consensus_sources`, several expanding into multiple rows: comb*, p9_dir0/dir0e, ai_local, ai, brain, planner, scen4/24, analog_1d/7d/30d, arena_meta, learn28, gbm28, analog2, crowd — [engine.py:1891-1938](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Background work.**
  - 22 heavy job names through `JOBS.thread` (allhz_build, analog, brain, brain_shadow, eth, expect, hist28, hist_all, lab_job, lab_step, learner, loop, missed, obmodel, onchain_check, opps, path9_train, rc99_hourly, reconcile, ruletest, swing, tfsim).
  - 8 supervised threads (aware, live_*, margin_*, news, report, selfcheck, telegram, websocket).
  - Plain threads for arena, multi, replay, super, loop_tick and the x28 schedulers (grep of engine.py).
  - liveness watches 30 parts — [liveness.py:12-44](/home/user/0.01/BTC_Bot_Live/app/liveness.py).
- **Full-history re-simulation every bar.** "The engine recomputes the whole minute history (about 7.8 million rows) on every 5-minute bar. On a 4 GB computer under other load this caused, on a real install, delays of minutes, undecided bars (96 to 171 of 288 a day) and crashes … Still needs 8GB" — [KNOWN_LIMITS.txt:317-319](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). "The computation of V5, V6, V7 and account D on the whole history in every bar remains (on your PC about 8 to 16 seconds each), and 'after the bar' too (40 seconds)" — [KNOWN_LIMITS.txt:281-282](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). "V3 to V6 still run on every bar" — [KNOWN_LIMITS.txt:28](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Pacing is partial.** Pacing applies only to V5/V6, the controls and V8 (every 15 min or every hour when a bar averages ≥90 s or ≥150 s). D, V3, V4 and V7 always run — [engine.py:2652-2664](/home/user/0.01/BTC_Bot_Live/app/engine.py), [engine.py:2996-3080](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The paper versions are redundant by the bot's own measure.** "V5 and V6 are earlier versions of V7 (the diversity measure: copies of each other)" — [engine.py:2998](/home/user/0.01/BTC_Bot_Live/app/engine.py). "V3 to V6 and the control accounts are still computed … They are only marked as copies in the diversity measure" — [KNOWN_LIMITS.txt:269](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Error handling.** 1,165 `except Exception` handlers across app (481 in engine, 108 in livebot), 310 of them `except Exception: pass` (grep). The liveness module exists because "the audit of 9.9.8 found parts that had done nothing for weeks while every page looked normal (an exception swallowed inside the job …)" — [liveness.py:1-9](/home/user/0.01/BTC_Bot_Live/app/liveness.py).
- **Alert surface.** 41 `tg(` call sites in engine and 68 `push=True` events in livebot (grep).
- **Release velocity.** Since v9.9.23 was imported on 2026-12-09, app/ gained 9,812 lines (97 files). Six versions followed (9.9.24, V0.01-V0.05); V0.01-V0.05 were all committed on 2026-12-12 (`git log`, `git diff --shortstat`).

### Inferences
- **Most out of proportion:**
  1. The paper re-simulations in the hot loop: D and V3-V6 are copies of V7 by the bot's own diversity measure, yet cost several seconds to tens of seconds per bar on the user's PC.
  2. The 112 safety switches (44 engine plus 68 executor), whose "off" branches are untested combinations.
  3. 20k lines of research and display bound into the trading process.
  4. A 5,802-line engine that mixes data, money, paper, jobs and the web UI.
- The research machinery (arena, multi, factory, lab, scenario engine, 28-frame learner) has a strong negative record (see Q5). Its maintenance cost and runtime risk are paid every bar for no money effect.
- The version cadence (several releases a day) is much faster than the evidence cadence (14/30/56-day live windows). Each release touches the hot loop of a live account.

### Gaps
- I did not profile the hot loop. The per-stage timings live in `state/decisions/*.jsonl` (the `stages` field), which is out of scope, so I cannot say what share of the current bar time goes to paper sims versus money on the user's PC.
- The "~50 modules" in the brief does not match the 138 modules on disk; the brief may count only major modules.

## Q3. How are restarts, missing data, exchange rejects, partial fills, clock problems and memory pressure handled, and what incidents are known?

### Takeaway
The executor is defensive. It uses unique client order ids, lost-order lookup and cancel, a sync gate, staleness pauses (price older than 120 s, plan older than 900 s), a clock check, an API-failure pause, a minimum learned from rejects, late-fee polling and atomic state writes. The engine restarts itself through START_WINDOWS.cmd. Weak points:
- One process holds everything, on a 4 GB PC: a 62-minute test measured 2.9-3.8 GB.
- Hourly research threads run outside the memory gate.
- A data-provider outage (Coin Metrics stale, unknown funding) changes real exposure directly. It already caused full sell and buy-back days.
- `auto_halt: warn` means balance mismatches, unknown orders and a second copy only warn.
- Real CEX.IO semantics (pagination, archive, fee fields, cancel of an unknown order) are unverified.

### Cited Findings
- **Restart path.** START_WINDOWS.cmd loops and restarts the engine 20 s after any exit code except 3/4/5/6/7, logging each restart. It sets OMP/OPENBLAS/MKL to 1 thread because "on a busy PC their default made the daily plan 15 minutes late" — [START_WINDOWS.cmd](/home/user/0.01/BTC_Bot_Live/START_WINDOWS.cmd).
- **Stall guard.** The heartbeat exits the process (`os._exit(2)`) when no bar was processed for 45 minutes while trades still arrive — [engine.py:2593-2615](/home/user/0.01/BTC_Bot_Live/app/engine.py). The orderly exit cancels orders, but "does not apply to a stop by the stall guard (45 minutes without a bar) or a crash" — [KNOWN_LIMITS.txt:137](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Money-path SLO.** `money_path_done` measures the seconds from bar start to plans delivered, and sends Telegram "money path took N seconds" above `engine_safety.money_path_alert_s` (default 60 s), at most hourly, with the 3 slowest stages — [engine.py:2636-2644](/home/user/0.01/BTC_Bot_Live/app/engine.py). A failure before the plan is labelled `pre_money` and alerted as a money failure — [engine.py:3172-3184](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Daily prep delays.** "The daily prep took 141 to 334 seconds on your PC and delayed the bar". The yearly harvest walk is now cached: 72.5 → 17.1 s on the build machine, same result — [README.txt:65-66](/home/user/0.01/BTC_Bot_Live/README.txt), [CHECKLIST.txt:444-445](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt), [engine.py:1107-1121](/home/user/0.01/BTC_Bot_Live/app/engine.py). Before 9.9.4 the merge step alone "took 40 to 130 seconds of every 5-minute bar" on a 4 GB install — [engine.py:834-837](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Memory.**
  - Heavy jobs wait for a 700 MB reserve or commit headroom, never run during the money path, and run from the page file after 3 h of starvation — [health.py:1-31](/home/user/0.01/BTC_Bot_Live/app/health.py).
  - In the 62-minute long run with 388 lab rules, memory was "2.9–3.8GB with no upward trend". A 24 h run was never done here ("only possible on your computer") — [CHECKLIST.txt:66-68](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
  - "4GB is still borderline with other heavy programs" — [KNOWN_LIMITS.txt:308-309](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The analog build reached 900 MB in-process — [KNOWN_LIMITS.txt:113-114](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - In 7.9 the learning layer, reconciliation, lab and swing model failed with ArrayMemoryError on the user's PC — [health.py:6-9](/home/user/0.01/BTC_Bot_Live/app/health.py).
- **Hourly jobs bypass the gate.** arena, multi, replay and super start as plain `threading.Thread` every hour, not through `JOBS`, so they are outside the memory reserve and the "not during the money path" rule — [engine.py:3083-3086](/home/user/0.01/BTC_Bot_Live/app/engine.py), [engine.py:1982-1998](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Stale data and staleness pauses in the executor.** Non-urgent orders pause when the Bitstamp price is older than 120 s or the engine plan older than 900 s. A blocked dq record (candles older than 900 s) pauses too. A clock off by more than 30 s blocks entries only — [livebot.py:2642-2680](/home/user/0.01/BTC_Bot_Live/app/livebot.py), [engine.py:2685-2701](/home/user/0.01/BTC_Bot_Live/app/engine.py). The clock is measured from the Date header (±1 s); "without Bitstamp REST there is no measurement, and then no block" — [KNOWN_LIMITS.txt:134-135](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Coin Metrics stale or missing.** On-chain data older than 3 days puts the core in reduced mode, whose "target can drop, 50% -> 25% … because of data, not the market". Only an alert is sent — [engine.py:1050-1065](/home/user/0.01/BTC_Bot_Live/app/engine.py). The real incident: "target 0% instead of 50% on 2026-11-25 and 2026-12-01: everything sold, bought back the next day". The fix covers only the first 2 hours after a start in a new folder — [engine.py:1279-1285](/home/user/0.01/BTC_Bot_Live/app/engine.py). A CERTIFICATE_VERIFY_FAILED on Coin Metrics on the user's PC led to the TLS fix — [CHANGELOG.txt:71-73](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [KNOWN_LIMITS.txt:330-333](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Unknown funding.** When yesterday's Binance funding is missing or partial, "the range buy with real money is closed until it arrives" (`funding_unknown_closes_gate`) — [KNOWN_LIMITS.txt:127-129](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [engine.py:482-490](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Exchange rejects.**
  - The minimum is learned from the reject text "minOrderAmountCcy1/2 … is less than …" and published limits are re-read every 6 h. "A reject in another wording teaches nothing", and the first order after a minimum change is still rejected once — [CHANGELOG.txt:35-36](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [KNOWN_LIMITS.txt:207-208](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - HTTP 429 is retried with a fresh timestamp and a points-per-minute budget. 5xx and timeouts are "unsure" errors; only plain refusals count as refused — [cexapi.py:26-51](/home/user/0.01/BTC_Bot_Live/app/cexapi.py), [cexapi.py:80-101](/home/user/0.01/BTC_Bot_Live/app/cexapi.py), [cexapi.py:143-185](/home/user/0.01/BTC_Bot_Live/app/cexapi.py).
  - After 8 consecutive API failures the executor pauses with a push — [livebot.py:2086-2089](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **Order-read failures and lost orders.** A step whose order read failed sends no new buy (exits go on), with one alert after 10 minutes — [livebot.py:2026-2033](/home/user/0.01/BTC_Bot_Live/app/livebot.py). An order not found becomes "lost" after 120 s (sent/unknown) or 900 s, is cancelled by id, looked up every 60 s, and dropped after 24 h — [livebot.py:2091-2141](/home/user/0.01/BTC_Bot_Live/app/livebot.py), [KNOWN_LIMITS.txt:339-341](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Partial fills and late fees.** A filled order with no fee is re-read up to 3 times — [livebot.py:2114-2120](/home/user/0.01/BTC_Bot_Live/app/livebot.py). The harvest handles partial fills, small lots, budget and selling in parts (9.9.3 C1) — [CHANGELOG.txt:122-125](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt). "A late fee in bitcoin on a buy (fee_ccy BTC) is not handled; only a fee in dollars" — [KNOWN_LIMITS.txt:157](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Harvest churn incident.** "All 85 buy orders of the range harvest were cancelled after about 80 seconds, because the price moved on the border between 3 and 4 lots (47,134$ at 50$) and the lot size flipped; the cap of 40 orders a day ran out in the morning and no buy was left on the exchange." Fixed with a 0.5% sticky band and keeping an order when the cap would not allow a resend — [CHANGELOG.txt:32-34](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [KNOWN_LIMITS.txt:195-197](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Other real-account incidents.**
  - Core minimum-size flip-flops: 10 of 19 core fills were minimum size — [livebot.py:3004](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
  - The core planned 50% of $106 while $34 sat locked in JASMY orders, so harvest buys were refused 20 times a day — [livebot.py:1484-1486](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
  - The enforced exchange minimum was above the published one, so "the core buy was rejected every hour" — [CHANGELOG.txt:35](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt).
- **Halts only warn by default.** In warn mode the bot "keeps trading even when the exchange balance does not match its books, when there is an order it did not send, and when a second copy trades on the same account. In these cases it may buy or sell a wrong quantity or send duplicate orders. The only protection is the warning itself" — [KNOWN_LIMITS.txt:285-287](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [config.example.json:10](/home/user/0.01/BTC_Bot_Live/config.example.json).
- **Second copy.** A second copy is detected only when it sends an order — [KNOWN_LIMITS.txt:353-358](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Locally, `one_instance` blocks a second engine — [engine.py:5746-5757](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **Unverified CEX.IO semantics.** "The real behaviour of CEX.IO was not verified": order-by-clientOrderId, archive time filters, pagination of get_my_orders ("an exchange that ignores the page number and sorts newest first still returns only the first page"), the text of a clear reject, and the maker/taker fee fields — [KNOWN_LIMITS.txt:138-156](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Upgrades and continuity.** A new folder stops the old bot, moves state, keeps real money on and re-points autostart. "The old bot must answer a stop request" — [CHANGELOG.txt:13-14](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [KNOWN_LIMITS.txt:18-19](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). A frozen-file SHA mismatch exits with code 7 before anything trades — [engine.py:381-386](/home/user/0.01/BTC_Bot_Live/app/engine.py). After a restore or a move to another PC, real trading stays off until it is re-confirmed — [KNOWN_LIMITS.txt:366](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The 0.6 GB history store is not backed up and is rebuilt after an upgrade or restore — [KNOWN_LIMITS.txt:201](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).

### Inferences
- Most of the protection lives in the executor and is solid in design. The systemic risk is the shared process: the money path shares one GIL, one heap and one restart with arena, multi, replay, super, the lab (390 rules every bar), the recorder (second-by-second books from 3 exchanges) and the web server. A paper OOM or hang becomes a money outage. The 45-minute stall guard and the 900 s plan-age pause bound the damage, but they also mean up to 45 minutes without a working engine.
- Data-provider outages acting directly on exposure is the most concrete money-losing failure mode on record: two full sell and buy-back days. Only the first 2 hours after install are protected.
- `auto_halt: warn` plus unverified exchange pagination is a latent risk of wrong-quantity orders that the tests cannot rule out.

### Gaps
- The actual number of "money path slow" alerts, undecided bars per day and restart counts since V0.0x live in `state/` (restarts.log, decisions, liveness), which I did not read.
- How long cold startup takes (loading 7.8M rows, the 45-day gap backfill) on the user's PC is not documented.

## Q4. What do the 98 test files and the mutation suite cover well, and what do they miss?

### Takeaway
Coverage is broad and strongly regression-oriented: 98 files, 3,269 checks, 0 failures, about 44 minutes in total. A mock CEX.IO signs requests, injects 429/5xx errors and rejects, and enforces minimums and post-only. An in-process harness gives partial fills and late cancels. Engine functions are tested in-process, and 78 hand-written mutations are all caught. What is missing:
- An end-to-end live order lifecycle against a realistic venue: queue position, partial fills in the mock, latency, replay of recorded CEX.IO books.
- Any run of the real mainloop in the standard suite (the smoke engine is excluded).
- Soak or memory-ceiling tests on a 4 GB profile.
- Mutations on V7, the twin and most of the money path.
- Real CEX.IO semantics.

### Cited Findings
- **Suite result.** `app/test_results.json` (made 2026-12-12 18:36 UTC): 98 files, 3,269 checks, 0 failed, no timeouts. Sum of durations about 2,614 s. Slowest: test_v995 568 s, test_v996 289 s, test_v90 198 s, test_v81_live_harvest 181 s, test_gtd 128 s — [test_results.json](/home/user/0.01/BTC_Bot_Live/app/test_results.json).
- **Test style.** Tests are scripts that print PASS/FAIL, run one per subprocess with a 2,400 s timeout, and are named by release (test_v993_*, test_v9924*, test_v004/5) rather than by component — [run_all.py](/home/user/0.01/BTC_Bot_Live/tests/run_all.py).
- **Mutation suite.** 78 entries, all caught (made 2026-12-12, 1,326 s) — [mutation_report.json](/home/user/0.01/BTC_Bot_Live/app/mutation_report.json). By file: livebot 9, multi 7, replay 5, measure 4, engine 3, authority 3, lessons 3, consensus 3 and others. Each mutation is a hand-picked one-line break run against one named test — [mutate.py](/home/user/0.01/BTC_Bot_Live/tests/mutate.py). The project's own note: "The list was written by hand and covers the new parts … it does not cover V7, real money and the whole arena. A break not on the list was not tested" — [KNOWN_LIMITS.txt:218-219](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Mock exchange.**
  - It checks the signature, keeps one sub-account, and moves price as a scripted sum of sines.
  - `match()` fills the whole remaining quantity at the limit price once the book crosses it (`fill(o, left, p)`), so there is no queue and no partial fill in the matcher.
  - It injects 500s (`fail`), 429s (`do429`, `pub429`, `trades429`), 503 on order reads (`orders_fail`), rejects for minimum, insufficient funds and timestamp, an enforced minimum above the published one, post-only refused with 422, and expireTime formats — [mock_cex.py:1-160](/home/user/0.01/BTC_Bot_Live/tests/mock_cex.py).
- **Partial fills elsewhere.** `hx993.py` runs LiveBot in live mode against an in-process paper venue "with optional partial fills and cancels that land one poll late", taken from the audit reproduction harness — [hx993.py:1-4](/home/user/0.01/BTC_Bot_Live/tests/hx993.py).
- **Engine tests are in-process.** `eng993.py` imports the real engine "without starting its loops" — [eng993.py:1-3](/home/user/0.01/BTC_Bot_Live/tests/eng993.py). About 58 test files touch the engine module (grep).
- **The real mainloop is outside the suite.** `smoke_engine.py` runs it against mock Bitstamp, CEX.IO and web servers, checking that the money plan reaches a shadow account and that a failing paper account or a pre-money failure is alerted. It is "Not part of run_all: it waits for real 5-minute bars (about 8-15 minutes)" — [smoke_engine.py:1-6](/home/user/0.01/BTC_Bot_Live/tests/smoke_engine.py).
- **No long runs in the suite.** One 62-minute long run (7.9) and one 17-minute rerun, "not a 24-hour run" — [CHECKLIST.txt:66-68](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).
- **Upgrade and continuity have tests** (test_v003_continue, test_v001_version, test_v003_lineage, test_v003_basepoint). State reload is tested in test_livebot ("persistence: reload state from disk") (grep of tests/).
- **Testable only on the user's PC.** "The bot was built and tested against mock servers and historical data. Real connections to CEX.IO, Binance and Telegram, Windows itself, and autostart are checked only on your computer" — [KNOWN_LIMITS.txt:160-161](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The execution model was checked "on a simulated book only" — [KNOWN_LIMITS.txt:220-221](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The Windows memory measurement "was not run here (no Windows)" — [CHECKLIST.txt:86](/home/user/0.01/BTC_Bot_Live/CHECKLIST.txt).

### Inferences
- The tests are good at "a fix stays fixed" and at look-ahead and cost mistakes in the research code. They are weak exactly where money is lost in practice:
  - venue microstructure (queue, partial fills, reject wording, cancel races);
  - multi-day lifecycle (target changes, chases repriced every 15 min over 4 h, the 30-order daily cap, restarts with resting orders);
  - resource behaviour on a 4 GB Windows box.
  The churn incident (85 cancels in a morning) is the kind of bug a multi-hour replay against recorded prices would have caught.
- The mutation score of 78/78 overstates protection of the money path. Only 12 of 78 mutations touch livebot or engine, none touch the twin (`make_rt`/`decide_rt`) or `live_plan_one`, and the list is hand-picked rather than generated.
- The recorder already captures CEX.IO books and trades on the user's PC. That is the raw material for a replay venue, but no test consumes it.

### Gaps
- I did not run the suite or measure line coverage (no coverage tool output is shipped), so per-module coverage numbers are unknown.

## Q5. Which engineering changes would most raise real-money performance or reliability, and what could be frozen or retired without losing anything that passed a test?

### Takeaway
What most limits the goal, ranked:
1. No validated edge beyond V7, so 3 of the 5 headline areas cannot rise from code.
2. Account size against the exchange minimum.
3. Hot-loop fragility on 4 GB.
4. Unvalidated money channels: the one-decision route is real by default, and the harvest runs on real money while R3 fails.

The highest-value changes are mostly subtraction:
- Split a small money kernel process from the research and UI process.
- Drop D, V3-V6 and the research jobs from the per-bar loop.
- Make the one-decision route paper (or votes only from sources that passed tests).
- Move the harvest to shadow while R3 fails, and make a hold-on-data-outage rule that is pre-registered and tested.
- Build a replay venue from the bot's own CEX.IO recordings, add soak and memory tests and an external dead-man alert.
- Collapse the ~112 safety switches into code.

Arena, multi, futx, margin live, the scenario engine, analog/analog2, gbm28, learn28, the lab's 390 rules and most display forecasts have no passed test tied to money and could be frozen or moved offline.

### Cited Findings
- **The rating formula caps code-only progress.**
  - Execution: up to 10 from no churn, measured fee and matching books.
  - Allocation: 7 × the share of capital in routes whose test holds, plus 3 if the core can trade.
  - Prediction: 2 base + 2 per alive source + 2 for R24 + up to 2 for magnitude.
  - Learning: 3 × jobs alive + up to 3 for promoted lessons + 4 for any loop candidate.
  - Profit: 2 until 30 live days, then 5 + 2.5 × t against V7 without interest.
  - The headline is the mean of these five, with target 8 — [scorecard.py:390-437](/home/user/0.01/BTC_Bot_Live/app/scorecard.py).
- **No validated alternative to V7 exists.**
  - "Of 74 tests 9 passed, and only two of them on profit: the harvest and the short at half size (needs a margin key)" — [KNOWN_LIMITS.txt:322-324](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Direction for a day, week or month: no forecast passed — [KNOWN_LIMITS.txt:60-61](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - "Today there is no candidate in the loop" — [KNOWN_LIMITS.txt:33](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Arena: 8,536 accounts over 2,876 days, no champion; the meta engine without the judge lost 67.2% while holding gained 608.7% — [KNOWN_LIMITS.txt:228-231](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - The 28-frame learner: "no frame is alive" — [KNOWN_LIMITS.txt:182-183](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - The realizable-percentage grid: "no realizable percentage in any frame" — [KNOWN_LIMITS.txt:175-181](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - The CEX.IO-minute grid: "not a single cell alive" — [KNOWN_LIMITS.txt:202-206](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Short lab rules: "0 of 386 passed" — [KNOWN_LIMITS.txt:56](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
  - Scenario planner C13: did not pass, stays in shadow — [CHANGELOG.txt:77-79](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt).
- **What did pass is mostly display-only:** R53 (1 h and 4 h range), R52b, R52c (F4), R6b, R24/R24b/R25b, R41, the DVOL 30-day band (C11, "weak evidence"), and HAR magnitude (vault t=5.6, "changes no order") — [CHANGELOG.txt:5-7](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [CHANGELOG.txt:134-137](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt), [KNOWN_LIMITS.txt:7-8](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [KNOWN_LIMITS.txt:42-44](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Conflicting status for V8.** The V8 candidate's docstring says it "Passed its pre-registered test on 2026-11-11" — [v8cand.py:1-7](/home/user/0.01/BTC_Bot_Live/app/v8cand.py). KNOWN_LIMITS says "V8 failed R1 beforehand", so the loop will never call it a candidate — [KNOWN_LIMITS.txt:13-14](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Account size against the exchange minimum.** "With less than about 50$ for the core, most of V7's steps cannot be executed precisely". The exchange minimum is about $12 — [KNOWN_LIMITS.txt:283-284](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The harvest budget comes out of the core's equity, so "the real core is smaller than the twin's in the same ratio" — [KNOWN_LIMITS.txt:329](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The core's equity excludes the harvest's own money — [livebot.py:1478-1488](/home/user/0.01/BTC_Bot_Live/app/livebot.py).
- **Fee asymmetry in the bench.** Paper V7 is charged 0.15% and 0.25%, while the account's measured maker fee is 0%, and "your saving on fees counts in your favour" — [KNOWN_LIMITS.txt:2-4](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). Maker-first core execution was measured at about 4 bp per trade — [CHANGELOG.txt:11-12](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt).
- **No incremental V7.** The engine "that computes only what is new" is not built for V7: "it is a change in the heart of V7 and needs its own long identity test" — [KNOWN_LIMITS.txt:291](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt), [KNOWN_LIMITS.txt:317-319](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The bar cache and merge buffer already removed some copies — [engine.py:814-863](/home/user/0.01/BTC_Bot_Live/app/engine.py).
- **The ladder and the authority cannot lift anything today.** The ladder can only raise the harvest, which is far from candidacy (-64 points), so "the ladder will probably not raise anything soon" — [KNOWN_LIMITS.txt:301-303](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). With no candidate, the authority mostly "shrinks and moves (harvest to core), it does not grow" — [KNOWN_LIMITS.txt:33](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).
- **Rejected and failed risk rules.** Blocking entries in a drawdown (dd_block) turned $497,331 into $16,739 in the twin since 2016 and stays off — [KNOWN_LIMITS.txt:70-73](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt). The six pre-registered 9.9.3 rules all failed and are off — [KNOWN_LIMITS.txt:74-78](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt).

### Inferences
Concrete changes, by expected effect on real money and reliability:
1. **Make the money kernel its own process (biggest reliability win).** Put the data feed, prep (core_E, on-chain, funding), the V7 twin, `live_plan_one` and the LiveBot executor and venue in a process of about 8k lines including frozen, with its own memory budget, watchdog and restart. Research, paper, UI and recorder go in a second process that reads the kernel's snapshots and decision log. A paper OOM, hang or import error can then no longer stop or slow the money path, and the 45-minute stall exposure shrinks.
2. **Strip the hot loop.**
   - Run D, V3, V4, V5 and V6 daily or retire them; the bot itself classes them as copies of V7.
   - Keep paper V7 (the bench) and the twin per bar, and move the controls and V8 to daily.
   - Move lab_step, rc99_loop, the scenario engine, the fill audit, mtf and planner work off the bar.
   - Route arena, multi, replay and super through `JOBS`, or retire them.
   - This attacks the documented 96-171 undecided bars a day and the "4GB borderline" note without touching frozen code.
3. **Remove the unvalidated money channel.** Set `one.mode='paper'` by default, or at minimum exclude sources marked failed (analog_*, scen*) and give failed records zero weight. The rule should be "money only after a pre-registered pass".
4. **Handle data degradation explicitly.** When the on-chain mode turns "reduced" or funding is unknown, hold the last full-data core target instead of letting a provider outage trade. Pre-register this and test it against the reduced-mode behaviour first, because it changes money behaviour. The 2026-11-25 and 2026-12-01 sell and buy-back days are the evidence.
5. **Put the harvest on real money only while R3 holds.** Use the authority's 'lower' action or the existing "move harvest to shadow" button. This also lifts the allocation area: misallocated_usd goes to 0 and the core gets its equity back. The trade-off is giving up the one sleeve that once passed a profit test, which is the user's call.
6. **Build a replay venue from the user's own CEX.IO recordings.** Model queue position, partial fills, the reject wording seen in production, cancel latency and the 30-order and 40-order daily caps. Run the engine-to-executor lifecycle over days of compressed time in CI, and run `smoke_engine` in the release gate.
7. **Add soak and memory tests** of 24-72 h with a 3 GB ceiling assertion on a 4 GB Windows-like profile. The only long run so far (62 min) used 2.9-3.8 GB.
8. **Add external monitoring.** A tiny separate watchdog (or Telegram dead-man) that alerts when the decision log or executor heartbeat goes stale, plus a daily money-path SLO line (money_s p95, undecided bars, restarts, memory peak).
9. **Collapse the switches.** Freeze the 112 default-on safety switches into code after a soak period and delete their off branches. Keep only the user-facing policy settings.
10. **Slow down releases to match evidence windows.** Batch changes. Never ship more than one money-path change per live evaluation window.

Freeze or retire candidates, with nothing passed tied to money:
- Freeze and move offline: arena, arenadata, arenax, multi, coins, futx and ideas (no champion in 8 years; the account cannot trade futures).
- Remove the margin live stage (the API has no open action).
- Freeze the scenario engine as research only (C13 failed): scen, scenlive, scenpaths, scenrun, scensim.
- Keep as offline research jobs, not live sources: analog, analog2, gbm28 and learn28 (all failed or not alive), plus tf28, measure, candlex and gapaudit (no realizable percentage).
- lablive and labk (390 rules, 0 of 386 short rules passed) and brainshadow, localbrain, aibrain, mtf, planner, portfolio, tradeplan, steps, targets and playbook (no passed money test).
- Keep: frozen V7 and the twin, the executor, cexapi, the risk gates, fee measurement, flows and holds, the decision log, backup and continuity, plus R53 and DVOL ranges and HAR magnitude as display.

### Gaps
- The expected money effect of each change cannot be quantified from code. Item 4 especially needs a pre-registered backtest.
- Whether the user wants the harvest kept for non-statistical reasons is unknown.
- The retire list should be cross-checked against the other researchers' strategy and learning notes in this folder (strategy_landscape.md, learning_systems.md) before final recommendations.
