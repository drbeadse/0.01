"""V0.11, the release check: what a reader who tried the upgrade from V0.10 found, each reproduced and repaired.
1. config.json is edited by hand: a Windows path with single backslashes, a missing comma or Notepad's byte-order mark kept the engine from starting,
   and START_WINDOWS.cmd started it again for ever while nobody managed the account (confload.py).
2. The guardian: after a power cut a lock file seconds old kept the new one from starting at all; after UPGRADE.cmd the one of the version before went
   on from memory; a folder whose state came back had none (guardian._lock, _ended; upgrade.stop_guardian).
3. The upgrade: START_WINDOWS.cmd in the folder that only gave the program moved the state out of the upgraded one; a second run of UPGRADE.cmd lost
   the way back to the version before; after a rollback V0.10 had no Telegram (secrets/ops.json).
Each check fails on the code before; the switches off give V0.10. Throwaway folders, invented values: no internet, no keys, no orders."""
import os, sys, json, time, subprocess, tempfile, threading, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ.pop('BOT_NO_CONTINUE', None)
import eng993 as EG
from eng993 import check
import upgrade as UPG, confload as CFL, guardian as GD


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1200:])


def tmp(p='rel_'):
    d = tempfile.mkdtemp(prefix=p); EG.HOMES.append(d); return d


def wr(p, s, enc='utf-8'):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f: f.write(s.encode(enc) if isinstance(s, str) else s)
    return p


def rd(p):
    with open(p, encoding='utf-8') as f: return f.read()


def try_(f):
    try: return f()
    except Exception as e: return f'raised {type(e).__name__}'


# ================================================================ 1. config.json
def conf_file():
    d = tmp(); p = f'{d}/config.json'; k = f'{d}/{CFL.KEEP}'; ok = {'port': 8765, 'live': {'cap': 40}, 'backup': {'offsite_dir': ''}}
    wr(p, json.dumps(ok)); a = CFL.load(p, k); first = os.path.exists(k) and json.loads(rd(k)) == ok; m0 = os.stat(k).st_mtime_ns if first else 0
    time.sleep(.02); b = CFL.load(p, k)
    check('C1. a good config.json is read as it is, without a note, and kept as the last good copy; the same settings again do not write the copy again',
          a == (ok, None) and first and b == (ok, None) and os.stat(k).st_mtime_ns == m0, (a, first, b))
    R = {}
    for nm, path in (('Backup', 'D:\\Backup'), ('hebrew', 'D:\\גיבוי\\בוט'), ('users', 'C:\\users\\me'), ('small b', 'D:\\backup\\new'), ('doubled', None)):
        t = '{"port": 8765, "backup": {"offsite_dir": "' + (path if path else 'D:\\\\Backup\\\\x') + '"}}'
        wr(p, t); r = try_(lambda: CFL.load(p)); R[nm] = r if isinstance(r, str) else (r[0]['backup']['offsite_dir'], (r[1] or {}).get('how'))
    check('C2. a Windows path typed with single backslashes is read as the path that was typed (until now D:\\Backup kept the bot down and D:\\backup became another folder); doubled ones stay as they are',
          R == {'Backup': ('D:\\Backup', 'repaired'), 'hebrew': ('D:\\גיבוי\\בוט', 'repaired'), 'users': ('C:\\users\\me', 'repaired'), 'small b': ('D:\\backup\\new', 'repaired'), 'doubled': ('D:\\Backup\\x', None)}, R)
    wr(p, b'\xef\xbb\xbf' + json.dumps(ok).encode()); r = try_(lambda: CFL.load(p, k)); check('C3. a file Notepad saved with a byte-order mark is read', not isinstance(r, str) and r[0] == ok and r[1]['how'] == 'repaired', r)
    bad = '{"port": 8765,\n "live": {"cap": 99}\n "x": 1}'; wr(p, bad); r = try_(lambda: CFL.load(p, k)); r2 = try_(lambda: CFL.load(p)); say = CFL.say(r[1]) if not isinstance(r, str) else ''
    check('C4. a missing comma: the settings that were read last, with the line of the mistake; the owner\'s file stays as he wrote it, and so does the good copy',
          not isinstance(r, str) and r[0] == ok and r[1] == dict(how='last_good', where='שורה 3') and 'שורה 3' in say and rd(p) == bad and json.loads(rd(k)) == ok, (r, say))
    check('C5. without a good copy the error is raised, as before', r2 == 'raised JSONDecodeError', r2)
    wr(p, '[1, 2]'); r3 = try_(lambda: CFL.load(p, k)); wr(p, 'שלום'.encode('cp1255')); r4 = try_(lambda: CFL.load(p, k)); os.remove(p); r5 = try_(lambda: CFL.load(p, k))
    check('C6. a list instead of settings and a file in another encoding: the good copy; a file that is not there is an error, never the copy', r3[0] == ok and r4[0] == ok and r4[1]['where'] == 'קידוד הקובץ' and r5 == 'raised FileNotFoundError', (r3, r4, r5))
    off = dict(ok, continuity={'atomic_state': False}); wr(k, json.dumps(off)); wr(p, bad); o1 = try_(lambda: CFL.load(p, k)); wr(p, '{"continuity": {"atomic_state": false}, "backup": {"offsite_dir": "D:\\Backup"}}'); o2 = try_(lambda: CFL.load(p))
    os.remove(k); wr(p, json.dumps(off)); CFL.load(p, k)
    check('C7. continuity.atomic_state off = V0.10: nothing is repaired, the copy is neither used nor written', o1 == 'raised JSONDecodeError' and o2 == 'raised JSONDecodeError' and not os.path.exists(k), (o1, o2, os.path.exists(k)))

    wr(p, json.dumps(ok)); CFL.load(p, k); wr(p, json.dumps(dict(ok, port=9000))); CFL.fresh(p, k); f1 = json.loads(rd(k))['port']; wr(p, json.dumps(off)); CFL.fresh(p, k); f2 = os.path.exists(k)
    wr(p, json.dumps(ok)); CFL.load(p, k); wr(p, bad); CFL.fresh(p, k); f3 = os.path.exists(k) and json.loads(rd(k)) == ok; os.remove(k) if os.path.exists(k) else None; wr(p, json.dumps(ok)); CFL.fresh(p, k); f4 = os.path.exists(k)
    check('C13. a page wrote config.json: the copy follows it; with the switch off, or when what was written cannot be read, no old copy is left (it can hold what was just taken out of the file); no copy is made where there was none',
          (f1, f2, f3, f4) == (9000, False, False, False), (f1, f2, f3, f4))


def conf_guardian():
    d = tmp(); wr(f'{d}/config.json', '{"telegram_token": "T1", }'); wr(f'{d}/{CFL.KEEP}', json.dumps({'telegram_token': 'T1', 'telegram_chat_id': '5'})); os.makedirs(f'{d}/state')
    m = os.stat(f'{d}/{CFL.KEEP}').st_mtime_ns; c = GD.Guardian(d)._conf()
    check('C8. the guardian reads the same settings as the engine when config.json cannot be read (until now it had none, and no phone), and writes nothing', c.get('telegram_token') == 'T1' and c.get('telegram_chat_id') == '5' and os.stat(f'{d}/{CFL.KEEP}').st_mtime_ns == m, c)


ENG = """import os, sys, json
os.environ['BOT_HOME'] = {h!r}; os.environ.setdefault('OMP_NUM_THREADS', '1'); sys.path.insert(0, {h!r} + '/app'); sys.argv = ['engine.py']
import engine as E
print('@@' + json.dumps(dict(port=E.conf.get('port'), cap=(E.conf.get('live') or {{}}).get('x_rel'), note=E.CONFNOTE, out=[x.get('text') for x in E.OB.st['unsent']]), ensure_ascii=False))
os._exit(0)
"""


def eng(h, **env):
    r = subprocess.run([sys.executable, '-c', ENG.format(h=h)], capture_output=True, text=True, timeout=300, env=dict(os.environ, **env))
    o = [x for x in r.stdout.splitlines() if x.startswith('@@')]; return r.returncode, (json.loads(o[0][2:]) if o else None), r.stdout[-600:] + r.stderr[-600:]


def conf_engine():
    h = EG.make_home(); c = json.loads(rd(f'{h}/config.json')); c.setdefault('live', {})['x_rel'] = 7
    wr(f'{h}/config.json', json.dumps(c)); a = eng(h, BOT_NO_CONTINUE='1')
    wr(f'{h}/config.json', json.dumps(c, indent=1).replace('"x_rel": 7', '"x_rel": 8,,')); b = eng(h, BOT_NO_CONTINUE='1')
    check('C9. the engine itself: with a mistake in config.json it starts on the settings it read last and says so as a critical event (V0.10 ended with an error, again and again); a good start says nothing',
          a[0] == 0 and a[1]['note'] is None and not a[1]['out'] and b[0] == 0 and b[1]['cap'] == 7 and b[1]['note']['how'] == 'last_good' and any('config.json לא נקרא' in x for x in b[1]['out']), (a[:2], b))
    c['live']['x_rel'] = 7; c.update(telegram_token='12345678:' + 'Q' * 35, telegram_chat_id='777'); c.setdefault('ops', {})['heartbeat_url'] = 'https://example.invalid/hb'; wr(f'{h}/config.json', json.dumps(c))
    r = subprocess.run([sys.executable, '-c', ENG.format(h=h).split("print('@@'")[0] + "had = 'Q' * 35 in open(E.HOME + '/' + E.CFL.KEEP, encoding='utf-8').read(); print('@@' + json.dumps([had, E.security_act(dict(op='move'))])); os._exit(0)"], capture_output=True, text=True, timeout=300, env=dict(os.environ, BOT_NO_CONTINUE='1'))
    o = next((json.loads(x[2:]) for x in r.stdout.splitlines() if x.startswith('@@')), None); k = rd(f'{h}/{CFL.KEEP}'); keep = json.loads(k)
    check('C12. the credentials moved to secrets/ by the page leave the good copy of the settings too, at once and not at the next start; the other settings stay in it',
          bool(o) and o[0] is True and o[1].get('ok') and 'Q' * 35 not in k and '777' not in str(keep.get('telegram_chat_id')) and 'example.invalid' not in k and keep['live']['x_rel'] == 7 and 'Q' * 35 in rd(f'{h}/secrets/ops.json'), (o, r.stderr[-400:]))
    es = rd(f'{APP}/engine.py'); ui = rd(f'{APP}/ui.js')
    check('C10. every page shows it for as long as the bot runs that way (/api/bar config_note, ui.js)', "'config_note':CFL.say(CONFNOTE)" in es and 'd.config_note' in ui and "'⚠ ' + d.config_note" in ui)
    import tools as TL
    check('C11. the good copy can hold a token: its folder is in no backup and no export', 'upgrades' not in [str(x).split('/')[0] for x in TL.BACKUP_DIRS] and not TL._safe('upgrades/config_last_good.json') if hasattr(TL, '_safe') else False)


# ================================================================ 2. the guardian
class Clock:
    """time.time and time.sleep of the guardian, and what happens at given moments"""
    def __init__(self, at=()): self.t = time.time(); self.at = sorted(at); self.t0 = self.t; self.n = 0
    def now(self): return self.t
    def sleep(self, s):
        self.n += 1; self.t += s
        while self.at and self.t - self.t0 >= self.at[0][0]: self.at.pop(0)[1](self.t)


def lock_case(age, at=(), stop=None, wait=True):
    d = tmp(); os.makedirs(f'{d}/state'); p = f'{d}/state/guardian.lock'; wr(p, '999999'); C = Clock(); os.utime(p, (C.t - age,) * 2)
    C.at = [(s, lambda t: os.utime(p, (t, t))) for s in at]
    if stop: wr(f'{d}/state/guardian.stop', stop)
    n0 = GD._now; GD._now = C.now
    try: r = GD._lock(d, wait=wait, sleep=C.sleep)
    finally: GD._now = n0
    return r, round(C.t - C.t0), rd(p) == str(os.getpid()), os.path.exists(f'{d}/state/guardian.stop')


def guard_lock():
    cut = lock_case(20); live = lock_case(20, at=(40, 100, 160)); old = lock_case(400); v10 = lock_case(20, wait=False)
    check('G1. a lock file 20 seconds old that nobody refreshes (a power cut, a restart of the computer): the new guardian waits until it is 3 minutes old and takes it (V0.10: it ended at once, and START_WINDOWS.cmd starts it only once)',
          cut[0] is True and 155 <= cut[1] <= 170 and cut[2] and v10[0] is False and v10[1] == 0, (cut, v10))
    check('G2. a lock that is refreshed is a guardian that runs: this one ends and leaves it; an old lock is taken at once', live[0] is False and live[1] <= 45 and not live[2] and old == (True, 0, True, False), (live, old))
    up = lock_case(20, at=(30, 85), stop='upgrade 2026-12-27 10:00:00\n'); own = lock_case(400, stop='mine')
    check('G3. after an upgrade the guardian of the version before refreshes once or twice more and ends: the new one waits for that, takes the lock and removes the request; a stop file the owner made stays',
          up[0] is True and 255 <= up[1] <= 275 and up[2] and not up[3] and own[0] is True and own[3], (up, own))
    d = tmp(); os.makedirs(f'{d}/state'); GD._hold(d); GD._free(d); a = os.path.exists(f'{d}/state/guardian.lock'); wr(f'{d}/state/guardian.lock', '999999'); GD._free(d); b = os.path.exists(f'{d}/state/guardian.lock')
    check('G4. the guardian\'s end removes its own lock and never another\'s', not a and b, (a, b))
    m = tmp(); os.makedirs(f'{m}/state'); e0 = GD._ended(m); wr(f'{m}/MOVED_TO.txt', 'x'); e1 = GD._ended(m); wr(f'{m}/state/run.json', '{}'); e2 = GD._ended(m)
    check('G5. a folder whose state moved away needs no guardian; one whose state came back does (until now the note left there ended it for good)', (e0, e1, e2) == (False, True, False), (e0, e1, e2))


def guard_process():
    d = tmp(); os.makedirs(f'{d}/state'); wr(f'{d}/config.json', '{"port": 1}'); lk = f'{d}/state/guardian.lock'; env = dict(os.environ, BOT_HOME=d)
    p = subprocess.Popen([sys.executable, os.path.join(APP, 'guardian.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE); t0 = time.time()
    while not os.path.exists(lk) and time.time() - t0 < 60: time.sleep(.1)
    up = rd(lk) == str(p.pid) if os.path.exists(lk) else None; time.sleep(1.5); alive = p.poll() is None; msgs = []; t1 = time.time(); r = UPG.stop_guardian(d, 40., msgs.append); dt = time.time() - t1
    try: rc = p.wait(20)
    except Exception: rc = None; p.kill()
    check('G6. the real process: UPGRADE and ROLLBACK ask it to end, it ends within seconds (not a whole round), and neither its lock nor the request stays', up and alive and r is True and rc == 0 and dt < 25 and not os.path.exists(lk) and not os.path.exists(f'{d}/state/guardian.stop') and msgs, (up, alive, r, rc, round(dt, 1), os.listdir(f'{d}/state')))
    e = tmp(); os.makedirs(f'{e}/state'); a = UPG.stop_guardian(e, 5.); wr(f'{e}/state/guardian.lock', '1'); os.utime(f'{e}/state/guardian.lock', (time.time() - 500,) * 2); b = UPG.stop_guardian(e, 5.); os.utime(f'{e}/state/guardian.lock'); C = Clock(); t_ = UPG.time.time
    try: UPG.time.time = C.now; z = UPG.stop_guardian(e, 5., lambda *x: None, sleep=lambda s: (C.sleep(s), os.utime(f'{e}/state/guardian.lock', (C.t, C.t))))
    finally: UPG.time.time = t_
    check('G7. no guardian: nothing is asked and nothing waited for; one that does not end is reported, and the request does not stay to end the next one', a is None and b is None and z is False and os.listdir(f'{e}/state') == ['guardian.lock'], (a, b, z, os.listdir(f'{e}/state')))


# ================================================================ 3. the upgrade
def fake_install(root, name, v):
    d = os.path.join(root, name, 'BTC_Bot_Live')
    for x in ('app', 'frozen', 'tests', 'secrets', 'state/live', 'learn', 'data'): os.makedirs(os.path.join(d, x), exist_ok=True)
    wr(f'{d}/app/engine.py', f"PKG='BTC_Bot_Live_v{v}.zip'\n"); wr(f'{d}/app/only_{v}.py', 'x'); wr(f'{d}/frozen/f.py', v); wr(f'{d}/secrets/cex_keys.json', '{"key":"K1","secret":"S1"}'); wr(f'{d}/learn/w.json', '{}')
    wr(f'{d}/state/live/state.json', json.dumps({'mode': 'live', 'n': 1})); wr(f'{d}/config.json', json.dumps({'port': 1, 'telegram_token': ''})); wr(f'{d}/config.example.json', '{"port": 1}'); wr(f'{d}/README.txt', v); wr(f'{d}/ROLLBACK.cmd', 'rem ' + v)
    return d


def ran(d, ago=1800):
    """the marks of a bot that ran in this folder half an hour ago"""
    wr(f'{d}/state/run.json', '{}'); t = time.time() - ago; wr(f'{d}/state/heartbeat.csv', f'{t:.0f}\n'); [os.utime(f'{d}/state/{f}', (t, t)) for f in ('run.json', 'heartbeat.csv')]


def up_paths():
    root = tmp(); new = fake_install(root, 'new', '0.11'); o = fake_install(root, 'old', '0.10'); wr(f'{o}/state/guardian.lock', '77'); M = []
    for x in ('state', 'secrets', 'learn', 'data'): __import__('shutil').rmtree(f'{new}/{x}')
    os.remove(f'{new}/config.json'); ran(o); rc = UPG.upgrade_in_place(new, o, yes=True, out=M.append); T = '\n'.join(M); stop = rd(f'{o}/state/guardian.stop') if os.path.exists(f'{o}/state/guardian.stop') else ''
    check('U1. UPGRADE.cmd asks the guardian of the version before to end (V0.10 left it running from memory, and it kept the new one out)', rc == 0 and stop.startswith(GD.STOP_UP) and GD._up_stop(o), (rc, stop, M))
    check('U2. its last lines name the folder: where to start the bot, and where ROLLBACK.cmd works (not in the folder it was run from)', f'  {o}' in M[-1] and any('ROLLBACK.cmd' in x and o in x and 'לא בתיקייה שממנה שדרגת' in x for x in M) and 'ROLLBACK.cmd בתיקייה הזו' not in T, M)
    c0 = UPG.find_installs; UPG.find_installs = lambda home, max_entries=400: [dict(UPG.describe(o), idx=0, folder=o)] if os.path.isdir(o) else []
    try:
        a = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None); kept = os.path.exists(f'{o}/state/live/state.json') and os.path.exists(f'{o}/secrets/cex_keys.json') and not os.path.exists(f'{new}/secrets')
        check('U3. START_WINDOWS.cmd in the folder that only gave the program: nothing moves out of the upgraded folder, and the answer names it (until now state, keys and settings moved, and ROLLBACK.cmd had nothing to go back to where the bot ran)',
              a and a.get('upgraded') and a['src'] == o and o in a['error'] and kept, (a, kept))
        wr(f'{o}/config.json', json.dumps({'port': 1, 'continuity': {'safe_upgrade': False}})); off = UPG.upgraded_from_here(new); wr(f'{o}/config.json', json.dumps({'port': 1, 'telegram_token': ''}))
        t = fake_install(root, 'third', '0.11'); th = UPG.upgraded_from_here(t); os.remove(f'{o}/state/guardian.stop'); os.remove(f'{o}/state/guardian.lock')
        rb = UPG.rollback(o, yes=True, out=lambda *x: None, stop=lambda *x: None); after = UPG.upgraded_from_here(new)
        check('U4. only that folder, only while the upgrade stands, and not with continuity.safe_upgrade off: another folder of this version, and this one after a rollback, continue as before', off is None and th is None and rb == 0 and after is None, (off, th, rb, after))
        b = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None)
        check('U5. after the rollback the new folder continues the old one by itself, with everything', bool(b and b.get('ok')) and os.path.exists(f'{new}/state/live/state.json') and os.path.exists(f'{o}/MOVED_TO.txt'), b)
        wr(f'{new}/MOVED_TO.txt', 'an older move'); UPG.move_back(new, lambda *x: None, stop=lambda *x: None); wr(f'{new}/app/engine.py', "PKG='BTC_Bot_Live_v0.11.zip'\n"); wr(f'{new}/MOVED_TO.txt', 'x'); d = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None)
        check('U6. a folder that had given its state away and gets it back is no "moved" folder any more', bool(d and d.get('ok')) and not os.path.exists(f'{new}/MOVED_TO.txt'), d)
    finally: UPG.find_installs = c0


def up_again():
    root = tmp(); new = fake_install(root, 'new', '0.11'); o = fake_install(root, 'old', '0.10'); q = lambda *x: None
    UPG.upgrade_in_place(new, o, yes=True, out=q); r1 = UPG._up_rec(o); M = []; time.sleep(.01); sf0 = time.strftime
    UPG.time = type('T', (), dict(time=time.time, sleep=time.sleep, strftime=staticmethod(lambda f, *a: sf0(f, *(a or (time.localtime(time.time() + 120),))))))          # (two minutes later: the folder kept aside is named by the minute)
    try: rc = UPG.upgrade_in_place(new, o, yes=True, out=M.append)
    finally: UPG.time = time
    r2 = UPG._up_rec(o); rb = UPG.rollback(o, yes=True, out=q, stop=q); v = UPG.version_of(o)
    check('U7. UPGRADE.cmd run a second time: ROLLBACK.cmd still goes back to 0.10 (until now 0.11 "went back" to 0.11, and the next one said there was nothing to go back from)', rc == 0 and r2['from'] == '0.10' and r2['kept'] == r1['kept'] and r2.get('again') and any('חזרה לגרסה 0.10' in x for x in M) and rb == 0 and v == '0.10', (r1, r2, rb, v))
    o3 = fake_install(root, 'old3', '0.10'); UPG.upgrade_in_place(new, o3, yes=True, out=q); wr(f'{o3}/state/guardian.lock', '77'); cp0 = UPG.shutil.copytree; n = [0]
    def boom(*a, **k):
        n[0] += 1
        if n[0] == 2: raise OSError(28, 'No space left on device')
        return cp0(*a, **k)
    UPG.shutil.copytree = boom; UPG.time = type('T', (), dict(time=time.time, sleep=time.sleep, strftime=staticmethod(lambda f, *a: sf0(f, *(a or (time.localtime(time.time() + 120),))))))
    try: rc = UPG.upgrade_in_place(new, o3, yes=True, out=q)
    finally: UPG.shutil.copytree = cp0; UPG.time = time
    r3 = UPG._up_rec(o3)
    check('U8. a second run that fails in the middle: the program is whole, the way back to 0.10 stays, and the request to the guardian is taken back', rc == 5 and UPG.version_of(o3) == '0.11' and r3.get('status') == 'done' and r3.get('from') == '0.10' and not os.path.exists(f'{o3}/state/guardian.stop'), (rc, r3, os.listdir(f'{o3}/state')))
    r_ = UPG._up_rec(o3); keep2 = f'{o3}/app_before_0.11_cut'; os.makedirs(keep2); os.replace(f'{o3}/app', f'{keep2}/app'); UPG._up_save(o3, {'from': '0.11', 'to': '0.11', 'kept': 'app_before_0.11_cut', 'status': 'moving', 'prev': r_}); os.remove(f'{o3}/state/guardian.lock')
    rc1 = UPG.rollback(o3, yes=True, out=q, stop=q); mid = (UPG.version_of(o3), UPG._up_rec(o3).get('from')); rc2 = UPG.rollback(o3, yes=True, out=q, stop=q)
    check('U9. a second run cut by a power loss: the first ROLLBACK.cmd makes the program whole, the next one goes back to 0.10', (rc1, mid, rc2, UPG.version_of(o3)) == (0, ('0.11', '0.10'), 0, '0.10'), (rc1, mid, rc2, UPG.version_of(o3)))


def up_phone():
    root = tmp(); new = fake_install(root, 'new', '0.11'); q = lambda *x: None; R = {}
    for nm, cfg in (('moved', {'port': 1, 'telegram_token': '', 'ops': {'heartbeat_url': ''}}), ('own', {'port': 1, 'telegram_token': 'MINE', 'telegram_chat_id': '9'})):
        o = fake_install(root, nm, '0.10'); UPG.upgrade_in_place(new, o, yes=True, out=q); wr(f'{o}/config.json', json.dumps(cfg)); wr(f'{o}/secrets/ops.json', json.dumps({'telegram_token': 'T1', 'telegram_chat_id': '5', 'heartbeat_url': 'http://127.0.0.1:9/x'}))
        M = []; rc = UPG.rollback(o, yes=True, out=M.append, stop=q); c = json.loads(rd(f'{o}/config.json')); R[nm] = (rc, c.get('telegram_token'), c.get('telegram_chat_id'), (c.get('ops') or {}).get('heartbeat_url'), any('הטלגרם' in x for x in M), any('T1' in x for x in M))
    check('U10. after ROLLBACK.cmd V0.10 finds Telegram and the heartbeat in config.json, the only place it reads (until now it traded without phone alerts); what the owner has there stays, and no value is printed',
          R['moved'] == (0, 'T1', '5', 'http://127.0.0.1:9/x', True, False) and R['own'][:3] == (0, 'MINE', '9') and not R['own'][5], R)
    o = fake_install(root, 'x', '0.11'); wr(f'{o}/secrets/ops.json', json.dumps({'telegram_token': 'T1'}))
    check('U11. going back to a version that knows secrets/ops.json writes no credential to config.json', UPG.ops_back(o, '0.11', q) == [] and not json.loads(rd(f'{o}/config.json'))['telegram_token'])
    o = fake_install(root, 'g', '0.10'); UPG.upgrade_in_place(new, o, yes=True, out=q); lk = f'{o}/state/guardian.lock'; seen = []; go = [True]
    def g11():          # (a guardian of V0.11: it looks at the file every two seconds and takes its lock with it)
        while go[0]:
            if os.path.exists(f'{o}/state/guardian.stop'): seen.append(1); os.remove(lk); return
            wr(lk, '77'); time.sleep(.1)
    th = threading.Thread(target=g11); th.start(); time.sleep(.4); rc = UPG.rollback(o, yes=True, out=q, stop=q); go[0] = False; th.join()
    check('U12. ROLLBACK.cmd ends the guardian of the newer version before the older program starts: its own would not start beside a fresh lock', rc == 0 and seen == [1] and not os.path.exists(lk) and not os.path.exists(f'{o}/state/guardian.stop'), (rc, seen, os.listdir(f'{o}/state')))


def up_engine():
    h0 = EG.make_home(); root = tmp(); h = f'{root}/new/BTC_Bot_Live'; os.makedirs(f'{root}/new'); os.replace(h0, h); me = UPG.version_of(h); o = fake_install(root, 'old', me); ran(o)
    UPG._up_save(o, {'from': '0.10', 'to': me, 'kept': 'x', 'status': 'done', 'by': h})
    c = json.loads(rd(f'{h}/config.json')); c.setdefault('continuity', {})['auto'] = True; os.remove(f'{h}/config.json'); wr(f'{h}/config.example.json', json.dumps(c))
    r = eng(h, BOT_CONTINUE_ANY_OS='1'); ok_ = r[0] == 8 and 'שימשה רק לשדרוג' in r[2] and os.path.exists(f'{o}/state/live/state.json') and GD._up_stop(h)
    check('U13. the engine itself in that folder: it says where the bot is and ends with 8, the state stays there, and the guardian that was started beside it ends', ok_, r)
    sw = open(os.path.join(here, '..', 'START_WINDOWS.cmd'), encoding='utf-8').read(); up = open(os.path.join(here, '..', 'UPGRADE.cmd'), encoding='utf-8').read(); rb = open(os.path.join(here, '..', 'ROLLBACK.cmd'), encoding='utf-8').read()
    check('U14. START_WINDOWS.cmd stops on code 8 (no restart loop, the window stays open to be read)', 'if "%CODE%"=="8" goto elsewhere' in sw and 'pause' in sw.split(':elsewhere')[1].split(':frozen')[0])
    near = 'for /d %%D in ("%HERE%..\\..\\*") do if not defined PY if exist "%%~fD\\runtime\\python\\python.exe"'
    check('U15. UPGRADE.cmd and ROLLBACK.cmd find the Python of an install right under the disk (C:\\BTC_Bot_Live); without one UPGRADE.cmd no longer sends the owner to START_WINDOWS.cmd "once" (it takes the old bot over at once), but says that this is the other way', near in up and near in rb and 'run START_WINDOWS.cmd in this folder once' not in up.lower() and 'UPGRADE.cmd is not needed then' in up and 'START_WINDOWS.cmd in this folder once' not in rb)


for n_, f_ in (('config.json', conf_file), ('guardian settings', conf_guardian), ('engine settings', conf_engine), ('guardian lock', guard_lock), ('guardian process', guard_process),
               ('upgrade folders', up_paths), ('upgrade twice', up_again), ('phone after a rollback', up_phone), ('engine in the new folder', up_engine)): sect(n_, f_)
EG.done()
