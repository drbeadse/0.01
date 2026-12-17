"""research_V0.11 batch B8 (PREREG.md section 11): HAR add-ons from data on disk.

Entries and counted arms (16): B8.1 onchain_valuation-H13V (F-VOL: txtfr, exflow, adract, hash, fee), B8.2 seasonality_calendar-H4 (F-VOL:
cpi, fomc, fomc_next; F-SLEEVE: guard), B8.3 seasonality_calendar-H16V (F-VOL: holiday, dst), B8.4 books_crypto-H13V (F-VOL: premium,
discount, intraday-1h, intraday-6h; F-CRASH: tail). Seeds 20261216 + 81..84 (lib.seed_of). One worker process (the cap is 2).

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic minutes, a stationary bootstrap of whole days of
demeaned 1-minute returns, with a throw-away register; one run on real data, results written once). Choices that PREREG leaves open are
listed here and again in RESULTS_B8.md as D-B8-* (2.14).

DATA. Bitstamp minutes (lib.minutes, frame=False, 2014-01-01..; deduplicated); RV5 per UTC day by lib.rv5_daily's construction (5-minute
  grid of minute closes, empty bins carried forward, the first return of a day from the previous day's last 5-minute close), asserted equal
  to lib.rv5_daily on real data; hourly RV = the same grid's squared 5-minute returns summed per UTC hour (so the 24 hours of a day sum to
  that day's RV5, asserted). Binance BTCUSDT minutes from alt_day (2017-08-17..2026-11-30). Coin Metrics through lib.cm(lag_days=1).
  CPI and FOMC dates from app/macro.py in batch L's snapshot (scheduled dates only). The engine daily close (lib.daily_close('engine')).
  The HAR reference is recomputed here with lib._walk_lstsq's arithmetic (walk() below) and asserted equal to lib.har_benchmark(h, 'rv5',
  True) on real data (h = 1, 7).
SHARED DESIGN (PREREG section 11). Each add-on enters on its own as one more regressor of the har5_cal spec (magnitude.features(cal=True) on
  the RV5 volatility; least squares on the log of the h-day volatility; refit every 90 rows from 730 rows, rows from 2016-01-01, fit on rows
  [0, i - h): label closure as magnitude.walk) with the same walk-forward Duan correction as the reference: the add-on model's variance
  forecast is exp(2 y-hat) x the reference's factor of the same refit (the mean of exp(2 e) over the reference fit's rows), so a gain is
  never the bias correction (D-B8-3: with each model's own factor, synthetic null add-ons won or lost by their factor alone, DM t up to
  10; the own-factor reading is printed beside and never decides). QLIKE on the RV5 variance; relative gain = 1 - QLIKE(arm) / QLIKE(har5_cal_bc) on the common
  scored origins; DM-HLN one-sided (arm better) on d = QLIKE(ref) - QLIKE(arm), HAC lag max(h - 1, 5) (5 at 1 day, 6 at 7 days); an origin t
  is scored in [a, b] iff a <= t <= b - h (2.3 rule 1). Rows where an add-on is not finite are left out of that arm's fits and get no
  forecast (only Coin Metrics after 2026-05-23, outside every pass window).
B8.1. Add-ons (Coin Metrics, lag 1 day; computed on the lagged daily frame): txtfr = log TxTfrCnt - its value 30 days earlier (seen arm:
  DM t >= 3.8 in every sub-sample); exflow = 7-day sum of (FlowInExNtv - FlowOutExNtv) / SplyCur (percent); adract = log AdrActCnt minus
  the mean of log AdrActCnt over the last 90 days (window ending on the same day); hash = 30-day change of log HashRate; fee = (7-day mean -
  90-day mean) / 90-day SD of FeeTotNtv x PriceUSD. Pass per arm: Holm over the 5 add-ons of the one-sided 1-day DM p < 0.05 in each of
  A = 2016-01-01..2022-09-30, B = 2022-10-01..2025-12-08, C = 2021-03-01..2025-12-08 (forecasts start about 2018-01-01); family p < 0.05
  (below); S3 (2025-12-09..2026-05-23, the Coin Metrics part) gain of the same sign. 7-day QLIKE is reported (no gain expected).
B8.2. Dummies of the target day (known in advance, as the spec's weekend and Monday terms): cpi = the target day is a CPI release day,
  fomc = an FOMC decision day, fomc_next = the day after one (the UTC date; CPI 12:30/13:30 and FOMC 18:00/19:00 UTC fall on the New York
  date). Scheduled dates only (macro.FOMC_UNSCHEDULED, the two 2020 emergency meetings, were not known the day before). h = 1 only (the
  entry's DM lag 5). Pass per dummy: one-sided DM p < 0.05/3 and gain > 0 in S1 (2018-01-01..2021-12-31) and in S2 (2022-01-01..2025-12-08)
  (the stricter reading of "p < 0.05/3 with the same sign in S1 and S2", as the power table's world); family; S3 same sign. The guard
  (F-SLEEVE) runs only if a dummy passes: replay of the range-harvest sleeve (lib_engine.harvest_sleeve on the engine's 5-minute bars,
  1,000 USD budget, 0% fee: the setting of batch L's benchmark-only run) with and without a gate that blocks new lots on every bar labelled
  in (event - 2 h, event + 4 h] around the scheduled CPI (08:30 New York) and FOMC (14:00 New York) times; take-profit sells always run.
  Guard pass in S1 (2018-01-01..2021-12-31) and S2: CVaR 5% of daily sleeve returns higher (less negative) with one-sided paired
  stationary-bootstrap p < 0.05 and t >= 3.8; MaxDD smaller (point, descriptive); P&L non-inferiority: one-sided 95% lower bound (fixed-b)
  of the mean daily return difference >= -10% of |the ungated mean| (D-L10); F-SLEEVE gate: SPA p < 0.10 on its d_t and family Holm
  (Bonferroni over the 16 planned arms = met; own p >= 0.05 = not met; else pending); DSR >= 0.95 (N 27); S3 dCVaR of the same sign.
B8.3. holiday = the target day is an NYSE weekday closure: holidays generated by rule (New Year's Day, MLK, Presidents', Good Friday,
  Memorial, Juneteenth from 2022, Independence, Labor, Thanksgiving, Christmas; Saturday -> Friday and Sunday -> Monday, except New Year's
  on a Saturday) plus the two published unscheduled closures (2018-12-05, 2025-01-09; announced days ahead), checked against NYSE's
  published lists 2016-2026 as recalled (nyse.com is not an allowed host). Pass: relative gain in the post sample (2021-11-01..2025-12-08)
  above the 95th percentile of 1,000 pseudo-holiday sets (each real closure replaced by a random date of the same month and weekday that is
  not a closure), one-sided DM p < 0.05/2 post, gain > 0 before (2018-01-01..2021-10-31); family; S3 same sign.
  dst: hourly RV model. Reference (and B8.4's intraday reference) = intraday HAR-RV: log hourly volatility of the next h hours on the log
  volatility of the last 1, 6, 24 and 168 hours (means of hourly RV), 23 hour-of-day dummies of the target's first hour in UTC and a weekend
  dummy (target hour on Saturday or Sunday UTC); hourly RV floored at 1e-8 (as regressor and target); least squares refit at 00:00 UTC every
  90 days from 2018-01-01 on every hourly row from 2016-01-01 whose target closed by the refit time; the reference's Duan factor on both
  models (D-B8-3). The arm uses the
  hour-of-day of the target hour in New York time (DST-aware) instead of UTC. Effect = relative hourly QLIKE gain; the DM test runs on the
  daily means of the hourly loss differential (HAC lag 5; L.11's daily-equivalent sample). Pass: post-sample gain above the 95th percentile
  of 1,000 DST-like calendars (per year, the real switch dates shifted by the same random offset of +-4..26 weeks), DM p < 0.05/2 post, gain
  > 0 before; family; S3 same sign.
B8.4. USDT price (D-B8-1): p = Bitstamp BTCUSD close / Binance BTCUSDT close on minutes where both traded (Bitstamp flag 0, Binance volume
  > 0); the daily median (>= 60 such minutes, else missing; carried forward at most 7 days); premium = max(p - 1, 0), discount = max(1 - p, 0)
  in percent; 0 before 2017-08-17 and after a gap (2.7: an input that does not exist on a day is 0). Daily arms (premium, discount) at 1 and
  7 days in P1 = 2017-08-17..2019-12-31 (forecasts from 2018-01-01), P2 = 2020-01-01..2022-12-31, P3 = 2023-01-01..2025-12-08: a sub-period
  counts if at both horizons the gain is >= 2% and the Holm-adjusted p over the 2 signed terms is < 0.05 (the stricter reading: every
  horizon named, D-B7-8); pass needs >= 2 counting sub-periods, family, S3 (2025-12-09..2026-11-30) of the same sign at both horizons; the
  1-day-only reading is printed beside. Intraday arms: hourly basis = the median of log p over the hour's matched minutes (>= 10, else
  carried forward at most 6 hours); the 1-hour (6-hour) change, in bp, is one more regressor of the intraday reference for the next 1-hour
  (6-hour) RV. Pass: Holm over the 2 horizons of the one-sided daily-mean DM p < 0.05 in each half H1 = 2017-08-17..2021-12-31 and H2 =
  2022-01-01..2025-12-08 (the stricter reading, as the power world; the pooled p is printed) and gain > 0 in both; the effect not explained
  by the placebo around 2024-01-11: the pooled 2018-2025 gain above the 95th percentile of 200 placebos in which the basis change is shifted
  circularly by a random 30-365 days separately before and after 2024-01-11 (keeping each era's distribution, destroying the timing);
  family; S3 same sign. Tail: discount > 1% on day t (raw daily median p < 0.99); event = engine close 7 days later / engine close of t <
  0.85; origins 2017-08-17..2025-12-01; ratio = events / expected, expected = the sum over condition days of the expanding label-closed
  base rate of the event over origins from 2014-01-01 (2.5); 30-day date clusters; 95% cluster-bootstrap CI (5,000) excluding 1; >= 5
  events; with < 20 events the exact Poisson 95% lower bound of the count above the expected count; ratio >= 2; p = the bootstrap share of
  ratios <= 1; F-CRASH Holm over the 15 ratio/slope members (B1/B2 at their recorded p, out/B2/B2_fix1.json); S3 kill (ratio > 1) or "not
  applicable". The window-rate ratio, the literal-formula event (BTCUSDT / BTCUSD < 0.99) and the borderline set are printed beside.
FAMILY TESTS. D6.2 made Holm primary (StepM is the cross-check). An arm's family p = the largest one-sided p over the cells its pass needs
  (windows, horizons; for 2 of 3 sub-periods the second smallest). F-VOL spans B7, B8 and B9 (not run): "met" if the Bonferroni bound over
  the 33 planned arms is < 0.05 in every required cell; "not met" if Holm over the F-VOL arms run so far (B7.1's 10 passable arms at the
  larger of their S1 / S2 family p, out/B7/B7.json, and B8's 14) is >= 0.05; else "pending B9". StepM (5,000 draws) over B8's 14 F-VOL
  arms on the F-VOL windows (daily loss differentials; hourly arms as daily means) is printed. No PBO bar: batch L lists B7.1 as F-VOL's
  only horse race; the PBO across B8.1's 5 add-ons is printed for reference. DSR printed (no bar: a pass creates only weight-0 sources).
SURVIVOR CHECKS (2.11, kill-only; for arms whose own rule is met in S1 and S2): (a) placebo: B8.1 and B8.4 daily: the add-on shifted
  circularly by a random 30-365 days (200 draws); B8.2: 1,000 pseudo-event sets (same month and weekday); the pooled 2018-01-01..2025-12-08
  gain (every required horizon) must exceed the placebo's 95th percentile (B8.3 and B8.4 intraday carry their own placebo in the rule);
  (d) specification curve: start years 2014 / 2016 / 2018 x lookbacks x0.5 / x1 / x1.5 where the add-on has one; >= 70% of the
  specifications with a positive pooled gain (every required horizon).
S3. Computed for every arm (descriptive; the kill applies to candidates), so one vault_open trial is counted; every S3 number is printed
  with the D6.3 contamination discount (an S3 t below 2.59 is consistent with selection noise).
"""
import os, sys, json, time, math, hashlib, argparse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS

T = lib.T
OUTD = os.path.join(lib.OUT, 'B8')
NY = ZoneInfo('America/New_York')
REFIT, MINTRAIN = 90, 730
SEEDS = {'B8.1': lib.seed_of(81), 'B8.2': lib.seed_of(82), 'B8.3': lib.seed_of(83), 'B8.4': lib.seed_of(84)}
NB = 5000                       # bootstrap draws (2.8)
PL_DATES, PL_SHIFT = 1000, 200  # placebo draws: pseudo-dates (1,000, 2.11 a and the entries) and signal shifts (200, 2.11 a)
FL_H = 1e-8                     # hourly RV floor
FVOL_PLANNED, FSLEEVE_PLANNED = 33, 16
H0_DAY = pd.Timestamp('1970-01-01', tz='UTC')

S1F = (T('2018-01-01'), T('2021-12-31')); S2F = (T('2022-01-01'), T('2025-12-08')); S3F = (T('2025-12-09'), T('2026-12-08'))
POOL = (T('2018-01-01'), T('2025-12-08'))
W81 = dict(A=(T('2016-01-01'), T('2022-09-30')), B=(T('2022-10-01'), T('2025-12-08')), C=(T('2021-03-01'), T('2025-12-08')))
S3_CM = (T('2025-12-09'), T('2026-05-23'))
W83 = dict(post=(T('2021-11-01'), T('2025-12-08')), pre=(T('2018-01-01'), T('2021-10-31')))
W84 = dict(P1=(T('2017-08-17'), T('2019-12-31')), P2=(T('2020-01-01'), T('2022-12-31')), P3=(T('2023-01-01'), T('2025-12-08')))
W84H = dict(H1=(T('2017-08-17'), T('2021-12-31')), H2=(T('2022-01-01'), T('2025-12-08')))
S3_BN = (T('2025-12-09'), T('2026-11-30'))
TAILW = (T('2017-08-17'), T('2025-12-08'))
ETF = T('2024-01-11')
BIN0 = T('2017-08-17')

ARMS = ([(f'B8.1-{a}', 'B8.1', 'onchain_valuation-H13V', 'F-VOL') for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee')]
        + [(f'B8.2-{a}', 'B8.2', 'seasonality_calendar-H4', 'F-VOL') for a in ('cpi', 'fomc', 'fomc_next')]
        + [('B8.2-guard', 'B8.2', 'seasonality_calendar-H4', 'F-SLEEVE')]
        + [(f'B8.3-{a}', 'B8.3', 'seasonality_calendar-H16V', 'F-VOL') for a in ('holiday', 'dst')]
        + [(f'B8.4-{a}', 'B8.4', 'books_crypto-H13V', 'F-VOL') for a in ('premium', 'discount', 'intraday-1h', 'intraday-6h')]
        + [('B8.4-tail', 'B8.4', 'books_crypto-H13V', 'F-CRASH')])
FVOL_ARMS = [a for a, _, _, f in ARMS if f == 'F-VOL']
DAILY_H1 = ['B8.1-txtfr', 'B8.1-exflow', 'B8.1-adract', 'B8.1-hash', 'B8.1-fee', 'B8.2-cpi', 'B8.2-fomc', 'B8.2-fomc_next', 'B8.3-holiday', 'B8.4-premium', 'B8.4-discount']
HOURLY = ['B8.3-dst', 'B8.4-intraday-1h', 'B8.4-intraday-6h']
B71_PASSABLE = ['b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i', 'j2']
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

# ===================================================================================================================== trials
def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b8_addons.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'macro', 'histstore', 'trials')]
    return fs

def wtxt(w): return [str(w[0].date()), str(w[1].date())]

def arm_config(arm):
    e = arm.split('-')[0]
    wins = dict(S1F=wtxt(S1F), S2F=wtxt(S2F), S3F=wtxt(S3F), W81={k: wtxt(v) for k, v in W81.items()}, S3_CM=wtxt(S3_CM), W83={k: wtxt(v) for k, v in W83.items()},
                W84={k: wtxt(v) for k, v in W84.items()}, W84H={k: wtxt(v) for k, v in W84H.items()}, S3_BN=wtxt(S3_BN), TAILW=wtxt(TAILW))
    return dict(batch='B8', arm=arm, entry=e, seed=SEEDS[e], windows=wins, spec=arm.split('-', 1)[1], prereg=lib.check_prereg())

def register_all(REG, kind='test', note=None):
    K = {}
    for arm, entry, hyp, fam in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B8 (HAR add-ons from data on disk)', arm_config(arm), ('2014-01-01', '2026-12-09'), code_files(), kind=kind, note=note)
    K['infra'] = REG.register('infrastructure', 'batch B8: shared inputs, the har5_cal_bc reference and the intraday reference (not a hypothesis test)',
                              dict(batch='B8', stage='infrastructure', prereg=lib.check_prereg()), ('2014-01-01', '2026-12-09'), code_files(), kind='research')
    return K

def power_labels():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv'))
    p = p[p.kind == 'arm'].set_index('arm')
    return {a: dict(label=str(p.loc[a, 'label']), power=float(p.loc[a, 'power_at_delta'])) for a, _, _, _ in ARMS if a in p.index}

# ===================================================================================================================== data
def minute_arrays(day0='2014-01-01', day1=None):
    """Bitstamp minutes as arrays (em, o, h, l, c, flag), sorted, duplicates dropped (the last kept) (as b7_forecasts.minute_arrays)"""
    M = lib.minutes(day0, day1, frame=False)
    em = M['em'].astype(np.int64); o = np.argsort(em, kind='stable'); em = em[o]
    keep = np.r_[em[1:] != em[:-1], True]
    A = dict(em=em[keep])
    for k in ('o', 'h', 'l', 'c'): A[k] = M[k].astype(np.float64)[o][keep]
    A['flag'] = M['flag'].astype(np.int8)[o][keep]
    return A

def binance_arrays(day0='2017-08-17', day1=None):
    B_ = lib.store().alt('binance', lib._day(day0), lib._day(day1))
    em = B_['em'].astype(np.int64); o = np.argsort(em, kind='stable'); em = em[o]; keep = np.r_[em[1:] != em[:-1], True]
    return dict(em=em[keep], c=np.asarray(B_['c'], np.float64)[o][keep], v=np.asarray(B_['vs'], np.float64)[o][keep] / 1e8)

def synthetic_minutes(A, seed, mean_block=10.):
    """development only (2.13): a stationary bootstrap of whole UTC days of demeaned 1-minute log returns (as b7_forecasts)"""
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
    return dict(em=em2.astype(np.int64), o=c2, h=h2, l=l2, c=c2, flag=A['flag'][sel])

def synthetic_binance(A, seed):
    """development only: Binance closes = synthetic Bitstamp closes / (an AR(1) daily USDT price with a few 1-2% excursions x minute noise)"""
    rng = np.random.default_rng(seed + 1); m = A['em'] >= int(BIN0.value // 60_000_000_000)
    em = A['em'][m]; c = A['c'][m]; day = em // 1440; ud, inv = np.unique(day, return_inverse=True)
    x = np.zeros(len(ud))
    for i in range(1, len(ud)): x[i] = .97 * x[i - 1] + .0006 * rng.standard_normal()
    for j in rng.choice(len(ud), 12, replace=False): x[j:j + 5] += rng.choice([-.015, .015])
    pu = 1 + x[inv] + .0003 * rng.standard_normal(len(em))
    v = np.where(rng.random(len(em)) < .01, 0., 1.)
    return dict(em=em, c=c / pu, v=v)

def grid5(A):
    """lib.rv5_daily's 5-minute grid: (bin index, carried-forward close, 5-minute log return)"""
    em, c = A['em'], A['c']
    k = em // 5; st = np.r_[0, np.flatnonzero(k[1:] != k[:-1]) + 1]; kb = k[st]; last = np.r_[st[1:] - 1, len(k) - 1]
    full = np.arange(kb[0], kb[-1] + 1); cf = np.full(len(full), np.nan); cf[kb - kb[0]] = c[last]; cf = pd.Series(cf).ffill().values
    r = np.r_[np.nan, np.diff(np.log(cf))]
    return full, cf, r

def daily_rv5(full, cf, r):
    day = full * 5 // 1440
    g = pd.DataFrame(dict(day=day, r2=r ** 2, c=cf)).groupby('day').agg(rv5=('r2', lambda v: np.nansum(v)), c=('c', 'last')).iloc[1:]
    g.index = pd.to_datetime(g.index.values * 86400, unit='s', utc=True)
    return g

def hourly_rv(full, r):
    hour = full * 5 // 60
    g = pd.DataFrame(dict(hour=hour, r2=r ** 2)).groupby('hour').r2.agg(lambda v: np.nansum(v)).iloc[1:]
    return pd.Series(g.values, index=g.index.values.astype(np.int64), name='rvh')      # index: hours since the epoch (hour start)

def engine_close_arrays(A):
    em, c = A['em'], A['c']; b = (em + 4) // 5 * 5; d = (b * 60 - 1) // 86400
    last = np.r_[d[1:] != d[:-1], True]
    return pd.Series(c[last], index=pd.to_datetime(d[last] * 86400, unit='s', utc=True), name='close')

def usdt_basis(A, B):
    """USDT price in USD per matched minute (Bitstamp traded, Binance volume > 0): daily median (>= 60 minutes) and hourly median of log p
    (>= 10 minutes)"""
    ma = A['flag'] == 0; mb = B['v'] > 0
    ea, ia, ib = np.intersect1d(A['em'][ma], B['em'][mb], assume_unique=True, return_indices=True)
    p = A['c'][ma][ia] / B['c'][mb][ib]
    day = ea // 1440; hour = ea // 60
    dd = pd.DataFrame(dict(day=day, p=p)).groupby('day').p.agg(['median', 'count'])
    pdm = dd['median'].where(dd['count'] >= 60)
    pdm.index = pd.to_datetime(pdm.index.values * 86400, unit='s', utc=True)
    hh = pd.DataFrame(dict(hour=hour, lp=np.log(p))).groupby('hour').lp.agg(['median', 'count'])
    lph = hh['median'].where(hh['count'] >= 10)
    return pdm, lph, dict(matched_minutes=int(len(ea)), days_with_median=int(pdm.notna().sum()), hours_with_median=int(lph.notna().sum()),
                          first=str(pd.to_datetime(int(ea[0]) * 60, unit='s', utc=True)) if len(ea) else None,
                          last=str(pd.to_datetime(int(ea[-1]) * 60, unit='s', utc=True)) if len(ea) else None)

def cm_addons(look=1.):
    """the 5 B8.1 add-ons on lib.cm(lag_days=1) (value of day D-1 at row D); look scales every lookback (spec curve)"""
    c = lib.cm(lag_days=1)
    L = lambda n: max(2, int(round(n * look)))
    f = pd.DataFrame(index=c.index)
    f['txtfr'] = np.log(c.TxTfrCnt) - np.log(c.TxTfrCnt.shift(L(30)))
    f['exflow'] = (c.FlowInExNtv - c.FlowOutExNtv).rolling(L(7)).sum() / c.SplyCur * 100
    la = np.log(c.AdrActCnt); f['adract'] = la - la.rolling(L(90)).mean()
    f['hash'] = np.log(c.HashRate) - np.log(c.HashRate.shift(L(30)))
    F = c.FeeTotNtv * c.PriceUSD; f['fee'] = (F.rolling(L(7)).mean() - F.rolling(L(90)).mean()) / F.rolling(L(90)).std()
    return f.replace([np.inf, -np.inf], np.nan)

def nyse_closures_by_rule(y0=2014, y1=2027):
    """NYSE full-day holidays by rule (weekdays)"""
    def nth(y, m, wd, n):
        d = pd.Timestamp(year=y, month=m, day=1); d += pd.Timedelta(days=(wd - d.weekday()) % 7); return d + pd.Timedelta(weeks=n - 1)
    def last(y, m, wd):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.weekday() != wd: d -= pd.Timedelta(days=1)
        return d
    def easter(y):
        a = y % 19; b, c = divmod(y, 100); d, e = divmod(b, 4); f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
        i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; mo, da = divmod(h + l - 7 * m + 114, 31)
        return pd.Timestamp(year=y, month=mo, day=da + 1)
    def obs(d, newyear=False):
        if d.weekday() == 5: return None if newyear else d - pd.Timedelta(days=1)
        if d.weekday() == 6: return d + pd.Timedelta(days=1)
        return d
    out = set()
    for y in range(y0, y1 + 1):
        for d in (obs(pd.Timestamp(year=y, month=1, day=1), True), nth(y, 1, 0, 3), nth(y, 2, 0, 3), easter(y) - pd.Timedelta(days=2), last(y, 5, 0),
                  obs(pd.Timestamp(year=y, month=6, day=19)) if y >= 2022 else None, obs(pd.Timestamp(year=y, month=7, day=4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4),
                  obs(pd.Timestamp(year=y, month=12, day=25))):
            if d is not None: out.add(d.strftime('%Y-%m-%d'))
    return sorted(out)

NYSE_SPECIAL = ['2018-12-05', '2025-01-09']            # national days of mourning (announced days ahead)
NYSE_PUBLISHED_RECALLED = '''2016-01-01 2016-01-18 2016-02-15 2016-03-25 2016-05-30 2016-07-04 2016-09-05 2016-11-24 2016-12-26
2017-01-02 2017-01-16 2017-02-20 2017-04-14 2017-05-29 2017-07-04 2017-09-04 2017-11-23 2017-12-25
2018-01-01 2018-01-15 2018-02-19 2018-03-30 2018-05-28 2018-07-04 2018-09-03 2018-11-22 2018-12-05 2018-12-25
2019-01-01 2019-01-21 2019-02-18 2019-04-19 2019-05-27 2019-07-04 2019-09-02 2019-11-28 2019-12-25
2020-01-01 2020-01-20 2020-02-17 2020-04-10 2020-05-25 2020-07-03 2020-09-07 2020-11-26 2020-12-25
2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-12-24
2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-12-26
2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25
2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25'''.split()

def nyse_closures():
    rule = nyse_closures_by_rule()
    full = sorted(set(rule) | set(NYSE_SPECIAL))
    span = [d for d in full if '2016-01-01' <= d <= '2026-12-31']
    pub = sorted(NYSE_PUBLISHED_RECALLED)
    chk = dict(rule_plus_special_2016_2026=len(span), published_recalled=len(pub), only_rule=sorted(set(span) - set(pub)), only_published=sorted(set(pub) - set(span)),
               match=sorted(set(span)) == pub)
    return full, chk

def macro_dates():
    MAC = lib.snap('macro')
    return sorted(MAC.CPI), sorted(MAC.FOMC)

def dst_periods(y0=2014, y1=2027):
    """US DST periods in UTC: (start, end) = (2nd Sunday of March 07:00 UTC, 1st Sunday of November 06:00 UTC)"""
    out = []
    for y in range(y0, y1 + 1):
        d = pd.Timestamp(year=y, month=3, day=1); d += pd.Timedelta(days=(6 - d.weekday()) % 7) + pd.Timedelta(weeks=1)
        e = pd.Timestamp(year=y, month=11, day=1); e += pd.Timedelta(days=(6 - e.weekday()) % 7)
        out.append((pd.Timestamp(d.strftime('%Y-%m-%d') + ' 07:00', tz='UTC'), pd.Timestamp(e.strftime('%Y-%m-%d') + ' 06:00', tz='UTC')))
    return out

class Data: pass

def build_data(real=True, seed=0):
    D = Data(); D.real = real
    A = minute_arrays('2014-01-01')
    if real:
        B = binance_arrays('2017-08-17')
    else:
        A = synthetic_minutes(A, seed); B = synthetic_binance(A, seed)
    full, cf, r = grid5(A)
    G = daily_rv5(full, cf, r); D.G = G[G.index <= lib.LAST_FULL]
    RH = hourly_rv(full, r); RH = RH[RH.index < int((lib.LAST_FULL + pd.Timedelta(days=1)).value // 3_600_000_000_000)]
    D.RH = RH
    # the 24 hours of a day sum to its RV5 (same grid)
    hd = pd.Series(RH.values, index=RH.index // 24).groupby(level=0).sum()
    gd = pd.Series(D.G.rv5.values, index=(D.G.index.as_unit('ns').asi8 // 86_400_000_000_000))
    j = gd.index.intersection(hd.index); j = j[1:]
    D.checks = dict(hourly_sum_vs_rv5_max_rel=float(np.nanmax(np.abs(hd.reindex(j).values / gd.reindex(j).values - 1))), days=int(len(j)))
    D.P = engine_close_arrays(A); D.P = D.P[D.P.index <= lib.LAST_FULL]
    if real:
        R = lib.rv5_daily(); jj = D.G.index.intersection(R.index)
        dmax = float(np.nanmax(np.abs(D.G.rv5.reindex(jj).values / R.rv5.reindex(jj).values - 1)))
        if dmax > 1e-10: raise RuntimeError(f'RV5 here differs from lib.rv5_daily: {dmax}')
        pe = lib.daily_close('engine'); jp = D.P.index.intersection(pe.index)
        if float(np.max(np.abs(D.P.reindex(jp).values / pe.reindex(jp).values - 1))) > 1e-12: raise RuntimeError('engine close differs from lib.daily_close')
        D.checks.update(rv5_vs_lib_max_rel=dmax, rv5_days=int(len(jj)), engine_close_days=int(len(jp)))
    if D.checks['hourly_sum_vs_rv5_max_rel'] > 1e-9: raise RuntimeError(f"hourly RV does not sum to RV5: {D.checks['hourly_sum_vs_rv5_max_rel']}")
    D.pdm, D.lph, D.basis_info = usdt_basis(A, B)
    D.bin_end = pd.to_datetime(int(B['em'][-1]) * 60, unit='s', utc=True)
    D.cm = cm_addons(); D.cm_end = lib.cm(lag_days=0).TxTfrCnt.dropna().index.max()
    D.cpi, D.fomc = macro_dates()
    D.hol, D.hol_check = nyse_closures()
    del A, B
    return D

# ===================================================================================================================== daily walk (lib._walk_lstsq's arithmetic)
def walk(Xv, yv, h, smear=True, refit=REFIT, min_train=MINTRAIN):
    """fit on rows [0, i - h), refit every 90 rows from row 730 (lib._walk_lstsq); rows with a non-finite regressor are left out of the
    fit and get no forecast. Returns the log-vol forecast and the smearing factor."""
    N = len(Xv); pred = np.full(N, np.nan); fac = np.full(N, np.nan); i = min_train
    while i < N:
        n = i - h; A_ = np.c_[np.ones(n), Xv[:n]]; kl = np.isfinite(yv[:n]) & np.all(np.isfinite(A_), 1)
        wl = np.linalg.lstsq(A_[kl], yv[:n][kl], rcond=None)[0]; e = yv[:n][kl] - A_[kl] @ wl
        te = slice(i, min(i + refit, N)); B_ = np.c_[np.ones(te.stop - te.start), Xv[te]]
        pred[te] = B_ @ wl; fac[te] = float(np.mean(np.exp(2 * e))) if smear else 1.
        i += refit
    return pred, fac

def daily_frames(G, start='2016-01-01'):
    MG = lib.snap('magnitude')
    Dd = pd.DataFrame(dict(c=G.c, rv=np.sqrt(G.rv5))); Dd = Dd[(Dd.c > 0) & (Dd.rv > 0)]
    X = MG.features(Dd, True); F = {}
    for h in (1, 7):
        y, thr, now = MG.target(Dd, h)
        ok = X.notna().all(1) & thr.notna() & (X.index >= T(start))
        Xh, nowh = X[ok], now[ok]
        F[h] = dict(X=Xh.values, idx=Xh.index, ly=np.log(nowh.shift(-h)).values, rv=(nowh.shift(-h) ** 2).values)
    return F

def ref_forecast(Fh, h):
    """har5_cal_bc on the frame's rows; keeps the reference's walk-forward Duan factor in Fh['fac'] (D-B8-3)"""
    pred, fac = walk(Fh['X'], Fh['ly'], h); Fh['fac'] = fac
    return np.exp(2 * pred) * fac

def var_forecast(Fh, h, extra=None, own=False):
    """an add-on model's variance forecast: exp(2 y-hat) x the reference's Duan factor of the same refit ("the same walk-forward Duan
    correction as the reference", D-B8-3); own=True gives the add-on's own factor (reported beside, never decides)"""
    if extra is None: return ref_forecast(Fh, h)
    Xv = np.c_[Fh['X'], np.asarray(extra, float).reshape(len(Fh['X']), -1)]
    pred, fac_own = walk(Xv, Fh['ly'], h)
    if not own and 'fac' not in Fh: raise RuntimeError('reference factor missing: compute the reference first')
    return np.exp(2 * pred) * (fac_own if own else Fh['fac'])

def on_rows(s, idx, shift_days=0):
    """a daily series on the frame's rows (the value of day t, or of day t + shift_days for calendar terms of the target day)"""
    s = pd.Series(s); s.index = pd.DatetimeIndex(s.index)
    return s.reindex(idx + pd.Timedelta(days=shift_days)).values

def day_dummy(dates, idx, shift_days=1):
    ds = pd.DatetimeIndex(pd.to_datetime(sorted(set(dates)), utc=True))
    return np.isin((idx + pd.Timedelta(days=shift_days)).normalize(), ds).astype(float)

# ===================================================================================================================== hourly model
def hourly_frame(RH, start='2016-01-01'):
    """intraday HAR-RV rows: origin = the end of hour H (= start of H + 1); regressors from hours <= H; targets the next 1 / 6 hours"""
    v = np.maximum(RH.values, FL_H); hidx = RH.index.values
    full = np.arange(hidx[0], hidx[-1] + 1); vs = pd.Series(np.nan, index=full); vs.loc[hidx] = v
    vs = vs.ffill()                                             # (no gaps on the 5-minute grid; guard only)
    lv = lambda w: .5 * np.log(vs.rolling(w).mean().values)
    Fr = dict(v1=.5 * np.log(vs.values), v6=lv(6), v24=lv(24), v168=lv(168))
    t_or = full + 1                                             # origin time (hours since the epoch)
    ts = pd.to_datetime(t_or * 3600, unit='s', utc=True)        # the target's first hour
    utc_h = ts.hour.values; wk = (ts.dayofweek.values >= 5).astype(float)
    ny_h = ts.tz_convert(NY).hour.values
    tg = {}
    for h in (1, 6):
        s = vs.rolling(h).sum().shift(-h).values
        tg[h] = dict(y=.5 * np.log(s), rv=s)
    ok = (ts >= T(start)) & np.isfinite(Fr['v168'])
    out = dict(t=t_or[ok], ts=ts[ok], base=np.c_[Fr['v1'], Fr['v6'], Fr['v24'], Fr['v168'], wk][ok], utc_h=utc_h[ok], ny_h=ny_h[ok],
               tg={h: dict(y=tg[h]['y'][ok], rv=tg[h]['rv'][ok]) for h in tg})
    return out

def hour_dummies(hh):
    Z = np.zeros((len(hh), 23)); m = hh > 0; Z[np.flatnonzero(m), hh[m] - 1] = 1.; return Z

def refit_times(t_or, first=T('2018-01-01')):
    t0 = int(first.value // 3_600_000_000_000); step = 90 * 24; R = []
    t = t0
    while t <= t_or[-1]: R.append(t); t += step
    return np.array(R, np.int64)

def walk_h(Xv, yv, t_or, h, R, smear=True, fac=None, parts=False):
    """hourly walk: at each refit time R_j (00:00 UTC every 90 days) least squares (normal equations, block-cumulated) on the rows whose
    target closed by R_j (origin + h <= R_j), forecast for origins in [R_j, R_j+1); Duan factor from the fit's residuals, or `fac` (the
    reference's factor, D-B8-3) when given. parts=True returns (log-vol forecast, factor)."""
    N = len(t_or); A_ = np.c_[np.ones(N), Xv]; ok = np.all(np.isfinite(A_), 1) & np.isfinite(yv)
    Aok = np.where(ok[:, None], A_, 0.); yok = np.where(ok, yv, 0.)
    close = t_or + h; cut = np.searchsorted(close, R, side='right')
    p = A_.shape[1]; G = np.zeros((p, p)); b = np.zeros(p); prev = 0
    pred = np.full(N, np.nan); fown = np.full(N, np.nan)
    for j, Rj in enumerate(R):
        n = cut[j]
        if n > prev:
            Ab = Aok[prev:n]; G += Ab.T @ Ab; b += Ab.T @ yok[prev:n]; prev = n
        lo = np.searchsorted(t_or, Rj, side='left'); hi = np.searchsorted(t_or, R[j + 1], side='left') if j + 1 < len(R) else N
        if hi <= lo or n < p + 10: continue
        w = np.linalg.lstsq(G, b, rcond=None)[0]
        if smear and fac is None:
            kk = ok[:n]; e = yv[:n][kk] - A_[:n][kk] @ w; sm = float(np.mean(np.exp(2 * e)))
        else: sm = 1.
        pred[lo:hi] = A_[lo:hi] @ w; fown[lo:hi] = sm
    f = fown if fac is None else fac
    if parts: return pred, f
    return np.exp(2 * pred) * f

def h_design(HF, kind='utc', extra=None, hh=None):
    hrs = HF['utc_h'] if kind == 'utc' else (HF['ny_h'] if kind == 'ny' else hh)
    X = np.c_[HF['base'], hour_dummies(hrs)]
    if extra is not None: X = np.c_[X, np.asarray(extra, float)]
    return X

def pseudo_dst_hours(HF, rng):
    """New York hour-of-day under a DST-like calendar: per year the real switch dates shifted by one random offset of +-4..26 weeks"""
    offs = np.r_[-np.arange(4, 27), np.arange(4, 27)] * 7
    ind = np.zeros(len(HF['t']), bool); t = HF['t']
    for s, e in dst_periods():
        o = int(rng.choice(offs)); a = int((s + pd.Timedelta(days=o)).value // 3_600_000_000_000); b = int((e + pd.Timedelta(days=o)).value // 3_600_000_000_000)
        ind |= (t >= a) & (t < b)
    return (HF['utc_h'] - 5 + ind.astype(int)) % 24

def real_dst_hours(HF):
    ind = np.zeros(len(HF['t']), bool); t = HF['t']
    for s, e in dst_periods():
        ind |= (t >= int(s.value // 3_600_000_000_000)) & (t < int(e.value // 3_600_000_000_000))
    return (HF['utc_h'] - 5 + ind.astype(int)) % 24

# ===================================================================================================================== evaluation
def wmask(idx, win, H):
    idx = pd.DatetimeIndex(idx); a, b = win
    m = np.asarray((idx >= a) & (idx <= b - pd.Timedelta(int(H), 'D')))
    if m.any(): lib.check_origins(idx[m], H, b)
    return m

def wmask_h(ts, win, h):
    a, b = win; end = b + pd.Timedelta(days=1)
    m = np.asarray((ts >= a) & (ts + pd.Timedelta(hours=int(h)) <= end))
    if m.any(): lib.check_origins(ts[m], h, end, 'h')
    return m

def cmp_d(fr, fa, rv, idx, win, h, key, keep=False):
    m = wmask(idx, win, h) & np.isfinite(fr) & np.isfinite(fa) & np.isfinite(rv) & (rv > 0)
    if m.sum() < 30: return dict(n=int(m.sum()), gain=None, p=1., dm=None, ok=False)
    qr = LS.qlike(rv[m], fr[m]); qa = LS.qlike(rv[m], fa[m]); d = qr - qa
    dm = LS.dm_hln(d, h=h, key=key)
    out = dict(n=int(m.sum()), first=str(idx[m][0].date()), last=str(idx[m][-1].date()), qlike_ref=float(qr.mean()), qlike_arm=float(qa.mean()),
               gain=float(1 - qa.mean() / qr.mean()), dm=float(dm['stat']), p=float(dm['p_one']), lag=int(dm['lag']), ok=True)
    if keep: out['_d'] = pd.Series(d, index=idx[m])
    return out

def cmp_h(fr, fa, rv, ts, win, h, key, keep=False):
    m = wmask_h(ts, win, h) & np.isfinite(fr) & np.isfinite(fa) & np.isfinite(rv) & (rv > 0)
    if m.sum() < 30 * 24: return dict(n=int(m.sum()), gain=None, p=1., dm=None, ok=False)
    qr = LS.qlike(rv[m], fr[m]); qa = LS.qlike(rv[m], fa[m]); d = qr - qa
    day = ts[m].floor('D'); dd = pd.Series(d).groupby(np.asarray(day)).mean()
    dm = LS.dm_hln(dd.values, h=1, key=key)
    out = dict(n=int(m.sum()), n_days=int(len(dd)), first=str(ts[m][0]), last=str(ts[m][-1]), qlike_ref=float(qr.mean()), qlike_arm=float(qa.mean()),
               gain=float(1 - qa.mean() / qr.mean()), dm=float(dm['stat']), p=float(dm['p_one']), lag=int(dm['lag']), ok=True)
    if keep: out['_d'] = pd.Series(dd.values, index=pd.DatetimeIndex(dd.index))
    return out

def gain_only(fr, fa, rv, idx_or_ts, win, h, hourly=False):
    m = (wmask_h(idx_or_ts, win, h) if hourly else wmask(idx_or_ts, win, h)) & np.isfinite(fr) & np.isfinite(fa) & np.isfinite(rv) & (rv > 0)
    if m.sum() < 30: return np.nan
    return float(1 - LS.qlike(rv[m], fa[m]).mean() / LS.qlike(rv[m], fr[m]).mean())

def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if not str(k).startswith('_')}
    if isinstance(o, (list, tuple)): return [strip(v) for v in o]
    return o

def jsafe(o):
    if isinstance(o, dict): return {str(k): jsafe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [jsafe(v) for v in o]
    if isinstance(o, (np.floating, float)):
        v = float(o); return v if np.isfinite(v) else None
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, np.ndarray): return jsafe(o.tolist())
    if isinstance(o, (pd.Timestamp,)): return str(o)
    return o

def holm(p): return [float(x) for x in LS.holm(np.asarray(p, float))]

def spa_fixed(D_, seed, key):
    """lib_stats.spa, with p = 1 when no member beats the benchmark (T = 0): lib compares T* > T strictly, which gives p = 0 at T = 0
    when every member is clearly worse (D-B8-16; lib.py / lib_stats.py are batch L's and are not edited)"""
    r = dict(LS.spa(D_, B=NB, seed=seed, key=key)); r['p_lib'] = r['p']
    if r['T'] <= 0: r['p'] = 1.
    return r

# ===================================================================================================================== survivor checks (2.11 a, d)
def circ_shift(s, k):
    """circular shift of the finite span of a daily series by k days (later values take earlier ones)"""
    s = pd.Series(s); v = s.to_numpy(dtype=float, copy=True); fin = np.isfinite(v)
    if not fin.any(): return s.copy()
    a, b = np.flatnonzero(fin)[[0, -1]]; v[a:b + 1] = np.roll(v[a:b + 1], k)
    return pd.Series(v, index=s.index)

def pseudo_dates(dates, rng, exclude):
    """each date replaced by a random date of the same month and weekday that is not in `exclude`"""
    out = []; ex = set(exclude)
    for d in dates:
        t = pd.Timestamp(d); first = t.replace(day=1); last = first + pd.offsets.MonthEnd(0)
        cand = [x for x in pd.date_range(first, last, freq='D') if x.weekday() == t.weekday() and x.strftime('%Y-%m-%d') not in ex]
        out.append(cand[rng.integers(len(cand))].strftime('%Y-%m-%d') if cand else d)
    return out

# ===================================================================================================================== B8.1
def run_b81(D, F, REF, K):
    out = {}; seed = SEEDS['B8.1']
    names = ['txtfr', 'exflow', 'adract', 'hash', 'fee']
    FC = {}
    for a in names:
        arm = f'B8.1-{a}'; r = dict(cells={}, h7={})
        for h in (1, 7):
            fa = var_forecast(F[h], h, on_rows(D.cm[a], F[h]['idx'])); FC[(arm, h)] = fa
        fo = var_forecast(F[1], 1, on_rows(D.cm[a], F[1]['idx']), own=True)
        r['own_factor_reading'] = {w: strip(cmp_d(REF[1], fo, F[1]['rv'], F[1]['idx'], win, 1, K[arm])) for w, win in W81.items()}
        for w, win in W81.items():
            r['cells'][w] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], win, 1, K[arm])
            r['h7'][w] = strip(cmp_d(REF[7], FC[(arm, 7)], F[7]['rv'], F[7]['idx'], win, 7, K[arm]))
        r['s3'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], S3_CM, 1, K[arm])
        r['s3_h7'] = cmp_d(REF[7], FC[(arm, 7)], F[7]['rv'], F[7]['idx'], S3_CM, 7, K[arm])
        r['pool'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], POOL, 1, K[arm], keep=True)
        r['S1F'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], S1F, 1, K[arm], keep=True)
        r['S2F'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], S2F, 1, K[arm], keep=True)
        out[arm] = r
    # Holm over the 5 add-ons per sub-sample
    for w in W81:
        adj = holm([out[f'B8.1-{a}']['cells'][w]['p'] for a in names])
        for a, x in zip(names, adj): out[f'B8.1-{a}']['cells'][w]['holm5'] = x
    for a in names:
        arm = f'B8.1-{a}'; r = out[arm]; c = {}
        for w in W81:
            cw = r['cells'][w]; c[f'{w}_holm5_p_lt_.05'] = bool(cw['ok'] and cw['holm5'] < .05)
            if a == 'txtfr': c[f'{w}_seen_dm_t_ge_3.8'] = bool(cw['ok'] and cw['dm'] is not None and cw['dm'] >= 3.8)
        r['conditions'] = c; r['rule_met'] = all(c.values())
        r['family_p'] = max(r['cells'][w]['p'] for w in W81); r['family_cells'] = {w: r['cells'][w]['p'] for w in W81}
        r['sr'] = min(r['cells'][w]['dm'] if r['cells'][w]['dm'] is not None else -99 for w in W81)
        r['n'] = int(r['pool']['n'])
        r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
        r['h7_note'] = 'secondary, no gain expected; reported'
    # PBO across the 5 add-ons (reference only: no PBO bar in B8, D-B8-12)
    M = pd.concat({a: out[f'B8.1-{a}']['pool']['_d'] for a in names}, axis=1).dropna()
    try: out['pbo_b81_reference'] = dict(LS.pbo_cscv(M.values, 16, key=K['B8.1-exflow']), n=len(M))
    except Exception as e: out['pbo_b81_reference'] = dict(error=str(e))
    if isinstance(out['pbo_b81_reference'].get('logits'), np.ndarray): out['pbo_b81_reference']['logits'] = None
    return out, FC

# ===================================================================================================================== B8.2
def run_b82(D, F, REF, K):
    out = {}; FC = {}
    terms = dict(cpi=(D.cpi, 0), fomc=(D.fomc, 0), fomc_next=(D.fomc, 1))
    for a, (dates, lag) in terms.items():
        arm = f'B8.2-{a}'; x = day_dummy(dates, F[1]['idx'], 1 + 0) if lag == 0 else day_dummy([(pd.Timestamp(d) + pd.Timedelta(days=1)).strftime('%Y-%m-%d') for d in dates], F[1]['idx'], 1)
        fa = var_forecast(F[1], 1, x); FC[arm] = fa
        r = dict(cells={}, n_event_rows=int(x.sum()))
        fo = var_forecast(F[1], 1, x, own=True)
        r['own_factor_reading'] = {w: strip(cmp_d(REF[1], fo, F[1]['rv'], F[1]['idx'], win, 1, K[arm])) for w, win in (('S1', S1F), ('S2', S2F))}
        for w, win in (('S1', S1F), ('S2', S2F)): r['cells'][w] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], win, 1, K[arm], keep=True)
        r['s3'] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], S3F, 1, K[arm])
        r['pool'] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], POOL, 1, K[arm])
        c = {}
        for w in ('S1', 'S2'):
            cw = r['cells'][w]; c[f'{w}_p_lt_.05/3'] = bool(cw['ok'] and cw['p'] < .05 / 3); c[f'{w}_gain_pos'] = bool(cw['ok'] and cw['gain'] > 0)
        r['conditions'] = c; r['rule_met'] = all(c.values())
        r['family_p'] = max(r['cells'][w]['p'] for w in ('S1', 'S2')); r['family_cells'] = {w: r['cells'][w]['p'] for w in ('S1', 'S2')}
        r['sr'] = min(r['cells'][w]['dm'] if r['cells'][w]['dm'] is not None else -99 for w in ('S1', 'S2')); r['n'] = int(r['pool']['n'])
        r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
        r['S1F'], r['S2F'] = r['cells']['S1'], r['cells']['S2']
        out[arm] = r
    return out, FC

def guard_windows(D, b5_index):
    ev = [pd.Timestamp(f'{d} 08:30', tz=NY).tz_convert('UTC') for d in D.cpi] + [pd.Timestamp(f'{d} 14:00', tz=NY).tz_convert('UTC') for d in D.fomc]
    lab = b5_index; gate = np.ones(len(lab), bool)
    li = lab.as_unit('ns').asi8
    for e in ev:
        a = (e - pd.Timedelta(hours=2)).value; b = (e + pd.Timedelta(hours=4)).value
        i0 = np.searchsorted(li, a, side='right'); i1 = np.searchsorted(li, b, side='right'); gate[i0:i1] = False
    return gate, len(ev)

def run_guard(D, K, real, A_synth=None):
    import lib_engine as LE
    if real:
        I = LE.inputs()['I']; b5 = I['b5']; b5 = b5[(b5.index > T('2018-01-01')) & (b5.index <= T('2026-12-09'))]
        vol5 = pd.Series(I['vol'].values, index=I['dt']).reindex(b5.index, method='ffill').values
    else:
        b5, vol5 = A_synth
    gate, nev = guard_windows(D, b5.index)
    res = {}
    for nm, g in (('ungated', np.ones(len(b5), bool)), ('guard', gate)):
        hv = LE.harvest_sleeve(b5, vol5, g, 1000., fee=0., key=K['B8.2-guard'])
        d0 = (b5.index[0] - pd.Timedelta(seconds=1)).floor('D'); hd = pd.DatetimeIndex([d0 + pd.Timedelta(days=int(k)) for k in range(len(hv['eq']))])
        eq = pd.Series(hv['eq'], index=hd).ffill(); res[nm] = (eq / eq.shift(1).fillna(1000.) - 1)
        res[nm + '_lots'] = int(len(hv['pnl']))
    rb, ra = res['ungated'], res['guard']
    out = dict(events=nev, blocked_bar_share=float(1 - gate.mean()), lots=dict(ungated=res['ungated_lots'], guard=res['guard_lots']), cells={})
    for w, win in (('S1', S1F), ('S2', S2F), ('S3', S3F)):
        m = (rb.index >= win[0]) & (rb.index <= win[1]); a_ = ra[m].values; b_ = rb[m].values
        if len(a_) < 60: out['cells'][w] = dict(n=int(len(a_)), ok=False); continue
        pb = LS.paired_boot(a_, b_, stat='cvar', B=NB, seed=SEEDS['B8.2'] + (1 if w == 'S1' else 2 if w == 'S2' else 3), key=K['B8.2-guard'])
        x = a_ - b_; fb = LS.fixedb_t(x, key=K['B8.2-guard']); lb = float(np.mean(x) - LS.kv_cv(.1, .95) * fb['se'])
        d = np.minimum(b_, 0) ** 2 - np.minimum(a_, 0) ** 2
        sp = spa_fixed(d[:, None], seed=SEEDS['B8.2'] + 10, key=K['B8.2-guard'])
        mo = LS.sr_moments(d)
        ds = LS.dsr(mo['sr'], mo['n'], 27, mo['skew'], mo['kurt'], LS.var_sr_floor([mo['sr']], mo['n']))
        out['cells'][w] = dict(n=int(len(a_)), cvar_guard=float(LS.cvar(a_)), cvar_ungated=float(LS.cvar(b_)), dcvar=pb['est'], dcvar_p=pb['p'], dcvar_t=pb['t'],
                               maxdd_guard=float(LS.maxdd(a_)), maxdd_ungated=float(LS.maxdd(b_)), mean_guard=float(np.mean(a_)), mean_ungated=float(np.mean(b_)),
                               pnl_diff_lb95=lb, pnl_margin=float(-.1 * abs(np.mean(b_))), spa_p=sp['p'], spa_p_lib=sp['p_lib'], dsr=float(ds) if ds is not None else None, ok=True)
    c = {}
    for w in ('S1', 'S2'):
        cw = out['cells'][w]
        if not cw.get('ok'): c[f'{w}_data'] = False; continue
        c[f'{w}_dcvar_p_lt_.05'] = cw['dcvar_p'] < .05; c[f'{w}_dcvar_t_ge_3.8'] = cw['dcvar_t'] >= 3.8
        c[f'{w}_maxdd_lower'] = cw['maxdd_guard'] > cw['maxdd_ungated']; c[f'{w}_pnl_noninferior_10pct'] = cw['pnl_diff_lb95'] >= cw['pnl_margin']
        c[f'{w}_spa_p_lt_.10'] = cw['spa_p'] < .10; c[f'{w}_dsr_ge_.95'] = (cw['dsr'] or 0) >= .95
    out['conditions'] = c; out['rule_met'] = all(c.values())
    out['family_p'] = max(out['cells'][w].get('dcvar_p', 1.) for w in ('S1', 'S2'))
    out['sr'] = min(out['cells'][w].get('dcvar_t', -99) for w in ('S1', 'S2')); out['n'] = sum(out['cells'][w].get('n', 0) for w in ('S1', 'S2'))
    s3 = out['cells'].get('S3', {}); out['s3_sign_ok'] = bool(s3.get('ok') and s3['dcvar'] > 0)
    out['pbo'] = 'pending (F-SLEEVE PBO needs 4 arms on the common S2 span; computed when the family is complete)'
    return out

# ===================================================================================================================== B8.3
def run_b83(D, F, REF, HF, H, K):
    HREF1, HFAC1 = H['ref'][1], H['fac'][1]
    out = {}; seed = SEEDS['B8.3']; rng = np.random.default_rng(seed)
    # (1) holiday
    arm = 'B8.3-holiday'; x = day_dummy(D.hol, F[1]['idx'], 1); fa = var_forecast(F[1], 1, x)
    r = dict(cells={}, n_event_rows=int(x.sum()), holiday_check=D.hol_check)
    fo = var_forecast(F[1], 1, x, own=True)
    r['own_factor_reading'] = {w: strip(cmp_d(REF[1], fo, F[1]['rv'], F[1]['idx'], win, 1, K[arm])) for w, win in W83.items()}
    for w, win in W83.items(): r['cells'][w] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], win, 1, K[arm], keep=(w == 'post'))
    r['s3'] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], S3F, 1, K[arm])
    r['S1F'] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], S1F, 1, K[arm], keep=True); r['S2F'] = cmp_d(REF[1], fa, F[1]['rv'], F[1]['idx'], S2F, 1, K[arm], keep=True)
    pl = []
    for k in range(PL_DATES):
        ps = pseudo_dates(D.hol, rng, D.hol); xp = day_dummy(ps, F[1]['idx'], 1)
        pl.append(gain_only(REF[1], var_forecast(F[1], 1, xp), F[1]['rv'], F[1]['idx'], W83['post'], 1))
    pl = np.array(pl); q95 = float(np.nanquantile(pl, .95)); real = r['cells']['post']['gain']
    r['placebo'] = dict(draws=PL_DATES, q95=q95, q50=float(np.nanmedian(pl)), share_ge_real=float(np.mean(pl >= real)) if real is not None else None)
    # matched-date contrast (descriptive): log RV5 on closures vs same-month same-weekday open weekdays
    lrv = np.log(D.G.rv5[D.G.rv5 > 0]); hs = set(D.hol); con = {}
    for w, win in W83.items():
        di = [d for d in D.hol if win[0] <= T(d) <= win[1] and T(d) in lrv.index]; diffs = []
        for d in di:
            t = pd.Timestamp(d); first = t.replace(day=1); last = first + pd.offsets.MonthEnd(0)
            mt = [x for x in pd.date_range(first, last, freq='D') if x.weekday() == t.weekday() and x.strftime('%Y-%m-%d') not in hs]
            vals = [lrv.get(T(x.strftime('%Y-%m-%d'))) for x in mt]; vals = [v for v in vals if v is not None and np.isfinite(v)]
            if vals: diffs.append(lrv[T(d)] - np.mean(vals))
        con[w] = dict(n=len(diffs), mean_log_rv5_diff=float(np.mean(diffs)) if diffs else None, se=float(np.std(diffs, ddof=1) / np.sqrt(len(diffs))) if len(diffs) > 1 else None)
    r['matched_contrast'] = con
    c = {'post_gain_gt_placebo_q95': bool(real is not None and real > q95), 'post_p_lt_.05/2': bool(r['cells']['post']['ok'] and r['cells']['post']['p'] < .025),
         'pre_gain_pos': bool(r['cells']['pre']['ok'] and r['cells']['pre']['gain'] > 0)}
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = r['cells']['post']['p']; r['family_cells'] = dict(post=r['family_p'])
    r['sr'] = r['cells']['post']['dm'] if r['cells']['post']['dm'] is not None else -99; r['n'] = r['cells']['post']['n']
    r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
    out[arm] = r; FC = {arm: fa}
    # (2) DST-aware hour-of-day terms (hourly)
    arm = 'B8.3-dst'; y = HF['tg'][1]['y']; rv = HF['tg'][1]['rv']; R = refit_times(HF['t'])
    chk = bool(np.all(real_dst_hours(HF) == HF['ny_h']))
    fa = walk_h(h_design(HF, 'ny'), y, HF['t'], 1, R, fac=HFAC1)
    r = dict(cells={}, ny_hour_rule_matches_zoneinfo=chk)
    fo = walk_h(h_design(HF, 'ny'), y, HF['t'], 1, R)
    r['own_factor_reading'] = {w: strip(cmp_h(HREF1, fo, rv, HF['ts'], win, 1, K[arm])) for w, win in W83.items()}
    for w, win in W83.items(): r['cells'][w] = cmp_h(HREF1, fa, rv, HF['ts'], win, 1, K[arm])
    r['s3'] = cmp_h(HREF1, fa, rv, HF['ts'], S3F, 1, K[arm])
    r['S1F'] = cmp_h(HREF1, fa, rv, HF['ts'], S1F, 1, K[arm], keep=True); r['S2F'] = cmp_h(HREF1, fa, rv, HF['ts'], S2F, 1, K[arm], keep=True)
    pl = []
    rng2 = np.random.default_rng(seed + 1)
    for k in range(PL_DATES):
        hh = pseudo_dst_hours(HF, rng2)
        pl.append(gain_only(HREF1, walk_h(h_design(HF, 'pseudo', hh=hh), y, HF['t'], 1, R, fac=HFAC1), rv, HF['ts'], W83['post'], 1, hourly=True))
        if k % 100 == 99: log('B8.3 dst placebo', k + 1)
    pl = np.array(pl); q95 = float(np.nanquantile(pl, .95)); real = r['cells']['post']['gain']
    r['placebo'] = dict(draws=PL_DATES, q95=q95, q50=float(np.nanmedian(pl)), share_ge_real=float(np.mean(pl >= real)) if real is not None else None)
    c = {'post_gain_gt_placebo_q95': bool(real is not None and real > q95), 'post_p_lt_.05/2': bool(r['cells']['post']['ok'] and r['cells']['post']['p'] < .025),
         'pre_gain_pos': bool(r['cells']['pre']['ok'] and r['cells']['pre']['gain'] > 0)}
    r['conditions'] = c; r['rule_met'] = all(c.values()); r['family_p'] = r['cells']['post']['p']; r['family_cells'] = dict(post=r['family_p'])
    r['sr'] = r['cells']['post']['dm'] if r['cells']['post']['dm'] is not None else -99; r['n'] = r['cells']['post']['n']
    r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
    out[arm] = r; FC[arm] = fa
    return out, FC

# ===================================================================================================================== B8.4
def basis_daily(D, which, idx):
    p = D.pdm.copy(); full = pd.date_range(T('2014-01-01'), lib.LAST_FULL, freq='D'); p = p.reindex(full).ffill(limit=7).fillna(1.)
    p[p.index < BIN0] = 1.
    x = np.maximum(p - 1, 0) * 100 if which == 'premium' else np.maximum(1 - p, 0) * 100
    return on_rows(x, idx)

def basis_hourly(D, HF, k):
    lp = D.lph.copy(); t = HF['t'] - 1                       # the last hour of data at each origin
    full = np.arange(min(int(lp.index.min()), int(t[0]) - 10), int(t[-1]) + 1); s = pd.Series(np.nan, index=full)
    li = lp.index.values.astype(np.int64); keep = (li >= full[0]) & (li <= full[-1]); s.loc[li[keep]] = lp.values[keep]
    s = s.ffill(limit=6); dx = (s - s.shift(k)) * 1e4
    return np.nan_to_num(dx.reindex(t).values, nan=0.)

def run_b84(D, F, REF, HF, H, K):
    HREF, HFAC = H['ref'], H['fac']
    out = {}; seed = SEEDS['B8.4']; FC = {}
    # ---- daily signed terms
    for a in ('premium', 'discount'):
        arm = f'B8.4-{a}'
        for h in (1, 7): FC[(arm, h)] = var_forecast(F[h], h, basis_daily(D, a, F[h]['idx']))
        r = dict(cells={}); out[arm] = r
        fo = {h: var_forecast(F[h], h, basis_daily(D, a, F[h]['idx']), own=True) for h in (1, 7)}
        r['own_factor_reading'] = {f'{w}_h{h}': strip(cmp_d(REF[h], fo[h], F[h]['rv'], F[h]['idx'], win, h, K[arm])) for w, win in W84.items() for h in (1, 7)}
        for w, win in W84.items():
            for h in (1, 7): r['cells'][f'{w}_h{h}'] = cmp_d(REF[h], FC[(arm, h)], F[h]['rv'], F[h]['idx'], win, h, K[arm])
        for h in (1, 7): r[f's3_h{h}'] = cmp_d(REF[h], FC[(arm, h)], F[h]['rv'], F[h]['idx'], S3_BN, h, K[arm])
        r['pool_h1'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], POOL, 1, K[arm]); r['pool_h7'] = strip(cmp_d(REF[7], FC[(arm, 7)], F[7]['rv'], F[7]['idx'], POOL, 7, K[arm]))
        r['S1F'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], S1F, 1, K[arm], keep=True); r['S2F'] = cmp_d(REF[1], FC[(arm, 1)], F[1]['rv'], F[1]['idx'], S2F, 1, K[arm], keep=True)
        r['rows_nonzero'] = int(np.sum(basis_daily(D, a, F[1]['idx']) > 0))
    for w in W84:
        for h in (1, 7):
            adj = holm([out[f'B8.4-{a}']['cells'][f'{w}_h{h}']['p'] for a in ('premium', 'discount')])
            for a, x in zip(('premium', 'discount'), adj): out[f'B8.4-{a}']['cells'][f'{w}_h{h}']['holm2'] = x
    for a in ('premium', 'discount'):
        arm = f'B8.4-{a}'; r = out[arm]; counts = {}; counts1 = {}; psub = []
        for w in W84:
            okh = {}
            for h in (1, 7):
                cw = r['cells'][f'{w}_h{h}']; okh[h] = bool(cw['ok'] and cw['gain'] >= .02 and cw['holm2'] < .05)
            counts[w] = okh[1] and okh[7]; counts1[w] = okh[1]
            psub.append(max(r['cells'][f'{w}_h1']['p'], r['cells'][f'{w}_h7']['p']))
        r['conditions'] = {f'{w}_counts_both_horizons': v for w, v in counts.items()}
        r['conditions']['at_least_2_of_3'] = sum(counts.values()) >= 2
        r['rule_met'] = r['conditions']['at_least_2_of_3']; r['reading_1day_only'] = dict(counting=counts1, met=sum(counts1.values()) >= 2)
        r['family_p'] = float(sorted(psub)[1]); r['family_cells'] = dict(zip(W84, psub))
        r['sr'] = float(sorted([min(r['cells'][f'{w}_h1']['dm'] or -99, r['cells'][f'{w}_h7']['dm'] or -99) for w in W84])[-2])
        r['n'] = int(r['pool_h1']['n'])
        r['s3_sign_ok'] = bool(all(r[f's3_h{h}'].get('gain') is not None and r[f's3_h{h}']['gain'] > 0 for h in (1, 7)))
    # ---- intraday
    R = refit_times(HF['t']); Xb = h_design(HF, 'utc'); ph = {}
    for hz, k in (('1h', 1), ('6h', 6)):
        arm = f'B8.4-intraday-{hz}'; x = basis_hourly(D, HF, k)
        fa = walk_h(np.c_[Xb, x], HF['tg'][k]['y'], HF['t'], k, R, fac=HFAC[k]); FC[arm] = fa; rv = HF['tg'][k]['rv']
        r = dict(cells={}, nonzero_share=float(np.mean(x != 0))); out[arm] = r
        fo = walk_h(np.c_[Xb, x], HF['tg'][k]['y'], HF['t'], k, R)
        r['own_factor_reading'] = {w: strip(cmp_h(HREF[k], fo, rv, HF['ts'], win, k, K[arm])) for w, win in W84H.items()}
        for w, win in W84H.items(): r['cells'][w] = cmp_h(HREF[k], fa, rv, HF['ts'], win, k, K[arm])
        r['pool'] = cmp_h(HREF[k], fa, rv, HF['ts'], POOL, k, K[arm])
        r['s3'] = cmp_h(HREF[k], fa, rv, HF['ts'], S3_BN, k, K[arm])
        r['S1F'] = cmp_h(HREF[k], fa, rv, HF['ts'], S1F, k, K[arm], keep=True); r['S2F'] = cmp_h(HREF[k], fa, rv, HF['ts'], S2F, k, K[arm], keep=True)
        for w, win in (('pre_ETF', (T('2018-01-01'), ETF - pd.Timedelta(days=1))), ('post_ETF', (ETF, T('2025-12-08')))):
            r['cells_' + w] = strip(cmp_h(HREF[k], fa, rv, HF['ts'], win, k, K[arm]))
        # placebo around 2024-01-11: the change series shifted circularly within each era by 30-365 days (200 draws)
        rng = np.random.default_rng(seed + k); pl = []; t = HF['ts']
        pre = np.flatnonzero((t >= BIN0) & (t < ETF)); post = np.flatnonzero(t >= ETF)
        for j in range(PL_SHIFT):
            xp = x.copy()
            for seg in (pre, post):
                if len(seg) > 24 * 400: xp[seg] = np.roll(x[seg], int(rng.integers(30, 366)) * 24)
            pl.append(gain_only(HREF[k], walk_h(np.c_[Xb, xp], HF['tg'][k]['y'], HF['t'], k, R, fac=HFAC[k]), rv, HF['ts'], POOL, k, hourly=True))
        pl = np.array(pl); r['placebo'] = dict(draws=PL_SHIFT, q95=float(np.nanquantile(pl, .95)), q50=float(np.nanmedian(pl)),
                                                share_ge_real=float(np.mean(pl >= r['pool']['gain'])) if r['pool'].get('gain') is not None else None)
        log('B8.4 intraday placebo done', hz)
    for w in W84H:
        adj = holm([out[f'B8.4-intraday-{hz}']['cells'][w]['p'] for hz in ('1h', '6h')])
        for hz, x in zip(('1h', '6h'), adj): out[f'B8.4-intraday-{hz}']['cells'][w]['holm2'] = x
    adjp = holm([out[f'B8.4-intraday-{hz}']['pool']['p'] for hz in ('1h', '6h')])
    for hz, x in zip(('1h', '6h'), adjp): out[f'B8.4-intraday-{hz}']['pool']['holm2'] = x
    for hz in ('1h', '6h'):
        arm = f'B8.4-intraday-{hz}'; r = out[arm]; c = {}
        for w in W84H:
            cw = r['cells'][w]; c[f'{w}_holm2_p_lt_.05'] = bool(cw['ok'] and cw['holm2'] < .05); c[f'{w}_gain_pos'] = bool(cw['ok'] and cw['gain'] > 0)
        c['pool_gain_gt_placebo_q95'] = bool(r['pool'].get('gain') is not None and r['pool']['gain'] > r['placebo']['q95'])
        r['conditions'] = c; r['rule_met'] = all(c.values())
        r['family_p'] = max(r['cells'][w]['p'] for w in W84H); r['family_cells'] = {w: r['cells'][w]['p'] for w in W84H}
        r['sr'] = min(r['cells'][w]['dm'] if r['cells'][w]['dm'] is not None else -99 for w in W84H); r['n'] = int(r['pool']['n'])
        r['s3_sign_ok'] = bool(r['s3'].get('gain') is not None and r['s3']['gain'] > 0)
        r['reading_pooled_p'] = dict(p=r['pool']['p'], holm2=r['pool']['holm2'])
    # ---- tail
    out['B8.4-tail'] = run_tail(D, K)
    return out, FC

def run_tail(D, K):
    P = D.P
    r7 = pd.Series(P.reindex(P.index + pd.Timedelta(days=7)).values / P.values - 1, index=P.index)
    ev = (r7 < -.15).astype(float).where(r7.notna())
    org = P.index[(P.index >= T('2014-01-01'))]
    ev_o = ev.reindex(org)
    # expanding label-closed base rate at t: the event share over origins o in [2014-01-01, t - 7 days] (their outcome known at t; 2.3, 2.5)
    known = ev_o.dropna(); kt = known.index.as_unit('ns').asi8; cs = np.cumsum(known.values)
    j = np.searchsorted(kt, (org - pd.Timedelta(days=7)).as_unit('ns').asi8, side='right')
    br = pd.Series(np.where(j > 0, cs[np.maximum(j - 1, 0)] / np.maximum(j, 1), np.nan), index=org)
    pdm = D.pdm
    def stats(win, cond_fn):
        a, b = win; o = org[(org >= a) & (org <= b - pd.Timedelta(days=7))]
        cond = cond_fn(pdm.reindex(o)).fillna(False).values.astype(bool)
        oc = o[cond]; y = ev_o.reindex(oc).values; e = br.reindex(oc).values
        ok = np.isfinite(y) & np.isfinite(e); oc, y, e = oc[ok], y[ok], e[ok]
        k = int(y.sum()); E = float(e.sum()); n = int(len(oc))
        res = dict(window=wtxt(win), condition_days=n, events=k, expected=E, ratio=float(k / E) if E > 0 else None,
                   window_rate=float(np.nanmean(ev_o.reindex(o).values)) if len(o) else None, cond_rate=float(k / n) if n else None)
        res['ratio_window_rate'] = float(res['cond_rate'] / res['window_rate']) if n and res['window_rate'] else None
        res['dates_events'] = [str(x.date()) for x, yy in zip(oc, y) if yy > 0]
        rr = r7.reindex(oc).values; res['borderline_tail_event'] = [str(x.date()) for x, v in zip(oc, rr) if abs(v + .15) <= .0025]
        return res, oc, y, e
    res, oc, y, e = stats(TAILW, lambda s: s < .99)
    if res['condition_days'] > 0 and res['expected'] > 0:
        cl = LS.date_clusters(oc, 30); res['clusters'] = int(len(np.unique(cl)))
        stat = lambda ix: (y[ix].sum() / e[ix].sum()) if e[ix].sum() > 0 else np.nan
        cb = LS.cluster_boot(stat, cl, B=NB, seed=SEEDS['B8.4'] + 5, key=K['B8.4-tail'])
        rng = np.random.default_rng(SEEDS['B8.4'] + 6); u = np.unique(cl); mem = {c: np.flatnonzero(cl == c) for c in u}; vals = []
        for _ in range(NB):
            pick = rng.choice(u, size=len(u), replace=True); ix = np.concatenate([mem[c] for c in pick]); vals.append(stat(ix))
        vals = np.array(vals, float)
        res['ci95'] = cb['ci95']; res['boot_p_le_1'] = float((1 + np.sum(vals[np.isfinite(vals)] <= 1)) / (np.isfinite(vals).sum() + 1))
        res['poisson_lower95'] = float(LS.exact_poisson_lower(res['events'])) if res['events'] < 20 else None
    else:
        res['clusters'] = 0; res['ci95'] = (None, None); res['boot_p_le_1'] = 1.; res['poisson_lower95'] = None
    c = dict(ratio_ge_2=bool(res['ratio'] is not None and res['ratio'] >= 2), events_ge_5=res['events'] >= 5,
             ci95_excludes_1=bool(res['ci95'][0] is not None and res['ci95'][0] > 1),
             poisson_bound=bool(res['events'] >= 20 or (res['poisson_lower95'] is not None and res['poisson_lower95'] > res['expected'])))
    res['conditions'] = c; res['rule_met'] = all(c.values()); res['family_p'] = res['boot_p_le_1']
    res['sr'] = float(np.log(res['ratio'])) if res['ratio'] else None; res['n'] = res['condition_days']
    # literal formula (BTCUSDT / BTCUSD < 0.99, i.e. USDT price > 1/0.99): reference only (D-B8-1)
    lit, *_ = stats(TAILW, lambda s: (1 / s) < .99); res['literal_formula_reference'] = {k: lit[k] for k in ('condition_days', 'events', 'expected', 'ratio', 'ratio_window_rate')}
    s3, *_ = stats(S3_BN, lambda s: s < .99)
    res['s3'] = {k: s3[k] for k in ('condition_days', 'events', 'expected', 'ratio')}
    res['s3_applicable'] = s3['condition_days'] > 0
    res['s3_sign_ok'] = bool(s3['ratio'] is not None and s3['ratio'] > 1) if res['s3_applicable'] else None
    # the registry's F7 borderline days (L.1 fail branch) among the condition days and in the window
    try:
        bl = json.load(open(os.path.join(lib.OUT, 'L', 'registry_borderline.json')))['F7']
        cds = set(str(x.date()) for x in oc)
        res['registry_F7_borderline'] = dict(in_window=sum(1 for d in bl if TAILW[0] <= T(d) <= TAILW[1]), on_condition_days=sorted(cds & set(bl)))
    except Exception as ex: res['registry_F7_borderline'] = dict(error=str(ex))
    return res

# ===================================================================================================================== survivor checks
def survivor_checks(arm, D, F, REF, K, real_pool):
    """2.11 (a) and (d) for an arm whose own rule is met (kill-only)"""
    e = arm.split('-')[0]; rng = np.random.default_rng(SEEDS[e] + 77); out = {}
    hs = (1,) if e in ('B8.1', 'B8.2') else (1, 7)
    def addon(look=1., start='2016-01-01', shift=0, dates=None):
        a = arm.split('-', 1)[1]; FF = F if start == '2016-01-01' else daily_frames(D.G, start)
        xs = {}
        for h in hs:
            idx = FF[h]['idx']
            if e == 'B8.1':
                s = D.cm[a] if look == 1. else cm_addons(look)[a]
                xs[h] = on_rows(circ_shift(s, shift) if shift else s, idx)
            elif e == 'B8.2':
                ds = dates if dates is not None else (D.cpi if a == 'cpi' else D.fomc)
                if a == 'fomc_next': ds = [(pd.Timestamp(d) + pd.Timedelta(days=1)).strftime('%Y-%m-%d') for d in ds]
                xs[h] = day_dummy(ds, idx, 1)
            else:
                p = D.pdm.copy(); full = pd.date_range(T('2014-01-01'), lib.LAST_FULL, freq='D'); p = p.reindex(full).ffill(limit=7).fillna(1.); p[p.index < BIN0] = 1.
                s = np.maximum(p - 1, 0) * 100 if a == 'premium' else np.maximum(1 - p, 0) * 100
                if shift: s = circ_shift(s.where(s.index >= BIN0), shift).fillna(0.)
                xs[h] = on_rows(s, idx)
        return FF, xs
    def pooled(FF, xs, refs=None):
        g = {}
        for h in hs:
            fr = refs[h] if refs is not None else var_forecast(FF[h], h)
            g[h] = gain_only(fr, var_forecast(FF[h], h, xs[h]), FF[h]['rv'], FF[h]['idx'], POOL, h)
        return g
    # (a) placebo
    pl = []
    if e == 'B8.2':
        a = arm.split('-', 1)[1]; base = D.cpi if a == 'cpi' else D.fomc
        for k in range(PL_DATES):
            FF, xs = addon(dates=pseudo_dates(base, rng, set(D.cpi) | set(D.fomc))); pl.append(pooled(FF, xs, REF))
    else:
        for k in range(PL_SHIFT):
            FF, xs = addon(shift=int(rng.integers(30, 366))); pl.append(pooled(FF, xs, REF))
    q95 = {h: float(np.nanquantile([x[h] for x in pl], .95)) for h in hs}
    out['placebo'] = dict(draws=len(pl), q95=q95, real=real_pool, ok=all(real_pool[h] is not None and real_pool[h] > q95[h] for h in hs))
    # (d) specification curve
    looks = (1.,) if e in ('B8.2', 'B8.4') else (.5, 1., 1.5)
    specs = []
    for st in ('2014-01-01', '2016-01-01', '2018-01-01'):
        for lk in looks:
            FF, xs = addon(look=lk, start=st); g = pooled(FF, xs); specs.append(dict(start=st, look=lk, gain=g))
    pos = [all(s['gain'][h] is not None and np.isfinite(s['gain'][h]) and s['gain'][h] > 0 for h in hs) for s in specs]
    out['spec_curve'] = dict(specs=specs, share_positive=float(np.mean(pos)), ok=float(np.mean(pos)) >= .7)
    out['ok'] = out['placebo']['ok'] and out['spec_curve']['ok']
    return out

def survivor_hourly(arm, D):
    """2.11 (d) for an hourly arm whose own rule is met (its placebo is part of its rule): start years 2014 / 2016 / 2018 (first refit 730
    days later) x lookbacks of the basis change (1 h arm: 1 h, 2 h; 6 h arm: 3, 6, 9 h; the DST arm has none); >= 70% positive pooled gains"""
    specs = []
    looks = {'B8.3-dst': (None,), 'B8.4-intraday-1h': (1, 2), 'B8.4-intraday-6h': (3, 6, 9)}[arm]
    k = 6 if arm == 'B8.4-intraday-6h' else 1
    for st in ('2014-01-01', '2016-01-01', '2018-01-01'):
        HF = hourly_frame(D.RH, st); R = refit_times(HF['t'], T(st) + pd.Timedelta(days=730)); y = HF['tg'][k]['y']; rv = HF['tg'][k]['rv']
        pr, fr = walk_h(h_design(HF, 'utc'), y, HF['t'], k, R, parts=True); ref = np.exp(2 * pr) * fr
        for lk in looks:
            X = h_design(HF, 'ny') if arm == 'B8.3-dst' else np.c_[h_design(HF, 'utc'), basis_hourly(D, HF, lk)]
            fa = walk_h(X, y, HF['t'], k, R, fac=fr)
            specs.append(dict(start=st, look=lk, gain=gain_only(ref, fa, rv, HF['ts'], POOL, k, hourly=True)))
    pos = [s_['gain'] is not None and np.isfinite(s_['gain']) and s_['gain'] > 0 for s_ in specs]
    return dict(spec_curve=dict(specs=specs, share_positive=float(np.mean(pos)), ok=float(np.mean(pos)) >= .7), ok=float(np.mean(pos)) >= .7,
                note='placebo in the rule')

# ===================================================================================================================== family tests
def fvol_family(R8, b7json=None):
    """Holm primary (D6.2): met = Bonferroni over the 33 planned arms < 0.05; not met = Holm over the arms run so far >= 0.05; else pending"""
    b7 = json.load(open(b7json or os.path.join(lib.OUT, 'B7', 'B7.json')))['family']['fvol_p']
    p71 = {f'B7.1-{a}': max(b7['S1'][a], b7['S2'][a]) for a in B71_PASSABLE}
    p8 = {a: float(R8[a]['family_p']) for a in FVOL_ARMS}
    names = list(p71) + list(p8); ps = [p71.get(n, p8.get(n)) for n in names]
    adj = dict(zip(names, holm(ps)))
    fam = {}
    for a in FVOL_ARMS:
        bon = min(1., FVOL_PLANNED * p8[a])
        st = 'met' if bon < .05 else ('not met' if adj[a] >= .05 else 'pending B9')
        fam[a] = dict(family_p=p8[a], bonferroni33=bon, holm_run_so_far=adj[a], status=st)
    return dict(arms=fam, members_run=names, b71_p=p71, n_members_run=len(names))

def fcrash_family(tail_p):
    try: HF_ = json.load(open(os.path.join(lib.OUT, 'B2', 'B2_fix1.json')))['HF']
    except Exception as e: return dict(error=str(e), status='not met' if tail_p >= .05 else 'pending')
    p = dict(HF_['p']); key = [k for k in p if k.startswith('B8.4-tail')][0]; p.pop(key); p['B8.4-tail'] = tail_p
    rm = [('B8.4-tail' if m.startswith('B8.4-tail') else m) for m in HF_['ratio_members']]
    am = [('B8.4-tail' if m.startswith('B8.4-tail') else m) for m in HF_['all_members']]
    hr = dict(zip(rm, holm([p[m] for m in rm]))); ha = dict(zip(am, holm([p[m] for m in am])))
    return dict(holm_ratio_members=hr['B8.4-tail'], holm_all=ha['B8.4-tail'], n_ratio=len(rm), n_all=len(am), status='met' if hr['B8.4-tail'] < .05 else 'not met',
                others_below_05_ratio={k: v for k, v in hr.items() if v < .05 and k != 'B8.4-tail'})

def stepm_cross(R8, K):
    out = {}
    for w, key in (('S1', 'S1F'), ('S2', 'S2F')):
        cols = {}
        for a in DAILY_H1 + HOURLY:
            s = R8[a].get(key, {}).get('_d')
            if s is not None and len(s): cols[a] = s.groupby(s.index.normalize()).mean() if a in HOURLY else s
        if len(cols) < 2: out[w] = dict(error='fewer than 2 members'); continue
        Df = pd.concat(cols, axis=1).sort_index()
        r = LS.stepm(Df, B=NB, seed=lib.seed_of(80) + (1 if w == 'S1' else 2), key=K['infra'])
        out[w] = dict(names=list(r['names']), t=[float(x) for x in r['t']], p_adj=[float(x) for x in r['p_adj']], reject=[bool(x) for x in r['reject']], block=float(r['block']), days=int(len(Df)))
    return out

def dsr_report(R8):
    srs = {}; out = {}
    for a in DAILY_H1 + HOURLY:
        s = R8[a].get('S2F', {}).get('_d')
        if s is None or not len(s): continue
        x = (s.groupby(s.index.normalize()).mean() if a in HOURLY else s).values
        srs[a] = LS.sr_moments(x)
    if not srs: return out
    n = int(np.median([m['n'] for m in srs.values()])); vs = LS.var_sr_floor([m['sr'] for m in srs.values()], n)
    N = FVOL_PLANNED + 8 + 2 + 2
    for a, m in srs.items():
        out[a] = dict(sr=m['sr'], n=m['n'], N=N, var_sr=vs, dsr=float(LS.dsr(m['sr'], m['n'], N, m['skew'], m['kurt'], vs)))
    return out

# ===================================================================================================================== main
def run(real=True, seed=0, force_survivor=None, outdir=None):
    global LOGF
    t0 = time.time(); outdir = outdir or (OUTD if real else os.path.join(lib.SCRATCH, 'rB8_dev')); os.makedirs(outdir, exist_ok=True)
    LOGF = os.path.join(outdir, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot()
    log('PREREG', pre[:16], 'real' if real else f'synthetic seed {seed}')
    REG = lib.register()
    K = register_all(REG)
    log('registered', len(K), 'keys')
    D = build_data(real, seed)
    log('data built', D.checks, D.basis_info)
    F = daily_frames(D.G)
    REF = {h: var_forecast(F[h], h) for h in (1, 7)}
    checks = dict(D.checks)
    if real:
        for h in (1, 7):
            L_ = lib.har_benchmark(h, 'rv5', True, key=K['infra'])
            j = F[h]['idx'].intersection(L_.index); mine = pd.Series(REF[h], index=F[h]['idx']).reindex(j); theirs = L_.var_bc.reindex(j)
            mm = mine.notna() & theirs.notna(); dmax = float(np.max(np.abs(mine[mm].values / theirs[mm].values - 1)))
            if dmax > 1e-10 or int(mm.sum()) < 1000: raise RuntimeError(f'reference differs from lib.har_benchmark at h={h}: {dmax} on {int(mm.sum())}')
            checks[f'ref_vs_lib_h{h}_max_rel'] = dmax; checks[f'ref_vs_lib_h{h}_rows'] = int(mm.sum())
    log('reference ok', {k: v for k, v in checks.items() if k.startswith('ref')})
    HF = hourly_frame(D.RH); R = refit_times(HF['t'])
    HP = {k: walk_h(h_design(HF, 'utc'), HF['tg'][k]['y'], HF['t'], k, R, parts=True) for k in (1, 6)}
    HREF = {k: np.exp(2 * HP[k][0]) * HP[k][1] for k in (1, 6)}; HFAC = {k: HP[k][1] for k in (1, 6)}
    H = dict(ref=HREF, fac=HFAC)
    checks['hourly_rows'] = int(len(HF['t'])); checks['hourly_floored'] = int(np.sum(D.RH.values < FL_H)); checks['refits_hourly'] = int(len(R))
    log('hourly reference built', checks['hourly_rows'], 'rows; floored hours', checks['hourly_floored'])
    RES = {}
    r81, FC81 = run_b81(D, F, REF, K); RES.update({k: v for k, v in r81.items() if k.startswith('B8.1-')}); log('B8.1 done')
    PBO81 = r81.get('pbo_b81_reference')
    r82, FC82 = run_b82(D, F, REF, K); RES.update(r82); log('B8.2 done')
    r83, FC83 = run_b83(D, F, REF, HF, H, K); RES.update(r83); log('B8.3 done')
    r84, FC84 = run_b84(D, F, REF, HF, H, K); RES.update(r84); log('B8.4 done')
    # survivor checks (kill-only) for arms whose own rule is met
    forced = set(force_survivor or [])
    for a in [x for x in FVOL_ARMS if x.split('-')[0] in ('B8.1', 'B8.2') or x in ('B8.4-premium', 'B8.4-discount')]:
        if RES[a]['rule_met'] or a in forced:
            log('own rule met' if RES[a]['rule_met'] else 'forced (dev)', a, '-> survivor checks')
            hs = (1,) if a.split('-')[0] in ('B8.1', 'B8.2') else (1, 7)
            real_pool = {h: (RES[a]['pool']['gain'] if a.split('-')[0] in ('B8.1', 'B8.2') else RES[a][f'pool_h{h}']['gain']) for h in hs}
            RES[a]['survivor'] = survivor_checks(a, D, F, REF, K, real_pool); log('survivor checks', a, RES[a]['survivor']['ok'])
    for a in ('B8.3-holiday', 'B8.3-dst', 'B8.4-intraday-1h', 'B8.4-intraday-6h'):
        RES[a]['survivor'] = dict(ok=True, note='placebo in the rule; specification curve not run (rule not met)')
        if (RES[a]['rule_met'] or a in forced) and a != 'B8.3-holiday':
            RES[a]['survivor'] = survivor_hourly(a, D); log('survivor checks', a, RES[a]['survivor']['ok'])
        if (RES[a]['rule_met'] or a in forced) and a == 'B8.3-holiday':
            st = []
            for s0 in ('2014-01-01', '2016-01-01', '2018-01-01'):
                FF = daily_frames(D.G, s0); x = day_dummy(D.hol, FF[1]['idx'], 1)
                st.append(gain_only(var_forecast(FF[1], 1), var_forecast(FF[1], 1, x), FF[1]['rv'], FF[1]['idx'], W83['post'], 1))
            RES[a]['survivor'] = dict(spec_curve=dict(gains=st, share_positive=float(np.mean(np.array(st) > 0)), ok=float(np.mean(np.array(st) > 0)) >= .7))
            RES[a]['survivor']['ok'] = RES[a]['survivor']['spec_curve']['ok']
    # B8.2 guard (only if a dummy passes its own rule)
    gate_open = any(RES[f'B8.2-{a}']['rule_met'] for a in ('cpi', 'fomc', 'fomc_next')) or ('B8.2-guard' in forced)
    if gate_open:
        A_s = None
        if not real: A_s = synthetic_b5(D)
        RES['B8.2-guard'] = run_guard(D, K, real, A_s); log('guard ran')
    else:
        RES['B8.2-guard'] = dict(run=False, rule_met=False, note='not run: no B8.2 dummy met its rule (the guard runs only if a dummy passes)', family_p=1., sr=None, n=0)
    # family tests
    FAM = fvol_family(RES)
    FAM['fcrash_tail'] = fcrash_family(RES['B8.4-tail']['family_p'])
    FAM['stepm_cross'] = stepm_cross(RES, K)
    FAM['dsr'] = dsr_report(RES)
    try: FAM['program_fdr'] = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    except Exception as e: FAM['program_fdr'] = dict(error=str(e))
    try: FAM['contamination'] = {k: v for k, v in json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json'))).items() if k in ('K', 'best_t_null_q95', 'dedup_K')}
    except Exception as e: FAM['contamination'] = dict(error=str(e))
    # verdicts
    labels = power_labels(); V = {}
    for arm, entry, hyp, fam in ARMS:
        r = RES[arm]; lab = labels.get(arm, {})
        if arm == 'B8.2-guard' and not r.get('run', True):
            V[arm] = dict(status='failed', verdict='not run: no B8.2 dummy met its rule (gated; counted, recorded as not run)', label=lab.get('label'), power=lab.get('power'), family='-')
            continue
        famst = FAM['arms'][arm]['status'] if fam == 'F-VOL' else (FAM['fcrash_tail']['status'] if fam == 'F-CRASH' else
                 ('met' if r['family_p'] * FSLEEVE_PLANNED < .05 else ('not met' if r['family_p'] >= .05 else 'pending B4.2')))
        rule = bool(r['rule_met']); surv = r.get('survivor', {}).get('ok', True) if rule else True
        if arm == 'B8.4-tail': s3 = 'S3 kill not applicable (no discount day in S3)' if not r['s3_applicable'] else ('survived' if r['s3_sign_ok'] else 'killed')
        else: s3 = 'survived' if r.get('s3_sign_ok') else 'killed'
        if not rule and s3 in ('survived', 'killed'): s3 = 'not reached (rule not met); S3 sign ' + ('same' if s3 == 'survived' else 'not the same')
        if not rule: st, why = 'failed', 'own rule not met: ' + ', '.join(k for k, v in r['conditions'].items() if not v)
        elif not surv: st, why = 'failed', 'own rule met; killed by the replication checks of 2.11 (placebo / specification curve)'
        elif famst == 'not met': st, why = 'failed', 'own rule met; family Holm not met'
        elif s3 == 'killed': st, why = 'failed', 'own rule and family met; killed by the S3 rule of 2.3'
        elif famst.startswith('pending'): st, why = 'ran', f'own rule met; family {famst}'
        else: st, why = 'passed', 'all conditions met'
        V[arm] = dict(status=st, verdict=why, rule_met=rule, family=famst, s3=s3, label=lab.get('label'), power=lab.get('power'))
    # trial status lines
    for arm, entry, hyp, fam in ARMS:
        r = RES[arm]; v = V[arm]; sr = r.get('sr'); n = r.get('n')
        sr = None if sr is None or (isinstance(sr, float) and (not np.isfinite(sr) or sr == -99)) else float(sr)
        if arm == 'B8.2-guard' and not r.get('run', True):
            REG.update(K[arm], 'archived', note=r['note']); continue
        REG.update(K[arm], 'ran', sr=sr, n=n, note='B8 run' if real else 'synthetic dev')
        if v['status'] in ('passed', 'failed'): REG.update(K[arm], v['status'], sr=sr, n=n, note=f"{v['verdict'][:200]}; label {v['label']}")
    REG.update(K['infra'], 'ran', note='B8 shared inputs and references')
    if real: REG.vault_open('B8')
    FAM['pbo_b81_reference'] = PBO81
    out = dict(results=strip(RES), verdicts=V, family=strip(FAM), checks=checks, keys={k: v for k, v in K.items()}, prereg_sha256=pre, prereg_sha256_after=lib.check_prereg(),
               code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files()}, basis_info=D.basis_info, bin_end=str(D.bin_end), cm_end=str(D.cm_end),
               elapsed_s=round(time.time() - t0, 1), real=real, run_ended=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()))
    with open(os.path.join(outdir, 'B8.json'), 'w') as f: json.dump(jsafe(out), f, indent=1)
    # forecast series (audit)
    fr = pd.DataFrame({'ref_h1': REF[1]}, index=F[1]['idx']); fr['rv_h1'] = F[1]['rv']
    for (a, h), v in FC81.items():
        if h == 1: fr[a] = v
    for a, v in FC82.items(): fr[a] = v
    fr['B8.3-holiday'] = FC83['B8.3-holiday']
    for k_, v in FC84.items():
        if isinstance(k_, tuple) and k_[1] == 1: fr[k_[0]] = v
    fr.to_csv(os.path.join(outdir, 'B8_daily_forecasts_h1.csv.gz'), float_format='%.6g')
    fh = pd.DataFrame(dict(t=HF['ts'].astype(str), ref_h1=HREF[1], rv_h1=HF['tg'][1]['rv'], dst=FC83['B8.3-dst'], intraday_1h=FC84['B8.4-intraday-1h'], ref_h6=HREF[6], rv_h6=HF['tg'][6]['rv'], intraday_6h=FC84['B8.4-intraday-6h']))
    fh.to_csv(os.path.join(outdir, 'B8_hourly_forecasts.csv.gz'), index=False, float_format='%.6g')
    log('written', outdir, round(time.time() - t0, 1), 's')
    report(outdir); log('report written')
    return out

DEVIATIONS = [
    ('D-B8-1', 'USDT price convention', "PREREG writes the implied USDT/USD rate as Binance BTCUSDT / Bitstamp BTCUSD, but names the terms by the price of USDT in USD (premium = USDT above 1, discount = below 1; Lyons-Viswanath-Natraj's March-2020 premium). That price is BTCUSD / BTCUSDT, the inverse of the written ratio. The economic definition is used (p = Bitstamp close / Binance close). Under the literal ratio the two daily arms only swap labels (both are tested under the same rule); the tail arm's event differs, so the literal-formula tail (BTCUSDT / BTCUSD < 0.99) is printed beside, never deciding."),
    ('D-B8-2', 'Inputs that do not exist', "2.7's rule (an input that does not exist on a day is 0) is applied to the add-ons: the basis terms are 0 before 2017-08-17 and after a data gap longer than the carry-forward (7 days daily, 6 hours hourly); no availability dummy is added, so each add-on model has exactly one regressor more than its reference. Coin Metrics rows after 2026-05-23 have no add-on value: those rows are left out of the add-on fits and get no forecast (outside every pass window)."),
    ('D-B8-3', 'One Duan factor per refit (the reference\'s)', "The shared design asks for 'the same walk-forward Duan correction as the reference ... so a gain is never the bias correction'. With each model's own factor, development on synthetic null worlds (8 seeds of bootstrapped days; real Coin Metrics and calendar add-ons, no relation to the synthetic RV) gave DM-HLN statistics with SD 2.44 across seeds and 12.5% two-sided rejections at 5% (up to t = 10 for the hash and AdrActCnt add-ons), because the factor difference is constant within each 90-row refit block; for the hourly models the factor (median 8 on synthetic data) dominated QLIKE, and a model without hour-of-day dummies 'beat' the UTC model. With the reference's factor applied to the add-on model (the literal reading), the SD was 1.25 and the rejection rate 5.4%, and the hourly comparisons ranked as expected. The reference's factor therefore decides; the own-factor reading is printed beside each B8.1-B8.4 F-VOL arm and never decides. Fixed on synthetic data before the run."),
    ('D-B8-4', 'Calendar dummies', "Dummies refer to the target day (t + 1), as magnitude's weekend and Monday terms (known in advance). Only scheduled CPI and FOMC dates of app/macro.py (batch L snapshot) are used; the two 2020 emergency FOMC actions (FOMC_UNSCHEDULED) were not known the day before."),
    ('D-B8-5', 'B8.2 horizon and windows', "B8.2 is evaluated at 1 day only (its DM HAC lag 5 is the 1-day lag). 'p < 0.05/3 with the same sign in S1 and S2' is read as p < 0.05/3 and a positive gain in each of S1 = 2018-01-01..2021-12-31 and S2 = 2022-01-01..2025-12-08 (the stricter reading; the power table's world tests both windows)."),
    ('D-B8-6', 'NYSE closures', "Holidays are generated by rule and the two published unscheduled closures (2018-12-05, 2025-01-09, national days of mourning, announced days ahead) are added. nyse.com is not an allowed host, so the check is against NYSE's published lists for 2016-2026 as recalled (printed in the B8.3 section)."),
    ('D-B8-7', 'Hourly models', "PREREG names 'the UTC hour-of-day intraday model' (B8.3) and 'intraday HAR-RV' (B8.4) without a specification. Fixed here: hourly RV = squared 5-minute returns of RV5's grid summed per UTC hour (floor 1e-8); log next-h-hour volatility on the log volatility of the last 1, 6, 24, 168 hours, 23 hour-of-day dummies of the target's first hour (UTC; New York time for the DST arm) and a weekend dummy; least squares refit every 90 days from 2018-01-01 at 00:00 UTC on every row from 2016-01-01 whose target closed by the refit time; the DM test runs on daily means of the hourly loss differential with HAC lag 5 (the daily-equivalent sample of L.11's power worlds)."),
    ('D-B8-8', 'B8.3 effect and placebos', "The 'real effect' compared with the placebos is the relative QLIKE gain in the post-November-2021 sample. Pseudo-holidays: each closure replaced by a random date of the same month and weekday that is not a closure (1,000 sets). DST-like calendars: per year, the real spring and autumn switch times shifted by one random offset of +-4 to +-26 weeks (1,000 calendars). The pre-2021-11 condition is the sign of the gain, as written."),
    ('D-B8-9', 'B8.4 daily horizons', "The arms name next-1-day and next-7-day RV; as in D-B7-8 every named horizon must meet the condition: a sub-period counts if at both horizons the gain is >= 2% and the Holm-adjusted p over the two signed terms is < 0.05. The 1-day-only reading is printed beside (it never decides)."),
    ('D-B8-10', 'B8.4 intraday', "'p < 0.05 after Holm over the 2 horizons, same sign in 2017-2021 and 2022-2025-12-08' is read as Holm-adjusted p < 0.05 and a positive gain in each half (the stricter reading, as the power world); the pooled 2018-2025 p is printed. 'Not explained by a pseudo-date placebo around 2024-01-11' is operationalized as: the pooled gain must exceed the 95th percentile of 200 placebos in which the basis-change regressor is circularly shifted by a random 30-365 days separately within 2017-08-17..2024-01-10 and from 2024-01-11 on (each era keeps its distribution and the break; the timing is destroyed); pre- and post-ETF gains are printed."),
    ('D-B8-11', 'B8.4 tail', "Event: the engine close 7 days later below 85% of the engine close on the condition day. Base rate: the expanding, label-closed event share over origins from 2014-01-01 (2.5); ratio = events / sum of the base rates over the condition days. Clusters: 30-day date clusters. p = the cluster-bootstrap share of ratios <= 1. The window-rate ratio is printed beside. The tail enters F-CRASH through Holm over the 15 ratio/slope members with B1's and B2's recorded p (as B2's fix round asked). L.1's fail branch: the registry's F7 borderline days on the condition days are printed with the tail event's own borderline set (+-0.25 points of -15%)."),
    ('D-B8-12', 'Family tests', "Holm primary (D6.2), StepM cross-check. An arm's family p = the largest one-sided p over its required cells (second smallest for 2 of 3). F-VOL is complete only after B9: met = Bonferroni over its 33 planned arms < 0.05; not met = Holm over the arms run so far (B7.1's 10 passable at the larger of S1 / S2 p, and B8's 14) >= 0.05; else pending B9. One p per arm over all its windows is stricter than B7's per-window Holm (Holm is monotone). No PBO bar: batch L lists B7.1 as F-VOL's only horse race; B8.1's 5-arm PBO is printed for reference."),
    ('D-B8-13', 'DSR', "DSR is printed for the F-VOL arms (N = 33 planned + 8 earlier + 2 + 2 BACKFILL magnitude lines = 45; var_sr across B8's arms, floored at 1/n); it is not a bar for forecast sources that can only become weight-0 sources (2.8)."),
    ('D-B8-14', 'Survivor checks', "2.11 (a) and (d) run only for arms whose own rule is met (kill-only). B8.1 and B8.4 daily: the add-on circularly shifted by 30-365 days (200 draws); B8.2: 1,000 pseudo-event sets of the same month and weekday; statistic = the pooled 2018-01-01..2025-12-08 gain at every required horizon. (d): start years 2014 / 2016 / 2018 x lookbacks 0.5 / 1 / 1.5 where the add-on has one; >= 70% positive. Cost levels and decision hours do not apply to a volatility forecast."),
    ('D-B8-15', 'S3', "S3 gains are computed for every arm (descriptive; the kill applies only to candidates); one vault_open trial (vault_2025) is counted. B8.1's S3 is the Coin Metrics part (2025-12-09..2026-05-23); B8.4's ends with the Binance minutes on 2026-11-30."),
    ('D-B8-16', 'lib_stats.spa at T = 0', "lib_stats.spa returns p = mean(T* > T) with a strict inequality, so a single clearly worse member (T = 0) gets p = 0 instead of 1. B8 sets p = 1 when T = 0 (used only by the event guard's F-SLEEVE gate); lib's value is printed beside. lib.py and lib_stats.py were not edited; reported to the coordinator (any family gate where every member is worse than its benchmark is affected; a pass still needs the members' own conditions)."),
    ('D-B8-17', 'Event guard', "The guard replays the frozen harvest arithmetic (lib_engine.harvest_sleeve) on the engine's 5-minute bars with batch L's benchmark settings (1,000 USD, 0% fee, the previous day's 30-day SD); the gate blocks new lots on bars labelled in (event - 2 h, event + 4 h] around the scheduled CPI (08:30 New York) and FOMC (14:00 New York) times; take-profit sells always run (no guard may block an exposure-reducing sell, 2.12). Its d_t is sleeve-level (as B3.4, D-B3-5) and its F-SLEEVE PBO waits for the complete family."),
    ('D-B8-19', 'Coin Metrics lag', "At origin t (the end of day t) the B8.1 add-ons use Coin Metrics day t - 1 (lib.cm(lag_days=1) read on the origin's row, as B7's j1 did): a Coin Metrics day completes about a day after its date (AssetCompletionTime), so day t is not yet known at the end of day t."),
    ('D-B8-18', 'First forecast', "The reference needs 730 rows from 2016-01-01, so every daily and hourly arm is scored from about 2018-01-01 even where a window starts earlier (B8.1 A from 2016-01-01, B8.4 P1 and H1 from 2017-08-17)."),
]

def f4(x, nd=4):
    if x is None: return '-'
    try:
        v = float(x)
        if not np.isfinite(v): return '-'
        if abs(v) < 1e-4 and v != 0 and nd >= 4: return f'{v:.2e}'
        return f'{v:.{nd}f}'
    except Exception: return str(x)

def fp(x):
    if x is None: return '-'
    v = float(x); return '<0.0001' if v < 1e-4 else f'{v:.4f}'

ENTRY_CONSEQ = {'B8.1': ('a weight-0 context source; live use needs a working on-chain source on the owner\'s PC (the free feed is empty), flagged', 'recorded'),
                'B8.2': ('the dummies become a weight-0 source; the guard joins the sleeves\' shadow configuration (descriptive-shadow: shadow only, no proposal)', 'recorded'),
                'B8.3': ('weight-0 calendar terms in the volatility clock', 'recorded'),
                'B8.4': ('a weight-0 volatility and stress input; a discount flag enters the crash monitor at weight 0', 'recorded')}

def report(outdir=None):
    outdir = outdir or OUTD; d = json.load(open(os.path.join(outdir, 'B8.json'))); R = d['results']; V = d['verdicts']; FAM = d['family']
    L = []; w = L.append
    fdr = FAM.get('program_fdr', {}); ga = fdr.get('gate_as_written', {}); cd = FAM.get('contamination', {})
    w('# RESULTS_B8: batch B8, HAR add-ons from data on disk (research_V0.11)\n')
    w(f"PREREG.md SHA-256 {d['prereg_sha256']} before the run and {d['prereg_sha256_after']} after it (out/prereg.sha256; unchanged). "
      f"{'Registered run on real data' if d['real'] else 'SYNTHETIC DEVELOPMENT RUN (not a result)'}, ended {d['run_ended']} UTC, {d['elapsed_s']} s, one process. "
      f"Code SHA-256 (first 12): " + ', '.join(f'{k} {v[:12]}' for k, v in d['code_sha256'].items()) + ". lib*.py are batch L's (not edited). "
      "Development used synthetic minutes (a stationary bootstrap of whole days of demeaned 1-minute returns) and a throw-away register (2.13); "
      "the registered run ran once. It reads S3 outcomes, so one vault_open trial is counted (vault_2025: B8).\n")
    c = d['checks']
    w(f"Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff {f4(c.get('rv5_vs_lib_max_rel'))} on {c.get('rv5_days')} days); "
      f"the 24 hourly RVs of a day sum to its RV5 (max rel. diff {f4(c.get('hourly_sum_vs_rv5_max_rel'))}); the engine close equals lib.daily_close('engine'); "
      f"the har5_cal_bc reference recomputed here equals lib.har_benchmark (max rel. diff h=1 {f4(c.get('ref_vs_lib_h1_max_rel'))}, h=7 {f4(c.get('ref_vs_lib_h7_max_rel'))}). "
      f"Hourly rows {c.get('hourly_rows')}, hours at the 1e-8 floor {c.get('hourly_floored')}, hourly refits {c.get('refits_hourly')}. "
      f"USDT basis: {d['basis_info'].get('matched_minutes')} matched minutes, {d['basis_info'].get('days_with_median')} days with a median, Binance minutes to {d['bin_end'][:16]}. "
      f"Coin Metrics to {d['cm_end'][:10]}.\n")
    w(f"Program error rates (D6.4, printed beside every family verdict): FDR {f4(ga.get('FDR'), 3)}, FWER {f4(ga.get('FWER'), 3)} with Holm primary (D6.2); the tighter gate does not apply. "
      f"Every S3 number is read with the D6.3 contamination discount: an S3 t below {f4(cd.get('best_t_null_q95'), 2)} (K = {cd.get('K')}) is consistent with selection noise.\n")
    # summary
    w('## Summary\n')
    npass = [a for a, v in V.items() if v['status'] == 'passed']; npend = [a for a, v in V.items() if v['status'] == 'ran']
    w(f"- Passed: {', '.join(npass) if npass else 'none'}. Pending the rest of F-VOL (B9): {', '.join(npend) if npend else 'none'}. Every other arm failed (or, for the event guard, did not run).")
    for e in ('B8.1', 'B8.2', 'B8.3', 'B8.4'):
        arms = [a for a in V if a.startswith(e + '-')]
        w(f"- **{e}**: " + '; '.join(f"{a.split('-', 1)[1]} {V[a]['status']}" for a in arms) + '.')
    w('')
    # verdict table
    w('## Verdict\n')
    w('| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | family condition | S3 | consequence |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    hyp = {a: h for a, _, h, _ in ARMS}; famn = {a: f for a, _, _, f in ARMS}
    for a, v in V.items():
        e = a.split('-')[0]; cons = ENTRY_CONSEQ[e][0] if v['status'] == 'passed' else ENTRY_CONSEQ[e][1]
        w(f"| {a} | {hyp[a]} | {famn[a]} | {v.get('label')} | {f4(v.get('power'), 3)} | **{v['status']}** | {v['verdict'][:260]} | {v.get('family', '-')} | {v.get('s3', '-')} | {cons} |")
    w('')
    # family
    w('## Family tests\n')
    w(f"**F-VOL** (Holm primary, D6.2; members run so far: {FAM['n_members_run']} = B7.1's 10 passable arms + B8's 14; B9 not run). An arm's family p is the largest one-sided p over the cells its pass needs (D-B8-12).\n")
    w('| arm | family p | cells | Bonferroni x 33 | Holm over the arms run so far | status |'); w('|---|---|---|---|---|---|')
    for a, x in FAM['arms'].items():
        cells = R[a].get('family_cells', {})
        w(f"| {a} | {fp(x['family_p'])} | {', '.join(f'{k} {fp(v)}' for k, v in cells.items())} | {fp(x['bonferroni33'])} | {fp(x['holm_run_so_far'])} | {x['status']} |")
    w('\nB7.1 members at their recorded p (max of S1, S2; out/B7/B7.json): ' + ', '.join(f"{k} {fp(v)}" for k, v in FAM['b71_p'].items()) + '.\n')
    sx = FAM.get('stepm_cross', {})
    for win in ('S1', 'S2'):
        r = sx.get(win, {})
        if 'names' in r:
            w(f"StepM cross-check, {win} (F-VOL window; daily loss differentials, hourly arms as daily means; {r['days']} days; 5,000 draws; mean block {f4(r['block'], 1)}): " +
              ', '.join(f"{n} t {f4(t, 2)} p_adj {fp(p)}" for n, t, p in zip(r['names'], r['t'], r['p_adj'])) + '.\n')
    ds = FAM.get('dsr', {})
    if ds: w('DSR (reported, no bar; S2 daily loss differential): ' + ', '.join(f"{a} {f4(x['dsr'], 3)}" for a, x in ds.items()) + f" (N {next(iter(ds.values()))['N']}).\n")
    fc = FAM.get('fcrash_tail', {})
    w(f"**F-CRASH (B8.4-tail)**: Holm over the 15 ratio/slope members (B1/B2 at their recorded p): {fp(fc.get('holm_ratio_members'))}; over all 23 F-CRASH arms: {fp(fc.get('holm_all'))}; status {fc.get('status')}.\n")
    g = R['B8.2-guard']
    w(f"**F-SLEEVE (B8.2-guard)**: {'not run (no dummy met its rule)' if not g.get('run', True) else 'family p ' + fp(g.get('family_p'))}.\n")
    # B8.1
    w('## B8.1 onchain_valuation-H13V: on-chain add-ons at 1 day (F-VOL)\n')
    w('Relative QLIKE gain = 1 - QLIKE(arm) / QLIKE(har5_cal_bc) on the common scored origins; DM-HLN one-sided (arm better), lag 5; Holm over the 5 add-ons per sub-sample. Sub-samples: A 2016-01-01..2022-09-30 (scored from the first forecast), B 2022-10-01..2025-12-08, C 2021-03-01..2025-12-08 (rows not backfilled; D13.4 flagged AdrActCnt, HashRate, SplyCur and the exchange-flow feature, so C is the near-first-published check).\n')
    w('| add-on | sub-sample | n | QLIKE ref | QLIKE arm | gain | DM | p | Holm (5) p |'); w('|---|---|---|---|---|---|---|---|---|')
    for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee'):
        r = R[f'B8.1-{a}']
        for ww, cc in r['cells'].items():
            w(f"| {a} | {ww} | {cc.get('n')} | {f4(cc.get('qlike_ref'))} | {f4(cc.get('qlike_arm'))} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} | {fp(cc.get('holm5'))} |")
    w('\nSeen arm (txtfr) needs DM t >= 3.8 in every sub-sample: ' + ', '.join(f"{k} {f4(v['dm'], 2)}" for k, v in R['B8.1-txtfr']['cells'].items()) + '.\n')
    w('7-day QLIKE (secondary, no gain expected; a loss is reported): ' + '; '.join(f"{a}: " + ', '.join(f"{k} gain {f4(v.get('gain'))} (DM {f4(v.get('dm'), 2)})" for k, v in R[f'B8.1-{a}']['h7'].items()) for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee')) + '.\n')
    w('S3 (2025-12-09..2026-05-23, kill-only and descriptive): ' + '; '.join(f"{a} gain {f4(R[f'B8.1-{a}']['s3'].get('gain'))} (DM t {f4(R[f'B8.1-{a}']['s3'].get('dm'), 2)})" for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee')) + '.\n')
    w('Own-factor reading (D-B8-3; never decides), gain / DM per sub-sample: ' + '; '.join(f"{a}: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in R[f'B8.1-{a}']['own_factor_reading'].items()) for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee')) + '.\n')
    pbo = FAM.get('pbo_b81_reference') or {}
    w(f"PBO across the 5 add-ons (CSCV, 16 blocks, pooled 2018-01-01..2025-12-08 daily loss differentials; reference only, no bar, D-B8-12): {f4(pbo.get('pbo'), 3)} ({pbo.get('n_comb')} combinations, {pbo.get('n')} days).\n")
    for a in ('txtfr', 'exflow', 'adract', 'hash', 'fee'):
        sv = R[f'B8.1-{a}'].get('survivor')
        if sv: w(f"Survivor checks for {a}: placebo q95 {sv['placebo']['q95']}, real {sv['placebo']['real']}, ok {sv['placebo']['ok']}; specification curve share positive {f4(sv['spec_curve']['share_positive'], 2)}, ok {sv['spec_curve']['ok']}.\n")
    # B8.2
    w('## B8.2 seasonality_calendar-H4: CPI and FOMC terms, and an event guard (F-VOL; guard F-SLEEVE)\n')
    w('Dummies of the target day; 1-day RV5; pass: p < 0.05/3 and gain > 0 in S1 and in S2 (D-B8-5).\n')
    w('| dummy | event rows | window | n | QLIKE ref | QLIKE arm | gain | DM | p |'); w('|---|---|---|---|---|---|---|---|---|')
    for a in ('cpi', 'fomc', 'fomc_next'):
        r = R[f'B8.2-{a}']
        for ww, cc in r['cells'].items():
            w(f"| {a} | {r['n_event_rows']} | {ww} | {cc.get('n')} | {f4(cc.get('qlike_ref'))} | {f4(cc.get('qlike_arm'))} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} |")
    w('\nS3 (2025-12-09..2026-12-08): ' + '; '.join(f"{a} gain {f4(R[f'B8.2-{a}']['s3'].get('gain'))} (DM t {f4(R[f'B8.2-{a}']['s3'].get('dm'), 2)})" for a in ('cpi', 'fomc', 'fomc_next')) + '.\n')
    w('Own-factor reading (never decides): ' + '; '.join(f"{a}: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in R[f'B8.2-{a}']['own_factor_reading'].items()) for a in ('cpi', 'fomc', 'fomc_next')) + '.\n')
    if not g.get('run', True): w(f"**Event guard:** {g['note']}. Registered and recorded as not run (status archived with the reason, as B3.2-Mstar); it does not count in N (it never ran).\n")
    else:
        w(f"**Event guard:** events {g['events']}, blocked bar share {f4(g['blocked_bar_share'])}, lots ungated {g['lots']['ungated']} / guard {g['lots']['guard']}.\n")
        w('| window | n | CVaR guard | CVaR ungated | dCVaR | p | t | MaxDD guard | MaxDD ungated | P&L diff lower 95% | margin | SPA p (lib p) | DSR |'); w('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for ww, cc in g['cells'].items():
            if cc.get('ok'): w(f"| {ww} | {cc['n']} | {f4(cc['cvar_guard'])} | {f4(cc['cvar_ungated'])} | {f4(cc['dcvar'])} | {fp(cc['dcvar_p'])} | {f4(cc['dcvar_t'], 2)} | {f4(cc['maxdd_guard'])} | {f4(cc['maxdd_ungated'])} | {f4(cc['pnl_diff_lb95'])} | {f4(cc['pnl_margin'])} | {fp(cc['spa_p'])} ({fp(cc.get('spa_p_lib'))}) | {f4(cc['dsr'], 3)} |")
        w('')
    for a in ('cpi', 'fomc', 'fomc_next'):
        sv = R[f'B8.2-{a}'].get('survivor')
        if sv: w(f"Survivor checks for {a}: placebo q95 {sv['placebo']['q95']}, real {sv['placebo']['real']}, ok {sv['placebo']['ok']}; specification curve share positive {f4(sv['spec_curve']['share_positive'], 2)}, ok {sv['spec_curve']['ok']}.\n")
    # B8.3
    w('## B8.3 seasonality_calendar-H16V: NYSE-holiday and DST-aware US-session terms (F-VOL)\n')
    r = R['B8.3-holiday']; hc = r['holiday_check']
    w(f"**(1) Next-day NYSE closure dummy** (daily HAR; {r['n_event_rows']} closure target days on the rows). Closure list check against the published lists as recalled (D-B8-6): rule + special closures 2016-2026 {hc['rule_plus_special_2016_2026']} days, recalled list {hc['published_recalled']}, identical {hc['match']} (only in the rule list: {hc['only_rule']}; only in the recalled list: {hc['only_published']}).\n")
    w('| window | n | QLIKE ref | QLIKE arm | gain | DM | p |'); w('|---|---|---|---|---|---|---|')
    for ww, cc in r['cells'].items(): w(f"| {ww} | {cc.get('n')} | {f4(cc.get('qlike_ref'))} | {f4(cc.get('qlike_arm'))} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} |")
    pl = r['placebo']; w(f"\nPseudo-holiday placebo ({pl['draws']} sets): 95th percentile of the post-sample gain {f4(pl['q95'])}, median {f4(pl['q50'])}; share of placebo gains >= the real gain {f4(pl['share_ge_real'], 3)}.")
    mc = r['matched_contrast']; w('Matched-date contrast (descriptive): mean log RV5 on closures minus same-month same-weekday open weekdays: ' + ', '.join(f"{k} {f4(v['mean_log_rv5_diff'])} (SE {f4(v['se'])}, {v['n']} closures)" for k, v in mc.items()) + '.')
    w(f"S3: gain {f4(r['s3'].get('gain'))} (DM t {f4(r['s3'].get('dm'), 2)}). Own-factor reading: " + ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.\n')
    r = R['B8.3-dst']
    w(f"**(2) Hour-of-day terms in New York time vs UTC** (hourly RV, next hour; DM on daily means; the zoneinfo New York hour equals the DST rule: {r['ny_hour_rule_matches_zoneinfo']}).\n")
    w('| window | hours | days | QLIKE ref (UTC) | QLIKE arm (NY) | gain | DM | p |'); w('|---|---|---|---|---|---|---|---|')
    for ww, cc in r['cells'].items(): w(f"| {ww} | {cc.get('n')} | {cc.get('n_days')} | {f4(cc.get('qlike_ref'))} | {f4(cc.get('qlike_arm'))} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} |")
    pl = r['placebo']; w(f"\nDST-like placebo ({pl['draws']} calendars): 95th percentile of the post-sample gain {f4(pl['q95'])}, median {f4(pl['q50'])}; share >= real {f4(pl['share_ge_real'], 3)}. S3: gain {f4(r['s3'].get('gain'))} (DM t {f4(r['s3'].get('dm'), 2)}). Own-factor reading: " +
      ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.\n')
    for a in ('B8.3-holiday', 'B8.3-dst', 'B8.4-intraday-1h', 'B8.4-intraday-6h'):
        sv = R[a].get('survivor', {})
        if 'spec_curve' in sv: w(f"Specification curve for {a} (2.11 d): {sv['spec_curve']}.\n")
    # B8.4
    w('## B8.4 books_crypto-H13V: signed USDT-peg stress (F-VOL; tail F-CRASH)\n')
    w('USDT price p = Bitstamp BTCUSD / Binance BTCUSDT (D-B8-1); premium = max(p - 1, 0), discount = max(1 - p, 0), daily median. A sub-period counts if at 1 and 7 days the gain is >= 2% and the Holm (2 terms) p < 0.05 (D-B8-9).\n')
    w('| arm | sub-period | h | n | gain | DM | p | Holm (2) p | counts |'); w('|---|---|---|---|---|---|---|---|---|')
    for a in ('premium', 'discount'):
        r = R[f'B8.4-{a}']
        for ww in W84:
            for h in (1, 7):
                cc = r['cells'][f'{ww}_h{h}']; cnt = r['conditions'].get(f'{ww}_counts_both_horizons')
                w(f"| {a} | {ww} | {h} | {cc.get('n')} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} | {fp(cc.get('holm2'))} | {cnt if h == 1 else ''} |")
    for a in ('premium', 'discount'):
        r = R[f'B8.4-{a}']
        w(f"\n{a}: days with a non-zero term on the rows {r['rows_nonzero']}; 1-day-only reading (never decides): counting {r['reading_1day_only']['counting']}, met {r['reading_1day_only']['met']}; S3 (to 2026-11-30) gain h1 {f4(r['s3_h1'].get('gain'))} / h7 {f4(r['s3_h7'].get('gain'))}.")
    w('')
    w('**Intraday arms** (basis change over the past 1 h / 6 h as a regressor of the next 1 h / 6 h RV; DM on daily means; Holm over the 2 horizons per half; D-B8-10).\n')
    w('| arm | window | hours | gain | DM | p | Holm (2) p |'); w('|---|---|---|---|---|---|---|')
    for hz in ('1h', '6h'):
        r = R[f'B8.4-intraday-{hz}']
        for ww, cc in list(r['cells'].items()) + [('pooled 2018-2025', r['pool'])]:
            w(f"| {hz} | {ww} | {cc.get('n')} | {f4(cc.get('gain'))} | {f4(cc.get('dm'), 2)} | {fp(cc.get('p'))} | {fp(cc.get('holm2'))} |")
    for hz in ('1h', '6h'):
        r = R[f'B8.4-intraday-{hz}']; pl = r['placebo']
        w(f"\n{hz}: placebo around 2024-01-11 ({pl['draws']} draws): q95 {f4(pl['q95'])}, median {f4(pl['q50'])}, share >= real {f4(pl['share_ge_real'], 3)}; pre-ETF gain {f4(r['cells_pre_ETF'].get('gain'))} (DM {f4(r['cells_pre_ETF'].get('dm'), 2)}), post-ETF gain {f4(r['cells_post_ETF'].get('gain'))} (DM {f4(r['cells_post_ETF'].get('dm'), 2)}); S3 gain {f4(r['s3'].get('gain'))}; non-zero share of the regressor {f4(r['nonzero_share'], 3)}. Own-factor reading: " +
          ', '.join(f"{k} {f4(v.get('gain'))} / {f4(v.get('dm'), 2)}" for k, v in r['own_factor_reading'].items()) + '.')
    t = R['B8.4-tail']
    w(f"\n**Tail arm** (discount > 1% on day t; event: 7-day return < -15%; {t['window'][0]}..{t['window'][1]}; D-B8-11): condition days {t['condition_days']} in {t.get('clusters')} clusters, events {t['events']}, expected {f4(t['expected'], 3)}, ratio {f4(t['ratio'], 3)} "
      f"(95% cluster CI {f4(t['ci95'][0], 3)}..{f4(t['ci95'][1], 3)}), exact Poisson lower bound of the count {f4(t.get('poisson_lower95'), 3)}, bootstrap p (ratio <= 1) {fp(t['boot_p_le_1'])}; window-rate ratio {f4(t.get('ratio_window_rate'), 3)} (condition rate {f4(t.get('cond_rate'), 4)} vs window rate {f4(t.get('window_rate'), 4)}). "
      f"Event dates: {t['dates_events'] or 'none'}. Borderline set of the tail event on condition days (+-0.25 points of -15%): {t['borderline_tail_event'] or 'none'}; registry F7 borderline days (L.1 fail branch) in the window {t['registry_F7_borderline'].get('in_window')}, on condition days {t['registry_F7_borderline'].get('on_condition_days')}. "
      f"Literal-formula reference (BTCUSDT / BTCUSD < 0.99; never decides): {t['literal_formula_reference']}. S3 (to 2026-11-30): {t['s3']} ({'kill applies' if t['s3_applicable'] else 'S3 kill not applicable'}).\n")
    # deviations
    w('## Deviations and interpretations (2.14)\n')
    for k, title, txt in DEVIATIONS: w(f'- **{k} {title}.** {txt}')
    w('')
    # trials
    w('## Trial records (2.9)\n')
    keys = d['keys']; rows = []
    try:
        for ln in open(os.path.join(lib.OUT, 'trials.jsonl')):
            x = json.loads(ln)
            if x.get('key', '').split('|rerun')[0] in set(keys.values()) or (x.get('kind') == 'vault_open' and x.get('name', '').endswith(' B8')): rows.append(x)
    except Exception: pass
    if not d['real']: rows = []
    w('| time (UTC) | kind | family | name | status | sr | n | key (first 16) | note |'); w('|---|---|---|---|---|---|---|---|---|')
    for x in rows: w(f"| {x.get('t')} | {x.get('kind')} | {x.get('family')} | {x.get('name', '')[:60]} | {x.get('status')} | {x.get('sr', '')} | {x.get('n', '')} | {x.get('key', '')[:16]} | {x.get('note', '')[:120]} |")
    w('\nEvery arm was registered before the run (status registered) and updated after it (ran, then passed or failed, with sr = its decision t (the smallest DM t over its required cells; the guard: the dCVaR t; the tail: log ratio) and n = scored origins); the event guard, which did not run, got an archived line with the reason (as B3.2-Mstar). The 5 V0.06 test 6 trials (B8.1 seen) are in trials.BACKFILL and batch L\'s earlier-trial lines and were not registered again.\n')
    w('## Files\n')
    w('- research_V0.11/b8_addons.py (all of B8, the report writer included)\n- out/B8/B8.json (every number), out/B8/RESULTS_B8.md, out/B8/run_log.txt, out/B8/B8_daily_forecasts_h1.csv.gz (har5_cal_bc and the daily add-on models at 1 day), out/B8/B8_hourly_forecasts.csv.gz (the intraday reference and the hourly arms)')
    open(os.path.join(outdir, 'RESULTS_B8.md'), 'w').write('\n'.join(L) + '\n')
    return os.path.join(outdir, 'RESULTS_B8.md')

def synthetic_b5(D):
    """development only: 5-minute bars for the guard replay from the synthetic daily closes (random walk inside the day)"""
    idx = pd.date_range(T('2018-01-01 00:05'), T('2026-12-09'), freq='5min'); rng = np.random.default_rng(5)
    c = 10000 * np.exp(np.cumsum(.002 * rng.standard_normal(len(idx))))
    b5 = pd.DataFrame(dict(open=c, high=c * 1.001, low=c * .999, close=c, volume=1.), index=idx)
    vol5 = np.full(len(idx), .03)
    return b5, vol5

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['dev', 'real', 'report'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--force', default='')
    ap.add_argument('--fast', action='store_true')
    a = ap.parse_args()
    if a.mode == 'dev':
        if a.fast: PL_DATES, PL_SHIFT, NB = 20, 10, 200
        with lib.temp_register():
            run(real=False, seed=a.seed, force_survivor=[x for x in a.force.split(',') if x])
    elif a.mode == 'report':
        print(report())
    else:
        run(real=True)
