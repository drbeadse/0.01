"""research_V0.11 batch D10 (PREREG.md section 24): data-integrity and price guards. Deterministic entries (family 'deterministic', 2.9;
section 14 "Guard entries (D8-D10)"), one trial each:
  D10.1 rule_enforcement_reliability-H3   does one bad bar change the daily decision? (+ a cross-venue data-quality monitor)
  D10.2 rule_enforcement_reliability-H4V  SLO alerting (merged: -H4)
  D10.3 patents_formal-H6                 unexplained-P&L integrity brake
  D10.4 patents_formal-H9V                dual-band dynamic collar (merged: patents_formal-H1 arm A, microstructure_orderflow-H12V)
  D10.5 patents_formal-H13V               order-insensitive decision-replay hash
  D10.6 oss_bots_architecture-H4          warm-up invariance
V0.11 has not shipped these mechanisms (checked on the bot copy cache/botcopy/D10, taken 2026-12-17 14:25:47 UTC, MANIFEST.sha256 beside it:
it has a static CEX.IO-vs-Bitstamp price pause (price_check_pct 2%), an "unexplained held USD" warning and no P&L brake, no dual-band
collar, no burn-rate alerting, no decision-replay hash and no data-quality gate before the daily decision). So every guard entry runs on a
reference implementation (guards_ref_d10.py, a file of its own: guards_ref.py belongs to batch D8 and guards_ref_d9.py to batch D9) and
is the acceptance test of the V0.11 implementation (section 14). Seeds lib.seed_of(1000 + i) for D10.i (the D-batch convention).
At most 2 worker processes (D10.1's injections run in a pool of 2; everything else in the main process, before the pool starts).

Fixed before the registered run (2.13); every choice PREREG leaves open (D-D10-*; RESULTS_D10.md lists them):
D-D10-1 (common). Engine = lib_engine (the frozen V7 through batch L's counted transformation; V7ns = short 0, no interest, range bid on,
  cex0). "Target" = the confirmed core target Ec = confirm(E0, 5) that the engine trades to (frozen V3/V5: E0 is the daily level, adopted
  only after it holds 5 days); E0 changes are reported beside. Global rule 2.12 binds every guard: no guard blocks or delays an
  exposure-reducing sell; a 'deny' on a sell is an alert and the sell goes out (the D8 convention, D-D8-1). S3 is read by D10.2 (the gap
  study's held-out replay, reported), D10.3 and D10.4 (S3 slices, reported) and D10.6 (its window runs to 2026-12-08 by PREREG's own
  wording): one vault_open is counted for the batch.
D-D10-2 (D10.1 corruptions). One corruption per run, injected on a grid of days every 14 days from 2014-01-01 + a seeded offset (0-13
  days) to 2025-12-04 (311 days), each kind on every grid day:
  spike_up / spike_dn: the day's closing minute (the last minute of the daily bin (D 00:00, D+1 00:00] that the frozen build closes the
  day on) has its OHLC x 1.10 / x 0.90 (a bar inside the day cannot reach the daily target: V3's daily inputs read only the daily close
  and Coin Metrics; the decision-relevant position is the closing bar); stale2h: the 120 minutes ending at the closing minute are copies of
  the minute before them, OHLC and volume (the last bar served again for 2 hours); missing: the day's minutes are absent (its daily bar
  disappears; the engine holds the previous target over it); oc_x10: one Coin Metrics value of day D x 10 (column CM_FEAT[k mod 7] for
  the k-th grid day, the next column in that rotation with a value when it is empty); oc_stale4: the Coin Metrics rows of D..D+3 repeat
  the row of D-1 (every column). Bitstamp minutes and Coin Metrics are the only inputs of the V7ns target; Binance BTCUSDT is the
  monitor's reference (PREREG's data list), never an engine input.
D-D10-3 (D10.1 target). The target is rebuilt by b_D10_core.core_E, a copy of the frozen V3 build's target path in which the quarters
  whose refit date lies on or before the first changed row reuse the clean fit (identical: same rows, deterministic fit). Checked in the
  run: the clean rebuild equals cache/I.pkl's E0 exactly, and the fast path equals a full rebuild on 6 dev days off the grid (one per kind;
  only max |dE| = 0 was printed in development). "Changes the daily target" (the decision rule's reading, fixed now): the injection's
  confirmed target in force (ffill over a dropped day) differs from the clean one on at least one decision day from D to 2025-12-08
  (primary: a bad bar left in history acts through every later refit and rolling window); reported beside: only the decisions that read
  the corrupted values directly (D, D+1; D..D+5 for oc_stale4), within 30 days, the share of decision days changed, and the same for E0.
  Decision rule (PREREG): if any single kind changes the target on > 1% of its injected days, the V0.11 design is told that the data-
  quality gate must sit before the daily decision (and may only block or hold risk-adding changes, never an exposure-reducing sell).
D-D10-4 (D10.1 monitor, fixed now; reported, PREREG names no bar; the note's bar >= 99% detection and <= 12 false alarms a year is printed
  beside as the note's, not as a verdict). Checks: (a) cross-venue spike: x = log(Bitstamp close / Binance close) at each minute (the last
  Binance minute within 5 minutes; none before 2017-08-17), med = rolling median of x over the prior 1,440 minutes, sigma = 1.4826 x
  rolling median of |x - med| over the prior 1,440 minutes; alarm if |x - med| > max(8 sigma, 3%); (b) repeated bar: >= 10 consecutive
  minutes with identical OHLCV and volume > 0; (c) cross-venue stale: Bitstamp close unchanged for 30 minutes while Binance moved > 0.5%
  over them; (d) completeness: the closing day has < 95% of 1,440 minutes when the decision reads it; (e) Coin Metrics: a row's value in
  any of the 7 read columns differs from the median of the previous 7 rows by more than x5 (jump), or >= 5 of the 7 columns equal the
  previous row (stale). Clean false alarms: episodes (alarms within 60 minutes merged; one a day for (d), one a row for (e)) per year,
  2014-01-01..2025-12-08 for (b), (d), (e) and 2017-08-17..2025-12-08 for (a), (c). Detection: an injection is detected if a check alarms
  on its corrupted values before the first decision that reads them. Sensitivity grid (reported, never selects): floor 1/2/3/5%, k 6/8/12,
  Coin Metrics jump x3/x5/x8.
D-D10-5 (D10.2 harness). The gap study's harness outputs are its per-check logs (raw margins of every invariant at every check, kept so
  that alerting variants are evaluated offline on the same runs; goal_research/invariants/work/out_rp, out_m, out_cat_*.pkl, tree a3240b0
  'audited', 2026-12-16). Both policies are evaluated on exactly those runs (read with an unpickler that loads no bot class), so the
  benchmark rule and H4V see the same events. Windows (2.3 binds: CEX.IO data, fit 2024-09-30..2025-06-30, held out 2025-07-01..2025-12-08,
  S3 kill-only): the pre-registered pooled rate = the replay months 2025-07-01..2025-12-08 (the gap study's in-sample replay chunks) +
  the gap study's held-out state-machine seeds (20261216; synthetic, no dates); reported beside: the fit-window replay + the in-sample
  machine seeds, and the gap study's own held-out pool (S3 replay + held-out machine; its 0.45 is reproduced as an acceptance check of the
  port). Replay alerts are all false (no fault in a clean replay); machine alerts are classified by the gap study's oracle (an_m.classify).
D-D10-8 (H4V, fixed now). The four SLOs of the note (Q6): tracking (O4: the account within 1 lot of the V7ns target with no typed reason,
  per check, target 99.5%) and data freshness (O1 plan age <= 900 s, O5 live price <= 120 s and on-chain <= 3 days, per check, target 99.9%)
  are high-event SLOs and page by the SRE Workbook's multiwindow multi-burn-rate rule (burn 14.4 over 1 h and 5 min, or 6 over 6 h and
  30 min; events = checks in the window; tickets at burn 1 over 3 days and 6 h are reported, not counted as alerts); they replace O4's
  1-hour rule and O1/O5's grace rule. The integrity SLO (unexplained orders I7b, O7; collar I10) and the daily-decision SLO alert on every
  event (I7b, O7, I10 already alert at once in the frozen layer; the decision SLO's check is "the day's decision published within 15
  minutes of the 00:05 decision bar", evaluated on injected missed and late decisions, below). Every other invariant keeps its frozen
  rule (books g = 2, I5 X = 1 h, I6 N = 3, I8, I9, I12, O2, O3, O6, O8). Benchmark = the frozen variant (tol 0.25, g 2, collar 1.003,
  X 1 h, N 3, o 0) on the same runs. Detection per primary fault (the 22, E03 a+b and F1 a+b count once, both parts needed): the first
  step at or after the onset at which an alert is open in the fault run and not at the aligned step of the clean twin (the gap study's
  differential rule, on alerts); steps and seconds from the onset; never within the run = not detected. Injected decisions (replay held-out
  window, every day): missed (no decision that day), late by 30 and by 180 minutes; H4V alerts at the first 1-minute check after the
  deadline; the benchmark sees one only through O4 (the account stays on the old target, untyped) when the day's target change is more than
  1 lot at 90 USD, after X = 1 h. Pass (PREREG): pooled false alerts per account-week of H4V below the benchmark rule's on the same runs
  (its published 0.45 printed beside) and every primary fault detected no later than under the benchmark.
D-D10-9 (D10.3). The V7ns ledger: lib_engine at 85/250/1,000 USD, cex0, started 2017-08-17 with the 2.6 deposit path (25 USD a month at
  85 and 250, 50 at 1,000; hook iv); events = its fills (core trades at the engine's price with the 2 bp cost, range-bid fills at their
  level, exits) and deposits, 2017-08-17..2025-12-08 (S3 to 2026-12-08 reported). 1 cycle = 1 minute (the data's resolution; one balance
  read a cycle). Mark = the L.12 replay book's mid of the minute (CEX.IO from 2024-09-30, else the Bitstamp close). Venue and books record a
  clean fill identically (the bot books the venue's quote amount); a deposit is credited at the venue in its minute and recorded by the
  books at the next read (the measured I2 transient of the gap study). Brake (primary, level form): U = venue equity - books equity at the
  mark, less the residual accepted at the last re-sync; trip when |U| > 0.25 USD on 2 consecutive reads (the gap study's frozen book
  tolerance and confirmation). The literal per-cycle form (|dU| > 0.25 USD at once) is reported beside. Faults, each injected alone on
  every fill of the window: duplicate fill (booked twice), missed fill (never booked), wrong side, wrong size x10 (quantity and USD x10),
  unexpected fee (0.25% of the fill's USD charged by the venue, not in the report), unrecorded partial fill (the fill in two halves, the
  first never booked), stale balance API (the reads of the fill's cycle and the 4 after it return the pre-fill balance). Detected within
  1 cycle = the brake trips at the fill's cycle or the next. Pass (PREREG): every injected fault detected within 1 cycle and false trips
  <= 1 per simulated year on the clean ledger. Reported beside: latency to the first trip within 7 days, the note's narrower bar (faults
  with an equity error > 1%), a tolerance grid (0.05, 0.10, 0.50, 1.00 USD; 0.1% and 1% of equity; never selects) and a balance-level
  reconciliation comparator (|books BTC - venue BTC| >= 1e-8 or |books USD - venue USD| > 0.25).
D-D10-10 (D10.4). Grid: the CEX.IO quote minutes (minute closes of best bid/ask); Bitstamp and Binance at the same minute (the last within 5
  minutes). Binance USD-adjusted: x exp(rolling median over the prior 1,440 minutes of log(Bitstamp / Binance)). Composite reference = the
  median of Bitstamp, Binance-adjusted and the CEX.IO mid (of those present). Decision points = every 5-minute bar end (minutes hh:m4),
  2024-09-30..2025-12-08 (S3 2025-12-09..2026-12-09 reported); at each a clean maker buy at the bid and a clean maker sell at the ask; a
  false alarm = either flagged (a buy refused or held, a sell alerted). Arms (pre-registered): A = |log(order / ref)| or |log(mid / ref)|
  > k x RV1h, RV1h = sqrt of the sum of squared 1-minute log returns of the reference over the last 60 minutes, k = 3; B = the same two
  tests with the band c x the maximum, over the prior M = 24 complete clock hours, of each hour's maximum of max(|log(bid/ref)|,
  |log(ask/ref)|), c = 2; C = band 1 (the order within [bid x e^-w1, ask x e^w1], w1 = c x the prior 24 hours' maximum CEX.IO half-spread)
  + band 2 (B's) + a velocity hold on buys (the reference or the CEX.IO mid moved > 2% against any of the last 5 minutes). Faults (2,000
  decision points a kind, seeded, a faulty buy and a faulty sell at each): limit price off by +-0.5/1/2/5/10%, x10 and /10; a CEX.IO-only
  quote spike (bid and ask x (1 +- 1/2/5%) for the minute; orders at the spiked touch); a CEX.IO quote frozen 10/30/60 minutes (orders at
  the stale touch); a reference-only spike (Bitstamp x (1 +- 1/2/5%)) and a reference feed frozen 60 minutes (Bitstamp; orders clean: a
  flag is a false block). Every quantity at a faulty point is recomputed on the corrupted data. Price errors >= 1% = the limit errors >=
  1%, the unit errors, the CEX.IO spikes and the frozen quotes whose touch is >= 1% from the true touch. Pass (PREREG): an arm with false
  alarms <= 0.1% of decision points and >= 99% detection of injected price errors >= 1% (arms on the composite reference). Reference
  variants (B and C on the composite, Bitstamp alone, Binance-adjusted alone) on stress minutes (Bitstamp |60-minute log return| above its
  expanding 99th percentile from 2014-01-01, updated daily from earlier days): robust SD (1.4826 x MAD) of log(mid / ref) and false
  'stale' flags (band-2 flags of the clean CEX.IO mid); the composite is adopted if both are lower than each single source's (for B and C).
  The k, c, M, w1 and velocity values are the a-priori choices above; a grid (k 2/3/4/6, c 1.5/2/3) is reported and never selects.
D-D10-11 (D10.5). The bot copy's LiveBot (livebot.py of cache/botcopy/D10) on its replayvenue.ReplayVenue, driven every 60 s over
  2025-11-01..2025-11-30 on the L.12 synthetic replay book (a corrected copy of lib.replay_book, as D9 found: D-D10-12), 85 USD, core only,
  fees 0/0, the V7ns daily targets of lib_engine's 85 USD benchmark (plans re-stamped every 5 minutes as in the gap study's replay). Journal of
  a day = its header (the bot's config and the day's target), the input records (each minute's book row; every venue API call the bot made,
  with its arguments and result: balances, open orders, order lookups, places, cancels) and the output records (journal.csv and
  orders_life.jsonl rows). Two replays of each day, each with the records of equal timestamp shuffled and every list an API returned
  shuffled (seeded). Raw hash = SHA-256 of the records in order; canonical hash = SHA-256 of the sorted canonical records (keys sorted,
  numbers to 12 significant digits, lists sorted by client order id). Single-field changes injected into each replay: a price (+0.1 USD),
  a quantity (+1e-8 BTC), a side, a config value (chase_minutes + 1), an input quote (bid + 0.1 USD), an input balance (USD + 0.01).
  Pass (PREREG): canonical false mismatches 0 and 100% detection; the raw hash's rates reported.
D-D10-12. lib.replay_book (L.12) is broken under pandas 3.0.5 (found by D9, D-D9-10): b_D10 uses replay_book_d10, a corrected copy with the
  same rows (lib.py is not edited).
D-D10-13 (D10.6). The live process loads its whole minute file (engine.py load_base / stream_base, cut=None; Bitstamp from 2011-08-18) and
  appends live minutes, so its warm-up is the full history. Reading (fixed now): a process whose history starts W days before 2024-01-01
  (W = 100, 200, 400, 800) and expands from there, against the full history; the frozen V.build on the minutes from that day (its
  pre-minute prices from Coin Metrics, as the frozen build does), its Prep (the V4 range forecast on those bars) and its range-bid trips;
  V7ns run from 2024-01-01 at 85 USD (250 and 1,000 reported), cex0, to 2026-12-08. Metric: share of days with |exposure difference| >
  0.01 (days.exposure), and the days where the target differs. "Full history" is rebuilt by the same path from the store's first day and
  must equal lib_engine's cached reference exactly (a check). Pass (PREREG): 0 days for the live warm-up (full history); the smallest
  invariant W, if any, is reported (a longer warm-up would be a shadow default and an owner proposal, 2.12).
D-D10-14 (after the first registered run, 2026-12-17 14:56-14:57 UTC; 2.14). That run stopped five arms at their first data read: D10.5
  imported the bot copy's livebot into the batch process, which put the copy's histstore into sys.modules, and lib's snapshot guard then
  (rightly) refused every later store access, so D10.5, D10.3, D10.4, D10.6 and D10.1 raised before computing anything (their register
  lines say 'ran', code error). D10.2 reads no store data and completed; its result stands. Fix: the bot copy runs in a child process
  (d105_child: a fresh interpreter that imports only the copy's modules and checks that no snapshot module is loaded); nothing else changed.
  The five arms are rerun once, registered again (kind 'variant', note 'rerun after code error, D-D10-14') and counted (2.9); no second
  vault_open (the batch's one stands).
D-D10-15 (after the D-D10-14 rerun, 15:10 UTC; 2.14). In that rerun D10.3 raised at its first line (lib_engine.monthly_deposits refuses a
  tz-aware end date; the end is now the string '2026-12-08'), before any ledger was built; nothing else changed. D10.3 is rerun once more,
  registered again and counted (note 'rerun after code error, D-D10-15'). The other four arms of the D-D10-14 rerun stand; the code of that
  rerun is kept in out/D10/code_rerun14/.
D-D10-16 (after the D-D10-14 rerun; 2.14). D10.4's pool of "price errors >= 1%" was coded as |log error| >= 1%, which leaves out the
  +1% limit and +1% CEX.IO spike injections (log 1.01 = 0.995%), against D-D10-10 ("the limit errors >= 1% ... the CEX.IO spikes"). Fixed:
  the relative error |price / true touch - 1| >= 1%. A bug that changes results: D10.4 is rerun in full, registered again and counted
  (note 'rerun after bug fix, D-D10-16'); the D-D10-14 result is kept in D10.json as D104_rerun14.
D-D10-17 (after the D-D10-16 rerun; 2.14). D10.4's detection was counted per decision point: a point counted as detected when either of
  its two faulty orders (the buy and the sell) was flagged. D-D10-10 does not state the unit, and each faulty order is itself an injected
  price error, so the per-order count (each order with its own error >= 1% counts, detected only if that order is flagged) is added and
  reported beside; the verdict is stated under both counts, the stricter one deciding if they differ. The registered per-point numbers are
  unchanged (same seeds, same points). Counted rerun of D10.4 (note 'rerun with the per-order count, D-D10-17'); the D-D10-16 result is
  kept in D10.json as D104_rerun16.
  (D-D10-16 and D-D10-17 were both made after D10.4 outcomes had been written to the register: the D-D10-14 rerun's at 16:39 UTC and the
  D-D10-16 rerun's at 16:58 UTC. Both made the rule stricter: arm B went from met to not met, and arm C meets both counts.)
D-D10-18 (verification round 1, 2026-12-22; 2.14). A bug in D10.4's reference-robustness sub-test (the merged
  microstructure_orderflow-H12V). d104_stress scored "the composite" as the median of Bitstamp, Binance-adjusted and the CEX.IO mid
  (H9V's band-2 reference), but the quantity it scores is the deviation of that same CEX.IO mid. For three values,
  |mid - median| <= min(|mid - Bitstamp|, |mid - Binance-adjusted|) at every minute. So the dispersion half of the adoption rule
  could not fail, and the false-flag half was biased toward the composite. H12V defines its composite as the median of Binance
  USD-adjusted and Bitstamp, with no CEX.IO quote in it. Fix: the adoption rule (PREREG: "the composite reference is adopted if its
  stress-minute dispersion and false-flag counts are both lower than each single source's") now scores H12V's composite, 'c2' =
  nanmedian(Bitstamp, Binance-adjusted). With both present, that is their mean; with one missing, it is the other. The Binance
  adjustment is D-D10-10's (prior 1,440-minute rolling median of log(Bitstamp / Binance)). Reported beside, never deciding:
  (i) the three-source median, labelled self-referential, with a count of the minutes that break the bound above (0 expected);
  (ii) the note's adjustment, a prior 60-minute rolling median (min 30 minutes), applied to the composite and to Binance alone
  ('c2_60', 'bn60'). Arms A, B and C keep H9V's band-2 reference, the three-source median, for their false alarms and detection
  (H9V and H1 define it so; the pass rule reads it as before). 'c2' is added as a fourth reference column: false alarms, detection
  of errors >= 1% and false blocks under reference faults, descriptive. A per-reference table of the pass bars for every arm is
  added too. Nothing else changes (same points, seeds and recipes), and the comp, bs and bn numbers must reproduce the D-D10-17
  rerun exactly (checked after the run). Disclosure: the verifier's report, read before this rerun, already gave the 'c2' stress
  numbers (main window 4.57 bp and 19 flags against Bitstamp's 3.82 bp and 14). The choice of 'c2' follows H12V's definition and
  the self-reference defect, not those numbers. D10.4 is rerun in full (2.14: a bug fix that changes results reruns all arms of
  the entry), registered again and counted (note 'rerun after bug fix, D-D10-18'). The D-D10-17 result is kept in D10.json as
  D104_rerun17.
Development: the D10.1 fast path was checked on 6 dev days off the grid (max |dE| only); the D10.4 and D10.3 code on synthetic minute
series; D10.5 on a synthetic book (the bot copy trades and journals); the D10.2 port by reproducing the gap study's published in-sample
counts (benchmark numbers already published). No outcome of any D10 arm on real data was computed or printed before the registered run."""
import os, sys, json, time, math, pickle, hashlib, glob, csv, tempfile, shutil, traceback
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'   # 2 workers at most; fork-safe
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import guards_ref_d10 as G

BATCH = 'D10'
OUTD = os.path.join(lib.OUT, BATCH)
SEEDS = {f'D10.{i}': lib.seed_of(1000 + i) for i in range(1, 7)}
BOTCOPY = os.path.join(lib.CACHE, 'botcopy', 'D10')
GAP = os.path.join(lib.SCRATCH, 'goal_research', 'invariants', 'work')
CAPS = (85., 250., 1000.)
END = lib.T('2025-12-08'); S3_END = lib.T('2026-12-08')
DAY = pd.Timedelta(days=1)
KINDS = ('spike_up', 'spike_dn', 'stale2h', 'missing', 'oc_x10', 'oc_stale4')
ARMS = [('D10.1', 'rule_enforcement_reliability-H3', 'does one bad bar change the daily decision'),
        ('D10.2', 'rule_enforcement_reliability-H4V', 'SLO alerting (merged: -H4)'),
        ('D10.3', 'patents_formal-H6', 'unexplained-P&L integrity brake'),
        ('D10.4', 'patents_formal-H9V', 'dual-band dynamic collar (merged: patents_formal-H1, microstructure_orderflow-H12V)'),
        ('D10.5', 'patents_formal-H13V', 'order-insensitive decision-replay hash'),
        ('D10.6', 'oss_bots_architecture-H4', 'warm-up invariance')]
WINDOW = {'D10.1': ('2014-01-01', '2025-12-08'), 'D10.2': ('2024-09-30', '2026-12-09'), 'D10.3': ('2017-08-17', '2026-12-08'),
          'D10.4': ('2024-09-30', '2026-12-09'), 'D10.5': ('2025-11-01', '2025-11-30'), 'D10.6': ('2024-01-01', '2026-12-08')}
_LOG = [None]


def TT(x):
    """a UTC timestamp from a string or a (tz-aware or naive) timestamp (lib.T refuses a tz-aware one)"""
    x = pd.Timestamp(x)
    return x.tz_convert('UTC') if x.tzinfo else x.tz_localize('UTC')


def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if _LOG[0]:
        with open(_LOG[0], 'a') as f: f.write(s + '\n')


def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, float): return None if not math.isfinite(x) else x
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (pd.Timestamp,)): return str(x)
    return x


def code_files():
    fs = [os.path.join(HERE, f) for f in ('b_D10.py', 'b_D10_core.py', 'guards_ref_d10.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]
    return [f for f in fs if os.path.exists(f)]


def botcopy_manifest_ok():
    root = os.path.join(BOTCOPY, 'BTC_Bot_Live'); bad = []
    for ln in open(os.path.join(BOTCOPY, 'MANIFEST.sha256')):
        h, p = ln.split(None, 1); p = p.strip()
        if lib.sha256_file(os.path.join(root, p)) != h: bad.append(p)
    return bad


def arm_config(arm, prereg):
    return dict(arm=arm, prereg=prereg, seed=SEEDS[arm], batch=BATCH, choices='b_D10.py docstring D-D10-*', botcopy_manifest=lib.sha256_file(os.path.join(BOTCOPY, 'MANIFEST.sha256')))


# ====================================================================================== D10.1
_C = [None]


def d101_grid():
    rng = np.random.default_rng(SEEDS['D10.1']); off = int(rng.integers(0, 14))
    days = pd.date_range(lib.T('2014-01-01') + pd.Timedelta(days=off), END - 4 * DAY, freq='14D')
    return days, off


def _d101_one(job):
    import b_D10_core as K
    C = _C[0]; kind, D, col = job; t0 = time.time()
    try:
        E, Ec, ok = K.variant_E(C, kind, D, col)
        r = K.compare(C, E, Ec, kind, D, END)
        r.update(kind=kind, day=str(D.date()), col=col, ok=bool(ok), sec=round(time.time() - t0, 2))
    except Exception:
        r = dict(kind=kind, day=str(D.date()), col=col, error=traceback.format_exc()[-1500:])
    return r


def d101_monitor(C, jobs):
    """the data-quality monitor (D-D10-4): clean false alarms and the detection of every injection"""
    import b_D10_core as K
    P = K.MON; out = {}
    tsec = C.mi.as_unit('s').asi8.astype(np.int64); X = C.m.values
    w0 = int(np.searchsorted(tsec, int(lib.T('2014-01-01').timestamp()))); w1 = int(np.searchsorted(tsec, int((END + DAY).timestamp())))
    xv0 = int(np.searchsorted(tsec, int(lib.T('2017-08-17').timestamp())))
    bn = K.binance_aligned(C); cbs = X[:, 3]
    with np.errstate(invalid='ignore', divide='ignore'): lr = np.log(cbs) - np.log(bn)
    med, sig = K.xv_stats(lr, P['xv_win'])
    yrs_xv = (tsec[w1 - 1] - tsec[xv0]) / (365.25 * 86400); yrs_all = (tsec[w1 - 1] - tsec[w0]) / (365.25 * 86400)
    sel_xv = np.zeros(len(tsec), bool); sel_xv[xv0:w1] = True; sel_all = np.zeros(len(tsec), bool); sel_all[w0:w1] = True
    # (a) cross-venue spike, with the grid
    grid = {}
    for fl in K.MON_GRID['xv_floor']:
        for k in K.MON_GRID['xv_k']:
            a = K.xv_alarm(lr, med, sig, k, fl) & sel_xv; n, _ = K.episodes(tsec, a, P['merge_min'] * 60); grid[f'floor{fl}_k{k}'] = dict(episodes=n, per_year=n / yrs_xv)
    a_xv = K.xv_alarm(lr, med, sig, P['xv_k'], P['xv_floor']) & sel_xv
    n_a, st_a = K.episodes(tsec, a_xv, P['merge_min'] * 60)
    # (b) repeated bar
    run = K.rep_runs(X, X[:, 4] > 0); a_rep = (run >= P['rep_n'] - 1) & sel_all
    n_b, st_b = K.episodes(tsec, a_rep, P['merge_min'] * 60)
    # (c) cross-venue stale
    a_st = K.stale_xv(cbs, bn, P['stale_min'], P['stale_move']) & sel_xv
    n_c, st_c = K.episodes(tsec, a_st, P['merge_min'] * 60)
    # (d) completeness, per decision day
    cnt = pd.Series(1, index=C.bin_lab).groupby(level=0).sum()
    dd = cnt[(cnt.index >= lib.T('2014-01-01')) & (cnt.index <= END)]
    full_days = pd.date_range(lib.T('2014-01-01'), END, freq='D')
    cnt_full = dd.reindex(full_days).fillna(0)
    a_day = cnt_full < P['day_min_frac'] * 1440
    # (e) Coin Metrics
    cm = C.cm
    jmp, stale, jcols = K.cm_checks(cm, P['cm_jump'], P['cm_med'], P['cm_stale_cols'])
    cmw = (cm.index >= lib.T('2014-01-01')) & (cm.index <= END)
    cmgrid = {}
    for jx in K.MON_GRID['cm_jump']:
        j2, _, _ = K.cm_checks(cm, jx, P['cm_med'], P['cm_stale_cols']); cmgrid[f'x{jx}'] = int(j2[cmw].sum())
    out['clean'] = dict(years_xv=yrs_xv, years_all=yrs_all,
                        xv_spike=dict(episodes=n_a, per_year=n_a / yrs_xv, first=[str(pd.Timestamp(x, unit='s')) for x in st_a[:20]]),
                        repeat_bar=dict(episodes=n_b, per_year=n_b / yrs_all, first=[str(pd.Timestamp(x, unit='s')) for x in st_b[:20]]),
                        xv_stale=dict(episodes=n_c, per_year=n_c / yrs_xv, first=[str(pd.Timestamp(x, unit='s')) for x in st_c[:20]]),
                        incomplete_day=dict(days=int(a_day.sum()), per_year=float(a_day.sum()) / yrs_all, list=[str(x.date()) for x in a_day.index[a_day.values]][:40]),
                        cm_jump=dict(rows=int(jmp[cmw].sum()), per_year=float(jmp[cmw].sum()) / yrs_all, by_col={c: int(jcols[c][cmw].sum()) for c in jcols.columns},
                                     first=[str(x.date()) for x in jmp[cmw].index[jmp[cmw].values]][:30]),
                        cm_stale=dict(rows=int(stale[cmw].sum()), per_year=float(stale[cmw].sum()) / yrs_all),
                        xv_grid=grid, cm_jump_grid=cmgrid,
                        minutes_without_binance_after_2017=int(np.isnan(bn[xv0:w1]).sum()))
    tot_xv = n_a + n_c + (n_b + int(a_day.sum()) + int(jmp[cmw].sum()) + int(stale[cmw].sum())) * yrs_xv / yrs_all
    out['clean']['all_checks_per_year_2017on'] = (n_a / yrs_xv + n_c / yrs_xv + n_b / yrs_all + float(a_day.sum()) / yrs_all + float(jmp[cmw].sum()) / yrs_all + float(stale[cmw].sum()) / yrs_all)
    # detection of every injection
    det = []
    for (kind, D, col) in jobs:
        r = dict(kind=kind, day=str(D.date()), col=col, xv_avail=bool(D >= lib.T('2017-08-17')))
        if kind in ('spike_up', 'spike_dn', 'stale2h'):
            cor = K.corrupt_minutes(C, kind, D)
            if cor is None: r['det'] = None; det.append(r); continue
            r0, r1 = cor['r0'], cor['r1']; a0 = max(r0 - 3000, 0)
            Xl = X[a0:r1].copy(); Xl[r0 - a0:r1 - a0] = cor['new']
            with np.errstate(invalid='ignore', divide='ignore'): lrl = np.log(Xl[:, 3]) - np.log(bn[a0:r1])
            ml, sl = K.xv_stats(lrl, P['xv_win'])
            aa = K.xv_alarm(lrl, ml, sl, P['xv_k'], P['xv_floor'])[r0 - a0:]
            rr = K.rep_runs(Xl, Xl[:, 4] > 0)[r0 - a0:] >= P['rep_n'] - 1
            ss = K.stale_xv(Xl[:, 3], bn[a0:r1], P['stale_min'], P['stale_move'])[r0 - a0:]
            r.update(xv=bool(aa.any()), rep=bool(rr.any()), stale=bool(ss.any()), det=bool(aa.any() or rr.any() or ss.any()))
        elif kind == 'missing':
            r.update(day_check=True, det=True)
        else:
            cm2, ok = K.cm_with(C, kind, D, col)
            if not ok: r['det'] = None; det.append(r); continue
            j2, s2, _ = K.cm_checks(cm2, P['cm_jump'], P['cm_med'], P['cm_stale_cols'])
            if kind == 'oc_x10': r.update(det=bool(j2.get(D, False)))
            else:
                rows = [D + k * DAY for k in range(4)]
                r.update(det=bool(any(bool(s2.get(x, False)) or bool(j2.get(x, False)) for x in rows)), first_stale_row=bool(s2.get(D, False)))
        det.append(r)
    out['detection'] = det
    return out


def summarize_101(res, mon):
    rows = [r for r in res if 'error' not in r]
    by = {}
    for kind in KINDS:
        R = [r for r in rows if r['kind'] == kind and r.get('ok')]
        n = len(R)
        if not n: by[kind] = dict(n=0); continue
        by[kind] = dict(n=n, noop=sum(1 for r in rows if r['kind'] == kind and not r.get('ok')),
                        share_any_end=sum(r['any_end'] for r in R) / n, share_imm=sum(r['any_imm'] for r in R) / n, share_30=sum(r['any_30'] for r in R) / n,
                        share_E0_any=sum(r['any_E0'] for r in R) / n,
                        mean_share_days=float(np.mean([r['n_days'] / max(r['n_eval'], 1) for r in R])), max_days=max(r['n_days'] for r in R),
                        days_changed_total=sum(r['n_days'] for r in R), eval_days_total=sum(r['n_eval'] for r in R),
                        share_days_pooled=sum(r['n_days'] for r in R) / max(1, sum(r['n_eval'] for r in R)))
    trig = {k: v.get('share_any_end', 0) > .01 for k, v in by.items()}
    trig_imm = {k: v.get('share_imm', 0) > .01 for k, v in by.items()}
    trig_30 = {k: v.get('share_30', 0) > .01 for k, v in by.items()}
    D = [d for d in mon['detection'] if d.get('det') is not None]
    det = {}
    for kind in KINDS:
        R = [d for d in D if d['kind'] == kind]
        R2 = [d for d in R if d['xv_avail']]
        det[kind] = dict(n=len(R), rate=(sum(d['det'] for d in R) / len(R)) if R else None, n_2017=len(R2), rate_2017=(sum(d['det'] for d in R2) / len(R2)) if R2 else None)
    rule = any(trig.values())
    return dict(by_kind=by, triggers=trig, triggers_immediate=trig_imm, triggers_30d=trig_30, rule_met=rule, monitor_detection=det,
                errors=[r for r in res if 'error' in r][:5])


# ====================================================================================== D10.2
class _Stub:
    def __init__(self, *a, **k): pass
    def __setstate__(self, s): self.__dict__['_state'] = s


class SafeUnpickler(pickle.Unpickler):
    """loads the gap study's pickles without importing any bot or scratch module (their objects become stubs)"""
    OK = ('builtins', 'collections', 'numpy', 'pandas', 'datetime', 'copyreg', '_codecs')
    def find_class(self, mod, name):
        if mod.split('.')[0] in self.OK: return super().find_class(mod, name)
        return _Stub


def gap_load(p): return SafeUnpickler(open(p, 'rb')).load()


def replay_rows(D):
    keys = D['keys']; return [dict(zip(keys, r)) for r in D['rows']]


def d102_rates(runs_replay, runs_machine):
    """false alerts per account-week for both policies on the given runs"""
    out = {}
    for pol in ('frozen', 'h4v'):
        fa = 0; wk = 0.; by = {}; tick = 0
        for rows in runs_replay:
            if not rows: continue
            eps = G.Episodes.frozen(rows) if pol == 'frozen' else G.Episodes.h4v(rows)
            fa += len(eps); wk += (rows[-1]['t'] - rows[0]['t'] + 60.) / (7 * 86400)
            for k, a, b in eps: by[k] = by.get(k, 0) + 1
            if pol == 'h4v': tick += len([e for e in G.Episodes.h4v(rows, tickets=True) if e[0].startswith('TICKET')])
        wr = wk; far = fa
        fam = 0; wkm = 0.; bym = {}; tickm = 0
        for run in runs_machine:
            rows = run['rows']
            eps = G.Episodes.frozen(rows) if pol == 'frozen' else G.Episodes.h4v(rows)
            cl = G.classify_machine(run, eps)
            fam += sum(1 for e in cl if not e['true']); wkm += (run['t1'] - run['t0']) / (7 * 86400)
            for e in cl:
                if not e['true']: bym[e['inv']] = bym.get(e['inv'], 0) + 1
            if pol == 'h4v': tickm += len([e for e in G.Episodes.h4v(rows, tickets=True) if e[0].startswith('TICKET')])
        out[pol] = dict(replay=dict(false=far, weeks=wr, per_week=far / wr if wr else None, by=by), machine=dict(false=fam, weeks=wkm, per_week=fam / wkm if wkm else None, by=bym),
                        pooled=dict(false=far + fam, weeks=wr + wkm, per_week=(far + fam) / (wr + wkm) if (wr + wkm) else None))
        if pol == 'h4v': out[pol]['tickets'] = dict(replay=tick, machine=tickm)
    return out


PRIMARY = ('E01', 'E02', 'E03a', 'E03b', 'E04', 'E05', 'E06', 'E12', 'E14', 'E23', 'E28', 'E33', 'E35', 'E36', 'V-a', 'V-b', 'V-c', 'V-d', 'F1a', 'F1b', 'F2', 'F24', 'F28', 'F42')


def first_diff_alert(res, pol):
    F, Cn = res.get('fault'), res.get('clean'); o = res.get('onset_f'); oc = res.get('onset_c', o)
    if F is None or o is None: return None
    epf = G.Episodes.frozen(F) if pol == 'frozen' else G.Episodes.h4v(F)
    epc = (G.Episodes.frozen(Cn) if pol == 'frozen' else G.Episodes.h4v(Cn)) if Cn else []
    for s in range(o, len(F)):
        j = s - o + (oc if oc is not None else o)
        of = G.open_at(epf, F[s]['t']); occ = G.open_at(epc, Cn[j]['t']) if (Cn and 0 <= j < len(Cn)) else set()
        d = of - occ
        if d: return dict(steps=s - o, sec=float(F[s]['t'] - F[o]['t']), by=sorted(d))
    return dict(steps=None, sec=None, by=[])


def first_diff_l0(res):
    F, Cn = res.get('fault'), res.get('clean'); o = res.get('onset_f'); oc = res.get('onset_c', o)
    if F is None or o is None: return None
    for s in range(o, len(F)):
        j = s - o + (oc if oc is not None else o)
        bf = G.l0(F[s], G.FROZEN) - {'I7a'}; bc = (G.l0(Cn[j], G.FROZEN) - {'I7a'}) if (Cn and 0 <= j < len(Cn)) else set()
        if bf - bc: return s - o
    return None


def d102(cat_path, targets, closes):
    R = {}
    t0 = time.time()
    rp = sorted(glob.glob(os.path.join(GAP, 'out_rp', 'is0_*.pkl'))); ho = sorted(glob.glob(os.path.join(GAP, 'out_rp', 'ho0_*.pkl')))
    rp_rows = {os.path.basename(p): replay_rows(gap_load(p)) for p in rp}
    ho_rows = {os.path.basename(p): replay_rows(gap_load(p)) for p in ho}
    held = [r for k, r in rp_rows.items() if k >= 'is0_2025-07-01']; fit = [r for k, r in rp_rows.items() if k < 'is0_2025-07-01']
    mach_ho = []; mach_is = []
    for f in ('f0', 'f10', 'f25', 'f25btc'):
        mach_ho += gap_load(os.path.join(GAP, 'out_m', f'ho_{f}.pkl'))['runs']; mach_is += gap_load(os.path.join(GAP, 'out_m', f'tune_{f}.pkl'))['runs']
    R['files'] = dict(replay_fit=sorted(k for k in rp_rows if k < 'is0_2025-07-01'), replay_held=sorted(k for k in rp_rows if k >= 'is0_2025-07-01'), replay_s3=sorted(ho_rows),
                      machine_held_runs=len(mach_ho), machine_is_runs=len(mach_is))
    R['prereg_pool'] = d102_rates(held, mach_ho); log('D10.2 pooled (pre-registered) done', round(time.time() - t0))
    R['fit_pool'] = d102_rates(fit, mach_is); log('D10.2 fit pool done', round(time.time() - t0))
    R['gapstudy_heldout_pool_S3'] = d102_rates(list(ho_rows.values()), mach_ho); log('D10.2 S3 pool done', round(time.time() - t0))
    # catalogue: the 22 primary faults
    cat = gap_load(cat_path); det = {}
    for nm in PRIMARY:
        res = cat.get(nm)
        if res is None: det[nm] = None; continue
        det[nm] = dict(frozen=first_diff_alert(res, 'frozen'), h4v=first_diff_alert(res, 'h4v'), l0=first_diff_l0(res))
    groups = {}
    for nm, d in det.items():
        g = 'F1' if nm.startswith('F1') else 'E03' if nm.startswith('E03') else nm
        groups.setdefault(g, []).append((nm, d))
    comp = {}
    for g, items in groups.items():
        def worst(pol):
            v = []
            for nm, d in items:
                if d is None or d[pol] is None or d[pol]['steps'] is None: return None
                v.append(d[pol]['steps'])
            return max(v)
        f_, h_ = worst('frozen'), worst('h4v')
        ok = (h_ is not None and (f_ is None or h_ <= f_)) or (h_ is None and f_ is None)
        comp[g] = dict(frozen=f_, h4v=h_, no_later=ok)
    R['catalogue'] = dict(per_fault=det, per_group=comp, all_no_later=all(v['no_later'] for v in comp.values()),
                          frozen_detected=sum(v['frozen'] is not None for v in comp.values()), h4v_detected=sum(v['h4v'] is not None for v in comp.values()), groups=len(comp))
    # injected missed and late decisions (replay held-out days)
    days = pd.date_range(lib.T('2025-07-01'), END, freq='D'); inj = []
    for D in days:
        tg = targets.get(D); tp = targets.get(D - DAY)
        if tg is None or tp is None or not np.isfinite(tg) or not np.isfinite(tp): continue
        px = closes.get(D - DAY, np.nan)
        dev_btc = abs(tg - tp) * 90. / px if np.isfinite(px) else np.nan
        big = bool(np.isfinite(dev_btc) and dev_btc > G.LOT_BTC)
        for kind, late in (('missed', None), ('late30', 30), ('late180', 180)):
            h4v_det = True; h4v_delay = 1.        # the first 1-minute check after the 15-minute deadline
            if kind == 'missed': fz = 60. if big else None
            else: fz = 60. if (big and late > 60 + 0) else None
            inj.append(dict(day=str(D.date()), kind=kind, big=big, h4v_delay_min=h4v_delay, frozen_delay_min=None if fz is None else fz + 0.))
    agg = {}
    for kind in ('missed', 'late30', 'late180'):
        X = [x for x in inj if x['kind'] == kind]
        agg[kind] = dict(n=len(X), h4v_detected=sum(1 for x in X if x['h4v_delay_min'] is not None), frozen_detected=sum(1 for x in X if x['frozen_delay_min'] is not None),
                         target_change_days=sum(1 for x in X if x['big']))
    R['decisions'] = dict(agg=agg, deadline_min_after_bar=15)
    pp = R['prereg_pool']
    R['met'] = bool(pp['h4v']['pooled']['per_week'] < pp['frozen']['pooled']['per_week'] and R['catalogue']['all_no_later'])
    R['vs_published_045'] = bool(pp['h4v']['pooled']['per_week'] < .45)
    return R


# ====================================================================================== D10.3
def replay_book_d10(day0, day1, top_qty=.01, level_bp=1., pad_bp=2.2, trades=True):
    """corrected copy of lib.replay_book (L.12; D-D10-12, the defect D9 found as D-D9-10): the same rows, with the minute times in epoch
    seconds through as_unit('s'), and the CEX.IO quote read only where the range reaches 2024-09-30. Returns the book frame B (t, bid, ask,
    ...) and the trade rows."""
    CEX0 = lib.T('2024-09-30')
    m = lib.minutes(day0, day1); mi = m.index.as_unit('s'); t = (mi.asi8 + 60).astype(np.int64)
    B = pd.DataFrame(dict(t=t, bid=(m.close * (1 - pad_bp * 1e-4)).values, ask=(m.close * (1 + pad_bp * 1e-4)).values), index=mi)
    if TT(day1) > CEX0:
        try: q = lib.cex_quotes(max(TT(day0), CEX0), day1)
        except IndexError: q = None
        if q is not None and len(q):
            q = q.copy(); q.index = q.index.as_unit('s')
            qi = q.index.intersection(B.index)
            B.loc[qi, 'bid'] = q.loc[qi, 'bid'].values; B.loc[qi, 'ask'] = q.loc[qi, 'ask'].values
            extra = q.index.difference(B.index)
            if len(extra):
                E = pd.DataFrame(dict(t=(extra.asi8 + 60).astype(np.int64), bid=q.loc[extra, 'bid'].values, ask=q.loc[extra, 'ask'].values), index=extra)
                B = pd.concat([B, E]).sort_index()
    B['bq1'] = top_qty; B['aq1'] = top_qty; B['b1'] = B.bid * (1 - level_bp * 1e-4); B['a1'] = B.ask * (1 + level_bp * 1e-4)
    if not trades: return B, None
    vol = m.volume.where(m.flag != 1, 0.)
    tr = [(float(a), float(b), float(c), float(d) / 2, float(d) / 2) for a, b, c, d in zip(t, m.low.values, m.high.values, vol.values)]
    return B, tr


FAULTS3 = ('duplicate', 'missed', 'wrong_side', 'size_x10', 'fee', 'partial', 'stale_balance')


def d103_size(r, cap, mark_t, mark_p, t_end):
    """the clean ledger's false trips and every fault's detection at one account size"""
    L = r['L']; L = L[(L.time >= lib.T('2017-08-17')) & (L.time < t_end)].copy()
    dep = [(t, x) for t, x in r['_deps'] if lib.T('2017-08-17') < t < min(t_end, lib.T('2025-12-09'))]      # the clean count: S1/S2 part only
    taker = .0002                                   # cex0: 0% fee + 2 bp on taker trades (core trades, bid exits); bid fills at the level, no fee
    fills = []
    for row in L.itertuples(index=False):
        s = 1 if row.side == 'BUY' else -1; q = float(row.btc); p = float(row.price)
        if s > 0: v = q * p * (1 + taker) if row.track == 'CORE' else q * p
        else: v = q * p * (1 - taker)
        fills.append((row.time, s, q, v, row.track))
    tsec = mark_t
    def idx_of(ts):
        # the cycle that contains the event: the minute ending at ts (a 5-minute bar's time is its end)
        return int(np.searchsorted(tsec, int(pd.Timestamp(ts).timestamp()) - 60, side='left'))
    eq_days = r['days'].value
    out = dict(n_fills=len(fills), n_deposits=len(dep))
    # clean ledger: U is 0 except the deposit read lag (one cycle) and cent rounding, which the books copy from the venue
    tr_level = 0; tr_cycle = 0
    for t, x in dep:
        b = G.PnLBrake(.25, 2, 'level'); b2 = G.PnLBrake(.25, 1, 'cycle')
        seq = [(x, 0.), (0., 0.), (0., 0.)]      # (venue - books USD) at the deposit cycle, the next, the one after
        for k, (du, db) in enumerate(seq):
            tr_level += b.check(k, du, db, 0., 0., 1.); tr_cycle += b2.check(k, du, db, 0., 0., 1.)
    yrs = (min(t_end, lib.T('2025-12-09')) - lib.T('2017-08-17')).days / 365.25
    out['clean'] = dict(false_trips_level=tr_level, false_trips_cycle=tr_cycle, years=yrs, per_year_level=tr_level / yrs, per_year_cycle=tr_cycle / yrs,
                        note='U = 0 on clean fills (the books copy the venue amount); deposits recorded one read late')
    tols = dict(t005=.05, t010=.10, t025=.25, t050=.50, t100=1.00)
    res = {f: [] for f in FAULTS3}
    H = 7 * 1440
    for (ts, s, q, v, track) in fills:
        k = idx_of(ts)
        if k >= len(mark_p) - 2: continue
        P = mark_p[k:min(k + H, len(mark_p))]
        day = pd.Timestamp(ts).floor('D'); eq = float(eq_days.asof(day)) if len(eq_days) else cap
        p_eff = v / q if q > 0 else np.nan
        for f in FAULTS3:
            if f == 'duplicate': du, db = s * v, -s * q
            elif f == 'missed': du, db = -s * v, s * q
            elif f == 'wrong_side': du, db = -2 * s * v, 2 * s * q
            elif f == 'size_x10': du, db = 9 * s * v, -9 * s * q
            elif f == 'fee': du, db = -.0025 * v, 0.
            elif f == 'partial': du, db = -s * v / 2, s * q / 2
            else: du, db = None, None
            if f == 'stale_balance':
                U = np.zeros(len(P)); n5 = min(5, len(P)); U[:n5] = -s * (q * P[:n5] - v)
                bal_rec = True
            else:
                U = du + db * P; bal_rec = (abs(db) >= 1e-8) or (abs(du) > .25)
            d = dict(t=str(ts), s3=bool(pd.Timestamp(ts) >= lib.T('2025-12-09')), track=track, side=int(s), usd=v, eq=eq, U0=float(U[0]), U1=float(U[1]) if len(U) > 1 else None, err_pct=float(np.max(np.abs(U[:2])) / eq * 100) if eq else None,
                     recon=bool(bal_rec))
            for nm, tol in tols.items():
                br = np.abs(U) > tol; both = br[:-1] & br[1:]
                first = int(np.argmax(both)) + 1 if both.any() else None
                d[f'lvl_{nm}'] = first
            # the literal per-cycle form at 0.25: a trip at the onset cycle (|U0| > tol) or the next (|U1 - U0| > tol)
            d['cyc_t025'] = 0 if abs(U[0]) > .25 else (1 if len(U) > 1 and abs(U[1] - U[0]) > .25 else None)
            for nm, fr in (('e001', .001), ('e010', .01)):
                tol = fr * eq; br = np.abs(U) > tol; both = br[:-1] & br[1:]; d[f'lvl_{nm}'] = int(np.argmax(both)) + 1 if both.any() else None
            res[f].append(d)
    out['faults'] = summarize_103(res, False); out['faults_s3'] = summarize_103(res, True)
    out['all_within1'] = all(v.get('within1_level', 0) == 1. for v in out['faults'].values() if v.get('n'))
    out['n_fills'] = sum(1 for d in res['missed'] if not d['s3']); out['n_fills_s3'] = sum(1 for d in res['missed'] if d['s3'])
    return out


def summarize_103(res, s3):
    summ = {}
    for f in FAULTS3:
        X = [d for d in res[f] if d['s3'] == s3]; n = len(X)
        if not n: summ[f] = dict(n=0); continue
        w1 = lambda key: sum(1 for d in X if d.get(key) is not None and d[key] <= 1) / n
        big = [d for d in X if d['err_pct'] is not None and d['err_pct'] > 1.]
        summ[f] = dict(n=n, within1_level=w1('lvl_t025'), within1_cycle=sum(1 for d in X if d['cyc_t025'] is not None) / n,
                       grid_within1={nm: w1(f'lvl_{nm}') for nm in ('t005', 't010', 't025', 't050', 't100', 'e001', 'e010')},
                       within_7d_level=sum(1 for d in X if d['lvl_t025'] is not None) / n,
                       median_latency_min=float(np.median([d['lvl_t025'] for d in X if d['lvl_t025'] is not None])) if any(d['lvl_t025'] is not None for d in X) else None,
                       median_abs_U0=float(np.median([abs(d['U0']) for d in X])), n_err_gt_1pct=len(big),
                       within1_err_gt_1pct=(sum(1 for d in big if d['lvl_t025'] is not None and d['lvl_t025'] <= 1) / len(big)) if big else None,
                       recon_detects=sum(1 for d in X if d['recon']) / n)
    return summ


def d103(key):
    import lib_engine as LE
    B, _ = replay_book_d10('2017-08-16', '2026-12-10', trades=False)
    mark_t = (B.t.values - 60).astype(np.int64); mark_p = ((B.bid + B.ask) / 2).values
    o = np.argsort(mark_t, kind='stable'); mark_t = mark_t[o]; mark_p = mark_p[o]
    R = {}
    for cap in CAPS:
        amt = 50. if cap >= 1000 else 25.
        deps = LE.monthly_deposits('2017-08-17', amt, end='2026-12-08')
        r = LE.run('cex0', capital=cap, start='2017-08-17', X=dict(dep=LE.deposit_bars(deps)), key=key, **LE.v7ns_kw())
        r['_deps'] = deps
        R[str(cap)] = dict(main=d103_size(r, cap, mark_t, mark_p, S3_END + DAY))
        log('D10.3', cap, 'done')
    R['met'] = all(R[str(c)]['main']['all_within1'] and R[str(c)]['main']['clean']['per_year_level'] <= 1. for c in CAPS)
    return R


# ====================================================================================== D10.4
def d104_data(day0, day1):
    """the minute grid of CEX.IO quotes with Bitstamp and Binance closes at the same minute"""
    q = lib.cex_quotes(day0, day1); q.index = q.index.as_unit('s')
    t = q.index.asi8.astype(np.int64)
    def at(fr):
        fr = fr[~fr.index.duplicated(keep='last')].sort_index(); ft = fr.index.as_unit('s').asi8.astype(np.int64); fc = fr.close.values.astype(float)
        j = np.searchsorted(ft, t, side='right') - 1; ok = (j >= 0) & ((t - ft[np.clip(j, 0, len(ft) - 1)]) <= 300)
        out = np.full(len(t), np.nan); out[ok] = fc[j[ok]]; return out
    lo = TT(day0) - 2 * DAY
    bs = at(lib.minutes(lo, day1)[['close']]); bn = at(lib.binance_minutes(lo, day1)[['close']])
    return dict(t=t, bid=q.bid.values.astype(float), ask=q.ask.values.astype(float), bs=bs, bn=bn)


ARM_P = dict(k=3., c=2., M=24, vel=.02, vel_L=5)
REFS = ('comp', 'bs', 'bn', 'c2')          # D-D10-18: H12V's composite c2 added as a fourth (descriptive) reference column


def d104_features(D, P=ARM_P, ref_kind='comp'):
    """every quantity the arms read, at every minute, from the arrays in D (prior data only where the rule says prior)"""
    t = D['t']; bid = D['bid']; ask = D['ask']; mid = (bid + ask) / 2; bs = D['bs']; bn = D['bn']
    with np.errstate(invalid='ignore', divide='ignore'):
        lbsbn = np.log(bs / bn)
    if ref_kind in ('c2_60', 'bn60'):                     # D-D10-18 sensitivity: the note's 60-minute adjustment (prior minutes only)
        med = pd.Series(lbsbn).rolling(60, min_periods=30).median().shift(1).values
    else:
        med = pd.Series(lbsbn).rolling(1440, min_periods=60).median().shift(1).values
    bna = bn * np.exp(med)
    if ref_kind == 'comp': ref = np.nanmedian(np.vstack([bs, bna, mid]), axis=0)            # H9V's band-2 reference (contains the CEX.IO mid)
    elif ref_kind in ('c2', 'c2_60'): ref = np.nanmedian(np.vstack([bs, bna]), axis=0)     # D-D10-18: H12V's composite, CEX.IO mid excluded
    elif ref_kind == 'bs': ref = bs.copy()
    elif ref_kind in ('bn', 'bn60'): ref = bna.copy()
    else: raise KeyError(ref_kind)
    lref = np.log(ref); lmid = np.log(mid)
    rv = G.rolling_rv(lref, 60)
    x = np.fmax(np.abs(np.log(bid / ref)), np.abs(np.log(ask / ref)))
    hs = np.log(ask / bid) / 2
    band = P['c'] * G.hourly_prior_max(t, x, P['M'])
    w1 = P['c'] * G.hourly_prior_max(t, hs, P['M'])
    vel = np.fmax(G.velocity(lref, P['vel_L']), G.velocity(lmid, P['vel_L']))
    return dict(mid=mid, ref=ref, rv=rv, band=band, w1=w1, vel=vel)


def d104_flags(px_buy, px_sell, bid, ask, mid, f, i, P=ARM_P, k=None, c_scale=1.):
    """(A, B, C) flags at minute i for a buy at px_buy and a sell at px_sell: dict arm -> (buy flagged, sell flagged)"""
    k = P['k'] if k is None else k
    ref = f['ref'][i]; rv = f['rv'][i]; band = f['band'][i] * c_scale; w1 = f['w1'][i] * c_scale; vel = f['vel'][i]
    out = {}
    def off(px, lim):
        return bool(np.isfinite(lim) and np.isfinite(ref) and abs(math.log(px / ref)) > lim) if px > 0 else True
    midoff = lambda lim: bool(np.isfinite(lim) and np.isfinite(ref) and abs(math.log(mid / ref)) > lim)
    a_lim = k * rv if np.isfinite(rv) else np.nan
    out['A'] = (off(px_buy, a_lim) or midoff(a_lim), off(px_sell, a_lim) or midoff(a_lim))
    out['B'] = (off(px_buy, band) or midoff(band), off(px_sell, band) or midoff(band))
    def b1(px):
        if not (np.isfinite(w1)): return False
        return bool(px < bid * math.exp(-w1) or px > ask * math.exp(w1))
    vh = bool(np.isfinite(vel) and vel > P['vel'])
    out['C'] = (b1(px_buy) or off(px_buy, band) or midoff(band) or vh, b1(px_sell) or off(px_sell, band) or midoff(band))
    return out


def d104_window(D, lo, hi, seed, n_pts=2000):
    t = D['t']; R = {}
    sel = (t >= int(lo.timestamp())) & (t < int((hi + DAY).timestamp()))
    dp = sel & (((t // 60) % 5) == 4)
    idx = np.flatnonzero(dp)
    F = {rk: d104_features(D, ref_kind=rk) for rk in REFS}
    # clean false alarms
    fa = {}
    for rk in REFS:
        f = F[rk]; cnt = {a: 0 for a in 'ABC'}; grid = {}
        for i in idx:
            fl = d104_flags(D['bid'][i], D['ask'][i], D['bid'][i], D['ask'][i], f['mid'][i], f, i)
            for a in 'ABC':
                if fl[a][0] or fl[a][1]: cnt[a] += 1
        fa[rk] = {a: dict(n=cnt[a], share=cnt[a] / len(idx)) for a in 'ABC'}
    R['decision_points'] = int(len(idx)); R['false_alarms'] = fa
    # grid (composite): k for A, c for B/C
    f = F['comp']; g = {}
    for k in (2., 3., 4., 6.):
        g[f'A_k{k}'] = sum(1 for i in idx if any(d104_flags(D['bid'][i], D['ask'][i], D['bid'][i], D['ask'][i], f['mid'][i], f, i, k=k)['A'])) / len(idx)
    for cs in (1.5, 2., 3.):
        n_b = 0; n_c = 0
        for i in idx:
            fl = d104_flags(D['bid'][i], D['ask'][i], D['bid'][i], D['ask'][i], f['mid'][i], f, i, c_scale=cs / ARM_P['c'])
            n_b += any(fl['B']); n_c += any(fl['C'])
        g[f'B_c{cs}'] = n_b / len(idx); g[f'C_c{cs}'] = n_c / len(idx)
    R['grid_false'] = g
    # faults
    rng = np.random.default_rng(seed)
    cand = idx[idx > 1600]
    pts = np.sort(rng.choice(cand, size=min(n_pts, len(cand)), replace=False))
    specs = [('limit', x) for x in (.005, -.005, .01, -.01, .02, -.02, .05, -.05, .10, -.10)] + [('unit', 10.), ('unit', .1)] + \
            [('cexspike', y) for y in (.01, -.01, .02, -.02, .05, -.05)] + [('cexstale', L) for L in (10, 30, 60)] + \
            [('refspike', y) for y in (.01, -.01, .02, -.02, .05, -.05)] + [('refstale', 60)]
    det = {}
    for (kind, x) in specs:
        rec = {rk: {a: [0, 0] for a in 'ABC'} for rk in REFS}; big = {rk: {a: [0, 0] for a in 'ABC'} for rk in REFS}
        bigo = {rk: {a: [0, 0] for a in 'ABC'} for rk in REFS}          # D-D10-17: per order
        for i in pts:
            a0 = max(i - 1600, 0); sl = slice(a0, i + 1); ii = i - a0
            L = {k_: (D[k_][sl].copy() if k_ != 't' else D['t'][sl]) for k_ in ('t', 'bid', 'ask', 'bs', 'bn')}
            tb, ta = D['bid'][i], D['ask'][i]                     # the true touch
            if kind == 'cexspike': L['bid'][ii] *= (1 + x); L['ask'][ii] *= (1 + x)
            elif kind == 'cexstale': L['bid'][ii - x + 1:ii + 1] = L['bid'][ii - x]; L['ask'][ii - x + 1:ii + 1] = L['ask'][ii - x]
            elif kind == 'refspike': L['bs'][ii] *= (1 + x)
            elif kind == 'refstale': L['bs'][ii - x + 1:ii + 1] = L['bs'][ii - x]
            pb, ps = L['bid'][ii], L['ask'][ii]
            if kind == 'limit': pb, ps = pb * (1 + x), ps * (1 + x)
            elif kind == 'unit': pb, ps = pb * x, ps * x
            err = max(abs(pb / tb - 1), abs(ps / ta - 1))      # D-D10-16: the relative price error, as D-D10-10 defines the pool
            for rk in REFS:
                f = d104_features(L, ref_kind=rk)
                fl = d104_flags(pb, ps, L['bid'][ii], L['ask'][ii], f['mid'][ii], f, ii)
                for a in 'ABC':
                    hit = fl[a][0] or fl[a][1]
                    rec[rk][a][0] += 1; rec[rk][a][1] += int(hit)
                    if err >= .01 - 1e-9: big[rk][a][0] += 1; big[rk][a][1] += int(hit)
                    for side, e_ in ((0, abs(pb / tb - 1)), (1, abs(ps / ta - 1))):
                        if e_ >= .01 - 1e-9: bigo[rk][a][0] += 1; bigo[rk][a][1] += int(fl[a][side])
        det[f'{kind}_{x}'] = dict(all={rk: {a: dict(n=v[0], flagged=v[1], rate=v[1] / v[0] if v[0] else None) for a, v in rec[rk].items()} for rk in rec},
                                  err_ge_1pct={rk: {a: dict(n=v[0], flagged=v[1]) for a, v in big[rk].items()} for rk in big},
                                  err_ge_1pct_orders={rk: {a: dict(n=v[0], flagged=v[1]) for a, v in bigo[rk].items()} for rk in bigo})
    R['faults'] = det
    pool = {}
    for rk in REFS:
        for a in 'ABC':
            n = 0; h = 0
            for nm, d in det.items():
                if nm.startswith('ref'): continue
                n += d['err_ge_1pct'][rk][a]['n']; h += d['err_ge_1pct'][rk][a]['flagged']
            pool[f'{rk}_{a}'] = dict(n=n, detected=h, rate=h / n if n else None)
    R['pool_ge_1pct'] = pool
    poolo = {}
    for rk in REFS:
        for a in 'ABC':
            n = 0; h = 0
            for nm, d in det.items():
                if nm.startswith('ref'): continue
                n += d['err_ge_1pct_orders'][rk][a]['n']; h += d['err_ge_1pct_orders'][rk][a]['flagged']
            poolo[f'{rk}_{a}'] = dict(n=n, detected=h, rate=h / n if n else None)
    R['pool_ge_1pct_orders'] = poolo
    fb = {}
    for rk in REFS:
        for a in 'ABC':
            n = 0; h = 0
            for nm, d in det.items():
                if not nm.startswith('ref'): continue
                n += d['all'][rk][a]['n']; h += d['all'][rk][a]['flagged']
            fb[f'{rk}_{a}'] = dict(n=n, false_blocks=h, rate=h / n if n else None)
    R['ref_fault_false_blocks'] = fb
    return R


def d104_stress(D, lo, hi, p99_by_day):
    """reference robustness on stress minutes (the merged microstructure_orderflow-H12V). D-D10-18: the adoption rule scores H12V's
    composite c2 = median(Bitstamp, Binance-adjusted), CEX.IO mid excluded; the three-source median (comp) is reported beside with the
    self-reference bound check; c2_60 / bn60 (the note's 60-minute adjustment) are a sensitivity. Nothing but c2 decides."""
    t = D['t']; sel = (t >= int(lo.timestamp())) & (t < int((hi + DAY).timestamp()))
    bs = D['bs']; lbs = np.log(bs); r60 = np.abs(lbs - np.r_[np.full(60, np.nan), lbs[:-60]])
    day = pd.to_datetime(t, unit='s', utc=True).floor('D')
    thr = pd.Series(p99_by_day).reindex(day).values
    stress = sel & np.isfinite(r60) & np.isfinite(thr) & (r60 > thr)
    out = dict(minutes=int(stress.sum()))
    F = {}
    for rk in ('comp', 'c2', 'bs', 'bn', 'c2_60', 'bn60'):
        f = d104_features(D, ref_kind=rk); F[rk] = f
        with np.errstate(invalid='ignore', divide='ignore'):
            dv_all = np.log(f['mid'] / f['ref'])
        dev = dv_all[stress]; dev = dev[np.isfinite(dev)]
        rsd = 1.4826 * float(np.median(np.abs(dev - np.median(dev)))) if len(dev) else None
        with np.errstate(invalid='ignore'):
            flB = int(np.sum(np.isfinite(f['band'][stress]) & (np.abs(dv_all[stress]) > f['band'][stress])))
        out[rk] = dict(robust_sd=rsd, false_flags_B=flB, false_flags_C=flB, n=int(len(dev)))
    def adopt_of(c, singles):
        return {a: bool(all(out[c]['robust_sd'] is not None and out[s]['robust_sd'] is not None and out[c]['robust_sd'] < out[s]['robust_sd']
                            and out[c][f'false_flags_{a}'] < out[s][f'false_flags_{a}'] for s in singles)) for a in ('B', 'C')}
    out['composite_adopted'] = adopt_of('c2', ('bs', 'bn'))                     # D-D10-18: the rule, on H12V's composite
    out['composite3_adopted_selfref'] = adopt_of('comp', ('bs', 'bn'))          # the pre-fix reading (self-referential), reported
    out['composite60_adopted'] = adopt_of('c2_60', ('bs', 'bn60'))              # sensitivity, never decides
    # the self-reference bound: |log mid - log comp| <= min(|log mid - log bs|, |log mid - log bna|) wherever all three exist
    with np.errstate(invalid='ignore', divide='ignore'):
        lm = np.log(F['comp']['mid']); lc = np.log(F['comp']['ref']); lb = np.log(bs); la = np.log(F['bn']['ref'])
        ok3 = np.isfinite(lm) & np.isfinite(lc) & np.isfinite(lb) & np.isfinite(la)
        dc = np.abs(lm - lc); bound = np.fmin(np.abs(lm - lb), np.abs(lm - la))
        viol = ok3 & (dc > bound + 1e-12); is_med = ok3 & (dc <= 1e-15)
    out['selfref_bound'] = dict(minutes_all3=int((ok3 & sel).sum()), violations=int((viol & sel).sum()), mid_is_composite=int((is_med & sel).sum()),
                                stress_all3=int((ok3 & stress).sum()), stress_violations=int((viol & stress).sum()), stress_mid_is_composite=int((is_med & stress).sum()))
    return out


def d104_p99(days):
    """the expanding 99th percentile of Bitstamp |60-minute log return| from 2014-01-01, known before each day"""
    m = lib.minutes(lib.T('2014-01-01'), days[-1] + DAY)['close']
    l = np.log(m.values.astype(float)); r = np.abs(l[60:] - l[:-60]); tt = m.index.as_unit('s').asi8[60:]
    out = {}
    for d in days:
        k = int(np.searchsorted(tt, int(d.timestamp())))
        v = r[:k]; v = v[np.isfinite(v)]
        out[d] = float(np.percentile(v, 99)) if len(v) else np.nan
    return out


def d104():
    R = {}
    D = d104_data(lib.T('2024-09-30'), lib.T('2026-12-10'))
    days_main = pd.date_range(lib.T('2024-09-30'), END, freq='D'); days_s3 = pd.date_range(lib.T('2025-12-09'), lib.T('2026-12-09'), freq='D')
    p99 = d104_p99(days_main.append(days_s3))
    R['main'] = d104_window(D, lib.T('2024-09-30'), END, SEEDS['D10.4']); log('D10.4 main window done')
    R['main']['stress'] = d104_stress(D, lib.T('2024-09-30'), END, p99)
    R['s3'] = d104_window(D, lib.T('2025-12-09'), lib.T('2026-12-09'), SEEDS['D10.4'] + 1, n_pts=1000); log('D10.4 S3 done')
    R['s3']['stress'] = d104_stress(D, lib.T('2025-12-09'), lib.T('2026-12-09'), p99)
    m = R['main']; arms_ok = {}
    for a in 'ABC':
        fa = m['false_alarms']['comp'][a]['share']; dr = m['pool_ge_1pct'][f'comp_{a}']['rate']
        dro = m['pool_ge_1pct_orders'][f'comp_{a}']['rate']
        arms_ok[a] = dict(false_share=fa, det_rate=dr, det_rate_orders=dro, met=bool(fa <= .001 and dr is not None and dr >= .99),
                          met_per_order=bool(fa <= .001 and dro is not None and dro >= .99))
    R['arms'] = arms_ok; R['met'] = any(v['met'] and v['met_per_order'] for v in arms_ok.values())       # D-D10-17: both counts
    R['composite_adopted'] = m['stress']['composite_adopted']                                           # D-D10-18: H12V's composite
    for w_ in ('main', 's3'):                                                                           # D-D10-18: the bars on every reference (descriptive)
        P_ = R[w_]; abr = {}
        for rk in REFS:
            for a in 'ABC':
                fa = P_['false_alarms'][rk][a]['share']; dr = P_['pool_ge_1pct'][f'{rk}_{a}']['rate']; dro = P_['pool_ge_1pct_orders'][f'{rk}_{a}']['rate']
                abr[f'{rk}_{a}'] = dict(false_share=fa, det_rate=dr, det_rate_orders=dro,
                                        met=bool(fa <= .001 and dr is not None and dr >= .99 and dro is not None and dro >= .99))
        P_['arms_by_ref'] = abr
    return R


# ====================================================================================== D10.5
def d105_child(pin, pout):
    """runs in a fresh interpreter (D-D10-14): only the bot copy's modules are imported (livebot, replayvenue and what they import), never
    lib's snapshot, so the bot copy and the batch-L snapshot cannot mix in one sys.modules. Input: the replay book rows, trade rows, Bitstamp
    minute closes and the day targets (prepared by the parent from the store); output: the API call log, the journals, the config."""
    D = pickle.load(open(pin, 'rb'))
    APP = os.path.join(BOTCOPY, 'BTC_Bot_Live', 'app')
    sys.path.insert(0, APP)
    import importlib
    LB = importlib.import_module('livebot'); RV = importlib.import_module('replayvenue')
    bad = [n for n, m_ in list(sys.modules.items()) if getattr(m_, '__file__', None) and os.path.abspath(m_.__file__).startswith(lib.SNAP)]
    if bad: raise RuntimeError(f'snapshot modules in the bot-copy process: {bad}')
    for m_ in (LB, RV):
        if not os.path.abspath(m_.__file__).startswith(os.path.abspath(APP)): raise RuntimeError(f'{m_.__name__} not from the bot copy: {m_.__file__}')
    book = D['book']; trades = D['trades']; bs_t = D['bs_t']; bs_c = D['bs_c']; targets = D['targets']
    lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '5', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    t0 = float(book[0][0])
    v = RV.ReplayVenue(book, trades, limits=lim, fm=0., ft=0., bal={'USD': 85., 'BTC': 0.}, t0=t0, max_orders_day=500)
    calls = []

    class LogVenue:
        def __init__(self, v_): object.__setattr__(self, '_v', v_)
        def __getattr__(self, k):
            a = getattr(self._v, k)
            if callable(a) and not k.startswith('_') and k not in ('step',):
                def w(*args, **kw):
                    r_ = a(*args, **kw)
                    try: calls.append(dict(t=float(self._v.now), m=k, args=json.loads(json.dumps(args, default=str)), kw=json.loads(json.dumps(kw, default=str)), res=json.loads(json.dumps(r_, default=str))))
                    except Exception: calls.append(dict(t=float(self._v.now), m=k, args=str(args), res=str(r_)))
                    return r_
                return w
            return a
        def __setattr__(self, k, val): setattr(self._v, k, val)

    home = tempfile.mkdtemp(prefix='d10rp_', dir=os.path.join(lib.SCRATCH, 'd10run')); os.makedirs(home + '/state', exist_ok=True)
    cfg = dict(poll_sec=60, sleeves=dict(core=True, bid=False, swing=False, lab=False))
    bot = LB.LiveBot(home, cfg=cfg, clock=lambda: v.now, sim_quote=v._quote, log=lambda *a: None, notify=lambda m: None)
    bot.venue = LogVenue(v)
    bot.st.update(mode='live', started_at=t0, start_equity=85., start_price=float(book[0][1]), flows_v80=True, halt_mode='entry')
    last_plan = -1e18; j = 0; errs = 0; plans = {}; err_txt = []
    for row in book:
        tt = float(row[0]); v.step(tt)
        while j + 1 < len(bs_t) and bs_t[j + 1] <= tt: j += 1
        if bs_t[j] <= tt: bot.px_live = (float(bs_c[j]), float(bs_t[j]))
        if tt - last_plan >= 300:
            day = time.strftime('%Y-%m-%d', time.gmtime(tt - 1)); tg = targets.get(day)       # days.target of day D = the target the engine trades to on D
            if tg is not None and np.isfinite(tg):
                bot.set_plan(dict(t=day, px=float(bot.px_live[0]), twin=dict(core_target=float(tg), v7_target=float(tg), decision_day=day), harvest=dict(vol=.02, gate=False, k=1., m=2., widen=1.)))
                plans[day] = float(tg)
            last_plan = tt
        try: bot.step()
        except Exception:
            errs += 1
            if len(err_txt) < 5: err_txt.append(traceback.format_exc()[-600:])
    stdir = None
    for root, ds, fs in os.walk(home):
        if 'journal.csv' in fs: stdir = root
    jr = list(csv.DictReader(open(os.path.join(stdir, 'journal.csv'), encoding='utf-8'))) if stdir else []
    lf = [json.loads(x) for x in open(os.path.join(stdir, 'orders_life.jsonl'), encoding='utf-8')] if stdir and os.path.exists(os.path.join(stdir, 'orders_life.jsonl')) else []
    cfg_full = json.loads(json.dumps(bot.cfg, default=str))
    shutil.rmtree(home, ignore_errors=True)
    out = dict(calls=calls, jr=jr, lf=lf, cfg=cfg_full, plans=plans, errs=errs, err_txt=err_txt, placed=len(v.placed), cancels=len(v.cancels),
               fills=sum(1 for o in v.ords.values() if o['filled'] > 0), livebot=LB.__file__, replayvenue=RV.__file__)
    pickle.dump(out, open(pout + '.tmp', 'wb'), protocol=5); os.replace(pout + '.tmp', pout)


def d105(targets):
    import subprocess
    d0, d1 = lib.T('2025-11-01'), lib.T('2025-12-01')
    B, trades = replay_book_d10(d0 - DAY, d1 + DAY)
    B = B[(B.t > int(d0.timestamp())) & (B.t <= int(d1.timestamp()))]
    book = [tuple(float(v) for v in r) for r in B[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
    bs = lib.minutes(d0 - DAY, d1 + DAY); bs_t = (bs.index.as_unit('s').asi8 + 60).astype(float); bs_c = bs.close.values.astype(float)
    tg = {str(TT(k).date()): float(x) for k, x in targets.items() if d0 - 2 * DAY <= TT(k) <= d1 + DAY}
    wd = os.path.join(lib.SCRATCH, 'd10run'); os.makedirs(wd, exist_ok=True)
    pin = os.path.join(wd, 'd105_in.pkl'); pout = os.path.join(wd, 'd105_out.pkl')
    for p_ in (pin, pout):
        if os.path.exists(p_): os.remove(p_)
    pickle.dump(dict(book=book, trades=trades, bs_t=bs_t, bs_c=bs_c, targets=tg), open(pin, 'wb'), protocol=5)
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    cp = subprocess.run([sys.executable, os.path.join(HERE, 'b_D10.py'), '--d105-child', pin, pout], cwd=wd, env=env, capture_output=True, text=True, timeout=7200)
    if cp.returncode != 0 or not os.path.exists(pout): raise RuntimeError(f'D10.5 child failed: {cp.returncode} {cp.stderr[-2000:]}')
    X = pickle.load(open(pout, 'rb')); os.remove(pin); os.remove(pout)
    calls = X['calls']; jr = X['jr']; lf = X['lf']; cfg_full = X['cfg']; plans = X['plans']; errs = X['errs']
    def tnum(s):
        try: return float(pd.Timestamp(s, tz='UTC').timestamp())
        except Exception: return None
    days = {}
    for d in pd.date_range(d0, d1 - DAY, freq='D'):
        a, b = d.timestamp(), (d + DAY).timestamp(); ds = str(d.date())
        recs = [dict(kind='header', t=a, day=ds, cfg=cfg_full, target=plans.get(ds))]
        recs += [dict(kind='quote', t=float(r[0]), bid=float(r[1]), ask=float(r[2])) for r in book if a < r[0] <= b]
        recs += [dict(kind='api', **c) for c in calls if a < c['t'] <= b]
        for r in jr:
            tn = tnum(r.get('t'))
            if tn is not None and a <= tn < b: recs.append(dict({('jkind' if k == 'kind' else k): r[k] for k in r if k != 't'}, kind='journal', t=tn, t_text=r.get('t')))
        for r in lf:
            tn = r.get('t') if isinstance(r.get('t'), (int, float)) else tnum(r.get('t'))
            if tn is not None and a <= tn < b: recs.append(dict({('lkind' if k == 'kind' else k): v_ for k, v_ in r.items() if k != 't'}, kind='life', t=float(tn)))
        days[ds] = recs
    rng = np.random.default_rng(SEEDS['D10.5'])
    out = dict(days=len(days), steps=len(book), errors=errs, error_text=X['err_txt'], placed=X['placed'], cancels=X['cancels'], fills=X['fills'],
               journal_rows=len(jr), life_rows=len(lf), api_calls=len(calls), bot_modules=dict(livebot=X['livebot'], replayvenue=X['replayvenue']))
    raw_fm = 0; can_fm = 0; comps = 0; nontrivial = 0; inj = {}; per_day = {}
    def permute(recs):
        R2 = [json.loads(json.dumps(r)) for r in recs]
        for r in R2:
            if r.get('kind') == 'api' and isinstance(r.get('res'), list) and len(r['res']) > 1: rng.shuffle(r['res'])
        groups = {}
        for r in R2: groups.setdefault(round(float(r['t']), 3), []).append(r)
        o = []
        for tk in sorted(groups):
            g = groups[tk]; rng.shuffle(g); o += g
        return o
    def inject(recs, kind):
        R2 = [json.loads(json.dumps(r)) for r in recs]
        def pick(pred):
            c = [i for i, r in enumerate(R2) if pred(r)]
            return int(rng.choice(c)) if c else None
        if kind == 'config':
            i = pick(lambda r: r['kind'] == 'header'); R2[i]['cfg']['chase_minutes'] = float(R2[i]['cfg'].get('chase_minutes', 15)) + 1; return R2
        if kind == 'quote_bid':
            i = pick(lambda r: r['kind'] == 'quote')
            if i is None: return None
            R2[i]['bid'] = round(R2[i]['bid'] + .1, 2); return R2
        if kind == 'balance':
            i = pick(lambda r: r['kind'] == 'api' and r['m'] == 'balances' and isinstance(r.get('res'), dict))
            if i is None: return None
            res = R2[i]['res']; k_ = 'USD' if 'USD' in res else next(iter(res))
            if isinstance(res[k_], dict): kk = next(k for k in res[k_]); res[k_][kk] = float(res[k_][kk]) + .01
            else: res[k_] = float(res[k_]) + .01
            return R2
        if kind == 'price':
            i = pick(lambda r: r['kind'] == 'journal' and r.get('price') not in (None, ''))
            if i is None: return None
            R2[i]['price'] = str(round(float(R2[i]['price']) + .1, 2)); return R2
        if kind == 'qty':
            i = pick(lambda r: r['kind'] == 'journal' and r.get('qty') not in (None, ''))
            if i is None: return None
            R2[i]['qty'] = format(float(R2[i]['qty']) + 1e-8, '.8f'); return R2
        if kind == 'side':
            i = pick(lambda r: r['kind'] == 'journal' and r.get('side') in ('buy', 'sell'))
            if i is None: return None
            R2[i]['side'] = 'sell' if R2[i]['side'] == 'buy' else 'buy'; return R2
        raise KeyError(kind)
    for ds, recs in days.items():
        h_raw = G.raw_hash(recs); h_can = G.canonical_hash(recs); pd_ = dict(records=len(recs), raw_fm=0, can_fm=0)
        for rep in range(2):
            P = permute(recs); comps += 1
            if [json.dumps(x, sort_keys=True) for x in P] != [json.dumps(x, sort_keys=True) for x in recs]: nontrivial += 1
            rf = G.raw_hash(P) != h_raw; cf = G.canonical_hash(P) != h_can
            raw_fm += rf; can_fm += cf; pd_['raw_fm'] += int(rf); pd_['can_fm'] += int(cf)
            for kind in ('price', 'qty', 'side', 'config', 'quote_bid', 'balance'):
                Q = inject(P, kind)
                if Q is None: inj.setdefault(kind, [0, 0, 0])[2] += 1; continue
                x = inj.setdefault(kind, [0, 0, 0]); x[0] += 1; x[1] += int(G.canonical_hash(Q) != h_can)
        per_day[ds] = pd_
    out.update(comparisons=comps, nontrivial_permutations=nontrivial, raw_false_mismatch=raw_fm, raw_rate=raw_fm / comps, canonical_false_mismatch=can_fm,
               injections={k: dict(n=v_[0], detected=v_[1], skipped_no_field=v_[2]) for k, v_ in inj.items()}, per_day=per_day)
    tot = sum(v_[0] for v_ in inj.values()); dt_ = sum(v_[1] for v_ in inj.values())
    out['detection_rate'] = dt_ / tot if tot else None; out['injections_total'] = tot
    out['met'] = bool(can_fm == 0 and tot > 0 and dt_ == tot)
    return out


# ====================================================================================== D10.6
def d106(key):
    import lib_engine as LE, b_D10_core as K
    R = {}; t0 = time.time()
    s0 = lib.T('2024-01-01')
    ref = {cap: LE.run('cex0', capital=cap, start='2024-01-01', key=key, **LE.v7ns_kw()) for cap in CAPS}
    Ifull = LE.inputs()['I']; Ecf = W7c(Ifull)
    def cmp(r, rf):
        a = rf['days']; b = r['days']
        a = a[(a.index >= s0) & (a.index <= S3_END)]; b = b.reindex(a.index)
        dx = (b.exposure - a.exposure).abs()
        tg = ~((a.target == b.target) | (a.target.isna() & b.target.isna()))
        return dict(days=int(len(a)), exp_gt_001=int((dx > .01).sum()), share=float((dx > .01).mean()), max_abs=float(dx.max()), target_days=int(tg.sum()),
                    first=str(a.index[(dx > .01).values][0].date()) if (dx > .01).any() else None, s3_exp_gt_001=int((dx[dx.index >= lib.T('2025-12-09')] > .01).sum()))
    # the full-history path check: the same build from the store's first day equals the cached reference
    first_day = lib.minutes(None, None, frame=False)['em'][0] // 1440
    inpF = K.build_truncated(pd.Timestamp(int(first_day) * 86400, unit='s', tz='UTC'))
    R['full_path_check'] = dict(E0_max_abs=float((inpF['I']['E0'] - Ifull['E0']).abs().max()), runs={})
    for cap in CAPS:
        r = LE.run('cex0', capital=cap, start='2024-01-01', inp=inpF, key=key, **LE.v7ns_kw()); R['full_path_check']['runs'][str(cap)] = cmp(r, ref[cap])
    log('D10.6 full path check', round(time.time() - t0))
    for W in (100, 200, 400, 800):
        inp = K.build_truncated(s0 - pd.Timedelta(days=W))
        E0 = inp['I']['E0']; Ec = W7c(inp['I'])
        common = Ec.index[(Ec.index >= s0) & (Ec.index <= S3_END)]
        ecd = int((~((Ec.reindex(common) == Ecf.reindex(common)) | (Ec.reindex(common).isna() & Ecf.reindex(common).isna()))).sum())
        R[f'W{W}'] = dict(Ec_days_differ=ecd, E0_days_differ=int((~((E0.reindex(common) == Ifull['E0'].reindex(common)) | (E0.reindex(common).isna() & Ifull['E0'].reindex(common).isna()))).sum()),
                          runs={str(cap): cmp(LE.run('cex0', capital=cap, start='2024-01-01', inp=inp, key=key, **LE.v7ns_kw()), ref[cap]) for cap in CAPS})
        log('D10.6 W', W, round(time.time() - t0))
    inv_ws = [W for W in (100, 200, 400, 800) if all(R[f'W{W}']['runs'][str(c)]['exp_gt_001'] == 0 for c in CAPS)]
    R['smallest_invariant_W'] = min(inv_ws) if inv_ws else None
    R['live_warmup'] = 'full history (engine.py load_base / stream_base: the whole minute file, cut=None)'
    R['met'] = bool(all(R['full_path_check']['runs'][str(c)]['exp_gt_001'] == 0 for c in CAPS) and R['full_path_check']['E0_max_abs'] == 0)
    return R


def W7c(I):
    import lib_engine as LE
    return LE.W7.V.confirm(I['E0'], 5)


# ====================================================================================== main
def main(arms=None, rerun_note=None):
    arms = list(arms or [a for a, _, _ in ARMS])
    os.makedirs(OUTD, exist_ok=True); os.makedirs(os.path.join(lib.SCRATCH, 'd10run'), exist_ok=True); _LOG[0] = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    bad = botcopy_manifest_ok()
    if bad: raise RuntimeError(f'bot copy changed: {bad[:5]}')
    log('D10 run start; arms', arms, '; PREREG', prereg[:16], '; guards_ref_d10', lib.sha256_file(os.path.join(HERE, 'guards_ref_d10.py'))[:16])
    REG = lib.register(); K = {}
    for arm, hyp, what in ARMS:
        if arm in arms: K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D10)', arm_config(arm, prereg), WINDOW[arm], code_files(),
                                              kind='variant' if rerun_note else 'test', note=rerun_note)
    log('registered', {k: v[:16] for k, v in K.items()}, rerun_note or '')
    if not rerun_note and any(a in arms for a in ('D10.2', 'D10.3', 'D10.4', 'D10.6')): REG.vault_open(BATCH); log('vault_open counted (S3 slices of D10.2, D10.3, D10.4; D10.6 window)')
    pth = os.path.join(OUTD, 'D10.json')
    res = json.load(open(pth)) if (os.path.exists(pth) and len(arms) < 6) else {}
    res.update(prereg_sha256=prereg, code={os.path.basename(f): lib.sha256_file(f) for f in code_files()}, seeds=SEEDS,
               botcopy=dict(copied_at=open(os.path.join(BOTCOPY, 'COPIED_AT.txt')).read().strip(), manifest=lib.sha256_file(os.path.join(BOTCOPY, 'MANIFEST.sha256'))))
    res.setdefault('keys', {}).update(K); res.setdefault('errors', {})
    res.setdefault('code_by_arm', {}).update({a_: dict(res['code'], run_start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), note=rerun_note) for a_ in arms})
    for a_ in arms: res['errors'].pop(a_, None)
    if rerun_note and 'D-D10-16' in rerun_note and res.get('D104') and not res.get('D104_rerun14'): res['D104_rerun14'] = res['D104']      # kept (D-D10-16)
    if rerun_note and 'D-D10-17' in rerun_note and res.get('D104') and not res.get('D104_rerun16'): res['D104_rerun16'] = res['D104']      # kept (D-D10-17)
    if rerun_note and 'D-D10-18' in rerun_note and res.get('D104') and not res.get('D104_rerun17'): res['D104_rerun17'] = res['D104']      # kept (D-D10-18)
    def guard(arm, fn):
        try: return fn()
        except Exception:
            res['errors'][arm] = traceback.format_exc()[-3000:]; log('ERROR in', arm, res['errors'][arm][-800:]); return None
    def save():
        json.dump(jsonable(res), open(pth + '.tmp', 'w'), indent=1); os.replace(pth + '.tmp', pth)
    import lib_engine as LE
    bn85 = LE.bench('V7ns', 85., 'cex0')['days']; targets = {d: float(x) for d, x in bn85.target.items()}
    closes = {d: float(x) for d, x in LE.engine_close().items()}
    if 'D10.5' in arms:
        res['D105'] = guard('D10.5', lambda: d105(targets)); log('D10.5 done', round(time.time() - t0), 's'); save()
    if 'D10.2' in arms:
        res['D102'] = guard('D10.2', lambda: d102(os.path.join(GAP, 'out_cat_audited.pkl'), targets, closes)); log('D10.2 done', round(time.time() - t0), 's'); save()
    if 'D10.3' in arms:
        res['D103'] = guard('D10.3', lambda: d103(K['D10.3'])); log('D10.3 done', round(time.time() - t0), 's'); save()
    if 'D10.4' in arms:
        res['D104'] = guard('D10.4', d104); log('D10.4 done', round(time.time() - t0), 's'); save()
    if 'D10.6' in arms:
        res['D106'] = guard('D10.6', lambda: d106(K['D10.6'])); log('D10.6 done', round(time.time() - t0), 's'); save()
    if 'D10.1' in arms:
        def run101():
            import b_D10_core as Kc, multiprocessing as mp
            C = Kc.Clean(); _C[0] = C
            chk = float((C.E - LE.inputs()['I']['E0']).abs().max())
            days, off = d101_grid(); jobs = []
            for k, D in enumerate(days):
                for kind in KINDS:
                    col = None
                    if kind == 'oc_x10':
                        for j in range(7):
                            c_ = Kc.CM_FEAT[(k + j) % 7]
                            if D in C.cm.index and np.isfinite(C.cm.loc[D, c_]): col = c_; break
                        col = col or Kc.CM_FEAT[k % 7]
                    jobs.append((kind, D, col))
            log('D10.1 clean E0 check', chk, 'jobs', len(jobs), 'offset', off)
            mon = d101_monitor(C, jobs); log('D10.1 monitor done', round(time.time() - t0), 's')
            ctx = mp.get_context('fork'); out = []
            with ctx.Pool(2) as pool:
                for i, r in enumerate(pool.imap(_d101_one, jobs, chunksize=4)):
                    out.append(r)
                    if i % 200 == 0: log('D10.1', i, 'of', len(jobs), round(time.time() - t0), 's')
            s = summarize_101(out, mon)
            return dict(clean_E0_check_max_abs=chk, grid_offset=off, grid_days=len(days), runs=out, monitor=mon, summary=s, met=s['rule_met'])
        res['D101'] = guard('D10.1', run101); log('D10.1 done', round(time.time() - t0), 's'); save()
    # register lines
    key_of = dict(zip([a for a, _, _ in ARMS], ['D101', 'D102', 'D103', 'D104', 'D105', 'D106']))
    for arm in arms:
        d = res.get(key_of[arm])
        if d is None:
            REG.update(K[arm], 'ran', note='code error, see out/D10/D10.json errors'); continue
        n = dict(D101=len(d.get('runs', [])), D102=None, D103=None, D104=d.get('main', {}).get('decision_points') if arm == 'D10.4' else None, D105=d.get('comparisons'), D106=None).get(key_of[arm])
        REG.update(K[arm], 'ran', n=n)
        REG.update(K[arm], 'passed' if d.get('met') else 'failed', n=n, note=note_of(arm, d)[:400])
    res['prereg_sha256_end'] = lib.check_prereg(); res['wall_s'] = round(time.time() - t0)
    save(); log('D10 run end', res['wall_s'], 's; PREREG', res['prereg_sha256_end'][:16])
    return res


def note_of(arm, d):
    try:
        if arm == 'D10.1':
            s = d['summary']; return 'rule ' + ('met' if s['rule_met'] else 'not met') + '; share of injected days changing Ec (to 2025-12-08): ' + ', '.join(f"{k} {v.get('share_any_end', 0):.3f}" for k, v in s['by_kind'].items())
        if arm == 'D10.2':
            p = d['prereg_pool']; return f"pooled false/wk frozen {p['frozen']['pooled']['per_week']:.3f} h4v {p['h4v']['pooled']['per_week']:.3f}; primary faults no later: {d['catalogue']['all_no_later']}"
        if arm == 'D10.3':
            return '; '.join(f"{c}: " + ', '.join(f"{f} {v.get('within1_level', 0):.2f}" for f, v in d[c]['main']['faults'].items()) + f" false/yr {d[c]['main']['clean']['per_year_level']:.2f}" for c in ('85.0', '250.0', '1000.0'))
        if arm == 'D10.4':
            return '; '.join(f"{a}: false {v['false_share']:.4f} det {v['det_rate']:.3f} per order {v['det_rate_orders']:.3f}" for a, v in d['arms'].items()) + f"; H12V composite (Bitstamp, Binance) adopted {d['composite_adopted']}"
        if arm == 'D10.5':
            return f"canonical false mismatches {d['canonical_false_mismatch']} of {d['comparisons']}; raw {d['raw_false_mismatch']}; detection {d['detection_rate']}"
        if arm == 'D10.6':
            return f"live warm-up full history; " + '; '.join(f"W{W}: " + ','.join(str(d[f'W{W}']['runs'][c]['exp_gt_001']) for c in ('85.0', '250.0', '1000.0')) for W in (100, 200, 400, 800)) + f"; smallest invariant W {d['smallest_invariant_W']}"
    except Exception as e:
        return f'note error {e}'
    return ''


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--d105-child': d105_child(sys.argv[2], sys.argv[3])
    else: main([a for a in sys.argv[1:] if not a.startswith('--')] or None, rerun_note=('rerun after code error, D-D10-14' if '--rerun14' in sys.argv else 'rerun after code error, D-D10-15' if '--rerun15' in sys.argv else
                                                                          'rerun after bug fix, D-D10-16' if '--rerun16' in sys.argv else
                                                                          'rerun with the per-order count, D-D10-17' if '--rerun17' in sys.argv else
                                                                          'rerun after bug fix, D-D10-18' if '--rerun18' in sys.argv else None))
