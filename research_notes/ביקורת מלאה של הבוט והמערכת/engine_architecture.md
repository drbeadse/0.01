# Architecture, engine and operations audit of BTC_Bot_Live (V0.09)

Scope: `app/engine.py` (6,582 lines), `app/livebot.py` (3,811), `upgrade.py`, `lineage.py`, `basepoint.py`, `health.py`, `guardian.py`, `tools.py`, `checkrun.py`, `atomicio.py`, `decisions.py`, and how the 145 `app/*.py` modules are wired. Everything was read in place; no file was changed and nothing under the private export folder was opened.

Conventions:
- Sources are repository paths with line numbers (`app/engine.py:3169` = `/home/user/0.01/BTC_Bot_Live/app/engine.py`, line 3169). Line numbers are from the V0.09 tree on 2026-12-13.
- Each finding has an ID (F1 to F48) and: severity (Critical/High/Medium/Low), **verified** (read in the code) or **suspected** (the code path is real but the trigger was not reproduced), the failure scenario, the fix, and how to test it.
- Public sources: web access in this session was mostly blocked (docs.python.org and lwn.net did not resolve), so the few public references are search results and are marked as such.

Module map in one paragraph: `engine.py` imports 131 of the 145 app modules at load (`app/engine.py:18-41,151-152`); 137 can be reached from it. Only 7 cannot: checkrun, eth, evaluate, guardian, learner, market, replayvenue. The real-money executor `livebot.py` imports only 5 app modules (cexapi, consent, execution, harvest, macro), measured with an import-graph script over `app/*.py`. So the executor is already almost self-contained. The engine is the monolith: one process runs the HTTP UI, data ingestion, the daily prep, the per-bar money path, about 10 paper accounts, about 40 research jobs, and the startup migrations.

---

## 1. Data flow from market data to orders, and where the plan can be stale, partial or inconsistent

### Takeaway
The money path is: Bitstamp WebSocket and REST minutes → `merged()` minute frame → daily `prep()` → per bar `light_I` and forecast → `dq_record`, surprise, market state, Risk Authority → `live_plan()` → `live_plan_one()` → `LiveBot.set_plan()` → executor `step()` every 10 s → CEX.IO. A failure *before* the plan, or of the whole plan, is handled well: it is alerted as `pre_money`/`live_plan`, and the executor pauses non-urgent orders after 15 minutes. But most *safety sub-inputs* fail **open** and silently: the data-quality record, the Risk Authority, the on-chain hold, lessons, allocator caps. Derived inputs from other threads carry no age check. The executor holds its lock across network calls, which can stall plan delivery.

### Cited Findings
**Data-flow map (verified)**
- Ingestion: the WS thread writes trades into `live{}` under `LOT` and stamps `S['last_trade_rx']` ([app/engine.py:361-412](app/engine.py)). Each bar it re-fetches the last 20 minutes from REST, then `persist()` rewrites `data/live_1min.csv` in full, atomically ([app/engine.py:3127-3133, 350-352](app/engine.py)).
- Bar clock: a bar is processed 20 s after it closes. `SF.clear(); cycle_start(bar)` starts a cycle id that every plan carries ([app/engine.py:3121-3125, 2878-2880](app/engine.py)).
- Daily prep: `prep()` runs on the first bar of a new UTC day or after an on-chain source switch ([app/engine.py:3139-3141, 1203-1216](app/engine.py)). README says it took 141-334 s on the user's PC before the walk cache and 17-35 s after ([README.txt:178-179, 778-779](README.txt)).
- Money section: `light_I` and the 1-day forecast run outside any try; then dq, surprise, state and risk run each in its own try (log only); then `live_plan` ([app/engine.py:3166-3196](app/engine.py)).
- `live_plan_one` per spot account runs `decide_rt`, the frozen V7 rebuilt with a funding gate by source patching ([app/engine.py:451-465, 538-559](app/engine.py)). Around it: on-chain hold, AI / champion / "one decision" overrides, swing, short twins (hourly), decline plan, experiment, allocator; then `set_plan` and an append to `history_twin.csv` ([app/engine.py:1377-1454](app/engine.py)).
- Executor: `run()` calls `step()` every `poll_sec=10` ([app/livebot.py:2176-2181, 37](app/livebot.py)). `step()` reads quote → `_sync` → cancels → balances → flows → `_guards` (plan age, feed age, dq pause, price check) → kill switch → harvest → core/bid/swing/lab → chases → `_short` → equity log → publish → `save()` ([app/livebot.py:2183-2250](app/livebot.py)).

**Findings**
- **F1 High, verified: safety inputs fail open without an alert.** `dq_record`, `SMC.step` (market state) and `risk_run` are each wrapped in `try/except: log(...)` ([app/engine.py:3169-3170, 3176-3179](app/engine.py)). On an exception the plan simply lacks `dq`/`state`/`risk`. The executor treats a missing field as "no block" (comment "A missing or broken field changes nothing", [app/livebot.py:1642-1647](app/livebot.py); dq read "defensively", [app/livebot.py:2932-2936](app/livebot.py)). *Scenario:* `funding_counts()` or `clock_offset()` raises after a pandas upgrade → the stale-candle pause (`dq_candles_max_s` 900 s) never fires and the Risk Authority's `block_entries` is lost. The only trace is a log line: no `stage_fail`, no Telegram. *Fix:* fail closed. On an exception, set `dq={'blocked':[{'k':'dq_error'}]}` and `risk={'block_entries':True,'why':['risk authority failed']}`, and call `stage_fail(..., money=True)`. *Test:* monkeypatch `dq_record`/`risk_run` to raise; assert `plan['dq']['blocked']` is not empty, the executor sends no buy, and a Telegram message is queued.
- **F2 High, verified: the on-chain hold fails open to the "sell everything" target.** `try: tg_,hold_=oc_hold(...) except: log(...)` keeps the reduced-mode target ([app/engine.py:1392-1394](app/engine.py)). `oc_hold` reads and writes `state/core_hold.json` via `rjson`/`wjson` ([app/engine.py:1358-1375](app/engine.py)). On Windows, `os.replace` fails with WinError 5/32 when antivirus or the Explorer preview holds the file; the retry gives up after about 2 s ([app/atomicio.py:33-52](app/atomicio.py)). *Scenario:* Coin Metrics is 3+ days stale (mode 'reduced') and `core_hold.json` is locked → `oc_hold` raises → `tg_` is the reduced target (0% on 25.11/1.12 per the comment at [app/engine.py:1391, 1380-1382](app/engine.py)) → the real core sells everything. That is exactly the incident the guard was added for. *Fix:* split read from write, so a failed write never discards the computed hold. On any exception keep yesterday's real target (`LVB.st['core']['target']`) and alert. *Test:* mode 'reduced', a stored full target, `wjson` patched to raise → assert `twin.core_target` equals the stored target.
- **F3 Medium, verified: plans can be silently partial, and nothing marks how complete a plan is.** Each sub-part is try/log: lab targets ([app/engine.py:1316-1317](app/engine.py)), allocator ([app/engine.py:1449-1450](app/engine.py)), experiment, decline, short twins, swing. `x28_extra()` returns `{}` on error, which drops the lessons' entry blocks and size factors ([app/engine.py:5310-5333](app/engine.py)). The executor also swallows lesson-block, lesson-size and allocator-cap errors with `except Exception: pass` ([app/livebot.py:1678-1682, 1731-1735, 1741-1746](app/livebot.py)). *Scenario:* a promoted lesson that blocks harvest entries silently stops blocking after a JSON error in `state/measure/summary.json`. *Fix:* the plan carries `parts={name:'ok'|'failed'|'absent', as_of}`. The executor applies a per-part policy: fail closed for dq, risk, lessons and enforced alloc/state; ignore display parts. *Test:* a property test over random subsets of failing parts: no buy is larger than the fail-closed policy allows.
- **F4 Medium, verified: there is no plan-age pause when no plan ever arrived, and a disabled twin path is silent.** `_guards` pauses only when `plan_at is not None` ([app/livebot.py:2927-2931](app/livebot.py)). If `SIMRT` is None (the source patch failed, [app/engine.py:464-465](app/engine.py)), `live_plan` is skipped entirely but `money_ok` stays True and `decision_time` is set as if the bar had been decided ([app/engine.py:3184-3197](app/engine.py)). Today the core and bid do nothing without a twin, and the harvest sends no buy without `vol` ([app/livebot.py:2710, 2755](app/livebot.py)). So this is latent, not active. *Fix:* when `SIMRT is None`, call `stage_fail('live_plan',...,money=True)` and set `money_ok=False`. In the executor, treat "no plan N minutes after start" as stale. *Test:* force `SIMRT=None`; assert the page error, the Telegram alert, and no `decision_time`.
- **F5 Medium, verified: derived money inputs have no freshness check.** `auth_harvest` reads `P9.st['now']['probs']`, written hourly by `brain_shadow_job` in a JOBS thread, with no timestamp check ([app/engine.py:4521-4528, 3484-3490](app/engine.py)). `one_route` uses a consensus board cached 300 s and LOOP verdicts ([app/engine.py:2075-2096, 2392-2399](app/engine.py)). The lessons come from summary files with no age check ([app/engine.py:5310-5333](app/engine.py)). The swing signal is the only one with a 3-hour age check ([app/livebot.py:3556-3559](app/livebot.py)). *Scenario:* the `brain_shadow` job dies (`tries=0`, [app/engine.py:3370](app/engine.py)) → the harvest gate under authority runs on a probability that is days old. *Fix:* every derived input carries `as_of` and `max_age`; a stale input counts as a failed part (F3). *Test:* freeze the clock, age `P9 now` past 2 h, and assert the gate falls back to D's frozen gate.
- **F6 Medium, verified: the executor holds its lock across network I/O, so plan delivery waits on CEX.IO.** All of `step()` runs inside `with self.lock:`, including `quote()`, `_sync()`, `balances()`, places and cancels ([app/livebot.py:2183-2250](app/livebot.py)). The CEX.IO timeout is 15 s per call ([app/cexapi.py:120](app/cexapi.py)). `set_plan` takes the same lock ([app/livebot.py:1539-1540](app/livebot.py)), and `live_plan` calls it per account in sequence ([app/engine.py:1319-1321](app/engine.py)). *Scenario:* CEX.IO is slow → one step holds the lock 30-90 s → the bar's `money_s` exceeds 60 s (alert at [app/engine.py:2885-2893](app/engine.py)), the next account's plan is late, and the page and the `risk_run` on-demand injection ([app/engine.py:3005-3010](app/engine.py)) block. *Fix:* hand the plan over without the lock (assign `self._next_plan` atomically and adopt it at the start of the step). Do network calls outside the lock: snapshot → I/O → apply under the lock. *Test:* a mock venue that sleeps 20 s in `quote()`; assert `set_plan` returns in under 50 ms.
- **F7 Medium, verified: the guardian counts a bar whose money path failed as decided.** `last_decision` accepts `status in ('ok','partial')` ([app/guardian.py:43-48](app/guardian.py)). `cycle_end` writes 'partial' when any stage failed, including `live_plan` ([app/engine.py:3455](app/engine.py)), even though the record holds `money_ok` ([app/engine.py:2932-2935](app/engine.py)). *Scenario:* `live_plan` fails every bar while the paper accounts run → the guardian never sees a stall. Only the executor's own 900 s plan-age pause protects. *Fix:* the guardian requires `money_ok is True`. *Test:* write 25 minutes of `partial`/`money_ok=False` lines; assert the guardian cancels the risky buys.
- **F8 Medium, verified: the guardian's heartbeat shares a thread with about 15 unrelated tasks.** `heartbeat_loop` writes `heartbeat.csv`, then sleeps, then runs liveness, opps, the backup schedule, ops ping, governance, venue meta, venue health, twins, perf restart, the AI-supervisor schedule and the SLO. The stall guard sits at the end of the same loop ([app/engine.py:2821-2863](app/engine.py)). *Scenario:* `venue_health_hourly` hangs on the network → no heartbeat for 20 minutes → the guardian cancels resting buys of a healthy engine ([app/guardian.py:106-114, 116-140](app/guardian.py)) → the executor places them again → extra churn and fees. *Fix:* a dedicated heartbeat thread that writes only the heartbeat and an executor `last_step_ok` stamp; move the other tasks to a scheduler with timeouts. *Test:* inject `sleep(1500)` into `venue_health_hourly` and assert the heartbeat continues.
- **F9 Medium, verified: a NameError in the paper section skips the rest of the bar for a day.** `except PaceSkip: V5v=c5+b5_*px` and `V6v=c6+b6_*px` use locals that exist only after a successful run in this process ([app/engine.py:3296, 3316](app/engine.py)). D, V3 and V4 guard with `'v4' in PXD` ([app/engine.py:3242, 3267](app/engine.py)); V5 and V6 do not ([app/engine.py:3287-3289](app/engine.py)). *Scenario:* after a restart, V5 fails once after `pr['v5_trips']` was cached → the following bars raise `PaceSkip`, then a NameError → the outer handler skips V7, `CUR.update`, the history files, the planner, and the daily `loop`/`expect`/`brain`/`learner` jobs until the next prep. The money path is unaffected (it ran earlier). *Fix:* keep the V5/V6 numbers in `PXD` and guard like V4. *Test:* make `decide_v5` raise once; assert the next bars still run V7 and update `CUR`.
- **F10 Low, verified: dead branch in `live_plan_one`.** `elif LVB.name=='main' and AIB.st['authority'].get('on')` ([app/engine.py:1419](app/engine.py)) can never run after `elif LVB.name=='main':` ([app/engine.py:1415](app/engine.py)), so `ai_off_why` is never set. *Fix:* reorder or delete. *Test:* a unit test on the plan with authority on and AI off.
- **F11 Medium, verified: the shared state `CUR` goes stale after a paper-V7 failure, and readers do not check its age.** A paper-V7 failure raises and aborts the rest of the bar ([app/engine.py:3339](app/engine.py)), so `CUR.update(m,pr,I,F,day,r7)` ([app/engine.py:3340](app/engine.py)) is skipped. Readers such as `super_bars` ([app/engine.py:2148-2158](app/engine.py)), `brain_shadow_job` harvest inputs ([app/engine.py:3487](app/engine.py)) and `one_daily` ([app/engine.py:2066-2073](app/engine.py)) never check how old it is. *Fix:* add `CUR['bar']` and have readers check the age.
- **F12 Medium, verified: the executor is coupled to the paper V7 for the margin target.** When there is no main twin, the margin window falls back to the paper V7's newest target, read from `S['v7']` ([app/engine.py:1324-1330](app/engine.py)). The comment explains that it belongs to the next decision, so the code only reads an existing lock. The money path for margin therefore depends on a paper account computed later in the same bar, from the previous bar.

### Inferences
- The highest-value fixes for real money are F1 and F2 (fail-closed safety inputs) and F6 (no lock during I/O). They are small, local changes that fit the codebase's habit of putting each change behind an `engine_safety`/`safety` switch.
- Consistency inside one executor step is good: `set_plan` and `step` share one lock, so a step always sees one plan. The risks are freshness and completeness, not torn plans.

### Gaps
- Real `money_s` distributions per stage live in the user's `state/decisions/*.jsonl` (private export, not opened), so the F6 lock-wait share could not be measured.

---

## 2. Over-built: work every bar, hour or day with no path to money; frozen features still computed; CPU and memory on a 4 GB PC

### Takeaway
By default only about 20 modules can change a real order: the frozen V7 twin, prep and harvest inputs, risk, dq, on-chain hold, lessons when promoted, the R3 harvest test, and the executor's 5 modules. More than 110 of the 145 modules are research, UI or paper, yet they share the process, the GIL and the 4 GB with the money path. The largest costs: (a) full-history V7 simulations on every bar (paper V7 plus one twin per account, plus two short twins per account each hour inside the money path); (b) the arena, frozen by switch, still replayed every hour for up to 600 s through `replay_job`; (c) raw threads that bypass the memory-aware job scheduler.

### Cited Findings
- **F13 High (performance), verified: full-history recomputation on every bar.** Paper V7 `decide_v7` runs every bar with no pace or daily gate ([app/engine.py:3317-3333](app/engine.py)). D, V3-V6 and the controls are daily under `paper_daily` ([app/engine.py:2910-2921](app/engine.py)). Each account's real twin `decide_rt` runs every bar: it reads the funding CSV, rewrites the pinned CSV, computes a rolling median, and simulates from launch ([app/engine.py:538-559](app/engine.py)). KNOWN_LIMITS says the engine "recomputes all the minute history (about 7.8 million rows) every 5-minute bar"; on a 4 GB PC this left 96-171 of 288 bars a day undecided, caused crashes, and "8GB is needed" ([KNOWN_LIMITS.txt:336-338, 327-328](KNOWN_LIMITS.txt)). *Fix:* an incremental twin. Keep the simulator state bar to bar, or compute the daily target once per prep and only the intraday range-buy window per bar; verify bit-identical against the full run on history, as the doc itself says is needed. Move paper V7 to `paper_daily`, with intraday marking only. *Test:* a replay of 30 days of minutes comparing the full and incremental twins (every order, every target).
- **F14 Medium, verified: short twins run inside the money path for advice only.** Once an hour per account, two more `decide_rt(..., short=.5)` simulations ([app/engine.py:1428-1436](app/engine.py)) produce `sh['paper']` values. The spot executor only turns the short window into a message ([app/livebot.py:3656-3667](app/livebot.py)). *Fix:* move them to a daily job after the plan is delivered. *Test:* assert `money_s` on the hour bar equals other bars, within noise.
- **F15 High (CPU), verified: the frozen arena still runs every hour.** `replay_job` checks only `ES('replay')` (default True), not `FRZ('arena')` ([app/engine.py:2235-2246](app/engine.py); config `replay.budget_s=600` in [config.example.json](config.example.json)). `Replay.step` calls `arena_run`, which steps a full `arena.Arena` day by day for up to `budget_s` seconds every hour until it reaches the vault ([app/replay.py:21, 153-173, 213-230](app/replay.py)). It runs on `BHX['h']`, the full hourly history since 2013 built by `brain_shadow_job` ([app/engine.py:3477-3483](app/engine.py)). FREEZE says the arena is frozen because "hundreds of rules every hour cost CPU and memory on a 4GB computer" ([app/engine.py:125](app/engine.py)). *Fix:* gate `replay_job` (and `gate_arena`) on `FRZ('arena')`, or delete the arena replay. *Test:* with the freeze on, assert `state/replay.json` does not grow in `arena` rows.
- **F16 Medium, verified: `super_job` is not frozen and runs outside job control.** It runs daily: `superaudit`, PIT snapshots, `execmodel`, `regime`, and the arena on coins (gated) ([app/engine.py:2164-2210](app/engine.py)). It is gated only by `ES('super')` (default True per [config.example.json](config.example.json)) and runs in a raw thread.
- **F17 Medium, verified: raw threads bypass the memory-aware scheduler and the money-path wait.** Every hour the main loop starts `threading.Thread` for arena, multi, replay and super, plus JOBS `brain_shadow`/`rc99_hourly` with `exclusive=False` ([app/engine.py:3368-3371](app/engine.py)). `lab_step` runs every bar with `exclusive=False` ([app/engine.py:3344](app/engine.py)). Only exclusive JOBS wait for `money_busy()` and use the memory estimates `EST_MB` ([app/health.py:282-289, 108-110](app/health.py)). These threads start right after an hour bar's money path and overlap the next bar's. *Fix:* all background work goes through one scheduler with memory estimates, a money-path wait and per-job timeouts. *Test:* count threads per hour in a soak run; there are soak and smoke scripts already ([tests/soak_engine.py](tests/soak_engine.py)).
- **F18 Medium, verified (count) and inference (CPU): the inventory of work with no default path to money.**
  - Every bar: paper V7 (F13); `tradeplan_now`; MTF predict and log every bar, with a full `MT.train` inside the main loop on the first bar of each prep ([app/engine.py:3406-3414](app/engine.py), "forecast only"); fill audit ([app/engine.py:3416-3425](app/engine.py)); `lab_step` (390 paper rules per [app/liveness.py](app/liveness.py) 'lab'); `rc99_loop`, plus `loop_tick` every 3 s ([app/engine.py:1954-1961](app/engine.py)); 5-7 history CSV appends.
  - Hourly: 1h/4h range forecasts on 5 years of 5-minute bars, plus ACI and the prediction log, "never traded" ([app/engine.py:3376-3391](app/engine.py)); the planner and scoreboard, "never fed back into trades" ([app/engine.py:3392-3405](app/engine.py)); `brain_shadow`, AI and local brains, P9 ([app/engine.py:3475-3515](app/engine.py)).
  - Every 4 h: `swing_job`. The swing sleeve trades real money only with `safety.swing_real` (default False, [app/livebot.py:3564-3567](app/livebot.py)).
  - Daily: 6 control accounts plus the V8 candidate ([app/engine.py:3344-3364](app/engine.py)); expect, brain, loop, markouts, venue_agg, obmodel, reconcile, learner, lab_job, eth ([app/engine.py:3398-3403, 3427-3438](app/engine.py)).
  - Always on: recorder (Bitstamp, Binance, CEX.IO, liquidations; 20 GB budget), collector, aware, news, snapshots, x28 scheduler (9 jobs, [app/engine.py:5239](app/engine.py)), AI supervisor hourly ([app/engine.py:2850-2851](app/engine.py)).
  - The lab sleeve has `lab_rules=[]` by default ([app/livebot.py:44](app/livebot.py)); allocator and market state run in shadow (`enforce` False in config).
- **F19 Low, verified: plan fields that the executor never uses.** `plan['realizable']` is built every bar ([app/engine.py:5330](app/engine.py)) and used 0 times in `livebot.py` (grep). `plan['decline']` is display only ([app/livebot.py:3738](app/livebot.py)); `plan['stamp']` only goes into order metadata ([app/livebot.py:1822-1827](app/livebot.py)). *Fix:* move them to a UI cache.
- **F20 Medium, verified: frozen parts are still constructed and still watched.** `SCNL.Live` is constructed at import with its paper simulator ([app/engine.py:861-866](app/engine.py)), although `scen_bar` is frozen (its shadow returns early because `bars` is None, [app/scenlive.py:47-49](app/scenlive.py)). The arena module is imported at load ([app/engine.py:152](app/engine.py)). The liveness watcher expects `arena` and `multi` to be alive ([app/liveness.py:PARTS](app/liveness.py)); `liveness_off()` excludes only scen and lab ([app/engine.py:2739-2743](app/engine.py)) → probably false "stopped" Telegram alerts for frozen parts (suspected trigger: after 2 hours uptime, [app/liveness.py:66-78](app/liveness.py)). *Fix:* derive imports, construction and liveness from `FREEZE`.
- **F21 Medium, verified: memory peaks in backup and restore.** `make_backup` builds the whole zip in a `BytesIO`, reading each file fully ([app/tools.py:87-123](app/tools.py)). The daily auto backup includes 2 days of recordings ([app/tools.py:19, 232-243](app/tools.py)). A restore loads the pending zip **and** builds a full before-restore backup with keys and 14 days of recordings in RAM ([app/tools.py:164-174](app/tools.py)). *Fix:* write the zip straight to a file (`zipfile.ZipFile(path,'w')`) and stream with `z.write(path)`. *Test:* run under a memory cap of 200 MB with a 1 GB recordings folder.
- **F22 Low, verified: decision-log reads parse whole months.** `DecisionLog.read` parses the full monthly JSONL each time ([app/decisions.py:56-65](app/decisions.py)), and it is called on every safety page view ([app/engine.py:3021-3023](app/engine.py)). `slo_daily` scans the month file daily ([app/engine.py:2779-2785](app/engine.py)). *Fix:* read only the tail, as the guardian does ([app/guardian.py:36-50](app/guardian.py)).
- Memory figures from the repository: one analog run took the process to about 900 MB ([KNOWN_LIMITS.txt:132-133](KNOWN_LIMITS.txt)); `evaluate.py` peaks near 1.9 GB but is not run by the engine ([KNOWN_LIMITS.txt:136](KNOWN_LIMITS.txt)); job estimates are learner 1200 MB, measure28 900, research28 800, allhz_build 700 ([app/health.py:108-110](app/health.py)); one heavy slot below 12 GB of RAM ([app/health.py:349](app/health.py)).

### Inferences
- The minute frame alone is about 7.8 M rows × (5 float64 + int64 index) ≈ 375 MB. The 5-minute frame is about 1.56 M rows. Each V7-style simulation allocates arrays over the 5-minute frame. On a 4 GB Windows PC, the engine plus Python, pandas and numpy plus one heavy job (700-1200 MB) leave little room. That matches the documented undecided bars.
- Rough count: by default, more than 110 of the 145 modules (over 75%) have no route to an order. Separating them from the money path matters more than tuning any one of them.

### Gaps
- The CPU seconds per stage (`CYC['stages']`) on the user's PC are in the private decision log; the per-feature CPU split above is structural, not measured.

---

## 3. Error handling: silent handlers, and which ones sit on the money path

### Takeaway
`engine.py` has 578 `except` clauses: 185 are exactly `except Exception: pass`, and 248 have a body of `pass`/`return`/`continue` on the same line. `livebot.py` has 131, of which 29 are `except Exception: pass` and 64 are single-line pass/return/continue. On the money path the worst are: the executor's `run()` loop, which only logs (a step that fails forever is invisible), the fail-open safety inputs (F1-F3), and the swallowed fee/cost record.

### Cited Findings
- **F23 counts, verified (grep):**

  | File | `except` lines | `except Exception: pass` | Single-line pass/return/continue |
  |---|---|---|---|
  | engine.py | 578 | 185 | 248 |
  | livebot.py | 131 | 29 | 64 |
  | upgrade.py | 35 | 16 | not counted |
  | tools.py | 24 | 13 | not counted |
  | guardian.py | 15 | 8 | not counted |
  | lineage.py | 30 | 7 | not counted |
  | health.py | 13 | 5 | not counted |
  | margin.py | 21 | 3 | not counted |
  | basepoint.py | 7 | 3 | not counted |
  | loop.py | 13 | 0 | not counted |
- **F24 High, verified: the executor fails silently in a loop.** `LiveBot.run` catches any step exception and only logs it ([app/livebot.py:2176-2181](app/livebot.py)). `_guards(q)` is called outside any try inside `step` ([app/livebot.py:2219](app/livebot.py)), so a persistent error there aborts every step: no core, no harvest, no chases, no `save()`, no `_publish()`. Nothing in engine, health or liveness checks executor step success (grep for a step stamp found none). The page then shows the last published status as if it were current. *Fix:* count consecutive step failures; after 3, send Telegram, set `status['executor']='failing'` and write `state/live/step_ok` with the time of the last good step; the guardian and the page check it. *Test:* patch `_guards` to raise; after 3 steps assert the alert and the status flag.
- **F25 Medium, verified: silent passes on the executor's money path.**
  - Lesson block ([app/livebot.py:1682](app/livebot.py)) → an entry is allowed.
  - Lesson size ([app/livebot.py:1735](app/livebot.py)) → full size.
  - Allocator cap ([app/livebot.py:1746](app/livebot.py)) → no cap.
  - The fill's cost/fee record in `_apply_fill` ([app/livebot.py:1985-1990](app/livebot.py)) → the measured-fee evidence is lost without a trace (the fee model reads `costs`, [app/livebot.py:421-445](app/livebot.py)).
  - `_adopt_manual` in `_core` ([app/livebot.py:3307-3308](app/livebot.py)); `_scen` ([app/livebot.py:3432-3433](app/livebot.py)).
  - *Fix:* the first three fail closed (F3 policy); the fee record logs and counts errors. *Test:* inject exceptions; assert a block and a counter.
- **F26 Medium, verified: engine silent passes near the money path.** `oc_expire` at each bar start ([app/engine.py:3135-3136](app/engine.py)); `px_feed_once` ([app/engine.py:2729-2737](app/engine.py)), where a failure stops `px_live` and the executor's feed pause then fires, which is fail-safe; `consent_preview` ([app/engine.py:89-91](app/engine.py)); `cycle_end` sub-steps ([app/engine.py:2939-2942](app/engine.py)).
- **F27 Medium, verified: alert routing has one fragile channel.** `tg()` returns silently if Telegram is not configured ([app/engine.py:208-215](app/engine.py)). The queue holds 200 and drops the oldest; `tg_loop` tries twice, then the message is gone ([app/engine.py:218-227](app/engine.py)). Money-path alerts share that queue with chatty research messages: arena champion, liveness, regime, research. The outside dead-man ping (`ops.heartbeat_url`) exists but is empty by default ([app/engine.py:2751-2764](app/engine.py)). *Fix:* a priority outbox (`state/outbox.jsonl`, money first) retried until delivered; a Windows notification fallback; recommend turning the dead-man ping on.

### Inferences
- About 1 in 3 engine handlers is silent. Most guard UI and research code, which is fine. The policy should be explicit by layer: money-path handlers either fail closed or alert; research handlers log with a counter that the liveness page shows.

### Gaps
- No runtime counts of how often each silent handler fires (that needs the private logs).

---

## 4. State and persistence: atomic vs non-atomic, memory-only state, crash mid-write, and lineage/merge between installs

### Takeaway
The engine's own JSON writes go through `atomicio` (temp file, fsync, `os.replace`; 40 calls). But the most valuable file, the executor's `state/live/state.json`, is written every 10 s **without fsync**, and **an unreadable file silently resets to an empty account**. The continuity and restore code still has 14 direct `json.dump(open(path,'w'))` writes and no transactional moves. The V0.08 lineage guards are incomplete: a keyless new folder still merges real-account files from every known-series folder, and decision chains and paper ledgers are merged although they cannot be.

### Cited Findings
- **F28 Critical (impact) / Low (likelihood), verified: `state.json` silently resets.** `_load` does `try: json.load(...) except Exception: s = {}`, then fills defaults: mode 'off', no orders, no flows, a default harvest, no `started_at` ([app/livebot.py:543-557](app/livebot.py)). `save()` writes the whole state to `.tmp` and calls `os.replace`, without fsync, every step (`poll_sec=10`) ([app/livebot.py:559-564, 37](app/livebot.py)). There is no generation or backup of `state.json` (grep for `.bak` found none). *Scenario:* a power cut or a BSOD on NTFS right after a rename whose data blocks were not flushed → a zero-length or broken `state.json` → the executor starts 'off' with no books. Harvest lots and their resting sells are forgotten, flows and the profit basis are lost, and open bot orders later look like "unknown prefix" orders (held 15 min, [app/livebot.py:2443-2455](app/livebot.py)). A public discussion of the ext4 zero-length-file debate recommends write → fsync → rename → fsync-dir; for NTFS the search found no authoritative guarantee ([search result: LWN 2009 threads](https://lwn.net/Articles/323447/); [Win32 forum thread](https://groups.google.com/g/comp.os.ms-windows.programmer.win32/c/LAzEI84s5ww)). *Fix:* use `AIO.write_json(fsync=True)` with rotating `state.json.1`/`.2`. In `_load`: if the file exists but is unreadable, try the generations; if all fail, start halted with a 'state_unreadable' halt and alert. Never fall back to `{}`. *Test:* write a truncated `state.json` → the executor reads `.1`; corrupt all of them → it stays halted and alerts.
- Similar tmp+replace writes without fsync: margin `state.json` ([app/margin.py:148](app/margin.py)), `loop.json` ([app/loop.py:189-192](app/loop.py)), `jobs.json` ([app/health.py:136-140](app/health.py)), paper ledgers ([app/engine.py:3214, 3236, 3261, 3285, 3305, 3324](app/engine.py)).
- **F29 Medium, verified: non-atomic writes in continuity and restore.**
  - `upgrade.turn_live_off` rewrites `state.json` in place ([app/upgrade.py:212-227](app/upgrade.py)); likewise `stage_migration` ([app/upgrade.py:194-198](app/upgrade.py)), `stage_continue` ([app/upgrade.py:375-381](app/upgrade.py)), `continued.json` ([app/upgrade.py:463-465](app/upgrade.py)) and `_merge_config` on `config.json` ([app/upgrade.py:402-412](app/upgrade.py)).
  - `tools.apply_pending_restore` deletes `state/` with `rmtree` ([app/tools.py:187-199](app/tools.py)), then writes files, then rewrites `state.json`, `config.json` and `restored.json` in place ([app/tools.py:200-226](app/tools.py)). A crash between the rmtree and the writes leaves no state (a before-restore zip exists).
  - In total there are 14 direct `json.dump(..., open(path,'w'))` sites in app/ (upgrade 6, tools 2, learner 2, surprise, forecasts, engine, collector).
  - *Fix:* `AIO` everywhere; restore into `state.new/`, write a marker, swap directories, and roll back on start if the marker is incomplete. *Test:* kill the process at each step (a fault-injection hook) and assert the state is either fully old or fully new.
- **F30 Low, verified: torn appends.** 14 `to_csv(mode='a')` appends per bar in the engine ([app/engine.py:3229-3445](app/engine.py)). A crash mid-append leaves a torn line that later `pd.read_csv` calls (e.g. `LOG7` in `snapshot`, [app/engine.py:4815-4821](app/engine.py)) and lineage `chain_csv` stumble on. Paper and UI only.
- **F31 Medium, verified: state held only in memory is lost on restart.** `SF/SFN` failure counts ([app/engine.py:2865](app/engine.py)), `PACE` day markers, `RTX` short twins, `CNB`, X28 caches, `OCK`, `MPA`, critical consent tickets ([KNOWN_LIMITS.txt:42-43](KNOWN_LIMITS.txt)) and `HTW`, the duplicate guard for twin rows ([app/engine.py:1451-1455](app/engine.py)). Suspected: after a restart in the same bar the twin row can be written twice again, the V0.08 bug class.
- **F32 High, verified (code path) / likely: the lineage live-file guard is incomplete.** `live_ok_for(folder)` returns `(not mine) or bool(mine & theirs)` ([app/lineage.py:384-399](app/lineage.py)), so a folder with no keys merges the live files of **any** known-series source. Startup order: `auto_continue` may decline ("ask") because the choice is unclear and leave the folder keyless ([app/upgrade.py:428-437](app/upgrade.py)). Then `merge_all` runs on all non-running known folders ([app/engine.py:77-80](app/engine.py), [app/lineage.py:355-376](app/lineage.py)) and merges `journal.csv`, `equity.csv`, `history_twin.csv`, `exchange_history.json` and the live `costs` of every candidate ([app/lineage.py:22-23, 335-337](app/lineage.py)). That is exactly the ambiguous case continuity refused to guess. Zips are always `live_ok` ([app/lineage.py:399](app/lineage.py)). `perf_restart_auto` resets the profit basis only for **foreign-series** merges ([app/engine.py:4094-4107](app/engine.py)), not for two known-series folders of different accounts. *Scenario:* the user has a main-account folder and a sub-account folder (both V0.x, idle for days) and unzips V0.10 → the page asks which to continue, and meanwhile the new folder's `equity.csv` already holds both accounts → wrong drawdown budget (`dd_flow_adjusted`) and wrong profit history once keys are entered. *Fix:* merge live files only from the source named in `continued.json`, or from a zip whose `key_fp` matches this folder's keys; otherwise never. *Test:* two known folders with different key fingerprints and a keyless new folder → assert 0 `state/live/*` rows merged.
- **F33 Medium, verified: chains and recomputed ledgers are merged.** `UNION_JSONL` includes `state/decisions/*.jsonl` keyed by `cycle_id` and sorted by time ([app/lineage.py:26-28, 165-184](app/lineage.py)). Interleaving two hash chains breaks `decisions.verify()` at the first foreign line ([app/decisions.py:68-80](app/decisions.py)). `UNION_CSV_GLOB` merges the paper ledgers `state/ledger_*.csv` ([app/lineage.py:25](app/lineage.py)), which the main loop recomputes and overwrites on the first bar after comparing with the file it loaded. The length differs → `ch=-1` ([app/engine.py:3212](app/engine.py)) → `integrity_alarms` ([app/engine.py:3451](app/engine.py)). Likely a false "previous decisions changed" alarm, and a merge that achieves nothing. *Fix:* do not merge recomputed ledgers; keep foreign decision chains under `state/decisions/imported/<src>/`.
- **F34 High, suspected: startup state mutations run before the single-instance guard.** At import time, `engine.py` applies a pending restore ([app/engine.py:53-56](app/engine.py)), a move back ([app/engine.py:59-65](app/engine.py)), `auto_continue` ([app/engine.py:66-69](app/engine.py)), migration ([app/engine.py:70-73](app/engine.py)) and the lineage merge ([app/engine.py:77-80](app/engine.py)). It also runs `TRL.backfill`/`make_vault` ([app/engine.py:798-803](app/engine.py)) and constructs `LiveBot` objects whose `__init__` can call `save()` ([app/livebot.py:498-506](app/livebot.py), [app/engine.py:840-859](app/engine.py), `halt_v006` save [app/engine.py:789-796](app/engine.py)). `one_instance()` runs only later, in `__main__` ([app/engine.py:6538-6541](app/engine.py)). The "not running" checks are `TL.bot_running`, an HTTP ping with a 1.5 s timeout on the port in `port.txt`/config that does not check `home_id` ([app/tools.py:590-605](app/tools.py)). *Scenario:* autostart and a double click; the first copy is busy (GIL held during prep) and misses the 1.5 s ping → the second copy constructs a `LiveBot` from a slightly older `state.json` and saves it (`reconstruct_flows` / `fee_backfill` path) → the first copy's newer orders are overwritten (lost update) → then the second copy exits at the guard. *Fix:* take the guard socket **and** a per-folder lock file as the very first statements of `engine.py`, before any state is read. *Test:* start two engines on one temp home with a slow `/api/ping`; assert the second exits before touching `state/`.
- **F35 High, suspected: `auto_continue` can move a running bot's folders.** `stop_running` returns None ("was not running") when its 2 s ping fails ([app/upgrade.py:290-307](app/upgrade.py)). `continue_decision` does not block a `running` best candidate; it checks only *other* installs ([app/upgrade.py:417-430](app/upgrade.py)). The move is `shutil.move` of `state`, `data`, `learn`, `secrets` and `config.json` in a loop with no rollback ([app/upgrade.py:448-457](app/upgrade.py)). On Windows, renaming a directory with open handles (recorder files) fails → a partial move. *Fix:* require a heartbeat older than 15 minutes **and** a failed ping; do a two-phase move with a journal (`continue_tx.json`) and roll back on any error. *Test:* hold a file open in `src/data`; assert nothing moved and the transaction rolled back.
- **F36 Low, verified: series rules are hard-coded.** `LAST_OLD='9.9.24'` and `known_lineage` decide what may be continued or merged ([app/upgrade.py:78-89](app/upgrade.py)). A fork that reuses 0.x numbers would count as the same series. An explicit `account_identity.json` (key fingerprint, account id, lineage id) would be sturdier.

### Inferences
- The V0.08 guards (key-fingerprint merge, `known_lineage`, twins check, 15-minute stale hold, old-fill guard) closed the specific 13.12 path. They did not close the general class: merges keyed on "no keys yet", and startup mutations before mutual exclusion.

### Gaps
- Whether NTFS on the user's PC (SSD with write cache) produced a broken `state.json` in practice is unknown. No incident in CHANGELOG mentions it.

---

## 5. Threads and concurrency

### Takeaway
One process runs, at the same time: the main bar loop, one executor thread per account, the WS asyncio thread, the HTTP server (one thread per request), supervisor-kept loops (heartbeat, px_feed, snapshots, missed, x28, telegram, report, selfcheck, news, aware), `loop_tick` every 3 s, about 28 JOBS launch sites (each a thread plus a 1 s sampler thread, and retries via Timers), raw hourly threads, and scenario-shadow threads. About 95 module-level mutable containers are protected by 10 locks. Executor and loop state is mutated from foreign threads without the owner's lock.

### Cited Findings
- **F37 counts, verified (grep):** in `engine.py`, 18 `threading.Thread(` sites, 9 `threading.Timer(`, 28 `JOBS.thread(`, 9 `SUP.keep(`; 10 `Lock/RLock` objects; about 95 module-level mutable dicts, list cells and deques (52 dict globals alone). Each heavy job adds a memory sampler thread ([app/health.py:205-206](app/health.py)). Retries schedule `threading.Timer` chains ([app/health.py:186-189, 202, 220-223, 233](app/health.py)).
- **F38 Medium, verified: unlocked mutation of executor state.** The heartbeat thread runs `perf_restart_auto`, which writes `LVB.st['perf_auto_lineage']` and `LVB.st['perf_auto_for']` without `LVB.lock` ([app/engine.py:4101, 4111](app/engine.py)), while the executor's `save()` serialises `st` under the lock ([app/livebot.py:559-564](app/livebot.py)). Adding a key during `json.dump` can raise "dictionary changed size during iteration" and lose that step's save. `halt_v006` mutates `b_.st` before threads start (safe). *Fix:* only the executor writes its `st`; others call methods that take the lock.
- **F39 Medium, verified: unlocked mutation of loop state.** `LOOP.st` is changed from the heartbeat thread (`pop` of `real_twr_anchor`, [app/engine.py:4106, 4119](app/engine.py)), from `loop_job` in a JOBS thread ([app/engine.py:4418-4471](app/engine.py)) and from `real_index` ([app/engine.py:4327-4333](app/engine.py)), without `LOOP.lock`, although `Loop` has an RLock used by its own methods and `save` ([app/loop.py:176, 189-192](app/loop.py)). The loop verdicts drive real money (AI authority revocation [app/engine.py:1406-1409](app/engine.py), champion target [app/engine.py:1412-1413](app/engine.py), the "one" route [app/engine.py:2087](app/engine.py)).
- **F40 Medium, verified: torn reads of shared frames.** `CUR.update(...)` ([app/engine.py:3340](app/engine.py)) is read key by key by jobs and HTTP threads. The daily `pr` dict is mutated by the main loop (`pr['mtf']`, `pr['E_x']`, `pr['cons']`, `pr['v5_trips']`) while it is passed by reference to job threads ([app/engine.py:3397-3403, 1268-1270](app/engine.py)). The shared merge buffer means frames handed to earlier bars change under running jobs ([KNOWN_LIMITS.txt:325-326](KNOWN_LIMITS.txt)), so research results are not reproducible.
- **F41 Low, verified: small races.** `Heavy._scale` is an instance field written by `allow()` and read by `run()` across threads ([app/health.py:160-176, 195](app/health.py)), so a job may run at another job's scale. The `busy` flags of ARX/MTX/SPX/RPX/OPPS are checked and set without locks ([app/engine.py:2110, 2129, 2168, 2239](app/engine.py)). `ACCTS.items()` is iterated without `list()` at [app/engine.py:1976](app/engine.py) while `build_accounts` can add accounts from an HTTP thread.
- What is correct: `set_` writes `S` under `L` and `snapshot()` copies under `L` ([app/engine.py:205-206, 4806-4807](app/engine.py)). `live{}` is under `LOT`. The real-twin fee table and trips are under `RTL` ([app/engine.py:471-494](app/engine.py)). Margin day locks are under `MWLK`. Halts are flagged in parallel ([app/engine.py:2682-2705](app/engine.py)). The decision log appends under a lock.

### Inferences
- The monolith's thread count grows with features. Per-thread state ownership is implicit, and global dicts are the integration bus. The single-writer rule (only the executor writes executor state; only the loop writes loop state) is the cheapest structural fix.

### Gaps
- No thread-sanitizer-style test exists. The races above are found by reading the code, not reproduced.

---

## 6. Observability: what logs, health and SLO capture, and what is missing for self-diagnosis

### Takeaway
Engine-side observability is rich: a hash-chained decision record per bar, stage timings, a money-path latency alert, a daily SLO line, liveness for about 30 research parts, a stall guard, a guardian process and a startup audit. The gaps are on the executor side and in cross-checks: no executor step-health signal, no machine-readable per-sleeve "can trade now" status, no invariant registry, no plan-completeness or input-freshness record, and one alert channel without priority or persistence.

### Cited Findings
- What exists:
  - Decision record: one line per bar with stages, `money_s`, `money_ok`, dq, risk, state, plans per account, code version and config hash ([app/engine.py:2922-2942](app/engine.py), [app/decisions.py](app/decisions.py)).
  - Money-path alert above 60 s ([app/engine.py:2885-2893](app/engine.py)); SLO with p50/p95, undecided bars and restarts ([app/engine.py:2766-2802](app/engine.py)).
  - `stage_fail` alert cadence: money 1st, 3rd and every 12th; paper 3rd, 30th, 300th ([app/engine.py:2866-2876](app/engine.py)).
  - Liveness ([app/liveness.py:11-40](app/liveness.py)); stall guard 45 minutes ([app/engine.py:2852-2863](app/engine.py)); guardian 20 minutes ([app/guardian.py:106-114](app/guardian.py)); `startup_audit` ([app/engine.py:4116](app/engine.py)).
- **F42 High, verified: no executor health signal.** See F24. Liveness has no entry for the executor or for the real account's books ([app/liveness.py:11-40](app/liveness.py)). The decision record shows that the plan was *sent*, not that the executor *acted on it* (no `plan_applied` with the cycle id in the executor's journal). *Fix:* the executor journals `plan_applied(cycle_id)` and `step_ok`; the SLO adds "plan applied within 60 s".
- **F43 Medium, verified (absence): no per-sleeve "can trade" status.** Block reasons are scattered events (`_block`, `explain`, [app/livebot.py:641-664, 986-1043](app/livebot.py)). *Fix:* each step publishes `can_trade={sleeve:{buy:bool, sell:bool, why:code}}`, with the 'why' code from the existing gate codes (`gapaudit.GATES`). The guardian and page read it, and a Telegram alert fires when a sleeve with money cannot buy for more than X hours with no user halt.
- **F44 Medium, verified (absence): no invariant checks as code.** Checks exist ad hoc: holds check, reconcile, flows check ([app/livebot.py:1108-1131, 1231-1258](app/livebot.py)). Missing as one registry: sum of sleeve books equals exchange BTC within tolerance; free USD is at least 0; every open bot order on the exchange is in `st['orders']` and vice versa; each harvest lot with `sell_cid` has a live order; `capital()` equals start plus flows; plan `as_of` is younger than `max_age`. *Fix:* `invariants.py`, run after each step, results in `state/live/invariants.jsonl`, money alerts on breach.
- **F45 Low, suspected: no recovery message.** After a money failure, recovery only clears the page error ([app/engine.py:3338](app/engine.py)); no Telegram says the money path recovered. The WS outage, by contrast, has a recovery message ([app/engine.py:361-364](app/engine.py)).
- Alerts depend on Telegram only (F27). The guardian sends directly with a 15 s timeout and swallows errors ([app/guardian.py:89-97](app/guardian.py)).

### Inferences
- Two missing signals (`step_ok`/`plan_applied` and `can_trade`) would have made the V0.09 "harvest stuck forever" bug (CHANGELOG V0.09) visible in hours: the harvest could not buy, with money sitting in it, and there was no user halt.

### Gaps
- Telegram delivery rates and dropped counts (`TGD['dropped']`) on the user's PC are not available.

---

## 7. Testing approach: what the synthetic suite misses, and what a real-state replay and property/invariant tests need

### Takeaway
The suite is large: 107 files, 3,504 checks, 0 failed on 2026-12-13. Engine tests run in isolated temp homes against a mock CEX.IO, with hand-picked mutation testing (111/111 caught). But it is almost entirely synthetic: one real-data fixture, no property-based tests, no crash-consistency or concurrency tests, no Windows filesystem semantics. The production bugs of V0.07-V0.09 came from real accumulated state, which this suite does not exercise. The repository already has `replayvenue.py`, which is the right base for a real-state replay harness.

### Cited Findings
- 107 test files; `app/test_results.json` shows `_total 3504`, `_failed 0`, `_files 107` ([app/test_results.json](app/test_results.json)).
- 61 files import the engine through `tests/eng993.py`, which copies the program into a `tempfile.mkdtemp` home and sets `BOT_HOME` ([tests/eng993.py:13, 26](tests/eng993.py)). The mock exchange is [tests/mock_cex.py](tests/mock_cex.py); `checkrun` runs each file in a subprocess at low priority with `BOT_NO_CONTINUE=1` ([app/checkrun.py:44-55](app/checkrun.py)).
- Only one real-data fixture: `tests/fixtures/v7days_2022.csv.gz` (35 KB). No hypothesis or property-testing library is used (grep).
- Mutation testing: 111 mutants, all caught. They are chosen by hand: 21 in livebot, 9 in engine (6.5k lines), 7 in the frozen `multi.py` ([app/mutation_report.json](app/mutation_report.json)).
- `replayvenue.py` plays recorded CEX.IO books and trades to `LiveBot`, with queue-position fills ([app/replayvenue.py:1-12](app/replayvenue.py)). It is used by `tests/test_v006_exec.py` and `tests/mutate.py`, but not by the engine.
- Real bugs came from real state ([CHANGELOG.txt](CHANGELOG.txt), V0.07-V0.09 entries):
  - A folder idle for 14 days was continued.
  - Another install's resting sell was cancelled.
  - Rows from four installs were merged.
  - A harvest buy level above the price got stuck below the exchange minimum.
  - A drawdown of 50% that no account had.
- **F46: classes the suite misses.**
  1. Real accumulated state: years of `orders` and `costs`, lots from an earlier version, merged journals.
  2. Concurrency and lock contention (F6, F38, F39).
  3. Crash consistency (F28, F29, F35).
  4. Windows filesystem behaviour: rename of a busy file, antivirus locks, OneDrive folders (F2, F35).
  5. Long-run growth: heartbeat, state size, decision files, thread counts.
  6. Version-skew pickles (the 13.12 sklearn incident, [app/atomicio.py:55-60](app/atomicio.py)).
- **F47: what a real-state replay harness needs.**
  - (a) A snapshot exporter: `state/live*/state.json`, `orders_archive.jsonl`, `exchange_history.json`, `journal.csv`, the decision log month, `config.json` without secrets, and `data/record/cex` for N days, all anonymised (key fingerprints and account ids hashed again, balances scaled by one factor).
  - (b) A runner that boots `LiveBot` on the snapshot with `ReplayVenue` and the recorded `plan` per cycle, taken from the decision log's `plans` and a stored full plan.
  - (c) Golden comparison: the actions per step against the recorded journal (place, cancel, fill), with an approved-diff file.
  - (d) Invariants checked every step (F44).
  - (e) A fault-injection layer: exceptions in named functions, a slow venue, a killed process at random points with restart.
  - (f) Run in CI on every release with the user's last snapshot (kept locally, never in the repo).
- **F48: property and invariant tests to add.**
  - Executor: for random sequences of quotes, partial fills and cancels, `sum(sleeve BTC) == venue BTC ± lot`, and no order exceeds `free_usd`.
  - Plans: missing parts never increase buy size (F3).
  - Persistence: `state.json` round-trip with `_load(save(st)) == st`, and truncated or corrupt files never yield mode 'live' with empty books.
  - Lineage: merge is idempotent, never decreases this folder's rows, never moves `state/live/*` across key fingerprints.
  - Continuity: an interrupted move always rolls back or forward completely.
  - Decision log: `verify()` holds after any merge.
  - A starting library: Python `hypothesis`, adding one dependency to tests only.

### Inferences
- The suite verifies that each feature behaves as written. It does not verify that the system stays consistent under real history, time and faults. A replay harness plus invariants would have caught most of the V0.07-V0.09 bugs before release.

### Gaps
- Whether the suite's soak test (`tests/soak_engine.py`) runs long enough to show growth issues was not measured here.

---

## 8. Target architecture and a safe migration path

### Takeaway
Split the process in two:
- **Money process.** About 8-10 modules: executor, plan builder (frozen V7 twin, harvest inputs, risk, dq, on-chain hold), an explicit per-sleeve state machine, and an append-only, fsync'ed event log from which `state.json` becomes a derived snapshot.
- **Lab/UI process.** Everything else, reading the event log and plans read-only and sending commands through a narrow, consent-checked queue.

The guardian stays a third, tiny watchdog that reads `step_ok` and `money_ok`. Migrate in small steps, each behind a switch, keeping V7 decisions bit-identical.

### Cited Findings
- The executor already depends on only 5 app modules (import-graph check), and the guardian already runs as its own process reading files ([app/guardian.py:1-15](app/guardian.py)). The split is cheap on the executor side.
- The engine already has the needed parts:
  - a decision record with a hash chain ([app/decisions.py](app/decisions.py));
  - a cycle id in every plan ([app/engine.py:2878-2880](app/engine.py));
  - atomic writes ([app/atomicio.py](app/atomicio.py));
  - a replay venue ([app/replayvenue.py](app/replayvenue.py));
  - a GTD core ([CHANGELOG.txt](CHANGELOG.txt) V0.06);
  - orderly exit ([app/engine.py:2706-2723](app/engine.py));
  - a consent/token layer ([app/engine.py:81-116](app/engine.py)).
- KNOWN_LIMITS names the incremental engine as the fix for 4 GB PCs ("an engine that computes only what is new; requires a full identity check of V7", [KNOWN_LIMITS.txt:336-338](KNOWN_LIMITS.txt)).

**Target architecture (proposal)**

1. **`money/` process** (one per computer; the guard socket and a folder lock are taken first; F34).
   - `feed`: the Bitstamp WS plus REST minute repair; only the last 400 days in memory for the twin, with the full history on disk for prep.
   - `prep`: daily, with a timeout. It produces `prep_<day>.json` and an npz with `E`, `vol`, the gate, harvest parameters and on-chain mode; it is versioned and hashed.
   - `planner`: per bar, an incremental V7 twin plus the risk, dq and on-chain hold rules. Output: `Plan v1`, a JSON schema with `cycle_id`, `as_of`, `parts{name:{ok,as_of,max_age}}`, `twin`, `harvest`, `risk`, `dq`, `lessons`, `sig`. Written atomically to `state/plan/current.json` and appended to the event log.
   - `executor`: today's `LiveBot` with a lock-free plan handoff (F6), network calls outside the lock, and an explicit per-sleeve state machine (`idle → want → resting → partially_filled → filled|cancelled`; `harvest lot: open → selling → closed`). Each transition is one event `{seq, t, kind, cycle_id, sleeve, cid, qty, px, ...}` in `state/live/events.jsonl` (fsync per batch); `state.json` is a periodic snapshot with `last_seq`. Recovery = snapshot + replay of events after `last_seq`, then reconcile with the exchange.
   - `invariants` after each step (F44); `can_trade` status (F43); a priority alert outbox (F27).
2. **`lab/` process** (the current engine minus the money path): paper accounts, loop, research, x28, AI supervisor, recorder, UI pages. It reads `events.jsonl`, `plan/current.json` and the decision log, never writes money state, and sends commands (mode, halt, harvest settings) to the money process through `state/commands/*.json` or a local socket with the existing consent tokens. Its inputs to money (lessons, loop verdicts, authority targets, the consensus route) become **signed, dated proposals** in `state/proposals/` that the planner reads with a max age and treats as failed when stale (F5).
3. **`guardian`**: unchanged in role. It reads `step_ok`, `money_ok` and `plan_applied` (F7, F8, F42) and cancels risky buys on stall.
4. **Continuity:** one `account_identity.json` per folder (key fingerprint, account id, lineage id). Moves are two-phase journaled transactions; merges of `state/live/*` only on identity match (F32, F35).

**Migration path (each step shippable alone, behind a switch, with the full suite plus new tests)**

- **Step 0, quick fixes (days):**
  - F1, F2 and F3: fail closed on dq, risk, on-chain hold and lessons, with alerts.
  - F24/F42: executor step-failure counter, `step_ok` stamp and guardian check.
  - F7: the guardian requires `money_ok`.
  - F9: the NameError.
  - F28: `state.json` with fsync and generations, and no silent `{}`.
  - F34: guard and folder lock first.
  - F32: lineage live merge only from the continued source.
  - F15: gate `replay_job` on the arena freeze.
  - F14: move the short twins out of the money path.
  - F20: liveness aware of freezes.
- **Step 1, plan contract (1 week):** define `Plan v1` (schema plus `parts`/`as_of`); the executor validates and applies the per-part policy; a property test (F48). V7 decisions are unchanged.
- **Step 2, concurrency hygiene:** lock-free plan handoff and I/O outside the lock (F6). Single writer for `LVB.st` and `LOOP.st` (F38, F39). A dedicated heartbeat thread (F8). All background work through one scheduler (F17).
- **Step 3, event log for the executor:** append events next to the current `state.json` (dual write) for 2-4 weeks. Build the snapshot+replay recovery and verify it reproduces `state.json` each day. Then flip recovery to events. Build the real-state replay harness on it (F47).
- **Step 4, process split:** start the money process (executor plus a planner that still calls the existing `decide_rt`/`prep` code) from START_WINDOWS.cmd beside the engine. The engine stops calling `set_plan` and instead writes proposals (switch `engine_safety.split_money`). Keep the old in-process path as a fallback for one release.
- **Step 5, incremental twin:** carry the V7 simulator state bar to bar and keep the daily prep in its own worker with a timeout. Gate: bit-identical orders and targets against the full recomputation over all history and 30 live days. Paper V7 goes daily (F13).
- **Step 6, delete:** after 30 days frozen with no unfreeze, archive the frozen modules (arena, arenax, arenadata, multi, coins, futx, ideas, scen*, analog/analog2, replay arena) under `archive/` and remove their imports, liveness entries and config. Move unused plan fields (F19) to UI caches.
- **Step 7, continuity v2:** `account_identity.json`, transactional moves, an identity-checked merge, and restore via `state.new` swap (F29, F35, F36).

### Inferences
- Steps 0-2 remove most of the money risk with no architectural change. Steps 3-4 remove the shared-fate failure class (a research job's memory or CPU starving the money path; a hang leaving orders unmanaged). Step 5 is what lets a 4 GB PC decide every bar.

### Gaps
- No measurement of how many bars per day are undecided on the current V0.09 (the private decision log is needed). The benefit sizes above are therefore structural.
- Windows/NTFS durability of rename without fsync could not be confirmed from an authoritative source in this session (web access blocked). The recommendation (fsync plus generations) holds either way.

---

### Finding index (severity, status)
| ID | Sev | Status | One line |
|---|---|---|---|
| F1 | High | verified | dq, risk and state failures leave the plan without safety fields (fail open, log only) |
| F2 | High | verified | on-chain hold exception → reduced target (the sell-all incident class) |
| F3 | Med | verified | silent partial plans; lessons/alloc errors fail open |
| F4 | Med | verified | no plan-age pause when no plan arrived; SIMRT None skips the money path silently |
| F5 | Med | verified | P9, consensus and lessons inputs have no freshness check |
| F6 | Med | verified | executor lock held across CEX I/O blocks `set_plan` |
| F7 | Med | verified | guardian counts 'partial' bars (money failed) as decided |
| F8 | Med | verified | heartbeat thread overloaded; false guardian stalls |
| F9 | Med | verified | NameError in the V5/V6 PaceSkip path skips the rest of the bar |
| F10 | Low | verified | dead `elif` in `live_plan_one` |
| F11 | Med | verified | CUR stale after a V7 failure; readers do not check its age |
| F12 | Med | verified | margin target falls back to the paper V7 |
| F13 | High | verified | full-history V7 simulations every bar (KNOWN_LIMITS: undecided bars on 4 GB) |
| F14 | Med | verified | hourly short twins inside the money path, advice only |
| F15 | High | verified | frozen arena replayed hourly via replay_job (600 s budget) |
| F16 | Med | verified | super_job not frozen, raw thread |
| F17 | Med | verified | raw threads bypass memory and money-path scheduling |
| F18 | Med | verified/inference | inventory of work with no default path to money |
| F19 | Low | verified | unused plan fields (realizable, decline, stamp) |
| F20 | Med | verified/suspected | frozen parts still constructed and watched by liveness |
| F21 | Med | verified | backup and restore build zips in RAM |
| F22 | Low | verified | decision-log reads parse whole months |
| F23 | — | verified | counts of silent handlers |
| F24 | High | verified | executor step errors only logged; no health signal |
| F25 | Med | verified | executor money-path `except: pass` (lesson, alloc, fee record) |
| F26 | Med | verified | engine silent passes near the money path |
| F27 | Med | verified | one alert channel, bounded queue, no priority or persistence |
| F28 | Crit/Low-lik | verified | `state.json` without fsync; unreadable → silent empty account |
| F29 | Med | verified | non-atomic writes in upgrade and restore; rmtree before rewrite |
| F30 | Low | verified | torn CSV appends |
| F31 | Med | verified/suspected | memory-only state lost on restart |
| F32 | High | verified | keyless folder merges live files of all known folders |
| F33 | Med | verified | lineage merges hash chains and recomputed ledgers |
| F34 | High | suspected | startup mutations before the single-instance guard |
| F35 | High | suspected | auto_continue can move a running bot's folders, no rollback |
| F36 | Low | verified | series and lineage rules hard-coded |
| F37 | — | verified | thread and global-state counts |
| F38 | Med | verified | LVB.st mutated without the executor lock |
| F39 | Med | verified | LOOP.st mutated without the loop lock |
| F40 | Med | verified | torn reads of CUR and pr; shared merge buffer |
| F41 | Low | verified | `_scale`, busy flags, ACCTS iteration races |
| F42 | High | verified | no executor step/plan-applied health in liveness or SLO |
| F43 | Med | verified | no per-sleeve can-trade status |
| F44 | Med | verified | no invariant registry |
| F45 | Low | suspected | no "money path recovered" alert |
| F46 | — | verified | classes of bugs the synthetic suite misses |
| F47 | — | proposal | real-state replay harness spec |
| F48 | — | proposal | property and invariant tests |
