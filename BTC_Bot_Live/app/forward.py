"""V0.11 stage 2, batch S2D (B5, X5): the forward-data collectors that start the clock (enforce.collect, default on).

A number that is only ever collected from today on, or that its vendor deletes after a while, is lost for good on every day the bot does not take
it. pit_append() is the one way in: each value with the moment this computer first saw it, the vendor's clock, the address, the hash of the raw
answer (kept, once, in data/raw) and the shape of the answer (schema). A value that changes later is a NEW line that names the one it revises;
nothing is ever overwritten. The rows a stream had on its first run are marked bf (backfilled): their first_seen says nothing about when the
world knew them, so point-in-time studies start at the first line without bf.
STREAMS says for each stream how long its vendor keeps it: silence longer than two periods is told; silence longer than half of the vendor's
window is a late stream (a line of the daily summary), and at three quarters of it an alarm (what is not taken by the end of the window is gone):
one phone message for all the late streams together. Once a week the oldest record each vendor still serves is looked
up, so a window that shrank is seen. An answer whose shape changed keeps its raw form and flags the parser.
Public addresses only: no key, no account, no order. Nothing here feeds a direction rule or a decision (tests/test_v011_s2d.py). Stdlib only."""
import gzip, hashlib, json, os, time

DAY = 86400.
# name: (what, period s, vendor's window in days (None: it keeps everything), alarm after days, P0, hypotheses and the days they need)
STREAMS = {
    'dvol_1m': ('DVOL כל דקה (Deribit)', 21600., 186., 90., True, {'V6 / H1: תנודתיות תוך-יומית': 365}),
    'okx_funding': ('מימון OKX', 3600., 92., 45., True, {'carry: מימון בין בורסות': 365}),
    'okx_putcall': ('יחס put/call של אופציות (OKX)', 43200., 72., 36., True, {'אופציות: put/call כמדד קהל': 365}),
    'kraken_funding': ('מימון Kraken', 7 * 86400., 371., 180., True, {'carry: מימון בין בורסות': 365}),
    'fear_greed': ('פחד ותאוות בצע', 21600., None, 7., False, {'סנטימנט H3: בנקודת הזמן': 365}),
    'fred': ('סדרות FRED', 43200., None, 7., False, {'מאקרו H6: בנקודת הזמן': 365}),
    'etf_flows': ('זרימות ETF', 21600., None, 7., False, {'זרימות H2: בנקודת הזמן': 365}),
    'coinmetrics': ('on-chain (Coin Metrics)', 43200., None, 7., False, {'on-chain בנקודת הזמן': 365}),
    'venue_shadow': ('ספרי Hyperliquid ו-OKX בדקת ההחלטה', 86400., 0., 2., True, {'VD-H6: בורסה חלופית': 90}),
    'ubtc_peg': ('הצמדת UBTC לביטקוין', 3600., 0., 2., True, {'VD-H6: יציבות UBTC': 90}),
}


def _load(p, d):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception: return d


def _dump(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, p)


def _h(x): return hashlib.sha256(x if isinstance(x, bytes) else str(x).encode()).hexdigest()


def shape(x, depth=3):
    """the shape of an answer: the names and kinds of its fields, not its values"""
    if isinstance(x, dict): return {k: shape(v, depth - 1) for k, v in sorted(x.items())} if depth else '{}'
    if isinstance(x, list): return [shape(x[0], depth - 1), len(x[0]) if isinstance(x[0], list) else 0] if x and depth else []
    return 'n' if isinstance(x, (int, float)) and not isinstance(x, bool) else type(x).__name__


class Store:
    """the point-in-time store: data/pit/streams/<stream>.jsonl (lines, append only), .known.json (each key's last value's hash and line time),
    data/raw/<stream>/<month>/<day>_<sha>.gz (the answers as they came), data/pit/streams/_status.json"""
    def __init__(self, home, clock=time.time, log=None, streams=None):
        self.home = home; self.clock = clock; self.log = log or (lambda *a: None); self.streams = STREAMS if streams is None else streams
        self.d = os.path.join(home, 'data', 'pit', 'streams'); self.raw = os.path.join(home, 'data', 'raw'); self._raws = {}; self.st = _load(os.path.join(self.d, '_status.json'), {}); self.forgot = {}
        for name in self.streams:
            try: self._check(name)
            except Exception as e: self.log('forward data check', name, type(e).__name__)

    def _check(self, name):
        """at a start: a row that known.json names and no readable line of the stream holds (a line torn by a power cut, or glued to one) is forgotten
        there, so it is written again while the source still has it. The lines themselves are never touched"""
        kp = os.path.join(self.d, name + '.known.json'); K = _load(kp, None)
        if not isinstance(K, dict): return 0
        L = self._known(name); lost = [k for k in K if k not in L or L[k][0] != K[k][0]]
        if not lost: return 0
        for k in lost: K.pop(k) if k not in L else K.update({k: L[k]})
        _dump(kp, K); self.forgot[name] = len(lost); self.log('forward data:', name, len(lost), 'rows were not readable and will be collected again'); return len(lost)

    def _s(self, name): return self.st.setdefault(name, dict(first=None, first_pit=None, last=None, last_new=None, rows=0, revised=0, days={}, schema=None, schema_v=0, drift=None, oldest=None, err=None, tries=0))

    def keep_raw(self, name, raw):
        """the answer as it came, once (by its hash); its hash"""
        sha = _h(raw); day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); d = os.path.join(self.raw, name, day[:7]); p = os.path.join(d, f'{day}_{sha[:24]}.gz')
        L = self._raws.get(d)
        if L is None: L = self._raws[d] = {f[11:-3] for f in os.listdir(d) if f.endswith('.gz')} if os.path.isdir(d) else set()
        if sha[:24] not in L and not (len(raw) > 200000 and self._week(name)):      # a long history that is served whole: its raw form once a week is enough
            L.add(sha[:24]); os.makedirs(d, exist_ok=True)
            with open(p + '.tmp', 'wb') as f, gzip.GzipFile(fileobj=f, mode='wb', mtime=0) as g: g.write(raw)
            os.replace(p + '.tmp', p)
        return sha

    def _week(self, name):
        """an answer of this stream was kept in the last six days"""
        for i in range(6):
            day = time.strftime('%Y-%m-%d', time.gmtime(self.clock() - i * DAY)); d = os.path.join(self.raw, name, day[:7])
            if os.path.isdir(d) and any(f.startswith(day) for f in os.listdir(d)): return True
        return False

    def pit_append(self, name, rows, url='', raw=b'', srv=None, schema=None, bf=None):
        """rows: [(key, value)]. Every value not seen before under its key is one new line; a changed one names the line it revises (rev_of: the
        first_seen_at of the value before it). Nothing written before is touched. bf(key) says a row is history being filled in, not news
        (default: everything of the stream's first call). Returns (new, revised)"""
        now = round(float(self.clock()), 1); s = self._s(name); first = s['first'] is None; kp = os.path.join(self.d, name + '.known.json'); K = _load(kp, None); new = rev = 0; out = []; pit = False
        if K is None: K = self._known(name)                             # lost or never written: read back from the lines, so nothing is written twice
        sha = self.keep_raw(name, raw) if raw else None; sv = _h(json.dumps(schema, sort_keys=True))[:12] if schema is not None else None
        if sv and s['schema'] and sv != s['schema']: s['drift'] = dict(t=now, was=s['schema'], now=sv); s['schema_v'] += 1; self.log('forward data: the answer of', name, 'changed its shape')
        if sv: s['schema'] = sv
        for k, v in rows:
            k = str(k); h = _h(json.dumps(v, sort_keys=True))[:16]; o = K.get(k)
            if o and o[0] == h: continue
            r = dict(k=k, v=v, first_seen_at=now, srv=srv, url=url, raw=sha and sha[:24], schema=s['schema_v'])
            b_ = first if bf is None else bool(bf(k))
            if b_: r['bf'] = 1
            else: pit = True
            if o: r['rev_of'] = o[1]; rev += 1
            else: new += 1
            K[k] = [h, now]; out.append(r)
        if out:
            os.makedirs(self.d, exist_ok=True); jp = os.path.join(self.d, name + '.jsonl'); nl = b''
            try:                                          # a file whose last line was cut (a power loss) gets its end of line first: the new row is not glued to it
                with open(jp, 'rb') as f: f.seek(-1, 2); nl = b'' if f.read(1) == b'\n' else b'\n'
            except OSError: pass
            with open(jp, 'ab') as f: f.write(nl + ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in out).encode('utf-8')); f.flush(); os.fsync(f.fileno())
            _dump(kp, K); s['last_new'] = now; s['rows'] += len(out); s['revised'] += rev
            if pit: s['first_pit'] = s['first_pit'] or now
        s['first'] = s['first'] or now; s['last'] = now; s['err'] = None; d = time.strftime('%Y-%m-%d', time.gmtime(now)); s['days'][d] = s['days'].get(d, 0) + 1
        for x in sorted(s['days'])[:-800]: s['days'].pop(x)
        self.save(); return new, rev

    def _known(self, name):
        K = {}
        try:
            for x in open(os.path.join(self.d, name + '.jsonl'), encoding='utf-8', errors='replace'):
                try: r = json.loads(x); K[r['k']] = [_h(json.dumps(r['v'], sort_keys=True))[:16], r['first_seen_at']]
                except (ValueError, KeyError, TypeError): pass
        except OSError: pass
        return K

    def parser_failed(self, name, raw, err):
        """an answer the parser did not understand: its raw form is kept, the parser is flagged, the collection goes on"""
        s = self._s(name); sha = self.keep_raw(name, raw) if raw else None; s['drift'] = dict(t=round(float(self.clock()), 1), raw=sha and sha[:24], err=str(err)[:160]); s['err'] = str(err)[:160]; self.save()

    def failed(self, name, err): s = self._s(name); s['err'] = str(err)[:160]; s['tries'] += 1; self.save()

    def probe(self, name, oldest_days):
        """the weekly look at the oldest record the vendor still serves (days ago)"""
        s = self._s(name); s['oldest'] = dict(t=round(float(self.clock()), 1), days=None if oldest_days is None else round(float(oldest_days), 1)); self.save()

    def probe_due(self, name): o = self._s(name)['oldest']; return bool(self.streams[name][2]) and (o is None or float(self.clock()) - o['t'] >= 7 * DAY)

    def ack_drift(self, name): self._s(name)['drift'] = None; self.save()

    def save(self):
        try: _dump(os.path.join(self.d, '_status.json'), self.st)
        except Exception as e: self.log('forward data status', type(e).__name__)

    # ---------------------------------------------------------------- what is late, what is about to be lost
    def alarms(self, now=None, started=None, half=.5, last=.75):
        """[(level, stream, text)]: 'late' = half of the vendor's window (or its own limit) passed since the last good answer; 'deadline' = three
        quarters of the window passed (what is not collected by its end is gone; a stream its vendor keeps whole has none, and one whose vendor keeps nothing
        has only this); 'stale' = a P0
        stream silent for more than two periods; 'window' = the vendor now keeps less than three quarters of what it did; 'schema' = the shape
        changed. A stream that never answered counts from `started` (its first run)"""
        now = float(self.clock()) if now is None else now; out = []
        for name, (he, per, win, lim, p0, _) in self.streams.items():
            s = self.st.get(name) or {}; base = s.get('last') or started or now; age = now - float(base); lim_ = min(lim, half * win) if win else lim
            if age > lim_ * DAY: out.append(('deadline' if win is not None and age > max(last * win, lim_) * DAY else 'late', name, f'{he}: בלי נתון חדש {age / DAY:.0f} ימים' + (f'; הספק שומר {win:.0f} ימים בלבד, ומה שלא נאסף עד אז אבד' if win else '' if win is None else '; הספק לא שומר היסטוריה, ומה שלא נאסף אבד')))
            elif p0 and age > 2 * per: out.append(('stale', name, f'{he}: בלי תשובה {age / 3600:.0f} שעות'))
            o = s.get('oldest') or {}
            if win and o.get('days') is not None and o['days'] < .75 * win: out.append(('window', name, f"{he}: הספק שומר עכשיו רק {o['days']:.0f} ימים (היה {win:.0f})"))
            if s.get('drift'): out.append(('schema', name, f'{he}: מבנה התשובה השתנה. התשובה הגולמית נשמרת; הקריאה שלה צריכה בדיקה'))
        return out

    def missing(self, name, now=None):
        """the whole days since the first answer on which the stream gave nothing"""
        now = float(self.clock()) if now is None else now; s = self.st.get(name) or {}
        if not s.get('first'): return []
        a = int(s['first'] // DAY) + 1; b = int(now // DAY); return [d for d in (time.strftime('%Y-%m-%d', time.gmtime(i * DAY)) for i in range(max(a, b - 800), b)) if d not in s['days']]

    def clock_view(self, now=None):
        """the data clock: per stream, how many days were collected, the first point-in-time day, and how many days each hypothesis still needs"""
        now = float(self.clock()) if now is None else now; rows = []
        for name, (he, per, win, lim, p0, hyp) in self.streams.items():
            s = self.st.get(name) or {}; fp = s.get('first_pit') or s.get('first'); miss = self.missing(name, now); n = 0 if not fp else max(0, int(now // DAY) - int(fp // DAY)); pit = max(0, n - len([m for m in miss if m >= time.strftime('%Y-%m-%d', time.gmtime(fp or 0))]))
            rows.append(dict(name=name, he=he, p0=p0, days=pit, first=None if not s.get('first') else time.strftime('%Y-%m-%d', time.gmtime(s['first'])), first_pit=None if not s.get('first_pit') else time.strftime('%Y-%m-%d', time.gmtime(s['first_pit'])),
                             missing=len(miss), last=s.get('last'), rows=s.get('rows', 0), revised=s.get('revised', 0), window_days=win, alarm_days=lim, oldest=(s.get('oldest') or {}).get('days'), err=s.get('err'), drift=bool(s.get('drift')),
                             need=[dict(he=k, days=v, left=max(0, v - pit)) for k, v in hyp.items()]))
        return rows


def server_time(headers):
    """the vendor's clock from its answer (HTTP Date), epoch s, or None"""
    try:
        import email.utils as EU; return round(EU.parsedate_to_datetime(headers.get('Date')).timestamp(), 0)
    except Exception: return None


# ---------------------------------------------------------------- the parsers: an answer -> [(key, value)] (pure; an unknown shape raises)
def p_dvol_1m(j):
    """one line an hour: its sixty minutes [open, high, low, close] (only whole hours: the running one comes next time)"""
    H = {}
    for t, o, h, l, c in j['result']['data']: H.setdefault(int(t) // 3600000 * 3600, {})[int(t) // 60000 % 60] = [float(o), float(h), float(l), float(c)]
    return [(h, [[m] + v[m] for m in sorted(v)]) for h, v in sorted(H.items()) if len(v) == 60]


def p_okx_funding(j): return [(int(x['fundingTime']), dict(rate=float(x['fundingRate']), realized=float(x.get('realizedRate') or x['fundingRate']))) for x in reversed(j['data'])]


def p_okx_putcall(j):
    """the running day's row changes until it closes: only closed days (the newest row is left for tomorrow)"""
    R = sorted((int(x[0]), float(x[1]), float(x[2])) for x in j['data']); return [(t, dict(oi=a, vol=b)) for t, a, b in R[:-1]]


def p_kraken_funding(j): return [(x['timestamp'], dict(rel=float(x['relativeFundingRate']), abs=float(x['fundingRate']))) for x in j['rates']]


def p_fear_greed(j): return [(int(x['timestamp']), int(x['value'])) for x in reversed(j['data'])]


def p_fred(series, text):
    L = text.strip().splitlines()
    if not L or ',' not in L[0] or 'date' not in L[0].lower(): raise ValueError('not a FRED table')
    return [(f'{series}|{a}', None if b in ('.', '') else float(b)) for a, b in (x.split(',')[:2] for x in L[1:] if ',' in x)]


def p_etf(j):
    """the flows by day, whatever the vendor calls the list: every record that has a date"""
    R = j if isinstance(j, list) else next((v for k, v in sorted(j.items()) if isinstance(v, list) and v and isinstance(v[0], dict) and any('date' in q.lower() or q == 't' for q in v[0])), None)
    if R is None: raise ValueError('no daily list')
    k = next(q for q in R[0] if 'date' in q.lower() or q == 't'); return [(x[k], {a: b for a, b in x.items() if a != k}) for x in R]


def p_coinmetrics(rows): return [(str(r['time'])[:10], {k: v for k, v in r.items() if k not in ('time', 'asset') and v is not None}) for r in rows]


def book_brief(bids, asks, usd=(1000., 10000.)):
    """a venue's book at one moment: the mid, the half-spread, and the cost in bp of buying and selling each size against the mid"""
    b = [(float(p), float(q)) for p, q in bids]; a = [(float(p), float(q)) for p, q in asks]
    if not b or not a or a[0][0] < b[0][0]: raise ValueError('not a book')
    mid = (a[0][0] + b[0][0]) / 2.; o = dict(mid=mid, half_bp=round((a[0][0] - b[0][0]) / 2. / mid * 1e4, 3))
    for u in usd:
        for nm, L in (('buy', a), ('sell', b)):
            left = u; q = 0.
            for p, z in L:
                t = min(left, p * z); q += t / p; left -= t
                if left <= 1e-9: break
            o[f'{nm}_{u:.0f}_bp'] = None if left > 1e-9 else round(abs(u / q / mid - 1.) * 1e4, 3)
    return o


def p_hl_book(j): return book_brief(*[[(x['px'], x['sz']) for x in side] for side in j['levels'][:2]])


def p_okx_book(j): d = j['data'][0]; return book_brief([x[:2] for x in d['bids']], [x[:2] for x in d['asks']])


def hl_spot_name(meta, token='UBTC'):
    """the name Hyperliquid gives the UBTC/USDC pair (its spotMeta: tokens and universe)"""
    T = {t['name']: t['index'] for t in meta['tokens']}; u = next(x for x in meta['universe'] if x['tokens'] == [T[token], T['USDC']]); return u['name']


def peg_bp(ubtc_mid, btc_usd, usdc_usd): return round((float(ubtc_mid) * float(usdc_usd) / float(btc_usd) - 1.) * 1e4, 2)


def oldest_by_halving(has, lo=1., hi=400., steps=7):
    """how many days back a vendor still answers: has(days ago) -> True when it does. The answer is within (hi - lo) / 2**steps days"""
    if has(hi): return hi
    if not has(lo): return 0.
    for _ in range(steps):
        m = (lo + hi) / 2.
        if has(m): lo = m
        else: hi = m
    return lo
