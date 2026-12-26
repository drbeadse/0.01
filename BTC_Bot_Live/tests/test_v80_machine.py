"""8.0: the machine side: memory measurement and the one-heavy-job gate (postpone, busy, the cause of a failure), other bots on the
computer, upgrade in place / key import / moving history (real money off after a move), the time machine (minute lines and events,
the nearest moment, ranges, the difference of two moments, CSV, compression, and the rebuild of a moment from a 7.6 export),
the decision board, the missed-opportunity report on a 7.9 export's minutes, the requirements page, and engine wiring."""
import os, sys, json, time, calendar, tempfile, shutil, threading, gzip, csv, io, re
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import health as HL, upgrade as UPG, snapshots as SN, board as BD, missed as MS, requirements as RQ
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))

# ---- 1. memory and the job gate
m = HL.memory(); check('memory: this computer answers (free, total, this process)', m.get('ok') and m.get('free_mb') and m.get('total_mb') and m.get('proc_mb'), m)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
J = HL.Heavy(home); J.sem = threading.BoundedSemaphore(1)   # 9.9.2: the gate is tested with one slot (a computer with 12GB and 4 cores has two)
r = J.run('lab', lambda: 41 + 1); check('gate: a job runs and its result comes back', r == 42 and J.jobs['lab']['runs'] == 1, J.jobs.get('lab'))
os.environ['BOT_TEST_FREE_MB'] = '300'; os.environ['BOT_TEST_COMMIT_MB'] = '800'; r = J.run('learner', lambda: 1, tries=0); del os.environ['BOT_TEST_FREE_MB']; del os.environ['BOT_TEST_COMMIT_MB']
check('gate (8.2): with 300MB free and the commit almost used up a heavy job still runs, at a reduced size, with how it ran in words', r == 1 and J.jobs['learner'].get('last_mode') in ('lite', 'tight') and J.jobs['learner'].get('last_scale', 1) < 1 and 'גודל' in (J.jobs['learner'].get('last_how') or ''), J.jobs.get('learner'))
def boom(): import numpy as np; raise MemoryError('Unable to allocate 11.9 MiB for an array with shape (1562400,) and data type float64')
J.run('learner', boom, tries=0); check('gate: a memory failure gets the Hebrew cause (7.9 said only "failed")', 'חסר זיכרון' in (J.jobs['learner'].get('cause') or ''), J.jobs['learner'].get('cause'))
ev = threading.Event(); out = []
t1 = threading.Thread(target=lambda: J.run('reconcile', lambda: (ev.wait(3), out.append('a')))); t1.start(); time.sleep(.3)
r2 = J.run('swing', lambda: out.append('b'), tries=0); ev.set(); t1.join()
check('gate: one heavy job at a time (a per-bar job is skipped while another runs)', r2 is None and out == ['a'] and J.jobs['swing'].get('skipped_busy') == 1, (out, J.jobs.get('swing')))
ev2 = threading.Event(); out2 = []
t2 = threading.Thread(target=lambda: J.run('opps', lambda: (ev2.wait(3), out2.append('long')))); t2.start(); time.sleep(.3)
r3 = J.run('lab_step', lambda: out2.append('light'), tries=0, exclusive=False); ev2.set(); t2.join()
check('gate: a light per-bar job (exclusive=False) still runs while a heavy one holds the gate', out2 == ['light', 'long'], out2)
check('gate: the state survives a restart (jobs.json)', 'learner' in json.load(open(f'{home}/state/jobs.json', encoding='utf-8')))
check('gate: a view for the page', set(('jobs', 'running', 'memory')) <= set(J.view()))
src = open(os.path.join(APP, 'health.py'), encoding='utf-8').read()
check('Windows memory: process handle declared pointer-sized (the 7.9 None bug)', 'GetCurrentProcess.restype = w.HANDLE' in src and 'K32GetProcessMemoryInfo' in src and 'GlobalMemoryStatusEx' in src)

# ---- 2. other bots on the computer
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class P(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = json.dumps(dict(bot='BTC_Bot_Live', version='BTC_Bot_Live_v7.6.zip', home_id=self.server.hid, folder='v7.6/BTC_Bot_Live')).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
s1 = ThreadingHTTPServer(('127.0.0.1', 8791), P); s1.hid = 'aaaaaaaaaa'; threading.Thread(target=s1.serve_forever, daemon=True).start()
s2 = ThreadingHTTPServer(('127.0.0.1', 8792), P); s2.hid = HL.home_id(home); threading.Thread(target=s2.serve_forever, daemon=True).start()
o = HL.other_bots(home, ports=range(8789, 8794))
check('other bots: a bot from another folder is found, this folder\'s own is not', len(o) == 1 and o[0]['port'] == 8791 and o[0]['version'] == '7.6', o)
s1.shutdown(); s2.shutdown()

# ---- 3. upgrade, key import, moving history
root = tempfile.mkdtemp()
def fake(name, v, keys=False, live=False, v7='2026-11-12', eq=True):
    d = f'{root}/{name}/BTC_Bot_Live'; os.makedirs(f'{d}/app'); os.makedirs(f'{d}/secrets'); os.makedirs(f'{d}/state/live'); os.makedirs(f'{d}/learn'); os.makedirs(f'{d}/data/collect')
    open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{v}.zip'\n"); open(f'{d}/app/old_only.py', 'w').write('x')
    if keys: open(f'{d}/secrets/cex_keys.json', 'w').write('{"key":"K123456789","secret":"S987654321","account_id":"sub1"}')
    json.dump({'mode': 'live' if live else 'off', 'started_at': 1}, open(f'{d}/state/live/state.json', 'w'))
    json.dump({'v7_start': v7}, open(f'{d}/state/run.json', 'w')); open(f'{d}/state/ledger_v7.csv', 'w').write('time,track\n')
    json.dump({'port': 8765, 'telegram_token': 'T'}, open(f'{d}/config.json', 'w')); open(f'{d}/learn/x.json', 'w').write('{}'); open(f'{d}/data/live_1min.csv', 'w').write('t\n')
    return d
old = fake('BTC_Bot_Live_v7.6', '7.6', keys=True, live=True, v7='2026-11-12'); new = fake('BTC_Bot_Live_v7.9', '7.9', v7='2026-11-13')
L = UPG.find_installs(new)
check('installs: the 7.6 folder beside 7.9 is found, with its keys and its real-money mode', len(L) == 1 and L[0]['version'] == '7.6' and L[0]['has_keys'] and L[0]['live_mode'] == 'live', L)
r = UPG.import_keys(new, L[0]['folder']); check('key import: the file is copied, its content is not returned', r['ok'] and r['copied'] == ['cex_keys.json'] and 'K123' not in json.dumps(r), r)
check('key import: the same content as the source', open(f'{new}/secrets/cex_keys.json').read() == open(f'{old}/secrets/cex_keys.json').read())
c = UPG.continuity(new, L); check('continuity: the older folder has a longer paper history', c['older_history'] and c['older_history'][0]['version'] == '7.6', c)
UPG.stage_migration(new, old); info = UPG.apply_migration(new, print=lambda *a: None) if False else UPG.apply_migration(new, lambda *a: None)
st = json.load(open(f'{new}/state/live/state.json'))
check('move history: state copied, the old folder\'s run start kept, this folder\'s state kept aside', info['ok'] and json.load(open(f'{new}/state/run.json'))['v7_start'] == '2026-11-12' and os.path.isdir(f"{new}/{info['kept_aside']}"), info)
check('move history: real-money trading starts OFF after the move', st['mode'] == 'off' and info['live_turned_off'] == 1, st.get('mode'))
check('move history: learn and small data files come along', os.path.exists(f'{new}/learn/x.json') and os.path.exists(f'{new}/data/live_1min.csv'))
# in place: the new program over the old folder
pkg = os.path.abspath(os.path.join(here, '..'))
rc = UPG.upgrade_in_place(pkg, old, yes=True, out=lambda *a: None)
check('upgrade in place: the old folder now runs this package\'s version', rc == 0 and UPG.version_of(old) == UPG.version_of(pkg), (rc, UPG.version_of(old), UPG.version_of(pkg)))
check('upgrade in place: keys, state, config kept; the old program kept aside', os.path.exists(f'{old}/secrets/cex_keys.json') and os.path.exists(f'{old}/state/ledger_v7.csv') and json.load(open(f'{old}/config.json'))['telegram_token'] == 'T'
      and any(n.startswith('app_before_7.6') for n in os.listdir(old)) and not os.path.exists(f'{old}/app/old_only.py'))
check('upgrade in place: new settings added to config.json with their defaults', 'snapshot_budget_mb' in json.load(open(f'{old}/config.json')) and 'paper_fee' in json.load(open(f'{old}/config.json')))
check('upgrade in place: refuses to go backwards', UPG.upgrade_in_place(new, old, yes=True, out=lambda *a: None) == 2)
cmd = open(os.path.join(pkg, 'UPGRADE.cmd'), encoding='utf-8').read(); sw = open(os.path.join(pkg, 'START_WINDOWS.cmd'), encoding='utf-8').read()
check('UPGRADE.cmd runs app\\upgrade.py with a found Python; START_WINDOWS stops on code 6', 'app\\upgrade.py' in cmd and '"%CODE%"=="6" goto upgraded' in sw)

# ---- 4. the time machine
h2 = tempfile.mkdtemp(); os.makedirs(f'{h2}/state'); S = SN.Snapshots(h2, budget_mb=50)
t0 = int(time.time()) // 60 * 60 - 7200
for k in range(0, 121):
    t = t0 + 60 * k; px = 67000 + k
    real = dict(main=dict(mode='live', equity=88. + k / 100, usd=70., usd_hold=40., btc=.0003, core_target=.25, orders=[dict(cid='bl1', side='buy', type='Limit', qty=.0002, price=66000., filled=0.)] if k >= 60 else [],
                          _events=[dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0 + 3600)), kind='place', text='ליבה: פקודה')] if k >= 60 else []))
    S.minute(t, dict(px=px, paper=dict(v7=dict(value=1003 + k / 10, cash=749., btc=.00366, short_btc=.0073, short_entry=68349.)), real=real, board=[['core', '25%', 'decides']], ranges={'1d': {'80': [66000, 68000]}}))
a = S.at(t0 + 1800 + 20); check('time machine: the moment at a time (last line before it)', a and a['t'] == t0 + 1800 and a['px'] == 67030 and a['source'] == 'snapshot', a and a['t'])
e = [x for x in S.range(t0, t0 + 7200, kinds=('e',))]; check('time machine: an event is kept once, with its own time', len(e) == 1 and e[0]['t'] == t0 + 3600 and e[0]['acct'] == 'main', e)
d = SN.compare(S.at(t0 + 600), S.at(t0 + 4200))
check('compare: price and values changed, the new order appears', any(r['field'] == 'מחיר' and r['diff'] == 60 for r in d['rows']) and len(d['added']) == 1 and d['added'][0]['cid'] == 'bl1', d['added'])
c_ = SN.to_csv(S.range(t0, t0 + 600)); check('CSV: one line per moment, Hebrew headers, opens in Excel (BOM)', c_.startswith('﻿') and c_.count('\n') >= 11 and 'נייר/v7/value' in c_)
w = SN.what_if(S.at(t0 + 4200), 65900.)
check('what if 65,900: the resting buy at 66,000 fills, the value is computed', w['accounts'][0]['fills'] and w['accounts'][0]['btc'] > .0003, w['accounts'][0])
# 9.9.3: the 121 minutes span midnight UTC when the test runs between about 00:21 and 02:00 UTC; take the day file that holds most of
# them and expect all of its rows back (the old '> 100 rows' of the first day failed in that window)
day = max({SN.DAY(t0), SN.DAY(t0 + 7200)}, key=lambda d_: len(S.day_rows(d_))); n_day = len(S.day_rows(day)); os.utime(S._path(day), None)
# compress: pretend the file is from yesterday
y = time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400 * 2)); shutil.copy(S._path(day), S._path(y))
hk = S.housekeep(); check('housekeeping: a finished day is compressed and still readable', os.path.exists(S._path(y, True)) and n_day >= 60 and len(S.day_rows(y)) == n_day, (hk, n_day))
check('info for the page', S.info()['days'] >= 1)
# rebuild of a moment (14.11 06:20 UTC) from a 7.6 export: what the account held then is read from the export itself
X = '/tmp/ux/z/files/state'
if os.path.isdir(X):
    h3 = tempfile.mkdtemp(); shutil.copytree(X, f'{h3}/state')
    r = SN.rebuild(h3, int(time.mktime(time.strptime('2026-11-14 06:20', '%Y-%m-%d %H:%M')) - time.timezone))
    a = (r or {}).get('real', {}).get('main', {}); T_ = calendar.timegm(time.strptime('2026-11-14 06:20', '%Y-%m-%d %H:%M'))
    w_ = [x for x in csv.DictReader(open(f'{X}/live/equity.csv')) if float(x['t']) <= T_ + 59][-1]
    check('rebuild 14.11 06:20 (7.6): the dollars and the bitcoin of the value log, core target 25%, marked rebuilt', r and r['source'] == 'rebuilt' and abs((a.get('usd') or 0) - float(w_['usd'])) < 1e-3 and a.get('btc') == float(w_['btc']) and a.get('core_target') == .25, a)
    check('rebuild: the paper V7 value comes from history_v7.csv', abs((r['paper'].get('v7') or {}).get('value', 0) - 1014.15) < .5, r['paper'].get('v7'))
    shutil.rmtree(h3, ignore_errors=True)
else: print('SKIP 7.6 rebuild: the 7.6 export is a file of the developer\'s computer (/tmp/ux), not part of the package')   # 9.9.2: was a FAIL on every other computer

# ---- 5. the decision board and the missed report on an export
if os.path.exists('/tmp/ux2/e/views/state.json'):
    s = json.load(open('/tmp/ux2/e/views/state.json')); lv = json.load(open('/tmp/ux2/e/views/live.json'))
    b = BD.build(s, lv); K = {r['key']: r for r in b['rows']}
    check('board: every input with a role and the test behind it (14 inputs)', len(b['rows']) == 14 and all(r['role'] and r['test'] for r in b['rows']), b['summary'])
    check('board on 14.11: core 25%, short open, cost gate closed (±0.33% against 0.55%)', K['core']['value'].startswith('25%') and K['short']['value'].startswith('פתוח') and K['cost_gate'].get('open') is False, (K['core']['value'], K['cost_gate']['value']))
    check('board: direction is display only', K['direction']['level'] == 'display')
import pandas as pd
if os.path.exists('/tmp/ux2/b/data/live_1min.csv'):
    dm = pd.read_csv('/tmp/ux2/b/data/live_1min.csv'); dm.index = pd.to_datetime(dm.timestamp, unit='s', utc=True)
    rep = MS.build(dm, '2026-11-14', home=None, snaps=[], account_usd=70.)
    check('missed report on 14.11 (7.5 hours of minutes): 3 hours of 7 moved 0.51%+, 8 swings', rep['summary']['1h']['with_move'] == 3 and len(rep['swings']) == 8, (rep['summary']['1h'], len(rep['swings'])))
    check('missed report: every window says what the real account did and why', all(r['real'] and (r['why'] or r['real'] == 'מילוי') for r in rep['rows']))
    MS.save(h2, rep); check('missed report: saved and listed', MS.load(h2)['report']['day'] == '2026-11-14')
sw = MS.swings([100, 99.3, 99.5, 100.4, 99.6], [100.2, 99.5, 100, 100.6, 99.8], [100, 99.4, 99.9, 100.5, 99.7], list(range(5)))
check('zigzag: down 0.9%, up 1.3%, down 0.8% (0.51% threshold)', [k for _, _, k, _ in sw] == ['ירידה', 'עלייה', 'ירידה'], sw)

# ---- 6. requirements, engine wiring
R = RQ.status(dict(version='BTC_Bot_Live_v8.0.zip', live=dict(keys={}, not_trading='אין מפתחות CEX.IO בתיקייה הזו', flows=[{'usd': 29.}], net_flows=29., holds=None), health=dict(memory=m), snap=dict(days=1, mb=.1), missed={}, paper_fee=dict(mode='account', rate=.0025), others=[]))
st = {r['id']: r['state'] for r in R['rows']}
check('requirements: every row of the version (84 in 9.4), research verdicts shown, keys wait for the user', len(R['rows']) == len(RQ.R) >= 84 and st['ח8'] == 'נבדק' and st['ח10'] == 'נבדק' and st['ח22'] == 'מחכה לך' and st['ח14'] == 'עובד' and st['ח17'] == 'עובד', st)
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
for name, ok in [('version 8.x', re.search(r"PKG='BTC_Bot_Live_v\d+\.\d+(\.\d+)?\.zip'", eng) is not None), ('paper accounts pay the account fee', "W6.EXCHANGES['account']=PFP" in eng and "PAPER_FEE_MODE=str(conf.get('paper_fee','account'))" in eng),
                 ('an older bot is another program, not "already running"', "if d_.get('home_id')!=HLT.home_id(HOME)" in eng), ('heavy jobs go through the gate', eng.count('JOBS.thread(') >= 9),
                 ('routes: health, installs, time machine, missed, requirements, flows, holds, shutdown', all(x in eng for x in ("'/api/health'", "'/api/installs'", "'/api/tm/'", "'/api/missed'", "'/api/requirements'", "a=='add_flow'", "a=='cancel_foreign'", "'/api/tools/shutdown'"))),
                 ('migration before anything reads state', eng.index('UPG.apply_migration') < eng.index('conf,CONFNOTE=CFL.load(CFG')), ('twin capital includes deposits', 'cap=LVB.capital()' in eng),
                 ('pages served', "'timemachine','missed','requirements'" in eng)]:
    check('engine: ' + name, ok)
for p_ in ('timemachine.html', 'missed.html', 'requirements.html'):
    t_ = open(os.path.join(APP, p_), encoding='utf-8').read(); check(f'page {p_}: Hebrew RTL, nav with the new pages', 'dir="rtl"' in t_ and 'data-p="/timemachine"' in t_ and 'data-p="/requirements"' in t_)
for hh in (home, root, h2): shutil.rmtree(hh, ignore_errors=True)
print('\nALL PASSED' if not fails else f'\nFAILED {len(fails)}: {fails}'); sys.exit(1 if fails else 0)
