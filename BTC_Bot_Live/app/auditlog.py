#!/usr/bin/env python3
"""V0.11 stage 1, batch MB1A (T4 of the rule-enforcement design, with T3's renewal list): the audit journal, the approval records, the
code/config manifest (a record only) and the list of real-money routes to renew.

  journal    state/audit.jsonl: one JSON line per decision about the rules (a guard's state change, a hold, an override, an approval, a
             page setting, a demand of the guardian or the engine, the manifest's verdict). Each line carries the hash of the line before
             it (prev) and its own (h = sha256(prev + the line without h)), so editing or deleting a past line breaks verify(). Lines of
             state changes, holds, overrides and approvals are fsync'd (the persisted guard state is rebuilt from them after a fallback,
             M7). A torn last line (a crash in the middle of a write) is moved to audit_torn.jsonl, never rewritten. The head of each UTC
             day goes to state/audit_heads.jsonl (day, count, hash: no account data).
  approvals  state/approvals.jsonl, append-only: kind, route, limits, the preview's hash, the manifest, created, expires, by. Only
             by='user' is accepted (the owner's page: a click or a consent ticket); no component may write 'ai' or 'authority'.
  manifest   the sha256 of the code (app/*.py), of frozen/ and of each policy-relevant config part (policy.subset_live per account,
             policy.subset_engine). The first V0.11 start records the running manifest as the approved baseline (origin bootstrap);
             every page setting writes its approval and the new part hash in one step (approve_part); an upgrade, a continue or a
             restore asks for one approval, and a change by any other path (a hand edit of config.json or of the code) is a mismatch.
             enforce.manifest_guard 'shadow' (the default): nothing is held: a would_wait (REDUCING in M3) or would_halt record and the
             pending approval on the page. 'on' comes with the trading states (M3) and only with the owner's approval.
  renewals   T3's list (built once, at the first V0.11 start): the sleeve and deviation routes in real money that the owner turned on in
             the UI, from the governance and consent logs, each to be renewed within 30 days. The core's live consent is not a route;
             a route the authority turned on with a phrase it supplied itself is listed apart (excluded). Nothing is enforced here.
enforce.audit (default on) off = stage 0: the consent log only. Nothing here places, cancels or blocks an order."""
import hashlib, json, os, secrets, threading, time

GENESIS = '0' * 64
_LK = threading.RLock()
_TAIL = {}
ROUTE_KINDS = ('harvest_real', 'swing', 'lab_rule', 'experiment', 'one_real', 'ai_authority', 'margin_live', 'margin_pre', 'envelope', 'route_accept', 'autonomy')
APPLIED = 'הופעל'


def _canon(o): return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str)
def _hash(prev, body): return hashlib.sha256((str(prev) + _canon(body)).encode('utf-8')).hexdigest()
def _sd(home): return os.path.join(home, 'state')
def jpath(home): return os.path.join(_sd(home), 'audit.jsonl')
def _ts(t): return time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(float(t)))
def _day(t): return time.strftime('%Y-%m-%d', time.gmtime(float(t)))


def _fsync_dir(d):
    if os.name == 'nt': return
    try:
        fd = os.open(d, os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)
    except OSError: pass


def _wjson(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True); data = json.dumps(obj, ensure_ascii=False, indent=1, default=str).encode('utf-8')
    with open(p + '.tmp', 'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(p + '.tmp', p); _fsync_dir(os.path.dirname(p))


def _rjson(p):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception: return None


def _tail(p):
    """(seq, hash, day, size) of the last whole line; a torn last line is moved aside first"""
    try: sz = os.path.getsize(p)
    except OSError: return (0, GENESIS, None, 0)
    c = _TAIL.get(p)
    if c and c[3] == sz: return c
    with open(p, 'rb') as f:
        f.seek(max(0, sz - 262144)); buf = f.read()
    if buf and not buf.endswith(b'\n'):              # a torn last line: kept aside, the file ends at the last whole line
        with open(p, 'rb') as f: whole = f.read()
        keep = whole.rfind(b'\n') + 1
        try:
            with open(os.path.join(os.path.dirname(p), 'audit_torn.jsonl'), 'ab') as f_: f_.write(whole[keep:] + b'\n')
        except OSError: pass
        with open(p, 'r+b') as f: f.truncate(keep)
        sz = keep; buf = whole[max(0, keep - 262144):keep]
    seq, h, day = 0, GENESIS, None
    for ln in reversed(buf.splitlines()):
        try: o = json.loads(ln.decode('utf-8')); seq, h, day = int(o['seq']), str(o['h']), _day(o['t']); break
        except Exception: continue
    r = (seq, h, day, sz); _TAIL[p] = r; return r


def on(enf):
    try: return (enf or {}).get('audit', 'on') != 'off'
    except Exception: return True


def append(home, kind, data=None, acct=None, fsync=False, t=None):
    """one line of the journal; returns dict(seq, h) or None when it could not be written (never raises)"""
    try:
        p = jpath(home); os.makedirs(os.path.dirname(p), exist_ok=True)
        with _LK:
            seq, prev, day, _ = _tail(p); now = time.time() if t is None else float(t)
            body = dict(seq=seq + 1, t=round(now, 3), ts=_ts(now), kind=str(kind), acct=acct, data=data if data is not None else {}, prev=prev)
            h = _hash(prev, body); line = (_canon(dict(body, h=h)) + '\n').encode('utf-8')
            with open(p, 'ab') as f:
                f.write(line); f.flush()
                if fsync: os.fsync(f.fileno())
            _TAIL[p] = (seq + 1, h, _day(now), os.path.getsize(p))
            if day is not None and day != _day(now):           # a new UTC day: yesterday's head (public-safe: no account data)
                try:
                    with open(os.path.join(os.path.dirname(p), 'audit_heads.jsonl'), 'a', encoding='utf-8') as f_: f_.write(_canon(dict(day=day, n=seq, head=prev)) + '\n')
                except OSError: pass
            return dict(seq=seq + 1, h=h)
    except Exception: return None


def entries(home, acct=None, since=None, kinds=None):
    """the journal's lines (optionally one account's, from a time on, of some kinds), oldest first"""
    out = []
    try:
        with open(jpath(home), encoding='utf-8') as f:
            for ln in f:
                try: o = json.loads(ln)
                except Exception: continue
                if acct is not None and o.get('acct') not in (acct, None): continue
                if since is not None and float(o.get('t') or 0) < float(since): continue
                if kinds is not None and o.get('kind') not in kinds: continue
                out.append(o)
    except OSError: pass
    return out


_VER = {}


def verify(home=None, path=None, full=True):
    """dict(ok, n, head, bad, why): every line's own hash, its link to the line before it, and the sequence, from the first line on.
    full=False (the page): only the lines appended since the last full check of this process (the file is append-only; the daily check and
    the start read it whole)."""
    p = path or jpath(home); prev = GENESIS; n = 0; off = 0
    if not os.path.exists(p): return dict(ok=True, n=0, head=GENESIS, bad=None, why=None)
    c = _VER.get(p)
    if not full and c and c['size'] <= os.path.getsize(p): prev, n, off = c['head'], c['n'], c['size']
    with open(p, 'rb') as f:
        f.seek(off); i = n
        for raw in f:
            i += 1
            try: o = json.loads(raw.decode('utf-8'))
            except Exception: return dict(ok=False, n=n, head=prev, bad=i, why='שורה שאינה JSON')
            h = o.pop('h', None)
            if o.get('prev') != prev: return dict(ok=False, n=n, head=prev, bad=i, why='הקישור לשורה הקודמת שבור')
            if int(o.get('seq') or 0) != n + 1: return dict(ok=False, n=n, head=prev, bad=i, why='מספור לא רציף')
            if _hash(prev, o) != h: return dict(ok=False, n=n, head=prev, bad=i, why='תוכן השורה שונה מהגיבוב שלה')
            prev = h; n += 1; off += len(raw)
    _VER[p] = dict(size=off, head=prev, n=n)
    return dict(ok=True, n=n, head=prev, bad=None, why=None, full=bool(full or not c))


def tail(home, n=30):
    """the last n lines of the journal (read from its end: the file only grows)"""
    try:
        with open(jpath(home), 'rb') as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - 65536 * max(1, n // 100 + 1))); buf = f.read()
    except OSError: return []
    out = []
    for ln in buf.splitlines()[-n:]:
        try: out.append(json.loads(ln.decode('utf-8')))
        except Exception: pass
    return out


# ---------------------------------------------------------------- approvals
def record_approval(home, kind, route=None, limits=None, preview=None, manifest=None, expires=None, by='user', via=None, t=None, acct=None):
    """one approval record (append-only, fsync'd) and its journal line. Only the owner's page writes them: by must be 'user'."""
    if by != 'user': return dict(ok=False, code='not_user', error='אישור נרשם רק מהדף שלך')
    now = time.time() if t is None else float(t)
    rec = dict(id='ap_' + secrets.token_hex(6), t=round(now, 3), ts=_ts(now), kind=str(kind), route=route, limits=limits,
               preview_hash=hashlib.sha256(_canon(preview).encode('utf-8')).hexdigest() if preview is not None else None, manifest=manifest,
               created=round(now, 3), expires=expires, by='user', via=via)
    try:
        p = os.path.join(_sd(home), 'approvals.jsonl'); os.makedirs(os.path.dirname(p), exist_ok=True)
        with _LK:
            with open(p, 'a', encoding='utf-8') as f: f.write(_canon(rec) + '\n'); f.flush(); os.fsync(f.fileno())
            append(home, 'approval', rec, acct=acct, fsync=True, t=now)
    except Exception as e: return dict(ok=False, code='write', error=f'{type(e).__name__}')
    return dict(ok=True, **rec)


def approvals(home, n=50):
    out = []
    try:
        with open(os.path.join(_sd(home), 'approvals.jsonl'), encoding='utf-8') as f:
            for ln in f:
                try: out.append(json.loads(ln))
                except Exception: pass
    except OSError: pass
    return out[-n:]


# ---------------------------------------------------------------- the manifest
def _files_hash(root, pred):
    h = hashlib.sha256()
    for dp, dn, fn in sorted(os.walk(root)):
        dn[:] = sorted(d for d in dn if d != '__pycache__')
        for f in sorted(fn):
            rel = os.path.relpath(os.path.join(dp, f), root).replace('\\', '/')
            if not pred(rel): continue
            try:
                with open(os.path.join(dp, f), 'rb') as f_: b = f_.read()
            except OSError: continue
            h.update(rel.encode('utf-8') + b'\0' + hashlib.sha256(b).digest())
    return h.hexdigest()


def code_hash(app_dir): return _files_hash(app_dir, lambda r: '/' not in r and r.endswith('.py'))
def frozen_hash(frozen_dir): return _files_hash(frozen_dir, lambda r: not r.endswith('.pyc'))
def part_hash(obj): return hashlib.sha256(_canon(obj).encode('utf-8')).hexdigest()


def manifest(home, parts, app_dir=None):
    """dict(code, frozen, parts={name: hash}, all)"""
    a = app_dir or os.path.join(home, 'app')
    m = dict(code=code_hash(a), frozen=frozen_hash(os.path.join(home, 'frozen')), parts={k: part_hash(v) for k, v in sorted((parts or {}).items())})
    m['all'] = part_hash(m); return m


def mpath(home): return os.path.join(_sd(home), 'manifest.json')
def m_load(home): return _rjson(mpath(home)) or {}


def diff(a, b):
    """the names of the manifest parts that differ (code, frozen, part:<name>)"""
    out = [k for k in ('code', 'frozen') if (a or {}).get(k) != (b or {}).get(k)]
    pa, pb = (a or {}).get('parts') or {}, (b or {}).get('parts') or {}
    out += ['part:' + k for k in sorted(set(pa) | set(pb)) if pa.get(k) != pb.get(k)]
    return out


def check(home, cur, mode='shadow', origin=None, version=None, restore_id=None, t=None):
    """the running manifest against the approved one. Returns dict(state=off|bootstrap|ok|pending, would=None|wait|halt, diff, new).
    Writes the baseline at the first V0.11 start; a new difference is recorded once (a would_wait or would_halt line) and waits for
    the owner's approval on the page. Nothing is held in 'shadow'."""
    if mode == 'off': return dict(state='off', would=None, diff=[], new=False)
    now = time.time() if t is None else float(t)
    with _LK:
        M = m_load(home)
        if not M.get('approved'):
            M = dict(approved=cur, origin='bootstrap', t=round(now), version=version, restore_id=restore_id, pending=None)
            out = dict(state='bootstrap', would=None, diff=[], new=True)
            if origin in ('upgrade', 'continue', 'restore'):        # a stage-0 folder upgraded to V0.11: the upgrade's one approval is asked
                M['pending'] = dict(key=part_hash([origin, cur.get('all')]), origin=origin, diff=['bootstrap'], t=round(now), would='wait', cur=cur)
                out.update(state='pending', would='wait')
            _wjson(mpath(home), M)
            append(home, 'manifest_bootstrap', dict(code=cur.get('code'), frozen=cur.get('frozen'), parts=cur.get('parts'), version=version, origin=origin), fsync=True, t=now)
            if out['would']: append(home, 'would_wait', dict(origin=origin, diff=['bootstrap'], version=version), fsync=True, t=now)
            return out
        d = diff(M['approved'], cur)
        if version is not None and M.get('version') not in (None, version) and origin is None: origin = 'upgrade'
        if restore_id not in (None, '') and M.get('restore_id') != restore_id and origin is None:
            origin = 'restore'
            if not d: d = ['restore']                     # a restore asks for its one approval even when the code and the settings are the same
        if not d:
            P = M.get('pending')
            return dict(state='pending' if P else 'ok', would=(P or {}).get('would'), diff=(P or {}).get('diff') or [], new=False)
        code_ = any(x in ('code', 'frozen') for x in d)
        would = 'wait' if (origin in ('upgrade', 'continue', 'restore') and (code_ or origin == 'restore')) else 'halt'
        key = part_hash([would, d, cur.get('all')]); P = M.get('pending') or {}
        if P.get('key') == key: return dict(state='pending', would=would, diff=d, new=False)
        M['pending'] = dict(key=key, origin=origin, diff=d, t=round(now), would=would, cur=cur, version=version, restore_id=restore_id)
        _wjson(mpath(home), M)
        append(home, 'would_wait' if would == 'wait' else 'would_halt', dict(origin=origin, diff=d, version=version), fsync=True, t=now)
        return dict(state='pending', would=would, diff=d, new=True)


def approve_pending(home, cur, by='user', via=None, t=None):
    """the owner approves the running manifest (after an upgrade, a restore, or a change by another path): one approval record, then
    the baseline"""
    with _LK:
        M = m_load(home); P = M.get('pending')
        r = record_approval(home, 'manifest', route='*', limits=dict(diff=(P or {}).get('diff'), origin=(P or {}).get('origin')), manifest=cur.get('all'), by=by, via=via, t=t)
        if not r.get('ok'): return r
        M.update(approved=cur, pending=None, origin='approval', t=round(time.time() if t is None else float(t)),
                 version=(P or {}).get('version') or M.get('version'), restore_id=(P or {}).get('restore_id') or M.get('restore_id'))
        _wjson(mpath(home), M)
        return dict(ok=True, approval=r['id'], diff=(P or {}).get('diff') or [])


def approve_part(home, part, obj, kind, route=None, limits=None, by='user', via=None, t=None, acct=None, remove=False):
    """a page setting: its approval record and the part's new hash in the approved baseline, in one step (a setting changed on the page
    never reads as a change by another path). V0.11 stage 1 (MB1A fix round): remove=True takes the part out of the baseline (an account
    removed on the page); an account added on the page comes here with its first part."""
    h = None if remove else part_hash(obj)
    with _LK:
        r = record_approval(home, kind, route=route, limits=limits, manifest={part: h}, by=by, via=via, t=t, acct=acct)
        if not r.get('ok'): return r
        M = m_load(home)
        if M.get('approved'):
            P = M['approved'].setdefault('parts', {})
            if remove: P.pop(part, None)
            else: P[part] = h
            M['approved']['all'] = part_hash({k: v for k, v in M['approved'].items() if k != 'all'})
            _wjson(mpath(home), M)
        return r


def diff_he(d):
    """V0.11 stage 1 (MB1A fix round): the manifest's difference names in Hebrew, for the control page and the phone message (the first round
    showed 'bootstrap', 'code', 'part:live:main')"""
    out = []
    for x in d or ():
        x = str(x)
        if x == 'bootstrap': out.append('הפעלה ראשונה של בדיקת הטביעה על מצב של גרסה קודמת')
        elif x == 'code': out.append('קוד התוכנה')
        elif x == 'frozen': out.append('הקוד והנתונים המוקפאים (V7)')
        elif x == 'restore': out.append('שחזור מגיבוי')
        elif x == 'part:engine': out.append('הגדרות המנוע')
        elif x.startswith('part:live:'): out.append('הגדרות החשבון ' + x[len('part:live:'):])
        elif x.startswith('part:'): out.append('הגדרות ' + x[len('part:'):])
        else: out.append(x)
    return out


# ---------------------------------------------------------------- T3's renewal list
AUTH_PHRASE = ('ai_authority', 'autonomy', 'envelope')       # the kinds whose old phrase the authority supplied to itself in V0.10 (CONFIRM_AI, AUTO_CONFIRM, ENV_CONFIRM)


def classify_routes(routes, gov_done=(), consent_rows=(), now=None):
    """listed (the owner turned it on in the UI) and excluded (no record of the owner's approval, or the authority turned it on with a
    phrase it supplied itself), from the governance log's applied requests and the consent log. The core's live consent is not a route.
    V0.11 stage 1 (MB1A fix round): for a kind whose phrase the authority supplied to itself (AUTH_PHRASE) only the latest consent row of the
    kind counts (who turned it on last), and a phrase there is not the owner's approval (the authority's own, or a typed phrase that cannot be
    told apart from it: renewed by the owner's click); a route the authority holds (by='authority': the AI's authority it owns) whose latest
    row is the owner's click (the approve button on the authority's card while the governance delay was off) is listed."""
    gd = [g for g in gov_done or () if str(g.get('result')) == APPLIED]
    cr = sorted([c for c in consent_rows or () if c.get('how') in ('click', 'ticket', 'phrase')], key=lambda c: str(c.get('t') or ''))      # oldest first
    listed, excluded = [], []
    for r in routes or ():
        k = str(r.get('kind') or ''); rk = str(r.get('route') or k)
        if k == 'live_on' or k not in ROUTE_KINDS: continue
        gov_user = [g for g in gd if str(g.get('kind')) == rk]          # a governance request is made only by the owner's click (gov_request)
        cons = [c for c in cr if str(c.get('kind')) == k]
        auth_ = r.get('by') == 'authority'
        if k in AUTH_PHRASE:
            last_ = cons[-1] if cons else None
            cons = [last_] if last_ is not None and last_.get('how') in ('click', 'ticket') else []
            auth_ = auth_ or (last_ is not None and last_.get('how') == 'phrase')
        elif auth_: cons = [c for c in cons if c.get('how') in ('click', 'ticket')]
        if auth_ and not gov_user and not cons:
            excluded.append(dict(r, why='המסלול הופעל בידי הסמכות עם משפט שהיא סיפקה לעצמה (V0.10), או במשפט שאי אפשר להבחין בינו לבין שלה, לא בלחיצה שלך')); continue
        if gov_user or cons:
            ev = (['governance:' + str(gov_user[-1].get('t'))] if gov_user else []) + (['consent:' + str(cons[-1].get('how')) + ':' + str(cons[-1].get('t'))] if cons else [])
            listed.append(dict(r, evidence=ev)); continue
        excluded.append(dict(r, why='אין רישום של אישור שלך למסלול הזה ביומני האישור'))
    return listed, excluded


def renewals_build(home, routes, gov_done=(), consent_rows=(), days=30, t=None, force=False):
    """built once, at the first V0.11 start (state/renewals.json); later starts read it. Nothing is enforced (T3 enforces in B6)."""
    p = os.path.join(_sd(home), 'renewals.json'); R = _rjson(p)
    if R and not force: return R
    now = time.time() if t is None else float(t); listed, excluded = classify_routes(routes, gov_done, consent_rows, now)
    R = dict(t=round(now), ts=_ts(now), deadline=round(now + days * 86400), deadline_s=_ts(now + days * 86400)[:16], days=days, listed=listed, excluded=excluded, enforced=False,
             note='מסלולי כסף אמיתי שהפעלת לפני V0.11 (שרוולים וסטיות מ-V7ns, לא הליבה): כל אחד יחודש באישור שלך עד המועד. בשלב הזה זו רשימה בלבד: שום דבר לא נאכף.')
    _wjson(p, R); append(home, 'renewals', dict(n=len(listed), excluded=len(excluded), deadline=R['deadline_s'], routes=[x.get('route') for x in listed]), fsync=True, t=now)
    return R


def view(home, n=30):
    v = verify(home, full=False); M = m_load(home); P = M.get('pending') or None
    tl = tail(home, n)[::-1]
    heads = []
    try:
        with open(os.path.join(_sd(home), 'audit_heads.jsonl'), encoding='utf-8') as f: heads = [json.loads(x) for x in f if x.strip()][-14:]
    except Exception: pass
    return dict(ok=True, chain=v, heads=heads, manifest=dict(origin=M.get('origin'), t=M.get('t'), version=M.get('version'), approved=(M.get('approved') or {}).get('all'),
                                                             pending=P and {k: P.get(k) for k in ('origin', 'diff', 't', 'would')}),
                approvals=approvals(home, 20)[::-1], renewals=_rjson(os.path.join(_sd(home), 'renewals.json')),
                recent=[{k: x.get(k) for k in ('seq', 'ts', 'kind', 'acct', 'data')} for x in tl])
