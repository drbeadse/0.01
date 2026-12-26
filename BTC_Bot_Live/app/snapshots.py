"""8.0: the time machine's memory. Every 60 seconds one line with the whole system (prices, every account and its open orders,
the plan, the decision board), plus one line per event (an order sent, filled or cancelled, a plan change, a deposit, an alert),
in a file per day: state/snapshots/YYYY-MM-DD.jsonl while the day runs, gzip-compressed the next day.

Reading: the moment nearest to a time (or the last one before it), a range with filters, the difference between two moments, CSV.
Before 8.0 there are no snapshots, so a moment then is rebuilt from what earlier versions saved (paper account values every 5
minutes, the real account's value log, the ledgers, the event list) and marked "rebuilt". Nothing here sends anything anywhere."""
import os, json, gzip, time, glob, threading, csv, io, bisect, datetime as dt
import atomicio as AIO

DAY = lambda t: time.strftime('%Y-%m-%d', time.gmtime(t))
PAPER = ('v7', 'v7s', 'v7v', 'v7n', 'v7q', 'v7z', 'v7ns', 's1', 'v6c', 'v6', 'v5', 'v4', 'v3', 'd', 'pf')


def _r(x, d=2):
    try: return round(float(x), d)
    except Exception: return None


class Snapshots:
    def __init__(self, home, budget_mb=1500., keep_days=730, log=None):
        self.home = home; self.dir = os.path.join(home, 'state', 'snapshots'); os.makedirs(self.dir, exist_ok=True)
        self.budget = budget_mb * 1e6; self.keep_days = keep_days; self.log = log or (lambda *a: None)
        self.lock = threading.Lock(); self.seen_ev = {}; self.last_t = 0; self.n = 0; self.bytes_today = 0
        self.cache = {}                                                       # day -> list of rows (only closed, compressed days)

    # ------------------------------------------------------------- writing
    def _path(self, day, gz=False): return os.path.join(self.dir, f'{day}.jsonl' + ('.gz' if gz else ''))

    def write(self, rows):
        if not rows: return
        day = DAY(rows[0]['t']); p = self._path(day)
        b = ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':'), default=str) + '\n' for r in rows).encode('utf-8')
        with self.lock:
            with open(p, 'ab') as f: f.write(b)
            self.bytes_today += len(b); self.n += len(rows)

    def minute(self, t, snap):
        """snap: dict from the engine (see engine.snap_payload). Adds one minute line and the new events of every account."""
        rows = [dict(t=int(t), k='m', **snap)]
        for name, a in (snap.get('real') or {}).items():
            for e in reversed(a.pop('_events', None) or []):          # newest first in the status: walk oldest first
                key = (name, e.get('t'), e.get('text'))
                if key in self.seen_ev: continue
                self.seen_ev[key] = 1
                try: te = int(dt.datetime.strptime(str(e.get('t'))[:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp())
                except Exception: te = int(t)
                if te >= self.last_t - 120 or self.last_t == 0: rows.append(dict(t=te, k='e', acct=name, kind=e.get('kind'), text=e.get('text')))
        if len(self.seen_ev) > 5000: self.seen_ev = dict(list(self.seen_ev.items())[-2000:])
        rows[1:] = sorted(rows[1:], key=lambda r: r['t'])
        self.write(rows); self.last_t = int(t)

    def housekeep(self):
        """Compresses finished days, then removes the oldest days beyond the budget or the age limit."""
        today = DAY(time.time()); freed = 0
        for p in sorted(glob.glob(os.path.join(self.dir, '*.jsonl'))):
            d = os.path.basename(p)[:10]
            if d >= today: continue
            with open(p, 'rb') as a, gzip.open(p + '.gz.tmp', 'wb', compresslevel=6) as b: b.write(a.read())
            os.replace(p + '.gz.tmp', p + '.gz'); os.remove(p)
        files = sorted(glob.glob(os.path.join(self.dir, '*.jsonl*'))); tot = sum(os.path.getsize(f) for f in files)
        cut = DAY(time.time() - self.keep_days * 86400)
        for f in files:
            if os.path.basename(f)[:10] >= today: break
            if tot <= self.budget and os.path.basename(f)[:10] >= cut: break
            tot -= os.path.getsize(f); freed += os.path.getsize(f); os.remove(f)
        return dict(files=len(glob.glob(os.path.join(self.dir, '*.jsonl*'))), mb=round(tot / 1e6, 1), freed_mb=round(freed / 1e6, 1))

    def info(self):
        files = sorted(glob.glob(os.path.join(self.dir, '*.jsonl*'))); days = sorted({os.path.basename(f)[:10] for f in files})
        if AIO.safe_on():          # V0.11 stage 1 (FB-4): prune() renames a day to .gz (via .gz.tmp) and deletes it while a page asks for this
            sz = [AIO.stat_or_none(f) for f in files if not AIO.transient(f)]; mb = sum(s[0] for s in sz if s) / 1e6
        else: mb = sum(os.path.getsize(f) for f in files) / 1e6
        return dict(days=len(days), first=days[0] if days else None, last=days[-1] if days else None, mb=round(mb, 1), budget_mb=round(self.budget / 1e6),
                    per_day_mb=round(mb / max(len(days), 1), 2), lines_since_start=self.n)

    # ------------------------------------------------------------- reading
    def day_rows(self, day):
        p, pg = self._path(day), self._path(day, True)
        if os.path.exists(pg):
            if day in self.cache: return self.cache[day]
            rows = self._read(gzip.open(pg, 'rb'))
            self.cache[day] = rows
            if len(self.cache) > 4: self.cache.pop(next(iter(self.cache)))
            return rows
        if os.path.exists(p):
            with self.lock: return self._read(open(p, 'rb'))
        return []

    @staticmethod
    def _read(f):
        out = []
        with f:
            try:
                for ln in f:
                    try: out.append(json.loads(ln))
                    except Exception: continue                     # a line cut by a crash is skipped, the rest is kept
            except EOFError: pass
        return out

    def days(self): return sorted({os.path.basename(f)[:10] for f in glob.glob(os.path.join(self.dir, '*.jsonl*'))})

    def at(self, t):
        """The last minute line at or before t (falling back to the first after it on the same day), and the events of +-30 minutes."""
        rows = self.day_rows(DAY(t)); m = [r for r in rows if r.get('k') == 'm']
        if not m:
            ds = [d for d in self.days() if d <= DAY(t)]
            if ds: rows = self.day_rows(ds[-1]); m = [r for r in rows if r.get('k') == 'm']
        if not m: return None
        ts = [r['t'] for r in m]; i = bisect.bisect_right(ts, t) - 1
        r = m[max(i, 0)]; ev = [x for x in rows if x.get('k') == 'e' and abs(x['t'] - t) <= 1800]
        return dict(r, events=ev, exact=abs(r['t'] - t) <= 90, source='snapshot')

    def range(self, t0, t1, kinds=('m', 'e'), acct=None, every=1):
        out = []; d = DAY(t0)
        while d <= DAY(t1):
            for r in self.day_rows(d):
                if t0 <= r['t'] <= t1 and r.get('k') in kinds and (acct is None or r.get('acct') in (None, acct) or acct in (r.get('real') or {}) or acct in (r.get('paper') or {})): out.append(r)
            d = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
        if every > 1:
            m = [r for r in out if r.get('k') == 'm'][::every]; out = sorted(m + [r for r in out if r.get('k') != 'm'], key=lambda r: r['t'])
        return out


# ----------------------------------------------------------------- the difference between two moments
def flat(snap):
    """The comparable numbers of a moment: {path: value}."""
    out = {}
    if not snap: return out
    out['מחיר'] = snap.get('px')
    for k, a in (snap.get('paper') or {}).items():
        for f in ('value', 'cash', 'btc', 'short_btc', 'target'): out[f'נייר/{k}/{f}'] = a.get(f)
    for k, a in (snap.get('real') or {}).items():
        for f in ('equity', 'usd', 'usd_hold', 'btc', 'btc_hold', 'core_target', 'pnl_pct', 'net_flows', 'mode'): out[f'אמיתי/{k}/{f}'] = a.get(f)
        out[f'אמיתי/{k}/פקודות פתוחות'] = len(a.get('orders') or [])
    for k, a in (snap.get('margin') or {}).items():
        for f in ('stage', 'equity'): out[f'מרג\'ין/{k}/{f}'] = a.get(f)
    return out


def compare(a, b):
    """Rows of what changed between moment a and moment b, plus orders that appeared and disappeared."""
    fa, fb = flat(a), flat(b); rows = []
    for k in sorted(set(fa) | set(fb)):
        x, y = fa.get(k), fb.get(k)
        if x == y: continue
        d = None
        try: d = round(float(y) - float(x), 8)
        except Exception: pass
        rows.append(dict(field=k, a=x, b=y, diff=d))
    oa = {(n, o.get('cid')): o for n, r in ((a or {}).get('real') or {}).items() for o in r.get('orders') or []}
    ob = {(n, o.get('cid')): o for n, r in ((b or {}).get('real') or {}).items() for o in r.get('orders') or []}
    return dict(rows=rows, added=[dict(acct=k[0], **v) for k, v in ob.items() if k not in oa], removed=[dict(acct=k[0], **v) for k, v in oa.items() if k not in ob],
                a_t=(a or {}).get('t'), b_t=(b or {}).get('t'))


def to_csv(rows, fields=None):
    """Minute lines to CSV with the flat columns (plus events as their own lines)."""
    flats = [(r['t'], r.get('k'), flat(r) if r.get('k') == 'm' else {'אירוע': f"{r.get('acct') or ''} {r.get('kind') or ''}: {r.get('text') or ''}"}) for r in rows]
    cols = fields or sorted({c for _, _, f in flats for c in f})
    b = io.StringIO(); w = csv.writer(b); w.writerow(['UTC', 'סוג'] + cols)
    for t, k, f in flats: w.writerow([time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t)), 'רגע' if k == 'm' else 'אירוע'] + [f.get(c, '') for c in cols])
    return '﻿' + b.getvalue()


# ----------------------------------------------------------------- before 8.0: rebuilt from what was saved
def rebuild(home, t):
    """A moment before the first snapshot, from: state/history*.csv (paper values every 5 minutes), state/live*/equity.csv
    (the real account's dollars, bitcoin and price every 5 minutes), the live event list (core targets, orders) and the ledgers.
    Marked source='rebuilt'. Held dollars and open orders were not logged before 8.0 and are left empty."""
    import pandas as pd
    out = dict(t=int(t), k='m', source='rebuilt', exact=False, paper={}, real={}, events=[], px=None)
    ts = pd.Timestamp(int(t), unit='s', tz='UTC')
    for f in glob.glob(os.path.join(home, 'state', 'history*.csv')):
        try:
            h = pd.read_csv(f); h['t'] = pd.to_datetime(h['t'], utc=True); h = h[h.t <= ts]
            if not len(h): continue
            r = h.iloc[-1]; cols = [c for c in h.columns if c not in ('t', 'px', 'hold', 'carry')]
            if out['px'] is None and 'px' in h.columns: out['px'] = _r(r['px'], 2); out['px_t'] = str(r['t'])[:16]
            for c in cols:
                key = 'd' if (os.path.basename(f) == 'history.csv' and c == 'value') else c      # history.csv is the old D account
                if key not in out['paper']: out['paper'][key] = dict(value=_r(r[c]), at=str(r['t'])[:16])
        except Exception: continue
    for d in glob.glob(os.path.join(home, 'state', 'live*')):
        name = 'main' if os.path.basename(d) == 'live' else os.path.basename(d)[5:]
        a = dict()
        try:
            rows = list(csv.DictReader(open(os.path.join(d, 'equity.csv'), encoding='utf-8')))
            rows = [r for r in rows if int(r['t']) <= t]
            if rows:
                r = rows[-1]; a.update(equity=_r(r['equity']), usd=_r(r['usd'], 4), btc=_r(r['btc'], 8), price=_r(r['price']), start_equity=_r(r.get('start_equity')),
                                       usd_hold=_r(r['usd_hold']) if r.get('usd_hold') not in (None, '') else None, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(int(r['t']))))
        except Exception: pass
        try:
            st = json.load(open(os.path.join(d, 'state.json'), encoding='utf-8')); evs = []
            for e in st.get('events') or []:
                try: te = int(dt.datetime.strptime(str(e.get('t'))[:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp())
                except Exception: continue
                if te <= t: evs.append((te, e))
                if te <= t and e.get('kind') == 'core' and 'יעד ליבה' in (e.get('text') or ''):
                    try: a['core_target'] = float(e['text'].rsplit(':', 1)[1].strip().rstrip('%')) / 100; a['core_target_from'] = e['t']
                    except Exception: pass
            out['events'] += [dict(t=te, k='e', acct=name, kind=e.get('kind'), text=e.get('text')) for te, e in evs if t - te <= 1800]
            fl = [f for f in st.get('flows') or [] if f.get('t', 0) <= t]
            if fl: a['net_flows'] = round(sum(f['usd'] for f in fl), 2)
        except Exception: pass
        if a: out['real'][name] = a
    return out if (out['paper'] or out['real']) else None


# ----------------------------------------------------------------- what if the price goes to X
def what_if(snap, x):
    """What the rules do if the price reaches x, from the open orders and stops of the moment: which fill, the balances after,
    each account's value. It is exact to the rules and says nothing about whether the market gets there."""
    out = dict(price=x, accounts=[])
    for name, a in (snap.get('real') or {}).items():
        usd, btc = a.get('usd') or 0., a.get('btc') or 0.; fills = []; fee = a.get('fee_rate') or .0025
        for o in a.get('orders') or []:
            p, q, side = o.get('price') or 0., (o.get('qty') or 0.) - (o.get('filled') or 0.), o.get('side'); stop = o.get('stop')
            hit = (side == 'buy' and x <= p) or (side == 'sell' and x >= p) if not stop else ((side == 'sell' and x <= stop) or (side == 'buy' and x >= stop))
            if hit and q > 0:
                px_ = p if not stop else min(p, x) if side == 'sell' else max(p, x)
                if side == 'buy': usd -= q * px_ * (1 + fee); btc += q
                else: usd += q * px_ * (1 - fee); btc -= q
                fills.append(dict(cid=o.get('cid'), side=side, qty=q, price=px_, sleeve=o.get('sleeve')))
        out['accounts'].append(dict(acct=name, kind='real', fills=fills, usd=round(usd, 2), btc=round(btc, 8), value=round(usd + btc * x, 2), value_now=a.get('equity')))
    for k, a in (snap.get('paper') or {}).items():
        if a.get('cash') is None: continue
        v = a['cash'] + (a.get('btc') or 0.) * x + (a.get('short_btc') or 0.) * ((a.get('short_entry') or x) - x)
        out['accounts'].append(dict(acct=k, kind='paper', fills=[], value=round(v, 2), value_now=a.get('value')))
    return out
