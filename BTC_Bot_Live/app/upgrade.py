#!/usr/bin/env python3
"""8.0: upgrading without losing anything, and finding what an earlier install left behind.

Why: 7.9 was installed in a new folder, so its real account had no keys (the user pressed "resume" five times), its paper accounts
started again from 1000 on 14.11 (the V7 account showed 1003.6 instead of about 1014), and 7.6 kept running beside it.

Three ways, all keep keys only on this computer and never print them:
1. In place (UPGRADE.cmd, recommended): the new version's program files are copied over the old folder. state/, data/, learn/,
   secrets/ and config.json stay where they are, so accounts, history, recordings and keys continue. The old program files are
   kept in app_before_<version>/ for a way back. The running bot is asked to stop first.
2. Import keys (button on the live page): copies secrets/cex_keys*.json from an earlier folder the bot found by itself.
3. Move history (button on the live page): on the next start the earlier folder's state/ and learn/ (and the small data files)
   are copied here; this folder's own state is kept aside in state_before_migrate_<time>/. Real-money trading starts OFF after a
   move, like after a restore.

Command line (UPGRADE.cmd):  python app/upgrade.py --to "<old folder>"  [--yes]
                             python app/upgrade.py --list"""
import os, sys, re, json, shutil, time, glob, argparse, hashlib

PROGRAM = ('app', 'frozen', 'tests')                                   # folders that belong to the program, replaced on upgrade
PROGRAM_FILES = ('START_WINDOWS.cmd', 'OPEN_BOT.cmd', 'CHECK_PORT.cmd', 'INSTALL_AUTOSTART.cmd', 'REMOVE_AUTOSTART.cmd', 'UPGRADE.cmd', 'CHECK.cmd', 'HISTORY.cmd',
                 'README.txt', 'CHECKLIST.txt', 'INSTALL.txt', 'CHANGELOG.txt', 'KNOWN_LIMITS.txt', 'PRIVACY.txt', 'DISCLAIMER.txt', 'requirements.txt', 'config.example.json')
KEEP = ('state', 'data', 'learn', 'secrets', 'config.json', 'runtime', 'restore', 'OPEN_BOT.url')
# V0.11 (stage 0, S0-17): the state files this module writes (turning real money off after a move, the staged move and continue, the merged
# settings) are written atomically (a temporary file flushed to the disk, then renamed), and turning real money off also turns it off in the
# executor's older copies state.json.1/.2 (live.safety.state_gens), so a fallback to one of them never trades. config.json
# "continuity": {"atomic_state": false}, or ATOMIC_STATE = False here, gives V0.10 (json.dump in place). Written without importing atomicio:
# UPGRADE.cmd runs this file with python -I, where the app folder is not on the import path.
ATOMIC_STATE = True


def _atomic(home):
    """V0.11: continuity.atomic_state of this folder's config.json (on unless it says false)"""
    if not ATOMIC_STATE: return False
    try: return (json.load(open(os.path.join(home, 'config.json'), encoding='utf-8')).get('continuity') or {}).get('atomic_state', True) is not False
    except Exception: return True


def _wjson(path, obj, atomic, **kw):
    """V0.11: json.dump to path; atomic: through a flushed temporary file and a rename (a crash leaves the old file or the new one)"""
    if not atomic: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return
    tmp = f'{path}.tmp{os.getpid()}'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, **kw); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.remove(tmp)
        except OSError: pass
        raise


def _gens_off(state_json, atomic):
    """V0.11: real money off in the executor's older copies of this state file too (state.json.1/.2); returns how many were changed"""
    n = 0
    if not atomic: return 0
    for g in (state_json + '.1', state_json + '.2'):
        try:
            if not os.path.isfile(g): continue
            s = json.load(open(g, encoding='utf-8'))
            if isinstance(s, dict) and s.get('mode') == 'live': s['mode'] = 'off'; s['resume_live'] = True; _wjson(g, s, True, ensure_ascii=False, default=str); n += 1
        except Exception: pass
    return n


def version_of(folder):
    try:
        m = re.search(r"PKG='BTC_Bot_Live_v([0-9.]+)\.zip'", open(os.path.join(folder, 'app', 'engine.py'), encoding='utf-8', errors='replace').read())
        return m.group(1) if m else '?'
    except Exception: return None


def vkey(v):
    """The order of versions. V0.01 started a new numbering after 9.9.24, so a version of the new series ('0.01', '0.02', ...) is later
    than any of the old one (7.x to 9.9.24): series 1 against series 0. Within a series the numbers are compared part by part, as before."""
    try:
        p = tuple(int(x) for x in str(v).lstrip('Vv').split('.'))
        return ((1,) if p and p[0] == 0 else (0,)) + p
    except Exception: return (0,)


def describe(folder):
    v = version_of(folder)
    if v is None: return None
    sec = sorted(os.path.basename(p) for p in glob.glob(os.path.join(folder, 'secrets', 'cex_keys*.json')))
    mode = None; started = None; eq_rows = 0
    try:
        st = json.load(open(os.path.join(folder, 'state', 'live', 'state.json'), encoding='utf-8')); mode = st.get('mode'); started = st.get('started_at')
    except Exception: pass
    hb = None
    for f in ('heartbeat.csv', 'history.csv', 'run.json'):
        p = os.path.join(folder, 'state', f)
        if os.path.exists(p): hb = max(hb or 0, os.path.getmtime(p))
    run = None
    try: run = json.load(open(os.path.join(folder, 'state', 'run.json'), encoding='utf-8'))
    except Exception: pass
    hbf = os.path.join(folder, 'state', 'heartbeat.csv')
    beat = os.path.getmtime(hbf) if os.path.exists(hbf) else None
    return dict(folder=os.path.abspath(folder), name=os.path.basename(os.path.dirname(os.path.abspath(folder))) + '/' + os.path.basename(os.path.abspath(folder)), version=v,
                key_files=sec, has_keys=bool(sec), live_mode=mode, live_started=started, v7_start=(run or {}).get('v7_start'),
                last_active=None if hb is None else time.strftime('%Y-%m-%d %H:%M', time.localtime(hb)), last_active_t=hb,
                running=bool(beat and time.time() - beat <= RUNNING_S),           # V0.08: its decision heartbeat is fresh (a bar every 5 minutes)
                lineage='known' if known_lineage(v) else 'foreign', key_fp=key_fps(folder),
                moved=os.path.exists(os.path.join(folder, MOVED_NOTE)), quarantined=bool(glob.glob(os.path.join(folder, 'secrets_quarantine_*'))))


# ---- V0.08: every install on this computer, which of them runs, and which hold keys of the same account
# Why: on 13.12 V0.07 continued an install of another series (9.15.10) that had been idle for 14 days, because the install that really
# ran until a minute before (9.9.22 in Desktop\<a folder>\BTC_Bot_Live_v9.9.22\BTC_Bot_Live, three levels down) was never found. It then
# cancelled that install's resting harvest sell as 'stale', booked fills of 3.12 that another bot had already sold, and counted a phantom loss.
RUNNING_S = 15 * 60
LAST_OLD = '9.9.24'                                                         # the last version of the old numbering of this series
SKIP_DIRS = {'runtime', 'data', 'state', 'learn', 'secrets', 'node_modules', '.git', '__pycache__', 'appdata', 'windows', 'program files',
             'program files (x86)', 'programdata', '$recycle.bin', 'backups', 'restore', 'baseline', 'frozen', 'app', 'tests', 'site-packages', 'lib'}


def known_lineage(v):
    """V0.08: a version of this series: the new numbering (0.x), or the old one up to 9.9.24 (7.x, 8.x, 9.0 to 9.9.24). A higher old number
    (9.15.10 on 13.12) is another series: its state files look alike but are not the same, so it is never continued without asking."""
    try: k = vkey(v)
    except Exception: return False
    if not v or v == '?': return False
    return k[0] == 1 or (k[0] == 0 and len(k) > 1 and k <= vkey(LAST_OLD))


def key_fps(folder):
    """V0.08: a short fingerprint of each key file (sha256 of the API key and the sub-account id, 12 characters). Two folders with the same
    fingerprint trade the same sub-account. The key itself is never printed, stored or sent."""
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, 'secrets', 'cex_keys*.json'))):
        try:
            k = json.load(open(p, encoding='utf-8')); key = str(k.get('key') or '')
            if key: out[os.path.basename(p)] = hashlib.sha256((key + '|' + str(k.get('account_id') or '')).encode()).hexdigest()[:12]
        except Exception: continue
    return out


def user_roots():
    """Where people unzip the bot: Desktop, Downloads, Documents (and their OneDrive copies). BOT_INSTALL_ROOTS (os.pathsep-separated)
    replaces the list (tests). Only on Windows by default: a Linux build or a test run looks only next to its own folder."""
    env = os.environ.get('BOT_INSTALL_ROOTS')
    if env is not None: return [p for p in env.split(os.pathsep) if p]
    if sys.platform != 'win32': return []
    h = os.path.expanduser('~'); out = []
    for n in ('Desktop', 'Downloads', 'Documents', os.path.join('OneDrive', 'Desktop'), os.path.join('OneDrive', 'Documents')):
        p = os.path.join(h, n)
        if os.path.isdir(p): out.append(p)
    return out


def deep_scan(roots, depth=3, max_entries=300, budget_s=4.0, skip=()):
    """Bot folders (app/engine.py inside) up to `depth` levels under each root, without going into a bot folder or a heavy folder."""
    t0 = time.time(); found = []; seen = set(os.path.abspath(x) for x in skip)
    def walk(d, lv):
        if lv > depth or time.time() - t0 > budget_s: return
        try: names = sorted(os.listdir(d))[:max_entries]
        except Exception: return
        for n in names:
            if n.lower() in SKIP_DIRS or n.startswith('.'): continue
            c = os.path.join(d, n)
            if not os.path.isdir(c): continue
            a = os.path.abspath(c)
            if os.path.isfile(os.path.join(a, 'app', 'engine.py')):
                if a not in seen: seen.add(a); found.append(a)
                continue
            walk(c, lv + 1)
    for r in roots:
        if os.path.isdir(r): walk(r, 1)
    return found


def find_installs(home, max_entries=400):
    """Other bot folders near this one: siblings, the siblings' BTC_Bot_Live subfolder, and the same one level higher. Newest first."""
    me = os.path.abspath(home); seen = set(); out = []
    parent = os.path.dirname(me); grand = os.path.dirname(parent)
    roots = [parent, grand]
    cands = []
    for r in roots:
        try: names = sorted(os.listdir(r))[:max_entries]
        except Exception: continue
        for n in names:
            for c in (os.path.join(r, n), os.path.join(r, n, 'BTC_Bot_Live')): cands.append(os.path.abspath(c))
    # V0.08: deeper, where people unzip (a folder in a folder in the Desktop was missed on 13.12), and the grandparent three levels down on Windows
    deep_roots = user_roots() + ([grand] if (sys.platform == 'win32' or os.environ.get('BOT_DEEP_SCAN') == '1') else [])
    try: cands += deep_scan(deep_roots, skip=(me,)) if deep_roots else []
    except Exception: pass
    for a in cands:
        if a == me or a in seen or not os.path.isfile(os.path.join(a, 'app', 'engine.py')): continue
        seen.add(a); d = describe(a)
        if d and d['version'] not in (None, '?'): out.append(d)       # only folders that are really a bot of a known version
    out.sort(key=lambda d: (d['last_active_t'] or 0), reverse=True); out = out[:12]
    for i, d in enumerate(out): d['idx'] = i
    return out


def quarantine_keys(home, folder):
    """V0.08: the key files of another install are moved aside in that same folder (secrets_quarantine_<time>/), so it cannot trade if it
    starts again (autostart, a double click). Nothing is deleted; moving the files back undoes it. Never this folder's own keys."""
    if os.path.abspath(folder) == os.path.abspath(home): return dict(ok=False, error='אלה המפתחות של הבוט הזה')
    if not os.path.isfile(os.path.join(folder, 'app', 'engine.py')): return dict(ok=False, error='זו לא תיקייה של הבוט')
    fs = sorted(glob.glob(os.path.join(folder, 'secrets', 'cex_keys*.json')))
    if not fs: return dict(ok=False, error='אין בתיקייה ההיא קבצי מפתחות')
    dst = os.path.join(folder, f'secrets_quarantine_{time.strftime("%Y%m%d_%H%M%S")}'); os.makedirs(dst, exist_ok=True); moved = []
    for p in fs: shutil.move(p, os.path.join(dst, os.path.basename(p))); moved.append(os.path.basename(p))
    try:
        open(os.path.join(dst, 'README.txt'), 'w', encoding='utf-8').write(
            f'המפתחות של התיקייה הזו הועברו לכאן ב-{time.strftime("%Y-%m-%d %H:%M")} מהבוט שבתיקייה:\n{os.path.abspath(home)}\n'
            'כדי שהבוט הזה לא יסחר על אותו חשבון אם יופעל שוב. כדי להחזיר: להעביר את הקבצים בחזרה לתיקייה secrets.\n')
    except Exception: pass
    return dict(ok=True, moved=moved, to=os.path.basename(dst))


def twins_check(home, installs=None):
    """V0.08: other installs on this computer next to this one. twins: running now with a key of the same sub-account (two bots on one
    balance); dormant: not running, holding keys and set to real money (they trade if started); foreign: of another series."""
    mine = set(key_fps(home).values()); L = installs if installs is not None else find_installs(home)
    twins = [d for d in L if d.get('running') and mine & set((d.get('key_fp') or {}).values())]
    other_run = [d for d in L if d.get('running') and d not in twins]
    dormant = [d for d in L if not d.get('running') and d.get('has_keys') and d.get('live_mode') == 'live' and not d.get('moved')]
    return dict(twins=twins, running_other=other_run, dormant=dormant, n=len(L), same_key=[d for d in L if mine & set((d.get('key_fp') or {}).values())])


def import_keys(home, src, overwrite=False):
    """Copies the key files of an earlier install. Returns the file names copied (never their content)."""
    os.makedirs(os.path.join(home, 'secrets'), exist_ok=True); done = []; skipped = []
    for p in glob.glob(os.path.join(src, 'secrets', 'cex_keys*.json')):
        n = os.path.basename(p); dst = os.path.join(home, 'secrets', n)
        if os.path.exists(dst) and not overwrite: skipped.append(n); continue
        shutil.copy2(p, dst + '.tmp'); os.replace(dst + '.tmp', dst)
        try: os.chmod(dst, 0o600)
        except Exception: pass
        done.append(n)
    return dict(ok=bool(done), copied=done, skipped=skipped, error=None if done else ('הקבצים כבר קיימים כאן' if skipped else 'אין קבצי מפתחות בתיקייה ההיא'))


def stage_migration(home, src):
    p = os.path.join(home, 'state', 'migrate_from.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    _wjson(p, dict(src=os.path.abspath(src), version=version_of(src), at=time.strftime('%Y-%m-%d %H:%M:%S')), _atomic(home))
    return dict(ok=True, staged=True)


def _copytree(a, b):
    if not os.path.exists(a): return 0
    n = 0
    for root, dirs, files in os.walk(a):
        rel = os.path.relpath(root, a); os.makedirs(os.path.join(b, rel), exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(root, f), os.path.join(b, rel, f)); n += 1
    return n


def turn_live_off(state_dir):
    """After moving history the real-money executors start OFF (as after a restore): the user turns them on again knowingly."""
    n = 0; at_ = _atomic(os.path.dirname(os.path.abspath(state_dir)))
    for p in glob.glob(os.path.join(state_dir, 'live*', 'state.json')):
        try:
            st = json.load(open(p, encoding='utf-8'))
            if st.get('mode') == 'live':
                st['mode'] = 'off'; st['resume_live'] = True; st.setdefault('events', []).append(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), kind='mode', text='הועבר מתיקייה קודמת: המסחר האמיתי כובה. הפעל מחדש כשאתה מוכן.'))
                _wjson(p, st, at_, ensure_ascii=False); n += 1
        except Exception:
            if at_ and os.path.isfile(p):
                # V0.11 (S0-17): real money must start off after a move. When 'off' cannot be written the file is set aside (kept, renamed);
                # the executor then reads the older copy with real money off, or starts empty (V0.10: a half-written file)
                try:
                    if (json.load(open(p, encoding='utf-8')) or {}).get('mode') == 'live': os.replace(p, p + '.move_failed')
                except Exception: pass
        _gens_off(p, at_)
    for p in glob.glob(os.path.join(state_dir, 'margin*', 'state.json')):
        try:
            st = json.load(open(p, encoding='utf-8'))
            if st.get('stage') == 'live': st['stage'] = 'read'; _wjson(p, st, at_, ensure_ascii=False); n += 1
        except Exception: pass
    return n


def apply_migration(home, log=print):
    """At start, before anything reads state: if a move was asked for, do it. Returns a description, or None."""
    p = os.path.join(home, 'state', 'migrate_from.json')
    if not os.path.exists(p): return None
    try: req = json.load(open(p, encoding='utf-8'))
    except Exception: os.remove(p); return None
    src = req.get('src')
    if not src or not os.path.isdir(os.path.join(src, 'state')): os.remove(p); return dict(ok=False, error='התיקייה הקודמת לא נמצאה')
    stamp = time.strftime('%Y%m%d_%H%M%S'); keep = os.path.join(home, f'state_before_migrate_{stamp}')
    shutil.move(os.path.join(home, 'state'), keep); os.makedirs(os.path.join(home, 'state'), exist_ok=True)
    n = _copytree(os.path.join(src, 'state'), os.path.join(home, 'state'))
    for f in ('port.txt', 'migrate_from.json', 'verify.json'):          # verify.json: the old install's data check, run again here
        try: os.remove(os.path.join(home, 'state', f))
        except Exception: pass
    if os.path.exists(os.path.join(keep, 'port.txt')): shutil.copy2(os.path.join(keep, 'port.txt'), os.path.join(home, 'state', 'port.txt'))
    n += _copytree(os.path.join(src, 'learn'), os.path.join(home, 'learn'))
    for small in ('live_1min.csv',):
        a = os.path.join(src, 'data', small)
        if os.path.exists(a): os.makedirs(os.path.join(home, 'data'), exist_ok=True); shutil.copy2(a, os.path.join(home, 'data', small)); n += 1
    n += _copytree(os.path.join(src, 'data', 'collect'), os.path.join(home, 'data', 'collect'))
    off = turn_live_off(os.path.join(home, 'state'))
    info = dict(ok=True, src=src, version=req.get('version'), files=n, kept_aside=os.path.basename(keep), live_turned_off=off, at=time.strftime('%Y-%m-%d %H:%M:%S'))
    record_install(home, migrated=info); log('migrated', json.dumps(info, ensure_ascii=False)); return info


def record_install(home, migrated=None, upgraded_from=None):
    p = os.path.join(home, 'state', 'install.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    try: d = json.load(open(p, encoding='utf-8'))
    except Exception: d = dict(history=[])
    v = version_of(home)
    if not d['history'] or d['history'][-1].get('version') != v or migrated or upgraded_from:
        d['history'].append(dict(version=v, at=time.strftime('%Y-%m-%d %H:%M:%S'), migrated_from=(migrated or {}).get('src'), upgraded_from=upgraded_from))
    if 'first' not in d: d['first'] = dict(version=v, at=time.strftime('%Y-%m-%d %H:%M:%S'), state_existed=os.path.exists(os.path.join(home, 'state', 'run.json')))
    json.dump(d, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(p + '.tmp', p); return d


def continuity(home, others=None):
    """What the page says about this folder's accounts: did they continue from an earlier install, or start fresh here (and when)."""
    try: d = json.load(open(os.path.join(home, 'state', 'install.json'), encoding='utf-8'))
    except Exception: d = {}
    try: run = json.load(open(os.path.join(home, 'state', 'run.json'), encoding='utf-8'))
    except Exception: run = {}
    hist = d.get('history') or []; mig = next((h for h in reversed(hist) if h.get('migrated_from') or h.get('upgraded_from')), None)
    fresh = not mig and not (d.get('first') or {}).get('state_existed', True) if d else None
    older = [o for o in (others or []) if o.get('v7_start') and run.get('v7_start') and o['v7_start'] < run['v7_start']]
    return dict(v7_start=run.get('v7_start'), continued=bool(mig), from_=(mig or {}).get('migrated_from') or (mig or {}).get('upgraded_from'), fresh=fresh,
                older_history=[dict(idx=o['idx'], name=o['name'], version=o['version'], v7_start=o['v7_start']) for o in older])


def upgrade_in_place(new_root, old_root, yes=False, out=print):
    """Copies this version's program over an older install. Keeps state, data, learn, secrets, config.json."""
    new_root = os.path.abspath(new_root); old_root = os.path.abspath(old_root)
    if new_root == old_root: out('זו אותה תיקייה.'); return 2
    vo, vn = version_of(old_root), version_of(new_root)
    if vo is None: out(f'לא נמצא בוט בתיקייה: {old_root}'); return 2
    if vkey(vo) > vkey(vn): out(f'בתיקייה ההיא גרסה חדשה יותר ({vo}) מזו ({vn}). לא משדרג אחורה.'); return 2
    out(f'משדרג את {old_root}\n  מגרסה {vo} לגרסה {vn}. נשמרים: state, data, learn, secrets, config.json.')
    if not yes:
        a = input('להמשיך? הקלד y ולחץ Enter (Continue? type y): ').strip().lower()
        if a not in ('כן', 'yes', 'y', 'ken'): out('בוטל.'); return 1
    if stop_running(old_root, out) is False: out('הבוט הישן עדיין רץ. סגור את החלון שלו ונסה שוב.'); return 3
    keep = os.path.join(old_root, f'app_before_{vo}_{time.strftime("%Y%m%d_%H%M")}'); os.makedirs(keep, exist_ok=True)
    for d in PROGRAM:
        a = os.path.join(old_root, d)
        if os.path.exists(a): shutil.move(a, os.path.join(keep, d))
        if os.path.exists(os.path.join(new_root, d)): shutil.copytree(os.path.join(new_root, d), a, ignore=shutil.ignore_patterns('__pycache__'))
    for d in sorted(x for x in os.listdir(new_root) if x.startswith('research_') and os.path.isdir(os.path.join(new_root, x))):   # 9.4: the research folders too
        a = os.path.join(old_root, d)                                   # (until 9.3 they were not copied, so the registry could not open the new result files)
        if os.path.exists(a): shutil.move(a, os.path.join(keep, d))
        shutil.copytree(os.path.join(new_root, d), a, ignore=shutil.ignore_patterns('__pycache__'))
    for f in PROGRAM_FILES:
        a = os.path.join(new_root, f)
        if os.path.exists(a):
            if os.path.exists(os.path.join(old_root, f)): shutil.copy2(os.path.join(old_root, f), os.path.join(keep, f))
            shutil.copy2(a, os.path.join(old_root, f))
    # config.json: new keys from config.example.json are added with their defaults; the user's values are kept
    try:
        cp = os.path.join(old_root, 'config.json'); c = json.load(open(cp, encoding='utf-8')); ex = json.load(open(os.path.join(new_root, 'config.example.json'), encoding='utf-8'))
        added = [k for k in ex if k not in c]
        for k in added: c[k] = ex[k]
        if added: json.dump(c, open(cp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); out('  הגדרות חדשות נוספו ל-config.json: ' + ', '.join(added))
    except Exception: pass
    record_install(old_root, upgraded_from=vo)
    out(f'הושלם. התוכנה הקודמת נשמרה ב-{os.path.basename(keep)}. הפעל את START_WINDOWS.cmd שבתיקייה {old_root}.')
    return 0


def stop_running(folder, out=print, wait_s=60):
    """Asks the bot of that folder to stop (it saves first). True = stopped, None = was not running, False = still running."""
    import http.client
    try: port = int(open(os.path.join(folder, 'state', 'port.txt')).read().strip())
    except Exception: return None
    def ping():
        try:
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=2); c.request('GET', '/api/ping'); r = c.getresponse(); b = r.read(5000); c.close()
            return r.status == 200 and b'BTC_Bot_Live' in b
        except Exception: return False
    if not ping(): return None
    try:
        tok = None
        try: tok = open(os.path.join(folder, 'state', 'token.txt'), encoding='utf-8').read().strip() or None      # 9.9.3: written by the bot at start
        except Exception: pass
        if not tok:      # a bot older than 9.9.3 still serves the token by GET (9.9.3 answers 404 there)
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=3); c.request('GET', '/api/live/token'); tok = json.loads(c.getresponse().read()).get('token'); c.close()
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        c.request('POST', '/api/tools/shutdown', body=b'{}', headers={'Content-Type': 'application/json', 'X-Bot-Token': tok}); c.getresponse().read(); c.close()
        out(f'  ביקשתי מהבוט שרץ על פורט {port} לעצור...')
    except Exception:
        out(f'  הבוט רץ על פורט {port} ואינו תומך בעצירה מרחוק (גרסה ישנה). סגור את החלון שלו.')
    t0 = time.time()
    while time.time() - t0 < wait_s:
        if not ping(): return True
        time.sleep(2)
    return False


# ---- V0.03: a new folder continues the previous one by itself (continuity.auto)
MOVE = ('state', 'data', 'learn', 'secrets', 'config.json')                # what an in-place upgrade keeps; the new folder has its own runtime
MOVED_NOTE = 'MOVED_TO.txt'
NO_CONTINUE = 'NO_AUTO_CONTINUE.txt'                                       # written after a move back: this folder does not continue by itself again


def _startup_file():
    a = os.environ.get('APPDATA')
    return os.path.join(a, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'BTC_Bot_Live.cmd') if a else None


def repoint_autostart(old_root, new_root):
    """The Windows autostart file (INSTALL_AUTOSTART.cmd) starts one folder. If it starts the old one, it now starts the new one, so the
    old copy does not come back at the next login. Returns True when it was changed, False when it starts another folder, None without one."""
    p = _startup_file()
    if not p or not os.path.isfile(p): return None
    try: t = open(p, encoding='utf-8', errors='replace').read()
    except Exception: return None
    o = os.path.abspath(old_root).rstrip('\\/'); n = os.path.abspath(new_root).rstrip('\\/')
    if o.lower() not in t.lower(): return False
    i = t.lower().index(o.lower()); t = t[:i] + n + t[i + len(o):]
    open(p + '.tmp', 'w', encoding='utf-8').write(t); os.replace(p + '.tmp', p); return True


def continue_candidates(home):
    """Earlier installs this folder can continue: they hold state, were not moved already, and are not of a later version than this one."""
    me = version_of(home); out = []
    for d in find_installs(home):
        f = d['folder']
        if not os.path.isfile(os.path.join(f, 'state', 'run.json')) or os.path.exists(os.path.join(f, MOVED_NOTE)): continue
        if me and vkey(d['version']) > vkey(me): continue
        out.append(d)
    return out


def stage_continue(home, src, back_first=False):
    """back_first (V0.08): this folder already continued another one; its state goes back there first, then `src` is continued."""
    p = os.path.join(home, 'state', 'continue_from.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    _wjson(p, dict(src=os.path.abspath(src), version=version_of(src), at=time.strftime('%Y-%m-%d %H:%M:%S'), back_first=bool(back_first)), _atomic(home))
    try: os.remove(os.path.join(home, 'state', ASK_FILE))
    except Exception: pass
    return dict(ok=True, staged=True)


ASK_FILE = 'continue_ask.json'
MAX_IDLE_DAYS = 3


def continue_decision(home, now=None, max_idle_days=None):
    """V0.08: may this new folder continue an earlier one by itself? Only when the choice is clear: the most recently active candidate is
    of this series (known_lineage), was active in the last max_idle_days (its orders and fills were its own until then, not another bot's),
    and no other install was active in that time. Otherwise the page asks, with every candidate (continue_ask.json). Returns
    dict(auto, src, version, why, candidates) or None when there is nothing to continue."""
    now = now or time.time(); md = float(MAX_IDLE_DAYS if max_idle_days is None else max_idle_days)
    L = continue_candidates(home)
    if not L: return None
    best = L[0]; why = []
    if best.get('lineage') != 'known': why.append(f"גרסה {best['version']} אינה מהסדרה הזו (V0.x או עד 9.9.24): קובצי המצב שלה נראים דומים אבל אינם זהים")
    age_d = (now - best['last_active_t']) / 86400. if best.get('last_active_t') else None
    if age_d is None or age_d > md: why.append(f"התיקייה לא פעלה {'זמן לא ידוע' if age_d is None else f'{age_d:.1f} ימים'}: פקודות ומילויים מאז אולי טופלו על ידי בוט אחר")
    # another install active in that time makes it unclear only when it runs now, or is a version at least as new as the chosen one (V0.07
    # active a minute ago and 9.9.22 stopped on the same day: V0.07 is the clear choice)
    recent = [d for d in find_installs(home) if d['folder'] != best['folder'] and d.get('last_active_t') and now - d['last_active_t'] <= md * 86400 and not d.get('moved')
              and (d.get('running') or vkey(d['version']) >= vkey(best['version']))]
    if recent: why.append('עוד התקנה פעלה בימים האחרונים: ' + ', '.join(f"{d['name']} (גרסה {d['version']})" for d in recent[:3]))
    cand = [dict(idx=d['idx'], name=d['name'], folder=d['folder'], version=d['version'], lineage=d.get('lineage'), last_active=d.get('last_active'),
                 running=d.get('running'), has_keys=d.get('has_keys'), live_mode=d.get('live_mode')) for d in L]
    return dict(auto=not why, src=best['folder'], version=best['version'], why=why, candidates=cand)


def _merge_config(home, src_cfg):
    """the earlier folder's settings, plus the keys this version adds (as upgrade_in_place)"""
    try:
        c = json.load(open(src_cfg, encoding='utf-8')); ex = json.load(open(os.path.join(home, 'config.example.json'), encoding='utf-8'))
        added = [k for k in ex if k not in c]
        for k in added: c[k] = ex[k]
        if added: _wjson(src_cfg, c, _atomic(home), ensure_ascii=False, indent=1)
        return added
    except Exception: return []


def auto_continue(home, log=print, stop=None, wait_s=60):
    """V0.03, at start before anything reads state. When this folder has no state of its own (or a continue was staged from the page),
    the most recently active earlier install is continued: its bot is asked to stop first (as UPGRADE.cmd), then its state, data, learn,
    secrets and config.json are MOVED here (no gigabytes copied; the old folder keeps no keys, so it cannot trade if it starts again), the
    real-money mode stays as it was, the Windows autostart is pointed here, and MOVED_TO.txt in the old folder says where everything went.
    An old bot that cannot be stopped: nothing moves, the page asks to close its window (pending). Returns a description, or None."""
    stop = stop or stop_running
    sp = os.path.join(home, 'state', 'continue_from.json'); staged = None
    if os.path.exists(sp):
        try: staged = json.load(open(sp, encoding='utf-8'))
        except Exception: staged = None
    if not staged and os.path.exists(os.path.join(home, 'state', 'run.json')): return None
    if staged:
        src = staged.get('src'); ver = version_of(src) if src else None
        if staged.get('back_first') and os.path.exists(os.path.join(home, 'state', 'continued.json')):
            # V0.08: the folder this one continued gets its state back first, so nothing of it is left aside here under a _before_continue name
            prev = None
            try: prev = json.load(open(os.path.join(home, 'state', 'continued.json'), encoding='utf-8')).get('src')
            except Exception: pass
            if prev and os.path.abspath(prev) != os.path.abspath(src or ''):
                mb = move_back(home, log, stop=stop); log('moved back before continuing another folder', json.dumps(mb, ensure_ascii=False))
                if mb.get('ok'):
                    os.makedirs(os.path.join(home, 'state'), exist_ok=True)
                    json.dump(staged, open(sp, 'w', encoding='utf-8'))
    else:
        dec = continue_decision(home)
        if not dec: return None
        if not dec['auto']:
            # V0.08: an unclear choice is asked, not guessed: this folder starts on its own (no keys, nothing trades) and the page shows the candidates
            os.makedirs(os.path.join(home, 'state'), exist_ok=True)
            json.dump(dict(dec, at=time.strftime('%Y-%m-%d %H:%M:%S')), open(os.path.join(home, 'state', ASK_FILE), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            log('continue asked', json.dumps(dict(src=dec['src'], why=dec['why']), ensure_ascii=False))
            return dict(ok=False, ask=True, src=dec['src'], version=dec['version'], why=dec['why'], error='לא ברור מאיזו תיקייה להמשיך: בחר בדף בקרה')
        src = dec['src']; ver = dec['version']
    if not src or not os.path.isfile(os.path.join(src, 'state', 'run.json')):
        if staged: os.remove(sp)
        return dict(ok=False, error='התיקייה הקודמת לא נמצאה או שאין בה מצב')
    d0 = describe(src) or {}; idle = round((time.time() - d0['last_active_t']) / 86400., 2) if d0.get('last_active_t') else None     # V0.08: how long it had not run
    r = stop(src, log, wait_s)
    if r is False: return dict(ok=False, pending=True, src=src, version=ver, error='הבוט בתיקייה הקודמת עדיין רץ ולא נעצר. סגור את החלון שלו ולחץ "המשך מהתיקייה הקודמת".')
    stamp = time.strftime('%Y%m%d_%H%M%S'); aside = None; moved = []
    sh = os.path.join(home, 'state')
    if os.path.isdir(sh):
        if os.listdir(sh): aside = os.path.join(home, f'state_before_continue_{stamp}'); shutil.move(sh, aside)
        else: os.rmdir(sh)
    for d in MOVE:
        a = os.path.join(src, d); b = os.path.join(home, d)
        if not os.path.exists(a): continue
        if os.path.exists(b):
            keep = os.path.join(home, f'{d}_before_continue_{stamp}'); shutil.move(b, keep)
        shutil.move(a, b); moved.append(d)
    for f in ('port.txt', 'continue_from.json', 'token.txt', 'verify.json'):
        try: os.remove(os.path.join(home, 'state', f))
        except Exception: pass
    if aside and os.path.exists(os.path.join(aside, 'port.txt')): shutil.copy2(os.path.join(aside, 'port.txt'), os.path.join(home, 'state', 'port.txt'))
    added = _merge_config(home, os.path.join(home, 'config.json')) if 'config.json' in moved else []
    auto = repoint_autostart(src, home)
    note = (f'המצב, הנתונים, הלמידה, המפתחות וההגדרות של התיקייה הזו הועברו ב-{time.strftime("%Y-%m-%d %H:%M")} אל:\n{os.path.abspath(home)}\n'
            f'שם הבוט ממשיך (גרסה {version_of(home)}). כדי להחזיר: python app/upgrade.py --move-back בתיקייה החדשה.\n')
    try: open(os.path.join(src, MOVED_NOTE), 'w', encoding='utf-8').write(note)
    except Exception: pass
    info = dict(ok=True, src=os.path.abspath(src), version=ver, moved=moved, kept_aside=os.path.basename(aside) if aside else None, autostart=auto,
                config_added=added, live_kept=True, at=time.strftime('%Y-%m-%d %H:%M:%S'), idle_days=idle, lineage='known' if known_lineage(ver) else 'foreign')
    p = os.path.join(home, 'state', 'continued.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(info, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    record_install(home, upgraded_from=ver); log('continued', json.dumps(info, ensure_ascii=False)); return info


def move_back(home, log=print, stop=None):
    """Undo auto_continue: the state goes back to the folder it came from (this bot must be stopped: the command line, or the page's
    button that stages it for the next start)."""
    try: info = json.load(open(os.path.join(home, 'state', 'continued.json'), encoding='utf-8'))
    except Exception: return dict(ok=False, error='התיקייה הזו לא המשיכה תיקייה קודמת')
    src = info.get('src')
    if not src or not os.path.isdir(src): return dict(ok=False, error='התיקייה הקודמת לא נמצאה')
    back = []
    for d in info.get('moved') or []:
        a = os.path.join(home, d); b = os.path.join(src, d)
        if not os.path.exists(a): continue
        if os.path.exists(b): shutil.move(b, b + f'_before_moveback_{time.strftime("%Y%m%d_%H%M%S")}')
        shutil.move(a, b); back.append(d)
    try: os.remove(os.path.join(src, MOVED_NOTE))
    except Exception: pass
    repoint_autostart(home, src)
    try: os.remove(os.path.join(src, 'state', 'continued.json'))
    except Exception: pass
    log('moved back', back); return dict(ok=True, src=src, moved_back=back)


def staged_continue_allowed():
    """V0.10: may a continue staged from the page be applied at the next start? (not when the run says no continuity at all: the tests)"""
    return os.environ.get('BOT_NO_CONTINUE') != '1'


def staged_on(home):
    """V0.10 (continuity.staged, default true): a continue staged on the control page is applied at start by itself; false = V0.09 (only
    when continue_on() is true). Read before config.json exists, as continue_on."""
    for f in ('config.json', 'config.example.json'):
        try: return bool((json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get('staged', True))
        except Exception: continue
    return True


def continue_staged(home):
    """V0.10: the user asked on the control page to continue a folder (continue_from.json): applied at start even when the automatic
    continue is off (after a move back, continuity.auto false, or not on Windows). Until V0.09 that request was applied only when
    continue_on() was true, so the page restarted the bot, said it continues, and nothing moved. continuity.staged false: as V0.09."""
    return staged_on(home) and staged_continue_allowed() and os.path.isfile(os.path.join(home, 'state', 'continue_from.json'))


def continue_on(home):
    """the switch, read before config.json exists (the first start of a new folder reads the example's default)"""
    if os.environ.get('BOT_NO_CONTINUE') == '1' or os.path.exists(os.path.join(home, NO_CONTINUE)): return False
    if sys.platform != 'win32' and os.environ.get('BOT_CONTINUE_ANY_OS') != '1': return False    # tests and Linux builds: only when asked
    for f in ('config.json', 'config.example.json'):
        try: return bool((json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get('auto', True))
        except Exception: continue
    return True


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--to'); ap.add_argument('--list', action='store_true'); ap.add_argument('--yes', action='store_true')
    ap.add_argument('--move-back', action='store_true')
    a = ap.parse_args(); here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if a.move_back:
        if stop_running(here) is False: print('הבוט בתיקייה הזו עדיין רץ. סגור את החלון שלו ונסה שוב.'); sys.exit(3)
        r = move_back(here); print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r.get('ok') else 2)
    if a.list or not a.to:
        L = find_installs(here)
        if not L: print('לא נמצאו התקנות קודמות ליד התיקייה הזו.'); sys.exit(0 if a.list else 2)
        for d in L: print(f"[{d['idx']}] גרסה {d['version']:<5} {d['folder']}  מפתחות: {'כן' if d['has_keys'] else 'לא'}  מסחר אמיתי: {d['live_mode'] or '-'}  פעיל לאחרונה: {d['last_active'] or '-'}")
        if a.list: sys.exit(0)
        try: i = int(input('מספר ההתקנה לשדרג (Enter = 0): ').strip() or 0)
        except Exception: print('בוטל.'); sys.exit(1)
        a.to = L[i]['folder']
    sys.exit(upgrade_in_place(here, a.to, yes=a.yes))
