"""V0.11, the release check: what a reader who tried the upgrade from V0.10 found, each reproduced and repaired.
1. config.json is edited by hand: a Windows path with single backslashes, a missing comma or Notepad's byte-order mark kept the engine from starting,
   and START_WINDOWS.cmd started it again for ever while nobody managed the account (confload.py).
2. The guardian: after a power cut a lock file seconds old kept the new one from starting at all; after UPGRADE.cmd the one of the version before went
   on from memory; a folder whose state came back had none (guardian._lock, _ended; upgrade.stop_guardian).
3. The upgrade: START_WINDOWS.cmd in the folder that only gave the program moved the state out of the upgraded one; a second run of UPGRADE.cmd lost
   the way back to the version before; after a rollback V0.10 had no Telegram (secrets/ops.json).
4. What a second reader of these repairs found: a copy that stopped in the middle left half a program; an upgrade cut by a power loss could be neither
   finished nor undone; the request to the guardian outlived a rollback; the copy of the settings did not travel with its config.json.
Each check fails on the code before; the switches off give V0.10. Throwaway folders, invented values: no internet, no keys, no orders."""
import os, sys, json, time, subprocess, tempfile, threading, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ.pop('BOT_NO_CONTINUE', None)
for k_ in ('PUBLIC', 'PRIVATE', 'MARGIN', 'MARGIN_PUBLIC', 'LEGACY'): os.environ['BOT_CEX_' + k_] = 'http://127.0.0.1:9/none'          # (a real guardian and a real engine start here: nothing may reach the exchange)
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
          not isinstance(r, str) and r[0] == ok and r[1] == dict(how='last_good', where='שורה 3 או סוף השורה שלפניה', day=time.strftime('%d.%m.%Y', time.localtime(os.stat(k).st_mtime))) and 'שורה 3' in say and r[1]['day'] in say and rd(p) == bad and json.loads(rd(k)) == ok, (r, say))
    check('C5. without a good copy the error is raised, as before', r2 == 'raised JSONDecodeError', r2)
    wr(p, '[1, 2]'); r3 = try_(lambda: CFL.load(p, k)); wr(p, 'שלום'.encode('cp1255')); r4 = try_(lambda: CFL.load(p, k)); os.remove(p); r5 = try_(lambda: CFL.load(p, k))
    check('C6. a list instead of settings and a file in another encoding: the good copy; a file that is not there is an error, never the copy', r3[0] == ok and r4[0] == ok and r4[1]['where'] == 'קידוד הקובץ' and r5 == 'raised FileNotFoundError', (r3, r4, r5))
    off = dict(ok, continuity={'atomic_state': False}); wr(k, json.dumps(off)); wr(p, bad); o1 = try_(lambda: CFL.load(p, k)); wr(p, '{"continuity": {"atomic_state": false}, "backup": {"offsite_dir": "D:\\Backup"}}'); o2 = try_(lambda: CFL.load(p))
    os.remove(k); wr(p, json.dumps(off)); CFL.load(p, k)
    check('C7. continuity.atomic_state off = V0.10: nothing is repaired, the copy is neither used nor written', o1 == 'raised JSONDecodeError' and o2 == 'raised JSONDecodeError' and not os.path.exists(k), (o1, o2, os.path.exists(k)))

    typ = '{"port": 8765,\r\n "note": "a\\nb", "backup": {"offsite_dir": "D:\\Backup"}}\r\n'; wr(p, typ.encode()); r = CFL.load(p, k); now = open(p, 'rb').read().decode(); kept = open(f'{d}/{CFL.TYPED}', 'rb').read().decode(); again = CFL.load(p, k); g0 = CFL.load(wr(f'{d}/g.json', typ.encode()), k, write=False); gt = open(f'{d}/g.json', 'rb').read().decode()
    check('C14. a file read that way is written back as valid JSON, only the wrong characters changed, because the backup, V0.10 and other parts read it by themselves; what was typed stays beside the copy; the guardian (write=False) writes nothing',
          r[1]['how'] == 'repaired' and now == typ.replace('D:\\Backup', 'D:\\\\Backup') and json.loads(now)['backup']['offsite_dir'] == 'D:\\Backup' and kept == typ and again == (r[0], None) and g0[0] == r[0] and gt == typ, (now, kept, again[1]))
    U = {}
    for t in ('\\\\nas\\Backup', '\\\\server\\share\\btc', 'D:\\'): wr(p, '{"backup": {"offsite_dir": "' + t + '"}, "x": 1}'); r = try_(lambda: CFL.load(p)); U[t] = r if isinstance(r, str) else r[0]['backup']['offsite_dir']
    wr(p, '{"backup": {"offsite_dir": "\\\\\\\\nas\\\\Backup"}}'); uj = CFL.load(p); wr(p, '{\n"backup": {"offsite_dir": "D:\\Backup"},\n"live": {"cap": 9}\n"x": 1}'); ln = CFL.load(p, k)[1]
    check('C15. a network folder (\\\\nas\\Backup) and a whole disk (D:\\) typed as usual are read as typed, and written as JSON they stay; with such a path and another mistake the line told is the other mistake\'s',
          all(v == t for t, v in U.items()) and uj == ({'backup': {'offsite_dir': '\\\\nas\\Backup'}}, None) and ln['how'] == 'last_good' and ln['where'].startswith('שורה 4'), (U, uj, ln))
    wr(p, json.dumps(ok)); CFL.load(p, k); T0 = CFL._text; n = [0, 0]
    def held(lim):
        def f(x):
            if x == p and n[0] < lim: n[0] += 1; raise PermissionError(13, 'held')
            return T0(x)
        return f
    try:
        CFL._text = held(2); wr(p, json.dumps(dict(ok, port=1))); h1 = CFL.load(p, k, write=False, tries=5, sleep=lambda s: None); n[0] = 0; CFL._text = held(99); h2 = CFL.load(p, k, write=False, tries=5, sleep=lambda s: n.__setitem__(1, n[1] + 1))
    finally: CFL._text = T0
    check('C16. a file another program holds for a moment is tried again and read; one that stays held: the copy, and the message says so and not that there is a mistake to correct', h1 == (dict(ok, port=1), None) and h2[0] == ok and n[1] == 4 and 'תפוס' in CFL.say(h2[1]) and 'תקן' not in CFL.say(h2[1]), (h1, h2, n))
    os.remove(p); m1 = CFL.back(p, k); g1 = json.loads(rd(p)) == ok; os.remove(p); wr(k, json.dumps(off)); m2 = CFL.back(p, k); os.remove(k); m3 = CFL.back(p, k)
    check('C17. a config.json that is gone comes back from the settings read last, with a message (until now the bot went on with the package\'s own settings, real money as it was); switched off, or without a copy, as before',
          m1 and g1 and 'לא היה בתיקייה' in CFL.say(m1) and m2 is None and m3 is None and not os.path.exists(p), (m1, g1, m2, m3))
    wr(p, json.dumps(ok)); CFL.load(p, k); wr(p, json.dumps(off)); CFL.load(p, k); check('C18. with the switch off no copy stays behind to be used months later', not os.path.exists(k))
    wr(p, json.dumps(ok)); CFL.load(p, k); wr(p, json.dumps(dict(ok, port=9000))); CFL.fresh(p, k); f1 = json.loads(rd(k))['port']; wr(p, json.dumps(off)); CFL.fresh(p, k); f2 = os.path.exists(k)
    wr(p, json.dumps(ok)); CFL.load(p, k); wr(p, bad); CFL.fresh(p, k); f3 = os.path.exists(k) and json.loads(rd(k)) == ok; os.remove(k) if os.path.exists(k) else None; wr(p, json.dumps(ok)); CFL.fresh(p, k); f4 = os.path.exists(k)
    check('C13. a page wrote config.json: the copy follows it; with the switch off, or when what was written cannot be read, no old copy is left (it can hold what was just taken out of the file); no copy is made where there was none',
          (f1, f2, f3, f4) == (9000, False, False, False), (f1, f2, f3, f4))


def conf_backup():
    import tools as TL, zipfile, io, security as SE
    d = tmp(); tok = '12345678:' + 'Q' * 35; c = {'telegram_token': tok, 'telegram_chat_id': '777', 'ops': {'heartbeat_url': 'https://example.invalid/hb'}, 'live': {'x_rel': 7}}; os.makedirs(f'{d}/state'); wr(f'{d}/state/run.json', '{}'); wr(f'{d}/config.json', json.dumps(c)); CFL.load(f'{d}/config.json', f'{d}/{CFL.KEEP}')
    P0 = TL.PRIVACY_ON; R = {}
    def zc(b, f='config.json'):
        with zipfile.ZipFile(io.BytesIO(b)) as z: return z.read(f).decode() if f in z.namelist() else None
    try:
        TL.PRIVACY_ON = lambda: True; wr(f'{d}/config.json', json.dumps(c)[:-1] + ',,}'); R['copy'] = zc(TL.make_backup(d, 'x')[0]); s_bad = SE.s4(f'{d}/config.json'); full = zc(TL.make_backup(d, 'x', include_keys=True)[0])
        keep = rd(f'{d}/{CFL.KEEP}'); os.remove(f'{d}/{CFL.KEEP}'); R['none'] = zc(TL.make_backup(d, 'x')[0]); wr(f'{d}/config.json', json.dumps(dict(c, backup={'offsite_dir': 'X'})).replace('"X"', '"D:\\Backup"')); R['path'] = zc(TL.make_backup(d, 'x')[0]); s_path = SE.s4(f'{d}/config.json')
    finally: TL.PRIVACY_ON = P0
    check('C19. a backup without keys holds no credential while config.json has a mistake in it (it was copied as it was, with them): the settings the bot runs on, or no settings at all; one with keys holds settings a restore can read',
          all(v is None or (tok not in v and '777' not in v and 'example.invalid' not in v) for v in R.values()) and json.loads(R['copy'])['live']['x_rel'] == 7 and R['none'] is None and json.loads(R['path'])['backup']['offsite_dir'] == 'D:\\Backup' and json.loads(full)['telegram_token'] == tok, (R, full))
    check('C20. the page\'s row about the credentials says "not read" for such a file, not "only in secrets"; a path typed as usual does not hide them', s_bad is None and set(s_path) == {'telegram_token', 'telegram_chat_id', 'heartbeat_url'} and "None if c is None else not c" in rd(f'{APP}/security.py'), (s_bad, s_path))
    z = io.BytesIO()
    with zipfile.ZipFile(z, 'w') as q: q.writestr('state/run.json', '{}'); q.writestr('config.json', '{"live": {"x_rel": 5},,}'); q.writestr('backup_manifest.json', json.dumps(dict(bot=TL.BOT, kind='backup', version='0.11', include_keys=True)))
    wr(f'{d}/config.json', json.dumps(c)); CFL.load(f'{d}/config.json', f'{d}/{CFL.KEEP}'); had = os.path.exists(f'{d}/{CFL.KEEP}'); os.makedirs(f'{d}/restore', exist_ok=True); wr(f'{d}/restore/pending.zip', z.getvalue()); r = TL.apply_pending_restore(d, 'x', lambda *a: None); e = try_(lambda: CFL.load(f'{d}/config.json', f'{d}/{CFL.KEEP}'))
    check('C21. a restore brings another config.json: the copy of this folder\'s settings goes, so a mistake in the restored file never means "the settings read last" of another life', had and r and r.get('ok') and not os.path.exists(f'{d}/{CFL.KEEP}') and e == 'raised JSONDecodeError', (had, r, e))
    z = io.BytesIO()
    with zipfile.ZipFile(z, 'w') as q: q.writestr('state/run.json', '{}'); q.writestr('config.json', '{"live": {"x_rel": 5}, "ops": {"heartbeat_url": ""}}'); q.writestr('backup_manifest.json', json.dumps(dict(bot=TL.BOT, kind='backup', version='0.11', include_keys=False)))
    wr(f'{d}/config.json', json.dumps(c)); CFL.load(f'{d}/config.json', f'{d}/{CFL.KEEP}'); wr(f'{d}/config.json', json.dumps(c)[:-1] + ',,}'); wr(f'{d}/restore/pending.zip', z.getvalue()); r = TL.apply_pending_restore(d, 'x', lambda *a: None); n = json.loads(rd(f'{d}/config.json'))
    check('C24. a restore from a backup without keys keeps the Telegram of this computer also when its config.json has a mistake in it (it was lost without a word)', r and r.get('ok') and n['live']['x_rel'] == 5 and n.get('telegram_token') == tok and n.get('telegram_chat_id') == '777' and n['ops']['heartbeat_url'].endswith('/hb'), (r, sorted(n)))


def conf_guardian():
    d = tmp(); wr(f'{d}/config.json', '{"telegram_token": "T1", }'); wr(f'{d}/{CFL.KEEP}', json.dumps({'telegram_token': 'T1', 'telegram_chat_id': '5'})); os.makedirs(f'{d}/state')
    m = os.stat(f'{d}/{CFL.KEEP}').st_mtime_ns; c = GD.Guardian(d)._conf()
    check('C8. the guardian reads the same settings as the engine when config.json cannot be read (until now it had none, and no phone), and writes nothing', c.get('telegram_token') == 'T1' and c.get('telegram_chat_id') == '5' and os.stat(f'{d}/{CFL.KEEP}').st_mtime_ns == m, c)


ENG = """import os, sys, json
os.environ['BOT_HOME'] = {h!r}; os.environ.setdefault('OMP_NUM_THREADS', '1'); sys.path.insert(0, {h!r} + '/app'); sys.argv = ['engine.py']
import engine as E
print('@@' + json.dumps(dict(port=E.conf.get('port'), cap=(E.conf.get('live') or {{}}).get('x_rel'), note=E.CONFNOTE, out=[x.get('text') for x in E.OB.st['unsent']]), ensure_ascii=False), flush=True)          # (os._exit empties no buffer)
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
    bad = json.dumps(dict(c, data=dict(c.get('data') or {}, onchain_live=False)), indent=1).replace('"x_rel": 7', '"x_rel": 8,,'); wr(f'{h}/config.json', bad); wr(f'{h}/{CFL.KEEP}', json.dumps(dict(c, data=dict(c.get('data') or {}, onchain_live=False)))); mf = f'{h}/state/migr_995.json'
    if os.path.exists(mf): os.remove(mf)
    m = eng(h, BOT_NO_CONTINUE='1'); same = rd(f'{h}/config.json') == bad; done = os.path.exists(mf); os.remove(f'{h}/config.json'); g = eng(h, BOT_NO_CONTINUE='1')
    check('C22. the engine never writes the old settings over a file with a mistake (the one-time change of 9.9.5 did); that change waits for the first start that reads the file', m[0] == 0 and m[1]['note']['how'] == 'last_good' and same and not done, (m[:2], same, done))
    check('C23. an engine that starts without config.json brings the settings it read last back and says so (it started on the package\'s own, and said nothing)', g[0] == 0 and g[1]['cap'] == 7 and g[1]['note']['how'] == 'missing' and any('לא היה בתיקייה' in x for x in g[1]['out']) and json.loads(rd(f'{h}/config.json'))['live']['x_rel'] == 7, g)
    c['live']['x_rel'] = 7; c.update(telegram_token='12345678:' + 'Q' * 35, telegram_chat_id='777'); c.setdefault('ops', {})['heartbeat_url'] = 'https://example.invalid/hb'; wr(f'{h}/config.json', json.dumps(c))
    r = subprocess.run([sys.executable, '-c', ENG.format(h=h).split("print('@@'")[0] + "had = 'Q' * 35 in open(E.HOME + '/' + E.CFL.KEEP, encoding='utf-8').read(); print('@@' + json.dumps([had, E.security_act(dict(op='move'))]), flush=True); os._exit(0)"], capture_output=True, text=True, timeout=300, env=dict(os.environ, BOT_NO_CONTINUE='1'))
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
    def __init__(self, at=()): self.t = time.time(); self.at = sorted(at); self.t0 = self.t; self.n = 0; self.off = 0.
    def now(self): return self.t + self.off          # (off: a clock that is set back)
    def mono(self): return self.t
    def sleep(self, s):
        self.n += 1; self.t += s
        while self.at and self.t - self.t0 >= self.at[0][0]: self.at.pop(0)[1](self.t)


def lock_case(age, at=(), stop=None, wait=True, swap=False, do=(), left=False):
    d = tmp(); os.makedirs(f'{d}/state'); p = f'{d}/state/guardian.lock'; wr(p, '999999'); C = Clock(); os.utime(p, (C.t - age,) * 2); seen = []
    C.at = sorted([(s, lambda t: (seen.append(GD._asked(d)), os.utime(p, (t, t)))) for s in at] + [(s, lambda t, f=f: f(d, C)) for s, f in do], key=lambda x: x[0])
    if stop: wr(f'{d}/state/guardian.stop', stop)
    if swap: wr(f'{d}/state/{GD.SWAP}', '0.11')
    n0 = GD._now, GD._mono; GD._now, GD._mono = C.now, C.mono
    try: r = GD._lock(d, wait=wait, sleep=C.sleep)
    finally: GD._now, GD._mono = n0
    o = (r, round(C.t - C.t0), rd(p) == str(os.getpid()), os.path.exists(f'{d}/state/guardian.stop')); return (o, seen, sorted(os.listdir(f'{d}/state'))) if left else o


def guard_lock():
    cut = lock_case(20); live = lock_case(20, at=(40, 100, 160)); old = lock_case(400); v10 = lock_case(20, wait=False)
    check('G1. a lock file 20 seconds old that nobody refreshes (a power cut, a restart of the computer): the new guardian waits until it is 3 minutes old and takes it (V0.10: it ended at once, and START_WINDOWS.cmd starts it only once)',
          cut[0] is True and 155 <= cut[1] <= 170 and cut[2] and v10[0] is False and v10[1] == 0, (cut, v10))
    check('G2. a lock that is refreshed is a guardian that runs: this one ends and leaves it; an old lock is taken at once', live[0] is False and live[1] <= 45 and not live[2] and old == (True, 0, True, False), (live, old))
    up = lock_case(20, at=(30, 85), stop='upgrade 2026-12-27 10:00:00\n'); own = lock_case(400, stop='mine')
    check('G3. after an upgrade the guardian of the version before refreshes once or twice more and ends: the new one waits for that, takes the lock and removes the request; a stop file the owner made stays',
          up[0] is True and 255 <= up[1] <= 275 and up[2] and not up[3] and own[0] is True and own[3], (up, own))
    (sw, seen, left), (tw, _, _) = lock_case(20, at=(30, 85), swap=True, left=True), lock_case(20, at=(30, 85, 145, 205), swap=True, do=[(50, lambda d, C: wr(f'{d}/state/guardian.stop', 'upgrade: guardian 1'))], left=True); rb = lock_case(20, at=(30,), swap=True, do=[(50, lambda d, C: wr(f'{d}/state/guardian.stop', 'upgrade 2026-12-27 10:00:00'))]); gone = lock_case(20, do=[(50, lambda d, C: wr(f'{d}/state/guardian.stop', 'upgrade 2026-12-27 10:00:00'))])
    check('G8. UPGRADE.cmd leaves a mark, and it is the new guardian that asks the one from before to end when it starts, waits for it, and removes the mark and its request', sw[0] is True and 255 <= sw[1] <= 275 and sw[2] and seen[0] == f'{GD.STOP_UP}: guardian {os.getpid()}' and left == ['guardian.lock'], (sw, seen, left))
    check('G9. while it waits, another guardian that starts after it, or ROLLBACK.cmd, takes the request over: this one ends within seconds (it stayed, and took the place under the version that came back)', all(x[0] is False and x[1] <= 60 and not x[2] and x[3] for x in (tw, rb, gone)), (tw, rb, gone))
    off, _, l_ = lock_case(20, swap=True, wait=False, left=True); check('G10. with engine_safety.startup_lock off the guardian from before is not asked to end by one that would not wait for it: it stays, as in V0.10', off[0] is False and not off[3] and GD.SWAP in l_, (off, l_))
    back = lock_case(20, do=[(10, lambda d, C: setattr(C, 'off', -86400.))]); C = Clock(); d = tmp(); os.makedirs(f'{d}/state'); n0 = GD._now, GD._mono; GD._now, GD._mono = C.now, C.mono
    try: C.at = [(10, lambda t: setattr(C, 'off', -86400.))]; GD._nap(d, 60., sleep=C.sleep); nap = C.t - C.t0
    finally: GD._now, GD._mono = n0
    check('G11. a clock set back by a day: neither the wait for the lock nor the pause between two rounds gets longer (the guardian slept for a day)', back[0] is True and back[1] <= 200 and nap <= 65, (back, nap))
    d = tmp(); os.makedirs(f'{d}/state'); GD._hold(d); GD._free(d); a = os.path.exists(f'{d}/state/guardian.lock'); wr(f'{d}/state/guardian.lock', '999999'); GD._free(d); b = os.path.exists(f'{d}/state/guardian.lock')
    check('G4. the guardian\'s end removes its own lock and never another\'s', not a and b, (a, b))
    m = tmp(); os.makedirs(f'{m}/state'); e0 = GD._ended(m); wr(f'{m}/MOVED_TO.txt', 'x'); e1 = GD._ended(m); wr(f'{m}/state/run.json', '{}'); e2 = GD._ended(m)
    check('G5. a folder whose state moved away needs no guardian; one whose state came back does (until now the note left there ended it for good)', (e0, e1, e2) == (False, True, False), (e0, e1, e2))


def guard_process():
    d = tmp(); os.makedirs(f'{d}/state'); wr(f'{d}/config.json', '{"port": 1}'); lk = f'{d}/state/guardian.lock'; env = dict(os.environ, BOT_HOME=d)
    p = subprocess.Popen([sys.executable, os.path.join(APP, 'guardian.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE); t0 = time.time()
    try:
        while not os.path.exists(lk) and time.time() - t0 < 60: time.sleep(.1)
        up = rd(lk) == str(p.pid) if os.path.exists(lk) else None; time.sleep(1.5); alive = p.poll() is None; msgs = []; t1 = time.time(); r = UPG.stop_guardian(d, 40., msgs.append); dt = time.time() - t1
        try: rc = p.wait(20)
        except Exception: rc = None
    finally:
        if p.poll() is None: p.kill()
    check('G6. the real process: UPGRADE and ROLLBACK ask it to end, it ends within seconds (not a whole round), and neither its lock nor the request stays', up and alive and r is True and rc == 0 and dt < 25 and not os.path.exists(lk) and not os.path.exists(f'{d}/state/guardian.stop') and msgs, (up, alive, r, rc, round(dt, 1), os.listdir(f'{d}/state')))
    e = tmp(); os.makedirs(f'{e}/state'); a = UPG.stop_guardian(e, 5.); wr(f'{e}/state/guardian.lock', '1'); os.utime(f'{e}/state/guardian.lock', (time.time() - 500,) * 2); b = UPG.stop_guardian(e, 2.); left = os.listdir(f'{e}/state'); wr(f'{e}/state/guardian.lock', '1'); C = Clock(); t_ = UPG.time.time
    try: UPG.time.time = C.now; z = UPG.stop_guardian(e, 5., lambda *x: None, sleep=lambda s: (C.sleep(s), os.utime(f'{e}/state/guardian.lock', (C.t, C.t))))
    finally: UPG.time.time = t_
    check('G7. no guardian: nothing is asked and nothing waited for; an old lock goes, after a request that a guardian waiting for the place sees; one that does not end is reported, and the request does not stay to end the next one', a is None and b is True and left == [] and z is False and os.listdir(f'{e}/state') == ['guardian.lock'], (a, b, z, os.listdir(f'{e}/state')))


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
    os.remove(f'{new}/config.json'); ran(o); rc = UPG.upgrade_in_place(new, o, yes=True, out=M.append); T = '\n'.join(M)
    check('U1. UPGRADE.cmd marks the folder for the next guardian (V0.10 left the old one running from memory, and it kept the new one out) and ends nobody: until START_WINDOWS.cmd the guardian from before goes on watching', rc == 0 and os.path.exists(f'{o}/state/{GD.SWAP}') and not os.path.exists(f'{o}/state/guardian.stop') and os.path.exists(f'{o}/state/guardian.lock'), (rc, os.listdir(f'{o}/state'), M))
    check('U2. its last lines name the folder: where to start the bot, and where ROLLBACK.cmd works (not in the folder it was run from)', f'  {o}' in M[-1] and any('ROLLBACK.cmd' in x and o in x and 'לא בתיקייה שממנה שדרגת' in x for x in M) and 'ROLLBACK.cmd בתיקייה הזו' not in T, M)
    c0 = UPG.find_installs; UPG.find_installs = lambda home, max_entries=400: [dict(UPG.describe(o), idx=0, folder=o)] if os.path.isdir(o) else []
    try:
        a = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None); kept = os.path.exists(f'{o}/state/live/state.json') and os.path.exists(f'{o}/secrets/cex_keys.json') and not os.path.exists(f'{new}/secrets')
        check('U3. START_WINDOWS.cmd in the folder that only gave the program: nothing moves out of the upgraded folder, and the answer names it (until now state, keys and settings moved, and ROLLBACK.cmd had nothing to go back to where the bot ran)',
              a and a.get('upgraded') and a['src'] == o and o in a['error'] and kept, (a, kept))
        wr(f'{o}/config.json', json.dumps({'port': 1, 'continuity': {'safe_upgrade': False}})); off = UPG.upgraded_from_here(new); wr(f'{o}/config.json', json.dumps({'port': 1, 'telegram_token': ''}))
        t = fake_install(root, 'third', '0.11'); th = UPG.upgraded_from_here(t); os.utime(f'{o}/state/guardian.lock', (time.time() - 500,) * 2); wr(f'{o}/state/guardian.stop', 'upgrade: guardian 77')
        rb = UPG.rollback(o, yes=True, out=lambda *x: None, stop=lambda *x: None); after = UPG.upgraded_from_here(new); gs = [x for x in os.listdir(f'{o}/state') if x.startswith('guardian.')]
        check('U16. after ROLLBACK.cmd nothing of the guardian stays in the state: no lock, no request, no mark (V0.10 never removes a request: its guardian ended at every start)', rb == 0 and gs == [], gs)
        check('U4. only that folder, only while the upgrade stands, and not with continuity.safe_upgrade off: another folder of this version, and this one after a rollback, continue as before', off is None and th is None and rb == 0 and after is None, (off, th, rb, after))
        wr(f'{new}/{UPG.GOOD}', '{"mine": 1}'); wr(f'{o}/{UPG.GOOD}', '{"owner": 1}'); wr(f'{o}/state/guardian.lock', '77'); wr(f'{o}/state/guardian.stop', 'upgrade 2026-12-27'); wr(f'{o}/state/{GD.SWAP}', '0.11')
        b = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None); g5 = [x for x in os.listdir(f'{new}/state') if x.startswith('guardian.')]; k5 = rd(f'{new}/{UPG.GOOD}'); k6 = os.path.exists(f'{o}/{UPG.GOOD}')
        check('U17. the copy of the settings read last goes with its config.json (a file with a mistake was read from the defaults of the new folder, or not at all), and the guardian\'s files of the other folder do not come along', k5 == '{"owner": 1}' and not k6 and g5 == [], (k5, k6, g5))
        check('U5. after the rollback the new folder continues the old one by itself, with everything', bool(b and b.get('ok')) and os.path.exists(f'{new}/state/live/state.json') and os.path.exists(f'{o}/MOVED_TO.txt'), b)
        wr(f'{new}/MOVED_TO.txt', 'an older move'); wr(f'{new}/config.json', '{"port": 3, "x": "D:\\Backup"}'); wr(f'{new}/state/guardian.lock', '88'); mb = UPG.move_back(new, lambda *x: None, stop=lambda *x: None)
        check('U18. the state given back to V0.10 from the page: no lock that keeps its guardian out, a config.json it can read, and no copy of the settings that V0.10 would never refresh', mb.get('ok') and not os.path.exists(f'{o}/state/guardian.lock') and json.loads(rd(f'{o}/config.json'))['port'] == 3 and not os.path.exists(f'{o}/{UPG.GOOD}') and not os.path.exists(f'{new}/{UPG.GOOD}'), (mb, try_(lambda: rd(f'{o}/config.json'))))
        wr(f'{new}/app/engine.py', "PKG='BTC_Bot_Live_v0.11.zip'\n"); wr(f'{new}/MOVED_TO.txt', 'x'); d = UPG.auto_continue(new, lambda *x: None, stop=lambda *x: None)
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
        if n[0] == 2: os.makedirs(a[1]); wr(f'{a[1]}/half.py', 'x'); raise OSError(28, 'No space left on device')          # (as copytree does: the folder is there, part of it is in)
        return cp0(*a, **k)
    UPG.shutil.copytree = boom; UPG.time = type('T', (), dict(time=time.time, sleep=time.sleep, strftime=staticmethod(lambda f, *a: sf0(f, *(a or (time.localtime(time.time() + 120),))))))
    try: rc = UPG.upgrade_in_place(new, o3, yes=True, out=q)
    finally: UPG.shutil.copytree = cp0; UPG.time = time
    r3 = UPG._up_rec(o3)
    check('U8. a second run that fails in the middle of a folder: the program is whole, the half copy is gone, the way back to 0.10 stays, and the guardian was not asked to end', rc == 5 and UPG.version_of(o3) == '0.11' and not [1 for r_, _, f_ in os.walk(o3) if 'half.py' in f_ and 'app_before' not in r_] and os.path.exists(f'{o3}/frozen/f.py') and r3.get('status') == 'done' and r3.get('from') == '0.10' and not os.path.exists(f'{o3}/state/guardian.stop'), (rc, r3, os.listdir(f'{o3}/state')))
    r_ = UPG._up_rec(o3); keep2 = f'{o3}/app_before_0.11_cut'; os.makedirs(keep2); os.replace(f'{o3}/app', f'{keep2}/app'); UPG._up_save(o3, {'from': '0.11', 'to': '0.11', 'kept': 'app_before_0.11_cut', 'status': 'moving', 'prev': r_}); os.remove(f'{o3}/state/guardian.lock')
    rc1 = UPG.rollback(o3, yes=True, out=q, stop=q); mid = (UPG.version_of(o3), UPG._up_rec(o3).get('from')); rc2 = UPG.rollback(o3, yes=True, out=q, stop=q)
    check('U9. a second run cut by a power loss: the first ROLLBACK.cmd makes the program whole, the next one goes back to 0.10', (rc1, mid, rc2, UPG.version_of(o3)) == (0, ('0.11', '0.10'), 0, '0.10'), (rc1, mid, rc2, UPG.version_of(o3)))


def up_cut():
    root = tmp(); q = lambda *x: None; new = fake_install(root, 'new', '0.11'); cp0 = UPG.shutil.copytree; rp0 = UPG.os.replace; tick = [0]; sf0 = time.strftime
    class Killed(BaseException): pass
    def later():          # (the folders kept aside are named by the minute)
        tick[0] += 120; return type('T', (), dict(time=time.time, sleep=time.sleep, localtime=time.localtime, strftime=staticmethod(lambda f, *a: sf0(f, *(a or (time.localtime(time.time() + tick[0]),))))))
    def cut(o, at):          # the process dies in the middle of the at-th folder: no handler of the upgrade runs
        n = [0]
        def die(*a, **k):
            n[0] += 1
            if n[0] == at: os.makedirs(a[1]); wr(f'{a[1]}/half.py', 'x'); raise Killed()
            return cp0(*a, **k)
        UPG.shutil.copytree = die; UPG.time = later()
        try: UPG.upgrade_in_place(new, o, yes=True, out=q)
        except Killed: pass
        finally: UPG.shutil.copytree = cp0; UPG.time = time
    R = {}; find0 = {}
    for at in (1, 2):
        o = fake_install(root, f'cut{at}', '0.10'); ran(o); wr(f'{o}/state/guardian.lock', '77'); cut(o, at); v0 = UPG.version_of(o); st = (UPG._up_rec(o) or {}).get('status'); find0[at] = [d['version'] for d in UPG.find_installs(new) if d['folder'] == os.path.abspath(o)]
        UPG.time = later(); ask0 = UPG.stop_guardian; asked = []; UPG.stop_guardian = lambda *a, **k: asked.append(1)
        try: rc = UPG.upgrade_in_place(new, o, yes=True, out=q)
        finally: UPG.time = time; UPG.stop_guardian = ask0
        rec = UPG._up_rec(o); v1 = UPG.version_of(o); os.utime(f'{o}/state/guardian.lock', (time.time() - 500,) * 2); rb = UPG.rollback(o, yes=True, out=q, stop=q); half = [r_ for r_, _, f_ in os.walk(o) if 'half.py' in f_ and 'app_rolledback' not in r_]
        R[at] = (v0, st, rc, v1, rec.get('from'), rec.get('status'), asked, rb, UPG.version_of(o), rd(f'{o}/README.txt'), rd(f'{o}/frozen/f.py'), os.path.exists(f'{o}/app/only_0.10.py'), half)
    check('U19. a first upgrade cut by a power loss, in the program folder or after it: UPGRADE.cmd pressed again undoes it and upgrades, and ROLLBACK.cmd still goes back to a whole 0.10 (it saw no bot there, or lost the way back); the guardian that runs is left alone',
          R[1] == (None, 'moving', 0, '0.11', '0.10', 'done', [], 0, '0.10', '0.10', '0.10', True, []) and R[2] == ('0.11', 'moving', 0, '0.11', '0.10', 'done', [], 0, '0.10', '0.10', '0.10', True, []), R)
    check('U20. and the list of UPGRADE.cmd shows such a folder, as the version it was', find0 == {1: ['0.10'], 2: ['0.11']}, find0)
    o = fake_install(root, 'later', '0.10'); UPG.upgrade_in_place(new, o, yes=True, out=q); n12 = fake_install(root, 'n12', '0.12'); r0 = UPG._up_rec(o)
    def boom(*a, **k): os.makedirs(a[1], exist_ok=True); wr(f'{a[1]}/half.py', 'x'); raise OSError(28, 'No space left on device')
    UPG.shutil.copytree = boom; UPG.time = later()
    try: rc = UPG.upgrade_in_place(n12, o, yes=True, out=q)
    finally: UPG.shutil.copytree = cp0; UPG.time = time
    r1 = UPG._up_rec(o); check('U21. a later upgrade that fails leaves the way back to the version before that stood', rc == 5 and r1 == r0 and UPG.upgrade_status(o)['can_rollback'] and UPG.version_of(o) == '0.11', (rc, r0, r1))
    rt0 = UPG.shutil.rmtree; M = []; UPG.shutil.copytree = boom; UPG.shutil.rmtree = lambda *a, **k: None; UPG.time = later()          # (a file of the half copy is held open: it cannot be removed)
    try: rc = UPG.upgrade_in_place(n12, o, yes=True, out=M.append)
    finally: UPG.shutil.copytree = cp0; UPG.shutil.rmtree = rt0; UPG.time = time
    s1 = UPG._up_rec(o).get('status'); UPG.time = later()
    try: rc2 = UPG.upgrade_in_place(n12, o, yes=True, out=q)
    finally: UPG.time = time
    check('U22. when the previous program cannot be put back whole at once (a file held open), the window says so, and the next UPGRADE.cmd does it (it said "put back" and left half of it)', rc == 5 and s1 == 'moving' and 'עוד לא הוחזרה' in M[-1] and rc2 == 0 and UPG.version_of(o) == '0.12' and not os.path.exists(f'{o}/app/half.py'), (rc, s1, M[-2:], rc2))
    o = fake_install(root, 'asked', '0.10'); ran(o); cut(o, 2); wr(f'{o}/state/guardian.lock', '77'); wr(f'{o}/state/guardian.stop', 'upgrade: guardian 5'); rb = UPG.rollback(o, yes=True, out=q, stop=q)
    check('U29. ROLLBACK.cmd after an upgrade that was cut: a request to end that a new guardian left does not stay (the guardian of 0.10 would end at every start), and the guardian that runs keeps its lock', rb == 0 and UPG.version_of(o) == '0.10' and not os.path.exists(f'{o}/state/guardian.stop') and rd(f'{o}/state/guardian.lock') == '77', (rb, os.listdir(f'{o}/state')))
    o = fake_install(root, 'open', '0.10'); ran(o); had = sorted(os.path.join(r_, x)[len(o):] for r_, _, f_ in os.walk(o) for x in f_ if '/upgrades' not in r_); M = []
    def busy(a, b, *k):          # (Windows refuses to rename a folder with an open file in it; shutil.move then copies it and deletes until it reaches that file)
        if str(a).rstrip('/').endswith('/app'): raise PermissionError(13, 'open')
        return rp0(a, b, *k)
    UPG.os.replace = busy; rn0 = os.rename; os.rename = lambda a, b, *k: busy(a, b) if str(a).endswith('/app') else rn0(a, b, *k); rt0 = UPG.shutil.rmtree
    def half(a, *k, **kw):
        if str(a).endswith('/app'): os.remove(f'{a}/engine.py'); raise PermissionError(13, 'open')
        return rt0(a, *k, **kw)
    UPG.shutil.rmtree = half; UPG.time = later()
    try: rc = UPG.upgrade_in_place(new, o, yes=True, out=M.append)
    finally: UPG.os.replace = rp0; os.rename = rn0; UPG.shutil.rmtree = rt0; UPG.time = time
    now = sorted(os.path.join(r_, x)[len(o):] for r_, _, f_ in os.walk(o) for x in f_ if '/upgrades' not in r_ and 'app_before' not in r_ and x != 'engine.lock')
    check('U26. a file of the program that is open, so its folder cannot be renamed: the upgrade ends with the reason and no file of the version before is missing (it was copied, and deleted up to the open file)', rc == 5 and UPG.version_of(o) == '0.10' and now == had, (rc, [x for x in had if x not in now], [x for x in now if x not in had], M[-2:]))
    o = fake_install(root, 'cont', '0.10'); ran(o); cut(o, 1); n2 = fake_install(root, 'cont_new', '0.11'); code = f'import sys; sys.path.insert(0, {APP!r}); import instlock as I, time; k = I.acquire({o!r}, wait_s=0); print(bool(k), flush=True); time.sleep(60)'
    for x in ('state/heartbeat.csv', 'state/port.txt'):
        if os.path.exists(f'{o}/{x}'): os.remove(f'{o}/{x}')
    F0 = UPG.find_installs; UPG.find_installs = lambda home, *a: [d for d in F0(home, *a) if d['folder'] == os.path.abspath(o)]; p = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True)
    try:
        got = p.stdout.readline().strip(); c1 = UPG.auto_continue(n2, q, stop=q); there = os.path.exists(f'{o}/state/run.json'); p.kill(); p.wait(10); c2 = UPG.auto_continue(n2, q, stop=q)
    finally:
        UPG.find_installs = F0
        if p.poll() is None: p.kill()
    check('U27. START_WINDOWS.cmd in the new folder after an upgrade that was cut: the state is whole and the bot goes on there; while the upgrade still runs (it holds the lock of the folder) nothing is taken out of it', got == 'True' and not (c1 or {}).get('ok') and there and (c2 or {}).get('ok') and os.path.exists(f'{n2}/state/run.json') and not os.path.exists(f'{o}/state/run.json'), (got, c1, there, c2))
    M = []; rb = UPG.rollback(o, yes=True, out=M.append, stop=q); check('U28. ROLLBACK.cmd in a folder whose state has moved away says where it is and changes nothing (it reported success on a folder without a state)', rb == 2 and UPG.MOVED_NOTE in M[-1], (rb, M))
    o = fake_install(root, 'bad', '0.10'); UPG.upgrade_in_place(new, o, yes=True, out=q); own = '{"port": 5, "x": 1,,}'; wr(f'{o}/config.json', own); wr(f'{o}/{UPG.GOOD}', '{"port": 4}'); wr(f'{o}/state/guardian.lock', '77'); os.utime(f'{o}/state/guardian.lock', (time.time() - 500,) * 2); M = []; rb = UPG.rollback(o, yes=True, out=M.append, stop=q)
    kept = [x for x in os.listdir(f'{o}/upgrades') if x.startswith('config_before_rollback_')]
    check('U23. ROLLBACK.cmd while config.json has a mistake in it: V0.10, which ends with an error on it again and again, gets the settings the bot ran on; the owner\'s file is kept and named, and the copy of the settings goes (V0.10 does not refresh it)', rb == 0 and json.loads(rd(f'{o}/config.json')) == {'port': 4} and not os.path.exists(f'{o}/{UPG.GOOD}') and len(kept) == 1 and rd(f'{o}/upgrades/{kept[0]}') == own and any(kept[0] in x for x in M), (rb, rd(f'{o}/config.json'), kept, M))
    o = fake_install(root, 'gone', '0.10'); UPG.upgrade_in_place(new, o, yes=True, out=q); os.remove(f'{o}/config.json'); wr(f'{o}/{UPG.GOOD}', '{"port": 4}'); M = []; rb = UPG.rollback(o, yes=True, out=M.append, stop=q); g = try_(lambda: json.loads(rd(f'{o}/config.json')))
    check('U30. ROLLBACK.cmd in a folder whose config.json is gone: it is written again from the settings read last before that copy goes, and the window says so (V0.10 would start on the package\'s own settings)', rb == 0 and g == {'port': 4} and any('נכתב מחדש' in x for x in M), (rb, g, M))
    o = fake_install(root, 'st', '0.10'); wr(f'{o}/state/guardian.lock', '77'); wr(f'{o}/state/guardian.stop', 'upgrade x'); UPG.upgrade_in_place(new, o, yes=True, out=q); os.utime(f'{o}/state/guardian.lock', (time.time() - 500,) * 2); rb = UPG.rollback(o, yes=True, with_state=True, out=q, stop=q); g = [x for x in os.listdir(f'{o}/state') if x.startswith('guardian.')]
    check('U24. the same with the state of before the upgrade: the lock in the backup is unpacked with the time of now, and does not stay', rb == 0 and g == [] and os.path.exists(f'{o}/state/live/state.json'), (rb, g))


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
    check('U25. the window of START_WINDOWS.cmd that waits after the bot was stopped for an upgrade ends on the line it already read (UPGRADE.cmd and ROLLBACK.cmd replace the file meanwhile, and cmd would go on in the middle of another one)', sw.split(':upgraded')[1].split(':elsewhere')[0].rstrip().endswith('timeout /t 10 >nul & exit /b 0'))
    near = 'for /d %%D in ("%HERE%..\\..\\*") do if not defined PY if exist "%%~fD\\runtime\\python\\python.exe"'
    check('U15. UPGRADE.cmd and ROLLBACK.cmd find the Python of an install right under the disk (C:\\BTC_Bot_Live); without one UPGRADE.cmd no longer sends the owner to START_WINDOWS.cmd "once" (it takes the old bot over at once), but says that this is the other way', near in up and near in rb and 'run START_WINDOWS.cmd in this folder once' not in up.lower() and 'UPGRADE.cmd is not needed then' in up and 'START_WINDOWS.cmd in this folder once' not in rb)


for n_, f_ in (('config.json', conf_file), ('backup of the settings', conf_backup), ('guardian settings', conf_guardian), ('engine settings', conf_engine), ('guardian lock', guard_lock), ('guardian process', guard_process),
               ('upgrade folders', up_paths), ('upgrade twice', up_again), ('upgrade cut', up_cut), ('phone after a rollback', up_phone), ('engine in the new folder', up_engine)): sect(n_, f_)
EG.done()
