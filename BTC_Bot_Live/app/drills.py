"""V0.11 stage 2, batch S2D (B5, X3 d): the monthly restore drill and the weekly copy that leaves this computer.

A backup that was never restored is a hope. Once a month the newest backup is restored into a NEW folder outside the bot's own, by the same code
a real restore uses (tools.check_backup, stage_restore, apply_pending_restore), and compared: every file of the backup is there and equal; every
state file of every account (spot and margin, the older copies .1 and .2 too: what a restore would fall back to) is read and holds what the backup
held, with real money OFF; the executor itself loads each spot account's books, and after it writes and reads them again they hold what the
backup held: zero differences. Then the folder is deleted, and each drill first deletes what an earlier one left (a time limit, a power cut).
A drill that failed is tried again the day after; after three in a row once a week. The live state, the keys and the exchange are never touched (no key is copied, and the
copy's exchange factory refuses every call).
A failed drill is told and kept in state/drills.json, and it blocks the next release: `python app/drills.py --release-check <bot folder>` answers
with exit code 1 until a drill passes (tests/test_v011_s2d.py also runs the drill on a synthetic state, so a release whose restore is broken stops
in the tests). enforce.drills off = no drill and no copy.
The weekly copy (backup.offsite_dir: a folder on another disk; empty = off) carries no keys and no account's folder, and every other file goes through
the same filter as the export (privacy.Privacy.file: everything is an account's file unless its list names it), whatever enforce.privacy says. An
account's file stands in it cleaned, under cleaned/, which a restore never takes."""
import hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time, traceback, zipfile

FILE = os.path.join('state', 'drills.json')
KEEP = 24
RETRY_S = 86400.
FAILS = 3                      # so many drills in a row that did not pass: the next try is a week later
WEEK_S = 7 * 86400.
PREFIX = 'btc_restore_drill_'
TIMEOUT_S = 1800.
OFFSITE_MB = 64.               # a text file larger than this is not cleaned in memory: it stays on this computer
# what restoring changes on purpose: real money off in each account's state, the restore's own record, this computer's Telegram details
CHANGED = ('config.json', 'state/restored.json', 'backup_manifest.json')
BOOKS = ('core', 'bid', 'swing', 'lab', 'manual', 'harvest')


def load(home):
    try:
        o = json.load(open(os.path.join(home, FILE), encoding='utf-8')); return o if isinstance(o, dict) and isinstance(o.get('runs'), list) else dict(runs=[])
    except Exception: return dict(runs=[])


def record(home, r):
    o = load(home); L = o['runs'] + [r]; same = [i for i, x in enumerate(L) if x.get('kind') == r.get('kind')][:-KEEP]; o['runs'] = [x for i, x in enumerate(L) if i not in same]          # KEEP of each kind: failed weekly copies never push the drills out
    p = os.path.join(home, FILE); os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p); return r


def last(home, kind='restore', ok=None):
    return next((r for r in reversed(load(home)['runs']) if r.get('kind') == kind and (ok is None or bool(r.get('ok')) is ok) and r.get('ok') is not None), None)


def streak(home):
    """the drills since the last one that passed (failed, or could not run), oldest first"""
    out = []
    for r in reversed([r for r in load(home)['runs'] if r.get('kind') == 'restore']):
        if r.get('ok'): break
        out.insert(0, r)
    return out


def due(home, now=None, every_days=30.):
    """a month after the last drill that ran; a day after one that failed or could not run, and after three of those in a row a week"""
    now = time.time() if now is None else now; R = [r for r in load(home)['runs'] if r.get('kind') == 'restore']
    if not R: return True
    return now - float(R[-1].get('t') or 0) >= (float(every_days) * 86400. if R[-1].get('ok') else RETRY_S if len(streak(home)) < FAILS else WEEK_S)


def leftovers(root=None, now=None, age=TIMEOUT_S + 600.):
    """deletes the folders of earlier drills that nobody deleted (a drill that was cut), by their name and age: a folder younger than a drill may take
    belongs to one that runs now. Returns how many are gone"""
    root = root or tempfile.gettempdir(); now = time.time() if now is None else now; n = 0
    try: L = [os.path.join(root, f) for f in os.listdir(root) if f.startswith(PREFIX)]
    except OSError: return 0
    for p in L:
        try:
            if os.path.islink(p) or not os.path.isdir(p) or now - os.path.getmtime(p) < age: continue
            shutil.rmtree(p, ignore_errors=True); n += not os.path.exists(p)
        except OSError: continue
    return n


def release_ok(home, now=None, max_days=45.):
    """(may a release go out, why): the last drill that ran passed, and it is not older than max_days"""
    now = time.time() if now is None else now; r = last(home)
    if r is None: return False, 'עוד לא רץ תרגיל שחזור בתיקייה הזו'
    if not r.get('ok'): return False, f"תרגיל השחזור האחרון ({r.get('day')}) נכשל: {r.get('why')}"
    if now - float(r['t']) > max_days * 86400.: return False, f"תרגיל השחזור האחרון ישן ({r.get('day')})"
    return True, f"תרגיל השחזור של {r.get('day')} עבר"


def newest(home):
    d = os.path.join(home, 'backups')
    try: L = sorted((os.path.getmtime(os.path.join(d, f)), f) for f in os.listdir(d) if f.startswith('auto_') and f.endswith('.zip'))
    except OSError: return None
    return os.path.join(d, L[-1][1]) if L else None


def books(st):
    """an account's money as its state file says it: every sleeve's record and the orders that are not final"""
    return {**{k: st.get(k) for k in BOOKS}, 'open': sorted(c for c, r in (st.get('orders') or {}).items() if isinstance(r, dict) and not r.get('final')), 'n_orders': len(st.get('orders') or {}),
            'flows': st.get('flows'), 'started_at': st.get('started_at'), 'start_equity': st.get('start_equity')}


def diff(a, b, path=''):
    """the leaves of a that are not in b with the same value (what b adds is a new default, not a loss)"""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k, v in a.items(): out += diff(v, b[k], f'{path}/{k}') if k in b else [f'{path}/{k}: חסר']
        return out
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b): return [x for i, (p, q) in enumerate(zip(a, b)) for x in diff(p, q, f'{path}[{i}]')]
    if isinstance(a, float) or isinstance(b, float):
        try: return [] if abs(float(a) - float(b)) <= 1e-9 * max(1., abs(float(a))) else [f'{path}: {a} / {b}']
        except (TypeError, ValueError): pass
    return [] if a == b else [f'{path}: {str(a)[:60]} / {str(b)[:60]}']


def _refuse(*a, **k): raise RuntimeError('a restore drill never reaches an exchange')


def _account(tmp, name, was):
    """the executor itself on the restored folder: loads the account, writes it and reads it again; the differences from the backup's books"""
    import livebot as LV
    out = []; want = books(was)
    for turn in ('נטען', 'נכתב ונטען שוב'):
        b = LV.LiveBot(tmp, {}, api_factory=_refuse, name=name)
        if b.st.get('mode') != 'off': out.append(f'{turn}: המסחר לא כבוי ({b.st.get("mode")})')
        out += [f'{turn}: {x}' for x in diff(want, books(json.loads(json.dumps(b.st, default=str))))]
        tot = sum(float((was.get(s) or {}).get(k) or 0.) for s, k in (('core', 'btc'), ('bid', 'lot'), ('swing', 'lot'), ('lab', 'lot'), ('manual', 'lot')))
        if abs(b._books_btc() - b.hv_btc() - b.hv_pending_btc() - tot) > 1e-9: out.append(f'{turn}: סכום הביטקוין בספרים שונה')
        b.save()
    return out


STATE = re.compile(r'state\.json(\.[12])?')


def _state_file(m, b, q):
    """one state file of an account: read from the backup and from the restored folder, and compared (what a restore changes on purpose aside)"""
    nm = m[6:]; old = not m.endswith('state.json')
    try: a = json.loads(b.decode('utf-8')); assert isinstance(a, dict)
    except Exception as e: return None, [f"{nm}: {'העותק הישן' if old else 'קובץ המצב'} בגיבוי לא נקרא ({type(e).__name__})" + (', ואליו השחזור היה נופל' if old else '')]
    try:
        with open(q, encoding='utf-8') as f: c = json.load(f)
        skip = ('mode', 'stage', 'events'); D = [f'{nm}{x}' for x in diff({k: v for k, v in a.items() if k not in skip}, {k: v for k, v in c.items() if k not in skip})]
        if c.get('mode') == 'live' or c.get('stage') == 'live': D.append(f'{nm}: כסף אמיתי לא כבוי אחרי השחזור')
        return a, D
    except Exception as e: return a, [f'{nm}: לא נקרא אחרי השחזור ({type(e).__name__})']


def restore_drill(home, version='drill', path=None, keep=False, now=None, tmp_root=None):
    """one drill: returns its record (ok True, False, or None when it could not run: no backup, no room). It writes only in a new folder of its own."""
    import tools as TL
    t0 = time.time(); now = t0 if now is None else now; r = dict(kind='restore', t=round(now), day=time.strftime('%Y-%m-%d', time.gmtime(now)), ok=None, why=None, diffs=[]); tmp = None
    try:
        leftovers(tmp_root); path = path or newest(home)
        if not path: r['why'] = 'אין עדיין גיבוי לתרגל עליו'; return r
        r['backup'] = os.path.basename(path); size = os.path.getsize(path); root = tmp_root or tempfile.gettempdir()
        with zipfile.ZipFile(path) as z: need = size * 2 + sum(i.file_size for i in z.infolist()) + 200e6
        if shutil.disk_usage(root).free < need: r['why'] = f'אין מקום לתרגיל ({need / 1e6:.0f} MB)'; return r
        tmp = tempfile.mkdtemp(prefix=PREFIX, dir=root); hm = os.path.join(tmp, 'BTC_Bot_Live'); os.makedirs(hm)
        if os.path.realpath(hm).startswith(os.path.realpath(home) + os.sep): raise RuntimeError('the drill folder is inside the bot folder')
        with open(path, 'rb') as f: data = f.read()
        s = TL.stage_restore(hm, data)
        if not s.get('ok'): r.update(ok=False, why=str(s.get('error'))[:200]); return r
        a = TL.apply_pending_restore(hm, version, log=lambda *x: None)
        if not a or not a.get('ok'): r.update(ok=False, why=str((a or {}).get('error') or 'השחזור לא רץ')[:200]); return r
        D = []; n = 0; accts = {}; ns = 0
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for m in z.namelist():
                p = m.split('/'); q = os.path.join(hm, *p)
                if m == 'backup_manifest.json': continue
                n += 1
                if not os.path.isfile(q): D.append(f'{m}: חסר אחרי השחזור'); continue
                b = z.read(m)
                if len(p) == 3 and p[0] == 'state' and p[1].startswith(('live', 'margin_')) and STATE.fullmatch(p[2]):          # every account, the older copies too
                    a_, d_ = _state_file(m, b, q); D += d_; ns += 1
                    if a_ is not None and p[2] == 'state.json' and p[1].startswith('live'): accts['main' if p[1] == 'live' else p[1][5:]] = a_
                    continue
                if m in CHANGED: continue
                with open(q, 'rb') as f: c = f.read()
                if hashlib.sha256(b).digest() != hashlib.sha256(c).digest(): D.append(f'{m}: התוכן שונה')
        del data
        for nm, b in accts.items():
            try: D += [f'{nm}: {x}' for x in _account(hm, nm, b)]
            except Exception as e: D.append(f'{nm}: המבצע לא עלה מהגיבוי ({type(e).__name__}: {str(e)[:100]})')
        r.update(ok=not D, files=n, accounts=len(accts), state_files=ns, diffs=D[:20], n_diffs=len(D), why=None if not D else f'{len(D)} הבדלים: ' + '; '.join(D[:3])[:200]); return r
    except Exception as e: r.update(ok=False, why=f'{type(e).__name__}: {str(e)[:160]}', trace=traceback.format_exc()[-400:]); return r
    finally:
        r['secs'] = round(time.time() - t0, 1)
        if tmp and not keep: shutil.rmtree(tmp, ignore_errors=True)
        elif tmp: r['folder'] = tmp


def run(home, version='drill', timeout=TIMEOUT_S):
    """the drill in a process of its own (the engine's memory and modules stay as they are); its record is kept in state/drills.json. It works inside a
    folder made here, which is deleted here too, so a drill that was cut by the time limit leaves nothing"""
    leftovers(); own = None
    try:
        own = tempfile.mkdtemp(prefix=PREFIX)
        o = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), '--restore', home, version, own], capture_output=True, timeout=timeout, env=dict(os.environ, BOT_NO_CONTINUE='1', PYTHONIOENCODING='utf-8'),
                           **(dict(creationflags=0x00004000 | 0x08000000) if os.name == 'nt' else {}))      # Windows: below-normal priority, no window
        r = json.loads(o.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
    except Exception as e: r = dict(kind='restore', t=round(time.time()), day=time.strftime('%Y-%m-%d', time.gmtime()), ok=False, why=f'התרגיל לא הסתיים ({type(e).__name__})', diffs=[])
    finally:
        if own: shutil.rmtree(own, ignore_errors=True)
    return record(home, r)


def offsite_due(home, now=None, every_days=7.):
    """a week after the last copy that was made, a day after one that was not"""
    now = time.time() if now is None else now; r = last(home, 'offsite')
    return r is None or now - float(r.get('t') or 0) >= (float(every_days) if r.get('ok') else 1.) * 86400.


def offsite(home, dest, now=None, every_days=7., clean=None):
    """the weekly copy to a folder the owner chose on another disk, made from the newest backup. Never in it: a key, config.json and the accounts' own
    folders. Every other file goes through the filter of the export (clean: the engine's scrubber, which knows today's balances and ids): what privacy.PUBLIC
    names (market data, models, paper accounts) keeps its place, so a restore can use it; the rest is an account's file and stands cleaned under cleaned/, to
    be read and never restored; what cannot be cleaned stays on this computer. Returns its record, or None when it is not due or no folder is set"""
    if not dest: return None
    import privacy as PRV
    now = time.time() if now is None else now; P = clean or PRV.Privacy(home)
    if not offsite_due(home, now, every_days): return None
    r = dict(kind='offsite', t=round(now), day=time.strftime('%Y-%m-%d', time.gmtime(now)), ok=False, why=None); src = newest(home); tmp = None
    try:
        if not src: r['why'] = 'אין עדיין גיבוי'; return record(home, r)
        if not os.path.isdir(dest): r['why'] = 'התיקייה שנבחרה לא מחוברת'; return record(home, r)
        if os.path.realpath(dest).startswith(os.path.realpath(home)): r['why'] = 'התיקייה בתוך תיקיית הבוט: זה לא עותק מחוץ למחשב'; return record(home, r)
        name = f"offsite_{r['day']}.zip"; tmp = os.path.join(dest, name + '.part'); left = n_clean = 0
        with zipfile.ZipFile(src) as z, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as w:
            sw = P.sweep()                                 # V0.11 S2D second fix round: the numbers of the accounts' books (in memory, and in the backup itself) are looked for in every member that is cleaned
            for m in z.namelist():
                if PRV.ACCT_DIR.match(m) and m.endswith('/state.json'): P.collect(sw, m, z.read(m).decode('utf-8', 'replace'))
            for m in z.namelist():
                if m == 'backup_manifest.json': continue
                way = PRV.way(m)
                if way == 'copy':
                    with z.open(m) as a, w.open(m, 'w') as b: shutil.copyfileobj(a, b, 1 << 20)
                    continue
                c = P.pack(m, z.read(m), sw) if way == 'clean' and z.getinfo(m).file_size <= OFFSITE_MB * 1e6 else None
                if c is None: left += 1; continue
                own = PRV.is_account(m); n_clean += own; w.writestr(('cleaned/' if own else '') + P.outname(m), c)
            try: man = json.loads(z.read('backup_manifest.json'))
            except Exception: man = {}
            for k in ('key_fp', 'folders', 'left_out'): man.pop(k, None)
            import tools as TL; man['sweep'] = dict(sw.report(), note=TL.SWEEP_HE)
            man.update(offsite=True, include_keys=False, note='העותק השבועי לדיסק אחר: בלי מפתחות, בלי הגדרות אישיות ובלי תיקיות החשבונות. קובצי החשבון שנשארו עברו ניקוי ונמצאים תחת cleaned/ לקריאה בלבד; שחזור לוקח רק את השאר (נתוני שוק, מודלים וחשבונות הנייר) ולא מוחק דבר.')
            w.writestr('backup_manifest.json', json.dumps(man, ensure_ascii=False, indent=1))
        with zipfile.ZipFile(tmp) as w:
            if w.testzip(): raise RuntimeError('the copy does not open')
        os.replace(tmp, os.path.join(dest, name)); old = sorted(f for f in os.listdir(dest) if f.startswith('offsite_') and f.endswith('.zip'))
        for f in old[:-8]: os.remove(os.path.join(dest, f))
        r.update(ok=True, file=name, left_out=left, cleaned=n_clean, swept=sum(sw.files.values()))
    except Exception as e:
        r['why'] = f'{type(e).__name__}: {str(e)[:120]}'
        if tmp and os.path.exists(tmp):
            try: os.remove(tmp)
            except OSError: pass
    return record(home, r)


def view(home, now=None):
    ok, why = release_ok(home, now); return dict(runs=load(home)['runs'][-6:][::-1], release_ok=ok, release_why=why, last=last(home), offsite=next((r for r in reversed(load(home)['runs']) if r.get('kind') == 'offsite'), None))


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) > 2 and sys.argv[1] == '--restore':
        out = sys.stdout; sys.stdout = sys.stderr; r = restore_drill(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'drill', tmp_root=sys.argv[4] if len(sys.argv) > 4 else None); out.write('\n' + json.dumps(r, ensure_ascii=False) + '\n')
    elif len(sys.argv) > 2 and sys.argv[1] == '--release-check':
        ok_, why_ = release_ok(sys.argv[2]); print(('OK: ' if ok_ else 'BLOCKED: ') + why_); sys.exit(0 if ok_ else 1)
    else: print('usage: drills.py --restore <bot folder> | --release-check <bot folder>'); sys.exit(2)
