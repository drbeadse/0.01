"""V0.11 stage 1, batch MB1B fix round: the verifier's findings on the development-rule bots (D1, D2, D6, D9) and the research-hygiene
foundation (X2), each reproduced on the first-round code and fixed.
UP  (serious) D9/D6: UPGRADE.cmd (app/upgrade.py) copied only app, frozen and tests, so the new tools/ folder (tools/ci: the bots, the per-run
    temporary root and the disk floor) never reached an install upgraded in place: tests/test_v011_mb1b.py failed 5 checks in CHECK.cmd and on
    the Ready page, and checkrun.py ran with no root and no floor. Now tools/ is a program folder (continuity.upgrade_tools, on); an upgrade that
    adds it records it and ROLLBACK.cmd sets it aside with the rest of the new program; off = stage 0.
TG  (serious) D1: the Telegram-token rule missed a token in the Bot API URL (https://api.telegram.org/bot<token>/sendMessage, the way the bot
    builds its own requests), and a high-entropy value assigned to a secret name was caught only between quotes (.cmd 'set X=...', .env, YAML).
MF  (serious) D9: tests/mutate.py never looked at the disk floor (checkrun.py and run_all.py did). It now refuses to start and stops before the
    next mutant below the floor, removes its root, exits 1 and writes no report.
RD  D9/D6: a run the disk floor stopped part way showed green on the Ready page (only _failed and _total were read); suitegate passed it.
FZ  D2: an empty or all-zero --base (a new branch's first push) was turned into "no base" in silence; now it is reported (diff_unavailable).
PR  X2: check_prereg took any committed text file inside the bot folder as a PREREG (a Python comment line read as a markdown heading); now only
    research_<folder>/PREREG*.md, as tools/ci/prereg_order.py reads them.
CV  D1 (smaller): a home path without a trailing slash, an address whose first two parts are under 10 (its third 100 or more) and any address
    after a word ending in 'r' ("server <address>" read as a version), Telegram chat ids, e-mails in data files and addresses in .jsonl records.
Each check fails on the first-round code and passes now. Throwaway folders inside the run's temporary root, fake installs and mock values only (every
secret-like value is assembled at run time, so none is in the repository): no internet, no keys, no real orders."""
import os, sys, json, re, shutil, tempfile, subprocess, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); PKGD = os.path.abspath(os.path.join(here, '..'))
CI = os.path.join(PKGD, 'tools', 'ci')
sys.path.insert(0, here); sys.path.insert(0, APP); sys.path.insert(0, CI)
os.environ['BOT_NO_CONTINUE'] = '1'
import eng993 as EG
from eng993 import check
import upgrade as UPG, ready as RDY, trials as TR
try:
    import common as C, privscan as PS, frozencheck as FZ, suitegate as SG, tmproot as TMR
except ImportError: C = PS = FZ = SG = TMR = None
PY = sys.executable
TMP = []


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def tmpdir(prefix='mb1bx_'):
    d = tempfile.mkdtemp(prefix=prefix); TMP.append(d); return d


def W(root, rel, text):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(text)
    return p


# ================================================================ UP: the in-place upgrade carries tools/
def fake_install(root, name, v, tools=None, cont=None):
    """a fake bot folder: app (its version in engine.py), frozen, tests, state, secrets; tools/ci/<marker> when tools is given"""
    d = os.path.join(root, name, 'BTC_Bot_Live')
    for x in ('app', 'frozen', 'tests', 'secrets', 'state/live', 'learn'): os.makedirs(os.path.join(d, x), exist_ok=True)
    W(d, 'app/engine.py', f"PKG='BTC_Bot_Live_v{v}.zip'\n"); W(d, f'app/only_{v}.py', 'x'); W(d, 'frozen/f.py', v); W(d, 'tests/test_x.py', v)
    W(d, 'secrets/cex_keys.json', '{"key":"K1","secret":"S1"}'); W(d, 'state/live/state.json', json.dumps({'mode': 'paper', 'n': 1}))
    W(d, 'config.json', json.dumps(dict({'port': 8765}, **({'continuity': cont} if cont else {}))))
    W(d, 'config.example.json', json.dumps({'port': 8765})); W(d, 'README.txt', v)
    if tools: W(d, f'tools/ci/{tools}', v)
    return d


def up():
    root = tmpdir('mb1bx_up_')
    new = fake_install(root, 'new', '0.11', tools='bots_0.11.py')
    old = fake_install(root, 'old', '0.10')                                   # a V0.10 install: no tools/
    rc = UPG.upgrade_in_place(new, old, yes=True, out=lambda *a: None)
    rec = json.load(open(os.path.join(old, 'upgrades', 'last.json'))) if os.path.isfile(os.path.join(old, 'upgrades', 'last.json')) else {}
    check('UP1. an in-place upgrade of an install without tools/ (V0.10) brings this version\'s tools/ (the CI bots, the per-run temporary root and the disk '
          'floor that CHECK.cmd uses) with app, frozen and tests, and records that it added it', rc == 0 and UPG.version_of(old) == '0.11'
          and os.path.isfile(os.path.join(old, 'tools', 'ci', 'bots_0.11.py')) and rec.get('added') == ['tools'] and rec.get('status') == 'done', (rc, rec, sorted(os.listdir(old))))
    rb = UPG.rollback(old, yes=True, out=lambda *a: None, stop=lambda *a: None)
    aside = [n for n in os.listdir(old) if n.startswith('app_rolledback_0.11')]
    check('UP2. ROLLBACK.cmd: the previous program (0.10, which had no tools/) is back whole, and the tools/ the upgrade added goes aside with the rest of the '
          'new program (never half of each version)', rb == 0 and UPG.version_of(old) == '0.10' and not os.path.exists(os.path.join(old, 'tools'))
          and aside and os.path.isfile(os.path.join(old, aside[0], 'tools', 'ci', 'bots_0.11.py')), (rb, sorted(os.listdir(old))))
    o2 = fake_install(root, 'o2', '0.11', tools='bots_0.11.py'); n2 = fake_install(root, 'n2', '0.12', tools='bots_0.12.py')
    rc2 = UPG.upgrade_in_place(n2, o2, yes=True, out=lambda *a: None); has12 = os.path.isfile(os.path.join(o2, 'tools', 'ci', 'bots_0.12.py')) and not os.path.exists(os.path.join(o2, 'tools', 'ci', 'bots_0.11.py'))
    rec2 = json.load(open(os.path.join(o2, 'upgrades', 'last.json'))); rb2 = UPG.rollback(o2, yes=True, out=lambda *a: None, stop=lambda *a: None)
    check('UP3. an install that already has tools/ (0.11 to 0.12): its tools/ is kept aside and replaced (nothing recorded as added), and a rollback brings the '
          'old tools/ back', rc2 == 0 and has12 and 'added' not in rec2 and rb2 == 0 and os.path.isfile(os.path.join(o2, 'tools', 'ci', 'bots_0.11.py'))
          and not os.path.exists(os.path.join(o2, 'tools', 'ci', 'bots_0.12.py')), (rc2, has12, rec2, rb2))
    o3 = fake_install(root, 'o3', '0.10', cont={'upgrade_tools': False}); rc3 = UPG.upgrade_in_place(new, o3, yes=True, out=lambda *a: None)
    rec3 = json.load(open(os.path.join(o3, 'upgrades', 'last.json')))
    check('UP4. continuity.upgrade_tools false: stage 0 (app, frozen and tests only; tools/ not copied, nothing recorded)', rc3 == 0 and UPG.version_of(o3) == '0.11'
          and not os.path.exists(os.path.join(o3, 'tools')) and 'added' not in rec3, (rc3, rec3))
    # the real package: every folder it ships is either replaced by an upgrade, a research folder, or the user's own (kept)
    cx = tmpdir('mb1bx_cx_'); shutil.copy(os.path.join(PKGD, 'config.example.json'), cx); prog = set(UPG.program_dirs(cx))
    t = None
    try: t = subprocess.run(['git', 'ls-files'], cwd=PKGD, capture_output=True, text=True, timeout=60)
    except Exception: pass
    if t is not None and t.returncode == 0 and t.stdout.strip():
        tops = {x.split('/')[0] for x in t.stdout.splitlines() if '/' in x}
    else: tops = {x for x in os.listdir(PKGD) if os.path.isdir(os.path.join(PKGD, x)) and not x.startswith(('.', '__', 'app_before_', 'app_rolledback_', 'state_'))} - set(UPG.KEEP) - {'upgrades'}
    miss = sorted(x for x in tops if x not in prog and not x.startswith('research_') and x not in UPG.KEEP)
    check('UP5. the shipped settings carry tools/ on upgrade, and every program folder of the package (tracked) is one an in-place upgrade replaces '
          '(research folders and the user\'s own folders apart)', 'tools' in prog and 'tools' in tops and miss == [] and json.load(open(os.path.join(PKGD, 'config.example.json'), encoding='utf-8'))['continuity'].get('upgrade_tools') is True,
          (sorted(prog), sorted(tops), miss))


sect('UP upgrade', up)


# ================================================================ D1: the scanner's new coverage
TOK = '12' + '34567890' + ':' + 'AAH' + 'x9Kq' * 8                               # assembled at run time: no literal token in the repository
SEC = 'Q7f' + 'Lp2Xw9Rt4Vb8Nm3Kd6Hs1Jg5'


def scan1(rel, text):
    F = []; PS.scan_text(rel, text, rel, F, tuple(PS.GROUPS)); return F


def rules_of(rel, text): return sorted({f['rule'] for f in scan1(rel, text)})


def d1():
    if PS is None: check('D1. the privacy scanner exists (tools/ci/privscan.py)', False); return
    url = scan1('notes/run.md', 'GET https://api.telegram.org/bot' + TOK + '/sendMessage?chat_id=1')
    fpy = scan1('app/x.py', "u = f'https://api.telegram.org/bot" + TOK + "/sendMessage'")
    ffile = scan1('notes/run.md', 'https://api.telegram.org/file/bot' + TOK + '/photos/a.jpg')
    check('TG1. a Telegram token inside the Bot API URL (bot<token>/sendMessage, as the bot builds its own requests; also the file URL and in Python) blocks, '
          'and the finding never shows the whole token', [f['rule'] for f in url] == ['telegram_token'] and any(f['rule'] == 'telegram_token' for f in fpy)
          and any(f['rule'] == 'telegram_token' for f in ffile) and not any(TOK in str(f) for f in url + fpy + ffile), (url, fpy, ffile))
    cases = {'s.cmd': 'set CEX_SECRET=' + SEC, 'q.cmd': 'set "CEX_SECRET=' + SEC + '"', '.env': 'CEX_API_KEY=' + SEC, 'c.yml': 'api_secret: ' + SEC,
             'n.md': 'the token: ' + SEC + ' was pasted', 'a.py': 'x = 1   # set CEX_SECRET=' + SEC}
    got = {k: rules_of(k, v) for k, v in cases.items()}
    clean = {k: rules_of(k, v) for k, v in {'b.py': 'api_secret = cfg.get_apiSecret2Value', 'c.py': "x = '#'; api_secret = cfg.apiSecretValue2Long",
                                              'd.md': 'api_key: secrets/cex_keys.json', 'e.cmd': 'set TOKEN_FILE=state\\token.txt', 'f.yml': 'token: YOUR_TOKEN_HERE_PLEASE_1'}.items()}
    check('TG2. a high-entropy value assigned to a secret name without quotes (a .cmd set, set "X=...", an .env line, YAML, a note, a Python comment) blocks; '
          'a Python expression, a path and a placeholder do not', all(v == ['secret_assignment'] for v in got.values()) and all(v == [] for v in clean.values()), (got, clean))
    hp = {k: rules_of('n.md', v) for k, v in {'noslash': 'cd /home/' + 'jdoe', 'users': 'open /Users/' + 'jdoe', 'generic': 'cd /home/user', 'dot': 'it is in /home/user.',
                                                'ci': 'runs in /home/runner'}.items()}
    check('CV1. a personal home folder without a trailing slash (cd /home/<name>) blocks; the build machines\' generic accounts do not, also at a sentence\'s end',
          hp == {'noslash': ['home_path'], 'users': ['home_path'], 'generic': [], 'dot': [], 'ci': []}, hp)
    ip = {k: rules_of('n.md', v) for k, v in {'small': 'it answered from ' + '5.3.' + '120.77', 'server': 'the server ' + '84.229.' + '13.7' + ' answered',
                                                'ver': 'version 9.9.24.1, section 8.2.1.3, Backtrader 1.9.78.123', 'rver': 'r9.9.24.1'}.items()}
    check('CV2. an address whose first two parts are under 10 but whose third is 100 or more and an address after a word ending in "r" ("server ...") '
          'block; versions and section numbers do not', ip == {'small': ['public_ipv4'], 'server': ['public_ipv4'], 'ver': [], 'rver': []}, ip)
    cid = '58' + '1937' + '2640'
    ch = {k: rules_of(f, v) for k, (f, v) in {'json': ('a.json', '{"chat_id": "' + cid + '"}'), 'url': ('n.md', '?chat_id=' + cid + '&text=x'),
                                               'py': ('a.py', 'telegram_chat_id = ' + cid), 'mock1': ('a.py', "telegram_chat_id='424242'"), 'mock2': ('a.json', '{"chat_id": "123456789"}'),
                                               'mock3': ('a.py', "dict(chat_id='777')")}.items()}
    shown = scan1('a.json', '{"chat_id": "' + cid + '"}')
    check('CV3. a Telegram chat id (a person\'s Telegram account) assigned to chat_id blocks (group ids); a test\'s made-up one (short, repeated or consecutive '
          'digits) does not, and the finding is redacted', ch == {'json': ['telegram_chat_id'], 'url': ['telegram_chat_id'], 'py': ['telegram_chat_id'], 'mock1': [], 'mock2': [], 'mock3': []}
          and all(f['group'] == 'ids' for f in shown) and not any(cid in str(f['text']) for f in shown), (ch, shown))
    mail = 'jdoe' + '@' + 'mailhost' + '.net'; ipx = '84.229.' + '13.7'
    dt = {k: rules_of(f, v) for k, (f, v) in {'jsonl_mail': ('out/x.jsonl', '{"who": "' + mail + '"}'), 'csv_mail': ('out/x.csv', 'a,' + mail),
                                               'jsonl_ip': ('out/x.jsonl', '{"from": "' + ipx + '"}'), 'csv_ip': ('out/x.csv', '2024-01-01,' + ipx)}.items()}
    check('CV4. data files: an e-mail in a .jsonl or .csv record and an address in a .jsonl record block; an address-like value in a market-data .csv does not',
          dt == {'jsonl_mail': ['email'], 'csv_mail': ['email'], 'jsonl_ip': ['public_ipv4'], 'csv_ip': []}, dt)
    r = tmpdir('mb1bx_priv_')
    W(r, 'BTC_Bot_Live/app/x.py', 'x = 1\n'); W(r, 'BTC_Bot_Live/tests/t.py', 'x = 1\n'); W(r, 'BTC_Bot_Live/START_X.cmd', 'set CEX_SECRET=' + SEC + '\n')
    W(r, 'BTC_Bot_Live/notes.md', 'curl https://api.telegram.org/bot' + TOK + '/getMe\n')
    rc = subprocess.run([PY, os.path.join(CI, 'privscan.py'), '--root', r], capture_output=True, text=True)
    check('TG3. the bot as CI runs it: exit 1 on a tree whose only secrets are an unquoted .cmd secret and a token in a Bot API URL, and the printed lines are '
          'redacted', rc.returncode == 1 and 'telegram_token' in rc.stdout and 'secret_assignment' in rc.stdout and TOK not in rc.stdout and SEC not in rc.stdout, rc.stdout[-700:])


sect('D1 coverage', d1)


# ================================================================ MF: the mutation run's disk floor
FAKE_TEST = ('import os\nt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "x.py")).read()\n'
             'print("PASS the fake module is whole" if "A = 1" in t else "FAIL the fake module is broken")\nraise SystemExit(0 if "A = 1" in t else 1)\n')
DRIVER = '''import sys, os, json
h = sys.argv[1]; mode = sys.argv[2]
sys.path.insert(0, os.path.join(h, 'tools', 'ci')); sys.path.insert(0, os.path.join(h, 'tests'))
import tmproot as TMR
n = [0]; f0 = TMR.Root.floor_ok
def fo(self):
    n[0] += 1
    if mode == 'mid' and n[0] > 1: return False, 'test floor reached'
    return f0(self)
TMR.Root.floor_ok = fo
import mutate as M
M.MUT = [('x.py', 'A = 1', 'A = 2', 'test_fake.py', 'fake 1'), ('x.py', 'A = 1', 'A = 3', 'test_fake.py', 'fake 2')]
o = M.main()
print('RESULT ' + json.dumps(dict(n=o['n'], caught=o['caught'], stopped=o.get('stopped'))))
'''


def mut_home(floor_pct=10, floor_gb=5):
    """a tiny bot folder for tests/mutate.py: this release's mutate.py and tools/ci (with the given floors), app/x.py, frozen/, the fake test"""
    h = tmpdir('mb1bx_mh_'); W(h, 'app/x.py', 'A = 1\n'); W(h, 'frozen/f.txt', 'f'); W(h, 'config.example.json', '{}'); W(h, 'tests/test_fake.py', FAKE_TEST)
    shutil.copy(os.path.join(here, 'mutate.py'), os.path.join(h, 'tests', 'mutate.py'))
    shutil.copytree(CI, os.path.join(h, 'tools', 'ci'), ignore=shutil.ignore_patterns('__pycache__'))
    p = os.path.join(h, 'tools', 'ci', 'rules.toml'); t = open(p, encoding='utf-8').read()
    open(p, 'w', encoding='utf-8').write(t.replace('disk_floor_pct = 10', f'disk_floor_pct = {floor_pct}').replace('disk_floor_gb = 5', f'disk_floor_gb = {floor_gb}'))
    W(h, 'driver.py', DRIVER)
    return h


def run_env(sysd, **kw):
    e = dict(os.environ, BOT_HALT_MODE='stop', BOT_NO_CONTINUE='1', TMPDIR=sysd, TEMP=sysd, TMP=sysd)
    for k in ('BOT_TEST_DISK_FLOOR', 'BOT_TEST_TMPROOT'): e.pop(k, None)
    e.update(kw); return e


def result(so):
    m = re.search(r'^RESULT (.*)$', so, re.M)
    return json.loads(m.group(1)) if m else None


def mf():
    if TMR is None: check('MF. the temporary root exists (tools/ci/tmproot.py)', False); return
    hl = mut_home(100, 1000000); sysd = tmpdir('mb1bx_sys_')
    r = subprocess.run([PY, os.path.join(hl, 'tests', 'mutate.py'), 'test_v001_version.py'], capture_output=True, text=True, env=run_env(sysd), timeout=600)
    check('MF1. below the disk floor a mutation run refuses to start: it says why, runs no mutant, exits 1, removes its temporary root and writes no report',
          r.returncode == 1 and 'STOPPED:' in r.stdout and not re.search(r'^(CAUGHT|MISSED) ', r.stdout, re.M) and 'Traceback' not in r.stderr
          and os.listdir(sysd) == [] and not os.path.exists(os.path.join(hl, 'app', 'mutation_report.json')), (r.returncode, r.stdout[-500:], r.stderr[-500:], os.listdir(sysd)))
    hm = mut_home(); sysd2 = tmpdir('mb1bx_sys_')
    r2 = subprocess.run([PY, os.path.join(hm, 'driver.py'), hm, 'mid'], capture_output=True, text=True, env=run_env(sysd2), timeout=600); o2 = result(r2.stdout)
    check('MF2. the disk falls below the floor during a mutation run: the run stops before the next mutant (the first ran and was caught), removes its root and '
          'writes no report', o2 == dict(n=1, caught=1, stopped='test floor reached') and os.listdir(sysd2) == [] and not os.path.exists(os.path.join(hm, 'app', 'mutation_report.json')),
          (o2, r2.stdout[-400:], r2.stderr[-600:], os.listdir(sysd2)))
    hf = mut_home(100, 1000000); sysd3 = tmpdir('mb1bx_sys_')
    r3 = subprocess.run([PY, os.path.join(hf, 'driver.py'), hf, 'all'], capture_output=True, text=True, env=run_env(sysd3, BOT_TEST_DISK_FLOOR='off'), timeout=600); o3 = result(r3.stdout)
    check('MF3. the floor off (harness.disk_floor off, or BOT_TEST_DISK_FLOOR=off): stage 0, every mutant runs whatever the free disk, and the full run writes its report',
          o3 == dict(n=2, caught=2, stopped=None) and os.path.isfile(os.path.join(hf, 'app', 'mutation_report.json')), (o3, r3.stdout[-400:], r3.stderr[-600:]))


sect('MF mutation floor', mf)


# ================================================================ RD: a stopped run is not green (the Ready page, the suite gate)
def harness_home(tests):
    h = tmpdir('mb1bx_h_'); os.makedirs(os.path.join(h, 'app')); shutil.copy(os.path.join(APP, 'checkrun.py'), os.path.join(h, 'app'))
    shutil.copytree(CI, os.path.join(h, 'tools', 'ci'), ignore=shutil.ignore_patterns('__pycache__'))
    for n, t in tests.items(): W(h, 'tests/' + n, t)
    return h


def rd():
    if SG is None: check('RD. the suite gate exists (tools/ci/suitegate.py)', False); return
    h = harness_home({'test_a.py': 'print("PASS a")\n', 'test_b.py': 'print("PASS b")\n'})
    p = os.path.join(h, 'tools', 'ci', 'rules.toml'); t = open(p, encoding='utf-8').read()
    open(p, 'w', encoding='utf-8').write(t.replace('disk_floor_pct = 10', 'disk_floor_pct = 100').replace('disk_floor_gb = 5', 'disk_floor_gb = 1000000'))
    sysd = tmpdir('mb1bx_sys_'); calls = []
    # the floor gives way after the first file (a disk that fills during the run): the floor function of the copied tmproot is wrapped by a sitecustomize
    W(h, 'site/sitecustomize.py', 'import sys, os\nsys.path.insert(0, os.path.join(os.environ["MB1BX_HOME"], "tools", "ci"))\nimport tmproot as T\nn = [0]\nf0 = T.Root.floor_ok\n'
                                  'def fo(self):\n    n[0] += 1\n    return (True, "") if n[0] == 1 else f0(self)\nT.Root.floor_ok = fo\n')
    r = subprocess.run([PY, os.path.join(h, 'app', 'checkrun.py')], capture_output=True, text=True, timeout=600,
                       env=run_env(sysd, MB1BX_HOME=h, PYTHONPATH=os.path.join(h, 'site')))
    res = json.load(open(os.path.join(h, 'app', 'test_results.json'), encoding='utf-8'))
    row = next((x for x in RDY.check(h, dict(tests=res))['checks'] if x['name'] == 'בדיקות החבילה'), None)
    green = dict(res); green.pop('_stopped', None); row_g = next(x for x in RDY.check(h, dict(tests=green))['checks'] if x['name'] == 'בדיקות החבילה')
    check('RD1. the disk floor stops a CHECK.cmd run after its first file: test_results.json says _stopped with _failed 0, the run exits 1, and the Ready page no '
          'longer shows "the package\'s tests" green (it says the run stopped and what to do); the same counts without the stop stay green',
          r.returncode == 1 and res.get('_stopped') and res.get('_failed') == 0 and 'test_a.py' in res and 'test_b.py' not in res and row is not None and row['ok'] is False
          and 'נעצרה' in row['detail'] and row['todo'] and row_g['ok'] is True, (r.returncode, res, row, row_g))
    J = SG.judge(res, None, rules={}, upgrade=False); fl = W(tmpdir(), 'floor.json', json.dumps(dict(total=0, files=0)))
    check('RD2. the suite gate fails a run the disk floor stopped part way, and such a run never raises the floor', any(f['rule'] == 'stopped' and f['block'] for f in J)
          and SG.raise_floor(res, fl) is None and SG.judge(green, None, rules={}, upgrade=False) == [], J)


sect('RD stopped run', rd)


# ================================================================ FZ: an empty or all-zero base is reported
def fz():
    if FZ is None: check('FZ. the frozen-manifest bot exists (tools/ci/frozencheck.py)', False); return
    z = FZ.resolve_base('0' * 40); e = FZ.resolve_base(''); n = FZ.resolve_base(None); g = FZ.resolve_base('abc123')
    r = subprocess.run([PY, os.path.join(CI, 'frozencheck.py'), '--base', '0' * 40], capture_output=True, text=True)
    r2 = subprocess.run([PY, os.path.join(CI, 'frozencheck.py'), '--base', ''], capture_output=True, text=True)
    r3 = subprocess.run([PY, os.path.join(CI, 'frozencheck.py')], capture_output=True, text=True)
    check('FZ1. an all-zero base (a new branch\'s first push) or an empty one (an event without "before") is reported as diff_unavailable, not passed in silence '
          '(checks 1-3 still ran; a note, never blocking); no --base asks no diff; a real base is used', z[0] is None and z[1]['rule'] == 'diff_unavailable' and not z[1]['block']
          and e[0] is None and e[1]['rule'] == 'diff_unavailable' and n == (None, None) and g == ('abc123', None)
          and r.returncode == 0 and 'diff_unavailable' in r.stdout and r2.returncode == 0 and 'diff_unavailable' in r2.stdout and 'diff_unavailable' not in r3.stdout, (z, e, n, g, r.stdout[-400:], r2.stdout[-300:]))


sect('FZ base', fz)


# ================================================================ PR: a PREREG id names a PREREG file
PREREG = '# research_X: pre-registration\n\n## B1.1 the arm\n\nArm a: 30 days.\n'
PYTXT = '"""not a pre-registration"""\n# B1.1 a comment that reads like a heading\nx = 1\n'


def pr():
    old = TR.hygiene(); yes = lambda p: True
    try:
        r = tmpdir('mb1bx_pre_')
        for rel, t in (('research_X/PREREG.md', PREREG), ('research_X/PREREG_b.md', PREREG), ('research_X/NOTES.md', PREREG), ('research_X/sub/PREREG.md', PREREG),
                       ('notes/PREREG.md', PREREG), ('app/x.py', PYTXT)): W(r, rel, t)
        ids = {rel: TR.prereg_id(os.path.join(r, rel), 'B1.1', root=r) for rel in ('research_X/PREREG.md', 'research_X/PREREG_b.md', 'research_X/NOTES.md', 'research_X/sub/PREREG.md', 'notes/PREREG.md', 'app/x.py')}
        got = {rel: TR.check_prereg(pid, r, committed=yes)['code'] for rel, pid in ids.items()}
        check('PR1. a PREREG id names a pre-registration file of a research folder (research_<folder>/PREREG*.md): a committed Python file whose comment reads like '
              'a heading, a note in a research folder, a PREREG file outside a research folder or below it are refused (not_prereg)',
              got == {'research_X/PREREG.md': 'ok', 'research_X/PREREG_b.md': 'ok', 'research_X/NOTES.md': 'not_prereg', 'research_X/sub/PREREG.md': 'not_prereg',
                      'notes/PREREG.md': 'not_prereg', 'app/x.py': 'not_prereg'}, got)
        TR.set_hygiene('on'); T = TR.Trials(tmpdir('mb1bx_trh_'))
        try: TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), prereg=ids['app/x.py'], root=r, committed=yes); code = None
        except TR.PreregRefused as e_: code = e_.code
        ok_ = TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), prereg=ids['research_X/PREREG.md'], root=r, committed=yes)
        TR.PREREG_FILE_ONLY = False
        try: off_ = TR.check_prereg(ids['app/x.py'], r, committed=yes)['code']
        finally: TR.PREREG_FILE_ONLY = True
        check('PR2. enforce.hygiene on: a confirmatory run whose PREREG id names a Python file is refused (not_prereg) and not counted; one that names the research '
              'folder\'s PREREG.md is confirmatory; PREREG_FILE_ONLY off gives the first round back (any committed text file)', code == 'not_prereg' and ok_.label == 'confirmatory'
              and len(T.rows()) == 1 and off_ == 'ok' and 'not_prereg' in TR.CODES, (code, ok_.label, T.rows(), off_))
    finally: TR.set_hygiene(old)


sect('PR prereg file', pr)


# ================================================================ the documentation and the mutation entries
def wiring():
    cx = json.load(open(os.path.join(PKGD, 'config.example.json'), encoding='utf-8')); dv = cx['_doc_V0.11']
    check('W1. continuity.upgrade_tools is documented in its section and in _doc_V0.11; the disk-floor and scanner docs name the fix round',
          'upgrade_tools' in cx['continuity']['_doc'] and 'continuity.upgrade_tools' in dv and 'tests/mutate.py' in dv['harness.disk_floor'] and 'סבב תיקונים' in dv['tools/ci/privscan.py'])
    mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    mine = re.findall(r"\('([^']+)', .*?'test_v011_mb1b_fix\.py'", mu)
    check('W2. tests/mutate.py has an entry per fixed behaviour, run against this file (upgrade, rollback, Telegram URL, unquoted secret, home path, the two address '
          'rules, chat id, data e-mails and addresses, the mutation floor, the Ready page, the suite gate, the base note, the PREREG file)', len(mine) >= 15
          and all(any(f.endswith(x) for f in mine) for x in ('upgrade.py', 'privscan.py', 'tests/mutate.py', 'ready.py', 'suitegate.py', 'frozencheck.py', 'trials.py')), mine)


sect('wiring', wiring)
for d in TMP: shutil.rmtree(d, ignore_errors=True)
EG.done()
