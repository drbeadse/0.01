"""research_V0.11 shared library (batch L of PREREG.md, section 3). Core, loaders, daily frames, crash registry, synthetic series and the
synthetic replay book live here; the engine is in lib_engine.py and the statistics in lib_stats.py (PREREG allows the split). The power
table of L.11 is lib_power.py. `lib.<name>` forwards to those modules for names it does not define itself.

Rules this file enforces (PREREG 2.1, 2.3, 2.9, 2.13):
  * the store is opened read-only (sqlite uri mode=ro through histstore.Store(..., ro=True)); frozen/ is only read; app/ is never
    imported: every bot module comes from the batch-L snapshot in cache/app_snapshot (A8);
  * every backtest and forecast-evaluation entry point needs a registered trial key (Register.require, A6): the engine and sleeve
    backtests of lib_engine, har_benchmark() and scored() here, and the fits, tests and comparisons of lib_stats (lib_stats.GUARDED_NAMES);
    lib.GUARDED lists them all, and check_snapshot() refuses a batch script that calls their unguarded _<name> versions (audit_raw_calls);
  * every walk-forward fit uses closed_pairs() (label closure, 2.3 rule 2; A7) and every scorer checks origins <= window_end - H (rule 1);
  * downloads only from the allowed public hosts, logged in out/downloads.jsonl (URL, UTC time, bytes, SHA-256).
No git, no network except dl(); nothing here places an order."""
import os, sys, json, hashlib, time, importlib, importlib.util, io, zipfile, urllib.request, urllib.parse, datetime as _dt
sys.dont_write_bytecode = True                     # never write __pycache__ into frozen/ (read-only by rule)
import numpy as np, pandas as pd

# ------------------------------------------------------------------ 1. paths, windows, seeds (PREREG 2.1, 2.3, 2.8)
ROOT = '/home/user/0.01/BTC_Bot_Live'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')
SNAP = os.path.join(CACHE, 'app_snapshot')
SNAP_TESTS = os.path.join(CACHE, 'tests_snapshot')
FROZEN = os.path.join(ROOT, 'frozen')
SCRATCH = '/tmp/claude-0/s/396923183262/scratchpad'
DLCACHE = os.path.join(SCRATCH, 'r2data')          # downloads (untrusted public data; workflow rule; PREREG 2.1 names cache/: deviation D-L1)
NOTES = '/home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו'
for _d in (OUT, CACHE, DLCACHE): os.makedirs(_d, exist_ok=True)

def T(x): return pd.Timestamp(x, tz='UTC')

# the windows of 2.3 (inclusive dates)
S0 = (T('2011-08-18'), T('2013-12-31'))
S1 = (T('2014-01-01'), T('2021-12-31'))
S2 = (T('2022-01-01'), T('2025-12-08'))
S3 = (T('2025-12-09'), T('2026-12-08'))
S3Q = (T('2025-12-09'), T('2026-12-09'))           # quote data
FV0 = T('2026-12-13')
LAST_FULL = T('2026-12-08')                        # last complete UTC day of the minute store used for outcomes
WINDOWS = {
    'standard': dict(S0=S0, S1=S1, S2=S2, S3=S3),
    'binance_minutes': dict(S1=(T('2017-08-17'), T('2021-12-31')), S2=S2, S3=S3),
    'binance_deriv': dict(S1=(T('2020-09-01'), T('2023-06-30')), S2=(T('2023-07-01'), T('2025-12-08')), S3=S3),
    'short_leg': dict(S1=(T('2020-01-01'), T('2021-12-31')), S2=S2, stress=(T('2018-01-01'), T('2019-12-31')), S3=S3),
    'dvol': dict(S1=(T('2021-03-24'), T('2023-12-31')), S2=(T('2024-01-01'), T('2025-12-08')), S3=S3),
    'bvol': dict(S1=(T('2023-06-20'), T('2024-09-30')), S2=(T('2024-10-01'), T('2025-12-08')), S3=S3),
    'coinmetrics': dict(S1=S1, S2=S2, S3=(T('2025-12-09'), T('2026-05-23'))),
    'cex': dict(fit=(T('2024-09-30'), T('2025-06-30')), held=(T('2025-07-01'), T('2025-12-08')), S3=S3Q, slice=(T('2026-11-21'), T('2026-12-09'))),
    'fvol': dict(S1=(T('2018-01-01'), T('2021-12-31')), S2=S2, S3=S3),
}
SEED0 = 20261216
def seed_of(entry_number): return SEED0 + int(entry_number)

# ------------------------------------------------------------------ the batch-L snapshot of app/ (2.1, A8)
SNAP_MODULES = ('atomicio', 'cexapi', 'consent', 'execlearn', 'execution', 'harvest', 'histfetch', 'histstore', 'livebot', 'macro', 'magnitude',
                'replayvenue', 'tf28', 'trials')
SNAP_FILES = tuple(os.path.join(SNAP, m + '.py') for m in SNAP_MODULES) + (os.path.join(SNAP_TESTS, 'test_v81_harvest.py'),)

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()

def snapshot_hashes():
    return {os.path.relpath(p, HERE): sha256_file(p) for p in SNAP_FILES}

def check_snapshot():
    """A8: the snapshot's files hash to out/app_snapshot.sha256; every batch calls this before it runs."""
    want = {}
    with open(os.path.join(OUT, 'app_snapshot.sha256')) as f:
        for ln in f:
            if ln.strip(): h, p = ln.split(None, 1); want[p.strip()] = h
    have = snapshot_hashes()
    bad = sorted(p for p in set(want) | set(have) if want.get(p) != have.get(p))
    if bad: raise RuntimeError(f'app snapshot differs from out/app_snapshot.sha256: {bad}')
    audit_raw_calls()                              # the running batch script must not bypass the trial wrapper (2.9; batch L fix round)
    return True

def _snap_path():
    # the snapshot first; app/ must never be importable from research code
    app = os.path.join(ROOT, 'app')
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != app]
    if SNAP not in sys.path: sys.path.insert(0, SNAP)

def snap(name):
    """import a bot module from the snapshot (never from app/)"""
    _snap_path()
    if name in sys.modules:
        m = sys.modules[name]
        if not os.path.abspath(getattr(m, '__file__', '')).startswith(SNAP): raise RuntimeError(f'{name} was imported from outside the snapshot: {m.__file__}')
        return m
    m = importlib.import_module(name)
    if not os.path.abspath(m.__file__).startswith(SNAP): raise RuntimeError(f'{name} resolved outside the snapshot: {m.__file__}')
    return m

def check_prereg():
    want = open(os.path.join(OUT, 'prereg.sha256')).read().split()[0]
    have = sha256_file(os.path.join(HERE, 'PREREG.md'))
    if want != have: raise RuntimeError('PREREG.md changed since its hash was written')
    return have

# ------------------------------------------------------------------ the trial wrapper (2.9, A6; ported from research_V0.06/r_v006.py::count_vault)
class UnregisteredTrial(RuntimeError): pass

class Register:
    """the research register out/trials.jsonl, written through trials.Trials exactly as research_V0.06/r_v006.py::count_vault does"""
    def __init__(self, path=None):
        TR = snap('trials'); self.TR = TR
        self.T = TR.Trials(OUT); self.T.path = path or os.path.join(OUT, 'trials.jsonl'); self.T._rows = None

    @staticmethod
    def make_key(config, window, code_files=()):
        h = hashlib.sha256(); h.update(json.dumps(config, sort_keys=True, default=str).encode()); h.update(json.dumps([str(w) for w in (window or ())]).encode())
        for p in sorted(set(code_files or ())): h.update(sha256_file(p).encode())
        return h.hexdigest()

    def register(self, family, name, config, window, code_files=(), kind='test', note=None):
        k = self.make_key(dict(config, family=family, name=name), window, code_files)
        old = [r for r in self.T.rows() if r.get('key', '').split('|rerun')[0] == k and r.get('status') == 'registered']
        if old:   # a rerun with the same key is registered again (kind variant, note rerun), so reruns are counted
            self.T.add('variant', family, name, 'research', status='registered', key=f'{k}|rerun{len(old)}', note='rerun')
        else:
            self.T.add(kind, family, name, 'research', status='registered', key=k, note=note)
        return k

    def known(self, key):
        return any(r.get('key', '').split('|rerun')[0] == key and r.get('status') == 'registered' for r in self.T.rows())

    def require(self, key):
        if key is None or not self.known(key): raise UnregisteredTrial(f'no registered trial for key {key!r}: register the arm before running it (PREREG 2.9)')
        return key

    def update(self, key, status, sr=None, n=None, note=None):
        """a status line (ran, passed, failed) under the trial's own key, so trials.count() counts the trial once"""
        r0 = next(r for r in self.T.rows() if r.get('key', '').split('|rerun')[0] == key and r.get('status') == 'registered')
        return self.T.add(r0['kind'], r0['family'], r0['name'], 'research', status=status, sr=sr, n=n, note=note, key=key)

    def vault_open(self, batch):
        return self.T.add('vault_open', 'vault_2025', f'vault opened: research_V0.11 {batch}', 'research', status='ran', key=f'vault_open|research_V0.11|{batch}')

_REG = None
def register():
    global _REG
    if _REG is None: _REG = Register()
    return _REG

GUARDED = {}                                       # 'module.name' -> the guarded entry point (filled as lib, lib_engine and lib_stats load)

def guarded(fn):
    """wrap a backtest or forecast-evaluation entry point: it refuses to run without a registered key (methodology-R7, A6)"""
    def w(*a, key=None, **k):
        register().require(key); return fn(*a, **k)
    w.__name__ = fn.__name__; w.__doc__ = fn.__doc__; w.__wrapped__ = fn; w.guarded = True
    GUARDED[f'{fn.__module__}.{fn.__name__.lstrip("_")}'] = w
    return w

def all_guarded():
    """every guarded entry point of lib, lib_engine and lib_stats (imports the two modules so that their wrappers are registered)"""
    importlib.import_module('lib_engine'); importlib.import_module('lib_stats')
    return dict(GUARDED)

class temp_register:
    """a throw-away register (scratch) for unit tests and for development on synthetic series (2.13); never for a run on real data"""
    def __enter__(self):
        import tempfile
        global _REG
        d = os.path.join(SCRATCH, 'rL'); os.makedirs(d, exist_ok=True); self.dir = tempfile.mkdtemp(prefix='rv011_tmpreg_', dir=d)
        self.old = _REG; _REG = Register(os.path.join(self.dir, 'trials.jsonl')); return _REG
    def __exit__(self, *exc):
        global _REG
        _REG = self.old
        import shutil; shutil.rmtree(self.dir, ignore_errors=True)
        return False

# files of batch L itself that may use the unguarded implementations: the lib modules, the power table's synthetic worlds and the unit
# tests of the lib (b_L.py is audited like any batch script)
AUDIT_EXEMPT = ('lib.py', 'lib_engine.py', 'lib_stats.py', 'lib_power.py', 'test_lib.py')

def raw_names():
    return {'_' + n.split('.', 1)[1] for n in all_guarded()}

def audit_raw_calls(path=None, force=False):
    """refuse a batch script that bypasses the trial wrapper: any attribute access or import of an unguarded _<name> of a guarded entry
    point, any use of __wrapped__, or of lib_stats.RAW. path None = the running script (__main__), when it lives in research_V0.11.
    Returns the list of findings (empty) or raises UnregisteredTrial."""
    import ast
    if path is None:
        m = sys.modules.get('__main__'); path = getattr(m, '__file__', None)
        if not path: return []
    path = os.path.abspath(path)
    if not force and (os.path.dirname(path) != HERE or os.path.basename(path) in AUDIT_EXEMPT): return []
    raw = raw_names(); bad = []
    tree = ast.parse(open(path, encoding='utf-8').read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and (node.attr in raw or node.attr in ('__wrapped__', 'RAW')):
            bad.append(f'line {node.lineno}: .{node.attr}')
        elif isinstance(node, ast.ImportFrom) and node.module in ('lib', 'lib_engine', 'lib_stats'):
            bad += [f'line {node.lineno}: from {node.module} import {a.name}' for a in node.names if a.name in raw or a.name == '*']
    if bad: raise UnregisteredTrial(f'{os.path.basename(path)} bypasses the trial wrapper (PREREG 2.9): ' + '; '.join(bad[:10]))
    return bad

# ------------------------------------------------------------------ the logged download helper (2.1)
ALLOWED_HOSTS = ('data.binance.vision', 'www.bitstamp.net', 'trade.cex.io', 'fred.stlouisfed.org', 'www.deribit.com', 'api.hyperliquid.xyz',
                 'futures.kraken.com', 'www.okx.com')
_DL_BYTES = [0]
DL_BUDGET = 3 * 1024 ** 3

def dl(url, name=None, post=None, refresh=False, timeout=120):
    """download a public file once into DLCACHE (untrusted data: parsed, never executed); log URL, UTC time, bytes and SHA-256"""
    host = urllib.parse.urlparse(url).hostname
    if host not in ALLOWED_HOSTS: raise RuntimeError(f'host not allowed: {host}')
    name = name or hashlib.sha256((url + json.dumps(post or {})).encode()).hexdigest()[:24] + '_' + os.path.basename(urllib.parse.urlparse(url).path)[:60]
    p = os.path.join(DLCACHE, host, name)
    if os.path.exists(p) and not refresh: return p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    data = None if post is None else json.dumps(post).encode()
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'} if data else {})   # urllib's default User-Agent (FRED refuses unknown ones)
    last = None
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r: b = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404: raise FileNotFoundError(url)
            last = e; time.sleep(2 + 3 * k)
        except Exception as e:
            last = e; time.sleep(2 + 3 * k)
    else: raise RuntimeError(f'download failed: {url}: {last}')
    _DL_BYTES[0] += len(b)
    if _DL_BYTES[0] > DL_BUDGET: raise RuntimeError('download budget of this batch exceeded')
    with open(p + '.tmp', 'wb') as f: f.write(b)
    os.replace(p + '.tmp', p)
    with open(os.path.join(OUT, 'downloads.jsonl'), 'a') as f:
        f.write(json.dumps(dict(url=url, post=post, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), bytes=len(b), sha256=sha256_bytes(b), file=os.path.relpath(p, DLCACHE))) + '\n')
    return p

# ------------------------------------------------------------------ 2. loaders of 2.1
_STORE = None
def store():
    global _STORE
    if _STORE is None:
        H = snap('histstore'); _STORE = H.Store(H.path_of(ROOT), ro=True)
    return _STORE

def _day(x):
    if x is None: return None
    if isinstance(x, (int, np.integer)): return int(x)
    return int(pd.Timestamp(x).tz_localize(None).normalize().value // 86400_000_000_000) if pd.Timestamp(x).tzinfo else int(pd.Timestamp(x).normalize().value // 86400_000_000_000)

def minutes(day0=None, day1=None, frame=True):
    """Bitstamp minutes [day0, day1) from Store.m1(): o h l c, volume in BTC, flag (0 traded, 1 zero-volume, 2 repaired, 3 live).
    Flag-1 minutes are kept for prices; trade-based features must drop them (2.1). Port of goal_research/vol_core/common.py::minutes."""
    M = store().m1(_day(day0), _day(day1))
    if not frame: return M
    idx = pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True)
    m = pd.DataFrame({'open': M['o'].astype('float64'), 'high': M['h'].astype('float64'), 'low': M['l'].astype('float64'), 'close': M['c'].astype('float64'),
                      'volume': M['vs'].astype('float64') / 1e8, 'flag': M['flag'].astype('int8')}, index=idx)
    return m[~m.index.duplicated(keep='last')].sort_index()

def _alt_frame(src, day0=None, day1=None):
    A = store().alt(src, _day(day0), _day(day1))
    idx = pd.to_datetime(A['em'].astype('int64') * 60, unit='s', utc=True)
    return pd.DataFrame({'open': A['o'], 'high': A['h'], 'low': A['l'], 'close': A['c'], 'volume': A['vs'].astype('float64') / 1e8}, index=idx)

def binance_minutes(day0=None, day1=None):
    """Binance BTCUSDT 1-minute OHLC + volume, 2017-08-17 to 2026-11-30 (Store.alt('binance'))"""
    return _alt_frame('binance', day0, day1)

def cex_quotes(day0=None, day1=None):
    """CEX.IO best bid and ask by minute (2024-09-30 to 2026-12-09): bid, ask (minute closes), mid, half-spread (fraction of mid) and
    staleness (minutes since the last change of either side). Port of goal_research/zero_fee_edge/load.py::cex."""
    b = _alt_frame('cex_bid', day0, day1); a = _alt_frame('cex_ask', day0, day1)
    j = b[['close']].rename(columns={'close': 'bid'}).join(a[['close']].rename(columns={'close': 'ask'}), how='inner')
    j['mid'] = (j.bid + j.ask) / 2; j['half_spread'] = (j.ask - j.bid) / 2 / j.mid
    ch = (j.bid.diff() != 0) | (j.ask.diff() != 0); ch.iloc[0] = True
    em = (j.index.asi8 // 60_000_000_000).astype(np.int64); last = pd.Series(np.where(ch.values, em, np.nan)).ffill().values
    j['stale_min'] = em - last
    return j

def daily_closes_ext():
    """daily closes before the minutes begin (Coin Metrics), 2010-07-18 to 2011-08-17 (table ext_d1)"""
    d, c = store().daily_closes()
    return pd.Series(c, index=pd.to_datetime(d * 86400, unit='s', utc=True), name='close')

def frame(name, day0=None, day1=None, cols=None):
    return store().frame(name, _day(day0), _day(day1), cols=cols)

def cm(lag_days=1, path=None):
    """frozen/cm_btc.csv (Coin Metrics community daily) with every column shifted by lag_days (a value of day D is first used on D+lag);
    the AssetCompletionTime column is kept unshifted beside it for the point-in-time audit"""
    d = pd.read_csv(path or os.path.join(FROZEN, 'cm_btc.csv'), low_memory=False)
    d['time'] = pd.to_datetime(d['time'], utc=True); d = d.set_index('time').sort_index()
    act = d['AssetCompletionTime'] if 'AssetCompletionTime' in d.columns else None
    x = d.drop(columns=[c for c in ('AssetCompletionTime',) if c in d.columns]).apply(pd.to_numeric, errors='coerce')
    x = x.shift(lag_days, freq='D') if lag_days else x
    if act is not None: x['AssetCompletionTime_raw'] = act.reindex(x.index)
    return x

def rf():
    d = pd.read_csv(os.path.join(FROZEN, 'rf_daily.csv'))
    c0 = d.columns[0]; s = pd.Series(pd.to_numeric(d[d.columns[1]], errors='coerce').values, index=pd.to_datetime(d[c0], utc=True))
    return s.sort_index()

def _zip_rows(path, header=True):
    z = zipfile.ZipFile(path); raw = z.read(z.namelist()[0])
    return pd.read_csv(io.BytesIO(raw), header=0 if header else None)

def funding():
    """Binance BTCUSDT funding (data/research_cache/funding, 2020-01 onward): t (UTC), rate per interval, interval hours"""
    d = os.path.join(ROOT, 'data/research_cache/funding'); parts = []
    for f in sorted(os.listdir(d)):
        x = _zip_rows(os.path.join(d, f))
        parts.append(pd.DataFrame({'t': x.calc_time.astype('int64'), 'rate': x.last_funding_rate.astype(float), 'interval_h': x.funding_interval_hours.astype(float)}))
    x = pd.concat(parts).drop_duplicates('t').sort_values('t')
    x.index = pd.to_datetime(x.t, unit='ms', utc=True); return x

def funding_daily():
    """daily sums of the funding rate by UTC date (the frozen engine's load_funding convention)"""
    f = funding(); return f.rate.resample('1D').sum()

def metrics():
    """Binance BTCUSDT 5-minute metrics rows (open interest, long/short ratios), 2020-09 onward"""
    d = os.path.join(ROOT, 'data/research_cache/metrics'); parts = []
    for f in sorted(os.listdir(d)):
        try: parts.append(_zip_rows(os.path.join(d, f)))
        except Exception: pass
    x = pd.concat(parts, ignore_index=True)
    x['t'] = pd.to_datetime(x.create_time, utc=True); x = x.drop_duplicates('t').sort_values('t').set_index('t')
    return x.drop(columns=['create_time'])

KLINE_COLS = ['open_time', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote', 'ignore']

def _klines_frame(rows):
    x = rows.copy(); x.columns = KLINE_COLS[:x.shape[1]]
    x = x[pd.to_numeric(x.open_time, errors='coerce').notna()].astype({'open_time': 'int64'})
    ot = x.open_time.values; ot = np.where(ot > 10 ** 14, ot // 1000, ot)      # microsecond stamps (2025+ spot files) -> ms
    x.index = pd.to_datetime(ot, unit='ms', utc=True)
    for c in KLINE_COLS[1:6] + KLINE_COLS[7:11]:
        if c in x: x[c] = pd.to_numeric(x[c], errors='coerce')
    return x.drop(columns=[c for c in ('open_time', 'close_time', 'ignore') if c in x]).sort_index()

def premium():
    """Binance BTCUSDT premium-index daily klines (data/research_cache/premium, 2020 onward)"""
    d = os.path.join(ROOT, 'data/research_cache/premium'); parts = []
    for f in sorted(os.listdir(d)): parts.append(_zip_rows(os.path.join(d, f), header=False))
    x = _klines_frame(pd.concat(parts, ignore_index=True)); return x[~x.index.duplicated(keep='last')]

# ---- downloads (L.2): binance klines, quarterly futures, BVOL, DVOL, FRED, CEX.IO trades, venue funding
def _months(start, end):
    a = pd.Timestamp(start).tz_localize(None).to_period('M'); b = pd.Timestamp(end).tz_localize(None).to_period('M')
    return [str(p) for p in pd.period_range(a, b, freq='M')]

def binance_klines(symbol, interval='1d', market='spot', start='2017-08-01', end='2025-12-31', allow_missing=True):
    """monthly zips from data.binance.vision (market: spot, futures/um, futures/cm); keeps number of trades and taker-buy volume.
    Returns the frame with an `asset_id` column: a symbol whose klines have a gap of >= 30 days, or whose price moves by > 90% across a
    gap, starts a new asset id (B10 shared). Missing months are skipped (the symbol may not exist yet)."""
    base = {'spot': 'https://data.binance.vision/data/spot/monthly/klines', 'futures/um': 'https://data.binance.vision/data/futures/um/monthly/klines',
            'futures/cm': 'https://data.binance.vision/data/futures/cm/monthly/klines'}[market]
    parts = []
    for m in _months(start, end):
        url = f'{base}/{symbol}/{interval}/{symbol}-{interval}-{m}.zip'
        try: p = dl(url, name=f'{market.replace("/", "_")}_{symbol}_{interval}_{m}.zip')
        except FileNotFoundError:
            if allow_missing: continue
            raise
        parts.append(_zip_rows(p, header=False))
    if not parts: return pd.DataFrame(columns=KLINE_COLS[1:6] + KLINE_COLS[7:11] + ['asset_id'])
    x = _klines_frame(pd.concat(parts, ignore_index=True)); x = x[~x.index.duplicated(keep='last')]
    return split_assets(x, symbol)

def split_assets(x, symbol):
    """B10 shared: a gap of 30 days or more, or a > 90% price move across a gap, starts a new asset id"""
    if not len(x): x['asset_id'] = []; return x
    gap = x.index.to_series().diff().dt.total_seconds().fillna(0) / 86400
    jump = (x.close / x.close.shift(1) - 1).abs().fillna(0)
    step = float(np.median(np.diff(x.index.asi8)) / 86400e9) if len(x) > 2 else 1.
    new = (gap >= 30) | ((gap > 1.5 * step) & (jump > .9))
    x = x.copy(); x['asset_id'] = [f'{symbol}#{k}' for k in new.cumsum().values]; return x

def quarterly_contracts(kind='cm', start='2020-01-01', end='2026-12-31'):
    """quarterly futures enumeration: coin-margined BTCUSD_YYMMDD ('cm') or USDT-margined BTCUSDT_YYMMDD ('um'); expiry = the last Friday
    of Mar/Jun/Sep/Dec at 08:00 UTC. Returns [(symbol, expiry)]"""
    out = []
    for y in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        for mth in (3, 6, 9, 12):
            d = pd.Timestamp(year=y, month=mth, day=1) + pd.offsets.MonthEnd(0)
            while d.weekday() != 4: d -= pd.Timedelta(days=1)
            exp = T(d.strftime('%Y-%m-%d')) + pd.Timedelta(hours=8)
            if T(start) <= exp <= T(end) + pd.Timedelta(days=200):
                out.append((('BTCUSD_' if kind == 'cm' else 'BTCUSDT_') + d.strftime('%y%m%d'), exp))
    return out

def front_quarter(day, kind='cm', roll_days=7):
    """the front contract by calendar on `day`, rolled 7 days before expiry"""
    day = pd.Timestamp(day); day = day.tz_localize('UTC') if day.tzinfo is None else day
    for s, e in quarterly_contracts(kind, (day - pd.Timedelta(days=200)).strftime('%Y-%m-%d'), (day + pd.Timedelta(days=400)).strftime('%Y-%m-%d')):
        if day < e - pd.Timedelta(days=roll_days): return s, e
    return None, None

def quarterly_klines(kind='cm', interval='1d', start='2020-09-01', end='2025-12-31'):
    """daily klines of every quarterly contract alive in [start, end] (lib enumeration; 2020-09+)"""
    out = {}
    for s, e in quarterly_contracts(kind, start, end):
        if e < T(start): continue
        x = binance_klines(s, interval, 'futures/cm' if kind == 'cm' else 'futures/um', (e - pd.Timedelta(days=200)).strftime('%Y-%m-%d'), min(e, T(end)).strftime('%Y-%m-%d'))
        if len(x): out[s] = (e, x)
    return out

def bvol(symbol='BTCBVOLUSDT', start='2023-06-20', end='2025-12-31'):
    """Binance BVOL index files (daily zips of index ticks, data.binance.vision/data/option/daily/BVOLIndex), from 2023-06-20"""
    parts = []
    for d in pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq='D'):
        ds = d.strftime('%Y-%m-%d'); url = f'https://data.binance.vision/data/option/daily/BVOLIndex/{symbol}/{symbol}-BVOLIndex-{ds}.zip'
        try: p = dl(url, name=f'bvol_{symbol}_{ds}.zip')
        except FileNotFoundError: continue
        parts.append(_zip_rows(p))
    if not parts: return pd.DataFrame()
    x = pd.concat(parts, ignore_index=True)
    tc = [c for c in x.columns if 'time' in c.lower()][0]; x.index = pd.to_datetime(pd.to_numeric(x[tc]), unit='ms', utc=True)
    return x.sort_index()

def deribit_dvol(resolution='3600', start='2021-03-24', end='2025-12-31', currency='BTC'):
    """Deribit public get_volatility_index_data, paged backwards (at most 1,000 rows a call): open/high/low/close of DVOL"""
    a = int(T(start).value // 10 ** 6); b = int((T(end) + pd.Timedelta(days=1)).value // 10 ** 6); rows = {}; end_ = b
    for _ in range(2000):
        url = f'https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={currency}&start_timestamp={a}&end_timestamp={end_}&resolution={resolution}'
        p = dl(url); d = json.load(open(p)).get('result', {})
        data = d.get('data') or []
        for r in data: rows[int(r[0])] = r[1:5]
        cont = d.get('continuation')
        if not data or not cont or int(cont) <= a or int(cont) >= end_: break
        end_ = int(cont)
    x = pd.DataFrame.from_dict(rows, orient='index', columns=['open', 'high', 'low', 'close']).sort_index()
    x.index = pd.to_datetime(x.index, unit='ms', utc=True); return x

def fred(series_id):
    """FRED fredgraph.csv?id=... (US closes; used from the next UTC day, 2.1)"""
    p = dl(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}', name=f'fred_{series_id}.csv')
    x = pd.read_csv(p); dc = x.columns[0]; x.index = pd.to_datetime(x[dc], utc=True)
    return pd.to_numeric(x[x.columns[1]], errors='coerce').rename(series_id)

def cex_trades(day0, day1, pair='BTC-USD'):
    """trade.cex.io public trade history (from 2024-10-01): POST get_trade_history paged by time"""
    out = {}; t = int(T(day0).value // 10 ** 6); t1 = int(T(day1).value // 10 ** 6)
    for _ in range(100000):
        p = dl('https://trade.cex.io/api/spot/rest-public/get_trade_history', post=dict(pair=pair, fromDateISO=pd.Timestamp(t, unit='ms', tz='UTC').isoformat().replace('+00:00', 'Z'), pageSize=1000))
        d = json.load(open(p)); tr = (d.get('data') or {}).get('trades') or []
        if not tr: break
        for x in tr: out[str(x.get('tradeId'))] = x
        nt = max(int(pd.Timestamp(x['dateISO']).value // 10 ** 6) for x in tr)
        if nt <= t or nt >= t1: break
        t = nt
    x = pd.DataFrame(list(out.values()))
    if len(x): x.index = pd.to_datetime(x.dateISO, utc=True); x = x.sort_index(); x = x[x.index < T(day1)]
    return x

def hl_funding(start='2023-05-12', end='2025-12-31'):
    """Hyperliquid BTC funding history (public info endpoint, POST fundingHistory, paged). Port of extra/short_leg_small_venue/code/dl_funding.py"""
    out = {}; t = int(T(start).value // 10 ** 6); t1 = int(T(end).value // 10 ** 6)
    for _ in range(10000):
        p = dl('https://api.hyperliquid.xyz/info', post={'type': 'fundingHistory', 'coin': 'BTC', 'startTime': t})
        d = json.load(open(p))
        if not d: break
        for x in d: out[int(x['time'])] = float(x['fundingRate'])
        nt = max(int(x['time']) for x in d) + 1
        if nt <= t or nt >= t1: break
        t = nt
    s = pd.Series(out).sort_index(); s.index = pd.to_datetime(s.index, unit='ms', utc=True); return s[s.index < T(end)]

def kraken_funding(symbol='PF_XBTUSD'):
    """Kraken Futures public historical funding rates (relativeFundingRate per hour)"""
    p = dl(f'https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={symbol}', name=f'kraken_{symbol}.json')
    r = json.load(open(p)).get('rates', [])
    return pd.Series([x['relativeFundingRate'] for x in r], index=pd.to_datetime([x['timestamp'] for x in r], utc=True)).sort_index()

def okx_funding(inst='BTC-USDT-SWAP'):
    """OKX public funding-rate history: only about the last 3 months exist, so this never feeds a backtest (2.1)"""
    out = {}; after = ''
    for _ in range(40):
        p = dl('https://www.okx.com/api/v5/public/funding-rate-history?instId=' + inst + '&limit=100' + (f'&after={after}' if after else ''))
        d = json.load(open(p)).get('data', [])
        if not d: break
        for x in d: out[int(x['fundingTime'])] = float(x['fundingRate'])
        na = min(int(x['fundingTime']) for x in d)
        if after and na >= int(after): break
        after = str(na)
    s = pd.Series(out).sort_index(); s.index = pd.to_datetime(s.index, unit='ms', utc=True); return s

def okx_lending(ccy='USDT', pages=1000):
    """OKX public savings lending-rate history (hourly, from 2021-12), paged backwards. Port of extra/short_leg_small_venue/code/dl_okx_lend.py"""
    out = {}; after = ''
    for _ in range(pages):
        p = dl(f'https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy={ccy}&limit=100' + (f'&after={after}' if after else ''))
        d = json.load(open(p)).get('data', [])
        if not d: break
        for x in d: out[int(x['ts'])] = (float(x['rate']), float(x['lendingRate']))
        na = min(int(x['ts']) for x in d)
        if after and na >= int(after): break
        after = str(na)
    x = pd.DataFrame.from_dict(out, orient='index', columns=['rate', 'lendingRate']).sort_index(); x.index = pd.to_datetime(x.index, unit='ms', utc=True); return x

# ------------------------------------------------------------------ 3. daily frames (2.2, 2.5)
def daily_close(kind='engine', day1=None):
    """kind 'engine': the close of the last 5-minute bar of the UTC day in the frozen engine's convention (bars right-closed and
    right-labelled, I['day'] of vol_core/lib.py): the minutes stamped D 00:01 .. D+1 00:00 belong to day D, so the close is that of
    the minute stamped D+1 00:00 (the latest minute of that 5-minute bin that exists). kind 'utc0': the close of the last minute stamped
    on day D (the 00:00 UTC close). Ends at LAST_FULL unless day1 is given."""
    M = minutes(frame=False); em = M['em'].astype(np.int64); c = M['c'].astype(np.float64)
    if kind == 'utc0':
        d = em // 1440
    elif kind == 'engine':
        b = (em + 4) // 5 * 5                          # right-closed 5-minute bin label (minutes): a minute stamped hh:m0 is in the bin labelled hh:m0
        d = (b * 60 - 1) // 86400                      # (label - 1 s).floor('D'), as reverse_bot_v3.build
    else: raise ValueError(kind)
    last = np.r_[d[1:] != d[:-1], True]
    s = pd.Series(c[last], index=pd.to_datetime(d[last] * 86400, unit='s', utc=True), name='close')
    end = LAST_FULL if day1 is None else T(day1)
    return s[s.index <= end]

def rv1_daily():
    """magnitude.daily_rv (from the snapshot): per UTC day the last close c and rv = sqrt(sum of squared 1-minute log returns), cached in
    cache/rv1.csv; only complete days up to LAST_FULL"""
    MG = snap('magnitude'); today = _day(LAST_FULL) + 1
    D = MG.daily_rv(store(), cache_path=os.path.join(CACHE, 'rv1.csv'), today_day=today)
    return D[D.index <= LAST_FULL]

def rv5_daily(day1=None):
    """RV5 of 2.2: per UTC day the sum of squared 5-minute log returns from the minute closes sampled every 5 minutes (the last minute
    of each [hh:m0, hh:m5) bin, carried forward over empty bins; the first return of a day from the previous day's last 5-minute close),
    as a variance. Columns: rv5 (variance), c (last 5-minute close), n5 (bins with a minute)."""
    p = os.path.join(CACHE, 'rv5.csv')
    if os.path.exists(p):
        x = pd.read_csv(p, float_precision='round_trip'); x.index = pd.to_datetime(x.day * 86400, unit='s', utc=True)
        x = x.drop(columns=['day'])
        return x[x.index <= (LAST_FULL if day1 is None else T(day1))]
    M = minutes(frame=False); em = M['em'].astype(np.int64); c = M['c'].astype(np.float64)
    k = em // 5; last = np.r_[k[1:] != k[:-1], True]; kb = k[last]; cb = c[last]
    full = np.arange(kb[0], kb[-1] + 1); cf = pd.Series(cb, index=kb).reindex(full).ffill().values
    has = np.isin(full, kb)
    r = np.r_[np.nan, np.diff(np.log(cf))]; day = full * 5 // 1440
    df = pd.DataFrame(dict(day=day, r2=r ** 2, c=cf, has=has))
    g = df.groupby('day').agg(rv5=('r2', lambda v: np.nansum(v)), c=('c', 'last'), n5=('has', 'sum'))
    g = g.iloc[1:]                                      # the first day has no previous close
    g.reset_index().to_csv(p, index=False, float_format='%.17g')
    g.index = pd.to_datetime(g.index * 86400, unit='s', utc=True)
    return g[g.index <= (LAST_FULL if day1 is None else T(day1))]

def closed_pairs(t_refit, origins, horizon, unit='D'):
    """label closure (2.3 rule 2): a boolean mask of the forecast-outcome pairs usable at refit time t_refit. A pair made at origin day o
    (data through the end of o) with horizon H closes at the end of day o + H, known at o + H + 1 day; it is usable iff that is <= the
    refit time, where a refit at the end of day r happens at r + 1 day. So usable iff o + H <= r. Works on day timestamps or integers."""
    o = pd.DatetimeIndex(origins) if not isinstance(origins, (np.ndarray, list)) or (len(origins) and not np.issubdtype(np.asarray(origins).dtype, np.number)) else np.asarray(origins)
    if isinstance(o, pd.DatetimeIndex):
        return np.asarray(o + pd.Timedelta(int(horizon), unit) <= pd.Timestamp(t_refit))
    return np.asarray(o) + horizon <= t_refit

def check_origins(origins, H, window_end, unit='D'):
    """scorer guard (2.3 rule 1): every scored origin must be <= window_end - H; raises otherwise"""
    o = pd.DatetimeIndex(origins); lim = pd.Timestamp(window_end) - pd.Timedelta(int(H), unit)
    if len(o) and o.max() > lim: raise ValueError(f'origin {o.max()} is later than window_end - H = {lim} (2.3 rule 1)')
    return True

def _scored(series, window, H):
    """the part of a per-origin series scored in a window: origins in [window start, window end - H] (guarded as scored(..., key=))"""
    a, b = window; lim = b - pd.Timedelta(int(H), 'D'); s = series[(series.index >= a) & (series.index <= lim)]
    check_origins(s.index, H, b); return s

def _walk_lstsq(Xv, yv, origin_rows, h, refit_rows, min_train, smear):
    """magnitude.walk's level regression (row arithmetic exactly as magnitude.walk: fit on rows [0, i-h), refit every refit_rows rows)"""
    N = len(Xv); pred = np.full(N, np.nan); fac = np.full(N, np.nan); s_ = np.full(N, np.nan); fit_at = np.full(N, -1, np.int64)
    i = min_train; log = []
    while i < N:
        n = i - h
        A = np.c_[np.ones(n), Xv[:n]]; kl = np.isfinite(yv[:n])
        wl = np.linalg.lstsq(A[kl], yv[:n][kl], rcond=None)[0]
        e = yv[:n][kl] - A[kl] @ wl; sm = float(np.mean(np.exp(2 * e))) if smear else 1.; sd = float(np.std(e, ddof=A.shape[1]))
        te = slice(i, min(i + refit_rows, N)); B = np.c_[np.ones(te.stop - te.start), Xv[te]]
        pred[te] = B @ wl; fac[te] = sm; s_[te] = sd; fit_at[te] = i
        log.append(dict(row=i, n=int(kl.sum()), s=sd, smear=sm)); i += refit_rows
    return pred, fac, s_, fit_at, log

def _har_benchmark(h=1, target='rv5', smear=True, cal=True, start=None):
    """the mag_1d_cal spec (magnitude.features(D, cal=True): log rv, log 5- and 22-day means, weekend and Monday terms; least squares on
    the log of the h-day volatility; refit every 90 rows from 730 rows; label-closed by n = i - h; rows from SPEC['start'] = 2016-01-01)
    refitted on `target` ('rv5' or 'rv1'). Returns per origin day: logvol (y-hat), var_unc = exp(2 y-hat) (har5_cal), smear (mean of
    exp(2 e) over the fit's rows), var_bc = var_unc * smear (har5_cal_bc; smear=False gives var_bc = var_unc), s (residual SD of the
    log-vol fit), pred (exp(y-hat), the walk().pred scale), realized (the h-day variance that follows) and fit_row. Port of
    app/magnitude.py::walk (level part), with the Duan correction of PREREG 2.5."""
    MG = snap('magnitude')
    if target == 'rv1': D = rv1_daily()[['c', 'rv']]
    elif target == 'rv5':
        R = rv5_daily(); D = pd.DataFrame(dict(c=R.c, rv=np.sqrt(R.rv5)))
    else: raise ValueError(target)
    D = D[(D.c > 0) & (D.rv > 0)]
    X = MG.features(D, cal); y, thr, now = MG.target(D, h)
    ok = X.notna().all(1) & thr.notna() & (X.index >= T(start or MG.SPEC['start']))
    X, now = X[ok], now[ok]
    ly = np.log(now.shift(-h)).values
    pred, fac, s_, fit_at, log = _walk_lstsq(X.values, ly, None, h, MG.SPEC['refit_rows'], MG.SPEC['min_train'], smear)
    out = pd.DataFrame(dict(logvol=pred, pred=np.exp(pred), var_unc=np.exp(2 * pred), smear=fac, s=s_, fit_row=fit_at), index=X.index)
    out['var_bc'] = out.var_unc * out.smear
    out['realized'] = (now.shift(-h) ** 2).values
    out.attrs['refits'] = log
    return out

scored = guarded(_scored)
har_benchmark = guarded(_har_benchmark)

def ewma_sigma(close, lam=.94):
    """EWMA sigma-hat (lambda 0.94) of daily log returns of the daily close; the value at t uses returns through t (known at the end of t)"""
    r = np.log(close).diff()
    v = np.full(len(r), np.nan); rv = r.values; s2 = np.nan
    for i in range(1, len(rv)):
        if not np.isfinite(rv[i]): v[i] = s2; continue
        s2 = rv[i] ** 2 if not np.isfinite(s2) else lam * s2 + (1 - lam) * rv[i] ** 2
        v[i] = s2
    return pd.Series(np.sqrt(v), index=close.index, name='ewma_sigma')

def sigma_hat(close=None, har=None, key=None):
    """BTC 'HAR sigma-hat' of 2.5: the EWMA sigma-hat before the switch date (the first har5_cal_bc 1-day forecast), the har5_cal_bc
    sigma-hat from it on. The value on origin day t is the forecast for day t+1 made at the end of t. Returns (series, switch date)."""
    close = daily_close('engine') if close is None else close
    har = har_benchmark(1, 'rv5', True, key=key) if har is None else har
    e = ewma_sigma(close); h = np.sqrt(har.var_bc.dropna())
    sw = h.index[0]; s = e.copy(); s[s.index >= sw] = h.reindex(s.index[s.index >= sw]).values
    return s, sw

# ------------------------------------------------------------------ 8. the crash registry (2.7)
EVENTS = dict(E7=dict(kind='vol', k=1.0, H=7), E30=dict(kind='vol', k=1.5, H=30), F7=dict(kind='fixed', thr=-.10, H=7), F30=dict(kind='fixed', thr=-.20, H=30),
              M30=dict(kind='mirror', k=1.5, H=30))

def trailing_sigma(close, rows=365, min_rows=255):
    return np.log(close).diff().rolling(rows, min_periods=min_rows).std()

def crash_events(close, rows=365, min_rows=255, horizon_rows=None):
    """per origin t: m_t(H) (min log return over t+1..t+H), fixed min simple return, the mirror max, the thresholds and the event flags of
    2.7 (NaN where the window runs past the data end or sigma is missing). horizon_rows maps calendar H to rows (trading-day series)."""
    c = close.astype(float); lc = np.log(c.values); n = len(c); sig = trailing_sigma(c, rows, min_rows).values
    out = pd.DataFrame(index=c.index); out['close'] = c.values; out['sigma'] = sig
    for name, e in EVENTS.items():
        H = (horizon_rows or {}).get(e['H'], e['H'])
        mn = np.full(n, np.nan); mx = np.full(n, np.nan)
        if n > H:
            from numpy.lib.stride_tricks import sliding_window_view as swv
            W = swv(lc[1:], H)                          # W[t] = lc[t+1 .. t+H]
            mn[:n - H] = W.min(1) - lc[:n - H]; mx[:n - H] = W.max(1) - lc[:n - H]
        if e['kind'] == 'vol':
            thr = -e['k'] * sig * np.sqrt(H); val = mn
            ev = np.where(np.isfinite(val) & np.isfinite(thr), (val <= thr).astype(float), np.nan)
        elif e['kind'] == 'mirror':
            thr = e['k'] * sig * np.sqrt(H); val = mx
            ev = np.where(np.isfinite(val) & np.isfinite(thr), (val >= thr).astype(float), np.nan)
        else:
            thr = np.full(n, e['thr']); val = np.expm1(mn)
            ev = np.where(np.isfinite(val), (val <= thr).astype(float), np.nan)
        out[name + '_val'] = val; out[name + '_thr'] = thr; out[name] = ev
        out[name + '_border'] = np.where(np.isfinite(val) & np.isfinite(thr), (np.abs(val - thr) <= .0025).astype(float), np.nan)
    return out

def decluster(flag, H):
    """episodes: an event day starting within H days of the previous event day belongs to the same episode (2.7). Returns an int array of
    episode ids (0 = no event) aligned with flag, and the list of (onset index, last event index)."""
    f = np.nan_to_num(np.asarray(flag, float)) > 0; ids = np.zeros(len(f), np.int64); eps = []; last = None
    for t in np.flatnonzero(f):
        if last is None or t - last > H: eps.append([t, t])
        else: eps[-1][1] = t
        ids[t] = len(eps); last = t
    return ids, eps

def crash_registry(close=None):
    """the registry of 2.7 on the engine close (2.2): every origin with its event flags, episode ids and borderline marks"""
    close = daily_close('engine') if close is None else close
    R = crash_events(close)
    for name, e in EVENTS.items():
        ids, _ = decluster(R[name].values, e['H']); R[name + '_ep'] = ids
    R.index.name = 'date'
    return R

# ------------------------------------------------------------------ 9. synthetic series (2.13)
def politis_white_block(x):
    """mean block length of the stationary bootstrap (Politis-White 2004 with the Patton-Politis-White 2009 correction)"""
    from lib_stats import politis_white
    return politis_white(x)

def synthetic(base, n=None, seed=0, k=1, rho=None, mean_block=None, demean=True, floor=10):
    """stationary-bootstrap series of (demeaned) returns of `base` (development data, 2.13; null worlds of D5/D6). With k > 1 and rho,
    k series at a pre-set cross-correlation: x_i = sqrt(rho) z_common + sqrt(1 - rho) z_i, all z drawn by the same stationary bootstrap
    of the standardized base and rescaled to its SD. Returns an array of length n (k == 1) or (k, n)."""
    x = np.asarray(pd.Series(base).dropna(), float); n = len(x) if n is None else int(n)
    mu = x.mean() if demean else 0.; sd = x.std(); z = (x - x.mean()) / sd
    b = max(floor, politis_white_block(x)) if mean_block is None else mean_block
    rng = np.random.default_rng(seed)
    def draw():
        idx = np.empty(n, np.int64); t = 0; p = 1. / b
        while t < n:
            s = rng.integers(len(z)); L = rng.geometric(p); L = min(L, n - t)
            idx[t:t + L] = (s + np.arange(L)) % len(z); t += L
        return z[idx]
    if k == 1: return (draw() * sd + (x.mean() - mu))
    zc = draw() if rho else None
    out = np.empty((k, n))
    for i in range(k):
        zi = draw(); out[i] = (np.sqrt(rho) * zc + np.sqrt(1 - rho) * zi if rho else zi) * sd + (x.mean() - mu)
    return out

# ------------------------------------------------------------------ 12. the synthetic replay book (L.12)
def replay_book(day0, day1, top_qty=.01, level_bp=1., pad_bp=2.2, rows=True):
    """rows for app/replayvenue.py (BOOK_COLS t, bid, ask, bq1, aq1, b1, a1; TRADE_COLS t, l, h, buy, sell): one book row a minute with
    the touch from alt_day CEX.IO best bid and ask (minute closes, 2024-09-30 onward; before that the Bitstamp minute close +- 2.2 bp),
    stamped at the minute's end (when its close is known); top-level sizes 0.01 BTC, the next level 1 bp deeper; one trade row a minute
    from the Bitstamp minute low, high and volume split half to buyers and half to sellers. Queue positions are not realistic: guard
    tests only, never a fill-rate or cost estimate."""
    m = minutes(day0, day1); q = cex_quotes(day0, day1)
    t = (m.index.asi8 // 10 ** 9 + 60).astype(np.int64)
    bid = m.close * (1 - pad_bp * 1e-4); ask = m.close * (1 + pad_bp * 1e-4)
    B = pd.DataFrame(dict(t=t, bid=bid.values, ask=ask.values), index=m.index)
    qi = q.index.intersection(B.index)
    B.loc[qi, 'bid'] = q.loc[qi, 'bid'].values; B.loc[qi, 'ask'] = q.loc[qi, 'ask'].values
    extra = q.index.difference(B.index)                     # quote minutes with no Bitstamp minute
    if len(extra):
        E = pd.DataFrame(dict(t=(extra.asi8 // 10 ** 9 + 60).astype(np.int64), bid=q.loc[extra, 'bid'].values, ask=q.loc[extra, 'ask'].values), index=extra)
        B = pd.concat([B, E]).sort_index()
    B['bq1'] = top_qty; B['aq1'] = top_qty; B['b1'] = B.bid * (1 - level_bp * 1e-4); B['a1'] = B.ask * (1 + level_bp * 1e-4)
    vol = m.volume.where(m.flag != 1, 0.)
    Tr = pd.DataFrame(dict(t=t, l=m.low.values, h=m.high.values, buy=vol.values / 2, sell=vol.values / 2), index=m.index)
    if not rows: return None, None, B, Tr
    book = [tuple(float(v) for v in r) for r in B[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
    trades = [tuple(float(v) for v in r) for r in Tr[['t', 'l', 'h', 'buy', 'sell']].itertuples(index=False)]
    return book, trades, B, Tr

# ------------------------------------------------------------------ forwarding to the other lib modules
def __getattr__(name):
    for mod in ('lib_engine', 'lib_stats', 'lib_power'):
        try: m = importlib.import_module(mod)
        except ImportError: continue
        if hasattr(m, name): return getattr(m, name)
    raise AttributeError(name)
