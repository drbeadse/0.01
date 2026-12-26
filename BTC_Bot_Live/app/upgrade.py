#!/usr/bin/env python3
"""8.0: upgrading without losing anything, and finding what an earlier install left behind.

Why: 7.9 was installed in a new folder, so its real account had no keys (the user pressed "resume" five times), its paper accounts
started again from 1000 on 14.11 (the V7 account showed 1003.6 instead of about 1014), and 7.6 kept running beside it.

Three ways, all keep keys only on this computer and never print them:
1. In place (UPGRADE.cmd, recommended): the new version's program files are copied over the old folder. state/, data/, learn/,
   secrets/ and config.json stay where they are, so accounts, history, recordings and keys continue. The old program files are
   kept in app_before_<version>/ for a way back. The running bot is asked to stop first.
2. Import keys (button on the live page): copies secrets/cex_keys*.json (and secrets/ops.json: Telegram and the heartbeat) from an earlier folder the bot found by itself.
3. Move history (button on the live page): on the next start the earlier folder's state/ and learn/ (and the small data files)
   are copied here; this folder's own state is kept aside in state_before_migrate_<time>/. Real-money trading starts OFF after a
   move, like after a restore.

Command line (UPGRADE.cmd):  python app/upgrade.py --to "<old folder>"  [--yes]
                             python app/upgrade.py --list"""
import os, sys, re, json, shutil, time, glob, argparse, hashlib

PROGRAM = ('app', 'frozen', 'tests')                                   # folders that belong to the program, replaced on upgrade
# V0.11 stage 1 (MB1B fix round): tools/ (tools/ci: the development-rule bots and the test harness's per-run temporary root and disk floor,
# which app/checkrun.py and tests/run_all.py use) is a program folder too. Until this round UPGRADE.cmd did not carry it, so after an
# in-place upgrade tests/test_v011_mb1b.py failed 5 checks in CHECK.cmd and on the Ready page, and checkrun.py ran with no temporary root
# and no disk floor on the owner's PC. continuity.upgrade_tools (true) carries it; false = stage 0 (app, frozen, tests only). An upgrade
# that adds it to an install that had none records it (last.json 'added'), and ROLLBACK.cmd sets it aside with the rest of the new program.
PROGRAM_TOOLS = ('tools',)
PROGRAM_FILES = ('START_WINDOWS.cmd', 'OPEN_BOT.cmd', 'CHECK_PORT.cmd', 'INSTALL_AUTOSTART.cmd', 'REMOVE_AUTOSTART.cmd', 'UPGRADE.cmd', 'ROLLBACK.cmd', 'CHECK.cmd', 'HISTORY.cmd',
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


def _cut(folder):
    """V0.11 (release check): the record of an upgrade of this folder that was cut in the middle of its swap (its program is not whole), or None"""
    if not os.path.isfile(os.path.join(folder, UPG_DIR, 'last.json')): return None
    r = _up_rec(folder); return r if r and r.get('status') == 'moving' and os.path.isdir(os.path.join(folder, r.get('kept') or '?')) and _safe_up(folder) else None


def describe(folder):
    v = version_of(folder)
    if v is None: v = (_cut(folder) or {}).get('from')          # (an upgrade cut before app/ was there again: the state is whole, and it can be upgraded or continued)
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
    return dict(folder=os.path.abspath(folder), name=os.path.basename(os.path.abspath(folder)), version=v,          # V0.11 fix round FIND (S2D-D7): the last folder only (the one above it can be the owner's own name); a page and a sentence on this computer tell two installs apart by the folder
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
        if a == me or a in seen or not (os.path.isfile(os.path.join(a, 'app', 'engine.py')) or _cut(a)): continue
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
    for p in sorted(glob.glob(os.path.join(src, 'secrets', 'cex_keys*.json'))) + [p for p in (os.path.join(src, 'secrets', 'ops.json'),) if os.path.isfile(p)]:      # V0.11 S2D fix round: the alerts' and the heartbeat's details too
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


def _live_accounts(state_dir):
    """V0.11 F4 fix round (FB-18): how many real-money executors in this state folder are in mode live (a file that cannot be read: not counted)"""
    n = 0
    for p in glob.glob(os.path.join(state_dir, 'live*', 'state.json')):
        try: n += (json.load(open(p, encoding='utf-8')) or {}).get('mode') == 'live'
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


def record_install(home, migrated=None, upgraded_from=None, rolled_back_from=None):
    p = os.path.join(home, 'state', 'install.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    try: d = json.load(open(p, encoding='utf-8'))
    except Exception: d = dict(history=[])
    v = version_of(home)
    if not d['history'] or d['history'][-1].get('version') != v or migrated or upgraded_from or rolled_back_from:
        d['history'].append(dict(version=v, at=time.strftime('%Y-%m-%d %H:%M:%S'), migrated_from=(migrated or {}).get('src'), upgraded_from=upgraded_from,
                                 **({'rolled_back_from': rolled_back_from} if rolled_back_from else {})))      # V0.11 F4 fix round (FB-18)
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


# ---- V0.11 stage 1, batch F4 (FB-18, continuity.safe_upgrade, default on): the field report: an upgrade is a manual zip copy, and the merge of
# several old installs likely caused the 'previous decisions changed' alarm. UPGRADE.cmd now (1) backs up the state first: state/ (without the
# time machine's snapshots), learn/ and config.json into upgrades/state_before_<old>_<time>.zip, opened and checked, and stops with nothing
# changed when that fails; (2) records the upgrade in upgrades/last.json before the program moves (what is kept where), and undoes the program
# swap by itself when a step fails half way (the old program back, nothing mixed); (3) writes config.json's new keys atomically, with a copy of
# the one before; and (4) ROLLBACK.cmd (one double click) puts the previous program back: it stops the running bot (as UPGRADE.cmd), holds this
# folder's engine.lock so no engine starts in the middle, sets the new program aside (app_rolledback_<new>_<time>, to upgrade again later), and
# keeps the state, the keys and the settings as they are (the old program reads them; real money stays as it was). --with-state also puts the
# state from before the upgrade back (the current one is set aside) and turns real money off, because the books from before may not match
# the exchange any more. Off (config.json "continuity": {"safe_upgrade": false}): V0.10's upgrade, no backup, no record, no rollback.
UPG_DIR = 'upgrades'
STATE_SKIP = ('snapshots', '__pycache__')        # the time machine's minute snapshots (up to 1.5 GB) are rebuilt; they are not in the state backup


def _safe_up(home): return _cont_cfg(home, 'safe_upgrade', True) is not False


def program_dirs(home):
    """V0.11 (MB1B fix round): the program folders an upgrade of that folder replaces: PROGRAM, and PROGRAM_TOOLS with continuity.upgrade_tools"""
    return PROGRAM + (PROGRAM_TOOLS if _cont_cfg(home, 'upgrade_tools', True) is not False else ())


def backup_state_first(root, vo, out=print, stamp=None):
    """the state of an install before its program is replaced: a checked ZIP of state/ (less STATE_SKIP and temporary files), learn/ and
    config.json in <root>/upgrades/. Returns dict(ok, path, files, mb) or dict(ok=False, error)"""
    import zipfile
    stamp = stamp or time.strftime('%Y%m%d_%H%M%S'); d = os.path.join(root, UPG_DIR); os.makedirs(d, exist_ok=True)
    name = f'state_before_{vo}_{stamp}.zip'; p = os.path.join(d, name); tmp = p + '.part'; n = 0
    try:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for top in ('state', 'learn'):
                a = os.path.join(root, top)
                if not os.path.isdir(a): continue
                for r_, ds_, fs_ in os.walk(a):
                    ds_[:] = [x for x in ds_ if x not in STATE_SKIP]
                    for f in fs_:
                        if f.endswith(('.part', '.tmp')) or '.tmp' in f: continue
                        full = os.path.join(r_, f)
                        try: z.write(full, os.path.relpath(full, root).replace(os.sep, '/')); n += 1
                        except OSError: pass
            if os.path.isfile(os.path.join(root, 'config.json')): z.write(os.path.join(root, 'config.json'), 'config.json'); n += 1
            z.writestr('upgrade_backup.json', json.dumps(dict(kind='state_before_upgrade', version=vo, at=time.strftime('%Y-%m-%d %H:%M:%S'), files=n), ensure_ascii=False))
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None or len(z.namelist()) != n + 1: raise RuntimeError('הגיבוי לא נפתח תקין')
        os.replace(tmp, p)
    except Exception as e:
        try: os.remove(tmp)
        except OSError: pass
        return dict(ok=False, error=f'{type(e).__name__}: {str(e)[:160]}')
    return dict(ok=True, path=f'{UPG_DIR}/{name}', files=n, mb=round(os.path.getsize(p) / 1e6, 2))


def _up_rec(root):
    try: return json.load(open(os.path.join(root, UPG_DIR, 'last.json'), encoding='utf-8'))
    except Exception: return None


def _up_save(root, rec):
    d = os.path.join(root, UPG_DIR); os.makedirs(d, exist_ok=True); _wjson(os.path.join(d, 'last.json'), rec, True, ensure_ascii=False, indent=1)


def upgrade_status(root):
    """for the control page: the last upgrade of this folder and whether ROLLBACK.cmd can put the previous program back"""
    r = _up_rec(root)
    if not r: return dict(can_rollback=False, note='אין שדרוג רשום בתיקייה הזו (שדרוג עם UPGRADE.cmd מגבה קודם את המצב ומאפשר חזרה בלחיצה כפולה על ROLLBACK.cmd).')
    ok = r.get('status') in ('done', 'moving') and os.path.isdir(os.path.join(root, r.get('kept') or '?'))
    lv_ = _live_accounts(os.path.join(root, 'state')) if ok else 0          # F4 fix round (FB-18): what going back means for real money
    warn_ = (f"המסחר האמיתי דלוק ({lv_} חשבונות) ונשאר דלוק בחזרה רגילה; בגרסה {r.get('from')} אין את התיקונים של נתיב הכסף שבגרסה {r.get('to')}. "
             'כבה אותו קודם, או חזור עם ROLLBACK.cmd --with-state (מכבה אותו).') if lv_ else None
    if ok and r.get('status') == 'moving': warn_ = ('השדרוג נקטע באמצע (כיבוי או הפסקת חשמל): ROLLBACK.cmd מחזיר את התוכנה הקודמת שלמה. ' + (warn_ or '')).strip()
    return dict(can_rollback=ok, status=r.get('status'), live_on=lv_, warn=warn_, **{k: r.get(k) for k in ('from', 'to', 'at', 'state_zip', 'kept', 'rolled_back_at')},
                note=None if ok else ('חזרת לגרסה ' + str(r.get('from')) + ' ב-' + str(r.get('rolled_back_at')) if r.get('status') == 'rolled_back' else 'אי אפשר לחזור: ' + str(r.get('status'))))


GUARD_FRESH_S = 180.            # guardian.LOCK_S
GUARD_ASK_S = 7.                # a guardian that waits for the place looks every 5 seconds
GOOD = os.path.join('upgrades', 'config_last_good.json')          # confload.KEEP
GUARD_WAIT_UP_S = 260.          # ROLLBACK.cmd: a V0.10 guardian ends within a round and leaves its lock, which is nobody's after GUARD_FRESH_S


def stop_guardian(root, wait_s=0., out=print, sleep=time.sleep):
    """V0.11 (release check, continuity.safe_upgrade): the guardian is a process of its own, and stopping the engine never stopped it: after an
    upgrade the one of the version before went on from memory and kept the new one out until the computer was restarted (and after a rollback the
    newer one stayed). ROLLBACK.cmd asks it to end with state/guardian.stop (V0.06 and later look at it every round) and waits: the program that comes
    back can be one whose guardian does not know the file is a rollback's and does not start beside a fresh lock, so both files go before it starts.
    A guardian that only waits for the place looks every 5 seconds, so the request stands for GUARD_ASK_S at least. (UPGRADE.cmd asks nobody: it leaves
    state/guardian.swap, and the new guardian asks when it starts; until then, and when the upgrade fails, the one from before goes on watching.)
    Returns None when no guardian ran, True when it ended, False when it still ran after wait_s."""
    p = os.path.join(root, 'state', 'guardian.lock'); q = os.path.join(root, 'state', 'guardian.stop')
    def age():
        try: return time.time() - os.path.getmtime(p)
        except OSError: return None
    a = age()
    if a is None: return None
    try:
        with open(q, 'w', encoding='utf-8') as f: f.write(f"upgrade {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    except OSError: return False
    if a < GUARD_FRESH_S: out('  מבקש מהשומר (guardian) להיסגר; זה יכול לקחת עד 4 דקות...')
    t0 = time.time(); ended = False
    while time.time() - t0 < wait_s:
        a = age()
        if (a is None or a >= GUARD_FRESH_S) and time.time() - t0 >= min(GUARD_ASK_S, wait_s / 2): ended = True; break
        sleep(1.)
    guardian_clean(root, lock=ended); return ended


def guardian_clean(root, lock=True):
    """V0.11 (release check): what an upgrade, a rollback or a move leaves of the guardian in a state folder: its lock, the request to end and the mark
    of an upgrade. V0.10 never takes a request away (its guardian would end at every start) and does not start beside a lock younger than 3 minutes."""
    d = os.path.join(root, 'state'); q = os.path.join(d, 'guardian.stop'); up = False
    try:
        with open(q, encoding='utf-8') as f: up = f.read(20).startswith('upgrade')
    except (OSError, UnicodeError): pass
    for x in ([q] if up else []) + [os.path.join(d, 'guardian.swap')] + ([os.path.join(d, 'guardian.lock')] if lock else []):
        try: os.remove(x)
        except OSError: pass


def _good_drop(folder):
    """the copy of the settings read last (confload.py) goes when another config.json comes into the folder"""
    try: os.remove(os.path.join(folder, GOOD))
    except OSError: pass


def _good_go(src, dst):
    """and it goes with its config.json: a file with a mistake is read from it in the folder it moved to too"""
    a = os.path.join(src, GOOD); b = os.path.join(dst, GOOD)
    if not os.path.isfile(a): _good_drop(dst); return
    try: os.makedirs(os.path.dirname(b), exist_ok=True); os.replace(a, b)
    except OSError:
        try: shutil.copy2(a, b); os.remove(a)
        except OSError: pass


def conf_plain(root, to_version, out=print):
    """V0.11 (release check, continuity.safe_upgrade): before V0.11 comes a program that ends with an error when config.json has a mistake in it, or
    a byte-order mark, and START_WINDOWS.cmd starts it for ever. The settings this version runs on are written as plain JSON; the owner's file is kept."""
    cp = os.path.join(root, 'config.json')
    if vkey(to_version or '0') >= vkey('0.11') or not (os.path.exists(cp) or os.path.isfile(os.path.join(root, GOOD))): return None
    try:
        with open(cp, encoding='utf-8') as f: json.load(f)
        return None
    except Exception: pass
    try:
        import importlib.util as iu
        sp = iu.spec_from_file_location('confload', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'confload.py')); CFL = iu.module_from_spec(sp); sp.loader.exec_module(CFL)
        if not os.path.exists(cp):          # (the version before would start on the package's own settings, real money as it was)
            if CFL.back(cp, os.path.join(root, GOOD)): out('  config.json לא היה בתיקייה, ונכתב מחדש מההגדרות האחרונות שנקראו.'); return True
            return None
        c = CFL.load(cp, os.path.join(root, GOOD), write=False)[0]
        kept = os.path.join(UPG_DIR, f"config_before_rollback_{time.strftime('%Y%m%d_%H%M%S')}.json"); os.makedirs(os.path.join(root, UPG_DIR), exist_ok=True)
        shutil.copy2(cp, os.path.join(root, kept)); _wjson(cp, c, True, ensure_ascii=False, indent=1)
        out(f'  config.json לא נקרא כמו שהוא, וגרסה {to_version} לא הייתה עולה איתו. נכתבו בו ההגדרות שהבוט פעל איתן; הקובץ שלך נשמר ב-{kept}.'); return True
    except Exception as e:
        out(f'  שים לב: config.json לא נקרא ({type(e).__name__}). גרסה {to_version} לא תעלה עד שתתקן אותו.'); return False


def _same_dir(a, b):
    try: return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
    except Exception: return False


def upgraded_from_here(home, installs=None):
    """V0.11 (release check, continuity.safe_upgrade): the folder that UPGRADE.cmd of this folder upgraded, when it runs this version now; else None.
    The new folder was only the source of the program then. Until now START_WINDOWS.cmd pressed in it moved state, keys and settings out of the
    folder that was just upgraded: the bot ran on, but ROLLBACK.cmd had nothing to go back to in the folder that ran."""
    me = version_of(home)
    for d in (continue_candidates(home) if installs is None else installs):
        f = d['folder']; r = _up_rec(f)
        if r and r.get('status') == 'done' and r.get('by') and _same_dir(r['by'], home) and version_of(f) == me and _safe_up(f): return f
    return None


OPS_CONF = (('telegram_token', None), ('telegram_chat_id', None), ('heartbeat_url', 'ops'))


def ops_back(root, to_version, out=print):
    """V0.11 (release check, continuity.safe_upgrade): secrets/ops.json (Telegram and the outside heartbeat, moved there by the page's button) is not
    known before V0.11: after a rollback the bot traded without its alerts. What config.json lacks is written back to it. Returns the names written."""
    if vkey(to_version or '0') >= vkey('0.11'): return []
    try:
        with open(os.path.join(root, 'secrets', 'ops.json'), encoding='utf-8') as f: o = json.load(f)
    except Exception: return []
    try:
        cp = os.path.join(root, 'config.json')
        with open(cp, encoding='utf-8') as f: c = json.load(f)
        done = []
        for k, sec in OPS_CONF:
            d = c if sec is None else c.setdefault(sec, {})
            if o.get(k) and isinstance(d, dict) and not d.get(k): d[k] = o[k]; done.append(k)
        if done:
            _wjson(cp, c, True, ensure_ascii=False, indent=1)
            out(f'  הטלגרם וכתובת הדופק הוחזרו ל-config.json (גרסה {to_version} קוראת אותם רק משם).')
        return done
    except Exception as e:
        out(f'  שים לב: הטלגרם וכתובת הדופק לא הוחזרו ל-config.json ({type(e).__name__}). גרסה {to_version} לא תשלח התראות לטלפון עד שתרשום אותם שם שוב.'); return []


def _swap_undo(old_root, keep, moved, copied, out):
    """a program swap that failed half way: what was copied in goes, what was moved aside comes back (nothing of the two versions mixed).
    Returns False when something of it could not come back (a file held open): the record then stays 'moving', and the next UPGRADE.cmd finishes it"""
    for a in copied:
        try:
            if os.path.isdir(a): shutil.rmtree(a)
            elif os.path.exists(a): os.remove(a)
        except Exception: pass
    for a, b in reversed(moved):
        try:
            if os.path.exists(b) and not os.path.exists(a): os.replace(b, a)
        except Exception as e: out(f'  לא ניתן היה להחזיר {os.path.basename(a)}: {e}')
    for f in PROGRAM_FILES:
        b = os.path.join(keep, f)
        if os.path.isfile(b):
            try: shutil.copy2(b, os.path.join(old_root, f))
            except Exception: pass
    return not any(os.path.exists(b) for _, b in moved)


def rollback(root, yes=False, with_state=False, out=print, stop=None, wait_s=60):
    """V0.11 F4 (FB-18): ROLLBACK.cmd. The previous program back (the one UPGRADE.cmd kept aside), as one step under this folder's engine.lock.
    Returns 0 on success, 2 when there is nothing to roll back, 3 when the bot still runs, 5 when a move failed (undone)."""
    root = os.path.abspath(root); r = _up_rec(root)
    # F4 fix round (FB-18): an upgrade cut by a kill or a power loss in the middle of its swap stays 'moving'; its program kept aside so far is
    # put back the same way (an upgrade of this version holds the folder's engine.lock while it swaps, so the lock below refuses a live one)
    if not r or r.get('status') not in ('done', 'moving'): out('אין שדרוג לחזור ממנו בתיקייה הזו.'); return 2
    keep = os.path.join(root, r.get('kept') or '?')
    if not os.path.isdir(keep): out(f"התוכנה הקודמת ({r.get('kept')}) לא נמצאה."); return 2
    if _safe_up(root) and os.path.isfile(os.path.join(root, MOVED_NOTE)) and not os.path.isfile(os.path.join(root, 'state', 'run.json')):
        out(f'המצב של התיקייה הזו עבר לתיקייה שכתובה ב-{MOVED_NOTE}, והבוט ממשיך שם. החזר אותו קודם משם (בדף "בקרה"), ואז הפעל שוב את ROLLBACK.cmd. שום דבר לא השתנה.'); return 2
    cut_ = r.get('status') == 'moving'
    out(f"חוזר מגרסה {r.get('to')} לגרסה {r.get('from')} בתיקייה {root}." + (' השדרוג נקטע באמצע: התוכנה הקודמת חוזרת שלמה.' if cut_ else '')
        + (' גם המצב מלפני השדרוג חוזר, והמסחר האמיתי ייכבה.' if with_state else ' המצב, המפתחות וההגדרות נשארים כמו שהם.'))
    lv_ = _live_accounts(os.path.join(root, 'state'))
    if lv_ and not with_state:
        out(f"שים לב: המסחר האמיתי דלוק ב-{lv_} חשבונות ונשאר דלוק. בגרסה {r.get('from')} אין את התיקונים של נתיב הכסף שבגרסה {r.get('to')}. "
            'אם אינך בטוח, כבה את המסחר האמיתי בדף החשבון לפני שתפעיל את הבוט, או חזור עם --with-state (המסחר האמיתי ייכבה).')
    if not yes:
        a = input('להמשיך? הקלד y ולחץ Enter (Continue? type y): ').strip().lower()
        if a not in ('כן', 'yes', 'y', 'ken'): out('בוטל.'); return 1
    r0 = (stop or stop_running)(root, out, wait_s) if (stop or wait_s) else None
    if r0 is False: out('הבוט בתיקייה הזו עדיין רץ. סגור את החלון שלו ונסה שוב.'); return 3
    why = source_alive(root, confirmed=r0 is True, probe=_retry_on(root)) if _safe_move(root) else None
    if why: out(f'הבוט בתיקייה הזו כנראה עדיין רץ ({ALIVE_HE.get(why, why)}). סגור את החלון שלו ונסה שוב.'); return 3
    ILK = _ilk(); lk = None
    # this folder's engine.lock while the program moves (an engine started in the middle waits and ends with 3); a process that already
    # holds a lock (not ROLLBACK.cmd's own) neither takes nor releases one here
    if ILK is not None and ILK.on(root) and getattr(ILK, 'HELD', [None])[0] is None:
        lk = ILK.acquire(root, wait_s=0)
        if lk is None: out(f'הבוט בתיקייה הזו כנראה עדיין רץ ({ALIVE_HE["lock"]}). סגור את החלון שלו ונסה שוב.'); return 3
    try:
        stamp = time.strftime('%Y%m%d_%H%M%S')
        # (an upgrade that was cut: the guardian that runs is the one of the program that comes back; it goes on)
        if _safe_up(root) and not cut_:
            if stop_guardian(root, GUARD_WAIT_UP_S, out) is False: out('  השומר (guardian) עדיין רץ. החזרה ממשיכה; הפעל את המחשב מחדש אחריה, כדי שהשומר של הגרסה הקודמת יעלה.')
            conf_plain(root, r.get('from'), out)
            if vkey(r.get('from') or '0') < vkey('0.11'): _good_drop(root)          # (V0.10 does not refresh it: months later it would stand for settings the owner changed since)
        if _safe_up(root): guardian_clean(root, lock=False)
        # F4 fix round (FB-18): --with-state prepares the state from before the upgrade FIRST, in a folder of its own with real money already
        # off, and turns real money off in the current state too, before anything moves: a failure (a full disk: the old state needs its own
        # space) leaves everything as it was, and a kill or a closed window at any later moment leaves real money off. Until this round the
        # current state moved aside and the old one was extracted straight into state/, and real money was turned off last: a failure in the
        # middle left the old books with real money on (and the record still 'done').
        stage_ = None; off_now = 0
        if with_state and r.get('state_zip') and os.path.isfile(os.path.join(root, r['state_zip'])):
            stage_ = os.path.join(root, f"state_restore_{stamp}")
            try:
                import zipfile
                os.makedirs(stage_)
                with zipfile.ZipFile(os.path.join(root, r['state_zip'])) as z:
                    for m in z.namelist():
                        if m.startswith('state/') and '..' not in m: z.extract(m, stage_)
                if not os.path.isdir(os.path.join(stage_, 'state')): os.makedirs(os.path.join(stage_, 'state'))
                for f in ('port.txt', 'token.txt'):
                    if os.path.isfile(os.path.join(root, 'state', f)): shutil.copy2(os.path.join(root, 'state', f), os.path.join(stage_, 'state', f))
                off_new = turn_live_off(os.path.join(stage_, 'state'))
                if _live_accounts(os.path.join(stage_, 'state')): raise RuntimeError('המסחר האמיתי לא כובה במצב הקודם')
            except Exception as e:
                shutil.rmtree(stage_, ignore_errors=True)
                out(f'הכנת המצב מלפני השדרוג נכשלה ({type(e).__name__}: {e}); לא שונה דבר (התוכנה, המצב והמסחר האמיתי כמו שהיו).'); return 5
            if os.path.isdir(os.path.join(root, 'state')): off_now = turn_live_off(os.path.join(root, 'state'))
        aside = os.path.join(root, f"app_rolledback_{r.get('to')}_{stamp}"); os.makedirs(aside, exist_ok=True)
        moved = []
        try:
            for d in sorted(os.listdir(keep)):
                k_ = os.path.join(keep, d); a = os.path.join(root, d)
                if os.path.isdir(k_):
                    if os.path.exists(a): os.replace(a, os.path.join(aside, d)); moved.append((a, os.path.join(aside, d)))
                    os.replace(k_, a); moved.append((k_, a))
                elif d in PROGRAM_FILES:
                    # F4 fix round (FB-18): ROLLBACK.cmd is the file running this; it stays (it checks the program in place for --rollback)
                    if d == 'ROLLBACK.cmd': continue
                    if os.path.exists(a): shutil.copy2(a, os.path.join(aside, d))
                    shutil.copy2(k_, a)
            # MB1B fix round: a program folder the upgrade added (the previous install had none: tools/) goes aside with the new program
            for d in r.get('added') or ():
                a = os.path.join(root, d)
                if d in PROGRAM_TOOLS and os.path.isdir(a) and not os.path.exists(os.path.join(aside, d)): os.replace(a, os.path.join(aside, d)); moved.append((a, os.path.join(aside, d)))
        except Exception as e:
            for a_, b_ in reversed(moved):
                try:
                    if os.path.exists(b_) and not os.path.exists(a_): os.replace(b_, a_)
                except Exception: pass
            for d in os.listdir(aside):
                if d in PROGRAM_FILES:
                    try: shutil.copy2(os.path.join(aside, d), os.path.join(root, d))
                    except Exception: pass
            if stage_: shutil.rmtree(stage_, ignore_errors=True)
            out(f'החזרה נכשלה באמצע ({type(e).__name__}: {e}); הכול הוחזר למצב שלפניה.' + (f' המסחר האמיתי כובה ב-{off_now} חשבונות (הפעל אותו מחדש בדף אם תרצה).' if off_now else '')); return 5
        st_note = None
        if stage_:
            # the swap of the two state folders: two renames in the same folder (no space needed); a failure between them is undone
            sa = os.path.join(root, f"state_after_{r.get('to')}_{stamp}"); cur_ = os.path.join(root, 'state')
            had_ = os.path.isdir(cur_)
            try:
                if had_: os.replace(cur_, sa)
                os.replace(os.path.join(stage_, 'state'), cur_)
            except Exception as e:
                if had_ and os.path.isdir(sa) and not os.path.exists(cur_):
                    try: os.replace(sa, cur_)
                    except Exception: pass
                out(f'התוכנה הקודמת חזרה, אבל המצב מלפני השדרוג לא הוחלף ({type(e).__name__}: {e}); המצב הנוכחי נשאר, והמסחר האמיתי בו כובה.')
                st_note = 'המצב הנוכחי נשאר (המסחר האמיתי כובה)'; sa = None
            shutil.rmtree(stage_, ignore_errors=True)
            if _safe_up(root): guardian_clean(root)          # (the lock and the request of the day of the backup)
            if sa: st_note = f'המצב מלפני השדרוג הוחזר (הנוכחי נשמר ב-{os.path.basename(sa)}); המסחר האמיתי כבוי'
        prev_ = r.pop('prev', None)
        if cut_ and prev_: _up_save(root, prev_)          # V0.11 (release check): a second run of the same upgrade that was cut: the first one can still be undone
        else:
            r.update(status='rolled_back', rolled_back_at=time.strftime('%Y-%m-%d %H:%M:%S'), aside=os.path.basename(aside), with_state=bool(with_state), cut=cut_ or None); _up_save(root, r)
            if _safe_up(root): ops_back(root, r.get('from'), out)
        try: record_install(root, rolled_back_from=r.get('to'))          # F4 fix round: a way back, not an upgrade
        except Exception: pass
    finally:
        if lk is not None and ILK is not None and lk != getattr(ILK, 'UNAVAILABLE', object()):
            try: ILK.release()                          # only the lock taken above
            except Exception: pass
    out(f"הושלם: הגרסה {r.get('from')} חזרה. התוכנה של {r.get('to')} נשמרה ב-{os.path.basename(aside)}." + (' ' + st_note if st_note else '') + ' הפעל את START_WINDOWS.cmd.')
    return 0


def upgrade_in_place(new_root, old_root, yes=False, out=print):
    """Copies this version's program over an older install. Keeps state, data, learn, secrets, config.json."""
    new_root = os.path.abspath(new_root); old_root = os.path.abspath(old_root)
    if new_root == old_root: out('זו אותה תיקייה.'); return 2
    if _cut(old_root):      # V0.11 (release check): an upgrade cut in the middle is undone first; until now the folder had no program UPGRADE.cmd could see, or the way back was lost
        rc = rollback(old_root, yes=yes, out=out)
        if rc: return rc
    vo, vn = version_of(old_root), version_of(new_root)
    if vo is None: out(f'לא נמצא בוט בתיקייה: {old_root}'); return 2
    if vkey(vo) > vkey(vn): out(f'בתיקייה ההיא גרסה חדשה יותר ({vo}) מזו ({vn}). לא משדרג אחורה.'); return 2
    out(f'משדרג את {old_root}\n  מגרסה {vo} לגרסה {vn}. נשמרים: state, data, learn, secrets, config.json.')
    if not yes:
        a = input('להמשיך? הקלד y ולחץ Enter (Continue? type y): ').strip().lower()
        if a not in ('כן', 'yes', 'y', 'ken'): out('בוטל.'); return 1
    r0 = stop_running(old_root, out)
    if r0 is False: out('הבוט הישן עדיין רץ. סגור את החלון שלו ונסה שוב.'); return 3
    if _safe_move(old_root):      # V0.11 (continuity.safe_move): a bot that did not answer may still run (busy): its program is not replaced under it
        why = source_alive(old_root, confirmed=r0 is True, probe=_retry_on(old_root))
        if why: out(f'הבוט הישן כנראה עדיין רץ ({ALIVE_HE.get(why, why)}). סגור את החלון שלו ונסה שוב.'); return 3
    su_ = _safe_up(old_root); stamp_ = time.strftime('%Y%m%d_%H%M%S'); bk_ = None
    if su_:      # V0.11 F4 (FB-18): the state first; without a good backup nothing is changed
        bk_ = backup_state_first(old_root, vo, out, stamp_)
        if not bk_.get('ok'): out(f"  הגיבוי של המצב לפני השדרוג נכשל ({bk_.get('error')}). לא שודרג דבר."); return 4
        out(f"  המצב גובה לפני השדרוג: {bk_['path']} ({bk_['files']} קבצים, {bk_['mb']}MB, נפתח ונבדק).")
    hl_ = _swap_hold(old_root) if su_ else None          # F4 fix round (FB-18): the folder's engine.lock while its program is swapped
    if hl_ is False: out(f'הבוט הישן כנראה עדיין רץ ({ALIVE_HE["lock"]}). סגור את החלון שלו ונסה שוב.'); return 3
    try: return _upgrade_swap(new_root, old_root, vo, vn, su_, stamp_, bk_, out)
    finally: _swap_free(hl_)


def _swap_hold(root):
    """V0.11 F4 fix round (FB-18): this process holds the folder's engine.lock while UPGRADE.cmd swaps its program, so ROLLBACK.cmd (which
    takes the lock) never undoes an upgrade that is still running, and can put back one a kill or a power loss cut ('moving'). The lock file is
    made when the folder has none (a version before V0.11). Returns the held file, None when no lock applies (startup_lock off, the lock
    cannot be used here), or False when an engine holds it now."""
    ILK = _ilk()
    if ILK is None or not ILK.on(root): return None
    try: open(os.path.join(root, ILK.LOCK_NAME), 'a').close()
    except OSError: return None
    fh = ILK.hold(root)
    if fh is None: return False
    return None if fh == ILK.UNAVAILABLE else fh


def _swap_free(fh):
    if fh:
        ILK = _ilk()
        if ILK is not None:
            try: ILK.free(fh)
            except Exception: pass


def _upgrade_swap(new_root, old_root, vo, vn, su_, stamp_, bk_, out):
    """the program swap of upgrade_in_place (F4 fix round: its own function, run while the folder's lock is held)"""
    keep = os.path.join(old_root, f'app_before_{vo}_{time.strftime("%Y%m%d_%H%M")}'); os.makedirs(keep, exist_ok=True)
    # V0.11 (release check): UPGRADE.cmd run a second time (the same version over itself): the way back stays the one to the version before
    back_ = _up_rec(old_root) if su_ else None          # the way back that stands now: it stays when this upgrade fails or is cut
    if not (back_ and back_.get('status') == 'done' and back_.get('to') == vo and os.path.isdir(os.path.join(old_root, back_.get('kept') or '?'))): back_ = None
    prev_ = back_ if back_ and vkey(vo) == vkey(vn) and vkey(back_.get('from') or vn) < vkey(vn) else None
    if su_: _up_save(old_root, {'from': vo, 'to': vn, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'kept': os.path.basename(keep), 'state_zip': bk_['path'], 'status': 'moving', **({'prev': back_} if back_ else {})})
    moved_ = []; copied_ = []; added_ = []; mv_ = os.replace if su_ else shutil.move          # (a rename or an error: when Windows refuses the rename, shutil.move copies and then deletes, and stops half way at a file that is open)
    try:
        for d in program_dirs(old_root):
            a = os.path.join(old_root, d)
            if os.path.exists(a): mv_(a, os.path.join(keep, d)); moved_.append((a, os.path.join(keep, d)))
            elif d in PROGRAM_TOOLS and os.path.exists(os.path.join(new_root, d)): added_.append(d)      # new to this install (MB1B fix round)
            if os.path.exists(os.path.join(new_root, d)): copied_.append(a); shutil.copytree(os.path.join(new_root, d), a, ignore=shutil.ignore_patterns('__pycache__'))          # (noted first: a copy that stops in the middle goes too)
        for d in sorted(x for x in os.listdir(new_root) if x.startswith('research_') and os.path.isdir(os.path.join(new_root, x))):   # 9.4: the research folders too
            a = os.path.join(old_root, d)                                   # (until 9.3 they were not copied, so the registry could not open the new result files)
            if os.path.exists(a): mv_(a, os.path.join(keep, d)); moved_.append((a, os.path.join(keep, d)))
            copied_.append(a); shutil.copytree(os.path.join(new_root, d), a, ignore=shutil.ignore_patterns('__pycache__'))
        for f in PROGRAM_FILES:
            a = os.path.join(new_root, f)
            if os.path.exists(a):
                if os.path.exists(os.path.join(old_root, f)): shutil.copy2(os.path.join(old_root, f), os.path.join(keep, f))
                elif su_: copied_.append(os.path.join(old_root, f))
                shutil.copy2(a, os.path.join(old_root, f))
    except Exception as e:
        if not su_: raise
        if not _swap_undo(old_root, keep, moved_, copied_, out):                 # V0.11 F4 (FB-18): never half of each version
            out(f'  השדרוג נכשל באמצע ({type(e).__name__}: {e}), והתוכנה הקודמת עוד לא הוחזרה שלמה (קובץ תפוס?). סגור חלונות פתוחים של התיקייה והפעל שוב את UPGRADE.cmd: הוא יחזיר אותה וישדרג. המצב לא השתנה.'); return 5
        _up_save(old_root, back_ or {'from': vo, 'to': vn, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'kept': os.path.basename(keep), 'state_zip': bk_['path'], 'status': 'failed', 'error': f'{type(e).__name__}: {e}'[:200]})
        out(f'  השדרוג נכשל באמצע ({type(e).__name__}: {e}); התוכנה הקודמת הוחזרה והמצב לא השתנה.'); return 5
    # config.json: new keys from config.example.json are added with their defaults; the user's values are kept
    try:
        cp = os.path.join(old_root, 'config.json'); c = json.load(open(cp, encoding='utf-8')); ex = json.load(open(os.path.join(new_root, 'config.example.json'), encoding='utf-8'))
        added = [k for k in ex if k not in c]
        for k in added: c[k] = ex[k]
        if added:
            if su_:      # V0.11 F4 (FB-18): a copy of the one before, and the new one written atomically
                shutil.copy2(cp, os.path.join(old_root, UPG_DIR, f'config_before_{vo}_{stamp_}.json')); _wjson(cp, c, True, ensure_ascii=False, indent=1)
            else: json.dump(c, open(cp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            out('  הגדרות חדשות נוספו ל-config.json: ' + ', '.join(added))
    except Exception: pass
    record_install(old_root, upgraded_from=vo)
    if su_:
        r_ = _up_rec(old_root) or {}; r_.update(status='done', done_at=time.strftime('%Y-%m-%d %H:%M:%S'), by=new_root, **({'added': added_} if added_ else {}))
        r_.pop('prev', None)
        if prev_: r_ = dict(prev_, again=time.strftime('%Y-%m-%d %H:%M:%S'), by=new_root)
        _up_save(old_root, r_)
        try: open(os.path.join(old_root, 'state', 'guardian.swap'), 'w', encoding='utf-8').write(vn)          # the guardian of the version before runs until the new one starts and takes its place (guardian._lock)
        except OSError: pass
        out(f"  חזרה לגרסה {r_.get('from')} אם צריך: לחיצה כפולה על ROLLBACK.cmd שבתיקייה {old_root} (לא בתיקייה שממנה שדרגת).")
    out(f'הושלם. התוכנה הקודמת נשמרה ב-{os.path.basename(keep)}. מעכשיו הבוט רץ מהתיקייה הזו, והפעלתו היא עם START_WINDOWS.cmd שבה:\n  {old_root}')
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


# ---- V0.11 (stage 0, S0-23: continuity.safe_move, default on): a source is moved only when nothing says its bot still runs, and the move
# is one transaction. Until V0.10 stop_running() returned None ('was not running') both when port.txt was missing and when a 2 s ping got no
# answer, and auto_continue then moved state, data, learn, secrets and config.json from under a bot that was running but busy (it kept
# trading with its keys in memory beside the new one); a rename that failed in the middle (Windows: a file open in learn/) left some parts
# here and some there, with no record and no way back. Now: (1) source_alive() asks the source's engine.lock (V0.11 and later), its port
# (a busy bot still accepts connections) and its heartbeat (younger than RUNNING_S), unless the stop was confirmed; (2) the parts move in
# two phases with a journal at this folder's root (continue_tx.json, outside every moved folder): the whole plan is written first, then
# one rename per part (never shutil.move's copy-then-delete), each recorded; any error undoes every step from what is on the disk, and a
# journal left 'moving' by a crash or a power cut is undone at the next start (recover_tx, called by the engine right after its folder
# lock). Off (config.json "continuity": {"safe_move": false}): V0.10 (the shutil.move loop, no liveness check, no journal).
TX_FILE = 'continue_tx.json'
REQUIRE_STOPPED = False          # set by the engine when another bot holds the computer-wide guard: only a confirmed stop may move
STOP_TOL_S = 5.                  # a source's files written this long after the page's confirmed stop: it ran again
CONFIRM_WAIT_S = 30.             # after a confirmed stop: how long the source's lock and port get to go free
GUARD_WAIT_S = 60.               # REQUIRE_STOPPED: how long the computer-wide guard gets to go free
# V0.11 fix round (S0-23, continuity.pending_retry, default on; off = the round before): (1) a port that answers HTTP at once and not as
# this bot (404, or 200 without the bot's name) is another program's that took the port since: it no longer keeps a continue pending for
# good, and the page's stop check no longer fails on it (a busy bot accepts the connection and does not answer in time: still 'port');
# (2) a continue that waits only because the earlier bot, which confirmed its stop, has not let go of its lock, port or the computer-wide
# guard in time is staged for the next start too (until now only a fresh heartbeat was; this folder then started on its own for good);
# (3) such an automatic retry (staged by the bot, not on the page) is dropped, and the page asks, once this folder has keys of its own: it
# began on its own since, and its live state is not set aside under it by a continue nobody asked for again.
FOREIGN_HTTP = (404,)
ALIVE_HE = {'lock': 'המנוע שלו עדיין פעיל בתיקייה ההיא', 'port': 'הפורט שלו עדיין מקבל חיבורים', 'heartbeat': 'הוא פעל בדקות האחרונות',
            'unconfirmed': 'בוט אחר רץ במחשב, ולא אושר שהבוט ההוא נעצר', 'guard': 'בוט אחר עדיין רץ במחשב'}


def _cont_cfg(home, key, default=True):
    """continuity.<key> of that folder: config.json, else config.example.json (read before config.json exists, as continue_on)"""
    for f in ('config.json', 'config.example.json'):
        try:
            v = (json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get(key, default)
            return default if v is None else v
        except Exception: continue
    return default


def _safe_move(home): return _cont_cfg(home, 'safe_move', True) is not False


def _retry_on(home):
    """continuity.pending_retry of that folder (the fix round's (1)-(3) above); only with continuity.safe_move"""
    return bool(home) and _safe_move(home) and _cont_cfg(home, 'pending_retry', True) is not False


def _ilk():
    """instlock (stdlib only), also when UPGRADE.cmd runs this file with python -I (the app folder is not on the import path there)"""
    try:
        import instlock; return instlock
    except ImportError: pass
    try:
        d = os.path.dirname(os.path.abspath(__file__))
        if d not in sys.path: sys.path.append(d)
        import instlock; return instlock
    except Exception: return None


def _port(folder):
    try: return int(open(os.path.join(folder, 'state', 'port.txt')).read().strip())
    except Exception: return None


def _tcp_state(port, timeout=5.):
    """'open' (something accepts connections: a running bot, even a busy one), 'refused' (nothing listens), 'unknown'"""
    import socket
    try:
        s = socket.create_connection(('127.0.0.1', int(port)), timeout=timeout); s.close(); return 'open'
    except ConnectionRefusedError: return 'refused'
    except Exception: return 'unknown'


def _http_foreign(port, timeout=3.):
    """continuity.pending_retry (1): True when that port answers HTTP within the timeout and the answer is not this bot's ping (404, or 200
    without 'BTC_Bot_Live'): another program took the port. False when it may be the bot: no answer in time (a busy bot), the bot's own
    answer, its guard's 403 or an error page."""
    import http.client
    try:
        c = http.client.HTTPConnection('127.0.0.1', int(port), timeout=timeout); c.request('GET', '/api/ping'); r = c.getresponse(); b = r.read(5000); c.close()
    except Exception: return False
    return r.status in FOREIGN_HTTP or (r.status == 200 and b'BTC_Bot_Live' not in b)


def _port_st(port, timeout=5., probe=False):
    """_tcp_state; probe (continuity.pending_retry): an open port that another program answers on is 'foreign' (it says nothing of the bot)"""
    st = _tcp_state(port, timeout)
    if st == 'open' and probe and _http_foreign(port): return 'foreign'
    return st


def source_alive(src, now=None, confirmed=False, probe=False):
    """V0.11: None when nothing says the source's bot still runs; otherwise the reason: 'lock' (its engine.lock is held: V0.11 and later),
    'port' (its port accepts connections: running, maybe too busy to answer the ping), 'heartbeat' (it wrote its heartbeat less than
    RUNNING_S ago). A free engine.lock is the answer only when that folder takes its lock (engine_safety.startup_lock there); the port is
    checked in every case. confirmed (stop_running returned True now, or the page's confirmed stop): the lock and the port get 30 s to
    go free, and the heartbeat is not asked. probe (fix round, continuity.pending_retry of the folder that asks): a port another program
    answers on is not the bot's."""
    ILK = _ilk(); now = now or time.time()
    h = ILK.held(src) if ILK is not None else None
    if h is True:
        if not (confirmed and ILK.wait_free(src, CONFIRM_WAIT_S)): return 'lock'
        h = False
    p = _port(src)
    if p:
        t0 = time.time(); st = _port_st(p, probe=probe)
        while st == 'open' and confirmed and time.time() - t0 < CONFIRM_WAIT_S: time.sleep(1.); st = _port_st(p, probe=probe)
        if st == 'open': return 'port'
    if h is False and ILK is not None and ILK.on(src): return None
    if confirmed: return None
    hb = os.path.join(src, 'state', 'heartbeat.csv')
    if os.path.exists(hb) and now - os.path.getmtime(hb) <= RUNNING_S: return 'heartbeat'
    return None


def stop_confirmed(src, r, home=None):
    """V0.11: the page's continue: is the earlier bot stopped for sure? stop_running said so (True), or it did not answer (None) and
    nothing says it runs: its engine.lock is not held and its port does not accept connections. Kept with the staged continue.
    home (fix round): the folder that asks; with its continuity.pending_retry a port another program answers on does not count."""
    if r is True: return True
    if r is False: return False
    ILK = _ilk()
    if ILK is not None and ILK.held(src) is True: return False
    p = _port(src)
    return not (p and _port_st(p, probe=_retry_on(home)) == 'open')


def _staged_confirmed(src, staged, now=None, probe=False):
    """the page's confirmed stop (continue_from.json stopped/stopped_t) still holds: younger than RUNNING_S, and the source did not run
    since (its heartbeat, run.json, port.txt, token.txt, install.json and its state folder unchanged, its port not accepting connections)"""
    now = now or time.time()
    if not staged or staged.get('stopped') is not True: return False
    try: t = float(staged.get('stopped_t') or 0)
    except Exception: return False
    if not t or now - t >= RUNNING_S: return False
    sd = os.path.join(src, 'state')
    for p in [sd] + [os.path.join(sd, f) for f in ('heartbeat.csv', 'run.json', 'port.txt', 'token.txt', 'install.json')]:
        try:
            if os.path.exists(p) and os.path.getmtime(p) > t + STOP_TOL_S: return False
        except OSError: return False
    p = _port(src)
    return not (p and _port_st(p, 2., probe=probe) == 'open')


def _may_move(src, r, staged, probe=False):
    """None: the source's parts may move now; otherwise the reason it may still run (auto_continue then moves nothing: pending)"""
    now = time.time(); confirmed = r is True or _staged_confirmed(src, staged, now, probe=probe)
    if REQUIRE_STOPPED and not confirmed: return 'unconfirmed'
    why = source_alive(src, now=now, confirmed=confirmed, probe=probe)
    if why: return why
    if REQUIRE_STOPPED:          # the earlier bot held the computer-wide guard (9.9.10 and later): its release proves it has exited
        ILK = _ilk()
        if ILK is not None and not ILK.guard_wait(GUARD_WAIT_S): return 'guard'
    return None


def _hold_src(src):
    """fix round (S0-23, continuity.safe_move): the source's engine.lock for the whole move ('busy': an engine started there since the
    check; otherwise the held file, or UNAVAILABLE for a source without a lock file: a version before V0.11 never takes it)"""
    ILK = _ilk()
    if ILK is None or not hasattr(ILK, 'hold'): return None
    h = ILK.hold(src)
    return 'busy' if h is None else h


def _free_src(h):
    ILK = _ilk()
    if ILK is not None and hasattr(ILK, 'free') and h not in (None, 'busy'): ILK.free(h)


def _tx_write(home, tx):
    p = os.path.join(home, TX_FILE); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(tx, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)


def _empty_tree(p):
    """a folder with no file anywhere inside (what the engine's start makes: state/, learn/, data/historical, data/updates)"""
    if not os.path.isdir(p) or os.path.islink(p): return False
    for _, _, fs in os.walk(p):
        if fs: return False
    return True


def _rm_empty_tree(p):
    for r, ds, fs in os.walk(p, topdown=False):
        os.rmdir(r)


def _tx_save(home, tx):
    """fix round: _tx_write that never raises (False when the journal could not be written: a full disk)"""
    try: _tx_write(home, tx); return True
    except OSError: return False


def _rollback(home, tx, log=print):
    """The plan undone from what is on the disk, last step first (not only the steps recorded: a power cut can fall between a rename and
    its record), and safe to run again: where b is there, a is not (or a is only an empty folder the start made), b goes back to a.
    Fix round: a step (a -> b) whose b was to be set aside first by an earlier step (b -> y) was not done when y is not there: b is still
    this folder's own (its keys, its learn/), and it stays, also when a is an empty folder (every keyless folder has an empty secrets/,
    LiveBot makes it; quarantine_keys leaves one too). Until this round such a b went to the earlier folder when a rename failed or a crash
    came before that step: this folder lost its keys, and the earlier folder got them.
    'rolled_back' only when every path the plan started from is there again; otherwise 'rollback_incomplete' with the paths (recover_tx
    tries again at the next start). The renames back come first: a journal that cannot be written (a full disk) stops none of them."""
    bad = []; plan = [tuple(s) for s in (tx.get('plan') or [])]
    for j in range(len(plan) - 1, -1, -1):
        a, b = plan[j]
        try:
            if not os.path.exists(b): continue
            if any(x == b and not os.path.exists(y) for x, y in plan[:j]): continue      # b's own copy was never set aside: not done
            if os.path.exists(a):
                if not _empty_tree(a): continue                 # this step was not done: a is still in place
                _rm_empty_tree(a)
            os.rename(b, a)
        except OSError as e: bad.append(f'{b}: {type(e).__name__}')
    miss = [a for a, b in plan if not os.path.exists(a)]
    tx.update(status='rolled_back' if not (bad or miss) else 'rollback_incomplete', rollback_errors=bad, missing=miss, rolled_at=time.strftime('%Y-%m-%d %H:%M:%S'))
    if not _tx_save(home, tx): log('continue journal could not be written', TX_FILE)
    log('continue rolled back', json.dumps(dict(status=tx['status'], errors=bad, missing=miss), ensure_ascii=False))
    return not (bad or miss)


UNDONE = ('moving', 'rollback_incomplete')      # a journal in these states is a move not (fully) undone yet


def recover_tx(home, log=print, min_age_s=0):
    """At start, right after the engine's folder lock and before anything reads state: a move (continue or move back) that a crash or a
    power cut stopped in the middle is undone. min_age_s: a journal younger than that is left alone (a start without the folder lock).
    Fix round: a rollback that did not finish ('rollback_incomplete': a file open at the time) is tried again too (it is safe to repeat)."""
    p = os.path.join(home, TX_FILE)
    try: tx = json.load(open(p, encoding='utf-8'))
    except Exception: return None
    if not isinstance(tx, dict) or tx.get('status') not in UNDONE: return None
    if min_age_s and time.time() - float(tx.get('t') or 0) < min_age_s: return dict(ok=False, recovered=False, why='recent')
    ok = _rollback(home, tx, log); return dict(ok=ok, recovered=True, status=tx['status'], missing=tx.get('missing'))


def _tx_run(home, steps, log=print, kind='continue', src=None):
    """phase 1: the whole plan, flushed to the disk; phase 2: one os.rename per step (never a copy and delete), each recorded before the
    next. Any error: the plan is undone (_rollback). Returns dict(ok) or dict(ok=False, error, errno, status).
    Fix round: (1) a journal of an earlier move that is not undone ('moving', 'rollback_incomplete') is kept, and nothing moves on top of it
    (status 'blocked'; recover_tx undoes it at the next start); until this round the new plan overwrote its record; (2) the plan is checked
    first: every part is there and no target is (unless an earlier step sets it aside), or nothing starts; (3) a journal that cannot be
    written (a full disk) never leaves a split: before any rename nothing moves, after one every step is undone at once (until this round
    the error went out of auto_continue with the parts split until the next start)."""
    import errno as _en
    p = os.path.join(home, TX_FILE)
    try: old = json.load(open(p, encoding='utf-8'))
    except Exception: old = None
    if isinstance(old, dict) and old.get('status') in UNDONE:
        return dict(ok=False, status='blocked', error=f"{TX_FILE}: an earlier move is not undone ({old.get('status')}): {', '.join(str(x) for x in (old.get('missing') or []))}"[:300])
    gone = set()
    for a, b in steps:
        if not os.path.exists(a) or (os.path.exists(b) and b not in gone):
            return dict(ok=False, status='not_started', error=f'{b if os.path.exists(a) else a}: ' + ('already there' if os.path.exists(a) else 'missing'))
        gone.add(a)
    tx = dict(status='moving', kind=kind, src=os.path.abspath(src) if src else None, at=time.strftime('%Y-%m-%d %H:%M:%S'), t=time.time(), plan=[list(s) for s in steps], done=[])
    try: _tx_write(home, tx)
    except OSError as e:
        try: os.remove(p + '.tmp')
        except OSError: pass
        return dict(ok=False, status='not_started', error=f'{TX_FILE}: {type(e).__name__}: {e}'[:300])
    for a, b in steps:
        try:
            if os.path.exists(b): raise FileExistsError(_en.EEXIST, 'already there', b)
            os.rename(a, b)
        except OSError as e:
            xd = getattr(e, 'errno', None) == _en.EXDEV or getattr(e, 'winerror', None) == 17       # another drive: a rename cannot move it
            tx.update(error=f'{a}: {type(e).__name__}: {e}'[:300], exdev=xd); _tx_save(home, tx); _rollback(home, tx, log)
            return dict(ok=False, error=tx['error'], exdev=xd, status=tx['status'])
        tx['done'].append([a, b])
        if not _tx_save(home, tx):             # the step is on the disk and not in the journal: undone now, not left split
            tx.update(error=f'{TX_FILE}: could not be written after {b}'[:300], exdev=False); _rollback(home, tx, log)
            return dict(ok=False, error=tx['error'], exdev=False, status=tx['status'])
    tx['status'] = 'done'
    if not _tx_save(home, tx):
        try: os.remove(p)                      # every part moved: no journal says the same as 'done' to recover_tx
        except OSError:
            tx.update(status='moving', error=f'{TX_FILE}: could not be closed'); _rollback(home, tx, log)
            return dict(ok=False, error=tx['error'], exdev=False, status=tx['status'])
    return dict(ok=True)


def _tx_end(home):
    try: os.remove(os.path.join(home, TX_FILE))
    except OSError: pass


def _move_failed_he(mv):
    if mv.get('status') == 'blocked':
        return ('העברה קודמת לא הוחזרה עד הסוף (continue_tx.json בתיקייה הזו), ולכן שום דבר לא הועבר עכשיו. הבוט ינסה להחזיר אותה בהפעלה הבאה; '
                'אם זה לא מצליח, סגור את החלונות של שתי התיקיות והפעל שוב. ' + str(mv.get('error') or '')[:160])
    if mv.get('status') == 'not_started':
        return 'שום דבר לא הועבר: ' + str(mv.get('error') or '')[:200]
    if mv.get('exdev'): return ('התיקייה החדשה נמצאת בכונן אחר מהתיקייה הקודמת, ולכן אי אפשר להעביר אליה (רק להעתיק). שום דבר לא הועבר. העבר את התיקייה החדשה '
                                'לאותו כונן (ליד הקודמת) והפעל אותה שוב.')
    return ('ההעברה נכשלה באמצע והוחזרה כולה למקומה (' + ('הכול חזר' if mv.get('status') == 'rolled_back' else 'לא הכול חזר: ראה continue_tx.json') + '). '
            'כנראה קובץ פתוח בתיקייה הקודמת: סגור את החלונות שלה ונסה שוב. ' + str(mv.get('error') or '')[:160])


def handoff_pending(home):
    """V0.11 (S0-22): this start may need another bot on this computer to stop first (the V0.03 flow: the new folder stops the old bot and
    continues it), so a computer-wide guard held by another bot does not end it at once: a continue is staged, or the automatic continue
    is on and this folder has no state of its own yet."""
    return continue_staged(home) or (continue_on(home) and not os.path.exists(os.path.join(home, 'state', 'run.json')))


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


def stage_continue(home, src, back_first=False, stopped=None, auto=False):
    """back_first (V0.08): this folder already continued another one; its state goes back there first, then `src` is continued.
    stopped (V0.11, continuity.safe_move): the page stopped the earlier bot for sure (stop_confirmed); kept with the time, so the restart
    right after it moves the parts without waiting for the earlier bot's heartbeat to age (_staged_confirmed).
    auto (fix round, continuity.pending_retry): staged by the bot itself (a continue that waits), not on the page: auto_retry."""
    p = os.path.join(home, 'state', 'continue_from.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    d_ = dict(src=os.path.abspath(src), version=version_of(src), at=time.strftime('%Y-%m-%d %H:%M:%S'), back_first=bool(back_first))
    if stopped is not None: d_.update(stopped=bool(stopped), stopped_t=time.time())
    if auto: d_['auto_retry'] = True
    _wjson(p, d_, _atomic(home))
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
    if recent: why.append('עוד התקנה פעלה בימים האחרונים: ' + ', '.join(f"{d['folder']} (גרסה {d['version']})" for d in recent[:3]))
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
    An old bot that cannot be stopped: nothing moves, the page asks to close its window (pending). Returns a description, or None.
    V0.11 (continuity.safe_move): an old bot that did not answer is moved only when nothing says it still runs (source_alive), and the
    parts move as one transaction (_tx_run: all of them, or none, also after a crash)."""
    stop = stop or stop_running; safe_ = _safe_move(home); retry_ = _retry_on(home)
    sp = os.path.join(home, 'state', 'continue_from.json'); staged = None
    if os.path.exists(sp):
        try: staged = json.load(open(sp, encoding='utf-8'))
        except Exception: staged = None
    if not staged and os.path.exists(os.path.join(home, 'state', 'run.json')): return None
    if staged:
        src = staged.get('src'); ver = version_of(src) if src else None
        if retry_ and staged.get('auto_retry') and key_fps(home):
            # fix round (continuity.pending_retry (3)): the bot staged this retry itself, and this folder has keys of its own since: it began
            # on its own, so its live state is not set aside by a continue nobody asked for again; the page asks
            try: os.remove(sp)
            except OSError: pass
            log('continue retry dropped: this folder has keys of its own now', src)
            return dict(ok=False, ask=True, src=src, version=ver, why=['בתיקייה הזו יש עכשיו מפתחות משלה, והיא התחילה לפעול לבד מאז שההמשך האוטומטי נדחה'],
                        error='ההמשך האוטומטי מהתיקייה הקודמת בוטל: אם תרצה להמשיך ממנה, לחץ "המשך מכאן" בטבלת ההתקנות.')
        if staged.get('back_first') and os.path.exists(os.path.join(home, 'state', 'continued.json')):
            # V0.08: the folder this one continued gets its state back first, so nothing of it is left aside here under a _before_continue name
            prev = None
            try: prev = json.load(open(os.path.join(home, 'state', 'continued.json'), encoding='utf-8')).get('src')
            except Exception: pass
            if prev and os.path.abspath(prev) != os.path.abspath(src or ''):
                mb = move_back(home, log, stop=stop); log('moved back before continuing another folder', json.dumps(mb, ensure_ascii=False))
                if safe_ and not mb.get('ok'):          # V0.11: nothing of the first folder is left aside here while it may run again
                    return dict(ok=False, pending=True, src=src, version=ver, error='החזרת המצב לתיקייה שהמשכנו ממנה קודם לא הצליחה: ' + str(mb.get('error') or '')[:200])
                if mb.get('ok'):
                    os.makedirs(os.path.join(home, 'state'), exist_ok=True)
                    json.dump(staged, open(sp, 'w', encoding='utf-8'))
    else:
        up_ = upgraded_from_here(home)
        if up_: return dict(ok=False, upgraded=True, src=up_, version=version_of(up_), error=f'התיקייה הזו שימשה רק לשדרוג. הבוט המשודרג נמצא ב-{up_}: הפעל את START_WINDOWS.cmd שם.')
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
    if safe_:
        why = _may_move(src, r, staged, probe=retry_)
        hsrc = None
        if not why:
            hsrc = _hold_src(src)          # fix round: an engine of the source cannot start while its parts move (the check was once, before)
            if hsrc == 'busy': why = 'lock'
        if why:
            # fix round (continuity.pending_retry (2)): also when the earlier bot confirmed its stop and only its lock, port or the guard did not
            # go free in time (until this round only a fresh heartbeat was retried; the folder then started on its own for good)
            retry = bool((why == 'heartbeat' or (retry_ and r is True)) and not staged)
            if retry:      # closed by hand minutes ago: this folder starts on its own now, and the next start continues (staged)
                try: stage_continue(home, src, auto=retry_)
                except Exception: retry = False
            log('continue pending: the earlier bot may still run', why, 'retry at the next start' if retry else '')
            return dict(ok=False, pending=True, src=src, version=ver, alive=why, retry=retry,
                        error='הבוט בתיקייה הקודמת כנראה עדיין רץ (לא ענה, אבל ' + ALIVE_HE.get(why, why) + '), ולכן שום דבר לא הועבר. '
                        + ('ההמשך יתבצע לבד בהפעלה הבאה של הבוט, אחרי שיעברו 15 דקות מהפעם האחרונה שהבוט ההוא פעל, או עכשיו בלחיצה על "המשך מכאן" בטבלת ההתקנות.' if retry and why == 'heartbeat'
                           else 'הבוט ההוא אישר שהוא נעצר: ההמשך יתבצע לבד בהפעלה הבאה של הבוט, או עכשיו בלחיצה על "המשך מכאן" בטבלת ההתקנות.' if retry
                           else 'סגור את החלון שלו ולחץ "המשך מהתיקייה הקודמת" בדף בקרה.'))
        try:
            steps = []
            if os.path.isdir(sh):
                if os.listdir(sh): aside = os.path.join(home, f'state_before_continue_{stamp}'); steps.append((sh, aside))
                else: os.rmdir(sh)
            for d in MOVE:
                a = os.path.join(src, d); b = os.path.join(home, d)
                if not os.path.exists(a): continue
                if os.path.exists(b) and not (d == 'state' and aside): steps.append((b, os.path.join(home, f'{d}_before_continue_{stamp}')))
                steps.append((a, b))
            if _safe_up(home) and os.path.exists(os.path.join(src, 'config.json')): _good_drop(home)          # (this folder's own copy, of settings that are not the owner's)
            mv = _tx_run(home, steps, log, 'continue', src)
        finally: _free_src(hsrc)
        if not mv['ok']: return dict(ok=False, pending=True, src=src, version=ver, rolled_back=mv.get('status') == 'rolled_back', error=_move_failed_he(mv))
        moved = [d for d in MOVE if (os.path.join(src, d), os.path.join(home, d)) in steps]
    else:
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
    if _safe_up(home):          # V0.11 (release check): the guardian's files of the other folder; the copy of its settings came with config.json
        guardian_clean(home)
        if 'config.json' in moved: _good_go(src, home)
    if aside and os.path.exists(os.path.join(aside, 'port.txt')): shutil.copy2(os.path.join(aside, 'port.txt'), os.path.join(home, 'state', 'port.txt'))
    added = _merge_config(home, os.path.join(home, 'config.json')) if 'config.json' in moved else []
    auto = repoint_autostart(src, home)
    note = (f'המצב, הנתונים, הלמידה, המפתחות וההגדרות של התיקייה הזו הועברו ב-{time.strftime("%Y-%m-%d %H:%M")} אל:\n{os.path.abspath(home)}\n'
            f'שם הבוט ממשיך (גרסה {version_of(home)}). כדי להחזיר: python app/upgrade.py --move-back בתיקייה החדשה.\n')
    try: open(os.path.join(src, MOVED_NOTE), 'w', encoding='utf-8').write(note)
    except Exception: pass
    info = dict(ok=True, src=os.path.abspath(src), version=ver, moved=moved, kept_aside=os.path.basename(aside) if aside else None, autostart=auto,
                config_added=added, live_kept=True, at=time.strftime('%Y-%m-%d %H:%M:%S'), idle_days=idle, lineage='known' if known_lineage(ver) else 'foreign')
    try: os.remove(os.path.join(home, MOVED_NOTE))          # V0.11 (release check): state came back to a folder it had left: its guardian works again
    except OSError: pass
    p = os.path.join(home, 'state', 'continued.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(info, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if safe_: _tx_end(home)                       # V0.11: done; the journal is kept only while a move is in the middle (or was undone)
    record_install(home, upgraded_from=ver); log('continued', json.dumps(info, ensure_ascii=False)); return info


def move_back(home, log=print, stop=None):
    """Undo auto_continue: the state goes back to the folder it came from (this bot must be stopped: the command line, or the page's
    button that stages it for the next start)."""
    try: info = json.load(open(os.path.join(home, 'state', 'continued.json'), encoding='utf-8'))
    except Exception: return dict(ok=False, error='התיקייה הזו לא המשיכה תיקייה קודמת')
    src = info.get('src')
    if not src or not os.path.isdir(src): return dict(ok=False, error='התיקייה הקודמת לא נמצאה')
    back = []
    if _safe_move(home):
        # V0.11 (continuity.safe_move): not into a folder whose bot runs again (it was started there after the continue: its fresh state
        # would be set aside under it), and as one transaction (all parts back, or none, also after a crash)
        why = source_alive(src, probe=_retry_on(home))
        hsrc = _hold_src(src) if not why else None      # fix round: its engine cannot start while the parts go back
        if hsrc == 'busy': why = 'lock'
        if why: return dict(ok=False, pending=True, alive=why, error='בתיקייה הקודמת רץ עכשיו בוט (' + ALIVE_HE.get(why, why) + '). סגור את החלון שלו ונסה שוב.')
        try:
            stamp = time.strftime('%Y%m%d_%H%M%S'); steps = []
            for d in info.get('moved') or []:
                a = os.path.join(home, d); b = os.path.join(src, d)
                if not os.path.exists(a): continue
                if os.path.exists(b): steps.append((b, b + f'_before_moveback_{stamp}'))
                steps.append((a, b))
            if _safe_up(home) and 'config.json' in (info.get('moved') or []): conf_plain(home, version_of(src), log); _good_drop(src)
            mv = _tx_run(home, steps, log, 'move_back', src)
        finally: _free_src(hsrc)
        if not mv['ok']: return dict(ok=False, error=_move_failed_he(mv))
        back = [d for d in info.get('moved') or [] if (os.path.join(home, d), os.path.join(src, d)) in steps]
        if _safe_up(src):
            guardian_clean(src)
            if 'config.json' in back: _good_go(home, src) if vkey(version_of(src) or '0') >= vkey('0.11') else (_good_drop(home), _good_drop(src))
        _tx_end(home)
    else:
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
    ap.add_argument('--move-back', action='store_true'); ap.add_argument('--rollback', action='store_true'); ap.add_argument('--with-state', action='store_true')
    a = ap.parse_args(); here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if a.rollback: sys.exit(rollback(here, yes=a.yes, with_state=a.with_state))      # V0.11 F4 (FB-18): ROLLBACK.cmd
    if a.move_back:
        r0 = stop_running(here)
        if r0 is False: print('הבוט בתיקייה הזו עדיין רץ. סגור את החלון שלו ונסה שוב.'); sys.exit(3)
        if _safe_move(here):      # V0.11 (continuity.safe_move): this folder's bot that did not answer may still run (busy)
            why = source_alive(here, confirmed=r0 is True, probe=_retry_on(here))
            if why: print(f'הבוט בתיקייה הזו כנראה עדיין רץ ({ALIVE_HE.get(why, why)}). סגור את החלון שלו ונסה שוב.'); sys.exit(3)
            # fix round: this folder's engine.lock for the whole move back (taken where this folder takes it: engine_safety.startup_lock), as
            # the engine holds it at its start: an engine start of this folder in the middle waits and ends with 3, and does not undo the move
            # (recover_tx) while it runs; a move cut earlier is undone first, as the engine does right after its lock
            ILK = _ilk(); lk = None
            if ILK is not None and ILK.on(here):
                lk = ILK.acquire(here, wait_s=0)
                if lk is None: print(f'הבוט בתיקייה הזו כנראה עדיין רץ ({ALIVE_HE["lock"]}). סגור את החלון שלו ונסה שוב.'); sys.exit(3)
            rec = recover_tx(here, min_age_s=0 if lk is not None and lk != ILK.UNAVAILABLE else 600)
            if rec: print('continue recovery:', json.dumps(rec, ensure_ascii=False))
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
