"""L2-19: the classification of every research_V0.12 lib function whose code touches time (tests_l2/l2scan.time_touching finds them;
an unclassified one fails the meta-check, so a later sub-batch that adds a time-touching lib function must classify it here and give it
a four-resolution test).

Classes:
  'four'   a time-indexed function: it receives a time index, a time-indexed series or frame, or a time stamp, and its result could depend
           on that input's resolution. It needs a registered test (l2t.four_units) that passes at s, ms, us and ns with equal outputs and
           checks the time stamps and units.
  'source' it receives no time input: it builds its time index from integer epochs with an explicit unit, from date strings, or from
           the fixed window constants; its stamps are guarded by the lint (no raw unit assumption) and by its consumers' tests.
  'via'    its time parameters reach only the named lib functions (each a 'four' function; a helper of another module is named with its
           module, e.g. 'lib.minutes'), checked on the syntax tree: every read of such a parameter is a direct argument (positional or
           keyword) of a call to one of them, or an `is None` / `is not None` test.
  'engine' its time input reaches only the frozen engine's input build; a four-resolution test needs the full engine inputs, so it is
           reported DEFERRED by the meta-check until the regression run of the engine checks (A1-A10, L2-14, L2-15) covers it.
  'none'   a false positive of the token scan or of the parameter-name scan (the reason says which token or parameter and why it is
           not a time input).

L2 fix round of R1 (verifier finding): tests_l2/l2scan.time_touching also counts every function with a parameter named in TIME_PARAMS
(below), so a function that only passes a date argument on (lib_engine._run, _run_short, _rangebid_pair, bench, bench_path,
MinuteData.__init__ were missed by the token scan) must be classified too. Last fix round (finding A-7 of the re-check): one function
of that kind was still missed, lib_engine.scale_fn(m_daily), because its parameter's name was in no list. A parameter whose name reads
like a time (TIME_NAME) must now be in TIME_PARAMS or, with the reason why it is not a time input, in NOT_TIME (check L2-19-names).
"""
import re

REGISTRY = {
    # ---- lib.py: the time-unit helper, UTC normalization, loaders
    'lib._as_dtindex': ('four', 'input coercion of the time-unit helper'),
    'lib.epoch_s': ('four', 'the time-unit helper'),
    'lib.epoch_ms': ('four', 'the time-unit helper (milliseconds for API stamps)'),
    'lib.epoch_min': ('four', 'epoch minutes from epoch_s'),
    'lib.epoch_day': ('four', 'epoch days from epoch_s'),
    'lib.T': ('four', 'UTC normalization (L2-12)'),
    'lib._day': ('four', 'store day number of a date argument'),
    'lib.minutes': ('four', 'day0/day1 arguments; index from the store\'s epoch minutes'),
    'lib._alt_frame': ('four', 'day0/day1 arguments'),
    'lib.binance_minutes': ('four', 'day0/day1 arguments (through _alt_frame)'),
    'lib.quotes_frame': ('four', 'bid/ask frames on a time index (L2-2)'),
    'lib.cex_quotes': ('four', 'day0/day1 arguments (L2-2)'),
    'lib.daily_closes_ext': ('source', 'no time argument; index from the store\'s epoch days with unit s'),
    'lib.frame': ('four', 'day0/day1 arguments passed to Store.frame as day numbers'),
    'lib.cm': ('source', 'no time argument; index from frozen/cm_btc.csv date strings (utc=True), shifted by whole days'),
    'lib.rf': ('source', 'no time argument; index from frozen/rf_daily.csv date strings'),
    'lib.funding': ('source', 'no time argument; index from integer millisecond stamps with unit ms'),
    'lib.funding_daily': ('source', 'no time argument; daily sums of funding() by resample'),
    'lib.metrics': ('source', 'no time argument; index from date strings'),
    'lib._klines_frame': ('source', 'no time argument; index from integer ms or us open times with explicit units (its stamps are checked by test_l2_19 klines-stamps)'),
    'lib.premium': ('source', 'no time argument; frame from _klines_frame'),
    'lib._months': ('four', 'start/end arguments'),
    'lib.binance_klines': ('four', 'start/end arguments; frame from _klines_frame'),
    'lib.split_assets': ('four', 'a time-indexed frame (L2-1)'),
    'lib.quarterly_contracts': ('four', 'start/end arguments'),
    'lib.front_quarter': ('four', 'day argument'),
    'lib.quarterly_klines': ('four', 'start/end arguments'),
    'lib.bvol': ('four', 'start/end arguments'),
    'lib.deribit_dvol': ('four', 'start/end arguments converted to epoch ms'),
    'lib.fred': ('source', 'no time argument; index from FRED date strings'),
    'lib.cex_trades': ('four', 'day0/day1 arguments converted to epoch ms'),
    'lib.hl_funding': ('four', 'start/end arguments converted to epoch ms'),
    'lib.kraken_funding': ('source', 'no time argument; index from ISO stamps'),
    'lib.okx_funding': ('source', 'no time argument; index from integer ms stamps with unit ms'),
    'lib.okx_lending': ('source', 'no time argument; index from integer ms stamps with unit ms'),
    'lib.daily_close': ('four', 'day1 argument; days from the store\'s epoch minutes'),
    'lib.rv1_daily': ('source', 'no time argument; days from the snapshot\'s magnitude.daily_rv up to the fixed LAST_FULL'),
    'lib.rv5_daily': ('four', 'day1 argument; days from the store\'s epoch minutes'),
    'lib.closed_pairs': ('four', 'origins and refit time (label closure)'),
    'lib.check_origins': ('four', 'origins and window end'),
    'lib._scored': ('four', 'a time-indexed series and a window'),
    'lib._har_benchmark': ('four', 'start argument and the time-indexed rv5 frame'),
    'lib.ewma_sigma': ('four', 'a time-indexed close series'),
    'lib.sigma_hat': ('four', 'time-indexed close and forecast series (the switch date)'),
    'lib.crash_events': ('four', 'a time-indexed close series'),
    'lib.crash_registry': ('four', 'a time-indexed close series'),
    'lib.replay_frames': ('four', 'minute and quote frames on time indexes (L2-3)'),
    'lib.replay_book': ('four', 'day0/day1 arguments (L2-3)'),
    # ---- lib.py, sub-batch R3 (L2-20): the 28-frame loader and the phase grids (four-resolution tests in test_r3)
    'lib._window_days': ('four', 'day0/day1 arguments to store day numbers (L2-20)'),
    'lib.frame28': ('four', 'day0/day1 arguments (L2-20)'),
    'lib.frame28_windows': ('four', 'day0/day1 arguments; the window bounds through epoch_min (L2-20)'),
    'lib.phase_grid': ('four', 'day0/day1 arguments (L2-20, K8)'),
    'lib._frame_low': ('source', "no time argument: integer day numbers from _window_days; candles from the store's epoch minutes through tf28 (stamps checked by frame28's four-resolution test and K8)"),
    # ---- lib.py and lib_engine.py, L2 fix round of R3: the S3 guard (four-resolution tests in test_r3)
    'lib.s3_days': ('four', 'day0/day1 of a window request, checked against the first S3 day (the S3 guard)'),
    'lib.s3_end': ('four', 'an end stamp checked against the start of S3; the default ends from the fixed windows'),
    'lib.s3_cut': ('four', 'a time-indexed frame or series cut before S3'),
    'lib._dl_end': ('via', "end reaches only s3_end (the other use is V0.11's fixed default end, a date string)", dict(end=('s3_end',))),
    'lib._minutes_to_engine_close': ('via', 'end reaches only _day (the store day number); the minutes come from the store\'s epoch minutes', dict(end=('_day',))),
    'lib._files_before_s3': ('source', 'no time argument: file names with a month or a day in them against the fixed first S3 day'),
    'lib_engine.cut_inputs': ('four', 'an end day against the engine inputs\' bar and day indexes (the S3 guard on the engine inputs)'),
    'lib_engine._cut_bench': ('four', 'a stored benchmark path (daily frame and ledger stamps) cut at the end of S2'),
    'lib_engine._bench_file': ('four', 'start in the benchmark file name of the current vault state (through bench_path)'),
    'lib_engine._funding_daily': ('source', 'no time argument: the cached funding csv\'s integer millisecond stamps against the fixed start of S3'),
    'lib_engine.inputs': ('source', 'no time argument: the cached engine inputs, cut at the fixed end of S2 (cut_inputs, four-tested)'),
    # ---- lib.py, sub-batch R4 (L2-21, L2-22): the flow-neutral sleeve return and the R3 gate (four-resolution tests in test_r4)
    'lib.flow_neutral_returns': ('four', 'a time-indexed value series and its flows (L2-21)'),
    'lib.sleeve_returns': ('four', 'time-indexed value, lots value, close and flow series (L2-21)'),
    'lib.matched_excess': ('four', 'two time-indexed sleeve frames, required on the same days (L2-21; L2 fix round of R4)'),
    'lib._utc_stamps': ('four', 'an index as UTC instants for alignment (L2-21; L2 fix round of R4)'),
    'lib._on_value_days': ('four', 'a time-indexed series aligned to the value series by UTC instant, without a silent loss (L2-21; L2 fix round of R4)'),
    'lib.r3_record': ('four', 'the reference lots\' day stamps, time-indexed value and close series and the start argument (L2-22)'),
    'lib.r3_years': ('source', 'no time argument: an integer epoch day, read back with unit s; the years from the record\'s prepared epoch days (L2-22)'),
    'lib.r3_gate': ('four', 'day argument (L2-22)'),
    'lib.r3_gate_series': ('four', 'a DatetimeIndex of days (L2-22)'),
    'lib.r3_gate_flags': ('four', 'a time-indexed gate frame and window bounds (L2-22)'),
    'lib._check_value_days': ('four', 'the days of a value series: distinct and in time order (L2-21; last fix round, finding B-8)'),
    # ---- lib_engine.py, sub-batch R4 (L2-15, L2-23): window benchmarks, the capped account, the harvest port (tests in test_r4)
    'lib_engine._end_bar': ('four', 'the end stamp against the engine\'s bar index (L2-15, hook vi)'),
    'lib_engine._end_guard': ('four', 'the end stamp of an engine path against the start of S3 (the S3 guard on hook vi; L2 fix round of R4)'),
    'lib_engine._capv_bars': ('four', 'reset stamps against the engine\'s bar index (L2-15, hook v)'),
    'lib_engine.reset_dates': ('four', 'start/end arguments (L2-15)'),
    'lib_engine.bench_key': ('four', 'start/end arguments in the file name (L2-15)'),
    'lib_engine.bench_run': ('four', 'start/end arguments to the engine (L2-15; tested with a fake engine run and close)'),
    'lib_engine.bench_returns': ('four', 'a time-indexed benchmark path and its set-aside series (L2-15)'),
    'lib_engine.engine_days': ('four', 'the engine day of right-labelled bar stamps (L2-23)'),
    'lib_engine.utc_index': ('four', 'a bar index as a UTC DatetimeIndex (L2-23; L2 fix round of R4)'),
    'lib_engine._harvest_port': ('four', '5-minute bars on a time index; start/end arguments (L2-23)'),
    'lib_engine._per_bar': ('four', "a dated per-bar input against the bars' stamps (L2-23; last fix round, finding B-6)"),
    # ---- lib_engine.py
    'lib_engine.build_inputs': ('source', 'no time argument of lib; the frozen loader\'s own cut argument (a.cut) is read inside the frozen build'),
    'lib_engine.reduced_inputs': ('via', "vp, a daily Series, reaches only vp_align (its alignment to the frozen build's feature index); the rest is the frozen build", dict(vp=('vp_align',))),
    'lib_engine.vp_align': ('four', 'a daily Series aligned to a time index'),
    'lib_engine._bm_bars': ('four', 'a daily bid mask Series aligned to the engine index'),
    'lib_engine.deposit_bars': ('four', 'deposit time stamps against the engine\'s bar index'),
    'lib_engine.monthly_deposits': ('four', 'start/end arguments (L2-12)'),
    'lib_engine.bar_of_day': ('four', 'a daily Series aligned to the engine index'),
    'lib_engine.scale_fn': ('via', 'm_daily, a daily multiplier Series, reaches only bar_of_day (last fix round, finding A-7)', dict(m_daily=('bar_of_day',))),
    'lib_engine._real_end': ('via', 'end reaches only lib.s3_end (the S3 guard of series computed from the engine inputs; last fix round, finding B-1)', dict(end=('lib.s3_end',))),
    'lib_engine.daily_value': ('four', 'end argument on a time-indexed value series'),
    'lib_engine.engine_close': ('four', 'end argument; the engine index'),
    'lib_engine.build_benchmarks': ('four', 'start argument; the hold benchmark cut by the engine close index'),
    'lib_engine.MinuteData.idx': ('four', 'a time stamp searched in the store\'s epoch minutes'),
    # ---- found by the parameter-name scan (L2 fix round of R1; they only pass a date argument on, or the name is not a time input)
    'lib_engine._run': ('four', "start, normalized by _engine_start for the frozen engine's pd.Timestamp(start, tz='UTC') (fix round; tested with fake inputs and a fake engine that runs the frozen conversion)"),
    'lib_engine._run_short': ('four', 'start, normalized by _engine_start for the frozen simulate (fix round; tested like _run)'),
    'lib_engine._engine_start': ('four', 'a start argument to the UTC instant as a tz-naive ISO string for the frozen engine (fix round; tested through _run)'),
    'lib_engine._start_key': ('four', 'a start argument to the date key of a benchmark file name (fix round; tested through bench_path)'),
    'lib_engine._rangebid_pair': ('via', 'start reaches only _run', dict(start=('_run',))),
    'lib_engine.bench_path': ('four', 'start in the benchmark file name through _start_key (fix round: the UTC date, V0.11\'s names for date strings)'),
    'lib_engine.bench': ('via', 'start reaches only bench_path and _bench_file (the file of the current vault state; fix round of R3)', dict(start=('bench_path', '_bench_file'))),
    'lib_engine.MinuteData.__init__': ('via', 'day0/day1 reach only lib.minutes', dict(day0=('lib.minutes',), day1=('lib.minutes',))),
    'lib_engine.bench_window': ('none', 'parameter window: a window name of WINDOW_BOUNDS (S1, S1i, S2), not a time; its date strings go to bench_key (four-tested)'),
    'lib_engine.sim_ladder': ('none', 'parameter day: an integer day-number array (MinuteData.day = em // 1440), not a time stamp or index'),
    'lib_engine.harvest_engine': ('none', 'parameter day: the integer engine-day array of the inputs, not a time stamp or index'),
    'lib_engine.harvest_port_kernel': ('none', 'parameter day: the integer engine-day array (from engine_days, four-tested), not a time stamp or index'),
    'lib.begin_run': ('none', "parameter window: the trial's data-window label, hashed as str() into the key by the snapshot's trials.run_key (L2-17 requires begin_run's lines byte for byte); callers pass date strings, and str() of a Timestamp does not depend on its resolution"),
    'lib.Register.make_key': ('none', 'parameter window: the data-window label hashed by trials.run_key (as lib.begin_run)'),
    'lib.Register.register': ('none', 'parameter window: the data-window label passed to lib.begin_run (as lib.begin_run)'),
    'lib.trailing_sigma': ('four', 'a time-indexed close series (rolling by rows; the index is kept)'),
    'lib_power._sleeve_world': ('none', 'parameter idx: bootstrap row indices into a synthetic template, not a time index'),
    'lib_stats._joint_means': ('none', 'parameter idx: the (B, T) resampled row indices of the stationary bootstrap, not a time index'),
    'lib_engine._sleeve_crashbuy': ('source', 'no time argument; day stamps from the store\'s epoch days with unit s'),
    'lib_engine._sleeve_ladder': ('source', 'no time argument; day stamps from the store\'s epoch days with unit s'),
    'lib_engine._harvest_sleeve': ('four', '5-minute bars on a time index (day numbers through engine_days; L2 fix round of R4)'),
    'lib_engine.short_bars': ('source', 'no time argument; the premium klines floored to days and aligned by value to the engine index'),
    # ---- lib_power.py
    'lib_power.days': ('four', 'two dates (day count)'),
    'lib_power.build_arms': ('source', 'no time argument; day counts of the fixed windows S1/S2 through days()'),
    'lib_power.nonrejection_rows': ('source', 'no time argument; day counts of the fixed window S2 through days()'),
    # ---- lib_stats.py
    'lib_stats.newey_west': ('none', 'token .floor( is np.floor of the Newey-West lag formula, not a time floor'),
    'lib_stats.date_clusters': ('four', 'event dates'),
    'lib_stats._closed': ('four', 'origins and refit time (through lib.closed_pairs)'),
    'lib_stats.wf_ols': ('four', 'origins and refit times'),
    'lib_stats.wf_logit': ('four', 'origins and refit times'),
    'lib_stats.wf_platt': ('four', 'origins and refit times (through wf_logit)'),
    'lib_stats.wf_isotonic': ('four', 'origins and refit times'),
    'lib_stats.wf_base_rate': ('four', 'origins'),
    'lib_stats.wf_quantile_pool': ('four', 'origins'),
}

# parameter names that carry a time input; a 'source' function must have none of them (a sanity check of the class)
TIME_PARAMS = {'day0', 'day1', 'start', 'end', 'ts', 't_refit', 'origins', 'refits', 'dates', 'window', 'window_end', 'deps', 'close',
               'series', 'series_by_day', 'b5', 'idx', 'index', 'day', 'vp', 'm_daily', 'days'}

# a parameter name that reads like a time, and those among the libs' names that are none (reviewed by hand; last fix round, finding A-7)
TIME_NAME = re.compile(r'day|date|time|stamp|daily|month|year|week|hour|minute|clock|period|origin|refit|expiry|since|until|asof|horizon|series|bars|frame|calendar', re.I)
NOT_TIME = {
    'clock': "ADWIN's check interval, a number of updates",
    'end_day': 'an epoch day number (r3_years; r3_gate makes it with lib._day, four-tested)',
    'engine_bars': 'a flag (s3_cut: keep the bar that closes engine day 2025-12-08)',
    'frame': 'a flag (minutes: return a frame or the raw arrays)',
    'gap_days': 'a number of days (date_clusters)',
    'grace_period': "ADWIN's grace period, a number of updates",
    'horizon': 'a number of days (closed_pairs)',
    'horizon_rows': 'a flag (crash_events: count horizons in rows)',
    'lag_days': 'a number of days (cm)',
    'origin_rows': 'row numbers (_walk_lstsq)',
    'refit_rows': 'a number of rows between refits (_walk_lstsq)',
    'roll_days': 'a number of days before expiry (front_quarter)',
    'series_id': "a FRED series name",
    'timeout': 'seconds of a request (dl)',
    'times': 'durations, numbers without a unit (kaplan_meier)',
    'window_days': 'a number of days (r3_gate)',
    'years': 'calendar years as integers (r3_stat)',
}
