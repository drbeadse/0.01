"""V0.03: one history from every earlier install, backup and export (the user's request: "that not everything starts from point 0").

Why: each version installed in a new folder started from nothing (9.9.23 on 7.12, 9.9.24 on 9.12, state_existed false), so the loop's
families had 3 days, the real account counted from 9.12, and the evidence the decisions need (56 loop days, 14 live days after a seed,
30 live days for profit, scored forecasts) was thrown away every few days.

What it does: reads sources (an earlier bot folder that still holds state, the baseline folder shipped in the package, a backup zip or a
"for Claude" export zip) READ ONLY, and adds to this folder only what it does not have. It never overwrites a newer record:
  loop ledger and paper histories   days before this folder's first day are put in front; the older piece is scaled so its last value
                                    meets the next piece's first one (the seam is a day of zero return for every family and for V7 alike,
                                    as loop.series_seeded does); a family whose rule changed in a version (loop.FAM_SINCE) takes no day
                                    from an older version
  append-only logs                  rows (or lines) whose key is not here are added, then sorted by time
  the real account                  journal, equity, the exchange's order history and the fills' costs, by time / order id / cid
  lessons                           by their key (a lesson the user promoted in an old folder comes back 'ready': promoting is a click)
  day files and result folders      a file that is not here is copied (recordings: the last 14 days only, as the backup)
Never read: pickles (*.pkl), keys, config.json, token.txt, port.txt, logs, caches. A path that leaves its folder is refused.
Each source is merged once (state/lineage.json keeps its signature and what it added); merging the same source again adds nothing."""
import os, io, re, csv, json, time, glob, shutil, zipfile, hashlib, datetime as dt

SKIP = re.compile(r'(\.pkl$|(^|/)secrets/|(^|/)config\.json$|(^|/)token\.txt$|(^|/)port\.txt$|\.log$|(^|/)analog/|(^|/)unified/|(^|/)__pycache__/|(^|/)restore/)')
UNION_CSV = {'state/live/journal.csv': ('t', 'kind', 'cid', 'sleeve', 'side', 'qty'), 'state/live/equity.csv': ('t',), 'state/live/history_twin.csv': ('t',),
             'state/predictions.csv': ('key',), 'state/gaps.csv': ('thr_pct', 'start', 'end', 'dir'), 'state/journal.csv': ('date',), 'learn/forecasts.csv': ('made', 'h', 'target'),
             'state/mtf_log.csv': ('t', 'h'), 'state/forecasts/swq.csv': ('key',), 'state/reconcile/ledger_live.csv': None, 'state/live/cancels.csv': None,
             'state/history_controls_ledger.csv': None}
UNION_CSV_GLOB = {'state/ledger_*.csv': None, 'state/ledger.csv': None}
UNION_LINES = ('state/events.csv', 'state/heartbeat.csv', 'state/nowcast_*.csv')
UNION_JSONL = {'state/consensus.jsonl': 'day', 'state/alloc_log.jsonl': None, 'state/market_state_log.jsonl': None, 'state/regime.jsonl': None,
               'state/risk_log.jsonl': None, 'state/research_log.jsonl': None, 'state/arena_plans.jsonl': None, 'state/surprise/log.jsonl': 't',
               'state/decisions/*.jsonl': 'cycle_id', 'state/experience/*.jsonl': None, 'state/live/blocks/*.jsonl': None, 'state/consent_log.jsonl': None}
CHAIN_CSV = ('state/history.csv', 'state/history_v*.csv', 'state/history_controls.csv', 'state/history_s1.csv')
NOT_SCALED = {'t', 'px', 'price', 'carry', 'time'}
COPY_DAYS = ('data/record', 'state/snapshots')                     # day folders: the last RECORD_DAYS days only
COPY_ALL = ('state/missed', 'learn')                               # day or result files that are only added
DATA_SKIP = {'historical', 'updates', 'official', 'eth', 'coins', 'hist', 'collect', 'record'}   # public data downloads again; collect: the live folder's own
RECORD_DAYS = 14
# V0.11 (stage 0, S0-25: continuity.safe_chains, default on): the paper ledgers (state/ledger*.csv) are recomputed by the engine from this
# account's own start at the first bar, so a merged row only made that bar's comparison differ (a false "N previous decisions changed"
# alarm); and the decision record (state/decisions/YYYY-MM.jsonl) is a hash chain: lines of another folder interleaved by time cut it at
# the first foreign line (decisions.verify failed). Now the ledgers are not merged, and another folder's record is kept as it is under
# state/decisions/imported/<that folder>/ (it verifies on its own; this folder's chain readers list only the top-level month files).
# Off ("continuity": {"safe_chains": false}): V0.10 (both unioned).
RECOMPUTED = ('state/ledger_*.csv', 'state/ledger.csv')
CHAINED = ('state/decisions/*.jsonl',)
IMPORTED = 'state/decisions/imported'
# V0.11 (stage 0, S0-24: continuity.live_strict, default on): the real account's files (state/live/*: the main account's journal, value
# log, twin record, the exchange's order history and the fills' costs; and the loop's 'real' families) come from a source only when it
# is the same main account: this folder's main key file (secrets/cex_keys.json) has the same fingerprint as the source's, or this folder
# has no main key and the source is the folder it continued (state/continued.json), or a backup zip whose manifest holds the same main
# fingerprint. Until V0.10 a folder with no keys yet took every source's (a main account and a sub-account: one value log of both, a
# drawdown no account had). The loop's approvals and control state (envelope, autonomy, pending, ...) come only with the same account.
# Off ("continuity": {"live_strict": false}): V0.10.
LIVE_FP_FILE = 'cex_keys.json'                                     # the main account's key file: state/live/ is that account's folder
REAL_KEYS = ('real_twr_anchor', 'hv_books')                        # the real account's figures beside the ledger's 'real' families
CONTROL_KEYS = ('envelope', 'autonomy', 'pending', 'loop_paused', 'seed', 'authority')   # approvals to move real money, and the loop's control


def _cfg(home, key, default=True):
    """continuity.<key> of this folder: config.json, else config.example.json"""
    for f in ('config.json', 'config.example.json'):
        try:
            v = (json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get(key, default)
            return default if v is None else bool(v)
        except Exception: continue
    return default


def _real_fam(f): return f == 'real' or str(f).startswith('real_')


def _now(): return time.strftime('%Y-%m-%d %H:%M:%S')


class Source:
    """a folder (a bot install or the package's baseline/<day>/ folder) or a zip (a backup: state/... at the root; an export: files/state/...)"""
    def __init__(self, path):
        self.path = os.path.abspath(path); self.z = None; self.pre = ''; self.names = None
        if os.path.isdir(self.path): self.kind = 'folder'
        elif zipfile.is_zipfile(self.path):
            self.kind = 'zip'; self.z = zipfile.ZipFile(self.path); n = self.z.namelist()
            self.pre = 'files/' if any(x.startswith('files/state/') for x in n) else ''
            self.names = [x[len(self.pre):] for x in n if x.startswith(self.pre) and not x.endswith('/')]
        else: raise ValueError('לא תיקייה ולא קובץ zip')
        self.version = self._version()

    def _version(self):
        for f in ('baseline.json', 'backup_manifest.json', 'README_FOR_CLAUDE.json'):
            try:
                d = json.loads(self.read(f, raw=True) or b'{}'); v = d.get('version') or d.get('bot_version') or d.get('pkg')
                if v: return str(v).replace('BTC_Bot_Live_v', '').replace('.zip', '').lstrip('Vv')
            except Exception: pass
        try:
            import upgrade as UPG; v = UPG.version_of(self.path) if self.kind == 'folder' else None
            if v and v != '?': return v
        except Exception: pass
        try:
            h = json.loads(self.read('state/install.json') or b'{}').get('history') or []
            if h: return str(h[-1].get('version'))
        except Exception: pass
        return None

    @staticmethod
    def safe(rel):
        r = (rel or '').replace('\\', '/')
        return bool(r) and not r.startswith('/') and '..' not in r.split('/') and ':' not in r and not SKIP.search(r)

    def files(self, prefix):
        prefix = prefix.rstrip('/') + '/'
        if self.kind == 'zip': return sorted(x for x in self.names if x.startswith(prefix) and self.safe(x))
        root = os.path.join(self.path, *prefix.strip('/').split('/')); out = []
        for r, ds, fs in os.walk(root):
            for f in fs:
                rel = os.path.relpath(os.path.join(r, f), self.path).replace(os.sep, '/')
                if self.safe(rel): out.append(rel)
        return sorted(out)

    def glob(self, pat):
        if self.kind == 'zip':
            rx = re.compile('^' + re.escape(pat).replace('\\*', '[^/]*') + '$'); return sorted(x for x in self.names if rx.match(x) and self.safe(x))
        return sorted(os.path.relpath(p, self.path).replace(os.sep, '/') for p in glob.glob(os.path.join(self.path, *pat.split('/'))) if self.safe(os.path.relpath(p, self.path).replace(os.sep, '/')))

    def read(self, rel, raw=False):
        if not raw and not self.safe(rel): return None
        try:
            if self.kind == 'zip': return self.z.read(self.pre + rel)
            p = os.path.join(self.path, *rel.split('/'))
            return open(p, 'rb').read() if os.path.isfile(p) else None
        except Exception: return None

    def sig(self):
        try:
            if self.kind == 'zip': st = os.stat(self.path); return f'zip:{self.path}:{st.st_size}:{int(st.st_mtime)}'
            hb = [os.path.join(self.path, 'state', f) for f in ('heartbeat.csv', 'loop.json', 'history.csv')]
            return f'folder:{self.path}:' + ':'.join(str(int(os.path.getmtime(p))) for p in hb if os.path.exists(p))
        except Exception: return f'?:{self.path}'


# ---- small file helpers (atomic writes, tolerant reads)
def _w(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + '.lin.tmp'
    open(tmp, 'wb').write(data if isinstance(data, bytes) else data.encode('utf-8')); os.replace(tmp, path)


def _rows(b):
    if not b: return None, []
    t = b.decode('utf-8', 'replace').replace('\r\n', '\n'); r = list(csv.reader(io.StringIO(t)))
    return (r[0], [x for x in r[1:] if x]) if r else (None, [])


def _csv_bytes(head, rows):
    s = io.StringIO(); w = csv.writer(s, lineterminator='\n'); w.writerow(head); w.writerows(rows); return s.getvalue().encode('utf-8')


def _tkey(v):
    """a sortable time from an epoch (s or ms) or an ISO-like text"""
    try:
        f = float(v); return f / 1000. if f > 1e11 else f
    except Exception: pass
    try: return dt.datetime.fromisoformat(str(v).replace('Z', '+00:00').replace('T', ' ')[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: return 0.


def union_csv(home, src, rel, key, rep):
    h2, r2 = _rows(src.read(rel))
    if not h2 or not r2: return 0
    p = os.path.join(home, *rel.split('/')); h1, r1 = _rows(open(p, 'rb').read() if os.path.exists(p) else None)
    if not h1: h1, r1 = h2, []
    idx2 = {c: i for i, c in enumerate(h2)}; kcols = [c for c in (key or h1) if c in h1]
    if not kcols: return 0
    k1 = {tuple(x[h1.index(c)] if h1.index(c) < len(x) else '' for c in kcols) for x in r1}; add = []
    for x in r2:
        y = [x[idx2[c]] if c in idx2 and idx2[c] < len(x) else '' for c in h1]; k = tuple(y[h1.index(c)] for c in kcols)
        if k in k1: continue
        k1.add(k); add.append(y)
    if not add: return 0
    rows = r1 + add; ti = 0 if h1 else None
    try: rows.sort(key=lambda x: _tkey(x[ti]) if ti is not None and x else 0.)
    except Exception: pass
    _w(p, _csv_bytes(h1, rows)); rep[rel] = rep.get(rel, 0) + len(add); return len(add)


def union_lines(home, src, rel, rep):
    b = src.read(rel)
    if not b: return 0
    p = os.path.join(home, *rel.split('/')); L1 = open(p, 'rb').read().decode('utf-8', 'replace').splitlines() if os.path.exists(p) else []
    s1 = set(L1); add = [l for l in b.decode('utf-8', 'replace').splitlines() if l.strip() and l not in s1]
    if not add: return 0
    L = L1 + add; L.sort(key=lambda l: _tkey(re.split(r'[\t,]', l, 1)[0]))
    _w(p, '\n'.join(L) + '\n'); rep[rel] = rep.get(rel, 0) + len(add); return len(add)


def _tof(d):
    for k in ('t', 'day', 'bar', 'logged', 'made', 'opened'):
        if isinstance(d, dict) and d.get(k) is not None: return _tkey(d[k])
    return 0.


def union_jsonl(home, src, rel, key, rep):
    b = src.read(rel)
    if not b: return 0
    p = os.path.join(home, *rel.split('/')); L1 = open(p, 'rb').read().decode('utf-8', 'replace').splitlines() if os.path.exists(p) else []
    def k_(l):
        try: d = json.loads(l)
        except Exception: return None, None
        return (str(d.get(key)) if key and isinstance(d, dict) and d.get(key) is not None else hashlib.sha1(l.strip().encode('utf-8')).hexdigest()), d
    have = {k_(l)[0] for l in L1 if l.strip()}; add = []
    for l in b.decode('utf-8', 'replace').splitlines():
        if not l.strip(): continue
        k, d = k_(l)
        if k is None or k in have: continue
        have.add(k); add.append(l)
    if not add: return 0
    L = [l for l in L1 if l.strip()] + add
    def tk(l):
        try: return _tof(json.loads(l))
        except Exception: return 0.
    L.sort(key=tk); _w(p, '\n'.join(L) + '\n'); rep[rel] = rep.get(rel, 0) + len(add); return len(add)


def chain_csv(home, src, rel, rep):
    """paper accounts restart at their own start in each folder: the older rows go in front, each value column scaled at the seam"""
    h2, r2 = _rows(src.read(rel))
    if not h2 or not r2: return 0
    p = os.path.join(home, *rel.split('/')); h1, r1 = _rows(open(p, 'rb').read() if os.path.exists(p) else None)
    if not h1 or not r1:
        _w(p, _csv_bytes(h2, r2)); rep[rel] = rep.get(rel, 0) + len(r2); return len(r2)
    t0 = _tkey(r1[0][0]); old = [x for x in r2 if x and _tkey(x[0]) < t0]
    if not old: return 0
    i2 = {c: i for i, c in enumerate(h2)}; out = []
    scale = {}
    for c in h1:
        if c in NOT_SCALED or c not in i2: continue
        try:
            a = next(float(x[h1.index(c)]) for x in r1 if h1.index(c) < len(x) and x[h1.index(c)] not in ('', 'nan'))
            b = next(float(x[i2[c]]) for x in reversed(old) if i2[c] < len(x) and x[i2[c]] not in ('', 'nan'))
            scale[c] = a / b if b else None
        except Exception: scale[c] = None
    for x in old:
        y = []
        for c in h1:
            v = x[i2[c]] if c in i2 and i2[c] < len(x) else ''
            if scale.get(c) and v not in ('', 'nan'):
                try: v = repr(round(float(v) * scale[c], 6))
                except Exception: pass
            y.append(v)
        out.append(y)
    _w(p, _csv_bytes(h1, out + r1)); rep[rel] = rep.get(rel, 0) + len(out); return len(out)


def _vkey(v):
    try:
        import upgrade as UPG; return UPG.vkey(v)
    except Exception: return (0,)


def merge_loop(home, src, rep, since=None, real_ok=True):
    """the loop's ledger: each family gets the days before its first day here (scaled at the seam); the weekly decisions log is joined.
    real_ok False (V0.11, continuity.live_strict): not the real account's families ('real', 'real_*') nor its figures, and on a first copy
    not the approvals and control state either (the loop starts them from its defaults)"""
    b = src.read('state/loop.json')
    if not b: return 0
    try: S = json.loads(b)
    except Exception: return 0
    p = os.path.join(home, 'state', 'loop.json')
    try: C = json.load(open(p, encoding='utf-8'))
    except Exception: C = None
    if C is None:
        if not real_ok and isinstance(S, dict):
            S = {k: v for k, v in S.items() if k not in REAL_KEYS and k not in CONTROL_KEYS}
            if isinstance(S.get('ledger'), dict): S['ledger'] = {f: v for f, v in S['ledger'].items() if not _real_fam(f)}
            rep['_real_skipped'] = 1
        _w(p, json.dumps(S, ensure_ascii=False)); rep['state/loop.json'] = sum(len(v or []) for v in (S.get('ledger') or {}).values()); return rep['state/loop.json']
    since = since or {}; n = 0; L1 = C.setdefault('ledger', {}); prov = C.setdefault('lineage', {})
    for f, rows in (S.get('ledger') or {}).items():
        if not rows: continue
        if not real_ok and _real_fam(f): rep['_real_skipped'] = 1; continue
        s_ = since.get(f)
        if s_ and src.version and _vkey(src.version) < _vkey(s_): prov.setdefault(f, {}).setdefault('refused', []).append(dict(version=src.version, why=f'הכלל של המשפחה השתנה בגרסה {s_}')); continue
        cur = L1.get(f) or []
        if cur:
            d0 = str(cur[0][0])[:10]; old = [r for r in rows if str(r[0])[:10] < d0]
            if not old: continue
            try: k = float(cur[0][1]) / float(old[-1][1])
            except Exception: k = None
            if not k or k <= 0: continue
            add = [[r[0], round(float(r[1]) * k, 6)] + list(r[2:]) for r in old]
            L1[f] = add + cur; seam = d0
        else:
            add = [list(r) for r in rows]; L1[f] = add; seam = None
        n += len(add); pv = prov.setdefault(f, {}); pv.setdefault('days_from', {}); pv['days_from'][str(src.version)] = pv['days_from'].get(str(src.version), 0) + len(add)
        if seam: pv.setdefault('seams', []).append(seam)
    # V0.08: days missing INSIDE this folder's range (13.12: the ledger had 24-29.11 and then 13.12; 9.9.22 had every day between)
    if GAP_FILL: n += _fill_gaps(C, S, since, src, prov, real_ok)
    dk = {json.dumps(d, sort_keys=True, ensure_ascii=False) for d in C.get('decisions') or []}
    extra = [d for d in S.get('decisions') or [] if json.dumps(d, sort_keys=True, ensure_ascii=False) not in dk]
    if extra: C['decisions'] = sorted((C.get('decisions') or []) + extra, key=_tof); n += len(extra)
    if n: _w(p, json.dumps(C, ensure_ascii=False)); rep['state/loop.json'] = rep.get('state/loop.json', 0) + n
    return n


GAP_FILL = True


def _fill_gaps(C, S, since, src, prov, real_ok=True):
    """V0.08: for each family, the days a source has between two days of this folder's ledger. The inserted piece is scaled so it starts
    from this folder's value on the day before the gap (the source must have that day), and this folder's days after the gap are scaled
    to continue from the inserted piece: every day keeps its own return, and no family gets a jump at either seam. The real account's
    anchor of the time-weighted index (real_twr_anchor) is scaled with its tail, so the next day has no jump either."""
    L1 = C.get('ledger') or {}; n = 0; anc = C.get('real_twr_anchor') or {}
    for f, rows in (S.get('ledger') or {}).items():
        cur = L1.get(f) or []
        if len(cur) < 2 or not rows: continue
        if not real_ok and _real_fam(f): continue          # V0.11: another account's real days (and its anchor) stay out
        s_ = (since or {}).get(f)
        if s_ and src.version and _vkey(src.version) < _vkey(s_): continue
        sb = {str(r[0])[:10]: r for r in rows}; out = [list(cur[0])]; tail = 1.; added = 0
        for b in cur[1:]:
            a = out[-1]; da, db = str(a[0])[:10], str(b[0])[:10]; b = [b[0], float(b[1]) * tail] + list(b[2:])
            gap = sorted(d for d in sb if da < d < db)
            if gap and da in sb:
                try: k = float(a[1]) / float(sb[da][1])
                except Exception: k = None
                if k and k > 0:
                    ins = [[sb[d][0], round(float(sb[d][1]) * k, 6)] + list(sb[d][2:]) for d in gap]
                    nxt = float(sb[db][1]) * k if db in sb else float(ins[-1][1])
                    k2 = nxt / float(b[1]) if float(b[1]) else 1.
                    out += ins; added += len(ins); tail *= k2; b[1] = round(float(b[1]) * k2, 6)
            out.append(b)
        if added:
            L1[f] = out; n += added; pv = prov.setdefault(f, {}); pv.setdefault('gap_days_from', {}); pv['gap_days_from'][str(src.version)] = pv['gap_days_from'].get(str(src.version), 0) + added
            ak = 'main' if f == 'real' else (f[5:] if f.startswith('real_') else None)        # the anchors are kept by account name
            if ak and ak in anc and tail > 0: anc[ak] = float(anc[ak]) * tail
    return n


def merge_exchange(home, src, rep):
    b = src.read('state/live/exchange_history.json')
    if not b: return 0
    try: S = json.loads(b)
    except Exception: return 0
    p = os.path.join(home, 'state', 'live', 'exchange_history.json')
    try: C = json.load(open(p, encoding='utf-8'))
    except Exception: C = None
    if not C: _w(p, json.dumps(S)); rep['state/live/exchange_history.json'] = len(S.get('rows') or {}); return rep['state/live/exchange_history.json']
    R = C.setdefault('rows', {}); add = {k: v for k, v in (S.get('rows') or {}).items() if k not in R}
    if not add: return 0
    R.update(add); C['n'] = len(R); _w(p, json.dumps(C)); rep['state/live/exchange_history.json'] = len(add); return len(add)


def merge_costs(home, src, rep):
    """the real fills' costs (the measured fee reads them): an older live fill whose cid is not here goes in front"""
    b = src.read('state/live/state.json'); p = os.path.join(home, 'state', 'live', 'state.json')
    if not b or not os.path.exists(p): return 0
    try: S = json.loads(b); C = json.load(open(p, encoding='utf-8'))
    except Exception: return 0
    have = {c.get('cid') for c in C.get('costs') or []}; add = [c for c in S.get('costs') or [] if c.get('mode') == 'live' and c.get('cid') and c['cid'] not in have]
    if not add: return 0
    C['costs'] = sorted(add + (C.get('costs') or []), key=lambda c: _tkey(c.get('t')))[-400:]; _w(p, json.dumps(C, ensure_ascii=False))
    rep['state/live/state.json:costs'] = len(add); return len(add)


def merge_lessons(home, src, rep):
    b = src.read('state/lessons/lessons.json'); p = os.path.join(home, 'state', 'lessons', 'lessons.json')
    if not b: return 0
    try: S = json.loads(b)
    except Exception: return 0
    try: C = json.load(open(p, encoding='utf-8'))
    except Exception: C = None
    if not C:
        for L in (S.get('lessons') or {}).values():
            if L.get('status') in ('promoted', 'active'): L['status'] = 'ready'; L['imported'] = True
        _w(p, json.dumps(S, ensure_ascii=False)); rep['state/lessons/lessons.json'] = len(S.get('lessons') or {}); return rep['state/lessons/lessons.json']
    have = {L.get('key') for L in (C.get('lessons') or {}).values()}; n = 0
    for L in (S.get('lessons') or {}).values():
        if L.get('key') in have: continue
        C['seq'] = int(C.get('seq') or 0) + 1; i = f"L{C['seq']}"; L = dict(L, id=i, imported=True)
        if L.get('status') in ('promoted', 'active'): L['status'] = 'ready'
        C.setdefault('lessons', {})[i] = L; have.add(L.get('key')); n += 1
    if n: _w(p, json.dumps(C, ensure_ascii=False)); rep['state/lessons/lessons.json'] = n
    return n


def copy_absent(home, src, prefix, rep, days=None):
    n = 0; cut = (dt.date.today() - dt.timedelta(days=int(days) - 1)).isoformat() if days else None
    for rel in src.files(prefix):
        if cut:
            m = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(rel))
            if m and m.group(1) < cut: continue
        p = os.path.join(home, *rel.split('/'))
        if os.path.exists(p): continue
        b = src.read(rel)
        if b is None: continue
        _w(p, b); n += 1
    if n: rep[prefix] = rep.get(prefix, 0) + n
    return n


LIVE_RE = re.compile(r'^state/(live|reconcile)/')


def _tag(src):
    """a source's folder under state/decisions/imported/: its own last folder, and 8 characters of its path's hash (two folders of the same name stay apart).
    V0.11 fix round FIND (S2D-D7): never the folder above it, which can be the owner's own name"""
    p = os.path.abspath(src.path); base = os.path.basename(p) or 'source'
    return re.sub(r'[^A-Za-z0-9_.-]', '_', base)[:40] + '_' + hashlib.sha1(p.encode('utf-8')).hexdigest()[:8]


def import_chain(home, src, rel, rep):
    """V0.11 (S0-25): another folder's decision record as it is (its own hash chain), under state/decisions/imported/<source>/, never
    inside this folder's chain. The same bytes again: nothing; other bytes: replaced (the source's chain is the record)."""
    b = src.read(rel)
    if not b: return 0
    tag = _tag(src); top = os.path.join(home, *IMPORTED.split('/'))
    for x in os.listdir(top) if os.path.isdir(top) and not os.path.exists(os.path.join(top, tag)) else []:          # the same source, imported by a version that named it by the folder above it: one folder, under the new name
        if x[-9:] == tag[-9:]: os.rename(os.path.join(top, x), os.path.join(top, tag)); break
    dst = f'{IMPORTED}/{tag}/{rel.split("/")[-1]}'; p = os.path.join(home, *dst.split('/'))
    if os.path.exists(p) and open(p, 'rb').read() == b: return 0
    n = sum(1 for l in b.splitlines() if l.strip()); _w(p, b); rep[dst] = rep.get(dst, 0) + n; return n


def merge_source(home, src, since=None, record_days=RECORD_DAYS, live_ok=True, real_ok=True, safe_chains=None):
    """everything one source adds; returns the report. live_ok False (V0.08): nothing of the real account (its journal, value log, twin
    record, the exchange's order history, the fills' costs) comes from this source: it may be another account (13.12: the merged value log
    held rows of three or four sources, and the drawdown budget read a drawdown that no account had). real_ok False (V0.11): nor the loop's
    'real' families and figures (merge_all passes live_ok under continuity.live_strict). safe_chains (V0.11, None = continuity.safe_chains):
    the recomputed paper ledgers are not merged and the decision record is imported beside this folder's chain (import_chain)."""
    rep = {}; chains_ = _cfg(home, 'safe_chains', True) if safe_chains is None else bool(safe_chains)
    if not live_ok: rep['_live_skipped'] = 1
    def safe_(fn, *a):
        try: fn(*a)
        except Exception as e: rep.setdefault('_errors', []).append(f'{getattr(fn, "__name__", "?")} {a[-2] if len(a) > 2 else ""}: {type(e).__name__}: {str(e)[:120]}')
    safe_(merge_loop, home, src, rep, since, real_ok)
    for pat in CHAIN_CSV:
        for rel in src.glob(pat):
            if rel.endswith('history_twin.csv'): continue
            safe_(chain_csv, home, src, rel, rep)
    for rel, key in UNION_CSV.items():
        if live_ok or not LIVE_RE.match(rel): safe_(union_csv, home, src, rel, key, rep)
    for pat, key in UNION_CSV_GLOB.items():
        if chains_ and pat in RECOMPUTED: continue
        for rel in src.glob(pat): safe_(union_csv, home, src, rel, key, rep)
    for pat in UNION_LINES:
        for rel in src.glob(pat): safe_(union_lines, home, src, rel, rep)
    for pat, key in UNION_JSONL.items():
        for rel in src.glob(pat):
            if chains_ and pat in CHAINED: safe_(import_chain, home, src, rel, rep); continue
            if live_ok or not LIVE_RE.match(rel): safe_(union_jsonl, home, src, rel, key, rep)
    if chains_: safe_(copy_absent, home, src, IMPORTED, rep)          # the chains a source had imported itself (its own sources) travel too
    if live_ok: safe_(merge_exchange, home, src, rep); safe_(merge_costs, home, src, rep)
    safe_(merge_lessons, home, src, rep)
    for d in COPY_DAYS: safe_(copy_absent, home, src, d, rep, record_days)
    for d in COPY_ALL: safe_(copy_absent, home, src, d, rep)
    for part in sorted({r.split('/')[1] for r in src.files('data') if r.count('/') >= 2}):
        if part not in DATA_SKIP and re.fullmatch(r'[A-Za-z0-9_-]{1,40}', part): safe_(copy_absent, home, src, f'data/{part}', rep)
    return rep


def _state():
    return dict(merged={}, runs=[])


def load(home):
    try: return json.load(open(os.path.join(home, 'state', 'lineage.json'), encoding='utf-8'))
    except Exception: return _state()


def save(home, L):
    _w(os.path.join(home, 'state', 'lineage.json'), json.dumps(L, ensure_ascii=False, indent=1))


def sources(home, active_minutes=30, folders=True, foreign=False):
    """the package's baseline folders, earlier installs that still hold state (and are not running now; folders=False leaves them out,
    as in the tests), and zips the user staged. V0.08: an install of another series (9.15.x on 13.12) is not a source unless foreign=True
    (continuity.lineage_foreign): its files look alike but its rules and its account may not be this one's."""
    out = []
    for d in sorted(glob.glob(os.path.join(home, 'baseline', '*'))):
        if os.path.isdir(os.path.join(d, 'state')): out.append(('baseline', d))
    try:
        import upgrade as UPG
        for x in (UPG.find_installs(home) if folders else []):
            f = x['folder']
            if not os.path.isfile(os.path.join(f, 'state', 'run.json')) or os.path.exists(os.path.join(f, UPG.MOVED_NOTE)): continue
            if not foreign and x.get('lineage') == 'foreign': continue
            hb = [os.path.getmtime(os.path.join(f, 'state', q)) for q in ('heartbeat.csv', 'history.csv') if os.path.exists(os.path.join(f, 'state', q))]
            if hb and time.time() - max(hb) < active_minutes * 60: continue          # a bot still running there: its files are being written
            out.append(('folder', f))
    except Exception: pass
    for z in sorted(glob.glob(os.path.join(home, 'restore', 'lineage', '*.zip'))): out.append(('zip', z))
    return out


def _continued_src(home):
    try: return os.path.abspath(json.load(open(os.path.join(home, 'state', 'continued.json'), encoding='utf-8')).get('src') or '') or None
    except Exception: return None


def live_ok_for(home, kind, src, strict=None):
    """V0.11 (continuity.live_strict; strict None = the switch): may this source's real-account files join this folder's? They are the
    main account's (state/live/), so the main key files are compared. A bot folder: only when its main key has this folder's main key's
    fingerprint, or this folder has no main key and the source is the folder it continued (state/continued.json). A baseline of the
    package: when its baseline.json says live_ok. A zip: only a backup whose manifest key_fp holds this folder's main fingerprint (an
    export, or a backup of V0.10 or before, has none: its real-account files stay out). Off: V0.10 (_live_ok_v010)."""
    strict = _cfg(home, 'live_strict', True) if strict is None else bool(strict)
    if not strict: return _live_ok_v010(home, kind, src)
    try:
        import upgrade as UPG
        mine = UPG.key_fps(home).get(LIVE_FP_FILE)
        if kind == 'folder':
            if mine: return mine == UPG.key_fps(src.path).get(LIVE_FP_FILE)
            c = _continued_src(home); return bool(c) and c == os.path.abspath(src.path)
        if kind == 'baseline':
            b = json.loads(src.read('baseline.json', raw=True) or b'{}')
            return bool(b.get('live_ok', True))
        if kind == 'zip':
            m = json.loads(src.read('backup_manifest.json', raw=True) or b'{}'); fp = m.get('key_fp') if isinstance(m, dict) else None
            return bool(mine) and isinstance(fp, dict) and fp.get(LIVE_FP_FILE) == mine
    except Exception: return False
    return False


def _live_ok_v010(home, kind, src):
    """V0.08: may this source's real-account files join this folder's? A bot folder: only when it holds a key of the same sub-account (or
    this folder has no keys yet: it is then continuing that account). A baseline of the package: only when its baseline.json says live_ok
    (a baseline built from another account's export says false). A zip the user chose: yes (the user's own choice)."""
    try:
        if kind == 'folder':
            import upgrade as UPG
            mine = set(UPG.key_fps(home).values()); theirs = set(UPG.key_fps(src.path).values())
            return (not mine) or bool(mine & theirs)
        if kind == 'baseline':
            b = json.loads(src.read('baseline.json', raw=True) or b'{}')
            return bool(b.get('live_ok', True))
    except Exception: return False
    return True


def merge_all(home, log=print, since=None, srcs=None, force=False):
    """at start (before anything reads state): every source not merged yet. Returns the run's report."""
    L = load(home); run = dict(t=_now(), sources=[]); strict = _cfg(home, 'live_strict', True)
    for kind, path in (srcs if srcs is not None else sources(home)):
        try: s = Source(path)
        except Exception as e: run['sources'].append(dict(kind=kind, path=path, error=f'{type(e).__name__}: {e}'[:160])); continue
        sg = s.sig()
        if not force and sg in L['merged']: continue
        lok = live_ok_for(home, kind, s, strict=strict)
        rep = merge_source(home, s, since, live_ok=lok, real_ok=lok if strict else True)       # V0.11: the loop's real families follow live_ok, every kind
        info = dict(kind=kind, path=s.path, name=os.path.basename(s.path), version=s.version, added=rep, total=sum(v for k, v in rep.items() if not k.startswith('_')), at=_now())
        L['merged'][sg] = info; run['sources'].append(info); log('lineage', kind, os.path.basename(s.path), s.version, info['total'])
    if run['sources']: L['runs'] = (L.get('runs') or [])[-19:] + [run]; save(home, L)
    return run


def stage_zip(home, data):
    """a backup or a "for Claude" export the user picked on the page: checked, then kept in restore/lineage/ for the next start"""
    try:
        z = zipfile.ZipFile(io.BytesIO(data)); n = z.namelist()
    except Exception: return dict(ok=False, error='זה לא קובץ zip')
    if not any(x.startswith('state/') or x.startswith('files/state/') for x in n): return dict(ok=False, error='אין בקובץ תיקיית state: זה לא גיבוי ולא ייצוא של הבוט')
    if any(x.startswith('/') or '..' in x.split('/') for x in n): return dict(ok=False, error='בקובץ יש נתיב לא תקין')
    d = os.path.join(home, 'restore', 'lineage'); os.makedirs(d, exist_ok=True); name = f'import_{time.strftime("%Y%m%d_%H%M%S")}.zip'
    _w(os.path.join(d, name), data); return dict(ok=True, name=name, files=len(n))


def _waiting(home, L):
    out = []
    for k, p in sources(home):
        try: s = Source(p)
        except Exception: continue
        if s.sig() not in L.get('merged', {}): out.append(dict(kind=k, name=os.path.basename(p), version=s.version))
    return out[:20]


def view(home):
    L = load(home); M = list(L.get('merged', {}).values())
    try: C = json.load(open(os.path.join(home, 'state', 'loop.json'), encoding='utf-8'))
    except Exception: C = {}
    days = {f: len(v or []) for f, v in (C.get('ledger') or {}).items()}
    return dict(ok=True, merged=sorted(M, key=lambda x: x.get('at') or ''), loop_days=days, loop_lineage=C.get('lineage') or {},
                waiting=_waiting(home, L),
                note='האיחוד רק מוסיף: מה שכבר קיים כאן לא משתנה. מקור שאוחד לא מאוחד שוב.')
