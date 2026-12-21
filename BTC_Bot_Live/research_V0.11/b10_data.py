"""research_V0.11 batch B10 (PREREG.md section 13): data layer. Downloads (logged by lib.dl in out/downloads.jsonl; untrusted public
data, parsed with pandas/zipfile, never executed), the corrected asset split of B10 shared, the rename joins, the CEX.IO pair list and
Bitstamp ETH/USD. Written before any B10 result existed (PREREG 2.13).

D-B10-3 (lib.split_assets unit bug, the one batch B1 found and fixed as split_assets_b1, D-B1-16): lib takes the median kline step as
median(diff(index.asi8)) / 86400e9, which assumes a nanosecond index; under pandas 3 the kline index is in milliseconds, so the step is
1e-06 days and any > 90% daily move counts as 'across a gap'. split_assets_b10 below is the corrected copy (the step from Timedelta
seconds); lib.py is not edited."""
import os, sys, json, time, threading
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import b10_universe as U

def T(x):
    """lib.T that also accepts tz-aware timestamps"""
    x = pd.Timestamp(x); return x.tz_convert('UTC') if x.tzinfo is not None else x.tz_localize('UTC')
CACHED = os.path.join(lib.CACHE, 'b10')
os.makedirs(CACHED, exist_ok=True)
SPOT = 'https://data.binance.vision/data/spot/monthly/klines'
SPOTD = 'https://data.binance.vision/data/spot/daily/klines'
FIRST_MONTH = '2017-08'
LAST_MONTH = '2026-11'                      # monthly files; 2026-12 (S3's last 8 days) comes from daily files, only when S3 is read
ANCHORS = [f'{y}-{m:02d}' for y in range(2017, 2027) for m in (6, 12) if '2017-12' <= f'{y}-{m:02d}' <= '2026-06']
NTHREADS = 6                                # I/O threads inside one process (the 2-worker-process CPU rule concerns compute)
_LOCK = threading.Lock()
ABSENT_P = os.path.join(CACHED, 'absent.json')

def months(a=FIRST_MONTH, b=LAST_MONTH):
    return [str(p) for p in pd.period_range(pd.Period(a, 'M'), pd.Period(b, 'M'), freq='M')]

def _absent():
    try: return set(json.load(open(ABSENT_P)))
    except Exception: return set()

_ABS = None
def absent():
    global _ABS
    if _ABS is None: _ABS = _absent()
    return _ABS

def save_absent():
    with _LOCK:
        json.dump(sorted(absent()), open(ABSENT_P + '.tmp', 'w')); os.replace(ABSENT_P + '.tmp', ABSENT_P)

def month_url(sym, m): return f'{SPOT}/{sym}/1d/{sym}-1d-{m}.zip'
def month_name(sym, m): return f'spot_{sym}_1d_{m}.zip'
def day_url(sym, d): return f'{SPOTD}/{sym}/1d/{sym}-1d-{d}.zip'
def day_name(sym, d): return f'spot_daily_{sym}_1d_{d}.zip'

def get(url, name):
    """the cached path, or None when the file does not exist (404, remembered in cache/b10/absent.json so it is not asked again)"""
    p = os.path.join(lib.DLCACHE, 'data.binance.vision', name)
    if os.path.exists(p): return p
    if url in absent(): return None
    try: return lib.dl(url, name=name)
    except FileNotFoundError:
        with _LOCK: absent().add(url)
        return None

def pmap(fn, items, n=NTHREADS):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(n) as ex: return list(ex.map(fn, items))

def probe_symbols(bases, log=print):
    """anchor probe: one monthly file every 6 months (Jun and Dec, 2017-12..2026-06). An asset listed >= 365 days (the B10.3 entry rule)
    has files in at least 12 consecutive months, so it always hits an anchor; a symbol with no anchor hit can never enter the universe"""
    jobs = [(b, m) for b in bases for m in ANCHORS]
    res = pmap(lambda bm: (bm, get(month_url(bm[0] + 'USDT', bm[1]), month_name(bm[0] + 'USDT', bm[1])) is not None), jobs)
    save_absent()
    hits = {}
    for (b, m), ok in res:
        if ok: hits.setdefault(b, []).append(m)
    log(f'anchor probe: {len(bases)} candidates x {len(ANCHORS)} anchors; {len(hits)} with files')
    return {b: sorted(v) for b, v in hits.items()}

def expand_symbol(b, hits):
    """every month between the first and last anchor hit, then backward / forward month by month until the first missing month"""
    sym = b + 'USDT'; ms = months(); i0 = ms.index(hits[0]); i1 = ms.index(hits[-1])
    have = {}
    for m in ms[i0:i1 + 1]: have[m] = get(month_url(sym, m), month_name(sym, m))
    i = i0 - 1
    while i >= 0:
        p = get(month_url(sym, ms[i]), month_name(sym, ms[i])); have[ms[i]] = p
        if p is None: break
        i -= 1
    i = i1 + 1
    while i < len(ms):
        p = get(month_url(sym, ms[i]), month_name(sym, ms[i])); have[ms[i]] = p
        if p is None: break
        i += 1
    return b, {m: p for m, p in have.items() if p is not None}

def fetch_all(log=print):
    bases, dup = U.candidates()
    t0 = time.time(); hits = probe_symbols(bases, log)
    out = pmap(lambda b: expand_symbol(b, hits[b]), sorted(hits))
    save_absent()
    files = {b: fm for b, fm in out}
    json.dump({b: sorted(fm) for b, fm in files.items()}, open(os.path.join(CACHED, 'files.json'), 'w'), indent=0)
    log(f'expanded {len(files)} symbols, {sum(len(v) for v in files.values())} monthly files, {round(time.time() - t0)} s')
    return files

def fetch_december(bases, days=('2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05', '2026-12-06', '2026-12-07', '2026-12-08')):
    """S3's last 8 days (daily files), for symbols with a 2026-11 monthly file; only called when S3 is read"""
    jobs = [(b, d) for b in bases for d in days]
    res = pmap(lambda bd: (bd, get(day_url(bd[0] + 'USDT', bd[1]), day_name(bd[0] + 'USDT', bd[1]))), jobs)
    save_absent()
    return {bd: p for bd, p in res if p is not None}

def read_klines(paths):
    parts = []
    for p in paths:
        try: parts.append(lib._zip_rows(p, header=False))
        except Exception as e: raise RuntimeError(f'unreadable kline file {p}: {e}')
    if not parts: return None
    x = lib._klines_frame(pd.concat(parts, ignore_index=True)); x = x[~x.index.duplicated(keep='last')].sort_index()
    x.index = x.index.normalize()
    return x[['open', 'high', 'low', 'close', 'volume', 'quote_volume', 'trades']]

def split_assets_b10(x, symbol):
    """corrected copy of lib.split_assets (D-B10-3; the same correction as b1_crash.split_assets_b1): a gap of 30 days or more, or a > 90%
    price move across a gap (a step longer than 1.5 x the median step), starts a new asset id"""
    if not len(x): x = x.copy(); x['asset_id'] = []; return x
    gap = x.index.to_series().diff().dt.total_seconds().fillna(0) / 86400
    jump = (x.close / x.close.shift(1) - 1).abs().fillna(0)
    step = float(np.median(gap.values[1:])) if len(x) > 2 else 1.
    new = (gap >= 30) | ((gap > 1.5 * step) & (jump > .9))
    x = x.copy(); x['asset_id'] = [f'{symbol}#{k}' for k in new.cumsum().values]; return x

def load_raw(files, end=None, december=None):
    """symbol (base) -> daily kline frame from its own first file, cut at `end`; december: {(base, day): path} for S3's last 8 days"""
    end = T(end) if end is not None else None
    raw = {}
    for b, fm in sorted(files.items()):
        paths = [fm[m] for m in sorted(fm)]
        if december: paths += [december[(bb, d)] for (bb, d) in sorted(december) if bb == b]
        x = read_klines(paths)
        if x is None or not len(x): continue
        if end is not None: x = x[x.index <= end]
        x = x[(x.close > 0) & np.isfinite(x.close)]
        if len(x): raw[b] = x
    return raw

def assets_from_raw(raw, log=print):
    """asset frames: per symbol split by split_assets_b10, then the known renames joined where the files show continuous trading: the new
    symbol's first kline at most 7 days before (a handover overlap: the old symbol is kept on the overlap days) and less than 30 days after
    the old symbol's last kline, and a price move of at most 90% across the join (the split rule's own tests). Returns (assets: id -> frame,
    names: id -> [bases], splits, joins)."""
    assets = {}; names = {}; splits = []
    for b, x in raw.items():
        s = split_assets_b10(x, b + 'USDT')
        ids = list(dict.fromkeys(s.asset_id))
        for k, aid in enumerate(ids):
            g = s[s.asset_id == aid].drop(columns='asset_id'); assets[aid] = g; names[aid] = [b]
            if k > 0:
                prev = s[s.asset_id == ids[k - 1]]
                gapd = (g.index[0] - prev.index[-1]).days; mv = float(g.close.iloc[0] / prev.close.iloc[-1] - 1)
                splits.append(dict(symbol=b + 'USDT', asset_id=aid, prev_id=ids[k - 1], prev_last=str(prev.index[-1].date()), first=str(g.index[0].date()),
                                   gap_days=int(gapd), move=mv, reason='gap >= 30 days' if gapd >= 30 else 'move > 90% across a gap'))
    joins = []
    for old, new in U.KNOWN_RENAMES:
        o_ids = [a for a in assets if a.startswith(old + 'USDT#')]; n_ids = [a for a in assets if a.startswith(new + 'USDT#')]
        if not o_ids or not n_ids:
            joins.append(dict(old=old, new=new, joined=False, reason='one of the symbols has no files')); continue
        o = sorted(o_ids, key=lambda a: assets[a].index[-1])[-1]; n = sorted(n_ids, key=lambda a: assets[a].index[0])[0]
        go, gn = assets[o], assets[n]
        gapd = (gn.index[0] - go.index[-1]).days
        gn2 = gn[gn.index > go.index[-1]]                     # a handover overlap (both symbols trade on the switch days): the new symbol from the day after the old one's last
        ovl = int((gn.index <= go.index[-1]).sum())
        mv = float(gn2.close.iloc[0] / go.close.iloc[-1] - 1) if len(gn2) else np.nan
        gap2 = (gn2.index[0] - go.index[-1]).days if len(gn2) else 10 ** 6
        ok = len(gn2) > 0 and -7 <= gapd and gap2 < 30 and abs(mv) <= .9
        rec = dict(old=old, new=new, old_id=o, new_id=n, old_last=str(go.index[-1].date()), new_first=str(gn.index[0].date()), gap_days=int(gapd), overlap_days=ovl, move=mv, joined=bool(ok))
        if ok:
            assets[o] = pd.concat([go, gn2]); names[o] = names[o] + [new]; del assets[n]; del names[n]
            rec['reason'] = 'continuous trading (gap < 30 days, move <= 90%' + (f'; {ovl}-day handover overlap, the old symbol kept on it)' if ovl else ')')
        else:
            rec['reason'] = 'not continuous: ' + (f'overlap {ovl} days' if gapd < -7 else (f'gap {gap2} days' if gap2 >= 30 else f'move {mv:+.1%}'))
        joins.append(rec)
    log(f'assets: {len(assets)} ids from {len(raw)} symbols; splits {len(splits)}; joins {sum(j["joined"] for j in joins)} of {len(joins)}')
    return assets, names, splits, joins

def cex_pairs(day=None):
    """CEX.IO's public pair list (trade.cex.io get_pairs_info), fetched once on the run date and logged (B10.3 U2)"""
    day = day or time.strftime('%Y-%m-%d', time.gmtime())
    p = lib.dl('https://trade.cex.io/api/spot/rest-public/get_pairs_info', name=f'cex_pairs_info_{day}.json', post={})
    d = json.load(open(p)); rows = d.get('data') if isinstance(d, dict) else d
    pairs = sorted(f"{r['base']}-{r['quote']}" for r in (rows or []) if isinstance(r, dict) and 'base' in r and 'quote' in r)
    bases = sorted(set(pr.split('-')[0] for pr in pairs if pr.split('-')[1] in ('USD', 'USDT')))
    return dict(day=day, file=os.path.relpath(p, lib.DLCACHE), sha256=lib.sha256_file(p), n_pairs=len(pairs), usd_usdt_bases=bases)

def bitstamp_ethusd(start='2017-08-01', end='2026-12-09'):
    """Bitstamp ETH/USD daily OHLC (www.bitstamp.net/api/v2/ohlc/ethusd, step 86400, pages of 1000 bars), the B10 shared cross-check"""
    rows = {}; t = int(T(start).value // 10 ** 9); t1 = int(T(end).value // 10 ** 9)
    for _ in range(50):
        p = lib.dl(f'https://www.bitstamp.net/api/v2/ohlc/ethusd/?step=86400&limit=1000&start={t}', name=f'bitstamp_ethusd_1d_{t}.json')
        d = json.load(open(p)); oh = ((d.get('data') or {}).get('ohlc')) or []
        if not oh: break
        for r in oh: rows[int(r['timestamp'])] = r
        nt = max(int(r['timestamp']) for r in oh) + 86400
        if nt <= t or nt > t1: break
        t = nt
    x = pd.DataFrame(list(rows.values()))
    if not len(x): return None
    x.index = pd.DatetimeIndex(pd.to_datetime(x.timestamp.astype('int64').values, unit='s', utc=True)).normalize()
    for c in ('open', 'high', 'low', 'close', 'volume'): x[c] = pd.to_numeric(x[c], errors='coerce')
    x = x.sort_index()[['open', 'high', 'low', 'close', 'volume']]
    x = x[x.index <= T(end)]
    nz = x.index[(x.volume > 0)]
    return x[x.index >= nz[0]] if len(nz) else x

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'fetch':
        f = fetch_all()
        print('symbols with files:', len(f))
