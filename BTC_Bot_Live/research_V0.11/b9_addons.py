"""research_V0.11 batch B9 (PREREG.md section 12): HAR add-ons from new public downloads.

Entries and counted arms (8, F-VOL): B9.1 microstructure_orderflow-H11V (s1-logloss, s1-qlike, s2), B9.2 sentiment_attention_news-H1 (linear;
gbm = the merged H12V arm), B9.3 forward_data_plan-H2 (1: DVOL at the decision hour, seen; 2: BVOL; 3: HAR x DVOL band combination). Seeds
20261216 + 91..93 (lib.seed_of). One process, one numeric thread (the CPU cap is 2 worker processes).

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic minutes, a stationary bootstrap of whole days of
demeaned 1-minute returns with their volume, and a throw-away register; real public inputs (Binance klines, DVOL, BVOL) against synthetic
outcomes; one run on real data, results written once). Choices that PREREG leaves open are listed here and in RESULTS_B9.md as D-B9-* (2.14).

SHARED DESIGN (as B8, PREREG section 12 "Shared design as in B8"). The add-on models are the har5_cal spec (magnitude.features(cal=True) on the
  RV5 volatility; least squares on the log of the h-day volatility; rows from 2016-01-01; refit every 90 rows from 730 rows; fit on rows
  [0, i - h): label closure as magnitude.walk) plus the add-on columns, with the reference's walk-forward Duan factor of the same refit (D-B8-3:
  so a gain is never the bias correction; the own-factor reading is printed and never decides). b8_addons supplies the RV5 grid, the frames,
  the walk and the scoring helpers (imported, unchanged), and the reference is asserted equal to lib.har_benchmark(h, 'rv5', True) on real data.
  QLIKE on the RV5 variance; relative gain = 1 - loss(arm) / loss(benchmark) on the common scored origins; DM-HLN one-sided (arm better) on
  d = loss(benchmark) - loss(arm), HAC lag max(h - 1, 5); an origin t is scored in [a, b] iff a <= t <= b - h (2.3 rule 1). Rows where an
  add-on is not finite are left out of that arm's fits and get no forecast. Every forecast starts about 2018-01-01 (730 rows from 2016).
LATE INPUTS (D-B9-6). An input that has not started yet (DVOL before 2021-03-24, BVOL before 2023-06-20, Binance before 2017-08-17) is 0 on
  that day (2.7). Where 0 is a neutral value (a residual: the attention terms) no dummy is added (D-B8-2); for a log level (implied vol,
  the order-flow block) the column is 0 with one availability dummy (1 from the series' start; B7.1 j1's convention), on the reference's rows
  and schedule, so before the first refit that contains a row of the input the add-on model equals its benchmark exactly. The benchmark of
  such an arm carries the same dummy (D-B9-15: on synthetic null worlds the dummy alone, a free post-start intercept, beat har5_cal_bc with
  DM t up to 31 and QLIKE gains up to 7%). After the start a
  gap is carried forward at most 2 days (dvolband's FILL_DAYS); a longer gap leaves the row without a forecast.
B9.1 (stage 1, two counted arms). Bitstamp daily inputs from the traded (flag-0) minutes: log volume = log of the day's volume in BTC; absolute
  return = |log close-to-close| of the model frame's own daily close; Abdi-Ranaldo and Corwin-Schultz half-spreads in bp from the daily OHLC,
  the pair (t-1, t) assigned to day t (b5_execution.ar_cs, B5.5's construction: AR s^2 = 4 (c_{t-1} - eta_{t-1})(c_{t-1} - eta_t), negatives
  set to 0; CS of the paper, negative set to 0, no overnight adjustment), known at the end of day t. Both proxies enter together as one
  block. s1-logloss: logistic walk-forward of the mag_1d target (rv1 of t+1 above its 60-day median; magnitude.features(cal=False) and
  magnitude.target on rv1, magnitude._logit, rows from 2016-01-01, refit 90 from 730, n = i - 1; the port is asserted equal to
  magnitude.walk(D, 1).p on real data); benchmark = mag_1d + log volume + absolute return; arm = benchmark + AR + CS; loss = log loss (Brier
  reported). s1-qlike: benchmark = har5_cal + log volume + absolute return (the reference's Duan factor), arm = + AR + CS; QLIKE of next-day
  RV5. Halves H1 = 2014-01-01..2019-12-31 (scored from the first forecast, about 2018-01-01, as the power table's 730 days) and H2 =
  2020-01-01..2025-12-08. Pass per arm: in each half gain >= its bar (log loss 1%, QLIKE 2%) and the Holm-adjusted one-sided DM p over the 2
  stage-1 tests of that half < 0.05 (the power table's reading; same sign follows); family; S3 (2025-12-09..2026-12-08) same sign.
  Stage 2 (B9.1-s2) runs only if both stage-1 arms meet their rules (D-L10): Binance BTCUSDT 1-minute klines (downloaded then) -> daily VPIN
  with the exact taker sign and bulk-classified (equal-volume buckets of 1/50 of the trailing 30-day mean daily volume, a minute in the bucket
  of its cumulative-volume midpoint; imbalance |B - S| / V; VPIN at the end of day t = the mean of the last 50 buckets ended by then; bulk: B
  = V Phi(r / sigma), sigma = the SD of 1-minute log returns over the previous 1,440 minutes), Roll = 2 sqrt(max(-cov(r_m, r_m-1), 0)) in bp
  over the day's minutes, Kyle lambda = the day's OLS slope of r_m on signed volume (taker buy - taker sell) x close in USD million, Amihud =
  log of the day's mean |r_m| / quote volume_m (x 1e6); the block (5 columns + 1 availability dummy, 0 before 2017-08-17) is added to the
  stage-1 QLIKE arm model; one block test = QLIKE vs the stage-1 arm model with the same availability dummy (D-B9-15): one-sided DM p < 0.05
  and gain > 0 in each half. Otherwise s2 is
  registered and recorded as not run (archived with the reason, as B8.2-guard).
B9.2. Binance spot BTCUSDT daily klines (number of trades, volume; 2017-08-17..; 2026-12 from the daily files). Residual attention: for
  y = log trades_t and y = log volume_t, the residual of a rolling OLS on [1, log RV5_{t-1}, log Binance volume_{t-1}] (calendar-day lags,
  lib.rv5_daily's RV5) fitted on the last 365 valid rows before t (at least 90): ab_tr, ab_vol (the value of day t is used at origin t).
  linear: har5_cal + ab_tr + ab_vol (0 where missing, no dummy); vs har5_cal_bc. gbm: sklearn HistGradientBoostingRegressor with the 2.8
  settings on the har5_cal regressors with and without ab_tr, ab_vol (NaN where missing, as B7.1 j2), target the log of the h-day RV5
  volatility, refit every 90 rows from 730 on rows [0, i - h), variance = exp(2 y-hat) x the reference's Duan factor of the same refit (the
  D-B8-3 reading; the GBM's own in-sample factor is printed). Pass (power table, D-L10: both horizons): linear: at h = 1 and 7, in S1
  (2018-01-01..2021-12-31) and S2 (2022-01-01..2025-12-08), DM t >= 2 and QLIKE gain >= 2%; gbm: at h = 1 and 7 in S1 and S2, DM t >= 2
  against the GBM without attention and against har5_cal_bc; family; S3 same sign.
B9.3. DVOL: Deribit public get_volatility_index_data, hourly and daily candles (tick = the candle's start, checked: the 23:00 hourly close
  equals the day's daily close). V7ns decides and trades at D 00:05 UTC (B5's D-B5-2), so the decision-hour value for origin t (end of day t)
  is the close of the hourly candle t 23:00 (the value at t+1 00:00). C11 V1 (dvolband): the daily close of the day before the origin
  (t-1). Implied daily vol iv = DVOL / 100 / sqrt(365); regressor log iv. BVOL (data.binance.vision BVOLIndex daily files): the last index
  tick of day t (23:59:59), the same scale.
  (1) seen. QLIKE: har5_cal + log iv_dec + avail vs har5_cal + log iv_prev + avail (avail = 1 once both exist); band: the C11 FHS 1-day band
  (past 1-day engine-close log returns divided by the iv at their own origin, the 10th and 90th percentiles over the last 730 days of closed
  windows, at least 200, times today's iv; C11's 7-day rule, the 1-day rule of C11 is not documented): decision-hour iv (arm) vs day-before iv
  (C11 V1). DVOL windows S1 2021-03-24..2023-12-31, S2 2024-01-01..2025-12-08. Pass: in each window QLIKE gain >= 3% with HLN DM t >= 3.8,
  interval-score (80%) gain >= 3%, and (the power table's world, stricter, deciding) IS DM t >= 3.8; the bar-text reading is printed.
  (2) descriptive-shadow a priori. har5_cal + log iv_bvol + avail vs har5_cal + avail (the same availability dummy, D-B9-15; har5_cal_bc
  itself is printed beside) at h = 1 and 7; scored from 2024-06-01 ("walk-forward from
  2024-06") on the BVOL windows: S1 2024-06-01..2024-09-30, S2 2024-10-01..2025-12-08. Pass: at both horizons in both windows gain >= 2% and
  one-sided DM p < 0.05.
  (3) 7-day (deciding) and 30-day (reported) bands: sigma_HAR = sqrt(har5_cal_bc h-day variance; h = 30 by the same spec), sigma_DVOL = iv_dec
  x sqrt(h), VRP ratio = the trailing 90-day mean of iv_dec / the mean of sqrt(RV5) over the same 90 days, combination sigma = exp(0.5 log
  sigma_HAR + 0.5 log(sigma_DVOL / ratio)). FHS for each sigma: z = h-day engine-close log return / sigma at its origin; training = closed
  windows on the origins where all three sigmas exist (7 days: the last 730 days, at least 200; 30 days: all, at least 60; C11's rules);
  the 99 quantiles (1%..99%) of z x today's sigma. CRPS = 2 x mean pinball over the 99 quantiles; IS80 from the 10% and 90% quantiles. Origins
  every 7 days from each window's start (non-overlapping 7-day targets; every 30 days for the 30-day report), where all bands exist. Pass:
  in both DVOL windows the combination beats HAR-FHS and DVOL-FHS on CRPS and on IS80, each with one-sided DM-HLN p < 0.05 (h = 1 on the
  non-overlapping series, lag 5); family; S3 same sign. DVOL-FHS with C11's day-before iv is printed beside (never decides).
FAMILY. Holm primary (D6.2). An arm's family p = the largest one-sided p over the cells its pass needs. B9 completes F-VOL: Holm over its
  32 passable members (B7.1's 10 at the larger of their S1 / S2 p, out/B7/B7.json; B8's 14, out/B8/B8.json; B9's 8, an arm that did not run
  at p = 1; j1 cannot pass). StepM (5,000 draws) over B9's arms on the F-VOL windows is printed (cross-check). No PBO (no horse race of 4 arms).
  DSR printed (no bar: weight-0 sources only).
SURVIVOR CHECKS (2.11 a, d; kill-only; only for an arm whose own rule is met). (a) the add-on circularly shifted by a random 30-365 days (200
  draws; B9.1: AR and CS together; B9.1-s2: the block; B9.2: ab_tr and ab_vol together; B9.3-1: the decision-hour iv; B9.3-2: the BVOL iv;
  B9.3-3: the DVOL iv in the combination): the pooled gain (2018-01-01..2025-12-08; DVOL arms 2021-03-24..; BVOL 2024-06-01..) on every
  required horizon / benchmark / metric must exceed the placebo's 95th percentile. (d) rows from 2014 / 2016 / 2018 x lookbacks x0.5 / x1 /
  x1.5 where the arm has one (B9.2 attention window, B9.3-1 band window, B9.3-3 VRP and band windows): >= 70% of the specifications positive.
S3. Computed for every arm (descriptive), so one vault_open trial is counted; B9.3's S3 is doubly contaminated (C11 used 2025-12..2026-11).
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(_v, '1')   # one thread: OpenMP GBM fits stall when the shared cores are busy
import sys, json, time, math, argparse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from scipy import stats as sst

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import b8_addons as B8

T = lib.T
OUTD = os.path.join(lib.OUT, 'B9')
REFIT, MINTRAIN = 90, 730
SEEDS = {'B9.1': lib.seed_of(91), 'B9.2': lib.seed_of(92), 'B9.3': lib.seed_of(93)}
NB = 5000
PL_SHIFT = 200
FVOL_PLANNED = 33
GBM_SET = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=0)
ATT_WIN, ATT_MIN = 365, 90
BAND_TRAIN = {1: (730, 200), 7: (730, 200), 30: (0, 60)}
VRP_WIN = 90
FILL_DAYS = 2
TAUS = np.arange(1, 100) / 100.

S1F = (T('2018-01-01'), T('2021-12-31')); S2F = (T('2022-01-01'), T('2025-12-08')); S3F = (T('2025-12-09'), T('2026-12-08'))
POOL = (T('2018-01-01'), T('2025-12-08'))
W91 = dict(H1=(T('2014-01-01'), T('2019-12-31')), H2=(T('2020-01-01'), T('2025-12-08')))
W92 = dict(S1=S1F, S2=S2F)
WDV = dict(S1=(T('2021-03-24'), T('2023-12-31')), S2=(T('2024-01-01'), T('2025-12-08')))
WBV = dict(S1=(T('2024-06-01'), T('2024-09-30')), S2=(T('2024-10-01'), T('2025-12-08')))
DV0, BV0, BIN0 = T('2021-03-24'), T('2023-06-20'), T('2017-08-17')
POOL_DV = (DV0, T('2025-12-08')); POOL_BV = (T('2024-06-01'), T('2025-12-08'))
S3_END_DL = '2026-12-08'

ARMS = [('B9.1-s1-logloss', 'B9.1', 'microstructure_orderflow-H11V', 'F-VOL'), ('B9.1-s1-qlike', 'B9.1', 'microstructure_orderflow-H11V', 'F-VOL'),
        ('B9.1-s2', 'B9.1', 'microstructure_orderflow-H11V', 'F-VOL'), ('B9.2-linear', 'B9.2', 'sentiment_attention_news-H1', 'F-VOL'),
        ('B9.2-gbm', 'B9.2', 'sentiment_attention_news-H12V (merged)', 'F-VOL'), ('B9.3-1', 'B9.3', 'forward_data_plan-H2', 'F-VOL'),
        ('B9.3-2', 'B9.3', 'forward_data_plan-H2', 'F-VOL'), ('B9.3-3', 'B9.3', 'forward_data_plan-H2', 'F-VOL')]
ARM_NAMES = [a for a, _, _, _ in ARMS]
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

# ===================================================================================================================== trials
def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b8_addons.py', 'b9_addons.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')]
    return fs

def wtxt(w): return [str(w[0].date()), str(w[1].date())]

def arm_config(arm):
    e = arm.split('-')[0]
    wins = dict(S1F=wtxt(S1F), S2F=wtxt(S2F), S3F=wtxt(S3F), W91={k: wtxt(v) for k, v in W91.items()}, WDV={k: wtxt(v) for k, v in WDV.items()},
                WBV={k: wtxt(v) for k, v in WBV.items()})
    par = dict(att_win=ATT_WIN, att_min=ATT_MIN, band_train={str(k): v for k, v in BAND_TRAIN.items()}, vrp_win=VRP_WIN, fill_days=FILL_DAYS, gbm=GBM_SET,
               nb=NB, placebo=PL_SHIFT)
    return dict(batch='B9', arm=arm, entry=e, seed=SEEDS[e], windows=wins, spec=arm.split('-', 1)[1], params=par, prereg=lib.check_prereg())

def register_all(REG, kind='test', note=None):
    K = {}
    for arm, entry, hyp, fam in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B9 (HAR add-ons from new public downloads)', arm_config(arm), ('2014-01-01', '2026-12-09'), code_files(), kind=kind, note=note)
    K['infra'] = REG.register('infrastructure', 'batch B9: shared inputs, the har5_cal_bc and mag_1d references and the downloads (not a hypothesis test)',
                              dict(batch='B9', stage='infrastructure', prereg=lib.check_prereg()), ('2014-01-01', '2026-12-09'), code_files(), kind='research')
    return K

def power_labels():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv'))
    p = p[p.kind == 'arm'].set_index('arm')
    return {a: dict(label=str(p.loc[a, 'label']), power=float(p.loc[a, 'power_at_delta'])) for a in ARM_NAMES if a in p.index}

# ===================================================================================================================== downloads (logged by lib.dl)
def binance_daily_klines():
    """Binance spot BTCUSDT daily klines 2017-08..2026-11 (monthly zips) + 2026-12-01..08 (daily zips); trades and volume per UTC day"""
    k = lib.binance_klines('BTCUSDT', '1d', 'spot', '2017-08-01', '2026-11-30')
    parts = [k[['open', 'high', 'low', 'close', 'volume', 'quote_volume', 'trades', 'taker_buy_base']]]
    for d in pd.date_range('2026-12-01', S3_END_DL, freq='D'):
        ds = d.strftime('%Y-%m-%d')
        try: p = lib.dl(f'https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1d/BTCUSDT-1d-{ds}.zip', name=f'spot_daily_BTCUSDT_1d_{ds}.zip')
        except FileNotFoundError: continue
        x = lib._klines_frame(lib._zip_rows(p, header=False)); parts.append(x[['open', 'high', 'low', 'close', 'volume', 'quote_volume', 'trades', 'taker_buy_base']])
    x = pd.concat(parts); x = x[~x.index.duplicated(keep='last')].sort_index()
    x.index = x.index.normalize()
    return x

def dvol_series():
    """Deribit DVOL hourly and daily candles (close), indexed by the candle's start (UTC)"""
    H = lib.deribit_dvol('3600', '2021-03-24', S3_END_DL).close.astype(float)
    Dd = lib.deribit_dvol('1D', '2021-03-24', S3_END_DL).close.astype(float)
    return H.sort_index(), Dd.sort_index()

def bvol_daily(start='2023-06-20', end=S3_END_DL, refresh=False):
    """BVOL decision-hour value per UTC day: the last index tick of the day's file (derived cache cache/b9_bvol_last.csv; the zips stay in the
    download cache). lib.bvol() would hold every tick in memory (about 100 million rows), so the daily files are read one at a time."""
    import zipfile, io
    cp = os.path.join(lib.CACHE, 'b9_bvol_last.csv')
    have = pd.read_csv(cp) if (os.path.exists(cp) and not refresh) else pd.DataFrame(columns=['day', 'last_ms', 'value', 'n'])
    done = set(have.day.astype(str)); rows = []
    for d in pd.date_range(start, end, freq='D'):
        ds = d.strftime('%Y-%m-%d')
        if ds in done: continue
        try: p = lib.dl(f'https://data.binance.vision/data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-{ds}.zip', name=f'bvol_BTCBVOLUSDT_{ds}.zip')
        except FileNotFoundError:
            rows.append((ds, np.nan, np.nan, 0)); continue
        z = zipfile.ZipFile(p); x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), usecols=['calc_time', 'index_value'])
        t0 = int(T(ds).value // 10 ** 6); x = x[(x.calc_time >= t0) & (x.calc_time < t0 + 86_400_000)]
        if not len(x): rows.append((ds, np.nan, np.nan, 0)); continue
        j = int(np.argmax(x.calc_time.values)); rows.append((ds, int(x.calc_time.values[j]), float(x.index_value.values[j]), int(len(x))))
    if rows:
        have = pd.concat([have, pd.DataFrame(rows, columns=['day', 'last_ms', 'value', 'n'])]).drop_duplicates('day', keep='last').sort_values('day')
        have.to_csv(cp + '.tmp', index=False); os.replace(cp + '.tmp', cp)
    s = pd.Series(pd.to_numeric(have.value, errors='coerce').values, index=pd.to_datetime(have.day.astype(str), utc=True)).sort_index()
    return s[(s.index >= T(start)) & (s.index <= T(end))]

def binance_minute_klines(start='2017-08-01', end='2025-12-31', s3=True):
    """stage 2 only: Binance spot BTCUSDT 1-minute klines (monthly zips; S3: 2026-01..11 monthly + 2026-12-01..08 daily)"""
    k = lib.binance_klines('BTCUSDT', '1m', 'spot', start, end if not s3 else '2026-11-30')
    cols = ['close', 'volume', 'quote_volume', 'trades', 'taker_buy_base']; parts = [k[cols]]
    if s3:
        for d in pd.date_range('2026-12-01', S3_END_DL, freq='D'):
            ds = d.strftime('%Y-%m-%d')
            try: p = lib.dl(f'https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{ds}.zip', name=f'spot_daily_BTCUSDT_1m_{ds}.zip')
            except FileNotFoundError: continue
            parts.append(lib._klines_frame(lib._zip_rows(p, header=False))[cols])
    x = pd.concat(parts); return x[~x.index.duplicated(keep='last')].sort_index()

def fetch(stage2=False):
    t0 = time.time()
    kd = binance_daily_klines(); log('binance daily klines', len(kd), kd.index.min().date(), kd.index.max().date())
    H, Dd = dvol_series(); log('dvol hourly', len(H), H.index.min(), H.index.max(), '| daily', len(Dd), Dd.index.min().date(), Dd.index.max().date())
    bv = bvol_daily(); log('bvol days', int(bv.notna().sum()), 'of', len(bv), bv.index.min().date(), bv.index.max().date())
    if stage2:
        k1 = binance_minute_klines(); log('binance 1m klines', len(k1))
    log('fetch done', round(time.time() - t0, 1), 's; bytes downloaded this process', lib._DL_BYTES[0])

# ===================================================================================================================== data
def minute_arrays_v(day0='2014-01-01', day1=None):
    """Bitstamp minutes as arrays (em, o, h, l, c, v in BTC, flag), sorted, duplicates dropped (the last kept) (as b8_addons.minute_arrays)"""
    M = lib.minutes(day0, day1, frame=False)
    em = M['em'].astype(np.int64); o = np.argsort(em, kind='stable'); em = em[o]
    keep = np.r_[em[1:] != em[:-1], True]
    A = dict(em=em[keep])
    for k in ('o', 'h', 'l', 'c'): A[k] = M[k].astype(np.float64)[o][keep]
    A['v'] = (M['vs'].astype(np.float64) / 1e8)[o][keep]
    A['flag'] = M['flag'].astype(np.int8)[o][keep]
    return A

def synthetic_minutes_v(A, seed, mean_block=10.):
    """development only (2.13): b8_addons.synthetic_minutes (a stationary bootstrap of whole UTC days of demeaned 1-minute log returns) with
    each minute's volume carried along"""
    em = A['em']; c = A['c']; day = em // 1440; d0 = day[0]; nd = int(day[-1] - d0 + 1)
    lr = np.r_[0., np.diff(np.log(c))]; lr = lr - lr.mean()
    st = np.r_[0, np.flatnonzero(np.diff(day)) + 1]; en = np.r_[st[1:], len(em)]; dd = day[st] - d0
    pos = np.full(nd, -1); pos[dd] = np.arange(len(st))
    rng = np.random.default_rng(seed); idx = np.empty(nd, np.int64); t = 0; p = 1. / mean_block
    have = np.flatnonzero(pos >= 0)
    while t < nd:
        s = rng.integers(len(have)); L = min(rng.geometric(p), nd - t)
        idx[t:t + L] = have[(s + np.arange(L)) % len(have)]; t += L
    parts = [(j, st[pos[src]], en[pos[src]]) for j, src in enumerate(idx)]
    sel = np.concatenate([np.arange(a, b) for _, a, b in parts]); newday = np.concatenate([np.full(b - a, j) for j, a, b in parts])
    em2 = (d0 + newday) * 1440 + em[sel] % 1440
    r = lr[sel].copy(); r[0] = 0.; c2 = c[0] * np.exp(np.cumsum(r))
    lh = np.log(A['h'][sel] / c[sel]); ll = np.log(A['l'][sel] / c[sel])
    h2 = np.maximum(c2 * np.exp(np.where(np.isfinite(lh), lh, 0.)), c2); l2 = np.minimum(c2 * np.exp(np.where(np.isfinite(ll), ll, 0.)), c2)
    return dict(em=em2.astype(np.int64), o=c2, h=h2, l=l2, c=c2, v=A['v'][sel], flag=A['flag'][sel])

def synthetic_klines_1m(A, seed):
    """development only: Binance-like 1-minute klines from the synthetic Bitstamp minutes (from 2017-08-17)"""
    rng = np.random.default_rng(seed + 3); m = A['em'] >= int(BIN0.value // 60_000_000_000)
    em = A['em'][m]; c = A['c'][m] * (1 + .0002 * rng.standard_normal(m.sum())); v = A['v'][m] * 8 + rng.exponential(.5, m.sum())
    tb = v * rng.beta(5, 5, m.sum())
    return pd.DataFrame(dict(close=c, volume=v, quote_volume=v * c, trades=rng.poisson(v * 20) + 1, taker_buy_base=tb), index=pd.to_datetime(em * 60, unit='s', utc=True))

def daily_rv1(A):
    """magnitude.daily_rv on the arrays: per UTC day the last close c and rv = sqrt(sum of squared 1-minute log returns; the first return of a
    day from the previous day's last close)"""
    em, c = A['em'], A['c']; lc = np.log(c); day = em // 1440
    prev = np.r_[lc[0], lc[:-1]]; r2 = (lc - prev) ** 2
    st = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]; n = np.diff(np.r_[st, len(day)])
    s2 = np.add.reduceat(r2, st); last = c[st + n - 1]
    D = pd.DataFrame(dict(c=last, rv=np.sqrt(s2)), index=pd.to_datetime(day[st] * 86400, unit='s', utc=True))
    return D[(D.c > 0) & (D.rv > 0)].iloc[1:]

def daily_ohlcv(A):
    """daily OHLC and volume of the traded minutes (flag != 1; 2.1)"""
    m = A['flag'] != 1; day = A['em'][m] // 1440
    g = pd.DataFrame(dict(day=day, h=A['h'][m], l=A['l'][m], c=A['c'][m], v=A['v'][m])).groupby('day').agg(
        high=('h', 'max'), low=('l', 'min'), close=('c', 'last'), vol=('v', 'sum'), n=('c', 'size'))
    g.index = pd.to_datetime(g.index.values * 86400, unit='s', utc=True)
    return g

def ar_cs(h_prev, l_prev, c_prev, h, l):
    """Abdi-Ranaldo and Corwin-Schultz (full spread, fraction) for the pair (prev, current): b5_execution.ar_cs (B5.5), copied unchanged"""
    eta_p = (np.log(h_prev) + np.log(l_prev)) / 2; eta = (np.log(h) + np.log(l)) / 2; cp = np.log(c_prev)
    s2 = 4 * (cp - eta_p) * (cp - eta); ar = np.sqrt(np.maximum(s2, 0.))
    beta = np.log(h_prev / l_prev) ** 2 + np.log(h / l) ** 2
    gamma = np.log(np.maximum(h_prev, h) / np.minimum(l_prev, l)) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    S = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha)); cs = np.maximum(S, 0.)
    return ar, cs

def spreads(g):
    """AR and CS half-spreads (bp) for day t from the daily OHLC pair (t-1, t); NaN where t-1 is not the previous calendar day"""
    with np.errstate(invalid='ignore', divide='ignore'):
        ar, cs = ar_cs(g.high.shift(1).values, g.low.shift(1).values, g.close.shift(1).values, g.high.values, g.low.values)
    ok = np.r_[False, np.diff(g.index.as_unit('ns').asi8) == 86_400_000_000_000]
    ar = np.where(ok, ar, np.nan); cs = np.where(ok, cs, np.nan)
    return pd.DataFrame(dict(AR=ar / 2 * 1e4, CS=cs / 2 * 1e4), index=g.index)

def attention(kd, rv5, window=ATT_WIN, min_rows=ATT_MIN):
    """residual attention: for y = log trades_t and log volume_t (Binance daily), the residual of an OLS on [1, log RV5_{t-1}, log volume_{t-1}]
    (calendar-day lags) fitted on the last `window` valid rows before t (at least min_rows)"""
    lt = np.log(kd.trades.where(kd.trades > 0)); lv = np.log(kd.volume.where(kd.volume > 0))
    lrv = np.log(rv5.where(rv5 > 0)); idx = lt.index
    lrv1 = lrv.reindex(idx - pd.Timedelta(days=1)).values; lv1 = lv.reindex(idx - pd.Timedelta(days=1)).values
    X = np.c_[np.ones(len(idx)), lrv1, lv1]; out = {}
    for nm, y in (('ab_tr', lt.values), ('ab_vol', lv.values)):
        ok = np.isfinite(y) & np.all(np.isfinite(X), 1); pos = np.flatnonzero(ok); Xo = X[pos]; yo = y[pos]
        CX = np.cumsum(np.einsum('ni,nj->nij', Xo, Xo), 0); Cy = np.cumsum(Xo * yo[:, None], 0); res = np.full(len(idx), np.nan)
        for j in range(min_rows, len(pos)):
            a = max(0, j - window); b = j - 1
            A_ = CX[b] - (CX[a - 1] if a >= 1 else 0.); B_ = Cy[b] - (Cy[a - 1] if a >= 1 else 0.)
            try: w = np.linalg.solve(A_, B_)
            except np.linalg.LinAlgError: continue
            res[pos[j]] = yo[j] - Xo[j] @ w
        out[nm] = res
    return pd.DataFrame(out, index=idx)

def iv_inputs(H, Dd):
    """decision-hour and C11 day-before implied daily vol (DVOL / 100 / sqrt(365)) per origin day, and the tick-convention check"""
    hs = H[~H.index.duplicated(keep='last')]
    if len(hs) and not np.all((hs.index.as_unit('ns').asi8 % 3_600_000_000_000) == 0): raise RuntimeError('DVOL hourly ticks not on the hour')
    gh = pd.date_range(hs.index.min(), hs.index.max(), freq='h', tz='UTC'); hg = hs.reindex(gh).ffill(limit=24 * FILL_DAYS)
    days = pd.date_range(hs.index.min().normalize(), lib.LAST_FULL, freq='D', tz='UTC')
    dec = pd.Series(hg.reindex(days + pd.Timedelta(hours=23)).values, index=days)
    ds = Dd[~Dd.index.duplicated(keep='last')].copy(); ds.index = ds.index.normalize()
    gd = pd.date_range(ds.index.min(), lib.LAST_FULL, freq='D', tz='UTC'); dg = ds.reindex(gd).ffill(limit=FILL_DAYS)
    prev = pd.Series(dg.reindex(days - pd.Timedelta(days=1)).values, index=days)
    # tick convention: the 23:00 hourly candle's close vs the same day's daily candle close (raw, no fill)
    raw_dec = pd.Series(hs.reindex(days + pd.Timedelta(hours=23)).values, index=days); j = raw_dec.dropna().index.intersection(ds.index)
    rel = np.abs(raw_dec.reindex(j).values / ds.reindex(j).values - 1) if len(j) else np.array([np.nan])
    chk = dict(days=int(len(j)), median_abs_rel=float(np.nanmedian(rel)), share_exact_1e9=float(np.mean(rel < 1e-9)) if len(j) else None,
               hourly_rows=int(len(hs)), daily_rows=int(len(ds)), hourly_first=str(hs.index.min()), hourly_last=str(hs.index.max()),
               dec_missing_after_start=int(dec[dec.index >= DV0 + pd.Timedelta(days=1)].isna().sum()))
    return dec / 100 / np.sqrt(365), prev / 100 / np.sqrt(365), chk

class Data: pass

def build_data(real=True, seed=0):
    D = Data(); D.real = real
    A = minute_arrays_v('2014-01-01')
    if not real: A = synthetic_minutes_v(A, seed)
    full, cf, r = B8.grid5(A)
    G = B8.daily_rv5(full, cf, r); D.G = G[G.index <= lib.LAST_FULL]
    D.D1 = daily_rv1(A); D.D1 = D.D1[D.D1.index <= lib.LAST_FULL]
    D.P = B8.engine_close_arrays(A); D.P = D.P[D.P.index <= lib.LAST_FULL]
    g = daily_ohlcv(A); g = g[g.index <= lib.LAST_FULL]
    D.ohlc = g; D.spr = spreads(g); D.logvol = np.log(g.vol.where(g.vol > 0))
    D.checks = dict(days_rv5=int(len(D.G)), days_rv1=int(len(D.D1)), spread_days=int(D.spr.AR.notna().sum()), ar_zero_share=float((D.spr.AR == 0).mean()),
                    cs_zero_share=float((D.spr.CS == 0).mean()))
    if real:
        R = lib.rv5_daily(); jj = D.G.index.intersection(R.index)
        dmax = float(np.nanmax(np.abs(D.G.rv5.reindex(jj).values / R.rv5.reindex(jj).values - 1)))
        if dmax > 1e-10: raise RuntimeError(f'RV5 here differs from lib.rv5_daily: {dmax}')
        R1 = lib.rv1_daily(); j1 = D.D1.index.intersection(R1.index); j1 = j1[j1 >= T('2014-01-02')]
        d1 = float(np.nanmax(np.abs(D.D1.rv.reindex(j1).values / R1.rv.reindex(j1).values - 1)))
        if d1 > 1e-9: raise RuntimeError(f'rv1 here differs from lib.rv1_daily: {d1}')
        pe = lib.daily_close('engine'); jp = D.P.index.intersection(pe.index)
        if float(np.max(np.abs(D.P.reindex(jp).values / pe.reindex(jp).values - 1))) > 1e-12: raise RuntimeError('engine close differs from lib.daily_close')
        D.checks.update(rv5_vs_lib_max_rel=dmax, rv1_vs_lib_max_rel=d1, rv1_days_checked=int(len(j1)), engine_close_days=int(len(jp)))
    D.kd = binance_daily_klines(); D.kd = D.kd[D.kd.index <= lib.LAST_FULL]
    D.att = attention(D.kd, D.G.rv5)
    H, Dd = dvol_series(); D.iv_dec, D.iv_prev, D.dvol_check = iv_inputs(H, Dd)
    bv = bvol_daily(); D.bvol_raw = bv
    days = pd.date_range(BV0, lib.LAST_FULL, freq='D', tz='UTC')
    D.iv_bv = bv.reindex(days).ffill(limit=FILL_DAYS) / 100 / np.sqrt(365)
    D.bvol_check = dict(days=int(len(bv)), with_value=int(bv.notna().sum()), missing=[str(x.date()) for x in bv.index[bv.isna()]][:20], first=str(bv.index.min().date()), last=str(bv.index.max().date()))
    D.A_for_s2 = A if not real else None
    D.checks.update(binance_days=int(len(D.kd)), binance_first=str(D.kd.index.min().date()), binance_last=str(D.kd.index.max().date()),
                    att_first=str(D.att.ab_tr.dropna().index.min().date()) if D.att.ab_tr.notna().any() else None)
    del A
    return D

# ===================================================================================================================== frames and walks
def frame_h(G, h, start='2016-01-01'):
    """b8_addons.daily_frames for any horizon h (rows as lib._har_benchmark)"""
    MG = lib.snap('magnitude')
    Dd = pd.DataFrame(dict(c=G.c, rv=np.sqrt(G.rv5))); Dd = Dd[(Dd.c > 0) & (Dd.rv > 0)]
    X = MG.features(Dd, True); y, thr, now = MG.target(Dd, h)
    ok = X.notna().all(1) & thr.notna() & (X.index >= T(start))
    Xh, nowh = X[ok], now[ok]
    return dict(X=Xh.values, idx=Xh.index, ly=np.log(nowh.shift(-h)).values, rv=(nowh.shift(-h) ** 2).values, c=Dd.c.reindex(Xh.index).values)

def frames(G, start='2016-01-01', hs=(1, 7)):
    return {h: frame_h(G, h, start) for h in hs}

def logit_frame(D1, start='2016-01-01'):
    MG = lib.snap('magnitude')
    X = MG.features(D1, False); y, thr, now = MG.target(D1, 1)
    ok = X.notna().all(1) & thr.notna() & (X.index >= T(start))
    return dict(X=X[ok].values, idx=X[ok].index, y=y[ok].values, c=D1.c.reindex(X[ok].index).values)

def walk_logit(Xv, yv, h=1, refit=REFIT, min_train=MINTRAIN):
    """magnitude.walk's logistic (magnitude._logit; fit on rows [0, i - h) with a known label; refit every 90 rows from 730); rows with a
    non-finite regressor are left out of the fit and get no forecast"""
    MG = lib.snap('magnitude')
    N = len(Xv); p = np.full(N, np.nan); i = min_train
    while i < N:
        n = i - h; A_ = np.c_[np.ones(n), Xv[:n]]; k = np.isfinite(yv[:n]) & np.all(np.isfinite(A_), 1)
        w = MG._logit(A_[k], yv[:n][k])
        te = slice(i, min(i + refit, N)); B_ = np.c_[np.ones(te.stop - te.start), Xv[te]]
        with np.errstate(over='ignore'): p[te] = 1 / (1 + np.exp(-B_ @ w))
        i += refit
    return p

def walk_gbm(Xv, yv, h, refit=REFIT, min_train=MINTRAIN):
    """GBM (2.8 settings) walk-forward on the reference's schedule; returns the log-vol forecast and the GBM's own in-sample Duan factor. A column
    with fewer than 2 distinct values in a fit's rows (an input that has not started) is left out of that fit."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    N = len(Xv); pred = np.full(N, np.nan); fown = np.full(N, np.nan); i = min_train
    while i < N:
        n = i - h; k = np.isfinite(yv[:n]); Xf = Xv[:n][k]
        cols = [j for j in range(Xv.shape[1]) if len(np.unique(Xf[np.isfinite(Xf[:, j]), j])) >= 2]   # a column without variation in the fit is left out
        mdl = HGB(**GBM_SET).fit(Xf[:, cols], yv[:n][k]); e = yv[:n][k] - mdl.predict(Xf[:, cols])
        te = slice(i, min(i + refit, N)); pred[te] = mdl.predict(Xv[te][:, cols]); fown[te] = float(np.mean(np.exp(2 * e)))
        i += refit
    return pred, fown

def fit_rows_count(x, n_rows, h, refit=REFIT, min_train=MINTRAIN):
    """per forecast row: the number of fit rows in which availability x is 1 (the refit's rows [0, i - h))"""
    N = n_rows; out = np.full(N, -1); cs = np.r_[0, np.cumsum(np.nan_to_num(np.asarray(x, float)) > 0)]; i = min_train
    while i < N:
        te = slice(i, min(i + refit, N)); out[te] = cs[i - h]; i += refit
    return out

def on_rows(s, idx, shift_days=0):
    return B8.on_rows(s, idx, shift_days)

def late_input(s, idx, start):
    """late-starting log-level input on the rows: (log value with 0 before `start`, availability dummy); NaN after the start where missing"""
    v = np.log(np.asarray(on_rows(s, idx), float))
    before = np.asarray(idx < start)
    x = np.where(before, 0., v); av = np.where(before, 0., 1.)
    return x, av

# ===================================================================================================================== scoring
def cmp_ll(pb, pa, y, idx, win, h, key, keep=False):
    m = B8.wmask(idx, win, h) & np.isfinite(pb) & np.isfinite(pa) & np.isfinite(y)
    if m.sum() < 30: return dict(n=int(m.sum()), gain=None, p=1., dm=None, ok=False)
    lb = -LS.log_score(pb[m], y[m]); la = -LS.log_score(pa[m], y[m]); d = lb - la; dm = LS.dm_hln(d, h=h, key=key)
    bb = LS.brier(pb[m], y[m]); ba = LS.brier(pa[m], y[m]); dmb = LS.dm_hln(bb - ba, h=h, key=key)
    out = dict(n=int(m.sum()), first=str(idx[m][0].date()), last=str(idx[m][-1].date()), ll_ref=float(lb.mean()), ll_arm=float(la.mean()),
               gain=float(1 - la.mean() / lb.mean()), dm=float(dm['stat']), p=float(dm['p_one']), lag=int(dm['lag']),
               brier_ref=float(bb.mean()), brier_arm=float(ba.mean()), brier_gain=float(1 - ba.mean() / bb.mean()), brier_dm=float(dmb['stat']), brier_p=float(dmb['p_one']), ok=True)
    if keep: out['_d'] = pd.Series(d, index=idx[m])
    return out

def cmp_loss(lb, la, idx, win, h, key, keep=False, min_n=30, dm_h=None):
    """generic per-origin losses (IS, CRPS); dm_h: the h of the DM-HLN test (1 on non-overlapping origins)"""
    idx = pd.DatetimeIndex(idx); m = B8.wmask(idx, win, h) & np.isfinite(lb) & np.isfinite(la)
    if m.sum() < min_n: return dict(n=int(m.sum()), gain=None, p=1., dm=None, ok=False)
    d = lb[m] - la[m]; dm = LS.dm_hln(d, h=dm_h or h, key=key)
    out = dict(n=int(m.sum()), first=str(idx[m][0].date()), last=str(idx[m][-1].date()), loss_ref=float(lb[m].mean()), loss_arm=float(la[m].mean()),
               gain=float(1 - la[m].mean() / lb[m].mean()), dm=float(dm['stat']), p=float(dm['p_one']), lag=int(dm['lag']), ok=True)
    if keep: out['_d'] = pd.Series(d, index=idx[m])
    return out

def qcells(fr, fa, Fh, h, wins, key, keep=True):
    return {w: B8.cmp_d(fr, fa, Fh['rv'], Fh['idx'], win, h, key, keep=keep) for w, win in wins.items()}

def holm(p): return B8.holm(p)
def strip(o): return B8.strip(o)
def jsafe(o): return B8.jsafe(o)

def shift_series(s, k):
    """the add-on circularly shifted by k days over its finite span (2.11 a), as b8_addons.circ_shift"""
    return B8.circ_shift(s, k)

# ===================================================================================================================== B9.1
def b91_inputs(D, F, L1, spr=None):
    spr = D.spr if spr is None else spr
    i5, i1 = F[1]['idx'], L1['idx']
    ar5 = np.abs(np.log(pd.Series(F[1]['c'], index=i5)).diff()).values
    base5 = np.c_[on_rows(D.logvol, i5), ar5]; add5 = np.c_[on_rows(spr.AR, i5), on_rows(spr.CS, i5)]
    ar1 = np.abs(np.log(pd.Series(L1['c'], index=i1)).diff()).values
    base1 = np.c_[on_rows(D.logvol, i1), ar1]; add1 = np.c_[on_rows(spr.AR, i1), on_rows(spr.CS, i1)]
    return base5, add5, base1, add1

def b91_models(D, F, L1, spr=None):
    base5, add5, base1, add1 = b91_inputs(D, F, L1, spr)
    fb = B8.var_forecast(F[1], 1, base5); fa = B8.var_forecast(F[1], 1, np.c_[base5, add5])
    Xb = np.c_[L1['X'], base1]; pb = walk_logit(Xb, L1['y']); pa = walk_logit(np.c_[Xb, add1], L1['y'])
    return fb, fa, pb, pa, (base5, add5)

def run_b91(D, F, L1, K, real, REF, force_s2=False):
    out = {}; fb, fa, pb, pa, (base5, add5) = b91_models(D, F, L1)
    fo_b = B8.var_forecast(F[1], 1, base5, own=True); fo_a = B8.var_forecast(F[1], 1, np.c_[base5, add5], own=True)
    rl = dict(cells={}, arm='B9.1-s1-logloss'); rq = dict(cells={}, arm='B9.1-s1-qlike')
    for w, win in W91.items():
        rl['cells'][w] = cmp_ll(pb, pa, L1['y'], L1['idx'], win, 1, K['B9.1-s1-logloss'])
        rq['cells'][w] = B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], win, 1, K['B9.1-s1-qlike'])
        adj = holm([rl['cells'][w]['p'], rq['cells'][w]['p']]); rl['cells'][w]['holm2'] = adj[0]; rq['cells'][w]['holm2'] = adj[1]
    rq['own_factor_reading'] = {w: strip(B8.cmp_d(fo_b, fo_a, F[1]['rv'], F[1]['idx'], win, 1, K['B9.1-s1-qlike'])) for w, win in W91.items()}
    for r, key, bar in ((rl, 'B9.1-s1-logloss', .01), (rq, 'B9.1-s1-qlike', .02)):
        c = {}
        for w in W91:
            cw = r['cells'][w]; c[f'{w}_gain_ge_{bar:g}'] = bool(cw['ok'] and cw['gain'] >= bar); c[f'{w}_holm2_p_lt_.05'] = bool(cw['ok'] and cw['holm2'] < .05)
        r['conditions'] = c; r['rule_met'] = all(c.values())
        r['family_p'] = max(r['cells'][w]['p'] for w in W91); r['family_cells'] = {w: r['cells'][w]['p'] for w in W91}
        r['sr'] = min(r['cells'][w]['dm'] if r['cells'][w]['dm'] is not None else -99 for w in W91)
    rl['s3'] = cmp_ll(pb, pa, L1['y'], L1['idx'], S3F, 1, K['B9.1-s1-logloss']); rq['s3'] = B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], S3F, 1, K['B9.1-s1-qlike'])
    rl['pool'] = cmp_ll(pb, pa, L1['y'], L1['idx'], POOL, 1, K['B9.1-s1-logloss']); rq['pool'] = B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], POOL, 1, K['B9.1-s1-qlike'])
    for r, key in ((rl, 'B9.1-s1-logloss'), (rq, 'B9.1-s1-qlike')):
        for nm, win in (('S1F', S1F), ('S2F', S2F)):
            r[nm] = (cmp_ll(pb, pa, L1['y'], L1['idx'], win, 1, K[key], keep=True) if r is rl else B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], win, 1, K[key], keep=True))
        r['n'] = int(r['pool']['n']); r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
    # the reference pins: mag_1d alone (no extra) vs har5_cal_bc + logvol + absret (descriptive: how much the baseline extras add)
    p0 = walk_logit(L1['X'], L1['y'])
    rl['baseline_vs_mag_1d'] = {w: strip(cmp_ll(p0, pb, L1['y'], L1['idx'], win, 1, K['B9.1-s1-logloss'])) for w, win in W91.items()}
    rq['baseline_vs_har5_cal_bc'] = {w: strip(B8.cmp_d(REF[1], fb, F[1]['rv'], F[1]['idx'], win, 1, K['B9.1-s1-qlike'])) for w, win in W91.items()}
    out['B9.1-s1-logloss'] = rl; out['B9.1-s1-qlike'] = rq
    FC = dict(fb=fb, fa=fa, pb=pb, pa=pa, p0=p0)
    # stage 2 (gated)
    gate = rl['rule_met'] and rq['rule_met']
    if gate or force_s2:
        log('B9.1 stage 2', 'gate open' if gate else 'forced (dev)')
        K1 = binance_minute_klines() if real else synthetic_klines_1m(D.A_for_s2, 5)
        OF = orderflow_daily(K1); out['B9.1-s2'] = run_b91_s2(D, F, K, OF, base5, add5, fa); out['B9.1-s2']['run'] = True; out['B9.1-s2']['forced'] = not gate
        out['B9.1-s2']['_OF'] = OF; out['B9.1-s2']['_K1'] = K1
    else:
        out['B9.1-s2'] = dict(run=False, rule_met=False, family_p=1., sr=None, n=0, s3_sign_ok=None,
                              note='not run: stage 1 did not pass (both stage-1 arms must meet their rules; PREREG B9.1 and D-L10); the 1-minute klines were not downloaded')
    return out, FC

def orderflow_daily(K, n_buckets=50, vol_days=30):
    """the stage-2 block per UTC day from 1-minute klines (close, volume, quote_volume, taker_buy_base)"""
    K = K.sort_index(); K = K[~K.index.duplicated(keep='last')]
    em = (K.index.as_unit('ns').asi8 // 60_000_000_000).astype(np.int64); day = em // 1440
    c = K.close.values.astype(float); v = K.volume.values.astype(float); b = np.minimum(K.taker_buy_base.values.astype(float), v); s = v - b
    qv = K.quote_volume.values.astype(float)
    lr = np.r_[np.nan, np.diff(np.log(c))]; lr[np.r_[True, np.diff(em) != 1]] = np.nan
    ud, inv = np.unique(day, return_inverse=True)
    dvol = np.bincount(inv, weights=v); Vb_day = pd.Series(dvol).rolling(vol_days, min_periods=vol_days).mean().shift(1).values / n_buckets
    Vb = Vb_day[inv]; ok = np.isfinite(Vb) & (Vb > 0) & (v > 0)
    sig = pd.Series(lr).rolling(1440, min_periods=720).std().shift(1).values
    z = np.where(np.isfinite(lr) & (sig > 0), lr / np.where(sig > 0, sig, 1.), 0.); bb = v * sst.norm.cdf(z); sb = v - bb
    out = pd.DataFrame(index=pd.to_datetime(ud * 86400, unit='s', utc=True))
    vi = np.flatnonzero(ok)
    if len(vi):
        u = v[vi] / Vb[vi]; U = np.cumsum(u); bid = np.floor(U - u / 2).astype(np.int64)
        for nm, B_, S_ in (('vpin_exact', b[vi], s[vi]), ('vpin_bulk', bb[vi], sb[vi])):
            ub, binv = np.unique(bid, return_inverse=True)
            Bs = np.bincount(binv, weights=B_); Ss = np.bincount(binv, weights=S_); Vs = np.bincount(binv, weights=v[vi])
            imb = np.abs(Bs - Ss) / np.maximum(Vs, 1e-12)
            last_day = np.zeros(len(ub), np.int64); np.maximum.at(last_day, binv, day[vi])
            roll = pd.Series(imb).rolling(n_buckets, min_periods=n_buckets).mean().values
            # complete buckets only: a bucket is complete if the next bucket has started; VPIN at day end = the last complete bucket ended by then
            dser = pd.Series(roll[:-1], index=last_day[:-1]).groupby(level=0).last()
            out[nm] = dser.reindex(ud).ffill().values
    # Roll, Kyle lambda, Amihud by day
    x = lr; x1 = np.r_[np.nan, lr[:-1]]; same = np.r_[False, day[1:] == day[:-1]]; x1 = np.where(same, x1, np.nan)
    mm = np.isfinite(x) & np.isfinite(x1)
    def gsum(w, m): return np.bincount(inv[m], weights=w[m], minlength=len(ud))
    n_ = gsum(np.ones(len(x)), mm); sx = gsum(x, mm); sx1 = gsum(x1, mm); sxx1 = gsum(x * x1, mm)
    with np.errstate(invalid='ignore', divide='ignore'):
        cov = sxx1 / n_ - (sx / n_) * (sx1 / n_); out['roll'] = 2 * np.sqrt(np.maximum(-cov, 0.)) * 1e4
        q = (b - s) * c / 1e6; mk = np.isfinite(x) & np.isfinite(q)
        nk = gsum(np.ones(len(x)), mk); sq = gsum(q, mk); sqq = gsum(q * q, mk); sr = gsum(x, mk); sqr = gsum(q * x, mk)
        varq = sqq / nk - (sq / nk) ** 2; out['kyle'] = np.where(varq > 0, (sqr / nk - (sq / nk) * (sr / nk)) / varq, np.nan) * 1e4
        ma = np.isfinite(x) & (qv > 0); na = gsum(np.ones(len(x)), ma); sa = gsum(np.abs(np.nan_to_num(x)) / np.where(qv > 0, qv, 1.) * 1e6, ma)
        out['amihud_log'] = np.log(sa / na)
    out = out.replace([np.inf, -np.inf], np.nan)
    return out

S2_COLS = ('vpin_exact', 'vpin_bulk', 'roll', 'kyle', 'amihud_log')

def s2_block(OF, idx):
    blk = []; before = np.asarray(idx < BIN0)
    for col in S2_COLS:
        v = np.asarray(on_rows(OF[col], idx) if col in OF else np.full(len(idx), np.nan), float); blk.append(np.where(before, 0., v))
    blk.append(np.where(before, 0., 1.))
    return np.c_[tuple(blk)]

def run_b91_s2(D, F, K, OF, base5, add5, fa_s1_nodummy):
    idx = F[1]['idx']; blk = s2_block(OF, idx); f2 = B8.var_forecast(F[1], 1, np.c_[base5, add5, blk]); key = K['B9.1-s2']
    fa_s1 = B8.var_forecast(F[1], 1, np.c_[base5, add5, blk[:, -1]])          # the stage-1 arm model + the same availability dummy (D-B9-15)
    r = dict(cells={w: B8.cmp_d(fa_s1, f2, F[1]['rv'], idx, win, 1, key) for w, win in W91.items()})
    c = {}
    for w in W91:
        cw = r['cells'][w]; c[f'{w}_p_lt_.05'] = bool(cw['ok'] and cw['p'] < .05); c[f'{w}_gain_pos'] = bool(cw['ok'] and cw['gain'] > 0)
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = max(r['cells'][w]['p'] for w in W91); r['family_cells'] = {w: r['cells'][w]['p'] for w in W91}
    r['sr'] = min(r['cells'][w]['dm'] if r['cells'][w]['dm'] is not None else -99 for w in W91)
    r['s3'] = B8.cmp_d(fa_s1, f2, F[1]['rv'], idx, S3F, 1, key); r['pool'] = B8.cmp_d(fa_s1, f2, F[1]['rv'], idx, POOL, 1, key)
    r['S1F'] = B8.cmp_d(fa_s1, f2, F[1]['rv'], idx, S1F, 1, key, keep=True); r['S2F'] = B8.cmp_d(fa_s1, f2, F[1]['rv'], idx, S2F, 1, key, keep=True)
    r['n'] = int(r['pool']['n']); r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
    r['block_days'] = {col: int(OF[col].notna().sum()) for col in S2_COLS if col in OF}
    r['_f2'] = f2
    return r

# ===================================================================================================================== B9.2
def b92_inputs(D, Fh, att=None):
    att = D.att if att is None else att
    x = np.c_[on_rows(att.ab_tr, Fh['idx']), on_rows(att.ab_vol, Fh['idx'])]
    return np.nan_to_num(x, nan=0.), x

def run_b92(D, F, REF, K):
    out = {'B9.2-linear': dict(cells={}, own_factor_reading={}), 'B9.2-gbm': dict(cells={}, own_factor_reading={})}; FC = {}
    for h in (1, 7):
        Fh = F[h]; x0, xn = b92_inputs(D, Fh)
        fa = B8.var_forecast(Fh, h, x0); fo = B8.var_forecast(Fh, h, x0, own=True); FC[('lin', h)] = fa
        g0p, g0f = walk_gbm(Fh['X'], Fh['ly'], h); g1p, g1f = walk_gbm(np.c_[Fh['X'], xn], Fh['ly'], h)
        g0 = np.exp(2 * g0p) * Fh['fac']; g1 = np.exp(2 * g1p) * Fh['fac']; FC[('g0', h)] = g0; FC[('g1', h)] = g1
        g0o = np.exp(2 * g0p) * g0f; g1o = np.exp(2 * g1p) * g1f
        kl, kg = K['B9.2-linear'], K['B9.2-gbm']
        for w, win in W92.items():
            out['B9.2-linear']['cells'][f'{w}_h{h}'] = B8.cmp_d(REF[h], fa, Fh['rv'], Fh['idx'], win, h, kl, keep=(h == 1))
            out['B9.2-gbm']['cells'][f'{w}_h{h}_vs_gbm0'] = B8.cmp_d(g0, g1, Fh['rv'], Fh['idx'], win, h, kg, keep=(h == 1))
            out['B9.2-gbm']['cells'][f'{w}_h{h}_vs_har'] = B8.cmp_d(REF[h], g1, Fh['rv'], Fh['idx'], win, h, kg)
            out['B9.2-linear']['own_factor_reading'][f'{w}_h{h}'] = strip(B8.cmp_d(REF[h], fo, Fh['rv'], Fh['idx'], win, h, kl))
            out['B9.2-gbm']['own_factor_reading'][f'{w}_h{h}_vs_gbm0'] = strip(B8.cmp_d(g0o, g1o, Fh['rv'], Fh['idx'], win, h, kg))
            out['B9.2-gbm']['own_factor_reading'][f'{w}_h{h}_vs_har'] = strip(B8.cmp_d(REF[h], g1o, Fh['rv'], Fh['idx'], win, h, kg))
        out['B9.2-linear'][f's3_h{h}'] = B8.cmp_d(REF[h], fa, Fh['rv'], Fh['idx'], S3F, h, kl)
        out['B9.2-linear'][f'pool_h{h}'] = B8.cmp_d(REF[h], fa, Fh['rv'], Fh['idx'], POOL, h, kl)
        out['B9.2-gbm'][f's3_h{h}_vs_gbm0'] = B8.cmp_d(g0, g1, Fh['rv'], Fh['idx'], S3F, h, kg); out['B9.2-gbm'][f's3_h{h}_vs_har'] = B8.cmp_d(REF[h], g1, Fh['rv'], Fh['idx'], S3F, h, kg)
        out['B9.2-gbm'][f'pool_h{h}_vs_gbm0'] = B8.cmp_d(g0, g1, Fh['rv'], Fh['idx'], POOL, h, kg); out['B9.2-gbm'][f'pool_h{h}_vs_har'] = B8.cmp_d(REF[h], g1, Fh['rv'], Fh['idx'], POOL, h, kg)
        out['B9.2-gbm'][f'gbm0_vs_har_h{h}'] = {w: strip(B8.cmp_d(REF[h], g0, Fh['rv'], Fh['idx'], win, h, kg)) for w, win in W92.items()}
        out['B9.2-gbm'][f'own_factor_median_h{h}'] = dict(gbm0=float(np.nanmedian(g0f)), gbm1=float(np.nanmedian(g1f)), ref=float(np.nanmedian(Fh['fac'])))
        if h == 1: out['B9.2-linear']['rows_nonzero_h1'] = int(np.sum(x0[:, 0] != 0))
    r = out['B9.2-linear']; c = {}
    for k_, cw in r['cells'].items(): c[f'{k_}_dm_ge_2'] = bool(cw['ok'] and cw['dm'] >= 2); c[f'{k_}_gain_ge_.02'] = bool(cw['ok'] and cw['gain'] >= .02)
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = max(cw['p'] for cw in r['cells'].values()); r['family_cells'] = {k_: cw['p'] for k_, cw in r['cells'].items()}
    r['sr'] = min(cw['dm'] if cw['dm'] is not None else -99 for cw in r['cells'].values()); r['n'] = int(r['pool_h1']['n'])
    r['s3_sign_ok'] = bool(all(r[f's3_h{h}'].get('gain') is not None and r[f's3_h{h}']['gain'] > 0 for h in (1, 7)))
    r['S1F'] = r['cells']['S1_h1']; r['S2F'] = r['cells']['S2_h1']
    r = out['B9.2-gbm']; c = {}
    for k_, cw in r['cells'].items(): c[f'{k_}_dm_ge_2'] = bool(cw['ok'] and cw['dm'] >= 2)
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = max(cw['p'] for cw in r['cells'].values()); r['family_cells'] = {k_: cw['p'] for k_, cw in r['cells'].items()}
    r['sr'] = min(cw['dm'] if cw['dm'] is not None else -99 for cw in r['cells'].values()); r['n'] = int(r['pool_h1_vs_gbm0']['n'])
    r['s3_sign_ok'] = bool(all(r[f's3_h{h}_{b}'].get('gain') is not None and r[f's3_h{h}_{b}']['gain'] > 0 for h in (1, 7) for b in ('vs_gbm0', 'vs_har')))
    r['S1F'] = r['cells']['S1_h1_vs_gbm0']; r['S2F'] = r['cells']['S2_h1_vs_gbm0']
    return out, FC

# ===================================================================================================================== B9.3
def dvol_cols(D, idx, iv_dec=None):
    iv_dec = D.iv_dec if iv_dec is None else iv_dec
    xd, ad = late_input(iv_dec, idx, DV0 + pd.Timedelta(days=1)); xp, ap = late_input(D.iv_prev, idx, DV0 + pd.Timedelta(days=1))
    return xd, xp, ad

def band_quantiles(y, sig, train_days, min_train, h, taus, common=None):
    """FHS: for each origin row t with a finite sigma, z = y[s] / sig[s] over closed windows s in [t - train_days + 1, t - h] (all closed
    windows if train_days == 0) with finite y, sig (and common[s]); needs >= min_train; returns Q (n, len(taus)) on the log-return scale"""
    n = len(y); Q = np.full((n, len(taus)), np.nan)
    z = y / sig; okz = np.isfinite(z) & (True if common is None else common)
    zz = np.where(okz, z, np.nan)
    for t in range(n):
        if not np.isfinite(sig[t]) or sig[t] <= 0: continue
        hi = t - h; lo = 0 if train_days == 0 else max(0, t - train_days + 1)
        if hi < lo: continue
        w = zz[lo:hi + 1]; w = w[np.isfinite(w)]
        if len(w) < min_train: continue
        Q[t] = sig[t] * np.quantile(w, taus)
    return Q

def daily_grid(D):
    days = pd.date_range(T('2016-01-01'), lib.LAST_FULL, freq='D', tz='UTC'); P = D.P.reindex(days)
    return days, P

def hret(P, h):
    lp = np.log(P.values); y = np.full(len(lp), np.nan); y[:len(lp) - h] = lp[h:] - lp[:len(lp) - h]
    return y

def is80(y, Q): return LS.interval_score(y, Q[:, 9], Q[:, 89], .2)

def run_b931_band(D, iv_dec=None, train_days=730):
    days, P = daily_grid(D); y = hret(P, 1)
    sd = (D.iv_dec if iv_dec is None else iv_dec).reindex(days).values; sp = D.iv_prev.reindex(days).values
    common = np.isfinite(sd) & np.isfinite(sp)
    Qa = band_quantiles(y, sd, train_days, BAND_TRAIN[1][1], 1, np.array([.1, .9]), common)
    Qb = band_quantiles(y, sp, train_days, BAND_TRAIN[1][1], 1, np.array([.1, .9]), common)
    ia = LS.interval_score(y, Qa[:, 0], Qa[:, 1], .2); ib = LS.interval_score(y, Qb[:, 0], Qb[:, 1], .2)
    cov = lambda Q: np.where(np.isfinite(Q[:, 0]) & np.isfinite(y), ((y >= Q[:, 0]) & (y <= Q[:, 1])).astype(float), np.nan)
    return days, ia, ib, cov(Qa), cov(Qb)

def run_b93(D, F, REF, F30, REF30, K):
    out = {}; FC = {}
    # ---- (1) decision-hour DVOL (seen)
    k1 = K['B9.3-1']; idx = F[1]['idx']; xd, xp, av = dvol_cols(D, idx)
    fa = B8.var_forecast(F[1], 1, np.c_[xd, av]); fb = B8.var_forecast(F[1], 1, np.c_[xp, av]); FC['b931_a'] = fa; FC['b931_b'] = fb
    fo_a = B8.var_forecast(F[1], 1, np.c_[xd, av], own=True); fo_b = B8.var_forecast(F[1], 1, np.c_[xp, av], own=True)
    r = dict(q=qcells(fb, fa, F[1], 1, WDV, k1), own_factor_reading={w: strip(B8.cmp_d(fo_b, fo_a, F[1]['rv'], idx, win, 1, k1)) for w, win in WDV.items()})
    r['q_s3'] = B8.cmp_d(fb, fa, F[1]['rv'], idx, S3F, 1, k1); r['q_pool'] = B8.cmp_d(fb, fa, F[1]['rv'], idx, POOL_DV, 1, k1)
    r['vs_har5_cal_bc'] = {w: dict(arm=strip(B8.cmp_d(REF[1], fa, F[1]['rv'], idx, win, 1, k1)), c11_bench=strip(B8.cmp_d(REF[1], fb, F[1]['rv'], idx, win, 1, k1))) for w, win in WDV.items()}
    nfit = fit_rows_count(av, len(idx), 1); ok180 = nfit >= 180
    r['sens_fits_ge_180_dvol_rows'] = {w: strip(B8.cmp_d(np.where(ok180, fb, np.nan), np.where(ok180, fa, np.nan), F[1]['rv'], idx, win, 1, k1)) for w, win in WDV.items()}
    r['dvol_rows_at_first_scored_refits'] = sorted(set(int(x) for x in nfit[np.asarray(idx >= DV0) & (nfit >= 0)]))[:6]
    days, ia, ib, ca, cb = run_b931_band(D)
    r['is'] = {w: cmp_loss(ib, ia, days, win, 1, k1, keep=False) for w, win in WDV.items()}
    r['is_s3'] = cmp_loss(ib, ia, days, S3F, 1, k1); r['is_pool'] = cmp_loss(ib, ia, days, POOL_DV, 1, k1)
    r['coverage'] = {w: dict(arm=float(np.nanmean(ca[B8.wmask(days, win, 1)])), c11=float(np.nanmean(cb[B8.wmask(days, win, 1)]))) for w, win in WDV.items()}
    c = {}
    for w in WDV:
        q = r['q'][w]; s = r['is'][w]
        c[f'{w}_qlike_gain_ge_.03'] = bool(q['ok'] and q['gain'] >= .03); c[f'{w}_qlike_dm_t_ge_3.8'] = bool(q['ok'] and q['dm'] >= 3.8)
        c[f'{w}_is_gain_ge_.03'] = bool(s['ok'] and s['gain'] >= .03); c[f'{w}_is_dm_t_ge_3.8_powerworld'] = bool(s['ok'] and s['dm'] >= 3.8)
    r['conditions'] = c; r['rule_met'] = all(c.values())
    r['reading_bar_text'] = dict(met=all(v for k_, v in c.items() if 'powerworld' not in k_), note='QLIKE gain >= 3% and DM t >= 3.8 and IS gain >= 3% in both windows (IS t not required)')
    r['family_p'] = max([r['q'][w]['p'] for w in WDV] + [r['is'][w]['p'] for w in WDV]); r['family_cells'] = {**{f'{w}_qlike': r['q'][w]['p'] for w in WDV}, **{f'{w}_is': r['is'][w]['p'] for w in WDV}}
    r['sr'] = min(r['q'][w]['dm'] if r['q'][w]['dm'] is not None else -99 for w in WDV); r['n'] = int(r['q_pool']['n'])
    r['s3_sign_ok'] = bool(r['q_s3'].get('gain') is not None and r['q_s3']['gain'] > 0 and r['is_s3'].get('gain') is not None and r['is_s3']['gain'] > 0)
    r['s3_label'] = 'doubly contaminated (C11 also used 2025-12..2026-11)'
    r['S1F'] = B8.cmp_d(fb, fa, F[1]['rv'], idx, S1F, 1, k1, keep=True); r['S2F'] = B8.cmp_d(fb, fa, F[1]['rv'], idx, S2F, 1, k1, keep=True)
    out['B9.3-1'] = r
    # ---- (2) BVOL (descriptive-shadow a priori)
    k2 = K['B9.3-2']; r = dict(cells={}, own_factor_reading={})
    for h in (1, 7):
        Fh = F[h]; xb, ab = late_input(D.iv_bv, Fh['idx'], BV0)
        fa2 = B8.var_forecast(Fh, h, np.c_[xb, ab]); fb2 = B8.var_forecast(Fh, h, ab[:, None]); FC[('b932', h)] = fa2; FC[('b932b', h)] = fb2
        fo2 = B8.var_forecast(Fh, h, np.c_[xb, ab], own=True); fob2 = B8.var_forecast(Fh, h, ab[:, None], own=True)
        r.setdefault('literal_vs_har5_cal_bc', {}); r.setdefault('dummy_only_vs_har5_cal_bc', {})
        for w, win in WBV.items():
            r['cells'][f'{w}_h{h}'] = B8.cmp_d(fb2, fa2, Fh['rv'], Fh['idx'], win, h, k2, keep=(h == 1))
            r['own_factor_reading'][f'{w}_h{h}'] = strip(B8.cmp_d(fob2, fo2, Fh['rv'], Fh['idx'], win, h, k2))
            r['literal_vs_har5_cal_bc'][f'{w}_h{h}'] = strip(B8.cmp_d(REF[h], fa2, Fh['rv'], Fh['idx'], win, h, k2))
            r['dummy_only_vs_har5_cal_bc'][f'{w}_h{h}'] = strip(B8.cmp_d(REF[h], fb2, Fh['rv'], Fh['idx'], win, h, k2))
        r[f's3_h{h}'] = B8.cmp_d(fb2, fa2, Fh['rv'], Fh['idx'], S3F, h, k2); r[f'pool_h{h}'] = B8.cmp_d(fb2, fa2, Fh['rv'], Fh['idx'], POOL_BV, h, k2)
        nf = fit_rows_count(ab, len(Fh['idx']), h); r[f'bvol_rows_in_fit_at_2024-06-01_h{h}'] = int(nf[Fh['idx'].searchsorted(T('2024-06-01'))])
    c = {}
    for k_, cw in r['cells'].items(): c[f'{k_}_gain_ge_.02'] = bool(cw['ok'] and cw['gain'] >= .02); c[f'{k_}_p_lt_.05'] = bool(cw['ok'] and cw['p'] < .05)
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = max(cw['p'] for cw in r['cells'].values()); r['family_cells'] = {k_: cw['p'] for k_, cw in r['cells'].items()}
    r['sr'] = min(cw['dm'] if cw['dm'] is not None else -99 for cw in r['cells'].values()); r['n'] = int(r['pool_h1']['n'])
    r['s3_sign_ok'] = bool(all(r[f's3_h{h}'].get('gain') is not None and r[f's3_h{h}']['gain'] > 0 for h in (1, 7)))
    r['s3_label'] = 'doubly contaminated (C11 also used 2025-12..2026-11)'
    r['S2F'] = B8.cmp_d(FC[('b932b', 1)], FC[('b932', 1)], F[1]['rv'], F[1]['idx'], S2F, 1, k2, keep=True); r['S1F'] = dict(ok=False, n=0, note='BVOL scoring starts 2024-06-01')
    out['B9.3-2'] = r
    # ---- (3) HAR x DVOL band combination
    out['B9.3-3'], FC['b933'] = run_b933(D, F, REF, F30, REF30, K['B9.3-3'])
    return out, FC

def b933_sigmas(D, REF, REF30, F, F30, iv_dec=None, vrp_win=VRP_WIN):
    days, P = daily_grid(D)
    iv = (D.iv_dec if iv_dec is None else iv_dec).reindex(days)
    srv = np.sqrt(D.G.rv5).reindex(days)
    ratio = iv.rolling(vrp_win, min_periods=vrp_win).mean() / srv.rolling(vrp_win, min_periods=vrp_win).mean()
    S = {}
    for h, ref, Fh in ((7, REF[7], F[7]), (30, REF30, F30)):
        sh = pd.Series(np.sqrt(ref), index=Fh['idx']).reindex(days).values; sd = (iv * np.sqrt(h)).values
        with np.errstate(invalid='ignore', divide='ignore'): sc = np.exp(.5 * np.log(sh) + .5 * np.log(sd / ratio.values))
        sp = (D.iv_prev.reindex(days) * np.sqrt(h)).values
        S[h] = dict(har=sh, dvol=sd, comb=sc, dvol_c11=sp)
    return days, P, S, ratio

def b933_losses(D, REF, REF30, F, F30, iv_dec=None, vrp_win=VRP_WIN, train7=None):
    days, P, S, ratio = b933_sigmas(D, REF, REF30, F, F30, iv_dec, vrp_win)
    L = {}
    for h in (7, 30):
        y = hret(P, h); s = S[h]; common = np.isfinite(s['har']) & np.isfinite(s['dvol']) & np.isfinite(s['comb'])
        td, mn = BAND_TRAIN[h]
        if h == 7 and train7 is not None: td = train7
        Q = {k: band_quantiles(y, s[k], td, mn, h, TAUS, common) for k in ('har', 'dvol', 'comb', 'dvol_c11')}
        L[h] = dict(y=y, crps={k: np.where(np.all(np.isfinite(q), 1) & np.isfinite(y), LS.crps_quantiles(np.nan_to_num(y), np.nan_to_num(q)), np.nan) for k, q in Q.items()},
                    is80={k: np.where(np.isfinite(q[:, 9]) & np.isfinite(y), is80(np.nan_to_num(y), np.nan_to_num(q)), np.nan) for k, q in Q.items()},
                    cov={k: np.where(np.isfinite(q[:, 9]) & np.isfinite(y), ((y >= q[:, 9]) & (y <= q[:, 89])).astype(float), np.nan) for k, q in Q.items()})
    return days, L, ratio

def grid_mask(days, win, step, h, have):
    """origins every `step` days from the window's start (2.3 rule 1: t <= end - h) where every band exists"""
    a, b = win; i0 = int((a - days[0]) / pd.Timedelta(days=1)); i1 = int((b - pd.Timedelta(days=h) - days[0]) / pd.Timedelta(days=1))
    m = np.zeros(len(days), bool); m[np.arange(max(i0, 0), min(i1, len(days) - 1) + 1, step)] = True
    return m & have

def b933_cells(days, L, wins, key, h=7, step=None, min_n=20, keep=False):
    step = step or h; out = {}
    Lh = L[h]; have = np.all([np.isfinite(Lh[m_][k]) for m_ in ('crps', 'is80') for k in ('har', 'dvol', 'comb')], 0)
    for w, win in wins.items():
        m = grid_mask(days, win, step, h, have); idx = days[m]
        for met in ('crps', 'is80'):
            for bench in ('har', 'dvol', 'dvol_c11'):
                lb = Lh[met][bench][m]; la = Lh[met]['comb'][m]
                out[f'{w}_{met}_vs_{bench}'] = cmp_loss(lb, la, idx, win, h, key, keep=keep, min_n=min_n, dm_h=1)
    return out

def run_b933(D, F, REF, F30, REF30, key):
    days, L, ratio = b933_losses(D, REF, REF30, F, F30)
    r = dict(cells=b933_cells(days, L, WDV, key, 7, keep=True), cells_30d=strip(b933_cells(days, L, WDV, key, 30, min_n=8)))
    r['s3'] = b933_cells(days, L, dict(S3=S3F), key, 7, min_n=8); r['pool'] = b933_cells(days, L, dict(pool=POOL_DV), key, 7)
    c = {}
    for w in WDV:
        for met in ('crps', 'is80'):
            for bench in ('har', 'dvol'):
                cw = r['cells'][f'{w}_{met}_vs_{bench}']; c[f'{w}_{met}_vs_{bench}_p_lt_.05'] = bool(cw['ok'] and cw['p'] < .05 and cw['gain'] > 0)
    r['conditions'] = c; r['rule_met'] = all(c.values())
    req = [f'{w}_{met}_vs_{bench}' for w in WDV for met in ('crps', 'is80') for bench in ('har', 'dvol')]
    r['family_p'] = max(r['cells'][k_]['p'] for k_ in req); r['family_cells'] = {k_: r['cells'][k_]['p'] for k_ in req}
    r['sr'] = min(r['cells'][k_]['dm'] if r['cells'][k_]['dm'] is not None else -99 for k_ in req); r['n'] = int(sum(r['cells'][f'{w}_crps_vs_har']['n'] for w in WDV))
    r['s3_sign_ok'] = bool(all(r['s3'][f'S3_{met}_vs_{bench}'].get('gain') is not None and r['s3'][f'S3_{met}_vs_{bench}']['gain'] > 0 for met in ('crps', 'is80') for bench in ('har', 'dvol')))
    r['s3_label'] = 'doubly contaminated (C11 also used 2025-12..2026-11)'
    # coverage of the 80% band per calendar year (7 and 30 days; non-overlapping origins of each window)
    cov = {}
    for h in (7, 30):
        Lh = L[h]; have = np.all([np.isfinite(Lh['cov'][k]) for k in ('har', 'dvol', 'comb')], 0); m = np.zeros(len(days), bool)
        for w, win in list(WDV.items()) + [('S3', S3F)]: m |= grid_mask(days, win, h, h, have)
        yrs = days.year.values; cov[h] = {int(yy): {k: float(np.nanmean(Lh['cov'][k][m & (yrs == yy)])) if np.any(m & (yrs == yy)) else None for k in ('har', 'dvol', 'comb', 'dvol_c11')} | {'n': int(np.sum(m & (yrs == yy)))} for yy in np.unique(yrs[m])}
    r['coverage_by_year'] = cov
    r['vrp_ratio'] = dict(median=float(np.nanmedian(ratio.values)), q10=float(np.nanquantile(ratio.values, .1)), q90=float(np.nanquantile(ratio.values, .9)), first=str(ratio.dropna().index.min().date()) if ratio.notna().any() else None)
    first = {}
    for h in (7, 30):
        hv = np.all([np.isfinite(L[h]['crps'][k]) for k in ('har', 'dvol', 'comb')], 0); first[h] = str(days[hv][0].date()) if hv.any() else None
    r['first_band'] = first
    r['S1F'] = dict(ok=False, n=0, note='weekly series; StepM uses the S1/S2 DVOL cells'); r['S2F'] = r['cells']['S2_crps_vs_har']
    FCb = dict(days=days, crps7=L[7]['crps'], is7=L[7]['is80'])
    return r, FCb

# ===================================================================================================================== survivor checks (2.11 a, d)
def survivor(arm, D, F, REF, L1, F30, REF30, real_gain_fn, gain_fn, specs, seed):
    """generic: real_gain_fn() -> dict of pooled gains (every required cell); gain_fn(shift=k, **spec) -> same keys; placebo: 200 circular
    shifts of 30-365 days; spec curve: the listed specs; >= 70% of specs with every gain > 0"""
    rng = np.random.default_rng(seed + 77); real = real_gain_fn(); pl = []
    for k in range(PL_SHIFT):
        pl.append(gain_fn(shift=int(rng.integers(30, 366))))
        if k % 50 == 49: log(arm, 'placebo', k + 1)
    q95 = {c: float(np.nanquantile([x[c] for x in pl], .95)) for c in real}
    out = dict(placebo=dict(draws=len(pl), q95=q95, real=real, ok=all(real[c] is not None and np.isfinite(real[c]) and real[c] > q95[c] for c in real)))
    sp = []
    for s in specs:
        g = gain_fn(shift=0, **s); sp.append(dict(spec=s, gain=g))
    pos = [all(v is not None and np.isfinite(v) and v > 0 for v in x['gain'].values()) for x in sp]
    out['spec_curve'] = dict(specs=sp, share_positive=float(np.mean(pos)) if pos else None, ok=bool(pos) and float(np.mean(pos)) >= .7)
    out['ok'] = out['placebo']['ok'] and out['spec_curve']['ok']
    return out

def gain_q(fr, fa, Fh, win, h): return B8.gain_only(fr, fa, Fh['rv'], Fh['idx'], win, h)

def gain_ll(pb, pa, L1, win):
    m = B8.wmask(L1['idx'], win, 1) & np.isfinite(pb) & np.isfinite(pa) & np.isfinite(L1['y'])
    if m.sum() < 30: return np.nan
    return float(1 - (-LS.log_score(pa[m], L1['y'][m])).mean() / (-LS.log_score(pb[m], L1['y'][m])).mean())

def survivor_b91(arm, D, F, L1, RES):
    def g(shift=0, start='2016-01-01'):
        FF = F if start == '2016-01-01' else frames(D.G, start, (1,)); LL = L1 if start == '2016-01-01' else logit_frame(D.D1, start)
        if start != '2016-01-01': B8.ref_forecast(FF[1], 1)
        spr = D.spr if not shift else pd.DataFrame({k: shift_series(D.spr[k], shift) for k in ('AR', 'CS')})
        if arm == 'B9.1-s1-qlike':
            base5, add5, _, _ = b91_inputs(D, FF, LL, spr); return dict(qlike=gain_q(B8.var_forecast(FF[1], 1, base5), B8.var_forecast(FF[1], 1, np.c_[base5, add5]), FF[1], POOL, 1))
        _, _, base1, add1 = b91_inputs(D, FF, LL, spr); Xb = np.c_[LL['X'], base1]
        return dict(logloss=gain_ll(walk_logit(Xb, LL['y']), walk_logit(np.c_[Xb, add1], LL['y']), LL, POOL))
    real = lambda: dict(qlike=RES[arm]['pool']['gain']) if arm == 'B9.1-s1-qlike' else dict(logloss=RES[arm]['pool']['gain'])
    specs = [dict(start=s) for s in ('2014-01-01', '2016-01-01', '2018-01-01')]
    return survivor(arm, D, F, None, L1, None, None, real, g, specs, SEEDS['B9.1'])

def survivor_b91s2(D, F, L1, RES):
    OF = RES['B9.1-s2']['_OF']
    def g(shift=0, start='2016-01-01', nb=50):
        FF = F if start == '2016-01-01' else frames(D.G, start, (1,)); LL = L1 if start == '2016-01-01' else logit_frame(D.D1, start)
        if start != '2016-01-01': B8.ref_forecast(FF[1], 1)
        base5, add5, _, _ = b91_inputs(D, FF, LL)
        O = OF if nb == 50 else RES['B9.1-s2']['_OF_nb'][nb]
        if shift: O = pd.DataFrame({c: shift_series(O[c], shift) for c in S2_COLS if c in O})
        blk = s2_block(O, FF[1]['idx']); f1 = B8.var_forecast(FF[1], 1, np.c_[base5, add5, blk[:, -1]])
        f2 = B8.var_forecast(FF[1], 1, np.c_[base5, add5, blk]); return dict(qlike=gain_q(f1, f2, FF[1], POOL, 1))
    real = lambda: dict(qlike=RES['B9.1-s2']['pool']['gain'])
    specs = [dict(start=s, nb=nb) for s in ('2014-01-01', '2016-01-01', '2018-01-01') for nb in (25, 50, 75)]
    return survivor('B9.1-s2', D, F, None, L1, None, None, real, g, specs, SEEDS['B9.1'] + 1)

def survivor_b92(arm, D, F, REF, RES):
    def g(shift=0, start='2016-01-01', look=1.):
        FF = F if start == '2016-01-01' else frames(D.G, start); out = {}
        if start != '2016-01-01':
            for h in (1, 7): B8.ref_forecast(FF[h], h)
        att = D.att if look == 1. else attention(D.kd, D.G.rv5, int(round(ATT_WIN * look)))
        if shift: att = pd.DataFrame({k: shift_series(att[k], shift) for k in ('ab_tr', 'ab_vol')})
        for h in (1, 7):
            Fh = FF[h]; x0, xn = b92_inputs(D, Fh, att); ref = B8.ref_forecast(Fh, h) if start != '2016-01-01' else REF[h]
            if arm == 'B9.2-linear': out[f'h{h}'] = gain_q(ref, B8.var_forecast(Fh, h, x0), Fh, POOL, h)
            else:
                g0 = np.exp(2 * walk_gbm(Fh['X'], Fh['ly'], h)[0]) * Fh['fac']; g1 = np.exp(2 * walk_gbm(np.c_[Fh['X'], xn], Fh['ly'], h)[0]) * Fh['fac']
                out[f'h{h}_vs_gbm0'] = gain_q(g0, g1, Fh, POOL, h); out[f'h{h}_vs_har'] = gain_q(ref, g1, Fh, POOL, h)
        return out
    r = RES[arm]
    real = (lambda: {f'h{h}': r[f'pool_h{h}']['gain'] for h in (1, 7)}) if arm == 'B9.2-linear' else (lambda: {f'h{h}_{b}': r[f'pool_h{h}_{b}']['gain'] for h in (1, 7) for b in ('vs_gbm0', 'vs_har')})
    specs = [dict(start=s, look=lk) for s in ('2014-01-01', '2016-01-01', '2018-01-01') for lk in (.5, 1., 1.5)]
    return survivor(arm, D, F, REF, None, None, None, real, g, specs, SEEDS['B9.2'] + (0 if arm == 'B9.2-linear' else 1))

def survivor_b93(arm, D, F, REF, F30, REF30, RES):
    r = RES[arm]
    def g(shift=0, start='2016-01-01', look=1.):
        FF = F if start == '2016-01-01' else frames(D.G, start)
        if start != '2016-01-01':
            for h in (1, 7): B8.ref_forecast(FF[h], h)
        out = {}
        if arm == 'B9.3-1':
            ivd = D.iv_dec if not shift else shift_series(D.iv_dec, shift)
            idx = FF[1]['idx']; xd, xp, av = dvol_cols(D, idx, ivd)
            out['qlike'] = gain_q(B8.var_forecast(FF[1], 1, np.c_[xp, av]), B8.var_forecast(FF[1], 1, np.c_[xd, av]), FF[1], POOL_DV, 1)
            days, ia, ib, _, _ = run_b931_band(D, ivd, int(round(730 * look)))
            m = B8.wmask(days, POOL_DV, 1) & np.isfinite(ia) & np.isfinite(ib); out['is'] = float(1 - ia[m].mean() / ib[m].mean()) if m.sum() >= 30 else np.nan
        elif arm == 'B9.3-2':
            ivb = D.iv_bv if not shift else shift_series(D.iv_bv, shift)
            for h in (1, 7):
                Fh = FF[h]; xb, ab = late_input(ivb, Fh['idx'], BV0)
                if start != '2016-01-01': B8.ref_forecast(Fh, h)
                out[f'h{h}'] = gain_q(B8.var_forecast(Fh, h, ab[:, None]), B8.var_forecast(Fh, h, np.c_[xb, ab]), Fh, POOL_BV, h)
        else:
            ivd = D.iv_dec if not shift else shift_series(D.iv_dec, shift)
            R7 = REF if start == '2016-01-01' else {7: B8.ref_forecast(FF[7], 7)}
            F30_ = F30 if start == '2016-01-01' else frame_h(D.G, 30, start); R30 = REF30 if start == '2016-01-01' else B8.ref_forecast(F30_, 30)
            days, L, _ = b933_losses(D, R7, R30, FF, F30_, ivd, int(round(VRP_WIN * look)), int(round(730 * look)))
            Lh = L[7]; have = np.all([np.isfinite(Lh[m_][k]) for m_ in ('crps', 'is80') for k in ('har', 'dvol', 'comb')], 0); m = grid_mask(days, POOL_DV, 7, 7, have)
            for met in ('crps', 'is80'):
                for b in ('har', 'dvol'):
                    out[f'{met}_vs_{b}'] = float(1 - np.nanmean(Lh[met]['comb'][m]) / np.nanmean(Lh[met][b][m])) if m.sum() >= 20 else np.nan
        return out
    if arm == 'B9.3-1': real = lambda: dict(qlike=r['q_pool']['gain'], **{'is': r['is_pool']['gain']})
    elif arm == 'B9.3-2': real = lambda: {f'h{h}': r[f'pool_h{h}']['gain'] for h in (1, 7)}
    else: real = lambda: {f'{met}_vs_{b}': r['pool'][f'pool_{met}_vs_{b}']['gain'] for met in ('crps', 'is80') for b in ('har', 'dvol')}
    looks = (1.,) if arm == 'B9.3-2' else (.5, 1., 1.5)
    specs = [dict(start=s, look=lk) for s in ('2014-01-01', '2016-01-01', '2018-01-01') for lk in looks]
    return survivor(arm, D, F, REF, None, F30, REF30, real, g, specs, SEEDS['B9.3'] + ARM_NAMES.index(arm))

# ===================================================================================================================== family tests
def fvol_family(R9, b7json=None, b8json=None):
    """F-VOL complete after B9 (Holm primary, D6.2): Holm over B7.1's 10 passable arms (larger of S1 / S2 family p), B8's 14 F-VOL arms
    and B9's 8 (an arm that did not run at p = 1)"""
    b7 = json.load(open(b7json or os.path.join(lib.OUT, 'B7', 'B7.json')))['family']['fvol_p']
    b8 = json.load(open(b8json or os.path.join(lib.OUT, 'B8', 'B8.json')))['family']['arms']
    p71 = {f'B7.1-{a}': max(b7['S1'][a], b7['S2'][a]) for a in B8.B71_PASSABLE}
    p8 = {a: float(x['family_p']) for a, x in b8.items()}
    p9 = {a: float(R9[a].get('family_p', 1.) if R9[a].get('family_p') is not None else 1.) for a in ARM_NAMES}
    names = list(p71) + list(p8) + list(p9); ps = [p71.get(n, p8.get(n, p9.get(n))) for n in names]
    adj = dict(zip(names, holm(ps)))
    fam = {a: dict(family_p=p9[a], bonferroni33=min(1., FVOL_PLANNED * p9[a]), holm_fvol=adj[a], status='met' if adj[a] < .05 else 'not met') for a in ARM_NAMES}
    others = {n: dict(p=dict(zip(names, ps))[n], holm_fvol=adj[n]) for n in names if n not in p9}
    return dict(arms=fam, members=names, n_members=len(names), b71_p=p71, b8_p=p8, others_final=others,
                below_05=[n for n in names if adj[n] < .05])

def stepm_cross(R9, K):
    out = {}
    for w, key in (('S1', 'S1F'), ('S2', 'S2F')):
        cols = {}
        for a in ARM_NAMES:
            s = R9[a].get(key, {}).get('_d') if isinstance(R9[a].get(key), dict) else None
            if s is not None and len(s): cols[a] = s
        if len(cols) < 2: out[w] = dict(error='fewer than 2 members'); continue
        Df = pd.concat(cols, axis=1).sort_index()
        r = LS.stepm(Df, B=NB, seed=lib.seed_of(90) + (1 if w == 'S1' else 2), key=K['infra'])
        out[w] = dict(names=list(r['names']), t=[float(x) for x in r['t']], p_adj=[float(x) for x in r['p_adj']], reject=[bool(x) for x in r['reject']], block=float(r['block']), days=int(len(Df)))
    return out

def dsr_report(R9):
    srs = {}; out = {}
    for a in ARM_NAMES:
        s = R9[a].get('S2F', {}).get('_d') if isinstance(R9[a].get('S2F'), dict) else None
        if s is None or not len(s): continue
        srs[a] = LS.sr_moments(s.values)
    if not srs: return out
    n = int(np.median([m['n'] for m in srs.values()])); vs = LS.var_sr_floor([m['sr'] for m in srs.values()], n)
    N = FVOL_PLANNED + 8 + 2 + 2
    for a, m in srs.items():
        out[a] = dict(sr=m['sr'], n=m['n'], N=N, var_sr=vs, dsr=float(LS.dsr(m['sr'], m['n'], N, m['skew'], m['kurt'], vs)))
    return out

# ===================================================================================================================== main
def run(real=True, seed=0, force=None, outdir=None):
    global LOGF
    t0 = time.time(); outdir = outdir or (OUTD if real else os.path.join(lib.SCRATCH, 'rB9_dev')); os.makedirs(outdir, exist_ok=True)
    LOGF = os.path.join(outdir, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot()
    log('PREREG', pre[:16], 'real' if real else f'synthetic seed {seed}')
    REG = lib.register(); K = register_all(REG); log('registered', len(K), 'keys')
    forced = set(force or [])
    D = build_data(real, seed); log('data built', D.checks); log('dvol', D.dvol_check); log('bvol', D.bvol_check)
    F = frames(D.G); REF = {h: B8.var_forecast(F[h], h) for h in (1, 7)}
    F30 = frame_h(D.G, 30); REF30 = B8.var_forecast(F30, 30)
    L1 = logit_frame(D.D1)
    checks = dict(D.checks)
    if real:
        for h in (1, 7):
            L_ = lib.har_benchmark(h, 'rv5', True, key=K['infra'])
            j = F[h]['idx'].intersection(L_.index); mine = pd.Series(REF[h], index=F[h]['idx']).reindex(j); theirs = L_.var_bc.reindex(j)
            mm = mine.notna() & theirs.notna(); dmax = float(np.max(np.abs(mine[mm].values / theirs[mm].values - 1)))
            if dmax > 1e-10 or int(mm.sum()) < 1000: raise RuntimeError(f'reference differs from lib.har_benchmark at h={h}: {dmax} on {int(mm.sum())}')
            checks[f'ref_vs_lib_h{h}_max_rel'] = dmax; checks[f'ref_vs_lib_h{h}_rows'] = int(mm.sum())
        MG = lib.snap('magnitude'); W = MG.walk(lib.rv1_daily(), 1, cal=False); p0 = walk_logit(L1['X'], L1['y'])
        j = W.index.intersection(L1['idx']); a_ = pd.Series(p0, index=L1['idx']).reindex(j); b_ = W.p.reindex(j); mm = a_.notna() & b_.notna()
        dl = float(np.max(np.abs(a_[mm].values - b_[mm].values)))
        if dl > 1e-8 or int(mm.sum()) < 1000: raise RuntimeError(f'mag_1d port differs from magnitude.walk: {dl} on {int(mm.sum())}')
        checks['mag_1d_vs_magnitude_walk_max_abs'] = dl; checks['mag_1d_rows'] = int(mm.sum())
    log('references ok', {k: v for k, v in checks.items() if k.startswith(('ref', 'mag'))})
    RES = {}
    r91, FC91 = run_b91(D, F, L1, K, real, REF, force_s2=('B9.1-s2' in forced)); RES.update(r91); log('B9.1 done')
    r92, FC92 = run_b92(D, F, REF, K); RES.update(r92); log('B9.2 done')
    r93, FC93 = run_b93(D, F, REF, F30, REF30, K); RES.update(r93); log('B9.3 done')
    # survivor checks (kill-only) for arms whose own rule is met
    for a in ARM_NAMES:
        r = RES[a]
        if not r.get('run', True): continue
        if r['rule_met'] or a in forced:
            log('own rule met' if r['rule_met'] else 'forced (dev)', a, '-> survivor checks')
            if a in ('B9.1-s1-logloss', 'B9.1-s1-qlike'): r['survivor'] = survivor_b91(a, D, F, L1, RES)
            elif a == 'B9.1-s2':
                RES['B9.1-s2']['_OF_nb'] = {nb: orderflow_daily(RES['B9.1-s2']['_K1'], nb) for nb in (25, 75)}
                r['survivor'] = survivor_b91s2(D, F, L1, RES)
            elif a.startswith('B9.2'): r['survivor'] = survivor_b92(a, D, F, REF, RES)
            else: r['survivor'] = survivor_b93(a, D, F, REF, F30, REF30, RES)
            log('survivor checks', a, r['survivor']['ok'])
    FAM = fvol_family(RES); FAM['stepm_cross'] = stepm_cross(RES, K); FAM['dsr'] = dsr_report(RES)
    try: FAM['program_fdr'] = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    except Exception as e: FAM['program_fdr'] = dict(error=str(e))
    try: FAM['contamination'] = {k: v for k, v in json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json'))).items() if k in ('K', 'best_t_null_q95', 'dedup_K')}
    except Exception as e: FAM['contamination'] = dict(error=str(e))
    labels = power_labels(); V = {}
    for arm, entry, hyp, fam in ARMS:
        r = RES[arm]; lab = labels.get(arm, {})
        if not r.get('run', True):
            V[arm] = dict(status='failed', verdict=r['note'], rule_met=False, family=FAM['arms'][arm]['status'], s3='-', label=lab.get('label'), power=lab.get('power')); continue
        famst = FAM['arms'][arm]['status']; rule = bool(r['rule_met']); surv = r.get('survivor', {}).get('ok', True) if rule else True
        s3 = 'survived' if r.get('s3_sign_ok') else 'killed'
        if not rule: s3 = 'not reached (rule not met); S3 sign ' + ('same' if r.get('s3_sign_ok') else 'not the same')
        if not rule: st, why = 'failed', 'own rule not met: ' + ', '.join(k for k, v in r['conditions'].items() if not v)
        elif not surv: st, why = 'failed', 'own rule met; killed by the replication checks of 2.11 (placebo / specification curve)'
        elif famst == 'not met': st, why = 'failed', 'own rule met; F-VOL Holm not met'
        elif s3 == 'killed': st, why = 'failed', 'own rule and family met; killed by the S3 rule of 2.3'
        else: st, why = 'passed', 'all conditions met'
        V[arm] = dict(status=st, verdict=why, rule_met=rule, family=famst, s3=s3, label=lab.get('label'), power=lab.get('power'))
    for arm, entry, hyp, fam in ARMS:
        r = RES[arm]; v = V[arm]; sr = r.get('sr'); n = r.get('n')
        sr = None if sr is None or (isinstance(sr, float) and (not np.isfinite(sr) or sr == -99)) else float(sr)
        if not r.get('run', True):
            REG.update(K[arm], 'archived', note=r['note']); continue
        REG.update(K[arm], 'ran', sr=sr, n=n, note='B9 run' if real else 'synthetic dev')
        REG.update(K[arm], v['status'], sr=sr, n=n, note=f"{v['verdict'][:200]}; label {v['label']}")
    REG.update(K['infra'], 'ran', note='B9 shared inputs and references')
    if real: REG.vault_open('B9')
    out = dict(results=strip(RES), verdicts=V, family=strip(FAM), checks=checks, dvol_check=D.dvol_check, bvol_check=D.bvol_check, keys=dict(K), prereg_sha256=pre,
               prereg_sha256_after=lib.check_prereg(), code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files()},
               elapsed_s=round(time.time() - t0, 1), real=real, run_ended=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), forced=sorted(forced))
    with open(os.path.join(outdir, 'B9.json'), 'w') as f: json.dump(jsafe(out), f, indent=1)
    fr = pd.DataFrame({'ref_h1': REF[1], 'rv_h1': F[1]['rv'], 'B9.1_qlike_bench': FC91['fb'], 'B9.1_qlike_arm': FC91['fa'], 'B9.2_linear_h1': FC92[('lin', 1)],
                       'B9.2_gbm0_h1': FC92[('g0', 1)], 'B9.2_gbm1_h1': FC92[('g1', 1)], 'B9.3_1_c11_bench': FC93['b931_b'], 'B9.3_1_arm': FC93['b931_a'], 'B9.3_2_h1': FC93[('b932', 1)]}, index=F[1]['idx'])
    fr.to_csv(os.path.join(outdir, 'B9_daily_forecasts_h1.csv.gz'), float_format='%.6g')
    pl = pd.DataFrame(dict(y=L1['y'], mag_1d=FC91['p0'], bench=FC91['pb'], arm=FC91['pa']), index=L1['idx']); pl.to_csv(os.path.join(outdir, 'B9_1_logistic_probs.csv.gz'), float_format='%.6g')
    b = FC93['b933']; bb = pd.DataFrame({f'crps7_{k}': v for k, v in b['crps7'].items()} | {f'is7_{k}': v for k, v in b['is7'].items()}, index=b['days']).dropna(how='all')
    bb.to_csv(os.path.join(outdir, 'B9_3_3_band_losses_h7.csv.gz'), float_format='%.6g')
    log('written', outdir, round(time.time() - t0, 1), 's')
    report(outdir); log('report written')
    return out

DEVIATIONS = [
    ('D-B9-1', 'Shared design inherited from B8', "B9's shared design is B8's (PREREG section 12). B8's fixed choices carry over unchanged: the add-on models use the reference's walk-forward Duan factor of the same refit (D-B8-3; the own-factor reading is printed beside every QLIKE arm and never decides), every daily arm is scored from about 2018-01-01 because the reference needs 730 rows from 2016-01-01 (D-B8-18), DM-HLN with HAC lag max(h - 1, 5), Holm primary (D6.2) and the stricter reading of window and horizon conditions as the power table's world (D-L10). b8_addons.py is imported unchanged (its walk, frames, scoring and helpers) and is part of every B9 trial key."),
    ('D-B9-2', 'B9.1 rows and halves', "The mag_1d and har5_cal benchmarks have rows from 2016-01-01 and 730 rows of training, so the first half '2014-2019' is scored 2018-01-01..2019-12-31 (as L.11's power world, n = 730) and the second 2020-01-01..2025-12-08. Bitstamp minutes from 2014 feed the rolling regressors."),
    ('D-B9-3', 'B9.1 regressors', "PREREG names 'log volume' and 'absolute return' without units: log volume = log of the UTC day's Bitstamp volume in BTC over traded (flag-0) minutes; absolute return = |log close-to-close| of the model frame's own daily close (the RV5 frame for QLIKE, the rv1 frame for log loss). The spread proxies are B5.5's construction (daily OHLC of traded minutes, the pair (t-1, t) assigned to day t, half-spread in bp, negative estimates set to 0) and enter together as one block (the entry has 2 stage-1 tests, not 2 per proxy). The logistic is the bot's magnitude._logit with magnitude.walk's schedule; with no extra column it reproduces magnitude.walk(D, 1).p (asserted on real data)."),
    ('D-B9-4', 'B9.1 pass and stage 2', "Stage-1 pass per arm: in each half gain >= its bar and the Holm-adjusted one-sided DM p over the two stage-1 tests of that half < 0.05 (the power world's per-window reading; 'same sign in both halves' then holds). Stage 2 runs only if both stage-1 arms meet their rules (D-L10). The stage-2 'one block test' is fixed as QLIKE of next-day RV5 (F-VOL's loss) of the stage-1 arm model plus the block against the stage-1 arm model, one-sided DM p < 0.05 and gain > 0 in each half; the block's construction is in the module docstring (VPIN exact and bulk, Roll, Kyle lambda, log Amihud; 0 with an availability dummy before 2017-08-17). The 1-minute klines (about 0.3 GB) are downloaded only when stage 2 runs."),
    ('D-B9-5', 'B9.2 residual attention and the GBM', "'A rolling regression on past data' is fixed as an OLS on the last 365 valid daily rows before t (at least 90) of log trades_t (log volume_t) on [1, log RV5_{t-1}, log Binance volume_{t-1}] (B2.4's regressors and calendar-day lags; B2.4 used an expanding window, as its own entry says). The residuals ab_tr and ab_vol of day t are used at origin t, together as one block; in the linear arm they are 0 where they do not exist (a residual's neutral value; 2.7 and D-B8-2), in the GBM NaN (B7.1 j2). Both horizons (1 and 7 days) must meet the rule (D-L10). The GBM forecasts the log h-day RV5 volatility with the 2.8 settings on the reference's schedule; its variance forecast uses the reference's Duan factor (the D-B8-3 reading: a GBM's own in-sample factor is biased low by its fit and would decide a comparison by itself); the own-factor reading is printed."),
    ('D-B9-6', 'Late-starting implied-vol inputs', "DVOL starts on 2021-03-24 and BVOL on 2023-06-20, years after the reference's rows. 2.7's rule (an input that does not exist is 0) is applied with one availability dummy, because 0 is not a neutral value of a log implied vol (B7.1 j1's convention): log iv is 0 and the dummy 0 before the series exists, and the reference's rows and refit schedule are kept, so before the first refit that contains an implied-vol row the add-on model equals its benchmark exactly. After the start a missing value is carried forward at most 2 days (dvolband's FILL_DAYS); a longer gap leaves the row without a forecast. The number of DVOL rows in the fits behind the first scored forecasts and a reading restricted to fits with >= 180 DVOL rows are printed (never decide)."),
    ('D-B9-7', 'Decision hour and the C11 benchmark', "V7ns decides and trades at D 00:05 UTC (B5's D-B5-2), so 'the last full hour before the core's daily decision' for an origin at the end of day t is the DVOL hourly candle t 23:00-24:00 (its close, the value at t+1 00:00). The C11 V1 benchmark is dvolband's 'DVOL of the day before the origin': the daily candle close of day t-1 (the value at t 00:00), a full day older. The candle convention (tick = the candle's start) is checked: the 23:00 hourly close equals the same day's daily close. BVOL (arm 2) is read at the decision hour as the last index tick of day t (23:59:59)."),
    ('D-B9-8', 'B9.3 (1) band and pass reading', "The 1-day band is the C11 FHS band: past 1-day engine-close log returns divided by the implied daily vol at their own origin, the 10th and 90th percentiles over the last 730 days of closed windows (at least 200), times today's implied daily vol: decision-hour iv for the arm, day-before iv for the benchmark, on the origins where both exist. C11's 1-day training rule is not documented (only its 7- and 30-day rules are), so its 7-day rule is used. The bar text needs QLIKE gain >= 3% with DM t >= 3.8 in both DVOL windows and an interval-score gain >= 3%; the power table's world also required the interval-score DM t >= 3.8 in both windows. That stricter reading decides; the bar-text reading is printed."),
    ('D-B9-9', 'B9.3 (2) windows', "'Walk-forward from 2024-06' is read as scoring from 2024-06-01 on the BVOL windows of 2.3 (S1 2024-06-01..2024-09-30, as L.11's 120 days; S2 2024-10-01..2025-12-08), with the BVOL coefficient fitted on the reference's schedule from 2023-06-20 (about a year of BVOL rows behind the first scored forecast, printed). Both horizons and both windows must meet the rule."),
    ('D-B9-10', 'B9.3 (3) construction', "Decided at 7 days on non-overlapping 7-day origins (the pass text and L.11's world); the 30-day band is reported on non-overlapping 30-day origins and never decides (forecast_science-H11 is merged as a secondary). 'Beats both benchmarks' needs both metrics named (CRPS and IS80) against both benchmarks in both DVOL windows (the stricter reading). The combination and DVOL-FHS use the decision-hour DVOL (the entry's subject), so the arm isolates the combination; DVOL-FHS with C11's day-before DVOL is printed beside. The trailing IV/RV ratio is the 90-day mean of the implied daily vol over the 90-day mean of sqrt(RV5). FHS training follows C11 (7 days: the last 730 days of closed windows, at least 200; 30 days: all closed windows, at least 60) on the common origins where all three sigmas exist; DM-HLN with h = 1 (lag 5) on the non-overlapping series."),
    ('D-B9-11', 'F-VOL family complete', "B9 is the last F-VOL batch, so the family test is final: Holm over F-VOL's 32 passable members (B7.1's 10 at the larger of their S1 / S2 family p, B8's 14 at their recorded family p, B9's 8; an arm that did not run at p = 1; B7.1 j1 cannot pass). An arm's family p is the largest one-sided p over the cells its pass needs. The final Holm values of the B7.1 and B8 members are printed; no B7 or B8 verdict depends on them (every B7.1 and B8 F-VOL arm failed its own rule)."),
    ('D-B9-12', 'Survivor checks', "2.11 (a) and (d) run only for an arm whose own rule is met (kill-only). (a): the add-on circularly shifted by a random 30-365 days (200 draws), the pooled gain on every required cell (2018-01-01..2025-12-08; DVOL arms from 2021-03-24, BVOL from 2024-06-01) above the placebo's 95th percentile. (d): rows from 2014 / 2016 / 2018 x lookbacks x0.5 / x1 / x1.5 where the arm has one (B9.2's 365-day attention window, B9.3-1's 730-day band window, B9.3-3's VRP and band windows, B9.1-s2's 50-bucket VPIN window); >= 70% of the specifications positive on every required cell. Cost levels and decision hours do not apply to a volatility forecast."),
    ('D-B9-13', 'S3', "S3 (2025-12-09..2026-12-08) is computed for every arm (descriptive; the kill applies only to candidates), so one vault_open trial is counted (vault_2025: B9). B9.3's S3 is doubly contaminated (C11 also used 2025-12..2026-11) and is labelled so. Binance daily klines for 2026-12-01..08 and BVOL days 2025-12-09..2026-12-08 were downloaded for S3 only."),
    ('D-B9-15', 'Availability dummy in the benchmark', "Found on synthetic data before the run (12 null worlds: real BVOL, DVOL and Binance inputs against bootstrapped Bitstamp outcomes). With the late-input treatment of D-B9-6, the availability dummy alone acts as a free intercept for the years after the input starts: HAR + dummy against har5_cal_bc gave DM t from -13 to +31 and QLIKE gains up to 7% in null worlds, and B9.3 (2) as written (HAR + log BVOL + dummy against har5_cal_bc) gave t up to 13 and gains up to 6.8%, with one null world meeting the 1-day part of its rule. With the same dummy in the benchmark (HAR + log BVOL + dummy against HAR + dummy), the null DM t had SD 0.9 to 2.3 and no null world met the rule. So every arm with an availability dummy is judged against its benchmark plus the same dummy: B9.3 (2) against har5_cal + dummy, and B9.1-s2 against the stage-1 arm model + dummy (B9.3 (1) already has the dummy on both sides). The comparison with har5_cal_bc as written, and the dummy alone against har5_cal_bc, are printed for B9.3 (2) and never decide."),
    ('D-B9-16', 'DM t of nested add-ons with a level shift (method note)', "The same null worlds showed that when two add-on models differ by a nearly constant level (slightly different fitted coefficients, constant within each 90-row refit block), the DM t mostly measures the window's forecast bias (the mean of 1 - RV/f), not the add-on's information, so its null spread is wide: for B9.3 (1) (decision-hour vs day-before DVOL, both with the dummy) the DM t had SD 3.2 in S1 and 4.9 in S2 across 12 null worlds (fixed-b HAC, b = 0.1, about halves it). The null QLIKE gains stayed small (largest 1.4%), so the 3% gain bar, not the t >= 3.8 hurdle, is what blocks false passes there, and no null world met B9.3 (1)'s full rule; the interval-score comparison behaved (t SD 1.0 to 1.2). B9.2's linear and GBM arms behaved (t SD 1.0 to 1.6; no null world met either rule). The pre-registered DM-HLN test is kept as written; this note is the reason a large DM t on a small gain carries little weight in the reading."),
    ('D-B9-14', 'BVOL loader', "lib.bvol() keeps every index tick of every day in memory (about 100 million rows for 2023-06..2026-12), so B9 reads the daily files one at a time and keeps the last tick of each day (derived cache cache/b9_bvol_last.csv; the zips stay in the download cache). lib.py was not edited."),
]

def f4(x, nd=4): return B8.f4(x, nd)
def fp(x): return B8.fp(x)

ENTRY_CONSEQ = {'B9.1': ('a weight-0 source for the prediction score (descriptive-shadow: shadow only, no proposal)', 'recorded'),
                'B9.2': ('a weight-0 source scored on the vault dates next to mag_1d (descriptive-shadow: shadow only)', 'recorded'),
                'B9.3': ('intraday DVOL (or the combined band) becomes a weight-0 input / band source', 'recorded; DVOL stays a crash-monitor input only')}

def _cells_table(w, title, cells, cols=('n', 'gain', 'dm', 'p')):
    w(f'| {title} | n | first | last | loss ref | loss arm | gain | DM | p |'); w('|---|---|---|---|---|---|---|---|---|')
    for k_, cc in cells.items():
        lr = cc.get('qlike_ref', cc.get('ll_ref', cc.get('loss_ref'))); la = cc.get('qlike_arm', cc.get('ll_arm', cc.get('loss_arm')))
        w(f"| {k_} | {cc.get('n')} | {cc.get('first', '-')} | {cc.get('last', '-')} | {f4(lr)} | {f4(la)} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} |")

def report(outdir=None):
    outdir = outdir or OUTD; d = json.load(open(os.path.join(outdir, 'B9.json'))); R = d['results']; V = d['verdicts']; FAM = d['family']
    L = []; w = L.append
    fdr = FAM.get('program_fdr', {}); ga = fdr.get('gate_as_written', {}); cd = FAM.get('contamination', {})
    w('# RESULTS_B9: batch B9, HAR add-ons from new public downloads (research_V0.11)\n')
    w(f"PREREG.md SHA-256 {d['prereg_sha256']} before the run and {d['prereg_sha256_after']} after it (out/prereg.sha256; unchanged). "
      f"{'Registered run on real data' if d['real'] else 'SYNTHETIC DEVELOPMENT RUN (not a result)'}, ended {d['run_ended']} UTC, {d['elapsed_s']} s, one process, one numeric thread. "
      f"Code SHA-256 (first 12): " + ', '.join(f'{k} {v[:12]}' for k, v in d['code_sha256'].items()) + ". lib*.py are batch L's and b8_addons.py is B8's (neither edited). "
      "Development used synthetic minutes (a stationary bootstrap of whole days of demeaned 1-minute returns with their volume) against the real public inputs, with a throw-away register (2.13); "
      "the registered run ran once. It reads S3 outcomes, so one vault_open trial is counted (vault_2025: B9).\n")
    c = d['checks']; dv = d['dvol_check']; bv = d['bvol_check']
    w(f"Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff {f4(c.get('rv5_vs_lib_max_rel'))}); rv1 equals lib.rv1_daily (max rel. diff {f4(c.get('rv1_vs_lib_max_rel'))} on {c.get('rv1_days_checked')} days); "
      f"the engine close equals lib.daily_close('engine'); har5_cal_bc recomputed here equals lib.har_benchmark (max rel. diff h=1 {f4(c.get('ref_vs_lib_h1_max_rel'))}, h=7 {f4(c.get('ref_vs_lib_h7_max_rel'))}); "
      f"the mag_1d logistic port equals magnitude.walk(D, 1).p (max abs. diff {f4(c.get('mag_1d_vs_magnitude_walk_max_abs'))} on {c.get('mag_1d_rows')} rows). "
      f"Spread days {c.get('spread_days')} (AR exactly 0 on {f4(c.get('ar_zero_share'), 3)} of days, CS on {f4(c.get('cs_zero_share'), 3)}). Binance daily klines {c.get('binance_days')} days ({c.get('binance_first')}..{c.get('binance_last')}); attention residuals from {c.get('att_first')}. "
      f"DVOL hourly rows {dv.get('hourly_rows')} ({dv.get('hourly_first', '')[:16]}..{dv.get('hourly_last', '')[:16]}), daily rows {dv.get('daily_rows')}; candle convention: the 23:00 hourly close equals the daily close on {f4(dv.get('share_exact_1e9'), 3)} of {dv.get('days')} days (median abs. rel. diff {f4(dv.get('median_abs_rel'))}); decision-hour values missing after the start (before the 2-day carry) {dv.get('dec_missing_after_start')}. "
      f"BVOL days {bv.get('with_value')} of {bv.get('days')} ({bv.get('first')}..{bv.get('last')}; missing {bv.get('missing')}).\n")
    w(f"Program error rates (D6.4, printed beside every family verdict): FDR {f4(ga.get('FDR'), 3)}, FWER {f4(ga.get('FWER'), 3)} with Holm primary (D6.2); the tighter gate does not apply. "
      f"Every S3 number is read with the D6.3 contamination discount: an S3 t below {f4(cd.get('best_t_null_q95'), 2)} (K = {cd.get('K')}) is consistent with selection noise.\n")
    w('## Summary\n')
    npass = [a for a, v in V.items() if v['status'] == 'passed']
    w(f"- Passed: {', '.join(npass) if npass else 'none'}. Every other arm failed" + (' (B9.1-s2: not run, gated by stage 1).' if not R['B9.1-s2'].get('run', True) else '.'))
    for e in ('B9.1', 'B9.2', 'B9.3'):
        arms = [a for a in V if a.startswith(e + '-')]
        w(f"- **{e}**: " + '; '.join(f"{a.split('-', 1)[1]} {V[a]['status']}" for a in arms) + '.')
    b9low = [n for n in FAM['below_05'] if n in ARM_NAMES]; oth = [n for n in FAM['below_05'] if n not in ARM_NAMES]
    w(f"- F-VOL is complete with B9: Holm over its {FAM['n_members']} passable members; B9 arms with adjusted p < 0.05: {', '.join(b9low) if b9low else 'none'}"
      + (f"; earlier members below 0.05: {', '.join(oth)} (each failed its own rule in its batch, so no verdict changes)." if oth else '.'))
    w('')
    w('## Verdict\n')
    w('| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | F-VOL Holm | S3 | consequence |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    hyp = {a: h for a, _, h, _ in ARMS}
    for a, v in V.items():
        e = a.split('-')[0]; cons = ENTRY_CONSEQ[e][0] if v['status'] == 'passed' else ENTRY_CONSEQ[e][1]
        w(f"| {a} | {hyp[a]} | F-VOL | {v.get('label')} | {f4(v.get('power'), 3)} | **{v['status']}** | {v['verdict'][:300]} | {v.get('family', '-')} | {v.get('s3', '-')} | {cons} |")
    w('')
    w('## Family tests\n')
    w(f"**F-VOL, complete** (Holm primary, D6.2; {FAM['n_members']} passable members = B7.1's 10 + B8's 14 + B9's 8; D-B9-11). An arm's family p is the largest one-sided p over the cells its pass needs.\n")
    w('| arm | family p | cells | Bonferroni x 33 | Holm over F-VOL | status |'); w('|---|---|---|---|---|---|')
    for a, x in FAM['arms'].items():
        cells = R[a].get('family_cells', {})
        w(f"| {a} | {fp(x['family_p'])} | {', '.join(f'{k} {fp(v)}' for k, v in cells.items())} | {fp(x['bonferroni33'])} | {fp(x['holm_fvol'])} | {x['status']} |")
    w('\nFinal F-VOL Holm of the B7.1 and B8 members (no verdict depends on it; each failed its own rule): ' + ', '.join(f"{k} {fp(v['holm_fvol'])}" for k, v in FAM['others_final'].items()) + '.\n')
    sx = FAM.get('stepm_cross', {})
    for win in ('S1', 'S2'):
        r = sx.get(win, {})
        if 'names' in r:
            w(f"StepM cross-check, {win} (F-VOL window; B9's per-origin loss differentials at 1 day, B9.3-3 weekly; {r['days']} days; 5,000 draws; mean block {f4(r['block'], 1)}): " +
              ', '.join(f"{n} t {f4(t, 2)} p_adj {fp(p)}" for n, t, p in zip(r['names'], r['t'], r['p_adj'])) + '.\n')
    ds = FAM.get('dsr', {})
    if ds: w('DSR (reported, no bar; S2 loss differential): ' + ', '.join(f"{a} {f4(x['dsr'], 3)}" for a, x in ds.items()) + f" (N {next(iter(ds.values()))['N']}).\n")
    # B9.1
    w('## B9.1 microstructure_orderflow-H11V: spread proxies, then an order-flow block (F-VOL)\n')
    w('Stage 1: benchmark = mag_1d + log volume + absolute return (log loss of the mag_1d target) and har5_cal + log volume + absolute return (QLIKE of next-day RV5); arm = benchmark + Abdi-Ranaldo + Corwin-Schultz half-spreads. Halves H1 (scored 2018-01-01..2019-12-31) and H2 (2020-01-01..2025-12-08); Holm over the 2 stage-1 tests per half.\n')
    w('| arm | half | n | loss ref | loss arm | gain | DM | p | Holm (2) p |'); w('|---|---|---|---|---|---|---|---|---|')
    for a in ('B9.1-s1-logloss', 'B9.1-s1-qlike'):
        for hh, cc in R[a]['cells'].items():
            lr = cc.get('ll_ref', cc.get('qlike_ref')); la = cc.get('ll_arm', cc.get('qlike_arm'))
            w(f"| {a} | {hh} | {cc.get('n')} | {f4(lr)} | {f4(la)} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} | {fp(cc.get('holm2'))} |")
    rl = R['B9.1-s1-logloss']; rq = R['B9.1-s1-qlike']
    w('\nBrier of the mag_1d target (secondary): ' + '; '.join(f"{hh} gain {f4(cc.get('brier_gain'))} (DM {f4(cc.get('brier_dm'), 2)})" for hh, cc in rl['cells'].items()) + '.')
    w('Baseline extras alone (descriptive): mag_1d + log volume + absolute return vs mag_1d, log-loss gain ' + '; '.join(f"{hh} {f4(cc.get('gain'))} (DM {f4(cc.get('dm'), 2)})" for hh, cc in rl['baseline_vs_mag_1d'].items()) +
      '; har5_cal + log volume + absolute return vs har5_cal_bc, QLIKE gain ' + '; '.join(f"{hh} {f4(cc.get('gain'))} (DM {f4(cc.get('dm'), 2)})" for hh, cc in rq['baseline_vs_har5_cal_bc'].items()) + '.')
    w(f"S3 (2025-12-09..2026-12-08; kill-only, descriptive): log loss gain {f4(rl['s3'].get('gain'))} (DM {f4(rl['s3'].get('dm'), 2)}), QLIKE gain {f4(rq['s3'].get('gain'))} (DM {f4(rq['s3'].get('dm'), 2)}). "
      'Own-factor reading of the QLIKE arm (never decides): ' + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in rq['own_factor_reading'].items()) + '.\n')
    s2 = R['B9.1-s2']
    if not s2.get('run', True): w(f"**Stage 2 (B9.1-s2):** {s2['note']}. Registered and recorded as not run (status archived with the reason, as B8.2-guard).\n")
    else:
        w('**Stage 2 (B9.1-s2)**' + (' (FORCED IN DEVELOPMENT)' if s2.get('forced') else '') + ': the order-flow block vs the stage-1 arm model, QLIKE.\n')
        _cells_table(w, 'half', s2['cells']); w(f"\nBlock days: {s2.get('block_days')}; S3 gain {f4(s2['s3'].get('gain'))}.\n")
    for a in ('B9.1-s1-logloss', 'B9.1-s1-qlike', 'B9.1-s2'):
        sv = R[a].get('survivor')
        if sv: w(f"Survivor checks for {a}: placebo q95 {sv['placebo']['q95']}, real {sv['placebo']['real']}, ok {sv['placebo']['ok']}; specification curve share positive {f4(sv['spec_curve']['share_positive'], 2)}, ok {sv['spec_curve']['ok']}.\n")
    # B9.2
    w('## B9.2 sentiment_attention_news-H1: residual attention from Binance trade counts (F-VOL)\n')
    r = R['B9.2-linear']
    w(f"Residual attention (rolling 365-row OLS on lagged RV5 and lagged Binance volume; D-B9-5); non-zero rows at 1 day {r.get('rows_nonzero_h1')}. **Linear** (har5_cal + ab_tr + ab_vol vs har5_cal_bc; pass: DM t >= 2 and gain >= 2% at 1 and 7 days in S1 and S2):\n")
    _cells_table(w, 'cell', r['cells'])
    w(f"\nS3: h1 gain {f4(r['s3_h1'].get('gain'))} (DM {f4(r['s3_h1'].get('dm'), 2)}), h7 gain {f4(r['s3_h7'].get('gain'))} (DM {f4(r['s3_h7'].get('dm'), 2)}). Own-factor reading: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.\n')
    r = R['B9.2-gbm']
    w('**GBM** (2.8 settings; with vs without the attention terms, and with vs har5_cal_bc; the reference\'s Duan factor; pass: DM t >= 2 against both at 1 and 7 days in S1 and S2):\n')
    _cells_table(w, 'cell', r['cells'])
    w('\nGBM without attention vs har5_cal_bc (descriptive): ' + '; '.join(f"h{h}: " + ', '.join(f"{k} {f4(v.get('gain'))} (DM {f4(v.get('dm'), 2)})" for k, v in r[f'gbm0_vs_har_h{h}'].items()) for h in (1, 7)) +
      '. Median own in-sample Duan factor: ' + '; '.join(f"h{h} {r[f'own_factor_median_h{h}']}" for h in (1, 7)) + '. Own-factor reading: ' + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) +
      f". S3: " + ', '.join(f"{k} {f4(r[k].get('gain'))}" for k in r if k.startswith('s3_') and isinstance(r[k], dict)) + '.\n')
    for a in ('B9.2-linear', 'B9.2-gbm'):
        sv = R[a].get('survivor')
        if sv: w(f"Survivor checks for {a}: placebo q95 {sv['placebo']['q95']}, real {sv['placebo']['real']}, ok {sv['placebo']['ok']}; specification curve share positive {f4(sv['spec_curve']['share_positive'], 2)}, ok {sv['spec_curve']['ok']}.\n")
    # B9.3
    w('## B9.3 forward_data_plan-H2: implied volatility at the decision hour (F-VOL)\n')
    r = R['B9.3-1']
    w('**(1) DVOL at the decision hour vs the C11 V1 day-before DVOL (seen; HLN DM t >= 3.8).** QLIKE of next-day RV5 (har5_cal + log iv + availability dummy, both models):\n')
    _cells_table(w, 'DVOL window', r['q'])
    w('\nInterval score of the 1-day 80% band (C11 FHS; D-B9-8):\n')
    _cells_table(w, 'DVOL window', r['is'])
    w(f"\nCoverage of the 1-day bands: " + '; '.join(f"{k} arm {f4(v['arm'], 3)} / C11 {f4(v['c11'], 3)}" for k, v in r['coverage'].items()) + f". Bar-text reading (IS t not required): met {r['reading_bar_text']['met']}. "
      f"Against har5_cal_bc (descriptive): " + '; '.join(f"{k} arm {f4(v['arm'].get('gain'))} (DM {f4(v['arm'].get('dm'), 2)}), C11 benchmark {f4(v['c11_bench'].get('gain'))} (DM {f4(v['c11_bench'].get('dm'), 2)})" for k, v in r['vs_har5_cal_bc'].items()) +
      f". DVOL rows in the fits behind the first scored forecasts: {r['dvol_rows_at_first_scored_refits']}; reading on fits with >= 180 DVOL rows (never decides): " + '; '.join(f"{k} gain {f4(v.get('gain'))} (DM {f4(v.get('dm'), 2)}, n {v.get('n')})" for k, v in r['sens_fits_ge_180_dvol_rows'].items()) +
      f". S3 ({r['s3_label']}): QLIKE gain {f4(r['q_s3'].get('gain'))} (DM {f4(r['q_s3'].get('dm'), 2)}), IS gain {f4(r['is_s3'].get('gain'))}. Own-factor reading: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.\n')
    r = R['B9.3-2']
    w('**(2) BVOL as a HAR input (descriptive-shadow a priori; scored from 2024-06-01; har5_cal + log iv_bvol + availability dummy vs har5_cal + the same dummy, D-B9-15).**\n')
    _cells_table(w, 'cell', r['cells'])
    w('\nAgainst har5_cal_bc as written (never decides, D-B9-15): ' + ', '.join(f"{k} gain {f4(v.get('gain'))} (DM {f4(v.get('dm'), 2)})" for k, v in r['literal_vs_har5_cal_bc'].items()) +
      '; the availability dummy alone vs har5_cal_bc: ' + ', '.join(f"{k} gain {f4(v.get('gain'))} (DM {f4(v.get('dm'), 2)})" for k, v in r['dummy_only_vs_har5_cal_bc'].items()) + '.')
    w(f"\nBVOL rows in the fit behind the first scored forecast: h1 {r.get('bvol_rows_in_fit_at_2024-06-01_h1')}, h7 {r.get('bvol_rows_in_fit_at_2024-06-01_h7')}. S3 ({r['s3_label']}): h1 gain {f4(r['s3_h1'].get('gain'))}, h7 gain {f4(r['s3_h7'].get('gain'))}. Own-factor reading: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.\n')
    r = R['B9.3-3']
    w(f"**(3) Equal-weight log average of HAR sigma and VRP-adjusted DVOL, 7-day band (deciding) on non-overlapping 7-day origins** (first 7-day band {r['first_band'].get('7')}; VRP ratio median {f4(r['vrp_ratio']['median'], 3)}, 10-90% {f4(r['vrp_ratio']['q10'], 3)}..{f4(r['vrp_ratio']['q90'], 3)}). Loss = CRPS or IS80 of the 7-day log return; benchmark HAR-FHS, DVOL-FHS (decision hour) and, beside, DVOL-FHS with C11's day-before DVOL:\n")
    _cells_table(w, 'cell', r['cells'])
    w('\n30-day band (reported, never decides; non-overlapping 30-day origins):\n')
    _cells_table(w, 'cell', r['cells_30d'])
    w('\nCoverage of the 80% bands per year (non-overlapping origins; S1, S2 and S3): ' + '; '.join(f"{h} days: " + ', '.join(f"{yy} n {v['n']} har {f4(v['har'], 2)} dvol {f4(v['dvol'], 2)} comb {f4(v['comb'], 2)}" for yy, v in r['coverage_by_year'][h].items()) for h in r['coverage_by_year']) + '.')
    w(f"S3 ({r['s3_label']}): " + ', '.join(f"{k.replace('S3_', '')} gain {f4(v.get('gain'))}" for k, v in r['s3'].items()) + '.\n')
    for a in ('B9.3-1', 'B9.3-2', 'B9.3-3'):
        sv = R[a].get('survivor')
        if sv: w(f"Survivor checks for {a}: placebo q95 {sv['placebo']['q95']}, real {sv['placebo']['real']}, ok {sv['placebo']['ok']}; specification curve share positive {f4(sv['spec_curve']['share_positive'], 2)}, ok {sv['spec_curve']['ok']}.\n")
    w('## Deviations and interpretations (2.14)\n')
    for k, title, txt in DEVIATIONS: w(f'- **{k} {title}.** {txt}')
    w('')
    w('## Trial records (2.9)\n')
    keys = d['keys']; rows = []
    try:
        for ln in open(os.path.join(lib.OUT, 'trials.jsonl')):
            x = json.loads(ln)
            if x.get('key', '').split('|rerun')[0] in set(keys.values()) or (x.get('kind') == 'vault_open' and x.get('name', '').endswith(' B9')): rows.append(x)
    except Exception: pass
    if not d['real']: rows = []
    w('| time (UTC) | kind | family | name | status | sr | n | key (first 16) | note |'); w('|---|---|---|---|---|---|---|---|---|')
    for x in rows: w(f"| {x.get('t')} | {x.get('kind')} | {x.get('family')} | {x.get('name', '')[:60]} | {x.get('status')} | {x.get('sr', '')} | {x.get('n', '')} | {x.get('key', '')[:16]} | {x.get('note', '')[:120]} |")
    w("\nEvery arm was registered before the run (status registered) and updated after it (ran, then passed or failed, with sr = its decision t (the smallest DM t over its required cells) and n = scored origins); B9.1-s2, gated by stage 1, got an archived line with the reason (as B8.2-guard). C11's 3 horizon trials (B9.3 arm 1 seen) are batch L's earlier-trial lines (earlier|C11|0..2) and were not registered again.\n")
    w('## Files\n')
    w('- research_V0.11/b9_addons.py (all of B9, the report writer included; imports b8_addons.py unchanged)\n- out/B9/B9.json (every number), out/B9/RESULTS_B9.md, out/B9/run_log.txt, out/B9/B9_daily_forecasts_h1.csv.gz (har5_cal_bc and the 1-day add-on models), out/B9/B9_1_logistic_probs.csv.gz (mag_1d, the B9.1 benchmark and arm probabilities), out/B9/B9_3_3_band_losses_h7.csv.gz (7-day CRPS and IS80 per origin and source)')
    open(os.path.join(outdir, 'RESULTS_B9.md'), 'w').write('\n'.join(L) + '\n')
    return os.path.join(outdir, 'RESULTS_B9.md')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['fetch', 'dev', 'real', 'report'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--force', default='')
    ap.add_argument('--fast', action='store_true')
    a = ap.parse_args()
    if a.mode == 'fetch':
        LOGF = os.path.join(lib.SCRATCH, 'rB9_fetch_log.txt'); fetch()
    elif a.mode == 'dev':
        if a.fast: PL_SHIFT, NB = 6, 200
        with lib.temp_register():
            run(real=False, seed=a.seed, force=[x for x in a.force.split(',') if x], outdir=os.path.join(lib.SCRATCH, f'rB9_dev_s{a.seed}'))
    elif a.mode == 'report':
        print(report())
    else:
        run(real=True)
