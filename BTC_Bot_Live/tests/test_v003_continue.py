"""V0.03: a new folder continues the previous one by itself (continuity.auto, the user's choice B). Until V0.02 a version installed in a
new folder started from nothing (9.9.23 on 7.12 and 9.9.24 on 9.12: state_existed false, 3 loop days, the real account from 9.12).
Now, at the first start: the old bot is asked to stop, its state, data, learn, keys and settings are MOVED here, real money stays as it
was, the Windows autostart is pointed here, MOVED_TO.txt says where it went, and a move back puts it all back."""
import os, sys, json, tempfile, shutil, http.server, threading, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import upgrade as UPG
fails = []; TMP = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))


def bot_folder(root, name, version, live=True, keys=True):
    f = os.path.join(root, name, 'BTC_Bot_Live'); os.makedirs(os.path.join(f, 'app'))
    open(os.path.join(f, 'app', 'engine.py'), 'w').write(f"PKG='BTC_Bot_Live_v{version}.zip'\n")
    open(os.path.join(f, 'config.example.json'), 'w').write(json.dumps(dict(port=8765, continuity=dict(auto=True), newkey=1)))
    if live is not None:
        os.makedirs(os.path.join(f, 'state', 'live')); os.makedirs(os.path.join(f, 'data', 'record')); os.makedirs(os.path.join(f, 'learn'))
        json.dump(dict(start='2026-12-09', v7_start='2026-12-08'), open(os.path.join(f, 'state', 'run.json'), 'w'))
        json.dump(dict(mode='live' if live else 'off', started_at=1796842080), open(os.path.join(f, 'state', 'live', 'state.json'), 'w'))
        json.dump(dict(ledger=dict(v7=[['2026-12-09', 1000.], ['2026-12-10', 1004.]])), open(os.path.join(f, 'state', 'loop.json'), 'w'))
        open(os.path.join(f, 'data', 'record', '2026-12-10_book10s.csv.gz'), 'wb').write(b'x' * 100)
        open(os.path.join(f, 'learn', 'forecasts.csv'), 'w').write('made,h\n2026-12-09,1\n')
        open(os.path.join(f, 'config.json'), 'w').write(json.dumps(dict(port=8770, mine=True)))
        open(os.path.join(f, 'state', 'heartbeat.csv'), 'w').write('1796842080\n')
        if keys: os.makedirs(os.path.join(f, 'secrets')); open(os.path.join(f, 'secrets', 'cex_keys.json'), 'w').write('{"key":"k","secret":"s"}')
    return f


root = tempfile.mkdtemp(); TMP.append(root)
old = bot_folder(root, 'BTC_Bot_Live_v0.02', '0.02', live=True)
new = bot_folder(root, 'BTC_Bot_Live_v0.03', '0.03', live=None)
appdata = tempfile.mkdtemp(); TMP.append(appdata); os.environ['APPDATA'] = appdata
sf = UPG._startup_file(); os.makedirs(os.path.dirname(sf)); open(sf, 'w').write(f'@echo off\nstart "BTC_Bot_Live" /min cmd /c ""{old}\\START_WINDOWS.cmd" /quiet"\n')
stops = []
def stop_ok(folder, log=None, wait_s=60): stops.append(folder); return True

# ---- 1. the switch
os.environ.pop('BOT_NO_CONTINUE', None); os.environ.pop('BOT_CONTINUE_ANY_OS', None)
check('1a. off on a non-Windows computer unless asked (tests and the build machine never move a folder by themselves)', sys.platform == 'win32' or UPG.continue_on(new) is False)
os.environ['BOT_CONTINUE_ANY_OS'] = '1'
check('1b. on when asked, from config.example.json before config.json exists', UPG.continue_on(new) is True)
os.environ['BOT_NO_CONTINUE'] = '1'; check('1c. BOT_NO_CONTINUE=1 (the test runners) turns it off', UPG.continue_on(new) is False); os.environ.pop('BOT_NO_CONTINUE')
check('1d. the earlier folder is a candidate (it has state, is not moved, is not a later version)', [d['version'] for d in UPG.continue_candidates(new)] == ['0.02'], UPG.continue_candidates(new))

# ---- 2. an old bot that does not stop: nothing moves
r = UPG.auto_continue(new, log=lambda *a: None, stop=lambda f, l=None, w=60: False)
check('2a. the old bot does not stop: nothing moves, the page is told to close its window (pending)', r and r.get('pending') and os.path.isdir(os.path.join(old, 'state')) and not os.path.exists(os.path.join(new, 'state', 'run.json')), r)

# ---- 3. the continuation
r = UPG.auto_continue(new, log=lambda *a: None, stop=stop_ok)
st = json.load(open(os.path.join(new, 'state', 'live', 'state.json')))
check('3a. the old bot was asked to stop first', stops == [old], stops)
check('3b. state, data, learn, keys and settings are now here (moved, not copied)', r and r['ok'] and set(r['moved']) == {'state', 'data', 'learn', 'secrets', 'config.json'}
      and all(os.path.exists(os.path.join(new, *p.split('/'))) for p in ('state/run.json', 'state/loop.json', 'data/record/2026-12-10_book10s.csv.gz', 'learn/forecasts.csv', 'secrets/cex_keys.json'))
      and not any(os.path.exists(os.path.join(old, d)) for d in ('state', 'data', 'learn', 'secrets', 'config.json')), r)
check('3c. real money stays as it was (live): the old folder has no keys left, so it cannot trade if it starts again', st.get('mode') == 'live' and not os.path.exists(os.path.join(old, 'secrets')))
cfg = json.load(open(os.path.join(new, 'config.json')))
check('3d. the user\'s settings are kept, and the keys this version adds are added', cfg.get('mine') is True and cfg.get('port') == 8770 and cfg.get('newkey') == 1 and set(r['config_added']) == {'newkey', 'continuity'}, (cfg, r.get('config_added')))
check('3e. the Windows autostart now starts the new folder', new in open(sf).read() and old not in open(sf).read() and r['autostart'] is True, open(sf).read())
check('3f. MOVED_TO.txt in the old folder names the new one', os.path.exists(os.path.join(old, UPG.MOVED_NOTE)) and new in open(os.path.join(old, UPG.MOVED_NOTE), encoding='utf-8').read())
check('3g. the continuation is written down (state/continued.json) and in install.json', json.load(open(os.path.join(new, 'state', 'continued.json')))['src'] == os.path.abspath(old)
      and json.load(open(os.path.join(new, 'state', 'install.json')))['history'][-1].get('upgraded_from') == '0.02')
check('3h. the moved folder is no longer a candidate, and a second start does nothing', UPG.continue_candidates(new) == [] and UPG.auto_continue(new, log=lambda *a: None, stop=stop_ok) is None)

# ---- 4. move back
b = UPG.move_back(new, log=lambda *a: None)
check('4a. move back: everything returns to the folder it came from, the note is removed, the autostart points back',
      b['ok'] and os.path.isfile(os.path.join(old, 'state', 'run.json')) and os.path.exists(os.path.join(old, 'secrets', 'cex_keys.json')) and not os.path.exists(os.path.join(new, 'state'))
      and not os.path.exists(os.path.join(old, UPG.MOVED_NOTE)) and old in open(sf).read(), b)
open(os.path.join(new, UPG.NO_CONTINUE), 'w').write('x')
check('4b. after a move back the new folder does not continue by itself again', UPG.continue_on(new) is False)
os.remove(os.path.join(new, UPG.NO_CONTINUE))

# ---- 5. what is not continued
root2 = tempfile.mkdtemp(); TMP.append(root2)
later = bot_folder(root2, 'BTC_Bot_Live_v0.09', '0.09', live=True); mine = bot_folder(root2, 'BTC_Bot_Live_v0.03', '0.03', live=None)
check('5a. a folder of a LATER version is never continued (no downgrade)', UPG.continue_candidates(mine) == [])
root3 = tempfile.mkdtemp(); TMP.append(root3)
o3 = bot_folder(root3, 'A', '9.9.24', live=True); n3 = bot_folder(root3, 'B', '0.03', live=True)
check('5b. a folder that already has its own state does not continue anything', UPG.auto_continue(n3, log=lambda *a: None, stop=stop_ok) is None and os.path.isdir(os.path.join(o3, 'state')))
root4 = tempfile.mkdtemp(); TMP.append(root4)
o4 = bot_folder(root4, 'A', '9.9.23', live=True); n4 = bot_folder(root4, 'B', '0.03', live=None)
os.makedirs(os.path.join(n4, 'state')); UPG.stage_continue(n4, o4)
# V0.10: a continue the user staged on the page is applied at start even where the automatic one is off (a move back, continuity.auto false,
# not Windows); V0.09 restarted the bot, said it continues, and moved nothing. BOT_NO_CONTINUE=1 (the test runners) still turns it off.
_nc = os.environ.pop('BOT_NO_CONTINUE', None); open(os.path.join(n4, UPG.NO_CONTINUE), 'w').write('x')
st5 = (UPG.continue_on(n4), UPG.continue_staged(n4)); os.environ['BOT_NO_CONTINUE'] = '1'; st5n = UPG.continue_staged(n4)
os.remove(os.path.join(n4, UPG.NO_CONTINUE)); os.environ.pop('BOT_NO_CONTINUE', None)
if _nc is not None: os.environ['BOT_NO_CONTINUE'] = _nc
check('5d. a continue staged on the page is applied even with the automatic continue off, but not under BOT_NO_CONTINUE=1', st5 == (False, True) and st5n is False, (st5, st5n))
# V0.10 (the adversarial verifier): continuity.staged false gives V0.09 back (a staged continue waits for the automatic one)
_nc = os.environ.pop('BOT_NO_CONTINUE', None); cj_ = os.path.join(n4, 'config.json'); open(cj_, 'w').write(json.dumps(dict(continuity=dict(staged=False))))
st6 = UPG.continue_staged(n4); os.remove(cj_); st6b = UPG.continue_staged(n4)
if _nc is not None: os.environ['BOT_NO_CONTINUE'] = _nc
check('5e. continuity.staged false: a continue staged on the page is not applied by itself (V0.09); true (the default): it is', st6 is False and st6b is True, (st6, st6b))
r4 = UPG.auto_continue(n4, log=lambda *a: None, stop=stop_ok)
check('5c. a continue staged from the page (after the first start made a fresh state): the fresh state is kept aside, the old one comes',
      r4 and r4['ok'] and r4['kept_aside'] and os.path.isfile(os.path.join(n4, 'state', 'run.json')) and not os.path.exists(os.path.join(n4, 'state', 'continue_from.json')), r4)

# ---- 6. the engine and the runners
eng = open(os.path.join(here, '..', 'app', 'engine.py'), encoding='utf-8').read()
check('6a. the engine continues before anything reads state, and only when the switch says so', eng.index('CONTINUED=UPG.auto_continue(HOME,print)') < eng.index('MIGRATED=UPG.apply_migration(HOME,print)') < eng.index('conf,CONFNOTE=CFL.load(CFG')
      and 'if (UPG.continue_on(HOME) or UPG.continue_staged(HOME)) and not TL.bot_running(' in eng)
check('6b. the page can continue now, or move back (each restarts the bot)', "self.path.startswith('/api/tools/continue')" in eng and "self.path.startswith('/api/tools/move_back')" in eng and "consent_ok('continue',b)" in eng)
ra = open(os.path.join(here, 'run_all.py'), encoding='utf-8').read(); ck = open(os.path.join(here, '..', 'app', 'checkrun.py'), encoding='utf-8').read(); mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
check('6c. the test runners never let a test folder continue another folder', "os.environ['BOT_NO_CONTINUE'] = '1'" in ra and "BOT_NO_CONTINUE='1'" in ck and "BOT_NO_CONTINUE='1'" in mu)
cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8'))
check('6d. the settings: continuity.auto and continuity.merge on, explained', cx['continuity']['auto'] is True and cx['continuity']['merge'] is True and cx['continuity']['_doc'])
os.environ.pop('BOT_CONTINUE_ANY_OS', None)
for t in TMP: shutil.rmtree(t, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
