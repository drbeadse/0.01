#!/usr/bin/env python3
"""9.9.24: the full history, kept. One SQLite file (data/hist/btc.sqlite) holds every one-minute candle the bot has and, derived from
them and from nothing else, every candle of the other 27 time frames of tf28, each with what the price did inside it.

  m1day   the minutes: one compressed block per UTC day (minute of the day, open, high, low, close as the source gave them, the volume
          in satoshis as an integer, and a flag per minute: 0 a source minute with trades, 1 a source minute with volume 0, 2 a minute
          repaired from the exchange's REST history, 3 a minute recorded live by the bot). Every block carries the SHA-256 of its content.
          A minute the source never gave is NOT stored and is never invented here.
  bar     the 27 derived frames as plain rows (tf = tf28.CODE): open, high, low, close, volume, how many minutes it holds (n), how many
          of them traded (n_trade), how many it should hold (n_exp), whether it is complete (done), and the inside of the candle
          (ih, il, tie, lbh, hbl, dd_in, ru_in: see tf28). A candle with no minute at all is a row with n = 0 at the close before it.
  alt_day other series of minutes (Binance BTCUSDT, CEX.IO best bid and best ask): kept beside, never mixed into the USD candles.
  ext_d1  daily closes from before the minutes begin (close only: no high, no low, nothing inside).
  ingest  the log of every write: which days, how many minutes, how many days changed and the hashes before and after.

How nothing is lost: prices are stored as the float the source's text parses to and are only ever picked (first, max, min, last), never
computed; volumes are integers, so their sums are exact at every frame; frames from one minute to three days are built from the minutes in
blocks of whole candles; frames from a week up are built from the day candles by the same rules (tf28.merge == tf28.resample, bit for bit).
verify() proves it again from the file itself: every day's hash, every frame rebuilt and compared field by field, every candle present,
the volume of every frame equal to the volume of the minutes.

A traded minute is never replaced by a volume-0 minute, an exchange minute is never replaced by a live-recorded one, and a day whose
content changes is logged with both hashes. Reading for analysis goes through the blocks (numpy); the rows are for range queries.
No network here (histfetch.py is the only new module that opens a socket). Nothing here places or changes an order.

From the bot folder:  python app/histstore.py build | update | verify | stats | export [--parquet] [--home DIR]"""
import csv, glob, gzip, hashlib, json, os, pathlib, sqlite3, sys, threading, time, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf28 as TF

DDL = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS m1day(day INTEGER PRIMARY KEY, n INTEGER NOT NULL, n_trade INTEGER NOT NULL, src TEXT NOT NULL, sha TEXT NOT NULL, z BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS bar(tf INTEGER NOT NULL, cid INTEGER NOT NULL, t0 INTEGER NOT NULL, t1 INTEGER NOT NULL,
  o REAL, h REAL, l REAL, c REAL, vs INTEGER, n INTEGER, n_trade INTEGER, n_exp INTEGER, done INTEGER,
  ih INTEGER, il INTEGER, tie INTEGER, lbh REAL, hbl REAL, dd_in REAL, ru_in REAL,
  PRIMARY KEY(tf, cid)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS alt_day(src TEXT NOT NULL, day INTEGER NOT NULL, n INTEGER NOT NULL, sha TEXT NOT NULL, z BLOB NOT NULL, PRIMARY KEY(src, day));
CREATE TABLE IF NOT EXISTS ext_d1(day INTEGER PRIMARY KEY, c REAL NOT NULL, src TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ingest(id INTEGER PRIMARY KEY, t INTEGER, src TEXT, day0 INTEGER, day1 INTEGER, rows INTEGER, changed INTEGER, old_sha TEXT, new_sha TEXT, note TEXT);
"""
COLS = ('cid', 't0', 't1', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'done', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')
INTS = ('cid', 't0', 't1', 'vs', 'n', 'n_trade', 'n_exp', 'done', 'ih', 'il', 'tie')
FLAG_HE = {0: 'דקת מקור עם מסחר', 1: 'דקת מקור בלי מסחר', 2: 'תוקנה מהיסטוריית הבורסה', 3: 'הוקלטה חי על ידי הבוט'}
BLOCK_DAYS = 360                 # whole candles of every frame up to three days fit in 360 days (10 hours too: 518400 / 600 = 864)
STEP_DAYS = 30                   # an update restarts on a multiple of 30 days: the smallest block all those frames share (lcm of 2, 3 and 5 days)
LOW = tuple(n for n in TF.NAMES[1:] if TF.kind(n) in ('min', 'day'))      # 14 frames built from the minutes
HIGH = tuple(n for n in TF.NAMES if TF.kind(n) in ('week', 'month', 'year'))   # 13 frames built from the day candles
_WLOCK = threading.Lock()        # one writer at a time in this process; SQLite's own lock covers other processes


def _pack(mn, o, h, l, c, vs, fl):
    raw = b''.join((np.ascontiguousarray(mn, '<u2').tobytes(), np.ascontiguousarray(o, '<f8').tobytes(), np.ascontiguousarray(h, '<f8').tobytes(), np.ascontiguousarray(l, '<f8').tobytes(),
                    np.ascontiguousarray(c, '<f8').tobytes(), np.ascontiguousarray(vs, '<i8').tobytes(), np.ascontiguousarray(fl, 'u1').tobytes()))
    return zlib.compress(raw, 6), hashlib.sha256(raw).hexdigest()


def _unpack(z, n, sha=None):
    raw = zlib.decompress(z)
    if len(raw) != n * 43: raise ValueError(f'day block of {len(raw)} bytes for {n} minutes')
    if sha is not None and hashlib.sha256(raw).hexdigest() != sha: raise ValueError('day block does not match its hash')
    a = 0; mn = np.frombuffer(raw, '<u2', n, a); a += 2 * n; out = [mn]
    for _ in range(4): out.append(np.frombuffer(raw, '<f8', n, a)); a += 8 * n
    out.append(np.frombuffer(raw, '<i8', n, a)); a += 8 * n; out.append(np.frombuffer(raw, 'u1', n, a))
    return out


def _empty_m():
    return dict(em=np.empty(0, np.int64), o=np.empty(0), h=np.empty(0), l=np.empty(0), c=np.empty(0), vs=np.empty(0, np.int64), flag=np.empty(0, np.uint8))


class Store:
    def __init__(self, path, ro=False, log=None, check=True):
        self.path = os.path.abspath(path); self.ro = bool(ro); self.log = log or (lambda *a: None); self.check = check; self.tl = threading.local(); self.journal = None
        if not self.ro: os.makedirs(os.path.dirname(self.path), exist_ok=True); self.init()

    # ---------------------------------------------------------------- connections: one per thread, never shared
    def con(self):
        c = getattr(self.tl, 'c', None)
        if c is None:
            if self.ro: c = sqlite3.connect(pathlib.Path(self.path).as_uri() + '?mode=ro', uri=True, timeout=30)
            else: c = sqlite3.connect(self.path, timeout=30)
            c.execute('PRAGMA busy_timeout=30000'); self.tl.c = c
        return c

    def close(self):
        c = getattr(self.tl, 'c', None)
        if c is not None:
            try: c.close()
            except Exception: pass
            self.tl.c = None

    def init(self):
        c = self.con(); c.executescript(DDL)
        try: jm = str(c.execute('PRAGMA journal_mode=WAL').fetchone()[0]).lower()
        except Exception: jm = ''
        if jm != 'wal':                                                      # a network or a synced folder: WAL is not offered there
            try: jm = str(c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]).lower()
            except Exception: jm = 'unknown'
        c.execute('PRAGMA synchronous=NORMAL'); c.commit(); self.journal = jm; return jm

    def exists(self):
        try: return bool(self.con().execute("SELECT 1 FROM sqlite_master WHERE name='m1day'").fetchone())
        except Exception: return False

    def meta(self, k, default=None):
        try: r = self.con().execute('SELECT v FROM meta WHERE k=?', (k,)).fetchone()
        except Exception: return default
        return default if r is None else json.loads(r[0])

    def _set(self, c, k, v): c.execute('INSERT OR REPLACE INTO meta VALUES(?,?)', (k, json.dumps(v)))

    # ---------------------------------------------------------------- the minutes
    def _day(self, c, day):
        r = c.execute('SELECT n, sha, z, src FROM m1day WHERE day=?', (int(day),)).fetchone()
        if r is None: return None
        return _unpack(r[2], r[0], r[1] if self.check else None) + [r[1], r[3]]

    def ingest(self, em, o, h, l, c, v, src, flag=None, sat=False):
        """em: epoch minutes of each candle's open. v: the volume in BTC (sat=True: already satoshis). flag: None = by the volume
        (0 traded, 1 not), or one number for all, or one per row. Rows that cannot be candles are counted and left out, and reported."""
        em = np.asarray(em, np.int64); o, h, l, c = (np.asarray(x, np.float64) for x in (o, h, l, c)); v = np.asarray(v)
        vs = v.astype(np.int64) if sat else np.rint(np.nan_to_num(v.astype(np.float64)) * 1e8).astype(np.int64)
        fl = np.where(vs > 0, 0, 1).astype(np.uint8) if flag is None else np.full(len(em), int(flag), np.uint8) if np.isscalar(flag) else np.asarray(flag, np.uint8)
        with np.errstate(invalid='ignore'):
            ok = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(c) & (l > 0) & (h >= np.maximum(o, c)) & (l <= np.minimum(o, c)) & (vs >= 0) & (em > 0)
        skipped = int((~ok).sum())
        if skipped: em, o, h, l, c, vs, fl = (x[ok] for x in (em, o, h, l, c, vs, fl))
        if not len(em): return dict(rows=0, skipped=skipped, days=0, new_days=0, changed=0, added=0, replaced=0)
        od = np.argsort(em, kind='stable'); em, o, h, l, c, vs, fl = (x[od] for x in (em, o, h, l, c, vs, fl))
        last = np.r_[em[1:] != em[:-1], True]; dup = int((~last).sum())                         # the same minute twice in one call: the later row wins
        if dup: em, o, h, l, c, vs, fl = (x[last] for x in (em, o, h, l, c, vs, fl))
        day = em // 1440; st = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]; en = np.r_[st[1:], len(em)]
        new_days = changed = added = replaced = 0; notes = []; first_touched = None
        with _WLOCK:
            con = self.con()
            try:
                for a, b in zip(st, en):
                    d = int(day[a]); mn = (em[a:b] - d * 1440).astype(np.int64); old = self._day(con, d)
                    P = np.zeros(1440, bool); O = np.zeros(1440); H = np.zeros(1440); L = np.zeros(1440); C = np.zeros(1440); V = np.zeros(1440, np.int64); F = np.zeros(1440, np.uint8); srcs = set()
                    if old is not None:
                        omn = old[0].astype(np.int64); P[omn] = True; O[omn] = old[1]; H[omn] = old[2]; L[omn] = old[3]; C[omn] = old[4]; V[omn] = old[5]; F[omn] = old[6]; srcs = set(str(old[8]).split(','))
                    had = P[mn]; of = F[mn]; nf = fl[a:b]
                    allow = np.where(nf == 3, of == 3, ~((of == 0) & (nf == 1)))                # live never replaces the exchange; a traded minute is never replaced by a volume-0 one
                    same = had & (O[mn] == o[a:b]) & (H[mn] == h[a:b]) & (L[mn] == l[a:b]) & (C[mn] == c[a:b]) & (V[mn] == vs[a:b]) & (of == nf)
                    put = (~had) | (allow & ~same); w = mn[put]
                    if not len(w): continue
                    added += int((~had & put).sum()); replaced += int((had & put).sum())
                    P[w] = True; O[w] = o[a:b][put]; H[w] = h[a:b][put]; L[w] = l[a:b][put]; C[w] = c[a:b][put]; V[w] = vs[a:b][put]; F[w] = nf[put]; srcs.add(str(src))
                    idx = np.flatnonzero(P); z, sha = _pack(idx, O[idx], H[idx], L[idx], C[idx], V[idx], F[idx])
                    con.execute('INSERT OR REPLACE INTO m1day VALUES(?,?,?,?,?,?)', (d, int(len(idx)), int((F[idx] == 0).sum()), ','.join(sorted(s for s in srcs if s)), sha, z))
                    if old is None: new_days += 1
                    elif int((had & put).sum()):
                        changed += 1
                        if len(notes) < 20: notes.append([d, old[7][:16], sha[:16]])
                    first_touched = d if first_touched is None else min(first_touched, d)
                if first_touched is not None:
                    dirty = self.meta('dirty_from'); self._set(con, 'dirty_from', first_touched if dirty is None else min(int(dirty), first_touched))
                    con.execute('INSERT INTO ingest(t, src, day0, day1, rows, changed, old_sha, new_sha, note) VALUES(?,?,?,?,?,?,?,?,?)',
                                (int(time.time()), str(src), int(day[0]), int(day[-1]), int(added + replaced), int(changed), notes[0][1] if notes else None, notes[0][2] if notes else None, json.dumps(notes) if notes else None))
                con.commit()
            except BaseException:
                con.rollback(); raise
        return dict(rows=int(len(em)), skipped=skipped, duplicates=dup, days=int(len(st)), new_days=new_days, changed=changed, added=added, replaced=replaced)

    def ingest_csv(self, path, src, flag=None, chunksize=500_000, cols=None):
        """A CSV (or .gz) of one-minute candles. The columns are found by name (timestamp/time/t/date, open/o, high/h, low/l, close/c,
        volume/v) or given in cols={'t': .., 'o': .., ...}. Times may be epoch seconds, milliseconds, microseconds or text dates (UTC)."""
        import pandas as pd
        tot = dict(rows=0, skipped=0, days=0, new_days=0, changed=0, added=0, replaced=0, file=os.path.basename(path)); names = None
        for ch in pd.read_csv(path, chunksize=chunksize):
            if names is None:
                low = {str(k).strip().lower(): k for k in ch.columns}; want = dict(t=('timestamp', 'time', 't', 'date', 'datetime', 'open_time', 'ts'), o=('open', 'o'), h=('high', 'h'), l=('low', 'l'), c=('close', 'c'), v=('volume', 'v', 'vol', 'volume_btc'))
                names = {k: (cols or {}).get(k) or next((low[x] for x in ws if x in low), None) for k, ws in want.items()}
                miss = [k for k in 'tohlc' if names[k] is None]
                if miss: raise ValueError(f'the file has no column for: {", ".join(miss)} (found {list(ch.columns)[:8]})')
            t = ch[names['t']]
            if t.dtype.kind in 'iuf':
                tv = pd.to_numeric(t, errors='coerce').to_numpy(np.float64); tv = np.where(tv > 1e14, tv / 1e6, np.where(tv > 1e11, tv / 1e3, tv))
            else: tv = pd.to_datetime(t, utc=True, errors='coerce').astype('datetime64[s, UTC]').astype('int64').to_numpy(np.float64)
            good = np.isfinite(tv) & (np.mod(np.nan_to_num(tv), 60) == 0); bad_t = int((~good).sum())
            num = lambda k: pd.to_numeric(ch[names[k]], errors='coerce').to_numpy(np.float64)[good]
            v = num('v') if names['v'] is not None else np.zeros(int(good.sum()))
            r = self.ingest((tv[good] // 60).astype(np.int64), num('o'), num('h'), num('l'), num('c'), v, src, flag=flag)
            for k in ('rows', 'days', 'new_days', 'changed', 'added', 'replaced'): tot[k] += r[k]
            tot['skipped'] += r['skipped'] + bad_t
        return tot

    def span(self):
        r = self.con().execute('SELECT MIN(day), MAX(day), COUNT(*), COALESCE(SUM(n),0), COALESCE(SUM(n_trade),0) FROM m1day').fetchone()
        return dict(day0=r[0], day1=r[1], days=r[2], minutes=r[3], traded=r[4])

    def last_min(self):
        """the last stored minute (epoch minutes), or None"""
        c = self.con(); r = c.execute('SELECT day, n, sha, z FROM m1day ORDER BY day DESC LIMIT 1').fetchone()
        if r is None: return None
        return int(r[0]) * 1440 + int(_unpack(r[3], r[1])[0][-1])

    def first_min(self):
        c = self.con(); r = c.execute('SELECT day, n, sha, z FROM m1day ORDER BY day LIMIT 1').fetchone()
        if r is None: return None
        return int(r[0]) * 1440 + int(_unpack(r[3], r[1])[0][0])

    def m1(self, day0=None, day1=None, check=None):
        """the stored minutes of days [day0, day1) as arrays: em (epoch minutes), o, h, l, c, vs (satoshis), flag"""
        q = 'SELECT day, n, sha, z FROM m1day'; a = []; w = []
        if day0 is not None: w.append('day>=?'); a.append(int(day0))
        if day1 is not None: w.append('day<?'); a.append(int(day1))
        parts = [[] for _ in range(7)]; chk = self.check if check is None else check
        for d, n, sha, z in self.con().execute(q + (' WHERE ' + ' AND '.join(w) if w else '') + ' ORDER BY day', a):
            x = _unpack(z, n, sha if chk else None); parts[0].append(x[0].astype(np.int64) + int(d) * 1440)
            for i in range(1, 7): parts[i].append(x[i])
        if not parts[0]: return _empty_m()
        return dict(zip(('em', 'o', 'h', 'l', 'c', 'vs', 'flag'), (np.concatenate(p) for p in parts)))

    # ---------------------------------------------------------------- the 27 derived frames
    def _put(self, con, name, r, last_min):
        if not len(r['cid']): return 0
        tf = TF.CODE[name]; done = (r['t1'] <= last_min + 1).astype(np.int64)
        cols = [np.full(len(r['cid']), tf, np.int64), r['cid'], r['t0'], r['t1'], r['o'], r['h'], r['l'], r['c'], r['vs'], r['n'], r['n_trade'], r['n_exp'], done, r['ih'], r['il'], r['tie'].astype(np.int64),
                r['lbh'], r['hbl'], r['dd_in'], r['ru_in']]
        con.executemany('INSERT OR REPLACE INTO bar VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', zip(*(x.tolist() for x in cols))); return int(len(r['cid']))

    def derive(self, full=False, progress=None):
        """Builds (full) or brings up to date the 27 frames. An update starts at the 30-day block that holds the first day that changed
        since the last derive; every candle from there on is rebuilt. Blocks are committed one by one, so a build that is cut resumes."""
        t_start = time.time(); sp = self.span()
        if not sp['days']: return dict(ok=False, why='אין דקות במאגר')
        last = self.last_min(); dirty = self.meta('dirty_from'); built = self.meta('built_to_day'); resume = self.meta('derive_resume'); start0 = (int(sp['day0']) // STEP_DAYS) * STEP_DAYS
        if full or (built is None and resume is None): a = x = start0
        elif resume is not None:                                              # a pass that was cut: the blocks before resume['x'] are already in
            a = int(resume['a']); x = int(resume['x'])
            if dirty is not None and int(dirty) < a: a = x = (int(dirty) // STEP_DAYS) * STEP_DAYS      # minutes changed before it since: a new pass from there
            elif dirty is not None: x = min(x, (int(dirty) // STEP_DAYS) * STEP_DAYS)
        elif dirty is None: return dict(ok=True, rows=0, from_day=None, secs=0., note='אין שינוי מאז הגזירה האחרונה')
        else: a = x = (min(int(dirty), int(built)) // STEP_DAYS) * STEP_DAYS
        b = int(sp['day1']) + 1; rows = 0
        with _WLOCK:
            con = self.con()
            if x == a:
                for name in LOW: con.execute('DELETE FROM bar WHERE tf=? AND cid>=?', (TF.CODE[name], int(TF.cid(np.array([a * 1440]), name)[0])))
            self._set(con, 'derive_resume', dict(a=a, x=x)); con.execute("DELETE FROM meta WHERE k='dirty_from'"); con.commit()     # a minute stored from here on marks the store dirty again
            while x < b:
                y = min((x // BLOCK_DAYS + 1) * BLOCK_DAYS, b); M = self.m1(x, y); end_min = min(y * 1440, last + 1) - 1
                for name in LOW:
                    k_from = int(TF.cid(np.array([x * 1440]), name)[0]); k_to = int(TF.cid(np.array([end_min]), name)[0])
                    pr = con.execute('SELECT c FROM bar WHERE tf=? AND cid<? ORDER BY cid DESC LIMIT 1', (TF.CODE[name], k_from)).fetchone()
                    r = TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], name, M['flag'])
                    r = TF.fill_empty(r, name, prev_close=None if pr is None else pr[0], k_from=k_from, k_to=k_to if end_min >= x * 1440 else None)
                    rows += self._put(con, name, r, last)
                self._set(con, 'derive_resume', dict(a=a, x=y)); con.commit(); x = y
                if progress: progress(dict(day=y, of=b, rows=rows))
            d1 = self.bars('1d', limit=None)                                   # the frames from a week up: from the day candles, all of them, every time (they are few)
            for name in HIGH:
                r = TF.fill_empty(TF.merge(d1, name), name); con.execute('DELETE FROM bar WHERE tf=?', (TF.CODE[name],)); rows += self._put(con, name, r, last)
            self._set(con, 'built_to_day', int(sp['day1'])); self._set(con, 'built_at', int(time.time())); self._set(con, 'last_min', int(last))
            con.execute("DELETE FROM meta WHERE k='derive_resume'"); con.commit()
            if full:
                try: con.execute('PRAGMA wal_checkpoint(TRUNCATE)')
                except Exception: pass
        return dict(ok=True, rows=rows, from_day=a, to_day=int(sp['day1']), secs=round(time.time() - t_start, 1))

    def bars(self, name, t_from=None, t_to=None, limit=5000, done_only=False, tail=False):
        """rows of one frame as arrays, by the open time of the candle (epoch minutes, t_to exclusive). limit=None reads all of them:
        only for the frames of a day and up, or a bounded range; analysis of the short frames goes through frame() instead."""
        name = TF.name_of(name); q = f'SELECT {",".join(COLS)} FROM bar WHERE tf=?'; a = [TF.CODE[name]]
        if t_from is not None: q += ' AND cid>=?'; a.append(int(TF.cid(np.array([int(t_from)]), name)[0]))
        if t_to is not None: q += ' AND cid<=?'; a.append(int(TF.cid(np.array([int(t_to) - 1]), name)[0]))
        if done_only: q += ' AND done=1'
        q += ' ORDER BY cid' + (' DESC' if tail else '')
        if limit is not None: q += ' LIMIT ?'; a.append(int(limit))
        rs = self.con().execute(q, a).fetchall()
        if tail: rs.reverse()
        if not rs: return {k: np.empty(0, np.int64 if k in INTS else np.float64) for k in COLS}
        cols = list(zip(*rs)); return {k: np.asarray(cols[i], np.int64 if k in INTS else np.float64) for i, k in enumerate(COLS)}

    def one(self, name, cid):
        name = TF.name_of(name); r = self.con().execute(f'SELECT {",".join(COLS)} FROM bar WHERE tf=? AND cid=?', (TF.CODE[name], int(cid))).fetchone()
        return None if r is None else dict(zip(COLS, r))

    def _close_before(self, day):
        """the close of the last minute stored before this day (None when the history begins there)"""
        r = self.con().execute('SELECT MAX(day) FROM m1day WHERE day<?', (int(day),)).fetchone()
        if r is None or r[0] is None: return None
        c = self.m1(int(r[0]), int(r[0]) + 1)['c']; return float(c[-1]) if len(c) else None

    def frame(self, name, day0=None, day1=None, done_only=True, cols=None):
        """one frame as arrays for analysis, rebuilt from the minute blocks in numpy (never a bulk read of rows): the same candles as
        the rows, block by block so that a 4 GB machine holds one block of minutes at a time. day0/day1 are widened to whole blocks."""
        name = TF.name_of(name); sp = self.span(); keep = tuple(cols) if cols else COLS
        if not sp['days']: return {k: np.empty(0, np.int64 if k in INTS else np.float64) for k in keep}
        last = self.last_min()
        if name in HIGH or name == '1d':
            r = self.bars(name, None if day0 is None else int(day0) * 1440, None if day1 is None else int(day1) * 1440, limit=None, done_only=done_only); return {k: r[k] for k in keep}
        a = (int(sp['day0'] if day0 is None else max(day0, sp['day0'])) // STEP_DAYS) * STEP_DAYS; b = int(sp['day1'] + 1 if day1 is None else min(day1, sp['day1'] + 1)); x = a; parts = []
        pc = None if name == '1m' else self._close_before(a)                   # V0.11: a window that begins inside a long gap keeps the empty candles before its first minute, as the rows do
        while x < b:
            y = min((x // BLOCK_DAYS + 1) * BLOCK_DAYS, b); M = self.m1(x, y); end_min = min(y * 1440, last + 1) - 1
            if name == '1m': r = TF.minute_rows(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], M['flag'])
            else:
                r = TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], name, M['flag'])
                r = TF.fill_empty(r, name, prev_close=pc, k_from=int(TF.cid(np.array([x * 1440]), name)[0]), k_to=int(TF.cid(np.array([end_min]), name)[0]) if end_min >= x * 1440 else None)
            if len(r['cid']):
                pc = float(r['c'][-1]); r['done'] = (r['t1'] <= last + 1).astype(np.int64)
                if done_only and not r['done'][-1]: m = r['done'] == 1; r = {k: v[m] for k, v in r.items()}
                parts.append({k: r[k] for k in keep})                         # only the columns asked for are kept: the minutes of 15 years fit a small machine
            x = y
        if not parts: return {k: np.empty(0, np.int64 if k in INTS else np.float64) for k in keep}
        return {k: np.concatenate([p[k] for p in parts]) for k in keep}

    # ---------------------------------------------------------------- other series, kept beside
    def ingest_alt(self, src, em, o, h, l, c, v=None):
        em = np.asarray(em, np.int64); od = np.argsort(em, kind='stable'); em = em[od]; o, h, l, c = (np.asarray(x, np.float64)[od] for x in (o, h, l, c))
        vs = np.zeros(len(em), np.int64) if v is None else np.rint(np.nan_to_num(np.asarray(v, np.float64)[od]) * 1e8).astype(np.int64)
        keep = np.r_[em[1:] != em[:-1], True] if len(em) else np.empty(0, bool); em, o, h, l, c, vs = (x[keep] for x in (em, o, h, l, c, vs))
        if not len(em): return dict(rows=0, days=0)
        day = em // 1440; st = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]; en = np.r_[st[1:], len(em)]
        with _WLOCK:
            con = self.con()
            for a, b in zip(st, en):
                d = int(day[a]); mn = (em[a:b] - d * 1440).astype(np.int64); old = con.execute('SELECT n, sha, z FROM alt_day WHERE src=? AND day=?', (src, d)).fetchone()
                P = np.zeros(1440, bool); A = [np.zeros(1440) for _ in range(4)]; V = np.zeros(1440, np.int64)
                if old is not None:
                    x = _unpack(old[2], old[0]); om = x[0].astype(np.int64); P[om] = True; V[om] = x[5]
                    for i in range(4): A[i][om] = x[i + 1]
                P[mn] = True; V[mn] = vs[a:b]
                for i, s in enumerate((o, h, l, c)): A[i][mn] = s[a:b]
                idx = np.flatnonzero(P); z, sha = _pack(idx, A[0][idx], A[1][idx], A[2][idx], A[3][idx], V[idx], np.zeros(len(idx), np.uint8))
                con.execute('INSERT OR REPLACE INTO alt_day VALUES(?,?,?,?,?)', (src, d, int(len(idx)), sha, z))
            con.commit()
        return dict(rows=int(len(em)), days=int(len(st)))

    def alt(self, src, day0=None, day1=None):
        q = 'SELECT day, n, sha, z FROM alt_day WHERE src=?'; a = [src]
        if day0 is not None: q += ' AND day>=?'; a.append(int(day0))
        if day1 is not None: q += ' AND day<?'; a.append(int(day1))
        parts = [[] for _ in range(6)]
        for d, n, sha, z in self.con().execute(q + ' ORDER BY day', a):
            x = _unpack(z, n, sha if self.check else None); parts[0].append(x[0].astype(np.int64) + int(d) * 1440)
            for i in range(1, 6): parts[i].append(x[i])
        if not parts[0]: m = _empty_m(); m.pop('flag'); return m
        return dict(zip(('em', 'o', 'h', 'l', 'c', 'vs'), (np.concatenate(p) for p in parts)))

    def alt_span(self):
        return {r[0]: dict(day0=r[1], day1=r[2], days=r[3], minutes=r[4]) for r in self.con().execute('SELECT src, MIN(day), MAX(day), COUNT(*), SUM(n) FROM alt_day GROUP BY src')}

    def ingest_daily_closes(self, path, src='coinmetrics'):
        """daily closes from before the minutes begin (frozen/cm_btc.csv: time, PriceUSD). Close only; used for frames of a day and up."""
        first = self.span()['day0']; n = 0
        with open(path, encoding='utf-8') as f, _WLOCK:
            con = self.con(); rd = csv.DictReader(f)
            for r in rd:
                try: p = float(r.get('PriceUSD') or 'nan'); d = int(np.datetime64(str(r['time'])[:10], 'D').astype(np.int64))
                except Exception: continue
                if not (p > 0) or (first is not None and d >= first): continue
                con.execute('INSERT OR REPLACE INTO ext_d1 VALUES(?,?,?)', (d, p, src)); n += 1
            con.commit()
        return n

    def daily_closes_n(self):
        try: return int(self.con().execute('SELECT COUNT(*) FROM ext_d1').fetchone()[0])
        except Exception: return 0

    def daily_closes(self):
        rs = self.con().execute('SELECT day, c FROM ext_d1 ORDER BY day').fetchall()
        return (np.asarray([r[0] for r in rs], np.int64), np.asarray([r[1] for r in rs], np.float64))

    # ---------------------------------------------------------------- proof and numbers
    def verify(self, sample_blocks=None, seed=0):
        """Returns ok and what was checked. sample_blocks=None rebuilds every block; a number rebuilds that many 360-day blocks, chosen
        by `seed`, plus always the last one (the weekly check on a small machine). Nothing is repaired here: a mismatch is reported."""
        t_start = time.time(); con = self.con(); sp = self.span(); out = dict(ok=False, at=int(time.time()), journal=self.journal, **sp); bad = []
        if not sp['days']: out['why'] = 'אין דקות במאגר'; return out
        tot_v = 0; flags = {0: 0, 1: 0, 2: 0, 3: 0}; hash_bad = 0; n_bad = 0; order_bad = 0
        for d, n, nt, sha, z in con.execute('SELECT day, n, n_trade, sha, z FROM m1day ORDER BY day'):
            try: x = _unpack(z, n, sha)
            except Exception as e: hash_bad += 1; bad.append(f'day {d}: {e}'[:120]); continue
            tot_v += int(x[5].sum()); u, cnt = np.unique(x[6], return_counts=True)
            for a, b in zip(u.tolist(), cnt.tolist()): flags[int(a)] = flags.get(int(a), 0) + int(b)
            if int((x[6] == 0).sum()) != nt: n_bad += 1
            if len(x[0]) > 1 and not np.all(np.diff(x[0].astype(np.int64)) > 0): order_bad += 1
        out.update(volume_sat=tot_v, flags={FLAG_HE[k]: v for k, v in flags.items()}, hash_bad=hash_bad, count_bad=n_bad, order_bad=order_bad)
        last = self.last_min(); first = self.first_min(); out.update(first_min=first, last_min=last, expected_minutes=int(last - first + 1), missing_minutes=int(last - first + 1 - sp['minutes']))
        a = (int(sp['day0']) // STEP_DAYS) * STEP_DAYS; b = int(sp['day1']) + 1; blocks = []; x = a
        while x < b: y = min((x // BLOCK_DAYS + 1) * BLOCK_DAYS, b); blocks.append((x, y)); x = y
        if sample_blocks is not None and len(blocks) > sample_blocks:
            rng = np.random.default_rng(seed); pick = set(rng.choice(len(blocks) - 1, max(0, min(sample_blocks, len(blocks)) - 1), replace=False).tolist()) | {len(blocks) - 1}; blocks = [blocks[i] for i in sorted(pick)]
        rebuilt = 0; mism = 0; frames = {}
        for x, y in blocks:
            M = self.m1(x, y, check=False)
            if not len(M['em']): continue
            for name in LOW:
                r = TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], name, M['flag']); s = self.bars(name, x * 1440, y * 1440, limit=None); keep = s['n'] > 0; rebuilt += len(r['cid'])
                if int(keep.sum()) != len(r['cid']) or not np.array_equal(s['cid'][keep], r['cid']):
                    mism += 1; bad.append(f'{name} block {x}: {int(keep.sum())} stored candles, {len(r["cid"])} rebuilt'); continue
                for f in ('o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in'):
                    if not np.array_equal(np.asarray(s[f][keep]), np.asarray(r[f]).astype(s[f].dtype)):
                        mism += 1
                        if len(bad) < 30: bad.append(f'{name} block {x}: field {f} differs')
        d1 = self.bars('1d', limit=None)
        for name in HIGH:
            r = TF.fill_empty(TF.merge(d1, name), name); s = self.bars(name, limit=None); rebuilt += len(r['cid'])
            if len(s['cid']) != len(r['cid']): mism += 1; bad.append(f'{name}: {len(s["cid"])} stored, {len(r["cid"])} rebuilt'); continue
            for f in ('cid', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in'):
                if not np.array_equal(np.asarray(s[f]), np.asarray(r[f]).astype(s[f].dtype)):
                    mism += 1
                    if len(bad) < 30: bad.append(f'{name}: field {f} differs')
        cont = 0; vol_bad = 0; shape_bad = 0
        for name in TF.NAMES[1:]:
            tf = TF.CODE[name]; cnt, k0, k1, sv, nn, nmax, form = con.execute('SELECT COUNT(*), MIN(cid), MAX(cid), COALESCE(SUM(vs),0), COALESCE(SUM(n),0), COALESCE(SUM(n>n_exp),0), COALESCE(SUM(done=0),0) FROM bar WHERE tf=?', (tf,)).fetchone()
            brk = con.execute('SELECT COUNT(*) FROM bar a JOIN bar b ON b.tf=a.tf AND b.cid=a.cid+1 WHERE a.tf=? AND a.t1<>b.t0', (tf,)).fetchone()[0]
            shp = con.execute('SELECT COUNT(*) FROM bar WHERE tf=? AND n>0 AND NOT (l<=o AND l<=c AND h>=o AND h>=c AND l>0)', (tf,)).fetchone()[0]
            empty = con.execute('SELECT COUNT(*) FROM bar WHERE tf=? AND n=0', (tf,)).fetchone()[0]
            whole = bool(cnt and cnt == k1 - k0 + 1)
            if not whole or brk: cont += 1; bad.append(f'{name}: {cnt} candles for ids {k0}..{k1}, {brk} breaks')
            if int(sv) != tot_v or int(nn) != sp['minutes']: vol_bad += 1; bad.append(f'{name}: volume or minute count differs from the minutes')
            if shp or nmax: shape_bad += 1; bad.append(f'{name}: {shp} candles with a wrong shape, {nmax} with too many minutes')
            t0f = con.execute('SELECT MIN(t0), MAX(t0) FROM bar WHERE tf=?', (tf,)).fetchone()
            frames[name] = dict(he=TF.HE[name], candles=int(cnt or 0), empty=int(empty), forming=int(form), first_t0=t0f[0], last_t0=t0f[1], whole=whole)
        out.update(frames=frames, rebuilt_candles=int(rebuilt), blocks_checked=len(blocks), mismatches=int(mism), continuity_bad=cont, volume_bad=vol_bad, shape_bad=shape_bad, problems=bad[:30],
                   dirty=self.meta('dirty_from') is not None, built_to_day=self.meta('built_to_day'), secs=round(time.time() - t_start, 1))
        try: out['file_bytes'] = os.path.getsize(self.path)
        except OSError: out['file_bytes'] = None
        out['ok'] = not (hash_bad or n_bad or order_bad or mism or cont or vol_bad or shape_bad); return out

    def stats(self):
        """cheap numbers for the page: no block is opened"""
        con = self.con(); sp = self.span(); out = dict(ok=bool(sp['days']), **sp, journal=self.journal, built_to_day=self.meta('built_to_day'), built_at=self.meta('built_at'), last_min=self.meta('last_min'), dirty=self.meta('dirty_from') is not None)
        fr = {}
        for tf, cnt, emp, form, a, b in con.execute('SELECT tf, COUNT(*), SUM(n=0), SUM(done=0), MIN(t0), MAX(t0) FROM bar GROUP BY tf'):
            fr[TF.NAMES[tf]] = dict(he=TF.HE[TF.NAMES[tf]], candles=int(cnt), empty=int(emp or 0), forming=int(form or 0), first_t0=a, last_t0=b)
        fr['1m'] = dict(he=TF.HE['1m'], candles=int(sp['minutes'] or 0), empty=0, forming=0, first_t0=None if sp['day0'] is None else sp['day0'] * 1440, last_t0=out['last_min'])
        out['frames'] = {n: fr.get(n) for n in TF.NAMES}; out['alt'] = self.alt_span(); out['ext_daily'] = con.execute('SELECT COUNT(*) FROM ext_d1').fetchone()[0]
        out['ingests'] = [dict(t=r[0], src=r[1], day0=r[2], day1=r[3], rows=r[4], changed=r[5]) for r in con.execute('SELECT t, src, day0, day1, rows, changed FROM ingest ORDER BY id DESC LIMIT 12')]
        out['changed_days_total'] = con.execute('SELECT COALESCE(SUM(changed),0) FROM ingest').fetchone()[0]
        try: out['file_bytes'] = os.path.getsize(self.path)
        except OSError: out['file_bytes'] = None
        return out

    def export(self, dest, names=None, parquet=False, progress=None):
        """Every candle of every frame as files anyone can open: one CSV.gz per frame (the safe name: m1, m5, ... mo1, y8), and Parquet
        beside it when asked for and pyarrow is installed (it is not a requirement of the bot). Times are epoch seconds, UTC."""
        os.makedirs(dest, exist_ok=True); out = []; pq = None
        if parquet:
            try: import pyarrow as pa, pyarrow.parquet as pq
            except Exception: pq = None
        for name in (names or TF.NAMES):
            name = TF.name_of(name); p = os.path.join(dest, f'btcusd_{TF.SAFE[name]}.csv.gz'); n = 0; cols_pq = None
            with gzip.open(p + '.tmp', 'wt', encoding='utf-8', newline='') as f:
                w = csv.writer(f)
                if name == '1m':
                    w.writerow(('timestamp', 'open', 'high', 'low', 'close', 'volume', 'flag'))
                    for d, k, sha, z in self.con().execute('SELECT day, n, sha, z FROM m1day ORDER BY day'):
                        x = _unpack(z, k, sha); t = (x[0].astype(np.int64) + int(d) * 1440) * 60
                        w.writerows(zip(t.tolist(), (repr(v) for v in x[1].tolist()), (repr(v) for v in x[2].tolist()), (repr(v) for v in x[3].tolist()), (repr(v) for v in x[4].tolist()), (f'{v / 1e8:.8f}' for v in x[5].tolist()), x[6].tolist())); n += k
                else:
                    w.writerow(('timestamp', 'end', 'open', 'high', 'low', 'close', 'volume', 'minutes', 'minutes_traded', 'minutes_expected', 'complete', 'high_at', 'low_at', 'same_minute', 'low_before_high', 'high_before_low', 'deepest_fall', 'largest_rise'))
                    cur = self.con().execute('SELECT t0,t1,o,h,l,c,vs,n,n_trade,n_exp,done,ih,il,tie,lbh,hbl,dd_in,ru_in FROM bar WHERE tf=? ORDER BY cid', (TF.CODE[name],))
                    while True:
                        rs = cur.fetchmany(50_000)
                        if not rs: break
                        w.writerows((r[0] * 60, r[1] * 60, repr(r[2]), repr(r[3]), repr(r[4]), repr(r[5]), f'{r[6] / 1e8:.8f}', r[7], r[8], r[9], r[10], r[11] * 60 if r[11] >= 0 else '', r[12] * 60 if r[12] >= 0 else '', r[13], repr(r[14]), repr(r[15]), repr(r[16]), repr(r[17])) for r in rs); n += len(rs)
            os.replace(p + '.tmp', p); item = dict(frame=name, file=os.path.basename(p), rows=n, bytes=os.path.getsize(p))
            if pq is not None:
                try:
                    import pandas as pd
                    pp = os.path.join(dest, f'btcusd_{TF.SAFE[name]}.parquet'); pd.read_csv(p).to_parquet(pp + '.tmp', index=False); os.replace(pp + '.tmp', pp); item['parquet'] = os.path.basename(pp)
                except Exception as e: item['parquet_error'] = f'{type(e).__name__}: {e}'[:120]
            out.append(item)
            if progress: progress(item)
        return dict(dest=dest, files=out, parquet=bool(pq is not None), parquet_note=None if (pq is not None or not parquet) else 'pyarrow לא מותקן: נכתבו קובצי CSV.gz בלבד')


def crosscheck(store, m_df, days=30):
    """The store against the engine's own minutes in memory (a DataFrame with a UTC index and open, high, low, close, volume) over the
    last `days` days that both hold: how many minutes each has, how many differ, and the same nine frames built both ways (tfengine's
    candle ids). The frozen bars are right-labelled and are not what is compared here."""
    import pandas as pd
    if m_df is None or not len(m_df): return dict(ok=False, why='אין דקות בזיכרון של המנוע')
    ix = m_df.index; em = (ix.as_unit('s').asi8 // 60).astype(np.int64); last = store.last_min()
    if last is None: return dict(ok=False, why='אין דקות במאגר')
    hi = min(int(em[-1]), last); d1 = hi // 1440; d0 = max(d1 - int(days), int(em[0]) // 1440 + 1); M = store.m1(d0, d1)
    sel = (em >= d0 * 1440) & (em < d1 * 1440); e2 = em[sel]; o2, h2, l2, c2 = (m_df[k].to_numpy(np.float64)[sel] for k in ('open', 'high', 'low', 'close')); v2 = np.rint(np.nan_to_num(m_df['volume'].to_numpy(np.float64)[sel]) * 1e8).astype(np.int64)
    both, ia, ib = np.intersect1d(M['em'], e2, return_indices=True)
    diff_px = int(((M['o'][ia] != o2[ib]) | (M['h'][ia] != h2[ib]) | (M['l'][ia] != l2[ib]) | (M['c'][ia] != c2[ib])).sum()); diff_v = int((M['vs'][ia] != v2[ib]).sum())
    only_engine = int(len(e2) - len(both)); flat = int(((v2 == 0) & (o2 == h2) & (h2 == l2) & (l2 == c2))[np.setdiff1d(np.arange(len(e2)), ib)].sum()) if only_engine else 0
    frames = {}
    for name in ('5m', '15m', '1h', '4h', '1d'):
        a = TF.resample(M['em'][ia], M['o'][ia], M['h'][ia], M['l'][ia], M['c'][ia], M['vs'][ia], name); b = TF.resample(e2[ib], o2[ib], h2[ib], l2[ib], c2[ib], v2[ib], name)
        frames[name] = dict(candles=int(len(a['cid'])), differ=int(((a['o'] != b['o']) | (a['h'] != b['h']) | (a['l'] != b['l']) | (a['c'] != b['c'])).sum()) if len(a['cid']) == len(b['cid']) else -1)
    return dict(ok=diff_px == 0, days=[int(d0), int(d1)], store_minutes=int(len(M['em'])), engine_minutes=int(len(e2)), both=int(len(both)), price_differs=diff_px, volume_differs=diff_v,
                only_in_store=int(len(M['em']) - len(both)), only_in_engine=only_engine, of_them_flat_filled=flat, frames=frames,
                note='דקה שקיימת רק בזיכרון של המנוע ושטוחה בלי נפח היא מילוי של חור, לא נר שהתקבל מהבורסה: היא לא נשמרת במאגר.')


def basis(store, day0=None, day1=None):
    """The other sources against the canonical minutes, reported and never required to be equal: Binance BTCUSDT (another quote
    currency: a basis is expected) and CEX.IO's own best bid and ask (where the bot trades). Per source and per year: the minutes both
    have, the quantiles of (their close / the store's close - 1), the share of minutes more than 0.5% apart; for CEX.IO also the
    spread (ask / bid - 1). Minutes without a trade in the store are left out."""
    sp = store.alt_span(); out = dict(ok=True, at=int(time.time()), sources={}, note='השוואה לדיווח בלבד: מחיר USDT ומחיר בבורסה אחרת אינם אמורים להיות שווים למחיר הקנוני. המחקר נעשה על הדקות הקנוניות, ואחוז שעבר נבדק שוב במחירי CEX.IO.')
    if not sp: out.update(ok=False, why='אין במאגר מקור נוסף להשוואה (Binance או CEX.IO)'); return out
    def q(x): return {k: round(float(np.percentile(x, v)) * 100, 4) for k, v in (('p1', 1), ('p25', 25), ('p50', 50), ('p75', 75), ('p99', 99))} if len(x) else None
    a0 = min(v['day0'] for v in sp.values()) if day0 is None else int(day0); a1 = max(v['day1'] for v in sp.values()) + 1 if day1 is None else int(day1)
    for y0 in range(1970 + int(np.datetime64(a0, 'D').astype('datetime64[Y]').astype(int)), 1970 + int(np.datetime64(a1 - 1, 'D').astype('datetime64[Y]').astype(int)) + 1):
        d0 = max(a0, int(np.datetime64(f'{y0}-01-01', 'D').astype(int))); d1 = min(a1, int(np.datetime64(f'{y0 + 1}-01-01', 'D').astype(int)))
        if d1 <= d0: continue
        m = store.m1(d0, d1, check=False); tr = m['flag'] != 1 if 'flag' in m else np.ones(len(m['em']), bool); em = m['em'][tr]; c = m['c'][tr]
        if not len(em): continue
        alt = {k: store.alt(k, d0, d1) for k in sp}
        for k, a in alt.items():
            if k == 'cex_ask' or not len(a['em']): continue
            if k == 'cex_bid':
                b = alt.get('cex_ask') or {}; e2, i1, i2 = np.intersect1d(a['em'], b.get('em', np.empty(0, np.int64)), assume_unique=True, return_indices=True)
                if not len(e2): continue
                mid = (a['c'][i1] + b['c'][i2]) / 2.; spr = b['c'][i2] / a['c'][i1] - 1.; e3, j1, j2 = np.intersect1d(em, e2, assume_unique=True, return_indices=True); dif = mid[j2] / c[j1] - 1.
                out['sources'].setdefault('cex', dict(he='CEX.IO BTC-USD: אמצע בין bid ל-ask', years={}))['years'][str(y0)] = dict(minutes=int(len(e3)), diff_pct=q(dif), far_share_pct=round(float((np.abs(dif) > .005).mean()) * 100, 3) if len(dif) else None, spread_pct=q(spr))
            else:
                e3, j1, j2 = np.intersect1d(em, a['em'], assume_unique=True, return_indices=True)
                if not len(e3): continue
                dif = a['c'][j2] / c[j1] - 1.
                out['sources'].setdefault(k, dict(he='Binance BTCUSDT' if k == 'binance' else k, years={}))['years'][str(y0)] = dict(minutes=int(len(e3)), diff_pct=q(dif), far_share_pct=round(float((np.abs(dif) > .005).mean()) * 100, 3))
    for v in out['sources'].values(): v['minutes'] = sum(y['minutes'] for y in v['years'].values())
    return out


def local_files(home):
    """the minute files the bot already keeps: [(path, source name, flag)] in the order they are read (the live recording last)"""
    out = [(p, 'bitstamp_file', None) for p in sorted(glob.glob(os.path.join(home, 'data', 'historical', '*.csv.gz')) + glob.glob(os.path.join(home, 'data', 'historical', '*.csv')))]
    out += [(p, 'bitstamp_file', None) for p in sorted(glob.glob(os.path.join(home, 'data', 'updates', '*.csv')) + glob.glob(os.path.join(home, 'data', 'official', '*.csv')))]
    p = os.path.join(home, 'data', 'live_1min.csv')
    if os.path.exists(p): out.append((p, 'live', 3))
    return out


def path_of(home, rel=None): return os.path.join(home, *(rel or 'data/hist/btc.sqlite').replace('\\', '/').split('/'))


def build(home, full=True, log=print, rel=None, files=None, changed_only=False):
    """from the bot's own files to a derived store. changed_only (the engine's hourly update): a file whose size and time are those of
    its last reading is not read again. Returns (what was read and derived, the store)."""
    S = Store(path_of(home, rel)); ing = []; seen = dict(S.meta('seen_files') or {}) if changed_only else {}; now_seen = {}
    for p, src, flag in (files if files is not None else local_files(home)):
        try: sig = [os.path.getsize(p), int(os.path.getmtime(p))]
        except OSError: continue
        key = os.path.relpath(p, home).replace(os.sep, '/')
        if changed_only and seen.get(key) == sig: now_seen[key] = sig; continue
        try: r = S.ingest_csv(p, src, flag=flag); ing.append(r); now_seen[key] = sig; log(f'נקלט {os.path.basename(p)}: {r["added"]:,} דקות חדשות, {r["replaced"]:,} הוחלפו, {r["skipped"]:,} נדחו')
        except Exception as e: ing.append(dict(file=os.path.basename(p), error=f'{type(e).__name__}: {e}'[:200])); log(f'לא נקלט {os.path.basename(p)}: {type(e).__name__}: {e}')
    try:
        with _WLOCK:
            c = S.con(); S._set(c, 'seen_files', now_seen); c.commit()
    except Exception as e: log(f'רשימת הקבצים שנקראו לא נשמרה: {type(e).__name__}: {e}')
    cm = os.path.join(home, 'frozen', 'cm_btc.csv')
    if os.path.exists(cm) and S.span()['days'] and (full or not S.daily_closes_n()):
        try: S.ingest_daily_closes(cm)
        except Exception as e: log(f'סגירות יומיות לא נקלטו: {type(e).__name__}: {e}')
    d = S.derive(full=full, progress=lambda p: log(f'  נגזר עד יום {p["day"]} מתוך {p["of"]} ({p["rows"]:,} נרות)') if full else None); return dict(ingest=ing, derive=d), S


def stamp(home, summary):
    """state/hist28.json: the store's last check, small, for the page, the readiness view and the liveness list"""
    import atomicio
    p = os.path.join(home, 'state', 'hist28.json'); os.makedirs(os.path.dirname(p), exist_ok=True); atomicio.write_json(p, summary, fsync=False); return p


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='the full history of one-minute candles and the 28 time frames derived from them')
    ap.add_argument('cmd', choices=('build', 'update', 'verify', 'stats', 'export', 'fetch', 'basis')); ap.add_argument('--home', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--parquet', action='store_true'); ap.add_argument('--dest', default=None); ap.add_argument('--sample', type=int, default=None); ap.add_argument('--csv', action='append', default=[]); ap.add_argument('--source', default='import')
    ap.add_argument('--start', default=None); ap.add_argument('--binance', action='store_true'); ap.add_argument('--cex', action='store_true')
    a = ap.parse_args(argv); home = os.path.abspath(a.home); log = lambda *x: print(*x, flush=True)
    if a.cmd == 'fetch':
        import histfetch as HF
        S = Store(path_of(home)); r = HF.fetch_bitstamp(S, start=a.start, log=log); log(json.dumps(r, ensure_ascii=False))
        if a.binance: log(json.dumps(HF.fetch_binance(S, log=log), ensure_ascii=False))
        if a.cex: log(json.dumps(HF.fetch_cex(S, log=log), ensure_ascii=False))
        d = S.derive(progress=lambda p: log(f'  נגזר עד יום {p["day"]} מתוך {p["of"]}')); log(json.dumps(d, ensure_ascii=False)); return 0
    if a.cmd in ('build', 'update'):
        files = [(p, a.source, None) for p in a.csv] or None; s, S = build(home, full=a.cmd == 'build', log=log, files=files)
        v = S.verify(sample_blocks=None if a.cmd == 'build' else 2); stamp(home, dict(v, frames=v.get('frames'))); log(json.dumps(dict(derive=s['derive'], ok=v['ok'], minutes=v.get('minutes'), missing=v.get('missing_minutes'), problems=v.get('problems')), ensure_ascii=False)); return 0 if v['ok'] else 1
    S = Store(path_of(home), ro=a.cmd in ('stats', 'basis'))
    if a.cmd == 'verify': v = S.verify(sample_blocks=a.sample); stamp(home, v); log(json.dumps(v, ensure_ascii=False, indent=1)); return 0 if v['ok'] else 1
    if a.cmd == 'stats': log(json.dumps(S.stats(), ensure_ascii=False, indent=1)); return 0
    if a.cmd == 'basis': log(json.dumps(basis(S), ensure_ascii=False, indent=1)); return 0
    r = S.export(a.dest or os.path.join(home, 'data', 'hist', 'export'), parquet=a.parquet, progress=lambda i: log(f'{i["frame"]:>4}: {i["rows"]:,} שורות, {i["bytes"] / 1e6:.1f}MB')); log(r.get('parquet_note') or ''); return 0


if __name__ == '__main__':
    sys.exit(main())
