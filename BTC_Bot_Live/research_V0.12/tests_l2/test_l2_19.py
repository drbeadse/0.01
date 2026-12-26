"""L2-19 (PREREG-2 section 3): every acceptance test of a time-indexed function checks time stamps and units, and a meta-check that each
time-indexed lib function has a test at four index resolutions (s, ms, us, ns). A10b is in test_r1 (L2-3).

The meta-check: (1) every lib function that touches time (l2scan.time_touching: a time token in its code, or, since the L2 fix round
of R1, a parameter named in time_registry.TIME_PARAMS) is classified in time_registry.REGISTRY, and every entry names an existing
function; (1b) the parameter scan finds the date-passing functions the token scan missed (before/after); (2) every 'four' function has a
registered four-resolution test that passes at all four units with equal outputs; (3) a 'source' function has no time parameter; (3b) a
'via' function's time parameters reach only its four-tested helpers (positional or keyword arguments; helpers of another module named
with their module); (4) 'engine' functions are listed as DEFERRED; (5) the lint is clean.
This file also holds the four-resolution tests of the time-indexed functions that no R1 item tests (synthetic fixtures; downloads
replaced by local fixture files; the store by l2t.FakeStore).

Run: python3 -I tests_l2/test_l2_19.py   (from research_V0.12; no network)."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, datetime as dt, glob, io, json, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403
import l2t, l2scan, time_registry as TR
import lib, lib_stats as LS, lib_engine as LE, lib_power as LP
import test_r1             # registers R1's four-resolution tests (nothing runs on import)
import test_r3             # registers R3's four-resolution tests (L2-20: frame28, phase_grid; nothing runs on import)
import test_r4             # registers R4's four-resolution tests (L2-15, L2-21, L2-22, L2-23; nothing runs on import)

UTC = dt.timezone.utc
def epoch(*a): return int(dt.datetime(*a, tzinfo=UTC).timestamp())

@contextlib.contextmanager
def patch(obj, name, value):
    old = getattr(obj, name); setattr(obj, name, value)
    try: yield
    finally: setattr(obj, name, old)

def TS(x, unit, tz='UTC'):
    t = pd.Timestamp(x).as_unit(unit)
    return t.tz_localize(tz) if tz else t

def days_index(n, day0, unit):
    return pd.date_range(day0, periods=n, freq='D', tz='UTC').as_unit(unit)

# ------------------------------------------------------------------ loaders over the fake store
@four_units('lib.minutes', 'lib.binance_minutes', 'lib._alt_frame')
def fu_minutes(unit):
    M = l2t.synth_minutes('2024-09-29', 3, missing=(5, 6)); A = {k: v for k, v in M.items() if k != 'flag'}
    with use_store(FakeStore(m1=M, alt={'binance': A})):
        m = lib.minutes(TS('2024-09-30 06:00', unit), TS('2024-10-01 12:00', unit, 'Asia/Tokyo'))     # Tokyo noon = 03:00 UTC: store day 2024-10-01 excluded
        b = lib.binance_minutes(TS('2024-09-29', unit, None), TS('2024-09-30', unit))
    assert str(m.index.tz) == 'UTC' and lib.epoch_s(m.index)[0] == epoch(2024, 9, 30) and np.all(np.diff(lib.epoch_s(m.index)) == 60)
    assert len(m) == 1440 and len(b) == 1438 and lib.epoch_s(b.index)[5] == epoch(2024, 9, 29, 0, 7)       # two missing minutes
    return [m, b]

@four_units('lib.daily_close')
def fu_daily_close(unit):
    M = l2t.synth_minutes('2024-09-29', 3)
    with use_store(FakeStore(m1=M)):
        e = lib.daily_close('engine', TS('2024-09-30 12:00', unit)); u = lib.daily_close('utc0', TS('2024-10-01', unit, 'America/New_York'))
    # engine convention: the minutes stamped D 00:01 .. D+1 00:00 are day D, so the first minute (2024-09-29 00:00) closes day 2024-09-28
    assert list(lib.epoch_s(e.index)) == [epoch(2024, 9, 28), epoch(2024, 9, 29), epoch(2024, 9, 30)] and e.values.tolist() == [M['c'][0], M['c'][1440], M['c'][2880]]
    assert list(lib.epoch_s(u.index)) == [epoch(2024, 9, 29), epoch(2024, 9, 30), epoch(2024, 10, 1)]      # New York midnight = 04:00 UTC
    return [e, u]

@four_units('lib.rv5_daily')
def fu_rv5(unit):
    M = l2t.synth_minutes('2024-09-27', 5); d = os.path.join(l2t.TMPD, f'rv5_{unit}'); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, lib.rv_cache_name('rv5'))        # L2 fix round of R3 (S3 guard): rv5_s2.csv without an open vault, rv5.csv with one
    if os.path.exists(p): os.remove(p)
    with use_store(FakeStore(m1=M)), patch(lib, 'CACHE', d):
        a = lib.rv5_daily(TS('2024-09-30', unit)); b = lib.rv5_daily(TS('2024-09-30 03:00', unit, 'Asia/Jerusalem'))   # computed, then read back (same UTC instant)
    assert a.index.equals(b.index) and np.array_equal(a.rv5.values, b.rv5.values)
    assert list(lib.epoch_s(a.index)) == [epoch(2024, 9, 28), epoch(2024, 9, 29), epoch(2024, 9, 30)], list(lib.epoch_s(a.index))   # 2024-09-27 has no previous close
    os.remove(p)
    return a

# ------------------------------------------------------------------ calendar helpers
@four_units('lib._months')
def fu_months(unit):
    r = [lib._months(TS('2024-11-20', unit), TS('2025-02-03', unit)), lib._months(TS('2024-11-20', unit, None), TS('2025-02-03', unit, 'Asia/Tokyo')),
         lib._months(TS('2024-12-01 05:00', unit, 'Asia/Tokyo'), TS('2025-01-31 22:00', unit, 'America/New_York'))]   # UTC: 2024-11-30 20:00 .. 2025-02-01 03:00
    assert r[0] == ['2024-11', '2024-12', '2025-01', '2025-02'] and r[0] == r[1] and r[2] == r[0], r[2]
    return r

@four_units('lib.quarterly_contracts', 'lib.front_quarter')
def fu_quarterly(unit):
    q = lib.quarterly_contracts('cm', TS('2024-01-01', unit), TS('2024-12-31', unit))
    f = [lib.front_quarter(TS('2024-03-20', unit)), lib.front_quarter(TS('2024-03-20', unit, None)), lib.front_quarter(TS('2024-03-22 09:00', unit, 'Asia/Tokyo')),
         lib.front_quarter(TS('2024-03-22 08:00', unit))]
    assert q[0] == ('BTCUSD_240329', pd.Timestamp('2024-03-29 08:00', tz='UTC')) and f[0] == f[1] == f[2] and f[0][0] == 'BTCUSD_240329' and f[3][0] == 'BTCUSD_240628'   # roll 7 days before expiry
    return [q, f]

@four_units('lib_power.days')
def fu_days(unit):
    r = [LP.days(TS('2022-01-01', unit), TS('2025-12-08', unit)), LP.days(TS('2022-01-01', unit, None), TS('2025-12-08 23:00', unit, 'Asia/Tokyo'))]
    assert r[0] == 1438 and r[1] == 1438
    return r

@four_units('lib_stats.date_clusters')
def fu_date_clusters(unit):
    d = pd.DatetimeIndex(['2020-01-01', '2020-01-20', '2020-03-15', '2020-03-01', '2021-01-01'], tz='UTC').as_unit(unit)
    ids = LS.date_clusters(d, 30); assert ids.tolist() == [0, 0, 1, 1, 2], ids
    return ids

# ------------------------------------------------------------------ downloads over local fixture files (no network)
def kline_zip(path, month, us=False):
    t0 = pd.Timestamp(month + '-01', tz='UTC'); n = (t0 + pd.offsets.MonthEnd(0)).day; rows = []
    for k in range(n):
        ot = lib.epoch_ms(t0 + pd.Timedelta(days=k)) * (1000 if us else 1)
        rows.append(f'{ot},{100 + k},{101 + k},{99 + k},{100.5 + k},{10},{ot + 86399999},{1000},{5},{4},{400},0')
    with zipfile.ZipFile(path, 'w') as z: z.writestr('k.csv', '\n'.join(rows) + '\n')
    return path

@four_units('lib.binance_klines')
def fu_binance_klines(unit):
    d = os.path.join(l2t.TMPD, 'klines'); os.makedirs(d, exist_ok=True); seen = []
    def fake_dl(url, name=None, **k):
        m = name.rsplit('_', 1)[1][:7]; seen.append(m); return kline_zip(os.path.join(d, f'{unit}_{m}.zip'), m, us=m >= '2025-01')
    with patch(lib, 'dl', fake_dl):
        x = lib.binance_klines('TESTUSDT', '1d', 'spot', TS('2024-11-15', unit), TS('2025-01-10', unit, 'Asia/Tokyo'))
    assert seen == ['2024-11', '2024-12', '2025-01'] and x.asset_id.nunique() == 1
    assert lib.epoch_s(x.index)[0] == epoch(2024, 11, 1) and np.all(np.diff(lib.epoch_s(x.index)) == 86400)    # ms and us files agree
    return x

@four_units('lib.quarterly_klines')
def fu_quarterly_klines(unit):
    calls = []
    def fake(sym, interval, market, a, b):
        calls.append((sym, a, b)); return pd.DataFrame({'close': [1.]}, index=pd.DatetimeIndex([pd.Timestamp(a, tz='UTC')]))
    with patch(lib, 'binance_klines', fake): out = lib.quarterly_klines('cm', '1d', TS('2024-01-01', unit), TS('2024-07-01', unit))
    assert calls[0] == ('BTCUSD_240329', '2023-09-11', '2024-03-29')
    return [calls, sorted(out)]

@four_units('lib.bvol')
def fu_bvol(unit):
    seen = []
    def fake_dl(url, name=None, **k): seen.append(name); raise FileNotFoundError(url)
    with patch(lib, 'dl', fake_dl): x = lib.bvol('BTCBVOLUSDT', TS('2024-01-30', unit), TS('2024-02-02', unit))
    assert len(x) == 0 and seen == [f'bvol_BTCBVOLUSDT_{d}.zip' for d in ('2024-01-30', '2024-01-31', '2024-02-01', '2024-02-02')]
    return seen

@four_units('lib.deribit_dvol')
def fu_deribit(unit):
    d = os.path.join(l2t.TMPD, 'deribit'); os.makedirs(d, exist_ok=True); urls = []
    def fake_dl(url, name=None, **k):
        urls.append(url); p = os.path.join(d, f'{unit}_{len(urls)}.json'); t = epoch(2024, 1, 1) * 1000
        json.dump(dict(result=dict(data=[[t + 3600000 * i, 50, 51, 49, 50.5] for i in range(3)], continuation=None)), open(p, 'w')); return p
    with patch(lib, 'dl', fake_dl): x = lib.deribit_dvol('3600', TS('2024-01-01', unit), TS('2024-01-02', unit, 'Asia/Tokyo'))
    a = epoch(2024, 1, 1) * 1000; b = (epoch(2024, 1, 2) - 9 * 3600 + 86400) * 1000           # end: Tokyo midnight of 2024-01-02 plus one day
    assert f'start_timestamp={a}&end_timestamp={b}&' in urls[0] and lib.epoch_s(x.index)[1] == epoch(2024, 1, 1, 1), urls[0]
    return [urls, x]

@four_units('lib.cex_trades')
def fu_cex_trades(unit):
    d = os.path.join(l2t.TMPD, 'cextr'); os.makedirs(d, exist_ok=True); posts = []
    def fake_dl(url, name=None, post=None, **k):
        posts.append(post); p = os.path.join(d, f'{unit}_{len(posts)}.json')
        tr = [] if len(posts) > 1 else [dict(tradeId=i, dateISO=f'2024-10-01T00:0{i}:00.250Z', price='60000', amount='0.01') for i in range(3)]
        json.dump(dict(data=dict(trades=tr)), open(p, 'w')); return p
    with patch(lib, 'dl', fake_dl): x = lib.cex_trades(TS('2024-10-01', unit), TS('2024-10-02', unit, 'America/New_York'))
    assert posts[0]['fromDateISO'] == '2024-10-01T00:00:00Z' and posts[1]['fromDateISO'] == '2024-10-01T00:02:00.250000Z' and len(x) == 3
    return [posts, list(x.tradeId)]

@four_units('lib.hl_funding')
def fu_hl(unit):
    d = os.path.join(l2t.TMPD, 'hl'); os.makedirs(d, exist_ok=True); posts = []
    def fake_dl(url, name=None, post=None, **k):
        posts.append(post); p = os.path.join(d, f'{unit}_{len(posts)}.json'); t0 = post['startTime']
        json.dump([] if len(posts) > 1 else [dict(time=t0 + 3600000 * i, fundingRate='0.0001') for i in range(3)], open(p, 'w')); return p
    with patch(lib, 'dl', fake_dl): s = lib.hl_funding(TS('2024-01-01', unit), TS('2024-02-01', unit))
    assert posts[0]['startTime'] == epoch(2024, 1, 1) * 1000 and len(s) == 3 and lib.epoch_s(s.index)[0] == epoch(2024, 1, 1)
    return [posts, s]

def t_klines_stamps(R):
    def f():
        d = os.path.join(l2t.TMPD, 'klines'); os.makedirs(d, exist_ok=True)
        a = lib._klines_frame(lib._zip_rows(kline_zip(os.path.join(d, 'ms.zip'), '2024-12'), header=False))
        b = lib._klines_frame(lib._zip_rows(kline_zip(os.path.join(d, 'us.zip'), '2024-12', us=True), header=False))
        ok = a.index.equals(b.index) and lib.epoch_s(a.index)[0] == epoch(2024, 12, 1) and str(a.index.tz) == 'UTC'
        return ok, f'millisecond and microsecond open times give the same UTC day stamps: {ok}'
    R.run('klines-stamps', 'lib._klines_frame stamps (a source function: ms and us open times)', f)

# ------------------------------------------------------------------ label closure and scoring windows
@four_units('lib.closed_pairs', 'lib.check_origins', 'lib._scored', 'lib_stats._closed')
def fu_closure(unit):
    o = pd.date_range('2024-01-01', periods=40, freq='D', tz='UTC').as_unit(unit)
    m = lib.closed_pairs(TS('2024-01-20', unit), o, 7); m2 = LS._closed(o, 7, TS('2024-01-20', 'ns', 'Asia/Tokyo').tz_convert('Asia/Tokyo'))
    assert int(m.sum()) == 13 and m[12] and not m[13] and np.array_equal(m, lib.closed_pairs(TS('2024-01-20', 'ns'), o, 7))
    ok = lib.check_origins(o[:30], 7, TS('2024-02-07', unit))
    try: lib.check_origins(o, 7, TS('2024-02-07', unit)); raised = False
    except ValueError: raised = True
    s = pd.Series(np.arange(40.), index=o); sc = lib._scored(s, (TS('2024-01-05', unit), TS('2024-02-01', unit)), 7)
    assert ok and raised and lib.epoch_s(sc.index)[0] == epoch(2024, 1, 5) and lib.epoch_s(sc.index)[-1] == epoch(2024, 1, 25)
    return [m, m2, sc]

def wf_data(unit, n=400):
    rg = l2t.rngs(1)[0]; o = pd.date_range('2023-01-01', periods=n, freq='D', tz='UTC').as_unit(unit)
    X = rg.standard_normal((n, 2)); y = (X[:, 0] + .5 * rg.standard_normal(n) > 0).astype(float); r = X @ np.array([.3, -.2]) + .1 * rg.standard_normal(n)
    refits = pd.date_range('2023-04-01', periods=9, freq='MS', tz='UTC').as_unit(unit)
    return o, X, y, r, refits

@four_units('lib_stats.wf_ols', 'lib_stats.wf_logit', 'lib_stats.wf_platt', 'lib_stats.wf_isotonic', 'lib_stats.wf_base_rate', 'lib_stats.wf_quantile_pool')
def fu_wf(unit):
    o, X, y, r, refits = wf_data(unit)
    p = 1 / (1 + np.exp(-X[:, 0]))
    out = [LS._wf_ols(o, X, r, 1, refits, smear=True), LS._wf_logit(o, X, y, 1, refits), LS._wf_platt(o, p, y, 1, refits), LS._wf_isotonic(o, p, y, 1, refits),
           LS._wf_base_rate(o, y, 5), LS._wf_quantile_pool(o, r, 5, .05)]
    assert np.isnan(out[0][0][:90]).all() and np.isfinite(out[0][0][90:]).all()          # nothing before the first refit, 2023-04-01 = day 90
    assert np.isnan(out[4][4]) and np.isfinite(out[4][5])                                  # base rate: origin 0's 5-day horizon is closed at origin 5
    return out

# ------------------------------------------------------------------ the HAR benchmark, sigma-hat, crash registry
class FakeMG:
    SPEC = dict(start='2024-03-01', refit_rows=30, min_train=60)
    @staticmethod
    def features(D, cal):
        return pd.DataFrame({'lrv': np.log(D.rv), 'l5': np.log(D.rv.rolling(5).mean()), 'l22': np.log(D.rv.rolling(22).mean())}, index=D.index)
    @staticmethod
    def target(D, h):
        now = D.rv.rolling(h).apply(lambda v: np.sqrt(np.sum(v ** 2)), raw=True); return np.log(now.shift(-h)), now * 0 + 1, now

def rv_frame(unit, n=330):
    i = np.arange(n); idx = pd.date_range('2024-01-01', periods=n, freq='D', tz='UTC').as_unit(unit)
    rv5 = (.02 * (1 + .3 * np.sin(i / 9.) + .2 * np.cos(i / 4.))) ** 2
    return pd.DataFrame(dict(rv5=rv5, c=60000 * (1 + .001 * i), n5=288), index=idx)

@four_units('lib._har_benchmark')
def fu_har(unit):
    R5 = rv_frame(unit); real_snap = lib.snap
    with patch(lib, 'rv5_daily', lambda day1=None: R5), patch(lib, 'snap', lambda name: FakeMG if name == 'magnitude' else real_snap(name)):
        a = lib._har_benchmark(1, 'rv5', True, True, start=TS('2024-02-01', unit)); b = lib._har_benchmark(1, 'rv5', True, True)
    assert lib.epoch_s(a.index)[0] == epoch(2024, 2, 1) and lib.epoch_s(b.index)[0] == epoch(2024, 3, 1)
    return [a, b]

def close_series(unit, n=700):
    i = np.arange(n); return pd.Series(60000 * np.exp(np.cumsum(.03 * np.sin(i / 3.) * np.cos(i / 17.))), index=pd.date_range('2023-01-01', periods=n, freq='D', tz='UTC').as_unit(unit), name='close')

@four_units('lib.ewma_sigma', 'lib.sigma_hat', 'lib.crash_events', 'lib.crash_registry', 'lib.trailing_sigma')
def fu_sigma_crash(unit):
    c = close_series(unit); har = pd.DataFrame(dict(var_bc=np.full(200, 4e-4)), index=c.index[400:600])
    e = lib.ewma_sigma(c); s, sw = lib.sigma_hat(c, har); ce = lib.crash_events(c); cr = lib.crash_registry(c); ts = lib.trailing_sigma(c)
    assert e.index.equals(c.index) and sw == pd.Timestamp('2024-02-05', tz='UTC') and np.allclose(s[s.index >= sw].values[:200], .02)
    assert cr.index.equals(c.index) and lib.epoch_s(cr.index)[0] == epoch(2023, 1, 1)
    assert ts.index.equals(c.index) and np.isnan(ts.iloc[254]) and np.isfinite(ts.iloc[255])          # 255 returns from row 1: first value at row 255
    return [e, s, sw, ce, cr, ts]

# ------------------------------------------------------------------ lib_engine (fake inputs; never the real engine)
class FakeP:
    def __init__(self, b, C): self.b = b; self.C = C

@contextlib.contextmanager
def fake_inputs(unit, nd=5):
    idx = pd.date_range('2024-01-01', periods=nd, freq='D', tz='UTC').as_unit(unit)
    bars = pd.date_range('2024-01-01 00:05', periods=nd * 288, freq='5min', tz='UTC').as_unit(unit)
    day = np.repeat(np.arange(nd), 288); C = 60000 + np.arange(nd * 288, dtype=float)
    I = dict(idx=idx, day=day, newday=np.r_[True, day[1:] != day[:-1]])
    saved = dict(LE._IN); LE._IN.clear(); LE._IN.update(I=I, P=FakeP(pd.DataFrame(index=bars), C))
    try: yield I
    finally: LE._IN.clear(); LE._IN.update(saved)

@four_units('lib_engine.deposit_bars', 'lib_engine.engine_close', 'lib_engine.bar_of_day', 'lib_engine._bm_bars', 'lib_engine.daily_value')
def fu_engine_misc(unit):
    with fake_inputs(unit) as I:
        dep = LE.deposit_bars([(TS('2024-01-02', unit), 85.), (TS('2024-01-03 09:00', unit, 'Asia/Tokyo'), 10.)])
        ec = LE.engine_close(TS('2024-01-04', unit))
        s = pd.Series([1., 0., 1., 1., 0.], index=pd.date_range('2024-01-01', periods=5, freq='D', tz='UTC').as_unit('s' if unit != 's' else 'ns'))
        bod = LE.bar_of_day(s, I); bm = LE._bm_bars(dict(bid_mask=s), I, len(I['day']))
    k = np.flatnonzero(dep); assert k.tolist() == [288, 576] and dep[288] == 85. and dep[576] == 10., k.tolist()      # the first bar at or after ts + 5 minutes
    assert len(ec) == 4 and lib.epoch_s(ec.index)[-1] == epoch(2024, 1, 4) and ec.iloc[0] == 60000 + 287
    assert np.isnan(bod[0]) and bod[288] == 1. and bod[288 * 2] == 0. and bm[288] == 0. and bm[0] == 1.
    r = dict(days=pd.DataFrame(dict(value=np.arange(5.)), index=pd.date_range('2024-01-01', periods=5, freq='D', tz='UTC').as_unit(unit)))
    dv = LE.daily_value(r, TS('2024-01-03', unit, 'Europe/London'))
    assert len(dv) == 3
    return [dep, ec, bod, bm, dv]

@four_units('lib_engine.build_benchmarks')
def fu_build_benchmarks(unit):
    d = os.path.join(l2t.TMPD, f'bench_{unit}'); os.makedirs(d, exist_ok=True)
    idx = pd.date_range('2013-12-30', periods=10, freq='D', tz='UTC').as_unit(unit); c = pd.Series(np.arange(10.) + 100, index=idx)
    fake_run = lambda *a, **k: dict(days=pd.DataFrame(dict(value=np.ones(3))), L=None)
    with patch(LE, 'run', fake_run), patch(LE, 'engine_close', lambda end=None: c), patch(lib, 'CACHE', d):
        out = LE.build_benchmarks('k', start=TS('2014-01-01', unit), capitals=(85.,), costs=('cex0',))
        hold = pd.read_pickle(out[('hold', 85., 'none')])['days'].value
    assert lib.epoch_s(hold.index)[0] == epoch(2014, 1, 1) and hold.iloc[0] == 85. and len(hold) == 8
    return [sorted(os.path.basename(p) for p in out.values()), hold]

@four_units('lib_engine.MinuteData.idx')
def fu_minutedata(unit):
    M = l2t.synth_minutes('2024-09-29', 2)
    with use_store(FakeStore(m1=M)): D = LE.MinuteData('2024-09-29', '2024-10-01')
    r = [D.idx(TS('2024-09-29', unit)), D.idx(TS('2024-09-30 00:30', unit)), D.idx(TS('2024-09-30 09:30', unit, 'Asia/Tokyo'))]
    assert r == [0, 1470, 1470]
    return r

@four_units('lib_engine._harvest_sleeve')
def fu_harvest(unit):
    n = 288 * 4; i = np.arange(n); px = 60000 * (1 + .02 * np.sin(i / 50.))
    b5 = pd.DataFrame(dict(high=px * 1.001, low=px * .999, close=px, volume=np.full(n, 5.)), index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC').as_unit(unit))
    r = LE._harvest_sleeve(b5, np.full(n, .02), np.ones(n, bool), 1000., fee=0., N=4)
    assert r['day'][0] == 0 and r['day'][287] == 0 and r['day'][288] == 1 and int(r['day'][-1]) == 3     # the bar stamped 00:00 closes the day before
    return [r['eq'], r['day'], r['ev']]


@four_units('lib_engine.vp_align')
def fu_vp_align(unit):
    vp = pd.Series([.1, .2, .3, .4], index=pd.date_range('2024-01-01', periods=4, freq='D', tz='UTC').as_unit(unit))
    out = [LE.vp_align(vp, pd.date_range('2023-12-31', periods=6, freq='D', tz='UTC').as_unit(u)) for u in ('s', 'ns')]
    for o in out: assert np.isnan(o.iloc[0]) and o.iloc[1:5].tolist() == [.1, .2, .3, .4] and np.isnan(o.iloc[5])
    return out

# ------------------------------------------------------------------ the engine's start argument and the benchmark file names (L2 fix round of R1)
# The verifier found that lib_engine._run, _run_short, _rangebid_pair, bench, bench_path and MinuteData.__init__ take explicit date
# parameters but were neither classified nor tested (the token scan missed them), and that two fail for a Timestamp start: the frozen
# engine converts start with pd.Timestamp(start, tz='UTC'), which raises on a tz-aware Timestamp, and bench_path wrote str(start) into
# the cache key. The engine itself is never run here: inputs() and the engine entry points are replaced by fakes that apply the frozen
# engine's own conversion (frozen/reverse_bot_v7.py simulate; reverse_bot_v5.py Prep.E5) to the start they receive.
def frozen_ts(start):
    return pd.Timestamp(start, tz='UTC')                 # the frozen engine's conversion of its start argument, verbatim

@contextlib.contextmanager
def fake_engine():
    seen = []
    def sim(**k):
        st = k['start']; seen.append((st, frozen_ts(st))); return dict(days=pd.DataFrame(dict(value=[1.])), L=None)
    B = dict(I=dict(idx=pd.DatetimeIndex([], tz='UTC')), P=None, trips={'cex0': None}, RF=pd.Series([0.]), F=None, FUND=None)
    with patch(LE, 'inputs', lambda: B), patch(LE, 'SIMX', lambda X, I, **k: sim(**k)), patch(LE.W7, 'simulate', lambda I, **k: sim(**k)), \
         patch(LE, 'SIMI', lambda X, pO, pV, DH, I, **k: sim(**k)), patch(LE, 'short_bars', lambda: dict(PO=None, PV=None, DH=None, ZERO=None)):
        yield seen

def engine_starts(unit):
    """the same instant, 2014-01-01 00:00 UTC, as a UTC stamp, a Tokyo stamp, a tz-naive stamp, a New York stamp and V0.11's date string"""
    return [TS('2014-01-01', unit), TS('2014-01-01 09:00', unit, 'Asia/Tokyo'), TS('2014-01-01', unit, None), TS('2013-12-31 19:00', unit, 'America/New_York'), '2014-01-01']

def check_seen(seen):
    want = frozen_ts('2014-01-01')
    assert all(ts == want and ts.unit == want.unit and str(ts.tz) == 'UTC' for _, ts in seen), [(st, str(ts), ts.unit) for st, ts in seen]
    assert len({st for st, _ in seen}) == 1, sorted({st for st, _ in seen})
    return [(st, lib.epoch_s(ts), ts.unit) for st, ts in seen]

@four_units('lib_engine._run', 'lib_engine._engine_start')
def fu_run_start(unit):
    with fake_engine() as seen:
        for s0 in engine_starts(unit):
            LE._run('cex0', capital=85., start=s0); LE._run('cex0', capital=85., start=s0, frozen=True)
    return check_seen(seen)

@four_units('lib_engine._run_short')
def fu_run_short_start(unit):
    with fake_engine() as seen:
        for s0 in engine_starts(unit): LE._run_short(np.zeros(4), 'cex0', start=s0)
    return check_seen(seen)

@four_units('lib_engine.bench_path', 'lib_engine._start_key')
def fu_bench_path(unit):
    names = [os.path.basename(LE.bench_path('V7', 85., 'cex0', s0)) for s0 in engine_starts(unit)]
    assert names == ['bench_V7_85_cex0_2014-01-01.pkl'] * 5, names                   # V0.11's file name for the date string
    odd = os.path.basename(LE.bench_path('V7', 85., 'cex0', TS('2014-01-01 06:30', unit)))
    assert odd == 'bench_V7_85_cex0_2014-01-01T063000.pkl', odd
    return names + [odd]

def t_engine_start(R):
    def f():
        before = {}
        for u in UNITS:
            try: frozen_ts(TS('2014-01-01', u)); before[u] = 'no exception'
            except Exception as e: before[u] = type(e).__name__
        old_bp = l2t.v011_func('lib_engine.py', 'bench_path', dict(os=os, lib=lib))
        bp_before = os.path.basename(old_bp('V7', 85., 'cex0', TS('2014-01-01', 'ns')))
        bp_after = os.path.basename(LE.bench_path('V7', 85., 'cex0', TS('2014-01-01', 'ns')))
        same = all(frozen_ts(LE._engine_start(s0)) == frozen_ts(s0) and frozen_ts(LE._engine_start(s0)).unit == frozen_ts(s0).unit
                   for s0 in ('2012-01-01', '2014-01-01', '2018-01-01', '2020-01-01', '2022-01-01', '2025-12-08'))
        r = l2t.run_four(['lib_engine._run', 'lib_engine._run_short', 'lib_engine.bench_path']); ok = all(eq for v in r.values() for _, _, eq in v)
        good = all(v == 'ValueError' for v in before.values()) and bp_before != bp_after and bp_after == 'bench_V7_85_cex0_2014-01-01.pkl' and same and ok
        return good, (f"the frozen engine's pd.Timestamp(start, tz='UTC') on a tz-aware start, which V0.11's _run passed on: {before}; after: _run and "
                      f"_run_short hand the engine the same UTC instant for UTC, Tokyo, naive and New York stamps at four units ({ok}); bench_path for a "
                      f"Timestamp start: before {bp_before!r}, after {bp_after!r}; for V0.11's date strings the engine's own Timestamp is unchanged (same instant and resolution) {same}")
    R.run('L2-19-engine-start', "lib_engine's date parameters (start of _run, _run_short, bench_path): one UTC instant at four resolutions and any zone", f)

# ------------------------------------------------------------------ the meta-check
PARAM_FOUND = ('lib_engine._run', 'lib_engine._run_short', 'lib_engine._rangebid_pair', 'lib_engine.bench', 'lib_engine.bench_path', 'lib_engine.MinuteData.__init__')

def meta(R):
    tt = l2scan.time_touching(); allf = set(l2scan.all_functions()); reg = TR.REGISTRY
    uncls = sorted(set(tt) - set(reg)); stale = sorted(set(reg) - allf)
    R.check('L2-19-classified', not uncls and not stale, 'every time-touching lib function is classified (four / via / source / engine / none) and no entry is stale',
            f'{len(tt)} time-touching functions of {len(allf)}; classified {len(set(tt) & set(reg))}; unclassified {uncls}; stale {stale}')
    tok = l2scan.time_touching(params=()); by_param = sorted(set(tt) - set(tok))
    missed_before = [n for n in PARAM_FOUND if n not in tok]; found_after = [n for n in PARAM_FOUND if n in tt and n in reg]
    R.check('L2-19-params', list(missed_before) == list(PARAM_FOUND) and list(found_after) == list(PARAM_FOUND),
            'functions with a time-named parameter count as time-touching (the token scan alone missed those that only pass a date on)',
            f'token scan alone (before): {len(tok)} functions, missing {missed_before}; with the parameter scan (after): {len(tt)}, added {len(by_param)} ({by_param}), all classified {not uncls}')
    # last fix round (finding A-7 of the re-check): a parameter name that reads like a time is known, as a time input or as none
    names = {}
    for p in l2scan.lib_files():
        for name, node, _ in l2scan.functions(p):
            for a in l2scan.param_names(node): names.setdefault(a, []).append(name)
    timey = {a for a in names if TR.TIME_NAME.search(a)}; unknown = {a: names[a] for a in sorted(timey - TR.TIME_PARAMS - set(TR.NOT_TIME))}
    gone = sorted(set(TR.NOT_TIME) - set(names)); both = sorted(set(TR.NOT_TIME) & TR.TIME_PARAMS)
    before = {'day0', 'day1', 'start', 'end', 'ts', 't_refit', 'origins', 'refits', 'dates', 'window', 'window_end', 'deps', 'close', 'series', 'series_by_day', 'b5', 'idx', 'index', 'day', 'vp'}
    scale = 'lib_engine.scale_fn'; missed = scale not in l2scan.time_touching(params=before); now = scale in tt and reg.get(scale, ('',))[0] == 'via'
    R.check('L2-19-names', not unknown and not gone and not both and missed and now,
            'every lib parameter whose name reads like a time is in TIME_PARAMS or, with its reason, in NOT_TIME; scale_fn(m_daily) is found and classified',
            f'{len(names)} parameter names, {len(timey)} read like a time: {len(timey & TR.TIME_PARAMS)} are time inputs, {len(timey & set(TR.NOT_TIME))} are reviewed as none; unknown {unknown}; '
            f"stale {gone}; in both lists {both}; lib_engine.scale_fn missed by the first version's list (before) {missed}, classified 'via' bar_of_day now {now}")
    four = sorted(n for n, (c, *_) in reg.items() if c == 'four')
    res = l2t.run_four()
    missing = [n for n in four if n not in res]
    failing = {n: [(t, per) for t, per, eq in res[n] if not eq] for n in four if n in res and not all(eq for _, _, eq in res[n])}
    R.check('L2-19-four', not missing and not failing, 'each time-indexed lib function has a test at four index resolutions (s, ms, us, ns), passing with equal outputs',
            f'{len(four)} time-indexed functions, {len({t for n in four if n in res for t, _, _ in res[n]})} four-resolution tests; without a test {missing}; failing {failing}')
    bad_src = []
    for p in l2scan.lib_files():
        for name, node, _ in l2scan.functions(p):
            if reg.get(name, ('',))[0] == 'source':
                args = {a.arg for a in node.args.args + node.args.kwonlyargs}
                if args & TR.TIME_PARAMS: bad_src.append((name, sorted(args & TR.TIME_PARAMS)))
    R.check('L2-19-source', not bad_src, "every 'source' function takes no time parameter", f'{sum(v[0] == "source" for v in reg.values())} source functions; with a time parameter {bad_src}')
    via_bad = []; nvia = 0
    for p in l2scan.lib_files():
        for name, node, _ in l2scan.functions(p):
            ent = reg.get(name)
            if not ent or ent[0] != 'via': continue
            nvia += 1; parents = {}
            for par in ast.walk(node):
                for ch in ast.iter_child_nodes(par): parents[ch] = par
            mod = name.split('.')[0]
            for prm, helpers in ent[2].items():
                # a helper of the same module is named bare ('_run'), one of another module with its module ('lib.minutes') (fix round)
                quals = [h if '.' in h else f'{mod}.{h}' for h in helpers]
                if any(reg.get(q, ('',))[0] != 'four' for q in quals): via_bad.append((name, prm, 'helper not four')); continue
                for nd in ast.walk(node):
                    if isinstance(nd, ast.Name) and nd.id == prm and isinstance(nd.ctx, ast.Load):
                        up = parents.get(nd)
                        ok_none = isinstance(up, ast.Compare) and up.left is nd and all(isinstance(o, (ast.Is, ast.IsNot)) for o in up.ops) and all(isinstance(c, ast.Constant) and c.value is None for c in up.comparators)
                        call = up if isinstance(up, ast.Call) and nd in up.args else (parents.get(up) if isinstance(up, ast.keyword) and up.value is nd else None)
                        f = call.func if isinstance(call, ast.Call) else None
                        ok_call = False
                        for q in quals:
                            hm, hf = q.rsplit('.', 1)
                            if hm == mod and ((isinstance(f, ast.Name) and f.id == hf) or (isinstance(f, ast.Attribute) and f.attr == hf and isinstance(f.value, ast.Name) and f.value.id in ('self', mod))): ok_call = True
                            if hm != mod and isinstance(f, ast.Attribute) and f.attr == hf and isinstance(f.value, ast.Name) and f.value.id == hm: ok_call = True
                        if not (ok_none or ok_call): via_bad.append((name, prm, nd.lineno))
    R.check('L2-19-via', not via_bad, "every 'via' function's time parameters reach only its four-tested helpers (syntax-tree check)", f'{nvia} via functions; violations {via_bad}')
    eng = sorted(n for n, (c, *_) in reg.items() if c == 'engine')
    for n in eng: R.deferred(f'L2-19-engine:{n}', f'{n}: four-resolution test', reg[n][1] + '; covered when the regression of the engine checks runs (A1-A10, L2-14, L2-15)')
    a10b = 'def a10b' in open(os.path.join(l2t.T_DIR, 'test_r1.py')).read()
    R.check('L2-19-A10b', a10b, 'A10b exists as an acceptance test (test_r1.a10b; it runs once the snapshot exists)', '')
    hits = l2scan.lint(); R.check('L2-19-lint', not hits, 'the time-unit lint is clean', f'{len(hits)} hits')


def main():
    R = Results('L2-19')
    t_klines_stamps(R)
    t_engine_start(R)
    meta(R)
    R.save('test_l2_19')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main())
