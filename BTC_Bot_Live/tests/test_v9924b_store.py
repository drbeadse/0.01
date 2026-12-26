"""9.9.24: the full history store (app/histstore.py) and its downloader (app/histfetch.py).
Held here, on 40 synthetic days with holes that cross a block border: a day comes back bit for bit; a damaged day is caught by its
hash; all 28 frames are whole and verify; an update gives the same file content as a full build; a build that is cut goes on and ends
the same; the candle still forming is marked; a traded minute is never replaced by an empty one and the exchange's minute is never
replaced by the bot's own recording; four readers read while a writer writes; the downloader walks fixed windows against a local
mock, goes on from where it stopped and repairs holes; and histfetch is the only new module with network code.
A local mock server only: no internet, no keys, no real orders."""
import os, sys, json, time, tempfile, threading, sqlite3, gzip, csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import tf28 as TF, histstore as HS, histfetch as HF
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))

rng = np.random.default_rng(24); D0 = 19785; ND = 40                              # day 19800 = 55 * 360: the block border is inside
n = ND * 1440; em = D0 * 1440 + 611 + np.arange(n, dtype=np.int64); keep = rng.random(n) > .05; keep[9000:9700] = False; keep[30000:33000] = False; keep[-1] = True; em = em[keep]; m = len(em)
c = 30000 * np.exp(np.cumsum(rng.normal(0, .0007, m))); o = np.r_[30000., c[:-1]]; h = np.maximum(o, c) * (1 + rng.random(m) * 5e-4); l = np.minimum(o, c) * (1 - rng.random(m) * 5e-4)
h = np.round(h, 2); l = np.round(l, 2); o = np.clip(np.round(o, 2), l, h); c = np.clip(np.round(c, 2), l, h); v = np.round(rng.random(m) * 2, 8); v[rng.random(m) < .15] = 0.; vs = np.rint(v * 1e8).astype(np.int64)
tmp = tempfile.mkdtemp(); P = os.path.join(tmp, 'data', 'hist', 'btc.sqlite')

# ---------------------------------------------------------------- 1. the minutes
S = HS.Store(P); r = S.ingest(em, o, h, l, c, v, 'test'); M = S.m1()
check('1a. every minute comes back bit for bit (prices as given, the volume as whole satoshis), and a minute that was not given is not invented',
      r['added'] == m and r['skipped'] == 0 and np.array_equal(M['em'], em) and np.array_equal(M['o'], o) and np.array_equal(M['h'], h) and np.array_equal(M['l'], l) and np.array_equal(M['c'], c) and np.array_equal(M['vs'], vs)
      and np.array_equal(M['flag'], (vs == 0).astype(np.uint8)) and S.span()['minutes'] == m and S.first_min() == int(em[0]) and S.last_min() == int(em[-1]), r)
r2 = S.ingest(em[:5000], o[:5000], h[:5000], l[:5000], c[:5000], v[:5000], 'test')
check('1b. the same minutes again change nothing and are not logged as a change', r2['added'] == 0 and r2['replaced'] == 0 and r2['changed'] == 0 and S.con().execute('SELECT COUNT(*) FROM ingest').fetchone()[0] == 1, r2)
bad = S.ingest(np.r_[em[10], em[11], em[12], em[13]] + 10 ** 7, [1., np.nan, 5., 5.], [2., 2., 4., 5.], [.5, 1., 4., -1.], [1.5, 1., 5., 5.], [1, 1, 1, 1], 'test')
check('1c. rows that cannot be candles (not a number, a high under the open, a price of zero or less) are counted and left out', bad['skipped'] == 3 and bad['added'] == 1, bad)
S.con().execute('DELETE FROM m1day WHERE day>?', (D0 + ND + 5,)); S.con().execute("DELETE FROM meta WHERE k='dirty_from'"); S.con().commit(); S._set(S.con(), 'dirty_from', D0); S.con().commit()
it = np.flatnonzero(vs > 0)[100:105]
a1 = S.ingest(em[it], o[it], h[it], l[it], c[it], np.zeros(5), 'other'); a2 = S.ingest(em[it], o[it], h[it] + 1, l[it], c[it], v[it], 'live', flag=3); M2 = S.m1()
check('1d. a traded minute is never replaced by an empty one, and the exchange\'s minute is never replaced by the bot\'s own recording', a1['replaced'] == 0 and a2['replaced'] == 0 and np.array_equal(M2['h'], h) and np.array_equal(M2['vs'], vs))
gap = np.setdiff1d(np.arange(em[0], em[-1] + 1), em)[:3]; a3 = S.ingest(gap, [1., 1., 1.], [1., 1., 1.], [1., 1., 1.], [1., 1., 1.], [0, 0, 0], 'live', flag=3); a4 = S.ingest(gap, [2., 2., 2.], [2., 2., 2.], [2., 2., 2.], [2., 2., 2.], [1, 0, 1], 'exchange')
M3 = S.m1(); g = np.isin(M3['em'], gap)
check('1e. a minute the bot recorded live is kept until the exchange gives it, then the exchange\'s minute replaces it and the day is logged as changed with both hashes',
      a3['added'] == 3 and a4['replaced'] == 3 and a4['changed'] == 1 and np.all(M3['o'][g] == 2.) and M3['flag'][g].tolist() == [0, 1, 0] and S.con().execute('SELECT old_sha, new_sha FROM ingest ORDER BY id DESC LIMIT 1').fetchone()[0] is not None, (a3, a4))
S.con().execute('DELETE FROM m1day'); S.con().execute('DELETE FROM ingest'); S.con().execute('DELETE FROM meta'); S.con().commit(); S.ingest(em, o, h, l, c, v, 'test')

# ---------------------------------------------------------------- 2. the 27 derived frames
d = S.derive(full=True); V = S.verify()
check('2a. a full build of all 27 frames verifies: every hash, every frame rebuilt and equal on every field, every candle present, the volume of every frame = the volume of the minutes',
      d['ok'] and V['ok'] and V['mismatches'] == 0 and V['hash_bad'] == 0 and V['volume_bad'] == 0 and V['continuity_bad'] == 0 and len(V['frames']) == 27 and V['volume_sat'] == int(vs.sum()), V.get('problems'))
check('2b. the holes are counted, not filled: missing minutes = the span minus what was given; candles with no minute (a whole day among them) are rows with n = 0 at the close before', V['missing_minutes'] == int(em[-1] - em[0] + 1 - m) and V['frames']['5m']['empty'] > 100 and V['frames']['1d']['empty'] == 1 and V['frames']['1d']['candles'] == ND + 1 and S.one('1d', D0 + 22)['n'] == 0 and S.one('1d', D0 + 22)['o'] == S.one('1d', D0 + 21)['c'],
      (V['missing_minutes'], V['frames']['5m'], V['frames']['1d']))
ok28 = True
for nm in TF.NAMES[1:]:
    R = TF.resample(em, o, h, l, c, vs, nm, (vs == 0).astype(np.uint8)); B = S.bars(nm, limit=None); k = B['n'] > 0
    ok28 &= bool(np.array_equal(B['cid'][k], R['cid']) and all(np.array_equal(B[f][k], np.asarray(R[f]).astype(B[f].dtype)) for f in ('o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')))
check('2c. every stored frame equals the frame built in one piece straight from the minutes (the blocks leave no seam)', ok28)
fr = S.stats()['frames']; last = S.last_min(); B = S.bars('1h', limit=None)
check('2d. the candle still forming is marked (done = 0): one per frame, the last one; a candle is done only when its last minute is stored',
      all(fr[nm]['forming'] == 1 for nm in TF.NAMES[1:]) and int(B['done'][-1]) == 0 and bool(np.all(B['done'][:-1] == 1)) and int(B['t1'][-1]) > last + 1 and S.bars('1h', done_only=True, limit=None)['cid'][-1] == B['cid'][-2])
F = S.frame('10m', done_only=False); B = S.bars('10m', limit=None); F1 = S.frame('1m'); FW = S.frame('1w', done_only=False)
check('2e. frame() (rebuilt from the minute blocks, for analysis) gives the same candles as the stored rows; 1m is the minutes themselves', all(np.array_equal(F[k], B[k]) for k in HS.COLS) and np.array_equal(F1['cid'], em) and np.array_equal(F1['c'], c) and np.array_equal(FW['cid'], S.bars('1w', limit=None)['cid']))
t_a = int(B['t0'][500]); t_b = int(B['t0'][520]); Q = S.bars('10m', t_a, t_b); T = S.bars('10m', limit=7, tail=True); one = S.one('10m', int(B['cid'][500]))
check('2f. a range read is [from, to) by the candle\'s open; tail gives the last ones in order; one() gives one candle', len(Q['cid']) == 20 and int(Q['t0'][0]) == t_a and int(Q['t0'][-1]) == int(B['t0'][519]) and np.array_equal(T['cid'], B['cid'][-7:]) and one['t0'] == t_a and one['o'] == B['o'][500])

# V0.11: a gap longer than a 30-day block, and windows that begin inside it (found by the V0.12 research; the real history has no such gap)
SG = HS.Store(os.path.join(tmp, 'g', 'btc.sqlite')); eg = np.r_[np.arange(1440 * 3), 1440 * 80 + np.arange(1440 * 3)].astype(np.int64) + D0 * 1440; cg = np.round(30000. + np.cumsum(rng.normal(0, 5, len(eg))), 2)
SG.ingest(eg, cg, cg + 1., cg - 1., cg, np.ones(len(eg)), 'test'); SG.derive(full=True); bad_ = []; lead_ = 0
for d_ in (None, D0, D0 + 20, D0 + 40, D0 + 70, D0 + 80):
    a_ = ((D0 if d_ is None else d_) // HS.STEP_DAYS) * HS.STEP_DAYS
    for nm in HS.LOW:                                                        # days are read from the rows, from the day itself; the frames under a day from the 30-day block on
        X = SG.frame(nm, day0=d_, done_only=False); Y = SG.bars(nm, (a_ if nm != '1d' or d_ is None else d_) * 1440, None, limit=None); lead_ += int(len(X['n']) > 0 and X['n'][0] == 0)
        if not all(np.array_equal(X[k], Y[k]) for k in HS.COLS): bad_.append((nm, d_, len(X['cid']), len(Y['cid'])))
check('2g. a window that begins inside a gap longer than a block holds the empty candles before its first minute too: frame() equals the stored rows in every frame', not bad_ and lead_ > 0, (len(bad_), bad_[:3], lead_))

# ---------------------------------------------------------------- 3. an update == a full build; a cut build resumes
P2 = os.path.join(tmp, 'b', 'btc.sqlite'); S2 = HS.Store(P2); cut = int(np.searchsorted(em, (D0 + 22) * 1440 + 300)); S2.ingest(em[:cut], o[:cut], h[:cut], l[:cut], c[:cut], v[:cut], 'test'); S2.derive(full=True)
S2.ingest(em[cut:], o[cut:], h[cut:], l[cut:], c[cut:], v[cut:], 'test'); d2 = S2.derive(); rows = lambda s: s.con().execute('SELECT * FROM bar ORDER BY tf, cid').fetchall()
check('3a. minutes added later and an update give exactly the rows of a full build (all 27 frames, every column)', d2['ok'] and d2['from_day'] > D0 and rows(S2) == rows(S) and S2.verify()['ok'], d2)
check('3b. with nothing new, an update does nothing', S2.derive()['rows'] == 0)
fix = int(np.flatnonzero(vs > 0)[50]); S2.ingest(em[fix:fix + 1], o[fix:fix + 1], h[fix:fix + 1] + 5, l[fix:fix + 1], c[fix:fix + 1], v[fix:fix + 1], 'exchange_fix'); d3 = S2.derive()
hi = S2.bars('1d', limit=None)['h'][0]; S.ingest(em[fix:fix + 1], o[fix:fix + 1], h[fix:fix + 1] + 5, l[fix:fix + 1], c[fix:fix + 1], v[fix:fix + 1], 'exchange_fix'); S.derive(full=True)
check('3c. a corrected old minute rebuilds every candle from its block on, in every frame', d3['from_day'] <= D0 and rows(S2) == rows(S) and S2.verify()['ok'] and hi >= h[fix] + 5)
P3 = os.path.join(tmp, 'c', 'btc.sqlite'); S3 = HS.Store(P3); S3.ingest(em, o, h, l, c, v, 'test'); S3.ingest(em[fix:fix + 1], o[fix:fix + 1], h[fix:fix + 1] + 5, l[fix:fix + 1], c[fix:fix + 1], v[fix:fix + 1], 'exchange_fix')
class Cut(Exception): pass
def boom(p): raise Cut()
try: S3.derive(full=True, progress=boom); cut_ok = False
except Cut: cut_ok = True
mid = S3.meta('derive_resume'); n_mid = S3.con().execute('SELECT COUNT(*) FROM bar').fetchone()[0]; d4 = S3.derive()
check('3d. a build that is cut after its first block goes on from there and ends with the same rows', cut_ok and mid and mid['x'] == 19800 and 0 < n_mid < len(rows(S)) and d4['ok'] and S3.meta('derive_resume') is None and rows(S3) == rows(S) and S3.verify()['ok'], (mid, n_mid))

# ---------------------------------------------------------------- 4. damage is caught
con = sqlite3.connect(P3); day, z = con.execute('SELECT day, z FROM m1day ORDER BY day LIMIT 1 OFFSET 7').fetchone(); import zlib
raw = bytearray(zlib.decompress(z)); raw[len(raw) // 2] ^= 1; con.execute('UPDATE m1day SET z=? WHERE day=?', (zlib.compress(bytes(raw)), day)); con.commit(); con.close()
V3 = HS.Store(P3).verify()
try: HS.Store(P3).m1(day, day + 1); read_bad = False
except ValueError: read_bad = True
check('4a. one flipped bit in one day is caught by that day\'s hash: verify fails and names the day, and reading the day refuses', not V3['ok'] and V3['hash_bad'] == 1 and str(day) in ' '.join(V3['problems']) and read_bad, V3['problems'][:2])
con = sqlite3.connect(P2); con.execute('UPDATE bar SET h=h+1 WHERE tf=? AND cid=(SELECT MIN(cid)+3 FROM bar WHERE tf=?)', (TF.CODE['4h'], TF.CODE['4h'])); con.commit(); con.close()
V2 = HS.Store(P2).verify()
check('4b. one changed candle in one frame is caught by the rebuild', not V2['ok'] and V2['mismatches'] >= 1 and any('4h' in p for p in V2['problems']), V2['problems'][:2])
con = sqlite3.connect(P2); con.execute('DELETE FROM bar WHERE tf=? AND cid=(SELECT MIN(cid)+9 FROM bar WHERE tf=?)', (TF.CODE['1h'], TF.CODE['1h'])); con.commit(); con.close()
V2 = HS.Store(P2).verify()
check('4c. one missing candle is caught', not V2['ok'] and V2['continuity_bad'] >= 1 and any(p.startswith('1h') for p in V2['problems']), V2['problems'][:3])

# ---------------------------------------------------------------- 5. readers while a writer writes
errs = []; counts = []; stop = threading.Event()
def reader():
    R = HS.Store(P, ro=True)
    try:
        while not stop.is_set(): b = R.bars('5m', limit=300, tail=True); counts.append(len(b['cid'])); R.stats(); R.one('1d', int(R.bars('1d', limit=1)['cid'][0]))
    except Exception as e: errs.append(f'{type(e).__name__}: {e}')
    finally: R.close()
th = [threading.Thread(target=reader, daemon=True) for _ in range(4)]; [t.start() for t in th]
ext = int(em[-1]) + 1 + np.arange(3000, dtype=np.int64); pe = np.full(3000, float(c[-1]))
for i in range(0, 3000, 300): S.ingest(ext[i:i + 300], pe[i:i + 300], pe[i:i + 300], pe[i:i + 300], pe[i:i + 300], np.ones(300), 'test'); S.derive()
stop.set(); [t.join(20) for t in th]
try: HS.Store(P, ro=True).con().execute("INSERT INTO meta VALUES('x','1')"); ro_writes = True
except sqlite3.OperationalError: ro_writes = False
check('5a. four readers read while the writer adds minutes and updates ten times: no error, every read answered', not errs and len(counts) > 20 and min(counts) == 300 and S.verify()['ok'], (errs[:2], len(counts)))
check('5b. a read-only connection cannot write; the journal is WAL (or DELETE where WAL is not offered)', not ro_writes and S.journal in ('wal', 'delete'), S.journal)

# ---------------------------------------------------------------- 6. files in, files out
src = os.path.join(tmp, 'in.csv')
with open(src, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['timestamp', 'open', 'high', 'low', 'close', 'volume']); w.writerows(zip((em * 60).tolist(), map(repr, o.tolist()), map(repr, h.tolist()), map(repr, l.tolist()), map(repr, c.tolist()), (f'{x:.8f}' for x in v.tolist())))
    w.writerow([int(em[-1]) * 60 + 90, 1, 1, 1, 1, 1])                           # not on a minute
S4 = HS.Store(os.path.join(tmp, 'd', 'btc.sqlite')); r = S4.ingest_csv(src, 'file', chunksize=7000); M4 = S4.m1()
check('6a. the bot\'s own minute files (timestamp, open, high, low, close, volume) are read in chunks to the same minutes; a row that is not on a minute is counted and left out', r['added'] == m and r['skipped'] == 1 and np.array_equal(M4['em'], em) and np.array_equal(M4['h'], h) and np.array_equal(M4['vs'], vs), r)
S4.derive(full=True); ex = S4.export(os.path.join(tmp, 'exp')); files = {i['frame']: i for i in ex['files']}
with gzip.open(os.path.join(tmp, 'exp', 'btcusd_m1.csv.gz'), 'rt') as f: back = list(csv.reader(f))
with gzip.open(os.path.join(tmp, 'exp', 'btcusd_mo1.csv.gz'), 'rt') as f: back_mo = list(csv.reader(f))
check('6b. the export writes all 28 frames under names that cannot collide (m1 and mo1), and the minutes read back exactly', len(files) == 28 and files['1m']['file'] == 'btcusd_m1.csv.gz' and files['1M']['file'] == 'btcusd_mo1.csv.gz' and len({i['file'].lower() for i in ex['files']}) == 28
      and len(back) == m + 1 and [float(x[2]) for x in back[1:]] == h.tolist() and [int(x[0]) for x in back[1:]] == (em * 60).tolist() and len(back_mo) == files['1M']['rows'] + 1 and back_mo[0][11] == 'high_at')
import pandas as pd
df = pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=v), index=pd.DatetimeIndex((em * 60).astype('datetime64[s]'), tz='UTC')); df2 = df.copy(); df2.iloc[-2000, 1] += 3.
x1 = HS.crosscheck(S4, df, days=20); x2 = HS.crosscheck(S4, df2, days=20)
check('6c. the cross-check against the engine\'s own minutes: equal when they are equal, and one changed price is found', x1['ok'] and x1['price_differs'] == 0 and x1['both'] > 20000 and all(f['differ'] == 0 for f in x1['frames'].values()) and not x2['ok'] and x2['price_differs'] == 1, (x1, x2['price_differs']))

# ---------------------------------------------------------------- 7. the downloader, against a local mock of the exchange's public history
PORT = 9241; calls = []; hole = set(range(int(em[0]) + 5000, int(em[0]) + 5040)); served = dict(zip(em.tolist(), range(m))); down = {'on': False}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query); st = int(q['start'][0]) // 60; lim = int(q['limit'][0]); calls.append(st)
        if down['on']: self.send_response(503); self.end_headers(); return
        rows = [dict(timestamp=str(t * 60), open=repr(float(o[i])), high=repr(float(h[i])), low=repr(float(l[i])), close=repr(float(c[i])), volume=f'{v[i]:.8f}') for t in range(st, st + lim) for i in [served.get(t)] if i is not None and not (t in hole and not down.get('healed'))]
        b = json.dumps(dict(data=dict(pair='BTC/USD', ohlc=rows))).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(('127.0.0.1', PORT), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
HF.BITSTAMP = f'http://127.0.0.1:{PORT}/api/v2/ohlc/btcusd/'; HF.BITSTAMP_FIRST = int(em[0]) // 1000; end_s = (int(em[-1]) + 1) * 60
S5 = HS.Store(os.path.join(tmp, 'e', 'btc.sqlite')); f1 = HF.fetch_bitstamp(S5, end=end_s, workers=3, batch=10, max_windows=20); n1 = len(calls); at = S5.meta('fetch_bitstamp_to')
f2 = HF.fetch_bitstamp(S5, end=end_s, workers=3, batch=10); M5 = S5.m1(); want = ~np.isin(em, list(hole))
check('7a. the downloader walks fixed windows of 1,000 minutes, stops when told, and a second run goes on from the window it reached (not from the start)',
      f1['windows'] == 20 and at == HF.BITSTAMP_FIRST + 19 and min(calls[n1:]) == at * 1000 and f2['windows'] == int(em[-1]) // 1000 - at + 1 and np.array_equal(M5['em'], em[want]) and np.array_equal(M5['c'], c[want]) and np.array_equal(M5['vs'], vs[want]), (f1, f2))
miss = HF.missing(S5); in_hole = [x for x in miss if x[0] == min(hole)]; down['healed'] = True; rp = HF.repair(S5); M5 = S5.m1(); g = np.isin(M5['em'], list(hole))
check('7b. a hole is found as a range, asked for again, and what comes back is stored and marked as repaired (flag 2)', in_hole == [(min(hole), max(hole) + 1)] and rp['added'] == int(np.isin(em, list(hole)).sum()) and bool(np.all(M5['flag'][g] == 2)) and np.array_equal(M5['em'], em), rp)
S5.derive(full=True); check('7c. the downloaded store derives and verifies', S5.verify()['ok'])
import zipfile, io
zb = io.BytesIO()
with zipfile.ZipFile(zb, 'w') as zf: zf.writestr('BTCUSDT-1m-2025-01.csv', '1735689600000000,93576.0,93610.9,93537.5,93574.9,8.37,1735689659999999,1,2,3,4,0\n1735689660000000,93574.9,93579.8,93530.0,93530.1,5.1,1735689719999999,1,2,3,4,0\n') ; zf.writestr('x', '')
kl = HF.parse_klines(zb.getvalue()); zb2 = io.BytesIO()
with zipfile.ZipFile(zb2, 'w') as zf: zf.writestr('a.csv', '1502942400000,4261.48,4261.48,4261.48,4261.48,1.775183,1502942459999,1,2,3,4,0\n')
kl2 = HF.parse_klines(zb2.getvalue())
check('7d. a Binance file is read whether its times are milliseconds or microseconds', kl[0].tolist() == [1735689600 // 60, 1735689660 // 60] and kl[4][1] == 93530.1 and kl2[0].tolist() == [1502942400 // 60] and kl2[5][0] == 1.775183)
S5.ingest_alt('binance', kl[0], kl[1], kl[2], kl[3], kl[4], kl[5]); A = S5.alt('binance'); sp_before = S5.span()['minutes']
check('7e. another market is kept beside and never enters the BTC/USD minutes', A['em'].tolist() == kl[0].tolist() and A['c'].tolist() == kl[4].tolist() and S5.span()['minutes'] == sp_before and 'binance' in S5.alt_span() and S5.m1()['em'].tolist() == em.tolist())

# ---------------------------------------------------------------- 8. only the downloader opens a socket
NEW = ('tf28', 'histstore', 'candlex', 'costs', 'measure', 'learn28', 'gapaudit', 'lessons', 'stamp', 'unified'); NET = ('urllib', 'socket', 'http.client', 'requests', 'websocket', 'ftplib', 'smtplib'); found = {}
for mod in NEW:
    p = os.path.join(APP, mod + '.py')
    if os.path.exists(p):
        code = [x for x in open(p, encoding='utf-8').read().splitlines() if x.lstrip().startswith(('import ', 'from ')) or 'urlopen' in x or '__import__' in x]; found[mod] = [w for w in NET if any(w in x for x in code)]
check('8a. of the modules 9.9.24 adds, only histfetch imports anything that can open a socket', len(found) >= 2 and not any(found.values()) and 'urllib' in open(os.path.join(APP, 'histfetch.py'), encoding='utf-8').read(), found)
hf = open(os.path.join(APP, 'histfetch.py'), encoding='utf-8').read()
check('8b. the downloader sends no key and nothing about the user: a generic client name, public endpoints only', "UA = 'ohlc-history/1.0'" in hf and not any(w in hf.lower() for w in ('apikey', 'api_key', 'secret', 'signature', 'authorization', 'x-agent')))
hs = open(os.path.join(APP, 'histstore.py'), encoding='utf-8').read()
check('8c. the store places no order and reads no secret', not any(w in hs for w in ('livebot', 'cexapi', 'secrets', 'do_my_new_order')))
srv.shutdown()
print('FAILED: ' + str(len(fails)) + ': ' + ' | '.join(fails) if fails else 'ALL PASS'); sys.stdout.flush(); os._exit(1 if fails else 0)
