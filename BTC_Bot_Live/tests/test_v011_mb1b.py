"""V0.11 stage 1, batch MB1B: the mechanism foundations of the rule-enforcement design, part II: the development-rule bots (recommendations
Part A.2, batch B1) and the research-hygiene foundation (A.4 X2).
D1  tools/ci/privscan.py: the privacy and secret scanner blocks keys, private paths and ids, and reports amounts and jurisdiction statements,
    on a seeded fixture tree (the secrets are assembled at run time: no literal one is in the repository); never reads state/, secrets/ or a
    config.json; the repository itself has no blocking finding (market-data CSVs with address-like digits never block).
D2  tools/ci/frozencheck.py: the frozen manifest blocks a tampered fixture (a changed file, a file changed with its SHA256 line, an unlisted
    file); the real frozen/ passes.
D6  tools/ci/suitegate.py: a timeout counts as a failure (also when its row counts no fail), the count ratchet, stale results, the upgrade
    fixtures (tests/fixtures/upgrade_v010, written by the V0.10 release code) are loaded by this release: books, orders, the first start of the
    guard state (no REDUCING), a step, the trial register and the V0.10 settings against the switch registry.
D9  tools/ci/tmproot.py and tools/ci/tmpleak.py: the per-run temporary root of app/checkrun.py, tests/run_all.py and tests/mutate.py (stage 0:
    a test's mkdtemp() stays in the system temporary folder; reproduced here), a leak outside the root blocks, clean mode reports and never
    deletes, stale roots of dead runs only, the disk floor, the size cap.
X2  app/trials.py (enforce.hygiene): a counted research run without a committed PREREG id is refused; every run (the factory's, the rule
    tests of the AI and the analyst, reruns) is registered under the hash of its config, data window and code; tools/ci/prereg_order.py.
Each check fails on the stage-0 code (the bots, the root and the run register do not exist there) and passes on the change; each switch off
gives stage 0 back. Throwaway folders (inside the run's temporary root), mock values only: no internet, no keys, no real orders."""
import os, sys, json, time, copy, re, shutil, tempfile, subprocess, traceback, hashlib
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); PKGD = os.path.abspath(os.path.join(here, '..'))
CI = os.path.join(PKGD, 'tools', 'ci')
sys.path.insert(0, here); sys.path.insert(0, APP); sys.path.insert(0, CI)
os.environ['BOT_NO_CONTINUE'] = '1'
import numpy as np, pandas as pd
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, policy as PL, trials as TR, harness as HN, ruletest as RT, factory as FAC
import checkrun as CK
try:
    import common as C, privscan as PS, frozencheck as FZ, suitegate as SG, tmproot as TMR, tmpleak as TL, prereg_order as PO
except ImportError: C = PS = FZ = SG = TMR = TL = PO = None
PY = sys.executable
TMP = []


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def tmpdir(prefix='mb1b_'):
    d = tempfile.mkdtemp(prefix=prefix); TMP.append(d); return d


def W(root, rel, text, mode='w'):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, mode, encoding=None if 'b' in mode else 'utf-8') as f: f.write(text)
    return p


def has_git():
    try: return subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=PKGD, capture_output=True, timeout=30).returncode == 0
    except Exception: return False


GIT = has_git()


# ================================================================ D1: the privacy and secret scanner
# the seeded secrets, assembled at run time so that no literal one is in the repository (the scanner reads this file too)
TG_TOKEN = '12345' + '6789' + ':' + 'AAH' + 'x9Kq' * 8
ANT_KEY = 'sk-' + 'ant-' + 'api03-' + 'Zq8Rw' * 6
API_SECRET = 'Q7f' + 'Lp2Xw9Rt4Vb8Nm3Kd6Hs1Jg5'
CID_REAL = 'bl' + 'co' + '1794693811918' + '42'
WINP = 'C:' + '\\Users\\' + 'jdoe' + '\\Desktop\\bot'
HOMEP = '/home/' + 'jdoe' + '/bot/app'
MAIL = 'jdoe' + '@' + 'mailhost' + '.net'
IPV4 = '84.' + '229.' + '13.' + '7'


def privacy_fixture(clean=False):
    """a tiny fake repository: BTC_Bot_Live/ with app, tests, a .txt and research_V0.11/out; research_notes/ beside it"""
    r = tmpdir('mb1b_priv_')
    if clean:
        W(r, 'BTC_Bot_Live/app/x.py', '"""docs: set your key in the page (sk-ant-...)."""\napi_key = "YOUR_KEY_HERE"\nCID = "bl" + "co" + str(1800000010000) + "81"\n'
          'MOCK = "blco180000001000081"\nACCOUNT = dict(account_id="sub1")\nIP = "127.0.0.1"; LAN = "192.168.1.10"; V = "9.9.24.1"\n'
          'MAIL = "someone@example.com"\nH = "/home/user/0.01/x"\n')
        W(r, 'BTC_Bot_Live/research_V0.11/out/prices.csv', 'day,close\n2024-01-01,' + IPV4 + '\n2024-01-02,42150.5\n')
        W(r, 'BTC_Bot_Live/research_V0.11/out/D8/sim.json', json.dumps(dict(cid=CID_REAL)))           # a simulated order of the bot's code in a research output
        W(r, 'BTC_Bot_Live/tests/test_x.py', 'trial = dict(key="e26d775b3aa394e9e8d7088a4944d5c0d02771772353f0a68b6e444923dbf6df")\n')
    else:
        W(r, 'BTC_Bot_Live/app/x.py', f'TOKEN = "{TG_TOKEN}"\nCLAUDE = "{ANT_KEY}"\napi_secret = "{API_SECRET}"\n')
        W(r, 'BTC_Bot_Live/tests/test_x.py', f'CID = "{CID_REAL}"\nACC = {{"account_' + f'id": "up{738291}"}}\nP = r"{WINP}"\nQ = "{HOMEP}"\n')
        W(r, 'BTC_Bot_Live/app/page.html', f'<a href="mailto:{MAIL}">mail</a> <span>{IPV4}</span>\n')
        W(r, 'BTC_Bot_Live/state/live/state.json', json.dumps(dict(tok=TG_TOKEN)))          # a forced add: the name blocks; its content is never read
        W(r, 'BTC_Bot_Live/config.json', json.dumps(dict(telegram_token=TG_TOKEN)))
        W(r, 'BTC_Bot_Live/README.txt', 'The account held 1,234$ in USD after the deposit.\n')
        W(r, 'research_notes/x/tax.md', 'In Germany the capital gains tax on coins held over a year is zero.\n')
    return r


def d1():
    if PS is None: check('D1. the privacy scanner exists (tools/ci/privscan.py)', False); return
    r = privacy_fixture()
    F = PS.scan(r, rules={})                  # rules.toml defaults: keys, paths, ids block; numbers, jurisdiction report
    rules = {f['rule'] for f in F if f['block']}; rep = {f['rule'] for f in F if not f['block']}
    want = {'telegram_token', 'anthropic_key', 'secret_assignment', 'client_order_id', 'account_id', 'windows_profile_path', 'home_path', 'email', 'public_ipv4',
            'private_folder_path', 'config_json'}
    check('D1a. the seeded fixture: every blocking rule fires (Telegram token, Anthropic key, a high-entropy secret, a client order id, an account_id, a Windows profile '
          'path, a personal home path, an e-mail, a public IPv4, a committed state/ file, a config.json)', want <= rules, sorted(want - rules))
    check('D1a. the Telegram token rule fires on its own seeded line (the mutation target)', any(f['rule'] == 'telegram_token' and f['file'].endswith('app/x.py') and f['block'] for f in F),
          [(f['rule'], f['where']) for f in F][:12])
    check('D1b. amounts next to account words and a country-specific tax statement are reported, never blocking (the flag names no jurisdiction)',
          {'amount_near_account_word', 'jurisdiction_statement'} <= rep and not any(f['block'] for f in F if f['group'] in ('numbers', 'jurisdiction'))
          and all('Germany' not in f['text'] for f in F if f['group'] == 'jurisdiction'), sorted(rep))
    check('D1c. a file under state/ and a config.json are flagged by name only: their content (a token) is never read, and no output shows a whole secret',
          not any(f['file'].endswith(('state.json', 'config.json')) and f['rule'] == 'telegram_token' for f in F) and not any(TG_TOKEN in str(f) or ANT_KEY in str(f) or API_SECRET in str(f) for f in F))
    rc = subprocess.run([PY, os.path.join(CI, 'privscan.py'), '--root', r], capture_output=True, text=True, env=dict(os.environ, BOT_CI_PRIVACY_KEYS='block'))
    check('D1d. the bot as CI runs it: exit 1 on the seeded fixture, and the printed lines are redacted', rc.returncode == 1 and TG_TOKEN not in rc.stdout and 'telegram_token' in rc.stdout, rc.stdout[-600:])
    c = privacy_fixture(clean=True); F2 = PS.scan(c, rules={})
    check('D1e. the clean fixture passes: placeholders, made-up ids with a round clock, a mock sub-account, private and version-like addresses, example domains, a '
          'digest assigned to "key", the build machines\' generic home folder, address-like digits in a market-data CSV of research_V0.11/out, and a simulated order id '
          'in a research output (reported only)',
          not [f for f in F2 if f['block']] and any(f['group'] == 'research_ids' and f['file'].endswith('sim.json') for f in F2), [(f['rule'], f['where'], f['text']) for f in F2 if f['block']])
    rep_only = dict(keys='report', paths='report', ids='report')
    F3 = PS.scan(r, rules=dict(privacy=rep_only)); bl = PS.scan(r, rules={}, baseline=None)
    base = W(tmpdir(), 'b.json', json.dumps(dict(accepted=[dict(fp=f['fp'], rule=f['rule'], file=f['file'], reason='reviewed in the test') for f in bl if f['rule'] == 'telegram_token'])))
    F4 = PS.scan(r, rules={}, baseline=base)
    check('D1f. the modes: every group in report mode blocks nothing (the "off" analogue); a reviewed finding in the baseline (by fingerprint, no secret in the file) '
          'no longer blocks while the rest still do', not any(f['block'] for f in F3) and not any(f['block'] for f in F4 if f['rule'] == 'telegram_token')
          and any(f['block'] for f in F4 if f['rule'] == 'anthropic_key') and TG_TOKEN not in open(base, encoding='utf-8').read())
    if GIT:
        R = PS.scan(C.repo_root(), rules=C.load_rules())
        check('D1g. the repository itself (tracked and untracked-not-ignored files): no blocking finding (research_V0.11/out\'s market-data CSVs included)',
              not [f for f in R if f['block']], [(f['rule'], f['where'], f['text']) for f in R if f['block']][:10])
    else: print('note: D1g skipped (no git checkout here: the repository rule is about committed files)')
    rt = C.load_rules()
    check('D1h. rules.toml: keys, paths and ids block; numbers, the jurisdiction flag and order-id shapes in research outputs report',
          [C.mode('privacy', g, rules=rt) for g in ('keys', 'paths', 'ids', 'research_ids', 'numbers', 'jurisdiction')] == ['block', 'block', 'block', 'report', 'report', 'report'])


sect('D1 privacy', d1)


# ================================================================ D2: the frozen manifest
def frozen_home():
    h = tmpdir('mb1b_frz_'); shutil.copytree(os.path.join(PKGD, 'frozen'), os.path.join(h, 'frozen'), ignore=shutil.ignore_patterns('__pycache__')); return h


def d2():
    if FZ is None: check('D2. the frozen-manifest bot exists (tools/ci/frozencheck.py)', False); return
    pin = C.setting('frozen', 'manifest_sha256')
    h = frozen_home(); F0 = FZ.check(h, pinned=pin)
    check('D2a. an untouched copy of frozen/ passes (every line of SHA256, the pinned hash of SHA256 itself, no unlisted file)', F0 == [] and pin == FZ.sha256_file(os.path.join(PKGD, 'frozen', 'SHA256')), F0)
    t = frozen_home(); p = os.path.join(t, 'frozen', 'reverse_bot_v7.py'); b = open(p, 'rb').read(); open(p, 'wb').write(b.replace(b'=', b'= ', 1))
    F1 = FZ.check(t, pinned=pin)
    check('D2b. the tampered fixture (one character of the V7 code changed) is caught by the hash comparison', any(f['rule'] == 'hash_mismatch' and f['where'].endswith('reverse_bot_v7.py') for f in F1), F1)
    rc = subprocess.run([PY, os.path.join(CI, 'frozencheck.py'), '--home', t], capture_output=True, text=True)
    check('D2c. the bot as CI runs it fails on the tampered fixture and passes on the real folder', rc.returncode == 1 and subprocess.run([PY, os.path.join(CI, 'frozencheck.py')], capture_output=True).returncode == 0, rc.stdout[-400:])
    t2 = frozen_home(); p2 = os.path.join(t2, 'frozen', 'rf_daily.csv'); open(p2, 'a').write('2099-01-01,0.1\n')
    m = os.path.join(t2, 'frozen', 'SHA256'); L = open(m).read().splitlines()
    L = [(f'{FZ.sha256_file(p2)}  frozen/rf_daily.csv' if ln.endswith('frozen/rf_daily.csv') else ln) for ln in L]; open(m, 'w').write('\n'.join(L) + '\n')
    W(t2, 'frozen/extra.py', 'x = 1\n'); os.makedirs(os.path.join(t2, 'frozen', '__pycache__'), exist_ok=True); W(t2, 'frozen/__pycache__/a.pyc', 'x')
    F2 = FZ.check(t2, pinned=pin); r2 = {f['rule'] for f in F2}
    check('D2d. a file changed together with its SHA256 line is caught by the pinned hash of the manifest, an unlisted file is caught, compiled caches are not',
          'manifest_changed' in r2 and 'unlisted_file' in r2 and 'hash_mismatch' not in r2 and not any('__pycache__' in f['where'] for f in F2), F2)
    if GIT:
        F3 = FZ.check(PKGD, pinned=pin, base='HEAD'); F4 = FZ.check(PKGD, pinned=pin, base='no-such-revision-xyz')
        check('D2e. with git: no frozen file in the diff against HEAD; an unknown base is reported (not a silent pass) and checks 1-3 still run',
              F3 == [] and [f['rule'] for f in F4] == ['diff_unavailable'] and not F4[0]['block'], (F3, F4))


sect('D2 frozen', d2)


# ================================================================ D6: the test-suite gate and the upgrade fixtures
def results(**rows):
    o = {k: dict(v) for k, v in rows.items()}
    o['_made'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); o['_total'] = sum(v.get('pass', 0) for v in rows.values())
    o['_failed'] = sum(v.get('fail', 0) for v in rows.values()); o['_files'] = len(rows); o['_timeouts'] = sorted(k for k, v in rows.items() if v.get('timeout'))
    return o


def d6():
    if SG is None: check('D6. the test-suite gate exists (tools/ci/suitegate.py)', False); return
    floor = dict(total=100, files=2, by_file={'test_a.py': 60})
    ok_res = results(**{'test_a.py': {'pass': 70, 'fail': 0}, 'test_b.py': {'pass': 40, 'fail': 0}, SG.UPGRADE_TEST: {'pass': 30, 'fail': 0}})
    check('D6a. a green run above the floor with the upgrade test green passes', SG.judge(ok_res, floor, max_age_min=60, rules={}) == [], SG.judge(ok_res, floor, max_age_min=60, rules={}))
    to = copy.deepcopy(ok_res); to['test_b.py'] = {'pass': 40, 'fail': 0, 'timeout': True}; to['_timeouts'] = []
    J = SG.judge(to, floor, rules={})
    check('D6b. the timeout fixture: a file that ran out of time is a failure even when its row counts no fail and the run\'s timeout list is empty (a timeout is never a pass)',
          any(f['rule'] == 'timeout' and f['where'] == 'test_b.py' and f['block'] for f in J), J)
    home = tmpdir('mb1b_ck_'); W(home, 'tests/test_slow.py', 'import time\nprint("PASS started")\ntime.sleep(30)\n'); old = CK.home; CK.home = home
    try: r = CK.run_one('test_slow.py', timeout=2)
    finally: CK.home = old
    rr = results(**{'test_a.py': {'pass': 70, 'fail': 0}, 'test_slow.py': {'pass': r['pass_'], 'fail': r['fail'], 'timeout': bool(r.get('timeout'))}, SG.UPGRADE_TEST: {'pass': 30, 'fail': 0}})
    check('D6c. checkrun marks a file that runs out of time as failed (fail 1, timeout) and the gate fails it', r.get('timeout') is True and r['fail'] == 1
          and any(f['rule'] == 'timeout' for f in SG.judge(rr, None, rules={})), r)
    low = copy.deepcopy(ok_res); low['test_a.py'] = {'pass': 20, 'fail': 0}
    J2 = SG.judge(low, floor, rules={}); J3 = SG.judge({k: v for k, v in ok_res.items() if k != 'test_a.py'}, floor, rules={})
    check('D6d. the count ratchet: fewer checks than the floor fail (and a file of the floor that is gone fails); the floor only rises',
          any(f['rule'] == 'ratchet_total' and f['block'] for f in J2) and any(f['rule'] in ('file_gone', 'ratchet_files') for f in J3), (J2, J3))
    fl = W(tmpdir(), 'floor.json', json.dumps(dict(total=500, files=9, reason='x'))); n1 = SG.raise_floor(ok_res, fl); n2 = SG.raise_floor(to, fl)
    check('D6e. --raise-floor after a green run keeps the higher floor (never lowers it) and keeps its reason; a red run raises nothing', n1['total'] == 500 and n1['files'] == 9
          and n1['reason'] == 'x' and n2 is None and json.load(open(fl))['total'] == 500, (n1, n2))
    st = copy.deepcopy(ok_res); st['_made'] = '2026-01-01 00:00 UTC'
    check('D6f. results not written by this run (older than allowed) fail, and a missing results file fails', any(f['rule'] == 'stale_results' for f in SG.judge(st, None, max_age_min=120, rules={}))
          and any(f['rule'] == 'no_results' for f in SG.judge(None, None, rules={})))
    ok_, why = SG.upgrade_state(); fx = tmpdir('mb1b_up_'); shutil.copytree(SG.UPGRADE_DIR, os.path.join(fx, 'u'))
    with open(os.path.join(fx, 'u', 'live_state.json'), 'a') as f: f.write(' ')
    ok2, why2 = SG.upgrade_state(os.path.join(fx, 'u')); nup = copy.deepcopy(ok_res); nup.pop(SG.UPGRADE_TEST)
    check('D6g. the upgrade fixtures are there and unchanged (MANIFEST.sha256); a changed fixture and a run without the upgrade test fail', ok_ and not ok2
          and any(f['rule'] == 'upgrade_test' for f in SG.judge(nup, None, rules={})), (why, why2))
    rt = C.load_rules(); fl_ = json.load(open(SG.FLOOR, encoding='utf-8'))
    check('D6h. rules.toml: the suite, the ratchet and the upgrade check block; the floor file holds the last full green run (and its _doc)', [C.mode('suite', k, rules=rt) for k in ('mode', 'ratchet', 'upgrade')]
          == ['block'] * 3 and fl_['total'] >= 4000 and fl_['files'] >= 100 and fl_.get('_doc'), {k: fl_.get(k) for k in ('total', 'files')})


sect('D6 suite gate', d6)


class Stub:
    expire_mode = None
    def sync_time(self): pass
    def orders(self, *a, **k): return []


def d6_upgrade():
    """the previous release's state, loaded by this one (the files were written by the V0.10 release code: ABOUT.txt)"""
    U = SG.UPGRADE_DIR if SG else os.path.join(here, 'fixtures', 'upgrade_v010')
    st10 = json.load(open(os.path.join(U, 'live_state.json'), encoding='utf-8'))
    res = {}
    for hm in ('warn', 'entry', 'stop'):
        E = Env(usd=1000., px=70000., core_target=.5)
        d = E.bot.dir; shutil.copy(os.path.join(U, 'live_state.json'), os.path.join(d, 'state.json')); shutil.copy(os.path.join(U, 'live_journal.csv'), os.path.join(d, 'journal.csv'))
        cfg = dict(poll_sec=1, sleeves=dict(core=True, bid=False, swing=False, lab=False))
        b = LB.LiveBot(E.home, cfg=cfg, notify=E.msgs.append, clock=E.clock, sim_quote=E.quote, log=lambda *a: None, api_factory=lambda k, s: Stub())
        b.curves = None; b.venue = E.PV(E.quote, LB.Limits(None), .0025, .0025, state=copy.deepcopy(st10['sim']), clock=E.clock); b.st['halt_mode'] = hm
        same = dict(core=b.st['core']['btc'] == st10['core']['btc'], orders=set(b.st['orders']) == set(st10['orders']), mode=b.st['mode'] == st10['mode'])
        E.bot = b; b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0])
        for j in range(4): E.P[0] = 70000. * (1 + .002 * ((-1) ** j)); E.step(1)
        g = b.st.get('guard_state') or {}
        res[hm] = dict(same=all(same.values()), init=(g.get('init') or {}).get('how'), causes=g.get('causes'), halts=list(b.st.get('halts') or []), mode=b.st['mode'],
                       core_after=round(float(b.st['core']['btc']), 8), btc=round(b.venue.bal['BTC'], 8))
    check('U1. the V0.10 release\'s state.json (a live account with a filled core buy, mock amounts) loads in this release: the books, the orders and the mode are kept, the '
          'guard state starts from it with no cause (no REDUCING), and steps run without a halt, under each halt_mode', all(r['same'] and r['init'] == 'stage0' and r['causes'] == {}
          and not r['halts'] and r['mode'] == 'live' and r['core_after'] > 0 for r in res.values()), res)
    h = tmpdir('mb1b_tr_'); os.makedirs(os.path.join(h, 'state')); shutil.copy(os.path.join(U, 'trials.jsonl'), os.path.join(h, 'state', 'trials.jsonl'))
    T = TR.Trials(h); n0 = T.count(); b0 = T.backfill()
    check('U2. the V0.10 trial register is read by this release (the same trials counted, the backfill not written twice)', n0 == len({r['key'] for r in T.rows() if r.get('status') != 'proposed'}) and n0 >= len(TR.BACKFILL) + 3 and b0 == 0, (n0, b0))
    s10 = json.load(open(os.path.join(U, 'v010_settings.json'), encoding='utf-8'))
    bad = (PL.check_values('live.safety.', (s10['live'] or {}).get('safety') or {}) + PL.check_values('live.', s10['live']) + PL.check_values('engine_safety.', s10['engine_safety'])
           + PL.check_values('guardian.', s10['guardian']) + PL.check_values('governance.', s10['governance']))
    check('U3. the V0.10 defaults (live.safety, the account\'s caps, engine_safety, guardian, governance) all pass this release\'s switch registry (an upgrade flags nothing '
          'that was a default)', bad == [] and len((s10['live'] or {}).get('safety') or {}) > 10, bad[:5])


sect('D6 upgrade fixtures', d6_upgrade)


# ================================================================ D9: the temporary root and the leak check
LEAKY = 'import tempfile, os\nd = tempfile.mkdtemp(prefix="leaky_")\nopen(os.path.join(d, "f.txt"), "w").write("x" * 100)\nprint("PASS made a temporary folder and left it")\n'
BYPASS = ('import os\nd = os.path.join(os.environ["FIXTURE_SYSTMP"], "bypass_leak_dir")\nos.makedirs(d, exist_ok=True)\nprint("PASS made a folder in the system temporary '
          'folder directly, bypassing TMPDIR")\n')
FIRST = 'import tempfile, os\nd = tempfile.mkdtemp(prefix="first_")\nopen(os.environ["MB1B_NOTE"], "w").write(d)\nprint("PASS left a folder")\n'
SECOND = 'import os\nd = open(os.environ["MB1B_NOTE"]).read()\nprint("PASS the last file\'s folder is gone" if d and not os.path.exists(d) else "FAIL the last file\'s folder is still there")\n'
BIG = 'import tempfile, os, time\nd = tempfile.mkdtemp()\nopen(os.path.join(d, "big.bin"), "wb").write(b"0" * 300000)\ntime.sleep(1.5)\nprint("PASS wrote 300 kB")\n'


def harness_home(tests):
    """a tiny bot folder: app/checkrun.py and tools/ci/ of this release, and the given test files"""
    h = tmpdir('mb1b_h_'); os.makedirs(os.path.join(h, 'app')); shutil.copy(os.path.join(APP, 'checkrun.py'), os.path.join(h, 'app'))
    shutil.copytree(CI, os.path.join(h, 'tools', 'ci'), ignore=shutil.ignore_patterns('__pycache__'))
    for n, t in tests.items(): W(h, 'tests/' + n, t)
    return h


def leakrun(h, mode='block', env=None, cap=None, every=15., sysd=None):
    sysd = sysd or tmpdir('mb1b_sys_'); old = dict(os.environ)
    try:
        os.environ.update(dict(FIXTURE_SYSTMP=sysd, **(env or {})))
        rc, F = TL.run([PY, os.path.join(h, 'app', 'checkrun.py')], mode, sysd, cap_gb=cap, every_s=every, out=open(os.devnull, 'w'))
    finally: os.environ.clear(); os.environ.update(old)
    return rc, F, sysd


def d9():
    if TL is None or TMR is None: check('D9. the leak check and the temporary root exist (tools/ci/tmpleak.py, tmproot.py)', False); return
    h = harness_home({'test_leaky.py': LEAKY})
    rc0, F0, s0 = leakrun(h, env=dict(BOT_TEST_TMPROOT='off'))
    check('D9a. stage 0 reproduced (tmp_root off): a test that makes a temporary folder and never removes it leaves it in the system temporary folder, and the leak check '
          'in block mode fails the run', rc0 != 0 and any(f['rule'] == 'outside_root' for f in F0) and any(n.startswith('leaky_') for n in os.listdir(s0)), (rc0, F0))
    rc1, F1, s1 = leakrun(h)
    res = json.load(open(os.path.join(h, 'app', 'test_results.json'), encoding='utf-8'))
    check('D9b. with the per-run root (the fix): the same test\'s folder lands inside the root (TMPDIR/TEMP/TMP), the root is removed at the end, 0 entries are left '
          'outside it, and the run itself is green', rc1 == 0 and F1 == [] and os.listdir(s1) == [] and res['_failed'] == 0 and res['test_leaky.py']['pass'] == 1, (rc1, F1, os.listdir(s1), res))
    hb = harness_home({'test_bypass.py': BYPASS})
    rc2, F2, s2 = leakrun(hb)
    check('D9c. the seeded fixture: a test that makes a folder directly in the system temporary folder (bypassing TMPDIR) and never removes it fails the run in block mode',
          rc2 != 0 and any(f['rule'] == 'outside_root' and f['where'].endswith('bypass_leak_dir') and f['block'] for f in F2), (rc2, F2))
    hb2 = harness_home({'test_bypass.py': BYPASS})
    rc3, F3, s3 = leakrun(hb2, mode='clean')
    check('D9d. clean mode (the owner\'s PC): the entry outside the root is reported and never deleted (another process may own it); the run\'s exit code is its own',
          rc3 == 0 and os.path.isdir(os.path.join(s3, 'bypass_leak_dir')) and any(f['rule'] == 'outside_root' for f in F3), (rc3, F3))
    hc = harness_home({'test_big.py': BIG})
    rc4, F4, _ = leakrun(hc, cap=100 / 1024 / 1024, every=.3)
    check('D9e. the root\'s size is sampled during the run: past its cap the run fails in block mode', rc4 != 0 and any(f['rule'] == 'root_over_cap' for f in F4), (rc4, F4))
    hd = harness_home({'test_leaky.py': LEAKY}); sysd = tmpdir('mb1b_sys_')
    rc5, F5, _ = leakrun(hd, env=dict(BOT_TEST_DISK_FLOOR='on'), sysd=sysd)
    rt_ = open(os.path.join(hd, 'tools', 'ci', 'rules.toml'), encoding='utf-8').read().replace('disk_floor_pct = 10', 'disk_floor_pct = 100').replace('disk_floor_gb = 5', 'disk_floor_gb = 1000000')
    open(os.path.join(hd, 'tools', 'ci', 'rules.toml'), 'w', encoding='utf-8').write(rt_)
    rc6, F6, _ = leakrun(hd, sysd=tmpdir('mb1b_sys_')); r6 = json.load(open(os.path.join(hd, 'app', 'test_results.json'), encoding='utf-8'))
    rc7, F7, _ = leakrun(hd, env=dict(BOT_TEST_DISK_FLOOR='off'), sysd=tmpdir('mb1b_sys_')); r7 = json.load(open(os.path.join(hd, 'app', 'test_results.json'), encoding='utf-8'))
    check('D9f. the disk floor: below it the run stops before the first file and says why (and the run fails), the floor off runs as stage 0', rc5 == 0 and rc6 != 0 and r6.get('_stopped')
          and 'test_leaky.py' not in r6 and rc7 == 0 and r7.get('test_leaky.py', {}).get('pass') == 1, (rc6, r6, rc7))
    base = tmpdir('mb1b_base_')
    dead = os.path.join(base, f'{TMR.PREFIX}999999999-1700000000-run'); os.makedirs(dead); W(dead, TMR.MARKER, '{}')
    nomark = os.path.join(base, f'{TMR.PREFIX}999999998-1700000000-run'); os.makedirs(nomark)
    live_ = os.path.join(base, f'{TMR.PREFIX}{os.getpid()}-1700000000-run'); os.makedirs(live_); W(live_, TMR.MARKER, '{}')
    other = os.path.join(base, 'tmpabc123'); os.makedirs(other)
    gone = TMR.clean_stale(base)
    check('D9g. a root left by an earlier run whose process is gone is removed at the start; a folder without the marker, a live run\'s root and anything else are never touched',
          gone == [os.path.basename(dead)] and os.path.isdir(nomark) and os.path.isdir(live_) and os.path.isdir(other), (gone, os.listdir(base)))
    R = TMR.Root('t', base=tmpdir('mb1b_base_')).start(); e = R.env({'X': '1'}); sub = R.sub('m1'); p = R.path; R.close()
    R0 = TMR.Root('t', base=base, cfg=dict(TMR.settings(), tmp_root='off')).start()
    check('D9h. the root: TMPDIR, TEMP and TMP of a child point into it, a mutant\'s sub-root lives inside it, it is removed at close; tmp_root off = no root and the '
          'environment unchanged (stage 0)', e['TMPDIR'] == e['TEMP'] == e['TMP'] == p and sub.startswith(p) and not os.path.exists(p) and R0.path is None and R0.env({'X': '1'}) == {'X': '1'})
    hk = harness_home({'test_k1.py': FIRST, 'test_k2.py': SECOND}); note = os.path.join(hk, 'note.txt')
    rck, Fk, _ = leakrun(hk, env=dict(MB1B_NOTE=note)); rk = json.load(open(os.path.join(hk, 'app', 'test_results.json'), encoding='utf-8'))
    check('D9k. each test file runs in its own folder of the root, emptied when the file ends (the next file no longer finds what the last one left; the root stays small)',
          rck == 0 and Fk == [] and rk['_failed'] == 0 and rk.get('test_k2.py', {}).get('pass') == 1, (rck, Fk, rk))
    ra = open(os.path.join(here, 'run_all.py'), encoding='utf-8').read(); mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    check('D9i. tests/run_all.py and tests/mutate.py use the root (each mutant in a sub-root removed with its copy, also after a timeout, and the CI bots copied with it)',
          "TMR.Root('run_all'" in ra and "os.environ.update({k: R.path for k in ('TMPDIR', 'TEMP', 'TMP')})" in ra and "sub = R.sub(name)" in mu and "run(f'm{i}', None)" in mu
          and "env.update({k: os.path.join(sub, 'tmp') for k in ('TMPDIR', 'TEMP', 'TMP')})" in mu and "if sub: R.remove_sub(sub)" in mu and "os.path.join(ROOT, 'tools')" in mu)
    if os.path.isfile(os.path.join(PKGD, 'app', 'upgrade.py')) and os.path.isdir(os.path.join(PKGD, 'frozen')):
        sysd = tmpdir('mb1b_sys_')
        rc8, F8 = TL.run([PY, os.path.join(here, 'mutate.py'), 'test_v001_version.py'], 'block', sysd, cap_gb=2, every_s=5, out=open(os.devnull, 'w'))
        check('D9j. a mutation run (the entries of one test file) under the leak check: each mutant\'s copy and the files its suite made stay in the run\'s root, and 0 '
              'entries are left outside it', rc8 == 0 and F8 == [] and os.listdir(sysd) == [], (rc8, F8, os.listdir(sysd)))


sect('D9 temporary root', d9)


# ================================================================ X2: PREREG first, every run counted
PREREG = ('# research_X: pre-registration\n\n## 1. Rules\n\nAll arms are fixed here.\n\n### B1.1 crash_tail_model-H1: the fragility layer\n\nArm a: 30 days.\n\n'
          '### B1.2 volatility_regimes-H4: the vol-scaled leg\n\nArm b: 60 days.\n')


def x2():
    old_mode = TR.hygiene()
    try:
        r = tmpdir('mb1b_pre_'); W(r, 'research_X/PREREG.md', PREREG); yes = lambda p: True
        pid = TR.prereg_id(os.path.join(r, 'research_X', 'PREREG.md'), 'B1.1', root=r)
        c0 = TR.check_prereg(pid, r, committed=yes); c1 = TR.check_prereg(pid.replace('B1.1', 'crash_tail_model-H1'), r, committed=yes)
        W(r, 'research_X/PREREG.md', PREREG.replace('Arm a: 30 days', 'Arm a: 31 days'))
        c2 = TR.check_prereg(pid, r, committed=yes); c3 = TR.check_prereg(pid.replace('B1.1', 'B9.9'), r, committed=yes); c4 = TR.check_prereg('research_X/PREREG.md#B1.1', r)
        c5 = TR.check_prereg('../outside.md#B1.1@' + 'a' * 16, r); W(r, 'research_X/PREREG.md', PREREG)
        c6 = TR.check_prereg(pid, r, committed=lambda p: False); c7 = TR.check_prereg(pid, r, committed=lambda p: None)
        W(r, 'research_X/out/prereg.sha256', hashlib.sha256(PREREG.encode()).hexdigest() + '  PREREG.md\n'); c8 = TR.check_prereg(pid, r, committed=lambda p: None)
        check('X2a. the PREREG id <file>#<block>@<hash prefix>: a block of a committed file passes (by its first word or its hypothesis id); a changed block, an unknown block, '
              'a malformed id, a path outside the folder, an uncommitted file fail with their codes; without git, the pinned out/prereg.sha256 stands for the commit',
              c0['ok'] and c1['ok'] and (c2['code'], c3['code'], c4['code'], c5['code'], c6['code'], c7['code']) == ('changed', 'no_block', 'bad_id', 'bad_id', 'uncommitted', 'uncommitted') and c8['ok'],
              [c.get('code') for c in (c0, c1, c2, c3, c4, c5, c6, c7, c8)])
        h = tmpdir('mb1b_trh_'); T = TR.Trials(h); TR.set_hygiene('on')
        try: TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), window=('2020-01-01', '2021-01-01')); refused = None
        except TR.PreregRefused as e: refused = e.code
        try: TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), prereg='research_X/PREREG.md#B1.1@' + '0' * 16, root=r, committed=yes); refused2 = None
        except TR.PreregRefused as e: refused2 = e.code
        check('X2b. enforce.hygiene on: a research run without a PREREG id is refused (no_prereg), a run with a changed or wrong hash is refused (changed), and nothing is '
              'counted for a refused run', refused == 'no_prereg' and refused2 == 'changed' and T.rows() == [], (refused, refused2, T.rows()))
        cf = [os.path.join(APP, 'harness.py')]
        r1 = TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), window=('2020-01-01', '2021-01-01'), code_files=cf, prereg=pid, root=r, committed=yes)
        r2 = TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), window=('2020-01-01', '2021-01-01'), code_files=cf, prereg=pid, root=r, committed=yes)
        r3 = TR.begin_run(T, 'F-X', 'arm a', 'research', dict(a=1), window=('2020-01-01', '2021-06-01'), code_files=cf, label='exploratory')
        r1.done('passed', sr=2.5, n=365); r2.done('failed', sr=.3, n=365); r3.done('ran')
        k = [x for x in T.rows() if x['status'] == 'registered']
        check('X2c. every run is registered before it runs under the hash of its config, data window and code: a rerun with the same key is registered again (variant, '
              'rerun), a new window is a new trial, a run with a valid PREREG is confirmatory and one without is exploratory; outcomes go under the run\'s own key',
              len(k) == 3 and k[1]['kind'] == 'variant' and 'rerun' in k[1]['note'] and r1.key != r3.key and r1.label == r2.label == 'confirmatory' and r3.label == 'exploratory'
              and T.count('F-X') == 3 and r1.key == TR.run_key(dict(a=1, family='F-X', name='arm a'), ('2020-01-01', '2021-01-01'), cf), k)
        T2 = TR.Trials(h); n_before = T2.count(); TR.begin_run(TR.Trials(h), 'F-Y', 'arm z', 'factory', dict(z=1), label='exploratory')
        h3 = tmpdir('mb1b_tr3_'); T3 = TR.Trials(h3); n3 = T3.count(); TR.begin_run(TR.Trials(h3), 'F-Y', 'arm z', 'factory', dict(z=1), label='exploratory'); T3.add('test', 'F-Z', 'own', 'research')
        check('X2d. two registers on one file (the factory\'s and the engine\'s): a run written by one is counted by the other at once, also when the file did not exist yet',
              T2.count() == n_before + 1 and n3 == 0 and T3.count() == 2, (n_before, T2.count(), n3, T3.count()))
        TR.set_hygiene('shadow'); hs = tmpdir('mb1b_trs_'); Ts = TR.Trials(hs); rs = TR.begin_run(Ts, 'F-X', 'arm s', 'research', dict(s=1))
        TR.set_hygiene('off'); ho = tmpdir('mb1b_tro_'); To = TR.Trials(ho); ro = TR.begin_run(To, 'F-X', 'arm o', 'research', dict(o=1)); ro.done('ran')
        check('X2e. shadow: the run is counted (exploratory) and the refusal it would have made is recorded, not made; off: nothing checked and nothing counted (stage 0)',
              rs.label == 'exploratory' and 'would_refuse no_prereg' in (Ts.rows()[0].get('note') or '') and To.rows() == [] and not os.path.exists(To.path), (Ts.rows(), To.rows()))
        TR.set_hygiene('on')
        idx = pd.date_range('2016-01-01', '2026-11-01', freq='D', tz='UTC'); px = pd.Series(np.exp(np.cumsum(np.random.default_rng(3).normal(.001, .03, len(idx)))) * 400, index=idx)
        hg = tmpdir('mb1b_g_'); Tg = TR.Trials(hg)
        fair = lambda p_, n=20: (p_ > p_.rolling(int(n)).mean()).astype(float).shift(1).fillna(0.)
        run_ = TR.begin_run(Tg, 'F-X', 'trend n=20', 'research', dict(n=20), window=(str(idx[0])[:10], str(idx[-1])[:10]), code_files=[HN.__file__], label='exploratory')
        g = HN.gate(fair, dict(n=20), px, [], trials=0, trial=run_)
        D = pd.DataFrame(dict(o=px.values, c=px.values, target=np.where(np.arange(len(px)) % 50 < 25, 100., 0.)), index=idx)
        run2 = TR.begin_run(Tg, 'rule_test', 'half on a drop', 'ai_tool', dict(rule=1), window=(str(idx[0])[:10], str(idx[-1])[:10]), code_files=[RT.__file__], label='exploratory')
        o = RT.test(dict(name='half', when=[dict(f='r30', op='<', v=-.15)], then=dict(exposure=.5)), D, trial=run2)
        st = [(x['family'], x['status'], x.get('label')) for x in Tg.rows()]
        check('X2f. harness.gate and ruletest.test record the outcome of the run they were given under its key, with its label (and return it); without a run they are as before',
              g['trial']['label'] == 'exploratory' and o['trial']['key'] == run2.key and st == [('F-X', 'registered', 'exploratory'), ('F-X', 'failed', 'exploratory'),
                                                                                              ('rule_test', 'registered', 'exploratory'), ('rule_test', 'passed' if o.get('passed') else 'failed', 'exploratory')]
              and 'trial' not in HN.gate(fair, dict(n=20), px, [], trials=0) and 'trial' not in RT.test(dict(name='half', when=[dict(f='r30', op='<', v=-.15)], then=dict(exposure=.5)), D), st)
        fh = tmpdir('mb1b_fac_'); fac = FAC.Factory(fh, clock=lambda: 1_790_000_000.); fac.seed(); res_ = fac.test_one(px)
        rows = TR.Trials(fh).rows(); TR.set_hygiene('off'); fh0 = tmpdir('mb1b_fac0_'); fac0 = FAC.Factory(fh0, clock=lambda: 1_790_000_000.); fac0.seed(); fac0.test_one(px)
        check('X2g. the factory\'s daily test is a counted research run: registered in state/trials.jsonl before the gate (exploratory: its own pre-registration line is not a '
              'committed PREREG), its outcome under the same key, the key and label in its result row; hygiene off: not counted (stage 0)',
              [x['status'] for x in rows] == ['registered', 'passed' if res_['passed'] else 'failed'] and rows[0]['family'] == 'factory' and rows[0]['label'] == 'exploratory'
              and res_.get('trial', {}).get('key') == rows[0]['key'] and not os.path.exists(os.path.join(fh0, 'state', 'trials.jsonl')), rows)
        R = PL.registry(); cx = json.load(open(os.path.join(PKGD, 'config.example.json'), encoding='utf-8'))
        check('X2h. enforce.hygiene is declared (on by default, research only: it cannot deny an entry) and documented in the enforce section and _doc_V0.11',
              R['enforce.hygiene']['default'] == 'on' and R['enforce.hygiene']['deny'] is False and cx['enforce'].get('hygiene') == 'on' and 'hygiene' in cx['enforce']['_doc']
              and 'enforce.hygiene' in cx['_doc_V0.11'] and all(k in cx['_doc_V0.11'] for k in ('tools/ci/rules.toml', 'harness.tmp_root', 'harness.disk_floor')))
        if GIT:
            real = TR.prereg_id(os.path.join(PKGD, 'research_V0.11', 'PREREG.md'), 'B7.6', root=PKGD); cr = TR.check_prereg(real, PKGD)
            check('X2i. the committed research_V0.11/PREREG.md: a block id of it checks against git (committed, unchanged)', cr['ok'] and cr['committed'] is True, cr)
    finally: TR.set_hygiene(old_mode)


sect('X2 hygiene', x2)


def x2_ci():
    if PO is None: check('X2. the PREREG-order bot exists (tools/ci/prereg_order.py)', False); return
    A, B, P = 'a' * 40, 'b' * 40, 'c' * 40
    log_ = f'@{A}\nresearch_X/out/r2.csv\n@{B}\nresearch_X/out/r1.csv\nresearch_X/RESULTS.md\n@{P}\nresearch_X/PREREG.md\n'

    def fake(order):
        def git(args, cwd, timeout=60):
            if args[0] == 'ls-files': return 'research_X/PREREG.md\nresearch_X/run.py\nresearch_X/RESULTS.md\nresearch_X/out/r1.csv\nresearch_X/out/r2.csv\n'
            if args[0] == 'log': return order
            if args[0] == 'merge-base': return '' if (args[2], args[3]) in ((P, A), (P, B), (B, A)) else None
            return None
        return git
    old = PO.C.git
    try:
        PO.C.git = fake(log_); ok_ = PO.check_folder('.', 'research_X', True)
        PO.C.git = fake(f'@{A}\nresearch_X/out/r2.csv\n@{P}\nresearch_X/PREREG.md\nresearch_X/out/r1.csv\nresearch_X/RESULTS.md\n'); bad = PO.check_folder('.', 'research_X', True)
    finally: PO.C.git = old
    check('X2j. prereg_order: results first committed after the PREREG commit pass; a result committed with (or before) its PREREG blocks', ok_ == []
          and sorted(f['where'] for f in bad if f['rule'] == 'result_before_prereg') == ['research_X/RESULTS.md', 'research_X/out/r1.csv'], (ok_, bad))
    if GIT:
        rc = subprocess.run([PY, os.path.join(CI, 'prereg_order.py')], capture_output=True, text=True)
        check('X2k. the repository\'s history: research_V0.11\'s PREREG was committed before every result file (exit 0)', rc.returncode == 0, rc.stdout[-500:])


sect('X2 PREREG order', x2_ci)


def x2_engine():
    home = EG.make_home(dict(enforce=dict(hygiene='shadow'))); E = EG.import_engine(home)
    m0 = E.TRLM.hygiene(); r_ = E._enforce_set('hygiene', 'on', 'בדיקה של המעבר'); m1 = E.TRLM.hygiene()
    idx = pd.date_range('2020-01-01', '2021-01-01', freq='D', tz='UTC'); D = pd.DataFrame(dict(o=1., c=1., target=50.), index=idx)
    run_ = E.rt_run('ai_tool', dict(name='x', when=[dict(f='r1', op='>', v=1)], then=dict(exposure=1)), D)
    rows = [x for x in E.TRL.rows() if x.get('family') == 'rule_test']
    r_off = E._enforce_set('hygiene', 'off', 'בדיקה של הכיבוי'); run_off = E.rt_run('ai_tool', dict(name='y'), D); m2 = E.TRLM.hygiene()
    eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
    check('X2l. the engine: enforce.hygiene from config.json reaches the research runs at the start and the page changes it at once; every rule test of the AI and of the '
          'analyst is registered in the trial register before it runs (exploratory); off (with a reason) = stage 0: not counted', m0 == 'shadow' and r_.get('ok') and m1 == 'on'
          and run_ is not None and run_.label == 'exploratory' and r_off.get('ok') and m2 == 'off' and run_off is None
          and rows and rows[-1]['by'] == 'ai_tool' and eng.count("RT.test(") == 2 and "RT.test(R_,D_,trial=rt_run('ai_tool',R_,D_))" in eng and "RT.test(rule,days,trial=rt_run('analyst',rule,days,hid))" in eng,
          (m0, r_, m1, rows[-1:] if rows else None))
    TR.set_hygiene('on')


sect('X2 engine', x2_engine)


# ================================================================ the CI workflow and the mutation entries
def wiring():
    wf = os.path.join(PKGD, '..', '.github', 'workflows', 'tests.yml')
    if os.path.isfile(wf):
        y = open(wf, encoding='utf-8').read()
        check('W1. .github/workflows/tests.yml: the checkrun step is kept (now under the leak check), and the bots run as extra steps (privacy, frozen, PREREG order, the '
              'suite gate after the run), with the full history for the diff and the order', 'python app/checkrun.py' in y and 'id: run' in y and 'tools/ci/tmpleak.py run' in y
              and all(b in y for b in ('tools/ci/privscan.py', 'tools/ci/frozencheck.py', 'tools/ci/prereg_order.py', 'tools/ci/suitegate.py')) and 'fetch-depth: 0' in y
              and "print(d['_total'],'passed'" in y, y[-800:])
    else: print('note: W1 skipped (the repository\'s workflow folder is not beside this copy)')
    mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    mine = re.findall(r"\('([^']+)', .*?'test_v011_mb1b\.py'", mu)
    check('W2. tests/mutate.py has an entry for each bot (D1, D2, D6, D9, X2) that disables its core check, run against this file',
          all(any(f.endswith(x) for f in mine) for x in ('privscan.py', 'frozencheck.py', 'suitegate.py', 'tmpleak.py', 'tmproot.py', 'trials.py', 'checkrun.py', 'prereg_order.py')), mine)


sect('wiring', wiring)
for d in TMP: shutil.rmtree(d, ignore_errors=True)
for hh in HX.HOMES: EG.HOMES.append(hh)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
